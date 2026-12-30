"""Los planes y las ayudas dependen de la caja, del término municipal y de la época."""
import json

from ayudas import al_juego, elegir
from juego import proveedores as P, menus_alcaldia, menus_partidas, servicios_urbanos as SU
from juego import hacienda_local as HL, redes_urbanas as R, menus_proveedores as MP
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_184_alcalde import _alcalde, PB, PUEBLO


def alcalde(robot):
    p = _partida(robot, politica_municipal="efectos", alcaldia="todo", hacienda_local=True)
    p.j.dinero = p.j.banco = 500000
    _alcalde(p, PB)
    return p


def vecino(p, euros):
    q = Persona("civil", *p.pos())
    q.dinero = euros
    q.tr_bolsillo = {"dinero": euros}
    q.ficha = {"nombre": "Paco", "afecto": 13, "confianza": 21}
    p.personas.append(q)
    return q


def test_ventanas_pagos_y_fusiones(robot):
    p = alcalde(robot)
    menus_alcaldia.menu_presupuesto(p, PB)
    elegir(robot, "Compañías y tarifas locales")
    elegir(robot, "Acceso a internet")
    elegir(robot, "Comprar Brisa")
    assert P.propia(p, "internet", "Brisa")
    saldo = p.j.dinero
    assert saldo == 500000 - P.precio(p, "internet", "Brisa")
    elegir(robot, "Fusionar Brisa")
    assert P.fusionada(p, "internet", "Brisa")
    assert not P.adquirir(p, "internet", "Brisa") and p.j.dinero == saldo
    elegir(robot, "Contratar Brisa, 56")
    assert P.kbps(p) == 56
    elegir(robot, "Cancelar Brisa")
    assert P.kbps(p) == 20
    al_juego(robot)
    SU.abrir(p)
    elegir(robot, "Compañías y tarifas locales")
    elegir(robot, "Servicios gratuitos para todos")
    elegir(robot, "Velocidad por persona")
    elegir(robot, "1 TB por segundo")
    assert P.tarifa_publica(p) == 8000000000


def test_planes_por_epoca_y_mapa(robot):
    p = _partida(robot)
    for anio in (1800, 1929, 1962, 1990, 1998, 2001, 2010, 2026):
        p.mundo.epoca = anio
        assert ("datos" in P.sectores(p)) == (1962 <= anio < 1990)
        assert ("luz" in P.sectores(p)) == (anio >= 1880)
        assert ("internet" in P.sectores(p)) == (anio >= 1990)
        assert set(v for _, v in P.ofertas(p, "internet")) == {v for a, v, _ in P.TARIFAS if a <= anio}
    assert not P.adquirir(p, "luz", "Brisa")
    p.j.dinero = 500
    assert P.contratar(p, "internet", "Brisa", 1000000)
    assert not P.contratar(p, "internet", "Brisa", 1000000)
    assert P.kbps(p) == 1000000
    R.averias(p)[:] = ["fibra"]
    assert P.kbps(p) == 500
    origen = p.mundo
    p.mundo = p.mapas[PUEBLO]
    assert P.kbps(p) == 20
    p.mundo = origen
    R.averias(p)[:] = []
    p.dia += 30
    p.j.dinero = 0
    P.dia(p)
    assert p.j.dinero == 0 and P.kbps(p) == 20


def test_apagones_y_linea_de_reserva(robot):
    p = _partida(robot)
    p.j.dinero = 3000
    q = vecino(p, 350)
    assert P.contratar(p, "internet", "Horizonte", 1000000)
    assert P.contratar(p, "luz", "Horizonte")
    R.averias(p)[:] = ["linea"]
    assert P.kbps(p) == 10000 and P.kbps(p, q) == P.kbps(p, entidad=True) == 0
    assert R.suministro(p, "luz") and not R.red_publica(p, "luz")
    p.cfg["proveedores"] = False
    assert not R.suministro(p, "luz")
    p.cfg["proveedores"] = True
    p.dia += 30
    P.dia(p)
    despues = p.j.dinero
    P.dia(p)
    assert p.j.dinero == despues and P.contrato(p, "luz")["fin"] == p.dia + 30
    velocidad = P.contrato(p, "internet", q)["kbps"]
    _poner(p, "internet_infinito")
    assert P.kbps(p) is None and P.kbps(p, q) == velocidad == 100000


def test_usuarios_y_beneficios(robot):
    p = alcalde(robot)
    for marca in P.MARCAS:
        assert P.adquirir(p, "internet", marca) and P.integrar(p, "internet", marca)
    a, b, c = [vecino(p, dinero) for dinero in (10, 64, 1000000)]
    P.dia(p)
    assert P.kbps(p, a) == 20 and a.dinero == 10
    assert P.kbps(p, b) == 500 and P.kbps(p, c) == 8000000000
    assert c.dinero == P.efectivo(p, c) < 1000000
    banco = p.j.banco
    pagado = P.cobrar_beneficios(p)
    assert pagado > 0 and p.j.banco == banco + pagado
    assert not P.cobrar_beneficios(p)
    anterior = json.dumps(P.cuenta(p))
    P.dia(p)
    assert json.dumps(P.cuenta(p)) == anterior


def test_cobertura_municipal_y_cuatro_cajas(robot):
    p = alcalde(robot)
    l = p.alc_l(PB)
    l["arcas"] = 500000
    q = vecino(p, 2)
    p.j.ciudadania = 40
    antes = p.alc_aprobacion(PB)
    assert P.fijar_velocidad(p, -1)
    for i, fuente in enumerate(("dinero", "banco", "impuestos", "donativos")):
        if i:
            p.dia += 1
        HL._cuenta(p, PB)["voluntaria"] = fuente == "donativos"
        coste = P.presupuesto(p)
        saldos = (p.j.dinero, p.j.banco, l["arcas"])
        assert P.financiar(p, fuente)
        assert P.kbps(p, q) is None and P.kbps(p, entidad=True) is None
        assert P.financiar(p, fuente)
        P.dia(p)
        assert tuple(x - y for x, y in zip(saldos, (p.j.dinero, p.j.banco, l["arcas"]))) == tuple(
            coste if j == min(i, 2) else 0 for j in range(3))
        assert q.ficha["confianza"] == 22 + i and q.ficha["afecto"] == 14 + i
    assert p.alc_aprobacion(PB) > antes and p.j.ciudadania > 40
    p.cfg["permitir_trucos"] = False
    assert P.kbps(p, q) == 1000000
    p.dia += 1
    assert not P.fijar_velocidad(p, -1)
    l["arcas"] = 0
    P.dia(p)
    assert not P.cuenta(p).get("fuente") and P.kbps(p, q) == 20
    assert q.ficha["confianza"] == 25 and l["arcas"] == 0


def test_persistencia_y_sin_mandato(robot):
    p = alcalde(robot)
    assert P.adquirir(p, "agua", "Brisa")
    assert P.contratar(p, "internet", "Horizonte", 1000000)
    assert P.financiar(p, "dinero")
    antes = p.j.dinero
    assert menus_partidas.escribir_ranura(p, "1") and menus_partidas.cargar(p.app, "1")
    q = p.app.partida
    assert P.propia(q, "agua", "Brisa") and P.gratuito(q, "internet")
    assert q.j.dinero == antes
    q.cfg["alcaldia"] = "candidatura"
    q.dia += 1
    P.dia(q)
    assert not P.gratuito(q, "internet") and q.j.dinero == antes
    assert not P.integrar(q, "agua", "Brisa")
    assert not P.financiar(q, "banco")
    q.en_servidor = True
    assert not P.activo(q) and not P.contratar(q, "agua", "Brisa")


def test_contrato_de_reparacion_y_saldo_real(robot):
    p = _partida(robot)
    q = vecino(p, 100)
    q.dinero = 5
    assert not P.cobrar(p, q, 7) and P.efectivo(p, q) == 5
    assert P.cobrar(p, q, 1) and q.dinero == q.tr_bolsillo["dinero"] == 4
    assert not q.tr_bolsillo.get("control_finito")
    p.j.dinero = 100
    assert P.contratar(p, "agua", "Brisa")
    R.averias(p)[:] = ["presa"]
    assert not R.red_publica(p, "agua")
    SU.abrir(p)
    elegir(robot, "Compañías y tarifas locales")
    elegir(robot, "Abastecimiento de agua")
    elegir(robot, "Solicitar reparación incluida")
    assert R.red_publica(p, "agua")
    R.averias(p)[:] = ["presa"]
    assert not P.asistencia(p, "agua")


def test_cobertura_parcial_sin_pagar_doble(robot):
    p = alcalde(robot)
    q = vecino(p, 400)
    assert P.contratar(p, "internet", "Brisa", 250)
    P.dia(p)
    assert P.fijar_velocidad(p, 8000000000)
    coste_total = P.presupuesto(p)
    R.averias(p)[:] = ["linea"]
    bajo = P.presupuesto(p)
    assert 0 < bajo < coste_total
    saldo = p.j.banco
    assert P.financiar(p, "banco")
    assert saldo - p.j.banco == bajo and not P.gratuito(p, "internet")
    assert P.contrato(p, "internet")["fin"] == p.dia + 30
    p.dia += 1
    assert P.financiar(p, "banco")
    assert P.financiar(p, "banco")
    P.dia(p)
    assert P.contrato(p, "internet")["fin"] == p.dia + 30
    assert P.contrato(p, "internet", q)["fin"] == p.dia + 30
    assert P.kbps(p, q) == P.kbps(p, entidad=True) == 8000000000
