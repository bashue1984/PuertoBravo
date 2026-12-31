"""El uso propio se registra al abrir. El de la otra persona requiere su acuerdo."""
import pygame
import pytest

from juego import ciclo_vida, identidad_prision as IP, romance_penal as RP
from pruebas.test_180_noches import _adultos, _cerrar_hasta
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_183_foro_c import _en_su_coche
from pruebas.test_encuentros_viaje import preparar
from pruebas.test_espera_prision import activar
from pruebas.test_poblacion_prision import guardias
from pruebas.test_romance_penal import _inicio


def _estado(p):
    return p.dia, p.reloj, p.j.dinero, p.j.bano.ganas, p.j.stats.get("banos", 0)


def _proponer(robot, p, agua=False):
    activar(p, 73)
    dia, reloj, dinero, _, usos = _estado(p)
    robot.tecla(pygame.K_i)
    _elegir(robot, "Baños")
    opcion = "Proponer juegos de agua al empezar"
    assert opcion + ": no" in _textos(robot)
    if agua:
        _elegir(robot, opcion)
        assert opcion + ": sí" in _textos(robot)
    assert _estado(p) == (dia, reloj, dinero, 73, usos)
    _elegir(robot, "Proponer un encuentro privado")
    assert _estado(p) == (dia, reloj, dinero, 0, usos + 1)
    return _estado(p)


@pytest.mark.parametrize("caso", ["pasajera", "conductora", "cancelar", "ausente", "rechazo", "agua", "limite"])
def test_aseo_a_bordo_solo_con_acuerdo_vigente(robot, caso):
    with _adultos(robot, mi_genero="h", atraccion="mujeres") as p:
        v, q = preparar(robot, p)
        v.vel, q.ganas_bano = 0, 64
        if caso == "conductora":
            v.conductor = q
        q.ficha.update(encanta=["juegos_agua"], no_quiere=["juegos_agua"] if caso == "limite" else [])
        despues = _proponer(robot, p, agua=caso in ("agua", "limite"))
        _elegir(robot, "Proponer un encuentro a bordo con Sara")
        assert q.ganas_bano == 64
        if caso == "ausente":
            v.pasajeros.remove(q)
        elif caso == "rechazo":
            q.ficha["interes"] = False
        robot.app.voz.registro.clear()
        _elegir(robot, "Dejarlo para otro día" if caso == "cancelar" else "Aceptar la invitación")
        aceptado = caso in ("pasajera", "conductora", "agua", "limite")
        assert ("aceptáis empezar con juegos de agua en privado" in robot.dicho()) == (caso == "agua")
        assert ("prefiere saltarse los juegos de agua" in robot.dicho()) == (caso == "limite")
        assert q.ganas_bano == (0 if aceptado else 64)
        assert (q.ficha.get("encuentro_viaje") == p.dia) == aceptado
        assert ("al baño" in robot.dicho()) == aceptado
        assert _estado(p) == despues and p.j.veh is v


@pytest.mark.parametrize("aceptar", [False, True])
def test_aseo_en_el_coche_de_la_pareja_que_conduce(robot, aceptar):
    with _adultos(robot, mi_genero="h", atraccion="mujeres") as p:
        _cerrar_hasta(robot, p)
        pers, _, _, _, v = _en_su_coche(robot, p)
        v.vel = 0
        cuerpo = ciclo_vida.social(p, pers["id"])["cuerpo"]
        cuerpo["ganas_bano"] = 64
        despues = _proponer(robot, p)
        _elegir(robot, "Proponer un encuentro a bordo con " + pers["nombre"])
        assert cuerpo["ganas_bano"] == 64
        robot.app.voz.registro.clear()
        _elegir(robot, "Aceptar la invitación" if aceptar else "Dejarlo para otro día")
        assert (p.relacion(pers["id"])["hoy"].get("noche") == p.dia) == aceptar
        assert ("al baño" in robot.dicho()) == aceptar
        assert cuerpo["ganas_bano"] == (0 if aceptar else 64)
        assert _estado(p) == despues and p.j.veh is v


@pytest.mark.parametrize("caso", ["guardia", "interno", "de_servicio", "lejos", "rechazo"])
def test_aseo_penal_respeta_turno_distancia_y_negativa(robot, caso):
    p, s, interno = _inicio(robot)
    q = guardias(s)[1] if caso in ("guardia", "de_servicio") else interno
    if RP._descansa(p, q):
        p.dia += 1
    s.objetivo, s.posiciones[q], q.ganas_bano = q, s.xy, 64
    r = p.relacion(IP.clave(q.prision_id))
    r["afinidad"] = 100
    ingreso = p.jus_preso()
    despues = _proponer(robot, p)
    assert q.ganas_bano == 64
    if caso == "de_servicio":
        p.reloj = 20 * 60
        despues = _estado(p)
    elif caso == "lejos":
        s.posiciones[q] = (s.xy[0] + 8, s.xy[1])
    elif caso == "rechazo":
        q.ficha["interes"] = False
    robot.app.voz.registro.clear()
    _elegir(robot, q.nombre)
    aceptado = caso in ("guardia", "interno")
    assert q.ganas_bano == (0 if aceptado else 64)
    assert (r["hoy"].get("penal_privado") == p.dia) == aceptado
    assert ("al baño" in robot.dicho()) == aceptado
    assert _estado(p) == despues and p.jus_preso() is ingreso
