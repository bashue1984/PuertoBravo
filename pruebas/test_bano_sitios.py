"""Los servicios pertenecen al edificio o transporte actual. No sirven tras bajarse."""
import pygame
import pytest

from ayudas import elegir
from juego import edificios, servicios_calle as sc, sistemas
from pruebas.test_180_tren import _tren_en_marcha
from pruebas.test_171_vuelo import _aparato, _crucero, _vuelo
from pruebas.test_recarga_aspersores import partida, cargas, filas


def abrir(robot, p):
    p.j.bano.ganas = 92
    robot.tecla(pygame.K_i)
    elegir(robot, "Baños")
    ops = p.app.pila[-1].opciones
    assert not any(o.texto.startswith("Marcar baño portátil") for o in ops)
    return ops


@pytest.mark.parametrize("modelo, destino", [("sedan", "Usar el kit de baño portátil"),
                                             ("autobus", "Usar el baño de a bordo"),
                                             ("yate", "Usar el baño de a bordo")])
def test_desde_cualquier_vehiculo_sin_bajarse(robot, modelo, destino):
    p = partida(robot)
    v = p.crear_vehiculo(modelo, *p.pos(), 0, None)
    p._subir(v, False, callar=True)
    assert abrir(robot, p)[0].texto == destino
    assert len(filas(p)) == 2
    elegir(robot, destino)
    assert not p.j.bano.ganas and p.j.stats["banos"] == 1 and p.j.veh is v


def test_al_bajar_no_se_puede_reutilizar_el_servicio_ni_la_recarga(robot):
    p = partida(robot)
    v = p.crear_vehiculo("sedan", *p.pos(), 0, None)
    p._subir(v, False, callar=True)
    usar = abrir(robot, p)[0].accion
    recargar = filas(p)[0].accion
    p.salir_vehiculo(forzado=True)
    assert p.j.veh is None
    usar()
    recargar()
    assert p.j.bano.ganas == 92 and cargas(p) == [0, 0]


def test_tren_sin_vehiculo_de_calle(robot):
    p = partida(robot)
    c = _tren_en_marcha(robot, p)
    assert p.j.veh is None
    ops = abrir(robot, p)
    assert ops[0].texto == "Usar el baño de a bordo"
    elegir(robot, "Recargar Esparcidor")
    assert cargas(p) == [1, 0] and not p.j.bano.ganas
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is c


def test_travesia_aerea(robot):
    p = _vuelo(robot)
    p.cfg["vida_realista"] = True
    v, _ = _aparato(p)
    c = _crucero(robot, p, v, "monteferro")
    ops = abrir(robot, p)
    assert ops[0].texto == "Usar el kit de baño portátil"
    elegir(robot, ops[0].texto)
    assert not p.j.bano.ganas and c in p.app.pila


def test_todos_los_edificios_y_solo_los_bares_y_similares_cobran(robot):
    p = partida(robot)
    p.j.bano.ganas = 70
    servicio = p.sis.bano
    nuevos = 0
    for mapa in p.mapas.values():
        for l in mapa.lugares.values():
            if edificios.es_edificio(l):
                assert servicio.tiene(l) and servicio.opciones_lugar(l), l.id
                if l.tipo not in ("casa", "casa_pareja") and l.id != "mf_prision":
                    assert sc.publico(l)
                if l.tipo not in ("bar", "taberna") and servicio.precio(l) == 0:
                    nuevos += 1
            elif l.tipo in ("salida", "fuente"):
                assert not servicio.tiene(l)
    assert nuevos > 10


def test_desde_cualquier_habitacion_de_casa(robot):
    p = partida(robot)
    l = p.lugares["casa_abuela"]
    sala = sistemas.Interior(p, l, {})
    p.app.abrir(sala)
    assert abrir(robot, p)[0].texto == "Ir al baño"
    elegir(robot, "Recargar Pulverizador")
    assert not p.j.bano.ganas and cargas(p) == [0, 1] and sala in p.app.pila


@pytest.mark.parametrize("modelo", ["sedan", "autobus"])
def test_buscar_usa_su_equipo_antes_de_marcar_un_destino(robot, modelo):
    p = partida(robot, ir_al_bano="realista", bano_reaccion="buscar")
    v = p.crear_vehiculo(modelo, *p.pos(), 0, None)
    p._subir(v, False, callar=True)
    ruta = p.gps
    p.j.bano.ganas = 89.9
    p.sis.bano.pasar(2)
    assert not p.j.bano.ganas and p.gps is ruta and p.j.veh is v
