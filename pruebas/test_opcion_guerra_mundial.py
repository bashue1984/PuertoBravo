"""Guerra mundial se elige por partida, independientemente de la guerra de barrios."""
import pygame

from juego import i18n, menus_juego, opciones_dep
from juego.config import POR_DEFECTO
from pruebas.test_183_opciones_dependientes import _opciones, _seccion, _ir


def test_guerra_mundial_en_la_calle_por_separado_y_guardada(robot):
    cfg = robot.app.cfg
    assert POR_DEFECTO["guerra_mundial"] is False
    cfg["permitir_trucos"] = cfg["guerra_calle"] = False
    _opciones(robot)
    m = _seccion(robot, "La calle")
    opcion = _ir(m, "Guerra mundial")
    assert m.opciones[m.i - 1].clave == "guerra_calle"
    assert "sin conexión" in opcion.ayuda and "pacifismo" in opcion.ayuda
    robot.tecla(pygame.K_RIGHT)
    foto = opciones_dep.foto(cfg)
    assert foto["guerra_mundial"] is True and not foto["guerra_calle"]
    assert not cfg["permitir_trucos"] and opcion.texto.startswith("Guerra mundial: sí")
    robot.tecla(pygame.K_LEFT)
    assert cfg["guerra_mundial"] is False and "guerra_mundial" in opciones_dep.diferencias(cfg, foto)


def test_avisos_de_guerra_mundial_en_los_siete_idiomas(monkeypatch):
    textos = (
        "Guerra mundial",
        "Si atacas varias veces a la misma banda rival, te perseguirá por distintos mapas en oleadas sucesivas hasta que mueras o se quede sin combatientes. Solo funciona sin conexión y sin pacifismo. No necesitas trucos ni activar la guerra de barrios. De serie, no.",
        "Guerra mundial. {banda} irá a por ti hasta que caigas o no le quede nadie.",
        "{banda} envía refuerzos. Quedan {n} combatientes.",
        "Guerra mundial. A {banda} no le quedan combatientes.",
    )
    anterior = i18n.actual()
    try:
        with monkeypatch.context() as m:
            for idioma, titulo in (("es", "Guerra mundial"), ("en", "World war"), ("de", "Weltkrieg"),
                                   ("pt", "Guerra mundial"), ("pl", "Wojna światowa"), ("vi", "Chiến tranh thế giới"),
                                   ("zh", "世界大战")):
                m.setenv("PUERTOBRAVO_IDIOMA", idioma)
                assert i18n.cargar() == idioma and i18n.tr(textos[0]) == titulo
                traducidos = [i18n.tr(s) for s in textos[1:]]
                if idioma != "es":
                    assert all(a != b for a, b in zip(textos[1:], traducidos))
                avisos = [s.format(banda="Delta", n=17) for s in traducidos[1:]]
                assert all("Delta" in s for s in avisos) and "17" in avisos[1]
    finally:
        i18n.cargar(anterior)


def test_guerra_mundial_conserva_el_ajuste_solo_en_su_ranura(robot):
    from pruebas.test_224_opciones_por_partida import _al_menu, _partida_con
    app, cfg = robot.app, robot.app.cfg
    cfg["opciones_propias"] = True
    cfg["guerra_mundial"] = cfg["permitir_trucos"] = cfg["guerra_calle"] = False
    _partida_con(robot, "1", guerra_mundial=True)
    _al_menu(robot)
    assert cfg["guerra_mundial"] is False
    assert menus_juego.cargar(app, "1")
    assert cfg["guerra_mundial"] and not cfg["permitir_trucos"] and not cfg["guerra_calle"]
