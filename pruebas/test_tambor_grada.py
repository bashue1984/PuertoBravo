"""El tambor en la grada: comprarlo, pasarlo por la puerta, seguir el ritmo de oído con Espacio, el redoble del gol, callar en
una lesión, los grados, el minijuego que se resuelve solo, las teclas y el editor."""
import pygame
import pytest

from juego import ayuda as A, tambor_grada as T
from juego.menus import Menu

from ayudas.menus import cambiar_opcion
from test_181_estadio_universidad import _dia_de_partido_en_casa, _elegir, _entrar, _hasta_el_final, _ir, _partida
from test_188_grada import _al_partido, _sonidos


def _con_tambor(robot, **opciones):
    p = _partida(robot, **dict(dict(estadio_lesiones="no", estadio_lluvia="no"), **opciones))
    p.j.grada.tambor = True
    return p


def _hasta_silbato(robot, c, tope=40):
    """Pasa la previa (con sus menús) hasta que empieza el partido."""
    for _ in range(tope):
        cima = robot.app.pila[-1]
        if c.parte.startswith("el pitido"):
            return
        if isinstance(cima, Menu):
            cima.i = len(cima.opciones) - 1
        robot.tecla(pygame.K_RETURN)
        robot.frames(1)
    raise AssertionError(c.parte)


def _tocar(r, desfase=0.0, hasta=None, paso=0.01):
    """Juega la ronda entera, dando cada golpe con ese desfase (en segundos)."""
    r.espera = 0.0
    golpes = [d + desfase for d in r.dianas][:hasta]
    evento = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE)
    for _ in range(100000):
        if r.acabado:
            return
        while golpes and r.t is not None and r.t >= golpes[0]:
            golpes.pop(0)
            r.tecla(evento)
        r.actualizar(paso)
    raise AssertionError("la ronda no acaba")


def test_la_opcion_y_comprarlo_en_la_puerta(robot):
    p = _partida(robot)
    cambiar_opcion(robot, "estadio_tambor")
    k, _ = _dia_de_partido_en_casa(p)
    l = _ir(robot, p, "estadio", hora=p.est_minuto() - 30, dia=p.est_dia(k))
    p.j.dinero = 500
    _entrar(robot, p, l)
    _elegir(robot, "Comprar un tambor")
    assert p.j.grada.tambor and p.j.dinero == 500 - T.AJ("precio")
    assert any(o.texto == "Llevas tu tambor" for o in robot.app.pila[-1].opciones)
    p.cfg["estadio_tambor"] = "no"
    assert not T.tiene(p) and not T.opciones_estadio(p)


def test_pasa_por_la_puerta_y_con_una_bronca_reciente_se_queda_fuera(robot):
    p = _con_tambor(robot)
    c, _, _ = _al_partido(robot, p)
    assert c.tambor
    p.j.grada.ultima_expulsion = p.dia - 1
    assert "consigna" in T.entrarlo(p, c) and not c.tambor
    p.j.grada.ultima_expulsion = p.dia - T.AJ.entero("consigna_dias")
    assert T.entrarlo(p, c) and c.tambor


def test_seguir_el_ritmo_con_espacio_y_la_grada_se_suma(robot):
    p = _con_tambor(robot)
    c, _, _ = _al_partido(robot, p)
    _hasta_silbato(robot, c)
    apoyo = float(p.est()["apoyo"])
    oidos = _sonidos(robot)
    robot.tecla(pygame.K_t)
    r = robot.app.pila[-1]
    assert isinstance(r, T.Ronda) and "Escucha, y luego lo tocas tú" in robot.dicho()
    _tocar(r)
    assert r.nota() == 1.0 and robot.app.pila[-1] is c and c.tambor_bien
    assert oidos.count("tambor_guia") == len(r.escuchas) and "tambor_turno" in oidos and oidos.count("tambor_grada") == len(r.dianas) and "estadio_canticos" in oidos
    assert p.est()["apoyo"] == apoyo + T.AJ("apoyo") and "100 por ciento a tiempo" in robot.dicho()


def test_a_destiempo_o_sin_tocar_sale_mal(robot):
    p = _con_tambor(robot)
    c, _, _ = _al_partido(robot, p)
    nota = {}
    for que, kw in (("tarde", {"desfase": 0.25}), ("nada", {"hasta": 0}), ("media", {"hasta": 2})):
        r = T.Ronda(p, c, "un ritmo", [True, False, False, False, True, False, False, False])
        robot.app.abrir(r)
        _tocar(r, **kw)
        nota[que] = r.nota()
    assert nota["tarde"] == 0.0 and nota["nada"] == 0.0 and not c.tambor_bien


def test_la_n_dice_el_ritmo_con_palabras_y_empieza_otra_vez(robot):
    assert T.en_palabras([True, False, True, True, False, False]) == "largo, corto, muy largo"
    p = _con_tambor(robot)
    c, _, _ = _al_partido(robot, p)
    r = T.Ronda(p, c, "un ritmo", [True, False, True, True, False, False])
    robot.app.abrir(r)
    r.t, r.de_mas = r.dianas[1], 3
    robot.tecla(pygame.K_n)
    assert "largo, corto, muy largo" in robot.dicho() and r.t is None and r.de_mas == 0
    _tocar(r)
    assert r.nota() == 1.0


def test_aporrear_no_vale(robot):
    p = _con_tambor(robot)
    c, _, _ = _al_partido(robot, p)
    r = T.Ronda(p, c, "un ritmo", [True, False, False, False])
    r.t = 0.0
    while not r.t >= r.fin - 0.05:
        r.t += 0.03
        r.golpe()
    assert r.nota() == 0.0


def test_los_grados_cambian_el_ritmo_y_el_margen(robot):
    p = _con_tambor(robot)
    c, _, _ = _al_partido(robot, p)
    rondas = {}
    for g in ("suave", "normal", "exigente"):
        p.cfg["estadio_tambor"] = g
        rondas[g] = T.Ronda(p, c, "un ritmo", [True, False, True, False])
    assert rondas["suave"].medio > rondas["normal"].medio > rondas["exigente"].medio
    assert rondas["suave"].ventana > rondas["normal"].ventana > rondas["exigente"].ventana
    assert rondas["suave"].guia and not rondas["normal"].guia
    antes = rondas["exigente"].ventana
    p.cfg["tiempo_extra"] = 150
    assert T.Ronda(p, c, "un ritmo", [True, False, True, False]).ventana > antes


@pytest.mark.parametrize("opciones", [{"estadio_tambor": "solo"}, {"reflejos_solos": True}])
def test_suena_solo_sin_jugarlo(robot, opciones):
    p = _con_tambor(robot, **opciones)
    c, _, _ = _al_partido(robot, p)
    _hasta_silbato(robot, c)
    oidos = _sonidos(robot)
    robot.tecla(pygame.K_t)
    assert robot.app.pila[-1] is c and "tambor_ronda" in oidos and "las palmas te acompañan" in robot.dicho()


def test_el_redoble_del_gol_y_callar_en_una_lesion(robot):
    p = _con_tambor(robot)
    c, _, _ = _al_partido(robot, p)
    _hasta_silbato(robot, c)
    c.ultimo_momento = ("gol", "p")
    oidos = _sonidos(robot)
    hechos = c.hechos
    robot.tecla(pygame.K_SPACE)
    assert "tambor_redoble" in oidos and "Redoblas" in robot.dicho() and c.hechos == hechos
    robot.tecla(pygame.K_SPACE)
    assert oidos.count("tambor_redoble") == 1 and "tambor_grada" in oidos
    c.silencio = True
    del oidos[:]
    for tecla in (pygame.K_SPACE, pygame.K_t):
        robot.tecla(tecla)
        assert robot.app.pila[-1] is c
    assert not [x for x in oidos if x.startswith("tambor")] and "¡Chsss!" in robot.dicho() and c.molestia > 0


def test_sin_tambor_el_espacio_pasa_al_momento_siguiente(robot):
    p = _partida(robot, estadio_lesiones="no", estadio_lluvia="no")
    c, _, _ = _al_partido(robot, p)
    hechos = c.hechos
    robot.tecla(pygame.K_SPACE)
    robot.frames(1)
    assert c.hechos == hechos + 1
    robot.app.pila[-1] is c or robot.app.cerrar(robot.app.pila[-1])
    c.esperando = False
    robot.tecla(pygame.K_t)
    assert "No llevas un tambor" in robot.dicho()


def test_un_partido_entero_con_tambor_acaba(robot):
    p = _con_tambor(robot)
    _al_partido(robot, p)
    assert isinstance(_hasta_el_final(robot), Menu) or robot.app.pila[-1] is p


def test_las_teclas_y_el_editor():
    assert "T" in [t for t, _ in A.TECLAS_GRADA]
    from editor import esquema as E
    claves = {x["k"] for x in E.ESQUEMAS["ajuste_tambor"]["campos"]}
    assert any(s[0] == "tambor_grada" for s in E.SECCIONES) and set(T.AJ._n) | set(T.AJ._l) <= claves
    assert len(T.ritmos()) == len(T.AJ.lista("ritmos")) >= 4
