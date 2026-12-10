"""1.8.1: información táctica y mercado negro. Mayúsculas T dice el semáforo de delante con su color y los segundos que le
faltan, y la patrulla más cercana con lo que falta para perderla; Mayúsculas I mira por la ventanilla de un coche aparcado
(y, otra vez, rompe la ventanilla); los receptadores del móvil, con la prima en el desguace; lo que se paga en cada barrio;
los encargos de suministro (comprar, asaltar, producir, entregar a tiempo o tarde, perderlo o renunciar); las casas
amuebladas que se alquilan por más; los superdeportivos; y con los datos, el editor, las opciones, el servidor, las
partidas anteriores y los sonidos."""
import os

import pygame
import pytest

from juego import catalogo_sonidos, menus_juego, mundo as M, rutas, sintesis, tactica as T
from juego.entidades import Jugador, Persona
from juego.menus import Menu
from ayudas.menus import cambiar_opciones

NUEVOS = ("info_tactica", "ventanilla", "receptador", "suministro_encargo", "suministro_entrega", "suministro_producir", "motor_superdeportivo")
SHIFT = pygame.KMOD_LSHIFT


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
    m = robot.app.pila[-1]
    assert isinstance(m, Menu), m
    m.i = next(k for k, o in enumerate(m.opciones) if o.texto.startswith(empieza))
    robot.tecla(pygame.K_RETURN)


def _textos(robot):
    return [o.texto for o in robot.app.pila[-1].opciones]


def _cerrar_menus(robot):
    while robot.app.pila[-1] is not robot.p:
        robot.app.cerrar(robot.app.pila[-1])


def _aparcado(p, modelo="sedan", dx=2.0):
    x, y = p.pos()
    v = p.crear_vehiculo(modelo, x + dx, y, 0, "aparcado")
    v.cerrado, v.con_alarma = True, False
    return v


def _oferta(p, merc, contacto="ramon", cantidad=5, plazo=3, paga=500):
    c = next(c for c in T.CONTACTOS if c["id"] == contacto)
    return {"k": 0, "contacto": c["id"], "nombre": c["nombre"], "lugar": c["lugar"], "merc": merc, "cantidad": cantidad, "plazo": plazo, "paga": paga}


# ====================================================================== datos y editor
def test_los_datos_traen_todo_y_el_editor_lo_edita():
    d = M.cargar_datos(con_mods=False, traducir=False)
    for clave in M.SECCIONES_TACTICA:
        assert d[clave], clave
    assert {"tabaco", "licor", "electronica", "recambios", "cemento"} <= set(T.MERCANCIAS)
    assert all(m["compra_en"] or m["asalto_en"] or m["produce_en"] for m in T.MERCANCIAS.values())
    from juego import mochila
    assert all(o["objeto"] in mochila.CATALOGO for o in T.A_LA_VISTA)
    lugares = {l["id"] for m in d["mapas"] for l in m.get("lugares", [])}
    assert all(c["lugar"] in lugares for c in T.CONTACTOS)
    barrios = {b["id"] for m in d["mapas"] for b in m.get("barrios", [])}
    assert set(T.BARRIOS) <= barrios
    from editor import esquema
    claves = [s[0] for s in esquema.SECCIONES]
    for clave, tipo in (("tactica", "ajuste_tactica"), ("a_la_vista", "a_la_vista"), ("mercancias", "mercancia"),
                        ("contactos_suministro", "contacto_suministro"), ("mercado_barrios", "mercado_barrio")):
        assert clave in claves and tipo in esquema.ESQUEMAS
    campos = {c["k"] for c in esquema.ESQUEMAS["ajuste_tactica"]["campos"]}
    serie = M._leer_json(os.path.join(rutas.DATOS, "tactica.json"))["tactica"][0]
    assert set(serie) <= campos and set(T.AJ._n) | set(T.AJ._l) <= set(serie)
    alq = {c["k"] for c in esquema.ESQUEMAS["ajuste_alquiler"]["campos"]}
    assert {"muebles_milesimas", "muebles_tope_pct", "inquilinos_amueblada"} <= alq
    vida = M._leer_json(os.path.join(rutas.DATOS, "vida.json"))["alquiler"][0]
    assert {"muebles_milesimas", "muebles_tope_pct", "inquilinos_amueblada"} <= set(vida)


def test_un_mod_cambia_la_paga_y_anade_una_mercancia():
    d = M.cargar_datos(con_mods=False, traducir=False)
    d["tactica"][0] = dict(d["tactica"][0], paga_pct=300)
    d["mercancias"].append({"id": "queso", "nombre": "queso curado", "unidad": "rueda", "unidades": "ruedas", "precio": 40, "compra_en": ["tienda"]})
    T.configurar(d)
    T.AJ.configurar(d)
    try:
        assert T.AJ("paga_pct") == 300 and T.MERCANCIAS["queso"]["compra_en"] == ["tienda"]
    finally:
        M.cargar_datos()


# ====================================================================== información táctica
def test_mayusculas_t_dice_el_semaforo_y_los_segundos_que_faltan(robot):
    p = _partida(robot)
    m = p.mundo
    p.j.x, p.j.y = m.carril("V", 3, 0) + 6, 2 * M.B + 40          # en la acera de una avenida, mirando al norte
    p.j.rumbo = 0.0
    robot.frames(1)
    robot.tecla(pygame.K_t, SHIFT)
    dicho = robot.dicho()
    assert "Semáforo del cruce con " + m.calles[3] in dicho and "Cambia en" in dicho and "Nadie te busca" in dicho
    verde = m.verde_vertical(m._idx(p.j.x, m.NX), 3, p.t)
    assert ("en verde para ti" in dicho) == verde
    robot.tecla(pygame.K_t)                                              # la T sola sigue diciendo la hora
    assert "Son las" in robot.dicho().split(" | ")[-1]


def test_mayusculas_t_dice_la_patrulla_y_cuanto_falta_para_perderla(robot):
    p = _partida(robot)
    p.j.estrellas = 2
    p.j.puntos_busqueda = 5
    x, y = p.pos()
    v = p.crear_vehiculo("patrulla", x + 20, y, 0, "policia")
    v.vel = 10.0
    v.rumbo = 270.0                                                      # viene hacia ti, desde el este
    texto = p._tac_policia()
    assert "Nivel de búsqueda 2" in texto and "La patrulla más cercana" in texto and "viene hacia ti" in texto
    assert "Te tienen a la vista" in texto and str(int(T.despiste_total(p, 2))) in texto
    v.x = x + 300                                                        # lejos: ya no te ve, y se cuenta lo que falta
    p.t_evasion = 4.0
    texto = p._tac_policia()
    assert "si sigues así, los pierdes en {n} segundos".format(n=int(T.despiste_total(p, 2) - 4)) in texto
    assert T.despiste_total(p, 2) == 13                                  # a pie: las mismas cuentas que la policía (combate.py)


def test_en_el_mar_no_hay_semaforos(robot):
    p = _partida(robot)
    p.cambiar_mapa("mar", 500, 500)
    robot.frames(1)
    assert p._tac_semaforo() == "Aquí no hay semáforos."


# ====================================================================== la ventanilla
def test_mirar_por_la_ventanilla_y_romperla(robot):
    p = _partida(robot)
    v = _aparcado(p)
    v.con_alarma = True
    v.color = "rojo"
    v.a_la_vista = "portatil_atras"
    robot.tecla(pygame.K_i, SHIFT)
    dicho = robot.dicho()
    assert v.nombre in dicho and "rojo" in dicho and "tiene alarma" in dicho and "seguro puesto" in dicho and "un ordenador portátil" in dicho
    assert robot.app.pila[-1] is p                                       # Mayúsculas I no abre la lista de armas
    robot.tecla(pygame.K_i, SHIFT)                                       # otra vez enseguida: rompe la ventanilla
    assert "Rompes la ventanilla" in robot.dicho() and {"id": "portatil", "robado": True} in p.j.mochila
    assert v.alarma is not None and p.j.puntos_busqueda > 0 and getattr(v, "a_la_vista", None) is None


def test_al_robar_el_coche_te_llevas_lo_que_se_veia(robot):
    p = _partida(robot)
    v = _aparcado(p)
    v.a_la_vista = "camara_atras"
    p._subir(v, True)
    assert {"id": "camara", "robado": True} in p.j.mochila and "En el coche iba una cámara de fotos" in robot.dicho()


def test_cada_plaza_trae_lo_suyo_cada_dia_y_sin_la_opcion_nada(robot):
    p = _partida(robot)
    T.AJ.n.update(asiento_prob=100, sin_seguro_prob=100, golpeado_prob=100)
    try:
        a, b = _aparcado(p), _aparcado(p, dx=-2)
        pl = {"id": 7}
        p.ventanilla_preparar(a, pl, "puerto_bravo")
        p.ventanilla_preparar(b, pl, "puerto_bravo")
        assert a.a_la_vista == b.a_la_vista and a.color == b.color and not a.cerrado and a.salud < a.salud_max
        c = _aparcado(p)
        p.cfg["coches_a_la_vista"] = False
        p.ventanilla_preparar(c, pl, "puerto_bravo")
        assert getattr(c, "a_la_vista", None) is None and c.cerrado and c.salud == c.salud_max
    finally:
        T.AJ.configurar(M.cargar_datos(con_mods=False, traducir=False))


# ====================================================================== receptadores y reventa
def test_los_receptadores_llaman_tras_unos_robos_y_pagan_la_prima(robot):
    p = _partida(robot)
    assert not p.tac()["receptadores"]
    p.j.stats["vehiculos_robados"] = T.AJ.entero("receptadores_robos")
    robot.frames(70)
    assert p.tac()["receptadores"] and "número oculto" in robot.dicho()
    hoy = p.receptadores_hoy()
    assert hoy == p.receptadores_hoy() and {l.tipo for l, _, _ in hoy} == {"desguace"}
    l, mo, pr = next(x for x in hoy if x[0].id == "desguace")
    from juego import desguace
    p.j.x, p.j.y = l.x, l.y
    v = p.crear_vehiculo(mo["id"], l.x, l.y, 0, None)
    p._subir(v, True)
    base = desguace.precio(p, v)
    assert p.precio_receptador(v, base, l) == int(base * (1 + pr / 100.0))
    menus_juego._desguace(p, l)
    assert "con la prima del receptador" in _textos(robot)[0]
    antes = p.j.dinero
    _elegir(robot, "Vender")
    assert p.j.dinero - antes == int(base * (1 + pr / 100.0)) and "Justo lo que buscaba el receptador" in robot.dicho()
    v2 = p.crear_vehiculo(mo["id"], l.x, l.y, 0, None)
    assert p.prima_receptador(v2, l) == 0                                # uno por modelo y día


def test_lo_que_se_paga_cambia_por_barrio_y_se_vende_lo_que_sobra(robot):
    p = _partida(robot)
    p.cfg["precios_receptador"] = "fijos"                       # sin la semana de cada receptador (1.8.3, mercado_semana.py), que mueve los márgenes
    f = {b: p.factor_barrio(b) for b in ("torres", "viejo")}
    assert f == {b: p.factor_barrio(b) for b in ("torres", "viejo")}                  # el mismo todo el día
    for b, base in (("torres", 1.4), ("viejo", 0.85)):                                 # cada barrio, alrededor de lo suyo
        assert base * T.AJ("reventa_min") / 100 <= f[b] <= base * T.AJ("reventa_max") / 100
    p.dia += 1
    assert p.factor_barrio("torres") != f["torres"]                                     # y cambia cada día
    p.dia -= 1
    p.tac()["mercancia"]["tabaco"] = 12
    p.j.x, p.j.y = p.lugares["tienda_centro"].x, p.lugares["tienda_centro"].y
    antes = p.j.dinero
    p.vender_reventa("tabaco")
    assert p.tac()["mercancia"]["tabaco"] == 12 - T.AJ.entero("reventa_lote") and p.j.dinero > antes and "Vendes" in robot.dicho()
    p.cfg["mercado_negro"] = False
    assert p.factor_barrio("torres") == 1.0                              # sin la opción, lo de siempre


def test_las_sustancias_se_pagan_segun_el_barrio(robot):
    p = _partida(robot)
    s = next(iter(p.dato_adulto("sustancias")), None)
    if s is None:
        pytest.skip("sin sustancias en los datos")
    con = p.precio_calle(s["id"])
    p.cfg["mercado_negro"] = False
    sin = p.precio_calle(s["id"])
    b = p.mundo.barrio(*p.pos())["id"]
    p.cfg["mercado_negro"] = True
    assert con == int(sin * p.factor_barrio(b)) or abs(con - sin * p.factor_barrio(b)) <= 1


# ====================================================================== encargos de suministro
def test_un_encargo_comprado_se_entrega_y_se_cobra(robot):
    p = _partida(robot)
    ofertas = p.ofertas_suministro()
    assert len(ofertas) == T.AJ.entero("ofertas_dia") and all(o["paga"] > 0 for o in ofertas)
    texto = p.aceptar_suministro(_oferta(p, "cemento", contacto="benito", cantidad=6, paga=200))
    assert "Trato hecho con Benito" in texto and p.suministro()["cantidad"] == 6
    tienda = p.lugares["tienda_centro"]
    p.j.x, p.j.y = tienda.x, tienda.y
    menus_juego.lugar(p, tienda)
    assert any(t.startswith("Comprar cemento para el encargo") for t in _textos(robot))
    _elegir(robot, "Comprar cemento para el encargo")
    _elegir(robot, "Comprar lo que falta")
    assert p.tac()["mercancia"]["cemento"] == 6 and "Compras 6 sacos de cemento" in robot.dicho()
    _cerrar_menus(robot)
    obra = p.lugares["ferreteria"]
    p.j.x, p.j.y = obra.x, obra.y
    menus_juego.lugar(p, obra)
    antes = p.j.dinero
    _elegir(robot, "Entregar a Benito")
    assert p.j.dinero - antes == 200 and p.suministro() is None and p.tac()["mercancia"]["cemento"] == 0 and p.tac()["hechos"] == 1


def test_tarde_paga_menos_y_pasada_la_gracia_se_pierde(robot):
    p = _partida(robot)
    p.aceptar_suministro(_oferta(p, "cemento", contacto="benito", cantidad=3, plazo=1, paga=400))
    p.tac()["mercancia"]["cemento"] = 3
    p.dia += 2
    antes = p.j.dinero
    p.entregar_suministro()
    assert p.j.dinero - antes == 200 and "tarde" in robot.dicho().lower() or "retraso" in robot.dicho()
    p.aceptar_suministro(dict(_oferta(p, "tabaco", cantidad=3, plazo=1), k=1))
    p.dia += 1 + T.AJ.entero("gracia_dias") + 1
    p.dia_tactica()
    assert p.suministro() is None and p.tac()["perdidos"] == 1 and "se ha cansado de esperar" in robot.dicho()


def test_preguntar_quien_la_guarda_y_asaltar_el_almacen(robot):
    p = _partida(robot)
    p.aceptar_suministro(_oferta(p, "tabaco", cantidad=10))
    p.j.dinero = 5000
    texto = p.investigar_suministro()
    assert p.j.dinero == 5000 - T.AJ.entero("investigar_coste")
    obj = p.lug(p.suministro()["objetivo"])
    assert obj is not None and obj.tipo in T.MERCANCIAS["tabaco"]["asalto_en"] and obj.nombre in texto
    p.j.x, p.j.y = obj.x, obj.y
    menus_juego.lugar(p, obj)
    assert any(t.startswith("Asaltar el almacén: tabaco de contrabando") for t in _textos(robot))
    p.asaltar_almacen(obj)                                              # sin un arma de fuego, no
    assert p.mision is None and "arma de fuego" in robot.dicho()
    p.j.armas["pistola"] = {"cargador": 12, "reserva": 24}
    p.j.arma = "pistola"
    p.asaltar_almacen(obj)
    assert p.mision and p.mision["def"]["id"] == "asalto_almacen" and [x["tipo"] for x in p.mision["def"]["pasos"]] == ["eliminar", "recoger", "policia"]
    p.mision["def"]["al_completar"]()
    assert p.tac()["mercancia"]["tabaco"] >= 1 and p.suministro()["objetivo"] is None and "Cargas" in robot.dicho()


def test_producir_en_una_casa_tuya_y_renunciar(robot):
    p = _partida(robot)
    p.aceptar_suministro(_oferta(p, "licor", cantidad=5))
    casa = next(l for l in p.lugares.values() if l.tipo == "casa" and l.id not in p.j.propiedades)
    assert not p.puede_producir(casa)
    p.j.propiedades.append(casa.id)
    assert p.puede_producir(casa)
    T.AJ.n["producir_fallo"] = 0
    try:
        hora = p.reloj
        p.j.dinero = 10000
        p.producir_suministro(casa, 5)
        assert p.tac()["mercancia"]["licor"] == 5 and p.reloj != hora and "Salen 5 cajas de licor" in robot.dicho()
    finally:
        T.AJ.configurar(M.cargar_datos(con_mods=False, traducir=False))
    p.j.reputacion = fama = 20.0
    texto = p.renunciar_suministro()
    assert p.suministro() is None and p.j.reputacion < fama and "no puedes con el encargo" in texto


def test_el_movil_tiene_mercado_negro(robot):
    p = _partida(robot)
    menus_juego.movil(p)
    assert any(t.startswith("Mercado negro") for t in _textos(robot))
    _elegir(robot, "Mercado negro")
    ops = _textos(robot)
    assert any(t.startswith("Receptadores: todavía no te conocen") for t in ops) and any(t.startswith("Reventa") for t in ops)
    _elegir(robot, _textos(robot)[0][:20])                              # acepta la primera oferta del día
    assert p.suministro() is not None
    _cerrar_menus(robot)
    p.cfg["mercado_negro"] = False
    menus_juego.movil(p)
    assert not any(t.startswith("Mercado negro") for t in _textos(robot))


# ====================================================================== alquiler y superdeportivos
def test_una_casa_amueblada_se_alquila_por_mas(robot):
    p = _partida(robot)
    casa = next(l for l in p.lugares.values() if l.tipo == "casa" and int(l.get("precio", 0) or 0) > 0)
    vacia = p.renta_de(casa)
    from juego import sistemas
    p.j.muebles[casa.id] = [mu[0] for mu in sistemas.MUEBLES[:2]]
    extra = p.renta_muebles(casa)
    assert extra > 0 and p.renta_de(casa) == vacia + extra
    p.j.muebles[casa.id] = [mu[0] for mu in sistemas.MUEBLES]
    assert p.renta_muebles(casa) <= int(p.renta_vacia(casa) * 0.8)        # con su tope
    from juego import alquiler
    ops = alquiler.opciones_casa(p, casa, Menu, menus_juego.Opcion, lambda: None)
    assert ops[0].texto.startswith("Alquilar la casa amueblada")


def test_hay_superdeportivos_que_se_compran_y_se_aparcan():
    d = M.cargar_datos(con_mods=False, traducir=False)
    sup = {v["id"]: v for v in d["vehiculos"] if v.get("motor") == "motor_superdeportivo"}
    assert set(sup) == {"zafiro", "quimera", "tormenta"} and all(v["precio"] >= 100000 for v in sup.values())
    platino = next(l for m in d["mapas"] for l in m.get("lugares", []) if l["id"] == "concesionario")
    assert set(sup) <= set(platino["modelos"])
    marcas = ("ferrari", "lamborghini", "porsche", "bugatti", "mclaren", "aston", "maserati", "bentley", "pagani", "koenigsegg", "bmw", "audi", "mercedes")
    assert not any(m in v["nombre"].lower() for v in sup.values() for m in marcas)
    assert set(sup) <= set(T.AJ.lista("modelos_receptador"))


# ====================================================================== servidor, opciones, teclas, partidas y sonidos
def test_en_un_servidor_no_hay_mercado_negro_y_lo_dice(robot):
    p = _partida(robot)
    p.en_servidor = True
    try:
        assert not T.activo(p) and p.factor_barrio("torres") == 1.0
        ops = T.opciones_movil(p, menus_juego.Opcion)
        assert ops[0].texto == "Mercado negro: no hay en un servidor"
        v = _aparcado(p)
        T.AJ.n["asiento_prob"] = 100
        p.ventanilla_preparar(v, {"id": 3}, "puerto_bravo")
        assert getattr(v, "a_la_vista", None) is None                   # en un servidor no hay nada que coger
        p.j.estrellas = 1
        p.sv_policia_comun = lambda: True
        assert "lo decide el servidor" in p._tac_policia()
    finally:
        p.en_servidor = False
        T.AJ.configurar(M.cargar_datos(con_mods=False, traducir=False))


def test_opciones_teclas_y_mando(robot):
    from juego import ayuda, config, mando
    assert config.POR_DEFECTO["mercado_negro"] is True and config.POR_DEFECTO["coches_a_la_vista"] is True
    for r in cambiar_opciones(robot, ("mercado_negro", "coches_a_la_vista")).values():
        assert r.antes is True and r.despues is False and r.ayuda, r
    assert any(k == "Mayúsculas T" for k, _ in ayuda.TECLAS["general"]) and any(k == "Mayúsculas I" for k, _ in ayuda.TECLAS["pie"])
    teclas = {(e[1], e[2]) for e in mando.MENU_ACCIONES}
    assert (pygame.K_t, pygame.KMOD_SHIFT) in teclas and (pygame.K_i, pygame.KMOD_SHIFT) in teclas
    for idioma in ("es", "en"):
        html = open(os.path.join(rutas.DOCS, f"teclas_{idioma}.html"), encoding="utf-8").read()
        assert ("<kbd>Mayúsculas T</kbd>: información táctica" if idioma == "es" else "<kbd>Shift T</kbd>: tactical information") in html


def test_una_partida_anterior_carga_sin_mercado_negro(robot):
    p = _partida(robot)
    p.aceptar_suministro(_oferta(p, "cemento", contacto="benito"))
    j = Jugador()
    j.de_dict(p.j.a_dict())
    assert j.tactica["suministro"]["merc"] == "cemento"
    viejo = Jugador().a_dict()
    viejo.pop("tactica")
    j = Jugador()
    j.de_dict(viejo)
    assert j.tactica == {}
    p.j = j
    assert p.tac()["suministro"] is None and p.suministro_txt() == "Sin encargo de suministro"


def test_los_sonidos_nuevos_estan_en_todos_los_packs_y_en_genny(robot):
    p = _partida(robot)
    S = sintesis.generar()
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    genny = os.path.join(raiz, "componentes_extra", "sonidos_genny", "pack")
    for n in NUEVOS:
        assert n in S and n in p.mez.sonidos and n in catalogo_sonidos.FICHAS
        for pack in ("por_defecto", "realista", "alternativo", "retro", "envolvente"):
            assert os.path.exists(os.path.join(rutas.PACKS, pack, n + ".flac")), (pack, n)
        assert os.path.exists(os.path.join(genny, n + ".flac")), n
    assert sintesis.VERSION_CACHE >= 40 and sintesis.es_bucle("motor_superdeportivo")
