"""Fallos del foro tras la 1.8.1 (versión 1.8.2)."""
import math
import random

import pygame
import pytest
from ayudas.menus import textos_del_menu


def _al_volante(p, modelo):
    j = p.j
    v = p.crear_vehiculo(modelo, j.x, j.y, 0, None)
    p._subir(v, False, callar=True)
    return v


def _piloto(p):
    p.cfg["conduccion"] = "asistida"
    p.cfg["piloto_gps"] = True
    p.cfg["sucesos"] = False


# ------------------------------------------------------------------------ 1. el piloto en los trabajos
@pytest.mark.parametrize("modelo,stat", [("taxi", "carreras_taxi"), ("ambulancia", None)])
def test_trabajo_con_el_piloto_llega_y_cobra(robot, modelo, stat):
    random.seed(5)
    p = robot.nueva_partida()
    _piloto(p)
    v = _al_volante(p, modelo)
    robot.frames(10)
    robot.tecla(pygame.K_j)
    t = p.trabajo
    assert t and t["tipo"] == modelo
    dinero = p.j.dinero
    tiempo = 0.0
    for _ in range(600):                                             # hasta cinco minutos de juego, sin tocar otra tecla
        robot.frames(15)
        tiempo += 0.5
        if (t.get("pedida") and t.get("camilla") is None) or t.get("camilla") == "lista":
            robot.tecla(pygame.K_x)                                  # la camilla de la ambulancia, con la X (1.8.3)
        if t["hechas"] >= 1:
            break
    l = t["lugar"]
    assert t["hechas"] >= 1, f"fase {t.get('fase')} a {math.hypot(l.x - v.x, l.y - v.y):.0f} m, vel {v.vel:.1f}: {robot.dicho()[-500:]}"
    assert tiempo > 20 and p.j.dinero > dinero and "El piloto se para aquí" not in robot.dicho()
    if stat:
        assert p.j.stats[stat] == 1


def test_trabajo_con_el_piloto_y_la_opcion_apagada_espera_a_la_y(robot):
    random.seed(5)
    p = robot.nueva_partida()
    _piloto(p)
    p.cfg["piloto_trabajos"] = False
    v = _al_volante(p, "taxi")
    robot.frames(10)
    robot.tecla(pygame.K_j)
    t = p.trabajo
    for _ in range(300):
        robot.frames(15)
        if t["fase"] == "llevar":
            break
    assert t["fase"] == "llevar"
    robot.frames(60)
    assert p.piloto_en_pausa and "El piloto se para aquí" in robot.dicho() and abs(v.vel) < 0.5
    robot.tecla(pygame.K_y)                                          # con la Y sigue
    assert not p.piloto_en_pausa and p.piloto_completo()


# ------------------------------------------------------------------------ 2. Rocaviva: el sigilo y la carrera
def _al_paso(robot, p, ident, tipo):
    m = next(x for x in p.datos["misiones"] if x["id"] == ident)
    l = p.lugares[m["lugar"]]
    p.cambiar_mapa(l.mapa, l.x, l.y)
    p.cfg["sucesos"] = False
    p.iniciar_mision(m)
    robot.saltar_dialogos()
    for _ in range(10):
        paso = m["pasos"][p.mision["paso"]]
        if paso["tipo"] == tipo:
            break
        p.j.agachado = True
        p._siguiente_paso()
        robot.saltar_dialogos()
    return m, paso


@pytest.mark.parametrize("ident", ["ro1", "rv11", "rv05", "eo3", "n04", "nd04", "nd11", "n2b06"])
def test_sigilo_se_completa_agachado_siguiendo_el_gps(robot, ident):
    """Desde lejos, agachado y siguiendo el GPS a paso de agachado, sin trucos: se llega sin que te oigan."""
    random.seed(3)
    p = robot.nueva_partida()
    m, paso = _al_paso(robot, p, ident, "sigilo")
    l = p.lugares[paso["lugar"]]
    if l.mapa != p.mundo.id:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    ms = p.mision
    k = m["pasos"].index(paso)
    ux, uy = p.sigilo_entrada(l)
    sx, sy = p.mundo.punto_libre(l.x + ux * 70 + uy * 30, l.y + uy * 70 - ux * 30)     # lejos y de lado
    p.teletransportar(sx, sy)
    p.j.agachado = True
    robot.frames(2)
    p.repetir_gps()
    assert p.gps and "entrada sin vigilantes" in p.gps["nombre"]
    assert all(math.hypot(g["x0"] - l.x, g["y0"] - l.y) >= 6 for g in ms["guardias"])      # ninguno en la puerta
    destino, ruta = None, []
    for _ in range(30 * 200):
        if p.mision is not ms or ms["paso"] != k:
            break
        x, y = p.pos()
        if p.gps and p.gps["dest"] != destino:
            destino = p.gps["dest"]
            ruta = [tuple(q) for q in p.gps.get("ruta") or []] + [destino]
        if ruta:
            tx, ty = ruta[0]
            dd = math.hypot(tx - x, ty - y)
            if dd < 0.1:
                ruta.pop(0)
            else:
                st = min(dd, 1.3 / 30)
                p.j.x += (tx - x) / dd * st
                p.j.y += (ty - y) / dd * st
        robot.frames(1)
    assert p.mision is ms and ms["paso"] > k, robot.dicho()[-400:]
    assert "Estás en la entrada sin vigilantes" in robot.dicho() or "entrada sin vigilantes" in " ".join(robot.app.voz.registro)


def test_sigilo_quieto_y_agachado_el_vigilante_se_da_la_vuelta(robot):
    p = robot.nueva_partida()
    m, paso = _al_paso(robot, p, "ro1", "sigilo")
    l = p.lugares[paso["lugar"]]
    ms = p.mision
    g = ms["guardias"][0]
    import math as _m
    # en mitad de su ronda, agachado y quieto: viene hacia ti, se para a escuchar y se da la vuelta
    fase = g["fase"]
    px = g["x0"] + _m.sin(g["a"]) * 1.0
    py = g["y0"] + _m.cos(g["a"]) * 1.0
    p.j.x, p.j.y = px, py
    p.j.agachado = True
    for _ in range(30 * 20):
        robot.frames(1)
        assert p.mision is ms, robot.dicho()[-300:]
    # y de pie, en el mismo sitio, te oye
    p.j.agachado = False
    robot.frames(30)
    assert p.mision is not ms


def test_carrera_de_la_presa_con_el_piloto(robot):
    random.seed(1)
    p = robot.nueva_partida()
    _piloto(p)
    m, paso = _al_paso(robot, p, "rvs1", "carrera")
    l = p.lugares[m["lugar"]]
    x, y = p.mundo.punto_libre(l.x + 30, l.y)
    p.j.x, p.j.y = x, y
    v = p.crear_vehiculo("utilitario", x, y, 0, None)
    p._subir(v, False, callar=True)
    ms = p.mision
    for _ in range(400):
        robot.frames(15)
        if p.mision is not ms or ms["def"]["pasos"][ms["paso"]] is not paso:
            break
    assert "¡Has ganado la carrera!" in " ".join(robot.app.voz.registro), robot.dicho()[-500:]
    assert "El piloto se para aquí" not in " ".join(robot.app.voz.registro)


def test_la_presa_cuenta_desde_la_calzada(robot):
    p = robot.nueva_partida()
    presa = p.lugares["rv_presa"]
    p.cambiar_mapa(presa.mapa, presa.x, presa.y)
    px, py = p._punto_de_carrera(presa)
    assert math.hypot(px - presa.x, py - presa.y) > 20 and p.mundo.transitable(px, py)
    normal = p.lugares["rv_casa_guarda"]
    assert p._punto_de_carrera(normal) == (normal.x, normal.y)


# ------------------------------------------------------------------------ 3. volando, ni el tranvía ni el tráfico; y la altura
def _helicoptero_sobre_el_tranvia(robot, alt, fase):
    from juego import transporte
    p = robot.nueva_partida()
    p.cfg["sucesos"] = False
    p.cfg["vuelo_real"] = True
    m = p.mundo
    if not p.tranvias:
        transporte.preparar(p)
    assert p.tranvias, "la ciudad tiene tranvía"
    t = p.tranvias[0]
    t["espera"] = 0.0
    x, y = m.via_punto(t["s"] + 3.0)                                # en la vía, justo delante del tranvía
    v = p.crear_vehiculo("helicoptero", x, y, 0, None)
    p._subir(v, False, callar=True)
    p.vuelo_prep(v)
    v.fase, v.alt = fase, alt
    salud = v.salud
    p.t = max(p.t, 100.0)
    for _ in range(20):
        v.vel = 8.0
        v.x, v.y = m.via_punto(t["s"] + 1.5)
        transporte.paso(p, 1 / 30)
    return p, v, salud


def test_volando_el_tranvia_pasa_por_debajo(robot):
    p, v, salud = _helicoptero_sobre_el_tranvia(robot, 60.0, "vuelo")
    assert p.en_el_aire()
    assert v.salud == salud and "chocas con el tranvía" not in robot.dicho().lower()


def test_en_tierra_el_tranvia_si_choca(robot):
    p, v, salud = _helicoptero_sobre_el_tranvia(robot, 0.0, "tierra")
    assert not p.en_el_aire()
    assert v.salud < salud and "chocas con el tranvía" in robot.dicho().lower()


def test_el_trafico_no_cuenta_con_un_helicoptero_en_el_aire(robot):
    from juego import mundo as M
    p = robot.nueva_partida()
    p.cfg["vuelo_real"] = True
    v = _al_volante(p, "helicoptero")
    p.vuelo_prep(v)
    v.fase, v.alt = "vuelo", 60.0
    assert p.en_el_aire()
    # un coche del tráfico que viene derecho hacia donde estás, a seis metros: con el helicóptero arriba no frena por ti
    px, py = p.pos()
    dx, dy = M.DIRS[0]
    o = p.crear_vehiculo("deportivo", px - 6 * dx, py - 6 * dy, 0, "trafico")
    p.vehiculos = [v, o]
    assert not p._obstaculo(o)
    # posado en la calzada, sí te tiene delante
    v.fase, v.alt = "tierra", 0.0
    assert not p.en_el_aire() and p._obstaculo(o)


def test_la_w_dice_la_altura_volando(robot):
    p = robot.nueva_partida()
    p.cfg["vuelo_real"] = True
    v = _al_volante(p, "helicoptero")
    p.vuelo_prep(v)
    v.fase, v.alt = "vuelo", 62.0
    robot.tecla(pygame.K_w)
    assert "62 metros de altura" in robot.app.voz.registro[-1]
    robot.tecla(pygame.K_w, pygame.KMOD_SHIFT)
    assert "62 metros de altura" in robot.app.voz.registro[-1]
    v.fase, v.alt = "tierra", 0.0
    robot.tecla(pygame.K_w)
    assert "En tierra" in robot.app.voz.registro[-1]
    p.cfg["vuelo_real"] = False
    robot.tecla(pygame.K_w)
    assert "En tierra" in robot.app.voz.registro[-1]
    robot.tecla(pygame.K_w, pygame.KMOD_SHIFT)
    assert "En tierra" in robot.app.voz.registro[-1]
    assert v.alt == 0 and not p.en_el_aire()
    # El vuelo sencillo también exige un despegue real: cambiar la opción
    # no pone en el aire un aparato que acaba de quedar en tierra.
    v.motor_apagado, v.arranque_hasta = False, None
    robot.tecla(pygame.K_d)
    assert v.fase == "despegue" and v.alt == 0
    robot.tecla(pygame.K_w)
    assert "En tierra" in robot.app.voz.registro[-1]
    robot.frames(1)
    assert v.fase == "vuelo" and v.alt > 0 and p.en_el_aire()
    robot.tecla(pygame.K_w)
    assert "altura de siempre" in robot.app.voz.registro[-1]
    robot.tecla(pygame.K_w, pygame.KMOD_SHIFT)
    assert "altura de siempre" in robot.app.voz.registro[-1]


# ------------------------------------------------------------------------ 4. el vehículo aparcado junto al desguace y a casa
def _bajar_y_aparcar(p, l, metros, modelo="sedan"):
    x, y = p.mundo.punto_libre(l.x + metros, l.y)
    v = p.crear_vehiculo(modelo, x, y, 0, None)
    p._subir(v, False, callar=True)
    p.salir_vehiculo(forzado=True)
    p.j.x, p.j.y = l.x, l.y
    return v


def _textos(robot):
    return [o.texto if isinstance(o.texto, str) else o.texto() for o in robot.app.pila[-1].opciones]


def test_desguace_vende_el_vehiculo_aparcado_cerca(robot):
    from juego import menus_juego as mj
    p = robot.nueva_partida()
    l = p.lugares["desguace"]
    v = _bajar_y_aparcar(p, l, 13)
    assert p.vehiculo_tuyo_cerca(25)[0] is v
    mj._desguace(p, l)
    textos = _textos(robot)
    venta = next(k for k, t in enumerate(textos) if t.startswith("Vender") and "aparcado a" in t)
    dinero = p.j.dinero
    robot.app.pila[-1].opciones[venta].accion()
    assert p.j.dinero > dinero and v not in p.vehiculos


def test_desguace_dice_cuanto_falta_si_esta_lejos(robot):
    from juego import menus_juego as mj
    p = robot.nueva_partida()
    l = p.lugares["desguace"]
    _bajar_y_aparcar(p, l, 60)
    mj._desguace(p, l)
    textos = _textos(robot)
    assert any("está aparcado a" in t and "menos de 25 metros" in t for t in textos), textos
    assert not any(t.startswith("Vender") for t in textos)


def test_radio_del_desguace_en_los_datos(robot):
    p = robot.nueva_partida()
    from juego import desguace
    assert desguace.AJ("radio_aparcado") == 25
    assert next(x for x in p.datos["desguace"] if x.get("id") == "general")["radio_aparcado"] == 25


def test_casa_ofrece_guardar_un_vehiculo_tuyo_aparcado(robot):
    from juego import menus_juego as mj
    p = robot.nueva_partida()
    casa = next(l for l in p.mundo.lugares.values() if l.tipo == "casa" and int(l.get("garaje", 0)) > 0)
    if casa.id not in p.j.propiedades:
        p.j.propiedades.append(casa.id)
    v = _bajar_y_aparcar(p, casa, 15)
    p.hacer_mio(v)
    p.ultimo_veh = None                                              # ya no es «el último»: vale igual por ser tuyo
    mj.lugar(p, casa)
    assert any(t.startswith("Meter en el garaje") for t in _textos(robot)), _textos(robot)


# ------------------------------------------------------------------------ 5. una partida de la 1.8.0 ve lo nuevo
NUEVO_181 = ("arma_guardada", "banda_propia", "biblioteca", "cementerio", "estadio", "iglesia", "justicia", "lesion", "limpieza", "museo",
             "oficios", "tactica", "talleres", "universidad", "vida_prot")


def test_partida_de_la_180_ve_lo_nuevo_de_la_181(robot):
    """Lo que la 1.8.0 no guardaba (comprobado con una partida creada con el código publicado de la 1.8.0) se quita;
    al cargarla, los superdeportivos, el gas pimienta y los sitios nuevos están."""
    import json
    from juego import desguace
    from juego import menus_lugares as ml
    p = robot.nueva_partida()
    d = json.loads(json.dumps(p.a_dict()))
    for k in NUEVO_181:
        d["jugador"].pop(k, None)
    d["completadas"] = [m["id"] for m in p.datos["misiones"]][:150]
    d["dia"] = 120
    p.cargar_dict(d)
    robot.frames(5)
    ml.concesionario(p, p.lugares["concesionario"])
    textos = " ".join(_textos(robot))
    for nombre in ("Zafiro Relámpago", "Quimera Doce", "Tormenta Ónice"):
        assert nombre in textos
    robot.tecla(pygame.K_ESCAPE)
    barrio = next(b for b in p.datos["ciudad"]["barrios"] if b["id"] == "torres")
    ids = [i for i in barrio["vehiculos"] if i in p.modelos]
    vistos = set()
    for dia in range(1, 120):
        p.dia = dia
        for k in range(30):
            vistos.add(desguace.modelo_de_plaza(p, {"id": f"pl{k}"}, ids, p.mundo.id))
    assert {"zafiro", "tormenta"} <= vistos                          # aparcados en los barrios ricos
    assert any(a["id"] == "gas_pimienta" for a in p.datos["armas"])
    assert "gas_pimienta" in p.lugares["bazar"].get("vende", [])
    for k in ("estadio", "biblioteca", "cementerio"):
        assert k in p.lugares


# ------------------------------------------------------------------------ 6. la ficha comparada con tu coche mejorado
def test_ficha_comparada_dice_que_el_tuyo_lleva_mejoras(robot):
    from juego import ficha_vehiculo as fv
    p = robot.nueva_partida()
    mo = p.modelos["lujo"]
    assert fv.comparar(mo, "Platino GT", mo) == "Es el mismo modelo que tu Platino GT: va igual en todo."
    v = _al_volante(p, "lujo")
    mejoras = None
    for clave in ("motor", "turbo", "velocidad", "escape", "nitro"):
        prueba = {clave: 3}
        if fv.valores(mo, prueba) != fv.valores(mo):
            mejoras = prueba
            break
    assert mejoras, "alguna mejora del taller cambia la ficha"
    txt = fv.comparar(mo, "Platino GT", mo, mejoras)
    assert txt.startswith("Es el mismo modelo que tu Platino GT, pero el tuyo lleva mejoras del taller"), txt
    assert fv.comparar(p.modelos["zafiro"], "Platino GT", mo, mejoras).startswith("Frente a tu Platino GT, con tus mejoras del taller:")
    assert fv.comparar(p.modelos["zafiro"], "Platino GT", mo).startswith("Frente a tu Platino GT: ")
    v.mejoras = dict(mejoras)
    assert "pero el tuyo lleva mejoras del taller" in fv.ayuda_compra(p, mo)


# ------------------------------------------------------------------------ 7. la IA sabe que estáis casados
def test_la_ia_recibe_la_relacion_con_tu_pareja(robot):
    from juego import ia
    from juego.charla import ficha
    from juego.entidades import Persona
    p = robot.nueva_partida()
    p.dia = 60
    pid = "pareja_prueba"
    p.j.pareja = pid
    r = p.relacion(pid)
    r.update(estado="pareja", afinidad=90, compromiso="casados", boda_dia=p.dia - 30)
    p.j.convive, p.j.convive_desde = pid, p.dia - 20
    txt = p.relacion_ia_txt(pid)
    assert "estáis casados" in txt and "hace 30 días" in txt and "Vivís juntos" in txt and "hace 20 días" in txt
    f = {"nombre": "Lucía", "genero": "m", "edad": 33, "oficio": "enfermera", "caracter": "amable", "confianza": 60, "relacion": txt}
    q = Persona("civil", p.j.x, p.j.y, "Lucía")
    q.ficha = f
    sit = ia._situacion(p, q, f)
    assert sit["personaje"]["vuestra_relacion"] == txt
    assert "estáis casados" in ia.texto_local(f, sit, "Hola, cariño")
    assert "vuestra_relacion" in ia.SISTEMA_RELACION
    r["compromiso"], r["compromiso_dia"] = "prometidos", p.dia - 2
    assert "prometidos" in p.relacion_ia_txt(pid)
    r.pop("compromiso")
    assert "sois pareja" in p.relacion_ia_txt(pid)
    p.j.pareja = ""
    r["estado"], r["ruptura_dia"] = "ex", p.dia - 1
    assert "lo dejasteis" in p.relacion_ia_txt(pid)
    calle = Persona("civil", p.j.x, p.j.y, "x")                      # con alguien de la calle, nada de esto
    assert "vuestra_relacion" not in ia._situacion(p, calle, ficha(calle))["personaje"]


def test_la_ia_recibe_la_relacion_en_el_sistema(robot, monkeypatch):
    from juego import ia
    p = robot.nueva_partida()
    pedido = {}

    def falso(servicio, cfg, sistema, turnos):
        pedido["sistema"], pedido["turnos"] = sistema, turnos
        return '{"respuesta": "Hola, amor.", "confianza": 1, "accion": "nada"}', "prueba"
    monkeypatch.setattr(ia, "_intentar", falso)
    monkeypatch.setattr(ia, "orden", lambda cfg: ["anthropic"])
    from juego.entidades import Persona
    q = Persona("civil", p.j.x, p.j.y, "Lucía")
    q.ficha = {"nombre": "Lucía", "genero": "m", "edad": 33, "oficio": "enfermera", "caracter": "amable", "confianza": 60,
               "relacion": "Dani y tú estáis casados."}
    r = ia.responder(p, q, "Hola")
    assert r["respuesta"] == "Hola, amor."
    assert ia.SISTEMA_RELACION in pedido["sistema"] and "estáis casados" in pedido["turnos"][-1][1]


# ------------------------------------------------------------------------ 8. el sonido del cambio de marchas
def test_opcion_del_cambio_de_marchas(robot):
    from juego.config import OPCIONES, POR_DEFECTO
    assert POR_DEFECTO["sonido_marchas"] == "marchas" and OPCIONES["sonido_marchas"] == ["marchas", "sin_golpe", "continuo"]
    p = robot.nueva_partida()
    p.cfg["conduccion"] = "asistida"
    p.cfg["sucesos"] = False
    p.cfg["frenada_auto"] = False
    v = _al_volante(p, "sedan")
    for o in list(p.vehiculos):
        if o is not v:
            p.quitar_vehiculo(o)

    def golpes(modo):
        p.cfg["sonido_marchas"] = modo
        v.vel, v.marcha_audio = 0.0, 1
        sonados = []
        real = p.son
        p.son = lambda n, *a, **k: (sonados.append(n), real(n, *a, **k))[1]
        try:
            robot.frames(30 * 6, mantener=(pygame.K_UP,))
        finally:
            del p.son
        return sonados.count("marcha"), v.marcha_audio
    n, marcha = golpes("marchas")
    assert n >= 2 and marcha >= 3
    n, marcha = golpes("sin_golpe")
    assert n == 0 and marcha >= 3
    n, _ = golpes("continuo")
    assert n == 0


def test_opcion_del_cambio_de_marchas_en_el_menu(robot):
    textos = textos_del_menu(robot)
    assert "Cambio de marchas al acelerar" in textos and "No es que algo vaya mal" in textos
