"""La prueba de la maestra es voluntaria. Solo un hechizo logrado abre la conversación."""
import pygame
import pytest

from juego import ciclo_vida as C, i18n, magia
from pruebas.test_182_trucos import _poner
from pruebas.test_comunidades import elegir, fila
from pruebas.test_historica import partida, pasado


def clase(robot):
    p = partida(robot)
    pasado(p)
    _poner(p, "todos_hechizos")
    p.cfg["detalle_voz"] = "poco"
    p.cfg["pacifismo"] = False
    robot.tecla(pygame.K_m)
    elegir(robot, "Vida de otras épocas")
    elegir(robot, "Grimorio")
    return p


@pytest.mark.parametrize("hechizo,efecto", [
    (magia.SUTURA, "cuenco"), (magia.PASO, "círculo de tiza"), (magia.RAYO, "tres lámparas"),
])
def test_pide_demostracion_solo_una_vez_y_responde_a_ambas_respuestas(robot, hechizo, efecto):
    p = clase(robot)
    a = magia.ficha(p, hechizo)
    p.j.foco = 100
    antes = (p.j.arma, p.j.salud, p.pos(), p.objetivo, p.j.estrellas, [(q, q.salud) for q in p.personas])
    elegir(robot, "Aprender " + a["nombre"])
    m = p.app.pila[-1]
    assert "enséñame cómo se hace" in robot.dicho()
    repetir = m.opciones[0].accion
    robot.tecla(pygame.K_SPACE)
    assert efecto in m.titulo and "Impresionante" in m.titulo and "has hecho trampa" in robot.dicho()
    assert p.j.foco == 100 - a["coste"]
    repetir()
    assert p.j.foco == 100 - a["coste"]
    negativa = fila(p, "No, no he").accion
    si = hechizo != magia.PASO
    elegir(robot, "Sí, he" if si else "No, no he")
    assert ("sinceridad" if si else "otra ocasión") in m.titulo
    assert "El universo no tolera las deudas" in robot.dicho()
    assert "otra vida mortal" in m.titulo
    aviso = m.titulo
    negativa()
    assert m.titulo == aviso
    p.app.voz.registro.clear()
    elegir(robot, "Escuchar de nuevo")
    assert "otra vida mortal" in robot.dicho()
    elegir(robot, "Volver")
    assert p.app.pila[-1].titulo == "Grimorio"
    assert not C.cuerpo(p).get("magia")
    assert antes == (p.j.arma, p.j.salud, p.pos(), p.objetivo, p.j.estrellas, [(q, q.salud) for q in p.personas])


def test_no_felicita_sin_foco_y_puede_repetir_o_salir(robot):
    p = clase(robot)
    elegir(robot, "Aprender Sutura")
    m = p.app.pila[-1]
    p.j.foco = 0
    p.app.voz.registro.clear()
    robot.tecla(pygame.K_SPACE)
    assert "falta concentración" in robot.dicho() and "Impresionante" not in robot.dicho()
    assert m.fase == 0 and p.j.foco == 0
    _poner(p, "concentracion_infinita")
    antes = p.j.foco
    robot.tecla(pygame.K_SPACE)
    assert m.fase == 1 and p.j.foco == antes
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1].titulo == "Grimorio"
    assert not C.cuerpo(p).get("magia")


def test_el_menu_viejo_no_permite_lanzar_tras_cambiar_las_reglas_o_salir(robot):
    p = clase(robot)
    elegir(robot, "Aprender Rayo")
    m = p.app.pila[-1]
    p.j.foco = 100
    lanzar = m.opciones[0].accion
    p.cfg["pacifismo"] = True
    lanzar()
    robot.tecla(pygame.K_ESCAPE)
    assert not any("Rayo" in o.texto for o in p.app.pila[-1].opciones)
    p.cfg["pacifismo"] = False
    lanzar()
    assert m.fase == 0 and p.j.foco == 100
    elegir(robot, "Aprender Sutura")
    m = p.app.pila[-1]
    p.truco_alternar("todos_hechizos")
    robot.tecla(pygame.K_SPACE)
    assert m.fase == 0 and p.j.foco == 100
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Practicar como bruja")
    elegir(robot, "Aprender")
    assert magia.aprendidos(p) == [magia.SUTURA]


def test_ingles_la_voz_anuncia_toda_la_advertencia_con_detalle_bajo(robot, monkeypatch):
    p = clase(robot)
    anterior = i18n.actual()
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    try:
        assert i18n.cargar("en") == "en"
        p.app.pila[-1].refrescar(False)
        elegir(robot, "Learn Suture of Light from the teacher")
        assert "Know it already" in robot.dicho()
        robot.tecla(pygame.K_SPACE)
        assert "did you cheat?" in robot.dicho()
        p.app.voz.registro.clear()
        elegir(robot, "Yes, I cheated")
        assert "magic always has a price" in robot.dicho()
        assert "a mortal life will take its place" in robot.dicho()
        assert "saldar la cuenta" not in robot.dicho()
    finally:
        i18n.cargar(anterior)
