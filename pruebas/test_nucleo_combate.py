"""Combate nativo del núcleo: autor, botín finito, retorno y ocupantes reales."""
import copy

import pytest

from juego import nucleo_estado as NE, nucleo_combate as NC, trucos_conflictos as TC
from juego import banda_heridos as BH, justicia_npc as J, control_actor as CA
from juego.entidades import Vehiculo
from pruebas.test_nucleo_leal import partida, persona, miembro
from pruebas.test_182_trucos import _poner


def agresor(p, x=2):
    q = persona(p, tipo="enemigo", confianza=0, nombre="Agresor real")
    q.x += x
    q.hostil, q.activo, q.estado = True, True, "ataca"
    q.t_disparo = 0
    q.tr_bolsillo["arma_metadatos"] = {"serie": "arma-real", "robado": False}
    return q


def test_disparo_devuelto_roba_antes_de_matar_y_pertenece_al_defensor(robot, monkeypatch):
    p = partida(robot)
    q = miembro(p, tipo="aliado")
    e = agresor(p)
    e.salud = 1
    _poner(p, "devolver_disparos", "robar_agresores")
    dinero, estrellas = p.j.dinero, p.j.estrellas
    salud, cartera = q.salud, q.dinero
    arma, balas = e.arma, e.tr_bolsillo["municion"]
    real = p.herir_por_otro
    liquidaciones = []
    def observar(victima, dano, autor):
        liquidaciones.append((victima, autor, e.dinero, e.arma, q.dinero))
        return real(victima, dano, autor)
    monkeypatch.setattr(p, "herir_por_otro", observar)
    TC.combatir(p, e, q, .1)
    assert e.muerto and not q.muerto and q.salud == salud
    assert liquidaciones == [(e, q, 0, None, cartera + 73)]
    robada = next(o for o in q.tr_bolsillo["objetos"] if isinstance(o, dict) and o.get("tipo") == "arma")
    assert robada["id"] == arma and robada["municion"] == balas - 1
    assert robada["metadatos"] == {"serie": "arma-real", "robado": True}
    assert e.tr_bolsillo["municion"] == 0 and e.tr_robo_tomado
    assert p.j.dinero == dinero and p.j.estrellas == estrellas
    assert not p.tru().get("bajas", 0) and J.legal(p, q, e)
    posesiones = copy.deepcopy(q.tr_bolsillo)
    TC.combatir(p, e, q, .1)
    assert q.tr_bolsillo == posesiones and len(liquidaciones) == 1


def test_disparo_fallido_roba_al_agresor_sin_inventar_dano(robot, monkeypatch):
    p = partida(robot)
    q, e = miembro(p), agresor(p)
    _poner(p, "robar_agresores")
    salud = q.salud
    monkeypatch.setattr(TC.random, "random", lambda: 1.)
    TC.combatir(p, e, q, .1)
    assert q.salud == salud and not e.muerto and e.tr_robo_tomado
    assert q.dinero == 146 and e.dinero == 0 and e.arma is None


def test_sin_balas_no_hay_disparo_robo_ni_devolucion(robot):
    p = partida(robot)
    q, e = miembro(p), agresor(p)
    e.tr_bolsillo["municion"] = 0
    _poner(p, "robar_agresores", "devolver_disparos")
    antes = copy.deepcopy((q.tr_bolsillo, e.tr_bolsillo))
    TC.combatir(p, e, q, .1)
    assert not e.muerto and not getattr(e, "tr_robo_tomado", False)
    assert (q.tr_bolsillo, e.tr_bolsillo) == antes


def test_pelea_mutua_no_roba_no_dispara_ni_rebota(robot):
    p = partida(robot)
    a, b = miembro(p), miembro(p, nombre="Otro miembro")
    _poner(p, "robar_agresores", "devolver_disparos", "eliminar_al_contacto")
    antes = copy.deepcopy((a.tr_bolsillo, b.tr_bolsillo))
    TC.combatir(p, a, b, .1)
    p.actualizar_combate(.1)
    assert not a.muerto and not b.muerto and (a.tr_bolsillo, b.tr_bolsillo) == antes


def test_contacto_nativo_roba_y_abate_sin_credito_del_jugador(robot):
    p = partida(robot)
    q, e = miembro(p), agresor(p, x=.25)
    _poner(p, "robar_agresores", "eliminar_al_contacto")
    antes = p.j.dinero
    p.actualizar_combate(.1)
    assert e.muerto and e.dinero == 0 and q.dinero == 146
    assert p.j.dinero == antes and not p.tru().get("bajas", 0)


def test_arma_real_solo_alcanza_otro_extremo_del_mapa_con_su_opcion(robot, monkeypatch):
    p = partida(robot)
    q, e = miembro(p), agresor(p, x=150)
    q.t_disparo = 0
    q.punteria = 1
    salud, balas = e.salud, q.tr_bolsillo["municion"]
    monkeypatch.setattr(TC.random, "random", lambda: 0.)
    TC.combatir(p, q, e, .1)
    assert e.salud == salud and q.tr_bolsillo["municion"] == balas
    _poner(p, "alcance_mapa")
    q.t_disparo = 0
    posicion = q.x, q.y
    TC.combatir(p, q, e, .1)
    assert e.salud < salud and q.tr_bolsillo["municion"] == balas - 1
    assert (q.x, q.y) == posicion


def test_aliado_del_nucleo_usa_su_arma_finita_y_no_crea_disparo_de_pistola(robot, monkeypatch):
    p = partida(robot)
    q, e = miembro(p, tipo="aliado"), agresor(p, x=3)
    q.espera = q.x, q.y
    q.t_disparo = 0
    q.tr_bolsillo["municion"] = 0
    salud = e.salud
    monkeypatch.setattr(NC.random, "random", lambda: 0.)
    p.actualizar_aliado(q, .1)
    assert e.salud == salud
    _poner(p, "municion_infinita")
    q.t_disparo = 0
    p.actualizar_aliado(q, .1)
    assert e.salud < salud and q.tr_bolsillo["municion"] == 0


def test_el_tiro_destinado_al_aliado_no_transfiere_botin_al_jugador(robot, monkeypatch):
    p = partida(robot)
    q, e = miembro(p, tipo="aliado"), agresor(p)
    _poner(p, "devolver_disparos", "robar_agresores")
    monkeypatch.setitem(BH.AJ.n, "blanco_pct", 100)
    dinero, salud, salud_agresor = p.j.dinero, q.salud, e.salud
    a = p.armas_d[e.arma]
    assert p.sis.heridos.disparo_a_los_tuyos(e, a, 20, 30)
    assert p.j.dinero == dinero and q.dinero == 146 and q.salud == salud
    assert e.arma is None and e.salud < salud_agresor


@pytest.mark.parametrize("proteccion", ["inmortal", "invencible"])
def test_heridas_nativas_y_remate_respetan_proteccion(robot, proteccion):
    p = partida(robot)
    q = miembro(p, tipo="aliado")
    _poner(p, proteccion)
    salud = q.salud
    p.sis.heridos.herir(q, 100000)
    assert not q.muerto and q.salud > 0
    assert q.salud == (salud if proteccion == "invencible" else 1)
    p.sis.heridos._muere(q)
    assert not q.muerto and q in p.personas and not p.sis.heridos.noqueado(q)


def test_proteccion_vehiculo_pertenece_a_ocupante_y_termina_al_bajar(robot):
    p = partida(robot)
    q = miembro(p)
    v = Vehiculo(p.modelos["sedan"], q.x, q.y, 0)
    p.vehiculos.append(v)
    p.personas.remove(q)
    v.pasajeros = [q]
    v.conductor = q
    _poner(p, "vehiculo_indestructible", "combustible_infinito")
    salud = v.salud
    assert p.j.veh is None and p.truco_sin_gasto(v)
    p.danar_vehiculo(v, 100000, responsable=False)
    assert v.salud == salud and v.ardiendo < 0
    v.pasajeros.clear()
    v.conductor = None
    p.personas.append(q)
    assert not p.truco_veh_intacto(v) and not p.truco_sin_gasto(v)
    p.danar_vehiculo(v, 100000, responsable=False)
    assert v.salud == 0 and v.ardiendo >= 0


def test_permiso_deshabilitado_no_comparte_retorno_ni_dinero(robot, monkeypatch):
    p = partida(robot)
    q, e = miembro(p), agresor(p)
    _poner(p, "robar_agresores", "devolver_disparos")
    p.cfg["permitir_trucos"] = False
    monkeypatch.setattr(TC.random, "random", lambda: 0.)
    salud = q.salud
    TC.combatir(p, e, q, .1)
    assert q.salud < salud and not getattr(e, "tr_robo_tomado", False)
    assert q.dinero == e.dinero == 73
