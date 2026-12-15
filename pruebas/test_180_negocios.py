"""1.8.0, issue 59: negocios del crimen más grandes y una bolsa que reacciona a lo que haces.

La bolsa cae cuando atracas un local de una empresa, das un golpe a uno de sus bancos, saboteas sus camiones o destrozas
uno de sus locales, y su rival sube; la venta en corto deja ganar con ello. Además: la nave de exportación de coches, el
almacén de contrabando por mar y aire (guardacostas, radar y controles), el taller de armas con los pedidos de las bandas y
sus redadas, la discoteca que se dirige, y el blanqueo en todos ellos. Todo en los datos y en el editor."""
import os

import pygame

from juego import bolsa as B
from juego import imperio as I
from juego import menus_juego, mundo as M, rutas
from juego.entidades import Jugador
from juego.menus import Menu


def _dicho(robot, desde):
    return " | ".join(robot.app.voz.registro[desde:])


def _cerrar(robot):
    p = robot.p
    while robot.app.pila[-1] is not p:
        robot.app.pila.pop()


def _partida(robot):
    p = robot.nueva_partida()
    p.j.dinero = 300000
    return p


def _cumplir(p):
    """Da por hecha la misión en curso, como si el jugador hubiera llegado al final."""
    assert p.mision is not None
    p._completar_mision()


def _textos(menu):
    return [o.texto for o in menu.opciones]


# ------------------------------------------------------------------ datos y editor
def test_los_datos_y_el_editor_lo_cubren_todo():
    from editor import esquema
    d = M.cargar_datos(con_mods=False)
    for k in ("exportacion", "encargos_exportacion", "contrabando", "rutas_contrabando", "taller_armas", "pedidos_armas", "discoteca", "discoteca_opciones"):
        assert d[k], k
        assert any(s[0] == k for s in esquema.SECCIONES), k
    lugares = {l["id"] for m in d["mapas"] for l in m.get("lugares", [])}
    modelos = {v["id"] for v in d["vehiculos"]}
    bandas = {b["nombre"] for b in d["bandas"]}
    for e in d["bolsa_empresas"]:                                # lo que posee cada empresa existe en el mapa
        assert e["locales"] and set(e["locales"]) <= lugares, e["id"]
        assert set(e["camiones"]) <= lugares and e["modelo_camion"] in modelos, e["id"]
        assert not e.get("rival") or e["rival"] in {x["id"] for x in d["bolsa_empresas"]}
    assert all(r["recogida"] in lugares for r in d["rutas_contrabando"])
    assert {r["medio"] for r in d["rutas_contrabando"]} == {"mar", "aire"}
    assert all(x["modelo"] in modelos for x in d["encargos_exportacion"])
    assert len({x["rareza"] for x in d["encargos_exportacion"]}) >= 3                      # hay raros y corrientes
    assert all(x["banda"] in bandas for x in d["pedidos_armas"])
    assert {o["tipo"] for o in d["discoteca_opciones"]} == set(I.TIPOS_DISCO)
    assert set(d["desguace"][0]["modelos_encargo"]) <= modelos
    campos = lambda t: {c["k"] for c in esquema.ESQUEMAS[t]["campos"]}
    for seccion, esq in (("exportacion", "ajuste_exportacion"), ("contrabando", "ajuste_contrabando"), ("taller_armas", "ajuste_taller_armas"), ("discoteca", "ajuste_discoteca")):
        aj = I.AJUSTES[seccion]
        assert set(aj._n) | set(aj._l) <= campos(esq), seccion
        assert set(d[seccion][0]) <= campos(esq), seccion                                   # y todo lo de los datos
    assert set(B.AJ._n) | set(B.AJ._l) <= campos("ajuste_bolsa")
    assert {"locales", "camiones", "modelo_camion", "rival"} <= campos("empresa_bolsa")
    assert {"plazas", "discoteca"} <= campos("lugar")
    tipos = dict(esquema.TIPOS_LUGAR)
    assert {"exportacion", "contrabando", "taller_armas", "escondite"} <= set(tipos)
    # las discotecas se marcan en los datos, no por su nombre
    assert {l["id"] for m in d["mapas"] for l in m.get("lugares", []) if l.get("discoteca")} == {"club_neon", "sl_discoteca"}


def test_los_sonidos_nuevos_estan_en_todos_los_sitios():
    from juego import catalogo_sonidos as CS, sintesis
    for s in ("guardacostas", "carga_cajas", "sabotaje", "redada"):
        assert os.path.exists(os.path.join(rutas.DATOS, "..", "sonidos", "por_defecto", s + ".flac")), s
        assert os.path.exists(os.path.join(rutas.base(), "componentes_extra", "sonidos_genny", "pack", s + ".flac")), s
        assert s in CS.FICHAS, s
    assert sintesis.es_bucle("guardacostas")


def test_una_partida_vieja_carga_sin_lo_nuevo(robot):
    p = _partida(robot)
    d = p.j.a_dict()
    for k in ("imperio", "cortos", "bolsa_golpes"):
        d.pop(k)
    j = Jugador()
    j.de_dict(d)
    p.j = j
    assert p.imp()["locales"] == [] and p.cortos() == {} and p.imperio_resumen() == []
    p.dia_imperio()
    p.mover_bolsa()


# ------------------------------------------------------------------ la bolsa reacciona
def test_atracar_un_local_hunde_a_su_empresa_y_sube_su_rival(robot, monkeypatch):
    p = _partida(robot)
    # Comparamos el mismo impacto de partida. Con sorteos independientes,
    # la mitad del máximo (7 %) puede superar el mínimo (3 %) del primer golpe.
    base = B.AJ("caida_atraco_min")
    monkeypatch.setitem(B.AJ.n, "caida_atraco_max", base)
    j = p.j
    l = p.lugares["mercado_pb"]                                  # de Conservas Cala Brava; su rival es la Naviera
    j.acciones["conservas"] = 100
    j.acciones["naviera"] = 100
    antes, rival = p.precio_accion("conservas"), p.precio_accion("naviera")
    p.dar_arma("pistola", 30)
    j.arma = "pistola"
    n = len(robot.app.voz.registro)
    assert p.atracar_local(l)
    assert p.precio_accion("conservas") < antes and p.precio_accion("naviera") > rival
    dicho = _dicho(robot, n)
    assert "Conservas Cala Brava" in dicho and "Naviera Poniente" in dicho
    assert j.bolsa_noticias[0]["id"] in ("conservas", "naviera")
    # un segundo golpe el mismo día cae menos
    caida1 = antes - p.precio_accion("conservas")
    p2 = p.precio_accion("conservas")
    assert p2 == round(antes * (1 - base / 100), 2)
    p.bolsa_golpe("mercado_pb", "atraco")
    assert 0 < p2 - p.precio_accion("conservas") < caida1
    repetida = base / 100 * (B.AJ("golpe_repite_pct") / 100)
    assert p.precio_accion("conservas") == round(p2 * (1 - repetida), 2)
    assert j.bolsa_golpes["conservas"] == [p.dia, 2]
    _cerrar(robot)


def test_un_golpe_a_un_banco_hunde_a_su_duena(robot):
    p = _partida(robot)
    antes = p.precio_accion("belmonte")
    p.empezar_atraco_banco(p.lugares["banco"])
    assert p.mision["def"]["id"] == "atraco_banco"
    _cumplir(p)
    assert p.precio_accion("belmonte") <= antes * (1 - B.AJ("caida_banco_min") / 100.0) + 0.01
    assert any("Banco Mercantil" in x["texto"] for x in p.j.bolsa_noticias)


def test_vender_en_corto_y_que_el_banco_lo_cierre(robot):
    p = _partida(robot)
    j = p.j
    dinero = j.dinero
    ok, texto = p.abrir_corto("lucero", 100)
    assert ok and "garantía" in texto and j.dinero < dinero
    garantia = j.cortos["lucero"]["garantia"]
    p.bolsa_golpe("sl_super", "atraco")                          # un local de Lucero Tecnología
    assert p.corto_balance("lucero") > 0
    antes = j.dinero
    balance, texto = p.cerrar_corto("lucero")
    assert balance > 0 and j.dinero == antes + garantia + balance and "lucero" not in j.cortos
    # si la empresa sube mucho, a medianoche el banco la cierra y se queda la garantía
    p.abrir_corto("minas", 50)
    j.bolsa["minas"] = p.precio_accion("minas") * 3
    n = len(robot.app.voz.registro)
    p.revisar_cortos()
    assert "minas" not in j.cortos and "garantía" in _dicho(robot, n)
    # y el menú de la bolsa lo ofrece
    from juego import menus_extra
    menus_extra.bolsa(p)
    m = robot.app.pila[-1]
    m.i = next(k for k, o in enumerate(m.opciones) if o.texto.startswith("Grupo Belmonte"))
    robot.tecla(pygame.K_RETURN)
    textos = _textos(robot.app.pila[-1])
    assert any(t.startswith("Vender en corto 10") for t in textos) and any(t.startswith("Es dueña de") for t in textos)
    _cerrar(robot)


def test_sabotear_un_camion_y_destrozar_un_local(robot, monkeypatch):
    p = _partida(robot)
    j = p.j
    l = p.lugares["concesionario"]                               # del Grupo Belmonte, y de ahí salen sus camiones
    m = Menu(robot.app, "Prueba", [])
    robot.app.abrir(m)
    from juego import menus_imperio
    menus_imperio.opciones_lugar(p, l, m)
    textos = _textos(m)
    assert any("Sabotear un camión de Grupo Belmonte" in t for t in textos)
    assert any(t.startswith("Destrozar el local") for t in textos)
    m.refrescar(False)                                           # siguen al volver a leer el menú
    assert any("Sabotear" in t for t in _textos(m))
    _cerrar(robot)
    for variante in (0.1, 0.9):                                  # las dos maneras: perseguir el camión o cortarle los frenos
        monkeypatch.setattr(I.random, "random", lambda v=variante: v)
        ok, _ = p.sabotear_camion(l, "belmonte")
        assert ok and p.mision["def"]["id"] == "sabotaje"
        assert p.mision["def"]["pasos"][0]["tipo"] == ("perseguir" if variante < 0.5 else "recoger")
        assert p.mision["def"]["pasos"][-1]["tipo"] == "policia"
        p.abandonar_mision()
    monkeypatch.undo()
    antes = p.precio_accion("belmonte")
    j.ciudadania = 50.0
    p.sabotear_camion(l, "belmonte")
    _cumplir(p)
    assert p.precio_accion("belmonte") < antes and j.ciudadania < 50.0 and j.stats.get("sabotajes") == 1
    # destrozar: con algo en la mano
    j.arma = "punos"
    ok, texto = p.destrozar_local(p.lugares["restaurante"])
    assert not ok and "manos" in texto
    p.dar_arma("bate")
    j.arma = "bate"
    antes = p.precio_accion("belmonte")
    ok, texto = p.destrozar_local(p.lugares["restaurante"])
    assert ok and j.puntos_busqueda > 0 and p.precio_accion("belmonte") < antes
    assert not p.destrozar_local(p.lugares["restaurante"])[0]                       # una vez al día
    assert p.local_te_recuerda(p.lugares["restaurante"])


# ------------------------------------------------------------------ exportar coches
def test_la_nave_de_exportacion(robot, monkeypatch):
    p = _partida(robot)
    j = p.j
    l = p.lugares["nave_exportacion"]
    menus_juego.lugar(p, l)
    m = robot.app.pila[-1]
    assert m.opciones[0].texto.startswith("Comprar la nave")
    robot.tecla(pygame.K_RETURN)
    assert p.imp_tuyo(l)
    _cerrar(robot)
    pedidos = p.exp_pedidos()
    assert len(pedidos) == I.AJ_EXP.entero("pedidos")
    raro = dict(pedidos[0], rareza=3)
    corriente = dict(pedidos[0], rareza=0)
    assert p.exp_pago(raro, 100) > p.exp_pago(corriente, 100) > p.exp_pago(corriente, 60)         # los raros y los enteros pagan más
    # un encargo desde la nave: robar el coche y traerlo
    x = pedidos[0]
    ok, _ = p.exp_buscar(l, x)
    assert ok and p.mision["def"]["pasos"][0]["tipo"] == "robar" and p.mision["def"]["pasos"][1]["lugar"] == l.id
    p.mision["def"]["_estado"] = 80.0
    _cumplir(p)
    assert len(p.exp()["coches"]) == 1 and p.exp()["coches"][0]["estado"] == 80 and x["lleno"]
    # otro que traes conduciendo
    y = next(q for q in p.exp_pedidos() if not q["lleno"])
    v = p.crear_vehiculo(y["modelo"], l.x, l.y, 0, None)
    j.veh = v
    v.salud = v.salud_max * 0.3                                  # demasiado tocado
    ok, texto = p.exp_meter_vehiculo(l, v)
    assert not ok and "por ciento" in texto
    v.salud = v.salud_max
    ok, texto = p.exp_meter_vehiculo(l, v)
    assert ok and j.veh is None and len(p.exp()["coches"]) == 2
    # embarcar: sale bien
    monkeypatch.setattr(I, "_prob", lambda pct: False)
    valor = p.exp_valor_carga()
    dinero = j.dinero
    ok, texto = p.exp_embarcar(l)
    assert ok and j.dinero == dinero + valor and not p.exp()["coches"] and p.exp()["calor"] > 0
    # embarcar: inspección
    z = next(q for q in p.exp_pedidos() if not q["lleno"])
    p.exp_meter(l, z["modelo"], 90)
    monkeypatch.setattr(I, "_prob", lambda pct: True)
    dinero = j.dinero
    ok, _ = p.exp_embarcar(l, soborno=True)
    assert ok and j.dinero < dinero and not p.exp()["coches"] and p.imp_precintado(l) and j.puntos_busqueda > 0
    assert p.exp_riesgo(True) < p.exp_riesgo()
    menus_juego.lugar(p, l)                                      # precintada: no se entra
    assert robot.app.pila[-1] is p and "precintad" in robot.dicho()


def test_el_desguace_lee_sus_encargos_de_los_datos(robot):
    p = _partida(robot)
    from juego import desguace
    p.empezar_encargo_coche(p.lugares["desguace"])
    assert p.mision["def"]["pasos"][0]["modelo"] in desguace.AJ.lista("modelos_encargo")


# ------------------------------------------------------------------ contrabando
def test_el_contrabando_por_mar(robot, monkeypatch):
    p = _partida(robot)
    j = p.j
    l = p.lugares["almacen_contrabando"]
    assert p.imp_comprar(l)[0]
    rutas_hoy = p.con_rutas_hoy()
    assert 1 <= len(rutas_hoy) <= I.AJ_CON.entero("rutas_dia") and rutas_hoy == p.con_rutas_hoy()          # las mismas todo el día
    r = dict(next(x for x in I.RUTAS if x["medio"] == "mar"), cajas=5, valor=300)
    p.reloj = 12 * 60                                            # de día el barco no sale
    ok, texto = p.con_empezar(l, r)
    assert not ok and "Vuelve a esa hora" in texto
    p.reloj = 23 * 60
    ok, _ = p.con_empezar(l, r)
    assert ok and p.mision["def"]["id"] == "contrabando"
    p._siguiente_paso()                                          # ya en el barco, con la carga
    assert p._con_paso_carga() is not None
    # los guardacostas: si se pegan, se llevan la carga
    x, y = p.pos()
    p._gc_empieza(x, y)
    assert p._gc is not None
    p._gc["x"], p._gc["y"] = x + 1, y
    dinero = j.dinero
    n = len(robot.app.voz.registro)
    p._gc_paso(0.1, x, y)
    assert p._gc is None and p.mision is None and j.dinero < dinero and str(I.AJ_CON.entero("decomiso_multa")) in _dicho(robot, n)
    _cerrar(robot)
    # y si te alejas, te pierden
    p.con_empezar(l, r)
    p._siguiente_paso()
    p._gc_empieza(x, y)
    p._gc["x"], p._gc["y"] = x + I.AJ_CON("gc_escapa") + 10, y
    p._gc_paso(0.1, x, y)
    assert p._gc is None and p.mision is not None
    _cumplir(p)
    assert p.con()["cajas"] == 5 and p.con()["valor"] == 300
    euros, texto = p.con_vender(l, 2)
    assert euros > 0 and p.con()["cajas"] == 3
    # redada a medianoche, si hay mucha carga
    monkeypatch.setattr(I, "_prob", lambda pct: True)
    n = len(robot.app.voz.registro)
    p.dia_imperio()
    assert p.con()["cajas"] == 0 and l.nombre in _dicho(robot, n) and "antecedentes" in _dicho(robot, n)


def test_el_contrabando_por_aire_y_el_radar(robot, monkeypatch):
    p = _partida(robot)
    l = p.lugares["almacen_contrabando"]
    p.imp_comprar(l)
    r = dict(next(x for x in I.RUTAS if x["medio"] == "aire"), cajas=4, valor=500)
    p.reloj = 23 * 60
    assert p.con_empezar(l, r)[0]
    p._siguiente_paso()
    ms = p._con_paso_carga()
    k = ms["paso"]
    p._con_detectado(ms, 3, "Te ha visto el radar.")             # lo que pasa al volar alto con la carga, o en un control
    pasos = p.mision["def"]["pasos"]
    assert pasos[p.mision["paso"]]["tipo"] == "policia" and p.mision["paso"] == k
    assert pasos[k + 1]["tipo"] == "ir" and pasos[k + 1]["lugar"] == l.id
    assert p.j.puntos_busqueda > 0
    # el control de carretera: al cambiar de localidad por tierra, con la carga
    p.abandonar_mision()
    assert p.con_empezar(l, r)[0]
    p._siguiente_paso()
    monkeypatch.setattr(I, "_prob", lambda pct: True)
    p._con_mapa = "villaseca"
    p._con_vigilar(0.1)
    assert p.mision["def"]["pasos"][p.mision["paso"]]["tipo"] == "policia"


# ------------------------------------------------------------------ el taller de armas
def test_el_taller_de_armas(robot, monkeypatch):
    p = _partida(robot)
    p.cfg["taller_armas_modelos"] = "antes"                     # el taller de antes, sin modelos ni cola (taller_modelos.py, 1.8.5)
    j = p.j
    l = p.lugares["taller_armas"]
    p.imp_comprar(l)
    ok, _ = p.arm_material(10)
    assert ok and p.arm()["material"] == 10
    monkeypatch.setattr(I, "_prob", lambda pct: False)
    p.dia_imperio()
    assert p.arm()["armas"] == I.AJ_ARM.entero("produccion_dia") and p.arm()["material"] == 10 - 2 * I.AJ_ARM.entero("produccion_dia")
    pedidos = p.arm_pedidos()
    assert pedidos and pedidos == p.arm_pedidos()
    x = dict(pedidos[0], n=2)
    p.arm()["pedidos"][0] = x
    rep = p.rep_banda(x["banda"])
    monkeypatch.setattr(I.random, "random", lambda: 0.99)        # sin trampa ni policía
    ok, _ = p.arm_entregar(l, x)
    assert ok and p.arm()["armas"] == I.AJ_ARM.entero("produccion_dia") - 2 and len(p.mision["def"]["pasos"]) == 1
    dinero = j.dinero
    _cumplir(p)
    assert j.dinero >= dinero + 2 * x["precio"] and p.rep_banda(x["banda"]) > rep and p.arm()["calor"] > 0
    monkeypatch.setattr(I.random, "random", lambda: 0.0)         # una trampa
    p.arm()["armas"] = 10
    y = dict(p.arm_pedidos()[0], n=2)
    p.arm_entregar(l, y)
    assert p.mision["def"]["pasos"][1]["tipo"] == "eliminar"
    p.abandonar_mision()
    euros, texto = p.arm_vender_suelto()
    assert euros > 0
    # la redada se lo lleva todo y precinta el taller
    monkeypatch.setattr(I, "_prob", lambda pct: True)
    p.dia_imperio()
    assert p.arm()["armas"] == 0 and p.imp_precintado(l)
    # en un servidor, el juego lo dice
    p.en_servidor = True
    assert p.imp_motivo() and not p.arm_vender_suelto()[0]
    assert "otro jugador" in p.arm_vender_suelto()[1]
    menus_juego.lugar(p, l)
    assert "otro jugador" in robot.dicho()
    p.en_servidor = False


# ------------------------------------------------------------------ la discoteca
def test_la_discoteca(robot, monkeypatch):
    p = _partida(robot)
    j = p.j
    l = p.lugares["club_neon"]
    j.propiedades.append(l.id)
    menus_juego.lugar(p, l)
    textos = _textos(robot.app.pila[-1])
    assert any(t.startswith("Discoteca. Fama") for t in textos) and any(t.startswith("DJ:") for t in textos) and "El sótano" in textos
    _cerrar(robot)
    assert not p.es_discoteca(p.lugares["lavanderia"])           # un negocio cualquiera no lo es
    dj = I.opciones_disco("dj")[0]
    seg = max(I.opciones_disco("seguridad"), key=lambda o: o["seguridad"])
    p.disco_poner(l, "dj", dj["id"])
    p.disco_poner(l, "seguridad", seg["id"])
    p.disco_poner(l, "musica", dj["musicas"][0] if I.opcion_disco(dj["musicas"][0]) else I.opciones_disco("musica")[0]["id"])
    promo = I.opciones_disco("promocion")[0]
    assert p.disco_promocionar(l, promo["id"])[0]
    assert not p.disco_promocionar(l, promo["id"])[0]           # una a la vez
    fama = p.disco(l)["fama"]
    monkeypatch.setattr(I, "_prob", lambda pct: False)
    n = len(robot.app.voz.registro)
    p.dia_imperio()
    assert p.disco(l)["fama"] > fama and "Club Neón" in _dicho(robot, n) and "euros" in _dicho(robot, n)
    # el sótano guarda lo del almacén y el taller
    p.imp_comprar(p.lugares["almacen_contrabando"])
    p.con()["cajas"], p.con()["valor"] = 8, 300.0
    p.disco_sotano(l, "cajas", 5)
    assert p.con()["cajas"] == 3 and p.disco(l)["cajas"] == 5
    # la redada de la discoteca encuentra el sótano
    monkeypatch.setattr(I, "_prob", lambda pct: True)
    p.con()["cajas"] = 0
    n = len(robot.app.voz.registro)
    p.dia_imperio()
    assert p.disco(l)["cajas"] == 0 and "sótano" in _dicho(robot, n)
    assert any("discoteca con fama" in t for t in p.imperio_resumen())


# ------------------------------------------------------------------ blanqueo y servidor
def test_blanquear_en_los_negocios_nuevos(robot, monkeypatch):
    p = _partida(robot)
    j = p.j
    assert p.blanqueo_activo()
    monkeypatch.setattr(I, "_prob", lambda pct: False)
    for ident, aj in (("nave_exportacion", I.AJ_EXP), ("almacen_contrabando", I.AJ_CON), ("taller_armas", I.AJ_ARM)):
        l = p.lugares[ident]
        p.imp_comprar(l)
        p.hon_negro(20000)
        negro, dinero = p.negro(), j.dinero
        k, texto = p.imp_blanquear(l, aj, 1000)
        assert k == 1000 and p.negro() == negro - 1000 and j.dinero == dinero - int(1000 * aj("blanqueo_comision") / 100.0), ident
        k, _ = p.imp_blanquear(l, aj, 10 ** 6)
        assert k == aj.entero("blanqueo_max") - 1000                                     # hasta el tope del día
        assert p.imp_blanquear(l, aj, 100)[0] == 0
    disco = p.lugares["club_neon"]
    j.propiedades.append(disco.id)
    k, _ = p.imp_blanquear(disco, I.AJ_DIS, 500, p.disco_blanqueo_factor(disco))
    assert k == 500
    # el menú lo ofrece
    menus_juego.lugar(p, p.lugares["almacen_contrabando"])
    assert "Blanquear dinero negro aquí" in _textos(robot.app.pila[-1])
    _cerrar(robot)


def test_en_un_servidor_no_hay_negocios_del_crimen(robot):
    p = _partida(robot)
    p.en_servidor = True
    try:
        assert p.imp_motivo()
        assert p.bolsa_golpe("mercado_pb", "atraco") == []
        assert not p.abrir_corto("lucero", 10)[0]
        assert not p.imp_comprar(p.lugares["nave_exportacion"])[0]
        menus_juego.lugar(p, p.lugares["almacen_contrabando"])
        assert "servidor" in robot.dicho()
    finally:
        p.en_servidor = False


def test_el_viaje_por_mar_se_juega_fotograma_a_fotograma(robot, monkeypatch):
    p = _partida(robot)
    l = p.lugares["almacen_contrabando"]
    p.imp_comprar(l)
    p.reloj = 23 * 60
    r = dict(next(x for x in I.RUTAS if x["medio"] == "mar"), cajas=4, valor=300)
    assert p.con_empezar(l, r)[0]
    robot.frames(10)                                             # en tierra, camino del barco: nada que vigilar
    assert getattr(p, "_gc", None) is None
    cita = p.lugares[r["recogida"]]
    p.cambiar_mapa("mar", cita.x, cita.y)
    robot.frames(10)
    assert p.mision is not None and p.mision["def"]["pasos"][p.mision["paso"]].get("carga")      # llegar a la cita carga las cajas
    monkeypatch.setattr(I, "_prob", lambda pct: True)
    p._t_vigia = 0.0
    robot.frames(3)
    assert p._gc is not None and "guardacostas" in robot.dicho().lower()
    robot.frames(30)                                             # la patrullera se acerca, sonando donde está
    assert p._gc is None or p._gc["t"] > 0


def test_todos_los_menus_se_abren_con_el_teclado(robot, monkeypatch):
    """Cada opción de los menús nuevos se elige con Intro sin romper nada, y cada una tiene su ayuda."""
    p = _partida(robot)
    monkeypatch.setattr(I, "_prob", lambda pct: False)
    p.reloj = 23 * 60
    for ident in ("nave_exportacion", "almacen_contrabando", "taller_armas"):
        p.imp_comprar(p.lugares[ident])
    p.j.propiedades.append("club_neon")
    p.arm()["material"] = 10
    for ident in ("nave_exportacion", "almacen_contrabando", "taller_armas", "club_neon", "mar_cita_pesquero"):
        l = p.lugares[ident]
        menus_juego.lugar(p, l)
        if robot.app.pila[-1] is p:                              # un escondite solo se describe
            assert l.nombre in robot.dicho()
            continue
        menu = robot.app.pila[-1]
        for k in range(len(menu.opciones)):
            if p.mision is not None:
                p.abandonar_mision()
            menus_juego.lugar(p, l)
            m = robot.app.pila[-1]
            if k >= len(m.opciones) or m.opciones[k].texto.startswith(("Volver", "Vender todas", "Embarcar")):
                _cerrar(robot)
                continue
            assert m.opciones[k].ayuda, (ident, m.opciones[k].texto)
            m.i = k
            robot.tecla(pygame.K_RETURN)
            cima = robot.app.pila[-1]
            if isinstance(cima, Menu) and cima is not m and cima.opciones:              # un submenú: también su primera opción
                assert all(o.ayuda for o in cima.opciones), (ident, [o.texto for o in cima.opciones if not o.ayuda])
                cima.i = 0
                robot.tecla(pygame.K_RETURN)
            _cerrar(robot)
    if p.mision is not None:
        p.abandonar_mision()
