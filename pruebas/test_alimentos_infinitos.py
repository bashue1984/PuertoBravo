"""Comida ilimitada por el inventario y el reloj de la partida local."""
import copy
import json
from types import SimpleNamespace

import pygame
import pytest

from juego import comida_lotes as CL, menus_cocina as MC, alimentos_infinitos as AI
from ayudas import al_juego, elegir, texto
from pruebas.test_171_cocina import _receta
from pruebas.test_182_trucos import _poner
from pruebas.test_comida_peligrosa import base, persona, impactar
from pruebas.test_historica import partida, pasado, ir
from pruebas.test_recarga_aspersores import partida as recarga, cargas


def test_gastar_solo_deja_intactos_los_alimentos_propios():
    comida = {"id": "pan", "cad": 5, "n": 1}
    aseo = {"id": "jabon", "cad": 5, "n": 1}
    j = SimpleNamespace(encima=[comida, aseo], despensa={})
    p = SimpleNamespace(j=j, truco=lambda k: k == "alimentos_infinitos", app=SimpleNamespace(enlace=None),
                        es_anfitrion=lambda: False, online_activo=lambda: False,
                        lote_info=lambda x: {"aseo": x["id"] == "jabon"})
    ajeno = [comida.copy()]
    AI.gastar(p, j.encima, comida)
    AI.gastar(p, j.encima, aseo)
    AI.gastar(p, ajeno, ajeno[0])
    assert j.encima == [comida] and comida["n"] == 1 and not ajeno
    p.en_servidor = True
    AI.gastar(p, j.encima, comida)
    assert not j.encima


def test_reserva_congela_solo_frescos_y_deja_consumir_al_apagar(robot, monkeypatch):
    p = base(robot, monkeypatch)
    fresco = p._lote_de(p.producto("sandwich"), 1)
    podrido = dict(fresco, cad=p.dia - 1)
    plato = dict(plato="sopa", nombre="Sopa", hambre=25, cad=p.dia, n=1)
    p.j.encima[:] = [fresco, podrido]
    p.j.despensa["casa"] = [plato]
    _poner(p, "alimentos_infinitos")
    assert p.comer_lote(p.j.encima, fresco) and fresco["n"] == 1
    assert p.comer_lote(p.j.despensa["casa"], plato) and plato["n"] == 1
    p.dia_nuevo(p.dia + 12)
    assert not CL.caducado(p, fresco) and not CL.caducado(p, plato)
    assert CL.caducado(p, podrido) and not p.pronto_caduca([plato])
    p.truco_alternar("alimentos_infinitos")
    assert p.comer_lote(p.j.encima, fresco) and p.j.encima == [podrido]
    p.dia_nuevo(p.dia + 1)
    assert CL.caducado(p, plato)


def test_teclado_cuatro_estados_f1_guardado_y_lanzamiento(robot, monkeypatch):
    p = base(robot, monkeypatch)
    p.j.encima.clear()
    dinero = p.j.dinero
    robot.tecla(pygame.K_m)
    for etiqueta in ("Trucos", "Sí, ver los trucos", "Dinero y objetos", "Alimentos infinitos"):
        elegir(robot, etiqueta)
    assert p.truco("alimentos_infinitos") and p.trucos_marcada()
    al_juego(robot)
    robot.tecla(pygame.K_m)
    for etiqueta in ("Inventario", "Comida y bebida", "Comida y compra que llevas"):
        elegir(robot, etiqueta)
    p.app.voz.registro.clear()
    robot.tecla(pygame.K_F1)
    assert "reserva" in robot.dicho().lower()
    for estado in ("Fresca", "Podrida", "Envenenada", "Podrida y envenenada"):
        elegir(robot, "Alimentos infinitos")
        elegir(robot, estado)
        assert all("Toallitas" not in texto(o) and "Pastillas de cafeína" not in texto(o)
                   for o in p.app.pila[-1].opciones)
        elegir(robot, "Sándwich envasado")
    assert p.j.dinero == dinero and len(p.j.encima) == 4
    assert [(CL.caducado(p, x), CL.envenenado(x)) for x in p.j.encima] == [
        (False, False), (True, False), (False, True), (True, True)]
    assert all("reserva infinita" in p.lote_txt(x) for x in p.j.encima)
    al_juego(robot)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    q = p.app.partida
    assert q.truco("alimentos_infinitos") and q.j.encima == p.j.encima
    q.dia_nuevo(q.dia + 15)
    assert [(CL.caducado(q, x), CL.envenenado(x)) for x in q.j.encima] == [
        (False, False), (True, False), (False, True), (True, True)]
    original = copy.deepcopy(q.j.encima)
    impactar(q, persona(q), q.j.encima[-1])
    assert q.j.encima == original
    assert q.sis.comida_peligrosa.tirar(q.j.encima[-1]) and q.j.encima == original[:-1]


def test_pacifismo_red_y_menu_caducado(robot, monkeypatch):
    p = base(robot, monkeypatch)
    _poner(p, "alimentos_infinitos")
    p.cfg["pacifismo"] = True
    MC.menu_encima(p)
    elegir(robot, "Alimentos infinitos")
    assert [texto(o) for o in p.app.pila[-1].opciones] == ["Fresca", "Volver"]
    elegir(robot, "Fresca")
    antiguo = next(o for o in p.app.pila[-1].opciones if texto(o).startswith("Sándwich envasado"))
    p.en_servidor = True
    antiguo.accion()
    assert not p.j.encima
    p.en_servidor = False
    p.truco_alternar("alimentos_infinitos")
    antiguo.accion()
    assert not p.j.encima


def test_cocina_sin_compra_y_cambio_de_epoca(robot, monkeypatch):
    p = base(robot, monkeypatch)
    casa = p.lugares["casa_abuela"]
    receta = _receta(p, "tortilla")
    assert not p.hay_cocina(casa) and p.receta_falta(casa, receta)
    _poner(p, "alimentos_infinitos")
    assert p.hay_cocina(casa) and not p.receta_falta(casa, receta)
    assert p.cocinar(casa, receta, mano=0)
    plato, = p.despensa(casa)
    antes = copy.deepcopy(plato)
    assert p.comer_lote(p.despensa(casa), plato) and antes == plato
    p.dia = 1
    AI.reiniciar_dia(p)
    p.dia += 10
    p.eventos.emitir("dia_nuevo", dia=p.dia)
    AI.dia(p)
    assert plato["cad"] == antes["cad"] + 10
    p.truco_alternar("alimentos_infinitos")
    assert p.receta_falta(casa, receta)


@pytest.mark.parametrize("modo", ["amigos", "anfitrion", "enlace", "servidor", "desactivado"])
def test_la_reserva_se_suspende_y_no_alarga_los_dias_omitidos(robot, monkeypatch, modo):
    p = base(robot, monkeypatch)
    _poner(p, "alimentos_infinitos")
    pan = AI.lote(p, p.producto("pan"))
    p.j.encima.append(pan)
    if modo == "amigos":
        monkeypatch.setattr(p, "online_activo", lambda: True)
    elif modo == "anfitrion":
        monkeypatch.setattr(p, "es_anfitrion", lambda: True)
    elif modo == "enlace":
        monkeypatch.setattr(p.app, "enlace", object(), raising=False)
    elif modo == "servidor":
        p.en_servidor = True
    else:
        p.cfg["permitir_trucos"] = False
    assert not AI.activo(p) and not AI.estados(p)
    cad = pan["cad"]
    p.dia += 5
    AI.dia(p)
    assert pan["cad"] == cad and CL.caducado(p, pan)
    AI.gastar(p, p.j.encima, pan)
    assert not p.j.encima


def test_bolsa_llena_estado_invalido_y_dia_uno(robot, monkeypatch):
    p = base(robot, monkeypatch)
    p.dia = 1
    _poner(p, "alimentos_infinitos")
    pan = p.producto("pan")
    podrida = AI.lote(p, pan, "ambas")
    assert CL.caducado(p, podrida) and CL.envenenado(podrida)
    assert AI.lote(p, pan, "otra") is None
    assert AI.lote(p, p.producto("toallitas")) is None
    p.j.encima.append(dict(podrida, n=p.encima_capacidad()))
    p.cfg["comida_peligrosa"] = False
    assert AI.estados(p) == ("fresca",) and AI.lote(p, pan, "ambas") is None
    antes = copy.deepcopy(p.j.encima)
    MC.menu_encima(p)
    for etiqueta in ("Alimentos infinitos", "Fresca", "Sándwich envasado"):
        elegir(robot, etiqueta)
    assert "No cabe otra ración" in robot.dicho() and p.j.encima == antes
    _poner(p, "capacidad_ilimitada")
    elegir(robot, "Sándwich envasado")
    assert p.j.encima[:-1] == antes and p.j.encima[-1]["id"] == "sandwich"
    al_juego(robot)
    p.truco_alternar("alimentos_infinitos")
    assert p.tirar_caducado(p.j.encima) and len(p.j.encima) == 1


def test_legado_de_otra_epoca_vuelve_al_dia_uno_con_bolsa_y_cocina(robot):
    p = partida(robot, epoca_presente="pausa", comida_peligrosa=True)
    assert p.dia == 1
    _poner(p, "alimentos_infinitos", "legado_epocas")
    pasado(p)
    p.dia_nuevo(10)
    fresco = dict(id="pan", cad=13, n=1)
    podrido = dict(id="pan", cad=9, n=1, comida_alterada={"id": "estado"})
    p.j.encima[:] = [fresco, podrido]
    p.j.despensa["casa_abuela"] = copy.deepcopy(p.j.encima)
    ir(p, "casa_abuela")
    assert p.dia == 1 and p.truco("alimentos_infinitos")
    for lotes in (p.j.encima, p.j.despensa["casa_abuela"]):
        assert lotes[0]["cad"] == 4 and lotes[1]["cad"] == -1
        assert CL.caducado(p, lotes[1]) and CL.envenenado(lotes[1])
    p.dia_nuevo(4)
    assert p.j.encima[0]["cad"] == 7 and p.j.despensa["casa_abuela"][0]["cad"] == 7
    pasado(p)
    assert p.dia == 10 and p.j.encima[0]["cad"] == 13
    p.dia_nuevo(16)
    assert p.j.encima[0]["cad"] == 19 and CL.caducado(p, p.j.encima[1])


def test_recargar_no_agota_la_comida_podrida(robot):
    p = recarga(robot, pacifismo=True)
    _poner(p, "alimentos_infinitos")
    p.j.encima.append({"id": "pan", "n": 1, "cad": 19})
    MC.menu_encima(p)
    elegir(robot, "Recargar Esparcidor")
    assert cargas(p) == [1, 0] and p.j.encima == [{"id": "pan", "n": 1, "cad": 19}]
