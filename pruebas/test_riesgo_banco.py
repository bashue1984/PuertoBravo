"""El riesgo del banco con los plazos fijos: se avisa al firmar, los rumores salen antes en las noticias, y puede quedarse en
un susto, congelar los plazos unos días o quebrar, con el fondo de garantía. Con su opción, sus datos y su editor."""
import json
import os

import pytest

from juego import config, menus_lugares, opciones_dep, plazos_fijos as PF, riesgo_banco as RB, rutas
from juego.entidades import Jugador
from ayudas import partida, elegir
from ayudas.menus import cambiar_opcion


def _con_plazo(robot, capital=30000, anos=5, monkeypatch=None, azar=0.0, **opciones):
    p = partida(robot, **opciones)
    p.j.banco, p.j.ciudadania = capital, 50
    assert p.sis.plazos_fijos.contratar(capital, anos, "mensual")[0]
    if monkeypatch is not None:
        monkeypatch.setattr(RB.random, "random", lambda: azar)
    return p


def _pasar(p, hasta_fase=None, tope=60, desde=None):
    """Medianoches solo del banco, hasta que cambie a esa fase. Devuelve el día."""
    dia = p.dia if desde is None else desde
    for _ in range(tope):
        dia += 1
        p.sis.plazos_fijos._al_dia(dia)
        p.sis.riesgo_banco._al_dia(dia)
        if p.j.riesgo_banco.fase == hasta_fase:
            return dia
    raise AssertionError(f"No llega a {hasta_fase!r}: {p.j.riesgo_banco.fase!r}")


def test_la_opcion_los_datos_y_el_editor(robot):
    assert config.POR_DEFECTO["riesgo_banco"] == "raro" and "riesgo_banco" in opciones_dep.FOTO
    robot.nueva_partida()
    c = cambiar_opcion(robot, "riesgo_banco")
    assert "Vida, reputación" in c.seccion and "fondo de garantía" in c.ayuda
    with open(os.path.join(rutas.DATOS, "evolucion.json"), encoding="utf-8") as f:
        d = json.load(f)["riesgo_banco"][0]
    assert set(d) == set(RB.AJ._n) | set(RB.AJ._l) | {"id"}
    from editor import esquema
    assert set(d) == {cp["k"] for cp in esquema.ESQUEMAS["ajuste_riesgo_banco"]["campos"]}


def test_es_muy_raro_y_menos_que_lo_que_se_gana(robot):
    p = partida(robot)
    p.j.ciudadania = 50
    alguno, quiebra = RB.probabilidades(p, 140)                      # cinco años
    assert 1 < alguno < 5 and 0 < quiebra < 1.5
    # lo que se espera perder con el tope de dinero no llega a la décima parte de lo que se gana de más
    perdida = (200000 - RB.AJ("garantia")) * RB.AJ("quita_max") / 100 * quiebra / 100
    gana = (PF.al_dia(p, 200000, 5, "anual") - PF.en_cuenta(p, 200000)) * 140
    assert perdida < gana / 10
    p.cfg["riesgo_banco"] = "no"
    assert RB.probabilidades(p, 140) == (0.0, 0.0) and p.sis.riesgo_banco.aviso_txt(140) == ""


def test_rumores_antes_y_se_puede_romper_a_tiempo(robot, monkeypatch):
    p = _con_plazo(robot, monkeypatch=monkeypatch)
    _pasar(p, RB.RUMORES)
    st = p.j.riesgo_banco
    assert "El Faro Noticias." in robot.dicho() or any("El Faro Noticias." in t for t in robot.app.voz.registro)
    assert p.sis.riesgo_banco.titulares() and st.hasta > p.dia + 1
    assert any(st.titular in n["t"] for n in p.sis.movil.st().notifs)
    pf = p.j.plazos_fijos.lista[0]
    assert "Rompes tu plazo fijo" in p.sis.plazos_fijos.cancelar(pf)       # a tiempo, con su penalización
    _pasar(p, "", desde=st.hasta)
    assert not p.sis.riesgo_banco.titulares()


def test_se_queda_en_un_susto(robot, monkeypatch):
    p = _con_plazo(robot, monkeypatch=monkeypatch)
    _pasar(p, RB.RUMORES)
    dia = _pasar(p, "")                                             # con el azar a cero, un susto
    assert len(p.j.plazos_fijos.lista) == 1 and p.sis.riesgo_banco.motivo() == ""
    assert p.j.riesgo_banco.descanso == dia + RB.AJ.entero("descanso")


def test_congela_los_plazos_y_luego_paga_lo_atrasado(robot, monkeypatch):
    p = _con_plazo(robot, monkeypatch=monkeypatch)
    dia = _pasar(p, RB.RUMORES)
    monkeypatch.setattr(RB.random, "random", lambda: 0.99)
    dia = _pasar(p, RB.RETENIDO, desde=dia)
    s, pf = p.sis.plazos_fijos, p.j.plazos_fijos.lista[0]
    cobrado, banco = pf["cobrado"], p.j.banco
    assert s.cancelar(pf) == "" and not s.contratar(1000, 1, "anual")[0] and "congelado por el banco" in s.plazo_txt(pf)
    menus_lugares.banco(p, p.lug("banco"))
    elegir(robot, "Plazos fijos: 1", contiene=True)
    elegir(robot, "congelado por el banco", contiene=True)
    assert not any("Romperlo" in o.texto for o in robot.app.pila[-1].opciones)
    dia = _pasar(p, "", desde=dia)
    assert pf["cobrado"] == cobrado and p.j.banco == banco
    for d in range(1, 4):
        s._al_dia(dia + d)
    assert pf["cobrado"] - cobrado > 5 * PF.al_dia(p, 30000, 5, "mensual") - 2      # lo atrasado, con el mes
    assert p.j.banco == banco + pf["cobrado"] - cobrado


@pytest.mark.parametrize("capital", (30000, 150000))
def test_quiebra_y_el_fondo_de_garantia(robot, monkeypatch, capital):
    p = _con_plazo(robot, capital=capital, monkeypatch=monkeypatch)
    viejo = {"capital": 5000, "anos": 5, "pago": "anual", "tasa": 5.0, "inicio": p.dia, "cobrado": 0, "vencido": False}
    p.j.plazos_fijos.lista.append(viejo)                       # firmado sin el aviso: no corre riesgo
    dia = _pasar(p, RB.RUMORES)
    monkeypatch.setattr(RB.random, "random", lambda: (RB.AJ("susto_pct") + 1) / 100)
    dia = _pasar(p, RB.QUIEBRA, desde=dia)
    monkeypatch.setattr(RB.random, "uniform", lambda a, b: 20.0)
    pf = p.j.plazos_fijos.lista[0]
    banco, debe = p.j.banco, p.sis.plazos_fijos.pendiente(pf)
    _pasar(p, "", desde=dia)
    perdido = 0 if capital <= 50000 else 20000                  # el 20 por ciento de los 100000 que pasan de la garantía
    assert p.j.banco == banco + capital - perdido + debe
    assert p.j.plazos_fijos.lista == [viejo]
    dicho = " | ".join(robot.app.voz.registro)
    assert ("pierdes 20000 euros" in dicho) if perdido else ("tus plazos fijos enteros: " in dicho)


def test_sin_riesgo_no_pasa_nada_y_los_de_antes_no_corren(robot, monkeypatch):
    p = _con_plazo(robot, monkeypatch=monkeypatch, riesgo_banco="no")
    assert not p.j.plazos_fijos.lista[0]["riesgo"]
    p.cfg["riesgo_banco"] = "a_veces"                              # firmado sin aviso: aunque se ponga después
    for d in range(1, 30):
        p.sis.riesgo_banco._al_dia(p.dia + d)
    assert p.j.riesgo_banco.fase == ""
    p.j.plazos_fijos.lista[0]["riesgo"] = True
    _pasar(p, RB.RUMORES, desde=p.dia + 30)
    p.cfg["riesgo_banco"] = "no"                                   # quitarla acaba con lo que hubiera en marcha
    p.sis.riesgo_banco._al_dia(p.dia + 40)
    assert p.j.riesgo_banco.fase == "" and len(p.j.plazos_fijos.lista) == 1


def test_se_guarda_y_una_partida_antigua_se_carga(robot):
    j = Jugador()
    j.riesgo_banco.fase, j.riesgo_banco.hasta = RB.RETENIDO, 12
    d = j.a_dict()
    otro = Jugador()
    otro.de_dict(d)
    assert otro.riesgo_banco.fase == RB.RETENIDO and otro.riesgo_banco.hasta == 12
    for k in [k for k in d if k.startswith("rb_")]:
        del d[k]
    viejo = Jugador()
    viejo.de_dict(d)
    assert viejo.riesgo_banco.fase == ""
