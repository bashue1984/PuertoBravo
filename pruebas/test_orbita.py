"""Expedición por teclado, memoria entre cuerpos y suministros compartidos."""
import json

import pygame
import pytest

from juego import alianza_alienigena as AA, espiritu_estado as E, orbita, recursos_infinitos as RI
from pruebas.test_182_trucos import _poner
from pruebas.test_comunidades import elegir, fila
from pruebas.test_historica import ir, partida, pasado


def telefono(robot):
    robot.tecla(pygame.K_m)
    elegir(robot, "Vida de otras épocas")


def embarcar(robot):
    telefono(robot)
    elegir(robot, "Estación Meridiano")
    s = robot.p.app.pila[-1]
    assert isinstance(s, orbita.Expedicion)
    return s


def visitar(robot, s, n):
    for k in s.camino(n):
        robot.tecla(k)
    assert s.pos == s.puntos[n]
    robot.tecla(pygame.K_RETURN)


def test_convoy_por_teclado(robot):
    p = partida(robot)
    origin = p.j.x, p.j.y, p.mundo.id
    s = embarcar(robot)
    robot.tecla(pygame.K_i)
    assert p.app.pila[-1] is not s
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is s
    saldos = [RI.disponible(p, k) for k in ("agua", "materiales", "piezas")]
    visitar(robot, s, 4)
    assert s.d["sector"] == 0
    for i, k in enumerate(orbita.SECTORES):
        assert s.clave == k
        robot.tecla(pygame.K_t)
        assert not s.patrulla
        visitar(robot, s, 2)
        robot.tecla(pygame.K_RETURN)
        visitar(robot, s, 1)
        robot.tecla(pygame.K_RETURN)
        visitar(robot, s, 4)
    assert p.app.pila[-1] is not s and s.d["convoyes"] == 1
    assert [RI.disponible(p, k) for k in ("agua", "materiales", "piezas")] == [n + 15 for n in saldos]
    assert (p.j.x, p.j.y, p.mundo.id) == origin
    assert not AA.estado(p).get("confianza")
    elegir(robot, "Estación Meridiano")
    assert p.app.pila[-1].d["sector"] == 0


def test_taller_ayer_y_hoy(robot):
    p = partida(robot)
    pasado(p)
    telefono(robot)
    elegir(robot, "Taller entre épocas")
    p.j.dinero = 100
    antes = p.j.dinero
    compra = fila(p, "Comprar tres")
    elegir(robot, "Comprar tres")
    compra.accion()
    assert p.j.dinero == antes - 75
    elegir(robot, "Fabricar Radar")
    elegir(robot, "Fabricar Arco")
    assert "hist_arco" in p.j.armas
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Estación Meridiano")
    assert p.app.pila[-1].alcance("distancia") == 6
    ir(p, "casa_abuela")
    assert embarcar(robot).d["radar"]


def test_alianza_y_patrullas(robot):
    p = partida(robot)
    ir(p, "mirador_puerto")
    assert AA.rescatar(p, "mirador_puerto")
    inicial = AA.estado(p)["confianza"]
    s = embarcar(robot)
    for i in range(3):
        assert s.d["sector"] == i
        if i:
            robot.tecla(pygame.K_q)
            k = s.blanco
            assert k == ("humano" if i == 1 else "sable")
            while len(s.ruta(k)) > s.alcance("distancia"):
                robot.tecla(s.ruta(k)[0])
            robot.tecla(pygame.K_SPACE)
            assert 0 < s.patrulla[k]["salud"] < 70
            robot.tecla(pygame.K_SPACE)
            assert "Iriax te da las gracias" in robot.dicho()
            assert ("corsarios humanos" if i == 1 else "alienígenas de la Flota Sable") in robot.dicho()
            robot.tecla(pygame.K_SPACE)
            assert not s.patrulla
            assert AA.estado(p)["confianza"] == inicial + i * 15
        visitar(robot, s, 2)
        visitar(robot, s, 1)
        visitar(robot, s, 4)
    assert len(s.patrulla) == 2


def test_atajos_de_la_radio_y_suministros_tras_cargar(robot):
    p = partida(robot)
    _poner(p, "teletransporte_u")
    robot.tecla(pygame.K_m)
    elegir(robot, "Contacto alienígena")
    elegir(robot, "Estación Meridiano")
    s = p.app.pila[-1]
    robot.tecla(pygame.K_u)
    robot.frames(45)
    assert s.pos == s.puntos[1]
    robot.tecla(pygame.K_RETURN)
    robot.tecla(pygame.K_l)
    elegir(robot, "Muelle de chatarra")
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.pos == s.puntos[2]
    robot.tecla(pygame.K_RETURN)
    piezas = RI.disponible(p, "piezas")
    robot.tecla(pygame.K_ESCAPE)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    robot.app.pila[:] = [robot.p]
    s = embarcar(robot)
    assert s.pos == s.puntos[2] and s.destino == 4
    robot.tecla(pygame.K_RETURN)
    assert RI.disponible(robot.p, "piezas") == piezas
    robot.tecla(pygame.K_BACKQUOTE)
    robot.tecla(pygame.K_RETURN)
    assert s.clave == "remolcador"


def test_costes_finitos_e_infinitos_y_orden_caducada(robot):
    p = partida(robot)
    p.j.objetos["materiales_obra"] = 0
    p.j.objetos["componentes_vehiculo"] = 0
    p.sis.agua_campo.dotacion()
    p.j.agua_campo.dotacion = 0
    telefono(robot)
    elegir(robot, "Taller entre épocas")
    elegir(robot, "Fabricar Trabuquete")
    assert "hist_trabuquete" not in p.j.armas
    _poner(p, "agua_infinita", "piezas_infinitas", "materiales_infinitos")
    elegir(robot, "Fabricar Trabuquete")
    assert "hist_trabuquete" in p.j.armas
    elegir(robot, "Fabricar Radar")
    assert E.datos(p)["meridiano"]["radar"]
    assert not any(RI.disponible(p, k) for k in ("agua", "materiales", "piezas"))
    orden = fila(p, "Fabricar Balista").accion
    robot.tecla(pygame.K_ESCAPE)
    orden()
    assert "hist_balista" not in p.j.armas


def test_reservas_visibles_sin_crear_existencias(robot):
    p = partida(robot)
    _poner(p, "materiales_infinitos", "piezas_infinitas")
    robot.tecla(pygame.K_i)
    elegir(robot, "Herramientas y equipo")
    assert fila(p, "Materiales de construcción infinitos").ayuda
    assert "Piezas de máquinas y tecnología infinitas" in fila(p, "Componentes de vehículos").texto
    assert not any(p.j.objetos.get(k) for k in (RI.MATERIAL, RI.COMPONENTES))
    robot.tecla(pygame.K_ESCAPE)
    p.truco_alternar("materiales_infinitos")
    elegir(robot, "Herramientas y equipo")
    assert not any(o.texto.startswith("Materiales de construcción") for o in p.app.pila[-1].opciones)


def test_tregua_y_retirada_no_son_bajas(robot):
    p = partida(robot)
    p.cfg["pacifismo"] = True
    ir(p, "mirador_puerto")
    assert AA.rescatar(p, "mirador_puerto")
    confianza = AA.estado(p)["confianza"]
    s = embarcar(robot)
    visitar(robot, s, 1)
    visitar(robot, s, 4)
    robot.tecla(pygame.K_q)
    original = p.j.salud
    robot.tecla(pygame.K_DOWN)
    assert s.patrulla["humano"]["pos"] == [0, 3] and s.d["salud"] == 100
    robot.tecla(pygame.K_DOWN)
    assert s.d["salud"] == 75
    robot.tecla(pygame.K_SPACE)
    assert s.patrulla["humano"]["salud"] == 70
    for salud in (50, 25, 100):
        pasos = s.ruta(s.blanco)
        robot.tecla(pasos[0] if pasos else s.camino(0)[0])
        assert s.d["salud"] == salud and p.j.salud == original
    assert s.pos == s.puntos[0]
    robot.tecla(pygame.K_t)
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Estación Meridiano")
    assert not p.app.pila[-1].patrulla and AA.estado(p)["confianza"] == confianza


def test_sin_rescate_previo_no_hay_gracias_ni_confianza(robot):
    p = partida(robot)
    s = embarcar(robot)
    visitar(robot, s, 1)
    visitar(robot, s, 4)
    _poner(p, "espiritu_letal")
    p.tru()["espiritu"] = 100
    robot.tecla(pygame.K_SPACE)
    assert not s.patrulla and not AA.estado(p).get("confianza")
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Estación Meridiano")
    assert not p.app.pila[-1].patrulla


@pytest.mark.parametrize("dato,valor", (("filas", ["0#1234"]), ("paradas", ["X"]), ("enemigos", -1)))
def test_mod_con_plano_roto_no_bloquea_el_telefono(robot, monkeypatch, dato, valor):
    p = partida(robot)
    monkeypatch.setitem(p.datos["orbitas"][0], dato, valor)
    assert not AA.opciones_orbita(p)
    telefono(robot)
    assert not any(o.texto.startswith("Estación Meridiano") for o in p.app.pila[-1].opciones)
