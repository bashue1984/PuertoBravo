"""Ensayo nativo de las mismas sondas que luego exige la copia compilada."""
import pygame
import pytest

from herramientas import candidato_smoke as S
from herramientas import candidato_smoke_historico as H


def test_sondas_historicas_recorrer_comprar_guardar_servir_y_salir(robot):
    recibo = {"checks": []}
    S.adulto(robot.app, pygame, recibo)
    try:
        H.ejecutar(robot.app, pygame, recibo, S.comprobar, S.elegir)
    finally:
        print(recibo)
    historicas = [c for c in recibo["checks"] if c["name"].startswith("heritage_")]
    assert tuple(c["name"] for c in historicas) == H.COMPROBACIONES
    assert len(historicas) == 10 and all(c["passed"] for c in recibo["checks"])


@pytest.mark.parametrize("rotura,nombre", [
    ("puerta", "heritage_native_entry"),
    ("compra", "heritage_takeaway_native_purchase"),
    ("mesa", "heritage_table_service_native_purchase"),
])
def test_sondas_detectan_fallos_reales_en_recorrido_compra_y_reloj(robot, monkeypatch, rotura, nombre):
    from juego.comercio_local import ComercioLocal

    recibo = {"checks": []}
    S.adulto(robot.app, pygame, recibo)
    if rotura == "puerta":
        p = robot.app.partida
        cambiar = p.cambiar_mapa
        def sin_entrada(mapa, *args, **kwargs):
            if mapa != "lyons_planta_baja":
                return cambiar(mapa, *args, **kwargs)
        monkeypatch.setattr(p, "cambiar_mapa", sin_entrada)
    elif rotura == "compra":
        monkeypatch.setattr(ComercioLocal, "comprar", lambda *args, **kwargs: {"ok": True})
    else:
        monkeypatch.setattr(ComercioLocal, "esperar", lambda *args, **kwargs: True)
    with pytest.raises(RuntimeError, match=nombre):
        H.ejecutar(robot.app, pygame, recibo, S.comprobar, S.elegir)
    assert recibo["checks"][-1]["name"] == nombre
    assert recibo["checks"][-1]["passed"] is False
