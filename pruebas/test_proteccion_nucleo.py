"""Las decisiones sobre la protección llegan al mando elegido incluso sin reclutas."""
import pygame

from juego import menus_extra, modo_banda, proteccion_barrios as PB
from pruebas.test_182_trucos import _elegir
from pruebas.test_183_foro856_banda import Azar, _banda, _dicho, _partida
from pruebas.test_nucleo_leal import miembro


def _sonidos(p, monkeypatch):
    sonidos = []
    sonar = p.son

    def registrar(sonido, *a, **kw):
        sonidos.append(sonido)
        return sonar(sonido, *a, **kw)

    monkeypatch.setattr(p, "son", registrar)
    return sonidos


def test_desde_territorios_sin_reclutas_un_aplauso_para_todos_y_cero_ingresos(robot, monkeypatch):
    p = _partida(robot)
    _banda(p, n=0, barrios=3)
    miembro(p)
    assert not p.j.banda and modo_banda.elegir(p, "nucleo")
    menus_extra.territorios(p)
    _elegir(robot, "El precio de la protección en tus barrios")
    robot.tecla(pygame.K_F1)
    assert "núcleo leal" in robot.dicho()
    for _ in range(len(PB.NIVELES)):
        if p.prot()["todos"] == "nada":
            break
        robot.tecla(pygame.K_LEFT)
    assert p.prot()["todos"] == "nada"
    _elegir(robot, "Cómo funciona el precio de la protección")
    assert any("núcleo leal" in o.texto for o in robot.app.pila[-1].opciones)
    for _ in range(3):
        robot.tecla(pygame.K_ESCAPE)
    bid = p.j.territorios[0]
    p.prot_lealtad(bid)["lealtad"] = 52
    sonidos = _sonidos(p, monkeypatch)
    dinero, principio = p.j.dinero, len(p.voz.registro)
    p.dia_proteccion(Azar(.99))
    p.ingresos_territorios()
    assert p.prot_lealtad(bid)["lealtad"] > 52 and p.j.dinero == dinero
    assert sonidos.count("aplausos") == 1
    assert _dicho(robot, principio).count("El núcleo leal te aplaude") == 1
    assert "te pagan tributo" not in _dicho(robot, principio)


def test_precio_por_barrio_y_cantidad_cero_con_excepciones(robot, monkeypatch):
    p = _partida(robot)
    fichas = _banda(p, n=2, barrios=3)
    miembro(p)
    assert modo_banda.elegir(p, "nucleo")
    a, b, c = p.j.territorios
    fichas[0]["tarea"] = "vigilar:" + a
    PB.menu_barrio(p, a)
    _elegir(robot, "Sin cobrar")
    p.prot_poner(b, "cantidad", 0)
    p.prot_poner(c, "baja")
    sonidos = _sonidos(p, monkeypatch)
    dinero, principio = p.j.dinero, len(p.voz.registro)
    p.dia_proteccion(Azar(0))
    p.ingresos_territorios()
    assert sonidos.count("aplausos") == 1 and "Tu territorio te paga tributo" in _dicho(robot, principio)
    assert p.j.dinero == dinero + p.prot_tributo(c) and p.j.dinero > dinero
    assert all(f["lealtad"] == 70 for f in fichas)
    p.prot_poner(a, "voluntaria")
    p.prot_poner(b, "cantidad", 1)  # se aproxima a la tarifa «nada» pero sí se cobra
    p.dia_proteccion(Azar(0))
    assert sonidos.count("aplausos") == 1 and all(f["lealtad"] == 70 for f in fichas)
    p.prot_poner(b, "cantidad", 0)
    p.dia_proteccion(Azar(.99))
    assert sonidos.count("aplausos") == 2


def test_cambio_de_mando_no_modifica_tarifas_ni_penaliza_el_nucleo(robot, monkeypatch):
    p = _partida(robot)
    fichas = _banda(p, n=2, barrios=1)
    miembro(p)
    f, g = fichas
    f["tarea"] = "defender:" + p.j.territorios[0]
    p.prot_poner(None, "nada")
    sonidos = _sonidos(p, monkeypatch)
    assert not modo_banda.nucleo(p)
    p.dia_proteccion(Azar(0))
    assert f["lealtad"] < g["lealtad"] < 70 and "aplausos" not in sonidos
    anterior = [x["lealtad"] for x in fichas]
    assert modo_banda.elegir(p, "nucleo")
    p.dia_proteccion(Azar(0))
    assert [x["lealtad"] for x in fichas] == anterior and sonidos.count("aplausos") == 1
    assert modo_banda.elegir(p, "regular")
    p.dia_proteccion(Azar(0))
    assert all(x["lealtad"] < n for x, n in zip(fichas, anterior)) and sonidos.count("aplausos") == 1
    assert p.prot()["todos"] == "nada"


def test_sin_consecuencias_o_sin_proteccion_no_se_inventan_aplausos(robot, monkeypatch):
    p = _partida(robot, proteccion_consecuencias="ninguna")
    _banda(p, barrios=1)
    miembro(p)
    assert modo_banda.elegir(p, "nucleo")
    p.prot_poner(None, "nada")
    sonidos = _sonidos(p, monkeypatch)
    p.dia_proteccion(Azar(0))
    assert p.prot_tributo(p.j.territorios[0]) == 0
    p.cfg["proteccion_consecuencias"] = "normales"
    p.cfg["precio_proteccion"] = False
    p.dia_proteccion(Azar(0))
    assert "aplausos" not in sonidos and p.prot_tributo(p.j.territorios[0]) == p.prot_base()
