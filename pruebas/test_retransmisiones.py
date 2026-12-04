"""Móvil y televisor: simulación real, controles, informes, sonido y persistencia."""
from types import SimpleNamespace

import pygame
import pytest

from juego import cifrado, menus_juego, retransmisiones as R, trucos_conflictos as C
from juego.entidades import Persona


def partida(robot, activar=True):
    p = robot.nueva_partida()
    p.cfg["permitir_trucos"] = True
    for k in ("sucesos", "patrullas_calle", "ambulancias"):
        p.cfg[k] = False
    p.cfg["charla_peatones"] = "nada"
    p.personas = []
    p.t_evento = p.t_poblar = 1e9
    if activar:
        p.truco_alternar("directos_portatiles")
    return p


def elegir(robot, nombre):
    menu = robot.app.pila[-1]
    menu.i = next(i for i, o in enumerate(menu.opciones) if o.texto == nombre)
    robot.tecla(pygame.K_RETURN)


def test_directos_opcion_local_equipo_unico_y_guardado_real(robot, tmp_path):
    p = partida(robot, False)
    assert not R.opciones_movil(p) and not R.opciones_inventario(p)
    p.truco_alternar("directos_portatiles")
    for _ in range(3):
        assert R.opciones_movil(p) and R.opciones_inventario(p)
    assert p.j.objetos[R.TELEVISOR] == 1
    p.truco_alternar("directos_portatiles")
    archivo = tmp_path / "televisor.pbs"
    cifrado.escribir_json(str(archivo), p.a_dict(), cifrado=True)
    p.cargar_dict(cifrado.leer_json(str(archivo)))
    assert p.j.objetos[R.TELEVISOR] == 1 and not p.truco("directos_portatiles")
    R.abrir(p, "TV")
    assert not isinstance(p.app.pila[-1], R.Directo)
    p.truco_alternar("directos_portatiles")
    for modo in ("pendiente", "servidor", "amigos", "maestro"):
        p.app.enlace = object() if modo == "pendiente" else None
        p.en_servidor = modo == "servidor"
        p.red = SimpleNamespace(conectado=True) if modo == "amigos" else None
        p.cfg["permitir_trucos"] = modo != "maestro"
        assert not R.activo(p)
    p.app.enlace, p.en_servidor, p.red = None, False, None
    p.cfg["permitir_trucos"] = True
    assert R.activo(p) and p.j.objetos[R.TELEVISOR] == 1


def test_directos_movil_inventario_y_regreso_accesibles(robot):
    p = partida(robot)
    menus_juego.movil(p)
    movil = p.app.pila[-1]
    elegir(robot, "Televisión y radio en directo")
    seleccion = p.app.pila[-1]
    elegir(robot, "Radio en directo en el móvil")
    assert isinstance(p.app.pila[-1], R.Directo)
    robot.tecla(pygame.K_F1)
    assert "mundo sigue funcionando" in robot.dicho()
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is seleccion and not p.app.teclas
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is movil
    elegir(robot, "Inventario")
    elegir(robot, "Radio y televisión")
    inventario = p.app.pila[-1]
    elegir(robot, "Televisor portátil")
    assert isinstance(p.app.pila[-1], R.Directo)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is inventario


@pytest.mark.parametrize("vehiculo", (False, True))
def test_directo_avanza_mundo_una_vez_sin_mover_ni_disparar_con_teclas_de_menu(robot, vehiculo):
    p = partida(robot)
    if vehiculo:
        modelo = next(k for k, m in p.modelos.items() if not m.get("barco") and not m.get("vuela") and m.get("motor") == "motor_coche")
        v = p.crear_vehiculo(modelo, p.j.x, p.j.y, 0, None)
        p._subir(v, False, callar=True)
        v.vel = 0
    else:
        v = None
    R.abrir(p, "TV")
    xy, tiempo, reloj = p.pos(), p.t, p.reloj
    robot.frames(10, mantener=(pygame.K_UP, pygame.K_SPACE, pygame.K_LCTRL), dt=.03)
    assert p.t == pytest.approx(tiempo + .3)
    assert p.reloj == pytest.approx(reloj + .15)
    assert p.pos() == pytest.approx(xy) and p.j.veh is v
    assert not p.app.teclas


def test_directo_reloj_cero_pausa_npc_no_inventa_informes_ni_sonido(robot):
    p = partida(robot)
    p.truco_alternar("velocidad_mundo")
    p.tru()["velocidad"] = 0
    q = Persona("civil", p.j.x + 10, p.j.y + 10, "Testigo")
    p.personas.append(q)
    R.abrir(p, "Radio")
    directo, antes = p.app.pila[-1], (p.t, p.reloj, q.x, q.y)
    robot.frames(20)
    R.emitir(p, "No debe emitirse", "disparo_pistola")
    assert (p.t, p.reloj, q.x, q.y) == antes
    assert not directo.canales and not directo.pendientes
    assert "Mundo parado" in directo.texto()


def test_directo_no_frena_ni_aparca_un_vehiculo_que_ya_se_movia(robot):
    p = partida(robot)
    v = p.crear_vehiculo("sedan", p.j.x, p.j.y, 0, None)
    p._subir(v, False, callar=True)
    v.vel = 4
    p.gps = None
    p.cfg["conduccion"] = "libre"
    R.abrir(p, "TV")
    antes = p.pos()
    robot.frames(3, dt=.03)
    assert p.j.veh is v and 0 < v.vel < 4 and p.pos() != antes
    assert not p._directo_portatil


def test_directo_tiro_real_dana_y_se_oye_sin_repetir_informes(robot, monkeypatch):
    p = partida(robot)
    p.truco_alternar("enemigos_priorizan_policia")
    q = Persona("enemigo", p.j.x + 150, p.j.y, "Tirador real")
    e = Persona("policia", q.x + 2, q.y, "Patrulla real")
    q.arma, q.t_disparo = "pistola", 0
    p.personas = [q, e]
    # Una noticia antigua no dispara el audio ni se anuncia como presente.
    C._registrar(p, "tiroteo", "INFORME ANTIGUO", q.x, q.y, [q.nombre])
    R.abrir(p, "TV")
    directo, salud = p.app.pila[-1], e.salud
    assert not directo.canales and not directo.pendientes
    monkeypatch.setattr(C.random, "random", lambda: 0)
    robot.frames(1, dt=.03)  # App -> Directo -> Partida -> IA -> ataque real.
    assert e.salud < salud
    assert directo.canales and directo.canales[-1].nombre == p.armas_d[q.arma]["sonido"]
    assert any(q.nombre in x["texto"] for x in R.actuales(p))
    canales = list(directo.canales)
    robot.tecla(pygame.K_h)
    assert "Informes anteriores" in robot.dicho() and "INFORME ANTIGUO" in robot.dicho()
    assert directo.canales == canales
    p.herir_por_otro(e, e.salud + 1, q)
    assert e.muerto and not any(q.nombre in x["texto"] for x in R.actuales(p))
    assert any(x.get("tipo") == "baja" for x in R.informes(p))
    robot.tecla(pygame.K_ESCAPE)
    assert all(not c.activo for c in canales)


@pytest.mark.parametrize("cambio", ("mapa", "apagado", "muerte", "red"))
def test_directo_limpia_audio_y_controles_al_perder_contexto(robot, cambio):
    p = partida(robot)
    R.abrir(p, "TV")
    directo = p.app.pila[-1]
    R.emitir(p, "Tiro real", "disparo_pistola")
    canales = list(directo.canales)
    assert canales
    if cambio == "mapa":
        p.cambiar_mapa("mar", 1200, 800)
    elif cambio == "apagado":
        p.truco_alternar("directos_portatiles")
    elif cambio == "muerte":
        p.j.salud = 0
    else:
        p.app.enlace = object()
    p.app.teclas.add(pygame.K_UP)
    robot.frames(1)
    assert directo not in p.app.pila and all(not c.activo for c in canales)
    assert not p.app.teclas
    p.app.enlace = None
