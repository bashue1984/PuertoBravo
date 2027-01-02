"""El GPS a otra localidad: pregunta cómo ir, se puede fijar, por carretera pasa antes por tu vehículo y encadena las
localidades, y volando o en barco va directo."""
import pytest

from juego import config, opciones_dep, viaje_gps
from juego.entidades import Vehiculo
from pruebas.ayudas import elegir, partida, texto
from pruebas.ayudas.menus import cambiar_opciones


def _lejos(p, mapa="villaseca"):
    return next(l for l in p.lugares.values() if l.mapa == mapa and l.tipo not in ("salida", "estacion", "tren"))


def _mio(p, metros=30):
    x, y = p.pos()
    v = Vehiculo(p.modelos["sedan"], x + metros, y)
    p.vehiculos.append(v)
    p.hacer_mio(v, callar=True)
    return v


def _destino_con_escala(p):
    """Una localidad a la que por carretera se llega cruzando otra."""
    return next(m.id for m in p.mapas.values() if m.tipo != "mar" and m.id != p.mundo.id and len(p.sis.viaje_gps.camino(m.id)[0]) >= 2)


def test_la_opcion_se_explica_y_viaja_con_la_partida(robot):
    partida(robot)
    assert config.POR_DEFECTO["viaje_gps"] == "preguntar" and "viaje_gps" in opciones_dep.FOTO
    c = cambiar_opciones(robot, ["viaje_gps"])["viaje_gps"]
    assert c.ayuda and c.seccion == "Movimiento y conducción" and c.despues in config.OPCIONES["viaje_gps"]


def test_a_pie_pregunta_cuando_la_partida_esta_delante(robot):
    p = partida(robot, viaje_gps="preguntar")
    l = _lejos(p)
    p.gps_a_lugar(l)
    assert robot.app.pila[-1] is p and p.gps["final"] == l.id      # marcado ya, y sin abrir nada encima de lo que hubiera
    robot.frames(2)
    m = robot.app.pila[-1]
    assert m is not p and "Cómo quieres ir" in m.titulo
    textos = [texto(o) for o in m.opciones]
    assert any(t.startswith("En autobús, desde") for t in textos) and any("kilómetros" in t and "falta un vehículo" in t for t in textos)
    elegir(robot, "En autobús")
    assert p.conexion_hacia(l.mapa).tipo == "estacion"
    assert p.gps["final"] == l.id and p.gps.get("anterior") is None
    robot.frames(5)
    assert robot.app.pila[-1] is p                                 # no insiste
    p.gps_a_lugar(l)
    robot.frames(3)
    assert robot.app.pila[-1] is p                                 # lo elegido vale hasta llegar


def test_por_carretera_antes_tu_vehiculo_y_al_subir_la_salida(robot):
    p = partida(robot, viaje_gps="preguntar")
    v = _mio(p)
    l = _lejos(p)
    p.gps_a_lugar(l)
    robot.frames(2)
    elegir(robot, "Por carretera")
    assert p.gps["cosa"] is v and p.gps["anterior"]["final"] == l.id and "Primero, tu vehículo" in robot.dicho()
    p._subir(v, False, callar=True)
    robot.frames(30)
    con = p.conexion_hacia(l.mapa)
    assert con.tipo == "salida" and p.gps["final"] == l.id and p.gps["dest"] == (con.x, con.y)


def test_encadena_las_localidades_y_al_llegar_lo_olvida(robot):
    p = partida(robot, viaje_gps="preguntar")
    destino = _destino_con_escala(p)
    l = _lejos(p, destino)
    p.gps_a_lugar(l)
    robot.frames(2)
    op = next(texto(o) for o in robot.app.pila[-1].opciones if texto(o).startswith("Por carretera"))
    pasos, km = p.sis.viaje_gps.camino(destino)
    assert f"{km} kilómetros, pasando por" in op and all(p.mapas[m].nombre in op for _, m in pasos[:-1])
    elegir(robot, "Por carretera")
    for _, mid in pasos:
        m = p.mapas[mid]
        p.cambiar_mapa(mid, m.ancho / 2, m.alto / 2)
        robot.frames(2)
        assert robot.app.pila[-1] is p                             # no vuelve a preguntar en cada una
        if mid != destino:
            assert p.gps["final"] == l.id and p.conexion_hacia(destino).tipo == "salida"
    assert p.gps["nombre"] == l.nombre and p.sis.viaje_gps.eleccion is None


@pytest.mark.parametrize("modo, tipo", [("carretera", "salida"), ("transporte", "estacion"), ("como_antes", "estacion")])
def test_con_el_modo_fijado_no_pregunta(robot, modo, tipo):
    p = partida(robot, viaje_gps=modo)
    l = _lejos(p)
    p.gps_a_lugar(l)
    robot.frames(3)
    assert robot.app.pila[-1] is p and p.conexion_hacia(l.mapa).tipo == tipo
    v = _mio(p, 2)
    p._subir(v, False, callar=True)
    assert p.conexion_hacia(l.mapa).tipo == ("estacion" if modo == "transporte" else "salida")


def test_siempre_por_carretera_desde_la_pregunta_queda_fijado(robot):
    p = partida(robot, viaje_gps="preguntar")
    p.gps_a_lugar(_lejos(p))
    robot.frames(2)
    elegir(robot, "Siempre por carretera")
    assert p.cfg["viaje_gps"] == "carretera" and p.conexion_hacia("villaseca").tipo == "salida"


def test_con_escape_se_va_como_estaba_marcado(robot):
    import pygame
    p = partida(robot, viaje_gps="preguntar")
    l = _lejos(p)
    p.gps_a_lugar(l)
    robot.frames(2)
    robot.tecla(pygame.K_ESCAPE)
    robot.frames(3)
    assert robot.app.pila[-1] is p and p.gps["final"] == l.id and p.conexion_hacia(l.mapa).tipo == "estacion"


def test_volando_y_en_una_pelea_no_pregunta(robot):
    p = partida(robot, viaje_gps="preguntar", sin_policia=False)
    p.j.estrellas, p.j.puntos_busqueda = 2, 6
    mapa = next(m.id for m in p.mapas.values() if m is not p.mundo and p.sis.viaje_gps.camino(m.id)[0] and any(l.tipo == "helipuerto" for l in m.lugares.values()))
    p.gps_a_lugar(_lejos(p, mapa))
    robot.frames(2)
    assert robot.app.pila[-1] is p and p.sis.viaje_gps.pendiente   # con la policía detrás, espera
    x, y = p.pos()
    v = Vehiculo(p.modelos["helicoptero"], x + 2, y)
    p.vehiculos.append(v)
    p._subir(v, False, callar=True)
    p.j.estrellas = p.j.puntos_busqueda = 0
    robot.frames(3)
    assert robot.app.pila[-1] is p and p.sis.viaje_gps.pendiente is None and p.conexion_hacia(mapa).tipo == "helipuerto"


def test_el_destino_de_otra_localidad_no_se_pierde_si_cambias_de_mapa_con_un_desvio_encima():
    final = {"final": "sitio", "final_marca": 3, "auto": True}
    assert viaje_gps.final_de({"final": None, "auto": False, "anterior": final}) == ("sitio", 3, True)
    assert viaje_gps.final_de(None) == (None, None, False)
