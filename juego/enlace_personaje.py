"""Intercambio de un personaje adulto local. Las dos historias se guardan por separado."""
from pathlib import Path

from enlace_frente import pasaporte as P

from . import ciclo_vida as C, espiritu_estado as E, estado_infancia, posesion_estado as PE, rutas, vida
from .i18n import tr
from .menus import Menu, Opcion


def _ruta():
    """La edición enlazada tiene preferencia. Nunca se toma una ruta de una partida."""
    base = Path(rutas.base()).resolve(strict=True)
    for nombre in ("FrenteSonoroEnlace", "FrenteSonoro"):
        for raiz in (base, base.parent):
            for d in (raiz / nombre, raiz / nombre / "FrenteSonoro"):
                if not (d / "data").is_dir() or d.resolve(strict=True) != d:
                    continue
                # El programa oficial ignora este intercambio. La adaptación se identifica por el módulo.
                if any((l / "enlace_frente" / "adaptador_fs.py").is_file() or
                       (l / "enlace_frente" / "adaptador_fs.pyc").is_file() for l in (d, d / "lib")):
                    return P.ruta_frente(d)
    raise FileNotFoundError("FrenteSonoroEnlace")


def permitido(p):
    return (E.local(p) and p.cfg["permitir_trucos"] and not p.transicion and not E.en_espiritu(p)
            and not PE.activa(p) and not estado_infancia.en_curso(p) and p.j.salud > 0
            and C.edad(p) >= 18 and not getattr(p, "modo_tutorial", False))


def _guardado(p):
    d = p.j.comunidad.enlace_frente
    if not d or not isinstance(d, dict) or "perfil" not in d:
        return None
    if d.get("cuerpo") != C.cuerpo(p)["id"]:
        return None
    return P.validar(d["perfil"])


def _memorizar(p, d):
    p.j.comunidad.enlace_frente = {"cuerpo": C.cuerpo(p)["id"], "perfil": P.validar(d)}


def _salud(j):
    return max(1, min(100, round(100 * j.salud / max(j.salud_max, 1))))


def exportar(p, anterior, reemplazar=False):
    if not permitido(p):
        raise ValueError("partida")
    j = p.j
    previo = _guardado(p)
    if previo and anterior and previo["id"] == anterior["id"] and previo["revision"] != anterior["revision"]:
        raise ValueError("pendiente")
    d = previo or P.nuevo(j.nombre, j.apellido, j.genero)
    # Solo se exportan cantidades. Nunca etiquetas, objetivos ni contenido de módulos.
    d.update(nombre=j.nombre, apellido=j.apellido, genero=j.genero, dinero=int(j.dinero), salud=_salud(j))
    catalogo = {x.get("id") for x in p.datos.get("objetos", ()) if isinstance(x, dict)}
    d["objetos"] = {k: n for k, n in d["objetos"].items() if k.startswith("fs_") or k not in catalogo}
    d["objetos"].update({k: v for k, v in j.objetos.items() if type(v) is int and v > 0})
    d["objetos"]["botiquin"] = j.objetos.get("botiquin", 0)
    d["armas"] = {k: a for k, a in d["armas"].items() if k not in p.armas_d}
    for k, a in j.armas.items():
        if isinstance(a, dict):
            d["armas"][k] = {tipo: max(0, int(a.get(tipo) or 0)) for tipo in ("cargador", "reserva")}
    d["habilidades"].update({k: n for k, n in j.hab.items() if type(n) in (int, float)})
    revision = anterior["revision"] if anterior else 0
    r = _ruta()
    if P.leer(r) != anterior:
        raise ValueError("cambio")
    d = P.guardar(r, d, "pb", revision, reemplazar=reemplazar)
    _memorizar(p, d)
    p.trucos_usar()
    return d


def _recibir(p, datos, nueva=False):
    """En una vuelta, aplicar SOLO la diferencia. Conserva compras, gastos y la trama de aquí."""
    if not permitido(p):
        raise ValueError("partida")
    d = P.validar(datos)
    j = p.j
    antes = _guardado(p)
    if d["origen"] != "fs":
        raise ValueError("origen")
    if nueva:
        if antes:
            raise ValueError("ya iniciada")
    elif not antes or antes["id"] != d["id"] or antes["revision"] >= d["revision"]:
        raise ValueError("revision")
    dinero = d["dinero"] if nueva else j.dinero + d["dinero"] - antes["dinero"]
    if dinero < 0:
        raise ValueError("saldo")
    salud = d["salud"] if nueva else _salud(j) + d["salud"] - antes["salud"]
    bot = d["objetos"].get("botiquin", 0)
    if not nueva:
        bot += j.objetos.get("botiquin", 0) - antes["objetos"].get("botiquin", 0)
    if bot < 0:
        raise ValueError("botiquin")
    # No se inventan llaves, documentos de misión ni equipo con identificadores desconocidos.
    if nueva:
        objetos = {x.get("id") for x in p.datos.get("objetos", ()) if isinstance(x, dict)
                   and not x.get("mision") and not x.get("historia") and x.get("precio", 0)}
        for k in objetos.intersection(d["objetos"]):
            j.objetos[k] = d["objetos"][k]
        for k in j.hab:
            if k in d["habilidades"]:
                j.hab[k] = d["habilidades"][k]
        for k, a in d["armas"].items():
            if k in p.armas_d:
                j.armas[k] = dict(a)
    j.dinero = dinero
    if nueva or d["salud"] != antes["salud"]:
        j.salud = max(1., j.salud_max * max(1, min(100, salud)) / 100.)
    j.objetos["botiquin"] = bot
    _memorizar(p, d)
    p.trucos_usar()


def _nombre(d):
    return (d["nombre"] + " " + d["apellido"]).strip()


def _falta():
    return tr("Necesitas la edición enlazada de Frente Sonoro, junto a Puerto Bravo o dentro, en FrenteSonoroEnlace. El juego oficial solo comunica resultados.")


def _error():
    return tr("No se pudo completar el intercambio. Revisa el personaje, la revisión y los archivos. No se ha cargado ninguna partida del otro juego.")


def _resumen(d):
    return tr("{nombre}. Revisión {n}. Salud {salud} por ciento. {dinero} euros. Botiquines, {bot}.").format(
        nombre=_nombre(d), n=d["revision"], salud=d["salud"], dinero=d["dinero"], bot=d["objetos"].get("botiquin", 0))


def _confirmar(app, titulo, accion):
    def ejecutar():
        if app.pila and app.pila[-1] is m:
            app.cerrar(m)
            try:
                accion()
            except (ValueError, OSError, OverflowError):
                app.decir(_error(), True)

    m = Menu(app, titulo, [
        Opcion(tr("No, volver"), lambda: app.cerrar(m)),
        Opcion(tr("Sí, continuar"), ejecutar, ayuda=tr("El intercambio es local y la partida se marca con trucos."))])
    app.abrir(m)


def desde_inicio(app):
    """Ruta de partida nueva. Los huecos existentes conservan sus historias."""
    if getattr(app, "partida", None) is not None or getattr(app, "enlace", None) is not None or not app.cfg["permitir_trucos"]:
        return
    try:
        r = _ruta()
        d = P.leer(r)
    except FileNotFoundError:
        return app.decir(_falta(), True)
    except (OSError, ValueError):
        return app.decir(_error(), True)
    if not d or d["origen"] != "fs":
        return app.decir(tr("Envía primero el personaje desde Frente Sonoro."), True)
    pj = vida.personaje_propio(d["nombre"], d["apellido"], d["genero"])
    if not vida.limpiar_nombre(d["nombre"]):
        return app.decir(_error(), True)

    def empezar():
        if (getattr(app, "partida", None) is not None or getattr(app, "enlace", None) is not None
                or not app.cfg["permitir_trucos"] or _ruta() != r or P.leer(r) != d):
            raise ValueError("cambio")
        app.empezar_partida(None, personaje=pj)
        if app.partida is None:
            raise ValueError("inicio")
        _recibir(app.partida, d, nueva=True)

    _confirmar(app, tr("¿Empezar la historia de Puerto Bravo con este personaje? {resumen}").format(resumen=_resumen(d)), empezar)


def opcion_inicio(app):
    if not app.cfg["permitir_trucos"] or getattr(app, "partida", None) is not None:
        return []
    return [Opcion(tr("Nueva partida desde Frente Sonoro"), lambda: desde_inicio(app),
                   ayuda=tr("Empieza de cero con el personaje importado. Para seguir una historia, cárgala y abre el enlace desde el móvil."))]


def menu(p):
    if not permitido(p):
        return
    app, j, cuerpo = p.app, p.j, C.cuerpo(p)["id"]
    try:
        r = _ruta()
    except (OSError, ValueError):
        return app.decir(_falta(), True)

    def vigente(d):
        if (not permitido(p) or p.j is not j or C.cuerpo(p)["id"] != cuerpo or not app.pila
                or app.pila[-1] is not m or _ruta() != r or P.leer(r) != d):
            raise ValueError("cambio")

    def enviar(d, reemplazo):
        vigente(d)
        exportar(p, d, reemplazo)
        m.refrescar(False)
        app.decir(tr("Personaje enviado. Guarda la partida antes de cambiar de juego."), True)

    def recibir(d):
        vigente(d)
        _recibir(p, d)
        m.refrescar(False)
        app.decir(tr("Cambios recibidos una vez. Tus misiones siguen donde estaban."), True)

    def opciones():
        try:
            anterior, d = _guardado(p), P.leer(r)
        except (ValueError, OSError):
            return [Opcion(_error(), ayuda=tr("Comprueba que el enlace existe y que se puede leer."))]
        filas = []
        mismo = bool(d and anterior and d["id"] == anterior["id"])
        pendiente = mismo and d["revision"] > anterior["revision"]
        if d:
            filas.append(Opcion(_resumen(d), ayuda=tr("Revisa los datos del personaje antes de intercambiar cambios.")))
        if pendiente and d["origen"] == "fs":
            filas.append(Opcion(tr("Recibir cambios de Frente Sonoro"),
                lambda: _confirmar(app, _resumen(d), lambda: recibir(d)),
                ayuda=tr("Se ajustan el dinero, la salud y los botiquines una sola vez. El equipo exclusivo queda en la taquilla.")))
        elif mismo and d["revision"] != anterior["revision"]:
            filas.append(Opcion(tr("Hay otra revisión. Carga la partida usada en el último envío."), ayuda=tr("Abre el último guardado del intercambio antes de continuar.")))
        else:
            reemplazo = bool(d and not mismo)
            aviso = tr("¿Sustituir solo el personaje del intercambio? {resumen}").format(resumen=_resumen(d)) if reemplazo else tr("¿Enviar el personaje actual a Frente Sonoro?")
            filas.append(Opcion(tr("Enviar a Frente Sonoro"),
                                lambda: _confirmar(app, aviso, lambda: enviar(d, reemplazo)),
                                ayuda=tr("Comparte el nombre, la salud, el dinero, los objetos, el equipo y las habilidades. Las historias quedan separadas.")))
        if d and not mismo:
            filas.append(Opcion(tr("Para usar otro personaje sin sustituir el tuyo, elige Nueva partida desde Frente Sonoro en el menú principal."), ayuda=tr("Inicia otra partida desde el menú principal para conservar la actual.")))
        if anterior:
            filas.append(Opcion(tr("Taquilla compartida. El equipo sin equivalente se conserva aquí."), ayuda=tr("La taquilla conserva los objetos sin equivalente entre los dos juegos.")))
            for k in ("objetos", "armas", "habilidades", "fs"):
                for nombre, valor in sorted(anterior[k].items()):
                    if k == "armas":
                        valor = valor["cargador"] + valor["reserva"]
                    filas.append(Opcion(tr("{nombre}, {n} en el enlace.").format(nombre=nombre.replace("_", " "), n=valor), ayuda=tr("Cantidad guardada en la taquilla compartida.")))
        return filas

    m = Menu(app, tr("Enlace de personaje con Frente Sonoro"), opciones)
    app.abrir(m)


def opciones_movil(p):
    if not permitido(p):
        return []
    return [Opcion(tr("Enlace de personaje con Frente Sonoro"), lambda: menu(p),
                   ayuda=tr("Envía tu personaje o recibe su regreso sin reiniciar la campaña."))]
