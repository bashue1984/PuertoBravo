"""Mandos nativos y compras reales del cuerpo, sin prestar la cuenta del espíritu."""
import pygame
import pytest

from juego import agua_actor, combustible, encuentros, menus_juego, movimiento_modos
from juego import vehiculo_actor, vehiculos_electricos
from pruebas.test_171_mando import Md
from pruebas.test_espiritu_acciones import preparar as espiritu
from pruebas.test_posesion_agua import _escena as barco
from pruebas.test_posesion_controles import _preparar, _recursos
from pruebas.test_posesion_nucleo import miembro
from pruebas.test_posesion_vehiculos import escenario
from pruebas.test_posesion_vuelo import preparar as aeronave


@pytest.mark.parametrize("tipo", ["xbox", "ps"])
def test_perfil_al_volante_acelera_gira_frena_y_sale_sin_mover_alma(robot, tipo):
    p, q, v = escenario(robot)
    p.cfg["movimiento_vehiculo"] = "giro"
    p.cfg["conduccion"] = "asistida"
    p.cfg["mando_textos"] = True
    p.cfg["mando_nombres"] = tipo
    md = Md(robot, tipo)
    inicio, recursos = (p.j.x, p.j.y, p.j.rumbo), _recursos(p)
    rumbo, litros = v.rumbo, v.litros
    assert md.md.contexto() == "coche" and p.j.veh is None
    md.combinar("start")
    assert "palanca izquierda" in robot.dicho()
    assert ("gatillo derecho" if tipo == "xbox" else "R2") in robot.dicho()
    md.md.eje("rt", 1.)
    md.md.eje("lx", .8)
    robot.frames(5, dt=.05)
    assert v.vel > 0 and v.rumbo != rumbo and v.litros < litros
    assert (q.x, q.y) == (v.x, v.y)
    md.md.eje("lx", 0.)
    md.md.eje("rt", 0.)
    md.md.boton("b", True)
    robot.frames(10, dt=.05)
    md.md.boton("b", False)
    assert v.vel == 0
    md.combinar("b")
    assert "kilómetros por hora" in robot.dicho()
    md.combinar("rb")
    assert "Vas hacia el" in robot.dicho()
    md.pulsar("arriba")
    assert p.mundo.describir(v.x, v.y) in robot.dicho()
    md.pulsar("y")
    assert md.md.contexto() == "pie" and p.sis.posesion.actor() is q
    assert v.conductor is None and q in p.personas
    assert _recursos(p) == recursos and (p.j.x, p.j.y, p.j.rumbo) == inicio


def test_brujula_mando_reasignado_menu_del_cuerpo_y_sin_acciones_del_jugador(robot, monkeypatch):
    p, q, v = escenario(robot)
    md = Md(robot)
    p.cfg["mando_textos"] = True
    md.md.mapa["coche"].update(x="reir", l3="vehiculo", y="nada")
    llamadas = []
    monkeypatch.setattr("juego.mando.risa_personaje.accion", lambda *args: llamadas.append(args))
    md.pulsar("x")
    assert llamadas == []
    md.combinar("start")
    assert "palanca izquierda pulsada" in robot.dicho()
    md.md.eje("ly", -.8)
    md.md.eje("lx", .8)
    robot.frames(2, dt=.05)
    assert v.vel > 0 and v.rumbo == 0.
    md.md.eje("lx", 1.)
    robot.frames(1, dt=.05)
    assert v.rumbo == 90.
    md.md.eje("lx", 0.)
    md.md.eje("ly", 0.)
    md.combinar("rt")
    assert p.app.pila[-1].titulo == "Cuerpo poseído"
    md.elegir("Estado del vehículo del cuerpo")
    assert "kilómetros por hora" in robot.dicho()
    md.pulsar("b")
    assert md.md.contexto() == "coche"
    v.vel = 0.
    md.pulsar("l3")
    assert q in p.personas and p.j.veh is None


@pytest.mark.parametrize("tipo", ["xbox", "ps"])
def test_sin_despegue_heredado_ni_combinacion_pendiente_al_cambiar_asiento(robot, tipo):
    p, q, v, _ = aeronave(robot)
    md = Md(robot, tipo)
    md.pulsar("y")
    assert md.md.contexto() == "pie"
    q.x, q.y = v.x, v.y
    md.md.eje("rx", 1.)
    md.md.boton("back", True)
    assert vehiculo_actor.entrar(p, q, v)
    md.md.boton("back", False)
    assert md.md.contexto() == "coche" and p.app.pila[-1] is p
    assert v.motor_apagado
    v.puente = False  # aquí se prueba el cambio de perfil, con llave
    md.pulsar("back")
    md.elegir("Alternar motor del vehículo del cuerpo")
    md.pulsar("b")
    assert not v.motor_apagado
    robot.frames(3, dt=.05)
    assert v.fase == "tierra" and v.alt == 0.
    md.md.eje("rx", 0.)
    md.md.eje("rx", 1.)
    robot.frames(3, dt=.05)
    assert v.fase == "despegue" and v.alt > 0
    assert movimiento_modos.dueno(p)[:2] == (q, v) and p.j.veh is None


def test_barco_y_nado_cambian_de_perfil_y_usan_agua_del_cuerpo(robot):
    p, q, v, _, _ = barco(robot)
    md = Md(robot)
    p.cfg["movimiento"] = "giro"
    assert md.md.contexto() == "coche"
    md.pulsar("a")
    assert p.mundo.tipo == "mar" and vehiculo_actor.vehiculo(p, q) is v
    md.pulsar("y")
    assert agua_actor.en_agua(p, q) and md.md.contexto() == "pie"
    assert movimiento_modos.modo(p) == "agua" and movimiento_modos.cardinal(p)
    md.pulsar("b")
    assert agua_actor.estado(q)["buceando"]
    md.md.eje("lx", .8)
    md.md.eje("ly", -.8)
    md.md.actualizar(.05)
    assert p.app.teclas & movimiento_modos.FLECHAS == {pygame.K_UP}


def test_visita_del_nucleo_solo_permite_observar_y_retirarse(robot):
    p = espiritu(robot, True)
    q = miembro(p)
    assert p.sis.posesion.entrar(q)
    md = Md(robot)
    md.combinar("rt")
    assert md.md.contexto() == "menu"
    opciones = [o.texto for o in p.app.pila[-1].opciones]
    assert "Retirarse del miembro del núcleo" in opciones
    assert "Estado del vehículo del cuerpo" not in opciones
    assert not any("gasolinera" in t for t in opciones)
    md.elegir("Retirarse del miembro del núcleo")
    assert not p.sis.posesion.activa() and md.md.contexto() == "pie"


def _estacion(robot, modelo="sedan"):
    p, q = _preparar(robot)
    p.cfg["combustible"] = True
    p.cfg["horarios"] = "apagado"
    p.reloj = 12 * 60
    l = p.lugares["gasolinera"]
    assert l.mapa == p.mundo.id and combustible.tiene_surtidor(l)
    q.x, q.y = l.x, l.y
    v = p.crear_vehiculo(modelo, l.x, l.y, 0, "aparcado")
    p.vehiculos[:] = [v]
    v.cerrado, v.ocupado, v.motor_apagado, v.en_marcha = False, False, True, False
    v.litros = 3.
    assert p.sis.posesion.entrar(q)
    q.tr_bolsillo["dinero"] = q.dinero = 400
    md = Md(robot)
    md.pulsar("y")
    assert p.sis.posesion.vehiculo_dirigido() is v
    md.pulsar("back")
    return p, q, v, md, l


@pytest.mark.parametrize("modelo", ["sedan", "moto", "coche_electrico", "moto_electrica"])
def test_surtidor_diez_y_lleno_cobran_una_vez_al_conductor_real(robot, modelo):
    p, q, v, md, l = _estacion(robot, modelo)
    fuente = _recursos(p)
    electrico = vehiculos_electricos.electrico(v.modelo)
    coste = vehiculos_electricos.precio_kwh(l) if electrico else combustible.precio_litro(l)
    cap = combustible.capacidad(v)
    nombre = "Cargar " if electrico else "Repostar "
    cantidad = min(10., cap - 3.)
    m = md.hasta(nombre + str(round(cantidad, 2)), empieza=True)
    anterior = m.opciones[m.i].accion
    md.pulsar("a")
    saldo = 400 - max(1, round(cantidad * coste))
    assert q.dinero == q.tr_bolsillo["dinero"] == saldo
    assert p.app.pila[-1] is p and v.litros == 3. + cantidad
    anterior()
    assert q.dinero == saldo and v.litros == 3. + cantidad
    if cap - v.litros >= .5:
        md.pulsar("back")
        md.elegir(nombre, empieza=True)
        saldo -= max(1, round((cap - 3. - cantidad) * coste))
    assert v.litros == cap and q.dinero == saldo and _recursos(p) == fuente
    md.pulsar("back")
    assert not any(o.texto.startswith(nombre) for o in p.app.pila[-1].opciones)
    md.elegir("Liberar el cuerpo")
    assert p.j.dinero == fuente[3] + saldo and not q.dinero
    anterior()
    assert p.j.dinero == fuente[3] + saldo and v.litros == cap


@pytest.mark.parametrize("caso", ["dinero", "precio", "distancia", "cerrado", "marcha", "vehiculo",
                                  "permiso", "reloj", "recibo", "cuerpo", "error", "mapa", "otro", "muerto"])
def test_pedido_caducado_o_rechazado_no_cobra_ni_cambia_reservas(robot, monkeypatch, caso):
    p, q, v, md, l = _estacion(robot)
    m = md.hasta("Repostar ", empieza=True)
    accion = m.opciones[m.i].accion
    if caso == "dinero":
        q.dinero = q.tr_bolsillo["dinero"] = 0
    elif caso == "precio":
        monkeypatch.setattr(combustible, "precio_litro", lambda lugar: 99.)
    elif caso == "distancia":
        v.x = q.x = l.x + 40.
    elif caso == "cerrado":
        monkeypatch.setattr(encuentros, "local_abierto", lambda *a, **k: (False, ""))
    elif caso == "marcha":
        v.vel = 4.
    elif caso == "vehiculo":
        p.vehiculos.remove(v)
    elif caso == "otro":
        q.po_id = "otro"
    elif caso == "mapa":
        q.mapa = "otra_localidad"
    elif caso == "muerto":
        q.salud = 0.
    elif caso == "permiso":
        p.cfg["permitir_trucos"] = False
    elif caso == "reloj":
        monkeypatch.setattr(p, "truco_tiempo", lambda dt: 0.)
    elif caso == "recibo":
        v.conductor_npc["recibo"] = "f" * 32
    elif caso == "cuerpo":
        assert p.sis.posesion.liberar()
    else:
        monkeypatch.setattr(p, "repostar", lambda *a, **k: 0)
    antes = q.dinero, q.tr_bolsillo["dinero"], v.litros, _recursos(p)
    accion()
    assert (q.dinero, q.tr_bolsillo["dinero"], v.litros, _recursos(p)) == antes


def test_restaurar_el_vehiculo_no_hereda_palanca_y_recupera_su_perfil(robot):
    p, q, v = escenario(robot)
    md = Md(robot)
    md.md.eje("ly", -.9)
    md.md.actualizar(.05)
    v.litros = 5.
    assert menus_juego.escribir_ranura(p, "1") and menus_juego.cargar(robot.app, "1")
    robot.frames(2, dt=.05)
    nuevo = robot.app.partida
    conductor = nuevo.sis.posesion.actor()
    coche = nuevo.sis.posesion.vehiculo_dirigido()
    assert coche is not None and coche is not v and coche._rv_id == v._rv_id
    assert md.md.contexto() == "coche" and coche.pasajeros == [conductor]
    assert coche.vel == 0. and nuevo.j.veh is None
    md.md.eje("ly", 0.)
    md.md.eje("ly", -.9)
    robot.frames(2, dt=.05)
    assert coche.vel > 0 and coche.litros < 5.
