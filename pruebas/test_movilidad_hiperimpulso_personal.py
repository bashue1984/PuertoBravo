"""Real jetpack descent controls, impact, equipment and saved falling state."""
import copy
import json
import math

import pygame
import pytest

from juego import hiperimpulso as H, movilidad_personal as MP
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_cheats import _calle_despejada
from pruebas.test_cheats_inventario import _elegir


def _volar(robot, *, equipo=True, modo="jetpack", superficie="calle"):
    p = _partida(robot, vida_realista=False, sin_policia=True, invulnerable=False,
                 vuelo_descenso="hiperimpulso")
    _calle_despejada(p)
    p.objetos = []
    p.mision = p.trabajo = None
    p.j.dinero = MP.PRICE + H.PRICE + 1000
    assert MP.comprar(p)
    if equipo:
        assert H.comprar(p)
    if superficie != "calle":
        mar = next(m for m in p.mapas.values() if m.tipo == "mar" and m.islas)
        p.cambiar_mapa(mar.id, 20, 20)
        if superficie == "isla":
            isla = mar.islas[0]
            p.j.x, p.j.y = isla["x"], isla["y"]
            assert mar.superficie(*p.pos()) == "arena"
        else:
            p.j.x, p.j.y = next((x, y) for x in range(20, int(mar.ancho), 200)
                               for y in range(20, int(mar.alto), 200)
                               if mar.superficie(x, y) == "agua")
    if modo == "libre":
        p.j.objetos.pop(MP.JETPACK)
        _poner(p, MP.CHEAT)
    assert MP.despegar(p, modo)
    robot.frames(60, dt=.05)
    assert MP.activo(p) and MP.altura(p) == MP.CLEARANCE and p.j.veh is None
    return p


def _techo(p):
    return next((l.x + dx, l.y + dy) for l in p.mundo.lugares.values()
                for dx in (-10, -5, 5, 10) for dy in (-10, -5, 5, 10)
                if 0 < l.x + dx < p.mundo.ancho and 0 < l.y + dy < p.mundo.alto
                and p.mundo.superficie(l.x + dx, l.y + dy) == "pared")


@pytest.mark.parametrize("superficie", ["calle", "agua", "isla"])
def test_f_hiperimpulso_aterriza_jetpack_en_xy_real_sin_regalar_proteccion(robot, superficie):
    p = _volar(robot, superficie=superficie)
    jugador, mapa, punto = p.j, p.mundo, p.pos()
    salud, fuel = p.j.salud, MP.guardar(p)["combustible"]
    vehiculos = list(p.vehiculos)
    robot.tecla(pygame.K_f)
    assert p.j is jugador and p.mundo is mapa and p.pos() == punto
    assert not MP.activo(p) and MP.altura(p) == 0 and p.j.veh is None
    assert p.nadando == (superficie == "agua") and not p.buceando
    assert p.j.salud == salud and MP.guardar(p)["combustible"] == fuel
    assert p.j.objetos[MP.JETPACK] == p.j.objetos[H.OBJETO] == 1
    assert p.vehiculos == vehiculos and not p.truco("invencible")
    # Being equipped did not grant protection from subsequent ordinary damage.
    p.danar_jugador(8, None)
    assert p.j.salud < salud
    robot.frames(2, dt=.05)
    assert p.pos() == punto and p.nadando == (superficie == "agua")


def test_inventario_usa_el_modo_hiperimpulso_y_devuelve_control_al_jugador(robot):
    p = _volar(robot)
    punto = p.pos()
    robot.tecla(pygame.K_i)
    _elegir(robot, "Herramientas y equipo")
    _elegir(robot, "Land with hyperdrive")
    assert p.app.pila[-1] is p and not MP.activo(p) and p.pos() == punto


@pytest.mark.parametrize("falta", ["unidad", "jetpack", "suelo"])
def test_hiperimpulso_no_disponible_desciende_fisicamente_sin_salto(robot, falta):
    p = _volar(robot, equipo=falta != "unidad", modo="libre" if falta == "jetpack" else "jetpack")
    if falta == "suelo":
        p.j.x, p.j.y = _techo(p)
    altura, punto = MP.altura(p), p.pos()
    robot.tecla(pygame.K_f)
    assert MP.activo(p) and MP.guardar(p)["fase"] == "aterrizando"
    assert MP.altura(p) == altura and p.pos() == punto
    assert "Descending physically" in robot.dicho()
    robot.frames(2, dt=.05)
    assert MP.activo(p) and MP.altura(p) > 0
    if falta != "suelo":
        assert MP.altura(p) < altura and p.pos() == punto


@pytest.mark.parametrize("protegido", [False, True])
def test_caida_libre_usa_gravedad_y_dano_real_con_reloj_del_mundo_parado(robot, protegido):
    p = _volar(robot)
    _poner(p, "velocidad_mundo", *(('invencible',) if protegido else ()))
    p.tru()["velocidad"] = 0
    p.cfg["vuelo_descenso"] = "caida"
    salud, punto, reloj = p.j.salud, p.pos(), p.t
    fuel = MP.guardar(p)["combustible"]
    robot.tecla(pygame.K_f)
    assert MP.guardar(p)["fase"] == MP.FREEFALL
    robot.frames(2, dt=.05)
    primera = MP.guardar(p)
    robot.frames(2, dt=.05)
    segunda = MP.guardar(p)
    assert 0 < segunda["alt"] < primera["alt"] < MP.CLEARANCE
    assert segunda["vz"] > primera["vz"] > 0 and p.t == reloj
    assert not MP.puede_viajar(p)
    robot.frames(40, dt=.05)
    assert not MP.activo(p) and p.j.veh is None and p.pos() == punto
    assert p.j.salud == salud if protegido else 0 < p.j.salud < salud
    assert MP.guardar(p)["combustible"] == fuel and p.t == reloj


@pytest.mark.parametrize("cambio", ["combustible", "truco", "incapacidad"])
def test_sin_motor_o_incapacitado_no_frena_una_caida_ya_elegida(robot, cambio):
    p = _volar(robot, modo="libre" if cambio == "truco" else "jetpack")
    p.cfg["vuelo_descenso"] = "caida"
    robot.tecla(pygame.K_f)
    robot.frames(2, dt=.05)
    altura, velocidad = MP.altura(p), MP.guardar(p)["vz"]
    if cambio == "combustible":
        p._movilidad_personal["combustible"] = 0
    elif cambio == "truco":
        p.truco_alternar(MP.CHEAT)
    else:
        from juego import equipo_especial
        equipo_especial.estado(p.j)["dormido"] = 10.0
    robot.frames(2, dt=.05)
    assert MP.guardar(p)["fase"] == MP.FREEFALL and MP.altura(p) < altura
    assert MP.guardar(p)["vz"] > velocidad


@pytest.mark.parametrize("disponible", [False, True])
def test_hiperimpulso_puede_rescatar_caida_pero_su_ausencia_no_la_frena(robot, disponible):
    p = _volar(robot, equipo=disponible)
    p.cfg["vuelo_descenso"] = "caida"
    robot.tecla(pygame.K_f)
    robot.frames(4, dt=.05)
    s, punto = MP.guardar(p), p.pos()
    # A second press in the same mode must not reset gravity's accumulated speed.
    robot.tecla(pygame.K_f)
    assert MP.guardar(p)["vz"] == s["vz"] and MP.altura(p) == s["alt"]
    p.cfg["vuelo_descenso"] = "hiperimpulso"
    robot.tecla(pygame.K_f)
    assert p.pos() == punto
    if disponible:
        assert not MP.activo(p) and MP.altura(p) == 0
    else:
        assert MP.guardar(p)["fase"] == MP.FREEFALL
        assert MP.guardar(p)["vz"] == s["vz"] and MP.altura(p) == s["alt"]
        assert "Freefall continues" in robot.dicho()


def test_guardar_carga_fase_y_velocidad_de_caida_aun_sin_jetpack_ni_combustible(robot):
    p = _volar(robot)
    p.cfg["vuelo_descenso"] = "caida"
    robot.tecla(pygame.K_f)
    robot.frames(5, dt=.05)
    p.j.objetos.pop(MP.JETPACK)
    p._movilidad_personal["combustible"] = 0
    guardado = json.loads(json.dumps(p.a_dict()))
    estado = guardado["movilidad_personal"]
    p.cargar_dict(guardado)
    assert MP.activo(p) and MP.guardar(p)["fase"] == MP.FREEFALL
    assert MP.altura(p) == estado["alt"] and MP.guardar(p)["vz"] == estado["vz"]
    robot.frames(2, dt=.05)
    assert MP.altura(p) < estado["alt"] and MP.guardar(p)["vz"] > estado["vz"]
    guardado["movilidad_personal"]["vz"] = float("nan")
    p.cargar_dict(guardado)
    assert MP.activo(p) and math.isfinite(MP.guardar(p)["vz"])


def test_s_abre_un_paracaidas_real_sin_mover_el_punto_ni_inventar_equipo(robot):
    p = _volar(robot)
    p.cfg["vuelo_descenso"] = "caida"
    p.j.paracaidas = 0
    robot.tecla(pygame.K_f)
    robot.frames(2, dt=.05)
    robot.tecla(pygame.K_s)
    assert MP.activo(p) and p.caida is None
    p.j.paracaidas = 1
    alt, punto, salud = MP.altura(p), p.pos(), p.j.salud
    robot.tecla(pygame.K_s)
    assert p.j.paracaidas == 0 and not MP.activo(p) and p.j.veh is None
    assert p.caida["abierto"] and not p.caida["auto"] and p.caida["alt"] == alt
    assert p.caida["desde"] == "vuelo_personal" and p.pos() == punto and p.j.salud == salud
    robot.frames(2, dt=.05)
    assert p.caida["alt"] < alt and p.j.paracaidas == 0


@pytest.mark.parametrize("cambio", ["actor", "mapa"])
def test_impacto_no_mueve_actor_o_mapa_reemplazado_durante_dano(robot, monkeypatch, cambio):
    p = _volar(robot)
    p.cfg["vuelo_descenso"] = "caida"
    robot.tecla(pygame.K_f)
    p._movilidad_personal.update(alt=.1, vz=15)
    danar = p.danar_jugador
    despues = {}

    def cambiar(dano, origen, **kw):
        danar(dano, origen, **kw)
        if cambio == "actor":
            p.j = copy.deepcopy(p.j)
            p.j.x, p.j.y = p.mundo.punto_libre(p.j.x + 300, p.j.y + 300)
        else:
            p.cambiar_mapa("cala_brava", 10, 10)
        despues.update(jugador=p.j, mundo=p.mundo, punto=p.pos(), salud=p.j.salud)

    monkeypatch.setattr(p, "danar_jugador", cambiar)
    MP.paso(p, .05)
    assert despues and p.j is despues["jugador"] and p.mundo is despues["mundo"]
    assert p.pos() == despues["punto"] and p.j.salud == despues["salud"]
    assert not MP.activo(p) and not p.nadando


def test_caida_sin_proteccion_puede_matar_y_no_devuelve_al_paciente_al_impacto(robot):
    p = _volar(robot)
    robot.frames(360, mantener=(pygame.K_d,), dt=.05)
    assert MP.altura(p) > 100
    punto, muertes = p.pos(), p.j.stats["muertes"]
    p.j.blindaje = 0
    p.cfg["vuelo_descenso"] = "caida"
    robot.tecla(pygame.K_f)
    robot.frames(140, dt=.05)
    assert p.j.stats["muertes"] == muertes + 1 and p.transicion
    assert p.pos() != punto and not MP.activo(p) and not p.nadando
