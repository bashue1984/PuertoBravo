"""Ensayo temporal de integración: conserva el orden exacto de las sondas."""
import pygame
from herramientas import candidato_smoke as S
from herramientas import candidato_smoke_historico as H


def test_orden_completo_de_sondas_con_app_nativa(robot):
    recibo = {"checks": []}
    for sonda in (S.infancia, S.infancia_publica, S.adulto, S.vida_publica):
        sonda(robot.app, pygame, recibo)
    H.ejecutar(robot.app, pygame, recibo, S.comprobar, S.elegir)
    nombres = [c["name"] for c in recibo["checks"]]
    assert len(nombres) == len(set(nombres))
    assert all(c["passed"] for c in recibo["checks"])
    assert {"childhood_save_reload", "youth_memory_save_reload", "unarmed_style_save_reload",
            "civic_cafe_native_purchase", *H.COMPROBACIONES} <= set(nombres)
    print(recibo)
