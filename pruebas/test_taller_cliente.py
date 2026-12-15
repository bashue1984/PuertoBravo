"""El préstamo F respeta el turno, el coche original, el pago y los permisos."""
import pygame
import pytest

from juego import mecanico_mas as MM, taller_cliente as TC, ajustes_vehiculo as AV
from pruebas.test_184_mecanico_mas import _partida, _ir
from pruebas.test_182_trucos import _poner


def _abrir(robot, permitir=True):
    p = _partida(robot, permitir_trucos=permitir)
    l = _ir(robot, p, "taller_chispas")
    pant = MM.turno(p, l, "medio")
    assert pant and pant.turno.coche
    return p, pant, pant.turno


def _elegir(app, indice):
    app.pila[-1].i = indice
    app.inyectar(pygame.K_RETURN)


@pytest.mark.parametrize("maximo", [False, True])
def test_f_m_repara_mejora_y_entrega_una_sola_vez(robot, maximo):
    p, pant, t = _abrir(robot)
    app = p.app
    reloj = p.dia, p.reloj
    base = t.precio_lista()
    dinero = p.j.dinero
    robados = p.j.stats["vehiculos_robados"]
    app.inyectar(pygame.K_f)
    asiento, v = app.pila[-1], p.j.veh
    assert isinstance(asiento, TC.CabinaCliente) and v in p.vehiculos and v.salud < v.salud_max
    assert v.modelo["id"] == t.coche["modelo_id"] and v is t.coche["vehiculo"]
    _elegir(app, 1)
    assert app.pila[-1] is asiento and t.entregados == 0
    app.inyectar(pygame.K_m)
    menu = app.pila[-1]
    accion = menu.opciones[0].accion
    _elegir(app, 0)
    assert v.salud == v.salud_max and p.trucos_marcada()
    if maximo:
        _elegir(app, 2)
        assert TC.completo(v) and TC.completo(v, p)
        assert not p.es_mio(v)
    app.inyectar(pygame.K_ESCAPE)
    _elegir(app, 1)
    assert app.pila[-1] is pant and p.j.veh is None and v not in p.vehiculos
    assert t.entregados == t.atendidos == t.hechos == 1 and t.coche is None
    assert t.propinas >= max(1, base // 2) + (base * 2 if maximo else 0)
    assert p.j.dinero == dinero and p.j.stats["vehiculos_robados"] == robados
    propina = t.propinas
    asiento.entregar()
    accion()
    assert t.entregados == 1 and t.propinas == propina
    pant.terminar()
    assert p.j.dinero >= dinero + propina
    assert (p.dia, p.reloj) == reloj and t.instantaneos == 1 and t.minutos == 0


def test_mismo_coche_ajustes_y_regreso_al_vehiculo_anterior(robot):
    p, pant, t = _abrir(robot)
    anterior = p.crear_vehiculo("utilitario", t.l.x, t.l.y, 0)
    p.j.veh = anterior
    _poner(p, "vehiculo_indestructible")
    p.app.inyectar(pygame.K_f)
    v = p.j.veh
    assert v is not anterior and v.salud == v.salud_max
    AV.poner(v, "acel", AV.valor(v, "acel") + .5)
    p.app.inyectar(pygame.K_f)
    assert p.j.veh is anterior and v not in p.vehiculos and not t.entregados
    p.app.inyectar(pygame.K_f)
    assert p.j.veh is v and p.vehiculos.count(v) == 1
    _elegir(p.app, 1)
    assert p.j.veh is anterior and t.entregados == 1 and t.propinas >= t.facturado


def test_sin_trucos_escapar_y_seguir_a_mano(robot):
    p, pant, t = _abrir(robot, False)
    pedido = t.coche
    p.app.inyectar(pygame.K_f)
    asiento = p.app.pila[-1]
    p.app.inyectar(pygame.K_m)
    assert p.app.pila[-1] is asiento and p.j.veh.salud < p.j.veh.salud_max
    _elegir(p.app, 2)
    _elegir(p.app, 0)
    assert p.app.pila[-1] is asiento and p.j.veh is pedido["vehiculo"]
    p.app.inyectar(pygame.K_ESCAPE)
    assert t.coche is pedido and not t.entregados and p.j.veh is None
    assert p.app.pila[-1] is pant and not t.propinas and not p.trucos_marcada()


def test_confirmar_que_te_lo_llevas_no_da_salario(robot):
    p, pant, t = _abrir(robot)
    dinero = p.j.dinero
    robados = p.j.stats["vehiculos_robados"]
    p.app.inyectar(pygame.K_f)
    v = p.j.veh
    _elegir(p.app, 2)
    _elegir(p.app, 1)
    assert p.app.pila[-1] is p and p.j.veh is v and v.robado and v in p.vehiculos
    assert p.j.stats["vehiculos_robados"] == robados + 1 and not t.entregados
    assert t.terminado and not t.propinas and p.j.dinero == dinero


@pytest.mark.parametrize("estado", ["red", "elevado", "sin_cliente", "terminado"])
def test_no_hay_prestamo_con_orden_invalida(robot, estado):
    p, pant, t = _abrir(robot)
    if estado == "red":
        t.coche["red"] = {"trabajo": 42}
    elif estado == "sin_cliente":
        t.coche["cliente"] = None
    else:
        setattr(t, estado, True)
    antes = list(p.vehiculos)
    p.app.inyectar(pygame.K_f)
    assert p.app.pila[-1] is pant and p.j.veh is None and list(p.vehiculos) == antes


def test_solo_adelanta_los_minutos_del_trabajo_manual(robot):
    p, pant, t = _abrir(robot)
    reloj = p.reloj
    t.gastar(17)
    _poner(p, "vehiculo_indestructible")
    p.app.inyectar(pygame.K_f)
    _elegir(p.app, 1)
    assert t.minutos == 17 and t.instantaneos == t.entregados == 1
    pant.terminar()
    assert p.reloj == pytest.approx(reloj + 17)


def test_encargo_suelto_rapido_tampoco_descuenta_un_cuarto_de_hora(robot):
    p = _partida(robot, permitir_trucos=True)
    l = _ir(robot, p, "taller_chispas")
    MM.sueltos_hoy(p)["hay"][l.id] = True
    pant = MM.suelto(p, l)
    _poner(p, "vehiculo_indestructible")
    dinero, dia, reloj = p.j.dinero, p.dia, p.reloj
    p.app.inyectar(pygame.K_f)
    _elegir(p.app, 1)
    assert pant.turno.terminado and pant.turno.entregados == 1
    assert p.j.dinero > dinero and (p.dia, p.reloj) == (dia, reloj)


def test_salida_rapida_desde_trucos_aparca_sin_entregar(robot):
    p, pant, t = _abrir(robot)
    p.app.inyectar(pygame.K_f)
    v = p.j.veh
    p.app.inyectar(pygame.K_m)
    p.app.inyectar(pygame.K_ESCAPE, pygame.KMOD_SHIFT)
    assert p.app.pila[-1] is pant and p.j.veh is None and v not in p.vehiculos
    assert not t.entregados and not t.terminado


@pytest.mark.parametrize("seguridad", [False, True])
def test_maximo_real_respeta_la_oferta_del_taller_y_el_claxon(robot, monkeypatch, seguridad):
    from juego import robo_vehiculos, sistemas, tuneo
    from juego.misiones_captura import prima

    p, pant, t = _abrir(robot)
    monkeypatch.setattr(robo_vehiculos, "activo", lambda partida: seguridad)
    v = p.crear_vehiculo("sedan", *p.pos(), 0)
    horn = tuneo.ident_efecto("claxon")
    for eleccion in ({}, {horn: 1}):
        mejoras = tuneo.al_maximo(p, v.modelo, eleccion)
        assert mejoras.get(horn) == eleccion.get(horn)
        sistemas.poner(v, mejoras)
        v.salud = v.salud_max
        assert TC.completo(v, p) and prima(v, 0, p) == 1.5
        ofrecidas = [k for k in tuneo.ofrecidas(p, v.modelo) if k != horn]
        assert ofrecidas
        for k in ofrecidas:
            sistemas.poner(v, {**mejoras, k: sistemas.niveles(k) - 1})
            assert not TC.completo(v, p)
