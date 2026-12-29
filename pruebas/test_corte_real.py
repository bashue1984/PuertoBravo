"""El salón se limita a la ficción. No cambia el gobierno ni los vínculos de la calle."""
import copy
import json

import pygame
import pytest

from juego import ciclo_vida as C, corte_real, cronicas_mundo, i18n, posesion_estado
from pruebas.test_comunidades import elegir, fila
from pruebas.test_historica import partida
from pruebas.test_idiomas_familia_diario import _fragmento, _huecos


def corte(robot, rol):
    p = partida(robot, adultos=True)
    p.cfg["atraccion"] = "todos"
    cronicas_mundo.abrir(p)
    elegir(robot, "Victoria y la unión")
    elegir(robot, "Gobernar como Victoria" if rol == "victoria" else "Representar a la Corona")
    reino = p.sis.bienestar.estado()["corona"]
    assert reino["rol"] == rol
    return p, reino, p.app.pila[-1]


def test_visita_rechazo_y_gobierno_independiente(robot):
    p, reino, padre = corte(robot, "victoria")
    elegir(robot, "Té en la corte")
    assert not any("Victoria" in o.texto for o in p.app.pila[-1].opciones)
    elegir(robot, "Rey Nilo")
    elegir(robot, "Compartir el té")
    accion = fila(p, "Proponer una cita en el jardín").accion
    elegir(robot, "Proponer una cita en el jardín")
    assert "amistad" in robot.dicho()
    antes = copy.deepcopy(reino)
    accion()
    assert not any("cita" in o.texto or "privado" in o.texto for o in p.app.pila[-1].opciones)
    assert reino == antes
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is padre


def test_cita_y_confirmacion_aparte_sin_premios(robot):
    p, reino, padre = corte(robot, "confidente")
    gobierno = copy.deepcopy(reino)
    fuera = p.j.dinero, p.j.pareja, copy.deepcopy(p.j.relaciones)
    elegir(robot, "Té en la corte")
    elegir(robot, "Reina Victoria")
    elegir(robot, "Compartir el té")
    elegir(robot, "Proponer una cita en el jardín")
    elegir(robot, "Proponer un momento en privado")
    assert p.app.pila[-1].opciones[0].texto.startswith("Volver al salón")
    antes = copy.deepcopy(reino)
    robot.tecla(pygame.K_RETURN)
    assert antes == reino
    elegir(robot, "Proponer un momento en privado")
    elegir(robot, "Aceptar la invitación")
    assert reino["corte"]["confidente"]["victoria"] == "privado"
    assert not any(o.texto.startswith("Proponer") for o in p.app.pila[-1].opciones)
    assert (p.j.dinero, p.j.pareja, p.j.relaciones) == fuera
    assert {k: v for k, v in reino.items() if k != "corte"} == gobierno
    datos = json.loads(json.dumps(p.a_dict(), allow_nan=False))
    p.app.empezar_partida(datos)
    assert robot.p.sis.bienestar.estado()["corona"] == reino


def test_respeta_preferencias_y_rechazo_voluntario(robot):
    p, reino, padre = corte(robot, "confidente")
    p.cfg["atraccion"] = "hombres"
    elegir(robot, "Té en la corte")
    elegir(robot, "Reina Mira")
    elegir(robot, "Compartir el té")
    elegir(robot, "Proponer una cita en el jardín")
    assert reino["corte"]["confidente"]["mira"] == "amistad"
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Rey Elías")
    elegir(robot, "Compartir el té")
    elegir(robot, "Proponer una cita en el jardín")
    elegir(robot, "Seguir como amigos")
    assert reino["corte"]["confidente"]["elias"] == "amistad"


def test_cambios_de_control_y_edad_anulan_la_aceptacion(robot, monkeypatch):
    p, reino, padre = corte(robot, "confidente")
    elegir(robot, "Té en la corte")
    elegir(robot, "Reina Victoria")
    for opcion in ("Compartir el té", "Proponer una cita en el jardín", "Proponer un momento en privado"):
        elegir(robot, opcion)
    aceptar = fila(p, "Aceptar la invitación").accion
    antes = copy.deepcopy(reino["corte"])
    for dic, clave, valor in ((p.cfg, "adultos", False), (p.cfg, "atraccion", "hombres"),
                              (C.cuerpo(p), "edad_dias", 17 * C.ANIO), (reino, "rol", "victoria")):
        previo = dic[clave]
        dic[clave] = valor
        aceptar()
        assert antes == reino["corte"]
        dic[clave] = previo
    monkeypatch.setattr(posesion_estado, "activa", lambda p: True)
    aceptar()
    assert antes == reino["corte"]
    assert not corte_real.opciones(p, reino, lambda: True)


def test_sin_adultos_no_hay_salon_y_la_familia_no_lo_habilita(robot):
    p, reino, padre = corte(robot, "victoria")
    p.cfg["adultos"] = False
    p.cfg["pareja_familiar"] = True
    padre.refrescar(False)
    assert not any(o.texto.startswith("Té en la corte") for o in padre.opciones)
    assert "corte" not in reino


@pytest.mark.parametrize("idioma", ("en", "de", "pl", "pt", "ru", "vi", "zh"))
def test_traducciones_corte(idioma, monkeypatch):
    anterior = i18n.actual()
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    try:
        assert i18n.cargar(idioma) == idioma
        textos = _fragmento(idioma, "corte_real")
        assert set(textos) == set(_fragmento("en", "corte_real"))
        for clave, traducido in textos.items():
            assert traducido.strip() and i18n.tr(clave) == traducido
            assert _huecos(clave) == _huecos(traducido)
    finally:
        i18n.cargar(anterior)
