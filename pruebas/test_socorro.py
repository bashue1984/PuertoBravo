"""La ayuda se atribuye a quien la prestó. Un aviso no es una denuncia."""
import json

import pygame
import pytest

from juego import alianza_alienigena as AA, emisiones_alienigenas as radio, menus_juego
from juego import socorro_aurora as A, socorro_vial as V, equipo_especial as E
from juego import denuncias_npc as D, traje_sigilo_estado as TS
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _elegir
from pruebas.test_alianza_alienigena import _a_pie


def preparar(robot):
    p = _partida(robot, trucos=False)
    p.cfg["recados_vecinos"] = "a_menudo"
    p.t_policia = 1e9
    p.mision = p.trabajo = None
    assert p.sis.socorro.calle()
    return p, p.sis.socorro


def _veh(p):
    v = p.crear_vehiculo("sedan", *p.pos(), 0, None)
    p._subir(v, False, callar=True)
    return v


def _averia(p):
    v = p.crear_vehiculo("sedan", p.pos()[0], p.pos()[1]+3, 0, "trafico")
    v.pinchada = True
    return v


def _vecino(p, dx=2):
    q = Persona("civil", p.pos()[0]+dx, p.pos()[1], "Dani")
    p.personas.append(q)
    return q


def test_rescate_sin_nucleo_averia_espera_traslado_unico(robot):
    p, s = preparar(robot)
    _a_pie(p)
    assert AA.rescatar(p, "mirador_puerto")
    v = _veh(p)
    v.motor_roto = True
    s.tiempo(1, 1.)
    f = A.llamada(s)
    assert f and "Iriax" in A.nombre(s, f)
    assert not AA.estado(p)["miembros"]
    x = p.pos()
    assert A.responder(s, f, "esperar")
    assert f["espera"] and x == p.pos()
    assert A.responder(s, f, "rechazar")
    assert x == p.pos() and AA.estado(p)["confianza"] == 50
    s.tiempo(1, 1.)
    assert not A.llamada(s)
    v.motor_roto = False
    s.tiempo(1, 1.)
    v.motor_roto = True
    s.tiempo(1, 1.)
    f = A.llamada(s)
    assert f and A.responder(s, f, "gps") and p.gps and x == p.pos()
    p.mision = {"id": "ocupado"}
    assert "seguro" in A.responder(s, f, "taller") and p.pos() == x
    p.mision = None
    l = A.destino(s)
    assert "Iriax" in A.responder(s, f, "taller")
    assert v is p.j.veh and v.dist(l.x, l.y) < 12 and not A.responder(s, f, "hospital")
    assert not A.pendiente(s) and not AA.estado(p)["miembros"]


def test_choque_fisico_y_acuerdo_no_se_repiten(robot):
    p, s = preparar(robot)
    v = _veh(p)
    o = p.crear_vehiculo("sedan", v.x, v.y+2, 0, "trafico")
    p.j.dinero = 100
    v.vel = 5.
    p._choques_jugador(v)
    r = s.estado()["roce"]
    assert r["importe"] == 30
    assert V.resolver(s, r, "pagar") and p.j.dinero == 70
    assert not V.resolver(s, r, "pagar") and p.j.dinero == 70
    o.x += 60
    s.tiempo(1, 1.)
    o.x -= 60
    s.tiempo(1, 1.)
    assert s.estado()["recuerdos"][r["vecino"]]["saludo"]
    s.golpe(v, o, 3)
    assert "roce" not in s.estado()
    otro = p.crear_vehiculo("sedan", v.x+2, v.y, 0, "trafico")
    s.golpe(v, otro, 17)
    assert "roce" not in s.estado()


def test_testigo_sin_identidad_y_rectificacion_en_radio(robot):
    p, s = preparar(robot)
    v = _veh(p)
    o = p.crear_vehiculo("sedan", v.x, v.y+2, 0, "trafico")
    q = _vecino(p)
    puntos = p.j.puntos_busqueda
    E.estado(p.j)[TS.ID] = {"puesto": True, "minutos": 30}
    s.golpe(v, o, 7)
    assert "sin identificar" in s.ultimo() and "roce" not in s.estado()
    E.estado(p.j).pop(TS.ID)
    p._directo_portatil = True
    s.golpe(v, o, 7)
    assert "sin identificar" in s.ultimo()
    p._directo_portatil = False
    p.cfg["mascaras"] = "normal"
    p.j.mascaras.tienes["pasamontanas"] = 10
    p.j.mascaras.puesta = "pasamontanas"
    s.golpe(v, o, 7)
    assert "Descripción parcial" in s.ultimo()
    p.j.mascaras.puesta = None
    s.golpe(v, o, 7)
    assert p.j.nombre in s.ultimo() and p.j.puntos_busqueda == puntos
    c = D.inventar(p, q)
    assert "investiga" in s.ultimo()
    c["hora"] -= 200
    D.paso(p, .1)
    assert "Rectificación" in radio.programa(p, False, 2) and p.j.puntos_busqueda == puntos


def test_relevo_conserva_el_trabajo_hecho_y_sin_botin(robot):
    p, s = preparar(robot)
    _averia(p)
    q = _vecino(p)
    s.tiempo(1, 1.)
    r = s.estado()["encargo"]
    dinero = p.j.dinero
    assert V.prestar(s, r, "aceptar")
    l = p.lugares[r["lugar"]]
    p.teletransportar(l.x, l.y)
    assert V.prestar(s, r, "entregar") and r["hechos"] == 1
    assert V.prestar(s, r, "relevo") and r["civil"] == E.fuente_id(q)
    assert not V.prestar(s, r, "aceptar")
    q.muerto = True
    s.tiempo(1, 1.)
    assert r["hechos"] == 1 and not r["civil"]
    for _ in range(13):
        s.tiempo(1, 1.)
    assert "encargo" not in s.estado() and r["hechos"] == 3 and p.j.dinero == dinero


def test_pago_unico_y_turno_persistentes(robot):
    p, s = preparar(robot)
    v = _averia(p)
    s.tiempo(1, 1.)
    r = s.estado()["encargo"]
    assert V.prestar(s, r, "aceptar")
    l = p.lugares[r["lugar"]]
    p.teletransportar(l.x, l.y)
    dinero = p.j.dinero
    for _ in range(3):
        assert V.prestar(s, r, "entregar")
    assert p.j.dinero == dinero + 45 and not V.prestar(s, r, "entregar")
    assert V.identidad(v) in s.estado()["atendidos"]
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    n = len(p.rcd()["ofertas"])
    for _ in range(12):
        p.sis.socorro.tiempo(1, 1.)
    assert len(p.rcd()["ofertas"]) == n + 1 and p.j.dinero == dinero + 45


def test_trafico_distribuye_tareas_ambulancia_y_despeje(robot):
    p, s = preparar(robot)
    v = _averia(p)
    v._rv_servicio, v.rv_asistencia = "rueda", 30.
    coches = [p.crear_vehiculo("sedan", v.x, v.y-dist, 0, "trafico") for dist in (7, 14, 21)]
    s.tiempo(1, 1.)
    assert [s.ayuda(o) for o in coches] == ["aviso", "desvio", "ayuda"]
    assert v.rv_asistencia <= 8
    p.crear_vehiculo("ambulancia", v.x, v.y-23, 0, "ambulancia")
    s.tiempo(1, 1.)
    assert all(s.ayuda(o) == "apartarse" for o in coches)
    v.pinchada, v._rv_servicio = False, None
    s.tiempo(1, 1.)
    assert not s.roles and "despejada" in s.ultimo()


def test_senal_telefono_retorno_seguro_y_desactivar(robot):
    p, s = preparar(robot)
    x, dia, reloj = p.pos(), p.dia, p.reloj
    menus_juego.movil(p)
    _elegir(robot, "Ayuda vecinal")
    robot.tecla(pygame.K_F1)
    assert "pulsos" in robot.dicho()
    _elegir(robot, "Seguir la señal")
    r = s.estado()["senal"]
    assert p.gps and r["origen"] == list(x)
    p.teletransportar(*[z+20 for z in x])
    p.mision = {"id": "ocupado"}
    assert "seguro" in A.terminar(s, r, True) and p.pos() != x
    p.mision = None
    _elegir(robot, "Regresar al punto")
    assert p.pos() == x and p.dia == dia and p.reloj == reloj
    _elegir(robot, "Pausar la ayuda")
    assert not s.activo()
    _elegir(robot, "Activar la ayuda")
    assert s.activo()
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1].titulo != "Ayuda vecinal"


@pytest.mark.parametrize("con_civil", (True, False))
def test_explorador_sin_teletransporte_ni_recompensa_ajena(robot, con_civil):
    p, s = preparar(robot)
    antes = p.pos()
    l = A.objetivo(s)
    if con_civil:
        q = _vecino(p)
    assert A.buscar(s, l, "explorar")
    for _ in range(13):
        s.tiempo(1, 1.)
    assert "senal" not in s.estado() and antes == p.pos()
    if con_civil:
        assert s.datos()["favores"][l.id]["a"] == E.fuente_id(q)
        assert not A.pendiente(s) and AA.estado(p)["confianza"] == 0
        assert "confirma" in s.ultimo()
    else:
        assert "no ha podido" in s.ultimo()


def test_paso_granja_de_villaseca_y_silencio(robot, monkeypatch):
    p, s = preparar(robot)
    lugar = p.lugares["vs_cooperativa"]
    p.cambiar_mapa(lugar.mapa, lugar.x, lugar.y)
    p.j.x, p.j.y = lugar.x, lugar.y
    p.vehiculos = []
    v = _averia(p)
    o = p.crear_vehiculo("sedan", v.x, v.y-10, 0, "trafico")
    s.datos(True)["voz"] = False
    avisos = []
    monkeypatch.setattr(p, "son", lambda *a, **kw: avisos.append(a))
    s.tiempo(1, 1.)
    cola = s.estado()["cola"]
    assert not avisos and cola["animal"] and s.ayuda(o) == "distancia"
    assert "granjero" in V.despejar(s, cola)
    assert not V.despejar(s, cola)
    s.tiempo(1, 1.)
    assert s.ayuda(o) == "aviso" and not avisos


def test_pulsos_se_detienen_con_el_reloj_y_en_el_menu(robot, monkeypatch):
    p, s = preparar(robot)
    l = A.objetivo(s)
    assert A.buscar(s, l, "seguir")
    pulsos = []
    monkeypatch.setattr(p, "son", lambda *a, **kw: pulsos.append(kw.get("xy")))
    s.tiempo(0, 0.)
    assert not pulsos
    s.tiempo(1, 1.)
    assert len(pulsos) == 1 and pulsos[0]
    menus_juego.movil(p)
    pulsos.clear()
    s.tiempo(1, 1.)
    assert not pulsos
