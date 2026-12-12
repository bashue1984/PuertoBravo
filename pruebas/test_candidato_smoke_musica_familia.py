"""Ensayo con App real; la distribución repite estas sondas solo con módulos pyc."""
import pygame
import pytest

from herramientas import candidato_smoke as S
from herramientas import candidato_smoke_musica_personal as M
from herramientas import candidato_smoke_familia_diario as F


def _ejecutar(modulo, robot):
    recibo = {"checks": [{"name": "anterior", "passed": True}]}
    args = (S.responder_laser,) if modulo is F else ()
    modulo.ejecutar(robot.app, pygame, recibo, S.comprobar, S.elegir, *args)
    assert recibo["checks"][0] == {"name": "anterior", "passed": True}
    assert tuple(c["name"] for c in recibo["checks"][1:]) == modulo.COMPROBACIONES
    assert all(c["passed"] for c in recibo["checks"])


@pytest.mark.parametrize("modulo", [M, F], ids=["musica", "familia_diario"])
def test_sondas_compilables_con_objetos_nativos(robot, modulo):
    _ejecutar(modulo, robot)


@pytest.mark.parametrize("rotura,nombre", [
    ("sustitucion", "private_ambient_native_decode"),
    ("extraccion", "private_music_update_extraction"),
    ("nombres", "family_birth_named_identity"),
    ("diario", "childhood_journal_native_results"),
])
def test_sondas_rechazan_comportamiento_roto(robot, monkeypatch, rotura, nombre):
    from juego import musica_personal, familia_origen, infancia_diario

    modulo = M if rotura in ("sustitucion", "extraccion") else F
    if rotura == "sustitucion":
        monkeypatch.setattr(musica_personal, "sustituir", lambda ruta: ruta)
    elif rotura == "extraccion":
        monkeypatch.setattr(musica_personal, "es_personal", lambda ruta: False)
    elif rotura == "nombres":
        monkeypatch.setattr(familia_origen, "preparar", lambda p: None)
    else:
        monkeypatch.setattr(infancia_diario, "registrar", lambda *args: False)
    recibo = {"checks": []}
    args = (S.responder_laser,) if modulo is F else ()
    with pytest.raises(RuntimeError, match=nombre):
        modulo.ejecutar(robot.app, pygame, recibo, S.comprobar, S.elegir, *args)
    assert recibo["checks"][-1]["name"] == nombre and not recibo["checks"][-1]["passed"]
