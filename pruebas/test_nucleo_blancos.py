"""Las acciones hostiles se cancelan al elegir y al impactar, sin cambiar la selección social."""
import copy

import pytest

from juego import caos, minas_persistentes as M, trucos_contacto, trucos_robo, target_conversion
from juego import incendios_persistentes, equipo_especial, nucleo_estado, trucos
from pruebas.test_182_trucos import _poner
from pruebas.test_nucleo_leal import partida, miembro, persona
from pruebas.test_riesgos_persistentes import _mine


@pytest.mark.parametrize("arma, trucos", [("punos", False), ("pistola", True), ("granada", False)])
def test_seleccion_amiga_no_dispara_ni_provoca_ni_cambia_de_blanco(robot, arma, trucos):
    p = partida(robot, trucos=trucos)
    q = miembro(p)
    otro = persona(p, nombre=q.nombre)
    if trucos:
        _poner(p, "alcance_mapa")
    if arma != "punos":
        p.dar_arma(arma, 10)
    p.j.arma = arma
    p.j.t_ataque = 0
    p.objetivo = q
    antes = copy.deepcopy(p.j.armas)
    p.atacar()
    assert p.objetivo is q and p.j.t_ataque == 0 and p.j.armas == antes and not p.explosiones
    assert not getattr(q, "provocado", False) and not getattr(otro, "provocado", False)
    p.objetivo = otro
    p.atacar()
    assert p.j.t_ataque > 0


def test_contacto_sin_cuerpo_enlazado_sigue_protegido_ante_disparo_robo_y_conversion(robot):
    p = partida(robot)
    q = miembro(p)
    nucleo_estado.ficha(p, q)["social"] = "contacto-real"
    alias = persona(p, nombre=q.nombre)
    alias._vida_social_id = "contacto-real"
    p.objetivo = alias
    energia = alias.salud
    p.j.t_ataque = 0
    p.atacar()
    p.danar_persona(alias, 10)
    assert p.j.t_ataque == 0 and alias.salud == energia
    assert not trucos_robo._tomar(p, alias, manual=True)
    assert not target_conversion.valido(p, alias)
    alias._vida_social_id = "otro-contacto"
    assert target_conversion.valido(p, alias)


def test_vehiculo_con_miembro_no_admite_agresion_pero_terceros_si(robot):
    p = partida(robot, trucos=False)
    q = miembro(p)
    v = p.crear_vehiculo("sedan", *p.pos(), 0, "aparcado")
    v.pasajeros = [q]
    antes = v.salud
    p.danar_vehiculo(v, 9, arma_jugador=True)
    caos.golpear(p, v, {"dano": 10}, True)
    assert v.salud == antes and not getattr(v, "provocado", False)
    assert not trucos_contacto._detonar(p, v) and not v.muerto
    assert not trucos_robo.vehiculo(p, v, manual=True)
    assert not getattr(v, "tr_vehiculo_registrado", False)
    assert not target_conversion.valido(p, v)
    p.danar_vehiculo(v, 7, responsable=False)
    assert v.salud == antes - 7
    v.pasajeros.clear()
    assert target_conversion.valido(p, v)
    p.danar_vehiculo(v, 5, arma_jugador=True)
    assert v.salud < antes - 7


def test_fuego_y_chaff_del_jugador_protegen_a_tripulantes_sin_inmunizar_a_los_demas(robot):
    p = partida(robot)
    _poner(p, "armas_incendio")
    q = miembro(p)
    otro = persona(p, nombre=q.nombre)
    v = p.crear_vehiculo("sedan", *p.pos(), 0, "aparcado")
    v.pasajeros = [q]
    efecto = dict(tipo="chaff", x=v.x, y=v.y, z=0., radio=8., jugador=True)
    equipo_especial._afectar(p, efecto, .1)
    assert not equipo_especial.estado(v).get("chaff")
    assert not incendios_persistentes.burn_vehicle(p, v, owner="player")
    assert incendios_persistentes.burn_vehicle(p, v, owner=otro)
    v.pasajeros = [otro]
    equipo_especial._afectar(p, efecto, .1)
    assert equipo_especial.estado(v)["chaff"] > 0
    assert incendios_persistentes.burn_vehicle(p, v, damage=40, owner="player")


def test_no_se_expulsa_al_conductor_del_nucleo_ni_se_borra_su_vehiculo(robot):
    p = partida(robot)
    q = miembro(p)
    v = p.crear_vehiculo("sedan", *p.pos(), 0, "trafico")
    p.personas.remove(q)
    v.conductor, v.pasajeros, v.ocupado, v.vel = q, [q], True, 0
    p.objetivo = v
    p._tomar_mandos(v)
    p._tomar_mandos_remoto(v)
    assert p.j.veh is None and v.conductor is q and v.pasajeros == [q]
    for accion in (trucos._a_hacer_mio, trucos._a_explotar_fijado):
        with pytest.raises(trucos._NoSePuede):
            accion(p, None)
    x, y = p.pos()
    otro = p.crear_vehiculo("sedan", x + 10, y, 0, "trafico")
    trucos._a_limpiar_trafico(p, None)
    assert v in p.vehiculos and not v.muerto and otro not in p.vehiculos


def test_embestida_no_afecta_a_miembro_a_pie_ni_al_volante(robot):
    p = partida(robot)
    q = miembro(p)
    x, y = p.pos()
    v = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
    p.j.veh = v
    v.vel = 12
    p._choques_jugador(v)
    assert v.vel == 12 and not getattr(q, "atrop_t", 0)
    otro = p.crear_vehiculo("sedan", x, y + 1, 0, "aparcado")
    otro.pasajeros = [q]
    antes = v.salud, otro.salud
    p._choques_jugador(v)
    assert (v.salud, otro.salud) == antes
    otro.pasajeros.clear()
    p._choques_jugador(v)
    assert otro.salud < antes[1]


def test_mina_adherida_se_desactiva_si_el_conductor_se_une_durante_la_cuenta(robot):
    p = partida(robot)
    _poner(p, "minas", "minas_vehiculos")
    q = persona(p)
    v = p.crear_vehiculo("sedan", *p.pos(), 0, "aparcado")
    v.conductor = q
    p.objetivo = v
    estado = _mine(p)
    assert len(estado["mines"]) == 1
    assert p.sis.nucleo.agregar(q)
    M.begin(p)
    M.step(p, 6)
    assert not estado["mines"] and not estado["detonations"] and not v.muerto
    assert not _mine(p)["mines"]


def test_mina_del_jugador_no_se_dispara_con_un_miembro_pero_si_con_un_homonimo(robot):
    p = partida(robot)
    _poner(p, "minas")
    q = miembro(p)
    estado = _mine(p)
    M.begin(p)
    M.step(p, 2)
    assert not estado["detonations"]
    persona(p, nombre=q.nombre)
    M.begin(p)
    M.step(p, .1)
    assert estado["detonations"] == 1 and not q.muerto
