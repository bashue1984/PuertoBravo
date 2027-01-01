"""La iniciativa de un miembro no cambia ni sus protecciones ni el autor del delito."""
import pytest

from juego import delitos_peatones as D, entrenamiento_nucleo as EN, estres_personas as EP
from juego import justicia_npc as J, nucleo_combate as NC, trucos_conflictos
from pruebas.test_182_trucos import _poner
from pruebas.test_181_justicia_carcel import _textos
from pruebas.test_delitos_peatones import _jugador, _preparar
from pruebas.test_nucleo_leal import partida, miembro, persona


def _calle(robot):
    p = partida(robot)
    p.personas.clear()
    p.vehiculos.clear()
    return p, miembro(p)


def test_rival_sigue_sin_esperar_otro_golpe_ni_atacar_terceros(robot):
    p, q = _calle(robot)
    testigo = persona(p, "policia", nombre="Agente")
    antes = p.j.salud, q.salud, testigo.salud, q.tr_bolsillo["municion"], _jugador(p)
    assert EN.golpe(p, p.j, q, 25)
    r = p.sis.nucleo.asalto
    assert r.puntos == [100, 75]
    p.actualizar_personas(.08)
    assert 0 < r.puntos[0] < 100
    p.actualizar_personas(.16)
    assert r.puntos == [0, 75] and p.sis.nucleo.asalto is None
    assert not J.nivel(p, q) and not q.hostil
    assert antes == (p.j.salud, q.salud, testigo.salud, q.tr_bolsillo["municion"], _jugador(p))


@pytest.mark.parametrize("velocidad", [0, 5, 100])
def test_el_marcador_solo_avanza_con_el_reloj_del_mundo(robot, velocidad):
    p, q = _calle(robot)
    if velocidad < 100:
        _poner(p, "velocidad_mundo")
        p.tru()["velocidad"] = velocidad
    assert EN.golpe(p, p.j, q, 25)
    r = p.sis.nucleo.asalto
    for _ in range(10):
        p.actualizar(.05)
    if velocidad == 100:
        assert r.puntos[0] == 0 and p.sis.nucleo.asalto is None
    else:
        assert r.puntos == [100, 75]
        p._t_audio += 180
        for _ in range(3):
            assert EN.golpe(p, p.j, q, 25)
        assert r.puntos == [100, 0] and p.sis.nucleo.asalto is None


def test_el_entrenamiento_no_sigue_al_sustituto(robot):
    p, q = _calle(robot)
    assert EN.golpe(p, p.j, q)
    r = p.sis.nucleo.asalto
    p.personas.remove(q)
    miembro(p, nombre=q.nombre)
    p.actualizar_personas(.3)
    assert r.puntos[0] == 100 and p.sis.nucleo.asalto is None


@pytest.mark.parametrize("actitud", ["disfruta", "rechaza", "indiferente"])
def test_el_miembro_libre_decide_y_responde_por_su_hurto(robot, monkeypatch, actitud):
    p, q = _calle(robot)
    v = _preparar(p, q)
    q.x, q.y = v.x - 1, v.y
    persona(p, "policia", nombre="Agente")
    EP.estado(p, q)["actitud_delito"] = actitud
    antes = _jugador(p)
    monkeypatch.setattr(D.random, "random", lambda: 0.)
    trucos_conflictos.paso(p, 3.)
    assert bool(q.tr_bolsillo["objetos"]) == (actitud == "disfruta")
    assert J.denunciado(p, q) == (actitud == "disfruta")
    assert not D._denunciado(p, q)
    assert antes == _jugador(p)


def test_disparar_a_la_policia_tiene_consecuencias_individuales(robot):
    p, q = _calle(robot)
    _poner(p, "invencible")
    agente = persona(p, "policia", nombre="Agente")
    agente.hostil = True
    agente.x += 2
    antes = _jugador(p)
    NC.aliado(p, q, agente, 0.)
    assert J.denunciado(p, q) and q in p._agresores(q.x, q.y, 10)
    salud = q.salud
    p.herir_por_otro(q, 2000, agente)
    assert q.salud == salud and not q.muerto and antes == _jugador(p)
    p.sis.nucleo.menu()
    assert any(q.nombre in t and "Nivel de búsqueda: 1" in t for t in _textos(robot))


def test_tras_el_hurto_el_miembro_puede_resistirse_o_desistir(robot):
    p, q = _calle(robot)
    v = _preparar(p, q)
    q.x, q.y = v.x - 1, v.y
    agente = persona(p, "policia", nombre="Agente")
    amigo = miembro(p, tipo="policia", nombre="Amiga")
    amigo.x = q.x
    _poner(p, "invencible", "municion_infinita")
    q.tr_bolsillo.update(municion=4, control_finito=True)
    assert D.hurtar(p, q, v)
    antes = _jugador(p)
    puntos = J._estado(q)["puntos"]
    salud, balas = q.salud, q.tr_bolsillo["municion"]
    for preferencia in ("rechaza", "disfruta"):
        EP.estado(p, q)["actitud_delito"] = preferencia
        q.t_disparo = 0.
        assert trucos_conflictos.persona(p, q, .1) == (preferencia == "disfruta")
        if preferencia == "rechaza":
            assert puntos == J._estado(q)["puntos"]
    assert q._tr_conflictos_objetivo is agente and J._estado(q)["puntos"] > puntos
    assert (q.salud, q.tr_bolsillo["municion"]) == (salud, balas)
    assert antes == _jugador(p)


def test_un_exmiembro_de_banda_puede_decidir_no_atacar_a_la_policia(robot):
    p, q = _calle(robot)
    q.tipo = "banda"
    _poner(p, "enemigos_priorizan_policia")
    agente = persona(p, "policia", nombre="Agente")
    EP.estado(p, q)["actitud_delito"] = "rechaza"
    assert trucos_conflictos.objetivo(p, q) is None
    EP.estado(p, q)["actitud_delito"] = "disfruta"
    assert trucos_conflictos.objetivo(p, q) is agente
