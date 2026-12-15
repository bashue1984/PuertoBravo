"""La plaza de la base no es equipaje ni sustituye al vehículo cercano."""
import copy

import pygame
import pytest

from juego import puesto_fijo as P, ediciones_frente as F, menus_juego
from juego.entidades import Persona
from pruebas.ayudas.menus import elegir
from pruebas.test_182_trucos import _partida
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



def test_f_y_cero_son_independientes_y_no_duplican_el_inventario(robot):
    p, x, l = crear(robot)
    p.truco_hacer("todas_las_armas")
    a = next(F._bases(p, False))
    p.elegir_arma(a["id"])
    antes = copy.deepcopy(p.j.armas)
    menus_juego.menu_armas(p)
    elegir(robot, "Usar como puesto portátil")
    assert F.portatil(p) and not P.sentado(p)
    normal = P.perfil(p)
    assert normal is not None and normal["dano"] > 0
    robot.tecla(pygame.K_f)
    assert P.sentado(p) and "doble" in robot.dicho()
    assert P.perfil(p)["dano"] == 2 * normal["dano"]
    assert p.armas_d[normal["id"]]["dano"] == normal["dano"]
    robot.tecla(pygame.K_0)
    assert P.sentado(p) and not F.portatil(p) and P.perfil(p) == normal
    robot.tecla(pygame.K_0)
    assert P.sentado(p) and F.portatil(p) and P.perfil(p)["dano"] == 2 * normal["dano"]
    robot.tecla(pygame.K_f)
    assert not P.sentado(p) and F.portatil(p) and P.perfil(p) == normal
    robot.tecla(pygame.K_0)
    assert not P.quieto(p) and P.perfil(p) is None and p.j.armas == antes


@pytest.mark.parametrize("modelo", ["sedan", "avioneta", "lancha", "ferro_tranvia"])
def test_techo_temporal_solo_para_este_vehiculo(robot, modelo):
    p = _partida(robot, trucos=False)
    p.app.pila[:] = [p]
    v = p.crear_vehiculo(modelo, *p.pos(), 0, None)
    p._subir(v, False, callar=True)
    if modelo == "avioneta":
        v.fase, v.alt = "vuelo", 200.
    antes = (p.j.arma, copy.deepcopy(p.j.armas), getattr(v, "alt", None), getattr(v, "fase", None))
    assert not P.techo(p)
    robot.tecla(pygame.K_0)
    assert P.techo(p) and P.perfil(p) and "techo" in robot.dicho()
    p.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_0, mod=0, nueva_pulsacion=False))
    assert P.techo(p)
    assert not P.quieto(p) and (p.j.arma, p.j.armas, getattr(v, "alt", None), getattr(v, "fase", None)) == antes
    robot.tecla(pygame.K_0)
    assert not P.techo(p) and P.perfil(p) is None
    robot.tecla(pygame.K_0)
    assert P.techo(p)
    p.salir_vehiculo(forzado=True)
    assert not P.techo(p) and not P.sentado(p) and p.j.armas == antes[1]


@pytest.mark.parametrize("tecla", [pygame.K_LCTRL, pygame.K_RCTRL])
def test_control_y_no_espacio_usa_el_techo_y_no_gasta_el_equipo(robot, tecla, monkeypatch):
    p = _partida(robot, trucos=False)
    p.app.pila[:] = [p]
    v = p.crear_vehiculo("sedan", *p.pos(), 0, None)
    p._subir(v, False, callar=True)
    p.j.arma = "punos"
    antes = copy.deepcopy(p.j.armas)
    sonidos = []
    monkeypatch.setattr(p, "son", lambda s, *a, **kw: sonidos.append(s))
    p.j.t_ataque = 0
    robot.tecla(pygame.K_0)
    perfil = P.perfil(p)
    assert perfil
    robot.tecla(pygame.K_SPACE)
    assert p.j.t_ataque == 0 and perfil["sonido"] not in sonidos
    robot.tecla(tecla)
    assert p.j.t_ataque > 0 and sonidos.count(perfil["sonido"]) == 1
    assert p.j.armas == antes and p.j.arma == "punos"
    p.en_servidor = True
    assert not P.techo(p) and not P.perfil(p)



def test_una_sola_accion_por_pulso_con_valor_doble_y_simple(robot, monkeypatch):
    p, _, _ = crear(robot)
    p.truco_hacer("todas_las_armas")
    p.elegir_arma(next(F._bases(p, False))["id"])
    menus_juego.menu_armas(p)
    elegir(robot, "Usar como puesto portátil")
    robot.tecla(pygame.K_f)
    assert P.sentado(p) and F.portatil(p)
    original = copy.deepcopy(p.j.armas)
    p.cfg["punteria"] = "completa"
    q = Persona("enemigo", p.j.x + 1, p.j.y, nombre="Prueba")
    p.personas = [q]
    p.objetivo = q
    valores = []
    monkeypatch.setattr(p, "danar_persona", lambda actor, valor, *a, **kw: valores.append((actor, valor)))
    monkeypatch.setattr("juego.combate.random.random", lambda: 0.)
    for combinado in (True, False):
        assert F.portatil(p) == combinado and P.sentado(p)
        p.j.t_ataque = 0
        robot.tecla(pygame.K_SPACE)
        assert p.j.t_ataque > 0
        if combinado:
            robot.tecla(pygame.K_0)
    assert len(valores) == 2 and all(o is q for o, _ in valores)
    assert valores[0][1] == pytest.approx(2 * valores[1][1]) and valores[1][1] > 0
    assert p.j.armas == original
