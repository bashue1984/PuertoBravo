"""Misiones y diario por localidad. Viaje a pie con el GPS y el atajo de teletransporte."""
import pygame
import pytest

from juego import seleccion_robo, i18n, mision_al_entrar
from pruebas.ayudas.menus import elegir
from pruebas.test_182_trucos import _partida, _poner


def _preparar(robot, monkeypatch):
    p = _partida(robot, sin_policia=True, mundo_se_abre=False, vida_realista=False)
    p.objetos.clear()
    p.reloj = 720
    _poner(p, "teletransporte_u")
    salida = p.lugares["salida_este"]
    destino = p.mapas[p.lug(salida.get("a_lugar")).mapa]
    final = next(l for l in destino.lugares.values() if l.tipo not in ("salida", "estacion"))
    sitios = [final.id, "periodico", "banco", "periodico", "nc_casa_ugarte"]
    disponibles = [dict(id=f"prueba{i}", titulo=f"Encargo {i}", lugar=l, resumen="Visita el lugar.", pasos=[])
                   for i, l in enumerate(sitios)]
    monkeypatch.setattr(p, "misiones_disponibles", lambda: disponibles[:])
    return p, salida, destino, final, disponibles


def _abrir(robot):
    robot.tecla(pygame.K_m)
    elegir(robot, "Misiones disponibles")
    return robot.app.pila[-1]


def _localidades(menu):
    return [o.localidad for o in menu.opciones if getattr(o, "localidad", None) is not None]


def test_orden_localidad_lugar_misma_puerta_y_epoca(robot, monkeypatch):
    p, salida, destino, final, encargos = _preparar(robot, monkeypatch)
    menu = _abrir(robot)
    assert _localidades(menu) == [p.mundo.id, destino.id]
    assert menu.opciones[0].texto.startswith(p.mundo.nombre) and "3" in menu.opciones[0].texto
    assert any("otra época" in op.texto for op in menu.opciones)
    robot.tecla(pygame.K_RETURN)
    filas = [o for o in robot.app.pila[-1].opciones if getattr(o, "mision", None)]
    assert [o.lugar.nombre.casefold() for o in filas] == sorted(p.lugares["periodico"].nombre.casefold() if i != 2
                                                               else p.lugares["banco"].nombre.casefold() for i in (1, 2, 3))
    assert [o.mision["id"] for o in filas if o.lugar.id == "periodico"] == ["prueba1", "prueba3"]
    assert all(o.lugar.nombre in o.texto for o in filas)
    p.cfg["epoca_misiones"] = "todas"
    robot.tecla(pygame.K_ESCAPE)
    assert "new_calder" in _localidades(menu)
    elegir(robot, p.mundo.nombre)
    elegir(robot, "Encargo 3")
    assert p.app.pila[-1] is p and p.mision_marcada == "prueba3"
    assert p._lugar_del_gps() is p.lugares["periodico"]


def test_opcion_perdida_no_cierra_ni_marca_otro_encargo(robot, monkeypatch):
    p, salida, destino, final, encargos = _preparar(robot, monkeypatch)
    _abrir(robot)
    elegir(robot, destino.nombre)
    menu, gps = p.app.pila[-1], p.gps
    encargos.pop(0)
    elegir(robot, "Encargo 0")
    assert p.app.pila[-1] is menu and p.gps is gps
    assert "ya no está disponible" in robot.dicho()


@pytest.mark.parametrize("aplazada", [False, True])
def test_ruta_rechazada_conserva_el_encargo_anterior(robot, monkeypatch, aplazada):
    p, salida, destino, final, encargos = _preparar(robot, monkeypatch)
    _abrir(robot)
    elegir(robot, p.mundo.nombre)
    elegir(robot, "Encargo 2")
    gps = p.gps
    assert gps and p.mision_marcada == "prueba2"
    monkeypatch.setattr(p, "conexion_hacia", lambda mid: None)
    if aplazada:
        mision_al_entrar.callar_hoy(p, final, encargos[:1])
    _abrir(robot)
    if not aplazada:
        elegir(robot, destino.nombre)
    else:
        elegir(robot, "Invitaciones")
    elegir(robot, "Aplazada: Encargo 0" if aplazada else "Encargo 0")
    assert p.gps is gps and p.mision_marcada == "prueba2"


@pytest.mark.parametrize("falta", ["lugar", "mapa", "mapa_al_elegir"])
def test_encargo_sin_destino_no_rompe_el_movil(robot, monkeypatch, falta):
    p, salida, destino, final, encargos = _preparar(robot, monkeypatch)
    if falta == "lugar":
        encargos[0].pop("lugar")
    elif falta == "mapa":
        monkeypatch.setattr(final, "mapa", "faltante")
    gps, marcada = p.gps, getattr(p, "mision_marcada", None)
    _abrir(robot)
    elegir(robot, destino.nombre if falta == "mapa_al_elegir" else "Localidad no disponible")
    if falta == "mapa_al_elegir":
        monkeypatch.setattr(final, "mapa", "faltante")
    menu = p.app.pila[-1]
    elegir(robot, "Encargo 0")
    assert p.app.pila[-1] is menu and p.gps is gps and getattr(p, "mision_marcada", None) == marcada
    assert "ya no está disponible" in robot.dicho()
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, p.mundo.nombre)
    elegir(robot, "Encargo 2")
    assert p.mision_marcada == "prueba2"


def test_objetivo_respeta_las_epocas_del_movil(robot, monkeypatch):
    p, salida, destino, final, encargos = _preparar(robot, monkeypatch)
    otra = encargos.pop()
    encargos.insert(0, otra)
    p.mision_marcada = otra["id"]
    assert "Encargo 0" in p.objetivo_txt()
    assert "Encargo 0" in p.objetivo_txt(sugerir=True)
    del encargos[1:]
    assert "otra época" in p.objetivo_txt()
    p.cfg["epoca_misiones"] = "todas"
    assert "Encargo 4" in p.objetivo_txt()


def test_objetivo_evita_el_destino_perdido(robot, monkeypatch):
    p, salida, destino, final, encargos = _preparar(robot, monkeypatch)
    monkeypatch.setattr(final, "mapa", "faltante")
    assert "Encargo 1" in p.objetivo_txt()
    encargos[0].pop("lugar")
    assert "Encargo 1" in p.objetivo_txt()


def test_misiones_otra_localidad_teletransporte_directo(robot, monkeypatch):
    p, salida, destino, final, encargos = _preparar(robot, monkeypatch)
    anterior = p.lugares["banco"]
    seleccion_robo.anotar(p, anterior, "b")
    _abrir(robot)
    elegir(robot, destino.nombre)
    elegir(robot, "Encargo 0")
    assert p.app.pila[-1] is p and p.mision_marcada == "prueba0"
    assert p._lugar_del_gps() is salida and p.gps["final"] == final.id
    assert seleccion_robo.obtener_seleccion(p) is anterior
    robot.tecla(pygame.K_BACKQUOTE)
    assert p.mundo is destino and p.j.veh is None
    assert seleccion_robo.obtener_seleccion(p) is None
    assert p.pos() == destino.punto_libre(final.x, final.y)
    assert _localidades(_abrir(robot))[0] == destino.id


def test_el_viaje_manual_conserva_la_carretera_y_la_llegada(robot, monkeypatch):
    p, salida, destino, final, encargos = _preparar(robot, monkeypatch)
    p.gps_a_lugar(final, elegido=True)
    p.teletransportar(salida.x, salida.y)
    assert p.lugar_al_alcance() is salida and p.j.veh is None
    assert "a pie" in p.pista_de_llegada(salida)
    robot.tecla(pygame.K_RETURN)
    elegir(robot, "Ir a " + destino.nombre)
    assert p.mundo is destino and p._lugar_del_gps() is final
    robot.tecla(pygame.K_BACKQUOTE)
    assert p.pos() == destino.punto_libre(final.x, final.y)


@pytest.mark.parametrize("otra_eleccion", [False, True])
def test_lugares_intro_en_carretera_respeta_una_nueva_seleccion(robot, monkeypatch, otra_eleccion):
    p, salida, destino, final, encargos = _preparar(robot, monkeypatch)
    banco = p.lugares["banco"]
    seleccion_robo.anotar(p, banco, "b")
    robot.tecla(pygame.K_l)
    elegir(robot, "Viajes: carreteras")
    menu = robot.app.pila[-1]
    menu.i = next(i for i, op in enumerate(menu.opciones) if getattr(op, "lugar", None) is salida)
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is p and p._lugar_del_gps() is salida
    if otra_eleccion:
        seleccion_robo.anotar(p, banco, "b")
    robot.tecla(pygame.K_BACKQUOTE)
    l = banco if otra_eleccion else salida
    assert p.pos() == p.mundo.punto_libre(l.x, l.y)


def test_otra_localidad_sin_misiones_aqui_y_sin_atajo(robot, monkeypatch):
    p, salida, destino, final, encargos = _preparar(robot, monkeypatch)
    del encargos[1:]
    menu = _abrir(robot)
    assert _localidades(menu) == [p.mundo.id, destino.id]
    robot.tecla(pygame.K_RETURN)
    vacio = p.app.pila[-1]
    elegir(robot, "No hay misiones en esta localidad.")
    assert p.app.pila[-1] is vacio
    robot.tecla(pygame.K_ESCAPE)
    p.cfg["permitir_trucos"] = False
    elegir(robot, destino.nombre)
    elegir(robot, "Encargo 0")
    assert p.gps["final"] == final.id and p._lugar_del_gps().tipo == "estacion"


def test_textos_en_ingles(monkeypatch):
    monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
    try:
        i18n.cargar()
        assert i18n.tr("{nombre}. Misiones: {n}.").format(nombre="Puerto Bravo", n=3) == "Puerto Bravo. Missions: 3."
        assert i18n.tr("Toma la carretera a pie") == "Take the road on foot"
    finally:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "es")
        i18n.cargar()
