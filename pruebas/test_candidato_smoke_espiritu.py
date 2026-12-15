"""Ensayo de las mismas transiciones que se ejecutan contra la biblioteca compilada."""
import copy
import json

import pygame
import pytest

from herramientas import candidato_smoke as S, candidato_smoke_carretera as R
from herramientas import candidato_smoke_espiritu as E


def test_sonda_nativa_de_espiritu_epocas_y_recursos(robot):
    recibo = {"checks": [{"name": "anterior", "passed": True}]}
    previo = copy.deepcopy(recibo["checks"])
    try:
        E.ejecutar(robot.app, pygame, recibo, S.comprobar, S.elegir,
                   {"_adulto": R._adulto, "_al_juego": R._al_juego})
    except RuntimeError:
        pytest.fail(json.dumps(recibo["checks"][-1], ensure_ascii=False))
    assert recibo["checks"][:len(previo)] == previo
    assert tuple(c["name"] for c in recibo["checks"][len(previo):]) == E.COMPROBACIONES
    assert all(c["passed"] for c in recibo["checks"])


@pytest.mark.parametrize("rotura,nombre", [
    ("identidad", "historical_native_distinct_bodies"),
    ("progreso", "spirit_native_reincarnation_body_health_and_world"),
    ("carga", "electric_native_payment_and_charge"),
])
def test_sonda_rechaza_defectos_reales(robot, monkeypatch, rotura, nombre):
    from juego import vidas_epocas as V, doble_recompensa as D, energia_vehiculos as B
    if rotura == "identidad":
        original = V.nuevo_pasado
        def misma_persona(p):
            datos = original(p)
            datos["ciclo_vida"]["jugador"]["id"] = V.C.cuerpo(p)["id"]
            return datos
        monkeypatch.setattr(V, "nuevo_pasado", misma_persona)
    elif rotura == "progreso":
        monkeypatch.setattr(D, "aplicar", lambda p, datos: {})
    else:
        monkeypatch.setattr(B, "cargar", lambda p, v, l: True)
    recibo = {"checks": []}
    with pytest.raises(RuntimeError, match=nombre):
        E.ejecutar(robot.app, pygame, recibo, S.comprobar, S.elegir,
                   {"_adulto": R._adulto, "_al_juego": R._al_juego})
    assert recibo["checks"][-1]["name"] == nombre and not recibo["checks"][-1]["passed"]


@pytest.mark.parametrize("rotura,nombre", [
    ("fondos", "historical_native_distinct_bodies"),
    ("planos", "historical_native_distinct_bodies"),
    ("recibo", "historical_native_distinct_bodies"),
    ("titulo", "historical_native_return_and_world_accounts"),
    ("vivienda_inicial", "historical_native_distinct_bodies"),
    ("doble_ingreso", "historical_native_distinct_bodies"),
    ("titular_ausente", "historical_native_distinct_bodies"),
    ("local_inventado", "historical_native_distinct_bodies"),
    ("fecha_rentas", "historical_native_distinct_bodies"),
    ("ausencia", "historical_native_distinct_bodies"),
    ("reloj", "historical_native_distinct_bodies"),
])
def test_sonda_no_oculta_corrupcion_del_mundo_ni_titulos(robot, monkeypatch, rotura, nombre):
    from juego import viajes_temporales as VT, empresa_temporal as ET
    original = VT.llegar
    def llegada(p, viaje=None):
        hecho = original(p, viaje)
        if hecho:
            numero = ET.consultar(p)["viajes"]["contador"]
            if rotura == "fondos" and numero == 1:
                p.j.comunidad.bienestar["saldo"] += 1
            elif rotura == "planos" and numero == 1:
                ET.estado(p)["planos"]["objeto"] = {"linterna": {"epocas": list(ET.EPOCAS)}}
            elif rotura == "recibo" and numero == 1:
                ET.estado(p)["viajes"]["ultimo"]["cuerpo_destino"] = "otra-persona"
            elif rotura == "vivienda_inicial" and numero == 1:
                p.j.propiedades.remove("casa_abuela")
            elif rotura == "doble_ingreso" and numero == 1:
                salidas = ET.estado(p)["propiedades_pausa"]["salidas"]
                next(iter(salidas.values()))["bienes"].append("casa_abuela")
            elif rotura == "titular_ausente" and numero == 1:
                carteras = ET.estado(p)["patrimonio"]["lineas"]
                next(iter(carteras.values()))["titulos"].pop("casa_abuela")
            elif rotura == "local_inventado" and numero == 1:
                puertas = ET.estado(p)["premisas"]["lineas"]
                next(iter(puertas.values()))["doble"] = {"estado": "activa"}
            elif rotura == "fecha_rentas" and numero == 1:
                ET.estado(p)["propiedades_pausa"]["fecha_rentas"] += 1
            elif rotura == "ausencia" and numero == 1:
                pausas = ET.estado(p)["propiedades_pausa"]["salidas"]
                salida = next(iter(pausas.values()))
                salida["cuerpo"] = "otro-dueno"
            elif rotura == "reloj" and numero == 1:
                ET.estado(p)["relojes"]["epocas"]["presente"]["minutos"] += 1
            elif rotura == "titulo" and numero == 2:
                p.j.propiedades.remove("pb1929_casa_familiar")
        return hecho
    monkeypatch.setattr(VT, "llegar", llegada)
    recibo = {"checks": []}
    with pytest.raises(RuntimeError, match=nombre):
        E.ejecutar(robot.app, pygame, recibo, S.comprobar, S.elegir,
                   {"_adulto": R._adulto, "_al_juego": R._al_juego})
    assert recibo["checks"][-1]["name"] == nombre and not recibo["checks"][-1]["passed"]
