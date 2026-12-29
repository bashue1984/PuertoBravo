"""Durante una espera I abre el baño sin consumir ni reiniciar el tiempo pendiente."""
import pygame
import pytest

from juego import bano, justicia, menus_justicia as MJ, prision_prologo as PP
from pruebas.test_181_justicia_carcel import _condenar, _partida
from pruebas.test_infancia_integracion import elegir
from pruebas.test_prision_prologo import entrar


def activar(p, ganas=94):
    p.cfg["vida_realista"] = True
    p.cfg["ir_al_bano"] = "realista"
    p.cfg["bano_reaccion"] = "normal"
    p.cfg["ritmo_necesidades"] = "realista"
    p.j.bano.ganas = ganas
    assert bano.activo(p)


def preso(robot, ganas=94):
    p = _partida(robot)
    menu = _condenar(robot, p, 40)
    p.reloj = 10 * 60
    activar(p, ganas)
    return p, menu


def usar(p, robot):
    pantalla = p.app.pila[-1]
    ingreso = p.jus_preso()
    dia, reloj, euros = p.dia, p.reloj, p.j.dinero
    usos = p.j.stats.get("banos", 0)
    robot.tecla(pygame.K_i)
    assert p.app.pila[-1].titulo == "Baños"
    assert not any("portátil" in o.texto for o in p.app.pila[-1].opciones)
    robot.frames(3)
    assert (p.dia, p.reloj) == (dia, reloj)
    elegir(p.app, "Usar el baño de la prisión")
    assert p.j.bano.ganas == 0 and p.j.stats["banos"] == usos + 1
    assert p.j.dinero == euros and p.jus_preso() is ingreso
    assert p.dia == dia and p.reloj == pytest.approx(reloj + bano.AJ("minutos"))
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is pantalla


def test_espera_semanal_urgente_i_reanuda_sin_repetir_jornada(robot, monkeypatch):
    p, m = preso(robot)
    monkeypatch.setattr(bano.Bano, "_accidente", lambda self: pytest.fail("Accidente durante la rutina"))
    dia, preso_antes = p.dia, p.jus_preso()
    elegir(p.app, "Dejar pasar los días")
    elegir(p.app, "Una semana")
    robot.frames(4)
    assert p.dia == dia and p.j.bano.ganas == 94
    usar(p, robot)
    elegir(p.app, "Usar el baño cuando haga falta")
    robot.frames(10)
    assert p.app.pila[-1] is m and p.jus_preso() is preso_antes
    assert p.dia == dia + 7 and p.jus_preso()["taller_dias"] == 5
    assert p.j.stats["banos"] == 7 and p.cfg["bano_reaccion"] == "normal"


@pytest.mark.parametrize("accion", ["Dormir hasta mañana", "Dejar pasar los días"])
def test_despertar_urgente_permite_i_antes_de_salir_a_la_hora_exacta(robot, accion):
    p = _partida(robot)
    _condenar(robot, p, 1)
    salida = p.jus_salida_dia()
    activar(p, 22)
    p.reloj = 11 * 60
    elegir(p.app, accion)
    if accion.startswith("Dejar"):
        elegir(p.app, "Hasta que salgas")
    robot.frames(4)
    assert p.dia == salida and p.reloj == justicia.AJ("despertar") * 60
    usar(p, robot)
    robot.frames(4)
    assert isinstance(p.app.pila[-1], MJ.Escena)
    assert p.dia == salida and p.reloj == justicia.AJ("salida_hora") * 60


def test_i_en_espera_no_urgente_y_escape_cancela_solo_espera(robot):
    p, m = preso(robot, 25)
    dia, ingreso = p.dia, p.jus_preso()
    elegir(p.app, "Dejar pasar los días")
    elegir(p.app, "Hasta que salgas")
    usar(p, robot)
    robot.tecla(pygame.K_ESCAPE)
    robot.frames(2)
    assert p.app.pila[-1] is m and p.jus_preso() is ingreso and p.dia == dia


def test_rutina_no_fuerza_una_bebida_que_provocaria_un_accidente(robot):
    p, m = preso(robot, 84)
    p.j.sed = 90
    dia = p.dia
    elegir(p.app, "Dejar pasar los días")
    elegir(p.app, "Un día")
    robot.frames(1)
    assert p.dia == dia and p.j.bano.ganas == 84 and p.j.sed == 90
    usar(p, robot)
    robot.frames(2)
    assert p.dia == dia + 1 and p.app.pila[-1] is m


def test_seguir_sin_pausas_no_da_banos_gratis_y_se_olvida_en_la_siguiente_espera(robot):
    p, m = preso(robot)
    dia = p.dia
    elegir(p.app, "Dejar pasar los días")
    elegir(p.app, "Un día")
    elegir(p.app, "Seguir esperando sin más pausas")
    robot.frames(2)
    assert p.dia == dia + 1 and p.app.pila[-1] is m and not p.j.stats.get("banos", 0)
    p.j.bano.ganas = 95
    elegir(p.app, "Dejar pasar los días")
    elegir(p.app, "Un día")
    robot.frames(2)
    assert p.dia == dia + 1 and p.app.pila[-1] is not m


def test_buscar_bano_automaticamente_atiende_el_aviso_sin_pausa(robot):
    p, m = preso(robot)
    dia = p.dia
    p.cfg["bano_reaccion"] = "buscar"
    p.j.sed = 30
    elegir(p.app, "Dejar pasar los días")
    elegir(p.app, "Un día")
    robot.frames(2)
    assert p.dia == dia + 1 and p.app.pila[-1] is m and p.j.stats["banos"] == 1


def test_cerrado_se_pausa_al_urgir_y_el_bano_no_atrasa_la_apertura(robot, monkeypatch):
    p, m = preso(robot, 85)
    p.reloj = (justicia.AJ("comedor_mediodia") - 2) * 60
    monkeypatch.setattr(MJ.random, "random", lambda: 1.)
    elegir(p.app, "Ir al comedor")
    robot.frames(10)
    assert p.j.bano.ganas >= bano.AJ("urge") and not p.jus_preso()["hoy"]
    usar(p, robot)
    robot.frames(15)
    assert p.app.pila[-1] is m
    assert p.reloj == pytest.approx((justicia.AJ("comedor_mediodia") + justicia.AJ("comedor_horas")) * 60)


def test_prologo_i_en_aceleracion_conserva_recinto_y_condena(robot):
    p, escena = entrar(robot)
    activar(p)
    ingreso, xy, dia = p.jus_preso(), escena.xy, p.dia
    robot.tecla(pygame.K_ESCAPE)
    elegir(p.app, "Cumplir la condena más deprisa")
    elegir(p.app, "Cumplir la condena más deprisa")
    robot.frames(4)
    assert p.dia == dia and PP.datos(p)["prision_rapida"]
    usar(p, robot)
    robot.frames(1)
    assert p.dia == dia + 1 and p.jus_preso() is ingreso
    robot.tecla(pygame.K_ESCAPE)
    assert not PP.datos(p)["prision_rapida"] and escena.xy == xy and escena in p.app.pila


def test_escena_de_visita_i_no_salta_ninguna_parte(robot):
    p, m = preso(robot)
    visita = MJ.Escena(p, "Visita")
    visita.dice(5., "la espera", "Una visita")
    p.app.abrir(visita)
    usar(p, robot)
    assert visita.hechos == 0
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is m


def test_bano_en_recinto_y_menu_independiente_de_la_aceleracion(robot):
    p, escena = entrar(robot)
    activar(p)
    robot.tecla(pygame.K_i)
    elegir(p.app, "Baños")
    elegir(p.app, "Usar el baño de la prisión")
    assert p.j.bano.ganas == 0
    for _ in range(2):
        robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is escena
    robot.tecla(pygame.K_ESCAPE)
    elegir(p.app, "Baños")
    assert p.app.pila[-1].titulo == "Baños"


def test_pasando_dias_no_continua_si_cambia_el_ingreso(robot):
    p, _ = preso(robot)
    elegir(p.app, "Dejar pasar los días")
    elegir(p.app, "Una semana")
    dia, espera = p.dia, p.app.pila[-1]
    p.jus()["preso"] = dict(p.jus_preso())
    robot.tecla(pygame.K_i)
    robot.frames(3)
    assert p.dia == dia and espera not in p.app.pila
    assert p.app.pila[-1].titulo != "Baños"
