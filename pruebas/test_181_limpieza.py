"""Issue 67 (1.8.1): el agua limpia. La basura que pescas va a una bolsa y se deja en un contenedor; el trabajo de
limpieza, pagado o de voluntario, en el mar (lo que flota y lo del fondo) y en la orilla de un río; el agua que mejora con
la limpieza y empeora sola; la Poza del Río Frío y el balneario de «Aguas turbias»; la gente que tira basura; la radio;
y con los datos, el editor, las opciones, el servidor, las partidas anteriores y los sonidos."""
import math
import os

import pygame
import pytest

from juego import catalogo_sonidos, limpieza as L, menus_lugares, mundo as M, rutas, sintesis
from juego.entidades import Jugador
from juego.menus import Menu
from ayudas.menus import cambiar_opciones

NUEVOS = ("basura_bolsa", "basura_contenedor", "basura_flota", "basura_sacar", "basura_chatarra", "vertido", "agua_limpia")


def _partida(robot, **opciones):
    p = robot.nueva_partida()
    for k, v in dict(dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada"), **opciones).items():
        p.cfg[k] = v
    p.t_evento = 1e9
    for v in [v for v in p.vehiculos if v is not p.j.veh]:
        p.quitar_vehiculo(v)
    p.personas = []
    p.t_poblar = 1e9
    return p


def _elegir(robot, empieza):
    """Elige en el menú de arriba la opción que empieza así, con Intro."""
    m = robot.app.pila[-1]
    assert isinstance(m, Menu), m
    m.i = next(k for k, o in enumerate(m.opciones) if o.texto.startswith(empieza))
    robot.tecla(pygame.K_RETURN)


def _pescar(robot, p, nombre, agua="mar"):
    """Pesca de verdad, con solo ese «pez» en el agua."""
    serie = p.datos["peces"]
    p.datos["peces"] = [x for x in serie if x["nombre"] == nombre]
    try:
        p.empezar_pesca(desde_muelle=True, agua=agua)
        p.pesca["fase"] = "pica"
        robot.tecla(pygame.K_SPACE)
    finally:
        p.datos["peces"] = serie


def _ir(robot, p, x, y, n=2):
    p.j.x, p.j.y = x, y
    p.aire = p.aguante = 100.0
    robot.frames(n)


# ====================================================================== datos y editor
def test_los_datos_traen_todo_y_el_editor_lo_edita():
    d = M.cargar_datos(con_mods=False, traducir=False)
    for clave in M.SECCIONES_LIMPIEZA:
        assert d[clave], clave
    assert {z["id"] for z in L.ZONAS} >= {"bahia_cala", "bahia_puerto", "poza_rio_frio", "mar_abierto"}
    assert {"flota", "fondo", "orilla"} == {x for b in L.BASURAS for x in b["donde"]}
    assert {"moto", "carro", "redes_viejas", "botella", "bidon"} <= {b["id"] for b in L.BASURAS}
    assert [x["nombre"] for x in d["peces"] if x.get("basura")] == ["una bota vieja", "un neumático viejo", "una bolsa de plástico"]
    poza = next(z for z in L.ZONAS if z["id"] == "poza_rio_frio")
    assert poza["mision"] == "f01" and poza["balneario"] == "ff_balneario" and any(m["id"] == "f01" for m in d["misiones"])
    from editor import esquema
    claves = [s[0] for s in esquema.SECCIONES]
    for clave, tipo in (("limpieza", "ajuste_limpieza"), ("aguas_limpieza", "zona_agua"), ("basuras", "basura_ronda")):
        assert clave in claves and tipo in esquema.ESQUEMAS
    assert claves.index("limpieza") == claves.index("peces") + 1
    campos = {c["k"] for c in esquema.ESQUEMAS["ajuste_limpieza"]["campos"]}
    serie = M._leer_json(os.path.join(rutas.DATOS, "limpieza.json"))["limpieza"][0]
    assert set(serie) <= campos                                          # cada dato del archivo tiene su campo
    assert set(L.AJ._n) | set(L.AJ._l) <= set(serie)                     # y cada ajuste del código, su dato
    assert "basura" in {c["k"] for c in esquema.ESQUEMAS["pez"]["campos"]}
    from editor.modelo import Catalogo
    assert {k for k, _ in Catalogo(d).opciones("donde_basura")} == {"flota", "fondo", "orilla"}


def test_un_mod_cambia_la_paga_y_anade_una_zona(robot):
    d = M.cargar_datos(con_mods=False, traducir=False)
    d["limpieza"][0] = dict(d["limpieza"][0], euros_kilo=10)
    d["aguas_limpieza"].append({"id": "mi_charca", "nombre": "la charca", "sitios": [{"mapa": "villaseca"}]})
    L.configurar(d)
    L.AJ.configurar(d)
    try:
        assert L.AJ.entero("euros_kilo") == 10 and any(z["id"] == "mi_charca" for z in L.ZONAS)
    finally:
        M.cargar_datos()


# ====================================================================== la basura que pescas
def test_la_bota_vieja_va_a_la_bolsa_y_se_deja_en_el_contenedor_de_la_lonja(robot):
    p = _partida(robot)
    lonja = p.lugares["cb_cofradia"]
    p.cambiar_mapa("cala_brava", lonja.x, lonja.y)
    robot.frames(2)
    _pescar(robot, p, "una bota vieja")
    assert "a la bolsa de basura" in robot.dicho() and len(p.limpieza_estado()["bolsa"]) == 1
    _pescar(robot, p, "un neumático viejo")
    bolsa = p.limpieza_estado()["bolsa"]
    assert [x["n"] for x in bolsa] == ["una bota vieja", "un neumático viejo"] and {x["z"] for x in bolsa} == {"bahia_cala"}
    assert p.j.pescado == []                                             # la basura no es pesca que se venda
    antes = p.j.dinero
    menus_lugares.pescaderia(p, lonja)
    _elegir(robot, "Dejar la basura en el contenedor y cobrar")
    assert p.limpieza_estado()["bolsa"] == [] and p.j.dinero > antes and "contenedor de la cooperativa" in robot.dicho()
    assert any(o.texto.startswith("Contenedor de la cooperativa: tu bolsa de basura está vacía") for o in robot.app.pila[-1].opciones)
    # sin cobrar: una buena acción, que sube el prestigio
    robot.tecla(pygame.K_ESCAPE)
    _pescar(robot, p, "un neumático viejo")
    prestigio, buenas = p.j.ciudadania, p.j.stats.get("buenas_acciones", 0)
    menus_lugares.pescaderia(p, lonja)
    _elegir(robot, "Dejar la basura en el contenedor sin cobrar")
    assert p.j.ciudadania > prestigio and p.j.stats["buenas_acciones"] == buenas + 1


def test_la_bolsa_se_llena(robot):
    p = _partida(robot)
    for _ in range(L.AJ.entero("bolsa_max")):
        _pescar(robot, p, "una bolsa de plástico")
    _pescar(robot, p, "una bota vieja")
    assert len(p.limpieza_estado()["bolsa"]) == L.AJ.entero("bolsa_max") and "va llena" in robot.dicho()


def test_con_el_agua_limpia_sale_menos_basura_y_mas_peces_buenos(robot):
    p = _partida(robot)
    z = next(z for z in L.ZONAS if z["id"] == "bahia_cala")
    peces = [x for x in p.datos["peces"] if not x.get("aguas") or "mar" in x["aguas"]]
    ps = {"mapa": "cala_brava", "agua": "mar", "x": 100.0, "y": 10.0}

    def reparto():
        w = p.limpieza_pesos(peces, ps)
        basura = sum(wi for wi, x in zip(w, peces) if L.es_basura(x)) / sum(w)
        buenos = sum(wi for wi, x in zip(w, peces) if x.get("valor", 0) >= L.AJ("valor_bueno")) / sum(w)
        return basura, buenos
    p.limpieza_estado()["zonas"][z["id"]] = 0.0
    sucia = reparto()
    p.limpieza_estado()["zonas"][z["id"]] = 100.0
    limpia = reparto()
    assert limpia[0] < sucia[0] / 5 and limpia[1] > sucia[1] * 1.5
    p.limpieza_estado()["zonas"][p.limpieza_zona("puerto_bravo", "mar")["id"]] = 100.0      # pescas en el puerto de la localidad donde estás
    assert p.limpieza_espera("mar", 100.0, 10.0) < 1.0
    p.cfg["limpieza_agua"] = False                                       # con la opción quitada, como antes
    assert p.limpieza_pesos(peces, ps) == [x.get("peso", 1) for x in peces] and p.limpieza_espera("mar", 0, 0) == 1.0


def test_sin_la_opcion_la_basura_no_vale_nada_y_desaparece(robot):
    p = _partida(robot, limpieza_agua=False)
    _pescar(robot, p, "una bota vieja")
    assert "No vale nada" in robot.dicho() and p.limpieza_estado()["bolsa"] == []
    menus_lugares.pescaderia(p, p.lugares["lonja"])
    assert not any("basura" in o.texto.lower() or "limpiar" in o.texto.lower() for o in robot.app.pila[-1].opciones)


# ====================================================================== el trabajo de limpieza en el mar
def test_limpieza_pagada_de_la_bahia_flotando_y_buceando(robot):
    p = _partida(robot)
    cof = p.lugares["cb_cofradia"]
    p.cambiar_mapa("cala_brava", cof.x, cof.y)
    robot.frames(2)
    menus_lugares.pescaderia(p, cof)
    _elegir(robot, "Limpiar el agua, pagado")
    t = p.trabajo
    assert t["tipo"] == "limpieza" and t["fase"] == "zarpar" and "Zarpa" in robot.dicho()
    p.cambiar_mapa("mar", 1300.0, 1400.0)                                # zarpar no acaba el trabajo
    robot.frames(3)
    assert p.trabajo is t and t["fase"] == "ronda" and p.nadando
    flotan = [q for q in t["piezas"] if not q["fondo"]]
    fondo = [q for q in t["piezas"] if q["fondo"]]
    assert len(flotan) == L.AJ.entero("ronda_flotan") and len(fondo) == L.AJ.entero("ronda_fondo") and "en el fondo" in robot.dicho()
    assert all(L._agua_abierta(p.mundo, q["x"], q["y"]) for q in t["piezas"])        # en agua abierta: nadando hacia ella no se sale a tierra
    assert p.gps is not None and p.mez.sonidos.get("basura_flota") is not None
    zona = next(z for z in L.ZONAS if z["id"] == "bahia_cala")
    antes_agua, antes_dinero = p.limpieza_valor(zona), p.j.dinero
    for q in flotan:
        _ir(robot, p, q["x"], q["y"])
    assert t["n"] == len(flotan) and p.trabajo is t and p.j.dinero > antes_dinero
    q = fondo[0]
    _ir(robot, p, q["x"], q["y"])
    assert q in t["piezas"] and "bucea con la X" in robot.dicho()          # nadando por encima no se coge: hay que bajar
    robot.tecla(pygame.K_x)
    assert p.buceando
    for q in fondo:
        _ir(robot, p, q["x"], q["y"])
    assert p.trabajo is None and "Ronda completa" in robot.dicho() and "Prima por la ronda completa" in robot.dicho()
    assert p.limpieza_valor(zona) > antes_agua and p.j.stats["basura_kilos"] > 0 and p.j.stats.get("serv_limpieza") == 1


def test_lo_del_fondo_a_veces_guarda_algo_de_valor(robot, monkeypatch):
    p = _partida(robot)
    p.cambiar_mapa("mar", 1300.0, 1400.0)
    robot.frames(2)
    z = next(z for z in L.ZONAS if z["id"] == "bahia_cala")
    p.empezar_limpieza(z, False)
    t = p.trabajo
    q = next(q for q in t["piezas"] if q["fondo"])
    monkeypatch.setattr(L.AJ, "n", dict(L.AJ.n, tesoro_pct=100))
    robot.tecla(pygame.K_x)
    _ir(robot, p, q["x"], q["y"])
    assert q not in t["piezas"] and p.j.mochila and "Entre la chatarra aparece" in robot.dicho()


def test_desde_el_barco_hay_que_aflojar_y_la_j_la_deja(robot):
    p = _partida(robot)
    p.cambiar_mapa("mar", 1300.0, 1400.0)
    robot.frames(2)
    v = p.crear_vehiculo("lancha", p.j.x, p.j.y, 0, None)
    p._subir(v, False, callar=True)
    robot.frames(2)
    z = next(z for z in L.ZONAS if z["id"] == "bahia_cala")
    p.empezar_limpieza(z, True)
    t = p.trabajo
    q = next(q for q in t["piezas"] if not q["fondo"])
    v.x, v.y, v.vel = q["x"], q["y"], 12.0
    robot.frames(1)
    assert q in t["piezas"] and "Afloja" in robot.dicho()
    v.vel = 0.0
    robot.frames(2)
    assert q not in t["piezas"]
    robot.tecla(pygame.K_j)
    assert p.trabajo is None and "Dejas la limpieza" in robot.dicho()


# ====================================================================== el río, la poza y el balneario
def test_aguas_turbias_cierra_los_banos_y_limpiar_la_poza_los_abre_antes(robot):
    p = _partida(robot)
    bal = p.lugares["ff_balneario"]
    p.cambiar_mapa("fuentefria", bal.x, bal.y)
    robot.frames(2)
    f01 = next(m for m in p.datos["misiones"] if m["id"] == "f01")
    p.completadas.append("f01")
    p.limpieza_mision(f01)
    assert "los baños tardarán unos días" in robot.dicho() and p.limpieza_cerrado(bal) == L.AJ.entero("reabre_dias")
    poza = next(z for z in L.ZONAS if z["id"] == "poza_rio_frio")
    p.limpieza_estado()["zonas"][poza["id"]] = L.AJ("reabre_limpieza") - 1
    menus_lugares.hotel(p, bal)
    assert robot.app.pila[-1].opciones[0].texto.startswith("Los baños siguen cerrados")
    assert not any(o.texto.startswith("Bañarte") for o in robot.app.pila[-1].opciones)
    _elegir(robot, "Limpiar el agua de voluntario")
    t = p.trabajo
    rio = p.lugares["ff_rio"]
    assert t["fase"] == "ronda" and len(t["piezas"]) == L.AJ.entero("ronda_orilla")
    assert all(math.hypot(q["x"] - rio.x, q["y"] - rio.y) <= L.AJ("orilla_max") + 4 and p.mundo.transitable(q["x"], q["y"]) for q in t["piezas"])
    prestigio = p.j.ciudadania
    for q in list(t["piezas"]):
        _ir(robot, p, q["x"], q["y"])
    assert p.trabajo is None and p.j.ciudadania > prestigio
    assert "el balneario abre antes" in robot.dicho() and p.limpieza_cerrado(bal) == 0
    menus_lugares.hotel(p, bal)
    _elegir(robot, "Bañarte en las aguas termales")
    assert "aguas termales" in robot.dicho() and p.j.salud == p.j.salud_max


def test_pescar_en_la_poza_cuenta_para_la_poza(robot):
    p = _partida(robot)
    rio = p.lugares["ff_rio"]
    p.cambiar_mapa("fuentefria", rio.x, rio.y)
    robot.frames(2)
    menus_lugares.punto_pesca(p, rio)
    assert robot.app.pila[-1].opciones[0].texto == "Pescar aquí"
    _elegir(robot, "Pescar aquí")
    assert p.pesca and p.pesca["agua"] == "rio"
    p.pesca = None
    _pescar(robot, p, "un neumático viejo", agua="rio")
    assert p.limpieza_estado()["bolsa"][-1]["z"] == "poza_rio_frio"


def test_un_rio_sin_zona_tiene_la_suya(robot):
    p = _partida(robot)
    z = p.limpieza_zona("villaseca", "rio", 10, 10)
    assert z["id"] == "villaseca:rio" and z["nombre"] == "el río de Villaseca" and p.limpieza_zona_id("villaseca:rio")["id"] == z["id"]
    assert p.limpieza_zona("mar", "mar", 1300, 1350)["id"] == "bahia_cala" and p.limpieza_zona("mar", "mar", 1200, 300)["id"] == "mar_abierto"


# ====================================================================== el agua se ensucia sola y la radio lo cuenta
def test_si_nadie_limpia_el_agua_empeora_cada_dia_hasta_un_minimo(robot):
    p = _partida(robot)
    z = next(z for z in L.ZONAS if z["id"] == "bahia_puerto")
    p.dia_limpieza()
    antes = p.limpieza_valor(z)
    p.pasar_horas(24 * 3)
    assert p.limpieza_valor(z) == pytest.approx(antes - 3 * L.AJ("ensucia_dia"))
    p.pasar_horas(24 * 200)
    assert p.limpieza_valor(z) == L.AJ("minimo")


def test_la_radio_cuenta_quien_limpia_y_lo_que_esta_sucio(robot):
    p = _partida(robot)
    cala = next(z for z in L.ZONAS if z["id"] == "bahia_cala")
    d = p.limpieza_estado()
    for z in L.ZONAS:
        d["zonas"][z["id"]] = 50.0
    d["zonas"]["bahia_cala"] = 90.0
    d["kilos"]["bahia_cala"] = 12.0
    posibles = {f.replace("{lugar}", "Cala Brava").replace("{zona}", cala["nombre"]) for f in L.AJ.lista("frases_radio_limpia")}
    assert len(p.limpieza_noticias()) == 1 and p.limpieza_noticias()[0] in posibles
    assert "Los pescadores de Cala Brava agradecen a quien está limpiando la bahía de Cala Brava." in posibles
    vistas = {p.noticia() for _ in range(300)}
    assert vistas & posibles and not any("botas viejas en el mar" in n for n in vistas)
    d["zonas"]["bahia_cala"] = 10.0
    assert p.limpieza_noticias()[0] in {f.replace("{lugar}", "Cala Brava").replace("{zona}", cala["nombre"]) for f in L.AJ.lista("frases_radio_sucia")}


# ====================================================================== la gente que tira basura
def test_un_barco_tira_basura_y_lo_denuncias(robot, monkeypatch):
    p = _partida(robot)
    p.cambiar_mapa("mar", 1300.0, 1400.0)
    robot.frames(2)
    cala = next(z for z in L.ZONAS if z["id"] == "bahia_cala")
    antes_agua = p.limpieza_valor(cala)
    v = p.vertido()
    assert v["tipo"] == "barco" and p.mundo.superficie(v["x"], v["y"]) == "agua" and any(f.split("{")[0][:20] in robot.dicho() for f in L.AJ.lista("frases_vertido_barco"))
    assert p.limpieza_valor(cala) < antes_agua and isinstance(robot.app.pila[-1], Menu)
    monkeypatch.setattr(L.random, "random", lambda: 0.0)
    dinero = p.j.dinero
    _elegir(robot, "Denunciarlo a la policía")
    assert p.j.dinero > dinero and "recompensa" in robot.dicho() and p.limpieza_valor(cala) == pytest.approx(antes_agua)


def test_te_encargas_tu_y_recoges_lo_tirado(robot):
    p = _partida(robot)
    p.cambiar_mapa("mar", 1300.0, 1400.0)
    robot.frames(2)
    v = p.vertido()
    _elegir(robot, "Encargarte tú")
    assert p.gps is not None and "Vas a por ellos" in robot.dicho()
    _ir(robot, p, v["x"], v["y"])
    assert "salen pitando" in robot.dicho()
    t = p.trabajo
    assert t["tipo"] == "limpieza" and len(t["piezas"]) == L.AJ.entero("vertido_piezas") and not t["pagado"]


def test_los_del_camion_plantan_cara(robot, monkeypatch):
    p = _partida(robot)
    rio = p.lugares["ff_rio"]
    p.cambiar_mapa("fuentefria", rio.x + 10, rio.y)
    robot.frames(2)
    v = p.vertido()
    assert v["tipo"] == "camion" and any(f.split("{")[0][:20] in robot.dicho() for f in L.AJ.lista("frases_vertido_camion"))
    _elegir(robot, "Encargarte tú")
    monkeypatch.setattr(L.random, "random", lambda: 0.0)
    _ir(robot, p, v["x"], v["y"], 1)
    monkeypatch.undo()
    assert p.evento and p.evento["tipo"] == "vertido" and all(e.hostil for e in p.evento["personas"]) and "vienen a por ti" in robot.dicho()
    for e in p.evento["personas"]:
        p.danar_persona(e, 999)
    dinero = p.j.dinero
    robot.frames(3)
    assert p.evento is None and p.j.dinero > dinero and "Huyen y dejan la basura" in robot.dicho()


def test_quien_tira_basura_sale_solo_con_sus_opciones_y_sin_servidor(robot):
    p = _partida(robot, sucesos=True)
    p.cambiar_mapa("mar", 1300.0, 1400.0)
    robot.frames(2)
    p._t_vertido = 0.0
    robot.frames(1)
    assert isinstance(robot.app.pila[-1], Menu) and robot.app.pila[-1].opciones[0].texto == "Denunciarlo a la policía"
    robot.tecla(pygame.K_ESCAPE)
    for k in ("contaminadores", "sucesos", "limpieza_agua"):
        p.cfg[k] = False
        p._t_vertido = 0.0
        robot.frames(1)
        assert robot.app.pila[-1] is p, k
        p.cfg[k] = True
    p.en_servidor = True
    p._t_vertido = 0.0
    robot.frames(1)
    assert robot.app.pila[-1] is p
    p.en_servidor = False


# ====================================================================== servidor, opciones, partidas y sonidos
def test_en_un_servidor_no_se_paga_y_lo_dice(robot):
    p = _partida(robot)
    _pescar(robot, p, "una bota vieja")
    p.en_servidor = True
    try:
        ops = [o.texto for o in L.opciones_lugar(p, p.lugares["lonja"])]
        assert "Cobrar la basura: no se puede en un servidor" in ops and "Limpieza pagada: no se puede en un servidor" in ops
        assert "Limpiar el agua de voluntario" in ops and "Dejar la basura en el contenedor sin cobrar" in ops
        p.limpieza_vaciar_bolsa(True)                                    # aunque se pida, no cobra
        assert "sin cobrar nada" in robot.dicho()
    finally:
        p.en_servidor = False


def test_las_opciones_estan_en_opciones_con_su_ayuda(robot):
    from juego import config, menus_juego
    assert config.POR_DEFECTO["limpieza_agua"] is True and config.POR_DEFECTO["contaminadores"] is True
    for r in cambiar_opciones(robot, ("limpieza_agua", "contaminadores"), con={"sucesos": True}).values():
        assert r.antes is True and r.despues is False and r.ayuda, r


def test_el_movil_dice_como_esta_el_agua(robot):
    p = _partida(robot)
    _pescar(robot, p, "una bota vieja")
    from juego import menus_juego
    menus_juego.menu_agua(p)
    m = robot.app.pila[-1]
    assert m.titulo.startswith("El agua: ") and "una bota vieja" in m.opciones[0].texto
    assert any(o.texto.startswith("La bahía de Cala Brava: ") for o in m.opciones)


def test_la_partida_guarda_el_agua_y_una_anterior_carga_sin_nada(robot):
    p = _partida(robot)
    _pescar(robot, p, "una bota vieja")
    d = p.j.a_dict()
    j = Jugador()
    j.de_dict(d)
    assert j.limpieza["bolsa"][0]["n"] == "una bota vieja" and j.limpieza["zonas"]
    viejo = Jugador().a_dict()
    viejo.pop("limpieza")
    j = Jugador()
    j.de_dict(viejo)
    assert j.limpieza == {}


def test_los_sonidos_nuevos_estan_en_todos_los_packs_y_en_genny(robot):
    p = _partida(robot)
    S = sintesis.generar()
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    genny = os.path.join(raiz, "componentes_extra", "sonidos_genny", "pack")
    for n in NUEVOS:
        assert n in S and n in p.mez.sonidos and n in catalogo_sonidos.FICHAS and not catalogo_sonidos.es_orientacion(n)
        for pack in ("por_defecto", "realista", "alternativo", "retro", "envolvente"):
            assert os.path.exists(os.path.join(rutas.PACKS, pack, n + ".flac")), (pack, n)
        assert os.path.exists(os.path.join(genny, n + ".flac")), n
    assert sintesis.VERSION_CACHE >= 32
