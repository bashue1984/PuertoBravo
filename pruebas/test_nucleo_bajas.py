"""La muerte real cierra el cuerpo; dejar el empleo conserva al miembro vivo."""
import copy
import json

import pytest

from juego import banda_propia as BP, banda_tareas as BT
from juego import ciclo_vida as C, necesidades_npc as N, nucleo_estado as NE
from juego import nucleo_espiritu as NS, nucleo_baja as NM, sistemas as S
from juego.entidades import Persona
from pruebas.test_183_foro856_banda import _partida, _banda, Azar
from pruebas.test_nucleo_lealtad_banda import incorporar
from pruebas.test_nucleo_salida_banda import retrato


def escenario(robot, ausente=False, puesto=True):
    p = _partida(robot, adultos=True, permitir_trucos=False, vida_realista=False,
                 detenidos_banda=False, funerales_banda=True, banda_heridos="realista")
    if puesto:
        f = _banda(p, n=1)[0]
        q = incorporar(p, f)
    else:
        f = None
        q = Persona("aliado", *p.pos(), "Guardaespaldas del núcleo")
        q.ficha = {"confianza": 100}
        p.personas.append(q)
        assert p.sis.nucleo.agregar(q)
    q.salud, q.punteria, q.arma = 47., .87, "pistola"
    q.dinero = 71
    q.tr_bolsillo = {"dinero": 71, "municion": 3,
                    "objetos": [{"tipo": "arma", "id": "escopeta", "municion": 2,
                                 "metadatos": {"origen": "propio"}, "robado": False}],
                    "arma_metadatos": {"origen": "propio"}}
    if ausente:
        S.despedir(p)
        assert q not in p.personas
    return p, f, q


def muerte_abstracta(p, f, ruta, monkeypatch):
    if ruta == "defensa":
        f["tarea"] = "defender:" + p.j.territorios[0]
        monkeypatch.setitem(BP.AJ.n, "defender_repele", 100)
        monkeypatch.setitem(BP.AJ.n, "defender_muere", 100)
        return p.bp_repele(p.j.territorios[0], "Banda rival", Azar(0))
    f["tarea"] = "venganza:rival"
    monkeypatch.setitem(BT.AJ.n, "venganza_prob", 0)
    monkeypatch.setitem(BT.AJ.n, "venganza_muere", 100)
    return p.sis.banda_tareas._venganza(f, "Banda rival", Azar(0))


def actuales(p, ident):
    return [q for q in N.actores(p) if NE.identidad(p, q) == ident]


def comprobar_baja(p, f, q, bolsillo, objetos, dinero):
    r = NE.ficha(p, q)
    assert r["vida"]["muerto"], "CORE_DEATH_CLOSE"
    assert "patrimonio" in r, "CORE_DEATH_ESTATE"
    assert r["patrimonio"]["tr_bolsillo"] == bolsillo and r["patrimonio"]["arma"] == "pistola"
    assert r["patrimonio"]["dinero"] == 71
    assert r["baja_banda"]["cuerpo"] == r["cuerpo"] and r["baja_banda"]["necesidades_id"] == q.necesidades_id
    assert p.j.dinero == dinero and p.objetos == objetos
    assert not actuales(p, r["cuerpo"]) and not NS.entrar(p, r["vida"]) and not NS.reencarnar(p, r["vida"])
    if f:
        assert p.banda_ficha(f["id"]) is None and p.j.banda == 0
        assert str(f["id"]) not in N._estado(p)["miembros"]
        assert len(p.fun_caidos()) == 1 and p.fun_caidos()[0]["n"] == f["n"]
    patrimonio = copy.deepcopy(r["patrimonio"])
    for _ in range(2):
        C._botin(p, q, r["vida"])
    assert r["patrimonio"] == patrimonio and p.objetos == objetos and p.j.dinero == dinero
    ident = r["cuerpo"]
    datos = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(datos)
    p = p.app.partida
    r = NE.ficha(p, ident)
    assert r["vida"]["muerto"] and r["patrimonio"] == patrimonio
    assert not actuales(p, ident)
    S.llamar(p)
    assert not actuales(p, ident) and p.j.dinero == dinero
    return p, r


@pytest.mark.parametrize("ausente", [False, True])
@pytest.mark.parametrize("ruta", ["defensa", "venganza"])
def test_muerte_abstracta_cierra_cuerpo_y_conserva_patrimonio_una_vez(robot, monkeypatch, ruta, ausente):
    p, f, q = escenario(robot, ausente)
    bolsillo, objetos, dinero = copy.deepcopy(q.tr_bolsillo), list(p.objetos), p.j.dinero
    assert muerte_abstracta(p, f, ruta, monkeypatch)
    assert NE.ficha(p, q)["baja_banda"]["causa"] == ("defensa_barrio" if ruta == "defensa" else "venganza")
    if not ausente:
        assert q.muerto and q.salud == 0
    funerales = copy.deepcopy(p.fun_caidos(False))
    total = p.j.stats.get("bajas_banda", 0)
    p.sis.banda_tareas._venganza(f, "Banda rival", Azar(0))
    assert p.fun_caidos(False) == funerales and p.j.stats.get("bajas_banda", 0) == total
    comprobar_baja(p, f, q, bolsillo, objetos, dinero)


@pytest.mark.parametrize("puesto", [False, True])
def test_remate_real_de_noqueado_no_revive_ni_pierde_el_patrimonio(robot, puesto):
    p, f, q = escenario(robot, puesto=puesto)
    bolsillo, objetos, dinero = copy.deepcopy(q.tr_bolsillo), list(p.objetos), p.j.dinero
    p.sis.heridos.herir(q, 100)
    assert not q.muerto and q.salud == 0 and q.noqueado > 0
    p.sis.heridos.herir(q, 1)
    assert q.muerto and q.noqueado == 0
    prueba = copy.deepcopy(NE.ficha(p, q)["baja_banda"])
    funerales = copy.deepcopy(p.fun_caidos(False))
    p.sis.heridos._muere(q)
    assert NE.ficha(p, q)["baja_banda"] == prueba and p.fun_caidos(False) == funerales
    comprobar_baja(p, f, q, bolsillo, objetos, dinero)


@pytest.mark.parametrize("ausente", [False, True])
def test_banda_echar_nativa_retirada_viva_conserva_cuerpo_y_bienes(robot, ausente):
    p, f, q = escenario(robot, ausente)
    ident, bienes = NE.identidad(p, q), copy.deepcopy(q.tr_bolsillo)
    assert p.banda_echar(f["id"])
    assert not NE.ficha(p, ident)["vida"].get("muerto")
    assert "patrimonio" not in NE.ficha(p, ident) and not p.fun_caidos()
    if not ausente:
        assert q in p.personas and not q.de_banda, "CORE_DIRECT_RETIREMENT"
    datos = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(datos)
    p = p.app.partida
    gente = actuales(p, ident)
    assert len(gente) == 1 and gente[0].tr_bolsillo == bienes
    assert not gente[0].muerto and not getattr(gente[0], "de_banda", False)


@pytest.mark.parametrize("fallo", ["marcador", "necesidades", "custodia"])
def test_retirada_directa_rechaza_prueba_invalida_o_custodia_antes_de_cambios(robot, fallo):
    p, f, q = escenario(robot, ausente=fallo == "necesidades")
    if fallo == "marcador":
        f["nucleo_cuerpo_inicial"] = "otra-persona"
    elif fallo == "necesidades":
        N._estado(p)["miembros"][str(f["id"])]["cuerpo"]["necesidades_id"] = "otra-persona"
    else:
        assert p.det_detener(f, "golpe")
    antes = retrato(p)
    assert p.banda_echar(f["id"]) is False
    assert retrato(p) == antes


@pytest.mark.parametrize("ruta", ["defensa", "venganza"])
def test_muerte_sin_prueba_no_cambia_cuerpo_bienes_ni_funeral(robot, monkeypatch, ruta):
    p, f, q = escenario(robot, ausente=True)
    # Preparar los datos del trabajo antes de tomar la imagen de estado.
    f["tarea"] = ("defender:" + p.j.territorios[0]) if ruta == "defensa" else "venganza:rival"
    N._estado(p)["miembros"][str(f["id"])]["cuerpo"]["necesidades_id"] = "otra-persona"
    antes = retrato(p)
    assert not muerte_abstracta(p, f, ruta, monkeypatch)
    assert retrato(p) == antes and not q.ciclo_vida.get("muerto")


def test_espiritu_no_entra_en_la_liquidacion_de_una_muerte_fisica(robot):
    p, f, q = escenario(robot)
    assert NS.entrar(p, q)
    antes = retrato(p)
    assert not NM.morir(p, f, "violencia", actor=q)
    assert retrato(p) == antes and not q.muerto
