"""Las voces grabadas de los recuerdos del padre (1.8.1): cada recuerdo dice su voz (cem_taxi, con cem_taxi_1, cem_taxi_2...),
sus grabaciones están en la carpeta de la historia principal de cada idioma con el formato de las demás, al abrirlo en la
tumba suenan, y en otro idioma se encuentran las de ese idioma y nunca las españolas."""
import os

import pygame
import pytest

from juego import i18n, menus_museo as MM, mundo, museos as MU, rutas, voces
from juego.menus import Dialogo

# Las frases que se quedan para el lector porque el reconocedor no las entendió (o la traducción lleva formas): ninguna en español
SIN_VOZ = {"es": set(), "en": set()}


def _carpeta(cod):
    return os.path.join(rutas.DATA, "voces", f"historia_principal_{cod}")


@pytest.fixture
def grabadas():
    if not os.path.exists(os.path.join(_carpeta("es"), "cem_taxi_1.ogg")):
        pytest.skip("en esta copia no están las voces del juego")
    MU.configurar(mundo.cargar_datos())
    voces.refrescar()
    yield
    voces.refrescar()


def test_cada_recuerdo_tiene_su_voz_y_sus_grabaciones(grabadas):
    sf = pytest.importorskip("soundfile")
    assert len(MU.RECUERDOS) == 7
    for cod in ("es", "en"):
        for r in MU.RECUERDOS:
            assert r["voz"] == r["id"], r["id"]
            for n in range(len(r["lineas"])):
                archivo = os.path.join(_carpeta(cod), f"{r['voz']}_{n + 1}.ogg")
                if f"{r['voz']}_{n + 1}" in SIN_VOZ[cod]:
                    assert not os.path.exists(archivo)
                    continue
                i = sf.info(archivo)
                assert i.channels == 1 and i.samplerate == 24000 and 0.5 <= i.frames / i.samplerate <= 40, archivo


def test_en_la_tumba_suena_su_grabacion(robot, grabadas):
    p = robot.nueva_partida()
    p.cfg["voces_grabadas"] = True
    voces.refrescar()
    r = MU.RECUERDOS[0]
    MM.escuchar_recuerdo(p, r)
    d = robot.app.pila[-1]
    assert isinstance(d, Dialogo) and d.voces[0] is None                  # el título lo dice el lector
    assert [os.path.basename(v) for v in d.voces[1:]] == [f"cem_taxi_{n}.ogg" for n in range(1, len(r["lineas"]) + 1)]
    assert all(os.path.dirname(v) == _carpeta("es") for v in d.voces[1:])
    while isinstance(robot.app.pila[-1], Dialogo):
        robot.tecla(pygame.K_RETURN)
    assert "taxímetro" in robot.dicho()
    p.cfg["voces_grabadas"] = False                                       # con la opción apagada, todo el lector
    MM.escuchar_recuerdo(p, r)
    assert robot.app.pila[-1].voces is None


def test_en_otro_idioma_las_suyas(monkeypatch, grabadas):
    monkeypatch.setattr(i18n, "actual", lambda: "en")
    voces.refrescar()
    for r in MU.RECUERDOS:
        for n in range(len(r["lineas"])):
            ruta = MU.voz_de(r, n)
            if f"{r['voz']}_{n + 1}" in SIN_VOZ["en"]:
                assert ruta is None
            else:
                assert os.path.dirname(ruta) == _carpeta("en"), ruta
    monkeypatch.setattr(i18n, "actual", lambda: "pl")                    # en polaco, las suyas (PR 86); la que falte la lee el lector, nunca en español
    voces.refrescar()
    rutas_pl = [MU.voz_de(r, n) for r in MU.RECUERDOS for n in range(len(r["lineas"]))]
    assert any(rutas_pl) and all(v is None or os.path.dirname(v) == _carpeta("pl") for v in rutas_pl)
