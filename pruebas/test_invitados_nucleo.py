"""La asistencia no sustituye el consentimiento ni cancela el turno de nadie."""
import copy

import pygame
import pytest

from juego import invitados_nucleo as I, nucleo_estado as NE, identidad_prision as IP
from pruebas.test_visita_guardia import _iris, _unica
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_boda_familiar import _familia, _entrar
from pruebas.test_bodas_nucleo import _alta
from pruebas.test_nucleo_leal import miembro, partida


INVITAR = "Invitar a todo el núcleo a las bodas"


@pytest.mark.parametrize("salida", ["volver", "quedarse", "pasear"])
def test_invitacion_con_turno_y_despedida(robot, monkeypatch, salida):
    p, casa, familia = _familia(robot)
    r = _alta(p, "Lina", "m", "h")
    amiga = miembro(p, nombre="Sol")
    agente = miembro(p, tipo="policia", nombre="Agente de guardia")
    agente.x += 9.
    amistad = NE.ficha(p, amiga)
    guardia = NE.ficha(p, agente)
    origen = (agente.x, agente.y, agente.estado)
    s = _entrar(p, casa, robot)
    robot.tecla(pygame.K_m)
    _elegir(robot, "Núcleo leal")
    _elegir(robot, INVITAR)
    assert I._activa(p)
    _elegir(robot, "Lina")
    _elegir(robot, "Proponer matrimonio a Lina")
    _elegir(robot, "No, volver")
    assert "invitados_nucleo" not in r and not p.sis.nucleo.estado().get("ultima_boda")
    monkeypatch.setattr(I, "_elegir_salida", lambda: salida)
    _elegir(robot, "Proponer matrimonio a Lina")
    _elegir(robot, "Sí, acepto")
    assert r["compromiso"] == "casados"
    assert {f["id"] for f in familia} == set(r["asistentes_boda"])
    lista = p.sis.nucleo.estado()["ultima_boda"]
    elecciones = {f["id"]: f["salida"] for f in lista}
    assert len(lista) == len(elecciones) and set(elecciones) == set(r["invitados_nucleo"])
    assert NE.contacto(p, "Lina")["id"] not in elecciones
    assert elecciones[guardia["id"]] == "turno" and elecciones[amistad["id"]] == salida
    assert (agente.x, agente.y, agente.estado) == origen
    assert (amiga in s.visitantes) == (salida != "volver") and agente not in s.visitantes
    if salida != "volver":
        assert p.sis.interiores_fisicos.visitas.en_cita(s, amiga) == (salida == "quedarse")
    for _ in range(6):
        if p.app.pila[-1] is s:
            break
        robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is s
    robot.tecla(pygame.K_m)
    _elegir(robot, "Núcleo leal")
    _elegir(robot, "Invitados de la última boda")
    assert any("Vuelve a su turno" in t for t in _textos(robot))
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    assert I._activa(robot.p)
    assert robot.p.sis.nucleo.estado()["ultima_boda"] == lista


def test_opcion_en_los_votos_y_sin_efecto_si_se_desactiva(robot):
    p = partida(robot)
    p.cfg["pareja_familiar"] = True
    p.cfg["mi_genero"], p.cfg["atraccion"] = "h", "mujeres"
    r = _alta(p, "Dana", "m", "h")
    miembro(p, nombre="Luz")
    p.sis.nucleo.menu()
    _elegir(robot, "Matrimonios del núcleo")
    _elegir(robot, "Proponer matrimonio a Dana")
    _elegir(robot, INVITAR)
    assert I._activa(p)
    _elegir(robot, INVITAR)
    assert not I._activa(p)
    _elegir(robot, "Sí, acepto")
    assert r["compromiso"] == "casados" and "invitados_nucleo" not in r


@pytest.mark.parametrize("hora,decision", [(12, "turno"), (19, "pasear"), (19, "quedarse")])
def test_guardia_en_la_boda_sin_perder_el_puesto(robot, monkeypatch, hora, decision):
    p, ident = _iris(robot)
    casa = p.lugares["casa_padres"]
    if p.mundo.id != casa.mapa:
        p.cambiar_mapa(casa.mapa, casa.x, casa.y)
    p.j.x, p.j.y = casa.x, casa.y
    p.reloj = hora * 60
    p.sis.nucleo.estado()["invitar_bodas"] = True
    _alta(p, "Eva", "m", "h", unirse=False)
    s = _entrar(p, casa, robot)
    monkeypatch.setattr(I, "_elegir_salida", lambda: decision)
    p.hon_boda_celebrar(p.persona_social("Eva"), horas=0)
    fila, = [f for f in p.sis.nucleo.estado()["ultima_boda"] if NE.miembros(p)[f["id"]].get("prision_id") == ident]
    assert fila["salida"] == decision
    if decision != "turno":
        q = _unica(p, ident)
        assert q in s.visitantes and q.dinero == 1234
        robot.frames(3, dt=.05)
        p.reloj = 6 * 60
        p.eventos.emitir("tiempo", minutos=1, dt=0.)
        assert q not in s.visitantes and q not in p.personas
        assert q not in p.sis.interiores_fisicos.visitas.rutas
    assert IP.disponible(p, ident) and IP.expediente(p, ident)["decision_guardia"] == "se_queda"
