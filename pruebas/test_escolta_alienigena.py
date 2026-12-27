"""Escoltas de la alianza: puestos en espera, defensa y una sola identidad."""
import json

import pytest

from juego import escolta_alienigena as EA, nucleo_estado as NE, nucleo_combate as NC
from juego import necesidades_npc as N, nucleo_espiritu as NS, fisica_conduccion
from juego.entidades import Persona, Vehiculo
from pruebas.test_182_trucos import _poner
from pruebas.test_nucleo_leal import partida, persona
from pruebas.test_nucleo_combate import agresor


def amigo(p):
    q = Persona("civil", *p.pos(), "Visitante")
    q.salud, q.arma = 100., "pistola"
    p.personas.append(q)
    ident = EA.reclutar(p, q)
    assert ident and q._aliado_alienigena == ident and NE.miembro(p, q)
    return ident, q


def test_amistad_no_es_guardaespaldas_y_no_inicia_conflictos(robot):
    p = partida(robot)
    ident, q = amigo(p)
    e = agresor(p, 0)
    _poner(p, "eliminar_al_contacto")
    NC.contactos(p, .25)
    assert not e.muerto and EA.reclutar(p, q) == ident
    assert len(NE.miembros(p)) == 1 and q.tipo == "civil"
    assert EA.llamar(p, ident) is q and EA.llamar(p, ident) is q
    assert EA.paso(p, ident, .25) is q
    assert e.muerto and not q.muerto


def test_bolsillo_y_vida_unicos_tras_recargar_los_dos_estados(robot):
    p = partida(robot)
    ident, q = amigo(p)
    assert q.tr_bolsillo["municion"] > 0
    q.salud, q.tr_bolsillo["municion"], q.t_disparo = 42., 2, .2
    for _ in range(2):
        datos = json.loads(json.dumps(p.a_dict(), allow_nan=False))
        p.app.empezar_partida(datos)
        p = p.app.partida
        assert not any(NE.identidad(p, a) == ident for a in N.actores(p))
        q = EA.llamar(p, ident)
        assert q is not None and EA.llamar(p, ident) is q
        assert q.ciclo_vida is NE.miembros(p)[ident]["vida"]
        assert q.salud == 42. and q.arma == "pistola"
        assert q.tr_bolsillo["municion"] == 2 and q.t_disparo == .2
        p.objetivo = q
        assert EA.retirar(p, ident) and q not in p.personas and p.objetivo is None
        assert ident in NE.miembros(p)


def test_cambio_mapa_y_reencarnacion_en_espera(robot):
    p = partida(robot)
    ident, q = amigo(p)
    q.tr_bolsillo["municion"] = 1
    p.eventos.emitir("antes_cambiar_mapa")
    p.personas.remove(q)
    r = NE.miembros(p)[ident]
    assert NS.entrar(p, r["vida"]) and NS.reencarnar(p, r["vida"])
    assert r["cuerpo"] != ident
    otro = EA.paso(p, ident, .1)
    assert otro and otro is not q and otro._aliado_alienigena == ident
    assert otro.ciclo_vida is r["vida"] and otro.tr_bolsillo["municion"] == 1


def test_ni_trasladar_presos_ni_duplicar_pasajeros_o_ausentes(robot):
    p = partida(robot)
    preso = persona(p)
    preso.prision_id = "preso"
    assert not EA.reclutar(p, preso) and not NE.miembro(p, preso)
    ident, q = amigo(p)
    v = Vehiculo(p.modelos["sedan"], q.x, q.y, 0)
    p.vehiculos.append(v)
    p.personas.remove(q)
    v.pasajeros = [q]
    assert not EA.llamar(p, ident) and not EA.paso(p, ident, .2)
    assert v.pasajeros == [q] and q not in p.personas
    v.pasajeros = []
    assert not EA.llamar(p, ident)
    p.personas.append(q)
    q.muerto = True
    assert not EA.paso(p, ident, .2)
    assert EA.retirar(p, ident) and not EA.llamar(p, ident)


def test_seguir_disparar_con_autoria_y_municion_reales(robot, monkeypatch):
    p = partida(robot)
    ident, q = amigo(p)
    q.x += 80
    e = agresor(p)
    salud, balas, cargos = e.salud, q.tr_bolsillo["municion"], p.j.estrellas
    monkeypatch.setattr(NC.random, "random", lambda: 0.)
    q.t_disparo = 0.
    assert EA.paso(p, ident, .1) is q
    assert q.dist(*p.pos()) < 10 and e.salud < salud
    assert q.tr_bolsillo["municion"] == balas - 1 and p.j.estrellas == cargos
    EA.paso(p, ident, .01)
    assert q.tr_bolsillo["municion"] == balas - 1


def test_el_conductor_no_atropella_a_quien_viaja_con_el(robot):
    p = partida(robot, atropello_escena=True)
    ident, q = amigo(p)
    p.j.veh = v = Vehiculo(p.modelos["sedan"], q.x + 4, q.y, 0)
    p.vehiculos[:] = [v]
    v.vel = 15.
    assert EA.paso(p, ident, .1) is q and (q.x, q.y) == (v.x, v.y)
    fisica_conduccion.choques(p, v)
    assert v.vel == 15. and q.salud == 100. and not getattr(q, "atrop_t", 0)


def test_recuperacion_tras_cargar_no_concede_un_disparo_inmediato(robot):
    p = partida(robot)
    ident, q = amigo(p)
    q.t_gas, q.t_disparo = 5., 0.
    assert EA.retirar(p, ident)
    e = agresor(p, 0)
    _poner(p, "eliminar_al_contacto")
    assert EA.paso(p, ident, .1) is None and not e.muerto
    a = next(a for a in p.personas if NE.identidad(p, a) == ident)
    a.t_gas = 0.
    e.x, e.y = a.x, a.y
    assert EA.paso(p, ident, .1) is a and e.muerto


@pytest.mark.parametrize("motivo", [
    "pacifista", "familia", "aliado", "testigo", "deporte", "rehén", "huida",
    "provocado", "otro_objetivo", "policía", "alto", "red", "núcleo", "atropellado",
])
def test_no_toma_por_agresor_a_cualquiera(robot, motivo):
    p = partida(robot)
    ident, q = amigo(p)
    e = agresor(p, 0)
    _poner(p, "eliminar_al_contacto")
    if motivo == "pacifista":
        p.cfg["pacifismo"] = True
    elif motivo == "familia":
        e._familia_id = "madre"
    elif motivo == "aliado":
        e.tipo = "aliado"
    elif motivo == "testigo":
        e.estado = "quieto"
    elif motivo == "deporte":
        e.deportivo = True
    elif motivo == "rehén":
        e.rehen = True
    elif motivo == "huida":
        e.estado, e.agresor = "huye", True
    elif motivo == "provocado":
        e.provocado = True
    elif motivo == "otro_objetivo":
        e._tr_conflictos_objetivo = q.id + 1
    elif motivo == "atropellado":
        e.atrop_suelo = 5.
    elif motivo == "policía":
        e.tipo, p.j.estrellas, e.ha_resistido = "policia", 1, False
    elif motivo == "alto":
        p.orden_aliados = "alto"
    elif motivo == "red":
        p.en_servidor = True
    elif motivo == "núcleo":
        e.ficha["confianza"] = 100
        assert p.sis.nucleo.agregar(e)
        e.hostil, e.estado = True, "ataca"
    salud, balas = e.salud, q.tr_bolsillo["municion"]
    q.t_disparo = 0.
    EA.paso(p, ident, .25)
    assert not e.muerto and e.salud == salud and q.tr_bolsillo["municion"] == balas


@pytest.mark.parametrize("orden,defiende", [("defensa", True), ("nunca", False)])
def test_el_agente_que_dispara_es_una_amenaza_segun_las_ordenes(robot, orden, defiende):
    p = partida(robot)
    ident, q = amigo(p)
    e = agresor(p, 0)
    e.tipo, p.j.estrellas, e.ha_resistido = "policia", 2, True
    p.cfg["aliados_policia"] = orden
    _poner(p, "eliminar_al_contacto")
    EA.paso(p, ident, .1)
    assert e.muerto is defiende
