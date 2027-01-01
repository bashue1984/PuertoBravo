"""La selección expresa permite afectar a una sola persona o vehículo, incluso al sanar."""
import pygame
import pytest

from juego import blancos_magia as B, estres_personas, magia as M, seleccion_robo as S
from juego.entidades import Persona
from pruebas.test_182_trucos import _enemigo, _poner
from pruebas.test_combate_interiores import abrir, ocupante, preparar
from pruebas.test_idiomas_familia_diario import _fragmento, _huecos
from pruebas.test_llamada_pasaje import _autobus
from pruebas.test_magia_mayor import _calle, _lanzar
from pruebas.test_nucleo_leal import miembro


def _civil(p, x=17):
    q = Persona("civil", x, 0, "Cliente")
    p.personas.append(q)
    return q


@pytest.mark.parametrize("origen", ("q", "tab", "b"))
def test_priman_las_tres_selecciones_sobre_el_enemigo_anterior(robot, origen):
    p = _calle(robot)
    p.objetivo = otro = _enemigo(p, 16, 0, 80)
    q = _civil(p)
    q.salud = 7
    p.j.salud = 22
    S.anotar(p, q, origen)
    _lanzar(robot, M.SUTURA)
    assert q.salud == 50 and p.j.salud == 22 and otro.salud == 80
    _lanzar(robot, M.RAYO)
    assert q.muerto and otro.salud == 80


def test_turnos_de_vehiculos_y_autoria(robot):
    p = _calle(robot)
    v = p.crear_vehiculo("sedan", 17, 0, 0, None)
    S.anotar(p, v, "tab")
    v.salud = 2
    _lanzar(robot, M.SUTURA)
    assert v.salud == v.salud_max
    assert B.golpear(p, v, 1) and p._t_ultimo_ataque == p.t
    assert v.salud < v.salud_max and v._rn_causa_jugador
    v.modelo = dict(v.modelo, blindaje_fs=5)
    _lanzar(robot, M.RAYO)
    assert v.salud <= 0 and v._rn_causa_jugador


def test_no_golpea_al_vehiculo_propio_ni_al_que_protege_al_nucleo(robot):
    p = _calle(robot)
    q = miembro(p)
    v = p.crear_vehiculo("sedan", 17, 0, 0, None)
    S.anotar(p, v, "q")
    p.j.veh = v
    assert not B.golpear(p, v, 15)
    p.j.veh = None
    v.pasajeros = [q]
    assert not B.golpear(p, v, 15)
    assert v.salud == v.salud_max


def test_no_hay_sustitucion_automatica_ni_gasto_por_seleccion_caducada(robot):
    p = _calle(robot)
    p.objetivo = otro = _enemigo(p, 17, 0, 100)
    q = _civil(p)
    S.anotar(p, q, "tab")
    p.personas.remove(q)
    copia = _civil(p)
    p.j.salud = 24
    for k in (M.SUTURA, M.CIRCULO, M.RAYO, M.CATACLISMO):
        _lanzar(robot, k)
    assert p.j.foco == 100 and p.j.salud == 24 and otro.salud == 100 and copia.salud == 50
    p.personas.append(q)
    S.invalidar(p)
    assert B.objetivo(p, 100, ofensivo=True) is None


def test_radio_desde_el_vehiculo_sin_incluir_otros_civiles(robot):
    p = _calle(robot)
    v = p.crear_vehiculo("sedan", 17, 0, 0, None)
    p.objetivo = q = _civil(p)
    r = _enemigo(p, 18, 0, 50)
    S.anotar(p, v, "b")
    _lanzar(robot, M.CATACLISMO)
    assert v.salud <= 0 and r.muerto and q.salud == 50


def test_aliados_del_circulo_se_eligen_desde_el_blanco_y_no_desde_el_jugador(robot):
    p = _calle(robot)
    q = _civil(p, 39)
    cerca = Persona("aliado", 40, 0)
    origen = Persona("aliado", 16, 0)
    p.personas.extend((cerca, origen))
    p.j.salud = origen.salud = cerca.salud = q.salud = 5
    p.cfg["pacifismo"] = True
    S.anotar(p, q, "tab")
    assert not B.golpear(p, q, 500)
    _lanzar(robot, M.CIRCULO)
    assert cerca.salud > 5 and q.salud == 50 and origen.salud == p.j.salud == 5


def test_no_burla_la_proteccion_de_la_mision_ni_de_menores(robot):
    p = _calle(robot)
    q = _civil(p)
    S.anotar(p, q, "q")
    q.tag = "mision"
    assert not B.golpear(p, q, 15)
    q.tag, q.edad = None, 17
    assert not B.golpear(p, q, 15)
    q.edad = 23
    p.mision = {"def": {"solo_punos": True}}
    assert not B.golpear(p, q, 15)


def test_alcance_de_mapa_no_extiende_el_blanco_a_otro_mapa(robot):
    p = _calle(robot)
    q = _civil(p, 100)
    S.anotar(p, q, "b")
    assert B.objetivo(p, 1, ofensivo=True) is None
    _poner(p, "alcance_mapa")
    assert B.objetivo(p, 1, ofensivo=True) is q
    q.mapa = "otro"
    assert B.objetivo(p, 1, ofensivo=True) is None


def test_cura_y_rayo_con_tecla_real_en_interior(robot):
    p, l = preparar(robot)
    _poner(p, "todos_hechizos", "legado_epocas")
    q = ocupante(p, l, "civil")
    q.salud_max, q.salud = 100, 18
    calle = _enemigo(p, l.x, l.y, 50)
    sala = abrir(p, l)
    sala.posiciones[q] = 50, 48
    with sala.contexto():
        S.anotar(p, q, "tab")
    _lanzar(robot, M.SUTURA)
    assert q.salud == 100
    _lanzar(robot, M.RAYO)
    assert q.muerto and calle.salud == 50


def test_asalto_del_nucleo_sin_dano_ni_colaterales_y_sutura_mental(robot):
    p = _calle(robot)
    p.cfg["entrenamiento_nucleo"] = True
    q = miembro(p)
    enemigo = _enemigo(p, 18, 0, 100)
    p._t_ultimo_ataque = -999
    S.anotar(p, q, "b")
    _lanzar(robot, M.CATACLISMO)
    r = p.sis.nucleo.asalto
    assert r.pareja == (p.j, q) and 0 < r.puntos[1] < 100
    assert enemigo.salud == 100 and q.salud == 50 and p._t_ultimo_ataque == -999
    puntos = r.puntos[:]
    estres_personas.estado(p, q)["estres"] = 82.
    _lanzar(robot, M.SUTURA)
    assert estres_personas.estado(p, q)["estres"] == 0 and r.puntos == puntos
    p.cfg["entrenamiento_nucleo"] = False
    assert not B.golpear(p, q, 50)


@pytest.mark.parametrize("hechizo", (M.SUTURA, M.CIRCULO))
def test_es_un_espectaculo_solo_si_no_hay_malestar(robot, monkeypatch, hechizo):
    p = _calle(robot)
    q = miembro(p)
    S.anotar(p, q, "tab")
    publico = _civil(p)
    avisos = []
    monkeypatch.setattr(p, "decir", lambda texto, *a, **kw: avisos.append(texto))
    _lanzar(robot, hechizo)
    assert q.salud == publico.salud == 50 and p.j.foco < 100 and p.j.t_ataque > 0
    assert any("figuras de luz" in t and publico.nombre in t for t in avisos)


def test_circulo_cuida_al_nucleo_cercano_antes_del_espectaculo(robot, monkeypatch):
    p = _calle(robot)
    centro = miembro(p, nombre="Centro")
    q = miembro(p, nombre="Cerca")
    lejos = miembro(p, nombre="Lejos")
    lejos.x = 200
    q.salud = lejos.salud = 8
    estres_personas.estado(p, q)["estres"] = 90.
    aliado = Persona("aliado", 16, 0)
    aliado.salud = 12
    p.personas.append(aliado)
    S.anotar(p, centro, "tab")
    monkeypatch.setattr("juego.espectaculo_magia.actuar", lambda *a: pytest.fail("Aún hay heridas"))
    _lanzar(robot, M.CIRCULO)
    assert q.salud == 50 and lejos.salud == 8 and aliado.salud > 12
    assert estres_personas.estado(p, q)["estres"] == 0


def test_sutura_en_el_pasaje_real_del_autobus(robot):
    p, s, q = _autobus(robot)
    p.cfg["permitir_trucos"] = True
    _poner(p, "todos_hechizos", "legado_epocas")
    q.salud_max, q.salud = 85, 3
    with s.contexto():
        S.anotar(p, q, "b")
        p.elegir_arma(M.SUTURA)
        assert p.j.arma == M.SUTURA
    robot.tecla(pygame.K_SPACE)
    assert q.salud == 85 and p.j.foco < 100


def test_las_siete_traducciones_de_los_blancos():
    referencia = _fragmento("en", "blancos_magia")
    for idioma in ("de", "en", "pl", "pt", "ru", "vi", "zh"):
        datos = _fragmento(idioma, "blancos_magia")
        assert datos.keys() == referencia.keys()
        assert all(t.strip() and _huecos(k) == _huecos(t) for k, t in datos.items())
