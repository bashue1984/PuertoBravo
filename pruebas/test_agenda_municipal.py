"""Un salón con dos solicitudes: la entrevista no compromete arcas ni resuelve la agenda."""
import copy
import json

import pygame
import pytest

from juego import agenda_municipal as AM, alcaldia as AL, i18n, menus_alcaldia as M
from juego.menus import Menu
from pruebas.test_184_alcalde import _partida, _alcalde, _candidato, Azar, PUEBLO, PB
from pruebas.test_historica import pasado, ir
from pruebas.test_reloj_epocas import base


class PrimeroElSalon(Azar):
    def choice(self, opciones):
        return next(a for a in opciones if a["id"] == AM.SALON)


def elegir(robot, prefijo):
    m = robot.app.pila[-1]
    assert isinstance(m, Menu)
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto.startswith(prefijo))
    accion = m.opciones[m.i].accion
    robot.tecla(pygame.K_RETURN)
    return accion


def agenda(p):
    l = _alcalde(p)
    p.cfg["alcaldia_asuntos"] = "normal"
    p._alc_nuevo_asunto(PUEBLO, rng=PrimeroElSalon())
    [(k, a, d)] = p.alc_asuntos(PUEBLO, movil=True)
    assert k == 0 and a is l["asuntos"][0] and d["id"] == AM.SALON
    assert a["plazo"] == p.dia + AL.AJ.entero("asunto_plazo")
    return l, a, d


@pytest.mark.parametrize("i,coste", [(0, 600), (1, 0), (2, 150), (3, 0)])
def test_el_movil_mueve_la_opinion_y_publica_una_vez_en_el_municipio_correcto(robot, i, coste):
    p = _partida(robot, periodico_manana=True)
    assert p.mundo.id != PUEBLO
    l, a, d = agenda(p)
    arcas, dinero, grupos = l["arcas"], p.j.dinero, dict(l["grupos"])
    M.menu_despacho(p, PUEBLO, movil=True)
    elegir(robot, "Agenda de ")
    menu = robot.app.pila[-1]
    elegir(robot, d["texto"])
    op = d["opciones"][i]
    repetir = elegir(robot, op["texto"])
    if coste:
        assert l["arcas"] == arcas and l["asuntos"] == [a] and l["grupos"] == grupos
        confirmar = elegir(robot, "Sí, confirmar el gasto")
        confirmar()
    repetir()
    assert p.app.pila[-1] is menu and not l["asuntos"]
    assert l["arcas"] == arcas - coste and p.j.dinero == dinero
    assert l["grupos"] != grupos
    for g, antes in grupos.items():
        assert l["grupos"][g] == pytest.approx(round(antes + op.get("aprobacion", 0) + op["grupos"].get(g, 0), 1))
    assert not p._alc_vale(PUEBLO, d)
    [r] = p.pe_registro(p.dia, "asunto_municipal")
    assert r["mapa"] == PUEBLO and r["barrio"] == "" and r["n"] == 1
    assert p.alc_nombre_loc(PUEBLO) in r["texto"] and op["resultado"] in r["texto"]
    assert p.po_noticias().count(r["texto"]) == 1
    assert p.po_muro().count(r["texto"]) == 1
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p
    p.dia += 1
    p.pe_dia()
    p._po_al_periodico()
    p._po_al_periodico()
    assert p.pe_diario()["secciones"]["sociedad"].count(r["texto"]) == 1


def test_al_vencer_una_vez_se_ignora_el_mismo_expediente_incluso_tras_cargar(robot):
    p = _partida(robot)
    l, a, d = agenda(p)
    p.cargar_dict(json.loads(json.dumps(p.a_dict())))
    l = p.alc_l(PUEBLO)
    [actual] = l["asuntos"]
    assert actual == a and actual is not a
    assert not p.alc_resolver_asunto(PUEBLO, 0, 0, a)
    p.dia = actual["plazo"]
    p._alc_vencidos(PUEBLO)
    assert l["asuntos"] == [actual]
    antes = l["arcas"], p.alc_aprobacion(PUEBLO)
    p.dia += 1
    assert not p.alc_resolver_asunto(PUEBLO, 0, 0, actual)
    p._alc_vencidos(PUEBLO)
    p._alc_vencidos(PUEBLO)
    assert not l["asuntos"] and l["arcas"] == antes[0]
    assert p.alc_aprobacion(PUEBLO) == pytest.approx(antes[1] - 2)
    [r] = p.pe_registro(p.dia, "asunto_municipal")
    assert r["n"] == 1 and "venció el plazo" in r["texto"]
    assert d["opciones"][d["ignorar"]]["resultado"] in r["texto"]


def test_un_menu_antiguo_no_decide_sobre_la_siguiente_peticion(robot):
    p = _partida(robot)
    l, a, d = agenda(p)
    p._alc_nuevo_asunto(PUEBLO, rng=Azar())
    otra = l["asuntos"][1]
    M.menu_asuntos(p, PUEBLO, movil=True)
    elegir(robot, d["texto"])
    p.dia = a["plazo"] + 1
    otra["plazo"] = p.dia + 1
    p._alc_vencidos(PUEBLO)
    antes = l["arcas"]
    elegir(robot, d["opciones"][0]["texto"])
    assert l["asuntos"] == [otra] and l["arcas"] == antes


@pytest.mark.parametrize("modo", ["servidor", "solo_noticias", "candidatura", "sin_cargo"])
def test_no_se_resuelve_sin_autoridad_local(robot, modo):
    p = _partida(robot)
    l, a, d = agenda(p)
    antes = l["arcas"]
    if modo == "servidor":
        p.en_servidor = True
    elif modo == "solo_noticias":
        p.cfg["politica_municipal"] = "noticias"
    elif modo == "candidatura":
        p.cfg["alcaldia"] = "candidatura"
    else:
        p.alc_dimitir(PUEBLO)
    try:
        assert not p._alc_vale(PUEBLO, d) and not p.alc_asuntos(PUEBLO)
        assert not p.alc_resolver_asunto(PUEBLO, 0, 0, a)
        assert l["arcas"] == antes and not p.pe_registro(p.dia, "asunto_municipal")
    finally:
        p.en_servidor = False


def test_pausa_del_presente_no_replica_la_agenda_en_1929(robot):
    p = base(robot, politica_municipal="efectos", alcaldia="todo")
    _, a, d = agenda(p)
    pendiente = dict(a)
    pasado(p)
    assert AL.loc_def(p, p.mundo.id) is None and not p._alc_vale(p.mundo.id, d)
    assert not p.alc_asuntos(PUEBLO) and not p.alc_resolver_asunto(PUEBLO, 0, 0)
    p.pasar_horas(26)
    ir(p, "casa_abuela")
    [(k, a, d)] = p.alc_asuntos(PUEBLO)
    assert a == pendiente and p.dia == pendiente["dia"]
    assert p.alc_resolver_asunto(PUEBLO, k, 2, a) == d["opciones"][2]["resultado"]


def test_entrevista_solo_en_campana_sin_reservar_sala_ni_adjudicar_votos(robot):
    p = _partida(robot)
    def preguntas():
        return [q for q in p.alc_preguntas("radio", 100, Azar()) if q["id"] == AM.ENTREVISTA]
    assert not preguntas()
    _candidato(p)
    l = p.alc_l(PUEBLO)
    l["eleccion"] = p.dia + 2
    p._alc_dia_elecciones(PUEBLO, rng=Azar())
    [q] = preguntas()
    votos = p.alc_campana(PUEBLO)["apoyo"]
    antes, arcas = dict(votos), l["arcas"]
    assert not p.alc_responder(PB, q["id"], 0) and votos == antes
    fuerza = []
    M._preguntas(p, PUEBLO, [q], 1., fuerza.append)
    repetir = elegir(robot, q["respuestas"][0]["texto"])
    repetir()
    assert fuerza == [1.] and votos[AL.JUG] > antes[AL.JUG]
    assert all(votos[k] == v for k, v in antes.items() if k != AL.JUG)
    assert l["arcas"] == arcas and not l["asuntos"] and p.alc_en_campana(PUEBLO)
    assert not p.pe_registro(p.dia, "asunto_municipal")


def test_traduccion_de_opciones_resultados_y_entrevista(robot, monkeypatch):
    _partida(robot)
    datos = copy.deepcopy([AL.asunto_def(AM.SALON), AL.pregunta_def(AM.ENTREVISTA)])
    monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
    try:
        i18n.cargar()
        a, q = i18n.traducir_datos(copy.deepcopy(datos))
        assert a["texto"].startswith("Two council coalitions") and q["texto"].startswith("The Beacon")
        assert all(op[k] != original[k] for op, original in zip(a["opciones"], datos[0]["opciones"])
                   for k in ("texto", "resultado"))
        assert all(op["texto"] != original["texto"] for op, original in zip(q["respuestas"], datos[1]["respuestas"]))
        assert i18n.tr("En {loc}, venció el plazo. {resultado}") == "In {loc}, the deadline passed. {resultado}"
    finally:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "es")
        i18n.cargar()
