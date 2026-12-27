"""Fusión opcional del blindaje, guardado por cuerpo y permisos de juego."""
import copy
import json
from types import SimpleNamespace

import pytest

from juego import ciclo_vida as C, menus_trucos as MT, vestuario
from juego import progreso_protegido as PP, trucos as T
from pruebas.test_182_trucos import _elegir, _partida, _poner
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
    p.cfg["proteccion_modo"] = "sencilla"
    p.j.blindaje = 0
    _poner(p, PP.FUSION)
    assert PP.FUSION not in C.cuerpo(p)
    p.j.dinero = 10000
    p.truco_hacer("dar_chaleco")
    assert p.j.blindaje == 100 and PP.blindaje_infinito(p)
    esperado = 100
    for ident in ("pechera", "chaleco_ligero", "chaleco_pesado", "chaleco_discreto"):
        proteccion = p.sis.proteccion.ficha(ident)
        precio, valor = proteccion["precio"], proteccion["blindaje"]
        antes = p.j.dinero
        p.sis.proteccion.comprar(ident, precio)
        p.sis.proteccion.comprar(ident, precio)
        assert p.j.dinero == antes - precio
        esperado += valor
        assert p.j.blindaje == esperado and PP.blindaje_infinito(p)
    p.truco_hacer("dar_chaleco")
    assert p.j.blindaje == esperado
    assert "fusionado, infinito" in p.sis.proteccion.estado_txt()
    assert PP.sufijo(p, "blindaje") == " [fusionado, infinito]"


def test_ropa_y_piezas_acumulan_una_vez_al_cambiar_quitar_guardar_y_recargar(robot):
    p = _partida(robot)
    p.cfg["proteccion_modo"] = "piezas"
    p.j.dinero = 100000
    prot = p.sis.proteccion
    prot.comprar("chaleco_ligero", 10)
    pr = next(x for x in p.datos["prendas"] if x.get("blindaje"))
    vestuario.poner_prenda(p, pr)
    assert p.j.blindaje == 55
    _poner(p, PP.FUSION)
    total = 55 + pr["blindaje"]
    assert p.j.blindaje == total
    for ident in ("casco", "gorra_reforzada", "chaleco"):
        prot.comprar(ident, 10)
        total += prot.aguanta(ident)
        assert p.j.blindaje == total
    for tabla, poner in (("prendas", vestuario.poner_prenda), ("calzado", vestuario.poner_calzado),
                         ("complementos", vestuario.poner_complemento)):
        f = next(x for x in p.datos[tabla] if not x.get("blindaje"))
        poner(p, f)
        poner(p, f)
        total += 1
        assert p.j.blindaje == total
    datos = copy.deepcopy(p.a_dict())
    robot.app.empezar_partida(datos)
    q = robot.app.partida
    assert q.j.blindaje == total
    vestuario.poner_prenda(q, pr)
    q.sis.proteccion.perder()
    assert q.j.blindaje == total
    q.truco_alternar(PP.FUSION)
    assert q.j.blindaje == 0
    _poner(q, PP.FUSION)
    assert q.j.blindaje == total


@pytest.mark.parametrize("blindaje,restante", [(40, 340), (100, 460), (200, 460)])
def test_dano_real_con_tope_o_con_reserva_infinita(robot, monkeypatch, blindaje, restante):
    p = _partida(robot, invulnerable=False, proteccion_modo="sencilla")
    p.j.salud_max = p.j.salud = 500
    p.j.blindaje = blindaje
    p.cubierto = None
    p.transicion = False
    monkeypatch.setattr(p, "dificultad", lambda: 1)
    monkeypatch.setattr(p, "nivel", lambda k: 0)
    monkeypatch.setattr(p, "mod_dano", lambda: 1)
    monkeypatch.setattr(p.sis.habilidades, "extra", lambda k: 0)
    monkeypatch.setattr(p.sis.heridas, "al_herido", lambda dano, origen, zona=None: 0)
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
