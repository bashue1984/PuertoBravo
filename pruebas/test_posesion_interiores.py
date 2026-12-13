"""Entrada, combate y salida de un cuerpo real sin prestar el perfil del alma."""
import copy

import pygame
import pytest

from juego import combate_interiores as CI, control_actor as A, control_recinto as CR
from juego import ciclo_vida as C, necesidades_npc as N, menus_juego as MJ
from juego import movimiento_modos as MM, posesion_estado as PE
from juego.entidades import Objeto
from pruebas.test_posesion_controles import _preparar, _recursos, _pulsar
from pruebas.test_combate_interiores import ocupante


def escenario(robot):
    p, q = _preparar(robot)
    l = next(l for l in p.mundo.lugares.values() if l.tipo in ("bar", "comida", "tienda"))
    q.x, q.y = l.x, l.y
    p.reloj = 12 * 60.
    assert p.sis.posesion.entrar(q)
    return p, q, l


def abrir(p, q, l):
    assert CI.entrar_poseido(p)
    s = p.app.pila[-1]
    assert isinstance(s, CI.Escena) and s.controlador() is q
    assert CR.pertenece(p, q, s) and s.gente.count(q) == 1
    return s


def test_recinto_mueve_el_cuerpo_no_el_alma_y_sale_por_la_misma_puerta(robot):
    p, q, l = escenario(robot)
    alma, recursos = (p.j.x, p.j.y, p.j.rumbo), _recursos(p)
    lugar, mundo = (q.x, q.y), p.mundo
    s = abrir(p, q, l)
    dentro = s.xy
    with s.contexto():
        assert p.mundo is s.mundo and p.pos() == dentro
        assert (p.j.x, p.j.y, p.j.rumbo) == alma, "ROOM_REAL_ACTOR"
        assert q in p.personas and q is s.controlador()
    _pulsar(p, pygame.K_UP)
    robot.frames(4, dt=.05)
    assert s.xy[1] > dentro[1]
    assert (q.x, q.y) == lugar and p.mundo is mundo
    assert (p.j.x, p.j.y, p.j.rumbo) == alma and _recursos(p) == recursos
    assert MM.dueno(p)[0] is q and MM.dueno(p)[2] is s.mundo
    robot.tecla(pygame.K_ESCAPE)
    assert p._combate_interior is None and p.app.pila[-1] is p
    assert p.sis.posesion.actor() is q and (q.x, q.y) == lugar
    assert not hasattr(q, "_interior_pos_original") and _recursos(p) == recursos


def test_puerta_cerrada_no_presta_permisos_del_espiritu(robot, monkeypatch):
    p, q, l = escenario(robot)
    antes, tiempo = (q.x, q.y), (p.dia, p.reloj)
    monkeypatch.setattr(N, "_abierto", lambda p, l: False)
    assert not CI.entrar_poseido(p)
    assert getattr(p, "_combate_interior", None) is None
    assert p.sis.posesion.actor() is q and (q.x, q.y) == antes
    assert (p.dia, p.reloj) == tiempo, "ROOM_DOOR_PERMISSION"


def test_combate_y_recogida_en_recinto_gastan_y_reciben_solo_bienes_del_cuerpo(robot, monkeypatch):
    p, q, l = escenario(robot)
    blanco = ocupante(p, l, "civil")
    blanco.salud, blanco.activo = 500., False
    s = abrir(p, q, l)
    s.posiciones[blanco] = 50., 47.
    q.tr_bolsillo["municion"] = 1
    fuente = _recursos(p)
    monkeypatch.setattr(A.random, "random", lambda: 0.)
    with s.contexto():
        p.objetivo = blanco
        assert p.atacar()
        assert q.tr_bolsillo["municion"] == 0 and 0 < blanco.salud < 500.
        obj = Objeto("dinero", "Dinero real", q.x, q.y)
        obj.valor = 19
        p.objetos.append(obj)
    efectivo = q.dinero
    robot.tecla(pygame.K_RETURN)
    assert q.dinero == efectivo + 19 and obj.recogido
    assert obj not in s.objetos and _recursos(p) == fuente


def test_cuerpo_no_mueve_ni_dispara_con_reloj_detenido(robot, monkeypatch):
    p, q, l = escenario(robot)
    blanco = ocupante(p, l, "civil")
    blanco.salud, blanco.activo = 500., False
    s = abrir(p, q, l)
    s.posiciones[blanco] = 50., 47.
    q.tr_bolsillo["municion"] = 3
    monkeypatch.setattr(p, "truco_tiempo", lambda dt: 0.)
    antes, salud, reloj = s.xy, blanco.salud, p.reloj
    with s.contexto():
        p.objetivo = blanco
    _pulsar(p, pygame.K_UP)
    _pulsar(p, pygame.K_SPACE)
    robot.frames(4, dt=.05)
    assert s.xy == antes and blanco.salud == salud
    assert q.tr_bolsillo["municion"] == 3 and p.reloj == reloj


@pytest.mark.parametrize("morir", [False, True])
def test_liberar_o_morir_dentro_cierra_contexto_y_transfiere_una_vez(robot, morir):
    p, q, l = escenario(robot)
    dinero = p.j.dinero
    propio = q.dinero
    alma = copy.deepcopy(p.j.comunidad.alma)
    s = abrir(p, q, l)
    with s.contexto():
        if morir:
            p.danar_jugador(10000., "Prueba interior")
            p.sis.posesion.vigilar()
        else:
            assert p.sis.posesion.liberar()
    assert not p.sis.posesion.activa()
    assert p._combate_interior is None and p.mundo is s.mundo.origen
    assert s.terminada and s._contexto is None and s not in p.app.pila
    assert not hasattr(q, "_interior_pos_original") and q.muerto is morir
    assert p.j.dinero == dinero + propio and q.dinero == 0
    assert p.j.comunidad.alma == alma
    assert (p.j.x, p.j.y) == (q.x, q.y) == (l.x, l.y)
    assert not p.sis.posesion.liberar() and p.j.dinero == dinero + propio


def test_guardado_nativo_reconecta_recinto_mismo_cuerpo_sin_mover_fuente(robot):
    p, q, l = escenario(robot)
    fuente = p.j.x, p.j.y, p.j.rumbo
    ident = C.cuerpo(p, q)["id"]
    s = abrir(p, q, l)
    with s.contexto():
        s.poner_pose_control(52., 49., 90.)
        assert MJ.escribir_ranura(p, "1")
    assert MJ.cargar(robot.app, "1")
    nuevo = robot.app.partida
    robot.frames(1, dt=.01)
    host = nuevo.sis.posesion.actor()
    sala = nuevo._combate_interior
    assert nuevo is not p and host is not None and host is not q
    assert C.cuerpo(nuevo, host)["id"] == ident
    assert sum(C.cuerpo(nuevo, a)["id"] == ident for a in nuevo.personas) == 1
    assert isinstance(sala, CI.Escena) and sala.controlador() is host
    assert sala.xy == (52., 49.) and sala.rumbo == 90.
    assert (nuevo.j.x, nuevo.j.y, nuevo.j.rumbo) == fuente, "ROOM_SAVE_SOURCE"
    robot.tecla(pygame.K_ESCAPE)
    assert nuevo.sis.posesion.actor() is host and nuevo._combate_interior is None
    assert MJ.escribir_ranura(nuevo, "1")
    assert MJ.cargar(robot.app, "1")
    robot.frames(1, dt=.01)
    final = robot.app.partida
    assert final.sis.posesion.activa() and getattr(final, "_combate_interior", None) is None


def test_repeticion_y_callback_no_cruzan_salida_del_recinto(robot):
    p, q, l = escenario(robot)
    s = abrir(p, q, l)
    _pulsar(p, pygame.K_UP)
    robot.frames(2, dt=.05)
    robot.tecla(pygame.K_ESCAPE)
    antes = q.x, q.y
    _pulsar(p, pygame.K_UP, repeat=True)
    robot.frames(2, dt=.05)
    assert (q.x, q.y) == antes
    with pytest.raises(RuntimeError, match="controlador"):
        with s.contexto():
            pytest.fail("Una escena cerrada no debe ejecutar su bloque")
    # Una referencia de escena caducada no puede convertirse en el alma.
    assert p.sis.posesion.liberar()
    assert not s.control_valido()
    s.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UP, mod=0))
    assert not hasattr(q, "_interior_pos_original")


def test_control_regresion_detecta_escritura_en_fuente(robot, monkeypatch):
    original = CR.Control.poner
    def roto(self, x, y, rumbo):
        original(self, x, y, rumbo)
        self.p.j.x, self.p.j.y, self.p.j.rumbo = x, y, rumbo
    monkeypatch.setattr(CR.Control, "poner", roto)
    with pytest.raises(AssertionError, match="ROOM_REAL_ACTOR"):
        test_recinto_mueve_el_cuerpo_no_el_alma_y_sale_por_la_misma_puerta(robot)


@pytest.mark.parametrize("tipo", ["casa", "sede_banda", "prision", "monumento"])
def test_propiedades_y_recintos_especiales_no_prestan_derechos(robot, tipo):
    p, q, l = escenario(robot)
    l.tipo = tipo
    l.d["edificio"] = True
    p.j.propiedades.append(l.id)
    assert not CI.abrir(p, l)
    assert getattr(p, "_combate_interior", None) is None


def test_prerrequisito_completado_por_alma_no_da_admision_al_cuerpo(robot):
    p, q, l = escenario(robot)
    l.d["requiere"] = "permiso_personal_alma"
    p.completadas.append("permiso_personal_alma")
    assert p.lugar_abierto(l)
    assert not CI.abrir(p, l)


@pytest.mark.parametrize("x,y", [(float("nan"), 49.), (-1., 49.), (101., 49.), (30., 49.)])
def test_coordenada_de_sala_invalida_no_se_fuerza_al_suelo(robot, x, y):
    p, q, l = escenario(robot)
    d = {"mapa": p.mundo.id, "lugar": l.id, "cuerpo": C.cuerpo(p, q)["id"],
         "x": x, "y": y, "rumbo": 90.}
    pose = q.x, q.y
    assert not CI.abrir(p, l, continuacion=d)
    assert getattr(p, "_combate_interior", None) is None
    assert p.sis.posesion.actor() is q and (q.x, q.y) == pose


def test_contexto_y_guardado_caducados_no_ejecutan_callbacks(robot):
    p, q, l = escenario(robot)
    s = abrir(p, q, l)
    robot.tecla(pygame.K_ESCAPE)
    antes = (p.j.x, p.j.y, q.x, q.y, p.mundo)
    llamadas = []
    assert s.activar() is False
    assert s.guardado(lambda: llamadas.append("guardado")) is None
    assert s.ejecutar(lambda: llamadas.append("accion")) is False
    with pytest.raises(RuntimeError, match="controlador"):
        with s.contexto():
            llamadas.append("contexto")
    assert llamadas == [] and (p.j.x, p.j.y, q.x, q.y, p.mundo) == antes
