"""Ensayo completo de las sondas compiladas de los oficios de barrio."""
import copy
from pathlib import Path
import runpy

import pygame
import pytest

from herramientas import candidato_smoke as S
from herramientas import candidato_smoke_historico as H
from juego import reparto_leche as R, trapero as T

RAIZ = Path(__file__).resolve().parents[1]
CARRETERA = runpy.run_path(str(RAIZ / "herramientas/candidato_smoke_carretera.py"))
BARRIO = runpy.run_path(str(RAIZ / "herramientas/candidato_smoke_oficios_barrio.py"))


def ejecutar(robot, recibo):
    try:
        BARRIO["ejecutar"](robot.app, pygame, recibo, S.comprobar, S.elegir, CARRETERA)
    finally:
        print(recibo)


def test_secuencia_nativa_completa_conserva_cuarenta_y_seis_y_anade_ocho_sondas(robot):
    recibo = {"checks": []}
    S.infancia(robot.app, pygame, recibo)
    S.infancia_publica(robot.app, pygame, recibo)
    S.adulto(robot.app, pygame, recibo)
    S.vida_publica(robot.app, pygame, recibo)
    H.ejecutar(robot.app, pygame, recibo, S.comprobar, S.elegir)
    CARRETERA["ejecutar"](robot.app, pygame, recibo, S.comprobar, S.elegir)
    previo, anterior = copy.deepcopy(recibo["checks"]), robot.app.partida
    ejecutar(robot, recibo)
    assert robot.app.partida is not anterior
    assert recibo["checks"][:len(previo)] == previo
    nuevas = recibo["checks"][len(previo):]
    assert tuple(c["name"] for c in nuevas) == BARRIO["COMPROBACIONES"]
    assert len(nuevas) == 8 and all(c["passed"] for c in recibo["checks"])


@pytest.mark.parametrize("rotura,nombre", [
    ("hogar", "milk_native_household_transfers"),
    ("trapero", "collector_native_exact_sale"),
])
def test_sondas_detectan_saldo_de_hogar_o_transferencia_portatil_omitidos(
        robot, monkeypatch, rotura, nombre):
    if rotura == "hogar":
        entregar = R.RepartoLeche.entregar
        def sin_debito(self, l, solicitud):
            antes = self.j.reparto_leche.datos[self.configuracion()["id"]]["clientes"].get(l.id)
            resultado = entregar(self, l, solicitud)
            if resultado["ok"]:
                self.j.reparto_leche.datos[self.configuracion()["id"]]["clientes"][l.id] = antes
            return resultado
        monkeypatch.setattr(R.RepartoLeche, "entregar", sin_debito)
    else:
        transferir = T.Trapero.transferir
        def sin_transferencia(self, l, solicitud):
            bolsa = list(self.j.mochila)
            resultado = transferir(self, l, solicitud)
            if resultado["ok"] and solicitud.oferta["direccion"] == "vender":
                self.j.mochila[:] = bolsa
            return resultado
        monkeypatch.setattr(T.Trapero, "transferir", sin_transferencia)
    recibo = {"checks": []}
    with pytest.raises(RuntimeError, match=nombre):
        ejecutar(robot, recibo)
    assert recibo["checks"][-1]["name"] == nombre
    assert recibo["checks"][-1]["passed"] is False
