"""Un solo resultado por apuro. Respeta los destinos, la selección y la atribución de cada falta."""
import pygame
import pytest

from juego import bano, incivismo_npc, seleccion_robo, servicios_calle as sc
from pruebas.test_182_trucos import _poner
from pruebas.test_incivismo_npc import _escena
from pruebas.test_necesidades_npc import _persona
from pruebas.test_recarga_aspersores import partida, cargas
from pruebas.test_servicios_calle import _mundo


def urgente(robot, reaccion="buscar"):
    p = _mundo(robot)
    p.cfg["bano_reaccion"] = reaccion
    p.j.bano.ganas = bano.AJ("urge") - .1
    return p


@pytest.mark.parametrize("valor", ["normal", "antiguo"])
def test_por_defecto_se_avisa_y_no_se_interviene(robot, valor):
    p = urgente(robot, valor)
    destino = p.gps
    p.sis.bano.pasar(2)
    assert p.j.bano.ganas >= bano.AJ("urge") and p.gps is destino
    p.sis.bano.pasar(90)
    assert p.j.suciedad == 100 and not p.j.stats.get("banos")


def test_ir_aqui_se_hace_una_vez_con_testigo_sin_avanzar_el_reloj(robot, monkeypatch):
    p = urgente(robot, "aqui")
    delitos = []
    monkeypatch.setattr(p, "delito", lambda *a, **kw: delitos.append(a))
    monkeypatch.setattr(p, "vg_te_ve", lambda x, y: True)
    reloj = p.reloj
    p.sis.bano.pasar(90, durmiendo=True)
    assert not delitos and p.j.bano.ganas == bano.AJ("urge")
    p.sis.bano.pasar(1)
    assert p.j.bano.ganas == 0 and p.j.stats["banos"] == 1
    p.sis.bano.pasar(2)
    assert delitos == [(1, "hacer tus necesidades en público")] and p.reloj == reloj


@pytest.mark.parametrize("desactivado", ["sin_apuros", "no", "sin_bano"])
def test_sin_accidentes_no_se_actua_automaticamente(robot, desactivado):
    p = urgente(robot, "aqui")
    if desactivado == "sin_bano":
        _poner(p, "sin_bano")
    else:
        p.cfg["ir_al_bano"] = desactivado
    antes = p.j.bano.ganas
    p.sis.bano.pasar(120)
    assert p.j.bano.ganas == (100 if desactivado == "sin_apuros" else antes)
    assert not p.j.suciedad and not p.j.stats.get("banos")


def test_buscar_hace_un_desvio_y_usa_la_cabina_al_llegar(robot):
    p = urgente(robot)
    _poner(p, "teletransporte_u")
    l = sc.cerca(p)
    m = p.fijar_gps(p.j.x + 1, p.j.y + 2, "Misión", auto=True)
    p.sis.bano.bebe(10)
    ruta = p.gps
    assert ruta["cabina"] == l.id and ruta["anterior"] is m and not sc._alcance(p, l)
    p.sis.bano.pasar(1)
    assert p.gps is ruta
    robot.tecla(pygame.K_BACKQUOTE)
    assert sc._alcance(p, l)
    reloj = p.reloj
    p.sis.bano.pasar(1)
    assert p.gps is m and p.j.stats["banos"] == 1
    assert not p.j.bano.ganas and not p.j.puntos_busqueda and p.reloj == reloj


def test_apagar_necesidad_devuelve_destino_anterior(robot):
    p = urgente(robot)
    destino = p.gps
    p.sis.bano.pasar(1)
    assert p.gps["cabina"]
    _poner(p, "sin_bano")
    assert p.gps is destino and not p.j.bano.ganas


def test_cancelar_o_elegir_otro_destino_no_se_deshace(robot):
    p = urgente(robot)
    destino = p.gps
    p.sis.bano.pasar(1)
    assert p.gps["cabina"]
    p.cancelar_gps(hablar=True)
    p.sis.bano.pasar(1)
    assert p.gps is destino
    g = p.fijar_gps(p.j.x + 45, p.j.y, "Nuevo destino")
    p.sis.bano.pasar(90)
    assert p.gps is g and p.j.suciedad == 100


@pytest.mark.parametrize("origen", ["q", "b", "tab"])
def test_apuntar_espera_una_seleccion_valida_y_cercana(robot, monkeypatch, origen):
    p = urgente(robot, "dirigir")
    q, otro = _persona(p), _persona(p)
    q.suciedad = otro.suciedad = 0
    denuncias = []
    monkeypatch.setattr(p, "delito", lambda *a, **kw: denuncias.append(kw["victima"]))
    p.sis.bano.pasar(2)
    assert not denuncias
    q.x += 20
    seleccion_robo.anotar(p, q, origen)
    p.sis.bano.pasar(2)
    assert not denuncias
    q.x -= 20
    p.sis.bano.pasar(2)
    assert denuncias == [q] and q.suciedad == 20 and not otro.suciedad
    assert not p.j.bano.ganas and p.j.stats["banos"] == 1


@pytest.mark.parametrize("motivo", ["pacifismo", "menor", "sin_blanco", "lejos"])
def test_sin_salida_se_intenta_recargar_y_no_hay_infraccion(robot, motivo):
    p = partida(robot, ir_al_bano="realista", bano_reaccion="buscar" if motivo == "lejos" else "dirigir",
                bano_recarga_auto=True, pacifismo=motivo == "pacifismo")
    p.j.bano.ganas = 89.9
    if motivo in ("menor", "pacifismo"):
        q = _persona(p)
        if motivo == "menor":
            q.edad = 15
        seleccion_robo.anotar(p, q, "q")
    p.sis.bano.pasar(2)
    p.sis.bano.pasar(90)
    assert sum(cargas(p)) == 1 and not p.j.bano.ganas and not p.j.puntos_busqueda
    assert not (p.gps or {}).get("bano_auto")


@pytest.mark.parametrize("reaccion", ["normal", "aqui", "dirigir", "buscar"])
def test_peaton_segun_la_opcion_sin_culpar_al_jugador(robot, monkeypatch, reaccion):
    p, q = _escena(robot, monkeypatch)
    p.cfg["bano_reaccion"] = reaccion
    if reaccion != "buscar":
        monkeypatch.setattr(incivismo_npc, "random", lambda: 1.)
    q.ganas_bano = bano.AJ("urge") - .1
    sc.avanzar_npc(p, q, 2, False, "")
    assert (q.ganas_bano == 0) == (reaccion in ("aqui", "dirigir"))
    assert bool(p.j.suciedad) == (reaccion == "dirigir")
    assert not p.j.puntos_busqueda
