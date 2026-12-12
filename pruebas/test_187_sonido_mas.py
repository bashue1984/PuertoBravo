"""Issue 144 (1.8.6): más sonido: enciclopedia, subtítulos, silbar, grabadora, el sonido de cada negocio y el oído."""
from juego import config, sonido_mas as SM


def test_las_opciones():
    assert config.POR_DEFECTO["enciclopedia_sonidos"] is True and config.POR_DEFECTO["subtitulos_sonidos"] is False
    assert config.POR_DEFECTO["perdida_oido"] is False and config.POR_DEFECTO["grabadora"] is True


def test_la_enciclopedia_se_completa(robot):
    p = robot.nueva_partida()
    sm = p.sis.sonido_mas
    n = len(p.j.sonido_mas.oidos)
    p.son("ladrido", xy=p.pos())
    assert "ladrido" in p.j.sonido_mas.oidos and len(p.j.sonido_mas.oidos) >= n
    sm.menu_enciclopedia()
    assert "Enciclopedia" in robot.app.pila[-1].titulo


def test_subtitulos_y_oido(robot):
    p = robot.nueva_partida()
    sm = p.sis.sonido_mas
    p.cfg["subtitulos_sonidos"] = True
    sm.al_sonar("ladrido", p.pos(), {})
    assert "[" in robot.dicho()
    p.cfg["perdida_oido"] = True
    p.j.sonido_mas.oido = SM.AJ("oido_tope")
    kw = {"vol": 1.0}
    sm.al_sonar("ladrido", p.pos(), kw)
    assert kw["vol"] < 1.0
    kw = {"vol": 1.0, "cat": "interfaz"}
    sm.al_sonar("ladrido", p.pos(), kw)
    assert kw["vol"] == 1.0


def test_la_grabadora(robot):
    p = robot.nueva_partida()
    sm = p.sis.sonido_mas
    p.j.dinero = 1000
    sm.comprar_grabadora()
    sm.grabar()
    assert len(p.j.sonido_mas.archivo) == 1 and "igual" in sm.grabar() or len(p.j.sonido_mas.archivo) == 2
    dinero = p.j.dinero
    sm.vender_radio()
    assert p.j.dinero > dinero and "ya tiene" in sm.vender_radio()
