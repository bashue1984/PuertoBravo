"""Visitantes audibles en los recorridos, sin mezclar calendarios ni duplicar personas."""
import json

import pygame
import pytest

from juego import ciclo_vida as C, i18n
from pruebas.test_comunidades import elegir, partida
from pruebas.test_cronicas_mundo import tomo
from pruebas.test_diario_guerra import diario
from pruebas.test_idiomas_familia_diario import _fragmento, _huecos
from pruebas.test_sanatorios import abrir, preparar


def _voz(robot, tecla=pygame.K_j):
    robot.app.voz.registro.clear()
    robot.tecla(tecla)
    return robot.dicho()


def _senderos(robot):
    p = partida(robot)
    robot.tecla(pygame.K_m)
    elegir(robot, "Vida de otras épocas")
    elegir(robot, "Senderos y climas")
    return p


def test_caminar_entrar_salir_y_cambiar_de_sendero(robot):
    p = _senderos(robot)
    antes = p.mundo, p.pos(), p.dia, p.reloj
    elegir(robot, "Desierto")
    s = p.app.pila[-1]
    assert "J o N" in _voz(robot, pygame.K_F1)
    primera = _voz(robot)
    assert "Nur" in primera and "Mercado de dátiles" in primera and "misma casilla" in primera
    robot.frames(11, dt=.1)
    segunda = _voz(robot, pygame.K_n)
    assert "Nur" in segunda and "Sigue al este" in segunda
    visitas = []
    for _ in range(50):
        s.actualizar(1.)
        texto = _voz(robot)
        if "Nur" not in texto:
            break
        visitas.append(texto)
    assert len([v for v in visitas if "Nur" in v and "dentro" in v]) == 3
    assert any("Selva tropical" in v for v in visitas)
    assert "Nur" not in texto
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Selva tropical")
    assert _voz(robot).count("Nur") == 1
    assert antes == (p.mundo, p.pos(), p.dia, p.reloj)
    datos = json.loads(json.dumps(p.a_dict(), allow_nan=False))
    p.app.empezar_partida(datos)
    assert C.cuerpo(robot.p)["viajeros_epocas"] == C.cuerpo(p)["viajeros_epocas"]


def test_cronicas_no_se_mezclan_ni_caminan_con_el_menu_abierto(robot):
    p = tomo(robot)
    for titulo, nombre, interior in (("Antes de la talla", "Sira", False), ("Edad de Piedra", "Nara", False),
                                     ("Edad del Bronce", "Tora", True), ("Roma, año", "Livia", True),
                                     ("Inglaterra", "Alys", True), ("Tlatelolco", "Xóchitl", True)):
        elegir(robot, titulo)
        elegir(robot, "Explorar el mapa")
        s = p.app.pila[-1]
        primera = _voz(robot)
        assert nombre in primera and "J o N" in _voz(robot, pygame.K_F1)
        robot.tecla(pygame.K_l)
        s.actualizar(10.)
        robot.tecla(pygame.K_ESCAPE)
        assert _voz(robot) == primera
        voces = []
        for _ in range(24):
            s.actualizar(1.)
            voces.append(_voz(robot, pygame.K_n))
        assert all(nombre in v for v in voces)
        assert any("dentro" in v for v in voces) == interior
        assert s.pos == s.puntos[0] and not s.visitados
        robot.tecla(pygame.K_ESCAPE)
        robot.tecla(pygame.K_ESCAPE)


@pytest.mark.parametrize("guerra,anio", [("Primera", "1916"), ("Segunda", "1944")])
def test_mensajera_del_frente_entra_en_refugio_del_mismo_anio(robot, guerra, anio):
    p = diario(robot)
    elegir(robot, guerra)
    elegir(robot, anio)
    elegir(robot, "Vida civil")
    elegir(robot, "Reservar")
    elegir(robot, "Ir al puesto")
    s = p.app.pila[-1]
    assert "J o N" in _voz(robot, pygame.K_F1)
    assert "Vera" in _voz(robot)
    vistos = []
    for _ in range(40):
        s.actualizar(1.)
        texto = _voz(robot, pygame.K_n)
        if "Vera" not in texto:
            break
        vistos.append(texto)
    assert any("dentro" in v for v in vistos)
    assert any("Pasadizos y refugios" in v for v in vistos)
    assert "Vera" not in texto and s.xy() == s.puntos["S"] and s.t["paso"] == 0
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Cuidados y refugios")
    elegir(robot, "Recorrer")
    assert _voz(robot).count("Vera") == 1
    assert not p.j.comunidad.bienestar["refugios"][anio].get("sala_alta")


def test_opcion_y_datos_invalidos(robot):
    p = _senderos(robot)
    p.cfg["viajeros_epocas"] = False
    elegir(robot, "Paso nevado")
    robot.frames(12, dt=.1)
    assert "J o N" not in _voz(robot, pygame.K_F1)
    assert not C.cuerpo(p).get("viajeros_epocas")
    robot.tecla(pygame.K_ESCAPE)
    p.cfg["viajeros_epocas"] = True
    p.datos["historica"][0]["viajeros_epocas"] = [None, {"id": "nieve", "parada": 500}]
    elegir(robot, "Paso nevado")
    assert "J o N" not in _voz(robot, pygame.K_F1)


def test_sonidos_de_entrada_y_salida_sin_frente_en_1929(robot, monkeypatch):
    p, lugar = preparar(robot, "new_calder")
    abrir(p, lugar)
    elegir(robot, "Cuidados y refugios")
    elegir(robot, "Recorrer")
    s = p.app.pila[-1]
    sonidos = []
    monkeypatch.setattr(p.app, "son", lambda k, **kw: sonidos.append((k, kw.get("pan"))))
    for _ in range(20):
        s.actualizar(1.)
        voz = _voz(robot)
        assert "Estela" in voz and "Vera" not in voz
    assert any(k == "paso_npc" and pan < 0 for k, pan in sonidos)
    assert [k for k, _ in sonidos if k.startswith("puerta_")] == ["puerta_entrar", "puerta_salir"]
    antes = dict(C.cuerpo(p)["viajeros_epocas"])
    p.cfg["viajeros_epocas"] = False
    s.actualizar(1.)
    assert C.cuerpo(p)["viajeros_epocas"] == antes and "Estela" not in _voz(robot)


@pytest.mark.parametrize("idioma", ("de", "en", "pl", "pt", "ru", "vi", "zh"))
def test_avisos_traducidos(idioma, monkeypatch):
    tabla = _fragmento(idioma, "viajeros_epocas")
    assert tabla.keys() == _fragmento("en", "viajeros_epocas").keys()
    anterior = i18n.actual()
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    try:
        assert i18n.cargar(idioma) == idioma
        for frase, traduccion in tabla.items():
            assert _huecos(frase) == _huecos(traduccion) and i18n.tr(frase) == traduccion
    finally:
        i18n.cargar(anterior)
