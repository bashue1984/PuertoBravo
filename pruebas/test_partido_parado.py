"""El partido que se para: la lesión grave (la grada callada, las asistencias, a veces la ambulancia, la baja y el parte) y la
lluvia o la tormenta (retrasos, paradas, suspensión y aplazamiento con la entrada que vale para otro día)."""
import pytest

from juego import config, estadio as E, menus_estadio as ME, partido_parado as P
from juego.entidades import Jugador

from ayudas.menus import cambiar_opcion
from test_181_estadio_universidad import _dia_de_partido_en_casa, _entrar, _hasta_el_final, _ir, _partida as _partida_sin_parar
from test_188_grada import _al_partido, _sonidos

LESION = {"minuto": 30, "lado": "p", "jugador": "Dani Quintero", "ambulancia": True, "dias": 9}



def _partida(robot, **opciones):
    """Con lo de serie en lo que para el partido (las demás pruebas del estadio lo quitan)."""
    return _partida_sin_parar(robot, **dict({k: config.POR_DEFECTO[k] for k in ("estadio_lesiones", "estadio_lluvia")}, **opciones))


def _llueve(p, tormenta=False):
    """Que haga ese tiempo de verdad, con el del juego."""
    p.cfg["tiempo_variado"] = "variado"
    p.cfg["temporales"] = True
    p.lluvia = True
    p.mc()["tiempo"] = {"id": "temporal" if tormenta else "lluvia", "hasta": 1e9}
    assert P.cielo(p) == ("tormenta" if tormenta else "lluvia")


def test_las_opciones_estan_en_el_menu(robot):
    p = _partida(robot)
    assert p.cfg["estadio_lesiones"] == "normales" and p.cfg["estadio_lluvia"] == "todo"
    cambiar_opcion(robot, "estadio_lesiones")
    cambiar_opcion(robot, "estadio_lluvia")


def test_cuantas_lesiones_segun_el_grado_y_siempre_la_misma(robot):
    p = _partida(robot)
    cuantas = {}
    for g in P.LESIONES:
        p.cfg["estadio_lesiones"] = g
        cuantas[g] = sum(P.lesion(p, k, ["uno", "dos"]) is not None for k in range(400))
        assert P.lesion(p, 3, ["uno", "dos"]) == P.lesion(p, 3, ["uno", "dos"])
    assert cuantas["no"] == 0 < cuantas["pocas"] < cuantas["normales"] < cuantas["muchas"]


def test_la_lesion_calla_la_grada_y_el_resultado_no_cambia(robot, monkeypatch):
    p = _partida(robot, estadio_lluvia="no")
    monkeypatch.setattr(P, "lesion", lambda *a: dict(LESION))
    k, (a, b) = _dia_de_partido_en_casa(p)
    resultado = p.est_resultado(k, a, b)
    oidos = _sonidos(robot)
    c, _, _ = _al_partido(robot, p)
    dia = p.dia
    _hasta_el_final(robot)
    dicho = robot.dicho()
    assert "Dani Quintero" in dicho and "El estadio entero se calla" in dicho
    for s in ("camilla_desplegar", "sirena_ambulancia", "aplausos", "estadio_silencio"):
        assert s in oidos, s
    assert oidos.index("camilla_desplegar") < oidos.index("sirena_ambulancia") < oidos.index("aplausos")
    assert oidos.count("estadio_publico") >= 2 and not c.silencio            # se calló y volvió
    assert p.est_marcador(a, b, *resultado) in dicho
    assert P.de_baja(p) == "Dani Quintero" and "Dani Quintero" not in P.disponibles(p, E.AJ.lista("jugadores"))
    p.dia = dia + 1
    p.sis.partido_parado._al_dia(dia + 1)
    assert "El club da el parte de Dani Quintero" in robot.dicho()
    p.dia = dia + 9
    p.sis.partido_parado._al_dia(dia + 9)
    assert not P.de_baja(p) and p.j.grada.baja == {} and "vuelve a entrenar" in robot.dicho()


def test_por_la_radio_tambien_se_cuenta(robot, monkeypatch):
    p = _partida(robot)
    monkeypatch.setattr(P, "lesion", lambda *a: dict(LESION, jugador="", lado="r"))
    k, (a, b) = _dia_de_partido_en_casa(p)
    ME.partido(p, None, k, a, b, radio=True)
    _hasta_el_final(robot)
    assert "un jugador del" in robot.dicho() and not p.j.grada.baja


def test_el_tiempo_segun_el_grado(robot):
    p = _partida(robot)
    _llueve(p)
    assert {(P.por_el_tiempo(p, k) or {"que": ""})["que"] for k in range(300)} == {"", "parada", "retraso"}
    _llueve(p, tormenta=True)
    assert {"suspende", "aplaza"} <= {(P.por_el_tiempo(p, k) or {"que": ""})["que"] for k in range(300)}
    p.cfg["estadio_lluvia"] = "paradas"
    assert {(P.por_el_tiempo(p, k) or {"que": ""})["que"] for k in range(300)} <= {"", "parada", "retraso"}
    p.cfg["estadio_lluvia"] = "no"
    assert not any(P.por_el_tiempo(p, k) for k in range(300))


@pytest.mark.parametrize("que,frase", [("retraso", "40 minutos"), ("parada", "vestuario")])
def test_con_retraso_o_parada_se_acaba_mas_tarde(robot, monkeypatch, que, frase):
    p = _partida(robot, estadio_lesiones="no")
    monkeypatch.setattr(P, "por_el_tiempo", lambda *a: {"que": que, "minuto": 60, "minutos": 40})
    c, _, k = _al_partido(robot, p)
    empieza = p.reloj
    _hasta_el_final(robot)
    assert frase in robot.dicho() and p.reloj - empieza >= 60 * E.AJ("partido_horas") + 39
    assert f"{p.est()['temporada']}:{k}" in p.est()["vistos"] and p.j.grada.vales == 0


@pytest.mark.parametrize("que,frase", [("suspende", "partido suspendido"), ("aplaza", "el partido se aplaza")])
def test_suspendido_o_aplazado_la_entrada_vale_para_otro(robot, monkeypatch, que, frase):
    p = _partida(robot, estadio_lesiones="no")
    with monkeypatch.context() as m:
        m.setattr(P, "por_el_tiempo", lambda *a: {"que": que, "minuto": 60, "minutos": 40})
        _, l, k = _al_partido(robot, p)
        _hasta_el_final(robot)
    assert frase in robot.dicho() and "Final" not in robot.dicho() and p.j.grada.vales == 1
    _entrar(robot, p, l)
    textos = [o.texto for o in robot.app.pila[-1].opciones]
    assert any("parado por la tormenta" in t for t in textos) and not any(t.startswith("Comprar entrada") for t in textos)
    assert any(t.startswith("Entradas que te valen") for t in textos)
    # el siguiente partido en casa, con el vale: gratis, y se gasta
    while robot.app.pila[-1] is not p:
        robot.app.cerrar(robot.app.pila[-1])
    k2 = next(x for x in range(k + 1, p.est_jornadas()) if (p.est_partido_propio(x) or (1, 0))[0] == 0)
    l = _ir(robot, p, "estadio", hora=p.est_minuto() - 30, dia=p.est_dia(k2))
    p.cfg["estadio_lluvia"] = "no"
    dinero = p.j.dinero
    m = ME.entrar_al_partido(p, l, k2, *p.est_partido_propio(k2))
    assert "0 euros" in m.opciones[0].texto
    m.opciones[0].accion()
    assert p.j.dinero == dinero and p.j.grada.vales == 0


def test_con_un_vale_y_dos_entradas_se_paga_una(robot):
    p = _partida(robot)
    p.j.grada.vales = 1
    assert P.a_pagar(p, 12, 2) == 12 and P.a_pagar(p, 12, 1) == 0
    P.gastar_vales(p, 2)
    assert p.j.grada.vales == 0 and P.a_pagar(p, 12, 2) == 24


def test_se_guarda_y_una_partida_de_antes_se_lee():
    j = Jugador()
    j.grada.vales, j.grada.tambor, j.grada.baja = 2, True, {"jugador": "x", "hasta": 5, "dias": 2, "parte": 4}
    k = Jugador()
    k.grada.de_dict(j.grada.a_dict())
    assert k.grada.vales == 2 and k.grada.tambor and k.grada.baja == j.grada.baja
    k = Jugador()
    k.grada.de_dict({})
    assert k.grada.vales == 0 and not k.grada.tambor and k.grada.ultima_expulsion == -1


def test_el_editor_lo_conoce():
    from editor import esquema as ES
    claves = {x["k"] for x in ES.ESQUEMAS["ajuste_partido_parado"]["campos"]}
    assert any(s[0] == "partido_parado" for s in ES.SECCIONES) and set(P.AJ._n) | set(P.AJ._l) <= claves
