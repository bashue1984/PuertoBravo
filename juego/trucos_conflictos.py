"""Combates entre personajes y guerras de bandas locales, con bajas reales.

Las guerras solo se simulan en la localidad cargada. Sus combatientes, salud y
plazos se conservan al guardar, salir del mapa o quitar el interruptor. Nunca
usan las conquistas, miembros, dinero ni territorios de la banda del jugador.
"""
import copy
import math
import random

from . import gente as G, mundo as M, nucleo_estado as NE
from .entidades import Persona
from .i18n import tr
from .trucos_ajustes import AJ
from . import necesidades_npc
from . import justicia_npc
from . import equipo_especial, inventario_npc as I, nucleo_combate as NC
from . import delitos_peatones, estres_personas


def local(p):
    return (not getattr(p, "en_servidor", False) and not p.online_activo()
            and not p.es_anfitrion() and getattr(p.app, "enlace", None) is None)


def activo(p, ident):
    return local(p) and p.truco(ident)


def _estado(p):
    return p.tru().setdefault("conflictos", {"siguiente": 0, "mapas": {}, "eventos": []})


def _numero(v, serie=0.0):
    try:
        n = float(v)
        return n if math.isfinite(n) else serie
    except (ValueError, TypeError, OverflowError):
        return serie


def _id(p, clase):
    d = _estado(p)
    d["siguiente"] = int(d.get("siguiente", 0)) + 1
    return "%s:%s" % (clase, d["siguiente"])


def _registrar(p, tipo, texto, x, y, actores, **datos):
    if not local(p):
        return
    e = dict(id=_id(p, tipo), tipo=tipo, mapa=p.mundo.id, dia=p.dia,
             hora=p.reloj, x=x, y=y, actores=list(actores), estado="terminado", texto=texto)
    e.update(datos)
    lista = _estado(p).setdefault("eventos", [])
    lista.append(e)
    del lista[:-max(1, AJ.entero("conflictos_noticias_max"))]
    from . import retransmisiones
    retransmisiones.emitir(p, texto, actores=list(actores))


def eventos(p):
    """Informes históricos, nunca presentados como una transmisión en directo."""
    d = getattr(p.j, "trucos", {}).get("conflictos", {})
    return copy.deepcopy(d.get("eventos", [])) if isinstance(d, dict) else []


def _banda(p, q):
    if q.tipo not in ("banda", "enemigo") or getattr(q, "de_banda", False):
        return ""
    nombre = getattr(q, "banda", "") or G.banda_en(q.nombre) or ""
    return "" if nombre and nombre == getattr(p.j, "banda_nombre", "") else nombre


def _valido(p, q):
    return (isinstance(q, Persona) and not q.muerto and q in p.personas
            and not necesidades_npc.oculto(p, q)
            and getattr(q, "mapa", p.mundo.id) == p.mundo.id
            and not getattr(q, "inofensivo", False) and not getattr(q, "deportivo", False)
            and getattr(q, "po_id", None) is None)


def _propio(p, q):
    return (q.tipo in ("aliado", "perro") or getattr(q, "de_banda", False)
            or bool(getattr(p.j, "banda_nombre", "") and getattr(q, "banda", "") == p.j.banda_nombre))


def _dist(a, b):
    return math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2
                     + (_numero(getattr(a, "alt", 0)) - _numero(getattr(b, "alt", 0))) ** 2)


def objetivo(p, q):
    """Policía percibida, banda rival percibida, o None para la IA normal."""
    if q.tipo == "civil":
        # La persona que decide resistirse responde por lo que haga. No hereda
        # la búsqueda del protagonista ni convierte en rivales a sus compañeros.
        if (not getattr(q, "equipo_especial", None) or not justicia_npc.denunciado(p, q)
                or not NE.miembro(p, q) or not delitos_peatones._calle(p)
                or q.estado not in ("quieto", "pasea") or q.hostil or (q.necesidades_npc or {}).get("fase")
                or not delitos_peatones._libre(p, q, autor=True) or p.sis.rutinas_vehiculos.reserva_trayecto(q)
                or estres_personas.actitud(p, q) != "disfruta"):
            return None
        agentes = (e for e in p.personas if e.tipo == "policia" and _valido(p, e)
                   and not NE.unidos(p, q, e) and not getattr(e, "prision_id", None)
                   and _dist(q, e) <= 30 and justicia_npc._ve(p, e, q) and justicia_npc.linea_visible(p, q, e))
        return min(agentes, key=lambda e: (_dist(q, e), e.id), default=None)
    if getattr(q, "prision_guardia", False):
        return None  # La vigilancia del módulo no participa en guerras de bandas.
    if getattr(q, "tag", None) in ("guardia_alienigena", "guerra_mundial"):
        return None  # Ha venido a por el jugador, no a disputar territorio.
    if not _valido(p, q) or _propio(p, q) or q.tipo not in ("enemigo", "banda"):
        return None
    if NE.miembro(p, q) and (not NC.combatiente(p, q) or NE.espiritual(p, q)
                             or estres_personas.actitud(p, q) != "disfruta"):
        return None
    radio = AJ("conflictos_radio")
    cerca = [e for e in p.personas if e is not q and _valido(p, e) and not _propio(p, e) and not NE.unidos(p, q, e) and (NC.mapa(p, q) or _dist(q, e) <= radio)]
    if activo(p, "enemigos_priorizan_policia"):
        policias = [e for e in cerca if e.tipo == "policia"]
        if policias:
            return min(policias, key=lambda e: (_dist(q, e), e.id))
    if (activo(p, "guerras_entre_bandas") and _banda(p, q)
            and p.mundo.barrio(q.x, q.y)["id"] not in p.j.territorios):
        rivales = [e for e in cerca if _banda(p, e) and _banda(p, e) != _banda(p, q)
                   and p.mundo.barrio(e.x, e.y)["id"] not in p.j.territorios]
        if rivales:
            return min(rivales, key=lambda e: (_dist(q, e), e.id))
    return None


def combatir(p, q, e, dt):
    """Un ataque real de q contra e: movimiento, arma, cadencia, sonido y autor."""
    if dt <= 0 or NE.unidos(p, q, e) or not _valido(p, q) or not _valido(p, e) or not p.sis.salud_social.puede_combatir(q):
        return
    if equipo_especial.incapacitado(p,q) or not equipo_especial.vision(p,q,e) or equipo_especial.turno_npc(p,q,dt,e):
        return
    q._tr_conflictos_objetivo = e
    q._tr_conflictos_hasta = p.t + 2.0
    a = I.arma(p, q)
    cuerpo = a["tipo"] == "cuerpo"
    alcance = float(a["alcance"]) if cuerpo else min(float(a["alcance"]), 30.0)
    d = _dist(q, e)
    mapa = NC.mapa(p, q)
    if not mapa and d > (1.5 if cuerpo else alcance * 0.6):
        antes = q.x, q.y
        p._andar_hacia(q, e.x, e.y, 3.7 if q.tipo == "policia" else 3.3, dt)
        # Las escuadras autónomas no invaden otro barrio durante la persecución.
        guerra = _estado(p).get("mapas", {}).get(p.mundo.id, {}).get("guerra") if getattr(q, "_tr_conflicto", None) else None
        if guerra and p.mundo.barrio(q.x, q.y)["id"] != guerra["barrio"]:
            q.x, q.y = antes
        q.t_paso -= dt
        if q.t_paso <= 0:
            q.t_paso = 0.33
            p.son("paso_npc", xy=(q.x, q.y), ref=3, maxd=30, vol=0.9, tono=0.85)
    q.t_disparo -= dt
    if (not mapa and d > alcance) or q.t_disparo > 0:
        return
    q.t_disparo = (0.45 if a.get("automatica") else max(1.2, a["cadencia"] * 2.5)) + random.uniform(0, 0.6)
    if not I.gastar(p, q, a):
        return
    desgaste = p.sis.desgaste.disparo(a.get("id"), q)
    justicia_npc.registrar(p, q, e, tipo="ataque")
    p.son(a["sonido"], xy=(q.x, q.y), ref=4 if cuerpo else 14, maxd=220, vol=0.9)
    from . import retransmisiones
    retransmisiones.emitir(p, tr("{autor} ataca a {victima}.").format(autor=q.nombre, victima=e.nombre),
                          sonido=a["sonido"], actores=[q.id, e.id])
    if not cuerpo:
        p.susto_por_tiros(q.x, q.y)
    # Es agresión a esta persona, no al jugador: no se llama a marcar_agresor,
    # delito, truco_devolver ni truco_golpe. La policía sí puede defenderse.
    q._tr_conflictos_ataco = True
    q._tr_conflictos_ultimo_tiro = p.t
    if q not in getattr(p, "_tr_conflictos_tiradores", {}):
        p._tr_conflictos_tiradores = getattr(p, "_tr_conflictos_tiradores", {})
        p._tr_conflictos_tiradores[q] = _id(p, "tiroteo")
        _registrar(p, "tiroteo", tr("{autor} abre fuego contra {victima}.").format(autor=q.nombre, victima=e.nombre),
                   q.x, q.y, [q.nombre, e.nombre], autor=q.nombre, victima=e.nombre)
    if NC.ataque(p, q, e, a):
        return
    prob = 0.7 if cuerpo else NE.punteria(p, q, getattr(q, "punteria", G.PUNTERIA)) * (1.0 if mapa else 1.0 - 0.5 * d / max(0.1, alcance))
    if random.random() < prob * necesidades_npc.punteria_total(p, q) + desgaste:
        p.herir_por_otro(e, a["dano"] * (0.5 if cuerpo else 0.6), q)
    elif not cuerpo:
        p.son("bala_silbido", xy=(e.x, e.y), ref=4, maxd=80, vol=0.5)


def persona(p, q, dt):
    if dt <= 0 or not local(p):
        return False
    if justicia_npc.sometido(p, q) or justicia_npc.reformado(p, q):
        return False
    e = objetivo(p, q)
    # Un policía atacado por estos NPC se defiende de su agresor real, incluso
    # si el jugador está más cerca o no tiene estrellas.
    if e is None and q.tipo == "policia" and (activo(p, "enemigos_priorizan_policia") or activo(p, "guerras_entre_bandas")):
        atacantes = [x for x in p.personas if _valido(p, x)
                     and getattr(x, "_tr_conflictos_objetivo", None) is q and _dist(q, x) <= AJ("conflictos_radio")]
        if atacantes:
            e = min(atacantes, key=lambda x: (_dist(q, x), x.id))
    if e is not None:
        combatir(p, q, e, dt)
        return True
    q._tr_conflictos_objetivo = None
    # Las escuadras de una guerra no abandonan su encargo para perseguirte.
    # La gente de calle y los enemigos normales conservan su IA de serie.
    return bool(getattr(q, "_tr_conflicto", None))


def baja(p, q, autor="jugador"):
    if not local(p) or not q.muerto or getattr(q, "_tr_conflictos_baja", False):
        return
    if not (getattr(q, "_tr_conflicto", None) or getattr(q, "_tr_conflictos_objetivo", None)
            or (isinstance(autor, Persona) and getattr(autor, "_tr_conflictos_objetivo", None) is q)):
        return
    q._tr_conflictos_baja = True
    nombre = autor.nombre if isinstance(autor, Persona) else tr("el jugador") if autor == "jugador" else ""
    texto = (tr("{autor} ha abatido a {victima}.").format(autor=nombre, victima=q.nombre) if nombre
             else tr('{nombre} cae al suelo.').format(nombre=q.nombre))
    _registrar(p, "baja", texto,
               q.x, q.y, [nombre, q.nombre] if nombre else [q.nombre], autor=nombre, victima=q.nombre,
               guerra=getattr(q, "_tr_conflicto", ""))
    guardar(p)


def guardar(p):
    """Copia solo los NPC que este módulo creó, antes de cambiar mapa/guardar."""
    runtime = getattr(p, "_tr_conflictos_personas", {})
    for q, ficha in list(runtime.items()):
        if getattr(q, "necesidades_id", None) or getattr(q, "lesion_npc", None) or getattr(q,"equipo_especial",None):
            ficha["cuerpo_npc"] = necesidades_npc.guardar_persona(q)
        ficha.update(x=q.x, y=q.y, salud=max(0.0, q.salud) if not q.muerto else 0.0,
                     muerto=bool(q.muerto), arma=q.arma, espera=max(0.0, q.t_disparo))
        for clave in ("tr_bolsillo", "tr_robo_tomado", "tr_atacante", "agresor", "provocado", "dinero", "atracado", "_atraco_pagado", "_atraco_rechazado"):
            if hasattr(q, clave):
                ficha[clave] = copy.deepcopy(getattr(q, clave))


def _quitar(p):
    guardar(p)
    for q in getattr(p, "_tr_conflictos_personas", {}):
        if q in p.personas:
            p.personas.remove(q)
        if p.objetivo is q:
            p.objetivo = None
    p._tr_conflictos_personas = {}


def _cargar(p, guerra):
    runtime = getattr(p, "_tr_conflictos_personas", {})
    for ficha in guerra["personas"]:
        if ficha.get("muerto") or ficha.get("salud", 0) <= 0 or any(f is ficha for f in runtime.values()):
            continue
        q = Persona("banda", ficha["x"], ficha["y"], ficha["nombre"])
        necesidades_npc.cargar_persona(q, ficha.get("cuerpo_npc"))
        q.banda, q.arma, q.salud = ficha["banda"], ficha["arma"], ficha["salud"]
        q.hostil, q.estado, q.avisado = False, "quieto", True
        q.tag, q._tr_conflicto = "tr_conflicto", guerra["id"]
        q.t_disparo = ficha.get("espera", 1.0)
        q.punteria = ficha.get("punteria", G.PUNTERIA)
        for clave in ("tr_bolsillo", "tr_robo_tomado", "tr_atacante", "agresor", "provocado", "dinero", "atracado", "_atraco_pagado", "_atraco_rechazado"):
            if clave in ficha:
                setattr(q, clave, copy.deepcopy(ficha[clave]))
        p.personas.append(q)
        runtime[q] = ficha
    p._tr_conflictos_personas = runtime


def _sitio(p, b):
    # Una misma acera dentro del barrio: ambas escuadras pueden verse y llegar
    # andando, sin aparecer dentro de un edificio ni exigir que estés cerca.
    for i in range(b["i"][0], b["i"][1] + 1):
        for j in range(b["j"][0], b["j"][1] + 1):
            x, y = i * M.B + M.ACERA - 1, j * M.B + 20
            if p.mundo.transitable(x, y) and p.mundo.barrio(x, y)["id"] == b["id"]:
                return x, y
    return None


def empezar(p, b, atacante=None):
    """Abre una guerra real en un barrio ajeno; útil también desde las pruebas."""
    if not activo(p, "guerras_entre_bandas") or p.mundo.tipo != "ciudad" or b["id"] in p.j.territorios:
        return False
    bandas = [n for n in G.nombres_bandas() if n != getattr(p.j, "banda_nombre", "")]
    defensor = p.banda_de_barrio(b)
    if defensor not in bandas:
        defensor = bandas[0] if bandas else ""
    rivales = [n for n in bandas if n != defensor]
    sitio = _sitio(p, b)
    if not rivales or sitio is None:
        return False
    atacante = atacante if atacante in rivales else random.choice(rivales)
    mapa = _estado(p)["mapas"].setdefault(p.mundo.id, {"espera": AJ("conflictos_inicio")})
    if mapa.get("guerra") or p.guerra:
        return False
    x, y = sitio
    g = dict(id=_id(p, "guerra"), barrio=b["id"], nombre=b["nombre"], mapa=p.mundo.id,
             defensor=defensor, atacante=atacante, x=x, y=y, dia=p.dia, hora=p.reloj, personas=[])
    for lado, banda in enumerate((defensor, atacante)):
        tipos, _ = G.tipos_de_banda(banda)
        for k in range(max(1, min(12, AJ.entero("conflictos_escuadra")))):
            grupo = p._grupo_guerra(tipos[k % len(tipos)] if tipos else "", banda, 1)
            q = p._crear_enemigo(grupo, x, y + lado * 12 + k * 2)
            g["personas"].append(dict(nombre=q.nombre, banda=banda, arma=q.arma,
                                      salud=q.salud, x=q.x, y=q.y, muerto=False,
                                      espera=q.t_disparo, punteria=getattr(q, "punteria", G.PUNTERIA)))
    mapa["guerra"] = g
    texto = tr("{atacante} ataca a {defensor} por el barrio {barrio}.").format(atacante=atacante, defensor=defensor, barrio=b["nombre"])
    _registrar(p, "guerra_bandas", texto, x, y, [atacante, defensor], guerra=g["id"], barrio=b["id"])
    _cargar(p, g)
    return True


def paso(p, dt):
    if dt <= 0:
        return
    delitos_peatones.paso(p, dt)
    p._tr_conflictos_tiradores = {q: ident for q, ident in getattr(p, "_tr_conflictos_tiradores", {}).items()
                                 if _valido(p, q) and p.t - getattr(q, "_tr_conflictos_ultimo_tiro", -99) <= 30}
    habilitado = activo(p, "guerras_entre_bandas")
    if getattr(p, "_tr_conflictos_mapa", None) != p.mundo.id:
        _quitar(p)
        p._tr_conflictos_mapa = p.mundo.id
    if not habilitado:
        _quitar(p)
        return
    guardar(p)
    mapa = _estado(p)["mapas"].setdefault(p.mundo.id, {"espera": AJ("conflictos_inicio")})
    g = mapa.get("guerra")
    if g:
        # Conquista manual o cambio de banda mientras estaba pausada: se
        # cancela sin tocar la propiedad ni usar a los miembros del jugador.
        if g["barrio"] in p.j.territorios or getattr(p.j, "banda_nombre", "") in (g["defensor"], g["atacante"]):
            _quitar(p)
            mapa.pop("guerra", None)
            mapa["espera"] = AJ("conflictos_descanso")
            return
        if p.guerra or p.mision or p.trabajo or p.transicion:
            _quitar(p)                                         # la guerra que inicie el jugador tiene su ciclo propio
            return
        vivos = {b: sum(1 for q in g["personas"] if q["banda"] == b and not q.get("muerto") and q["salud"] > 0)
                 for b in (g["defensor"], g["atacante"])}
        if not all(vivos.values()):
            gana = next((b for b, n in vivos.items() if n), "")
            if gana:
                p.j.barrios_banda[g["barrio"]] = gana
                texto = tr("{banda} gana la guerra y controla {barrio}.").format(banda=gana, barrio=g["nombre"])
            else:
                texto = tr("La guerra de {barrio} termina sin vencedores.").format(barrio=g["nombre"])
            _registrar(p, "territorio", texto, g["x"], g["y"], list(vivos), guerra=g["id"], barrio=g["barrio"], ganador=gana)
            _quitar(p)
            mapa.pop("guerra", None)
            mapa["espera"] = AJ("conflictos_descanso")
        else:
            _cargar(p, g)
        return
    if p.mundo.tipo != "ciudad" or p.guerra or p.mision or p.trabajo or p.transicion:
        return
    mapa["espera"] = max(0.0, mapa.get("espera", AJ("conflictos_inicio")) - dt)
    if mapa["espera"] <= 0:
        candidatos = [b for b in p.mundo.barrios if b["id"] not in p.j.territorios and _sitio(p, b) is not None]
        if candidatos:
            empezar(p, random.choice(candidatos))
        mapa["espera"] = AJ("conflictos_descanso")


def activos(p):
    """Solo enfrentamientos vivos de este mapa; la interfaz decide si corre el tiempo."""
    if not local(p):
        return []
    out = []
    pausado = (p.truco("velocidad_mundo") and _numero(getattr(p.j, "trucos", {}).get("velocidad"), AJ("velocidad_inicial")) <= 0) or bool(p.guerra or p.mision or p.trabajo or p.transicion)
    estado = "pausado" if pausado else "activo"
    if activo(p, "guerras_entre_bandas"):
        g = getattr(p.j, "trucos", {}).get("conflictos", {}).get("mapas", {}).get(p.mundo.id, {}).get("guerra")
        if g and g["barrio"] not in p.j.territorios:
            out.append(dict(id=g["id"], tipo="guerra_bandas", mapa=p.mundo.id, dia=g["dia"], hora=g["hora"],
                            x=g["x"], y=g["y"], actores=[g["atacante"], g["defensor"]], estado=estado,
                            texto=tr("Guerra en curso en {barrio}: {atacante} contra {defensor}.").format(barrio=g["nombre"], atacante=g["atacante"], defensor=g["defensor"])))
    if activo(p, "enemigos_priorizan_policia") or activo(p, "guerras_entre_bandas"):
        for q, ident in getattr(p, "_tr_conflictos_tiradores", {}).items():
            e = getattr(q, "_tr_conflictos_objetivo", None)
            if _valido(p, q) and _valido(p, e) and p.t <= getattr(q, "_tr_conflictos_hasta", -1):
                out.append(dict(id=ident, tipo="tiroteo", mapa=p.mundo.id, dia=p.dia, hora=p.reloj,
                                x=q.x, y=q.y, actores=[q.nombre, e.nombre], actor_ids=[q.id, e.id], estado=estado,
                                texto=tr("{autor} combate con {victima}.").format(autor=q.nombre, victima=e.nombre)))
    return out
