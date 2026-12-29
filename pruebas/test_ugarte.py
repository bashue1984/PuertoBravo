"""El pagaré pertenece a esta vida. La recompensa de la maleta se cobra aparte."""
import copy
import json

import pygame
import pytest

from juego import menus_historica, menus_juego, reparto, vidas_epocas as V
from pruebas.test_comunidades import elegir, fila
from pruebas.test_historica import partida
from pruebas.test_travesia_1912 import abrir


def ficha(p, ident):
    return next(m for m in p.datos["misiones"] if m["id"] == ident)


def llegada(robot, anios=0):
    p = partida(robot)
    abrir(robot, p)
    d = V.actual(p)["titanic"]
    if anios:
        from juego import prensa_trayectoria as prensa
        d["trayectoria"] = {"anio": 1913 + anios, "paso": 0, "ingresos": anios * 10000}
        for a in range(1913, 1913 + anios):
            assert prensa.registrar(p, a, "Vapor", "El puerto vuelve a abrir.", 10000)
        p.j.dinero = anios * 10000
    elegir(robot, "Continuar en 1929")
    p.cfg["mod_dinero"] = False
    return p


def maleta(robot, p, repetir=False):
    # El diálogo de llegada y la entrega usan el motor real, sin repetir la pelea en el muelle.
    m = ficha(p, "nc01")
    p.iniciar_mision(m, repeticion=repetir)
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    assert p.mision["paso"] == 3
    p.mision["paso"] = 5
    p._siguiente_paso()
    assert p.mision["paso"] == 6
    robot.tecla(pygame.K_ESCAPE)
    assert p.mision is None


@pytest.mark.parametrize("anios", [0, 3, 16])
def test_cobro_entrada_inmediato_una_vez_y_voz(robot, monkeypatch, anios):
    p = llegada(robot, anios)
    m = ficha(p, "nc01")
    antes, original = p.j.dinero, copy.deepcopy(m)
    with monkeypatch.context() as parche:
        parche.setattr(p, "voces_activas", lambda: True)
        parche.setattr(reparto.voces, "de_dialogo", lambda *a, **kw: ["voz"] * len(a[2]))
        lineas, voces = reparto.dialogo(p, m, 0, m["pasos"][0])
        assert (voces[2] is None) == bool(anios) and voces[3] == "voz"
        assert ("Aquí no os conoce nadie" in lineas[2][1]) == (not anios)
        if anios:
            assert ("flota" in p.txt(m["resumen"], m)) == (anios == 16)
        lineas, voces = reparto.dialogo(p, m, 6, m["pasos"][6])
        assert (voces[2] is None) == bool(anios)
        assert m == original
    maleta(robot, p)
    assert p.j.dinero == antes + 400 + (0 if anios else 300)
    pago = "Honrar el antiguo" if anios else "Devolver ahora"
    obsoleta = fila(p, pago).accion
    elegir(robot, pago)
    saldo = antes + (100 if anios else 400)
    assert p.j.dinero == saldo and V.actual(p)["pagare_ugarte"]["confianza"] == 50
    obsoleta()
    assert p.j.dinero == saldo
    m2 = ficha(p, "nc02")
    assert "tinta" in reparto.dialogo(p, m2, 0, m2["pasos"][0])[0][0][1]
    maleta(robot, p, True)
    assert p.j.dinero == saldo and V.actual(p)["pagare_ugarte"]["confianza"] == 50
    menus_historica.abrir(p.sis.historica)
    assert "50 de 100" in fila(p, "Pagaré de Remedios").texto


def test_esperar_sin_dinero_recargar_y_pagar_desde_el_movil(robot):
    p = llegada(robot)
    maleta(robot, p)
    elegir(robot, "Dejarlo para")
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    p.app.pila[:] = [p]
    menus_historica.abrir(p.sis.historica)
    elegir(robot, "Pagaré de Remedios")
    p.j.dinero = 299
    elegir(robot, "Devolver ahora")
    assert p.j.dinero == 299 and not V.actual(p)["pagare_ugarte"]["confianza"]
    p.j.dinero = 300
    elegir(robot, "Devolver ahora")
    assert not p.j.dinero and "25 de 100" in fila(p, "Pagaré de Remedios").texto
    assert "saldado" in fila(p, "Pagaré de Remedios").ayuda


@pytest.mark.parametrize("pagar", [True, False])
def test_epilogo_en_el_presente_y_recibo_en_la_pension(robot, pagar):
    p = llegada(robot, 16)
    maleta(robot, p)
    elegir(robot, "Dejarlo para")
    if pagar:
        l = p.lugares["nc_casa_ugarte"]
        p.j.x, p.j.y = l.x, l.y
        menus_juego.lugar(p, l)
        elegir(robot, "Pagaré de Remedios")
        elegir(robot, "Honrar el antiguo")
        assert "25 de 100" in fila(p, "Pagaré de Remedios").texto
        robot.tecla(pygame.K_ESCAPE)
    baul = p.lugares["pb_baul_new_calder"]
    p.cambiar_mapa("puerto_bravo", baul.x, baul.y)
    assert p.j.dinero == 50000
    epilogo = ficha(p, "nce1")
    for k in range(1, 7):
        linea = reparto.dialogo(p, epilogo, k, epilogo["pasos"][k])[0][2][1]
        assert ("recibo" if pagar else "otra versión") in linea
    brindis = reparto.dialogo(p, epilogo, 8, epilogo["pasos"][8])[0]
    assert "timón" in brindis[0][1]
    assert ("recibo" if pagar else "pudo haber sido") in brindis[1][1]
    menus_historica.abrir(p.sis.historica)
    assert not any(o.texto.startswith("Pagaré de Remedios") for o in p.app.pila[-1].opciones)


def test_prestamo_de_una_partida_anterior_se_paga_sin_recibirlo_de_nuevo(robot):
    p = llegada(robot)
    p.completadas.append("nc01")
    p.j.dinero = 800
    menus_historica.abrir(p.sis.historica)
    elegir(robot, "Pagaré de Remedios")
    assert p.j.dinero == 800
    elegir(robot, "Devolver ahora")
    assert p.j.dinero == 500
    nota = V.actual(p)["pagare_ugarte"]
    assert not nota["inmediato"] and nota["confianza"] == 25
    robot.tecla(pygame.K_ESCAPE)
    for ident, k in (("nc02", 0), ("ncf6", 8)):
        m = ficha(p, ident)
        lineas = reparto.dialogo(p, m, k, m["pasos"][k])[0]
        assert "Cumpliste tu palabra" in lineas[0][1] if not k else "Esta llave es tuya" in lineas[1][1]


def test_sin_pagar_el_prestamo_se_perdona_y_no_se_cobra_en_el_epilogo(robot):
    p = llegada(robot)
    maleta(robot, p)
    elegir(robot, "Dejarlo para")
    p.completadas.append("ncf1")
    antes = p.j.dinero
    menus_historica.abrir(p.sis.historica)
    opcion = fila(p, "Pagaré de Remedios")
    assert not opcion.accion and "perdonó" in opcion.ayuda
    assert p.j.dinero == antes
    m = ficha(p, "nce1")
    for k in range(1, 7):
        paso = m["pasos"][k]
        assert reparto.dialogo(p, m, k, paso)[0][2][1] == paso["lineas"][2][1]


def test_encarna_sopesa_otra_linea_antes_de_abrir_el_diario(robot, monkeypatch):
    p = partida(robot)
    m = ficha(p, "nc00")
    paso = m["pasos"][5]
    original = copy.deepcopy(paso)
    monkeypatch.setattr(p, "voces_activas", lambda: True)
    monkeypatch.setattr(reparto.voces, "de_dialogo", lambda *a, **kw: ["pilar1", "encarna", "pilar2"])
    for _ in range(2):
        frases, voces = reparto.dialogo(p, m, 5, paso)
        assert [q for q, _ in frases] == ["Pilar", "Encarna", "Encarna", "Pilar"]
        assert "otra línea temporal" in frases[2][1] and frases[2][1].endswith("Solo el tiempo lo dirá.")
        assert voces == ["pilar1", "encarna", None, "pilar2"]
    monkeypatch.setattr(p, "voces_activas", lambda: False)
    assert reparto.dialogo(p, m, 5, paso) == (frases, None)
    monkeypatch.setattr(reparto.ugarte, "linea", lambda *a, **kw: {"pagare_ugarte": {"pagado": True}})
    assert reparto.dialogo(p, m, 5, paso) == (frases[:2] + frases[3:], None)
    assert paso == original
