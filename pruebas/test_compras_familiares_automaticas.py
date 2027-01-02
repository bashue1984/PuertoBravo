"""Cestas familiares del plan infantil. Un viaje y una cuenta por comercio."""
import copy
from collections import Counter

import pytest

from juego import ciclo_vida as C, infancia_familia as F, encuentros, plan_prision
from juego import infancia_rutina as R, industrias as I, juguetes_infancia as J, estado_redes as ER
from pruebas.ayudas import elegir
from pruebas.test_infancia_compras import familia, abrir, inicio, producto, COMPRAS
from pruebas.test_juguetes_infancia import entrar
from pruebas.test_plan_infancia import alternar


def programar(p):
    s = p.sis.infancia
    s.datos["inicio_prision"] = True
    s._programar(300, cuidado=True)
    return s.datos["avance"]


def maximos(p, ident):
    compras, local = p.sis.infancia_compras, p.sis.comercio_local
    ficha = compras.ficha(ident)
    l = p.lug(ficha["lugar"])
    ofertas = local.ofertas(l, ficha["servicio"], "llevar")
    cantidades = {o["id"]: o["maximo"] for o in ofertas if o["maximo"] and compras.seguro(ficha, o["id"])}
    return l, cantidades, sum(cantidades.get(o["id"], 0) * o["precio"] for o in ofertas)


def almacen(p):
    lotes = p.j.despensa.get(F._hogar(p.sis.infancia).id, [])
    resultado = Counter()
    for lote in lotes:
        resultado[lote["id"]] += lote["n"]
    return resultado


def test_tres_tiendas_por_sus_maximos_aunque_no_quede_dinero(familia):
    p = familia
    s = p.sis.infancia
    avance = programar(p)
    p.cfg["compartir_nevera"] = True
    p.j.dinero = 7
    p.hon().update(fiado=19, fiado_dia=0)
    esperadas, gasto = Counter(), 0
    antes = p.mundo, p.j.x, p.j.y, list(p.app.pila)
    for ident in COMPRAS:
        l, cantidades, total = maximos(p, ident)
        assert cantidades
        esperadas.update(cantidades)
        gasto += total
        r = p.sis.infancia_compras.automatica(ident, avance)
        assert r["ok"] and r["minutos"] == 15
        assert not maximos(p, ident)[1]
        assert p.sis.comercio_local.caja(l)["saldo"] == total
        assert almacen(p) == esperadas and not p.j.encima
    assert (p.mundo, p.j.x, p.j.y, p.app.pila) == antes
    assert p.reloj == inicio(p) + 45 and avance["restante"] == 255
    assert s.datos["actividades_anuales"] == dict.fromkeys(COMPRAS, 1)
    assert p.j.stats["compras"] == len(p.sis.comercio_local.datos["recibos"]) == 3
    assert p.j.dinero == 0 and p.hon()["fiado"] == 19 + gasto - 7 and p.hon()["fiado_dia"] == 0
    assert all(r["confianza"] == 100 for r in F._registros(s))
    assert F.comer(s) > 1 and sum(almacen(p).values()) < sum(esperadas.values())


def test_comprar_todo_a_mano_en_esta_modalidad_carga_solo_la_diferencia(familia, robot):
    p = familia
    p.sis.infancia.datos["inicio_prision"] = True
    p.j.dinero = 2
    _, cantidades, total = maximos(p, COMPRAS[1])
    abrir(p, COMPRAS[1])
    elegir(robot, "Comprar todo")
    elegir(robot, "Cancelar")
    assert p.j.dinero == 2 and not almacen(p) and not p.hon()["fiado"]
    elegir(robot, "Comprar todo")
    elegir(robot, "Confirmar compra")
    assert almacen(p) == cantidades and not p.j.encima
    assert p.hon()["fiado"] == total - 2 and p.hon()["fiado_dia"] == p.dia and not p.j.dinero
    guardado = copy.deepcopy(p.a_dict())
    p.app.empezar_partida(guardado)
    assert robot.p.hon()["fiado"] == total - 2 and almacen(robot.p) == cantidades


def test_agotado_no_cobra_y_al_anio_siguiente_se_repone(familia):
    p = familia
    avance = programar(p)
    p.j.dinero = 0
    compras = p.sis.infancia_compras
    ident = COMPRAS[1]
    l, cantidades, total = maximos(p, ident)
    assert compras.automatica(ident, avance)["ok"]
    reloj = p.reloj
    assert not compras.automatica(ident, avance)["ok"]
    assert p.reloj == reloj and p.hon()["fiado"] == total
    p.dia = C.estado(p)["dia"] = 366
    p.reloj = inicio(p)
    siguiente = maximos(p, ident)[2]
    assert siguiente > 0 and compras.automatica(ident, avance)["ok"]
    assert p.hon()["fiado"] == p.sis.comercio_local.caja(l)["saldo"] == total + siguiente
    assert p.sis.infancia.datos["actividades_anuales"] == {ident: 2}


def test_una_sola_unidad_se_entrega_en_casa_y_no_hay_productos_inadecuados(familia):
    p = familia
    avance = programar(p)
    c = p.sis.comercio_local
    l = p.lug("lyons_alimentacion")
    servicio = c._servicio(l, l.id, "llevar")
    stock = dict.fromkeys(servicio["productos"], 0)
    stock.update(pan=1, queso=8)
    c.datos.setdefault("almacenes", {})[l.id] = dict(dia=p.dia, stock=stock)
    p.producto("queso")["cafeina"] = 10
    precio = p.precio_producto(l, p.producto("pan"))
    assert p.sis.infancia_compras.automatica(COMPRAS[0], avance)["ok"]
    assert almacen(p) == {"pan": 1} and not p.j.encima
    assert p.j.dinero == 1000 - precio and not p.hon()["fiado"]
    assert c._almacen(servicio)["stock"]["queso"] == 8


@pytest.mark.parametrize("cambio", ["tutor", "avance", "edad", "local", "producto"])
def test_interrupcion_no_deja_ni_deuda_ni_pedido_fantasma(familia, monkeypatch, cambio):
    p = familia
    s = p.sis.infancia
    avance = programar(p)
    p.j.dinero = 0
    compras = p.sis.infancia_compras
    paso = C.paso

    def interrumpir(actual, minutos):
        paso(actual, minutos)
        if cambio == "tutor":
            compras._tutor()["cuerpo"]["muerto"] = True
        elif cambio == "avance":
            s.datos["avance"] = dict(avance)
        elif cambio == "edad":
            C.cuerpo(p)["edad_dias"] = 18 * C.ANIO
        elif cambio == "local":
            p.lugares.pop("lyons_alimentacion")
        else:
            p.producto("pan")["precio"] += 5

    monkeypatch.setattr(C, "paso", interrumpir)
    assert not compras.automatica(COMPRAS[0], avance)["ok"]
    assert not almacen(p) and not p.j.encima and not p.hon()["fiado"]
    assert not p.j.comercio_local.datos and not s.datos.get("actividades_anuales")
    assert not compras._pedidos and compras._confirmacion is None


def test_se_reponen_las_tres_cestas_en_cada_edad_de_compra(familia):
    p = familia
    s = p.sis.infancia
    compras = p.sis.infancia_compras
    p.j.dinero = 0
    gasto = unidades = 0
    for edad in range(6, 18):
        C.cuerpo(p)["edad_dias"] = edad * C.ANIO
        p.dia = C.estado(p)["dia"] = edad * 365 + 1
        p.reloj = inicio(p)
        avance = programar(p)
        # El primer día del año puede ser domingo. Sin abrir no hay caja ni crédito.
        if not p.sis.comercio_local._abierto(p.lug("lyons_alimentacion")):
            assert compras.automatica(COMPRAS[0], avance)["motivo"] == "lugar_cerrado"
            assert p.hon()["fiado"] == gasto and p.reloj == inicio(p)
        p.dia = C.estado(p)["dia"] = p.dia + (1 - p.dia) % 7
        for ident in COMPRAS:
            _, cesta, importe = maximos(p, ident)
            r = compras.automatica(ident, avance)
            assert r["ok"], (edad, ident, r["motivo"])
            assert r["compra"]["cantidad"] == sum(cesta.values()) > 0
            assert r["compra"]["fiado"] == importe
            gasto += importe
            unidades += sum(cesta.values())
        assert len(almacen(p)) == 14
        assert s.datos["actividades_anuales"] == dict.fromkeys(COMPRAS, edad + 1)
    assert p.j.stats["compras"] == 36 and unidades == 4320
    assert p.hon()["fiado"] == p.j.stats["gastado_comida"] == gasto


def test_solo_el_avance_vigente_y_los_destinos_infantiles(familia):
    p = familia
    a = programar(p)
    reloj = p.reloj
    compras = p.sis.infancia_compras
    assert not compras.automatica(COMPRAS[0], dict(a))["ok"]
    assert not compras.automatica("lyons_wimpy", a)["ok"]
    a["pausado"] = True
    assert not compras.automatica(COMPRAS[0], a)["ok"]
    a["pausado"] = False
    C.cuerpo(p)["edad_dias"] = 5 * C.ANIO
    assert not compras.automatica(COMPRAS[0], a)["ok"]
    assert not p.j.comercio_local.datos and not p.hon()["fiado"] and p.reloj == reloj


def test_plan_espera_la_apertura_de_la_tienda_y_del_edificio(familia, monkeypatch):
    p = familia
    p.reloj = 0
    s = p.sis.infancia
    s.datos.update(inicio_prision=True, plan_escolar={
        "persona": C.cuerpo(p)["id"], "activo": True, "acciones": [COMPRAS[0]]})
    assert plan_prision.programar(s)
    anterior = encuentros.horario_local

    def horarios(actual, lugar):
        if lugar.id == "lyons_alimentacion":
            return 8, 19, []
        if lugar.id == "lyons_entrada":
            return 10, 20, []
        return anterior(actual, lugar)

    monkeypatch.setattr(encuentros, "horario_local", horarios)
    plan_prision._actividades(s, s.datos["avance"], {COMPRAS[0]})
    assert p.reloj == 10 * 60 + 15
    assert sum(almacen(p).values()) == 144 and not s.datos["avance"]["pendientes"]


def test_todas_las_tiendas_en_el_plan_normal_sin_marcar_otras_actividades(familia, robot):
    p = familia
    p.cfg["servicios_urbanos"] = True
    s = p.sis.infancia
    alternar(p)
    elegir(robot, "Acciones automáticas de la infancia")
    elegir(robot, "Visitar todas las tiendas y comprar de todo")
    assert set(R.seleccion(s)) == {*COMPRAS, J.ID}
    elegir(robot, "Visitar todas las tiendas y comprar de todo")
    assert not R.seleccion(s)
    elegir(robot, "Visitar todas las tiendas y comprar de todo")
    p.app.cerrar(p.app.pila[-1])
    assert s.programar_rutina()
    plan_prision.actividades(s, s.datos["avance"], set(R.seleccion(s)))
    assert not s.datos["avance"]["pendientes"]
    assert all(not maximos(p, k)[1] for k in COMPRAS)
    assert all(not I.disponibles(p, d) for d in J._oferta(p).values())
    assert sum(almacen(p).values()) == 360
    assert sum(ER.cuenta(p)["compras"].values()) == 20


@pytest.mark.parametrize("prision", [False, True])
def test_la_cesta_manual_parcial_no_sustituye_la_compra_automatica(familia, robot, prision):
    p = familia
    s = p.sis.infancia
    p.cfg["servicios_urbanos"] = True
    producto(p, abrir(p), "pan").accion()
    entrar(p)
    elegir(robot, "Tren de madera")
    assert ER.cuenta(p)["compras"] == {"tren": 1}
    amistad = s.datos["amistad"]
    s.datos["inicio_prision"] = prision
    R.activar(s)
    acciones = {COMPRAS[0], J.ID}
    for k in acciones:
        R.elegir(s, k, True)
    p.sis.nucleo.estado()["compartir_fondos"] = False
    p.j.dinero = 0
    debe = maximos(p, COMPRAS[0])[2] + sum(I.disponibles(p, d) * d["precio"] for d in J._oferta(p).values())
    assert s.programar_rutina()
    plan_prision.actividades(s, s.datos["avance"], acciones)
    assert not maximos(p, COMPRAS[0])[1] and sum(almacen(p).values()) == 143
    assert all(not I.disponibles(p, d) for d in J._oferta(p).values())
    assert sum(ER.cuenta(p)["compras"].values()) == 20
    assert p.hon()["fiado"] == debe and s.datos["amistad"] == amistad
    # Al reanudar otro turno del mismo año no se vuelve a pagar tras la reposición.
    p.dia = C.estado(p)["dia"] = 2
    p.reloj = inicio(p)
    s.datos.pop("avance")
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = robot.p
    s = p.sis.infancia
    assert s.programar_rutina()
    plan_prision.actividades(s, s.datos["avance"], acciones)
    assert maximos(p, COMPRAS[0])[1] and p.hon()["fiado"] == debe
