"""Ayudar a llegar al baño no es una cita ni un uso del baño del jugador."""
import pygame
import pytest

from juego import ayuda_bano, ciclo_vida, necesidades_npc as N, servicios_calle
from pruebas.test_180_vehiculos import _coche
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_182_trucos import _poner
from pruebas.test_espera_prision import activar
from pruebas.test_hablar_vehiculos import _subir
from pruebas.test_necesidades_npc import _persona
from pruebas.test_poblacion_prision import entrar_modulo, guardias
from pruebas.test_servicios_calle import _mundo


def _calle(robot):
    p = _mundo(robot)
    l = servicios_calle.cerca(p)
    p.j.x, p.j.y = l.x, l.y
    return p


def _pedir(p, nombre, ganas):
    q = _persona(p)
    q.nombre, q.ganas_bano = nombre, ganas
    return q


def _abrir(robot):
    robot.tecla(pygame.K_i)
    _elegir(robot, "Baños")
    _elegir(robot, "Peticiones de ayuda")
    return robot.app.pila[-1]


def _jugador(p):
    return p.j.bano.ganas, p.j.dinero, p.j.estrellas, p.j.stats.get("banos", 0)


def test_dos_personas_piden_ayuda_sin_duplicar_avisos(robot, monkeypatch):
    p = _calle(robot)
    a, b = _pedir(p, "María", 0), _pedir(p, "Eva", 0)
    avisos = []
    monkeypatch.setattr(p, "decir", lambda t, *args, **kw: avisos.append(t))
    N.avanzar(p, 306)
    assert a.ganas_bano == b.ganas_bano == pytest.approx(51)
    assert any("2 personas piden ayuda" in t for t in avisos)
    p._t_audio += 60
    N.avanzar(p, 1)
    assert sum("piden ayuda" in t for t in avisos) == 1
    a.necesidades_npc = {"fase": "camino", "necesidad": "ganas_bano"}
    b.necesidades_npc = {"fase": "camino", "necesidad": "hambre"}
    _abrir(robot)
    _elegir(robot, "Ayudar a todos")
    assert a.ganas_bano == b.ganas_bano == 0
    assert a.necesidades_npc == {} and b.necesidades_npc["necesidad"] == "hambre"


def test_vera_con_horario_tiene_necesidades_aunque_falte_el_peaton(robot):
    from pruebas.test_encuentros_bano import _taberna, VERA
    p, l = _taberna(robot)
    activar(p, 0)
    c = ciclo_vida.social(p, VERA)["cuerpo"]
    assert not c.get("ganas_bano")
    N.avanzar(p, 306)
    assert c["ganas_bano"] == pytest.approx(51)
    N.avanzar(p, 0)
    assert c["ganas_bano"] == pytest.approx(51)
    _elegir(robot, "Peticiones de ayuda")
    _elegir(robot, "Vera")
    assert c["ganas_bano"] == p.j.bano.ganas == 0
    assert p._local is l


def test_lejos_solo_marca_gps_y_revalida(robot):
    p = _calle(robot)
    q = _pedir(p, "Alba", 59)
    q.x += 40
    _abrir(robot)
    _elegir(robot, "Marcar a Alba")
    assert p.gps["sigue"] is q and q.ganas_bano == 59
    q.x -= 40
    p.app.pila[-1].refrescar(False)
    _elegir(robot, "Alba")
    assert q.ganas_bano == 0


def test_el_paseo_crea_necesidades_variadas_y_conserva_las_atendidas(robot, monkeypatch):
    from juego import calle
    p = _calle(robot)
    monkeypatch.setattr(calle, "aj", lambda k: 100)
    parejas = []
    for i in range(40):
        q = _persona(p)
        q.bloque, q.u = (1, 1), i
        otra = p.pareja_de_paseo(q)
        if otra:
            parejas.append((q, otra))
    assert any(a.ganas_bano >= 50 and b.ganas_bano >= 50 for a, b in parejas)
    q = parejas[0][0]
    ayuda_bano.aliviar(p, q)
    N._preparar(p, q)
    assert q.ganas_bano == 0


def test_ayuda_individual_con_truco_personal_y_sin_contenido_adulto(robot):
    p = _calle(robot)
    p.cfg["adultos"] = False
    _poner(p, "sin_bano")
    a, b = _pedir(p, "Nuria", 50), _pedir(p, "Hugo", 91)
    c = _pedir(p, "María", 49)
    antes = _jugador(p)
    m = _abrir(robot)
    assert any(t.startswith("Ayudar a todos") for t in _textos(robot))
    assert not any(t.startswith(c.nombre) for t in _textos(robot))
    _elegir(robot, a.nombre)
    assert robot.app.pila[-1] is m
    assert not any(t.startswith((a.nombre, "Ayudar a todos")) for t in _textos(robot))
    assert (a.ganas_bano, b.ganas_bano, c.ganas_bano) == (0, 91, 49)
    _elegir(robot, b.nombre)
    assert not b.ganas_bano and _jugador(p) == antes
    robot.tecla(pygame.K_ESCAPE)
    assert robot.app.pila[-1].titulo == "Baños"


def test_ayuda_al_grupo_revalida_quien_sigue_aqui(robot):
    p = _calle(robot)
    p.j.bano.ganas, p.j.estrellas = 73, 4
    a, b = _pedir(p, "Alba", 60), _pedir(p, "Paz", 71)
    c, d = _pedir(p, "Javier", 90), _pedir(p, "Iván", 56)
    antes = _jugador(p)
    m = _abrir(robot)
    c.muerto = True
    d.x += 500
    _elegir(robot, "Ayudar a todos")
    assert robot.app.pila[-1] is m
    assert (a.ganas_bano, b.ganas_bano, c.ganas_bano, d.ganas_bano) == (0, 0, 90, 56)
    assert not any(t.startswith(("Ayudar a todos", a.nombre, b.nombre)) for t in _textos(robot))
    assert _jugador(p) == antes


@pytest.mark.parametrize("cambio", ["sustitucion", "menu_cerrado"])
def test_una_opcion_antigua_no_atiende_a_un_homonimo_ni_fuera_del_menu(robot, cambio):
    p = _calle(robot)
    a = _pedir(p, "Pilar", 60)
    m = _abrir(robot)
    actuar = next(o.accion for o in m.opciones if o.texto.startswith(a.nombre))
    if cambio == "sustitucion":
        p.personas.remove(a)
    else:
        robot.tecla(pygame.K_ESCAPE)
    b = _pedir(p, a.nombre, 86)
    actuar()
    assert (a.ganas_bano, b.ganas_bano) == (60, 86)


@pytest.mark.parametrize("clave,valor", [("ir_al_bano", "no"), ("vida_realista", False)])
def test_sin_simulacion_de_banos_no_hay_peticiones(robot, clave, valor):
    p = _calle(robot)
    a = _pedir(p, "Elsa", 90)
    p.cfg[clave] = valor
    _abrir(robot)
    assert not any(t.startswith((a.nombre, "Ayudar a todos")) for t in _textos(robot))
    assert a.ganas_bano == 90


def test_ayuda_en_el_modulo_sin_tocar_al_exterior_ni_la_condena(robot):
    p, s = entrar_modulo(robot)
    activar(p, 34)
    p.reloj = 12 * 60
    for q in s.gente:
        q.ganas_bano = 0
    a, b = next(q for q in s.gente if not q.prision_guardia), guardias(s)[1]
    s.posiciones[a] = s.posiciones[b] = s.xy
    a.ganas_bano, b.ganas_bano = 70, 80
    fuera = _pedir(p, "Exterior", 90)
    ingreso, antes = p.jus_preso(), _jugador(p)
    _abrir(robot)
    for q in (a, b):
        assert any(t.startswith(q.nombre) for t in _textos(robot))
    assert not any(t.startswith(fuera.nombre) for t in _textos(robot))
    _elegir(robot, "Ayudar a todos")
    assert (a.ganas_bano, b.ganas_bano, fuera.ganas_bano) == (0, 0, 90)
    assert p.jus_preso() is ingreso and _jugador(p) == antes


def test_ayuda_a_bordo_solo_para_ocupantes_y_sin_duplicar_al_conductor(robot):
    p = _mundo(robot)
    v = _coche(robot, p)
    a, b = _subir(v, "Sara"), _subir(v, "Manuel")
    v.conductor = a
    a.ganas_bano, b.ganas_bano = 70, 80
    otro = p.crear_vehiculo("sedan", v.x, v.y, 0, "trafico")
    c = _subir(otro, "Berta")
    c.ganas_bano = 92
    _abrir(robot)
    assert sum(t.startswith(a.nombre) for t in _textos(robot)) == 1
    assert not any(t.startswith(c.nombre) for t in _textos(robot))
    _elegir(robot, "Ayudar a todos")
    assert (a.ganas_bano, b.ganas_bano, c.ganas_bano) == (0, 0, 92)
    assert p.j.veh is v and v.pasajeros == [a, b]
