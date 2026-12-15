"""Dos barrios, dos épocas: el cliente conduce, paga y recupera su vehículo."""
import json
import math

import pygame
import pytest

from juego import realismo_vehiculos as RV
from pruebas.test_caja_clientes import llegar
from pruebas.test_interiores_fisicos import preparar, abrir, caminar, elegir
from pruebas.test_rutinas_vehiculos import conducir, hasta, reales


PANADERIAS = (
    ("cliente_sorrentino_1", "nc_panaderia", "nc_berlina"),
    ("cliente_aprendices_1", "pdc_horno", "utilitario"),
)


def barrio(robot, local):
    p, _ = preparar(robot)
    l = p.lugares[local]
    p.cambiar_mapa(l.mapa, l.x, l.y)
    assert p.mundo.id == l.mapa and (p.mundo.epoca == 1929) == (local in ("nc_panaderia", "nc_almacenes"))
    p.mision = p.trabajo = None
    p.reloj = 12 * 60
    p.personas, p.vehiculos, p.objetos, p.explosiones = [], [], [], []
    p.t_poblar = p.t_evento = p.t_policia = 1e9
    p.plazas_activas.clear()
    return p, l


def propietario(robot, ident, local, modelo):
    p, l = barrio(robot, local)
    s = p.sis.rutinas_vehiculos
    s.datos.clear()
    s.actores.clear()
    s.coches.clear()
    s.poblar()
    assert not s.datos  # Vida realista desactivada.
    p.cfg["vida_realista"] = p.cfg["combustible"] = p.cfg["averias"] = True
    p.cfg["permitir_trucos"] = False
    s.poblar()
    s.poblar()
    assert set(s.datos) == {ident}
    r, q, v = s.datos[ident], s.actores[ident], s.coches[ident]
    assert q.tipo == "civil" and v.modelo["id"] == modelo and s.propietario(v) is r
    assert p.personas == [q] and p.vehiculos == [v] and v.plaza in p.plazas_activas
    return p, l, s, r, q, v


@pytest.mark.parametrize("caso", PANADERIAS)
def test_viaje_completo_compra_fisica_y_regreso_al_mismo_coche(robot, caso):
    _ida_y_vuelta(robot, caso)


def test_pinchazo_al_volver_de_sorrentino_espera_y_reanuda_la_misma_ruta(robot):
    _ida_y_vuelta(robot, PANADERIAS[0], pinchar=True)


def _ida_y_vuelta(robot, caso, pinchar=False):
    p, l, s, r, q, v = propietario(robot, *caso)
    antes, cuerpo, coche = q.dinero, r["cuerpo"], r["vehiculo"]
    cartera, litros = p.j.dinero, p.litros(v)
    conducir(robot, r)
    assert v.conductor is q and q not in p.personas and v.pasajeros == [q]
    assert not s._paso_puerta(r["plaza"], l.x, l.y)
    escena = abrir(robot, p, l)
    caja = p.sis.interiores_fisicos.caja

    class Viaje:
        def __repr__(self):
            return repr({
                "fase": r.get("fase"), "ruta": r.get("ruta"), "plaza": r.get("plaza"),
                "coche": (v.x, v.y, v.dir, v.vel, v.ia, v.plaza), "dueno": (q.x, q.y, q.estado),
                "al_volante": getattr(v, "conductor", None) is q, "pasajero": q in v.pasajeros,
                "gasolina": getattr(v, "litros", None), "salud": v.salud,
                "averias": [k for k in RV.BOOLEANOS if getattr(v, k, False)],
                "asistencia": (getattr(v, "_rv_servicio", None), getattr(v, "rv_asistencia", None)),
                "frenos": (p._obstaculo(v), p._piloto_gente(v), p._semaforo_rojo(v)) if p.mundo is escena.mundo.origen else None,
                "tienda": (l.x, l.y, q in escena.gente), "compra": q.necesidades_npc,
                "mundo": (p.mundo.id, p.dia, p.reloj, type(p.app.pila[-1]).__name__),
            })

    viaje = Viaje()
    hasta(robot, lambda: q in escena.gente and caja.esperando(q), diagnostico=viaje)
    assert v.conductor is None and v.plaza in p.plazas_activas and p.litros(v) < litros
    assert q.dinero == antes and not q.necesidades_npc.get("pagado")
    llegar(robot, escena, q, caja)
    destino = escena.plano.mostrador
    assert math.dist(escena.posiciones[q], (destino["x"], destino["y"])) <= 2.1
    coste = q.necesidades_npc["pagado"]
    assert coste > 0 and not caja.cobrar(escena)
    hasta(robot, lambda: r["fase"] == "volver_coche", diagnostico=viaje)
    assert v.conductor is q and v.pasajeros == [q] and q not in p.personas
    km, gasolina = v.km, p.litros(v)
    salida = v.x, v.y
    if pinchar:
        hasta(robot, lambda: v.vel > 4 and not getattr(v, "pinchada", False), diagnostico=viaje)
        p.pinchar(v)
        lugar, plaza = (v.x, v.y), r["plaza"]["id"]
        robot.frames(1, dt=.05)
        assert RV.danado(p, v) and v._rv_servicio == "rueda" and v.vel == 0, viaje
        espera, reserva = v.rv_asistencia, p.litros(v)
        robot.frames(100, dt=.05)
        assert 0 < v.rv_asistencia < espera and p.litros(v) == reserva
        assert (v.x, v.y) == lugar and r["fase"] == "volver_coche" and r["vueltas"] == 0
        assert v.conductor is q and v.pasajeros == [q] and p.plazas_activas[plaza] is v
        hasta(robot, lambda: not getattr(v, "_rv_servicio", None), pasos=650, diagnostico=viaje)
        assert not v.pinchada and v.rv_asistencia == 0 and (v.x, v.y) == lugar
        assert r["plaza"]["id"] == plaza and v.conductor is q and v.pasajeros == [q]
    hasta(robot, lambda: r["vueltas"] == 1, diagnostico=viaje)
    assert r["fase"] == "reposo" and v.plaza in p.plazas_activas
    assert v.km > km and p.litros(v) < gasolina and math.dist(salida, (v.x, v.y)) > 10
    assert v.plaza == r["plaza"]["id"] and v.dist(r["plaza"]["x"], r["plaza"]["y"]) < 1
    assert q in p.personas and q not in v.pasajeros and reales(p, cuerpo) == [q]
    assert q.dinero == q.tr_bolsillo["dinero"] == antes - coste
    assert q.necesidades_compras == 1 and s.propietario(v) is r and v._rv_id == coche
    assert p.j.dinero == cartera and p.app.pila[-1] is escena


def test_la_asistencia_no_autoriza_coger_un_coche_danado_ni_elimina_otros_danos(robot):
    p, _, s, r, q, v = propietario(robot, *PANADERIAS[0])
    p.pinchar(v)
    assert RV.danado(p, v) and not s._libre_coche(v, q)
    p.pasar_revision(v)
    conducir(robot, r)
    v.rv_averiado = True
    assert RV.danado(p, v) and s._libre_coche(v, q)
    v.salud -= 1
    assert not s._libre_coche(v, q)


@pytest.mark.parametrize("caso", PANADERIAS)
def test_no_compra_sin_fondos_ni_recibe_otra_cartera(robot, caso):
    p, _, s, r, q, v = propietario(robot, *caso)
    q.dinero = q.tr_bolsillo["dinero"] = 0
    antes = p.j.dinero
    robot.frames(20, dt=.05)
    s.poblar()
    assert r["fase"] == "reposo" and getattr(v, "conductor", None) is None
    assert s.actores[r["id"]] is q and q.dinero == q.tr_bolsillo["dinero"] == 0
    assert not getattr(q, "necesidades_compras", 0) and p.j.dinero == antes


@pytest.mark.parametrize("caso", PANADERIAS)
def test_guardar_al_volante_conserva_un_solo_conductor_y_coche(robot, caso):
    p, _, _, r, _, _ = propietario(robot, *caso)
    conducir(robot, r)
    ident, cuerpo, coche = r["id"], r["cuerpo"], r["vehiculo"]
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    s = p.sis.rutinas_vehiculos
    s.restaurar()
    s.poblar()
    q, v = s.actores[ident], s.coches[ident]
    assert reales(p, cuerpo) == [q] and v.conductor is q and v.pasajeros == [q]
    assert [a for a in p.vehiculos if getattr(a, "_rv_id", None) == coche] == [v]


def test_los_aprendices_pasillo_caja_y_salida_con_teclas(robot):
    p, l = barrio(robot, "pdc_horno")
    exterior, dinero = p.pos(), p.j.dinero
    s = abrir(robot, p, l)
    assert s.plano.datos["id"] == "horno_aprendices" and not s.mundo.transitable(48, 49)
    caminar(robot, s, (44, 49))
    pan = next(prod for pa, genero in p.surtido(l) if pa["id"] == "panaderia" for prod in genero)
    robot.tecla(pygame.K_RETURN)
    elegir(robot, pan["nombre"] + ":")
    robot.tecla(pygame.K_ESCAPE)
    caminar(robot, s, (55, 53))
    precio = p.precio_producto(l, pan)
    robot.tecla(pygame.K_RETURN)
    elegir(robot, "Pagar el pedido")
    assert p.j.dinero == dinero - precio and p.j.encima == [p._lote_de(pan)]
    caminar(robot, s, s.plano.entrada)
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is p and p.pos() == exterior
