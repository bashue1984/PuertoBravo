"""El atajo llega al destino real y no se atasca en una etapa del GPS."""
import math

import pygame
import pytest

from juego import agua_libre, seleccion_robo, servicios_calle
from pruebas import test_agua_libre as agua
from pruebas.ayudas.menus import elegir
from pruebas.test_182_trucos import _poner
from pruebas.test_cheats_conversion import _subir
from pruebas.test_misiones_localidades import _preparar
from pruebas import test_reparto_leche as leche
from pruebas.test_servicios_calle import _mundo, _persona


@pytest.mark.parametrize("tecla,mod", [(pygame.K_BACKQUOTE, 0), (pygame.K_u, pygame.KMOD_SHIFT)])
def test_cabina_desde_el_inventario_prevalece_sobre_el_objetivo_anterior(robot, tecla, mod):
    p = _mundo(robot)
    _poner(p, "teletransporte_u")
    p.j.bano.ganas = 71
    q = _persona(p)
    seleccion_robo.anotar(p, q, "tab")
    l = servicios_calle.cerca(p)
    assert math.dist(p.pos(), (l.x, l.y)) > 5
    mision = p.fijar_gps(*p.pos(), "Trabajo", auto=True, callar=True)
    robot.tecla(pygame.K_i)
    elegir(robot, "Baños")
    elegir(robot, "Marcar baño portátil")
    assert p.app.pila[-1] is p and p.gps["anterior"] is mision
    assert seleccion_robo.obtener_seleccion(p) is q
    robot.tecla(tecla, mod)
    assert math.dist(p.pos(), (l.x, l.y)) <= 5
    p._gps(1.)
    assert p.gps is mision and seleccion_robo.ruta_elegida(p)
    robot.tecla(pygame.K_i)
    elegir(robot, "Baños")
    elegir(robot, "Usar el baño portátil")
    assert p.j.bano.ganas == 0 and not p.j.puntos_busqueda


def test_marcador_personal_otra_localidad_con_vehiculo_y_seleccion_caducada(robot, monkeypatch):
    p, salida, mapa, final, _ = _preparar(robot, monkeypatch)
    v = _subir(p)
    v.motor_apagado = True
    seleccion_robo.anotar(p, p.lugares["banco"], "b")
    seleccion_robo.invalidar(p)
    x, y = mapa.punto_libre(final.x + 25, final.y + 25)
    marca = dict(nombre="Mi punto", mapa=mapa.id, x=x, y=y)
    assert p.gps_a_marcador(marca)
    robot.tecla(pygame.K_BACKQUOTE)
    assert p.mundo is mapa and p.pos() == (x, y)
    assert p.j.veh is v and v.motor_apagado and v.vel == 0 and (p.j.x, p.j.y) == (x, y)
    assert "Mi punto" in robot.dicho()


def test_no_repite_etapas_y_reintenta_el_destino_si_se_despeja(robot, monkeypatch):
    p, salida, _, _, _ = _preparar(robot, monkeypatch)
    _subir(p)
    destino = (salida.x, salida.y)
    gps = p.fijar_gps(*destino, salida.nombre, callar=True)
    ruta = [pos for pos in gps["ruta"] if math.dist(pos, destino) > 1]
    assert len(ruta) >= 2
    inicio = p.pos()
    cerrados = {destino, ruta[-1]}
    paso = p.mundo.transitable
    monkeypatch.setattr(p.mundo, "transitable", lambda x, y: (x, y) not in cerrados and paso(x, y))
    robot.tecla(pygame.K_BACKQUOTE)
    primera = p.pos()
    assert primera in ruta and 0 < math.dist(primera, destino) < math.dist(inicio, destino)
    usos = p.tru()["usos"]
    robot.tecla(pygame.K_BACKQUOTE)
    assert p.pos() == primera and p.tru()["usos"] == usos
    cerrados.remove(ruta[-1])
    robot.tecla(pygame.K_BACKQUOTE)
    assert p.pos() == ruta[-1] and math.dist(p.pos(), destino) < math.dist(primera, destino)
    cerrados.clear()
    robot.tecla(pygame.K_BACKQUOTE)
    assert p.pos() == destino


def test_recuperar_marca_remota_conserva_coordenadas_y_prioridad(robot, monkeypatch):
    p, _, mapa, final, _ = _preparar(robot, monkeypatch)
    x, y = mapa.punto_libre(final.x + 25, final.y + 25)
    marca = dict(nombre="Cruce elegido", mapa=mapa.id, x=x, y=y)
    assert p.gps_a_marcador(marca)
    robot.tecla(pygame.K_g, pygame.KMOD_SHIFT)
    assert not p.gps
    seleccion_robo.anotar(p, p.lugares["banco"], "b")
    robot.tecla(pygame.K_g, pygame.KMOD_CTRL)
    assert p.gps.get("final_marca") == marca
    robot.tecla(pygame.K_BACKQUOTE)
    assert p.mundo is mapa and p.pos() == (x, y)


def test_cursor_del_explorador_sustituye_el_objetivo_anterior(robot, monkeypatch):
    p, _, _, _, _ = _preparar(robot, monkeypatch)
    seleccion_robo.anotar(p, p.lugares["banco"], "b")
    robot.tecla(pygame.K_F9)
    robot.tecla(pygame.K_RIGHT)
    robot.tecla(pygame.K_RETURN)
    destino = p.gps["dest"]
    robot.tecla(pygame.K_BACKQUOTE)
    assert p.pos() == destino


def test_al_llegar_a_una_puerta_obligatoria_no_repite_el_mismo_salto(robot, monkeypatch):
    p, salida, mapa, final, _ = _preparar(robot, monkeypatch)
    p.gps_a_lugar(final, elegido=True)
    monkeypatch.setattr(mapa, "transitable", lambda x, y: False)
    robot.tecla(pygame.K_BACKQUOTE)
    assert p.pos() == (salida.x, salida.y)
    usos = p.tru()["usos"]
    robot.tecla(pygame.K_BACKQUOTE)
    assert p.pos() == (salida.x, salida.y) and p.tru()["usos"] == usos
    assert "Intro" in robot.dicho()


def test_en_el_primer_enlace_salta_al_final_cuando_ya_es_posible(robot, monkeypatch):
    p, salida, mapa, final, _ = _preparar(robot, monkeypatch)
    p.gps_a_lugar(final, elegido=True)
    p.teletransportar(salida.x, salida.y)
    p._gps(1.)
    assert p.gps["en_etapa"]
    robot.tecla(pygame.K_BACKQUOTE)
    assert p.mundo is mapa and p.pos() == (final.x, final.y)


def test_ronda_de_leche_marca_al_cliente_sin_descontar_la_entrega(robot):
    p, _ = leche._base(robot)
    leche._aceptar(robot, p)
    cliente = p.sis.reparto_leche.siguiente()
    antes = leche._cuentas(p)
    elegir(robot, "Marcar siguiente destino en el GPS")
    assert p.gps["dest"] == (cliente.x, cliente.y) and leche._cuentas(p) == antes


@pytest.mark.parametrize("atajo", (False, True))
def test_mis_vehiculos_marca_el_vehiculo_en_otra_localidad(robot, monkeypatch, atajo):
    p, _, mapa, final, _ = _preparar(robot, monkeypatch)
    x, y = mapa.punto_libre(final.x + 25, final.y + 25)
    d = dict(modelo="sedan", salud=90, nombre="Relámpago", rumbo=0, x=x, y=y, mapa=mapa.id,
             mejoras={}, donde="junto a la plaza", n=9, ultimo=True)
    p.mis_lejos.append(d)
    seleccion_robo.anotar(p, p.lugares["banco"], "q")
    if atajo:
        p.ultimo_veh = None
        robot.tecla(pygame.K_l, pygame.KMOD_SHIFT)
    else:
        robot.tecla(pygame.K_m)
        elegir(robot, "Mis vehículos")
        elegir(robot, d["nombre"])
        elegir(robot, "Marcar en el GPS el camino")
    assert p.gps["para"] is d
    robot.tecla(pygame.K_BACKQUOTE)
    assert p.mundo is mapa and p.pos() == (x, y)
    assert any(v.mio_n == 9 and v.dist(x, y) < 1 for v in p.mis_vivos())


def test_otro_lugar_elegido_y_luego_una_nueva_seleccion(robot, monkeypatch):
    p, _, mapa, final, _ = _preparar(robot, monkeypatch)
    banco = p.lugares["banco"]
    seleccion_robo.anotar(p, banco, "b")
    p.gps_a_lugar(final)
    assert seleccion_robo.ruta_elegida(p)
    seleccion_robo.anotar(p, banco, "q")
    robot.tecla(pygame.K_BACKQUOTE)
    assert p.mundo is not mapa and p.pos() == (banco.x, banco.y)


def test_nadando_llega_a_la_arena_y_al_agua_junto_a_la_orilla(robot, monkeypatch):
    p, _, _, _, _ = _preparar(robot, monkeypatch)
    puerto = agua._puerto(p)
    agua._junto(p, puerto)
    assert agua_libre.nadar_desde(p, puerto)
    monkeypatch.setattr(p.mundo, "islas", [dict(x=200, y=200, r=40)])
    for x in (239, 241):
        assert p.gps_a_marcador(dict(mapa=p.mundo.id, nombre="Costa", x=x, y=200))
        robot.tecla(pygame.K_BACKQUOTE)
        assert p.pos() == (x, 200)
        if x == 239:
            assert not p.nadando


def test_g_vuelve_al_trabajo_y_shift_o_lo_prioriza_frente_al_radar(robot, monkeypatch):
    p, _, _, _, _ = _preparar(robot, monkeypatch)
    banco, diario = p.lugares["banco"], p.lugares["periodico"]
    p.trabajo = dict(tipo="reparto", lugar=diario, texto="Repartir")
    p.gps = None
    for tecla, mod in ((pygame.K_g, 0), (pygame.K_o, pygame.KMOD_SHIFT)):
        p.teletransportar(banco.x, banco.y)
        seleccion_robo.anotar(p, banco, "tab")
        robot.tecla(tecla, mod)
        robot.tecla(pygame.K_BACKQUOTE)
        assert p.pos() == (diario.x, diario.y)


def test_tras_la_salida_avanza_en_la_otra_localidad_si_la_puerta_esta_obstruida(robot, monkeypatch):
    p, salida, mapa, final, _ = _preparar(robot, monkeypatch)
    entrada = p.lug(salida.get("a_lugar"))
    _subir(p)
    destino = (final.x, final.y)
    p.gps_a_lugar(final, elegido=True)
    paso = mapa.transitable
    monkeypatch.setattr(mapa, "transitable", lambda x, y: (x, y) != destino and paso(x, y))
    robot.tecla(pygame.K_BACKQUOTE)
    assert p.pos() == (salida.x, salida.y)
    robot.tecla(pygame.K_BACKQUOTE)
    assert p.mundo is mapa and p.gps["dest"] == destino
    assert 0 < math.dist(p.pos(), destino) < math.dist((entrada.x, entrada.y), destino)
    monkeypatch.setattr(mapa, "transitable", paso)
    robot.tecla(pygame.K_BACKQUOTE)
    assert p.pos() == destino
