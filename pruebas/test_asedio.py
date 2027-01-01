"""Las armas de época usan el inventario, el combate y las reservas de munición nativos."""
import copy
import json

import pygame
import pytest

from editor import modelo
from juego import armas_epocas as AE, ciclo_vida as C, combate, i18n, menus_lugar, senderos
from pruebas.test_182_trucos import _enemigo, _poner
from pruebas.test_comunidades import elegir, fila
from pruebas.test_cheats_inventario import _elegir
from pruebas.test_historica import partida
from pruebas.test_idiomas_familia_diario import _fragmento, _huecos


EQUIPO = [(-1200, "hist_arco", "Arco de caza", "flecha"),
          (410, "hist_balista", "Balista", "virote"),
          (410, "hist_catapulta", "Catapulta", "piedra"),
          (1250, "hist_trabuquete", "Trabuquete", "piedra")]


@pytest.mark.parametrize("anio,ident,nombre,unidad", EQUIPO)
def test_recoger_equipar_disparar_recargar_y_guardar(robot, monkeypatch, anio, ident, nombre, unidad):
    p = partida(robot)
    assert AE.entregar(p, anio) and ident in p.j.armas
    robot.tecla(pygame.K_i)
    elegir(robot, "Armas")
    elegir(robot, "A distancia")
    _elegir(robot, nombre)
    assert p.j.arma == ident
    a, m = p.armas_d[ident], p.j.armas[ident]
    assert a["nombre"] == nombre and m["cargador"] == 1
    assert f"1 {unidad}" in combate.municion_txt(a, m)
    assert unidad in combate.ayuda_arma(a) and "bala" not in combate.ayuda_arma(a)
    assert m["reserva"] == a["balas"] > 0
    enemigo = _enemigo(p, p.j.x, p.j.y + 4, salud=1000)
    robot.tecla(pygame.K_q)
    assert p.objetivo is enemigo
    monkeypatch.setattr(combate.random, "random", lambda: 0.)
    casquillos = []
    monkeypatch.setattr(p, "cm_disparo", lambda *a: casquillos.append(a))
    polvora = p.sis.heridas.st().polvora
    robot.tecla(pygame.K_SPACE)
    assert enemigo.salud < 1000 and m["cargador"] == 0
    assert not casquillos and p.sis.heridas.st().polvora == polvora
    assert p.j.t_ataque == a["cadencia"]
    robot.tecla(pygame.K_r)
    assert m["cargador"] == 1 and m["reserva"] == a["balas"] - 1
    assert p.j.t_ataque >= a["cadencia"]
    AE.entregar(p, anio)
    assert m["reserva"] == a["balas"] - 1
    antes = copy.deepcopy(m)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    assert robot.p.j.armas[ident] == antes and robot.p.j.arma == ident


def test_armeria_vende_el_arco_y_mas_flechas_en_partidas_con_lote_ya_cobrado(robot):
    p = partida(robot)
    p.j.comunidad.nucleo["lotes_historicos"] = [-1200]
    AE.entregar(p, -1200)
    assert "hist_arco" not in p.j.armas
    l = p.lugares["armeria_centro"]
    p.j.x, p.j.y = l.x, l.y
    menus_lugar.lugar(p, l)
    elegir(robot, "Armas históricas")
    for _, _, nombre, _ in EQUIPO:
        assert fila(p, nombre)
    orden = fila(p, "Arco de caza").accion
    saldo = p.j.dinero
    elegir(robot, "Arco de caza")
    m = p.j.armas["hist_arco"]
    assert p.j.dinero < saldo and m["cargador"] == 1
    antes = p.j.dinero, m["reserva"]
    orden()
    assert antes == (p.j.dinero, m["reserva"])
    elegir(robot, "Munición para Arco de caza")
    assert m["reserva"] == antes[1] + p.armas_d["hist_arco"]["balas"] and p.j.dinero < antes[0]
    assert "flechas" in robot.dicho()


def test_trucos_compatibles_y_bloqueo_de_disparos(robot):
    p = partida(robot)
    p.truco_hacer("todas_las_armas")
    assert set(AE.ASEDIO) == {ident for _, ident, _, _ in EQUIPO}
    assert "ballesta" in p.j.armas
    for ident in AE.ASEDIO:
        m = p.j.armas[ident]
        assert m["cargador"] == 1 and m["reserva"] > 0
        assert not m.get("ampliado") and not m.get("silenciador")
    p.elegir_arma("hist_trabuquete")
    m = p.j.armas[p.j.arma]
    p.cfg["pacifismo"] = True
    robot.tecla(pygame.K_SPACE)
    assert m["cargador"] == 1
    p.cfg["pacifismo"] = False
    p.en_servidor = True
    try:
        p.atacar()
        assert m["cargador"] == 1
    finally:
        p.en_servidor = False
    m.update(cargador=0, reserva=0)
    _poner(p, "municion_infinita")
    robot.tecla(pygame.K_SPACE)
    assert m["cargador"] == 1 and p.j.t_ataque > 0


def test_taller_solo_entrega_una_pieza_vigente_y_sin_pagar_dos_veces(robot):
    p = partida(robot)
    assert not AE.fabricar(p, "pistola")
    p.cfg["pacifismo"] = True
    assert not AE.fabricar(p, "hist_catapulta")
    p.cfg["pacifismo"] = False
    assert AE.fabricar(p, "hist_catapulta")
    m = p.j.armas["hist_catapulta"]
    assert m["cargador"] == 1 and m["reserva"] == p.armas_d["hist_catapulta"]["balas"]
    m["reserva"] = 0
    assert not AE.fabricar(p, "hist_catapulta") and m["reserva"] == 0
    p.en_servidor = True
    try:
        assert not AE.fabricar(p, "hist_arco")
    finally:
        p.en_servidor = False


def test_ordenes_de_otro_cuerpo_y_taller_de_un_menor_no_cambian_el_inventario(robot):
    p = partida(robot)
    l = p.lugares["armeria_centro"]
    p.j.x, p.j.y = l.x, l.y
    menus_lugar.lugar(p, l)
    elegir(robot, "Armas históricas")
    orden = fila(p, "Balista").accion
    saldo = p.j.dinero
    C.estado(p)["jugador"] = C.nuevo_cuerpo(p, 31)
    orden()
    assert saldo == p.j.dinero and "hist_balista" not in p.j.armas
    C.cuerpo(p)["edad_dias"] = 17 * C.ANIO
    assert not AE.fabricar(p, "hist_arco") and not AE.entregar(p, 410)
    C.cuerpo(p).update(edad_dias=30 * C.ANIO, muerto=True)
    assert not AE.fabricar(p, "hist_catapulta")


def test_una_recarga_automatica_o_sin_reserva_no_inventa_proyectiles(robot):
    p = partida(robot)
    assert AE.fabricar(p, "hist_arco")
    m = p.j.armas["hist_arco"]
    m.update(cargador=0, reserva=1)
    robot.tecla(pygame.K_SPACE)
    assert m["cargador"] == 1 and m["reserva"] == 0
    p.j.t_ataque = 0
    robot.tecla(pygame.K_SPACE)
    assert m["cargador"] == 0
    p.j.t_ataque = 0
    robot.tecla(pygame.K_r)
    robot.tecla(pygame.K_SPACE)
    assert m["cargador"] == 0 and m["reserva"] == 0


def test_editor_valida_el_equipo_registra_precios_y_descarta_fichas_invalidas(robot, monkeypatch):
    p = partida(robot)
    mod = modelo.Mod.desde_crudo({"historica": p.datos["historica"]})
    errores, avisos = modelo.comprobar(mod, modelo.Catalogo())
    assert not errores, (errores, avisos)
    reglas = senderos.reglas(p)
    datos = {f["id"]: f for f in reglas["asedio"]}
    assert set(datos) == set(AE.ASEDIO)
    monkeypatch.setitem(reglas, "asedio", [dict(datos["hist_balista"], precio=4321),
                                          dict(datos["hist_arco"], balas=True)])
    for ident in AE.ASEDIO:
        p.armas_d.pop(ident)
        p.orden_armas.remove(ident)
    AE.registrar(p)
    assert p.armas_d["hist_balista"]["precio"] == 4321
    assert not AE.fabricar(p, "hist_arco")
    assert len(p.orden_armas) == len(set(p.orden_armas))


@pytest.mark.parametrize("idioma", ["en", "de", "pl", "pt", "ru", "vi", "zh"])
def test_catalogo_y_municion_con_el_idioma_elegido(robot, monkeypatch, idioma):
    p = partida(robot)
    anterior = i18n.actual()
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    try:
        assert i18n.cargar(idioma) == idioma
        textos = _fragmento(idioma, "asedio")
        assert textos.keys() == _fragmento("en", "asedio").keys()
        for clave, valor in textos.items():
            assert i18n.tr(clave) == valor and _huecos(clave) == _huecos(valor)
        armas = {a["id"]: a for a in AE._asedio(p)}
        for original in senderos.reglas(p)["asedio"]:
            a = armas[original["id"]]
            assert a["nombre"] == textos[original["nombre"]]
            assert a["desc"] == textos[original["desc"]]
            singular, plural = textos[original["unidad"]].split("|")
            assert combate.unidad(a, 1) == singular and combate.unidad(a, 2) == plural
    finally:
        i18n.cargar(anterior)
