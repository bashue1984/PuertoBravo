"""Recursos físicos de los vehículos locales; los trucos sólo protegen al ocupado.

Los controladores conservan sus destinos, pasajeros y trabajos. Este módulo mide
el recorrido real entre dos pasos del mundo y detiene el motor mientras llega la
asistencia; nunca cobra al jugador por la asistencia de otro conductor.
"""
import copy
import math
import uuid

from .i18n import tr
from . import reservas_locales as RL
from .energia_vehiculos import local
from . import sistemas, ajustes_vehiculo, vehiculos_vista as VV, vuelo_actor_estado as VE
from . import recursos_infinitos as RI, grafiti_vehiculos

COMPONENTES = RI.COMPONENTES
AMBIENTES = ("trafico", "barco")
NUMEROS = ("litros", "queroseno", "km", "km_revision", "rv_asistencia", "bateria", "bateria_credito")
BOOLEANOS = ("pinchada", "pinchos", "reventada", "revision_debida", "rv_averiado", "viaje_npc", "vista_npc", "motor_roto", "motor_aviso", "tumbada")


def _conductor():
    # El arranque importa este módulo desde trucos antes de definir sistemas.Local.
    from . import vehiculo_actor
    return vehiculo_actor


def activo(p):
    return local(p) and bool(p.cfg["combustible"] or p.cfg["averias"] or p.cfg["vuelo_real"] and p.cfg["vuelo_combustible"])


def actor(p, v):
    return (local(p) and v is not None and not v.muerto and v in p.vehiculos
            and v.ia != "servidor" and not getattr(v, "red_dueno", False)
            and getattr(v, "id_red", None) is None)


def ruedas(v):
    m = v.modelo
    return not (m.get("barco") or m.get("vuela") or m.get("ferroviario"))


def danado(p, v, *, en_asistencia=False):
    # El conductor de una ruta en marcha espera a npc_motor, que atiende
    # estas dos averías incluso desde el primer fotograma del pinchazo.
    exentos = ("viaje_npc", "vista_npc")
    if (en_asistencia and p.cfg["averias"] and (getattr(v, "pinchada", False) or getattr(v, "rv_averiado", False))
            and actor(p, v)):
        exentos += ("pinchada", "rv_averiado")
    t = getattr(p, "trabajo", None)
    auxilio = isinstance(t, dict) and t.get("fase") == "averia" and t.get("objetivo") is v
    return (v.salud < v.salud_max or v.ardiendo >= 0 or auxilio
            or any(getattr(v, k, False) for k in BOOLEANOS if k not in exentos))


def consentimiento(p, v):
    """Un préstamo para reparar, no una compra ni un robo del vehículo."""
    return bool(actor(p, v) and p.truco("vehiculo_indestructible") and danado(p, v)
                and getattr(v, "remolcado_por", None) is None)


def componentes_necesarios(p, v):
    if v is None or v.muerto:
        return 0
    carroceria = math.ceil(10 * max(0., 1. - v.salud / max(1., v.salud_max)))
    rueda = int(any(getattr(v, k, False) for k in ("pinchada", "pinchos", "reventada")))
    revision = int(bool(getattr(v, "revision_debida", False)))
    motor = 2 * int(bool(getattr(v, "rv_averiado", False)))
    fuego = int(v.ardiendo >= 0)
    return carroceria + rueda + revision + motor + fuego


def _reparar(p, v):
    from . import trucos
    trucos.reparar(v)
    p.pasar_revision(v)
    v.rv_averiado = False
    v.rv_asistencia = 0.
    v.__dict__.pop("_rv_servicio", None)


def _auxilio(p, v):
    t = getattr(p, "trabajo", None)
    if isinstance(t, dict) and t.get("fase") == "averia" and t.get("objetivo") is v:
        from . import menus_taller
        menus_taller.auxilio_reparado(p, t, retener=v)


def _reparacion_gratis(p, v):
    # La protección del inventario evita daños nuevos y conserva los anteriores.
    if getattr(v, "vehiculo_inventario", None):
        return p.truco("vehiculo_indestructible")
    return p.truco_veh_intacto(v)


def al_subir(p, v):
    if not actor(p, v) or v is not p.j.veh or not _reparacion_gratis(p, v):
        return False
    estaba = danado(p, v)
    if estaba:
        _reparar(p, v)
        _auxilio(p, v)
    return estaba


def reparar_con_componentes(p, v, cantidad=None):
    """Resultado explícito; cantidad es el máximo consentido, nunca una cura gratis."""
    if not actor(p, v):
        return {"ok": False, "usados": 0, "texto": tr("No hay un vehículo local que reparar.")}
    if v is not p.j.veh and (math.hypot(v.x - p.j.x, v.y - p.j.y) > 12 or getattr(v, "alt", 0) > 3):
        return {"ok": False, "usados": 0, "texto": tr("Acércate al vehículo antes de repararlo.")}
    n = componentes_necesarios(p, v)
    if not n:
        return {"ok": False, "usados": 0, "texto": tr("El vehículo no necesita reparación.")}
    gratis = _reparacion_gratis(p, v) or RI.piezas(p)
    if not gratis and (cantidad is not None and cantidad < n or not RI.gastar(p, piezas=n)):
        return {"ok": False, "usados": 0, "necesarios": n,
                "texto": tr("La reparación necesita {n} componentes de vehículo.").format(n=n)}
    _reparar(p, v)
    _auxilio(p, v)
    p.son("reparar", cat="interfaz")
    return {"ok": True, "usados": 0 if gratis else n,
            "texto": tr("Vehículo reparado. Componentes utilizados: {n}.").format(n=0 if gratis else n)}


def guardar_vehiculo(v, d, movimiento=False):
    from . import agua_libre
    grafiti_vehiculos.guardar(v, d)
    agua_libre.guardar_vehiculo(v, d)
    from .vehiculos_delincuentes_policia import guardar_vehiculo as delitos
    delitos(v, d)
    if getattr(v, "conversion_reference", None) == "helicoptero_policia":
        d["conversion_reference"] = "helicoptero_policia"
    from .riesgos_persistentes import guardar_vehiculo as riesgos
    riesgos(v, d)
    if isinstance(getattr(v,"equipo_especial",None),dict) and v.equipo_especial:
        d["equipo_especial"]=copy.deepcopy(v.equipo_especial)
    historial = sorted(_conductor().historial(getattr(v, "viajes_npc_cerrados", [])))
    if historial:
        d["viajes_npc_cerrados"] = historial
    estado = {}
    for k in NUMEROS:
        valor = getattr(v, k, None)
        if isinstance(valor, (int, float)) and math.isfinite(valor):
            estado[k] = max(0., float(valor))
            if k in ("litros","queroseno","km"):
                d[k] = estado[k]
    for k in BOOLEANOS + ("_rv_prestamo_ocupado", "agresor", "provocado", "_prestamo_linea", "_regalo_nucleo"):
        # El cargador nativo materializa estos tres falsos incluso en un coche nuevo.
        if k in ("pinchada", "pinchos", "revision_debida") or hasattr(v, k):
            estado[k] = bool(getattr(v, k, False))
    for k in ("_rv_id", "_rv_servicio", "_rv_prestamo_ia", "_prestamo_nucleo", "_prestamo_marcha"):
        valor = getattr(v, k, None)
        if isinstance(valor, str):
            estado[k] = valor
    if hasattr(v, "_rn_causa_jugador"):
        d["rn_causa_jugador"] = bool(v._rn_causa_jugador)
    if hasattr(v, "_rv_propietario"):
        d["rv_propietario"] = bool(v._rv_propietario)
    if estado:
        d["realismo_vehiculo"] = estado
    # La ficha del hangar solo conserva recursos. El vuelo del jugador
    # se valida por separado en vuelo_libre y los actores usan movimiento.
    if movimiento and (vuelo := VE.guardar(v)) is not None:
        d["vuelo_fisico"] = vuelo
    else:
        d.pop("vuelo_fisico", None)
    if movimiento:
        d["rv_movimiento"] = {k:getattr(v,k) for k in ("alt","fase","_rv_retomar_alt") if hasattr(v,k)}
    else:
        d.pop("rv_movimiento", None)
    VV.guardar(v, d)
    return d


def cargar_vehiculo(v, d, movimiento=False):
    grafiti_vehiculos.cargar(v, d)
    from .vehiculos_delincuentes_policia import cargar_vehiculo as delitos
    delitos(v, d)
    if d.get("conversion_reference") == "helicoptero_policia":
        v.conversion_reference = "helicoptero_policia"
    else:
        v.__dict__.pop("conversion_reference", None)
    from .riesgos_persistentes import cargar_vehiculo as riesgos
    riesgos(v, d)
    if isinstance(d.get("equipo_especial"),dict):
        v.equipo_especial=copy.deepcopy(d["equipo_especial"])
    else:
        v.__dict__.pop("equipo_especial", None)
    if "viajes_npc_cerrados" in d:
        v.viajes_npc_cerrados = sorted(_conductor().historial(d["viajes_npc_cerrados"]))
    estado = d.get("realismo_vehiculo")
    if isinstance(estado, dict):
        for k in NUMEROS:
            # La ficha nativa es la autoridad de los recursos compartidos:
            # el hangar/garaje puede haberlos repostado mientras no existe v.
            # El estado auxiliar solo completa campos ausentes, no revierte
            # un servicio ya pagado con su antigua copia del combustible.
            valor = d.get(k, estado.get(k)) if k in ("litros", "queroseno", "km") else estado.get(k)
            if isinstance(valor, (int, float)) and math.isfinite(valor):
                setattr(v, k, max(0., float(valor)))
        for k in BOOLEANOS + ("_rv_prestamo_ocupado", "agresor", "provocado", "_prestamo_linea", "_regalo_nucleo"):
            if k in estado:
                setattr(v, k, bool(estado[k]))
        for k in ("_rv_id", "_rv_servicio", "_rv_prestamo_ia", "_prestamo_nucleo", "_prestamo_marcha"):
            if isinstance(estado.get(k), str):
                setattr(v, k, estado[k])
    if type(d.get("rn_causa_jugador")) is bool:
        v._rn_causa_jugador = d["rn_causa_jugador"]
    if type(d.get("rv_propietario")) is bool:
        v._rv_propietario = v.propio = d["rv_propietario"]
    if movimiento and isinstance(d.get("rv_movimiento"),dict):
        m = d["rv_movimiento"]
        for k in ("alt","_rv_retomar_alt"):
            n = m.get(k)
            if isinstance(n,(float,int)) and math.isfinite(n):
                setattr(v,k,max(0.,float(n)))
        if m.get("fase") in ("tierra","vuelo","despegue","aterrizando","sin_motor"):
            v.fase = m["fase"]
    if movimiento and "vuelo_fisico" in d:
        VE.cargar(v, d["vuelo_fisico"])
    from . import agua_libre
    agua_libre.cargar_vehiculo(v, d)
    VV.cargar(v, d)
    if _conductor().bicicleta(v):
        _conductor()._sin_motor(v)
        if not hasattr(v, "pasajeros"):
            v.pasajeros = []


def _aire(p, v):
    return bool(v.modelo.get("vuela") and p.cfg["vuelo_real"] and p.cfg["vuelo_combustible"])


def _altura(p, v):
    if getattr(v, "volando", False) and getattr(v, "alt", None) is None:
        from . import calle
        v.alt = float(getattr(v.canal, "alto", calle.aj("helicoptero_altura")))
    return max(0., getattr(v, "alt", 0.) or 0.)


def _vacio(p, v):
    if _aire(p, v):
        if getattr(v, "queroseno", None) is None:
            v.queroseno = 100.
        return v.queroseno <= 0
    return p.gasta(v) and p.litros(v) <= 0


def npc_motor(p, v, dt):
    """True si este paso lo atiende la avería/asistencia, no el piloto normal."""
    if dt <= 0 or not actor(p, v) or v is p.j.veh:
        return False
    sin_fuel = _vacio(p, v)
    averiado = bool(p.cfg["averias"] and getattr(v, "rv_averiado", False))
    rueda = bool(p.cfg["averias"] and getattr(v, "pinchada", False))
    if not (sin_fuel or averiado or rueda):
        meta = getattr(v,"_rv_retomar_alt",0.)
        if meta > 0 and _altura(p,v) < meta:
            from .vuelo import aeronave
            v.alt = min(meta, v.alt+aeronave(v.modelo)["ascenso"]*dt)
            v.fase = "despegue" if v.alt < meta else "vuelo"
            if v.canal:
                v.canal.alto = v.alt
            return True
        v.__dict__.pop("_rv_retomar_alt",None)
        return False
    # Descenso real y progresivo: no se aterriza al instante ni se dispara desde
    # una aeronave sin motor. La asistencia empieza únicamente en tierra.
    altura = _altura(p, v)
    if v.modelo.get("vuela") and altura > 0:
        from .vuelo import AJ
        v.fase = "sin_motor"
        v._rv_retomar_alt = max(altura,getattr(v,"_rv_retomar_alt",0.))
        v.alt = max(0., altura - AJ("planeo") * dt)
        v.vel = 0.
        if v.canal:
            v.canal.alto = v.alt
        return True
    v.vel = 0.
    if v.canal:
        v.canal.parar()
        v.canal = None
    if v.modelo.get("vuela"):
        v.fase = "tierra"
    if not getattr(v, "_rv_servicio", None):
        v._rv_servicio = "combustible" if sin_fuel else "mecanica" if averiado else "rueda"
        # Mismos tiempos que la asistencia de combustible y el cambio de rueda
        # del jugador: media hora / cuarto de hora, reloj del mundo dt/2.
        v.rv_asistencia = 60. if sin_fuel or averiado else 30.
    v.rv_asistencia = max(0., v.rv_asistencia - dt)
    if v.rv_asistencia == 0:
        from . import combustible
        if sin_fuel:
            if not v.modelo.get("electrico") and not RL.entrega_publica(p):
                v.rv_asistencia = 60.
                return True
            if _aire(p, v):
                v.queroseno = min(100., v.queroseno + combustible.LITROS_ASISTENCIA)
                if getattr(v, "volando", False):
                    v.fase = "despegue"
            else:
                v.litros = min(combustible.capacidad(v), p.litros(v) + combustible.LITROS_ASISTENCIA)
                v.seco = False
        if averiado or rueda:
            p.pasar_revision(v)
            v.rv_averiado = False
        v.__dict__.pop("_rv_servicio", None)
    return True


def _anotar(p, v, metros, dt):
    if p.cfg["averias"]:
        p.rodar(v, dt, metros=metros)
    if _aire(p, v):
        from .vuelo import AJ
        if getattr(v, "queroseno", None) is None:
            v.queroseno = 100.
        ritmo = metros / max(dt, .000001) / max(1., v.modelo["vel_max"])
        v.queroseno = max(0., v.queroseno - AJ("consumo_local") * dt / 60 * (.4 + .6 * min(1., ritmo)))
    else:
        p.gastar_combustible(v, dt, metros=metros)


def antes(p, dt):
    p._rv_antes = {}
    if dt <= 0 or not activo(p):
        return
    _pendientes(p)
    for v in p.vehiculos:
        if (actor(p,v) and v is not p.j.veh and v.ia is None and not getattr(v,"propio",False)
                and isinstance(getattr(v,"_rv_prestamo_ia",None),str)):
            v.ia = v._rv_prestamo_ia
            v.ocupado = bool(getattr(v,"_rv_prestamo_ocupado",False))
        if actor(p, v) and v is not p.j.veh and v.ia not in (None, "aparcado"):
            p._rv_antes[id(v)] = (v, v.x, v.y, _altura(p, v))


def despues(p, dt):
    anteriores = getattr(p, "_rv_antes", {})
    p._rv_antes = {}
    if dt <= 0 or not local(p):
        return
    for v, x, y, z in anteriores.values():
        if not actor(p, v) or v is p.j.veh or getattr(v, "_rv_servicio", None):
            continue
        metros = math.sqrt((v.x-x)**2 + (v.y-y)**2 + (_altura(p,v)-z)**2)
        # A los traslados y apariciones no se les inventa un trayecto físico.
        if metros <= max(100., v.modelo["vel_max"] * dt * 4):
            _anotar(p, v, metros, dt)


def _fila(p, v):
    if not getattr(v, "_rv_id", None):
        v._rv_id = uuid.uuid4().hex
    d = {"modelo": v.modelo["id"], "ia": v.ia, "tag": v.tag,
         "x": v.x, "y": v.y, "rumbo": v.rumbo, "dir": v.dir, "salud": v.salud,
         "vel": v.vel, "vel_obj": v.vel_obj, "ocupado": v.ocupado}
    if v.ia == "barco":
        d["destino"] = list(v.destino)
    guardar_vehiculo(v, d, movimiento=True)
    VV.guardar(v, d)
    if getattr(v, "viaje_npc", False) or getattr(v, "vista_npc", False):
        d["mejoras"] = copy.deepcopy(getattr(v, "mejoras", {}))
        d["nombre"] = v.nombre
        d["ardiendo"] = float(v.ardiendo)
        d["puente"] = bool(getattr(v, "puente", False))
        ajustes_vehiculo.guardar(v, d)
    conductor = _conductor().guardar(p, v)
    if conductor is not None:
        d["conductor_npc"] = conductor
    if (continuacion := p.sis.vuelos_npc.guardar_vehiculo(v)) is not None:
        d["vuelo_npc"] = continuacion
    if (getattr(v, 'equipo_especial', {}) or {}).get('bug_portador'):
        d['bug_plaza'] = getattr(v, 'plaza', None)
    if "grafiti" in d and v.ia == "aparcado":
        d["grafiti_plaza"] = v.plaza
    if isinstance(d.get("delitos_vehiculo"), dict):
        d["delitos_vehiculo"]["mapa"] = p.mundo.id
    return d


def cambiar_mapa(p, excluir=()):
    con_conductor = any(getattr(v, "viaje_npc", False) or getattr(v, "vista_npc", False) for v in p.vehiculos)
    con_delitos = any(getattr(v, "delitos_vehiculo", None) for v in p.vehiculos)
    con_bugs = any((getattr(v, 'equipo_especial', {}) or {}).get('bug_portador') for v in p.vehiculos)
    con_grafiti = any(getattr(v, "grafiti", None) for v in p.vehiculos)
    if not local(p) or not activo(p) and not getattr(p,"_rv_mapas",None) and not con_delitos and not con_bugs and not con_conductor and not con_grafiti:
        return
    mapas = getattr(p, "_rv_mapas", {})
    anteriores = getattr(p, "_rv_pendientes", [])
    rutinas = getattr(getattr(p, "sis", None), "rutinas_vehiculos", None)
    excluir = tuple(excluir) + tuple(v for v in p.vehiculos if rutinas is not None and rutinas.guarda_coche(v))
    omitidos = {getattr(v, "_rv_id", None) for v in p.vehiculos if v in excluir
                or getattr(v, "vista_npc", False) and p.es_mio(v)}
    filas = [_fila(p,v) for v in p.vehiculos if actor(p,v) and v is not p.j.veh and v not in excluir
             and (v.ia not in (None,"aparcado") or getattr(v,"viaje_npc",False) or getattr(v,"vista_npc",False) or getattr(v,"conductor_npc",None) or getattr(v,"delitos_vehiculo",None)
                  or (v.ia == "aparcado" and not v.tag and getattr(v, "grafiti", None))
                  or (getattr(v, 'equipo_especial', {}) or {}).get('bug_portador')) and not getattr(v,"propio",False) and not (getattr(v,"vista_npc",False) and p.es_mio(v))]
    vivos = {f["realismo_vehiculo"]["_rv_id"] for f in filas}
    filas += [f for f in anteriores if f.get("realismo_vehiculo",{}).get("_rv_id") not in vivos | omitidos]
    mapas[p.mundo.id] = {"vehiculos": filas, "rieles": _guardar_rieles(p)}
    p._rv_mapas = mapas
    p._rv_antes = {}
    p._rv_entrada_mapa = None


def guardar(p, d):
    if local(p):
        entrada = getattr(p,"_rv_entrada_mapa",None)
        cambiar_mapa(p)
        p._rv_entrada_mapa = entrada
        if getattr(p,"_rv_mapas",None):
            d["realismo_vehiculos"] = copy.deepcopy(p._rv_mapas)
    return d


def cargar(p, d):
    if not local(p):
        return
    mapas = d.get("realismo_vehiculos")
    p._rv_mapas = copy.deepcopy(mapas) if isinstance(mapas,dict) else {}
    p._rv_entrada_mapa = None
    entrando_mapa(p)


def _viaje_guardado(fila):
    return ("conductor_npc" in fila
            or fila.get("realismo_vehiculo", {}).get("viaje_npc") is True)


def entrando_mapa(p):
    if not local(p):
        return
    if getattr(p,"_rv_entrada_mapa",None) is p.mundo:
        return
    p._rv_entrada_mapa = p.mundo
    mapa = getattr(p,"_rv_mapas",{}).get(p.mundo.id,{})
    filas = mapa.get("vehiculos",[]) if isinstance(mapa,dict) else []
    p._rv_pendientes = [copy.deepcopy(f) for f in filas if isinstance(f,dict) and f.get("modelo") in p.modelos]
    ambientes = [f for f in p._rv_pendientes if f.get("ia") in AMBIENTES and not _viaje_guardado(f) and not f.get("realismo_vehiculo", {}).get("vista_npc")]
    if ambientes:
        # El mapa acaba de poblarse: sustituir sólo su tráfico anónimo. Los
        # vehículos propios y los controladores de trabajos no se tocan.
        for v in list(p.vehiculos):
            if v is not p.j.veh and v.ia in AMBIENTES and not getattr(v,"propio",False):
                p.quitar_vehiculo(v)
        for f in ambientes:
            v = p.crear_vehiculo(f["modelo"],f["x"],f["y"],f["dir"],f["ia"])
            v.salud, v.rumbo, v.vel, v.vel_obj, v.ocupado = f["salud"],f["rumbo"],f["vel"],f["vel_obj"],f["ocupado"]
            if "destino" in f:
                v.destino = tuple(f["destino"])
            cargar_vehiculo(v,f,movimiento=True)
            p._rv_pendientes.remove(f)
    # Estos son vehículos concretos guardados, no un modelo parecido ni una
    # aparición nueva. Los destruidos nunca entran en cambiar_mapa.
    from .vehiculos_delincuentes_policia import limpiar
    for f in list(p._rv_pendientes):
        row = limpiar(f.get("delitos_vehiculo"))
        ident = f.get("realismo_vehiculo", {}).get("_rv_id")
        bug = (f.get('equipo_especial') or {}).get('bug_portador')
        pintado = f.get("ia") == "aparcado" and grafiti_vehiculos.marca(f.get("grafiti"))
        plaza = f.get("bug_plaza") if bug else f.get("grafiti_plaza") if pintado else None
        if not isinstance(plaza, (str, int)):
            plaza = None
        conductor = f.get('conductor_npc')
        continuacion = f.get('vuelo_npc')
        if continuacion is not None and not p.sis.vuelos_npc.fila_valida(f):
            continue
        viaje = f.get('realismo_vehiculo', {}).get('viaje_npc') is True
        vista = f.get("realismo_vehiculo", {}).get("vista_npc") is True
        if vista and (not VV.valido(f) or not _conductor().fila_valida(p, f)):
            continue
        if _viaje_guardado(f) and (not viaje or f.get("ia") not in (None, "aparcado")
                or not _conductor().fila_valida(p, f) or conductor is not None and not _conductor().datos_validos(p, conductor, ident, f.get("viajes_npc_cerrados", []))):
            continue
        if ((row is None or row["mapa"] != p.mundo.id) and not bug and not viaje and not vista and not pintado) or not ident or (f.get("salud", 0) <= 0 and not (viaje and f.get("ardiendo", -1) >= 0)) or f.get("tag"):
            continue
        candidatos = [v for v in p.vehiculos if getattr(v, "_rv_id", None) == ident
                      or row is not None and (getattr(v, "delitos_vehiculo", {}) or {}).get("id") == row["id"]
                      or bug and (getattr(v, 'equipo_especial', {}) or {}).get('bug_portador') == bug]
        if (viaje or vista) and len(candidatos) > 1:
            continue
        actual = candidatos[0] if candidatos else None
        creado = actual is None
        if creado:
            if plaza is not None:
                for v in list(p.vehiculos):
                    if (v is not p.j.veh and not getattr(v, 'propio', False)
                            and v.plaza == plaza and v.ia in (None, 'aparcado')):
                        p.quitar_vehiculo(v)
            actual = p.crear_vehiculo(f["modelo"], f["x"], f["y"], f["dir"], f["ia"])
            actual.salud, actual.rumbo, actual.vel = f["salud"], f["rumbo"], f["vel"]
            actual.vel_obj, actual.ocupado = f["vel_obj"], False if conductor is not None or continuacion is not None else f["ocupado"]
            cargar_vehiculo(actual, f, movimiento=True)
            if bug or pintado:
                actual.plaza = plaza
                if actual.plaza is not None:
                    p.plazas_activas[actual.plaza] = actual
        if vista and creado and actual.plaza is not None:
            p.plazas_activas[actual.plaza] = actual
        if (viaje or vista) and creado:
            actual.puente = f.get("puente") is True
            sistemas.poner(actual, f.get("mejoras"))
            ajustes_vehiculo.cargar(actual, f)
            actual.salud = min(actual.salud_max, f["salud"])
            actual.nombre = str(f.get("nombre", actual.nombre))
            if f.get("ardiendo", -1) >= 0:
                actual.ardiendo = float(f["ardiendo"])
                actual.fuego = p.son("fuego", bucle=True, xy=(actual.x, actual.y), ref=8, maxd=90)
        if conductor is not None and not _conductor().cargar(p, actual, conductor):
            if creado:
                p.quitar_vehiculo(actual)
            continue
        if continuacion is not None and not p.sis.vuelos_npc.cargar_vehiculo(actual, f):
            if creado:
                p.quitar_vehiculo(actual)
            continue
        p._rv_pendientes.remove(f)
    _cargar_rieles(p,mapa.get("rieles",{}))
    _pendientes(p)


def cabina_antes(c, dt):
    """El motor del vehículo ferroviario real; el servicio y sus paradas siguen intactos."""
    p = c.p
    if not activo(p) or dt <= 0:
        return False
    r = c.sv.setdefault("realismo_vehiculo", {"km":0.,"km_revision":0.,"litros":160.,"rv_asistencia":0.})
    intacto = p.truco("vehiculo_indestructible")
    infinito = p.truco("combustible_infinito")
    if intacto:
        r["km_revision"] = r["km"]
        r["rv_averiado"] = False
    diesel = c.mod.get("motor") == "motor_locomotora"
    seco = p.cfg["combustible"] and diesel and r["litros"] <= 0 and not infinito
    roto = p.cfg["averias"] and r.get("rv_averiado",False) and not intacto
    if not (seco or roto):
        return False
    if r["rv_asistencia"] <= 0:
        r["rv_asistencia"] = 60.
    r["rv_asistencia"] = max(0.,r["rv_asistencia"]-dt)
    c.v = 0.
    if r["rv_asistencia"] == 0:
        from .combustible import LITROS_ASISTENCIA
        if seco and RL.repostar(p, 0):
            r["litros"] = min(160., r["litros"] + LITROS_ASISTENCIA)
        r["km_revision"],r["rv_averiado"] = r["km"],False
    return True


def cabina_despues(c, dt, metros):
    p = c.p
    if not activo(p) or dt <= 0:
        return
    from .combustible import AUTONOMIA
    from .realismo import aj
    r = c.sv.setdefault("realismo_vehiculo", {"km":0.,"km_revision":0.,"litros":160.,"rv_asistencia":0.})
    if p.cfg["averias"] and not p.truco("vehiculo_indestructible"):
        r["km"] += abs(metros)/1000.
        r["rv_averiado"] = r["km"]-r["km_revision"] >= 2*aj("revision_km")
    if p.cfg["combustible"] and c.mod.get("motor") == "motor_locomotora" and not p.truco("combustible_infinito"):
        ritmo = abs(metros)/dt/max(1.,c.vmax)
        r["litros"] = max(0.,r["litros"] - 160./AUTONOMIA*abs(metros)*(.75+.9*ritmo**2) - 160./5400*dt*.15)


def cabina_a_vehiculo(c,v):
    if isinstance(c.sv.get("realismo_vehiculo"),dict):
        cargar_vehiculo(v,{"realismo_vehiculo":c.sv["realismo_vehiculo"]})
    if c.sv.get("vehiculo_inventario") == v.modelo["id"]:
        v.vehiculo_inventario = v.modelo["id"]
        v.mio, v.propio = False, True


def vehiculo_a_cabina(c,v):
    d = guardar_vehiculo(v,{})
    if getattr(v, "vehiculo_inventario", None):
        c.sv["vehiculo_inventario"] = v.vehiculo_inventario
    if d.get("realismo_vehiculo"):
        r = d["realismo_vehiculo"]
        for k,valor in (("km",0.),("km_revision",0.),("litros",160.),("rv_asistencia",0.)):
            r.setdefault(k,valor)
        c.sv["realismo_vehiculo"] = r


def _pendientes(p):
    for f in list(getattr(p,"_rv_pendientes",[])):
        if _viaje_guardado(f) or f.get("realismo_vehiculo", {}).get("vista_npc"):
            continue
        token = f.get("realismo_vehiculo",{}).get("_rv_id")
        candidatos = [v for v in p.vehiculos if actor(p,v) and v is not p.j.veh
                      and token and getattr(v,"_rv_id",None) == token and not getattr(v,"propio",False)
                      and v.ia == f.get("ia") and v.tag == f.get("tag") and v.modelo["id"] == f.get("modelo")]
        if candidatos:
            v = min(candidatos,key=lambda v:math.hypot(v.x-f["x"],v.y-f["y"]))
            cargar_vehiculo(v,f,movimiento=True)
            p._rv_pendientes.remove(f)


def rail_parado(p, t, dt):
    """Tranvías y trenes eléctricos ambientales: desgaste, sin depósito ficticio."""
    if not local(p) or not p.cfg["averias"] or dt <= 0:
        return False
    r = t.setdefault("realismo", {"km":0.,"revision":0.,"asistencia":0.})
    if r["asistencia"] > 0:
        r["asistencia"] = max(0., r["asistencia"]-dt)
        if r["asistencia"] == 0:
            r["revision"] = r["km"]
        return True
    return False


def rail_rodar(p,t,metros):
    if not local(p) or not p.cfg["averias"]:
        return
    from .realismo import aj
    r = t.setdefault("realismo", {"km":0.,"revision":0.,"asistencia":0.})
    r["km"] += abs(metros)/1000.
    if r["km"]-r["revision"] >= aj("revision_km"):
        r["asistencia"] = max(r["asistencia"],60.)


def _rieles_pendientes(p):
    if getattr(p, "_rv_rieles_mapa", None) != p.mundo.id:
        return {}
    return getattr(p, "_rv_rieles_pendientes", {})


def _guardar_rieles(p):
    # El transporte se crea al primer paso: guardar antes no debe perder su desgaste.
    estados = copy.deepcopy(_rieles_pendientes(p))
    if getattr(p, "_transporte_mapa", None) == p.mundo.id:
        estados.update({str(t.get("numero", 0)): copy.deepcopy(t.get("realismo", {}))
                        for t in getattr(p, "tranvias", [])})
    if getattr(p, "tren", None) is not None:
        estados["tren"] = copy.deepcopy(p.tren.get("realismo", {}))
    estados.setdefault("tren", {})
    return estados


def restaurar_rieles(p):
    """El dueño del transporte llama al crear cada actor; cada ficha se consume una vez."""
    if not local(p):
        return
    pendientes = _rieles_pendientes(p)
    actores = list(getattr(p, "tranvias", [])) if getattr(p, "_transporte_mapa", None) == p.mundo.id else []
    filas = [(str(t.get("numero", 0)), t) for t in actores]
    if getattr(p, "tren", None) is not None:
        filas.append(("tren", p.tren))
    for clave, actor in filas:
        estado = pendientes.pop(clave, None)
        if isinstance(estado, dict) and estado:
            actor["realismo"] = copy.deepcopy(estado)


def _cargar_rieles(p, d):
    p._rv_rieles_mapa = p.mundo.id
    p._rv_rieles_pendientes = copy.deepcopy(d) if isinstance(d, dict) else {}
    restaurar_rieles(p)
