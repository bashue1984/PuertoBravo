"""Las cargas de la banda ordinaria no recaen sobre las personas del núcleo."""
import copy
import json
import pytest

from juego import modo_banda as MB, nucleo_estado as NE, sistemas as S, banda_propia, banda_encargos
from juego import nucleo_banda as NB, necesidades_npc as N, reconquista
from pruebas.test_171_reconquista import _asalto
from pruebas.test_182_trucos import _poner
from pruebas.test_183_foro856_banda import _partida, _banda, Azar
from pruebas.test_nucleo_leal import miembro
from pruebas.test_nucleo_lealtad_banda import incorporar


def _mixta(robot, n=3):
    p = _partida(robot, adultos=True, vida_realista=False, encargos_celos=True, banda_viva=True)
    fichas = _banda(p, n=n, barrios=5)
    q = incorporar(p, fichas[0])
    assert MB.elegir(p, "nucleo")
    return p, fichas, q


def test_no_se_paga_ni_se_recorta_incluso_sin_barrios_y_con_caja_vacia(robot):
    p, fichas, q = _mixta(robot, 15)
    f, otro = fichas[:2]
    otro["tarea"] = "vender"
    p.j.dinero, p.bp()["caja"] = 0, 0
    p.j.territorios = p.j.territorios[:1]
    datos = copy.deepcopy(fichas)
    assert p.bp_sueldo(otro) == p.bp_nomina() == 0
    S.paga(p)
    assert p.banda_impago() == ""
    p.j.territorios.clear()
    S.paga(p)
    assert p.j.banda == len(datos) and p.j.banda_gente == datos and q in p.personas
    assert NE.banda(p, f) is NE.ficha(p, q)
    assert not p.j.stats.get("bandas_disueltas") and p.j.dinero == p.bp()["caja"] == 0


def test_en_regular_solo_cobran_los_dos_empleados_y_no_hay_atrasos(robot):
    p, (f, g, h), q = _mixta(robot)
    p.bp()["caja"] = 5
    antes = p.j.dinero
    assert p.bp_pagar_nomina(20) == (0, 0)
    S.paga(p)
    assert p.j.dinero == antes and p.bp()["caja"] == 5
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    assert MB.nucleo(p) and p.bp_nomina() == 0
    assert MB.elegir(p, "regular")
    f, g, h = p.banda_fichas()
    assert p.bp_sueldo(f) == 0 and p.bp_sueldo(dict(f)) > 0
    nomina = p.bp_sueldo(g) + p.bp_sueldo(h)
    assert p.bp_nomina() == nomina > 5
    S.paga(p)
    assert p.j.dinero == antes - nomina + 5 and p.bp()["caja"] == 0


def test_no_se_sienten_desplazados_y_se_conserva_el_trabajo_en_curso(robot):
    p, (f, g, h), q = _mixta(robot)
    encargos = p.sis.banda_encargos
    estado = p.j.banda_encargos
    estado.historial = [dict(id=h["id"], dia=p.dia) for _ in range(5)]
    estado.desplazados[str(f["id"])] = 2
    assert not encargos.desplazado(f)
    encargos._al_dia(p.dia)
    assert not encargos.desplazado(g) and "desplazad" not in encargos.reparto_txt()
    assert [x["lealtad"] for x in (f, g, h)] == [100, 70, 70]
    assert MB.elegir(p, "regular")
    encargos._al_dia(p.dia)
    assert not encargos.desplazado(f) and f["lealtad"] == 100
    assert encargos.desplazado(g) and g["lealtad"] == 70 - banda_encargos.AJ.entero("desplazado_lealtad")


def test_sin_desercion_quejas_ni_candidatos_a_sueldo(robot, monkeypatch):
    p, (f, g, h), q = _mixta(robot)
    p.dia += 90
    p.j.banda_paga = "baja"
    g["lealtad"] = 0
    h.update(rango="novato", meritos=100, lealtad=85)
    p._lealtad_del_dia()
    avisos = []
    for _ in range(banda_propia.AJ.entero("pide_ascenso_dias")):
        p._bp_mando(avisos)
    assert not avisos and h["lealtad"] == 85 and g["lealtad"] == 0
    assert not p.sis.banda_viva.al_repartir(0)
    assert not p.sis.banda_viva.al_matar()
    assert not p._traicion(g) and p.banda_ficha(g["id"]) is g
    monkeypatch.setattr(banda_propia.random, "random", lambda: 0.)
    p._bp_candidatos(avisos)
    assert not p.bp()["candidatos"] and not avisos
    assert MB.elegir(p, "regular")
    p._lealtad_del_dia()
    assert h["lealtad"] < 85 and f["lealtad"] == 100


def test_sede_sin_barrio_sigue_pagando_mantenimiento_pero_no_nominas(robot, monkeypatch):
    p, fichas, q = _mixta(robot)
    p.j.territorios.clear()
    p.bp()["caja"] = 10
    dinero = p.j.dinero
    monkeypatch.setattr(p.sis.sedes, "lista", lambda: [{"nucleo_leal": True}])
    monkeypatch.setattr(p, "bp_mantenimiento", lambda: 12)
    p.dia_banda_propia()
    S.paga(p)
    assert p.bp()["caja"] == 0 and p.j.dinero == dinero - 2
    assert p.j.banda == 3 and q in p.personas


@pytest.mark.parametrize("modo", ["nucleo", "regular"])
def test_proteccion_compartida_tambien_al_enviar_a_defender_el_barrio(robot, monkeypatch, modo):
    p = _partida(robot, permitir_trucos=True)
    f = _banda(p, n=1)[0]
    q = incorporar(p, f)
    _poner(p, "invencible")
    assert MB.elegir(p, modo)
    monkeypatch.setitem(reconquista.AJ.n, "baja_prob", 100)
    _asalto(p, p.j.territorios[0], fuerza=250.)
    ok, texto = p.rec_enviar_gente(Azar(0))
    assert ok and "cae uno" not in texto
    assert not p.fun_caidos() and not q.muerto and NE.banda(p, f) is NE.ficha(p, q)
    assert p.j.banda == 1 and q in p.personas


def test_defensa_con_el_nucleo_no_necesita_banda_ordinaria(robot, monkeypatch):
    p = _partida(robot, permitir_trucos=True)
    p.j.territorios = ["puerto"]
    q = miembro(p)
    NE.ficha(p, q)["vida"]["edad_dias"] = 30 * 365.25
    _poner(p, "invencible")
    assert MB.elegir(p, "nucleo") and p.j.banda == 0
    monkeypatch.setitem(reconquista.AJ.n, "baja_prob", 100)
    _asalto(p, "puerto", fuerza=250.)
    ok, texto = p.rec_enviar_gente(Azar(0))
    assert ok and "el único" in texto and "cae uno" not in texto
    assert p.j.banda == 0 and q in p.personas and not q.muerto


def test_custodia_policial_guarda_el_cuerpo_antes_de_quitarlo_del_mapa(robot):
    p, (f, g, h), q = _mixta(robot)
    p.cfg["detenidos_banda"] = False
    presos, delatores = p._pd_banda_presa()
    assert len(presos) == 1 and not delatores and q not in p.personas
    assert NB.custodia_valida(p, f) and p._rec_efectivos() == 0
    assert N._estado(p)["miembros"][str(f["id"])]["cuerpo"]["tr_bolsillo"] == q.tr_bolsillo
    p.dia = f["det"]["sale"]
    p.dia_detenidos()
    assert p._rec_efectivos() == 1 and not f.get("det")
    assert g["lealtad"] == h["lealtad"] == 70


@pytest.mark.parametrize("riesgo", ["muere", "herido"])
def test_encargo_fallido_no_mata_ni_hiere_a_quien_comparte_invencibilidad(robot, monkeypatch, riesgo):
    p, (f, g, h), q = _mixta(robot)
    p.cfg["permitir_trucos"] = True
    _poner(p, "invencible")
    be = p.sis.banda_encargos
    e = banda_encargos.encargo("recado")
    for k in ("muere", "herido", "detencion"):
        monkeypatch.setitem(e, k, 100 if k == riesgo else 0)
    monkeypatch.setattr(be, "probabilidad", lambda *a: 0)
    f["tarea"] = "vigilar:" + p.j.territorios[0]
    anterior = f["tarea"]
    assert be.mandar(f, e)[0] and q not in p.personas
    assert N._estado(p)["miembros"][str(f["id"])]["cuerpo"]["tr_bolsillo"] == q.tr_bolsillo
    be.volver(be.fuera()[0], azar=Azar(0))
    assert f["tarea"] == anterior and f["baja"] < p.dia
    assert not p.fun_caidos() and NE.banda(p, f) is NE.ficha(p, q)
    assert not p.j.stats.get("bajas_banda") and p.j.banda == 3


def test_proteccion_de_la_casa_sin_paga_ni_despido_en_cualquiera_de_los_modos(robot):
    p, (f, g, h), q = _mixta(robot)
    p.j.dinero, p.j.banco = 0, 0
    p.fp_proteger(g)
    p._fp_guardian_dia()
    assert p.fp_guardian() is g
    assert MB.elegir(p, "regular")
    p.fp_proteger(f)
    p._fp_guardian_dia()
    assert p.fp_guardian() is f
    p.fp_proteger(g)
    p._fp_guardian_dia()
    assert p.fp_guardian() is None


def test_una_acusacion_antigua_no_puede_expulsar_a_un_miembro_del_nucleo(robot):
    p, (f, g, h), q = _mixta(robot)
    bf = p.sis.bajos_fondos
    bf.st().infiltrado = {"id": g["id"], "desde": p.dia}
    dinero = p.j.dinero
    bf.investigar()
    bf.senalar(g)
    assert p.j.dinero == dinero and p.banda_ficha(g["id"]) is g
    assert MB.elegir(p, "regular")
    bf.st().infiltrado = {"id": f["id"], "desde": p.dia - 100}
    bf.senalar(f)
    bf._infiltrado_dia(Azar(0))
    assert not bf.st().infiltrado and p.j.banda == 3
    assert q in p.personas and NE.banda(p, f) is NE.ficha(p, q)
    p.sis.tratos_hampa.casino()["favor"] = {"trabajo": "prueba"}
    assert not p.sis.tratos_hampa.entregar(f)
    assert p.sis.tratos_hampa.casino()["favor"] and p.j.banda == 3


def test_el_parte_de_un_encargo_no_afecta_al_reemplazante(robot):
    p, (f, g, h), q = _mixta(robot)
    be = p.sis.banda_encargos
    assert be.mandar(f, banda_encargos.encargo("recado"))[0]
    parte = dict(be.fuera()[0], id=g["id"])
    g["tarea"] = "encargo:recado"
    antes = dict(g)
    assert not be.volver(parte, azar=Azar(0)) and g == antes
    be._soltar(parte)
    assert g == antes


def test_ni_redada_por_cupo_ni_despido_por_sisa_anterior(robot, monkeypatch):
    p, fichas, q = _mixta(robot, n=11)
    f = fichas[0]
    avisos = []
    monkeypatch.setattr(banda_propia.random, "random", lambda: 0.)
    monkeypatch.setattr(banda_propia.random, "choice", lambda xs: xs[0])
    p._bp_policia(avisos)
    assert not avisos and not any(x.get("detenido") for x in fichas)
    assert MB.elegir(p, "regular")
    x = {"id": f["id"], "n": f["n"], "euros": 300}
    p.j.banda_negocios.pillados.append(x)
    assert not p.sis.banda_negocios.resolver(x, "echar") and not p.j.banda_negocios.pillados
    p._bp_policia(avisos)
    assert not f.get("detenido") and avisos and any(g.get("detenido") for g in fichas[1:])
    assert q in p.personas and NE.banda(p, f) is NE.ficha(p, q) and p.j.banda == 11
