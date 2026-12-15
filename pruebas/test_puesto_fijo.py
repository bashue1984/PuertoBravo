"""La plaza de la base no es equipaje ni sustituye al vehículo cercano."""
import pygame
import pytest

from juego import puesto_fijo as P
from juego.entidades import Persona
from pruebas.ayudas.menus import elegir
from pruebas.test_sedes_recuperadas import _base_militar, _ciudad, _sede


def crear(robot):
    p, menu = _base_militar(robot)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p
    p.personas = []
    sitio = P._ubicacion(p)
    assert sitio is not None
    return p, sitio[0], sitio[1]


@pytest.mark.parametrize("trucos", [True, False])
def test_f_respeta_el_asiento_sin_vehiculo_ni_objetos(robot, trucos):
    p, x, l = crear(robot)
    p.cfg["permitir_trucos"] = trucos
    pos, inventario = p.pos(), dict(p.j.objetos)
    gps = p.gps
    robot.tecla(pygame.K_f)
    assert P.sentado(p) and p.j.veh is None and p.gps is gps
    p.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_f, mod=0, nueva_pulsacion=False))
    assert P.sentado(p)
    robot.tecla(pygame.K_UP)
    p.app.teclas.add(pygame.K_UP)
    p.caminar(.25)
    p.app.teclas.discard(pygame.K_UP)
    assert p.pos() == pos and p.j.objetos == inventario
    robot.tecla(pygame.K_f)
    assert not P.sentado(p) and p.pos() == pos
    assert p.j.objetos == inventario and p.j.veh is None


@pytest.mark.parametrize("tipo", ["civil", "banda", "policia", "enemigo"])
def test_cualquiera_puede_tomar_el_asiento_y_se_libera(robot, tipo):
    p, x, l = crear(robot)
    q = Persona(tipo, l.x, l.y, nombre="Mar")
    p.personas = [q]
    robot.tecla(pygame.K_f)
    P.actualizar(p)
    assert P.sentado(p)
    robot.tecla(pygame.K_f)
    p.t += 2
    P.actualizar(p)
    assert P._ocupacion(p) is q
    robot.tecla(pygame.K_f)
    assert P._ocupacion(p) is q and "Mar" in robot.dicho()
    p.t += 9
    assert P._ocupacion(p) is None
    robot.tecla(pygame.K_f)
    assert P.sentado(p)
    p.j.x += 20
    assert not P.sentado(p)


def test_el_vehiculo_tiene_prioridad_y_el_menu_permite_sentarse(robot):
    p, x, l = crear(robot)
    v = p.crear_vehiculo("sedan", *p.pos(), 0)
    v.propio, v.cerrado = True, False
    robot.tecla(pygame.K_f)
    assert p.j.veh is v and not P.sentado(p)
    p.salir_vehiculo(forzado=True)
    p.j.x, p.j.y = l.x, l.y
    p.sis.sedes.menu_lugar(p, l)
    elegir(robot, "Tomar asiento")
    assert P.sentado(p)
    x.pop("militar")
    assert not P.sentado(p)
    p.en_servidor = True
    assert not P.entrar(p)



def test_cada_rival_tiene_plaza_antes_del_golpe_y_no_cambia_la_propiedad(robot):
    p, l = _ciudad(robot)
    p.personas = []
    bases = [s for s in p.mundo.lugares.values() if s.tipo == "base_rival"]
    assert bases and l in bases
    for base in bases:
        p.j.x, p.j.y = base.x, base.y
        assert P._ubicacion(p)[1] is base
        assert P.aviso(p, base)
        p.sis.sedes.menu_lugar(p, base)
        elegir(robot, "Tomar asiento")
        assert P.sentado(p) and p._puesto_fijo[3] is base
        robot.tecla(pygame.K_f)
        assert not P.sentado(p) and p.mision is None
    assert not p.sis.sedes.lista() and not p.bp().get("bases_por_tomar")
    local = _sede(p)
    p.j.x, p.j.y = local.x, local.y
    sede = p.sis.sedes.sede_de_lugar(local)
    antes = dict(sede)
    assert not sede.get("militar") and P.entrar(p)
    assert P.sentado(p) and p._puesto_fijo[3] is local
    assert P.salir(p) and sede == antes


@pytest.mark.parametrize("mapa,lugar", list(P.PUBLICOS.items()))
def test_plaza_publica_local_sin_banda_ni_trucos(robot, mapa, lugar):
    p = robot.nueva_partida()
    p.cfg["permitir_trucos"] = False
    p.app.pila[:] = [p]
    p.j.territorios = []
    m = p.mapas[mapa]
    l = m.lugares[lugar]
    assert m.epoca == (1929 if mapa == "new_calder" else None)
    p.mundo, p.j.x, p.j.y = m, l.x, l.y
    p.personas = []
    assert P.aviso(p, l)
    assert P.entrar(p) and P.sentado(p) and p._puesto_fijo[3] is l
    assert P.salir(p)
    q = Persona("civil", l.x, l.y, nombre="Nora")
    p.personas = [q]
    p.t += 2
    p.sis.sedes._al_tiempo(1, 3.)
    assert P._ocupacion(p) is q
    p.en_servidor = True
    assert not P._ocupacion(p) and not P.entrar(p)
