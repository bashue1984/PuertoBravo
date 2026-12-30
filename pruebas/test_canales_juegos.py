"""El dial de competición sólo transmite liquidaciones reales, incluso al dueño del estudio."""
import copy

import pygame
import pytest

from juego import canales_juegos as C, extras2, ingresos_juegos as I, inventario, menus_juego
from juego import menus_vida_prot, retransmisiones as R, sistemas
from pruebas.test_182_vida_protagonista import _vivir
from pruebas.test_emisoras_locales import base, elegir


def _partida(robot):
    p = base(robot)
    p.cfg["patrocinios_juegos"] = "festival"
    p.j.propiedades.append("pb_emisora")
    I.liquidar(p, "Tiro al arco", "empate", festival=True, rival="Elisa")
    I.liquidar(p, "Ajedrez", "victoria", deporte=False, festival=True, rival="Rosa")
    I.liquidar(p, "Salto largo", "derrota", festival=True, rival="Sara")
    return p


def test_movil_resultados_por_especialidad_sin_segundo_pago_ni_musica(robot):
    p = _partida(robot)
    def estado():
        return p.j.dinero, p.j.cajas.get("pb_emisora"), p.j.redes.datos["patrocinios"], p.app.radio._pedido
    antes = copy.deepcopy(estado())
    menus_juego.movil(p)
    elegir(robot, "Emisoras de locales")
    dial = p.app.pila[-1]
    for medio in ("Radio", "Televisión"):
        for nombre, canal, esperado in (("Noticias de competición", "noticias", ["Salto largo", "Ajedrez", "Tiro al arco"]),
                                         ("Canal de deportes", "deportes", ["Salto largo", "Tiro al arco"]),
                                         ("Canal de juegos", "juegos", ["Ajedrez"])):
            elegir(robot, medio + ". " + nombre)
            boletines = I.boletines(p, canal)
            assert isinstance(p.app.pila[-1], C.Boletines)
            assert len(boletines) == len(esperado)
            for i, juego in enumerate(esperado):
                if i:
                    robot.tecla(pygame.K_DOWN)
                assert boletines[i] in robot.dicho() and juego in boletines[i]
                robot.tecla(pygame.K_RETURN)
                assert boletines[i] in robot.dicho()
            robot.tecla(pygame.K_F1)
            assert "más reciente" in robot.dicho()
            robot.tecla(pygame.K_ESCAPE)
            assert p.app.pila[-1] is dial
    assert estado() == antes


@pytest.mark.parametrize("aparato,acceso,medio,otro", [
    ("walkman", "Emisoras de locales por auriculares", "Radio", "Televisión"),
    (R.TELEVISOR, "Emisoras de locales en el televisor portátil", "Televisión", "Radio")])
def test_receptor_exclusivo_y_perdida_de_equipo(robot, aparato, acceso, medio, otro):
    p = _partida(robot)
    p.j.objetos[aparato] = 1
    inventario.multimedia(p)
    elegir(robot, acceso)
    dial = p.app.pila[-1]
    assert not any(o.texto.startswith(otro + ". ") for o in dial.opciones)
    elegir(robot, medio + ". Canal de juegos")
    assert "Ajedrez" in robot.dicho()
    del p.j.objetos[aparato]
    robot.frames(1)
    assert p.app.pila[-1] is dial


def test_sin_resultados_sin_patrocinio_y_bateria_agotada(robot):
    p = base(robot)
    p.cfg["patrocinios_juegos"] = "todos"
    p.sis.emisoras_locales.abrir()
    dial = p.app.pila[-1]
    elegir(robot, "Radio. Noticias de competición")
    assert "Aún no hay resultados" in robot.dicho()
    accion = next(o.accion for o in dial.opciones if o.texto == "Radio. Noticias de competición")
    p.cfg["patrocinios_juegos"] = "no"
    robot.tecla(pygame.K_RETURN)
    accion()
    assert not C.opciones(p) and not C.titular(p) and p.app.pila[-1] is dial
    assert not any(o.texto == "Televisión. Canal de juegos" for o in dial.opciones)
    p.cfg["patrocinios_juegos"] = "festival"
    dial.refrescar(False)
    elegir(robot, "Televisión. Canal de juegos")
    p.cfg["movil_bateria"] = "apaga"
    p.j.movil_vivo.bateria = 0
    robot.frames(1)
    assert not C.opciones(p) and p.app.pila[-1] is dial


def test_directos_solo_con_truco_vigente_y_sin_conexion(robot):
    p = _partida(robot)
    p.cfg["permitir_trucos"] = True
    p.truco_alternar("directos_portatiles")
    R.menu(p)
    dial = p.app.pila[-1]
    elegir(robot, "Televisión. Canal de deportes")
    assert "Salto largo" in robot.dicho()
    p.truco_alternar("directos_portatiles")
    robot.frames(1)
    assert p.app.pila[-1] is dial
    elegir(robot, "Radio. Canal de juegos")
    assert p.app.pila[-1] is dial
    p.en_servidor = True
    try:
        assert not C.opciones(p) and not C.titular(p)
    finally:
        p.en_servidor = False


def test_el_faro_y_televisor_del_salon_con_movil_apagado(robot, monkeypatch):
    p = _partida(robot)
    titular = I.boletines(p, "noticias")[0]
    with monkeypatch.context() as m:
        m.setattr(extras2.random, "choice", lambda lista: lista[-1])
        assert p.noticia() == titular
    casa = p.lugares["casa_abuela"]
    p.teletransportar(casa.x, casa.y)
    p.entrar_interior(casa)
    interior = sistemas.Interior(p, casa, {})
    p.app.abrir(interior)
    p.cfg["movil_bateria"] = "apaga"
    p.j.movil_vivo.bateria = 0
    menus_vida_prot.salon(p, interior)
    elegir(robot, "Televisión. Canal de juegos")
    assert "Ajedrez" in robot.dicho()
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Bravo Televisión")
    _vivir(robot)
    assert titular in " ".join(p.app.voz.registro)
