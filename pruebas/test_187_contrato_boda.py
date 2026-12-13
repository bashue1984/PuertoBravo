"""Foro 1112 (1.8.6): el contrato prematrimonial y el juicio del divorcio contencioso. Al prometeros, a veces tu pareja
pide un contrato (al azar lo que pide); se firma, se negocia o te niegas, y negarse puede salir de tres maneras. También
lo propones tú. Al divorciaros manda lo firmado, y un contencioso sin contrato (o impugnado) va a juicio, en el que te
defiendes por partes. Con sus dos opciones, sus datos, el editor y la ficha."""
import random

import pygame

from juego import contrato_boda as CB, divorcio as D, menus_juego, menus_mejoras
from juego.menus import Menu


class Dados:
    """Un azar que da los números que se le piden, en orden (y luego la mitad)."""

    def __init__(self, *vals):
        self.vals = list(vals)

    def random(self):
        return self.vals.pop(0) if self.vals else 0.5

    def choice(self, seq):
        return seq[0]


def _partida(robot, **opciones):
    p = robot.nueva_partida()
    for k, v in dict(dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada", adultos=True, contrato_boda="azar"), **opciones).items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.j.dinero, p.j.banco = 100000, 0
    return p


def _prometidos(robot, **opciones):
    p = _partida(robot, **opciones)
    pers = p.dato_adulto("personas")[0]
    pid = pers["id"]
    r = p.relacion(pid)
    r.update(estado="pareja", afinidad=60, citas=8, compromiso="prometidos", compromiso_dia=p.dia - 30)
    p.j.pareja = pid
    return p, pers, pid, r


def _textos(menu):
    return [o.texto if isinstance(o.texto, str) else o.texto() for o in menu.opciones]


def _cerrar(robot):
    while robot.app.pila[-1] is not robot.p:
        robot.app.pila.pop()


def _elegir(robot, empieza):
    m = robot.app.pila[-1]
    assert isinstance(m, Menu), m
    m.i = next(k for k, t in enumerate(_textos(m)) if t.startswith(empieza))
    robot.tecla(pygame.K_RETURN)


def test_con_la_opcion_apagada_nada_cambia(robot):
    p, pers, pid, r = _prometidos(robot, contrato_boda="no")
    assert CB.contrato(p, pid) is None and p.hon_boda_motivo(pers) == ""
    p.hon_casarse(pers)
    assert r["compromiso"] == "casados" and "contrato" not in r and r["regimen"] == D.regimen_serie()


def test_siempre_pide_contrato_y_no_hay_boda_hasta_decidirlo(robot):
    p, pers, pid, r = _prometidos(robot, contrato_boda="siempre")
    c = CB.contrato(p, pid, rng=Dados(0.9, 0.0, 0.0, 0.0, 0.0, 0.0))     # dura: pide una cantidad, pensión y la cláusula
    assert c["fase"] == "propuesto" and c["suma"] >= CB.AJ("suma_min") and c["pension"] and c["infiel"]
    assert "contrato prematrimonial" in p.hon_boda_motivo(pers)
    assert "infidelidad tuya" in CB.terminos_txt(c)
    dinero = p.j.dinero
    ok, texto = CB.firmar(p, pid)
    assert ok and c["fase"] == "firmado" and p.j.dinero == dinero - D.AJ.entero("capitulaciones_coste") and "notario" in texto
    assert p.hon_boda_motivo(pers) == ""
    p.hon_casarse(pers)
    assert r["compromiso"] == "casados" and r["regimen"] == c["regimen"] and CB.firmado(r)


def test_al_azar_unas_veces_si_y_otras_no(robot):
    p, pers, pid, r = _prometidos(robot)
    assert p.cfg["contrato_boda"] == "azar"
    c = CB.contrato(p, pid, rng=Dados(0.99))                            # no sale: nadie lo pide
    assert c["fase"] == "nada" and p.hon_boda_motivo(pers) == ""
    assert CB.contrato(p, pid) is c                                     # se decide una vez por compromiso
    r["compromiso_dia"] = p.dia - 20                                    # otro compromiso: se vuelve a echar a suertes
    c2 = CB.contrato(p, pid, rng=Dados(0.0, 0.99))
    assert c2 is not c and c2["fase"] == "propuesto" and c2["quien"] == "pareja" and "contrato prematrimonial" in robot.dicho()


def test_negociar_quita_lo_peor_y_si_sale_mal_puede_enfadarse(robot):
    p, pers, pid, r = _prometidos(robot, contrato_boda="siempre")
    c = CB.contrato(p, pid, rng=Dados(0.9, 0.0, 0.0, 0.0, 0.0, 0.0))
    ok, texto = CB.negociar(p, pid, rng=Dados(0.0))
    assert ok is True and not c["infiel"] and "Ahora dice" in texto
    afinidad = r["afinidad"]
    ok, texto = CB.negociar(p, pid, rng=Dados(0.99, 0.0))              # sale mal y se enfada
    assert ok == "mal" and c["fase"] == "bloqueo" and r["afinidad"] < afinidad and "no hay boda" in texto
    assert "sin firmar el contrato" in p.hon_boda_motivo(pers)
    ok, texto = CB.convencer(p, pid, rng=Dados(0.99))
    assert ok == "mal" and c["fase"] == "bloqueo"
    ok, texto = CB.convencer(p, pid, rng=Dados(0.0))
    assert ok is False and "Mañana" in texto                           # una vez al día
    p.dia += 1
    ok, texto = CB.convencer(p, pid, rng=Dados(0.0))
    assert ok is True and c["fase"] == "sin" and p.hon_boda_motivo(pers) == ""
    p.hon_casarse(pers)
    assert r["compromiso"] == "casados" and "contrato" not in r            # sin contrato: el régimen de serie


def test_los_intentos_de_negociar_se_acaban_y_un_abogado_ayuda(robot):
    p, pers, pid, r = _prometidos(robot, contrato_boda="siempre")
    c = CB.contrato(p, pid, rng=Dados(0.5))
    dinero = p.j.dinero
    ok, texto = CB.revisar(p, pid)
    assert ok and c["revisado"] and p.j.dinero == dinero - CB.AJ.entero("abogado_revisar")
    for _ in range(CB.AJ.entero("negociar_intentos")):
        CB.negociar(p, pid, rng=Dados(0.99, 0.99))
    ok, texto = CB.negociar(p, pid)
    assert ok is False and "no quiere negociar más" in texto


def test_negarse_sale_de_tres_maneras(robot):
    p, pers, pid, r = _prometidos(robot, contrato_boda="siempre")
    CB.contrato(p, pid, rng=Dados(0.5))
    res, texto = CB.negarse(p, pid, rng=Dados(0.0))                    # rompe el compromiso
    assert res == "rompe" and "compromiso" not in r and "contrato" not in r and p.j.pareja == pid
    for tirada, fase in ((0.3, "bloqueo"), (0.99, "sin")):
        r.update(compromiso="prometidos", compromiso_dia=p.dia - 30 - int(tirada * 10))
        CB.contrato(p, pid, rng=Dados(0.5))
        res, texto = CB.negarse(p, pid, rng=Dados(tirada))
        assert res == fase and r["contrato"]["fase"] == fase, (tirada, res)


def test_proponerlo_tu(robot):
    p, pers, pid, r = _prometidos(robot, contrato_boda="siempre")
    p.cfg["contrato_boda"] = "azar"
    CB.contrato(p, pid, rng=Dados(0.99))
    res, texto = CB.proponer(p, pid, "separacion_bienes", rng=Dados(0.99, 0.0))     # se ofende
    assert res == "ofendido" and "no quiere oír hablar de boda" in p.hon_boda_motivo(pers)
    p.dia += CB.AJ.entero("ofendido_dias")
    assert p.hon_boda_motivo(pers) == "" and r["contrato"]["fase"] == "nada"
    res, texto = CB.proponer(p, pid, "separacion_bienes", rng=Dados(0.99, 0.99, 0.5))   # te pide el suyo
    assert res == "contra" and r["contrato"]["fase"] == "propuesto"
    r["contrato"]["fase"] = "nada"
    res, texto = CB.proponer(p, pid, "separacion_bienes", rng=Dados(0.0))           # lo acepta
    assert res == "firmado" and r["contrato"]["regimen"] == "separacion_bienes" and r["contrato"]["quien"] == "tu"


def test_la_ficha_lo_ofrece_y_lo_firma(robot):
    from juego import menus_adultos
    p, pers, pid, r = _prometidos(robot, contrato_boda="siempre")
    CB.contrato(p, pid, rng=Dados(0.5))
    menus_adultos.vida_social(p, directo=pid)
    _elegir(robot, "Contrato prematrimonial")
    assert any(t.startswith("Negociarlo") for t in _textos(robot.app.pila[-1]))
    _elegir(robot, "Firmarlo tal como está")
    assert r["contrato"]["fase"] == "firmado" and "notario" in robot.dicho()
    _cerrar(robot)
    p.hon_casarse(pers)
    menus_adultos.vida_social(p, directo=pid)
    assert any(t.startswith("Contrato prematrimonial: régimen de") for t in _textos(robot.app.pila[-1]))
    _cerrar(robot)


def _casados_con_contrato(robot, monkeypatch, firmar=True, **opciones):
    p, pers, pid, r = _prometidos(robot, contrato_boda="siempre", **opciones)
    c = CB.contrato(p, pid, rng=Dados(0.9, 0.0, 0.0, 0.0, 0.0, 0.0))
    if firmar:
        CB.firmar(p, pid)
    else:
        c["fase"] = "sin"
    p.hon_casarse(pers)
    p.j.stats["dinero_ganado"] = r["ganado_boda"] + 10000
    p.j.dinero, p.j.banco = 50000, 0
    return p, pers, pid, r


def test_divorcio_de_mutuo_acuerdo_con_contrato_sin_juicio(robot, monkeypatch):
    p, pers, pid, r = _casados_con_contrato(robot, monkeypatch)
    suma = r["contrato"]["suma"]
    assert p.sep_separar(pid, "infidelidad")
    r["afinidad"] = 80
    ok, texto = p.sep_pedir_divorcio(pid, "mutuo", D.ABOGADOS[0]["id"])
    assert ok
    parte, comp, pension, _ = p.sep_reparto(r)
    assert parte >= suma and pension == 0                               # la cantidad del contrato y la cláusula de infidelidad
    assert not CB.necesita_juicio(p, r)


def _hasta_la_firma(p, r):
    p.dia = r["sep"]["listo"]
    p.dia_divorcio()
    assert r["sep"]["fase"] == "firma"


def _juzgado(robot, p):
    menus_juego.lugar(p, p.sep_juzgado()[1])


def test_contencioso_sin_contrato_va_a_juicio_y_te_defiendes(robot, monkeypatch):
    p, pers, pid, r = _casados_con_contrato(robot, monkeypatch, firmar=False)
    assert p.sep_separar(pid, "tu")
    ok, _ = p.sep_pedir_divorcio(pid, "contencioso", D.ABOGADOS[0]["id"])
    assert ok
    _hasta_la_firma(p, r)
    assert "va a juicio" in robot.dicho() and CB.necesita_juicio(p, r)
    sin_juicio = sum(p.sep_reparto(r)[:2])
    antes = p.j.dinero
    monkeypatch.setattr(random, "random", lambda: 0.0)                    # todo sale bien
    _juzgado(robot, p)
    _elegir(robot, "Ir al juicio de tu divorcio")
    for _ in range(40):
        if "compromiso" not in r:
            break
        robot.tecla(pygame.K_RETURN)
        robot.frames(2)
    _cerrar(robot)
    assert "compromiso" not in r and r.get("divorcio_dia") == p.dia and p.j.stats.get("juicios_divorcio") == 1
    assert "Golpe de mazo" in robot.dicho() and "estáis divorciados" in robot.dicho()
    assert p.j.dinero > antes - sin_juicio                              # te ha ido bien: se lleva menos


def test_el_juicio_puede_salir_mal_y_si_no_vas_se_dicta_sin_ti(robot, monkeypatch):
    p, pers, pid, r = _casados_con_contrato(robot, monkeypatch, firmar=False)
    p.sep_separar(pid, "infidelidad")
    p.sep_pedir_divorcio(pid, "contencioso", D.ABOGADOS[0]["id"])
    _hasta_la_firma(p, r)
    sin_juicio = sum(p.sep_reparto(r)[:2])
    r["sep"]["juicio"] = CB.juicio_mult(1.6)
    assert sum(p.sep_reparto(r)[:2]) > sin_juicio and not CB.necesita_juicio(p, r)
    r["sep"].pop("juicio")
    p.dia = r["sep"]["plazo"] + 1
    p.dia_divorcio()
    assert "compromiso" not in r and "sin ti" in robot.dicho()


def test_con_contrato_a_veces_lo_impugna(robot, monkeypatch):
    p, pers, pid, r = _casados_con_contrato(robot, monkeypatch)
    p.sep_separar(pid, "tu")
    p.sep_pedir_divorcio(pid, "contencioso", D.ABOGADOS[0]["id"])
    monkeypatch.setattr(random, "random", lambda: 0.0)
    _hasta_la_firma(p, r)
    assert r["sep"]["impugna"] and "impugnado" in robot.dicho() and CB.necesita_juicio(p, r)


def test_con_contrato_y_sin_impugnar_no_hay_juicio(robot, monkeypatch):
    p, pers, pid, r = _casados_con_contrato(robot, monkeypatch)
    p.sep_separar(pid, "tu")
    p.sep_pedir_divorcio(pid, "contencioso", D.ABOGADOS[0]["id"])
    monkeypatch.setattr(random, "random", lambda: 0.99)
    _hasta_la_firma(p, r)
    assert not r["sep"]["impugna"] and not CB.necesita_juicio(p, r)
    _juzgado(robot, p)
    assert any(t.startswith("Firmar el divorcio") for t in _textos(robot.app.pila[-1]))
    _cerrar(robot)


def test_sin_la_opcion_del_juicio_se_firma_como_antes(robot, monkeypatch):
    p, pers, pid, r = _casados_con_contrato(robot, monkeypatch, firmar=False, juicio_divorcio=False)
    p.sep_separar(pid, "tu")
    p.sep_pedir_divorcio(pid, "contencioso", D.ABOGADOS[0]["id"])
    _hasta_la_firma(p, r)
    assert not CB.necesita_juicio(p, r) and "Ve a" in robot.dicho()


def test_datos_editor_y_opciones(robot):
    from editor import esquema
    from juego import mundo as M
    d = M.cargar_datos()
    assert d["contrato_boda"] and "contrato_boda" in {s[0] for s in esquema.SECCIONES}
    campos = {c["k"] for c in esquema.ESQUEMAS["ajuste_contrato_boda"]["campos"]}
    assert set(d["contrato_boda"][0]) <= campos
    assert set(CB.AJ._n) | set(CB.AJ._l) <= campos
    from juego import config
    assert config.POR_DEFECTO["contrato_boda"] == "azar" and config.POR_DEFECTO["juicio_divorcio"] is True
