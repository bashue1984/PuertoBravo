"""Oportunidad de volver antes de una invitación, sin gastar dinero, tiempo ni afinidad."""
import pygame
import pytest

from juego import menus_adultos, nucleo_estado as NE, identidad_prision as IP
from juego.aviso_encuentro import Aviso
from pruebas.test_180_noches import _adultos
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_boda_penal import _iris, PEDIR
from pruebas.test_guardias_nucleo import hablar, invitacion
from pruebas.test_bodas_nucleo import _alta
from pruebas.test_encuentros_viaje import preparar, invitar
from pruebas.test_parejas_nucleo import _con_vera, VERA
from pruebas.test_pareja_viva import _pareja, _ficha
from pruebas.test_romance_penal import _inicio, _menu
from pruebas.test_servicios_calle import _interes
from pruebas.test_vinculos_encuentros import _club


def test_iris_costa_aconseja_sin_telefono_ni_cambiar_el_objetivo(robot, monkeypatch):
    p, s, q, r = _iris(robot)
    hablar(robot, s, q)
    _elegir(robot, invitacion(q))
    _elegir(robot, PEDIR)
    _elegir(robot, "Sí, acepto")
    robot.tecla(pygame.K_ESCAPE)
    assert p.j.pareja == IP.clave(q.prision_id)
    monkeypatch.setattr(p.sis.movil, "cobertura", lambda: False)
    monkeypatch.setattr(p.sis.movil, "sin_bateria", lambda: True)
    p.cfg["celos_pareja"] = "nunca"
    aviso = Aviso(p, "Vera", VERA)
    assert "Iris Costa" in aviso.mensaje()
    assert "invitar a Vera" in aviso.mensaje()
    assert not Aviso(p, q.nombre, p.j.pareja, q).mensaje()
    assert not p.j.relaciones.get(VERA)


def test_vera_en_el_club_avisa_antes_de_pagar_y_no_cobra_si_vuelves(robot):
    p, lugar = _club(robot)
    _alta(p, "Iris Costa", "m", "hm")
    _pareja(p, "Iris Costa", 100)
    p.cfg["celos_pareja"] = "nunca"
    m = p.app.pila[-1]
    antes = p.j.dinero, p.dia, p.reloj, p.j.stats.get("pagos")
    _elegir(robot, "Pagar por compañía")
    assert "Oyes a Iris Costa en tu mente" in robot.dicho()
    assert "invitar a Vera" in robot.dicho() and "Compartir una comida" in robot.dicho()
    accion = p.app.pila[-1].opciones[0].accion
    _elegir(robot, "Volver")
    accion()
    assert p.app.pila[-1] is m and not p.j.relaciones.get(VERA)
    assert (p.j.dinero, p.dia, p.reloj, p.j.stats.get("pagos")) == antes
    _elegir(robot, "Pagar por compañía")
    _elegir(robot, "Continuar con Vera")
    assert p.j.stats["pagos"] == 1 and not NE.contacto(p, VERA)


@pytest.mark.parametrize("unirse", [False, True])
def test_vida_social_de_vera_solo_antes_de_la_eleccion(robot, unirse):
    p = _con_vera(robot, unirse=unirse)
    _ficha(robot, p, VERA)
    robot.app.voz.registro.clear()
    _elegir(robot, "Pasar un rato juntos aquí" if not unirse else "Proponer un encuentro íntimo aquí")
    assert ("Oyes a Clara en tu mente" in robot.dicho()) is not unirse
    assert "Mejor otro día" in _textos(robot)
    _elegir(robot, "Mejor otro día")
    assert not p.j.stats.get("noches") and not p.relacion(VERA).get("hoy", {}).get("noche")


def test_vehiculo_sin_pareja_no_duplica_las_opciones(robot):
    with _adultos(robot, atraccion="todos") as p:
        v, q = preparar(robot, p)
        _alta(p, "Alex", "m", "hm")
        invitar(p, q, v)
        assert "Oyes a Alex en tu mente" in robot.dicho() and "invitar a Sara" in robot.dicho()
        assert "Dejarlo para otro día" in _textos(robot)
        _elegir(robot, "Dejarlo para otro día")
        assert not q.ficha.get("encuentro_viaje") and p.j.intimos["preservativos"] == 1


def test_prision_revalida_si_ya_no_estan_juntos(robot):
    p, s, q = _inicio(robot)
    _alta(p, "Eva", "m", "hm")
    s.xy = s.posiciones[q]
    r = p.relacion(IP.clave(q.prision_id))
    r.update(afinidad=70)
    _menu(p, q)
    _elegir(robot, "Proponer un encuentro privado")
    assert "Oyes a Eva en tu mente" in robot.dicho() and q.nombre in robot.dicho()
    s.xy = (s.xy[0]+10, s.xy[1])
    _elegir(robot, "Continuar con ")
    assert r["afinidad"] == 70 and not r.get("hoy", {}).get("penal_privado")


def test_sin_voz_falsa_ni_sugerencias_a_quien_ya_se_unio(robot):
    p, q = _interes(robot)
    assert not Aviso(p, q.nombre, q=q).mensaje()
    _alta(p, "Clara", "m", "hm")
    assert "Clara" in Aviso(p, q.nombre, q=q).mensaje()
    NE.contacto(p, "Clara")["vida"]["muerto"] = True
    assert not Aviso(p, q.nombre, q=q).mensaje()
    _alta(p, "Luisa", "m", "hm")
    q.ficha["confianza"] = 100
    assert p.sis.nucleo.agregar(q)
    assert not Aviso(p, q.nombre, q=q).mensaje()
