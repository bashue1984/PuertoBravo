"""El sueño que se juega en el mundo (suenos_noche.py): una partida aparte, copia de la tuya con lo del sueño.

Al empezar se hace una foto de la partida de verdad (Partida.a_dict) y, de una copia, se arma la del sueño: otra
localidad y otro sitio, la hora, la lluvia, un vehículo, un arma, la policía detrás, gente que viene a por ti, un salto en
paracaídas, piernas de plomo o dinero que cae del cielo. Se empieza esa partida como al cambiar de protagonista
(App.empezar_partida, sin avisar), y se juega libre. Al despertar se vuelve a empezar la partida de verdad con la foto
tal cual, y solo se le añade lo que se apunta del sueño (j.suenos_noche). Lo que se pierde es lo mismo que al cargar una
partida guardada al dormirte: la gente de la calle de ese momento y los ruidos de ambiente que iban sonando.

Lo que acabaría la partida (morir, la detención, una sobredosis, una misión fallida) acaba el sueño: lo interceptan
policia_golpes, adultos y misiones con p.sis.suenos_noche.interceptar. Guardar soñando guarda la partida de verdad
(menus_partidas.escribir_ranura y recuperado.guardar, con real_para_guardar), y el guardado automático no hace nada.

Nunca se cambia de partida dentro de Partida.actualizar: despertar() deja la partida del sueño en transición y apunta
una TareaDespertar en app.tareas_fondo, que hace el cambio en el fotograma siguiente.

El estado del sueño en curso vive en app.sueno_mundo, porque pasa de una partida a otra: la foto de la de verdad, la
ficha del sueño, sus huecos, los segundos que lleva y lo que ya ha pasado.
"""
import copy
import json
import random
import time

from . import registro
from . import suenos_noche as SN
from .acrobacias import AJP
from .i18n import tr
from .menus import Menu


def puede(p):
    """¿Se puede soñar en el mundo ahora? Solo sin conexión, sin nada en curso y en la calle, en tierra y en el presente."""
    app = p.app
    if getattr(p, "en_servidor", False) or p.online_activo():
        return False
    if p.mision or p.trabajo or getattr(p, "golpe", None) or getattr(p, "guerra", None):
        return False
    if p.acompanante or getattr(p, "chofer", None):
        return False
    if p.caida or p.pesca or p.nadando or p.j.estrellas or p.j.puntos_busqueda > 0 or p.jus_preso():
        return False
    if p.mundo.tipo in ("mar", "recinto") or getattr(p.mundo, "epoca", None):
        return False
    return all(x is p or type(x) is Menu for x in app.pila)          # un viaje por carretera, un juego de mesa...: se perderían


def _localidades(p):
    return [m for m in p.mapas.values() if getattr(m, "tipo", "") in ("ciudad", "pueblo") and not getattr(m, "epoca", None)]


def dict_del_sueno(real, ficha, p, rng=random):
    """La partida del sueño: una copia de la de verdad con la localidad, el sitio, la hora, el tiempo, el vehículo y el
    arma del sueño, sin buscarte nadie, sin nada encima y con las necesidades a cero."""
    m = ficha.get("mundo") or {}
    d = copy.deepcopy(real)
    j = d["jugador"]
    mapa = p.mapas.get(m.get("mapa")) if m.get("mapa") else None
    if mapa is None:
        locs = _localidades(p)
        mapa = rng.choice(locs) if locs else p.mundo
    sitios = [l for l in mapa.lugares.values() if not m.get("lugar_tipo") or l.tipo == m["lugar_tipo"]] or list(mapa.lugares.values())
    if sitios:
        l = rng.choice(sorted(sitios, key=lambda x: x.id))
        j["x"], j["y"] = l.x + rng.uniform(-6, 6), l.y + rng.uniform(-6, 6)
    else:
        j["x"], j["y"] = mapa.ancho / 2, mapa.alto / 2
    j["mapa"] = mapa.id
    if m.get("hora") not in (None, ""):
        d["reloj"] = (float(SN._n(m["hora"], 12)) % 24) * 60.0
    if m.get("lluvia") is not None:
        d["lluvia"] = bool(m["lluvia"])
    j["puntos_busqueda"] = 0.0
    j["efectos"] = []
    for k in ("hambre", "sed", "sueno", "suciedad"):
        j[k] = 0.0
    j["salud"] = j.get("salud_max", 100.0)
    if isinstance(j.get("quedadas"), list):
        j["quedadas"] = []                                       # en el sueño no te espera nadie
    if m.get("arma"):
        balas = int(SN._n(m.get("balas"), 30))
        armas = dict(j.get("armas") or {})
        armas[m["arma"]] = {"cargador": balas, "reserva": balas * 3}
        j["armas"], j["arma"] = armas, m["arma"]
    d.pop("veh", None)
    d.pop("veh_fuera", None)
    if m.get("vehiculo") and m.get("en_vehiculo"):
        d["veh"] = {"modelo": m["vehiculo"], "salud": 100.0, "nombre": "", "rumbo": 0.0, "mejoras": {}}
    d["protagonistas"] = []
    d["lugar"] = ""
    d["momento"] = time.time()
    return d


def entrar(sis, ficha, ctx, rng=random):
    """Empieza el sueño en una partida aparte. Devuelve True si ha empezado; si no, se cuenta como escena."""
    p = sis.p
    app = p.app
    real = json.loads(json.dumps(p.a_dict()))
    est = {"real": real, "ficha": ficha, "ctx": ctx, "t": 0.0, "giros": 0, "corte_mirado": False, "partida": None,
           "despertando": False, "entrando": True, "bucle": None, "t_tele": 0.0, "t_giro": 0.0, "fin_en": None, "fin": "suave",
           "habia": {}, "aviso_paracaidas": False, "poblacion_espera": p.t_poblar,
           "guardar": {"ranura": getattr(p, "ranura", None), "id_partida": getattr(p, "id_partida", None),
                       "opciones_guardadas": getattr(p, "opciones_guardadas", None)}}
    app.sueno_mundo = est
    app.son("sueno_entrar")
    app.empezar_partida(dict_del_sueno(real, ficha, p, rng), avisar=False)
    np_ = app.partida
    est["entrando"] = False
    if np_ is None or np_ is p:
        app.sueno_mundo = None
        registro.aviso("suenos", "No se pudo empezar el sueño en el mundo")
        return False
    est["partida"] = np_
    for k, v in est["guardar"].items():
        setattr(np_, k, v)
    arrancar(np_, ficha, est, rng)
    return True


def arrancar(np_, ficha, est, rng=random):
    """Lo que pasa al empezar el sueño: la policía, la gente que viene a por ti, el paracaídas, el dinero..."""
    m = ficha.get("mundo") or {}
    app = np_.app
    ctx = est["ctx"]
    est["segundos"] = min(SN._n(m.get("segundos"), SN.AJ("max_segundos_mundo")) or SN.AJ("max_segundos_mundo"), SN.AJ("max_segundos_mundo"))
    est["bucle"] = app.mez.sonar(SN.BUCLE_TONO.get(ficha.get("tono"), "amb_sueno"), cat="interfaz", vol=0.18, bucle=True) \
        if SN.BUCLE_TONO.get(ficha.get("tono")) in app.mez.sonidos else None
    if m.get("vehiculo") and not m.get("en_vehiculo"):
        x, y = np_._punto_cercano(4, 9) or np_.pos()
        np_.crear_vehiculo(m["vehiculo"], x, y, 0)
    if int(SN._n(m.get("busqueda"), 0)) > 0:
        np_.poner_busqueda(int(SN._n(m["busqueda"], 1)))
    n = int(SN._n(m.get("enemigos"), 0))
    for _ in range(n):
        x, y = np_._punto_cercano(14, 30) or np_.mundo.punto_libre(np_.j.x + rng.uniform(-20, 20), np_.j.y + rng.uniform(-20, 20))
        e = np_._crear_enemigo({"tipo": SN.huecos(m.get("enemigo_nombre") or tr("Alguien del sueño"), ctx),
                                "arma": m.get("enemigo_arma") or "pistola", "salud": SN._n(m.get("enemigo_salud"), 60)}, x, y)
        e.tag = "sueno"
        e.agresor = True
        np_.personas.append(e)
    est["habia"]["enemigos"] = n
    if m.get("efecto") == "lento":
        np_.j.efectos.append({"id": "sueno", "t": 99999.0, "total": 99999.0, "fase": "pico", "velocidad": 0.45, "tono": 0.03})
    if SN._n(m.get("paracaidas_altura"), 0) > 0:
        np_.j.paracaidas = int(SN._n(getattr(np_.j, "paracaidas", 0), 0)) + 1
        np_.empezar_caida(SN._n(m["paracaidas_altura"], AJP("alt_aparato")), "sueno")
        est["habia"]["caida"] = True
    if SN._n(m.get("dinero"), 0) > 0:
        np_.dar_dinero(int(SN._n(m["dinero"], 0)), tr("Billetes que caen del cielo"))
    texto = SN.AJ.frase("frases_empieza") + " " + SN.huecos(m.get("texto") or ficha.get("resumen") or "", ctx)
    texto += " " + np_.sis.suenos_noche.objetivo_txt() + " " + tr("Escape abre la pausa, con Despertar ahora.")
    np_.decir(texto.strip(), True)


def vigilar(np_, est, dt, rng=random):
    """Cada vuelta del reloj de la partida del sueño: el tiempo que dura, los cortes, los giros, el paracaídas que no se
    abre y los finales (escapar de la policía, acabar con quien venía a por ti, tomar tierra)."""
    if est["despertando"]:
        return
    sis = np_.sis.suenos_noche
    ficha = est["ficha"]
    m = ficha.get("mundo") or {}
    est["t"] += dt
    t = est["t"]
    if t >= est.get("segundos", SN.AJ("max_segundos_mundo")):
        return despertar(np_, m.get("final_tiempo") or "suave", "tiempo")
    if not est["corte_mirado"] and t >= est.get("segundos", 1) * SN.AJ("corte_min_pct") / 100.0:
        est["corte_mirado"] = True
        if rng.uniform(0, 100) < sis.corte_pct():
            return despertar(np_, "corte", "corte")
    est["t_giro"] += dt
    if est["t_giro"] >= SN.AJ("giro_cada") and est["giros"] < SN.AJ.entero("giros_max"):
        est["t_giro"] = 0.0
        g = sis.giro(rng)
        if g is not None:
            est["giros"] += 1
            girar(np_, est, g, rng)
    cada = SN._n(m.get("teletransporte"), 0)
    if cada > 0 and np_.j.veh is None and not np_.caida:
        est["t_tele"] += dt
        if est["t_tele"] >= cada:
            est["t_tele"] = 0.0
            girar(np_, est, {"texto": tr("Parpadeas y ya no estás donde estabas: ahora estás en {lugar}."), "accion": "teletransporte"}, rng)
    c = np_.caida
    if c is not None:
        if m.get("paracaidas_falla") and c["abierto"]:
            c["abierto"], c["vz"] = False, 50.0
            if np_._canal_caida is not None:
                np_._canal_caida.parar()
            np_._canal_caida = np_.son("viento_caida", bucle=True, vol=0.8, cat="ambiente")
            if not est["aviso_paracaidas"]:
                est["aviso_paracaidas"] = True
                np_.decir(tr("Tiras de la anilla y no pasa nada. Otra vez. Nada: el paracaídas no se abre."), True)
        if m.get("paracaidas_falla") and c["alt"] <= 60:
            return despertar(np_, "muerte", "caida")
    elif est["habia"].get("caida") and est["fin_en"] is None:
        est["fin_en"], est["fin"] = t + 3.0, "suave"            # has tomado tierra
    if int(SN._n(m.get("busqueda"), 0)) > 0:
        if np_.j.estrellas > 0:
            est["habia"]["estrellas"] = True
        elif est["habia"].get("estrellas") and np_.j.puntos_busqueda <= 0 and est["fin_en"] is None:
            est["fin_en"], est["fin"] = t + 3.0, "suave"        # les has despistado
    if est["habia"].get("enemigos") and est["fin_en"] is None:
        if not any(q.tag == "sueno" and not q.muerto for q in np_.personas):
            est["fin_en"], est["fin"] = t + 3.0, "suave"
    if est["fin_en"] is not None and t >= est["fin_en"]:
        despertar(np_, est["fin"], "hecho")


def girar(np_, est, g, rng=random):
    """Un giro sin lógica en mitad del sueño, con lo que hace: otro sitio, la noche, la lluvia, un coche, dinero, la
    policía o piernas de plomo."""
    ctx = dict(est["ctx"])
    accion = g.get("accion") or ""
    if accion == "teletransporte" and np_.j.veh is None:
        sitios = sorted(np_.mundo.lugares.values(), key=lambda x: x.id)
        if sitios:
            l = rng.choice(sitios)
            np_.teletransportar(*np_.mundo.punto_libre(l.x + rng.uniform(-5, 5), l.y + rng.uniform(-5, 5)))
            ctx["lugar"] = l.nombre
    elif accion == "noche":
        np_.reloj = 3 * 60.0
    elif accion == "lluvia":
        np_.lluvia = True
    elif accion == "vehiculo":
        x, y = np_._punto_cercano(3, 8) or np_.pos()
        np_.crear_vehiculo(rng.choice(sorted(np_.modelos)), x, y, 0)
    elif accion == "dinero":
        np_.dar_dinero(rng.randint(100, 900))
    elif accion == "policia":
        np_.poner_busqueda(1)
    elif accion == "piernas":
        np_.j.efectos.append({"id": "sueno", "t": 60.0, "total": 60.0, "fase": "pico", "velocidad": 0.45, "tono": 0.03})
    sonido = g.get("sonido") or "sueno_giro"
    if sonido in np_.mez.sonidos:
        np_.app.mez.sonar(sonido, cat="interfaz", vol=0.8)
    np_.decir(np_.sis.suenos_noche.texto_giro(g, ctx), True)


def despertar(np_, final, motivo=""):
    """Acaba el sueño en el mundo: deja la partida del sueño quieta y apunta el cambio a la de verdad para el fotograma
    siguiente."""
    app = np_.app
    est = getattr(app, "sueno_mundo", None)
    if est is None or est["despertando"] or est.get("partida") is not np_:
        return
    est["despertando"] = True
    est["final"] = np_.sis.suenos_noche.final_de(final)
    if est["final"] == "ruido":
        est["ctx"]["_ruido"] = np_.sis.suenos_noche.ruido(est["ctx"].get("donde") or "casa")
    np_.transicion = True
    if est.get("bucle") is not None:
        est["bucle"].parar()
        est["bucle"] = None
    app.son(SN.SONIDO_FINAL.get(est["final"], "sueno_salir"))
    registro.info("suenos", "Se acaba el sueño en el mundo", final=est["final"], motivo=motivo)
    if not hasattr(app, "tareas_fondo"):
        app.tareas_fondo = []
    app.tareas_fondo.append(TareaDespertar(app))


def _distinto(real, ahora):
    """Las claves del jugador que han cambiado entre la foto de la partida de verdad y la de vuelta (sin las del sueño)."""
    a, b = real.get("jugador") or {}, ahora.get("jugador") or {}
    claves = {"dinero", "banco", "salud", "puntos_busqueda", "relaciones", "propiedades", "armas", "stats", "animo", "reputacion"}
    out = sorted(k for k in claves if json.dumps(a.get(k), sort_keys=True, default=str) != json.dumps(b.get(k), sort_keys=True, default=str))
    for k in ("dia", "completadas"):
        if json.dumps(real.get(k), default=str) != json.dumps(ahora.get(k), default=str):
            out.append(k)
    return out


class TareaDespertar:
    """Vuelve a la partida de verdad, tal como estaba al dormirte (app.tareas_fondo)."""

    def __init__(self, app):
        self.app = app

    def paso_fondo(self):
        app = self.app
        est = getattr(app, "sueno_mundo", None)
        if est is None:
            return True
        np_ = est["partida"]
        app.sueno_mundo = None
        if app.partida is not np_:
            return True                                           # mientras tanto se ha cargado otra partida
        real = est["real"]
        real["momento"] = time.time()                             # sin «mientras no estabas»: no te has ido a ninguna parte
        for k, v in np_.j.a_dict().items():
            if k.startswith("sno_"):
                real["jugador"][k] = v
        app.empezar_partida(copy.deepcopy(real), avisar=False)
        rp = app.partida
        if rp is None or rp is np_:
            registro.aviso("suenos", "No se pudo volver a la partida de verdad tras el sueño")
            return True
        rp.t_poblar = est.get("poblacion_espera", rp.t_poblar)
        for k in ("ranura", "id_partida", "opciones_guardadas"):
            v = getattr(np_, k, None)
            if v is not None:
                setattr(rp, k, v)                                 # lo guardado soñando fue la partida de verdad: su ranura vale
        distinto = _distinto(real, json.loads(json.dumps(rp.a_dict(), default=str)))
        if distinto:
            registro.aviso("suenos", "Al despertar, la partida no es igual que al dormir: " + ", ".join(distinto))
        rp.sis.suenos_noche.contar_despertar(est["ficha"], est["final"], est["ctx"], sonido=False)
        return True


def limpiar_abandonado(app):
    """Si se ha cargado otra partida en pleno sueño, el sueño se olvida y su fondo se calla."""
    est = getattr(app, "sueno_mundo", None)
    if est is None or est.get("entrando") or est.get("despertando"):
        return
    if est.get("partida") is not None and est["partida"] is app.partida:
        return
    if est.get("bucle") is not None:
        est["bucle"].parar()
    app.sueno_mundo = None

