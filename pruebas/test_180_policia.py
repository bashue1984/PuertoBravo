"""Issue 56 (1.8.0): persecuciones más listas y la radio de la policía. Controles de carretera, bandas de pinchos, perros
policía, unidades especiales con el nivel más alto (furgón blindado, controles en las salidas y lanchas en el mar), la
radio con el escáner o en una patrulla robada, y el trabajo de cazarrecompensas con el tablón de la comisaría."""
import math
import random

import pygame
import pytest

from juego import config, mando, menus_lugares, persecucion as P, recompensas as R, sistemas
from juego import mundo as M
from juego.entidades import Jugador
from juego.menus import Menu


@pytest.fixture(autouse=True)
def datos_de_serie():
    """Deja los números y las frases como vienen en los datos, por si una prueba los ha cambiado."""
    yield
    M.cargar_datos()


def _empezar(robot, **opciones):
    p = robot.nueva_partida()
    p.cfg["sucesos"] = False
    p.cfg["patrullas_calle"] = False
    p.cfg["ambulancias"] = False
    p.cfg["charla_peatones"] = "nada"
    p.cfg["invulnerable"] = True
    for k, v in opciones.items():
        p.cfg[k] = v
    p.t_evento = 1e9
    for v in [v for v in p.vehiculos if v is not p.j.veh]:
        p.quitar_vehiculo(v)
    p.personas = []
    p.t_poblar = 1e9
    return p


def _oir(p):
    sonados = []
    original = p.son

    def son(nombre, xy=None, **kw):
        sonados.append(nombre)
        return original(nombre, xy=xy, **kw)
    p.son = son
    return sonados


def _todo(robot):
    return " | ".join(robot.app.voz.registro)


def _en_coche(p, modelo="sedan", i=3, y=50.0, d=0):
    """Al volante, por la avenida i, hacia el norte (d=0), parado en y."""
    m = p.mundo
    v = p.crear_vehiculo(modelo, m.carril("V", i, d), y, d, None)
    p._subir(v, False, callar=True)
    v.dir = d
    v.rumbo = d * 90.0
    return v


def _buscado(p, nivel):
    p.poner_busqueda(nivel)
    p.j.estrellas = nivel
    p.patrulla_enviada = True
    p.t_policia = 1e9                                            # que no lleguen patrullas mientras se prueba otra cosa


# ------------------------------------------------------------------ datos, editor y opciones
def test_todo_esta_en_los_datos_el_editor_y_las_opciones(robot):
    from editor import esquema as E
    p = _empezar(robot)
    for clave in ("policia_persecucion", "cazarrecompensas", "buscados"):
        assert clave in M.SECCIONES_VIDA and p.datos[clave], clave
    secciones = {s: e for s, _t, e in E.SECCIONES}
    for clave, aj in (("policia_persecucion", P.AJ), ("cazarrecompensas", R.AJ)):
        campos = {c["k"] for c in E.ESQUEMAS[secciones[clave]]["campos"]}
        assert set(aj._n) <= campos and set(aj._l) <= campos
        assert set(p.datos[clave][0]) <= campos
    assert len(R.buscados(p.datos)) >= 10
    assert any(o["id"] == "escaner" for o in p.datos["objetos"])
    for k in ("controles_pinchos", "perros_policia", "unidades_especiales", "radio_policia"):
        assert config.POR_DEFECTO[k] is True, k
    # un mod cambia un número y el juego lo usa
    datos = M.cargar_datos()
    datos["policia_persecucion"][0]["control_nivel"] = 4
    from juego import ajustes
    ajustes.configurar_todos(datos)
    assert P.AJ("control_nivel") == 4


def test_las_partidas_viejas_cargan(robot):
    j = Jugador()
    viejo = {k: v for k, v in j.a_dict().items() if k not in ("caza", "caza_hechos")}
    nuevo = Jugador()
    nuevo.de_dict(viejo)
    assert nuevo.caza is None and nuevo.caza_hechos == {}


# ------------------------------------------------------------------ 1. controles de carretera
def test_el_control_se_monta_por_delante_con_aviso_y_sonido(robot):
    p = _empezar(robot)
    son = _oir(p)
    v = _en_coche(p, y=30.0)
    v.vel = 10.0
    _buscado(p, 3)
    c = p.pol_poner_control()
    assert c is not None and c["tipo"] == "V" and c["idx"] == 3
    falta = c["y"] - v.y
    assert P.AJ("control_distancia_min") <= falta <= P.AJ("control_distancia_max")
    assert abs(c["y"] / M.B - round(c["y"] / M.B)) > 0.4             # entre dos cruces, nunca en uno
    assert "control_policia" in son and c["canal"] is not None
    dicho = robot.dicho()
    assert "Control de la policía a" in dicho or "ha cortado" in dicho
    assert p.mundo.avenidas[3] in dicho and "entre" in dicho
    # al acercarse vuelve a avisar, con los metros
    v.y = c["y"] - 90
    p._pol_control_paso(c)
    assert "Control a" in robot.dicho() or "El control, a" in robot.dicho()


def test_el_control_sale_solo_con_busqueda_alta_y_en_vehiculo(robot):
    p = _empezar(robot)
    v = _en_coche(p, y=30.0)
    P.AJ.n["control_cada_min"] = P.AJ.n["control_cada_max"] = 1
    _buscado(p, 2)
    for _ in range(90):
        v.vel = 8.0
        robot.frames(1, mantener=(pygame.K_UP,))
    assert p.pol_control is None                                 # con nivel 2, no
    v.y = 30.0
    _buscado(p, 3)
    for _ in range(120):
        robot.frames(1, mantener=(pygame.K_UP,))
        if p.pol_control:
            break
    assert p.pol_control is not None
    # sin la opción, nada
    p.pol_limpiar()
    p.cfg["controles_pinchos"] = False
    p.pol_t = {}
    v.y = 30.0
    for _ in range(120):
        robot.frames(1, mantener=(pygame.K_UP,))
    assert p.pol_control is None


def test_despacio_te_estrellas_y_salen_los_agentes(robot):
    p = _empezar(robot)
    v = _en_coche(p, y=30.0)
    _buscado(p, 3)
    c = p.pol_poner_control()
    v.y = c["y"] - 3.0
    v.vel = 6.0
    p._pol_control_paso(c)
    assert v.vel == 0.0 and not c["roto"] and c["agentes"]
    assert math.hypot(v.x - c["x"], v.y - c["y"]) > P.AJ("control_radio") and v.y < c["y"]
    assert abs(v.x - p.mundo.carril("V", 3, 0)) < 0.5                # se queda en su carril, delante del control
    assert sum(1 for q in p.personas if q.tipo == "policia") == P.AJ.entero("control_agentes")
    assert "Te estrellas contra el control" in robot.dicho() or "te para en seco" in robot.dicho()


def test_a_toda_velocidad_lo_rompes_con_dano_y_mas_busqueda(robot):
    p = _empezar(robot)
    son = _oir(p)
    v = _en_coche(p, y=30.0)
    _buscado(p, 3)
    c = p.pol_poner_control()
    antes_salud, antes_busqueda = v.salud, p.j.puntos_busqueda
    v.y = c["y"] - 2.0
    v.vel = 25.0
    p._pol_control_paso(c)
    assert c["roto"] and c["canal"] is None
    assert v.salud < antes_salud and v.vel < 25.0
    assert p.j.puntos_busqueda > antes_busqueda
    assert "choque" in son and ("Rompes el control" in robot.dicho() or "Atraviesas el control" in robot.dicho())


def test_desviarte_lo_evita_y_lo_acaban_levantando(robot):
    p = _empezar(robot)
    v = _en_coche(p, y=30.0)
    _buscado(p, 3)
    c = p.pol_poner_control()
    P.AJ.n["control_lejos"] = 100
    v.x, v.y = p.mundo.carril("V", 0, 0), 30.0                   # te has ido por otra avenida, lejos
    p.actualizar_persecucion(1 / 30)
    assert p.pol_control is None and c["canal"] is None


# ------------------------------------------------------------------ 2. bandas de pinchos
def test_los_pinchos_revientan_una_rueda_aunque_no_haya_averias(robot):
    p = _empezar(robot, averias=False)
    son = _oir(p)
    v = _en_coche(p, y=30.0)
    _buscado(p, 3)
    maxima = p.velocidad_maxima(v)
    b = p.pol_tirar_pinchos()
    assert b is not None and "pinchos" in son
    assert P.AJ("pinchos_distancia_min") <= b["y"] - v.y <= P.AJ("pinchos_distancia_max")
    assert "Pinchos en tu carril" in robot.dicho() or "banda de pinchos en tu carril" in robot.dicho()
    v.y = b["y"] - 1.0
    p._pol_pinchos_paso(b, v, 1 / 30)
    v.y = b["y"] + 1.0
    p._pol_pinchos_paso(b, v, 1 / 30)
    assert v.pinchada and v.pinchos and "pinchazo" in son
    assert p.velocidad_maxima(v) < maxima * 0.6 and p.factor_averia_frenos(v) < 1.0
    assert "revienta una rueda" in robot.dicho() or "revientan una rueda" in robot.dicho()
    assert "rueda reventada" in p.averias_txt(v)
    # cambiar la rueda lo arregla, también sin averías
    p.j.objetos["rueda"] = 1
    v.vel = 0.0
    assert p.cambiar_rueda(v)
    assert not v.pinchada and not v.pinchos and p.velocidad_maxima(v) == pytest.approx(maxima)


def test_por_el_otro_carril_se_esquivan(robot):
    p = _empezar(robot)
    v = _en_coche(p, y=30.0)
    _buscado(p, 3)
    b = p.pol_tirar_pinchos()
    v.x = p.mundo.carril("V", 3, 2)                               # en el carril de enfrente: adelantando
    v.y = b["y"] - 1.0
    p._pol_pinchos_paso(b, v, 1 / 30)
    v.y = b["y"] + 1.0
    p._pol_pinchos_paso(b, v, 1 / 30)
    assert not getattr(v, "pinchada", False)


def test_los_neumaticos_reforzados_aguantan_mejor(robot, monkeypatch):
    p = _empezar(robot)
    v = _en_coche(p, y=30.0)
    v.mejoras = {"neumaticos": 3}
    assert sistemas.factor_pinchazo(v) < 0.5
    _buscado(p, 3)
    monkeypatch.setattr(P.random, "random", lambda: 0.5)          # con ruedas corrientes reventaría; con las reforzadas, no
    b = p.pol_tirar_pinchos()
    p._pol_pisar(v, b)
    assert not getattr(v, "pinchada", False) and "neumáticos reforzados" in robot.dicho()
    v.mejoras = {}
    p._pol_pisar(v, b)
    assert v.pinchada


# ------------------------------------------------------------------ 3. el perro policía
def test_el_perro_te_persigue_ladrando_y_te_frena(robot, monkeypatch):
    p = _empezar(robot)
    son = _oir(p)
    _buscado(p, 3)
    d = p.pol_soltar_perro()
    assert d in p.personas and d.tipo == "perro_policia" and d.hostil
    assert "ladrido" in son and "perro policía" in robot.dicho()
    lejos = d.dist(*p.pos())
    robot.frames(30)
    assert d.dist(*p.pos()) < lejos                              # se acerca
    monkeypatch.setattr(P.random, "random", lambda: 0.99)        # que muerda sin tirarte
    d.x, d.y = p.j.x + 0.5, p.j.y
    d.t_muerde = 0.0
    salud = p.j.salud
    p.cfg["invulnerable"] = False
    p._pol_perro_paso(d, 1 / 30)
    assert "mordisco" in son and p.pol_factor_pie() < 1.0 and p.j.salud < salud
    # y si te tira al suelo, no te mueves
    monkeypatch.setattr(P.random, "random", lambda: 0.0)
    d.t_muerde = 0.0
    p.j.objetos["pienso"] = 0
    p._pol_perro_paso(d, 1 / 30)
    assert p.pol_factor_pie() == 0.0 and ("te tira al suelo" in robot.dicho() or "caes de espaldas" in robot.dicho())
    x0 = p.j.x
    robot.frames(10, mantener=(pygame.K_RIGHT,))
    assert abs(p.j.x - x0) < 0.3


def test_al_perro_se_le_despista(robot, monkeypatch):
    p = _empezar(robot)
    _buscado(p, 3)
    # subiendo a un vehículo y alejándote
    d = p.pol_soltar_perro()
    v = _en_coche(p, y=30.0)
    d.x, d.y = v.x + P.AJ("perro_pierde") + 5, v.y
    p._pol_perro_paso(d, 1 / 30)
    assert p.pol_perro is None and d not in p.personas
    # entrando en un edificio
    p.salir_vehiculo(forzado=True)
    p.pol_t = {}
    d = p.pol_soltar_perro()
    tienda = next(l for l in p.mundo.lugares.values() if l.tipo == "tienda")
    p.entrar_bajo_techo(tienda)
    assert p.pol_perro is None and ("puerta" in robot.dicho() or "fuera" in robot.dicho())
    # con una ración de pienso
    monkeypatch.setattr(P.random, "random", lambda: 0.0)
    d = p.pol_soltar_perro()
    p.j.objetos["pienso"] = 1
    d.x, d.y = p.j.x + 0.5, p.j.y
    d.t_muerde = 0.0
    p._pol_perro_paso(d, 1 / 30)
    assert p.j.objetos["pienso"] == 0 and d.t_come > 0 and p.pol_factor_pie() == 1.0
    assert not p.pol_contacto(*p.pos())                           # comiendo no te tiene


def test_herir_al_perro_es_delito(robot):
    p = _empezar(robot)
    _buscado(p, 3)
    d = p.pol_soltar_perro()
    antes = p.j.puntos_busqueda
    p.danar_persona(d, 999)
    assert d.muerto and p.pol_perro is None and p.j.puntos_busqueda > antes
    assert "perro policía" in robot.dicho()


def test_el_perro_solo_sale_a_pie_con_la_opcion_y_el_nivel(robot):
    p = _empezar(robot)
    P.AJ.n["perro_llega_min"] = P.AJ.n["perro_llega_max"] = 0.2
    _buscado(p, 2)
    robot.frames(30)
    assert p.pol_perro is None
    _buscado(p, 3)
    robot.frames(30)
    assert p.pol_perro is not None
    p.pol_limpiar()
    p.cfg["perros_policia"] = False
    p.pol_t = {}
    robot.frames(30)
    assert p.pol_perro is None


# ------------------------------------------------------------------ 4. unidades especiales
def test_el_furgon_blindado_llega_con_el_nivel_mas_alto(robot):
    p = _empezar(robot)
    _en_coche(p, y=200.0)
    _buscado(p, 5)
    v = p.pol_unidad_especial()
    assert v is not None and v.especial and v.ia == "policia" and v.hostil
    assert v.salud_max >= v.modelo["salud"] * 1.9
    assert v.agentes["clase"] == "especial" and v.agentes["ocupantes"] >= 4
    assert "Unidad Especial" in robot.dicho()


def test_las_salidas_se_cortan_y_hay_que_romper_el_control(robot):
    p = _empezar(robot)
    _buscado(p, 5)
    p._pol_salidas(1 / 30)
    salidas = [l for l in p.mundo.lugares.values() if l.tipo == "salida"]
    assert salidas and set(p.pol_salidas) == {l.id for l in salidas}
    assert "ha cortado las salidas" in robot.dicho()
    l = salidas[0]
    c = p.pol_salidas[l.id]
    v = _en_coche(p, y=30.0)
    v.x, v.y = c["x"], c["y"] - 20
    menus_lugares.salida(p, l)
    assert "control de la policía corta la carretera" in robot.dicho() or "patrullas cruzadas en la carretera" in robot.dicho()
    # a toda velocidad lo rompes, y ya se puede salir
    v.x, v.y, v.vel = c["x"], c["y"], 25.0
    p._pol_control_paso(c)
    assert c["roto"] and p.salida_cortada(l) == ""
    # con menos nivel, no hay controles en las salidas
    p.poner_busqueda(1)
    p.j.puntos_busqueda, p.j.estrellas = 2.0, 1
    p._pol_salidas(1 / 30)
    assert not p.pol_salidas


def test_huyendo_por_mar_te_persiguen_lanchas(robot):
    p = _empezar(robot)
    son = _oir(p)
    _buscado(p, 5)
    puntos = p.j.puntos_busqueda
    mar = p.mapas["mar"]
    x, y = mar.punto_libre(800, 1200)
    p.cambiar_mapa("mar", x, y, 0)
    assert p.mundo.tipo == "mar" and p.j.estrellas == 5 and p.j.puntos_busqueda == puntos
    barco = p.crear_vehiculo("lancha", x, y, 0, None)
    p._subir(barco, False, callar=True)
    robot.frames(2)
    assert "en el mar" in robot.dicho() or "en el agua" in robot.dicho()
    v = p.pol_lancha()
    assert v is not None and v.ia == "lancha_policia" and v in p.vehiculos and "sirena" in son
    lejos = v.dist(*p.pos())
    robot.frames(60)
    assert v.dist(*p.pos()) < lejos                             # se acerca
    v.x, v.y = x + 60, y
    p.t_evasion = 5.0
    robot.frames(10)
    assert p.t_evasion == 0.0                                    # y con ella cerca no hay quien despiste
    assert v in p._objetivos()                                   # se la puede fijar y disparar
    # con menos nivel, zarpar acaba con la búsqueda, como siempre
    p.cambiar_mapa("puerto_bravo", 100, 100, 0)
    p.poner_busqueda(2)
    p.j.estrellas = 2
    p.cambiar_mapa("mar", x, y, 0)
    assert p.j.estrellas == 0


# ------------------------------------------------------------------ 5. la radio de la policía
def test_la_radio_solo_se_oye_con_escaner_o_en_una_patrulla(robot):
    p = _empezar(robot)
    son = _oir(p)
    v = _en_coche(p, y=30.0)
    v.vel = 10.0
    _buscado(p, 3)
    assert not p.pol_radio_oye()
    assert not p.pol_radio("radio_refuerzos", prioridad=True, calle="x")
    p.j.objetos["escaner"] = 1
    assert p.pol_radio_oye()
    p.pol_radio_describir(prioridad=True)
    dicho = robot.dicho()
    assert "Radio: " in dicho and "emisora" in son
    assert v.modelo["nombre"] in dicho and p.color_vehiculo(v) in dicho and p.mundo.avenidas[3] in dicho and "norte" in dicho
    # una patrulla robada también la lleva
    p.j.objetos["escaner"] = 0
    p.salir_vehiculo(forzado=True)
    patrulla = _en_coche(p, "patrulla", y=60.0)
    assert p.pol_radio_oye()
    # sin la opción, no
    p.cfg["radio_policia"] = False
    assert not p.pol_radio_oye()


def test_la_radio_te_describe_al_subir_el_nivel_y_avisa_cuando_te_pierden(robot):
    p = _empezar(robot)
    p.j.objetos["escaner"] = 1
    v = _en_coche(p, y=30.0)
    v.vel = 10.0
    p.poner_busqueda(2)
    robot.frames(2)
    assert "Radio: " in robot.dicho() and v.modelo["nombre"] in robot.dicho()
    p.limpiar_busqueda()
    assert "se suspende la búsqueda" in robot.dicho() or "le hemos perdido" in robot.dicho()
    # a pie dice tu ropa
    p.salir_vehiculo(forzado=True)
    _buscado(p, 2)
    p.pol_ultimo = (p.j.x - 10, p.j.y)
    p.personas.append(__import__("juego.entidades", fromlist=["x"]).Persona("policia", p.j.x + 20, p.j.y))
    p.pol_radio_describir(prioridad=True)
    assert p.j.ropa in robot.dicho()


def test_la_radio_avisa_de_controles_y_pinchos(robot):
    p = _empezar(robot)
    p.j.objetos["escaner"] = 1
    v = _en_coche(p, y=30.0)
    v.vel = 10.0
    _buscado(p, 3)
    c = p.pol_poner_control()
    assert c["calle"] in robot.dicho() and robot.dicho().count("Radio: ") >= 1
    p.pol_t_radio = -99
    p.pol_tirar_pinchos()
    assert "pinchos" in robot.dicho().split("Radio: ")[-1]


def test_la_vende_una_tienda(robot):
    p = _empezar(robot)
    bazar = next(l for l in p.mundo.lugares.values() if l.tipo == "tienda" and "escaner" in (l.get("vende") or []))
    p.j.dinero = 2000
    from juego import menus_juego
    menus_juego._tienda(p, bazar)
    m = robot.app.pila[-1]
    op = next(o for o in m.opciones if "Escáner" in o.texto)
    op.accion()
    assert p.j.objetos.get("escaner") == 1 and p.j.dinero == 2000 - next(o["precio"] for o in p.datos["objetos"] if o["id"] == "escaner")


# ------------------------------------------------------------------ en un servidor con policía común
def test_en_un_servidor_con_policia_comun_no_sale_y_se_dice(robot):
    p = _empezar(robot)
    p.sv_policia_comun = lambda: True
    p.j.objetos["escaner"] = 1
    v = _en_coche(p, y=30.0)
    P.AJ.n["control_cada_min"] = P.AJ.n["control_cada_max"] = 0.1
    P.AJ.n["pinchos_cada_min"] = P.AJ.n["pinchos_cada_max"] = 0.1
    p.j.puntos_busqueda, p.j.estrellas = 20.0, 5
    for _ in range(60):
        v.vel = 10.0
        p.actualizar_persecucion(1 / 30)
        p.t += 1 / 30
    assert p.pol_control is None and p.pol_pinchos is None and not p.pol_salidas
    assert robot.dicho().count("la policía la lleva el servidor") == 1
    assert p.pol_radio_oye()                                    # la radio sí funciona


# ------------------------------------------------------------------ 6. cazarrecompensas
def _comisaria(p):
    return next(l for l in p.mundo.lugares.values() if l.tipo == "comisaria")


def _aceptar(robot, p, peligro=None):
    lista = p.caza_tablon()
    assert lista
    b = next((x for x in lista if peligro is None or x["peligro"] == peligro), lista[0])
    assert p.caza_aceptar(b)
    return b


def test_el_tablon_de_la_comisaria(robot):
    p = _empezar(robot)
    from juego import menus_juego
    menus_juego._comisaria(p, _comisaria(p))
    m = robot.app.pila[-1]
    op = next(o for o in m.opciones if "Tablón de recompensas" in o.texto)
    op.accion()
    t = robot.app.pila[-1]
    assert isinstance(t, Menu) and sum(1 for o in t.opciones if "Vivo," in o.texto and "como sea" in o.texto) == R.AJ.entero("por_dia")
    # el mismo día, los mismos; otro día, otros
    a = [b["id"] for b in p.caza_tablon()]
    assert a == [b["id"] for b in p.caza_tablon()]
    p.dia += 1
    assert [b["id"] for b in p.caza_tablon()] != a or len(R.buscados(p.datos)) <= R.AJ.entero("por_dia")
    # con la policía buscándote no te dan nada
    p.dia -= 1
    _buscado(p, 1)
    assert not p.caza_aceptar(p.caza_tablon()[0])
    assert p.j.caza is None


def test_encontrarle_y_entregarle_vivo(robot, monkeypatch):
    p = _empezar(robot)
    b = _aceptar(robot, p, peligro=1)
    c = p.j.caza
    assert p.gps is not None and c["barrio_nombre"] in robot.dicho()
    p.j.x, p.j.y = p.mundo.punto_libre(c["x"] + 40, c["y"])
    robot.frames(2)
    o = p.caza_obj
    assert o is not None and o in p.personas and b["alias"] in o.nombre
    assert "encaja con la descripción" in robot.dicho() or "Está tal como dice la ficha" in robot.dicho()
    # le das el alto y se rinde
    monkeypatch.setattr(R.random, "random", lambda: 0.0)
    p.j.x, p.j.y = o.x + 3, o.y
    assert p.caza_alto()
    assert o.rendido
    dinero = p.j.dinero
    assert p.caza_intro()
    assert p.j.dinero == dinero + c["vivo"] and p.j.caza is None and o not in p.personas
    assert b["id"] in p.j.caza_hechos and b["id"] not in [x["id"] for x in p.caza_tablon()]      # ya no vuelve al tablón enseguida


def test_reducirle_a_golpes_tambien_vale_y_si_cae_se_cobra_menos(robot):
    p = _empezar(robot)
    _aceptar(robot, p)
    c = p.j.caza
    p.j.x, p.j.y = p.mundo.punto_libre(c["x"] + 5, c["y"])
    robot.frames(2)
    o = p.caza_obj
    p.danar_persona(o, o.salud * 0.7)                            # bastante tocado: se rinde en vez de caer
    assert o.rendido and not o.muerto
    assert "Intro para esposarle" in robot.dicho()
    # otro, que cae
    p.j.x, p.j.y = o.x + 2, o.y
    assert p.caza_intro()
    p.dia += R.AJ.entero("vuelve_dias") + 1
    _aceptar(robot, p)
    c = p.j.caza
    p.j.x, p.j.y = p.mundo.punto_libre(c["x"] + 5, c["y"])
    robot.frames(2)
    o = p.caza_obj
    dinero, prestigio = p.j.dinero, p.j.ciudadania
    p.danar_persona(o, 9999)
    assert o.muerto and p.j.dinero == dinero + c["muerto"] and c["muerto"] < c["vivo"]
    assert p.j.ciudadania < prestigio and p.j.caza is None


def test_el_encargo_caduca_se_escapa_y_se_guarda(robot):
    p = _empezar(robot)
    _aceptar(robot, p)
    d = p.a_dict()
    assert d["jugador"]["caza"]["alias"] == p.j.caza["alias"]
    p.dia = p.j.caza["dia_fin"] + 1
    robot.frames(1)
    assert p.j.caza is None and ("caducado" in robot.dicho() or "plazo" in robot.dicho())
    p.dia = 1
    _aceptar(robot, p)
    c = p.j.caza
    p.j.x, p.j.y = p.mundo.punto_libre(c["x"] + 5, c["y"])
    robot.frames(2)
    o = p.caza_obj
    o.x, o.y = p.j.x + R.AJ("escapa_metros") + 50, p.j.y
    p.actualizar_caza(1 / 30)
    assert p.j.caza is None and ("escapado" in robot.dicho() or "pista" in robot.dicho())


def test_el_alto_esta_en_el_menu_de_acciones_del_mando(robot):
    p = _empezar(robot)
    assert not any(e[1] == pygame.K_p and e[4] == "policia" for e in mando.acciones_de(p))
    _aceptar(robot, p)
    c = p.j.caza
    p.j.x, p.j.y = p.mundo.punto_libre(c["x"] + 5, c["y"])
    robot.frames(2)
    assert any(e[1] == pygame.K_p and e[4] == "policia" for e in mando.acciones_de(p))
    from juego import ayuda
    assert any("recompensa" in t for k, t in ayuda.TECLAS["a_pie"] if k == "P") if "a_pie" in ayuda.TECLAS else True
