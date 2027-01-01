"""La cita reúne dos identidades existentes sin sustituir a otros peatones."""
import copy
import json

import pygame
import pytest

from juego import ciclo_vida, cita_nucleo, necesidades_npc as N, nucleo_estado as NE
from juego.menus import Menu
from pruebas.test_181_justicia_carcel import _elegir
from pruebas.test_bodas_nucleo import _alta
from pruebas.test_nucleo_leal import miembro, partida, persona


def _llamada(p):
    llamada = Menu(p.app, "Llamada", [])
    p.app.abrir(llamada)
    return llamada


def _pasajera(p, social=False):
    q = persona(p, nombre="Vera")
    q.ficha.update(nombre="Vera", apellido="Mar", edad=29, genero="m", le_atraen="hm",
                   disponible=True, quiere_casarse=False, interes=True, presentado=True)
    ciclo_vida.cuerpo(p, q)
    if social:
        pid = "contacto_viaje"
        q.ficha["contacto_id"] = pid
        p.j.relaciones[pid] = {"estado": "pareja", "compromiso": "casados", "contacto": dict(q.ficha, id=pid)}
        p.j.pareja = pid
    assert p.sis.nucleo.agregar(q)
    m = NE.ficha(p, q)
    assert m["id"] == m["cuerpo"] == m["vida"]["id"] and ":" not in m["id"]
    m.pop("perfil_llamada", None)
    p.personas.remove(q)
    return m


@pytest.mark.parametrize("social", [False, True])
def test_pasajera_sin_avatar_recupera_la_misma_vida_y_decisiones(robot, social):
    p = partida(robot)
    m = _pasajera(p, social)
    ident = m["id"]
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    m = NE.miembros(p)[ident]
    otra = miembro(p, nombre=m["nombre"])
    antes = copy.deepcopy(p.j.relaciones)
    cita_nucleo.solicitar(p, m, _llamada(p))
    q, = [q for q in p.personas if NE.identidad(p, q) == ident]
    assert q is not otra and q.ciclo_vida is m["vida"] and q.necesidades_id == m["necesidades_id"]
    assert q.ficha["le_atraen"] == "hm" and not q.ficha["quiere_casarse"]
    assert q.ficha.get("contacto_id") == m.get("social")
    assert p.j.relaciones == antes and p.persona_para_hablar() is q
    assert p.app.pila[-1] is p
    cita_nucleo.solicitar(p, m, _llamada(p))
    assert [a for a in p.personas if NE.identidad(p, a) == ident] == [q]
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    guardada, = [a for a in p.personas if NE.identidad(p, a) == ident]
    assert guardada.necesidades_id == m["necesidades_id"] and not guardada.ficha["quiere_casarse"]


def test_cita_aprovecha_peaton_guardado_y_despues_el_presente(robot):
    p = partida(robot)
    q = miembro(p)
    m = NE.ficha(p, q)
    q.salud, q.dinero = 31, 472
    mapa = next(mid for mid, mundo in p.mapas.items() if mid != p.mundo.id and mundo.tipo in ("ciudad", "pueblo")
                and getattr(mundo, "epoca", None) != 1929)
    N.guardar(p, [q], mapa)
    p.personas.remove(q)
    cita_nucleo.solicitar(p, m, _llamada(p))
    a, = [a for a in p.personas if NE.ficha(p, a) is m]
    assert (a.salud, a.dinero, a.arma) == (31, 472, "pistola")
    assert not N._estado(p)["mapas"][mapa] and a.ciclo_vida is m["vida"]
    a.x += 35
    cita_nucleo.solicitar(p, m, _llamada(p))
    assert p.persona_para_hablar() is a and a.dinero == 472


def test_cita_caducada_en_viaje_o_preso_no_crea_un_actor(robot, monkeypatch):
    p = partida(robot)
    m = _pasajera(p)
    vieja = _llamada(p)
    robot.tecla(pygame.K_ESCAPE)
    cita_nucleo.solicitar(p, m, vieja)
    assert not any(NE.ficha(p, q) is m for q in p.personas)
    llamada = _llamada(p)
    with monkeypatch.context() as cambio:
        cambio.setattr(p, "jus_preso", lambda: True)
        cita_nucleo.solicitar(p, m, llamada)
    with monkeypatch.context() as cambio:
        cambio.setattr(p, "_combate_interior", object(), raising=False)
        cita_nucleo.solicitar(p, m, llamada)
    assert p.app.pila[-1] is llamada and not any(NE.ficha(p, q) is m for q in p.personas)


def test_cita_no_saca_ni_duplica_a_una_persona_ocupada_o_ausente(robot):
    p = partida(robot)
    q = miembro(p)
    m = NE.ficha(p, q)
    m["perfil_boda"] = {"le_atraen": "hm", "genero": "m", "disponible": True}
    q.x += 30
    origen = q.x, q.y
    llamada = _llamada(p)
    for campo in ("muerto", "hostil", "desaparecido", "rehen", "dormido"):
        setattr(q, campo, True)
        cita_nucleo.solicitar(p, m, llamada)
        assert (q.x, q.y) == origen and p.app.pila[-1] is llamada
        assert [a for a in p.personas if NE.identidad(p, a) == m["cuerpo"]] == [q]
        setattr(q, campo, False)
    p.personas.remove(q)
    m["vida"]["muerto"] = True
    cita_nucleo.solicitar(p, m, llamada)
    assert not any(NE.ficha(p, a) is m for a in p.personas)


def test_pedir_cita_desde_ambas_llamadas_y_hablar_con_j(robot):
    p = partida(robot)
    m = _pasajera(p)
    for vuelta in range(2):
        robot.tecla(pygame.K_m)
        _elegir(robot, "Núcleo leal")
        _elegir(robot, "Vera")
        _elegir(robot, "Pedir una cita en persona")
        assert p.app.pila[-1] is p
        q, = [a for a in p.personas if NE.ficha(p, a) is m]
        assert p.persona_para_hablar() is q
        if not vuelta:
            q.x += 40
    robot.tecla(pygame.K_j)
    assert isinstance(p.app.pila[-1], Menu) and "Vera" in p.app.pila[-1].titulo


def test_cita_no_duplica_un_pasajero_ni_una_fila_con_otro_id(robot):
    p = partida(robot)
    q = miembro(p, nombre="Elia")
    m = NE.ficha(p, q)
    m["perfil_boda"] = {"le_atraen": "hm", "genero": "m", "disponible": True}
    p.personas.remove(q)
    v = p.crear_vehiculo("autobus", *p.pos(), 0, None)
    v.pasajeros = [q]
    llamada = _llamada(p)
    cita_nucleo.solicitar(p, m, llamada)
    assert p.app.pila[-1] is llamada and v.pasajeros == [q] and q not in p.personas
    v.pasajeros.clear()
    fila = N.fila_peaton(p, q)
    fila["cuerpo"]["necesidades_id"] = "1000999"
    N._estado(p)["mapas"]["new_calder"] = [fila]
    cita_nucleo.solicitar(p, m, llamada)
    assert p.app.pila[-1] is llamada and not any(NE.ficha(p, a) is m for a in p.personas)
    assert N._estado(p)["mapas"]["new_calder"] == [fila]


def test_contacto_social_sin_peaton_llega_sin_cambiar_sus_preferencias(robot):
    p = partida(robot)
    r = _alta(p, "Luz", "m", "h")
    r["contacto"]["disponible"] = False
    m = NE.contacto(p, "Luz")
    assert not m.get("necesidades_id")
    p.sis.nucleo.menu()
    _elegir(robot, "Luz")
    _elegir(robot, "Pedir una cita en persona")
    q, = [q for q in p.personas if NE.ficha(p, q) is m]
    assert q.necesidades_id == m["necesidades_id"] and q.ciclo_vida is m["vida"]
    assert q._vida_social_id == "Luz" and not q.ficha["disponible"]
    assert p.sis.gente_conocida.al_lado("Luz") and p.persona_para_hablar() is q
    cita_nucleo.solicitar(p, m, _llamada(p))
    assert [a for a in p.personas if NE.ficha(p, a) is m] == [q]
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    cita_nucleo.solicitar(p, NE.contacto(p, "Luz"), _llamada(p))
    q, = [q for q in p.personas if NE.identidad(p, q) == m["cuerpo"]]
    assert p.persona_para_hablar() is q and q.necesidades_id == m["necesidades_id"]


def test_contacto_social_no_abandona_su_turno_ni_su_coche(robot):
    p = partida(robot)
    r = _alta(p, "Rita", "m", "h")
    m = NE.contacto(p, "Rita")
    llamada = _llamada(p)
    p.chofer = {"conocido": "Rita", "estado": "espera"}
    cita_nucleo.solicitar(p, m, llamada)
    assert p.app.pila[-1] is llamada and not m.get("necesidades_id")
    p.chofer = None
    p.cfg["horarios"] = "gente"
    r["contacto"].update(desde=6, hasta=21, libre="domingo")
    p.reloj, p.dia = 10 * 60, 1
    cita_nucleo.solicitar(p, m, llamada)
    assert p.app.pila[-1] is llamada and not m.get("necesidades_id")
    assert not any(NE.ficha(p, a) is m for a in p.personas)
    assert "Gaviota" in robot.dicho()
