"""Recorrer el inventario real. No se confunden los recursos de la órbita y de la calle."""
import json

import pygame
import pytest

from juego import defensas_psionicas as DP, espiritu, menus_juego, poderes_orbita as PO
from juego import magia, psionica, seleccion_robo as S
from juego.menus import Menu
from pruebas.test_combate_interiores import preparar, abrir, ocupante
from pruebas.test_comunidades import elegir, fila
from pruebas.test_nucleo_leal import partida, miembro, persona, _poner
from pruebas.test_magia_mayor import _calle


def _menu(robot):
    p = robot.p
    p.j.foco = 100
    robot.tecla(pygame.K_i)
    elegir(robot, "Armas")
    elegir(robot, "Hechizos")
    elegir(robot, "Psiónica")
    return p.app.pila[-1]


def test_se_aprende_sin_magia_y_se_activa_sin_volver_a_la_orbita(robot):
    p = partida(robot, epoca_magia=False)
    _menu(robot)
    anterior = fila(p, "Aprender Pantalla").accion
    elegir(robot, "Aprender Pantalla")
    assert PO.tecnicas(p) == {"pantalla"} and p.j.foco == 86
    anterior()
    assert p.j.foco == 86 and not DP.restantes(p, p.j, "pantalla")
    elegir(robot, "Activar Pantalla")
    assert DP.restantes(p, p.j, "pantalla") == 3 and p.j.foco == 70
    elegir(robot, "Activar Pantalla")
    assert p.j.foco == 70
    datos = json.loads(json.dumps(p.a_dict()))
    p.app.pila[:] = [p]
    p.app.empezar_partida(datos)
    p = p.app.partida
    assert PO.tecnicas(p) == {"pantalla"} and not DP.restantes(p, p.j, "pantalla")


@pytest.mark.parametrize("origen", ("q", "tab", "b"))
def test_blancos_en_1929_y_seleccion_caducada(robot, origen):
    p = _calle(robot)
    q = persona(p)
    v = p.crear_vehiculo("sedan", 17, 0, 0, None)
    S.anotar(p, v, origen)
    _menu(robot)
    elegir(robot, "Aprender Pulso")
    elegir(robot, "Activar Pulso")
    assert v.salud < v.salud_max and q.salud == 50
    S.anotar(p, q, origen)
    elegir(robot, "Activar Pulso")
    assert q.salud < 50 and p.j.foco == 46
    antes = v.salud
    p.personas.remove(q)
    elegir(robot, "Activar Pulso")
    assert p.j.foco == 46 and v.salud == antes


def test_nucleo_solo_pierde_puntos_de_entrenamiento(robot):
    p = _calle(robot)
    p.cfg["entrenamiento_nucleo"] = True
    q = miembro(p)
    S.anotar(p, q, "q")
    _menu(robot)
    elegir(robot, "Aprender Pulso")
    elegir(robot, "Activar Pulso")
    r = p.sis.nucleo.asalto
    assert r.pareja == (p.j, q) and 0 < r.puntos[1] < 100 and q.salud == 50


def test_pacifismo_infinito_y_vehiculo_en_uso(robot):
    p = _calle(robot)
    p.cfg["pacifismo"] = True
    _poner(p, "concentracion_infinita")
    v = p.crear_vehiculo("sedan", 17, 0, 0, None)
    p._subir(v, False)
    m = _menu(robot)
    assert not any("Pulso" in o.texto for o in m.opciones)
    elegir(robot, "Aprender Senda")
    elegir(robot, "Activar Senda")
    assert DP.restantes(p, v, "senda") == 2 and p.j.foco == 100


def test_el_escudo_del_local_no_protege_a_un_homonimo_de_la_calle(robot):
    p, l = preparar(robot)
    q = ocupante(p, l, "civil")
    calle = persona(p, nombre=q.nombre)
    sala = abrir(p, l)
    sala.posiciones[q] = 50, 48
    with sala.contexto():
        S.anotar(p, q, "tab")
    _menu(robot)
    elegir(robot, "Aprender Pantalla")
    elegir(robot, "Activar Pantalla")
    with sala.contexto():
        assert DP.restantes(p, q, "pantalla") == 3
    assert p.j.foco == 70 and not DP.restantes(p, calle, "pantalla")


def test_tecnicas_antiguas_y_lectura_de_capitulo_sin_impacto_en_la_calle(robot):
    p = partida(robot)
    a = espiritu.estado(p)
    e = a["meridiano"] = dict(energia=58, poderes=dict(v=1, via="psionica", aprendidos=["pulso", "coraza"], turnos={"pulso": 1}))
    assert PO.tecnicas(p) == {"pulso"}
    q = persona(p)
    S.anotar(p, q, "q")
    p.j.foco = 100
    p.app.abrir(Menu(p.app, "Historia", psionica.opcion(p, estudio=True)))
    elegir(robot, "Psiónica")
    elegir(robot, "Probar Senda")
    assert PO.dominio(p, "senda") == 5 and not DP.restantes(p, q, "senda") and p.j.foco == 80
    elegir(robot, "Aprender Pantalla")
    assert not any(o.texto.startswith("Activar") for o in p.app.pila[-1].opciones)
    assert e["energia"] == 58 and e["poderes"]["turnos"] == {"pulso": 1} and q.salud == 50
    assert PO.tecnicas(p) == {"pulso", "pantalla"}


def test_sin_concentracion_y_con_opcion_apagada(robot):
    p = partida(robot)
    _menu(robot)
    p.j.foco = 0
    elegir(robot, "Aprender Pantalla")
    assert not PO.tecnicas(p)
    p.j.foco = 85
    p.cfg["epoca_orbita"] = False
    elegir(robot, "Aprender Pantalla")
    assert p.j.foco == 85 and not PO.tecnicas(p)
    p.app.pila[:] = [p]
    menus_juego.menu_armas(p)
    elegir(robot, "Hechizos")
    assert not any(o.texto.startswith("Psiónica") for o in p.app.pila[-1].opciones)


@pytest.mark.parametrize("tecla", (pygame.K_LCTRL, pygame.K_RCTRL))
def test_lanzar_desde_el_asiento_y_proteger_otro_coche(robot, tecla):
    p = _calle(robot)
    _poner(p, "armas_desde_vehiculo")
    v = p.crear_vehiculo("sedan", 15, 0, 0, None)
    p._subir(v, False)
    destino = p.crear_vehiculo("sedan", 18, 0, 0, None)
    S.anotar(p, destino, "tab")
    p.j.t_ataque = 0
    p.elegir_arma(magia.SUTURA)
    destino.salud = 24
    robot.tecla(tecla)
    assert destino.salud == destino.salud_max
    _menu(robot)
    elegir(robot, "Aprender Senda")
    elegir(robot, "Activar Senda")
    assert DP.restantes(p, destino, "senda") == 2 and not DP.restantes(p, v, "senda")


def test_aprender_en_tierra_y_usar_en_el_equipo_de_orbita(robot):
    p = partida(robot)
    _menu(robot)
    elegir(robot, "Aprender Senda")
    energia = dict(salud=100, energia=82)
    PO.abrir(p, energia, lambda: True, lambda t: None)
    elegir(robot, "Elegir Psiónica")
    elegir(robot, "Activar Senda")
    assert energia["energia"] == 62 and PO.evadir(p, energia)
    assert p.j.foco == 84 and not DP.restantes(p, p.j, "senda")


def test_practica_desde_cero_hasta_cien_sin_curso_y_sin_duplicar(robot):
    p = partida(robot)
    _poner(p, "concentracion_infinita")
    _menu(robot)
    assert not PO.dominio(p, "pantalla")
    for n in range(20):
        prefijo = "Probar Pantalla de inercia. Dominio, %d%%." % (n * 5)
        anterior = fila(p, prefijo).accion
        elegir(robot, prefijo)
        anterior()
        assert PO.dominio(p, "pantalla") == 5 * (n + 1)
        if n < 19:
            elegir(robot, "Probar Pantalla")
            assert PO.dominio(p, "pantalla") == 5 * (n + 1)
        cargas = DP.restantes(p, p.j, "pantalla")
        assert 1 <= cargas <= 3
        for _ in range(cargas):
            DP.absorber(p, p.j, 2)
    assert PO.tecnicas(p) == {"pantalla"} and PO.dominio(p, "senda") == 0
    assert not any("Probar Pantalla" in o.texto for o in p.app.pila[-1].opciones)
    elegir(robot, "Activar Pantalla")
    assert DP.restantes(p, p.j, "pantalla") == 3
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    assert PO.dominio(robot.p, "pantalla") == 100


def test_pulso_a_cero_no_cobra_si_no_hay_blanco(robot):
    p = _calle(robot)
    _menu(robot)
    elegir(robot, "Probar Pulso")
    assert PO.dominio(p, "pulso") == 0 and p.j.foco == 100
    q = persona(p)
    S.anotar(p, q, "q")
    elegir(robot, "Probar Pulso")
    assert q.salud == 49 and PO.dominio(p, "pulso") == 5 and p.j.foco == 82
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    assert PO.dominio(robot.p, "pulso") == 5


def test_orbita_ensayo_a_cero_escudo_remiendo_y_cambio_de_especialidad(robot):
    p = partida(robot)
    e = dict(salud=100, energia=100)
    PO.abrir(p, e, lambda: True, lambda texto: None)
    elegir(robot, "Elegir Psiónica")
    elegir(robot, "Probar Pantalla")
    assert PO.blindaje(p, e) == 1 and e["energia"] == 84 and PO.dominio(p, "pantalla") == 5
    PO.gastar_turno(e)
    assert PO.blindaje(p, e) == 0
    elegir(robot, "Elegir Magia estelar")
    elegir(robot, "Sí, cambiar")
    elegir(robot, "Probar Remiendo")
    assert e["energia"] == 84 and PO.dominio(p, "remiendo") == 0
    e["salud"] = 80
    elegir(robot, "Probar Remiendo")
    assert e["salud"] == 81 and e["energia"] == 64 and PO.dominio(p, "remiendo") == 5
    p.app.pila[:] = [p]
    _menu(robot)
    assert fila(p, "Probar Pantalla de inercia. Dominio, 5%.")
