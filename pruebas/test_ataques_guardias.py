"""Los vigilantes persiguen en el plano y usan la misma dificultad que la policía."""
import copy
import math
import random

from juego import trucos_conflictos
from juego.entidades import Persona
from pruebas.test_poblacion_prision import entrar_modulo, guardias


def _enfrentamiento(robot):
    p, s = entrar_modulo(robot)
    p.j.estrellas = 0
    p.cfg["invulnerable"] = False
    p.cfg["pacifismo"] = False
    p.cfg["permitir_trucos"] = False
    s.ronda = False
    g = guardias(s)[0]
    g.tipo, g.estado = "enemigo", "ataca"
    g.hostil = g.activo = g.provocado = True
    g.t_disparo = 0.
    s.xy, s.posiciones[g] = (50., 42.), (50., 52.)
    return p, s, g


def test_con_cualquier_grado_y_sin_estrellas_solo_el_guardia_recibe_los_ajustes(robot):
    p, s, g = _enfrentamiento(robot)
    agente = Persona("policia", 0., 0.)
    civil = next(q for q in s.gente if not q.prision_guardia)
    d = p.sis.policia_dureza
    for estrellas in (0, 5):
        p.j.estrellas = estrellas
        for grado in ("suave", "normal", "dura", "implacable"):
            p.cfg["policia_dureza"] = grado
            for ajuste in (d.punteria, d.dano, d.cadencia, d.caida):
                assert ajuste(g) == ajuste(agente)
            assert d.tope(1., g) == d.tope(1., agente)
            assert d.dano(civil) == d.punteria(civil) == d.cadencia(civil) == 1.


def test_disparo_real_y_persecucion_con_la_ronda_apagada(robot, monkeypatch):
    p, s, g = _enfrentamiento(robot)
    assert g.arma == "pistola"
    monkeypatch.setattr(random, "random", lambda: 0.)
    monkeypatch.setattr(random, "uniform", lambda a, b: (a + b) / 2)
    monkeypatch.setattr(p.sis.heridas, "al_herido", lambda *a, **k: 0.)
    impactos = []
    for grado in ("normal", "implacable"):
        p.cfg["policia_dureza"] = grado
        salud, distancia = p.j.salud, math.dist(s.posiciones[g], s.xy)
        g.t_disparo = 0.
        robot.frames(1)
        assert math.dist(s.posiciones[g], s.xy) < distancia
        assert p.j.salud < salud and g.t_disparo > 0.
        impactos.append((salud - p.j.salud, g.t_disparo))
    assert impactos[1][0] > impactos[0][0]
    assert impactos[1][1] < impactos[0][1]


def test_el_guardia_rodea_el_muro_en_vez_de_disparar_a_traves(robot, monkeypatch):
    p, s, g = _enfrentamiento(robot)
    s.xy, s.posiciones[g] = (43., 60.), (43., 52.)
    monkeypatch.setattr(random, "random", lambda: 0.)
    salud = p.j.salud
    # Puede subir dos metros hasta el muro antes de girar hacia la puerta.
    robot.frames(25, dt=.05)
    assert s.posiciones[g][0] > 43. and p.j.salud == salud
    for _ in range(150):
        robot.frames(1, dt=.05)
        assert s.mundo.transitable(*s.posiciones[g])
        if p.j.salud < salud:
            break
    assert p.j.salud < salud


def test_un_guardia_desarmado_no_recupera_el_arma_al_cargar(robot):
    p, s, g = _enfrentamiento(robot)
    assert g.arma == "pistola"
    g.arma = None
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    nuevo = next(q for q in guardias(robot.p.app.pila[-1]) if q.prision_id == g.prision_id)
    assert nuevo.arma is None


def test_guardia_no_se_desvia_hacia_otro_agente_ni_ataca_dormido(robot):
    p, s, g = _enfrentamiento(robot)
    p.cfg["permitir_trucos"] = True
    p.truco_alternar("enemigos_priorizan_policia")
    assert p.truco("enemigos_priorizan_policia") and not p.truco("proteger_presos")
    with s.contexto():
        p.personas.append(Persona("policia", g.x, g.y))
        assert trucos_conflictos.objetivo(p, g) is None
    g.dormido = True
    pos, salud = s.posiciones[g], p.j.salud
    robot.frames(5)
    assert s.posiciones[g] == pos and p.j.salud == salud and g.t_disparo == 0.


def test_el_disparo_va_al_jugador_aunque_haya_aliados_y_se_respeta_la_invulnerabilidad(robot, monkeypatch):
    p, s, g = _enfrentamiento(robot)
    p.cfg["banda_heridos"] = "realista"
    p.cfg["invulnerable"] = True
    p.cfg["policia_dureza"] = "implacable"
    monkeypatch.setattr(random, "random", lambda: 0.)
    salud = p.j.salud
    with s.contexto():
        aliado = Persona("aliado", g.x + 1, g.y)
        p.personas.append(aliado)
        antes = aliado.salud
        assert not p.sis.heridos.disparo_a_los_tuyos(g, p.armas_d[g.arma], 10., 30.)
        assert aliado.salud == antes
    robot.frames(1)
    assert g.t_disparo > 0. and p.j.salud == salud


def test_los_guardias_neutrales_no_son_policias_de_la_calle(robot):
    p, s = entrar_modulo(robot)
    p.cfg["policia_dureza"] = "implacable"
    p.j.estrellas = 5
    gente = {q: q.salud for q in s.gente}
    salud = p.j.salud
    robot.frames(30, dt=.05)
    assert all(not q.hostil and q.tipo == "civil" for q in guardias(s))
    assert p.j.salud == salud and all(q.salud == anterior for q, anterior in gente.items())
