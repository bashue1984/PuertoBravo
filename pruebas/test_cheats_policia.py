"""Policía local: ataques reales, bajas atribuidas, rebeldes persistentes y opciones independientes."""
import copy
from types import SimpleNamespace

import pytest

from juego import calle as C, menus_juego, trucos as T, trucos_policia as P, trucos_robo as R
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_171_calle import _al_descubierto, _a_la_fachada


def _base(robot):
    p = _partida(robot, helicoptero_policia=False)
    _al_descubierto(p)
    p.t_policia = 1e9
    p.patrulla_enviada = True
    return p


def _agente(p, dx=8, nombre="Agente", tipo="policia"):
    x, y = p.pos()
    q = Persona(tipo, x + dx, y, nombre)
    q.arma, q.salud, q.t_disparo = "pistola", 50.0, 0.0
    p.personas.append(q)
    return q


def _rebelde(p, monkeypatch):
    _poner(p, P.REBELDES)
    monkeypatch.setitem(T.AJ.n, "policia_rebelde_bajas", 1)
    victima, superviviente = _agente(p, 18, "Baja inicial"), _agente(p, 10, "Superviviente")
    autor = _agente(p, 80, "Autor NPC", "enemigo")
    p.herir_por_otro(victima, victima.salud + 1, autor)
    p.personas.remove(autor)
    P.paso(p, .05)
    assert P.activos(p) == [superviviente]
    return superviviente


def _heli(p):
    p.poner_busqueda(5)
    p.actualizar_policia(0)                 # poner_busqueda fija puntos; la actualización calcula las estrellas
    p.t_policia, p.patrulla_enviada = 1e9, True
    assert p.j.estrellas == 5
    p._heli_llega()
    h = p.heli
    h["estado"], h["tr_disparo"] = "vigila", 0.0
    h["veh"].x, h["veh"].y = p.j.x + 20, p.j.y
    return h


def test_helicoptero_armado_independiente_y_observador_original_no_dispara(robot, monkeypatch):
    p = _base(robot)
    assert not p.truco_guardado(P.HELICOPTEROS) and not p.truco_guardado(P.REBELDES)
    assert not p.heli_activo()
    p.cfg["helicoptero_policia"] = True
    h = _heli(p)
    antes = p.j.salud
    for _ in range(10):
        p._helicoptero(.05)
    assert p.j.salud == antes and "tr_disparo_anunciado" not in h
    p.cfg["helicoptero_policia"] = False
    _poner(p, P.HELICOPTEROS)
    assert p.heli_activo() and not p.truco(P.REBELDES)
    monkeypatch.setattr(P.random, "random", lambda: 0.0)
    p._helicoptero(.05)
    assert 0 < antes - p.j.salud <= T.AJ("helicoptero_ataque_dano")
    despues = p.j.salud
    p._helicoptero(.05)
    assert p.j.salud == despues                  # una bala por cadencia, no una por fotograma
    assert h["tr_disparo_anunciado"] and h["veh"].hostil
    p.truco_alternar(P.HELICOPTEROS)
    p._helicoptero(.05)
    assert p.heli is None and h["veh"] not in p.vehiculos


def test_helicoptero_respeta_fachada_altura_y_servicios_no_hostiles(robot, monkeypatch):
    p = _base(robot)
    _poner(p, P.HELICOPTEROS)
    h = _heli(p)
    monkeypatch.setattr(P.random, "random", lambda: 0.0)
    antes = p.j.salud
    _a_la_fachada(p)
    P.helicoptero(p, h, .1)
    assert p.j.salud == antes
    _al_descubierto(p)
    h["estado"] = "busca"
    P.helicoptero(p, h, .1)
    h["estado"] = "vigila"
    for ia in ("heli_prensa", "heli_medico"):
        h["veh"].ia = ia
        P.helicoptero(p, h, .1)
    h["veh"].ia = "heli_policia"
    p.rendido = True
    P.helicoptero(p, h, .1)
    p.rendido = False
    monkeypatch.setitem(C.AJUSTES, "helicoptero_altura", T.AJ("helicoptero_ataque_alcance") + 20)
    P.helicoptero(p, h, .1)
    assert p.j.salud == antes


def test_helicoptero_arma_reflejada_no_hiere_al_jugador_y_respeta_invulnerabilidad(robot, monkeypatch):
    p = _base(robot)
    _poner(p, P.HELICOPTEROS)
    h = _heli(p)
    antes = p.j.salud
    monkeypatch.setattr(P.random, "random", lambda: 0.0)
    p.cfg["invulnerable"] = True
    P.helicoptero(p, h, .1)
    assert p.j.salud == antes and h["veh"].salud > 0
    p.cfg["invulnerable"] = False
    _poner(p, "devolver_disparos", "espiritu_letal")
    p.tru()["espiritu"] = T.AJ("espiritu_max")
    h["tr_disparo"] = 0
    P.helicoptero(p, h, .1)
    assert p.j.salud == antes and p.heli["estado"] == "cae"
    assert h["veh"] not in p.vehiculos


def test_bajas_policiales_reales_de_ambos_autores_escalan_sin_duplicados(robot):
    p = _base(robot)
    _poner(p, P.REBELDES)
    autor = _agente(p, 70, "Autor NPC", "enemigo")
    vivos = [_agente(p, 10 + i * 3, "Agente " + str(i)) for i in range(5)]
    p.danar_persona(vivos[0], 1)
    assert P.estado(p).get("bajas", 0) == 0
    p.danar_persona(vivos[0], 1000)
    p.herir_por_otro(vivos[1], 1000, autor)
    P.paso(p, .05)
    assert not P.activos(p)
    p.herir_por_otro(vivos[2], 1000, autor)
    p.herir_por_otro(vivos[2], 1000, autor)
    P.baja(p, vivos[2], autor)
    P.paso(p, .05)
    e = P.estado(p)
    assert (e["bajas"], e["jugador"], e["otros"], e["oleadas"], e["proxima"]) == (3, 1, 2, 1, 8)
    assert len(P.activos(p)) == 1 and P.activos(p)[0] is vivos[3]
    assert vivos[3].arma in T.AJ.lista("policia_rebelde_armas") and vivos[3].arma in p.armas_d
    assert len([n for n in P.eventos(p) if n["tipo"] == "baja"]) == 3


def test_rebelde_comete_delito_real_y_agente_leal_lo_ataca_sin_culpar_al_jugador(robot, monkeypatch):
    p = _base(robot)
    q = _rebelde(p, monkeypatch)
    civil = _agente(p, 12, "Peatón", "civil")
    leal = _agente(p, 15, "Agente leal")
    q.t_disparo = 0
    antes = (p.j.dinero, p.j.stats["enemigos"], p.j.estrellas, p.j.salud)
    _poner(p, "robar_agresores")
    monkeypatch.setattr(P.random, "random", lambda: 0.0)
    assert P.persona(p, q, .05)
    assert civil.salud < 50 and not R.tomado(q) and not R.atacante(p, q)
    assert P.estado(p)["agentes"][q._tr_rebelde_id]["delitos"] == 1
    salud = q.salud
    assert P.persona(p, leal, .05)
    assert q.salud < salud and not R.tomado(q)
    assert (p.j.dinero, p.j.stats["enemigos"], p.j.estrellas, p.j.salud) == antes
    assert any(e["tipo"] == "disparo" and e["victima"] == civil.nombre for e in P.eventos(p))


def test_rebelde_roba_antes_del_reflejo_y_no_se_acusa_de_matar_policia_leal(robot, monkeypatch):
    p = _base(robot)
    q = _rebelde(p, monkeypatch)
    q.x, q.y, q.t_disparo = p.j.x + 4, p.j.y, 0
    q.tr_bolsillo = {"dinero": 17, "objetos": [], "municion": 7}
    _poner(p, "robar_agresores", "devolver_disparos", "espiritu_letal")
    p.tru()["espiritu"] = T.AJ("espiritu_max")
    antes = p.j.dinero, p.j.salud, p.j.estrellas
    monkeypatch.setattr(P.random, "random", lambda: 0.0)
    assert P.persona(p, q, .05)
    assert q.muerto and R.tomado(q) and P.rebelde(p, q)
    assert p.j.dinero == antes[0] + 17 and p.j.salud == antes[1] and p.j.estrellas == antes[2]
    assert q._tr_rebelde_id not in P.estado(p)["agentes"]
    P.paso(p, .05)
    assert not P.activos(p)


def test_rebelde_guarda_bolsillo_salud_e_identidad_y_no_duplica_al_recargar(robot, monkeypatch):
    p = _base(robot)
    q = _rebelde(p, monkeypatch)
    q.salud = 31.5
    ident, bolsillo = q._tr_rebelde_id, copy.deepcopy(q.tr_bolsillo)
    assert menus_juego.escribir_ranura(p, "7")
    robot.app.empezar_partida(menus_juego.leer_ranura("7"))
    p = robot.p
    P.paso(p, .01)
    P.paso(p, .01)
    vivos = [a for a in P.activos(p) if a._tr_rebelde_id == ident]
    assert len(vivos) == 1 and vivos[0].salud == 31.5 and vivos[0].tr_bolsillo == bolsillo
    q = vivos[0]
    p.truco_alternar(P.REBELDES)
    P.paso(p, .01)
    assert not P.activos(p) and q not in p.personas
    _poner(p, P.REBELDES)
    P.paso(p, .01)
    assert len(P.activos(p)) == 1 and P.activos(p)[0].tr_bolsillo == bolsillo
    p.herir_por_otro(P.activos(p)[0], 1000, _agente(p, 80, "Autor", "enemigo"))
    robot.app.empezar_partida(p.a_dict())
    P.paso(robot.p, .01)
    assert not P.activos(robot.p)


def test_rebelde_regresa_del_otro_mapa_con_misma_vida_y_no_se_teletransporta(robot, monkeypatch):
    p = _base(robot)
    q = _rebelde(p, monkeypatch)
    q.salud = 37
    original, xy, ident = p.mundo.id, (q.x, q.y), q._tr_rebelde_id
    otro = next(k for k, m in p.mapas.items() if k != original and m.tipo != "mar")
    m = p.mapas[otro]
    p.cambiar_mapa(otro, *m.punto_libre(100, 100))
    P.paso(p, .01)
    assert not P.activos(p)
    p.cambiar_mapa(original, *xy)
    P.paso(p, .01)
    q = next(a for a in P.activos(p) if a._tr_rebelde_id == ident)
    assert q.salud == 37 and (q.x, q.y) == xy


@pytest.mark.parametrize("red", ["servidor", "amigos", "anfitrion", "pendiente"])
def test_policia_nueva_nunca_actua_en_red_y_conserva_opciones(robot, monkeypatch, red):
    p = _base(robot)
    _poner(p, P.REBELDES, P.HELICOPTEROS)
    h = _heli(p)
    if red == "servidor":
        monkeypatch.setattr(p, "en_servidor", True)
    elif red == "amigos":
        monkeypatch.setattr(p, "online_activo", lambda: True)
    elif red == "anfitrion":
        monkeypatch.setattr(p, "es_anfitrion", lambda: True)
    else:
        monkeypatch.setattr(p.app, "enlace", SimpleNamespace())
    e, q = _agente(p, 8, "Baja"), _agente(p, 10, "Superviviente")
    e.muerto = True
    P.baja(p, e)
    P.paso(p, .1)
    assert not P.persona(p, q, .1)
    P.helicoptero(p, h, .1)
    assert p.j.salud == p.j.salud_max and not P.estado(p).get("bajas") and not P.activos(p)
    assert p.truco_guardado(P.REBELDES) and p.truco_guardado(P.HELICOPTEROS)


def test_policia_y_helicoptero_se_congelan_con_mundo_cero_en_fotogramas_reales(robot, monkeypatch):
    p = _base(robot)
    q = _rebelde(p, monkeypatch)
    _poner(p, P.HELICOPTEROS, "velocidad_mundo")
    p.tru()["velocidad"] = 0
    h = _heli(p)
    antes = (p.t, p.reloj, p.j.salud, q.x, q.y, q.t_disparo, h["veh"].x, h["veh"].y)
    robot.frames(40)
    assert (p.t, p.reloj, p.j.salud, q.x, q.y, q.t_disparo, h["veh"].x, h["veh"].y) == antes
    assert P.estado(p)["agentes"][q._tr_rebelde_id]["delitos"] == 0


def test_policia_sanea_contadores_invalidos_sin_crear_bajas_ni_revive_fichas_muertas(robot):
    p = _base(robot)
    _poner(p, P.REBELDES)
    p.tru()["policia_rebelde"] = {"bajas": float("nan"), "jugador": "mal", "otros": -4,
                                  "oleadas": float("inf"), "agentes": {"rota": None, "muerta": {"salud": 0}}, "eventos": None}
    P.paso(p, .1)
    e = P.estado(p)
    assert (e["bajas"], e["jugador"], e["otros"], e["oleadas"]) == (0, 0, 0, 0)
    assert e["agentes"] == {} and P.eventos(p) == [] and not P.activos(p)
