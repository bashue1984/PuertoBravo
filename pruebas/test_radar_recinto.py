"""Tabulador conserva las referencias locales al recorrer edificios y prisiones."""
import pygame
import pytest

from juego import combate_interiores as CI, justicia as J, menus_lugares, prisiones_epocas, seleccion_robo
from juego.entidades import Objeto, Persona
from pruebas.test_182_trucos import _poner
from pruebas.test_comunidades import elegir, partida
from pruebas.test_interiores_fisicos import preparar, abrir
from pruebas.test_plano_prision import _adulto
from pruebas.test_prision_prologo import entrar
from pruebas.test_regreso_monteferro import escapar, visitar


def _tab(robot, s, mod=0):
    robot.tecla(pygame.K_TAB, mod)
    with s.contexto():
        p = s.p
        assert 0 <= p.radar_idx < len(p.radar_lista)
        nombre, x, y, q = p.radar_lista[p.radar_idx]
        assert nombre in robot.dicho()
        if isinstance(q, Persona):
            assert seleccion_robo.obtener_seleccion(p) is q
            assert s.objetivo_radar() == (True, q)
        else:
            assert s.objetivo_radar() == (True, None)
        return q


@pytest.mark.parametrize("modo", ["prologo", "adulto", "visita", "regreso"])
def test_ciclo_del_modulo_incluye_personas_y_todas_las_zonas(robot, modo):
    if modo == "visita":
        p = robot.nueva_partida()
        l = p.lugares[J.PRISION]
        if p.mundo.id != l.mapa:
            p.cambiar_mapa(l.mapa, l.x, l.y)
        p.teletransportar(l.x, l.y)
        assert CI.abrir(p, l)
        s = p.app.pila[-1]
    elif modo == "regreso":
        p, l = escapar(robot)
        s = visitar(robot, p, l)
    else:
        p, s = entrar(robot) if modo == "prologo" else _adulto(robot)
    seleccion_robo.anotar(p, s.l, "q")
    exterior = p._seleccion_explicita
    radar = p.radar_lista
    inicio = s.xy
    esperados = [*s.mundo.plano.puntos, *s.gente]
    assert len(s.mundo.plano.puntos) == 14 and s.gente
    vistos = [_tab(robot, s)]
    # Una ronda cruza el pasillo entre dos pulsaciones. No se pierde ni se repite un nombre.
    s.posiciones[s.gente[-1]] = inicio
    vistos.extend(_tab(robot, s) for _ in esperados[1:])
    assert {id(q) for q in vistos} == {id(q) for q in esperados}
    assert _tab(robot, s) is vistos[0]
    assert _tab(robot, s, pygame.KMOD_SHIFT) is vistos[-1]
    assert p._seleccion_explicita is exterior and p.radar_lista is radar
    assert s.xy == inicio
    robot.tecla(pygame.K_c)
    assert "Posición" in robot.dicho()


def test_los_puntos_del_modulo_respetan_la_cerradura_y_los_cambios_de_destino(robot):
    p, s = entrar(robot)
    p.cfg["permitir_trucos"] = True
    _poner(p, "teletransporte_u", "convertir_vehiculo")
    antes = s.xy, p.j.dinero
    for _ in range(len(s.gente) + len(s.mundo.plano.puntos)):
        if _tab(robot, s) is s.mundo.plano.por_id["este"]:
            break
    assert s.destino is s.mundo.plano.por_id["este"]
    robot.tecla(pygame.K_BACKQUOTE)
    assert "Primero fuerza" in robot.dicho() and s.xy == antes[0]
    robot.tecla(pygame.K_BACKQUOTE, pygame.KMOD_SHIFT)
    assert (s.xy, p.j.dinero) == antes
    for _ in range(len(s.gente) + len(s.mundo.plano.puntos)):
        q = _tab(robot, s)
        if isinstance(q, Persona):
            break
    assert isinstance(q, Persona) and s.objetivo is q and s.destino is None
    s.posiciones[q] = (51., 49.)
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == s.posiciones[q]
    q.muerto = True
    with s.contexto():
        assert s.objetivo_radar() == (True, None)
    assert _tab(robot, s) is not q


def test_tienda_cliente_mostrador_puerta_y_objeto_suelto(robot):
    p, l = preparar(robot)
    s = abrir(robot, p, l)
    p.cfg["permitir_trucos"] = True
    _poner(p, "teletransporte_u")
    objeto = Objeto("dinero", "Moneda", 50., 48.)
    s.objetos.append(objeto)
    puntos = s.plano.puntos
    vivos = [q for q in s.gente + s.visitantes if not q.muerto]
    assert vivos
    antes = p.j.dinero
    filas = [_tab(robot, s) for _ in range(len(puntos)+len(vivos)+1)]
    assert {id(q) for q in filas} == {id(q) for q in [objeto, *puntos, *vivos]}
    meta = next(z for z in puntos if z["id"] == "alimentos")
    for _ in filas:
        if _tab(robot, s) is meta:
            break
    assert s.destino is meta
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == (meta["x"], meta["y"]) and p.j.dinero == antes


def test_terminal_recoge_pasajeros_y_servicios(robot):
    p = partida(robot)
    p.cfg["interiores_transporte"] = True
    l = p.lugares["puerto_bravo_aeropuerto"]
    p.j.x, p.j.y = l.x, l.y
    menus_lugares.aeropuerto(p, l)
    elegir(robot, "Recorrer la terminal")
    s = p.app.pila[-1]
    zonas = {z[0] for z in s.zonas.values()}
    filas = [_tab(robot, s) for _ in range(len(zonas)+len(s.gente))]
    assert {q["nombre"] for q in filas if isinstance(q, dict)} == zonas
    assert {q for q in filas if isinstance(q, Persona)} == set(s.gente)
    for _ in filas:
        q = _tab(robot, s)
        if isinstance(q, dict) and q["id"] == "tienda":
            break
    robot.tecla(pygame.K_l)
    robot.tecla(pygame.K_RETURN)
    assert s.xy == s.zonas["tienda"][1:]


def test_prision_de_epoca_tab_selecciona_paradas_para_el_paseo(robot):
    p = partida(robot)
    prisiones_epocas.abrir(p, 1929, lambda: True)
    s = p.app.pila[-1]
    vistos = []
    for _ in s.paradas:
        robot.tecla(pygame.K_TAB)
        vistos.append(s.destino)
        assert s.nombre(s.destino) in robot.dicho()
    assert set(vistos) == set(range(1, len(s.paradas)+1))
    robot.tecla(pygame.K_TAB, pygame.KMOD_SHIFT)
    assert s.destino == vistos[-2]
    robot.tecla(pygame.K_u)
    assert s.pasos


def test_j_con_celda_persona_e_interno_que_ya_se_fue(robot):
    p, s = _adulto(robot)
    z = s.mundo.plano.por_id["celda"]
    s.xy = (z["x"], z["y"])
    interno = next(q for q in s.gente if not q.prision_guardia)
    for q in s.gente:
        s.posiciones[q] = (56., 55.)
    s.posiciones[interno] = (s.xy[0]+.25, s.xy[1])
    assert _tab(robot, s) is z
    robot.tecla(pygame.K_j)
    assert p.app.pila[-1] is s and "elige una persona" in robot.dicho()
    assert _tab(robot, s) is interno
    robot.tecla(pygame.K_j)
    assert interno.nombre in p.app.pila[-1].titulo
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is s
    s.gente.remove(interno)
    s.posiciones.pop(interno)
    robot.tecla(pygame.K_j)
    assert p.app.pila[-1] is s and "elige una persona" in robot.dicho()
