"""Prioridad de policía, combate entre NPC y guerras con bajas/propiedad reales."""
import copy

import pytest

from juego import gente as G, trucos_conflictos as C, trucos_robo as R
from juego.entidades import Persona
from juego.trucos import AJ
from pruebas.test_182_trucos import _partida, _poner, _enemigo
from pruebas.test_robo_seleccion import elegir


def _policia(p, x, y, salud=1000):
    q = Persona("policia", x, y, "Agente de la prueba")
    q.salud, q.arma, q.t_disparo = salud, "pistola", 0
    p.personas.append(q)
    return q


def _barrio(p):
    return next(b for b in p.mundo.barrios if b["id"] not in p.j.territorios and C._sitio(p, b) is not None)


def _guerra(p):
    _poner(p, "guerras_entre_bandas")
    b = _barrio(p)
    assert C.empezar(p, b)
    return b, p.tru()["conflictos"]["mapas"][p.mundo.id]["guerra"]


@pytest.mark.parametrize("tipo", ["enemigo", "banda"])
def test_conflicto_prioriza_policia_real_y_dana_sin_culpar_jugador(robot, monkeypatch, tipo):
    p = _partida(robot, defensa_propia=False)
    _poner(p, "enemigos_priorizan_policia", "robar_agresores")
    x, y = p.pos()
    q = _enemigo(p, x + 1, y, 1000, tipo)
    q.agresor, q.t_disparo = False, 0
    q.banda = G.nombres_bandas()[0]
    policia = _policia(p, x + 4, y)
    policia.t_disparo = 10
    salud, dinero, busqueda = p.j.salud, p.j.dinero, p.j.puntos_busqueda
    monkeypatch.setattr(C.random, "random", lambda: 0.0)
    p.actualizar_personas(0.05)
    assert policia.salud < 1000 and p.j.salud == salud
    assert q._tr_conflictos_objetivo is policia and not R.atacante(p, q)
    assert not R.tomado(q) and p.j.dinero == dinero and p.j.puntos_busqueda == busqueda
    assert any(e["tipo"] == "tiroteo" and e["autor"] == q.nombre for e in C.eventos(p))


def test_conflicto_policia_se_defiende_del_npc_no_del_jugador(robot, monkeypatch):
    p = _partida(robot, defensa_propia=False)
    _poner(p, "enemigos_priorizan_policia")
    x, y = p.pos()
    q = _enemigo(p, x + 5, y, 1000)
    q.t_disparo = 0
    cop = _policia(p, x + 1, y)
    p.j.estrellas = 4
    monkeypatch.setattr(C.random, "random", lambda: 0.0)
    salud = p.j.salud
    p.actualizar_personas(0.05)
    assert q.salud < 1000 and cop._tr_conflictos_objetivo is q and p.j.salud == salud


def test_conflicto_radio_real_y_fallback_al_jugador(robot, monkeypatch):
    p = _partida(robot)
    _poner(p, "enemigos_priorizan_policia")
    x, y = p.pos()
    q = _enemigo(p, x + 1, y)
    q.t_disparo = 0
    cop = _policia(p, x + 1 + AJ("conflictos_radio") + 5, y)
    assert C.objetivo(p, q) is None
    monkeypatch.setattr(C.random, "random", lambda: 0.0)
    salud = p.j.salud
    p.actualizar_personas(0.05)
    assert p.j.salud < salud and cop.salud == 1000
    cop.x, cop.y, cop.alt = q.x, q.y, AJ("conflictos_radio") + 1
    assert C.objetivo(p, q) is None


def test_conflicto_policia_antes_de_banda_y_nunca_aliados_deporte_o_propios(robot):
    p = _partida(robot)
    _poner(p, "enemigos_priorizan_policia", "guerras_entre_bandas")
    b = _barrio(p)
    x, y = C._sitio(p, b)
    a = _enemigo(p, x, y, tipo="banda")
    rival = _enemigo(p, x, y + 2, tipo="banda")
    a.banda, rival.banda = G.nombres_bandas()[:2]
    cop = _policia(p, x, y + 4)
    assert C.objetivo(p, a) is cop
    cop.muerto = True
    assert C.objetivo(p, a) is rival
    p.j.territorios.append(b["id"])
    assert C.objetivo(p, a) is None
    p.j.territorios.remove(b["id"])
    rival.de_banda = True
    assert C.objetivo(p, a) is None
    rival.de_banda = False
    a.deportivo = True
    assert C.objetivo(p, a) is None
    a.deportivo = False
    p.j.banda_nombre = a.banda
    assert C.objetivo(p, a) is None


def test_conflicto_apagado_y_todos_los_estados_de_red_no_mutan(robot):
    p = _partida(robot)
    x, y = p.pos()
    q = _enemigo(p, x, y)
    cop = _policia(p, x + 3, y)
    assert C.objetivo(p, q) is None
    assert not C.empezar(p, _barrio(p))
    _poner(p, "enemigos_priorizan_policia", "guerras_entre_bandas")
    original = copy.deepcopy(p.j.trucos)
    p.app.enlace = object()
    assert C.objetivo(p, q) is None and not C.persona(p, q, .05)
    C.paso(p, .05)
    assert p.j.trucos == original and cop.salud == 1000
    p.app.enlace = None
    p.en_servidor = True
    assert not C.persona(p, q, .05) and not C.empezar(p, _barrio(p))
    p.en_servidor = False


def test_guerra_escuadras_finitas_heridas_reales_y_autor_sin_premios(robot, monkeypatch):
    p = _partida(robot)
    b, g = _guerra(p)
    personas = list(p._tr_conflictos_personas)
    assert len(personas) == 2 * AJ.entero("conflictos_escuadra")
    assert all(p.mundo.barrio(q.x, q.y)["id"] == b["id"] for q in personas)
    a = next(q for q in personas if q.banda == g["atacante"])
    e = next(q for q in personas if q.banda == g["defensor"])
    a.x, a.y, a.t_disparo = e.x, e.y + 1, 0
    e.salud = 1
    antes = p.j.stats["enemigos"], p.j.dinero, p.j.puntos_busqueda, p.truco_espiritu()
    monkeypatch.setattr(C.random, "random", lambda: 0.0)
    C.combatir(p, a, e, .05)
    assert e.muerto
    assert antes == (p.j.stats["enemigos"], p.j.dinero, p.j.puntos_busqueda, p.truco_espiritu())
    assert any(r["tipo"] == "baja" and r["autor"] == a.nombre and r["victima"] == e.nombre for r in C.eventos(p))
    assert p.j.barrios_banda.get(b["id"]) != g["atacante"]


def test_guerra_propiedad_solo_despues_de_bajas_y_nunca_del_jugador(robot):
    p = _partida(robot)
    b, g = _guerra(p)
    propias, miembros, dinero = list(p.j.territorios), p.j.banda, p.j.dinero
    ganador = next(q for q in p._tr_conflictos_personas if q.banda == g["atacante"])
    for q in list(p._tr_conflictos_personas):
        if q.banda == g["defensor"]:
            p.herir_por_otro(q, q.salud + 1, ganador)
    C.paso(p, .05)
    assert p.j.barrios_banda[b["id"]] == g["atacante"]
    assert (p.j.territorios, p.j.banda, p.j.dinero) == (propias, miembros, dinero)
    assert not p._tr_conflictos_personas and not p.tru()["conflictos"]["mapas"][p.mundo.id].get("guerra")
    assert any(e["tipo"] == "territorio" and e["ganador"] == g["atacante"] for e in C.eventos(p))
    p.j.territorios.append(b["id"])
    assert not C.empezar(p, b)


def test_guerra_conquista_manual_cancela_sin_tocar_territorio_ni_banda(robot):
    p = _partida(robot)
    b, g = _guerra(p)
    p.j.territorios.append(b["id"])
    antes = copy.deepcopy(p.j.barrios_banda)
    C.paso(p, .05)
    assert b["id"] in p.j.territorios and p.j.barrios_banda == antes
    assert not p._tr_conflictos_personas


def test_guerra_guardado_apagado_y_reanudacion_no_resucitan_ni_reponen_salud(robot):
    p = _partida(robot)
    b, g = _guerra(p)
    qs = list(p._tr_conflictos_personas)
    qs[0].salud = 7
    p.herir_por_otro(qs[1], qs[1].salud + 1, qs[-1])
    ids = [r["id"] for r in C.eventos(p)]
    C.guardar(p)
    guardado = copy.deepcopy(p.a_dict())
    p.truco_alternar("guerras_entre_bandas")
    C.paso(p, 1000)
    assert not p._tr_conflictos_personas
    robot.app.empezar_partida(guardado)
    p2 = robot.p
    C.paso(p2, .05)
    vivos = list(p2._tr_conflictos_personas)
    assert len(vivos) == len(qs) - 1 and any(q.salud == 7 for q in vivos)
    assert [r["id"] for r in C.eventos(p2)] == ids
    C.paso(p2, .05)
    assert len(p2._tr_conflictos_personas) == len(vivos)


def test_guerra_cambio_mapa_pausa_y_vuelta_conserva_fichas(robot):
    p = _partida(robot)
    b, g = _guerra(p)
    mid = p.mundo.id
    vivo = next(iter(p._tr_conflictos_personas))
    vivo.salud, vivo.t_disparo = 9, .73
    C.guardar(p)
    antes = copy.deepcopy(g)
    otro = next(m for m in p.mapas.values() if m.id != mid and m.tipo == "ciudad")
    p.cambiar_mapa(otro.id, *otro.punto_libre(7, 7))
    C.paso(p, .05)
    assert p.tru()["conflictos"]["mapas"][mid]["guerra"] == antes
    assert not any(e["id"] == g["id"] for e in C.activos(p))
    p.cambiar_mapa(mid, *p.mapas[mid].punto_libre(7, 7))
    C.paso(p, .05)
    assert any(q.salud == 9 and q.t_disparo == .73 for q in p._tr_conflictos_personas)


def test_guerra_reloj_cero_no_combate_ni_plazos_y_directo_lo_marca(robot):
    p = _partida(robot)
    b, g = _guerra(p)
    _poner(p, "velocidad_mundo")
    p.tru()["velocidad"] = 0
    antes = copy.deepcopy(g)
    C.paso(p, 0)
    for q in p._tr_conflictos_personas:
        assert not C.persona(p, q, 0)
    assert g == antes
    assert next(e for e in C.activos(p) if e["id"] == g["id"])["estado"] == "pausado"


def test_guerra_historial_acotado_sin_falsas_bajas_repetidas(robot):
    p = _partida(robot)
    b, g = _guerra(p)
    qs = list(p._tr_conflictos_personas)
    p.herir_por_otro(qs[0], qs[0].salud + 1, qs[-1])
    antes = copy.deepcopy(C.eventos(p))
    C.baja(p, qs[0], qs[-1])
    p.herir_por_otro(qs[0], 1000, qs[-1])
    assert C.eventos(p) == antes
    for n in range(AJ.entero("conflictos_noticias_max") + 3):
        C._registrar(p, "prueba", str(n), 0, 0, [])
    assert len(C.eventos(p)) == AJ.entero("conflictos_noticias_max")
    informe = C.eventos(p)
    informe.clear()
    assert C.eventos(p)


def test_guerra_bolsillo_vaciado_no_reaparece_al_quitar_y_cargar(robot):
    p = _partida(robot)
    b, g = _guerra(p)
    _poner(p, "robar_objetivo", "categorias_objetivo", "alcance_mapa")
    q = next(iter(p._tr_conflictos_personas))
    q.dinero = 37
    q.tr_bolsillo = {"dinero": 37, "objetos": [], "municion": 0}
    elegir(robot, q, "q")
    antes = p.j.dinero
    assert R.objetivo(p)
    assert R.tomado(q) and p.j.dinero == antes + 37
    C.guardar(p)
    ficha = copy.deepcopy(p.a_dict())
    p.truco_alternar("guerras_entre_bandas")
    C.paso(p, .05)
    robot.app.empezar_partida(ficha)
    p = robot.p
    C.paso(p, .05)
    robado = next(q for q in p._tr_conflictos_personas if R.tomado(q))
    elegir(robot, robado, "q")
    assert R.objetivo(p) and p.j.dinero == antes + 37
    assert robado.dinero == 0 and robado.tr_bolsillo["dinero"] == 0 and robado.arma is None
