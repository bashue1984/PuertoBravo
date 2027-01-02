"""Una llamada puede reunir en la calle o en un edificio a dos personas del núcleo local."""
import copy
import math

from . import afinidad_nucleo, ciclo_vida, contactos_vivos, embarque_pasaje, encuentros, equipo_especial, espiritu_estado, movilidad_personal
from . import charla, necesidades_npc as N, nucleo_agenda, nucleo_espiritu as NS, nucleo_estado as NE
from . import posesion_estado, reloj_epocas, seleccion_robo
from .entidades import Persona
from .i18n import tr
from .menus import Menu


def _lugar(p, s):
    """Al usar el teléfono, el mapa exterior está activo aunque el jugador siga en la sala."""
    if (not NE.local(p) or p.transicion or p.j.veh or p.j.salud <= 0 or p.jus_preso()
            or posesion_estado.activa(p) or espiritu_estado.en_espiritu(p)
            or equipo_especial.incapacitado(p, p.j) or movilidad_personal.activo(p) or p.caida):
        return False
    if s is None:
        return p.mundo.tipo in ("ciudad", "pueblo") and p.mundo.transitable(*p.pos())
    return (s in p.app.pila and not getattr(s, "a_bordo", False)
            and p.sis.interiores_fisicos.vigente(s) and s._contexto is None
            and s.l.id != "mf_prision" and s.mundo.transitable(*s.xy))


def _valido(p, m):
    if (not contactos_vivos.disponible_nucleo(p, m) or NE.ficha(p, m["vida"]) is not m
            or any(m.get(k) for k in ("familia", "banda", "prision_id", "muerto"))
            or NE.espiritual(p, m["vida"]) or m["cuerpo"] == NE.identidad(p, p.j)
            or m["vida"].get("epoca_vida", reloj_epocas.epoca(p)) != reloj_epocas.epoca(p)):
        return False
    nid = m.get("necesidades_id")
    if nid is not None and (not isinstance(nid, str) or not nid.isdecimal() or not nid.strip("0")):
        return False
    pid = m.get("social")
    if not pid:
        return bool(nid)
    if not isinstance(pid, str) or pid.startswith(("prision:", "banda_")):
        return False
    registro = p.j.ciclo_vida.get("sociales", {}).get("social:" + pid)
    return (NE.contacto(p, pid) is m and p.persona_social(pid) is not None
            and (registro is None or registro.get("cuerpo", {}).get("id") == m["cuerpo"])
            and pid not in p.j.agresion_social.muertos and not p.sis.agresion_social.le_teme(pid)
            and p.fp_retenido("pareja", pid) is None)


def _coincide(m, datos):
    """Un alias ambiguo impide crear otro peatón, aunque no esté libre el primero."""
    ficha = datos.get("ficha") or {}
    conocido = datos.get("conocido") or {}
    social = conocido.get("datos", {}).get("id") if conocido.get("tipo") == "social" else None
    pid = datos.get("_vida_social_id") or ficha.get("contacto_id") or social
    return (m.get("necesidades_id") and datos.get("necesidades_id") == m["necesidades_id"]
            or (datos.get("ciclo_vida") or {}).get("id") == m["cuerpo"]
            or pid and pid == m.get("social"))


def _apto(p, m, q):
    vida = getattr(q, "ciclo_vida", None) or {}
    f = getattr(q, "ficha", None) or {}
    return (vida.get("id") == m["cuerpo"] and not vida.get("muerto") and not vida.get("desaparecido")
            and m.get("necesidades_id") in (None, getattr(q, "necesidades_id", None))
            and all(pid in (None, m.get("social")) for pid in (getattr(q, "_vida_social_id", None), f.get("contacto_id")))
            and q.tipo in ("civil", "policia", "banda") and q.tag is None and q.activo
            and not q.hostil and q.estado not in ("ataca", "huye", "detenido")
            and not any(getattr(q, k, False) for k in ("veh", "prision_id", "ko", "reducido", "rehen", "inconsciente",
                                                      "dormido", "t_gas", "necesidades_lugar", "_interior_pos_original"))
            and N.humano(q) and not equipo_especial.incapacitado(p, q))


def _visita_libre(visitas, sala, q):
    ruta = visitas.rutas.get(q)
    return bool(sala and ruta and ruta.get("lugar") is sala.l and ruta.get("tiempo", 0) < 100
                and not any(ruta.get(k) for k in ("regreso", "salir", "oficio", "persigue", "viaje", "interrumpida"))
                and visitas._libre(q))


def _libre(p, m, q, sala=None):
    if not _apto(p, m, q):
        return False
    if sala is not None and q in sala.visitantes:
        visitas = p.sis.interiores_fisicos.visitas
        return (visitas.en_cita(sala, q) and N._libre(p, q)
                or getattr(q, "_visita_local", None) == "dentro" and _visita_libre(visitas, sala, q))
    return N.disponible_para_servicio(p, q)


def _pasajero(p, m):
    """Algunos viajes terminaron sin conservar el peatón. No se sortea otra ficha."""
    perfil = m.get("perfil_llamada") or m.get("perfil_boda")
    if (not isinstance(perfil, dict) or not perfil or not m.get("genero") or not m.get("necesidades_id")
            or m.get("perfil_llamada") and m.get("cuerpo_llamada") != m["cuerpo"]
            or perfil.get("contacto_id") not in (None, m.get("social"))
            or m["id"] != m["cuerpo"] or m.get("cuerpos")
            or ":" in m["cuerpo"] and m["cuerpo"] != "social:" + str(m.get("social"))
            or not ciclo_vida.adulto(p, m["vida"])):
        return None
    q = Persona("civil", *p.pos(), m["nombre"])
    q.necesidades_id, q.ciclo_vida, q.genero = m["necesidades_id"], m["vida"], m["genero"]
    q.ficha = copy.deepcopy(perfil)
    q.ficha.update(nombre=m["nombre"], genero=q.genero, presentado=True, edad=int(ciclo_vida.edad(p, q.ciclo_vida)))
    if m.get("social"):
        q._vida_social_id = q.ficha["contacto_id"] = m["social"]
    return q


def _social(p, m):
    """El alta desde Vida social conserva la identidad civil, aun sin un primer paseo."""
    pid = m.get("social")
    if (not pid or m["cuerpo"] != "social:" + pid or m.get("necesidades_id")
            or not ciclo_vida.adulto(p, m["vida"]) or not p.vida_sentimental()):
        return None
    pers = p.persona_social(pid)
    gente = p.sis.gente_conocida
    if (not pers or not gente._libre(pid, pers) or gente.q is not None and gente.q in p.personas
            or p.j.relaciones.get(pid, {}).get("sep")):
        return None
    q = Persona("civil", *p.pos(), m["nombre"])
    q.ciclo_vida, q._vida_social_id = m["vida"], pid
    q.ficha = copy.deepcopy(pers)
    return q


def _ocupado(p, pid):
    chofer = getattr(p, "chofer", None) or {}
    return (pid in (chofer.get("conocido"), chofer.get("pareja"))
            or p.acompanante and p.acompanante.get("pid") == pid or encuentros.quedada_en_curso(p, pid) is not None)


def _camino(m):
    return tr("{n} ya está de camino y sabe dónde estás.").format(n=m["nombre"])


def aviso_social(p, m, sala=None):
    """Un chófer, un paseo y una quedada tienen su propio viaje y su propia llegada."""
    pid = m.get("social")
    a, c = p.acompanante, getattr(p, "chofer", None) or {}
    if pid and a and a.get("pid") == pid:
        if sala is None and "x" in a and "y" in a and math.dist((a["x"], a["y"]), p.pos()) >= charla.AL_LADO_HABLAR:
            return _camino(m)
        return tr("Ya vais juntos. Seguid paseando.")
    if pid and pid in (c.get("conocido"), c.get("pareja")):
        if c.get("pareja") and not any(q.get("con") == pid and q.get("lugar") == c.get("lugar")
                                       for q in encuentros.quedadas(p)):
            return
        v = c.get("veh")
        if v is not None and (v not in p.vehiculos or v.muerto):
            return
        if c.get("estado") == "espera" and N._num(c.get("a_pie", c.get("t"))) > 0:
            return _camino(m)
        if v is not None and c.get("estado") == "viene" and p.t <= c.get("t_limite", p.t):
            return _camino(m)
        if v is not None and c.get("estado") == "aqui":
            return m["nombre"] + " " + tr("te espera con el vehículo") + "."
        return
    plan = encuentros.quedada_en_curso(p, pid) if pid else None
    if not plan:
        # Para los conocidos de la calle nunca basta con que coincida el nombre.
        plan = next((q for q in encuentros.quedadas(p) if q.get("vida_id") == m["cuerpo"]
                     and q["con"].startswith("c:") and encuentros.quedada_en_curso(p, q["con"]) is q
                     and contactos_vivos.del_nucleo(p, encuentros._contacto_quedada(p, q)) is m), None)
    if (plan and plan.get("estado") == "pendiente" and not plan.get("nucleo_pendiente")
            and not encuentros._baja_quedada(p, plan) and nucleo_agenda.disponible(p, plan["con"], plan)):
        aqui = sala.l if sala else p.lugar_cercano(16)
        if aqui is not None and aqui.id == plan["lugar"]:
            return _camino(m)


def _acercandose(p, m, sala):
    """No interrumpir al acompañante que sigue al jugador ni al visitante que ya va a esa puerta."""
    actores = [q for q in p.personas if _coincide(m, vars(q))]
    if len(actores) != 1:
        return None, None
    q = actores[0]
    visitas = p.sis.interiores_fisicos.visitas
    if (not _apto(p, m, q) or not visitas._autonomo(q) or getattr(q, "mapa", None) not in (None, p.mundo.id)
            or NE.ficha(p, q) is not m):
        return None, None
    if (sala is None and q.estado == "sigue" and not getattr(q, "_visita_local", None)
            and N._num(getattr(q, "sigue_hasta", None)) > p.t and q.dist(*p.pos()) <= 45):
        if q.dist(*p.pos()) < charla.AL_LADO_HABLAR:
            seleccion_robo.anotar(p, q, "tab")
            return q, None
        return None, _camino(m)
    if (getattr(q, "_visita_local", None) == "camino" and _visita_libre(visitas, sala, q)
            and visitas._abierto(sala.l)):
        return None, _camino(m)
    return None, None


def _reunir(p, m, sala=None, *, seleccionar=True):
    if m.get("social") and _ocupado(p, m["social"]):
        return None
    actores = [q for q in p.personas if _coincide(m, vars(q))]
    if any(_coincide(m, vars(q)) for q in embarque_pasaje.a_bordo(p)):
        return None
    filas = NS._filas(p, m)
    mapas = N._estado(p)["mapas"]
    for grupo in mapas.values():
        if any(_coincide(m, f["cuerpo"]) and not any(f is guardada for _, guardada in filas)
               for f in grupo if isinstance(f, dict) and isinstance(f.get("cuerpo"), dict)):
            return None
    if len(actores) > 1 or len(filas) > 1 or actores and filas and filas[0][0] != p.mundo.id:
        return None
    if actores:
        q = actores[0]
    elif filas:
        mapa, fila = filas[0]
        grupo = mapas.get(mapa, ())
        if (mapa not in p.mapas or not any(f is fila for f in grupo) or fila.get("muerto") or fila.get("tag") is not None
                or fila.get("tipo") not in ("civil", "policia", "banda") or N._num(fila.get("salud")) <= 0
                or fila["cuerpo"]["ciclo_vida"].get("muerto") or fila["cuerpo"]["ciclo_vida"].get("desaparecido")
                or reloj_epocas.epoca(p, mapa) != reloj_epocas.epoca(p) or not NS.instantanea(p, copy.deepcopy(fila))):
            return None
        q = Persona(fila["tipo"], *p.pos(), m["nombre"])
        for k in N._BASE:
            if k in fila:
                setattr(q, k, copy.deepcopy(fila[k]))
        N.cargar_persona(q, fila["cuerpo"])
    elif not m.get("necesidades_id"):
        q = _social(p, m)
    else:
        q = _pasajero(p, m)
    if q is None:
        return None
    NE.calmar(p, q)
    if not _libre(p, m, q, sala):
        return None
    if not actores and filas:
        grupo.remove(fila)
    q.x, q.y = p.pos()
    q.mapa = p.mundo.id
    q.bloque, q.estado, q.ciclo_vida = None, "quieto", m["vida"]
    afinidad_nucleo.recuperar(p, q)
    N._preparar(p, q)
    if not m.get("necesidades_id"):
        m["necesidades_id"] = q.necesidades_id
        if not actores:
            pid = m["social"]
            pers = p.persona_social(pid)
            p.sis.gente_conocida.poner(q, "s:" + pid, "social", pers)
            q.ficha.update(contacto_id=pid, disponible=pers.get("disponible", False))
    if not actores:
        p.personas.append(q)
    if sala is not None:
        p.sis.interiores_fisicos.visitas.recibir_cita(sala, q)
    if not seleccionar:
        return q
    if sala is None:
        seleccion_robo.anotar(p, q, "tab")
    else:
        sala.cancelar_destino()
        with sala.contexto():
            seleccion_robo.anotar(p, q, "tab")
            p.objetivo = None
    return q


def solicitar(p, m, padre):
    """Solo se cierran los menús de una llamada vigente, nunca un viaje ni una escena."""
    app = p.app
    if not app.pila or app.pila[-1] is not padre or p not in app.pila or app.partida is not p:
        return
    sala = getattr(p, "_combate_interior", None)
    if p.jus_preso() or getattr(getattr(sala, "l", None), "id", None) == "mf_prision":
        return app.decir(tr("Para una cita en persona, espera a salir de prisión."), True)
    if getattr(sala, "a_bordo", False) or any(getattr(t, "_titular_pasaje", None) is p.j for t in app.pila):
        return app.decir(tr("Para una cita en persona, espera a que termine el viaje."), True)
    if not _lugar(p, sala):
        return app.decir(tr("Para quedar, llama a pie desde la calle o el interior de un edificio."), True)
    menus = app.pila[app.pila.index(sala if sala is not None else p) + 1:]
    if not menus or any(not isinstance(t, Menu) for t in menus):
        return app.decir(tr("Esta persona no puede reunirse contigo ahora."), True)
    valido = _valido(p, m)
    if valido and (aviso := aviso_social(p, m, sala)):
        return app.decir(aviso, True)
    q = _reunir(p, m, sala) if valido else None
    if valido and q is None:
        q, aviso = _acercandose(p, m, sala)
        if aviso:
            return app.decir(aviso, True)
    if q is None:
        mensaje = tr("Esta persona no puede reunirse contigo ahora.")
        if valido and m.get("social"):
            mensaje += " " + encuentros.donde_txt(p, p.persona_social(m["social"]))
        return app.decir(mensaje, True)
    if all(menu.escapable and menu.al_cerrar is None for menu in menus):
        for menu in reversed(menus):
            if not app.pila or app.pila[-1] is not menu:
                break
            app.cerrar(menu)
    p.son("paso_npc", xy=sala.xy if sala is not None else p.pos(), vol=.6)
    app.decir(tr("{n} está a tu lado. Pulsa J para hablar cara a cara.").format(n=m["nombre"]), True)
