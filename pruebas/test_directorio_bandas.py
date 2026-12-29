"""El directorio consulta la localidad de cada base sin movilizar bandas de otros mapas."""
import pygame
import pytest

from juego import seleccion_robo
from pruebas.ayudas.menus import elegir
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_185_sedes import _banda, _comprar


def _inicio(robot):
    p = _partida(robot, sin_policia=True, mundo_se_abre=False, vida_realista=False, guerra_calle=False)
    p.reloj = 720
    _poner(p, "teletransporte_u")
    p.sis.sedes.colocar(forzar=True)
    return p


def _abrir(robot, movil):
    robot.tecla(pygame.K_m if movil else pygame.K_l)
    elegir(robot, "Bajos fondos")
    if movil:
        elegir(robot, "Bases de las bandas")
    return robot.app.pila[-1]


def _filas(menu):
    return [op for op in menu.opciones if getattr(op, "lugar", None)]


@pytest.mark.parametrize("movil", [True, False])
def test_monteferro_muestra_y_marca_la_base_de_puerto_bravo(robot, movil):
    p = _inicio(robot)
    base = next(l for l in p.mundo.lugares.values() if l.tipo == "base_rival")
    p.cambiar_mapa("monteferro", 100, 100)
    assert p.mundo.id == "monteferro"
    assert not any(l.tipo == "base_rival" for l in p.mundo.lugares.values())
    seleccion_robo.anotar(p, p.mundo.lugares["mf_concesionario"], "b")
    antes = dict(p.j.sedes.xy)
    menu = _abrir(robot, movil)
    fila, = [o for o in _filas(menu) if o.lugar.id == base.id and o.lugar.mapa == base.mapa]
    assert p.mapas[base.mapa].nombre in fila.texto and base.nombre in fila.texto
    assert p.j.sedes.xy == antes and base.id not in p.lugares
    menu.i = menu.opciones.index(fila)
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is p and seleccion_robo.ruta_elegida(p)
    assert p.gps["final_marca"]["mapa"] == base.mapa
    robot.tecla(pygame.K_BACKQUOTE)
    assert p.mundo.id == base.mapa and p.pos() == (base.x, base.y)
    assert p.lugar_al_alcance().id == base.id


def test_bases_locales_incluyen_las_propias_sin_duplicarse(robot):
    p = _banda(_inicio(robot))
    _comprar(p)
    sedes = [l for l in p.mundo.lugares.values() if l.tipo == "sede_banda"]
    assert sedes
    menu = _abrir(robot, True)
    assert _filas(menu)[0].lugar.mapa == p.mundo.id
    assert [o.lugar for o in _filas(menu)].count(sedes[0]) == 1
    menu.i = next(i for i, op in enumerate(menu.opciones) if getattr(op, "lugar", None) is sedes[0])
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is p and p._lugar_del_gps() is sedes[0]


def test_no_marca_base_perdida_ni_localidad_bloqueada(robot, monkeypatch):
    p = _inicio(robot)
    p.cambiar_mapa("monteferro", 100, 100)
    cerrada = p.sis.mundo_abierto.cerrada
    monkeypatch.setattr(p.sis.mundo_abierto, "cerrada", lambda mid: "Cerrada" if mid == "puerto_bravo" else cerrada(mid))
    menu = _abrir(robot, False)
    assert all(o.lugar.mapa != "puerto_bravo" for o in _filas(menu))
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    monkeypatch.setattr(p.sis.mundo_abierto, "cerrada", cerrada)
    menu = _abrir(robot, True)
    fila = next(o for o in _filas(menu) if o.lugar.mapa == "puerto_bravo" and o.lugar.tipo == "base_rival")
    p.j.territorios.extend(b["id"] for b in p.mapas["puerto_bravo"].barrios)
    gps = p.gps
    fila.accion()
    assert p.app.pila[-1] is menu and p.gps is gps


@pytest.mark.parametrize("localidad", ["monteferro", "puerto_bravo"])
def test_base_rendida_despues_de_marcarla_no_admite_teletransporte(robot, localidad):
    p = _inicio(robot)
    if localidad != p.mundo.id:
        p.cambiar_mapa(localidad, 100, 100)
    menu = _abrir(robot, True)
    fila = next(o for o in _filas(menu) if o.lugar.mapa == "puerto_bravo" and o.lugar.tipo == "base_rival")
    fila.accion()
    assert p.gps["final_marca"]["base_rival"] == fila.lugar.id
    p.j.territorios.extend(b["id"] for b in p.mapas["puerto_bravo"].barrios)
    origen = p.pos()
    robot.tecla(pygame.K_BACKQUOTE)
    assert p.mundo.id == localidad and p.pos() == origen


def test_misma_banda_en_dos_ciudades_marca_la_puerta_de_la_elegida(robot):
    p = _inicio(robot)
    original = next(l for l in p.mundo.lugares.values() if l.tipo == "base_rival")
    p.j.barrios_banda["mf_fundicion"] = original.d["banda"]
    clave = "monteferro:" + original.id
    assert clave not in p.j.sedes.xy
    menu = _abrir(robot, True)
    filas = [o for o in _filas(menu) if o.lugar.id == original.id]
    assert filas[0].lugar is original
    remota, = [o for o in filas if o.lugar.mapa == "monteferro"]
    assert p.mapas["monteferro"].nombre in remota.texto
    assert clave not in p.j.sedes.xy and p.lugares[original.id] is original
    menu.i = menu.opciones.index(remota)
    robot.tecla(pygame.K_RETURN)
    assert p.gps["final_marca"]["mapa"] == "monteferro"
    robot.tecla(pygame.K_BACKQUOTE)
    assert p.mundo.id == "monteferro"
    assert p.pos() == (remota.lugar.x, remota.lugar.y)
    assert p.lugar_al_alcance() is p.mundo.lugares[original.id] is p.lugares[original.id]
    assert p.j.sedes.xy[original.id] == [original.x, original.y]


def test_negocio_sede_figura_una_vez_y_desaparece_al_venderlo(robot):
    p = _banda(_inicio(robot))
    negocio = next(l for l in p.mundo.lugares.values() if l.tipo == "negocio")
    p.j.propiedades.append(negocio.id)
    p.sis.sedes.opciones_lugar(negocio)[0].accion()
    assert [o.lugar for o in _filas(_abrir(robot, True))].count(negocio) == 1
    for _ in range(3):
        robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p
    p.j.propiedades.remove(negocio.id)
    assert all(o.lugar is not negocio for o in _filas(_abrir(robot, True)))
