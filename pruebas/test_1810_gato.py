"""El gato en casa (gato_casa.py): su comida se compra y se gasta, se juega con él, aprende trucos a su manera y, si está muy
descuidado, araña flojo. Con sus opciones, los datos y el editor, y las partidas de antes."""
import json
import os

import numpy as np
import pygame
import pytest

from juego import catalogo_sonidos, config, gato_casa as G, menus_extra, menus_lugar, opciones_dep, rutas, sintesis, sintesis_gato
from juego.entidades import Jugador
from ayudas.menus import cambiar_opcion, elegir


def _gato(robot, vinculo=80, hambre=40, **opciones):
    p = robot.nueva_partida()
    p.cfg["mascotas_mas"] = True
    for k, v in opciones.items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.j.dinero = 5000
    p.j.mascotas_mas.gato = {"nombre": "Mishi", "vinculo": vinculo, "hambre": hambre, "casa": "casa_abuela", "sexo": "m"}
    p.sis.mascotas._recibido = p.dia
    return p, p.j.mascotas_mas.gato


def _textos(robot):
    return [o.texto for o in robot.app.pila[-1].opciones]


def _casa(p):
    menus_lugar._casa(p, p.lug("casa_abuela"))


def _azar(monkeypatch, v):
    monkeypatch.setattr(G.random, "random", lambda: v)


# ====================================================================== la comida
@pytest.mark.parametrize("vende, sale", [(["botiquin", "pienso"], True), (["botiquin"], False)])
def test_se_compra_donde_hay_pienso_y_se_gasta_al_darsela(robot, vende, sale):
    p, g = _gato(robot)
    tienda = next(l for l in p.lugares.values() if l.tipo == "tienda")
    tienda.d["vende"] = vende
    menus_lugar._tienda(p, tienda)
    hay = [t for t in _textos(robot) if t.startswith("Ración de comida para gato")]
    assert len(hay) == int(sale)
    if not sale:
        return
    dinero = p.j.dinero
    elegir(robot, "Ración de comida para gato")
    assert p.j.objetos[G.COMIDA] == 1 and p.j.dinero == dinero - G._objeto(p)["precio"] and "te queda una ración" in robot.dicho().lower()
    while robot.app.pila[-1] is not p:
        robot.tecla(pygame.K_ESCAPE)
    _casa(p)
    elegir(robot, "Dar de comer a Mishi: te queda una ración")
    assert g["hambre"] == 0 and p.j.objetos[G.COMIDA] == 0 and "no te queda comida de gato" in robot.dicho().lower()
    g["hambre"] = 60
    elegir(robot, "Dar de comer a Mishi: no te queda")            # sin comida, no come, y se dice dónde se compra
    assert g["hambre"] == 60 and "protectora" in robot.dicho()


def test_con_la_opcion_siempre_no_se_gasta_ni_se_vende(robot):
    p, g = _gato(robot, gato_comida="siempre")
    assert G.opciones_compra(p) == []
    assert G.comer(p, g) and g["hambre"] == 0 and p.j.objetos.get(G.COMIDA, 0) == 0


def test_en_la_protectora_al_adoptar_y_por_internet(robot):
    p, g = _gato(robot)
    p.j.mascotas_mas.gato = {}
    prot = next(l for l in p.lugares.values() if l.tipo == "protectora")
    menus_extra.protectora(p, prot)
    assert not any("comida para gato" in t for t in _textos(robot))  # sin gato no se ofrece
    menu = robot.app.pila[-1]
    ofertas = _textos(robot)
    menu.refrescar(False)
    assert _textos(robot) == ofertas
    nombre = next(t for t in ofertas if "un gato para tu casa" in t)
    dinero = p.j.dinero
    oferta = elegir(robot, nombre)
    assert p.j.mascotas_mas.gato and p.j.objetos[G.COMIDA] == G.AJ.entero("gato_raciones_regalo") and "raciones de su comida" in robot.dicho()
    gato = p.j.mascotas_mas.gato
    assert robot.app.pila[-1] is menu and not any("un gato para tu casa" in t for t in _textos(robot))
    assert any(t.startswith("Ración de comida para gato") for t in _textos(robot))
    oferta.accion()    # una oferta ya usada no vuelve a cobrar ni sustituye al gato
    assert p.j.mascotas_mas.gato is gato and p.j.dinero == dinero - G.AJ.entero("gato_precio")
    assert p.j.objetos[G.COMIDA] == G.AJ.entero("gato_raciones_regalo")
    assert any(o["id"] == G.COMIDA for o in p.sis.ciudad_mas.catalogo())
    assert any("comida para gato" in o.texto for o in G.opciones_inventario(p))


def test_el_vecino_le_sigue_dando_de_comer_sin_gastar_lo_tuyo(robot):
    p, g = _gato(robot)
    p.j.mascotas_mas.vecino = {"nombre": "Nuria", "desde": p.dia}
    p.sis.mascotas._al_dia(p.dia + 1)
    assert g["hambre"] == 0 and p.j.objetos.get(G.COMIDA, 0) == 0


# ====================================================================== jugar y los trucos
def test_se_juega_con_el_desde_el_menu_de_la_casa(robot, monkeypatch):
    p, g = _gato(robot, vinculo=50, hambre=0)
    _azar(monkeypatch, 0.0)
    _casa(p)
    elegir(robot, "Jugar con Mishi")
    for _ in range(4):
        elegir(robot, "Con una caja de cartón")
    assert "caja" in robot.dicho() and g["vinculo"] == 50 + G.AJ.entero("gato_juegos_dia") * G.AJ.entero("gato_vinculo_juego")   # los de más, por gusto
    elegir(robot, "Volver")
    assert any("cariño 60 de 100" in t for t in _textos(robot))    # y el menú de la casa lo dice ya
    _azar(monkeypatch, 0.999)
    G.jugar(p, g, G.JUEGOS[0])
    assert g["vinculo"] == 60 and "lame una pata" in robot.dicho()


def test_aprende_un_truco_a_su_manera_y_luego_lo_hace_si_quiere(robot, monkeypatch):
    p, g = _gato(robot, hambre=0)
    _azar(monkeypatch, 0.999)
    _casa(p)
    elegir(robot, "Trucos de Mishi: sabe 0 de 3")
    elegir(robot, "Enseñarle: Sentarse")
    assert G.trucos(g).get("sentarse", 0) == 0                    # hoy pasa de ti
    _azar(monkeypatch, 0.0)
    elegir(robot, "Enseñarle: Sentarse, lleva un 0")
    elegir(robot, "Enseñarle: Sentarse, lleva un 34")            # ya van las lecciones del día
    assert g["trucos"]["sentarse"] == 34 and "bastantes lecciones" in robot.dicho()
    p.dia += 1
    G.ensenar(p, g, G.TRUCOS[0])
    G.ensenar(p, g, G.TRUCOS[0])
    assert G.sabe(g, G.TRUCOS[0]) and "Se lo sabe" in robot.dicho()
    robot.app.pila[-1].refrescar(False)
    animo = p.j.animo = 40.0
    elegir(robot, "Pedirle: Sentarse")
    elegir(robot, "Pedirle: Sentarse")
    assert "se sienta" in robot.dicho() and p.j.animo == animo + G.AJ("gato_animo_truco")      # el ánimo, una vez al día
    n = len(robot.dicho())
    _azar(monkeypatch, 0.999)
    G.pedir(p, g, G.TRUCOS[0])
    assert "Se sienta" not in robot.dicho()[n:]


def test_las_ganas_dependen_del_carino_y_del_hambre():
    assert G.colabora_pct({"vinculo": 100, "hambre": 0}) > G.colabora_pct({"vinculo": 20, "hambre": 0}) > G.colabora_pct({"vinculo": 20, "hambre": 100})


@pytest.mark.parametrize("modo", ["listo", "no"])
def test_los_trucos_segun_la_opcion(robot, monkeypatch, modo):
    p, g = _gato(robot, gato_trucos=modo)
    _azar(monkeypatch, 0.999)
    textos = [o.texto for o in G.opciones(p, g)]
    assert any(t.startswith("Trucos de") for t in textos) == (modo == "listo") and any(t.startswith("Jugar con") for t in textos)
    if modo == "listo":
        G.ensenar(p, g, G.TRUCOS[0])
        assert g["trucos"]["sentarse"] == 68                      # colabora siempre y aprende el doble


# ====================================================================== el arañazo
@pytest.mark.parametrize("modo, quita", [("normal", True), ("bufa", False), ("no", False)])
def test_el_aranazo_segun_la_opcion(robot, monkeypatch, modo, quita):
    p, g = _gato(robot, vinculo=5, gato_aranazo=modo)
    _azar(monkeypatch, 0.0)
    p.j.salud = 50.0
    G.acariciar(p, g)
    assert p.j.salud == (50.0 - G.AJ("aranazo_salud") if quita else 50.0)
    assert g["vinculo"] == (5 if modo != "no" else 5 + G.AJ.entero("gato_vinculo_caricia"))
    assert ("bufa" in robot.dicho()) == (modo != "no")


def test_el_aranazo_nunca_tumba_y_un_gato_cuidado_no_arana(robot, monkeypatch):
    p, g = _gato(robot, vinculo=0)
    _azar(monkeypatch, 0.0)
    p.j.salud = 1.5
    for _ in range(5):
        G.acariciar(p, g)
    assert p.j.salud == 1.0
    g.update(vinculo=60, hambre=0)
    p.j.salud = 50.0
    G.acariciar(p, g)
    assert p.j.salud == 50.0 and g["vinculo"] > 60


# ====================================================================== opciones, guardar, datos y sonidos
def test_las_opciones_en_el_menu(robot):
    _gato(robot)
    for clave, serie in (("gato_comida", "racion"), ("gato_trucos", "normal"), ("gato_aranazo", "normal")):
        c = cambiar_opcion(robot, clave, con={"mascotas_mas": True})
        assert c.antes == config.POR_DEFECTO[clave] == serie and c.despues in config.OPCIONES[clave] and clave in opciones_dep.FOTO


def test_guardar_y_cargar_y_un_gato_de_una_partida_de_antes(robot, monkeypatch):
    p, g = _gato(robot)
    _azar(monkeypatch, 0.0)
    G.ensenar(p, g, G.TRUCOS[1])
    j = Jugador()
    j.de_dict(json.loads(json.dumps(p.j.a_dict())))
    assert j.mascotas_mas.gato["trucos"] == {"chocar": 25}
    viejo = {"nombre": "Tizón", "vinculo": 50, "hambre": 0}       # sin sexo, casa, trucos ni lo de hoy
    p.j.mascotas_mas.gato = viejo
    for f in (lambda: G.acariciar(p, viejo), lambda: G.jugar(p, viejo, G.JUEGOS[0]), lambda: G.ensenar(p, viejo, G.TRUCOS[0])):
        f()
    assert viejo["trucos"] == {"sentarse": 34} and _casa(p) is None


def test_los_datos_estan_completos():
    with open(os.path.join(rutas.DATOS, "evolucion.json"), encoding="utf-8") as f:
        d = json.load(f)
    for x in d["juegos_gato"] + d["trucos_gato"]:
        assert x["sonido"] in catalogo_sonidos.FICHAS and x["desc"]
        assert all(x[k] for k in x if k.startswith("frases"))
    assert len(d["trucos_gato"]) == 3 and {"frases_leccion", "frases_hace"} <= set(d["trucos_gato"][0])


def test_los_sonidos_suaves_y_sin_clics():
    s = sintesis_gato._sonidos_gato()
    assert set(s) == {"gato_ronronea", "gato_bufa", "gato_juega"}
    for n, x in s.items():
        assert n in catalogo_sonidos.FICHAS and not sintesis.es_bucle(n)
        x = np.asarray(x, dtype=float)
        e = np.abs(np.fft.rfft(x)) ** 2
        assert np.isfinite(x).all() and 0.3 <= np.max(np.abs(x)) <= 0.75 and abs(x[0]) < 0.01 and abs(x[-1]) < 0.01 and abs(x.mean()) < 0.01, n
        assert e[np.fft.rfftfreq(len(x), 1.0 / sintesis.SR) > 8000].sum() / e.sum() < 0.03, n
