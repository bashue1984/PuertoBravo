"""Cénit se recorre a pie después de repatriar Aurora y conserva las obras entre visitas."""
import json

import pygame
import pytest

from juego import alianza_alienigena as AA, cenit, hogar_aurora as H, orbita, poderes_orbita as PO
from juego import recursos_infinitos as RI, senderos
from pruebas.test_comunidades import elegir, fila
from pruebas.test_historica import partida, pasado
from pruebas.test_hogar_aurora import tripulacion
from pruebas.test_orbita import telefono, visitar


ENTRADA = "Explorar Cénit"
BARRIOS = ("muelle", "jardin", "observatorio")


def _repatriar(p):
    alianza = AA.estado(p, crear=True)
    alianza["aurora"] = dict(aterrizaje=True, repatriacion=True, distritos=list(H.DISTRITOS))
    return alianza


def _entrar(robot):
    elegir(robot, ENTRADA)
    s = robot.app.pila[-1]
    assert isinstance(s, cenit.Distrito) and isinstance(s, orbita.Expedicion)
    return s


def _abrir(robot):
    p = partida(robot, trucos=False, viajeros_epocas=True)
    _repatriar(p)
    telefono(robot)
    return p, _entrar(robot)


def _viaje(s, destino):
    return "Viajar a " + s.mapas[destino]["nombre"]


def _viajar(robot, s, destino):
    visitar(robot, s, 4)
    elegir(robot, _viaje(s, destino))
    assert robot.app.pila[-1] is s and s.clave == destino and s.pos == s.puntos[0]


def _saldos(p):
    return p.j.dinero, *(RI.disponible(p, k) for k in ("agua", "materiales", "piezas"))


@pytest.mark.parametrize("era", ("presente", "1929"))
def test_sin_repatriacion_no_hay_atajo_por_el_telefono(robot, era):
    p = partida(robot)
    if era == "1929":
        pasado(p)
    a = AA.estado(p, crear=True)
    a["aurora"] = dict(aterrizaje=True, repatriacion=False, distritos=list(H.DISTRITOS))
    telefono(robot)
    assert not any(o.texto.startswith(ENTRADA) for o in p.app.pila[-1].opciones)
    assert "cenit" not in a["aurora"]


def test_de_la_liberacion_real_a_la_plaza_y_de_vuelta_a_la_nave(robot):
    p = tripulacion(robot)
    a = AA.estado(p)
    origen = p.mundo, p.pos(), p.j.veh
    plaza = p.app.pila[-1]
    assert not any(o.texto.startswith(ENTRADA) for o in plaza.opciones)
    elegir(robot, "Viajar a Aurora")
    superficie = p.app.pila[-1]
    for distrito in H.DISTRITOS:
        assert superficie.clave == distrito
        robot.tecla(pygame.K_t)
        visitar(robot, superficie, 1)
        visitar(robot, superficie, 4)
    assert H.liberada(a) and p.app.pila[-1] is plaza
    s = _entrar(robot)
    assert s.clave == BARRIOS[0] and not s.patrulla and s.d is not a["aurora"]
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is plaza and H.liberada(a)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p and (p.mundo, p.pos(), p.j.veh) == origen


def test_recorrer_los_tres_barrios_y_no_repetir_recompensas(robot, monkeypatch):
    p, s = _abrir(robot)
    alegrias = []
    monkeypatch.setattr(p, "cambiar_animo", alegrias.append)
    robot.tecla(pygame.K_h)
    assert "Narel" in robot.dicho() and "Soy piloto" in robot.dicho()
    assert tuple(s.sectores) == BARRIOS
    assert all(senderos.plano_valido(s.mapas[barrio]['filas'], 4) for barrio in BARRIOS)
    assert s.pos == s.puntos[0] and not s.d.get("obras")
    for i, barrio in enumerate(BARRIOS):
        if i:
            _viajar(robot, s, barrio)
        assert s.clave == barrio and not s.patrulla
        inicio = s.pos
        tecla = s.camino(1)[0]
        assert tecla in s.direcciones
        robot.tecla(tecla)
        assert s.pos != inicio and s.pos == dict(s.salidas(inicio))[tecla]
        antes = _saldos(p)
        visitar(robot, s, 1)
        assert s.d["obras"] == list(BARRIOS[:i + 1])
        despues = _saldos(p)
        assert despues == (antes[0], *(n + 1 for n in antes[1:]))
        robot.tecla(pygame.K_RETURN)
        assert _saldos(p) == despues and s.d["obras"] == list(BARRIOS[:i + 1])
        s.d.update(salud=11, energia=8)
        visitar(robot, s, 2)
        assert s.d["salud"] == s.d["energia"] == 100
        visitar(robot, s, 3)
        assert s.d["obras"] == s.d["cafes"] == list(BARRIOS[:i + 1])
        assert ("último barco", "flor de papel", "carta sin firma")[i] in robot.dicho()
        assert ("El niño era Samirén" in robot.dicho()) == (i == 2)
        robot.tecla(pygame.K_RETURN)
        assert alegrias == [2] * (i + 1) and len(s.d["cafes"]) == i + 1
    _viajar(robot, s, "muelle")
    robot.tecla(pygame.K_h)
    assert "Narel" in robot.dicho() and "primer barco" in robot.dicho()
    saldos = _saldos(p)
    visitar(robot, s, 1)
    assert s.d["obras"] == list(BARRIOS) and _saldos(p) == saldos


def test_puedes_viajar_antes_de_trabajar_pero_no_cobrar_fuera_de_orden(robot):
    p, s = _abrir(robot)
    saldos = _saldos(p)
    _viajar(robot, s, "observatorio")
    visitar(robot, s, 1)
    assert not s.d["obras"] and _saldos(p) == saldos and s.siguiente_obra() == "muelle"
    _viajar(robot, s, "muelle")
    visitar(robot, s, 1)
    saldos = _saldos(p)
    _viajar(robot, s, "observatorio")
    visitar(robot, s, 1)
    assert s.d["obras"] == ["muelle"] and _saldos(p) == saldos and s.siguiente_obra() == "jardin"


def test_la_tripulacion_y_el_equipo_usan_los_mandos_de_la_expedicion(robot):
    p, s = _abrir(robot)
    assert s.tripulacion.personal
    robot.tecla(pygame.K_j)
    assert any(nombre in robot.dicho() for nombre, _ in s.tripulacion.personal)
    robot.tecla(pygame.K_i)
    equipo = p.app.pila[-1]
    assert isinstance(equipo, PO.Equipo) and equipo.e is s.d
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is s
    robot.tecla(pygame.K_F1)
    assert robot.dicho() and not s.d.get("obras")


def test_guardar_y_reanudar_sin_cobrar_dos_veces(robot):
    p, s = _abrir(robot)
    visitar(robot, s, 1)
    _viajar(robot, s, "jardin")
    visitar(robot, s, 1)
    posicion, saldos = s.pos, _saldos(p)
    assert posicion != s.puntos[0]
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is not s
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    p = robot.p
    p.app.pila[:] = [p]
    telefono(robot)
    vuelta = _entrar(robot)
    assert vuelta.clave == "jardin" and vuelta.pos == posicion
    assert vuelta.d["obras"] == ["muelle", "jardin"]
    robot.tecla(pygame.K_RETURN)
    assert _saldos(p) == saldos and vuelta.d["obras"] == ["muelle", "jardin"]
    _viajar(robot, vuelta, "observatorio")
    visitar(robot, vuelta, 1)
    assert vuelta.d["obras"] == list(BARRIOS)


def test_cancelar_un_viaje_o_salir_invalida_las_ordenes_anteriores(robot):
    p, s = _abrir(robot)
    visitar(robot, s, 1)
    visitar(robot, s, 4)
    antigua = fila(p, _viaje(s, "jardin")).accion
    robot.tecla(pygame.K_ESCAPE)
    antes = s.clave, s.pos, _saldos(p)
    antigua()
    assert p.app.pila[-1] is s and (s.clave, s.pos, _saldos(p)) == antes
    robot.tecla(pygame.K_ESCAPE)
    menu = p.app.pila[-1]
    s.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0))
    assert p.app.pila[-1] is menu and (s.clave, s.pos, _saldos(p)) == antes


def test_se_revalida_la_repatriacion_antes_de_entrar(robot):
    p = partida(robot)
    alianza = _repatriar(p)
    telefono(robot)
    m = p.app.pila[-1]
    abrir = fila(p, ENTRADA).accion
    alianza["aurora"]["repatriacion"] = False
    abrir()
    assert p.app.pila[-1] is m and "cenit" not in alianza["aurora"]
