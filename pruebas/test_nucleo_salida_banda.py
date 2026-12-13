"""Disolución, recuento y custodia conservan a la persona, no solo su alias."""
import copy
import json

import pytest

from juego import sistemas as S, nucleo_estado as NE, necesidades_npc as N
from juego import nucleo_espiritu as NS, ciclo_vida as C
from juego.entidades import Persona
from pruebas.test_183_foro856_banda import _partida, _banda
from pruebas.test_nucleo_lealtad_banda import incorporar


def escenario(robot, estado="vivos"):
    p = _partida(robot, adultos=True, permitir_trucos=False, vida_realista=False, detenidos_banda=False)
    fichas = _banda(p, n=3)
    gente = [incorporar(p, f) for f in fichas[:2]]
    for i, q in enumerate(gente):
        q.salud, q.punteria = 47. - i, .87 + i / 100
        q.tr_bolsillo["dinero"] = q.dinero = 71 + i
        q.tr_bolsillo["municion"] = 3 + i
    if estado != "vivos":
        S.despedir(p)
        if estado == "mixto":
            fichas[1]["baja"] = p.dia + 1
            assert S.llamar(p)[0] >= 1
            gente[0] = next(q for q in N.actores(p) if NE.ficha(p, q) is NE.banda(p, fichas[0]))
    p.bp()["caja"], p.bp()["invertido"] = 1200, 2000
    return p, fichas, gente


def retrato(p):
    return copy.deepcopy((p.j.dinero, p.j.territorios, p.j.banda_gente, p.j.banda_propia,
                          p._necesidades_npc, p.j.comunidad.nucleo, p.j.stats))


def actuales(p, ident):
    return [q for q in N.actores(p) if C.cuerpo(p, q)["id"] == ident]


@pytest.mark.parametrize("estado", ["vivos", "ausentes", "mixto"])
def test_disolver_preserva_nucleo_y_paga_una_sola_vez(robot, estado):
    p, fichas, gente = escenario(robot, estado)
    ids = [NE.banda(p, f)["cuerpo"] for f in fichas[:2]]
    bienes = [copy.deepcopy(q.tr_bolsillo) for q in gente]
    dinero = p.j.dinero
    devolucion = p.bp_devolucion()
    contador = p.j.stats.get("bandas_disueltas", 0)
    texto = p.bp_disolver()
    assert texto and p.j.banda == 0 and p.j.banda_gente == []
    assert p.j.dinero == dinero + 1200 + devolucion
    assert p.j.stats["bandas_disueltas"] == contador + 1
    assert all(NE.ficha(p, ident) is not None for ident in ids)
    assert not N._estado(p)["miembros"]
    pagado = p.j.dinero
    p.bp_disolver()
    assert p.j.dinero == pagado and p.j.stats["bandas_disueltas"] == contador + 1
    datos = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(datos)
    p = p.app.partida
    for i, ident in enumerate(ids):
        actores = actuales(p, ident)
        assert len(actores) == 1 and actores[0].tr_bolsillo == bienes[i]
        assert actores[0].salud == 47. - i and not getattr(actores[0], "de_banda", False)


def test_disolver_falla_antes_de_tocar_personas_barrios_o_caja(robot):
    p, fichas, gente = escenario(robot, "ausentes")
    fila = N._estado(p)["miembros"][str(fichas[1]["id"])]
    fila["cuerpo"]["necesidades_id"] = "otra-persona"
    antes = retrato(p)
    p.bp_disolver()
    assert retrato(p) == antes
    assert p.j.banda == 3 and not actuales(p, C.cuerpo(p, gente[0])["id"])


def test_perder_territorios_no_descarta_los_cuerpos_ni_repite_reembolsos(robot):
    p, fichas, gente = escenario(robot)
    ids = [C.cuerpo(p, q)["id"] for q in gente]
    p.j.territorios = []
    S.paga(p)
    assert p.j.banda == 0 and all(len(actuales(p, ident)) == 1 for ident in ids)
    antes = (p.j.dinero, p.j.stats["bandas_disueltas"])
    S.paga(p)
    assert (p.j.dinero, p.j.stats["bandas_disueltas"]) == antes


@pytest.mark.parametrize("prueba_valida", [True, False])
def test_reconciliar_cuenta_no_borra_el_nucleo(robot, prueba_valida):
    p, fichas, gente = escenario(robot, "ausentes")
    if not prueba_valida:
        N._estado(p)["miembros"][str(fichas[1]["id"])]["cuerpo"]["necesidades_id"] = "ajeno"
    antes = retrato(p)
    ids = [C.cuerpo(p, q)["id"] for q in gente]
    p.j.banda = 0
    p.banda_fichas()
    if not prueba_valida:
        assert p.j.banda == 3 and retrato(p) == antes
        return
    assert p.j.banda == 0 and p.j.banda_gente == []
    datos = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(datos)
    p = p.app.partida
    assert all(len(actuales(p, ident)) == 1 for ident in ids)


def detener_vigilante(p, f):
    papel = {"ficha": f, "efecto": "vigilante", "fuera": False}
    g = {"llegado": False, "nivel": 0, "fallos": {"vigilante_detenido": True, "vigilante": "dormido"},
         "detenidos": [], "papeles": {"vigilante": papel}}
    p.golpe = g
    p._golpe_llegan(g)
    p.golpe = None
    return g


def test_arresto_sin_opcion_conserva_custodia_y_libera_el_mismo_cuerpo(robot):
    p, fichas, gente = escenario(robot)
    f, q = fichas[0], gente[0]
    ident, bolsillo = C.cuerpo(p, q)["id"], copy.deepcopy(q.tr_bolsillo)
    detener_vigilante(p, f)
    assert f in p.j.banda_gente and q not in p.personas and not q.muerto
    assert f["det"]["nucleo"]["miembro"] == NE.ficha(p, ident)["id"]
    assert not actuales(p, ident)
    assert not p.det_activo() and S.llamar(p)[0] <= 1
    detencion = copy.deepcopy(f["det"])
    p.det_quitar_sin_opcion()
    assert f["det"] == detencion
    antes = retrato(p)
    p.bp_disolver()
    assert retrato(p) == antes, "La disolución no debe liberar la custodia"
    p.dia = f["det"]["sale"] - 1
    p.dia_detenidos()
    assert "det" in f
    p.dia += 1
    p.dia_detenidos()
    assert "det" not in f and f["lealtad"] == fichas[1]["lealtad"] == 100
    S.llamar(p)
    actores = actuales(p, ident)
    assert len(actores) == 1 and actores[0].tr_bolsillo == bolsillo and actores[0].salud == 47.
    assert p.j.banda == 3


def test_prueba_custodia_erronea_no_cobra_fianza_ni_libera(robot):
    p, fichas, gente = escenario(robot)
    f = fichas[0]
    detener_vigilante(p, f)
    N._estado(p)["miembros"][str(f["id"])]["nucleo_custodia"] = "otro-recibo"
    antes = retrato(p)
    assert not p.det_pagar_fianza(f)[0]
    assert retrato(p) == antes
    p.dia = f["det"]["sale"]
    p.dia_detenidos()
    assert "det" in f and not actuales(p, C.cuerpo(p, gente[0])["id"])


def test_arresto_ordinario_sin_opcion_conserva_la_regla_nativa(robot):
    p = _partida(robot, adultos=True, detenidos_banda=False)
    f = _banda(p, n=1)[0]
    q = p.crear_aliado()
    q.de_banda, q.bid = True, f["id"]
    detener_vigilante(p, f)
    assert p.j.banda == 0 and q not in p.personas and not p.j.banda_gente


def test_recibo_de_retiro_sobrevive_reencarnacion_y_guardados(robot):
    p, fichas, gente = escenario(robot, "ausentes")
    r = NE.banda(p, fichas[0])
    antiguo, bolsillo = r["cuerpo"], copy.deepcopy(gente[0].tr_bolsillo)
    p.bp_disolver()
    recibo = r["retiro_banda"]["recibo"]
    assert NS.entrar(p, r["vida"]) and NS.reencarnar(p, r["vida"])
    assert r["retiro_banda"]["recibo"] == recibo and r["cuerpo"] != antiguo
    datos = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(datos)
    p = p.app.partida
    actores = actuales(p, r["cuerpo"])
    assert len(actores) == 1 and actores[0].tr_bolsillo == bolsillo
    assert C.edad(p, actores[0]) == 18 and not actuales(p, antiguo)
    datos = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(datos)
    assert len(actuales(p.app.partida, r["cuerpo"])) == 1


def test_rescate_pendiente_no_libera_otra_persona_con_bid_reutilizado(robot, monkeypatch):
    p, fichas, gente = escenario(robot)
    f = fichas[0]
    detener_vigilante(p, f)
    misiones = []
    monkeypatch.setattr(p, "_empezar_repetible", lambda m: misiones.append(m))
    assert p.det_asaltar(f, "comisaria")
    nuevo = p._ficha_banda(nombre="Otra persona")
    nuevo["id"], nuevo["det"] = f["id"], copy.deepcopy(f["det"])
    nuevo["det"].pop("nucleo")
    p.j.banda_gente[p.j.banda_gente.index(f)] = nuevo
    antes = copy.deepcopy((nuevo, p.j.stats))
    misiones[0]["al_completar"]()
    assert (nuevo, p.j.stats) == antes and "det" in nuevo


def test_fianza_real_libera_una_vez_y_conserva_los_bienes(robot):
    p, fichas, gente = escenario(robot)
    f, q = fichas[0], gente[0]
    ident, bolsillo = C.cuerpo(p, q)["id"], copy.deepcopy(q.tr_bolsillo)
    detener_vigilante(p, f)
    dinero, precio = p.j.dinero, p.det_fianza(f)
    assert p.det_pagar_fianza(f)[0]
    assert p.j.dinero == dinero - precio and "det" not in f
    assert not p.det_pagar_fianza(f)[0] and p.j.dinero == dinero - precio
    S.llamar(p)
    assert len(actuales(p, ident)) == 1 and actuales(p, ident)[0].tr_bolsillo == bolsillo


def test_arresto_sin_prueba_no_recurre_a_borrar_la_ficha(robot):
    p, fichas, gente = escenario(robot, "ausentes")
    f = fichas[0]
    N._estado(p)["miembros"][str(f["id"])]["cuerpo"]["necesidades_id"] = "ajeno"
    antes = retrato(p)
    g = detener_vigilante(p, f)
    assert retrato(p) == antes and f in p.j.banda_gente and "det" not in f
    assert not g["papeles"]["vigilante"]["fuera"] and not g["detenidos"]


@pytest.mark.parametrize("defecto", ["marcador", "sin_marcas"])
def test_procedencia_nucleo_danada_no_se_trata_como_persona_ordinaria(robot, defecto):
    p, fichas, gente = escenario(robot, "ausentes")
    f = fichas[1]
    if defecto == "marcador":
        f["nucleo_cuerpo_inicial"] = "cuerpo-ajeno"
    else:
        f.pop("nucleo_persona")
        f.pop("nucleo_cuerpo_inicial")
    assert NE.banda(p, f) is None
    antes = retrato(p)
    p.bp_disolver()
    assert retrato(p) == antes, "CORE_PROVENANCE_PREFLIGHT"
    p.j.banda = 0
    p.banda_fichas()
    assert p.j.banda == 3 and retrato(p) == antes, "CORE_PROVENANCE_PREFLIGHT"


def test_custodia_con_procedencia_danada_no_cobra_ni_pierde_el_recibo(robot):
    p, fichas, gente = escenario(robot)
    f = fichas[0]
    detener_vigilante(p, f)
    f["nucleo_cuerpo_inicial"] = "cuerpo-ajeno"
    antes = retrato(p)
    assert not p.det_pagar_fianza(f)[0]
    p.det_quitar_sin_opcion()
    assert retrato(p) == antes and "det" in f, "CORE_PROVENANCE_CUSTODY"
    p.dia = f["det"]["sale"]
    p.dia_detenidos()
    assert retrato(p) == antes and "det" in f, "CORE_PROVENANCE_CUSTODY"


@pytest.mark.parametrize("opcion", [False, True])
def test_arresto_con_procedencia_danada_no_borra_cuerpo_ni_puesto(robot, opcion):
    p, fichas, gente = escenario(robot)
    p.cfg["detenidos_banda"] = opcion
    f, q = fichas[0], gente[0]
    f["nucleo_cuerpo_inicial"] = "cuerpo-ajeno"
    antes = retrato(p)
    assert not p.det_detener(f, "prueba")
    g = detener_vigilante(p, f)
    assert retrato(p) == antes and q in p.personas and f in p.j.banda_gente
    assert not g["detenidos"] and not g["papeles"]["vigilante"]["fuera"]


def test_bid_reutilizado_tras_retiro_verificado_sigue_siendo_ordinario(robot):
    p, fichas, gente = escenario(robot)
    bid = fichas[0]["id"]
    p.bp_disolver()
    p.j.banda, p.j.banda_nombre = 1, "Nueva banda"
    nuevos = p.banda_fichas()
    assert nuevos[0]["id"] == bid and NE.banda(p, nuevos[0]) is None
    contador = p.j.stats["bandas_disueltas"]
    p.bp_disolver()
    assert p.j.banda == 0 and p.j.stats["bandas_disueltas"] == contador + 1
    assert all(q in p.personas and NE.miembro(p, q) for q in gente)


def test_preflight_fallido_no_inicializa_cuerpo_ni_alias_social_del_testigo(robot):
    p, fichas, gente = escenario(robot, "ausentes")
    testigo = Persona("civil", *p.pos(), "Testigo sin cuerpo enlazado")
    contactos = p.dato_adulto("personas")
    if contactos:
        testigo.ficha = {"contacto_id": contactos[0]["id"]}
    p.personas.append(testigo)
    assert not getattr(testigo, "ciclo_vida", None)
    atributos = dict(testigo.__dict__)
    sociales = copy.deepcopy(p.j.ciclo_vida.get("sociales", {}))
    N._estado(p)["miembros"][str(fichas[1]["id"])]["cuerpo"]["necesidades_id"] = "ajeno"
    antes = retrato(p)
    p.bp_disolver()
    assert testigo.__dict__ == atributos, "CORE_PREFLIGHT_READ_ONLY"
    assert p.j.ciclo_vida.get("sociales", {}) == sociales, "CORE_PREFLIGHT_READ_ONLY"
    assert retrato(p) == antes
