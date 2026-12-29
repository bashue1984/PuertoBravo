"""Las rutas de los recintos son independientes del GPS y de los objetivos de la calle."""
import copy
import math

import pygame
import pytest

from juego import combate_interiores as CI, justicia as J
from pruebas import test_sanatorios as sanatorio
from pruebas.test_181_justicia_carcel import _elegir
from pruebas.test_182_trucos import _poner
from pruebas.test_interiores_fisicos import preparar, abrir
from pruebas.test_plano_prision import _adulto
from pruebas.test_prision_prologo import entrar
from pruebas.test_regreso_monteferro import escapar, visitar
from pruebas.test_teletransporte_prision import preparar as con_guardia


def elegir(robot, s, ident):
    z = next(z for z in s.mundo.plano.puntos if z["id"] == ident)
    robot.tecla(pygame.K_l if s.plano else pygame.K_g)
    _elegir(robot, z["nombre"])
    assert robot.app.pila[-1] is s
    return z["x"], z["y"]


def recorrer(robot, s, fin, pasos=480):
    robot.tecla(pygame.K_u)
    inicio = s.xy
    for _ in range(pasos):
        antes = s.xy
        robot.frames(1, dt=.05)
        assert s.mundo.transitable(*s.xy)
        assert math.dist(antes, s.xy) < .55
        if math.dist(s.xy, fin) <= .35:
            break
    assert inicio != s.xy and math.dist(s.xy, fin) <= .35
    robot.frames(4, dt=.05)
    assert math.dist(s.xy, fin) <= .35


@pytest.mark.parametrize("modo", ["prologo", "adulto", "regreso", "visita"])
def test_acento_y_mayus_u_se_quedan_en_el_plano(robot, modo):
    if modo == "regreso":
        p, l = escapar(robot)
        s = visitar(robot, p, l)
    elif modo == "visita":
        p = robot.nueva_partida()
        l = p.lugares[J.PRISION]
        if p.mundo.id != l.mapa:
            p.cambiar_mapa(l.mapa, l.x, l.y)
        p.teletransportar(l.x, l.y)
        assert CI.abrir(p, l)
        s = p.app.pila[-1]
        assert s.visita is None
    else:
        p, s = entrar(robot) if modo == "prologo" else _adulto(robot)
    p.cfg["permitir_trucos"] = True
    _poner(p, "teletransporte_u")
    antes = p.pos(), p.mundo, p.jus_preso(), p.j.dinero
    gps = p.gps = {"dest": (116., 302.)}
    p.paseo_auto = True
    for ident, k, mod in (("taller", pygame.K_BACKQUOTE, 0), ("patio", pygame.K_u, pygame.KMOD_SHIFT)):
        fin = elegir(robot, s, ident)
        robot.tecla(k, mod)
        assert s.xy == fin and s.destino is None
        assert s.mundo.plano.por_id[ident]["nombre"] in robot.dicho()
        assert p.gps is gps and p.paseo_auto and (p.pos(), p.mundo, p.jus_preso(), p.j.dinero) == antes
    assert p.app.pila[-1] is s


@pytest.mark.parametrize("modo", ["brujula", "giro"])
def test_u_sigue_los_giros_y_no_cruza_paredes(robot, modo):
    p, s = entrar(robot)
    p.cfg["movimiento"], p.cfg["permitir_trucos"] = modo, False
    s.xy = (40., 53.)
    fin = elegir(robot, s, "valla_oeste")
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == (40., 53.)
    metros = p.j.stats["metros_pie"]
    recorrer(robot, s, fin)
    assert p.j.stats["metros_pie"] - metros > 19 and s.destino is None


def test_pausar_reanudar_y_cancelar_con_flechas(robot):
    p, s = _adulto(robot)
    elegir(robot, s, "patio")
    robot.tecla(pygame.K_u)
    robot.frames(5)
    robot.tecla(pygame.K_u)
    pausa = s.xy
    robot.frames(6)
    assert s.xy == pausa
    robot.tecla(pygame.K_u)
    robot.frames(6)
    assert s.xy != pausa
    robot.tecla(pygame.K_LEFT)
    pausa = s.xy
    robot.frames(5)
    assert s.xy == pausa
    robot.tecla(pygame.K_u)
    robot.tecla(pygame.K_g)
    _elegir(robot, "Dejar de seguir")
    robot.frames(5)
    assert s.xy == pausa


def test_antes_de_las_cancelas_hay_que_forzar_la_puerta(robot):
    p, s = entrar(robot)
    p.cfg["permitir_trucos"] = True
    _poner(p, "teletransporte_u")
    antes = s.xy
    fin = elegir(robot, s, "oeste")
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == antes and "Primero fuerza" in robot.dicho()
    robot.tecla(pygame.K_u)
    robot.frames(5)
    assert s.xy[1] >= 35.5 and not s.ingreso.get("puerta_forzada")
    s.ingreso["puerta_forzada"] = True
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == fin and p.jus_preso() is s.ingreso


def test_g_y_q_respetan_la_eleccion_mas_reciente(robot):
    p, s, _ = con_guardia(robot, "prologo")
    _poner(p, "teletransporte_u")
    fin = elegir(robot, s, "taller")
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == fin
    elegir(robot, s, "patio")
    robot.tecla(pygame.K_q)
    assert s.objetivo in s.gente
    robot.tecla(pygame.K_u, pygame.KMOD_SHIFT)
    assert s.xy == s.posiciones[s.objetivo] and s.destino is None


def test_l_en_la_tienda_no_compra_ni_sale_sin_intro(robot):
    p, l = preparar(robot)
    s = abrir(robot, p, l)
    exterior = p.pos()
    p.cfg["permitir_trucos"] = True
    _poner(p, "teletransporte_u")
    fin = elegir(robot, s, "alimentos")
    inicio = s.xy
    robot.tecla(pygame.K_BACKQUOTE, pygame.KMOD_CTRL)
    assert s.xy == inicio
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == fin and p.j.dinero == 1000 and p.app.pila[-1] is s
    recorrer(robot, s, elegir(robot, s, "salida"))
    assert p.app.pila[-1] is s
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is p and p.pos() == exterior


def test_la_ruta_guardada_pide_u_para_reanudar(robot):
    p, s = _adulto(robot)
    fin = elegir(robot, s, "taller")
    robot.tecla(pygame.K_u)
    robot.frames(5)
    pausa = s.xy
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = robot.p
    p.jus_actualizar(.05)
    _elegir(robot, "Recorrer la prisión a pie")
    s = p.app.pila[-1]
    robot.frames(5)
    assert s.xy == pausa and s.destino["id"] == "taller"
    recorrer(robot, s, fin)


def test_el_salto_no_regala_la_vuelta_al_patio(robot):
    p, s = entrar(robot)
    s.xy = (50., 60.)
    p.reloj = J.AJ.entero("patio_desde") * 60
    p.cfg["permitir_trucos"] = True
    _poner(p, "teletransporte_u")
    robot.tecla(pygame.K_g)
    _elegir(robot, "Hacer el circuito")
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == (32., 60.) and s.destino is None and s._dia_circuito is None
    assert "ejercicio" not in s.ingreso["hoy"]


def test_visita_con_vehiculo_y_ruta_solo_en_el_recinto(robot):
    p, s, _ = con_guardia(robot, "vehiculo")
    _poner(p, "teletransporte_u")
    v = p.j.veh
    fuera = p.pos(), v.x, v.y, v.rumbo, v.vel, p.j.dinero
    fin = elegir(robot, s, "taller")
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == fin
    recorrer(robot, s, elegir(robot, s, "patio"))
    assert p.j.veh is v and (p.pos(), v.x, v.y, v.rumbo, v.vel, p.j.dinero) == fuera


def test_l_en_sanatorio_punto_actual_y_consulta(robot):
    p, l = sanatorio.preparar(robot)
    sanatorio.abrir(p, l)
    _elegir(robot, "Paseo libre dentro del edificio")
    s = p.app.pila[-1]
    robot.tecla(pygame.K_u)
    _elegir(robot, next(z["nombre"] for z in s.plano.puntos if z["tipo"] == "salida"))
    robot.tecla(pygame.K_u)
    robot.frames(2)
    assert s.destino is None and s.xy == s.plano.entrada and not s.paseo.activo
    recorrer(robot, s, elegir(robot, s, "consulta"))
    assert p.app.pila[-1] is s
    robot.tecla(pygame.K_RETURN)
    assert sanatorio.fila(p, "Terapia: una hora").ayuda


def test_cada_zona_parada_y_atajos_reasignados(robot):
    p, s = entrar(robot)
    p.cfg["permitir_trucos"] = True
    _poner(p, "teletransporte_u")
    s.ingreso["puerta_forzada"] = True
    p.cfg["teclas"] = {str(pygame.K_BACKQUOTE): pygame.K_F7}
    for z in s.mundo.plano.puntos:
        fin = elegir(robot, s, z["id"])
        robot.tecla(pygame.K_F7)
        assert s.xy == fin and s.destino is None and not s.paseo.activo, z["id"]
        assert p.app.pila[-1] is s and p.jus_preso() is s.ingreso


def test_repeticion_no_invierte_el_paseo_y_el_menu_lo_pausa(robot):
    p, s = entrar(robot)
    elegir(robot, s, "patio")
    robot.tecla(pygame.K_u)
    p.app.evento_tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_u, mod=0, unicode="u", repeat=True))
    p.app.teclas.discard(pygame.K_u)
    robot.frames(4)
    assert s.paseo.activo
    robot.tecla(pygame.K_g)
    antes = s.xy
    robot.frames(4)
    assert s.xy == antes
    robot.tecla(pygame.K_ESCAPE)
    robot.frames(4)
    assert s.xy != antes


def test_paseo_por_todas_las_zonas_de_monteferro(robot):
    p, s = entrar(robot)
    p.cfg["permitir_trucos"] = False
    s.ingreso["puerta_forzada"] = True
    for z in s.mundo.plano.puntos:
        fin = elegir(robot, s, z["id"])
        recorrer(robot, s, fin, pasos=650)
        assert s.destino is None and not s.paseo.activo
        assert p.app.pila[-1] is s and p.jus_preso() is s.ingreso
