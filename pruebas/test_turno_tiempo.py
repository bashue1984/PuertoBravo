"""La jornada manual usa reloj de mundo y conserva un único pedido y cobro."""
from copy import deepcopy

import pygame
import pytest

from juego import dependiente as D, locales as L, mundo as M, turno_tiempo as TT, trucos_tiempo
from juego.menus import Menu, Opcion
from pruebas.test_180_locales import _atender_bien, _elegir
from pruebas.test_trucos_tiempo import iniciar


@pytest.fixture(autouse=True)
def restaurar_datos():
    yield
    M.cargar_datos()


def _turno(robot, velocidad=100):
    p = iniciar(robot)
    p.tru()["velocidad"] = velocidad
    p.reloj = 600
    l = p.lug("tienda_centro")
    p.j.x, p.j.y = l.x, l.y
    p.datos["clientes_tienda"] = [dict(c, paciencia=8) for c in p.datos["clientes_tienda"] if c["clase"] == "normal"]
    D.AJ.configurar({"dependiente": [{"id": "general", "clientes_min": 2, "clientes_max": 2, "prob_tarea": 0}]})
    pantalla = D.jornada_jugada(p, l)
    assert isinstance(pantalla, D.PantallaTurno)
    return p, pantalla, pantalla.turno


@pytest.mark.parametrize("velocidad", [0, 5, 25, 100])
def test_reloj_y_paciencia_siguen_el_mismo_tiempo_de_mundo(robot, velocidad):
    p, pantalla, t = _turno(robot, velocidad)
    cliente, reloj, pose = t.cliente, p.reloj, p.pos()
    robot.frames(30, dt=1, mantener=(pygame.K_UP, pygame.K_SPACE))
    assert t.cliente is cliente
    assert cliente["pasos"] == pytest.approx(velocidad / 100)
    assert p.reloj - reloj == pytest.approx(30 * p.ritmo_reloj() * velocidad / 100)
    assert t.minutos_servidos == pytest.approx(p.reloj - reloj)
    assert p.pos() == pose


@pytest.mark.parametrize("lugar", ["seccion", "mostrador", "almacen", "fechas"])
def test_retroceso_desde_submenus_vuelve_al_mismo_pedido_y_permite_coger(robot, lugar):
    p, pantalla, t = _turno(robot)
    cliente, pedido = t.cliente, dict(t.cliente["pide"])
    if lugar == "seccion":
        pantalla._seccion(t.arts[next(iter(pedido))][0]["id"])
    elif lugar == "mostrador":
        pantalla._mostrador()
    else:
        t._nueva_tarea()
        if lugar == "almacen":
            t.tareas = [{"tipo": "pedido", "cajas": [next(iter(t.arts))]}]
            pantalla._almacen()
            robot.tecla(pygame.K_RETURN)
        else:
            sec = t.secciones[0][0]["id"]
            t.tareas = [{"tipo": "caduca", "seccion": sec, "lotes": [{"id": t.secciones[0][1][0]["id"], "dias": -1}]}]
            pantalla._caduca(sec)
    menu = robot.app.pila[-1]
    assert isinstance(menu, TT.MenuTrabajo)
    robot.tecla(pygame.K_BACKSPACE)
    assert isinstance(robot.app.pila[-1], trucos_tiempo.VelocidadMundo)
    robot.tecla(pygame.K_HOME)
    reloj, espera = p.reloj, cliente["pasos"]
    robot.frames(20, dt=1)
    assert p.reloj == reloj and cliente["pasos"] == espera
    robot.tecla(pygame.K_ESCAPE)
    assert robot.app.pila[-1] is menu and t.cliente is cliente and cliente["pide"] == pedido
    if lugar == "seccion":
        aid = next(iter(pedido))
        menu.i = next(i for i, op in enumerate(menu.opciones) if op.texto.startswith(t.arts[aid][1]["nombre"]))
        robot.tecla(pygame.K_RIGHT)
        robot.tecla(pygame.K_RIGHT)
        assert t.llevas[aid] == 2
        robot.tecla(pygame.K_LEFT)
        assert t.llevas[aid] == 1
        assert p.reloj == reloj and cliente["pasos"] == espera


def test_pulsar_flechas_no_consume_paciencia_con_mundo_detenido(robot):
    p, pantalla, t = _turno(robot, 0)
    cliente = t.cliente
    for _ in range(20):
        robot.tecla(pygame.K_RIGHT)
        robot.tecla(pygame.K_LEFT)
    assert t.cliente is cliente and cliente["pasos"] == 0
    _atender_bien(t)
    assert t.servidos == 1 and t.contentos == 1


def test_retroceso_respeta_permisos_y_pausa_ajena_no_acumula_atrasos(robot):
    p, pantalla, t = _turno(robot)
    pantalla._mostrador()
    menu = robot.app.pila[-1]
    p.cfg["permitir_trucos"] = False
    robot.tecla(pygame.K_BACKSPACE)
    assert robot.app.pila[-1] is menu
    ajena = Menu(robot.app, "Pausa de prueba", [Opcion("Volver", lambda: robot.app.cerrar())])
    robot.app.abrir(ajena)
    reloj, espera = p.reloj, t.cliente["pasos"]
    robot.frames(20, dt=1)
    assert p.reloj == reloj and t.cliente["pasos"] == espera
    robot.app.cerrar(ajena)
    robot.frames(1, dt=1)
    assert p.reloj - reloj == pytest.approx(p.ritmo_reloj())
    assert t.cliente["pasos"] - espera == pytest.approx(1 / 30)


def test_paciencia_caduca_en_menu_y_callback_del_pedido_anterior_no_actua(robot):
    p, pantalla, t = _turno(robot)
    pantalla._mostrador()
    menu = robot.app.pila[-1]
    anterior = t.cliente
    accion = next(op.accion for op in menu.opciones if op.texto.startswith("Decirle que no os queda"))
    robot.frames(241, dt=1)
    assert t.cliente is None and t.enfadados == 1 and t.atendidos == 1
    pantalla._siguiente()
    siguiente = t.cliente
    errores = t.errores
    accion()
    assert t.cliente is siguiente and siguiente is not anterior and t.errores == errores
    assert p.reloj > 600


@pytest.mark.parametrize("cambio", ["cuerpo", "jugador", "partida", "mapa", "controlador", "cerrado"])
def test_callbacks_y_reloj_caducan_con_su_sesion(robot, monkeypatch, cambio):
    p, pantalla, t = _turno(robot)
    pantalla._seccion(t.secciones[0][0]["id"])
    menu = robot.app.pila[-1]
    accion = next(op.accion for op in menu.opciones if op.ajuste)
    antes = dict(t.llevas), p.reloj, p.j.dinero, t.minutos_servidos
    if cambio == "cuerpo":
        p.j.ciclo_vida.setdefault("jugador", {})["id"] = "otro-cuerpo"
    elif cambio == "jugador":
        monkeypatch.setattr(p, "j", deepcopy(p.j))
    elif cambio == "partida":
        monkeypatch.setattr(robot.app, "partida", None)
    elif cambio == "mapa":
        monkeypatch.setattr(p, "mundo", next(m for m in p.mapas.values() if m is not p.mundo))
    elif cambio == "controlador":
        monkeypatch.setattr(TT.posesion_estado, "firma", lambda partida: "otro-controlador")
    else:
        robot.app.cerrar(pantalla)
    accion()
    TT.actualizar_turno(robot.app, 30)
    pantalla._terminar()
    assert (dict(t.llevas), p.reloj, t.contexto.j.dinero, t.minutos_servidos) == antes


def test_cerrar_jornada_descuenta_tiempo_servido_y_no_paga_dos_veces(robot):
    p, pantalla, t = _turno(robot)
    inicio = p.dia * 1440 + p.reloj
    robot.frames(60, dt=1)
    _atender_bien(t)
    esperado = D.AJ("horas") * (0.5 + 0.5 * t.atendidos / t.n) * 60
    pantalla._terminar()
    assert p.dia * 1440 + p.reloj - inicio == pytest.approx(esperado)
    dinero, jornadas, reloj = p.j.dinero, p.j.stats["jornadas_jugadas"], (p.dia, p.reloj)
    D.terminar(p, t)
    pantalla._terminar()
    assert (p.j.dinero, p.j.stats["jornadas_jugadas"], (p.dia, p.reloj)) == (dinero, jornadas, reloj)


@pytest.mark.parametrize("clase", ["mayor", "charlatan", "ladron"])
def test_minutos_elegidos_se_cuentan_una_vez_en_jornada(robot, clase):
    p, pantalla, t = _turno(robot, 0)
    p.datos["clientes_tienda"] = [c for c in M.cargar_datos()["clientes_tienda"] if c["clase"] == clase]
    t.cliente = None
    t.nuevo_cliente()
    comienzo = p.dia * 1440 + p.reloj
    if clase == "mayor":
        t.ayudar_mayor()
    elif clase == "charlatan":
        t.charla("escuchar")
    else:
        t.cliente["sospecha"] = True
        t.ladron("policia")
    minutos = p.dia * 1440 + p.reloj - comienzo
    assert minutos == pytest.approx(30 if clase == "ladron" else 20)
    assert t.minutos_servidos == pytest.approx(minutos)
    pantalla._terminar()
    esperado = D.AJ("horas") * (0.5 + 0.5 * t.atendidos / t.n) * 60
    assert p.dia * 1440 + p.reloj - comienzo == pytest.approx(esperado)


def test_datos_calibran_la_paciencia_sin_contar_pulsaciones(robot):
    p, pantalla, t = _turno(robot)
    D.AJ.configurar({"dependiente": [{"id": "general", "paciencia_segundos": 60}]})
    robot.frames(30, dt=1)
    assert t.cliente["pasos"] == pytest.approx(0.5)


def test_fin_interrumpido_por_cambio_de_cuerpo_no_paga_al_nuevo(robot, monkeypatch):
    p, pantalla, t = _turno(robot)
    _atender_bien(t)
    dinero, jornadas = p.j.dinero, p.j.stats.get("jornadas_jugadas", 0)
    original = p.pasar_horas
    def cambiar(horas):
        original(horas)
        p.j.ciclo_vida.setdefault("jugador", {})["id"] = "cuerpo-siguiente"
    monkeypatch.setattr(p, "pasar_horas", cambiar)
    pantalla._terminar()
    D.terminar(p, t)
    assert p.j.dinero == dinero and p.j.stats.get("jornadas_jugadas", 0) == jornadas


def test_servidor_no_adelanta_su_reloj_desde_el_mostrador(robot, monkeypatch):
    p, pantalla, t = _turno(robot)
    p.en_servidor = True
    reloj, minutos = p.reloj, t.minutos_servidos
    def reloj_ajeno(dt):
        pytest.fail("El turno no debe adelantar el reloj del servidor")
    monkeypatch.setattr(p, "_tiempo", reloj_ajeno)
    TT.actualizar_turno(robot.app, 30)
    assert p.reloj == reloj and t.minutos_servidos == minutos
    assert t.cliente["pasos"] == pytest.approx(1)


def test_venta_y_stock_propios_no_se_duplican_con_clientela_o_callback_repetido(robot, monkeypatch):
    p = iniciar(robot)
    p.tru()["velocidad"] = 0
    l = p.lug("bar_puerto")
    p.j.x, p.j.y = l.x, l.y
    p.j.propiedades.append(l.id)
    p.hon_emp(l)
    p.datos["clientes_tienda"] = [c for c in p.datos["clientes_tienda"] if c["clase"] == "normal"]
    pantalla = L.en_persona(p, l)
    t = pantalla.turno
    estado = L.estado(p, l)
    stock = dict(estado["genero"])
    p._local = None
    p.sis.clientela._hora(12)
    assert estado["genero"] == stock
    pedido = dict(t.cliente["pide"])
    for aid, cantidad in pedido.items():
        for _ in range(cantidad):
            t.coger(aid)
    t.servir()
    t.decir_precio(t.total())
    correcto = t.cliente["billete"] - t.cliente["cobras"]
    pantalla._mostrador()
    menu = robot.app.pila[-1]
    accion = next(op.accion for op in menu.opciones if op.texto == "Devolverle " + D._euros(correcto))
    accion()
    ventas, atendidos, despues = t.ventas, t.atendidos, dict(estado["genero"])
    assert atendidos == 1 and sum(despues.values()) == sum(stock.values()) - sum(pedido.values())
    accion()
    assert (t.ventas, t.atendidos, estado["genero"]) == (ventas, atendidos, despues)
    original = p.pasar_horas
    def liquidar(horas):
        p.sis.clientela._hora(12)
        original(horas)
    monkeypatch.setattr(p, "pasar_horas", liquidar)
    pantalla._terminar()
    assert estado["genero"] == despues


def test_contexto_inicializa_cuerpo_antes_del_primer_reloj_sin_recrear_un_cuerpo_caducado(robot):
    p = iniciar(robot)
    p.tru()["velocidad"] = 100
    p.j.ciclo_vida = {}
    pantalla = D.jornada_jugada(p, p.lug("tienda_centro"))
    contexto = pantalla.turno.contexto
    assert contexto.cuerpo and contexto.cuerpo == TT.cuerpo(p) and contexto.vigente()
    TT.actualizar_turno(robot.app, 1)
    assert contexto.vigente() and pantalla.turno.minutos_servidos == pytest.approx(p.ritmo_reloj())
    p.j.ciclo_vida = {}
    assert not contexto.vigente()
    assert p.j.ciclo_vida == {}  # comprobar un callback viejo no crea otra identidad
