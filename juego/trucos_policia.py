"""Helicópteros armados y agentes rebeldes: sucesos locales, bajas y autores reales."""
import copy
import math
import random

from . import traje_sigilo_estado as TS
from .entidades import Persona
from .i18n import tr
from .trucos_ajustes import AJ
from . import justicia_npc
from . import necesidades_npc, nucleo_estado as NE
from . import trucos_robo
from . import equipo_especial

HELICOPTEROS = "helicopteros_ataque"
REBELDES = "policias_rebeldes"


def habilitado(p, ident):
    return (not p.en_servidor and not p.online_activo() and not p.es_anfitrion()
            and getattr(p.app, "enlace", None) is None and p.truco(ident))


def _numero(x, defecto=0.0):
    try:
        n = float(x)
        return n if math.isfinite(n) else defecto
    except (TypeError, ValueError, OverflowError):
        return defecto


def _entero(x):
    return max(0, int(_numero(x)))


def estado(p, crear=False):
    d = getattr(p.j, "trucos", None) or {}
    e = d.get("policia_rebelde")
    if not isinstance(e, dict):
        if not crear:
            return {}
        e = p.tru()["policia_rebelde"] = {}
    if crear:
        for k in ("bajas", "jugador", "otros", "oleadas", "siguiente_id"):
            e[k] = _entero(e.get(k))
        e["proxima"] = max(1, _entero(e.get("proxima", AJ("policia_rebelde_bajas"))))
        if not isinstance(e.get("agentes"), dict):
            e["agentes"] = {}
        if not isinstance(e.get("eventos"), list):
            e["eventos"] = []
    return e


def eventos(p):
    return list(estado(p).get("eventos", ()))


def activos(p):
    return [q for q in p.personas if not q.muerto and rebelde(p, q)]


def rebelde(p, q):
    if justicia_npc.reformado(p, q):
        return False
    from . import justicia_npc_disciplina
    if justicia_npc_disciplina.rebelde(p, q):
        return True
    ident = getattr(q, "_tr_rebelde_id", None)
    # La baja retira la ficha guardada antes de los demás callbacks del combate.
    # Su identidad real permanece durante esos callbacks, sin resucitar la ficha.
    return bool(ident and habilitado(p, REBELDES) and getattr(q, "_tr_rebelde_activo", False)
                and not getattr(q, "_tr_rebelde_suspendido", False))


def _evento(p, tipo, texto, autor=None, victima=None):
    e = estado(p, True)
    e["eventos"].append({"dia": p.dia, "mapa": p.mundo.id, "tipo": tipo, "texto": texto,
                         "autor": getattr(autor, "nombre", str(autor or "")),
                         "victima": getattr(victima, "nombre", str(victima or ""))})
    del e["eventos"][:-max(1, AJ.entero("noticias_max"))]


def baja(p, q, autor="jugador"):
    """Solo una muerte real de un agente, nunca un daño, una desaparición o un cadáver repetido."""
    if q.tipo != "policia" or not q.muerto or getattr(q, "_tr_policia_baja", False):
        return
    ident = getattr(q, "_tr_rebelde_id", None)
    q._tr_policia_baja = True
    if ident:
        estado(p).get("agentes", {}).pop(ident, None)       # tampoco revive al apagar el truco
    if not habilitado(p, REBELDES) or not (autor == "jugador" or isinstance(autor, Persona)):
        return
    e = estado(p, True)
    e["bajas"] += 1
    e["jugador" if autor == "jugador" else "otros"] += 1
    quien = tr("el jugador") if autor == "jugador" else autor.nombre
    texto = tr("Muere {agente}; responsable: {autor}.").format(agente=q.nombre, autor=quien)
    _evento(p, "baja", texto, quien, q)


def _guardar_agente(p, q, registro):
    if getattr(q, "necesidades_id", None) or getattr(q, "lesion_npc", None) or getattr(q,"equipo_especial",None):
        registro["cuerpo_npc"] = necesidades_npc.guardar_persona(q)
    registro.update(mapa=p.mundo.id, x=_numero(q.x), y=_numero(q.y), salud=max(0.0, _numero(q.salud)),
                    arma=q.arma,
                    robado=bool(getattr(q, "tr_robo_tomado", False)),
                    atacante=bool(getattr(q, "tr_atacante", False) or getattr(q, "agresor", False)),
                    agresor=bool(getattr(q, "agresor", False)), provocado=bool(getattr(q, "provocado", False)),
                    disparo=max(0.0, _numero(q.t_disparo)))
    if hasattr(q, "dinero"):
        registro["dinero"] = _entero(q.dinero)
    bolsillo = getattr(q, "tr_bolsillo", None)
    if isinstance(bolsillo, dict):
        registro["bolsillo"] = copy.deepcopy(bolsillo)


def guardar(p):
    """Antes de guardar o de retirar las personas de un mapa: conserva su identidad y su bolsillo."""
    e = estado(p)
    registros = e.get("agentes", {})
    if not isinstance(registros, dict) or not registros:
        return
    for q in justicia_npc._personas(p):
        ident = getattr(q, "_tr_rebelde_id", None)
        if ident not in registros:
            continue
        if q.muerto:
            registros.pop(ident, None)
        elif isinstance(registros[ident], dict) and not getattr(q, "_tr_rebelde_suspendido", False):
            _guardar_agente(p, q, registros[ident])


def _aplicar(q, registro):
    if not hasattr(q, "_tr_rebelde_original"):
        q._tr_rebelde_original = {k: getattr(q, k, None) for k in ("nombre", "arma", "hostil", "estado", "tag", "agresor", "coche")}
    q.nombre = registro.get("nombre") or tr("Agente rebelde")
    q.arma = registro.get("arma")
    q.hostil, q.activo, q.estado = True, True, "ataca"
    q.agresor = bool(registro.get("agresor", registro.get("atacante")))
    q.provocado = bool(registro.get("provocado", False))
    q.tag, q.coche = "truco_policia", None
    q._tr_rebelde_suspendido = False
    q._tr_rebelde_activo = True


def _suspender(p):
    guardar(p)
    for q in list(p.personas):
        if not getattr(q, "_tr_rebelde_id", None) or getattr(q, "_tr_rebelde_suspendido", False):
            continue
        if getattr(q, "_tr_rebelde_recreado", False):
            p.personas.remove(q)
            if p.objetivo is q:
                p.objetivo = None
        else:
            for k, valor in q._tr_rebelde_original.items():
                setattr(q, k, valor)
            # Lo ya robado no vuelve al bolsillo ni a la mano al quitar el truco.
            if getattr(q, "tr_robo_tomado", False):
                q.arma = None
            q._tr_rebelde_suspendido = True
            q._tr_rebelde_activo = False
            q._tr_conflictos_objetivo = None


def _restaurar(p, ident, r):
    if not isinstance(r, dict) or r.get("mapa") != p.mundo.id or _numero(r.get("salud")) <= 0:
        return
    x, y = _numero(r.get("x")), _numero(r.get("y"))
    if not (0 <= x <= p.mundo.ancho and 0 <= y <= p.mundo.alto):
        return
    q = Persona("policia", x, y, r.get("nombre") or tr("Agente rebelde"))
    necesidades_npc.cargar_persona(q, r.get("cuerpo_npc"))
    q._tr_rebelde_id, q._tr_rebelde_recreado = ident, True
    q.salud, q.t_disparo = _numero(r["salud"]), max(0.0, _numero(r.get("disparo", 1)))
    q.tr_robo_tomado, q.tr_atacante = bool(r.get("robado")), bool(r.get("atacante"))
    if "dinero" in r:
        q.dinero = _entero(r["dinero"])
    if isinstance(r.get("bolsillo"), dict):
        q.tr_bolsillo = copy.deepcopy(r["bolsillo"])
    _aplicar(q, r)
    p.personas.append(q)


def paso(p, dt):
    if dt <= 0:
        return
    if not habilitado(p, REBELDES):
        _suspender(p)
        return
    e = estado(p, True)
    guardar(p)
    vivos = {getattr(q, "_tr_rebelde_id", None): q for q in justicia_npc._personas(p) if not q.muerto}
    for ident, registro in list(e["agentes"].items()):
        if not isinstance(registro, dict) or _numero(registro.get("salud")) <= 0:
            e["agentes"].pop(ident, None)
            continue
        if ident in vivos:
            if getattr(vivos[ident], "_tr_rebelde_suspendido", False):
                _aplicar(vivos[ident], registro)
        else:
            _restaurar(p, ident, registro)
    if e["bajas"] < e["proxima"] or len(e["agentes"]) >= max(1, AJ.entero("policia_rebelde_max")):
        return
    armas = [a for a in AJ.lista("policia_rebelde_armas") if a in p.armas_d and p.armas_d[a].get("tipo") == "fuego"]
    candidatos = [q for q in p.personas if q.tipo == "policia" and not q.muerto and not getattr(q, "_tr_rebelde_id", None)
                  and not getattr(q, "policia_pacifico", False)
                  and getattr(q, "po_id", None) is None and q.tag is None and not getattr(q, "deportivo", False)
                  and not getattr(q, "inofensivo", False)]
    if not armas or not candidatos:
        return
    q = min(candidatos, key=lambda x: x.id)
    e["siguiente_id"] += 1
    ident = str(e["siguiente_id"])
    nombre = tr("{nombre}, agente rebelde").format(nombre=q.nombre)
    registro = {"nombre": nombre, "delitos": 0}
    e["agentes"][ident] = registro
    q._tr_rebelde_id = ident
    trucos_robo._bolsillo(p, q)             # el mismo bolsillo finito, también al guardar antes del primer atraco
    _guardar_agente(p, q, registro)
    registro["arma"] = armas[e["oleadas"] % len(armas)]
    _aplicar(q, registro)
    e["oleadas"] += 1
    e["proxima"] += max(1, AJ.entero("policia_rebelde_bajas")) + e["oleadas"] * max(0, AJ.entero("policia_rebelde_escalada"))
    texto = tr("Tras las bajas policiales, {agente} abandona la disciplina y toma un arma no reglamentaria.").format(agente=q.nombre)
    _evento(p, "rebelion", texto, q)
    p.truco_hecho(texto)


def _vista(p, ax, ay, bx, by):
    pasos = max(1, int(math.hypot(bx - ax, by - ay) / 1.5))
    return all(p.mundo.superficie(ax + (bx - ax) * k / pasos, ay + (by - ay) * k / pasos) not in ("pared", "fuera")
               for k in range(1, pasos))


def _delito(p, q, victima):
    justicia_npc.registrar(p, q, victima, tipo="ataque")
    r = estado(p, True)["agentes"][q._tr_rebelde_id]
    r["delitos"] = _entero(r.get("delitos")) + 1
    if r["delitos"] == 1:
        nombre = tr("el jugador") if victima is p.j else victima.nombre
        texto = tr("{agente} ataca ilegalmente a {victima}. Los agentes leales pueden intervenir.").format(agente=q.nombre, victima=nombre)
        _evento(p, "disparo", texto, q, nombre)
        p.decir(texto)
        from . import trucos_mundo
        trucos_mundo.noticia(p, "noticias_policia_rebelde", agente=q.nombre, victima=nombre)


def persona(p, q, dt):
    if justicia_npc.sometido(p, q) or justicia_npc.reformado(p, q):
        return False
    if dt <= 0 or q.muerto or q.tipo != "policia" or not habilitado(p, REBELDES) or necesidades_npc.oculto(p, q):
        return False
    r = estado(p).get("agentes", {}).get(getattr(q, "_tr_rebelde_id", None))
    radio = max(1.0, AJ("policia_rebelde_radio"))
    if r is not None:
        candidatos = [e for e in p.personas if e is not q and not e.muerto and e.tipo not in ("aliado", "perro", "perro_policia", "jugador")
                      and not NE.unidos(p, q, e) and not rebelde(p, e) and not necesidades_npc.oculto(p, e) and not getattr(e, "inofensivo", False) and not getattr(e, "deportivo", False)
                      and e.tag in (None, "evento") and e.dist(q.x, q.y) <= radio and not TS.activo(p, e) and _vista(p, q.x, q.y, e.x, e.y)]
        px, py = p.pos()
        distancia_j = math.hypot(math.hypot(px - q.x, py - q.y), p.vuelo_alt())
        if (not p.transicion and not p.interior and not NE.unidos(p, q, p.j) and not TS.activo(p) and distancia_j <= radio and _vista(p, q.x, q.y, px, py)):
            candidatos.append(p.j)
        victima = min(candidatos, key=lambda e: distancia_j if e is p.j else e.dist(q.x, q.y), default=None)
    else:
        a_bordo = {id(e) for v in p.vehiculos if not v.muerto for e in getattr(v, "pasajeros", ())}
        candidatos = [e for e in activos(p) if not NE.unidos(p, q, e) and not necesidades_npc.oculto(p, e) and justicia_npc.denunciado(p, e)
                      and id(e) not in a_bordo
                      and e.dist(q.x, q.y) <= radio and not TS.activo(p, e) and _vista(p, q.x, q.y, e.x, e.y)]
        victima = min(candidatos, key=lambda e: e.dist(q.x, q.y), default=None)
    if victima is None:
        q._tr_conflictos_objetivo = None
        return r is not None              # un rebelde no vuelve a detenerte por el camino de los agentes normales
    if equipo_especial.incapacitado(p,q) or not equipo_especial.vision(p,q,victima) or equipo_especial.turno_npc(p,q,dt,victima):
        return True
    q._tr_conflictos_objetivo = victima if victima is not p.j else None
    q._tr_conflictos_hasta = p.t + 2.0
    a = p.armas_d.get(q.arma or "punos", p.armas_d["punos"])
    cuerpo = a["tipo"] == "cuerpo"
    alcance = min(radio, a["alcance"] if cuerpo else min(a["alcance"], 28.0))
    x, y = p.pos() if victima is p.j else (victima.x, victima.y)
    distancia = math.hypot(q.dist(x, y), p.vuelo_alt() if victima is p.j else 0.0)
    if distancia > alcance * .6:
        p._andar_hacia(q, x, y, 3.7, dt)
    q.t_disparo -= dt
    if distancia > alcance or q.t_disparo > 0:
        return True
    q.t_disparo = max(AJ("policia_rebelde_cada"), a["cadencia"])
    if r is not None:
        _delito(p, q, victima)
    if victima is p.j:
        q.tr_atacante = True
        trucos_robo.al_atacar(p, q)          # conserva el arma de este ataque, pero roba antes del daño o del reflejo
    desgaste = p.sis.desgaste.disparo(a.get("id"), q)
    p.son(a["sonido"], xy=(q.x, q.y), ref=4 if cuerpo else 12, maxd=200, vol=.8)
    if victima is not p.j:
        from . import retransmisiones
        retransmisiones.emitir(p, tr("{autor} ataca a {victima}.").format(autor=q.nombre, victima=victima.nombre),
                               sonido=a["sonido"], actores=(q.id, victima.id))
    if not cuerpo:
        p.susto_por_tiros(q.x, q.y)
    if victima is p.j and not cuerpo and p.truco_devolver(q, a):
        return True
    if random.random() >= min(1.0, max(0.0, _numero(a.get("precision", .7)))) * necesidades_npc.punteria_total(p, q) + desgaste:
        return True
    dano = max(0.0, a["dano"] * AJ("policia_rebelde_dano_pct") / 100.0)
    if victima is p.j:
        if p.j.veh is not None:
            p.danar_vehiculo(p.j.veh, dano, responsable=False, autor=q)
        else:
            p.danar_jugador(dano, (q.x, q.y), atacante=q)
    else:
        p.herir_por_otro(victima, dano, q)
    return True


def helicoptero(p, h, dt):
    """Solo el helicóptero policial real que vigila: la prensa y los sanitarios no entran aquí."""
    if dt <= 0 or not habilitado(p, HELICOPTEROS):
        return
    v = h.get("veh")
    if equipo_especial.electronica(p,v) or v is not None and not equipo_especial.vision(p,v,p.j):
        return
    if (h is not p.heli or h.get("estado") != "vigila" or v is None or v.muerto or v is p.j.veh
            or v.ia != "heli_policia" or v not in p.vehiculos or p.transicion or p.interior or p.rendido or p.oculto_del_cielo()):
        return
    from .calle import aj
    distancia = math.hypot(v.dist(*p.pos()), aj("helicoptero_altura") - p.vuelo_alt())
    if distancia > AJ("helicoptero_ataque_alcance"):
        return
    h["tr_disparo"] = _numero(h.get("tr_disparo")) - dt
    if h["tr_disparo"] > 0:
        return
    h["tr_disparo"] = max(.1, AJ("helicoptero_ataque_cada"))
    a = p.armas_d.get("fusil") or p.armas_d.get("pistola")
    if a is None:
        return
    canal = p.son(a["sonido"], xy=(v.x, v.y), ref=20, maxd=300, vol=.8)
    canal.alto = aj("helicoptero_altura")
    if not h.get("tr_disparo_anunciado"):
        h["tr_disparo_anunciado"] = True
        p.decir(tr("El helicóptero de la policía abre fuego. Busca una fachada o entra bajo techo."), True)
    dano = max(0.0, AJ("helicoptero_ataque_dano"))
    trucos_robo.al_atacar_vehiculo(p, v)
    if p.truco("devolver_disparos") and trucos_robo.antes_de_devolver(p, v):
        p.danar_vehiculo(v, dano, arma_jugador=True)
    elif random.random() * 100 < AJ("helicoptero_ataque_precision"):
        if p.j.veh is not None:
            p.danar_vehiculo(p.j.veh, dano, responsable=False, autor=v)
        else:
            p.danar_jugador(dano, (v.x, v.y), atacante=v)
