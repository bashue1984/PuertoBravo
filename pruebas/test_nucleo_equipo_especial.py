"""Granadas reales del núcleo: cargas finitas, autoría y áreas capturadas."""
import copy
import json

import pytest

from juego import equipo_especial as E, nucleo_estado as NE
from juego.entidades import Vehiculo
from pruebas.test_nucleo_leal import partida, miembro, persona
from pruebas.test_182_trucos import _poner


def enemigo(p, tipo="somnifero", x=15):
    q = persona(p, tipo="enemigo", confianza=0, nombre="Lanzador real")
    q.x += x
    q.arma = "especial_" + tipo
    q.hostil = q.activo = q.agresor = True
    q.estado, q.salud = "ataca", 100.
    return q


@pytest.mark.parametrize("tipo", sorted(E.TIPOS))
def test_carga_devuelta_roba_antes_del_efecto_y_el_nucleo_es_el_autor(robot, tipo):
    p = partida(robot)
    q, e = miembro(p), enemigo(p, tipo)
    _poner(p, "robar_agresores", "devolver_disparos")
    antes = p.j.dinero, copy.deepcopy(p.j.armas), copy.deepcopy(p.j.stats), p.j.estrellas
    salud = q.salud
    assert E.turno_npc(p, e, .1, q)
    assert e.dinero == 0 and e.arma is None and q.dinero == 146
    robada = next(o for o in q.tr_bolsillo["objetos"] if o.get("tipo") == "arma")
    assert robada["id"] == "especial_" + tipo and robada["municion"] == 3
    assert e.tr_bolsillo["municion"] == 0 and e.tr_robo_tomado
    assert len(p.explosiones) == 1
    lanzamiento = p.explosiones[0]
    assert lanzamiento["autor"] is q and lanzamiento["jugador"] is False
    assert lanzamiento["autor_id"] == E.fuente_id(q) and not lanzamiento.get("cm_autor_npc")
    assert not lanzamiento.get("_risa_devuelto_jugador")
    p.actualizar_combate(2)
    assert not p.explosiones and q.salud == salud and not E.incapacitado(p, q)
    if tipo in ("gas_doloroso", "gas_indoloro"):
        assert e.salud < 100
    elif tipo in ("somnifero", "aturdidora"):
        assert E.incapacitado(p, e)
    assert (p.j.dinero, p.j.armas, p.j.stats, p.j.estrellas) == antes


def test_sin_carga_no_roba_no_lanza_ni_crea_efecto(robot):
    p = partida(robot)
    q, e = miembro(p), enemigo(p)
    e.tr_bolsillo["municion"] = 0
    _poner(p, "robar_agresores", "devolver_disparos")
    antes = copy.deepcopy((q.tr_bolsillo, e.tr_bolsillo))
    E.turno_npc(p, e, .1, q)
    assert not p.explosiones and not getattr(e, "tr_robo_tomado", False)
    assert (q.tr_bolsillo, e.tr_bolsillo) == antes


def test_sin_permiso_el_nucleo_no_recibe_robo_ni_retorno(robot):
    p = partida(robot)
    q, e = miembro(p), enemigo(p)
    _poner(p, "robar_agresores", "devolver_disparos")
    p.cfg["permitir_trucos"] = False
    E.turno_npc(p, e, .1, q)
    assert p.explosiones[0]["autor"] is e and not p.explosiones[0]["jugador"]
    assert e.tr_bolsillo["municion"] == 3 and q.dinero == e.dinero == 73
    p.actualizar_combate(2)
    assert E.incapacitado(p, q)


def test_granada_de_aliado_core_usa_su_autoria_y_alcance_no_los_del_jugador(robot):
    p = partida(robot)
    q, e = miembro(p, tipo="aliado"), enemigo(p, x=150)
    q.arma = "especial_somnifero"
    E.turno_npc(p, q, .1, e, jugador=True)
    assert not p.explosiones and q.tr_bolsillo["municion"] == 4
    _poner(p, "alcance_mapa")
    E.turno_npc(p, q, .1, e, jugador=True)
    efecto = p.explosiones[0]
    assert efecto["autor"] is q and efecto["jugador"] is False and efecto["alcance_nucleo"]
    assert q.tr_bolsillo["municion"] == 3 and not efecto.get("cm_autor_npc")
    p.actualizar_combate(10)
    assert E.incapacitado(p, e) and not E.incapacitado(p, q)


def test_alcance_de_nube_core_conserva_altura_capturada_al_guardar(robot):
    p = partida(robot)
    q, e = miembro(p), enemigo(p)
    q.arma = "especial_gas_indoloro"
    _poner(p, "alcance_mapa")
    E.turno_npc(p, q, .1, e)
    p.actualizar_combate(2)
    nube = E._nubes(p)[-1]
    nube["z"] = 100.
    datos = json.loads(json.dumps(E.guardar(p)))
    p.truco_alternar("alcance_mapa")
    E.cargar(p, datos)
    antes = e.salud
    E.paso(p, .5)
    assert e.salud == pytest.approx(antes - 6), "CORE_AREA_HEIGHT"
    assert E._nubes(p)[-1]["autor"] is q
    # Un efecto corriente no hereda la opción solo por ser de otro PNJ.
    ordinario = enemigo(p, x=100)
    n = copy.copy(E._nubes(p)[-1])
    n.update(autor=ordinario, autor_id=E.fuente_id(ordinario), alcance_nucleo=False)
    antes = e.salud
    E._afectar(p, n, .5)
    assert e.salud == antes


def test_humo_core_capturado_oculta_sin_prestar_vista_al_jugador(robot):
    p = partida(robot)
    q, e = miembro(p), enemigo(p, x=12)
    q.arma = "especial_humo"
    _poner(p, "alcance_mapa")
    E.turno_npc(p, q, .1, e)
    p.actualizar_combate(2)
    nube = E._nubes(p)[-1]
    nube["z"] = 100.
    assert not E.vision(p, p.j, e)
    nube["alcance_nucleo"] = False
    assert E.vision(p, p.j, e)


def vehiculo(p, q):
    v = Vehiculo(p.modelos["sedan"], q.x, q.y, 0)
    p.vehiculos.append(v)
    p.personas.remove(q)
    v.conductor, v.pasajeros = q, [q]
    return v


def test_chaff_ajeno_respeta_inmunidad_solo_mientras_core_va_a_bordo(robot):
    p = partida(robot)
    q = miembro(p)
    v = vehiculo(p, q)
    e = enemigo(p)
    _poner(p, "inmunidad_equipo_especial")
    efecto = dict(tipo="chaff", x=v.x, y=v.y, z=0., radio=8.,
                  jugador=False, autor=e, autor_id=E.fuente_id(e))
    E._afectar(p, efecto, .1)
    assert not E.electronica(p, v) and not E.estado(v).get("chaff")
    v.pasajeros.clear()
    v.conductor = None
    p.personas.append(q)
    E._afectar(p, efecto, .1)
    assert E.electronica(p, v)


def test_chaff_core_permanente_no_deshabilita_vehiculo_de_otro_miembro(robot):
    p = partida(robot)
    q = miembro(p)
    amigo = miembro(p, nombre="Conductor del núcleo")
    e = enemigo(p)
    e.x = amigo.x + 2
    protegido, enemigo_v = vehiculo(p, amigo), vehiculo(p, e)
    q.arma = "especial_chaff"
    _poner(p, "chaff_permanente")
    assert NE.compartido(p, q, "chaff_permanente")
    E.turno_npc(p, q, .1, e)
    p.actualizar_combate(2)
    assert not E.electronica(p, protegido)
    assert E.estado(enemigo_v)["chaff_permanente"] is True
    E.paso(p, 31)
    assert E.electronica(p, enemigo_v)


def test_nube_del_core_muerto_conserva_no_dano_mutuo_tras_guardado(robot):
    p = partida(robot)
    q, e = miembro(p), enemigo(p, x=15)
    amigo = miembro(p, nombre="Otro miembro real")
    q.arma = "especial_gas_indoloro"
    E.turno_npc(p, q, .1, e)
    p.actualizar_combate(2)
    nube = E._nubes(p)[-1]
    assert nube["autor_nucleo"] == NE.ficha(p, q)["id"]
    p.herir_por_otro(q, 100000, e)
    assert q.muerto
    if q in p.personas:
        p.personas.remove(q)
    guardado = json.loads(json.dumps(E.guardar(p)))
    E.cargar(p, guardado)
    p.j.x = amigo.x = nube["x"]
    p.j.y = amigo.y = nube["y"]
    salud = p.j.salud, amigo.salud
    antes = e.salud
    E.paso(p, .5)
    assert (p.j.salud, amigo.salud) == salud, "DEAD_CORE_SOURCE_FRIENDSHIP"
    assert e.salud == pytest.approx(antes - 6)
    assert not any(a is q for a in E.N.actores(p))
    assert E._nubes(p)[-1].get("autor") is None
    # Un registro de cuerpo ajeno no autoriza inmunidad por usar el id del núcleo.
    falsa = copy.copy(E._nubes(p)[-1])
    falsa["cuerpo_nucleo"] = "cuerpo-ajeno"
    assert not E._amigos(p, falsa, amigo)
