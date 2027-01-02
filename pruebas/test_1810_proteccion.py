"""Issue 312 (1.8.10): la protección por piezas (proteccion_piezas.py): comprarla y repararla en la armería, ponérsela y
quitársela, el armario de casa, lo que para cada prenda, su peso, que se vea, los enemigos con casco y las partidas antiguas."""
import json
import random
import types

import pygame
import pytest

from ayudas import al_juego, elegir, partida, texto
from ayudas.menus import cambiar_opcion, opciones_del_menu
from juego import gente, heridas as H, menus_lugar, menus_movil, menus_partidas as MP, mochila, proteccion_piezas as P
from juego.entidades import Jugador, Persona
from juego.estado_proteccion import nueva


class Azar:
    """Un azar que siempre saca lo mismo: 0 es «sale» y 0.999 es «no sale»."""
    def __init__(self, n=0.0):
        self.n = n

    def random(self):
        return self.n

    def choice(self, lista):
        return lista[0]


def _poner(p, *idents):
    for i in idents:
        x = p.sis.proteccion._nueva(i)
        p.j.proteccion.puesta[p.sis.proteccion.zona(i)] = x
    return p.j.proteccion.puesta


def _ids(p):
    return {z: x["id"] for z, x in p.j.proteccion.puesta.items()}


def _armeria(p):
    p.cfg["armas_categorias"] = False                      # todo seguido; por categorías, en test_armas_por_categorias.py
    menus_lugar._armeria(p, next(l for l in p.lugares.values() if l.tipo == "armeria"))


def _textos(robot):
    return [texto(o) for o in robot.app.pila[-1].opciones]


def _opcion(robot, trozo):
    return next(o for o in robot.app.pila[-1].opciones if trozo in texto(o))


def _enemigo(p, casco=True, **kw):
    x, y = p.pos()
    e = Persona("enemigo", x + 10, y, "Agente de asalto")
    e.salud = 200.0
    e.hostil, e.arma, e.de_casco = True, kw.get("arma", "fusil"), casco
    p.personas.append(e)
    return e


# ------------------------------------------------------------------ la armería, como la usa una persona
def test_comprar_en_la_armeria_varias_prendas_y_ponerselas(robot):
    p = partida(robot, dinero=10000)
    _armeria(p)
    elegir(robot, "Protección: chalecos")
    elegir(robot, "Chaleco antibalas")
    assert _ids(p) == {"cuerpo": "chaleco"} and p.j.blindaje == 100 and p.j.dinero == 9650
    elegir(robot, "Casco balístico")
    assert _ids(p) == {"cuerpo": "chaleco", "cabeza": "casco"} and p.j.blindaje == 140
    elegir(robot, "Casco balístico")                             # ya lo llevas, y está entero: no se cobra
    assert p.j.dinero == 9000 and "Ya la llevas puesta" in robot.dicho()
    elegir(robot, "Chaleco pesado")                              # el de antes no se pierde: queda quitado
    assert _ids(p)["cuerpo"] == "chaleco_pesado" and [x["id"] for x in p.j.proteccion.encima] == ["chaleco"]
    assert "lo tienes quitado" in robot.dicho()
    ayuda = _opcion(robot, "Casco balístico").ayuda
    assert "para la cabeza" in ayuda and "se ve" in ayuda and "pesa 1,5 kilos" in ayuda and "90 por ciento" in ayuda


def test_el_equipo_completo_son_cuatro_prendas(robot):
    p = partida(robot, dinero=5000)
    p.sis.proteccion.comprar("equipo_tactico", 2600)
    assert _ids(p) == {"cuerpo": "pechera", "cabeza": "casco", "brazos": "brazos", "piernas": "piernas"} and p.j.dinero == 2400
    p.sis.proteccion.comprar("equipo_tactico", 2600)
    assert p.j.dinero == 2400


def test_sin_dinero_no_te_la_llevas(robot):
    p = partida(robot, dinero=100)
    p.sis.proteccion.comprar("casco", 650)
    assert not p.j.proteccion.puesta and p.j.dinero == 100


# ------------------------------------------------------------------ reparar
def test_reparar_cuesta_segun_el_dano_y_desde_la_tercera_aguanta_menos(robot):
    p = partida(robot, dinero=100000)
    s = p.sis.proteccion
    x = _poner(p, "chaleco")["cuerpo"]
    assert s.precio_reparar(x) == 0
    x["estado"] = 50.0
    medio = s.precio_reparar(x)
    x["estado"] = 0.0
    assert s.precio_reparar(x) == 210 and medio == 105           # el 60 por ciento de 350, y la mitad del daño, la mitad
    tope = []
    for _ in range(10):
        x["estado"] = 0.0
        s._pagar_arreglo([x], s.precio_reparar(x), lambda: None)
        tope.append(round(x["max"]))
    assert tope == [100, 100, 90, 80, 70, 60, 50, 40, 40, 40]
    assert "Te conviene comprarte otra cosa" in robot.dicho()


def test_reparar_en_la_armeria_con_las_teclas(robot):
    p = partida(robot, dinero=1000)
    _poner(p, "chaleco", "casco")
    p.j.proteccion.puesta["cuerpo"]["estado"] = p.j.proteccion.puesta["cabeza"]["estado"] = 0.0
    _armeria(p)
    elegir(robot, "Protección: chalecos")
    assert any(t.startswith("Reparar chaleco antibalas, ya no para nada: ") for t in _textos(robot)), _textos(robot)
    elegir(robot, "Reparar todo")
    assert p.j.blindaje == 140 and p.j.dinero < 1000 and not any(t.startswith("Reparar") for t in _textos(robot))


@pytest.mark.parametrize("modo", ["desgaste", "sin_desgaste", "no"])
def test_cada_grado_de_reparar(robot, modo):
    p = partida(robot, dinero=100000, proteccion_reparar=modo)
    s = p.sis.proteccion
    x = _poner(p, "chaleco")["cuerpo"]
    x["estado"], x["rep"] = 0.0, 5
    assert len(s.opciones_reparar(1.0, lambda: None)) == (0 if modo == "no" else 1)
    if modo != "no":
        s._reparar(x)
        assert x["max"] == (100 if modo == "sin_desgaste" else 60)


# ------------------------------------------------------------------ parar los golpes
def test_cada_prenda_para_lo_de_su_zona(robot):
    p = partida(robot)
    s = p.sis.proteccion
    q = _poner(p, "chaleco", "casco")
    assert s.parar(20, "pecho") == pytest.approx(4)              # el 80 por ciento: ni un punto más con el casco
    assert q["cuerpo"]["estado"] == pytest.approx(84) and q["cabeza"]["estado"] == 40
    assert s.parar(20, "cabeza") == pytest.approx(4)             # el casco para casi todo
    assert q["cabeza"]["estado"] == pytest.approx(24) and q["cuerpo"]["estado"] == pytest.approx(84)
    _poner(p, "chaleco")
    del q["cabeza"]
    assert s.parar(20, "pierna") == pytest.approx(12)            # sin nada en la pierna, el chaleco ayuda menos
    q.clear()
    assert s.parar(20, "pecho") == 20


def test_sin_las_zonas_de_las_heridas_todo_cuenta(robot):
    p = partida(robot, heridas_zonas=False)
    _poner(p, "casco")
    assert p.sis.heridas.zona_golpe((0, 0), Azar()) is None
    assert p.sis.proteccion.parar(20, None) == pytest.approx(4)


def test_el_casco_quita_casi_todo_el_dano_de_mas_y_las_piernas_evitan_la_herida(robot):
    p = partida(robot)
    h = p.sis.heridas
    sin = h.al_herido(20, (0, 0), Azar(0.999), zona="cabeza")
    _poner(p, "casco", "piernas")
    assert sin > 0 and h.al_herido(20, (0, 0), Azar(0.999), zona="cabeza") == pytest.approx(sin * 0.1)
    h.al_herido(20, (0, 0), Azar(0.0), zona="pierna")
    assert "pierna" not in p.j.heridas.zonas
    p.j.proteccion.puesta.clear()
    h.al_herido(20, (0, 0), Azar(0.0), zona="pierna")
    assert "pierna" in p.j.heridas.zonas


def test_se_rompe_con_aviso_y_sonido_y_te_la_siguen_pudiendo_reparar(robot, monkeypatch):
    p = partida(robot)
    sonidos = []
    monkeypatch.setattr(p, "son", lambda n, **k: sonidos.append(n))
    x = _poner(p, "chaleco")["cuerpo"]
    x["estado"] = 40.0
    p.sis.proteccion.parar(10, "pecho")
    assert "Chaleco antibalas: le queda poco" in robot.dicho() and "proteccion_rota" not in sonidos
    p.sis.proteccion.parar(100, "pecho")
    assert x["estado"] == 0 and _ids(p) == {"cuerpo": "chaleco"} and sonidos.count("proteccion_rota") == 1
    assert "ya no aguanta más" in robot.dicho() and p.sis.proteccion.precio_reparar(x) > 0
    p.estado()                                                   # la V
    assert "chaleco antibalas ya no para nada" in robot.dicho()


def test_un_disparo_de_verdad_gasta_la_prenda_de_la_zona(robot, monkeypatch):
    p = partida(robot)
    q = _poner(p, "chaleco", "piernas")
    monkeypatch.setattr(p.sis.heridas, "zona_golpe", lambda origen, azar=None: "pierna")
    p.j.salud = 100.0
    x, y = p.pos()
    p.danar_jugador(10, (x + 5, y))
    assert q["piernas"]["estado"] < 45 and q["cuerpo"]["estado"] == 100 and 90 < p.j.salud < 100


# ------------------------------------------------------------------ sencilla, y cambiar de una a otra
def test_sencilla_es_un_solo_numero_como_siempre(robot):
    p = partida(robot, dinero=5000, proteccion_modo="sencilla")
    _armeria(p)
    t = _textos(robot)
    assert not any("Casco" in x or "Protección:" in x for x in t) and any(x.startswith("Equipo táctico completo: ") for x in t)
    elegir(robot, "Chaleco antibalas")
    assert p.j.blindaje == 100 and "Chaleco antibalas puesto. Blindaje 100" in robot.dicho()
    al_juego(robot)
    assert p.sis.proteccion.parar(20, "cabeza") == pytest.approx(4) and p.j.blindaje == pytest.approx(84)
    p.sis.proteccion.parar(500, None)
    assert p.j.blindaje == 0 and "El chaleco ya no aguanta más" in robot.dicho()
    _armeria(p)
    elegir(robot, "Reparar chaleco")
    assert p.j.blindaje == 100
    assert p.sis.proteccion.factor_velocidad() == 1.0


def test_al_cambiar_de_modo_no_se_pierde_nada(robot):
    p = partida(robot, dinero=5000, proteccion_modo="sencilla")
    p.sis.proteccion.comprar("equipo_tactico", 2600)
    assert p.j.blindaje == 200
    p.j.blindaje = 100
    p.cfg["proteccion_modo"] = "piezas"
    assert p.sis.proteccion.piezas() and len(_ids(p)) == 4
    assert all(x["estado"] == pytest.approx(x["max"] / 2) for x in p.j.proteccion.puesta.values())
    p.cfg["proteccion_modo"] = "sencilla"
    antes = p.j.blindaje
    p.sis.proteccion.parar(10, "cabeza")
    assert p.j.blindaje == pytest.approx(antes - 8)


# ------------------------------------------------------------------ ponérsela, quitársela y el armario
def test_quitarsela_y_ponersela_en_el_inventario(robot):
    p = partida(robot)
    _poner(p, "chaleco", "casco")
    p.cfg["movil_categorias"] = "lista"
    menus_movil.movil(p)
    elegir(robot, "Inventario", contiene=True)
    elegir(robot, "Blindaje: 140")
    elegir(robot, "Casco balístico")
    assert _ids(p) == {"cuerpo": "chaleco"} and "Te quitas: Casco balístico" in robot.dicho()
    elegir(robot, "Casco balístico, sin poner")
    assert _ids(p) == {"cuerpo": "chaleco", "cabeza": "casco"} and not p.j.proteccion.encima
    elegir(robot, "Casco balístico")
    elegir(robot, "Deshacerte de casco")
    assert not p.j.proteccion.encima and p.j.blindaje == 100
    p.j.objetos["chaleco"] = 1                                   # uno comprado a otro jugador
    elegir(robot, "Ponerte un chaleco nuevo", refrescar=True)
    assert p.j.objetos["chaleco"] == 0 and len(p.j.proteccion.encima) == 1
    _enemigo(p)
    elegir(robot, "Chaleco antibalas")
    assert _ids(p) == {"cuerpo": "chaleco"} and "Ahora no" in robot.dicho()


def test_guardarla_en_casa_y_sacarla(robot):
    p = partida(robot)
    _poner(p, "chaleco", "casco")
    casa = next(l for l in p.lugares.values() if l.tipo == "casa")
    mochila.menu_armario(p, casa)
    elegir(robot, "Quitarte y guardar casco")
    assert _ids(p) == {"cuerpo": "chaleco"} and [x["id"] for x in p.almacen(casa.id)["protecciones"]] == ["casco"]
    assert "una prenda de protección" in p.almacen_txt(casa.id)
    d = json.loads(json.dumps(p.j.a_dict()))
    otro = Jugador()
    otro.de_dict(d)
    assert [x["id"] for x in otro.almacen[casa.id]["protecciones"]] == ["casco"]
    assert any(s.lugar is casa for s in p.sis.proteccion.donde_tengo())
    p.sis.proteccion.perder()                                    # detenida: lo de casa sigue allí
    assert p.j.blindaje == 0 and len(p.sis.proteccion.guardadas(casa.id)) == 1
    elegir(robot, "Sacar casco", refrescar=True)
    assert _ids(p) == {"cabeza": "casco"} and not p.sis.proteccion.guardadas(casa.id)


# ------------------------------------------------------------------ el peso
@pytest.mark.parametrize("modo,frena", [("normal", 1.0), ("suave", 0.5), ("no", 0.0)])
def test_el_peso_frena_cansa_y_se_oye(robot, modo, frena):
    p = partida(robot, proteccion_peso=modo)
    s = p.sis.proteccion
    ligera = p.mod_velocidad()
    _poner(p, "chaleco")
    assert s.factor_velocidad() == s.factor_cansancio() == 1.0 and s.ruido() == 0 and p.mod_velocidad() == ligera
    _poner(p, "chaleco_pesado")                                  # 12 kilos: 8 de más
    assert s.factor_velocidad() == pytest.approx(1 - 0.16 * frena) and s.factor_cansancio() == pytest.approx(1 + 0.4 * frena)
    assert s.ruido() == pytest.approx(1.2 * frena) and p.mod_velocidad() == pytest.approx(ligera * (1 - 0.16 * frena))


# ------------------------------------------------------------------ que se vea
def _con_agente(p):
    x, y = p.pos()
    e = Persona("policia", x + 5, y, "Agente")
    p.personas.append(e)
    return e


def test_la_policia_y_la_gente_se_fijan_en_lo_que_se_ve(robot):
    p = partida(robot, charla_peatones="normal")
    s = p.sis.proteccion
    sube = []
    p.vg_subir = lambda n, *a, **k: sube.append(n)
    agente = _con_agente(p)
    _poner(p, "chaleco_discreto")
    s._mirar(Azar())
    assert not sube                                              # lo discreto no se ve
    _poner(p, "chaleco")
    s._mirar(Azar(0.999))
    assert not sube
    s._mirar(Azar())
    s._mirar(Azar())                                             # y no se repite enseguida
    assert sube == [5] and "chaleco antibalas" in robot.dicho()
    p.personas.remove(agente)
    x, y = p.pos()
    p.personas.append(Persona("civil", x + 3, y, "Vecina"))
    s._mirar(Azar())
    assert sube == [5, 1]
    p.t += 1000
    p.cfg["proteccion_vista"] = "no"
    s._mirar(Azar())
    assert sube == [5, 1]


def test_con_realista_no_te_dejan_entrar_en_un_banco(robot):
    p = partida(robot)
    banco = types.SimpleNamespace(tipo="banco", id="un_banco")
    _poner(p, "casco")
    for modo, para in (("normal", False), ("suave", False), ("no", False), ("realista", True)):
        p.cfg["proteccion_vista"] = modo
        assert bool(p.portero_no_deja(banco)) is para, modo
    p.j.proteccion.puesta.clear()
    assert not p.portero_no_deja(banco)


# ------------------------------------------------------------------ los enemigos
def test_el_casco_de_un_enemigo_para_la_mitad_hasta_que_se_rompe(robot):
    p = partida(robot)
    s = p.sis.proteccion
    e = _enemigo(p)
    assert s.casco_txt(e) == " con casco"
    p.danar_persona(e, 20)
    assert e.salud == pytest.approx(190) and "lleva casco" in robot.dicho()
    p.danar_persona(e, 40)
    assert e.salud == pytest.approx(165) and e.casco == 0 and "Le has roto el casco" in robot.dicho() and not s.casco_txt(e)
    p.danar_persona(e, 20)
    assert e.salud == pytest.approx(145)


def test_cada_grado_de_los_enemigos_con_casco(robot, monkeypatch):
    p = partida(robot)
    s = p.sis.proteccion
    monkeypatch.setattr(P, "_AZAR", Azar())
    corriente = {}
    for modo in ("no", "algunos", "muchos"):
        p.cfg["enemigos_casco"] = modo
        corriente[modo] = (s._casco(_enemigo(p, True)) > 0, s._casco(_enemigo(p, False)) > 0, s._casco(_enemigo(p, False, arma="bate")) > 0)
    assert corriente == {"no": (False, False, False), "algunos": (True, False, False), "muchos": (True, True, False)}
    civil = Persona("civil", 0, 0, "Vecina")
    assert s._casco(civil) == 0


def test_los_agentes_de_asalto_lo_llevan_en_los_datos(robot):
    p = partida(robot)
    tipos = {t["id"]: t.get("casco") for t in p.datos["tipos_enemigo"]}
    assert tipos["asalto"] and tipos["especial"]
    e = Persona("enemigo", 0, 0, "x")
    gente.vestir(e, gente.enemigo({"clase": "asalto"}))
    assert e.de_casco


# ------------------------------------------------------------------ el número de siempre, las partidas y el resto del juego
def test_el_blindaje_se_lee_y_se_cambia_como_un_numero():
    j = Jugador()
    assert j.blindaje == 0 and "blindaje" not in vars(j)
    for n, prendas in ((100, 1), (150, 1), (200, 3), (0, 0), (30, 1), (250, 4), (400, 4)):
        j.blindaje = 0
        j.blindaje = n
        assert j.blindaje == n and len(j.proteccion.puesta) == prendas, n
    j.blindaje -= 60
    assert j.blindaje == 340 and j.a_dict()["blindaje"] == 340


def test_una_partida_antigua_sale_con_su_chaleco():
    for n in (0, 35.5, 100, 200):
        d = Jugador().a_dict()
        for k in ("proteccion_puesta", "proteccion_encima"):
            del d[k]
        d["blindaje"] = n
        j = Jugador()
        j.de_dict(d)
        assert j.blindaje == n and bool(j.proteccion.puesta) == bool(n)


def test_datos_malos_en_la_partida_no_la_rompen():
    d = Jugador().a_dict()
    d["proteccion_puesta"] = {"cuerpo": {"id": "chaleco", "estado": "mucho", "max": 100}, "cola": nueva("casco", 40), "cabeza": nueva("casco", 40), "brazos": 7}
    d["proteccion_encima"] = [None, nueva("brazos", 35), {"id": 4}]
    d["blindaje"] = 40
    j = Jugador()
    j.de_dict(d)
    assert list(j.proteccion.puesta) == ["cabeza"] and len(j.proteccion.encima) == 1 and j.blindaje == 40


def test_guardar_y_cargar_la_partida_entera(robot):
    p = partida(robot)
    _poner(p, "chaleco_discreto", "casco")["cabeza"].update(estado=12.0, rep=3, max=36.0)
    p.j.proteccion.encima.append(nueva("brazos", 35))
    esperado = json.loads(json.dumps(p.j.proteccion.a_dict()))
    MP.escribir_ranura(p, "1")
    with open(MP._archivo("1"), encoding="utf-8") as f:
        d = json.load(f)
    j = Jugador()
    j.de_dict(d["jugador"])
    assert j.proteccion.a_dict() == esperado and j.blindaje == 87


def test_te_dan_un_chaleco_y_el_tuyo_mejor_no_se_pierde(robot):
    p = partida(robot)
    s = p.sis.proteccion
    assert "Te pones" in s.dar_chaleco() and p.j.blindaje == 100
    _poner(p, "chaleco_pesado")
    assert "No te lo pones" in s.dar_chaleco() and _ids(p) == {"cuerpo": "chaleco_pesado"} and len(p.j.proteccion.encima) == 1
    p.j.proteccion.puesta["cuerpo"]["estado"] = 10.0
    s.dar_chaleco()
    assert _ids(p) == {"cuerpo": "chaleco"}


def test_los_refuerzos_de_la_ropa_se_van_con_la_ropa(robot):
    from juego import vestuario
    p = partida(robot)
    con = next(x for x in p.datos["prendas"] if x.get("blindaje"))
    sin = next(x for x in p.datos["prendas"] if not x.get("blindaje"))
    vestuario.poner_prenda(p, con)
    assert p.j.blindaje == con["blindaje"]
    vestuario.poner_prenda(p, sin)
    assert p.j.blindaje == 0
    _poner(p, "chaleco")
    vestuario.poner_prenda(p, con)
    assert _ids(p) == {"cuerpo": "chaleco"} and p.j.blindaje == 100


def test_las_opciones_estan_en_el_menu_con_su_ayuda_y_se_cambian(robot):
    ops = opciones_del_menu(robot)
    for k in ("proteccion_modo", "proteccion_reparar", "proteccion_peso", "proteccion_vista", "enemigos_casco"):
        assert k in ops and len(ops[k].ayuda) > 80, k
    r = cambiar_opcion(robot, "proteccion_reparar")
    assert (r.antes, r.despues) == ("desgaste", "sin_desgaste")
    r = cambiar_opcion(robot, "proteccion_modo")
    assert (r.antes, r.despues) == ("piezas", "sencilla")


def test_los_datos_y_el_editor_casan(robot):
    from editor import esquema as E
    p = partida(robot)
    s = p.sis.proteccion
    campos = {c["k"] if "k" in c else c.get("id") for c in E.ESQUEMAS["proteccion"]["campos"]}
    for x in p.datos["protecciones"]:
        assert set(x) <= campos, (x["id"], set(x) - campos)
        assert s.partes(x["id"]) or s.aguanta(x["id"]) == x["blindaje"]
    assert set(p.datos["proteccion_piezas"][0]) == {"id"} | set(P.AJ._n) | set(P.AJ._l)
    assert H.AJ("cabeza_dano") > 1 and random is not None
