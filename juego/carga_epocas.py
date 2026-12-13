"""Carga explícita entre vidas: se mueve la pieza real y nunca se copia."""
import copy
import math
import uuid

from . import empresa_temporal as ET


def _contexto(p):
    from . import ciclo_vida as C, espiritu_estado as E
    if (not E.local(p) or not E.puede_actuar(p) or not C.adulto(p)
            or p.j.salud <= 0 or C.estado(p).get("muerte_pendiente")):
        return None
    return C.cuerpo(p)


def consultar(p):
    d = ET.consultar(p).get("carga", [])
    return d if isinstance(d, list) else []


def _lista(p):
    return ET.estado(p).setdefault("carga", [])


def _cantidad(n):
    return (isinstance(n, int) and not isinstance(n, bool) and n > 0)


def guardar(p, tipo, ident, *, pieza=None):
    cuerpo = _contexto(p)
    if cuerpo is None:
        return False
    j = p.j
    extra = {}
    categoria = {"arma": "arma", "objeto": "objeto", "valor": "objeto",
                 "sustancia": "sustancia", "producto": "producto", "plato": "producto"}.get(tipo)
    if categoria is None or (tipo != "plato" and ET.definicion(p, categoria, ident) is None):
        return False
    if tipo == "arma":
        datos = j.armas.get(ident)
        if ident in ("punos", "pies") or not isinstance(datos, dict) or (pieza is not None and pieza is not datos):
            return False
        del j.armas[ident]
        if j.arma == ident:
            j.arma = "punos"
    elif tipo in ("objeto", "sustancia"):
        inventario = j.objetos if tipo == "objeto" else j.sustancias
        datos = inventario.get(ident)
        if not _cantidad(datos) or (pieza is not None and pieza != datos):
            return False
        if tipo == "objeto" and ident == "jetpack":
            from . import movilidad_personal as MP
            if MP.activo(p):
                return False
            extra["combustible"] = MP._estado(p)["combustible"]
            MP._estado(p)["combustible"] = 0.
        inventario.pop(ident)
    else:
        inventario = j.mochila if tipo == "valor" else j.encima
        datos = next((x for x in inventario if x is pieza and x.get("plato" if tipo == "plato" else "id") == ident), None)
        if datos is None or tipo in ("producto", "plato") and not _cantidad(datos.get("n")):
            return False
        inventario.remove(datos)
    _lista(p).append({"id": uuid.uuid4().hex, "tipo": tipo, "ident": ident,
                     "datos": copy.deepcopy(datos), "cuerpo": cuerpo["id"], "era": ET.epoca(p), "equipo": extra})
    return True


def _peso(p, ident):
    from .mochila import CATALOGO
    d = CATALOGO.get(ident)
    return d.get("peso", 1) if d else math.inf


def retirar(p, ident):
    cuerpo = _contexto(p)
    if cuerpo is None:
        return False
    carga = consultar(p)
    entrada = next((d for d in carga if d.get("id") == ident), None)
    if (entrada is None or entrada.get("cuerpo") != cuerpo["id"]
            or entrada.get("era") != ET.epoca(p)):
        return False
    tipo, clave, datos = entrada["tipo"], entrada["ident"], entrada["datos"]
    j = p.j
    if tipo == "arma":
        if clave in j.armas:
            return False
        j.armas[clave] = copy.deepcopy(datos)
    elif tipo == "objeto":
        if clave == "jetpack":
            from . import movilidad_personal as MP
            if j.objetos.get(clave, 0) or MP.activo(p):
                return False
            MP._estado(p)["combustible"] = MP._numero(entrada.get("equipo", {}).get("combustible"), maximum=100.)
        j.objetos[clave] = j.objetos.get(clave, 0) + datos
    elif tipo == "sustancia":
        if p.hueco_mercancia(datos) < datos:
            return False
        j.sustancias[clave] = j.sustancias.get(clave, 0) + datos
    elif tipo == "valor":
        if p.moc_libre() < _peso(p, clave):
            return False
        j.mochila.append(copy.deepcopy(datos))
    elif tipo in ("producto", "plato"):
        if p.encima_cabe(datos["n"]) < datos["n"]:
            return False
        # La fecha ya pertenece al calendario local; retirar no vuelve a desplazarla.
        j.encima.append(copy.deepcopy(datos))
    else:
        return False
    carga.remove(entrada)
    return True


def _caducidad(p, entrada, viaje):
    """Conserva los días de vida útil al cambiar entre calendarios locales."""
    datos = entrada.get("datos")
    if entrada.get("tipo") not in ("producto", "plato") or not isinstance(datos, dict):
        return
    valor = datos.get("cad")
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor):
        return
    cad = int(valor)
    if not cad:
        return
    # El día procede del recibo de salida validado, no de la fecha del empaquetado.
    nueva = int(p.dia) + cad - int(viaje["dia"])
    # Cero significa que no caduca: un lote ya estropeado nunca recibe ese valor.
    datos["cad"] = nueva if nueva else -1


def recibir(p, viaje):
    from . import viajes_temporales as VT
    if not VT.vigente(p, viaje):
        return 0
    recibidas = 0
    for entrada in list(consultar(p)):
        if (entrada.get("cuerpo") != viaje["cuerpo_id"] or entrada.get("era") != viaje["origen"]
                or entrada.get("viaje") == viaje["id"]):
            continue
        _caducidad(p, entrada, viaje)
        entrada.update(cuerpo=viaje["cuerpo_destino"], era=viaje["destino"], viaje=viaje["id"])
        recibidas += int(retirar(p, entrada["id"]))
    return recibidas


def relevar(p, anterior):
    """El patrimonio empaquetado sigue un relevo real de una vida terminada."""
    from . import ciclo_vida as C, espiritu_estado as E
    if not E.local(p) or not isinstance(anterior, str):
        return 0
    actual = C.cuerpo(p)
    vida = E.datos(p).get("vidas", {}).get(anterior, {})
    viejo = vida.get("cuerpo", {}) if isinstance(vida, dict) else {}
    if (not viejo.get("muerto") or actual.get("id") == anterior
            or actual.get("muerto") or actual.get("desaparecido")):
        return 0
    movidas = 0
    for entrada in consultar(p):
        if entrada.get("cuerpo") == anterior and entrada.get("era") == ET.epoca(p):
            entrada["cuerpo"] = actual["id"]
            movidas += 1
    return movidas
