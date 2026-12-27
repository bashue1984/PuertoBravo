"""Confirma un arranque sano y retira solamente copias temporales acreditadas."""
import hashlib
import json
import os
import shutil
import sys
import threading
import uuid

from . import actualizacion_carpetas as AC, actualizador as A, edicion_comunidad as E, menus_actualizar as MA, registro, voces
from .i18n import tr

RECIBOS = "recibos"
INVENTARIO = "comunidad-inventarios.json"
PLAN = "comunidad-instalar.json"
_cancelacion = threading.local()


class Cancelado(Exception):
    pass


def _cancelar():
    comprobar = getattr(_cancelacion, "comprobar", None)
    if comprobar and comprobar():
        raise Cancelado("Limpieza cancelada")


def _hash(ruta):
    AC._ordinaria(ruta, False)
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1024 * 1024), b""):
            _cancelar()
            h.update(bloque)
    return h.hexdigest()


def _leer(ruta):
    AC._ordinaria(ruta, False)
    if os.path.getsize(ruta) > 64 * 1024 * 1024:
        raise ValueError("Registro de actualización demasiado grande")
    with open(ruta, encoding="utf-8") as f:
        return json.load(f)


def _ruta(raiz, relativa):
    if not isinstance(relativa, str):
        raise ValueError("Ruta de inventario no válida")
    partes = relativa.replace("\\", "/").split("/")
    if not partes or any(p in ("", ".", "..") or ":" in p for p in partes):
        raise ValueError("Ruta de inventario no válida")
    destino = os.path.join(raiz, *partes)
    if os.path.commonpath((AC._normal(raiz), AC._normal(destino))) != AC._normal(raiz):
        raise ValueError("Ruta fuera del inventario")
    actual = raiz
    AC._raiz(actual)
    AC._ordinaria(actual, True)
    for parte in partes:
        actual = os.path.join(actual, parte)
        if os.path.lexists(actual):
            AC._ordinaria(actual)
    return destino


def _crear(raiz, nombre):
    ruta = _ruta(raiz, nombre)
    try:
        os.mkdir(ruta)
    except FileExistsError:
        pass
    AC._ordinaria(ruta, True)
    return ruta


def _arbol(raiz):
    AC._ordinaria(raiz, True)
    datos = {}
    def fallo(error):
        raise error
    for base, dirs, archivos in os.walk(raiz, followlinks=False, onerror=fallo):
        _cancelar()
        AC._ordinaria(base, True)
        for nombre in dirs:
            ruta = os.path.join(base, nombre)
            AC._ordinaria(ruta, True)
            datos[os.path.relpath(ruta, raiz).replace(os.sep, "/")] = "D"
        for nombre in archivos:
            ruta = os.path.join(base, nombre)
            datos[os.path.relpath(ruta, raiz).replace(os.sep, "/")] = _hash(ruta)
    return datos


def _tras_recoger_voces(raiz, arbol, entradas):
    """Comprueba cada voz del puente en el destino al que la mueve el arranque.

    Si la mudanza se interrumpe, los archivos aún presentes se comparan en el
    árbol original. Las voces propias y las no incluidas en el inventario no
    se recorren ni sirven como sustitutas de una grabación de serie.
    """
    puente = "voces_puente"
    prefijo = puente + "/"
    indice = prefijo + voces.LISTA_PUENTE
    retirado = puente not in arbol
    indice_incluido = False
    historias = {}
    quedan = []
    for entrada in entradas:
        _cancelar()
        if not isinstance(entrada, str):
            raise ValueError("Entrada de inventario no válida")
        partes = entrada.split("|")
        nombre = partes[1].replace("\\", "/") if len(partes) > 1 else ""
        if retirado and partes[0] == "D" and len(partes) == 2 and (nombre == puente or nombre.startswith(prefijo)):
            _ruta(raiz, "data/datos/" + nombre)
            continue
        if partes[0] == "F" and len(partes) == 3 and nombre.startswith(prefijo):
            rel = nombre[len(prefijo):]
            if nombre == indice:
                # En un paquete de cambios el índice viaja con el puente.
                indice_incluido = True
                if retirado:
                    continue
            elif os.path.splitext(rel)[1].lower() in voces.EXT:
                if any(s.casefold() in (voces.PROPIAS, "player") for s in rel.split("/")):
                    raise ValueError("El inventario del puente contiene voces personales")
                if indice in arbol:
                    carpeta, _, archivo = rel.rpartition("/")
                    historias.setdefault(carpeta.replace("/", os.sep).lower() or ".", []).append(archivo.lower())
                if nombre not in arbol:
                    if _hash(_ruta(raiz, "data/voces/" + rel)) != partes[2]:
                        raise ValueError("La voz instalada no coincide con su inventario")
                    continue
        quedan.append(entrada)
    if indice in arbol and not indice_incluido:
        # Si el paquete era completo, recoger_puente genera este único archivo
        # antes de mover las voces. Su contenido debe derivarse del inventario.
        esperado = {carpeta: sorted(nombres) for carpeta, nombres in historias.items()}
        if not esperado or _leer(_ruta(raiz, "data/datos/" + indice)) != esperado:
            raise ValueError("La lista del puente no coincide con las voces de la actualización")
        del arbol[indice]
    return quedan


def _verificar(raiz, registros):
    if not isinstance(registros, list) or not registros:
        raise ValueError("Inventario de actualización vacío")
    for ficha in registros:
        ruta = _ruta(raiz, ficha["rel"])
        tipo, entradas = ficha["tipo"], ficha["entradas"]
        if tipo == "ausente":
            actual = []
            if os.path.lexists(ruta):
                raise ValueError("Existe una ruta ausente del inventario")
        elif tipo == "archivo":
            actual = [_hash(ruta)]
        elif tipo == "carpeta":
            actual = []
            arbol = _arbol(ruta)
            if ficha["rel"].replace("\\", "/").casefold() == "data/datos":
                entradas = _tras_recoger_voces(raiz, arbol, entradas)
            for nombre, huella in arbol.items():
                n = nombre.replace("/", "\\")
                actual.append("D|" + n if huella == "D" else "F|" + n + "|" + huella)
            actual.sort()
        else:
            raise ValueError("Tipo de inventario desconocido")
        if actual != entradas:
            raise ValueError("La instalación no coincide con su inventario")


def _esperados(registros, huella):
    esperados = {"comunidad-recuperacion.json": huella}
    def agregar(ruta, valor):
        ruta = ruta.replace("\\", "/")
        partes = ruta.split("/")
        if any(p in ("", ".", "..") or ":" in p for p in partes):
            raise ValueError("Ruta de copia no válida")
        for i in range(1, len(partes)):
            esperados["/".join(partes[:i])] = "D"
        anterior = esperados.get(ruta)
        if anterior is not None and anterior != valor:
            raise ValueError("Inventarios incompatibles")
        esperados[ruta] = valor
    for ficha in registros:
        relativa, tipo, entradas = ficha["rel"], ficha["tipo"], ficha["entradas"]
        if tipo == "ausente":
            continue
        if tipo == "archivo":
            if len(entradas) != 1:
                raise ValueError("Inventario de archivo no válido")
            agregar(relativa, entradas[0])
        elif tipo == "carpeta":
            agregar(relativa, "D")
            for e in entradas:
                partes = e.split("|")
                if len(partes) == 2 and partes[0] == "D":
                    agregar(relativa + "/" + partes[1], "D")
                elif len(partes) == 3 and partes[0] == "F":
                    agregar(relativa + "/" + partes[1], partes[2])
                else:
                    raise ValueError("Entrada de inventario no válida")
        else:
            raise ValueError("Tipo de copia no válido")
    return esperados


def _guardar(ruta, datos, nuevo=False):
    padre = os.path.dirname(ruta)
    AC._ordinaria(padre, True)
    if os.path.lexists(ruta):
        AC._ordinaria(ruta, False)
        if nuevo:
            raise ValueError("Ya existe un recibo de actualización")
    temporal = ruta + ".tmp-" + uuid.uuid4().hex
    with open(temporal, "x", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, sort_keys=True)
        f.flush()
        os.fsync(f.fileno())
    if nuevo:
        os.rename(temporal, ruta)
    else:
        os.replace(temporal, ruta)


def _ubicaciones(programa):
    programa = AC._normal(programa)
    AC._ordinaria(programa, True)
    datos = _ruta(programa, "data")
    AC._ordinaria(datos, True)
    recuperacion = _crear(datos, "recuperacion_actualizaciones")
    recibos = _crear(recuperacion, RECIBOS)
    return programa, datos, recuperacion, recibos


def _validar_recibo(d, programa):
    if (not isinstance(d, dict) or d.get("formato") != 1 or d.get("programa") != programa
            or not AC._token_valido(d.get("token")) or d.get("estado") not in ("pendiente", "completa")):
        raise ValueError("Recibo de otra actualización")
    nombre = d.get("trabajo")
    if nombre not in ("juego", "juego-" + d["token"]):
        raise ValueError("Preparación fuera de su ámbito")
    copia = d.get("copia")
    if not isinstance(copia, str) or not (copia == "juego-" + d["token"] or (copia.isascii() and copia.isdigit())):
        raise ValueError("Copia fuera de su ámbito")
    return d


def _confirmar(programa, datos, recuperacion, recibos, argumentos):
    valor = AC.token_argumentos(argumentos)
    if valor == "":
        raise ValueError("Identidad de preparación no válida")
    if valor is not None:
        existente = _ruta(recibos, valor + ".json")
        if os.path.lexists(existente):
            _validar_recibo(_leer(existente), programa)
            return existente
    raiz = _ruta(datos, "actualizacion")
    if valor is None:
        trabajo = _ruta(raiz, "juego")
        if not AC._propia(raiz, programa, legado=True):
            raise ValueError("Preparación antigua sin propiedad acreditada")
    else:
        trabajo = _ruta(raiz, "juego-" + valor)
        if not AC._propia(raiz, programa, valor):
            raise ValueError("Preparación de otra instalación")
    plan_ruta, estado_ruta = _ruta(trabajo, PLAN), _ruta(trabajo, INVENTARIO)
    plan, estado = _leer(plan_ruta), _leer(estado_ruta)
    if (AC._normal(plan["programa"]) != programa
            or AC._normal(plan["nueva"]) != AC._normal(os.path.join(trabajo, "nueva"))
            or AC._normal(os.path.dirname(plan["copia"])) != AC._normal(recuperacion)):
        raise ValueError("Destinos de instalación no válidos")
    marca_intento = _leer(_ruta(trabajo, AC.MARCADOR))
    if valor is not None:
        enlace = marca_intento.get("instalador", {})
        if (enlace.get("plan") != _hash(plan_ruta)
                or enlace.get("copia") != AC._normal(plan["copia"])
                or enlace.get("version") != E.validar(programa)["version"]
                or os.path.basename(plan["copia"]) != "juego-" + valor):
            raise ValueError("El instalador no coincide con el intento reservado")
    E.validar(programa)
    if _hash(_ruta(datos, E.MARCADOR)) != plan["marca_nueva"]:
        raise ValueError("Todavía no ha arrancado la versión instalada")
    if (_hash(_ruta(trabajo, "comunidad-instalar.exe")) != plan["guardia_sha256"]
            or _hash(_ruta(trabajo, "comunidad-instalar.exe.config")) != plan["guardia_config_sha256"]):
        raise ValueError("Verificador de instalación distinto")
    _verificar(programa, estado["nueva"])
    copia = _ruta(recuperacion, os.path.basename(plan["copia"]))
    huella_estado = _hash(estado_ruta)
    if _arbol(copia) != _esperados(estado["anterior"], huella_estado):
        raise ValueError("La copia temporal contiene archivos no acreditados")
    valor = valor or _hash(plan_ruta)[:32]
    recibo = dict(formato=1, programa=programa, token=valor, trabajo=os.path.basename(trabajo),
                  copia=os.path.basename(copia), estado="pendiente", marca=plan["marca_nueva"],
                  plan=_hash(plan_ruta), nativo=huella_estado, version=E.validar(programa)["version"])
    _validar_recibo(recibo, programa)
    ruta = _ruta(recibos, valor + ".json")
    if os.path.lexists(ruta):
        previo = _validar_recibo(_leer(ruta), programa)
        if any(previo.get(k) != recibo[k] for k in recibo if k != "estado"):
            raise ValueError("El recibo existente pertenece a otro intento")
        return ruta
    inventario = _ruta(recibos, valor + ".inventario.json")
    identidad = {k: v for k, v in recibo.items() if k != "estado"}
    conservado = {"identidad": identidad, "estado": estado, "preparacion": _arbol(trabajo)}
    if os.path.lexists(inventario):
        if _leer(inventario) != conservado:
            raise ValueError("Inventario conservado distinto")
    else:
        _guardar(inventario, conservado, nuevo=True)
    recibo["inventario"] = _hash(inventario)
    _guardar(ruta, recibo, nuevo=True)
    return ruta


def _comprobar_resto(ruta, permitidos):
    if os.path.lexists(ruta):
        reales = _arbol(ruta)
        if any(permitidos.get(n) != h for n, h in reales.items()):
            raise ValueError("Los archivos temporales han cambiado")


def _retirar(ruta, permitidos):
    if not os.path.lexists(ruta):
        return
    _comprobar_resto(ruta, permitidos)
    _cancelar()
    shutil.rmtree(ruta)


def _limpiar_recibo(ruta, programa, datos, recuperacion, recibos):
    d = _validar_recibo(_leer(ruta), programa)
    if os.path.basename(ruta) != d["token"] + ".json":
        raise ValueError("Nombre de recibo distinto")
    inventario = _ruta(recibos, d["token"] + ".inventario.json")
    if d["estado"] == "completa":
        if os.path.lexists(inventario) and _hash(inventario) == d["inventario"]:
            os.remove(inventario)
        return False
    if _hash(inventario) != d["inventario"]:
        raise ValueError("Inventario de recuperación distinto")
    conservado = _leer(inventario)
    identidad = {k: v for k, v in d.items() if k not in ("estado", "inventario")}
    if conservado.get("identidad") != identidad:
        raise ValueError("El recibo no coincide con su ámbito acreditado")
    estado = conservado["estado"]
    preparacion = conservado["preparacion"]
    if preparacion.get(PLAN) != d["plan"] or preparacion.get(INVENTARIO) != d["nativo"]:
        raise ValueError("La prueba de propiedad ha cambiado")
    copia = _ruta(recuperacion, d["copia"])
    raiz = _ruta(datos, "actualizacion")
    trabajo = _ruta(raiz, d["trabajo"])
    esperados = _esperados(estado["anterior"], d["nativo"])
    _comprobar_resto(trabajo, preparacion)
    _comprobar_resto(copia, esperados)
    _retirar(copia, esperados)
    _retirar(trabajo, preparacion)
    d["estado"] = "completa"
    _guardar(ruta, d)
    if _hash(inventario) == d["inventario"]:
        os.remove(inventario)
    return True


def finalizar(programa, argumentos, cancelado=None):
    _cancelacion.comprobar = cancelado
    try:
        return _finalizar(programa, argumentos)
    finally:
        del _cancelacion.comprobar


def _rutas_intento(datos, recuperacion, argumentos):
    """Solo informa nombres derivados; no adopta ni borra su contenido."""
    valor = AC.token_argumentos(argumentos)
    if valor == "":
        return []
    nombre = "juego-" + valor if valor else "juego"
    raiz = _ruta(datos, "actualizacion")
    candidatas = [os.path.join(raiz, nombre)]
    if valor:
        candidatas.append(os.path.join(recuperacion, nombre))
    return [p for p in candidatas if os.path.lexists(p)]


def _finalizar(programa, argumentos):
    resultado = {"completados": 0, "pendientes": 0, "error": "", "rutas": []}
    if not E.activa():
        return _oficial(programa, argumentos, resultado)
    try:
        E.validar(programa)
        programa, datos, recuperacion, recibos = _ubicaciones(programa)
        if "--tras-actualizar" in argumentos:
            try:
                _confirmar(programa, datos, recuperacion, recibos, argumentos)
            except (OSError, ValueError, KeyError, TypeError, A.ErrorActualizacion, Cancelado) as error:
                resultado["pendientes"] += 1
                resultado["error"] = str(error)
                try:
                    resultado["rutas"].extend(_rutas_intento(datos, recuperacion, argumentos))
                except (OSError, ValueError, TypeError):
                    pass
        for nombre in sorted(os.listdir(recibos)):
            if not nombre.endswith(".json") or not AC._token_valido(nombre[:-5]):
                continue
            pendientes = []
            try:
                recibo_ruta = _ruta(recibos, nombre)
                ficha = _validar_recibo(_leer(recibo_ruta), programa)
                pendientes = [_ruta(recuperacion, ficha["copia"]),
                              _ruta(_ruta(datos, "actualizacion"), ficha["trabajo"])]
                if _limpiar_recibo(recibo_ruta, programa, datos, recuperacion, recibos):
                    resultado["completados"] += 1
            except (OSError, ValueError, KeyError, TypeError, A.ErrorActualizacion, Cancelado) as error:
                resultado["pendientes"] += 1
                resultado["error"] = str(error)
                resultado["rutas"].extend(p for p in pendientes if os.path.lexists(p))
    except (OSError, ValueError, KeyError, TypeError, A.ErrorActualizacion, Cancelado) as error:
        resultado["pendientes"] += 1
        resultado["error"] = str(error)
    return resultado


def _oficial(programa, argumentos, resultado):
    if "--tras-actualizar" not in argumentos:
        return resultado
    try:
        valor = AC.token_argumentos(argumentos)
        if not valor:
            return resultado
        raiz = _ruta(programa, "data/actualizacion")
        trabajo = _ruta(raiz, "juego-" + valor)
        marca = _leer(_ruta(trabajo, AC.MARCADOR))
        if (not AC._propia(raiz, programa, valor)
                or marca.get("instalador", {}).get("version") != E.VERSION):
            raise ValueError("Todavía no ha arrancado la versión instalada")
        _cancelar()
        if not AC.limpiar(raiz, programa, token=valor):
            raise OSError("No se pudo retirar la preparación terminada")
        resultado["completados"] += 1
    except (OSError, ValueError, KeyError, TypeError, A.ErrorActualizacion, Cancelado) as error:
        resultado["pendientes"] += 1
        resultado["error"] = str(error)
    return resultado


def al_arrancar(app):
    """La verificación se ejecuta sin bloquear la ventana del juego ya abierto."""
    programa = A.carpeta_programa()
    recibos = os.path.join(programa, "data", "recuperacion_actualizaciones", RECIBOS)
    if "--tras-actualizar" not in sys.argv:
        if not os.path.lexists(recibos):
            return
        try:
            AC._ordinaria(recibos, True)
            pendientes = False
            for nombre in os.listdir(recibos):
                if nombre.endswith(".json") and AC._token_valido(nombre[:-5]):
                    d = _leer(_ruta(recibos, nombre))
                    if d.get("estado") != "completa" or os.path.lexists(_ruta(recibos, nombre[:-5] + ".inventario.json")):
                        pendientes = True
                        break
            if not pendientes:
                return
        except (OSError, ValueError, KeyError, TypeError, A.ErrorActualizacion):
            pass
    argumentos = list(sys.argv)
    def trabajo(tarea):
        return finalizar(programa, argumentos, cancelado=lambda: tarea.cancelada)
    def fin(resultado, error):
        if error is not None and resultado is None:
            resultado = {"pendientes": 1, "completados": 0, "error": str(error)}
        if resultado["pendientes"]:
            registro.aviso("actualizar", "Limpieza de actualización pendiente", motivo=resultado["error"])
            app.decir(tr("Quedan archivos temporales de actualización por limpiar. Se conservarán y se volverá a intentar al abrir el juego."), True)
            if resultado.get("rutas"):
                app.decir(tr("Carpetas pendientes: {rutas}.").format(rutas="; ".join(resultado["rutas"])), True)
        elif resultado["completados"]:
            registro.info("actualizar", "Copias temporales retiradas", intentos=resultado["completados"])
            app.decir(tr("La actualización está comprobada. Se han eliminado sus copias temporales."), True)
    tarea = MA.Tarea(app, tr("Comprobando y limpiando la actualización instalada"), trabajo, fin)
    tarea.cancelacion_segura = True
    app.abrir(tarea)
