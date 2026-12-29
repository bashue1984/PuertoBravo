"""La ayuda económica no despide a la familia ni reinicia la hora compartida."""
import pygame

from juego import encuentros, justicia as J, menus_justicia as MJ
from pruebas.test_181_justicia_carcel import _condenar, _elegir, _hasta_elegir, _partida, _textos
from pruebas.test_prision_prologo import entrar


def recibir(robot, p, monkeypatch, hora=11):
    while encuentros.dia_semana(p) != 5:
        p.dia += 1
    p.reloj = hora * 60.
    monkeypatch.setitem(J.AJ.n, "visita_pct", 100)
    MJ.visitas(p)
    _hasta_elegir(robot)
    _elegir(robot, "Contarle cómo estás de verdad")
    _hasta_elegir(robot)
    robot.frames(2)


def test_el_regalo_no_interrumpe_la_visita_ni_se_paga_dos_veces(robot, monkeypatch):
    p = _partida(robot)
    _condenar(robot, p, 15)
    recibir(robot, p, monkeypatch)
    saldo = p.jus_preso()["peculio"]
    assert saldo == J.AJ.entero("visita_dinero") and p.reloj == 660
    assert "Encarna" in robot.app.pila[-1].titulo
    _elegir(robot, "Pasar tiempo con")
    assert p.reloj == 675
    robot.tecla(pygame.K_ESCAPE)
    MJ.visitas(p)
    _elegir(robot, "Comer con")
    assert p.reloj == 690
    _elegir(robot, "Esperar hasta")
    assert p.reloj == 720 and robot.app.pila[-1] is p._jus_menu
    MJ.visitas(p)
    assert p.jus_preso()["peculio"] == saldo and p.j.stats["visitas_carcel"] == 1


def test_tab_y_j_con_la_visita_hasta_el_cierre(robot, monkeypatch):
    p, s = entrar(robot)
    recibir(robot, p, monkeypatch, 18.5)
    robot.tecla(pygame.K_ESCAPE)
    assert robot.app.pila[-1] is s
    robot.frames(2)
    q = next(q for q in s.visitantes if getattr(q, "_locutorio", None))
    s.xy = s.posiciones[q]
    for _ in range(50):
        robot.tecla(pygame.K_TAB)
        if s.objetivo is q:
            break
    assert s.objetivo is q
    robot.tecla(pygame.K_j)
    assert any(t.startswith("Pasar tiempo con") for t in _textos(robot))
    _elegir(robot, "Pasar tiempo con")
    assert 1125 <= p.reloj < 1126 and q in s.visitantes
    _elegir(robot, "Pasar tiempo con")
    robot.frames(3)
    assert 1140 <= p.reloj < 1141
    assert p.app.pila[-1] is s and q not in s.visitantes and q not in s.posiciones and s.objetivo is None


def test_guardar_en_el_locutorio_conserva_visitante_y_plazo(robot, monkeypatch):
    from juego import menus_partidas
    p, s = entrar(robot)
    recibir(robot, p, monkeypatch)
    saldo = p.jus_preso()["peculio"]
    _elegir(robot, "Pasar tiempo con")
    robot.tecla(pygame.K_ESCAPE)
    assert menus_partidas.escribir_ranura(p, "1")
    assert menus_partidas.cargar(p.app, "1")
    robot.frames(2)
    p = robot.p
    s = p.app.pila[-1]
    assert len([q for q in s.visitantes if getattr(q, "_locutorio", None)]) == 1
    MJ.visitas(p)
    assert p.jus_preso()["peculio"] == saldo and "45 minutos" in p.app.pila[-1].titulo
