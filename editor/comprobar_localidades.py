"""Lo que F5 mira de las localidades de un mod: que se pueda llegar a cada una, que la misión que descubre una oculta se pueda
hacer sin estar en ella, y que cada conexión de sus listas tenga por dónde ir (juego/conexiones_localidades.py)."""
import copy

from juego import conexiones_localidades as C, mundo as M
from juego.i18n import tr

_NOMBRES = {"carretera": tr("por carretera"), "a_pie": tr("a pie"), "autobus": tr("en autobús"), "tren": tr("en tren"), "avion": tr("en avión"),
            "helicoptero": tr("en helicóptero"), "barco": tr("en barco")}
_FALTA = {"carretera": tr("una salida en una que lleve a un lugar de la otra"), "a_pie": tr("una salida que se cruce a pie en una que lleve a la otra"),
          "autobus": tr("una estación de autobuses en las dos"), "tren": tr("una estación de tren en las dos"), "avion": tr("un aeropuerto o un aeródromo en las dos"),
          "helicoptero": tr("un helipuerto en una, y un helipuerto o un aeropuerto en la otra"),
          "barco": tr("un embarcadero en una y, en ese mar, un muelle que lleve a la otra")}


def _juntar(base, propios, empaquetar, esquema):
    out = {x.get("id"): x for x in base if isinstance(x, dict)}
    out.update({x["id"]: empaquetar(esquema, x) for x in propios if x.get("id")})
    return list(out.values())


def construir(mod, cat, empaquetar):
    """Los mapas del juego con los del mod encima, como al cargar la partida: {id: Mundo}."""
    sec = mod.secciones
    mapas = {m["id"]: copy.deepcopy(m) for m in cat.base["mapas"]}
    nuevos = {}
    for m in sec.get("mapas", []):
        crudo = copy.deepcopy(empaquetar("mapa", m))
        if not crudo.get("id"):
            continue
        crudo.setdefault("lugares", [])
        if crudo["id"] not in mapas:
            nuevos[crudo["id"]] = "mod"
        elif not crudo.get("avenidas") and not crudo.get("islas"):
            crudo = M.mezclar_mapa(mapas[crudo["id"]], crudo)
        mapas[crudo["id"]] = crudo
    for l in sec.get("lugares", []):
        crudo = copy.deepcopy(empaquetar("lugar", l))
        destino = mapas.get(crudo.get("mapa") or "puerto_bravo")
        if destino is not None and crudo.get("id"):
            destino["lugares"] = [x for x in destino.get("lugares") or [] if x.get("id") != crudo["id"]] + [crudo]
    return M.crear_mapas({"mapas": list(mapas.values()), "errores_mods": [], "mapas_de_mod": nuevos, "tipos_lugar": []}), set(nuevos)


def _inicios(mod, cat, empaquetar, lugares):
    """Dónde puede empezar una partida: en Puerto Bravo y donde empiezan los personajes del mod."""
    out = [["puerto_bravo"]]
    for pj in mod.secciones.get("personajes", []):
        ini = empaquetar("personaje", pj).get("inicio")
        mapa = (ini.get("mapa") or lugares.get(ini.get("lugar"))) if isinstance(ini, dict) else None
        if mapa and [mapa] not in out:
            out.append([mapa])
    return out


def comprobar(mod, cat, empaquetar, errores, avisos):
    propios = [m for m in mod.secciones.get("mapas", []) if m.get("id") and m.get("tipo") != "mar"]
    if not propios:
        return
    mapas, nuevos = construir(mod, cat, empaquetar)
    misiones = _juntar(cat.base.get("misiones", []), mod.secciones.get("misiones", []), empaquetar, "mision")
    ferris = _juntar(cat.base.get("lineas_ferry", []), mod.secciones.get("lineas_ferry", []), empaquetar, "linea_ferry")
    lugares = {l.id: mid for mid, m in mapas.items() for l in m.lugares_todos.values()}
    inicios = _inicios(mod, cat, empaquetar, lugares)
    nunca = [C.nunca(mapas, misiones, i, ferris) for i in inicios]
    con, sin = C.enlaces(mapas, ferris), C.enlaces(mapas, ferris, con_reglas=False)
    por_id = {m.get("id"): m for m in misiones}
    for m in propios:
        mid = m["id"]
        mm = mapas.get(mid)
        if mm is None or mm.tipo in C.SIN_COSTA:
            continue                                             # no se puede construir: ya se dice
        donde = tr("Localidades y mapas, «{ident}»").format(ident=mid)
        r = C.reglas(mm)
        _mision(donde, mid, r, por_id, inicios, lugares, avisos)
        _conexiones(donde, mid, r, mapas, con, sin, avisos)
        if all(mid in x for x in nunca):
            errores_o_avisos = errores if r.oculta_hasta or r.limita() else avisos
            errores_o_avisos.append(_porque(donde, mid, {x[mid] for x in nunca}, r, por_id, sin, inicios))
        elif mid in nuevos and r.limita() and "puerto_bravo" in C.alcance(sin, [mid]) and "puerto_bravo" not in C.alcance(con, [mid]):
            avisos.append(tr("{donde}: con esas conexiones, quien llegue desde Puerto Bravo no puede volver. Mientras esté aquí, el juego le abrirá todos los viajes.").format(donde=donde))


def _porque(donde, mid, causas, r, por_id, sin, inicios):
    """Por qué no se llega nunca a una localidad, y cómo se arregla."""
    if "mision" in causas:
        titulo = por_id[r.oculta_hasta].get("titulo", r.oculta_hasta)
        return tr("{donde}: no se puede llegar nunca. La misión que la descubre, «{titulo}», no se puede hacer antes de llegar: empieza en esta localidad o en otra a la que tampoco se llega, "
                  "o exige una misión que está así. Elige otra misión, o cambia dónde empieza.").format(donde=donde, titulo=titulo)
    if any(mid in C.alcance(sin, i) for i in inicios):
        return tr("{donde}: no se puede llegar nunca. Hay por dónde, pero las conexiones que has elegido no lo dejan. Añade a la lista una localidad a la que se llegue, con un medio que tengan "
                  "las dos, y mira que la otra localidad también la deje.").format(donde=donde)
    return tr("{donde}: no se puede llegar nunca: no lleva a ella ninguna carretera, estación, aeropuerto, helipuerto ni muelle. Pon una salida en otra localidad que lleve a un lugar de esta, "
              "o una estación de autobuses.").format(donde=donde)


def _mision(donde, mid, r, por_id, inicios, lugares, avisos):
    """La misión que descubre una localidad oculta: que al acabarla cuente, y que la pueda hacer cualquiera."""
    mi = por_id.get(r.oculta_hasta)
    if mi is None:
        return                                                   # vacía, o no existe: ya se dice
    if [mid] in inicios:
        avisos.append(tr("{donde}: una partida puede empezar aquí, así que no estará oculta para quien la empiece en ella.").format(donde=donde))
    titulo = mi.get("titulo", r.oculta_hasta)
    if mi.get("repetible"):
        avisos.append(tr("{donde}: «{titulo}» es una misión que se repite y nunca cuenta como acabada, así que la localidad no se esconderá. Elige otra.").format(donde=donde, titulo=titulo))
    if mi.get("si_clave") or mi.get("si_cruce"):
        avisos.append(tr("{donde}: «{titulo}» solo sale según lo que se decida. Quien decida otra cosa no descubrirá nunca la localidad.").format(donde=donde, titulo=titulo))
    if mi.get("historia"):
        avisos.append(tr("{donde}: «{titulo}» es de la historia de un personaje. Con los demás, la localidad no se descubrirá.").format(donde=donde, titulo=titulo))
    if any(lugares.get(x.get(k)) == mid for x in mi.get("pasos") or [] if isinstance(x, dict) for k in ("lugar", "destino")):
        avisos.append(tr("{donde}: «{titulo}» tiene pasos en esta localidad, así que se descubrirá al llegar a ese paso, antes de acabarla.").format(donde=donde, titulo=titulo))


def _conexiones(donde, mid, r, mapas, con, sin, avisos):
    """Cada medio que se ha puesto en la lista: que exista en las dos puntas y que la otra localidad lo deje."""
    for otro, medios in r.lista.items():
        mo = mapas.get(otro)
        if mo is None:
            continue                                             # no existe: ya se dice
        if otro == mid or mo.tipo in C.SIN_COSTA:
            avisos.append(tr("{donde}: en la lista de conexiones, «{otro}» no es otra localidad. Para ir en barco, pon la localidad de la costa a la que se llega.").format(donde=donde, otro=mo.nombre))
            continue
        todos = medios == set(C.MEDIOS)
        if todos and not any((otro, x) in sin.get(mid, ()) or (mid, x) in sin.get(otro, ()) for x in C.MEDIOS):
            avisos.append(tr("{donde}: conecta con {otro} por todos los medios, pero no hay ninguno que tengan las dos.").format(donde=donde, otro=mo.nombre))
        for x in () if todos else sorted(medios, key=C.MEDIOS.index):
            if (otro, x) not in sin.get(mid, ()) and (mid, x) not in sin.get(otro, ()):
                avisos.append(tr("{donde}: conecta con {otro} {medio}, pero hace falta {falta}.").format(donde=donde, otro=mo.nombre, medio=_NOMBRES[x], falta=_FALTA[x]))
            elif (otro, x) not in con.get(mid, ()) and (mid, x) not in con.get(otro, ()):
                avisos.append(tr("{donde}: conecta con {otro} {medio}, pero {otro} no lo deja en sus conexiones: añádelo también en ella.").format(donde=donde, otro=mo.nombre, medio=_NOMBRES[x]))
