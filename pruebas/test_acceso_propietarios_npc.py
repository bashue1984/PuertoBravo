"""La búsqueda de un cliente no invalida su título ni le presta los del protagonista."""
import copy

import pytest

from juego import acceso_propietarios as AP, ciclo_vida, justicia_npc, trayecto_actor, trucos_mundo
from pruebas.test_182_trucos import _partida, _poner, _enemigo
from pruebas.test_posesion_agua import _cargar_dict
from pruebas.test_posesion_compras import preparar as tienda, estante, pagar
from pruebas.test_posesion_controles import _preparar
from pruebas.test_posesion_trayectos import _estacion
from pruebas.test_sucesion_laboral import _empleado


def _busqueda(p, q):
    nivel = justicia_npc.limite_puntos()
    justicia_npc._estado(q, True)["puntos"] = nivel
    assert justicia_npc.nivel(p, q) == justicia_npc.nivel_por_puntos(nivel) > 0


def _negocio(p, q, l):
    contacto = {"nombre": q.nombre, "vida_id": ciclo_vida.cuerpo(p, q)["id"]}
    p.j.conocidos.append(contacto)
    estado = trucos_mundo.estado_conocido(p, contacto)
    estado["negocio"] = l.id
    return estado


def test_billete_del_propietario_buscado_se_revalida_antes_de_cobrar(robot):
    p, q = _estacion(robot)
    salida = p.lugares["puerto_bravo_tren"]
    _busqueda(p, q)
    p.j.propiedades.append(salida.id)
    assert not trayecto_actor.rutas(p, q, None)
    p.j.propiedades.remove(salida.id)
    estado = _negocio(p, q, salida)
    rutas = trayecto_actor.rutas(p, q, None)
    assert rutas
    viaje = next(r for r in rutas if r.llegada.mapa == "villaseca")
    saldo = q.dinero
    estado["negocio"] = viaje.llegada.id
    assert not trayecto_actor._viajar(p, q, None, viaje) and q.dinero == saldo
    estado["negocio"] = salida.id
    assert trayecto_actor._viajar(p, q, None, viaje)
    assert q.dinero == saldo - viaje.euros and q.mapa == viaje.llegada.mapa
    assert justicia_npc.denunciado(p, q)


def test_un_homonimo_no_es_el_dueno_ni_hereda_el_acceso(robot):
    p, q = _estacion(robot)
    l = p.lugares["puerto_bravo_tren"]
    _negocio(p, q, l)
    assert AP.permite(p, l, q)
    p.j.conocidos.append({"nombre": q.nombre, "vida_id": "otra_persona"})
    assert not AP.permite(p, l, q)
    p.j.conocidos.pop(-2)
    assert not AP.permite(p, l, q)


def test_la_compra_de_un_enemigo_sigue_siendo_suya_al_cambiar_la_agenda(robot):
    p = _partida(robot)
    _poner(p, "negocios_personajes")
    q = _enemigo(p, p.j.x, p.j.y)
    _busqueda(p, q)
    c = {"nombre": q.nombre, "vida_id": ciclo_vida.cuerpo(p, q)["id"]}
    p.j.conocidos = [c]
    estado = trucos_mundo.estado_conocido(p, c)
    estado["dinero"] = 10 ** 7
    trucos_mundo._vida_conocidos(p)
    l = p.lugares[estado["negocio"]]
    assert AP.permite(p, l, q)
    otro = _enemigo(p, q.x, q.y)
    p.j.conocidos = [{"nombre": otro.nombre, "vida_id": ciclo_vida.cuerpo(p, otro)["id"]}]
    assert AP.permite(p, l, q) and not AP.permite(p, l, otro)


@pytest.mark.parametrize("tipo", ("policia", "enemigo", "banda"))
def test_el_titulo_se_respeta_en_todos_los_bandos_y_tras_recargar(robot, tipo):
    p, q = _preparar(robot, tipo)
    p.cfg["mundo_se_abre"] = p.cfg["vida_realista"] = False
    p.cfg["horarios"] = "nada"
    p.reloj = 12 * 60
    salida = p.lugares["puerto_bravo_tren"]
    q.x, q.y = salida.x, salida.y
    p.personas[:], p.vehiculos[:] = [q], []
    assert p.sis.posesion.entrar(q)
    _busqueda(p, q)
    assert not trayecto_actor.rutas(p, q, None)
    _negocio(p, q, salida)
    assert trayecto_actor.rutas(p, q, None) and not AP.permite(p, "bar_puerto", q)
    p = _cargar_dict(robot, copy.deepcopy(p.a_dict()))
    q = p.sis.posesion.actor()
    assert q.tipo == tipo and justicia_npc.denunciado(p, q)
    assert trayecto_actor.rutas(p, q, None)


def test_compra_del_titular_buscado_mantiene_precio_y_busqueda(robot):
    p, q, l, s = tienda(robot)
    _busqueda(p, q)
    _negocio(p, q, l)
    assert AP.permite(p, l, q)
    antes = q.dinero
    estante(robot, p, s)
    pagar(robot, s)
    assert q.dinero < antes and justicia_npc.denunciado(p, q)


def test_una_cesion_por_sueno_cesa_al_recuperar_el_negocio(robot):
    p, q = _estacion(robot)
    l = p.lugares["bar_puerto"]
    pid = q._vida_social_id = "lucia"
    ciclo_vida.cuerpo(p, q)
    p.ced()["cedidos"][l.id] = {"tipo": "sueno", "pid": pid}
    assert AP.permite(p, l, q)
    p.j.propiedades.append(l.id)
    assert not AP.permite(p, l, q)


def test_el_jefe_no_comparte_titulo_con_la_plantilla_ni_lo_conserva_tras_la_venta(robot):
    p, l, q = _empleado(robot)
    _busqueda(p, q)
    assert AP.permite(p, l, q)
    assert not AP.permite(p, l, next(iter(p._sucesion_empleados)))
    assert not AP.permite(p, copy.copy(l), q)
    p.j.propiedades.append(l.id)
    assert not AP.permite(p, l, q)
