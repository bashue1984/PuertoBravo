"""El teléfono invita al miembro real, sin duplicar peatones ni poner a nadie de servicio a pelear."""
import copy
import json

import pygame
import pytest

from ayudas import al_juego
from juego import menus_juego, necesidades_npc as N, nucleo_estado as NE, reto_distancia
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_cita_nucleo import _pasajera
from pruebas.test_nucleo_leal import miembro, partida


RETO = "Proponer un combate amistoso a "


def _llamar(robot, nombre):
    robot.tecla(pygame.K_m)
    _elegir(robot, "Núcleo leal")
    _elegir(robot, nombre)
    assert RETO + nombre in _textos(robot)
    return robot.app.pila[-1]


def _lejos(robot):
    p = partida(robot)
    q = miembro(p, nombre="Nora")
    q.estado, q.ficha["acepta_entrenar"] = "quieto", True
    m = NE.ficha(p, q)
    mapa = next(mid for mid, mundo in p.mapas.items() if mid != p.mundo.id
                and mundo.tipo in ("ciudad", "pueblo") and getattr(mundo, "epoca", None) != 1929)
    N.guardar(p, [q], mapa)
    p.personas.remove(q)
    return p, m, mapa, N._estado(p)["mapas"][mapa]


def test_llamada_cercana_sin_viaje_y_sin_quitar_salud(robot):
    p = partida(robot)
    q = miembro(p, nombre="Nora")
    q.x += 1
    antes = q.x, q.y, q.salud, p.j.salud
    _llamar(robot, "Nora")
    _elegir(robot, RETO)
    assert p.app.pila[-1] is p and p.sis.nucleo.asalto.pareja == (p.j, q)
    assert (q.x, q.y, q.salud, p.j.salud) == antes


def test_una_mision_cercana_y_un_asalto_en_curso_no_se_interrumpen(robot):
    p = partida(robot)
    q = miembro(p, nombre="Nora")
    otra = miembro(p, nombre="Mel")
    q.tag = "mision"
    menu = _llamar(robot, "Nora")
    _elegir(robot, RETO)
    assert p.app.pila[-1] is menu and not getattr(p.sis.nucleo, "asalto", None)
    q.tag = None
    _elegir(robot, RETO)
    ronda = p.sis.nucleo.asalto
    menu = _llamar(robot, "Mel")
    _elegir(robot, RETO)
    assert p.app.pila[-1] is menu and "entrenamiento pendiente" in robot.dicho()
    assert p.sis.nucleo.asalto is ronda and ronda.pareja == (p.j, q) and otra not in ronda.pareja


def test_otra_ciudad_solo_si_acepta_y_sin_necesitar_trucos(robot):
    p, m, mapa, filas = _lejos(robot)
    p.cfg["permitir_trucos"] = False
    original = m["cuerpo"]
    filas[0]["cuerpo"]["ficha"]["acepta_entrenar"] = False
    antes = copy.deepcopy(filas)
    menu = _llamar(robot, "Nora")
    _elegir(robot, RETO)
    assert p.app.pila[-1] is menu and "prefiere no entrenar" in robot.dicho()
    assert filas == antes and not any(NE.ficha(p, q) is m for q in p.personas)
    filas[0]["cuerpo"]["ficha"]["acepta_entrenar"] = True
    _elegir(robot, RETO)
    q, = [a for a in p.personas if NE.ficha(p, a) is m]
    assert not filas and p.sis.nucleo.asalto.pareja == (p.j, q)
    assert q.ciclo_vida is m["vida"] and NE.identidad(p, q) == original and q.dinero == 73
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    assert len([a for a in p.personas if NE.identidad(p, a) == original]) == 1
    assert not N._estado(p)["mapas"][mapa]


def test_no_duplicar_ni_arrancar_de_un_turno_a_un_miembro_de_fuera(robot):
    p, m, _, filas = _lejos(robot)
    menu = _llamar(robot, "Nora")
    f = filas[0]
    for clave, valor in (("tag", "mision"), ("hostil", True), ("salud", 0), ("estado", "detenido")):
        antes = f.get(clave)
        f[clave] = valor
        _elegir(robot, RETO)
        assert p.app.pila[-1] is menu and filas == [f]
        f[clave] = antes
    filas.append(copy.deepcopy(f))
    _elegir(robot, RETO)
    assert len(filas) == 2 and not any(NE.ficha(p, q) is m for q in p.personas)


def test_epoca_y_opciones_vigentes_al_pulsar(robot):
    p, m, _, filas = _lejos(robot)
    menu = _llamar(robot, "Nora")
    accion = next(o.accion for o in menu.opciones if o.texto.startswith(RETO))
    for clave, valor in (("pacifismo", True), ("entrenamiento_nucleo", False)):
        anterior = p.cfg[clave]
        p.cfg[clave] = valor
        accion()
        assert len(filas) == 1 and p.app.pila[-1] is menu
        p.cfg[clave] = anterior
    m["vida"]["epoca_vida"] = "1929"
    accion()
    assert len(filas) == 1 and not any(NE.ficha(p, q) is m for q in p.personas)
    m["vida"].pop("epoca_vida")
    robot.tecla(pygame.K_ESCAPE)
    accion()
    assert len(filas) == 1 and not getattr(p.sis.nucleo, "asalto", None)


def _a_pie(robot):
    p = partida(robot)
    p.cfg["permitir_trucos"] = False
    q = miembro(p, nombre="Mel")
    q.estado, q.ficha["acepta_entrenar"] = "quieto", True
    m = NE.ficha(p, q)
    dx, dy = next((a, b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))
                  if all(p.mundo.transitable(q.x + a*i/2, q.y + b*i/2) for i in range(21)))
    q.x, q.y = q.x + dx*10, q.y + dy*10
    for semilla in range(100):
        p.j.semilla = semilla
        if reto_distancia._eleccion(p, m, q.ficha, True) == "pie":
            break
    _llamar(robot, "Mel")
    _elegir(robot, RETO)
    assert "acepta y viene a pie" in robot.dicho() and p.app.pila[-1] is p
    return p, m, q


def test_caminar_sigue_el_reloj_y_repetir_la_llamada_no_duplica_el_trayecto(robot):
    p, m, q = _a_pie(robot)
    ruta = p.sis.nucleo.reto
    d = q.dist(*p.pos())
    p.actualizar_personas(0.)
    assert q.dist(*p.pos()) == d and not getattr(p.sis.nucleo, "asalto", None)
    p.actualizar_personas(.05)
    assert 3.5 < q.dist(*p.pos()) < d
    menu = _llamar(robot, "Mel")
    for opcion in (RETO, "Pedir una cita en persona"):
        _elegir(robot, opcion)
        assert "Mel ya está de camino" in robot.dicho()
        assert p.sis.nucleo.reto is ruta and p.app.pila[-1] is menu and q.dist(*p.pos()) > 3.5
    al_juego(robot)
    for _ in range(180):
        p.actualizar_personas(.05)
        if not p.sis.nucleo.reto:
            break
    assert p.sis.nucleo.reto is None and p.sis.nucleo.asalto.pareja == (p.j, q)
    assert [a for a in p.personas if NE.ficha(p, a) is m] == [q] and q.dist(*p.pos()) <= 3.5


@pytest.mark.parametrize("cambio", ["sustituto", "mision", "rechazo", "ofensa"])
def test_abandonar_sin_combatir_si_cambia_la_persona_o_deja_de_estar_libre(robot, cambio):
    p, m, q = _a_pie(robot)
    if cambio == "sustituto":
        p.personas.remove(q)
        otra = miembro(p, nombre="Mel")
        assert NE.ficha(p, otra) is not m
    elif cambio == "mision":
        q.tag = "mision"
    elif cambio == "ofensa":
        q.ficha["ofendido"] = True
    else:
        q.ficha["acepta_entrenar"] = False
    p.actualizar_personas(.05)
    assert p.sis.nucleo.reto is None and not getattr(p.sis.nucleo, "asalto", None)


def test_una_llamada_en_la_sala_usa_a_la_visitante_que_ya_esta_ahi(robot):
    p = partida(robot)
    l = p.lugares["casa_padres"]
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    m = _pasajera(p)
    menus_juego.lugar(p, l)
    _elegir(robot, "Combatir dentro del edificio")
    sala = p.app.pila[-1]
    _llamar(robot, "Vera")
    _elegir(robot, "Pedir una cita en persona")
    q, = [a for a in sala.visitantes if NE.ficha(p, a) is m]
    _llamar(robot, "Vera")
    _elegir(robot, RETO)
    assert p.app.pila[-1] is sala and sala.visitantes.count(q) == 1
    assert p.sis.nucleo.asalto.pareja == (p.j, q) and p.sis.nucleo.asalto.mundo is sala.mundo
