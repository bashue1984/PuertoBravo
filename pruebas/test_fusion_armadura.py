"""Fusión opcional del blindaje, guardado por cuerpo y permisos de juego."""
import copy
import json
from types import SimpleNamespace

import pytest

from juego import ciclo_vida as C, inventario, menus_lugar, menus_trucos as MT
from juego import progreso_protegido as PP, trucos as T
from pruebas.test_182_trucos import _elegir, _partida, _poner, _textos
from pruebas.test_espiritu_acciones import preparar
from pruebas.test_posesion_estado import host


def test_activacion_en_el_menu_y_blindaje_que_ya_llevas(robot):
    p = _partida(robot)
    p.j.blindaje = 80
    p.j.blindaje = 40
    assert p.j.blindaje == 40 and not p.trucos_marcada()
    assert PP.FUSION not in C.cuerpo(p)
    MT.menu_principal(p)
    _elegir(robot, "Salud, cuerpo y habilidades")
    _elegir(robot, "Fusión de armadura")
    assert p.truco(PP.FUSION) and p.trucos_marcada()
    assert T.POR_ID[PP.FUSION]["ayuda"]
    for valor in (0, -50, 40, 30, float("nan"), float("inf")):
        p.j.blindaje = valor
        assert p.j.blindaje == 40 and not PP.blindaje_infinito(p)
    assert PP.sufijo(p, "blindaje") == " [fusionado]"
    _elegir(robot, "Fusión de armadura")
    p.j.blindaje = 3
    assert p.j.blindaje == 3 and not PP.sufijo_fusion(p)
    _elegir(robot, "Fusión de armadura")
    assert p.j.blindaje == 40


def test_equipo_posterior_no_suma_lecturas_ni_compras_repetidas(robot):
    p = _partida(robot)
    p.j.blindaje = 0
    _poner(p, PP.FUSION)
    assert PP.FUSION not in C.cuerpo(p)
    p.j.dinero = 10000
    p.truco_hacer("dar_chaleco")
    assert p.j.blindaje == 100 and PP.blindaje_infinito(p)
    for proteccion in sorted(p.datos["protecciones"], key=lambda pr: pr["blindaje"]):
        nombre, precio, valor = (proteccion[k] for k in ("nombre", "precio", "blindaje"))
        antes = p.j.dinero
        menus_lugar._proteccion(p, nombre, precio, valor)
        menus_lugar._proteccion(p, nombre, precio, valor)
        assert p.j.dinero == antes - precio
        assert p.j.blindaje == valor and PP.blindaje_infinito(p)
    assert p.j.blindaje == 200
    p.truco_hacer("dar_chaleco")
    assert p.j.blindaje == 200
    inventario.salud(p)
    assert "Blindaje: 200 [fusionado, infinito]" in _textos(robot)
    assert PP.sufijo(p, "blindaje") == " [fusionado, infinito]"


@pytest.mark.parametrize("blindaje,restante", [(40, 340), (100, 460), (200, 460)])
def test_dano_real_con_tope_o_con_reserva_infinita(robot, monkeypatch, blindaje, restante):
    p = _partida(robot, invulnerable=False)
    p.j.salud_max = p.j.salud = 500
    p.j.blindaje = blindaje
    p.cubierto = None
    p.transicion = False
    monkeypatch.setattr(p, "dificultad", lambda: 1)
    monkeypatch.setattr(p, "nivel", lambda k: 0)
    monkeypatch.setattr(p, "mod_dano", lambda: 1)
    monkeypatch.setattr(p.sis.habilidades, "extra", lambda k: 0)
    monkeypatch.setattr(p.sis.heridas, "al_herido", lambda dano, origen: 0)
    _poner(p, PP.FUSION)
    p.danar_jugador(200, None)
    assert p.j.blindaje == blindaje and p.j.salud == pytest.approx(restante)
    p.truco_alternar(PP.FUSION)
    p.danar_jugador(200, None)
    assert p.j.blindaje == max(0, blindaje - 160)


@pytest.mark.parametrize("realismo", [False, True])
def test_carga_recupera_el_mejor_valor_del_mismo_cuerpo(robot, realismo):
    p = _partida(robot, vida_realista=realismo)
    _poner(p, PP.FUSION)
    p.j.blindaje = 150
    cuerpo = C.cuerpo(p)
    assert cuerpo[PP.FUSION]["persona"] == cuerpo["id"]
    assert cuerpo[PP.FUSION]["infinito"] is True
    datos = copy.deepcopy(p.a_dict())
    json.dumps(datos["jugador"]["ciclo_vida"]["jugador"][PP.FUSION], allow_nan=False)
    datos["jugador"]["blindaje"] = 1
    robot.app.empezar_partida(datos)
    q = robot.app.partida
    assert q.j.blindaje == 150 and PP.blindaje_infinito(q)
    assert q.cfg["vida_realista"] is realismo
    otros = copy.deepcopy(q.j.a_dict())
    otros["ciclo_vida"]["jugador"] = C.nuevo_cuerpo(q, edad=30)
    otros["blindaje"] = 0
    q.j.de_dict(otros)
    assert q.j.blindaje == 0 and not PP.blindaje_infinito(q)
    assert PP.FUSION not in C.cuerpo(q)


@pytest.mark.parametrize("restriccion", ["permiso", "servidor", "amigos"])
def test_sin_permiso_no_se_aplica_ni_se_guardan_mejoras(robot, restriccion):
    p = _partida(robot)
    p.j.blindaje = 40
    _poner(p, PP.FUSION)
    if restriccion == "permiso":
        p.cfg["permitir_trucos"] = False
    elif restriccion == "servidor":
        p.en_servidor, p.sv = True, {"info": {"trucos_nivel": "personaje"}}
    else:
        p.red = SimpleNamespace(conectado=True)
        p._trucos_anfitrion = True
    assert not p.truco(PP.FUSION)
    p.j.blindaje = 200
    p.j.blindaje = 0
    assert p.j.blindaje == 0 and PP.fusion_actual(p) is None
    p.cfg["permitir_trucos"], p.en_servidor, p.red = True, False, None
    assert p.j.blindaje == 40 and not PP.blindaje_infinito(p)


def test_poseer_no_fusiona_el_blindaje_del_anfitrion(robot):
    p = preparar(robot, True)
    p.j.blindaje = 100
    _poner(p, PP.FUSION)
    q = host(p)
    assert p.sis.posesion.entrar(q)
    assert not p.truco(PP.FUSION) and not PP.blindaje_infinito(p)
    assert PP.FUSION not in C.cuerpo(p, q)
    assert p.sis.posesion.liberar()
    assert p.j.blindaje == 100 and PP.blindaje_infinito(p)


def test_apagar_fusion_respeta_el_interruptor_independiente_de_progreso(robot):
    p = _partida(robot)
    _poner(p, PP.TRUCO, PP.FUSION)
    p.j.blindaje = 150
    p.truco_alternar(PP.FUSION)
    p.j.blindaje = 1
    assert p.j.blindaje == 150 and not PP.blindaje_infinito(p)
    p.truco_alternar(PP.TRUCO)
    p.j.blindaje = 1
    assert p.j.blindaje == 1
    _poner(p, PP.FUSION)
    assert p.j.blindaje == 150 and PP.blindaje_infinito(p)


def test_no_da_ventaja_con_registros_ajenos_o_vidas_terminadas(robot):
    p = _partida(robot)
    cuerpo = C.cuerpo(p)
    ajeno = {"v": 1, "persona": "otra", "blindaje": 200, "infinito": True}
    cuerpo[PP.FUSION] = dict(ajeno)
    _poner(p, PP.FUSION)
    p.j.blindaje = 100
    p.j.blindaje = 0
    assert cuerpo[PP.FUSION] == ajeno and p.j.blindaje == 0
    del cuerpo[PP.FUSION]
    p.j.blindaje = 100
    cuerpo["muerto"] = True
    p.j.blindaje = 1
    assert p.j.blindaje == 1 and not PP.blindaje_infinito(p)
