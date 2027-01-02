"""Al encontrar otro ejemplar, el modelo se reconoce antes de anunciar la distancia o el estado."""
import pygame

from juego import inventario, menus_lugar as ML, menus_trucos as MT, vehiculos_inventario as VI
from pruebas.ayudas import elegir
from pruebas.test_182_trucos import _partida
from pruebas.test_vehiculos_inventario import _coche, _guardar


def _calle(robot):
    p = _partida(robot, radar_filtro="vehiculos", interiores_transporte=True, coches_a_la_vista=False)
    _coche(p)
    _guardar(robot)
    p.mision = p.trabajo = p.gps = None
    p.radar_lista, p.radar_idx, p.objetivo = [], -1, None
    v = p.crear_vehiculo("sedan", p.j.x + 2., p.j.y, 1, "aparcado", "Azul")
    return p, v


def _oir(robot, tecla):
    robot.app.voz.registro.clear()
    robot.tecla(tecla)
    mensajes = robot.app.voz.registro
    if tecla == pygame.K_TAB:
        assert any(t.startswith("En inventario, ") and "Azul" in t for t in mensajes), robot.dicho()
    else:
        assert all("En inventario, " not in t for t in mensajes), robot.dicho()
        if tecla != pygame.K_b:
            assert any("Azul" in t for t in mensajes), robot.dicho()


def test_solo_tab_rotula_sin_cambiar_la_seleccion(robot):
    p, v = _calle(robot)
    v.hostil = True
    _oir(robot, pygame.K_TAB)
    assert p.radar_lista[p.radar_idx][3] is v
    _oir(robot, pygame.K_b)
    assert p.gps["sigue"] is v and p.gps["nombre"].startswith("Azul")
    _oir(robot, pygame.K_q)
    assert p.objetivo is v
    _oir(robot, pygame.K_HOME)
    p.fijar_gps(p.j.x + 50, p.j.y, "Casa", callar=True)
    _oir(robot, pygame.K_b)
    assert p.gps["anterior"]["nombre"] == "Casa" and p.gps["sigue"] is v
    assert v.nombre == "Azul" and VI.registros(p)["sedan"]["nombre"] == "Lucero"


def test_dos_iguales_en_nombre_pero_distinto_modelo_y_vuelo_temporal(robot):
    p, v = _calle(robot)
    otro = p.crear_vehiculo("moto", p.j.x + 4., p.j.y, 1, "aparcado", "Azul")
    v._truco_modelo, v.modelo = v.modelo, otro.modelo
    filas = p._radar_construir()
    assert filas[0][0].startswith("Azul") and filas[1][0].startswith("Azul")
    assert filas[0][3] is v and filas[1][3] is otro
    _oir(robot, pygame.K_TAB)
    robot.app.voz.registro.clear()
    p.radar(1)
    assert "Azul" in robot.dicho() and "En inventario, " not in robot.dicho()
    p.radar(-1)
    p.baliza_radar()
    VI.registros(p).pop("sedan")
    p._instruccion()
    assert p.gps["nombre"].startswith("Azul") and p.gps["sigue"] is v
    assert all(not f[0].startswith("En inventario") for f in p._radar_construir())


def test_al_mirar_al_subir_y_en_los_vehiculos_cercanos(robot):
    p, v = _calle(robot)
    for _ in range(2):
        p.mirar_ventanilla()
        assert "En inventario, " not in p.app.voz.registro[-1] and "Azul" in p.app.voz.registro[-1]
    robot.tecla(pygame.K_f)
    assert p.app.pila[-1].titulo == "Azul"
    robot.tecla(pygame.K_ESCAPE)
    MT._vehiculos_cercanos(p, None)
    assert p.app.pila[-1].opciones[0].texto.startswith("Azul")
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1].titulo == "Azul"
    assert v.nombre == "Azul" and p.j.veh is None


def test_guardar_compras_primero_y_vehiculos_sin_prefijo(robot):
    p, _ = _calle(robot)
    p.j.barcos.append(dict(modelo="lancha", nombre="Brisa", salud=50, en="muelle"))
    inventario.abrir(p)
    elegir(robot, "Vehículos")
    menu = p.app.pila[-1]
    assert [o.texto for o in menu.opciones[:2]] == ["Guardar los vehículos que ya tienes", "Lucero"]
    robot.tecla(pygame.K_f)
    assert p.app.pila[-1] is menu and not p.j.veh
    robot.tecla(pygame.K_RETURN)
    assert [o.texto for o in menu.opciones[:2]] == ["Brisa", "Lucero"]
    robot.tecla(pygame.K_f)
    assert p.j.veh and p.j.veh.nombre == "Brisa"


def test_modelo_al_traer_y_al_elegir_otro_ejemplar_del_garaje(robot):
    p, v = _calle(robot)
    MT._traer_vehiculo(p, None)
    rotulo = v.modelo["nombre"]
    assert any(o.texto == rotulo for o in p.app.pila[-1].opciones)
    robot.tecla(pygame.K_ESCAPE)
    l = p.lugares["casa_abuela"]
    p.j.x, p.j.y = l.x, l.y
    p.j.garajes[l.id] = [p._ficha_garaje(v)]
    p.quitar_vehiculo(v)
    ML.lugar(p, l)
    assert any(o.texto.startswith("Sacar del garaje: Azul") for o in p.app.pila[-1].opciones)
    assert p.j.garajes[l.id][0]["nombre"] == "Azul"
