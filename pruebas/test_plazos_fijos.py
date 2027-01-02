"""Issue 258: los plazos fijos del banco. Se firman en el banco con el teclado, pagan sus intereses a la cuenta cada mes,
cada trimestre o al año del juego con su retención, vencen y se cobran o se renuevan, y romperlos antes cuesta una
penalización. Con su opción (realistas, generosos, no), sus datos, su editor y fuera de los servidores en línea."""
import json
import os

import pygame

from juego import banco_intereses as BI, config, menus_lugares, opciones_dep, plazos_fijos as PF, rutas
from juego.ganaderia import dias_ano
from ayudas import partida, elegir, al_juego, texto
from ayudas.menus import cambiar_opcion


def _al_banco(robot, banco=0, dinero=0, **opciones):
    p = partida(robot, dinero=dinero, **opciones)
    p.j.banco = banco
    menus_lugares.banco(p, p.lug("banco"))
    return p


def _escribir(robot, texto):
    for ch in texto:
        robot.tecla(ord(ch), unicode=ch)
    robot.tecla(pygame.K_RETURN)


def _dias(robot, p, n):
    for _ in range(n):
        p.pasar_horas(24)
        robot.frames(1)


# ====================================================================== la opción, los datos y el editor
def test_la_opcion_los_datos_el_editor_y_en_linea(robot):
    assert config.POR_DEFECTO["plazos_fijos"] == "realistas"
    assert config.OPCIONES["plazos_fijos"] == ["realistas", "generosos", "no"]
    assert "plazos_fijos" in opciones_dep.FOTO
    robot.nueva_partida()
    c = cambiar_opcion(robot, "plazos_fijos")
    assert "Vida, reputación" in c.seccion and "trimestre" in c.ayuda and "doceava parte del año" in c.ayuda and "servidor" in c.ayuda
    with open(os.path.join(rutas.DATOS, "evolucion.json"), encoding="utf-8") as f:
        d = json.load(f)["plazos_fijos"][0]
    assert set(d) == set(PF.AJ._n) | set(PF.AJ._l) | {"id"}
    from editor import esquema
    assert any(s[0] == "plazos_fijos" for s in esquema.SECCIONES)
    assert set(PF.AJ._n) | set(PF.AJ._l) <= {cp["k"] for cp in esquema.ESQUEMAS["ajuste_plazos_fijos"]["campos"]}
    with open(os.path.join(rutas.DATOS, "contenido_en_linea.json"), encoding="utf-8") as f:
        nunca = json.load(f)["nunca_en_linea"]
    assert next(x for x in nunca if x["id"] == "plazos_fijos")["motivo"]


# ====================================================================== firmar en el banco
def test_se_firma_en_el_banco_con_el_teclado(robot):
    p = _al_banco(robot, banco=60000)
    elegir(robot, "Plazos fijos: ninguno")
    elegir(robot, "Firmar un plazo fijo")
    _escribir(robot, "50000")
    elegir(robot, "A 3 años: unos 116 euros al día, el ", contiene=True)
    elegir(robot, "Intereses cada trimestre", contiene=True)
    m = robot.app.pila[-1]                                          # antes de firmar: cuánto da frente a la cuenta, y el riesgo
    assert "Da unos 114 euros al día, ya quitada la retención; en la cuenta, ese mismo dinero daría 90 euros." in m.titulo
    assert "fondo de garantía" in m.titulo and "50000 euros" in m.titulo and not p.j.plazos_fijos.lista
    elegir(robot, "Firmar el plazo fijo")
    pf = p.j.plazos_fijos.lista
    assert len(pf) == 1 and pf[0]["capital"] == 50000 and pf[0]["anos"] == 3 and pf[0]["pago"] == "trimestral" and pf[0]["riesgo"]
    assert p.j.banco == 10000
    assert "Firmas un plazo fijo de 50000 euros a 3 años al " in robot.dicho() and "Los intereses irán a tu cuenta cada trimestre" in robot.dicho()
    m = robot.app.pila[-1]
    assert m.titulo == "Plazos fijos" and any("vence dentro de 84 días" in texto(o) for o in m.opciones)


def test_no_se_firma_sin_dinero_en_la_cuenta_ni_por_encima_de_los_topes(robot):
    p = _al_banco(robot, banco=500, dinero=900000)
    s = p.sis.plazos_fijos
    assert "No tienes tanto en la cuenta" in s.por_que_no(5000)            # el efectivo no vale: no se salta el tope de ingresos
    assert "de menos de 1000 euros" in s.por_que_no(900)
    p.j.banco = 1000000
    assert s.contratar(150000, 1, "anual")[0]
    assert "te caben 50000 euros más" in s.por_que_no(60000)
    for _ in range(4):
        assert s.contratar(10000, 1, "anual")[0]
    assert "Ya tienes 5 plazos fijos" in s.por_que_no(1000)
    assert p.j.banco == 1000000 - 190000


def test_no_firmar_deja_el_dinero_en_la_cuenta(robot):
    p = _al_banco(robot, banco=5000)
    elegir(robot, "Plazos fijos: ninguno")
    elegir(robot, "Firmar un plazo fijo")
    _escribir(robot, "5000")
    elegir(robot, "A un año", contiene=True)
    elegir(robot, "Intereses al cumplir cada año", contiene=True)
    elegir(robot, "No firmar")
    assert p.j.banco == 5000 and not p.j.plazos_fijos.lista


# ====================================================================== compensa siempre frente a la cuenta (issue 337)
def test_un_plazo_da_siempre_mas_que_ese_dinero_en_la_cuenta(robot):
    p = partida(robot)
    for cuenta in BI.MODOS:
        for prestigio in (20, 90):
            p.cfg["intereses_banco"], p.j.ciudadania = cuenta, prestigio
            for capital in (1000, 5000, 20000, 30000, 100000, 200000):
                for pago in PF.PAGOS:
                    dan = [PF.al_dia(p, capital, a, pago) for a in range(1, 6)]
                    assert dan[0] > BI.interes(p, capital, prestigio) * 1.05, (cuenta, prestigio, capital, pago)
                    assert dan == sorted(dan) and dan[4] > dan[0]        # más cuanto más largo
                    if cuenta != "no":
                        assert dan[4] < BI.interes(p, capital, prestigio) * 1.6 or dan[4] == capital * PF.tasa_minima(p, 5, pago) / 100 * 0.85 / 28


def test_compensa_partiendo_el_dinero_entre_la_cuenta_y_el_plazo(robot):
    """Con lo mismo, quien firma a un año acaba con más, tenga o no más dinero en la cuenta."""
    p = partida(robot, riesgo_banco="no")
    for banco, capital in ((30000, 30000), (60000, 30000), (200000, 20000)):
        finales = []
        for firma in (False, True):
            p.j.banco, p.j.ciudadania = banco, 50
            p.j.plazos_fijos.lista.clear()
            if firma:
                assert p.sis.plazos_fijos.contratar(capital, 1, "anual")[0]
            for dia in range(p.dia + 1, p.dia + 29):
                p.j.banco += BI.interes(p, p.j.banco, 50)
                p.sis.plazos_fijos._al_dia(dia)
            finales.append(p.j.banco + p.sis.plazos_fijos.en_plazos())
        assert finales[1] > finales[0], (banco, capital, finales)


def test_los_plazos_ya_firmados_tambien_mejoran(robot):
    p = partida(robot, riesgo_banco="no")
    p.j.ciudadania = 50
    viejo = {"capital": 30000, "anos": 1, "pago": "anual", "tasa": 3.0, "inicio": p.dia - 14, "cobrado": 0, "vencido": False}      # de la 1.8.10
    p.j.plazos_fijos.lista.append(viejo)
    s = p.sis.plazos_fijos
    for dia in range(p.dia, p.dia + 15):
        s._al_dia(dia)
    # 13 días con su interés de entonces (unos 27 euros) y 15 con el de ahora, un 15 por ciento más que los 70 de la cuenta
    assert viejo["vencido"] and viejo["cobrado"] == int(round(30000 * 0.03 * 0.85 * 13 / 28 + 70 * 1.15 * 15, 2))
    assert not viejo.get("riesgo")


# ====================================================================== los intereses, el vencimiento y cobrar
def test_paga_cada_trimestre_con_la_retencion_y_al_vencer_se_cobra(robot):
    p = _al_banco(robot, banco=40000, riesgo_banco="no")
    p.j.ciudadania = 50
    s = p.sis.plazos_fijos
    ok, _ = s.contratar(40000, 1, "trimestral")                    # la cuenta daría 80 al día; el plazo, un 13 por ciento más: 90,4
    assert ok and dias_ano() == 28
    pf = p.j.plazos_fijos.lista[0]
    _dias(robot, p, 6)
    assert pf["cobrado"] == 0
    _dias(robot, p, 1)                                              # un trimestre es una estación: 7 días
    assert pf["cobrado"] == 632                                     # 90,4 por 7 días, sin céntimos
    assert "Tu plazo fijo de 40000 euros te ha dado 632 euros de intereses, ya descontada la retención." in robot.dicho()
    _dias(robot, p, 21)
    total = pf["cobrado"]
    assert total in (2531, 2532) and pf["vencido"]                  # los cuatro trimestres
    assert "Ha vencido tu plazo fijo de 40000 euros. Pasa por el banco a cobrarlo o a renovarlo." in " | ".join(robot.app.voz.registro)
    _dias(robot, p, 3)
    assert pf["cobrado"] == total                                   # vencido, ya no da nada
    al_juego(robot)
    antes = p.j.banco
    menus_lugares.banco(p, p.lug("banco"))
    elegir(robot, "Plazos fijos: 1, con 40000 euros")
    elegir(robot, "40000 euros a un año", contiene=True)
    elegir(robot, "Cobrarlo")
    assert p.j.banco == antes + 40000 and not p.j.plazos_fijos.lista
    assert "Cobras tu plazo fijo: vuelven a tu cuenta 40000 euros." in robot.dicho()


def test_cada_mes_es_la_doceava_parte_del_ano(robot):
    p = partida(robot, riesgo_banco="no")
    p.j.banco, p.j.ciudadania = 20000, 50
    s = p.sis.plazos_fijos
    s.contratar(20000, 2, "mensual")                                 # 60 de la cuenta y un 18 por ciento más: 70,8 al día
    pf = p.j.plazos_fijos.lista[0]
    dia, pagos = p.dia, []
    for d in range(1, 31):
        antes = pf["cobrado"]
        s._al_dia(dia + d)
        if pf["cobrado"] > antes:
            pagos.append(d)
    assert pagos == [3, 5, 7, 10, 12, 14, 17, 19, 21, 24, 26, 28]  # un año del juego: doce meses
    assert abs(pf["cobrado"] - 70.8 * 28) <= 1 and not pf["vencido"]


# ====================================================================== romperlo antes de tiempo
def test_romperlo_antes_cuesta_la_penalizacion_y_pide_confirmacion(robot):
    p = _al_banco(robot, banco=20000)
    s = p.sis.plazos_fijos
    s.contratar(20000, 5, "anual")
    p.j.plazos_fijos.lista[0]["tasa"] = 5.0                           # al 5 por ciento, seis meses de intereses son 500 euros
    assert p.j.banco == 0
    robot.app.cerrar(robot.app.pila[-1])
    menus_lugares.banco(p, p.lug("banco"))
    elegir(robot, "Plazos fijos: 1, con 20000 euros")
    elegir(robot, "20000 euros a 5 años", contiene=True)
    elegir(robot, "Romperlo antes de tiempo: te cuesta 500 euros y vuelven a tu cuenta 19500 euros")
    robot.tecla(pygame.K_RETURN)                                    # Intro sin moverse: «No, lo dejo como está»
    assert p.j.plazos_fijos.lista and p.j.banco == 0
    elegir(robot, "Romperlo antes de tiempo", contiene=True)
    elegir(robot, "Sí, romperlo")
    assert p.j.banco == 19500 and not p.j.plazos_fijos.lista
    assert "El banco se queda 500 euros de penalización y vuelven a tu cuenta 19500 euros." in robot.dicho()


# ====================================================================== generosos, no y en línea
def test_generosos_no_y_en_un_servidor(robot):
    p = _al_banco(robot, banco=30000, plazos_fijos="generosos")
    s = p.sis.plazos_fijos
    s.contratar(10000, 1, "anual")
    pf = p.j.plazos_fijos.lista[0]
    assert PF.prima(p, 1, "anual") == 22.5 and PF.tasa_minima(p, 1, "anual") == 4.5
    assert PF.penalizacion(p, pf) == int(round(10000 * pf["tasa"] / 100 * 0.5 * 0.5))
    p.cfg["plazos_fijos"] = "no"
    assert PF.penalizacion(p, pf) == 0 and "no ofrece plazos fijos" in s.por_que_no(5000)
    _dias(robot, p, 1)
    assert not p.j.plazos_fijos.lista and p.j.banco >= 30000      # se devuelve entero, sin penalización
    assert "El banco ya no ofrece plazos fijos: te devuelve a la cuenta 10000 euros, sin penalización." in " | ".join(robot.app.voz.registro)
    assert s.opciones_banco() == []
    p.cfg["plazos_fijos"] = "realistas"
    assert s.opciones_banco()
    p.en_servidor = True
    try:
        assert s.opciones_banco() == [] and not s.contratar(5000, 1, "anual")[0]
    finally:
        p.en_servidor = False
