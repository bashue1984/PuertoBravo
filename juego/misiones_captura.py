"""Alternate pursuit settlement: the same live vehicle, returned to its giver."""
import copy
import uuid

from .entidades import Persona
from .i18n import tr
from . import necesidades_npc as N, realismo_vehiculos as RV
from . import voces_dialogo
from . import vozgen
from . import sistemas, tuneo


def local(p):
    return N.local(p)


def estado(p, v=None):
    ms = p.mision
    c = ms.get("captura") if ms and local(p) else None
    return c if c and (v is None or ms.get("veh_objetivo") is v) else None


def iniciar(p, ms, v):
    if not local(p):
        return
    v._rv_id = getattr(v, "_rv_id", None) or uuid.uuid4().hex
    # The native occupied flag already represents a driver. Materialize that
    # one person now; neither gas nor boarding creates replacement occupants.
    q = Persona("enemigo", v.x, v.y, tr("Conductor del vehículo objetivo"))
    q.tag, q.hostil, q.estado = "captura_mision", True, "huye"
    q.t_estado = 30.
    v.pasajeros = [q]
    ms["captura"] = {"token": v._rv_id, "lugar": ms["def"]["lugar"],
                     "fase": "perseguir", "tripulacion": [q], "mapa_tripulacion": p.mundo.id, "muertes": [],
                     "explotado": False, "plazo": ms.get("limite") is not None}
    from .equipo_especial import fuente_id
    fuente_id(q)


def baja(p, q, jugador):
    c = estado(p)
    if not c or q not in c["tripulacion"] or not jugador:
        return
    from .equipo_especial import fuente_id
    token = fuente_id(q)
    if token not in c["muertes"]:
        c["muertes"].append(token)


def explosion(p, v):
    c = estado(p, v)
    if c:
        c["explotado"] = True


def convertido(p, v):
    c = estado(p, v)
    if c and getattr(v, "_convertido", False) and v.muerto and v not in p.vehiculos:
        c["convertido"] = True


def desembarcar(p, v):
    c = estado(p, v)
    if not c:
        return False
    for q in list(getattr(v, "pasajeros", ())):
        if not q.muerto and q.salud > 0:
            q.x, q.y = p.mundo.punto_libre(v.x + 2, v.y + 2)
            q.estado, q.t_estado = "huye", 30.
            if q not in p.personas:
                p.personas.append(q)
    v.pasajeros, v.ocupado = [], False
    return True


def subir(p, v):
    c = estado(p, v)
    if c:
        desembarcar(p, v)
        v.tag = "objetivo"  # cheat boarding may have run bajar_enemigos first
        _capturar(p, c)
    elif getattr(v, "_captura_entregado", None):
        getattr(p, "_capturas_entregadas", {}).pop(v._rv_id, None)
        v.__dict__.pop("_captura_entregado", None)
        v.tag = None


def _capturar(p, c):
    if c["fase"] != "perseguir":
        return
    c["fase"] = "devolver"
    p.mision["limite"] = None  # chase deadline ends; returning is still unpaid
    v = p.mision["veh_objetivo"]
    v.ia, v.vel_obj, v.vel, v.hostil, v.ocupado = "aparcado", 0., 0., False, False
    p.cancelar_gps()
    gps(p)
    p.decir(tr("Puedes devolver este mismo vehículo al lugar que te encargó la misión. Llévalo vivo y sin fuego, detente junto a la puerta y pulsa Intro para entregarlo. Todavía no has cobrado."))
    clave, lineas = dialogo(p, p.mision, c)
    voces_dialogo.preparar(p, clave, lineas)


def dialogo(p, ms, c):
    lugar = p.lugares[c["lugar"]]
    nombres = [nombre for paso in ms["def"]["pasos"][:ms["paso"]]
               if paso["tipo"] == "dialogo" for nombre, _ in paso["lineas"]
               if nombre not in ("Narrador", "Dani", vozgen.PROTA, p.j.nombre)]
    quien = nombres[0] if nombres else lugar.nombre
    clave = "captura:" + ms["def"]["id"] + (":plazo" if c["plazo"] else ":normal")
    return clave, [
        (quien, tr("¿Desde cuándo mi plazo incluía una visita completa al taller?") if c["plazo"] else tr("¿Y cuándo has tenido tiempo de dejarlo tan mejorado?")),
        (vozgen.PROTA, tr("He hecho trampas, jefe.")),
        (quien, tr("Pues sigue haciendo trampas así. Es bueno para el negocio."))]


def paso(p):
    """True replaces only the local captured pursuit branch."""
    c = estado(p)
    if not c:
        return False
    v = p.mision.get("veh_objetivo")
    if c["explotado"] or c.get("convertido"):
        p.mision["restos"] = (v.x, v.y)
        p.mision["veh_objetivo"] = None
        p.mision.pop("captura", None)
        if c["explotado"]:
            p.decir(tr("El vehículo objetivo ha explotado."))
        p._paso_hecho()
        return True
    if v is None or v.muerto or v not in p.vehiculos:
        p.fallar_mision(tr("El vehículo objetivo ha desaparecido sin explotar ni ser entregado."))
        return True
    if c["fase"] == "perseguir" and (p.j.veh is v or
            c["tripulacion"] and all(q.muerto or q.salud <= 0 for q in c["tripulacion"])):
        _capturar(p, c)
    return c["fase"] == "devolver"


def gps(p):
    c = estado(p)
    if not c or c["fase"] != "devolver":
        return False
    v, l = p.mision.get("veh_objetivo"), p.lugares.get(c["lugar"])
    if v is not None and p.j.veh is not v:
        p.fijar_gps(v.x, v.y, v.nombre, sigue=v, auto=True, callar=True)
    elif l is not None:
        p.gps_a_lugar(l, auto=True, callar=True)
    return True


def texto(p):
    c = estado(p)
    if c and c["fase"] == "devolver":
        l = p.lugares.get(c["lugar"])
        return tr("Devuelve el vehículo capturado a {lugar}; detente, baja a tierra y pulsa Intro junto a la puerta. El vehículo debe seguir vivo y sin fuego.").format(lugar=p.nombre_lugar(l)) if l else ""
    return ""


def interactuar(p):
    c = estado(p)
    if not c or c["fase"] != "devolver":
        return False
    l = p.lugares.get(c["lugar"])
    if l is None or not p._cerca_lugar(l, *p.pos(), 12):
        return False
    v = p.mision.get("veh_objetivo")
    from .trucos_armas import posicion
    if (v is None or v not in p.vehiculos or v.muerto or v.salud <= 0 or v.ardiendo >= 0
            or not p._cerca_lugar(l, v.x, v.y, 12) or abs(v.vel) > 1 or posicion(p, v)[2] > 1
            or (p.j.veh is not None and p.j.veh is not v)):
        p.decir(tr("Trae el mismo vehículo objetivo, detenlo junto a la puerta y apaga cualquier incendio antes de entregarlo."), True)
        return True
    ms = p.mision
    # Consume before any callback. Transfer the physical asset, not a model copy.
    c["fase"] = "entregado"
    if p.j.veh is v:
        p.salir_vehiculo(forzado=True)
    from .vehicle_conversion import _retirar_fichas
    _retirar_fichas(p, v)
    v.propio = v.mio = v.robado = False
    v.ia, v.vel, v.vel_obj, v.tag = "aparcado", 0., 0., "captura_entregada"
    v._captura_entregado = l.id
    if getattr(p, "ultimo_veh", None) is v:
        p.ultimo_veh = None
    activos = getattr(p, "_capturas_entregadas", None)
    if activos is None:
        activos = p._capturas_entregadas = {}
    activos[v._rv_id] = {"veh": v, "mapa": p.mundo.id, "lugar": l.id}
    entrega_buscado(p, ms, v)
    mejorado = completo(v, p)
    humor = mejorado and bool(getattr(p.j, "trucos", {}).get("usos"))
    ms["captura_prima"] = ms.get("captura_prima", 0.) + prima(v, len(c["muertes"]), p)
    for q in c["tripulacion"]:
        q.tag = None
    ms["veh_objetivo"], ms["restos"] = None, (v.x, v.y)
    ms.pop("captura", None)
    p.decir(tr("No era lo que te había pedido, pero es mejor. Me quedo con este vehículo; la recompensa de la misión incluirá la entrega y los enemigos de su tripulación que hayas eliminado."))
    if humor:
        _broma(p, ms, {"lugar": c["lugar"], "plazo": c["plazo"]})
    else:
        p._paso_hecho()
    return True


def _broma(p, ms, datos):
    """La voz del encargo empieza al cerrar la última frase, también al saltarla."""
    paso = ms["paso"]
    clave, lineas = dialogo(p, ms, datos)

    def seguir():
        if p.mision is ms and ms["paso"] == paso and ms.get("pantalla") is escena:
            ms["pantalla"] = None
            ms.pop("broma_entrega", None)
            p._paso_hecho()

    escena = voces_dialogo.crear(p, clave, lineas, al_terminar=seguir)
    escena.escena = True
    ms["broma_entrega"] = datos
    ms["pantalla"] = escena
    p.app.abrir(escena)


def completo(v, p=None):
    """Exige las mejoras funcionales que ofrece este taller. El claxon es una elección de sonido."""
    modelo = getattr(v, "_truco_modelo", None) or v.modelo
    claves = [k for k in tuneo.ofrecidas(p, modelo) if sistemas.MEJORAS[k]["efecto"] != "claxon"]
    return bool(claves) and all(sistemas.nivel(v, k) >= sistemas.niveles(k) for k in claves)


def _intacto(v):
    return (not v.muerto and v.salud >= v.salud_max and v.ardiendo < 0
            and not any(getattr(v, k, False) for k in RV.BOOLEANOS))


def entrega_buscado(p, ms, v):
    """Se suma al completar el encargo, nunca al abandonarlo o repetirlo."""
    if (not p.j.estrellas or ms.get("repeticion") or not p.truco("omitir_despiste")
            or not _intacto(v) or not (ms["def"].get("recompensa") or {}).get("dinero")):
        return
    ms["captura_prima"] = ms.get("captura_prima", 0.) + .25
    p.decir(tr("Entrega sin daños con la policía detrás. Al completar la misión ganarás un 25 % extra de la paga base."))


def prima(v, muertos, p=None):
    return (1. if _intacto(v) else .5) + (.5 if completo(v, p) else 0.) + .1 * min(3, muertos)


def limpiar(p):
    c = estado(p)
    if c:
        for q in c["tripulacion"]:
            if q in p.personas:
                p.personas.remove(q)


def cambiar(p):
    """Snapshot giver assets before native map cleanup invalidates objects."""
    for r in getattr(p, "_capturas_entregadas", {}).values():
        v = r.get("veh")
        if v is not None and r["mapa"] == p.mundo.id:
            r["ficha"] = _veh(p, v) if not v.muerto and v in p.vehiculos else None
            r.pop("veh", None)


def _veh(p, v):
    d = p._veh_fuera_dict(v)
    RV.guardar_vehiculo(v, d, movimiento=True)
    d.update(salud_max=v.salud_max, muerto=v.muerto, ardiendo=v.ardiendo,
             ia=v.ia, vel=v.vel, vel_obj=v.vel_obj, propio=bool(getattr(v, "propio", False)), ocupado=v.ocupado,
             mio=bool(getattr(v,"mio",False)), mio_n=getattr(v,"mio_n",0), robado=bool(getattr(v,"robado",False)))
    return d


def _persona(p, q, v):
    from .equipo_especial import fuente_id
    xy = N.posicion_guardada(p, q)
    return {"id": fuente_id(q), "base": {k: copy.deepcopy(getattr(q, k)) for k in N._BASE if hasattr(q, k)},
            "x": xy[0], "y": xy[1], "cuerpo": N.guardar_persona(q), "muerto": q.muerto,
            "a_bordo": q in getattr(v, "pasajeros", ()), "jugador": bool(getattr(q, "_causa_baja_jugador", False))}


def guardar(p, d):
    if not local(p):
        return
    entregados = {}
    for token, r in getattr(p, "_capturas_entregadas", {}).items():
        f = (_veh(p, r["veh"]) if not r["veh"].muerto else None) if r.get("veh") is not None else r.get("ficha")
        if f:
            entregados[token] = {"ficha": f, "mapa": r["mapa"], "lugar": r["lugar"]}
    if entregados:
        d["capturas_entregadas"] = copy.deepcopy(entregados)
    ms, c = p.mision, estado(p)
    if not ms or not c and not ms.get("captura_prima"):
        return
    # Only data-defined missions/contracts; executable callbacks never enter saves.
    definicion = copy.deepcopy(ms["def"])
    for k in list(definicion):
        if callable(definicion[k]):
            definicion.pop(k)
    s = {"def": definicion, "paso": ms["paso"], "copia": copy.deepcopy(ms["copia"]),
         "reloj": ms["reloj"], "dia": ms["dia"], "limite": ms["limite"],
         "repeticion": bool(ms.get("repeticion")), "prima": ms.get("captura_prima", 0.),
         "restos": ms.get("restos"), "recogido": ms.get("recogido", False)}
    if ms.get("broma_entrega"):
        s["broma_entrega"] = dict(ms["broma_entrega"])
    if c:
        v = ms.get("veh_objetivo")
        s["captura"] = {k: copy.deepcopy(x) for k, x in c.items() if k != "tripulacion"}
        s["veh"] = _veh(p, v) if v else None
        s["ocupado"] = p.j.veh is v
        s["tripulacion"] = [_persona(p, q, v) for q in c["tripulacion"]]
        if p.j.veh is v:
            d.pop("veh", None)
        token = c["token"]
        def mismo(f):
            return isinstance(f, dict) and f.get("realismo_vehiculo", {}).get("_rv_id") == token
        if mismo(d.get("veh_fuera")):
            d.pop("veh_fuera", None)
        if "mis_vehiculos" in d:
            d["mis_vehiculos"] = [f for f in d["mis_vehiculos"] if not mismo(f)]
        for mapa in d.get("realismo_vehiculos", {}).values():
            mapa["vehiculos"] = [f for f in mapa.get("vehiculos", []) if not mismo(f)]
    d["mision_captura"] = s


def cargar(p, d):
    # Direct reload: remove only objects owned by the previous managed mission.
    c = estado(p)
    if c:
        v = p.mision.get("veh_objetivo")
        if v in p.vehiculos:
            if p.j.veh is v:
                p.salir_vehiculo(forzado=True)
            p.quitar_vehiculo(v)
        for q in c["tripulacion"]:
            if q in p.personas:
                p.personas.remove(q)
        p.mision = None
    elif p.mision and p.mision.get("captura_prima"):
        p._limpiar_mision()
    for r in getattr(p, "_capturas_entregadas", {}).values():
        if r.get("veh") in p.vehiculos:
            p.quitar_vehiculo(r["veh"])
    p._capturas_entregadas = copy.deepcopy(d.get("capturas_entregadas", {})) if local(p) else {}
    p._captura_pendiente = copy.deepcopy(d.get("mision_captura")) if local(p) else None


def _restaurar_veh(p, f, tag):
    v = p._veh_de_dict(f)
    v.salud_max, v.salud = f["salud_max"], f["salud"]
    RV.cargar_vehiculo(v, f, movimiento=True)
    for k in ("muerto", "ardiendo", "ia", "vel", "vel_obj", "propio", "ocupado", "mio", "mio_n", "robado"):
        setattr(v, k, f[k])
    v.tag = tag
    return v


def entrando(p):
    if not local(p):
        return
    c = estado(p)
    if c and c["mapa_tripulacion"] == p.mundo.id:
        v = p.mision.get("veh_objetivo")
        for q in c["tripulacion"]:
            if not q.muerto and q not in p.personas and q not in getattr(v, "pasajeros", ()):
                p.personas.append(q)
    for token, r in getattr(p, "_capturas_entregadas", {}).items():
        if r["mapa"] == p.mundo.id and not r.get("veh") and r.get("ficha"):
            v = _restaurar_veh(p, r["ficha"], "captura_entregada")
            v._captura_entregado, r["veh"] = r["lugar"], v
    s = getattr(p, "_captura_pendiente", None)
    if not s:
        return
    if s.get("broma_entrega") and (getattr(p.app, "partida", None) is not p or p not in p.app.pila):
        return  # El primer fotograma abre la escena una vez instalada la nueva partida.
    p._captura_pendiente = None  # consume before materialization or UI callbacks
    m = s["def"]
    if not s["repeticion"] and not m.get("repetible") and m["id"] in p.completadas:
        return
    ms = p.mision = {"def": m, "paso": s["paso"], "copia": s["copia"], "reloj": s["reloj"],
        "dia": s["dia"], "limite": s["limite"], "repeticion": s["repeticion"], "captura_prima": s["prima"],
        "veh": None, "enemigos": [], "objeto": None, "generado": False, "recogido": s.get("recogido", False),
        "restos": s.get("restos"), "avisos": set(), "quedan": None, "pendiente": False}
    c = s.get("captura")
    if s.get("broma_entrega"):
        _broma(p, ms, s["broma_entrega"])
        return
    if not c:
        if m["pasos"][ms["paso"]]["tipo"] in ("dialogo", "decision"):
            ms["paso"] -= 1
            ms["reanudando"] = True
            p._siguiente_paso()
        else:
            ms["pendiente"] = True
            p._materializar()
        return
    v = _restaurar_veh(p, s["veh"], "objetivo")
    ms["veh_objetivo"], ms["captura"] = v, c
    c["tripulacion"], v.pasajeros = [], []
    for f in s["tripulacion"]:
        q = Persona(f["base"]["tipo"], f["x"], f["y"], f["base"].get("nombre"))
        for k, valor in f["base"].items():
            setattr(q, k, copy.deepcopy(valor))
        N.cargar_persona(q, f["cuerpo"])
        q.tag, q.muerto, q._causa_baja_jugador = "captura_mision", f["muerto"], f["jugador"]
        c["tripulacion"].append(q)
        if f["a_bordo"]:
            v.pasajeros.append(q)
        elif c["mapa_tripulacion"] == p.mundo.id:
            p.personas.append(q)
    if s["ocupado"] and not v.muerto:
        p._subir(v, False, callar=True)
    elif c["fase"] == "devolver":
        p.ultimo_veh = v
    if c["fase"] == "devolver":
        gps(p)
    else:
        ms["vel_huida"], ms["t_canta"], ms["rumbo_obj"] = v.vel_obj, p.pers("canta_cada"), None
        p.fijar_gps(v.x, v.y, v.nombre, sigue=v, auto=True, callar=True)
