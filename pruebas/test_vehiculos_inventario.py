"""Guardar primero, conducir desde el inventario y regresar sin duplicados."""
import json

import pygame
import pytest

from juego import inventario, vehicle_conversion
from pruebas.ayudas import elegir
from pruebas.test_182_trucos import _partida, _poner


def _coche(p, modelo="sedan", nombre="Lucero"):
    v = p.crear_vehiculo(modelo, p.j.x, p.j.y, 1, None, nombre)
    p._subir(v, False)
    return v


def _guardar(robot):
    robot.tecla(pygame.K_f)
    assert "inventario" in robot.app.pila[-1].titulo.lower()
    elegir(robot, "Sí")


def _montar(robot, nombre="Lucero"):
    inventario.abrir(robot.p)
    elegir(robot, "Vehículos")
    elegir(robot, nombre)
    assert robot.app.pila[-1] is robot.p
    return robot.p.j.veh


def test_salir_voluntariamente_pregunta_y_respeta_escape_y_no(robot):
    p = _partida(robot, trucos=False)
    v = _coche(p)
    robot.tecla(pygame.K_f)
    assert robot.app.pila[-1] is not p and p.j.veh is v
    robot.tecla(pygame.K_ESCAPE)
    assert p.j.veh is v
    robot.tecla(pygame.K_f)
    elegir(robot, "No")
    assert not p.j.veh and v in p.vehiculos and not v.muerto and not p.j.flota_portatil.unidades


@pytest.mark.parametrize("modelo", ["sedan", "moto", "helicoptero", "fl_titanic", "lancha", "fs_submarino", "inodoro_orbital"])
def test_sacar_guardar_y_cargar_en_marcha(robot, modelo):
    p = _partida(robot, trucos=False)
    v = _coche(p, modelo)
    v.salud = 42
    dinero = p.j.dinero
    _guardar(robot)
    assert not p.j.veh and v not in p.vehiculos and not p.tu_vehiculo()
    assert list(p.j.flota_portatil.unidades) == [modelo]
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    u = _montar(robot)
    assert u.nombre == "Lucero" and u.salud == pytest.approx(42)
    assert u.vehiculo_inventario == modelo and u in p.vehiculos
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    assert p.j.veh.vehiculo_inventario == modelo
    robot.tecla(pygame.K_f)
    assert robot.app.pila[-1] is p and not p.j.veh and p.j.dinero == dinero
    assert not any(getattr(o, "vehiculo_inventario", None) for o in p.vehiculos)
    assert _montar(robot).nombre == "Lucero"


def test_mismo_modelo_solo_paga_el_extra_una_vez(robot):
    p = _partida(robot)
    _poner(p, "convertir_vehiculo")
    _coche(p)
    _guardar(robot)
    v = _coche(p, nombre="Otro")
    dinero = p.j.dinero
    precio = vehicle_conversion.quote(p, v)
    robot.tecla(pygame.K_f)
    assert p.app.pila[-1] is p
    assert p.j.dinero == dinero + precio and v not in p.vehiculos
    assert list(p.j.flota_portatil.unidades) == ["sedan"]
    u = _montar(robot)
    assert u.nombre == "Lucero"
    robot.tecla(pygame.K_BACKQUOTE, pygame.KMOD_SHIFT)
    assert p.j.veh is u and not u.muerto and p.j.dinero == dinero + precio
    p.salir_vehiculo(forzado=True)
    assert u not in p.vehiculos and _montar(robot).nombre == "Lucero"


@pytest.mark.parametrize("menu,convertir", [(True, True), (True, False), (False, True), (False, False)])
def test_ambas_preferencias_independientes(robot, menu, convertir):
    p = _partida(robot, trucos=False)
    _coche(p)
    _guardar(robot)
    p.cfg["menu_bajar_vehiculo"] = menu
    p.cfg["convertir_duplicados"] = convertir
    extra = _coche(p, nombre="Nuevo")
    antes = p.j.dinero
    precio = vehicle_conversion.quote(p, extra)
    robot.tecla(pygame.K_f)
    assert p.app.pila[-1] is p and not p.j.veh
    assert (extra in p.vehiculos) != convertir
    assert p.j.dinero == antes + (precio if convertir else 0)
    original = _montar(robot)
    assert original.nombre == "Lucero"
    robot.tecla(pygame.K_f)
    assert p.app.pila[-1] is p and not p.j.veh and original not in p.vehiculos
    assert list(p.j.flota_portatil.unidades) == ["sedan"]
    _coche(p, "taxi")
    robot.tecla(pygame.K_f)
    assert (p.app.pila[-1] is not p) == menu
    if menu:
        elegir(robot, "No")
    assert not p.j.veh and p.j.dinero == antes + (precio if convertir else 0)


def test_atracar_guarda_sin_segundo_amarre_y_conserva_carga(robot):
    from pruebas.test_atraque_a_bordo import barco
    from juego import menus_lugares
    p, v, puerto, muelle = barco(robot)
    menus_lugares.muelle(p, muelle)
    elegir(robot, "Atracar y desembarcar")
    elegir(robot, "Sí")
    assert not p.j.veh and not p.j.barcos and not p.j.barco_actual and p.mundo.id == puerto.mapa
    u = _montar(robot, "Mi nave")
    assert u._barco_inventario["carga"] == ["red", "cubo"]


def test_escolta_sube_al_inventario_y_llega_al_hospital(robot):
    from pruebas.test_acompanantes_comunidad import _recoger, _tomas
    p = _partida(robot, trucos=False)
    _coche(p)
    _guardar(robot)
    e = _tomas(p)
    _recoger(p, e)
    v = _montar(robot)
    assert e["contigo"] and (e["x"], e["y"]) == (v.x, v.y)
    v.x += 12
    robot.tecla(pygame.K_f)
    assert not p.j.veh and p.mision["escolta"] is e and (e["x"], e["y"]) == p.pos()
    v = _montar(robot)
    hospital = p.lugares["hospital"]
    v.x, v.y = hospital.x, hospital.y
    p.actualizar_mision(.03)
    assert p.mision["paso"] == 1 and p.j.veh is v


def test_sin_recoger_no_se_lleva_a_la_escolta(robot):
    from pruebas.test_acompanantes_comunidad import _tomas
    p = _partida(robot, trucos=False)
    _coche(p)
    _guardar(robot)
    e = _tomas(p)
    origen = (e["x"], e["y"])
    _montar(robot)
    assert not e["contigo"] and (e["x"], e["y"]) == origen


def test_preferencias_de_conduccion_con_teclado(robot):
    from juego import opciones_dep
    from pruebas.test_183_opciones_dependientes import _opciones, _seccion, _ir
    cfg = robot.app.cfg
    cfg["permitir_trucos"] = False
    raiz = _opciones(robot)
    seccion = "Movimiento y conducción"
    m = _seccion(robot, seccion)
    for clave, titulo in [("menu_bajar_vehiculo", "Menú al salir del vehículo"),
                          ("convertir_duplicados", "Convertir vehículos repetidos en dinero")]:
        assert [s for o, s in raiz.registro.todas() if getattr(o, "clave", None) == clave] == [seccion]
        assert cfg[clave]
        assert _ir(m, titulo).ayuda
        robot.tecla(pygame.K_RIGHT)
        assert not cfg[clave] and not opciones_dep.foto(cfg)[clave]


def test_catalogo_completo_con_precios_y_conductor(robot):
    from juego import equitacion, nave_alienigena, vehiculos_inventario as VI
    p = _partida(robot, trucos=False)
    p.cfg["motor_al_subir"] = False
    modelos = set(p.modelos).union(nave_alienigena.FLOTA, equitacion.MONTURAS)
    dinero = p.j.dinero
    for modelo in sorted(modelos):
        v = _coche(p, modelo)
        f = VI.ficha(p, v)
        assert VI.valor(p, f) == vehicle_conversion.quote(p, v) > 0, modelo
        assert VI._recoger(p, v) and not p.j.veh and v not in p.vehiculos, modelo
        VI._sacar(p, VI.registros(p)[modelo])
        u = p.j.veh
        assert u and u.vehiculo_inventario == modelo and u.modelo["id"] == modelo, modelo
        p.salir_vehiculo(forzado=True)
        assert not p.j.veh and u not in p.vehiculos, modelo
    assert p.j.dinero == dinero and set(VI.registros(p)) == modelos
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    assert set(VI.registros(robot.p)) == modelos


def test_hangar_permite_elegir_destino_sin_copiar(robot):
    from juego import vuelo_pantalla
    from pruebas.test_171_vuelo import _vuelo, _aparato
    p = _vuelo(robot)
    p.j.dinero = 100000
    v, campo = _aparato(p)
    v.nombre = "Libélula"
    assert p.hangar_contratar(campo, True)
    vuelo_pantalla.menu_hangar(p, campo)
    elegir(robot, "Guardar Libélula en el hangar")
    assert p.j.veh is v and "inventario" in p.app.pila[-1].titulo
    robot.tecla(pygame.K_ESCAPE)
    assert p.j.veh is v and not p.hangar(campo)["naves"]
    elegir(robot, "Guardar Libélula en el hangar")
    elegir(robot, "Sí")
    assert not p.j.veh and v not in p.vehiculos and not p.hangar(campo)["naves"]
    assert list(p.j.flota_portatil.unidades) == ["helicoptero"]
