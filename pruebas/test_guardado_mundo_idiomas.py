"""El cambio de idioma conserva los libros del mundo y los perfiles corporales."""
import copy
import json

import pygame
import pytest

from juego import ciclo_vida as C, i18n, mundo_compartido as MC, guardado_idiomas as GI
from juego import patrimonio_epocas as P, vidas_epocas as V
from herramientas import candidato_smoke_carretera as R, candidato_smoke_espiritu as S


def _cargar_y_viajar(robot, idioma, monkeypatch):
    nativas = {"_adulto": R._adulto, "_al_juego": R._al_juego}
    p = S._adulto(robot.app, pygame, nativas)
    presente = C.cuerpo(p)["id"]
    p.sis.bienestar.estado()
    p.sis.bienestar.recibir_impuestos(23)
    casa = S._ir(p, "pb1929_casa_familiar", pygame, nativas)
    pasado = C.cuerpo(p)["id"]
    p.j.dinero = P.precio(p, casa) + 20
    assert P.comprar(p, casa)
    S._ir(p, "casa_abuela", pygame, nativas)
    guardado = json.loads(json.dumps(p.a_dict(), allow_nan=False))
    original = copy.deepcopy(guardado)
    mundo = MC.capturar(p.j)
    empresa = copy.deepcopy(p.j.empresa[casa.id])
    perfiles = {era: copy.deepcopy(perfil.get("empresa", {}))
                for era, perfil in V.actual(p)["perfiles"].items()}
    dinero, linea = p.j.dinero, V.actual(p)["id"]
    assert empresa["horario"] == "normal" and empresa["emp"] == 0
    anterior = i18n.actual()
    try:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", idioma)
        assert i18n.cargar(idioma) == idioma
        localizado = GI.jugador(guardado["jugador"])
        assert guardado == original, "el transformador modificó el archivo de entrada"
        assert localizado is not guardado["jugador"] and localizado["alma"] is not guardado["jugador"]["alma"]
        robot.app.empezar_partida(guardado)
        p = robot.app.partida
        R._al_juego(robot.app, pygame)
        assert C.cuerpo(p)["id"] == presente and V.actual(p)["id"] == linea
        assert p.j.dinero == dinero and casa.id in p.j.propiedades
        assert p.j.empresa[casa.id] == empresa, "estado de empresa traducido"
        assert MC.capturar(p.j) == mundo, "libro del mundo traducido"
        assert {era: perfil.get("empresa", {})
                for era, perfil in V.actual(p)["perfiles"].items()} == perfiles, "perfil aparcado traducido"
        assert i18n.tr("Opciones") == ("Opciones" if idioma == "es" else i18n._estado["textos"]["Opciones"])
        salida = S._salida_propiedades(p)
        antes = MC.capturar(p.j)
        S._ir(p, "pb1929_casa_familiar", pygame, nativas)
        assert C.cuerpo(p)["id"] == pasado and p.j.dinero == 20
        assert p.j.ropa == i18n.tr("ropa de calle"), "ropa aparcada sin localizar"
        assert p.j.calzado == i18n.tr("zapatillas de calle"), "calzado aparcado sin localizar"
        assert casa.id in p.j.propiedades and p.j.empresa[casa.id] == empresa
        assert all(S._mundo_viaje(p, antes, 3, "presente", "1929", presente, pasado, salida).values())
        # Un antiguo propietario encargado puede cubrir el horario sin plantilla.
        # Ningún otro campo cambia, y otra pulsación restaura el registro entero.
        assert empresa["antiguo_propietario"] and not empresa["emp"]
        p.hon_horario(casa)
        assert p.j.empresa[casa.id] == dict(empresa, horario="ampliado")
        p.hon_horario(casa)
        assert p.j.empresa[casa.id] == empresa
    finally:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", anterior)
        i18n.cargar(anterior)


@pytest.mark.parametrize("idioma", ["es", "en", "pt", "ru", "vi", "pl", "zh"])
def test_guardado_nativo_respeta_estado_estructurado_y_traduce_interfaz(robot, idioma, monkeypatch):
    _cargar_y_viajar(robot, idioma, monkeypatch)


def test_control_original_sin_proteccion_corrompe_el_horario(robot, monkeypatch):
    original = i18n.al_idioma_de_ahora
    def sin_proteccion(obj, respetar=()):
        return original(obj, respetar=tuple(k for k in respetar if k not in MC.CLAVES + ("alma", "empresa")))
    monkeypatch.setattr(i18n, "al_idioma_de_ahora", sin_proteccion)
    with pytest.raises(AssertionError, match="estado de empresa traducido"):
        _cargar_y_viajar(robot, "es", monkeypatch)


def test_control_sin_etiquetas_aparcadas_deja_la_ropa_en_otro_idioma(robot, monkeypatch):
    monkeypatch.setattr(GI, "CAMPOS_VISIBLES", ())
    with pytest.raises(AssertionError, match="ropa aparcada sin localizar"):
        _cargar_y_viajar(robot, "en", monkeypatch)


@pytest.mark.parametrize("idioma", ["es", "en", "pt", "ru", "vi", "pl", "zh"])
def test_guardado_no_traduce_identificadores_de_equipo(idioma, monkeypatch):
    anterior = i18n.actual()
    claves = ("normal", "perforante", "expansiva", "subsonica", "tipo_mod", "normales")
    armas = {str(i): {"municion": clave, "ampliado": True, "reserva": i} for i, clave in enumerate(claves)}
    perfil = {"armas": copy.deepcopy(armas)}
    entrada = {"armas": armas, "alma": {"eras": {"lineas": {"uno": {"perfiles": {"1929": perfil}}}}}}
    copia = copy.deepcopy(entrada)
    try:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", idioma)
        assert i18n.cargar(idioma) == idioma
        salida = GI.jugador(entrada)
        assert entrada == copia
        esperado = copy.deepcopy(armas)
        esperado["5"]["municion"] = "normal"
        assert salida["armas"] == esperado
        assert salida["alma"]["eras"]["lineas"]["uno"]["perfiles"]["1929"]["armas"] == esperado
        assert GI.jugador(salida) == salida
    finally:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", anterior)
        i18n.cargar(anterior)
