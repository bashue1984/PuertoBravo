"""Locales de carretera: acceso nativo, rutas conservadas y servicios separados."""
import json
import math

import pygame
import pytest

from pathlib import Path

from juego import agua_libre, areas_servicio, ciclo_vida, combustible, enlinea, menus_lugar, menus_lugares, rutas
from juego.menus import Menu
from pruebas.ayudas import partida, elegir, al_juego


LOCALES = ("vs_little_chef", "cb_happy_eater", "sl_welcome_break", "mf_venta_carretera")
SURTIDORES = ("sl_welcome_break_surtidor", "mf_venta_surtidor")
DESCANSO = "sl_welcome_break_descanso"
ENTRADAS = LOCALES + SURTIDORES + (DESCANSO,)
CAMINOS = (
    ("vs_little_chef", "vs_salida_sur", "salida_norte", 18, .5),
    ("cb_happy_eater", "cb_salida_este", "sl_salida_oeste", 25, .5),
    ("sl_welcome_break", "sl_salida_sur", "vs_salida_este", 35, .8),
    ("mf_venta_carretera", "mf_salida_sur", "vs_salida_norte", 30, .7),
)


def nueva(robot, **opciones):
    ajustes = dict(horarios="apagado", permitir_trucos=False, vida_realista=False,
                   viajes_trayecto=False, sin_policia=True, piloto_gps=False)
    ajustes.update(opciones)
    p = partida(robot, dinero=10000, **ajustes)
    ciclo_vida.estado(p)
    p.j.infancia.datos["fase"] = "adulta"
    p.dia, p.reloj = 1, 600
    p.mision = p.trabajo = None
    return p


def colocar(p, ident):
    l = p.lugares[ident]
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    if p.j.veh is not None:
        p.j.veh.x, p.j.veh.y, p.j.veh.vel = l.x, l.y, 0
    return l


@pytest.mark.parametrize("ident", ENTRADAS)
def test_entrada_visible_transitable_y_alcanzable_andando(robot, ident):
    p = nueva(robot)
    l = colocar(p, ident)
    assert p.mundo.lugares[ident] is l and l.get("sin_conexion") is True
    assert l.get("edificio_id") == ident
    assert p.mundo.transitable(l.x, l.y)
    assert p.mundo.superficie(l.x, l.y) == "acera"
    assert all(otro is l or math.hypot(otro.x - l.x, otro.y - l.y) > 12
               for otro in p.mundo.lugares.values())
    if l.get("lado") == "S":
        p.j.x -= 6
        tecla = pygame.K_RIGHT
    else:
        p.j.y -= 6
        tecla = pygame.K_UP
    antes = math.hypot(p.j.x - l.x, p.j.y - l.y)
    robot.frames(3, mantener=(tecla,), dt=.1)
    assert math.hypot(p.j.x - l.x, p.j.y - l.y) < antes
    assert p.j.veh is None and p.mundo.transitable(*p.pos())


@pytest.mark.parametrize("local,salida,destino,km,horas", CAMINOS)
@pytest.mark.parametrize("con_vehiculo", [False, True])
def test_carretera_nativa_ida_y_vuelta_conserva_destino_tiempo_y_vehiculo(
        robot, local, salida, destino, km, horas, con_vehiculo):
    p = nueva(robot)
    negocio = colocar(p, local)
    origen = colocar(p, salida)
    llegada = p.lugares[destino]
    assert negocio.mapa == origen.mapa
    assert origen.get("a_lugar") == destino and llegada.get("a_lugar") == salida
    assert origen.get("km") == km and origen.get("horas") == horas
    assert not origen.get("a_pie") and not origen.get("puerta_interior")
    v = None
    if con_vehiculo:
        v = p.crear_vehiculo("utilitario", origen.x, origen.y, 0, None)
        p._subir(v, False, callar=True)
        v.vel = 0
        v.salud = 73
    dinero = p.j.dinero
    for puerta, objetivo in ((origen, llegada), (llegada, origen)):
        colocar(p, puerta.id)
        antes = p.dia * 1440 + p.reloj
        menus_lugares.salida(p, puerta)
        m = p.app.pila[-1]
        assert isinstance(m, Menu)
        prefijo = "Tomar la carretera" if con_vehiculo else "Ir a "
        elegir(robot, prefijo)
        assert p.app.pila[-1] is p and p.mundo.id == objetivo.mapa
        assert p.mundo.transitable(*p.pos())
        assert p.dia * 1440 + p.reloj == pytest.approx(antes + puerta.get("horas") * 60)
        assert p.j.veh is v and p.j.dinero == dinero
        if con_vehiculo:
            assert v in p.vehiculos and v.salud == 73
    assert p.mundo.id == negocio.mapa


@pytest.mark.parametrize("ident", LOCALES)
def test_local_canonico_y_posicion_persisten_sin_adquirir_servicios_vecinos(robot, ident):
    p = nueva(robot)
    l = colocar(p, ident)
    assert l.tipo == "comida" and l.get("precio") > 0
    assert not l.get("ingreso") and not l.get("surtidor") and not l.get("precio_noche")
    p.j.propiedades.append(ident)
    guardado = json.loads(json.dumps(p.a_dict()))
    robot.app.empezar_partida(guardado)
    p = robot.p
    assert p.mundo.id == l.mapa and p.pos() == pytest.approx((l.x, l.y))
    assert ident in p.j.propiedades
    assert not any(i in p.j.propiedades for i in SURTIDORES + (DESCANSO,))
    assert p.lugares[ident] is p.mundo.lugares[ident]


def comprobar_cobro_area(p, l, antes, cobro):
    negocio = areas_servicio.negocio(p, l)
    assert negocio.id in ("sl_welcome_break", "mf_venta_carretera")
    esperado = json.loads(json.dumps(antes))
    cajas = esperado.setdefault("cajas", {})
    caja = cajas.setdefault(negocio.id, {"saldo": 0, "ventas": 0, "cobrado": 0})
    caja["saldo"] += cobro
    caja["ventas"] += cobro
    assert p.j.comercio_local.datos == esperado
    assert p.sis.comercio_local.caja(negocio) == caja


@pytest.mark.parametrize("ident", SURTIDORES)
def test_surtidor_nativo_reposta_detenido_sin_truco_ni_caja_del_restaurante(robot, ident):
    p = nueva(robot, combustible=True)
    l = colocar(p, ident)
    assert l.tipo == "tienda" and combustible.tiene_surtidor(l)
    assert l.get("servicio_carretera") == "surtidor"
    assert l.get("vende") == [] and not l.get("precio") and not l.get("ingreso")
    assert not p.truco_en_vehiculo_al_sitio()
    v = p.crear_vehiculo("utilitario", l.x, l.y, 0, None)
    p._subir(v, False, callar=True)
    v.litros, v.vel, v.motor_apagado = 0, 0, True
    dinero = p.j.dinero
    caja = json.loads(json.dumps(p.j.comercio_local.datos))
    menus_lugar.lugar(p, l)
    assert isinstance(p.app.pila[-1], Menu)
    elegir(robot, "Echar diez litros")
    assert p.j.veh is v and v in p.vehiculos and v.motor_apagado
    assert p.litros(v) == pytest.approx(10)
    assert p.j.dinero == dinero - max(1, int(round(10 * combustible.precio_litro(l))))
    comprobar_cobro_area(p, l, caja, dinero - p.j.dinero)
    al_juego(robot)
    assert p.app.pila[-1] is p and p.j.veh is v


def test_alojamiento_nativo_cobra_una_noche_y_usa_el_reloj_real(robot):
    p = nueva(robot)
    l = colocar(p, DESCANSO)
    assert l.tipo == "hotel" and l.get("precio_noche") == 45
    assert l.get("servicio_carretera") == "descanso"
    assert not l.get("precio") and not l.get("ingreso")
    p.j.salud = 30
    dinero, momento = p.j.dinero, p.dia * 1440 + p.reloj
    caja = json.loads(json.dumps(p.j.comercio_local.datos))
    menus_lugar.lugar(p, l)
    elegir(robot, "Pasar la noche")
    assert p.j.dinero == dinero - 45 and p.j.salud == p.j.salud_max
    assert p.dia * 1440 + p.reloj == pytest.approx(momento + 480)
    comprobar_cobro_area(p, l, caja, dinero - p.j.dinero)
    al_juego(robot)
    assert p.app.pila[-1] is p and p.mundo.id == l.mapa


@pytest.mark.parametrize("embarcadero,local", [
    ("cb_embarcadero", "cb_happy_eater"), ("sl_embarcadero", "sl_welcome_break")])
def test_muelle_costero_conserva_barco_real_y_acceso_terrestre(robot, embarcadero, local):
    p = nueva(robot)
    l = colocar(p, embarcadero)
    menus_lugares._zarpar(p, l, "lancha",
                         propio={"modelo": "lancha", "nombre": "Propia", "salud": 100})
    v = p.j.veh
    assert v is not None and p.mundo.tipo == "mar" and agua_libre.en_agua(p, v)
    muelle = p.lugares[l.get("a_lugar")]
    colocar(p, muelle.id)
    assert agua_libre.atracar(p, muelle, v)
    assert p.j.veh is v and v in p.vehiculos and p.mundo.id == l.mapa
    assert not agua_libre.en_agua(p, v)
    p.salir_vehiculo(forzado=True)
    assert p.j.veh is None
    negocio = p.lugares[local]
    assert negocio.mapa == p.mundo.id and p.mundo.transitable(negocio.x, negocio.y)


def test_catalogo_oficial_excluye_todas_las_entradas_de_carretera(datos_de_serie):
    oficial = json.loads((Path(rutas.base()) / "servidor/mundo.json").read_text(encoding="utf-8"))
    actual = enlinea.mundo_servidor()
    assert enlinea.mundo_canonico(actual) == enlinea.mundo_canonico(oficial)
    serializado = json.dumps(actual, ensure_ascii=False)
    assert all(ident not in serializado for ident in ENTRADAS)
