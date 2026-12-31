"""Las protecciones personales se eligen antes de nacer o en el móvil de una partida concreta."""
import copy

import pytest

from juego import config, menus_juego, menus_trucos, trucos
from pruebas.en_ayuda_opciones import _catalogo_ingles
from pruebas.test_182_trucos import _elegir, _partida


FISICA = "sin_discapacidad_fisica"
MENTAL = "sin_discapacidad_mental"


def test_protecciones_personales_independientes_en_salud(robot, monkeypatch):
    p = _partida(robot)
    ingles = _catalogo_ingles(monkeypatch)
    assert config.POR_DEFECTO["discapacidades"] is True
    menus_trucos.menu_categoria(p, next(c for c in trucos.CATEGORIAS if c["id"] == "salud"))
    for clave in (FISICA, MENTAL):
        assert not config.POR_DEFECTO["inicio_" + clave]
        t = trucos.POR_ID[clave]
        assert t["categoria"] == "salud" and t["donde"] == "solo" and t["ayuda"]
        assert ingles[t["nombre"]].startswith("Prevent ")
        assert ingles[t["ayuda"]].startswith("For your character only.")
        assert not p.truco(clave)
        _elegir(robot, t["nombre"])
        assert p.truco(clave)
    _elegir(robot, trucos.POR_ID[FISICA]["nombre"])
    assert not p.truco(FISICA) and p.truco(MENTAL)
    assert p.cfg["discapacidades"]
    p.cfg["permitir_trucos"] = False
    assert not p.truco(MENTAL) and p.truco_guardado(MENTAL)


@pytest.mark.parametrize("infancia,clave", [(True, FISICA), ("prision", MENTAL)])
def test_proteccion_elegida_antes_del_nacimiento(robot, monkeypatch, infancia, clave):
    p = _partida(robot)
    app = robot.app
    menus_juego.opciones(app)
    _elegir(robot, "Trucos")
    _elegir(robot, "Partidas nuevas sin discapacidad " + ("física" if clave == FISICA else "mental"))
    assert app.cfg["inicio_" + clave]
    assert not p.trucos_marcada() and not p.truco(clave)
    sistema = type(p.sis.infancia)
    iniciar = sistema.iniciar
    al_nacer = []

    def comprobar(self, **opciones):
        al_nacer.append((app.partida.truco(FISICA), app.partida.truco(MENTAL)))
        return iniciar(self, **opciones)

    monkeypatch.setattr(sistema, "iniciar", comprobar)
    app.empezar_partida(None, infancia=infancia)
    assert al_nacer == [(clave == FISICA, clave == MENTAL)]
    assert app.partida.trucos_marcada()


def test_inicio_adulto_respeta_permiso_y_al_cargar_conserva_solo_lo_guardado(robot):
    app = robot.app
    app.cfg["permitir_trucos"] = False
    app.cfg["inicio_" + MENTAL] = True
    app.empezar_partida(None)
    assert not app.partida.trucos_marcada() and not app.partida.truco_guardado(MENTAL)
    app.cfg["permitir_trucos"] = True
    app.empezar_partida(None)
    assert app.partida.truco(MENTAL)
    app.partida.truco_alternar(MENTAL)
    app.partida.truco_alternar(FISICA)
    app.empezar_partida(copy.deepcopy(app.partida.a_dict()))
    assert app.partida.truco(FISICA) and not app.partida.truco(MENTAL)
