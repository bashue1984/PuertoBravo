"""Ayudas, comida y ejercicio por los controles, compras y reloj nativos."""
import copy
import json

import pygame
import pytest

from juego import ciclo_vida as C, necesidades_npc as N, cafeterias, navegacion_interiores as NI
from juego.menus import Menu
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_familia_cuidados import _sitio, _recargar
from pruebas.test_necesidades_npc import _persona


def base(robot, edad=70, realista=False):
    p = _partida(robot, trucos=False, vida_realista=realista, horarios="apagado",
                 atropellos_realistas=False, suenos_noche=False)
    p.j.dinero = 10000
    p.mision = p.trabajo = None
    p.app.pila[:] = [p]
    C.cuerpo(p).update(edad_dias=edad * C.ANIO, limite_dias=150 * C.ANIO)
    return p, _sitio(p, "hospital")


@pytest.mark.parametrize("ident,precio", [("baston", 25), ("silla_manual", 350), ("silla_motor", 2500)])
def test_comprar_equipar_y_guardar_conserva_cuerpo_stock_y_pago(robot, ident, precio):
    p, l = base(robot)
    s = p.sis.apoyos_movilidad
    s.menu(l)
    assert isinstance(p.app.pila[-1], Menu)
    opcion = next(o for o in p.app.pila[-1].opciones if o.texto.startswith("Comprar " + s.ficha(ident)["nombre"]))
    opcion.accion()
    assert s.actual()[0]["id"] == ident
    assert p.j.dinero == 10000 - precio
    stock = s._stock(l, s.ficha(ident))["cantidad"]
    assert not s.comprar(l, ident) and s._stock(l, s.ficha(ident))["cantidad"] == stock
    assert s.equipar(None) and s.actual() == (None, None)
    assert s.equipar(ident)
    p = _recargar(robot, p)
    assert p.sis.apoyos_movilidad.actual()[0]["id"] == ident
    assert p.j.dinero == 10000 - precio
    assert p.sis.apoyos_movilidad._stock(p.lugares[l.id], p.sis.apoyos_movilidad.ficha(ident))["cantidad"] == stock


def test_bateria_solo_se_gasta_en_marcha_y_recarga_con_tiempo_y_dinero(robot):
    p, l = base(robot)
    s = p.sis.apoyos_movilidad
    assert s.comprar(l, "silla_motor")
    e = s.actual()[1]
    s._gastar(p.j, .25)
    antes = e["carga"]
    s._gastar(p.j, .25)
    assert e["carga"] == antes
    p.j.x += 1
    s._gastar(p.j, .25)
    assert 0 < e["carga"] < antes
    e["carga"] = 0
    assert s.factor() < 1
    p.j.x, p.j.y = l.x, l.y
    reloj, dinero = p.reloj, p.j.dinero
    assert s.cargar()
    assert e["carga"] == 100
    assert p.reloj == pytest.approx(reloj + 120) and p.j.dinero == dinero - 2
    assert not s.cargar()


def test_silla_manual_conserva_teclas_y_no_se_convierte_en_vehiculo(robot):
    p, l = base(robot)
    assert p.sis.apoyos_movilidad.comprar(l, "silla_manual")
    # La plaza nativa evita paredes; no sustituimos la función de movimiento.
    p.j.x, p.j.y, p.j.dir = p.mundo.plaza_junto_a(l)
    antes = p.pos()
    robot.frames(20, mantener=(pygame.K_UP,))
    assert p.pos() != antes and p.j.veh is None
    assert p.sis.apoyos_movilidad.actual()[0]["id"] == "silla_manual"


def test_npc_paga_su_ayuda_y_se_comparte_el_stock_real(robot):
    p, l = base(robot)
    q = _persona(p, lugar=l, dinero=100)
    C.cuerpo(p, q)["edad_dias"] = 70 * C.ANIO
    s = p.sis.apoyos_movilidad
    s._npc(q)
    assert s.actual(q)[0]["id"] == "baston"
    assert q.tr_bolsillo["dinero"] == q.dinero == 75
    assert s._stock(l, s.ficha("baston"))["cantidad"] == 7
    s._npc(q)
    assert q.dinero == 75
    restaurado = json.loads(json.dumps(N.guardar_persona(q)))
    assert restaurado["ciclo_vida"]["apoyo_movilidad"]["activo"] == "baston"


def test_opciones_obsoletas_y_espiritu_no_compran_entrenan_ni_viajan(robot):
    p, l = base(robot)
    s = p.sis.apoyos_movilidad
    s.menu(l)
    accion = next(o.accion for o in p.app.pila[-1].opciones if o.texto.startswith("Comprar"))
    p.app.pila[:] = [p]
    assert p.sis.espiritu.desbloquear_1929() and p.sis.espiritu.entrar()
    antes = copy.deepcopy((p.j.dinero, p.j.comunidad.movilidad, p.j.comercio_local.datos))
    accion()
    assert not s.comprar(l, "baston")
    assert not p.sis.servicios_mayores.pedir_comida()
    assert not p.sis.servicios_mayores.viajar(p.lug("bar_puerto"))
    gimnasio = next(x for x in p.mundo.lugares.values() if x.tipo == "gimnasio")
    assert not p.sis.ocio_instalaciones.entrenar(gimnasio, "cinta")
    assert (p.j.dinero, p.j.comunidad.movilidad, p.j.comercio_local.datos) == antes
    assert s.factor() == 1


def test_cafeteria_usa_compra_nativa_y_no_reemplaza_locales_con_comida(robot):
    p, l = base(robot, edad=30)
    gimnasio = next(x for x in p.mundo.lugares.values() if x.tipo == "gimnasio")
    _sitio(p, gimnasio.id)
    assert cafeterias.plantilla(p, gimnasio)
    assert NI.edificio(p, gimnasio) is gimnasio
    c = p.sis.comercio_local
    sid = "cafeteria:" + gimnasio.id
    o = next(o for o in c.ofertas(gimnasio, sid, "llevar") if o["id"] == "batido_proteinas")
    solicitud = c.solicitud(gimnasio, sid, "llevar", lambda: p.app.pila[-1] is p)
    assert solicitud is not None
    antes = p.j.dinero
    compra = c.comprar(gimnasio, sid, o["id"], 1, modo="llevar", solicitud=solicitud)
    assert compra["ok"] and p.j.dinero == antes - o["precio"]
    assert any(lote["id"] == o["id"] for lote in p.j.encima)
    assert next(x for x in c.ofertas(gimnasio, sid, "llevar") if x["id"] == o["id"])["disponibles"] == o["disponibles"] - 1
    assert c.caja(gimnasio)["saldo"] == o["precio"]
    assert cafeterias.plantilla(p, next(x for x in p.mundo.lugares.values() if x.tipo == "bar")) is None
    assert cafeterias.plantilla(p, p.lug("pb_restaurante")) is None
    assert cafeterias.plantilla(p, next(x for x in p.mundo.lugares.values() if x.tipo == "ong")) is None


def test_equipos_independientes_consumen_tiempo_y_piscina_mejora_forma(robot):
    p, _ = base(robot, edad=30)
    l = next(x for x in p.mundo.lugares.values() if x.tipo == "gimnasio")
    _sitio(p, l.id)
    p.vp()["forma"] = 10
    s = p.sis.ocio_instalaciones
    reloj, dinero = p.reloj, p.j.dinero
    assert s.entrenar(l, "cinta")
    assert s.entrenar(l, "piscina")
    assert p.vp()["forma"] == 16
    assert p.j.dinero == dinero - 14 and p.reloj == pytest.approx(reloj + 60)
    assert not s.entrenar(l, "cinta")
    assert s.entrenar(l, "pesas")
    assert p.vp()["forma"] == 20
    l.d["sin_piscina"] = True
    assert not any(a["id"] == "piscina" for a in s.actividades(l))


def test_servicio_desactivado_y_edad_no_autorizan_gastos(robot):
    p, l = base(robot, edad=64)
    s = p.sis.servicios_mayores
    assert not s.pedir_comida() and not s.viajar(p.lug("bar_puerto"))
    C.cuerpo(p)["edad_dias"] = 70 * C.ANIO
    p.cfg["servicios_mayores"] = False
    assert not s.pedir_comida() and not s.viajar(p.lug("bar_puerto"))
    assert not s.pendientes


def test_comida_publica_descuenta_fondo_stock_y_se_entrega_una_sola_vez(robot):
    p, l = base(robot)
    s, c = p.sis.servicios_mayores, p.sis.comercio_local
    p.j.hambre = p.j.sed = 90
    fondos = p.sis.bienestar.estado()["saldo"]
    dinero = p.j.dinero
    assert s.pedir_comida()
    assert p.j.hambre == 90 and p.j.dinero == dinero
    assert len(s.pendientes) == 1
    t = copy.deepcopy(s.pendientes[0])
    assert p.sis.bienestar.estado()["saldo"] < fondos
    recibos = copy.deepcopy(c.datos["recibos"])
    assert len(recibos) == 1 and not s.pedir_comida()
    p = _recargar(robot, p)
    s = p.sis.servicios_mayores
    assert len(s.pendientes) == 1
    s.pasar(60)
    assert not s.pendientes and p.j.hambre == pytest.approx(90 - t["hambre"])
    assert p.j.comercio_local.datos["recibos"] == recibos
    antes = p.j.hambre
    s.pasar(60)
    assert p.j.hambre == antes and not s.pedir_comida()


def test_sin_fondos_no_salen_comida_ni_transporte(robot):
    p, l = base(robot)
    s = p.sis.servicios_mayores
    p.sis.bienestar.estado()["saldo"] = 0
    antes = copy.deepcopy((p.j.comercio_local.datos, p.pos(), p.j.dinero, p.dia, p.reloj))
    assert not s.pedir_comida()
    assert not s.viajar(p.lug("bar_puerto"))
    assert not s.pendientes
    assert (p.j.comercio_local.datos, p.pos(), p.j.dinero, p.dia, p.reloj) == antes


def test_transporte_con_ruta_real_tiene_ida_vuelta_y_cupo(robot):
    p, l = base(robot)
    s = p.sis.servicios_mayores
    destino = p.lug("bar_puerto")
    reloj, dinero = p.reloj, p.j.dinero
    fondos = p.sis.bienestar.estado()["saldo"]
    assert s.viajar(destino)
    assert p.pos() == (destino.x, destino.y) and p.reloj > reloj and p.j.dinero == dinero
    assert p.sis.bienestar.estado()["saldo"] < fondos
    assert s.viajar(l)
    assert not s.viajar(destino)
    assert C.cuerpo(p)["bienestar"]["servicios"]["transporte_mayor"]["n"] == 2


def test_ayuda_alivia_artritis_sin_aplicar_dos_veces_el_factor(robot):
    p, l = base(robot, realista=True)
    salud = p.sis.salud_social
    salud.estado()["afecciones"] = {"artritis": dict(dias=0, desde=p.dia, medicada=-1, severidad=30)}
    assert salud.movilidad() == pytest.approx(.6)
    s = p.sis.apoyos_movilidad
    assert s.factor() == pytest.approx(.6)
    assert s.comprar(l, "baston")
    assert s.factor() == pytest.approx(.74)
    p.cfg["ayudas_movilidad"] = False
    assert s.factor() == pytest.approx(.6)
    p.cfg["permitir_trucos"] = True
    _poner(p, "espiritu_poderes")
    assert p.sis.espiritu.desbloquear_1929() and p.sis.espiritu.entrar()
    assert s.factor() == 1


def test_npc_mayor_usa_ruta_nativa_con_plaza_publica_unica(robot):
    p, l = base(robot, realista=True)
    q = _persona(p, lugar=l, dinero=0)
    C.cuerpo(p, q)["edad_dias"] = 70 * C.ANIO
    destino = p.lug("bar_puerto")
    q.necesidades_npc = dict(fase="camino", mapa=p.mundo.id,
        ruta=p.mundo.ruta(q.x, q.y, destino.x, destino.y), espera=0)
    s = p.sis.servicios_mayores
    saldo = p.sis.bienestar.estado()["saldo"]
    velocidad = s.velocidad_npc(q)
    assert velocidad > q.vel and q.necesidades_npc["transporte_mayor"]["cuerpo"] == C.cuerpo(p, q)["id"]
    pagado = p.sis.bienestar.estado()["saldo"]
    assert pagado < saldo and q.dinero == 0
    assert s.velocidad_npc(q) == velocidad and p.sis.bienestar.estado()["saldo"] == pagado
    antes = q.x, q.y
    assert N.persona(p, q, .25)
    assert (q.x, q.y) != antes and p.sis.bienestar.estado()["saldo"] == pagado


@pytest.mark.parametrize("dinero,esperado,precio", [(400, "silla_manual", 350), (3000, "silla_motor", 2500)])
def test_npc_con_artritis_elige_silla_real_segun_su_dinero(robot, dinero, esperado, precio):
    p, l = base(robot, realista=True)
    q = _persona(p, lugar=l, dinero=dinero)
    C.cuerpo(p, q)["edad_dias"] = 70 * C.ANIO
    p.sis.salud_social.estado(q)["afecciones"] = {
        "artritis": dict(dias=0, desde=p.dia, medicada=-1, severidad=60)}
    s = p.sis.apoyos_movilidad
    assert s.factor(q) == pytest.approx(.6)
    s._npc(q)
    assert s.actual(q)[0]["id"] == esperado and q.dinero == dinero - precio
    assert s.factor(q) > .6


def test_trucos_conservan_reservas_y_limpieza_al_usar_equipo(robot):
    p, l = base(robot, edad=30)
    p.cfg["permitir_trucos"] = True
    _poner(p, "reservas_fisicas")
    _poner(p, "sin_suciedad")
    s = p.sis.apoyos_movilidad
    assert s.comprar(l, "silla_manual")
    p.aliento = 100
    s._gastar(p.j, .25)
    p.j.x += 1
    s._gastar(p.j, .25)
    assert p.aliento == 100
    gimnasio = next(x for x in p.mundo.lugares.values() if x.tipo == "gimnasio")
    _sitio(p, gimnasio.id)
    p.j.suciedad = 0
    assert p.sis.ocio_instalaciones.entrenar(gimnasio, "pesas")
    assert p.j.suciedad == 0


def test_cafeteria_anexa_no_crea_otra_compra_del_negocio(robot):
    p, _ = base(robot, edad=30)
    l = _sitio(p, "bar_puerto")
    assert l.tipo == "negocio" and l.get("precio") > 0
    c = p.sis.comercio_local
    assert c.servicios(l) and all(s.get("anexo") for s in c.servicios(l))
    assert p.ingreso_negocio(l) > 0
    assert not c.oferta_negocio(l)["disponible"]
    assert c.solicitud(l, "", "negocio", lambda: p.app.pila[-1] is p) is None
    p.sis.ocio_instalaciones.cafeteria(l)
    assert isinstance(p.app.pila[-1], Menu)
    assert not any(getattr(o, "comercio_negocio", False) for o in p.app.pila[-1].opciones)
