"""Los nombres internos de voz y personaje nunca se traducen al cargar."""
import copy

import pytest
import pygame

from juego import guardado_idiomas as GI, i18n, vida, voces, voces_dialogo, vozgen
from juego import personajes_propios as PP, menus_vida as MV
from juego import ciclo_vida as C, prision_prologo, menus_partidas
from pruebas.test_amistad_infancia import salir
from pruebas.test_personajes_propios_menu import _elegir


@pytest.mark.parametrize("codigo", ["es", "en", "pl", "de", "ru", "pt", "vi", "zh"])
def test_sam_es_identificador_y_no_la_palabra_polaca_para_solo(codigo, monkeypatch):
    idioma = i18n.actual()
    try:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", codigo)
        assert i18n.cargar(codigo) == codigo
        guardado = {"voz": "sam", "personaje": "propio", "nombre_dicho": "sam",
                    "alma": {"eras": {"lineas": {"uno": {"perfiles": {"1929": {"voz": "solo", "personaje": "propio"}}}}}}}
        copia = copy.deepcopy(guardado)
        actual = GI.jugador(guardado)
        assert guardado == copia
        assert actual["voz"] == actual["nombre_dicho"] == "sam"
        assert actual["alma"]["eras"]["lineas"]["uno"]["perfiles"]["1929"]["voz"] == "sam"
        assert GI.jugador({"personaje": "sam", "voz": "dani"})["personaje"] == "sam"
        assert GI.jugador({"personaje": "propio", "voz": "solo"})["voz"] == "sam"
        assert GI.jugador({"personaje": "solo"})["personaje"] == "sam"
        assert GI.jugador({"personaje": "solo"}, [{"id": "solo"}])["personaje"] == "solo"
        for voz in ("dani", "alex", "cris", "mod_voz"):
            assert GI.jugador({"personaje": "propio", "voz": voz})["voz"] == voz
    finally:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", idioma)
        i18n.cargar(idioma)


def _comprobar_sam(p):
    j = p.j
    assert (j.personaje, j.voz, j.genero) == ("propio", "sam", "h")
    assert vozgen.Personaje.de_jugador(j).voz == "sam"
    assert voces.forma(voces.PROTA, "Hola.", j.personaje, j.genero, j.voz) == "@sam_h"
    assert voces_dialogo._voz(p, vozgen.PROTA, {"protagonista": {"sam_h": "prota_sam_h", "dani_h": "prota_dani_h"}}) == "prota_sam_h"


@pytest.mark.parametrize("infancia", [False, True])
def test_perfil_sam_al_empezar_salir_y_volver_a_cargar(robot, infancia):
    app = robot.app
    PP.crear(vida.personaje_propio("Lucas", "Luna", "h", voz="sam"))
    app.cfg["vida_realista"] = False
    app.cfg["velocidad_edad"] = 1.0
    app.cfg["justicia_carcel"] = False
    MV.elegir_personaje(app, infancia=infancia)
    for texto in ("Tus personajes guardados", "Lucas Luna", "Elegir este personaje"):
        _elegir(robot, texto)
    p = app.partida
    _comprobar_sam(p)
    if infancia:
        C.cuerpo(p)["edad_dias"] = 18 * C.ANIO
        p.j.infancia.datos["fase"] = "transicion"
        app.pila[-1].refrescar(False)
        assert prision_prologo.ingresar(p.sis.infancia)
        robot.tecla(pygame.K_ESCAPE)
        p.sis.infancia.bloquear()
        assert isinstance(app.pila[-1], prision_prologo.Escena)
        app.empezar_partida(copy.deepcopy(p.a_dict()))
        p = app.partida
        salir(robot, p)
        _comprobar_sam(p)
    else:
        robot.saltar_dialogos()
    assert menus_partidas.escribir_ranura(p, "1")
    for valor in ("sam", "solo"):
        d = menus_partidas.leer_ranura("1")
        assert d["jugador"]["voz"] == "sam"
        d["jugador"]["voz"] = valor
        app.empezar_partida(d)
        _comprobar_sam(app.partida)
        assert app.partida.a_dict()["jugador"]["voz"] == "sam"
