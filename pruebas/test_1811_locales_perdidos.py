"""Recuperar un negocio que te han quitado, sin que haga falta tener banda (locales_perdidos.py): 1.8.11, foro."""
import random

import pytest

from ayudas import al_juego, elegir, partida, texto
from juego import locales, locales_perdidos as LP, menus_juego


class Siempre(random.Random):
    """Un azar que da siempre lo mismo."""

    def __init__(self, v):
        super().__init__(1)
        self.v = v

    def random(self):
        return self.v


def _textos(robot):
    return [texto(o) for o in robot.app.pila[-1].opciones]


def _tomable(p):
    return next(x for x in p.mundo.lugares.values() if x.tipo == "negocio" and locales.clase_de(p, x) is not None and x.id not in p.j.propiedades and not x.get("solo_sin_conexion"))


def _quitado(robot, como="deuda", **cfg):
    """Un local tomado que una banda le ha devuelto a su dueño."""
    p = partida(robot, dinero=100000, **cfg)
    p.mision = None
    l = _tomable(p)
    e = locales.tomar(p, l, como, elegir=False)
    e.update(nivel=2, emp=1, amenaza={"banda": "Los Cuervos", "dia": p.dia})
    p.dia += 1
    locales.dia(p, Siempre(0.999))
    assert not locales.es_tomado(p, l)
    al_juego(robot)
    return p, l


def test_al_perderlo_se_dice_como_recuperarlo_y_queda_en_el_movil(robot):
    p, l = _quitado(robot)
    assert p.j.banda == 0, "no hace falta tener banda"
    t = robot.dicho()
    assert f"Puedes recuperar {l.nombre}: pagando" in t and "pactando con Los Cuervos" in t and "denunciándolo" in t
    menus_juego.movil(p)
    elegir(robot, "Propiedades")
    elegir(robot, "Lo has perdido: " + p.nombre_lugar(l))
    ts = _textos(robot)
    assert [next(i for i, x in enumerate(ts) if x.startswith(q)) for q in ("Pagar a", "Pactar con", "Echarlos", "Denunciarlo")] == [0, 1, 2, 3]
    al_juego(robot)


def test_en_la_puerta_tambien(robot):
    p, l = _quitado(robot)
    p.teletransportar(l.x, l.y)
    menus_juego.lugar(p, l)
    assert any(t.startswith("Recuperar este local: te lo quitó Los Cuervos") for t in _textos(robot))
    al_juego(robot)


def test_pagando_vuelve_como_estaba_y_sin_rencor(robot):
    p, l = _quitado(robot)
    s, dinero = p.sis.locales_perdidos, p.j.dinero
    coste = s.precio(l, s.ficha(l))
    ok, t = s.pagar(l)
    e = locales.estado(p, l)
    assert ok and l.nombre in t and p.j.dinero == dinero - coste
    assert locales.es_tomado(p, l) and e["rencor"] == 0 and e["nivel"] == 2 and e["emp"] == 1 and "amenaza" not in e
    assert s.perdidos() == []


def test_con_la_deuda_cuesta_menos_y_la_opcion_lo_cambia(robot):
    p, l = _quitado(robot, "deuda")
    s = p.sis.locales_perdidos
    x = s.ficha(l)
    barato = s.precio(l, x)
    x["estado"]["como"] = "amenaza"
    assert s.precio(l, x) > barato
    normal, gente = s.precio(l, x), s.cuantos(x)
    p.cfg["recuperar_locales"] = "facil"
    assert s.precio(l, x) < normal and s.cuantos(x) < gente
    p.cfg["recuperar_locales"] = "dificil"
    assert s.precio(l, x) > normal


def test_pactando_la_banda_se_lleva_su_parte_y_se_acaba(robot, monkeypatch):
    p, l = _quitado(robot)
    s = p.sis.locales_perdidos
    monkeypatch.setitem(LP.AJ.n, "pacto_dias", 2)
    dinero = p.j.dinero
    assert s.pactar(l)[0] and p.j.dinero == dinero
    parte = int(locales.ingreso(p, l) * LP.AJ("pacto_pct") / 100)
    assert parte > 0
    s._al_dia(p.dia)
    assert p.j.dinero == dinero - parte and locales.estado(p, l)["pacto"]["noches"] == 1
    s._al_dia(p.dia)
    assert p.j.dinero == dinero - 2 * parte and "pacto" not in locales.estado(p, l)
    s._al_dia(p.dia)
    assert p.j.dinero == dinero - 2 * parte


def test_asaltandolo(robot):
    p, l = _quitado(robot)
    s = p.sis.locales_perdidos
    m = s.asaltar(l)
    assert [x["tipo"] for x in m["pasos"]] == ["ir", "eliminar"] and m["pasos"][1]["enemigos"][0]["n"] == LP.AJ.entero("asalto_gente")
    assert not locales.es_tomado(p, l)
    p._completar_mision()
    assert locales.es_tomado(p, l) and "vuelve a ser tuyo" in robot.dicho() and locales.estado(p, l)["rencor"] == LP.AJ("asalto_rencor")


def test_si_el_asalto_se_queda_a_medias_sigue_pudiendose_y_son_mas(robot):
    p, l = _quitado(robot)
    s = p.sis.locales_perdidos
    s.asaltar(l)
    p.mision = None
    assert s.ficha(l) is not None and s.cuantos(s.ficha(l)) == LP.AJ.entero("asalto_gente") + LP.AJ.entero("asalto_mas")


@pytest.mark.parametrize("como", ["deuda", "amenaza"])
def test_denunciarlo_segun_como_lo_conseguiste(robot, como):
    p, l = _quitado(robot, como)
    s = p.sis.locales_perdidos
    assert s.prob_denuncia(s.ficha(l)) == LP.AJ.entero("denuncia_deuda" if como == "deuda" else "denuncia_fuerza")
    dinero = p.j.dinero
    ok, t = s.denunciar(l, Siempre(0.999))
    assert not ok and not locales.es_tomado(p, l)
    multa = p.j.dinero < dinero - LP.AJ.entero("denuncia_coste")
    assert multa == (como == "amenaza")
    assert "no te vuelve a atender" in s.denunciar(l, Siempre(0.0))[1]
    p.dia += LP.AJ.entero("denuncia_espera")
    assert s.denunciar(l, Siempre(0.0))[0] and locales.es_tomado(p, l)


def test_lo_que_quita_un_juez_solo_se_paga(robot):
    p = partida(robot, dinero=100000)
    l = _tomable(p)
    e = locales.tomar(p, l, "amenaza", elegir=False)
    locales.perder(p, l, e, "frases_denuncia_pierdes")
    s = p.sis.locales_perdidos
    x = s.ficha(l)
    assert x["motivo"] == "juez" and [q for q in ("pagar", "pactar", "asaltar", "denunciar") if s.se_puede(x, q)] == ["pagar"]


def test_lo_perdido_con_el_barrio_vuelve_con_el_barrio(robot):
    p = partida(robot, dinero=100000)
    l = _tomable(p)
    bid = locales.barrio_de(p, l)
    p.j.territorios = [bid]
    locales.tomar(p, l, "conquista", elegir=False)
    p.j.territorios = []
    locales.dia(p, Siempre(0.999))
    assert not locales.es_tomado(p, l) and "recuperando el barrio" in robot.dicho()
    p.sis.locales_perdidos._al_dia(p.dia)
    assert not locales.es_tomado(p, l)
    p.j.territorios = [bid]
    p.sis.locales_perdidos._al_dia(p.dia)
    assert locales.es_tomado(p, l) and locales.estado(p, l)["barrio_tuyo"]


def test_si_lo_retomas_o_lo_compras_se_olvida(robot):
    p, l = _quitado(robot)
    p.j.propiedades.append(l.id)
    assert p.sis.locales_perdidos.perdidos() == [] and p.j.locales_perdidos.lista == []


def test_con_la_opcion_apagada_queda_como_antes(robot):
    p, l = _quitado(robot, recuperar_locales="no")
    assert "Puedes recuperar" not in robot.dicho() and p.sis.locales_perdidos.opciones_movil() == [] and p.sis.locales_perdidos.opciones_local(l) == []


@pytest.mark.parametrize("modo, dias", [("como_ahora", 1), ("plazo", 4), ("no", None)])
def test_que_una_banda_te_lo_quite_segun_la_opcion(robot, monkeypatch, modo, dias):
    p = partida(robot, dinero=100000, locales_bandas=modo)
    l = _tomable(p)
    e = locales.tomar(p, l, "deuda", elegir=False)               # los de una deuda no los denuncia nadie
    monkeypatch.setitem(locales.AJ.n, "peso_recuperar", 0)
    locales._represalia(p, l, e, Siempre(0.0))
    assert (e.get("amenaza") or {}).get("dia") == (None if dias is None else p.dia + dias)


def test_un_negocio_comprado_no_lo_toca_ninguna_banda(robot):
    p = partida(robot, dinero=100000)
    l = _tomable(p)
    p.j.propiedades.append(l.id)
    for _ in range(40):
        p.dia += 1
        locales.dia(p, Siempre(0.0))
    assert l.id in p.j.propiedades and p.sis.locales_perdidos.perdidos() == []
