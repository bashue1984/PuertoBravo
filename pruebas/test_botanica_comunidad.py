"""Diario local, existencias reales y una única afección ficticia por ración maldita."""
import json

import pygame
import pytest

from juego import botanica_comunidad as B, comida_lotes as L, ciclo_vida as C, menus_granja
from pruebas.test_182_trucos import _elegir, _poner
from pruebas.test_campo_cultivos import _campo, _cultivo, _partida
from pruebas.test_comida_peligrosa import base, persona, impactar, lote


def _granja(robot, monkeypatch):
    p = base(robot, monkeypatch, ganaderia=True, granja=True)
    p.j.mundo_vida.granja = True
    return p


def _apunte(p):
    p.sis.ganaderia._entrada("conejo").update(adultos=2, enfermo=1)
    p.sis.ganaderia.ver_estado()
    assert B.diario(p) == {"ganado": p.dia}


def test_se_anota_al_leer_un_caso_real_y_solo_una_vez(robot, monkeypatch):
    p = _granja(robot, monkeypatch)
    r = p.sis.ganaderia._entrada("conejo")
    r.update(adultos=0, enfermo=1)
    p.sis.ganaderia.ver_estado()
    r.update(adultos=2, enfermo=0, salud=30)
    p.sis.ganaderia.ver_estado()
    assert not B.desbloqueada(p)
    r["enfermo"] = 1
    menus_granja.menu(p)
    _elegir(robot, "Botánica y diario")
    assert not B.desbloqueada(p)
    _elegir(robot, "Consultar el estado del ganado")
    assert B.diario(p) == {"ganado": 20} and "conejos" in robot.dicho()
    p.dia += 1
    p.sis.ganaderia.opciones_campo(lambda texto, accion, **kw: accion)[0]()
    assert B.diario(p) == {"ganado": 20}
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    assert B.diario(p.app.partida) == {"ganado": 20}


def test_la_parcela_no_revela_danos_ocultos(robot):
    p = _partida(robot, sanidad_cultivos="normal", comida_peligrosa=True)
    p.parcela_alquilar(_campo())
    p.parcela_sembrar(_cultivo("tomate"))
    s = p.sis.sanidad_cultivos
    s.st.plaga, s.st.plaga_vista = 15., False
    assert any(o.texto == "Botánica y diario de la granja" for o in s.opciones_parcela(lambda: None))
    s.ver_estado()
    assert not B.desbloqueada(p)
    s.inspeccionar()
    assert s.st.plaga_vista and B.diario(p) == {"cultivo": p.dia}


def test_carne_de_la_cesta_podrida_y_envenenada_no_se_duplica(robot, monkeypatch):
    p = _granja(robot, monkeypatch)
    p.j.ganaderia.carne = {"vaca": 2.}
    cesta = p.sis.despensa_campo
    entrada = next(e for e, n in cesta.entradas() if e.get("clave") == "vaca" and e["origen"] == "carne")
    assert cesta.llevar(entrada, 2) == 2
    fresca, = p.j.encima
    assert fresca["id"] == "carne_picada" and fresca["n"] == 2
    B.menu(p)
    _elegir(robot, "Lote 1.")
    _elegir(robot, "Echar a perder una ración")
    assert fresca["n"] == 1 and not L.caducado(p, fresca)
    robot.tecla(pygame.K_ESCAPE)
    _elegir(robot, "Lote 2 de comida podrida")
    _elegir(robot, "Envenenar una ración")
    mala, = [x for x in p.j.encima if L.caducado(p, x)]
    assert L.envenenado(mala) and mala["n"] == 1 and len(p.j.encima) == 2
    assert p.tirar_caducado(p.j.encima) == [] and p.comer_lote(p.j.encima, mala) is None


def test_maldicion_respeta_la_custodia_y_solo_afecta_a_quien_come(robot, monkeypatch):
    p = _granja(robot, monkeypatch)
    cp = p.sis.comida_peligrosa
    r = lote(p, 3, 19)
    assert not cp.maldecir(r)
    _apunte(p)
    saldo = p.j.dinero
    cp.menu(r)
    _elegir(robot, "Maldición brava")
    robot.tecla(pygame.K_ESCAPE)
    marcada, = [x for x in p.j.encima if L.maldita(x)]
    assert r["n"] == 2 and marcada["n"] == 1 and marcada["cad"] == 19
    assert not L.envenenado(marcada) and not cp.alterar(marcada) and p.j.dinero == saldo
    otro, q = persona(p, p.j.x + 6), persona(p)
    impactar(p, q, marcada)
    assert not C.cuerpo(p, q)["enfermedad"]
    cp.tiempo(1)
    enfermedad = C.cuerpo(p, q)["enfermedad"]
    assert enfermedad["id"] == "fiebre_brava" and enfermedad["origen"] == "maldicion_brava"
    assert not enfermedad["grave"] and enfermedad["causa_jugador"] and enfermedad["autor"] == C.cuerpo(p)["id"]
    cp.tiempo(30)
    assert q.salud == 100 and not C.cuerpo(p, otro)["enfermedad"] and not C.cuerpo(p)["enfermedad"]
    assert C.curar(p, q)
    cp.tiempo(5)
    assert not C.cuerpo(p, q)["enfermedad"]


def test_el_cambio_de_cuerpo_conserva_el_autor_sin_culpar_al_nuevo(robot, monkeypatch):
    p = _granja(robot, monkeypatch)
    _apunte(p)
    cp = p.sis.comida_peligrosa
    assert cp.maldecir(lote(p, 1))
    q = persona(p)
    impactar(p, q, p.j.encima[0])
    antes = C.cuerpo(p)["id"]
    C.cuerpo(p)["id"] = "cuerpo_nuevo"
    cp.tiempo(1)
    efecto = C.cuerpo(p, q)["enfermedad"]
    assert efecto["autor"] == antes and not efecto["causa_jugador"]


@pytest.mark.parametrize("modo", ["pacifista", "edad", "servidor", "inmune", "receptor"])
def test_limites_del_hechizo_sin_consumir_dos_veces(robot, monkeypatch, modo):
    p = _granja(robot, monkeypatch)
    _apunte(p)
    cp = p.sis.comida_peligrosa
    r = lote(p, 2)
    assert cp.maldecir(r)
    marcada, = [x for x in p.j.encima if L.maldita(x)]
    q = persona(p)
    if modo == "inmune":
        _poner(p, "inmunidad_enfermedades")
        assert not cp.consumida(p.j, marcada)
        assert not C.cuerpo(p)["enfermedad"]
        return
    impactar(p, q, marcada)
    if modo == "pacifista":
        p.cfg["pacifismo"] = True
    elif modo == "edad":
        C.cuerpo(p)["edad_dias"] = 16 * C.ANIO
    elif modo == "servidor":
        p.en_servidor = True
    else:
        C.cuerpo(p, q)["edad_dias"] = 17 * C.ANIO
    if modo != "receptor":
        assert not cp.maldecir(r) and not cp.estropear(r)
    cp.tiempo(2)
    assert not C.cuerpo(p, q)["enfermedad"] and r["n"] == 1
