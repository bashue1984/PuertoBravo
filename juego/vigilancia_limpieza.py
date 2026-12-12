"""Retire orphaned listening devices without discarding temporarily stored carriers."""
from . import misiones_seguimiento as S


def _equipo(o):
    e = o.get("equipo_especial", {}) if isinstance(o, dict) else getattr(o, "equipo_especial", {})
    return e if isinstance(e, dict) else {}


def _guardados(p):
    pending = [getattr(p.j, k, None) for k in ("garajes", "hangares", "barcos")]
    pending += [getattr(p, k, None) for k in ("mis_lejos", "veh_fuera", "veh_guardado")]
    seen, tokens = set(), set()
    while pending:
        item = pending.pop()
        if not isinstance(item, (dict, list)) or id(item) in seen:
            continue
        seen.add(id(item))
        if isinstance(item, dict):
            e = _equipo(item)
            if not item.get("muerto") and item.get("salud", 1) > 0:
                tokens.update(v for k in ("bug_portador", "id_fuente") if isinstance(v := e.get(k), str))
            pending.extend(v for v in item.values() if isinstance(v, (dict, list)))
        else:
            pending.extend(v for v in item if isinstance(v, (dict, list)))
    return tokens


def _cuerpos(p):
    personas, vehiculos = list(p.personas), list(p.vehiculos)
    escena = getattr(p, "_combate_interior", None)
    if escena is not None:
        personas += list(escena.gente)
        if escena._contexto is not None:
            exterior = escena._contexto[0]
            personas += list(exterior.get("personas", ()))
            vehiculos += list(exterior.get("vehiculos", ()))
    personas += [q for v in vehiculos for q in getattr(v, "pasajeros", ())]
    vivos, muertos = set(), set()
    for o in personas + vehiculos:
        e = _equipo(o)
        tokens = {e.get("id_fuente"), e.get("bug_portador")} - {None}
        destino = muertos if (getattr(o, "muerto", False) or getattr(o, "desaparecido", False)
                              or getattr(o, "salud", 1) <= 0) else vivos
        destino.update(tokens)
    return vivos, muertos


def limpiar(p, estado):
    """Called before listing/planting and on the normal simulation pulse."""
    if not estado or p.transicion:
        return
    filas = estado.get("dispositivos", [])
    if not filas:
        return
    vivos, muertos = _cuerpos(p)
    guardados = _guardados(p)
    actual = S._actual(p)
    movil = actual[1].get("seguimiento_id") if actual else None
    pendiente = getattr(p, "_seguimiento_pendiente", None)
    if isinstance(pendiente, dict) and S._validar(p, pendiente):
        movil = pendiente["movil"]["seguimiento_id"]
    escena = getattr(p, "_combate_interior", None)
    mapa = getattr(p, "_necesidades_mapa_exterior", None) or p.mundo.id
    escena_actual = "interior:" + escena.l.id if escena is not None and escena._contexto is not None else p.mundo.id

    def conservar(r):
        if not isinstance(r, dict):
            return True
        tipo, token = r.get("tipo"), r.get("objetivo")
        if tipo == "seguimiento":
            return token == movil
        if tipo in ("persona", "vehiculo"):
            if token in muertos:
                return False
            if token in vivos or token in guardados:
                return True
            # An unloaded map/interior is not evidence of a deleted body.
            return r.get("mapa") != mapa or r.get("escena") != escena_actual
        if tipo == "jugador":
            return p.j.salud > 0
        if tipo == "edificio":
            return any(str(l.id) == token for m in p.mapas.values() for l in m.lugares.values())
        return True

    filas[:] = [r for r in filas if conservar(r)]
