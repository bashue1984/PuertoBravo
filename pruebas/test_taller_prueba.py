"""Salir del taller no duplica el vehículo, la factura ni el salario."""
import pygame
import pytest

from juego import menus_taller as MT, talleres as T, realismo_vehiculos as RV
from juego.menus import Menu, Opcion
from juego.taller_prueba import salir_con_coche
from pruebas.test_181_talleres import _partida, _ir, _entrar, _elegir, _reparar_entero


def turno(robot, monkeypatch):
    p = _partida(robot, vida_realista=False)
    l = _ir(robot, p, "taller_chispas")
    monkeypatch.setattr(T, "CLIENTES", [next(c for c in T.CLIENTES if c["clase"] == "normal")])
    _entrar(robot, p, l)
    _elegir(robot, "Trabajar aquí de mecánico")
    pantalla = p.app.pila[-1]
    assert isinstance(pantalla, MT.PantallaTaller)
    t = pantalla.turno
    t.n = t.n_base = 2
    return p, pantalla, t


def subir(p, t):
    # El adaptador recibe el coche físico ya ocupado. No crea ni sustituye
    # vehículos en la salida, aunque el jugador ya tuviera otro en el mapa.
    c = t.coche
    v = c.get("vehiculo")
    if v is None:
        x, y, d = p.mundo.plaza_junto_a(t.l)
        v = c["vehiculo"] = p.crear_vehiculo("sedan", x, y, d, "aparcado", tag="taller_cliente")
    p.j.veh = v
    RV.al_subir(p, v)
    assert p.j.veh is v and v in p.vehiculos and v.tag == "taller_cliente"
    return v


def test_primera_factura_pendiente_no_da_sueldo_y_conserva_el_coche_anterior(robot, monkeypatch):
    p, pantalla, t = turno(robot, monkeypatch)
    anterior = p.crear_vehiculo("utilitario", t.l.x + 20, t.l.y, 0, "aparcado")
    anterior.propio = True
    v = subir(p, t)
    v._rv_propietario, v._rv_prestamo_ia, v._rv_prestamo_ocupado = False, "aparcado", False
    t.coche.update(precio=99999, fase="probar")
    t.gastar(10)
    t.usadas = 1
    j = p.j
    j.objetos["ganzua"] = 2
    antes = j.dinero, j.banco, j.stats.get("servicios", 0), j.stats.get("coches_reparados", 0)
    robados = j.stats["vehiculos_robados"]
    denuncias, entradas = [], []
    original, entrada = p.delito, p._subir

    def registrar_entrada(coche, robado, **kw):
        assert p.j.veh is None
        entradas.append(coche)
        return entrada(coche, robado, **kw)

    def apuntar(puntos, texto, **kw):
        denuncias.append((texto, kw.get("denuncia")))
        return original(puntos, texto, **kw)

    monkeypatch.setattr(p, "_subir", registrar_entrada)
    monkeypatch.setattr(p, "delito", apuntar)
    assert salir_con_coche(pantalla, v)
    assert not salir_con_coche(pantalla, v)
    assert p.app.pila[-1] is p and t.terminado and not pantalla.canales
    assert j.veh is v and v.tag is None and v.robado and v.propio and p.vehiculos.count(v) == 1
    assert not hasattr(v, "_rv_propietario") and not hasattr(v, "_rv_prestamo_ia")
    assert anterior in p.vehiculos and anterior.propio and j.objetos["ganzua"] == 2
    assert j.stats["vehiculos_robados"] == robados + 1
    assert entradas == [v] and denuncias == [("robo de vehículo", True)]
    assert antes == (j.dinero, j.banco, j.stats.get("servicios", 0), j.stats.get("coches_reparados", 0))


def test_entrega_anterior_se_liquida_una_vez_sin_pagar_la_actual(robot, monkeypatch):
    p, pantalla, t = turno(robot, monkeypatch)
    assert _reparar_entero(robot, t, pantalla)
    t.tarea = None
    robot.tecla(pygame.K_RETURN)
    assert t.entregados == 1 and t.coche
    v = subir(p, t)
    t.coche["precio"] = 50000
    dinero, facturado = p.j.dinero, t.facturado
    reparados = p.j.stats.get("coches_reparados", 0)
    assert salir_con_coche(pantalla, v)
    assert t.terminado and p.j.veh is v and p.app.pila[-1] is p
    assert t.atendidos == t.entregados == 1 and t.facturado == facturado
    assert 0 < p.j.dinero - dinero < 50000
    assert p.j.stats["coches_reparados"] == reparados + t.hechos
    assert p.j.stats["turnos_taller"] == 1
    cobrado = p.j.dinero
    assert not salir_con_coche(pantalla, v)
    assert p.j.dinero == cobrado and p.j.stats["turnos_taller"] == 1


@pytest.mark.parametrize("cambio", ["enlace", "servidor", "tapada", "otro", "cliente_red", "cerrada", "retirado", "denegado"])
def test_confirmacion_caducada_o_de_red_no_consume_el_coche(robot, monkeypatch, cambio):
    p, pantalla, t = turno(robot, monkeypatch)
    v = subir(p, t)
    if cambio == "enlace":
        monkeypatch.setattr(p.app, "enlace", object(), raising=False)
    elif cambio == "servidor":
        monkeypatch.setattr(p, "en_servidor", True)
    elif cambio == "tapada":
        p.app.abrir(Menu(p.app, "Otro menú", [Opcion("Volver")]))
    elif cambio == "otro":
        p.j.veh = p.crear_vehiculo("utilitario", v.x, v.y, 0, None)
    elif cambio == "cliente_red":
        t.coche["red"] = {"trabajo": 7}
    elif cambio == "cerrada":
        t.terminado = True
    elif cambio == "denegado":
        monkeypatch.setattr(p.sis.rutinas_vehiculos, "rechazar", lambda coche: True)
    else:
        p.vehiculos.remove(v)
    antes = (p.j.dinero, p.j.stats["vehiculos_robados"], p.j.veh, list(p.app.pila))
    assert not salir_con_coche(pantalla, v)
    assert antes == (p.j.dinero, p.j.stats["vehiculos_robados"], p.j.veh, p.app.pila)
    assert t.coche["vehiculo"] is v and v.tag == "taller_cliente"
