"""Uso real por teclado, energía de la herramienta y depósito del vehículo."""
import copy

import pygame
import pytest

from ayudas.menus import elegir
from juego import catalogo_sonidos, flota_local, maquinas_limpieza as ML, menus_juego, menus_lugares
from juego import i18n, menus_trucos, productos_limpieza, redes_urbanas, saneamiento, trucos_armas
from pruebas.test_182_trucos import _cerrar, _enemigo, _partida, _poner
from pruebas.test_implementos_montados import _subir


def _abrir(p):
    ML.opcion(p).accion()


def _fijar(robot, p, metros=1):
    x, y = p.pos()
    q = _enemigo(p, x + metros, y, salud=1000.)
    robot.tecla(pygame.K_q)
    assert p.objetivo is q
    p.j.t_ataque = 0.
    return q


def test_catalogo_precios_y_cargas(robot, monkeypatch):
    p = _partida(robot)
    p.j.dinero = 15000
    herramientas = ML.portatiles(p)
    assert len(herramientas) == 20
    assert {a["tarea"] for a in herramientas} == set(ML.TAREAS)
    assert all(a["sonido"] in catalogo_sonidos.FICHAS for a in herramientas)
    assert not ML.disponibles(p)
    _abrir(p)
    for a in herramientas:
        antes = p.j.dinero
        elegir(robot, "Comprar " + a["nombre"], tecla=pygame.K_F1)
        assert "Espacio" in robot.dicho() and "Q" in robot.dicho()
        fila = elegir(robot, "Comprar " + a["nombre"])
        fila.accion()
        assert p.j.arma == a["id"] and p.j.dinero == antes - a["precio"]
    _cerrar(robot)
    assert ML.disponibles(p) == herramientas
    for ident, prefijo in (("urb_segar_bateria", "Recargar "), ("urb_soplador_gasolina", "Repostar ")):
        a = p.armas_d[ident]
        assert ML.consumir(p, ident)
        assert p.j.armas[ident]["cargador"] == a["cargador"] - 1
        p.j.armas[ident]["cargador"] = 0
        assert not ML.consumir(p, ident)
        _abrir(p)
        antes = p.j.dinero
        if a["energia"] == "bateria":
            with monkeypatch.context() as m:
                m.setattr(redes_urbanas, "suministro", lambda *args: False)
                elegir(robot, prefijo + a["nombre"])
                assert p.j.dinero == antes and not p.j.armas[ident]["cargador"]
        elegir(robot, prefijo + a["nombre"]).accion()
        assert p.j.dinero == antes - a["recarga"] and p.j.armas[ident]["cargador"] == a["cargador"]
        _cerrar(robot)


def test_manual_requiere_dos_movimientos_y_aliento(robot):
    p = _partida(robot, aguante_correr="normal")
    for ident in ("urb_fuelle", "urb_segar_manual", "urb_barredora_manual"):
        p.dar_arma(ident)
        antes = p.al_valor()
        assert not ML.consumir(p, ident) and p.al_valor() == antes
        assert "Repite" in robot.dicho()
        assert ML.consumir(p, ident) and 0 < p.al_valor() < antes
    p.aliento = 0.
    assert not ML.consumir(p, ident) and "aliento" in robot.dicho()
    p.cfg["aguante_correr"] = "sin"
    assert not ML.consumir(p, ident) and ML.consumir(p, ident)


def test_inventario_guardado_y_trucos(robot):
    p = _partida(robot)
    p.truco_hacer("todas_las_armas")
    assert len(ML.disponibles(p)) == 20
    a, b = "urb_aspirador_tubo", "urb_segar_gasolina"
    p.j.armas[a]["cargador"] = 1
    p.j.armas[b]["cargador"] = 0
    _poner(p, "baterias_infinitas")
    assert ML.consumir(p, a) and not ML.consumir(p, b)
    _poner(p, "combustible_infinito")
    assert ML.consumir(p, b)
    p.elegir_arma(a)
    robot.app.empezar_partida(p.a_dict())
    p = robot.app.partida
    ML.registrar(p)
    assert p.j.arma == a and p.orden_armas.count(a) == 1 and p.j.armas[a]["cargador"] == 1
    p.cfg["servicios_urbanos"] = False
    assert not ML.disponibles(p) and not ML.consumir(p, a)
    p.cfg["servicios_urbanos"] = True
    assert ML.consumir(p, a)
    p.en_servidor = True
    try:
        assert not ML.disponibles(p) and not ML.consumir(p, a)
    finally:
        p.en_servidor = False


@pytest.mark.parametrize("ident,movimiento", [
    ("urb_soplador_gasolina", 1), ("urb_aspirador_tubo", -1), ("urb_segar_gasolina", 0), ("urb_pulidora_doble", 0)])
def test_espacio_solo_ataca_con_q(robot, ident, movimiento, monkeypatch):
    p = _partida(robot)
    menus_trucos._dar_arma(p, {})
    elegir(robot, p.armas_d[ident]["nombre"])
    _cerrar(robot)
    elegidos = []
    monkeypatch.setattr(saneamiento, "usar", lambda p, i: elegidos.append(i) or True)
    q = _fijar(robot, p, 2.)
    antes = q.x
    cargas = p.j.armas[ident]["cargador"]
    robot.tecla(pygame.K_SPACE)
    assert q.salud < 1000 and not elegidos
    assert p.j.armas[ident]["cargador"] == cargas - 1
    assert (q.x > antes) - (q.x < antes) == movimiento
    p.j.t_ataque = 0
    p.objetivo = None
    robot.tecla(pygame.K_SPACE)
    assert elegidos == [ident] and p.j.armas[ident]["cargador"] == cargas - 1


def test_pacifismo_y_blanco_fuera_de_alcance(robot):
    p = _partida(robot)
    ident = "urb_fuelle"
    p.dar_arma(ident)
    q = _fijar(robot, p, 25.)
    otro = _enemigo(p, *p.pos())
    robot.tecla(pygame.K_SPACE)
    assert q.salud == 1000 and otro.salud == 60 and p.al_valor() == 100
    _poner(p, "alcance_mapa")
    robot.tecla(pygame.K_SPACE)
    assert "Repite" in robot.dicho() and q.salud == 1000
    robot.tecla(pygame.K_SPACE)
    assert q.salud < 1000 and otro.salud == 60
    p.cfg["pacifismo"] = True
    p.j.t_ataque = 0.
    salud = q.salud
    robot.tecla(pygame.K_SPACE)
    robot.tecla(pygame.K_SPACE)
    assert q.salud == salud and otro.salud == 60


def test_aspirador_de_exterior_hojas_y_recuperacion_del_arma(robot):
    p = _partida(robot)
    ident = "urb_aspirador_exterior"
    p.dar_arma(ident)
    robot.tecla(pygame.K_SPACE)
    assert p.trabajo["tarea"] == "soplar"
    p.terminar_trabajo(None)
    _poner(p, "armas_arrojadizas")
    p.j.armas[ident]["cargador"] = 2
    q = _fijar(robot, p, 2)
    robot.tecla(pygame.K_SPACE)
    assert ident not in p.j.armas and trucos_armas.pendiente(p, ident)
    p.truco_hacer("todas_las_armas")
    assert ident not in p.j.armas
    trucos_armas.paso(p, 2)
    objeto = next(o for o in p.objetos if getattr(o, "_tr_arrojada", None))
    assert q.salud < 1000 and trucos_armas.recoger(p, objeto)
    assert p.j.armas[ident]["cargador"] == 2 and not trucos_armas.pendiente(p, ident)


def test_compra_y_giro_sin_desplazamiento(robot):
    p = _partida(robot, combustible=True)
    p.j.dinero = 500000
    a = p.modelos["fl_giro_cero"]
    _abrir(p)
    elegir(robot, "Concesionario, " + a["nombre"], tecla=pygame.K_F1)
    assert "GPS" in robot.dicho() and "Control" in robot.dicho()
    elegir(robot, "Concesionario, " + a["nombre"])
    assert p.gps["dest"] in [(l.x, l.y) for l in p.mundo.lugares.values() if l.tipo == "concesionario"]
    _cerrar(robot)
    l = p.lug("concesionario")
    p.teletransportar(l.x, l.y)
    menus_lugares.concesionario(p, l)
    elegir(robot, "Flota local de carretera")
    elegir(robot, a["nombre"], tecla=pygame.K_F1)
    assert "Control" in robot.dicho()
    elegir(robot, a["nombre"])
    v, = [v for v in p.mis_vivos() if v.modelo is a]
    assert v.propio and p.j.dinero == 500000 - a["precio"]
    p._subir(v, False)
    antes = v.rumbo
    lugar = p.pos()
    p._conducir_libre(v, .5, {pygame.K_RIGHT})
    assert v.rumbo != antes and p.pos() == lugar


def test_vehiculo_y_equipo_inician_turnos_por_teclado(robot):
    p = _partida(robot, pacifismo=True)
    p.dar_arma("urb_segar_manual")
    robot.tecla(pygame.K_SPACE)
    assert p.trabajo["tarea"] == "segar"
    p.teletransportar(*p.gps["dest"])
    for esperado in (0, 1):
        p.j.t_ataque = 0
        robot.tecla(pygame.K_SPACE)
        assert p.trabajo["hecho"] == esperado
    p.terminar_trabajo(None)
    p.elegir_arma("punos")
    v = _subir(p, "fl_cisterna")
    p.j.t_ataque = 0
    robot.tecla(pygame.K_RCTRL)
    assert p.trabajo["tarea"] == "cisterna" and p.trabajo["veh"] is v


def test_etiquetas_y_ayuda_en_ingles(monkeypatch):
    idioma = i18n.actual()
    try:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
        assert i18n.cargar() == "en"
        d = {"vehiculos": []}
        flota_local.instalar(d)
        i18n.traducir_datos(d)
        todos = [m for m in d["vehiculos"] if m.get("equipo_limpieza")]
        assert len(todos) == 12 and any("zero-turn" in m["nombre"] for m in todos)
        assert "start your shift" in ML.mandos()
        assert i18n.tr("Equipo de limpieza y jardinería") == "Cleaning and gardening equipment"
    finally:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", idioma)
        i18n.cargar()


def test_producto_un_solo_inventario_hasta_el_ultimo_uso(robot):
    p = _partida(robot)
    p.truco_hacer("todas_las_armas")
    assert not ML.productos(p)
    productos = {d["id"]: 2 for d in productos_limpieza.catalogo(p)}
    assert len(productos) == 10 and "aerosol" in productos
    p.j.redes.datos["productos"] = productos
    menus_juego.menu_armas(p)
    elegir(robot, "Productos de limpieza")
    elegir(robot, "Empuñar Detergente para ropa", tecla=pygame.K_F1)
    assert "Espacio" in robot.dicho()
    elegir(robot, "Empuñar Detergente para ropa")
    assert p.j.arma == "envase_detergente" and p.j.arma not in p.j.armas
    robot.tecla(pygame.K_SPACE)
    assert productos["detergente"] == 2
    q = _fijar(robot, p)
    robot.tecla(pygame.K_SPACE)
    assert productos["detergente"] == 1 and q.salud < 1000 and p.j.arma == "envase_detergente"
    robot.app.empezar_partida(p.a_dict())
    p = robot.app.partida
    assert p.j.arma == "envase_detergente" and p.arma()["usos"] == 1
    _cerrar(robot)
    p.personas = []
    q = _fijar(robot, p)
    p.cfg["pacifismo"] = True
    robot.tecla(pygame.K_SPACE)
    assert q.salud == 1000 and p.arma()["usos"] == 1
    p.cfg["pacifismo"] = False
    robot.tecla(pygame.K_SPACE)
    assert q.salud < 1000 and p.j.arma == "punos" and "envase_detergente" not in ML.productos(p)
    assert not productos_limpieza.gastar(p, "detergente", "lavar")
    productos_limpieza.inventario(p).accion()
    elegir(robot, "Empuñar Lejía")
    assert p.j.arma == "envase_lejia" and p.arma()["usos"] == 2


@pytest.mark.parametrize("modelo", [m["id"] for m in flota_local.SERIE if m.get("equipo_limpieza")])
def test_control_usa_el_deposito_del_vehiculo(robot, modelo):
    p = _partida(robot, combustible=True)
    inventario = copy.deepcopy(p.j.armas)
    v = _subir(p, modelo)
    assert ML.vehiculo(p) is v and "Control" in robot.dicho()
    a, = ML.disponibles(p)
    assert a["id"] == modelo and a["rendimiento"] == 3
    q = _fijar(robot, p, 2.)
    antes = p.litros(v)
    robot.tecla(pygame.K_LCTRL)
    assert q.salud < 1000 and p.litros(v) < antes
    assert p.j.armas == inventario and p.j.arma == "punos"
    v.motor_apagado = True
    assert not ML.consumir(p, modelo)
    v.motor_apagado = False
    v.litros = 0.
    assert not ML.consumir(p, modelo)
    p.cfg["combustible"] = False
    assert ML.consumir(p, modelo)
    p.pasajero = object()
    assert not ML.disponibles(p)
