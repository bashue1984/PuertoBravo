"""Issue 171, apartado 4: el mercado de casas, negocios, armas y vehículos (juego/mercado_precios.py, juego/menus_mercado.py,
juego/cotizacion.py y servidor/mercado.py).

Sin conexión, con la opción en vivo: precios que cambian con los días y según el distrito, lo mismo en el móvil que en el
portátil, la tienda cobra lo que dice el mercado (o dice el precio nuevo antes de cobrar), la ficha de un negocio con sus
ventas, costes y lo que deja, y una partida guardada que se lee sin migrar nada. En línea, el servidor lleva los precios:
un juego no los puede cambiar, y al comprar una casa espera el de la versión que vio el jugador."""
import ast
import os
import time

import pytest

from juego import config, cotizacion, honrado, menus_lugar, menus_lugares, menus_movil, opciones_dep, portatil, rutas
from juego import menus_mercado as MM
from juego.estado_evolucion import EstadoMercadoPrecios
from juego.entidades import Jugador
from pruebas.ayudas import elegir, partida, texto
from pruebas.ayudas.menus import opciones_del_menu, secciones_del_menu
from servidor import opciones as opciones_servidor


def _vivo(robot, dinero=10 ** 6):
    p = partida(robot, dinero=dinero, mercado_precios="vivo")
    p.sis.mercado_precios.poner_al_dia(forzar=True)
    return p


def _dia(p, n):
    """Pasa al día n y pone el mercado al día, como a medianoche."""
    p.dia = n
    p.sis.mercado_precios.poner_al_dia(forzar=True)


def _de(mk, cat, cosa=None, dist=None):
    return [a for a in mk.catalogo()[0] if a["cat"] == cat and (cosa is None or a["cosa"] == cosa) and (dist is None or a["dist"] == dist)]


# ------------------------------------------------------------------ lo que no abre el juego
def test_la_formula_esta_igual_en_el_juego_y_en_el_servidor_y_vale_para_python_3_8():
    base = rutas.base()
    with open(os.path.join(base, "juego", "cotizacion.py"), "rb") as a, open(os.path.join(base, "servidor", "cotizacion.py"), "rb") as b:
        assert a.read() == b.read(), "juego/cotizacion.py y servidor/cotizacion.py tienen que ser el mismo archivo"
    for nombre in ("cotizacion.py", "mercado.py"):
        with open(os.path.join(base, "servidor", nombre), encoding="utf-8") as f:
            ast.parse(f.read(), feature_version=(3, 8))


def test_la_formula_va_poco_a_poco_entre_sus_limites_y_repite_con_la_misma_semilla():
    prm = cotizacion.parametros({}, [{"id": "fiesta", "senal": "fiesta", "casa": 300}], [{"id": "b", "pct": 120}])
    claves = [cotizacion.clave("casa", "a"), cotizacion.clave("casa", "b")]
    uno, otro = cotizacion.nuevo(), cotizacion.nuevo()
    precios = []
    for d in range(1, 40):
        senales = {"fiesta": d > 20}
        cotizacion.avanzar(uno, d, 7, prm, senales, claves)
        cotizacion.avanzar(otro, d, 7, prm, senales, claves)
        precios.append([cotizacion.precio(prm, uno, ["x", "casa", k.split("|")[1], 10000]) for k in claves])
        assert uno == otro                                    # la misma semilla, los mismos días: lo mismo
    for (a0, b0), (a1, b1) in zip(precios, precios[1:]):
        for antes, ahora in ((a0, a1), (b0, b1)):
            assert abs(ahora - antes) <= antes * prm["cambio_max_pct"] / 100.0 + 10      # cada día cambia poco (más el redondeo)
    assert all(6000 <= n <= 16000 for fila in precios for n in fila)
    assert len({fila[0] for fila in precios}) > 3                                       # y cambia
    assert all(b > a for a, b in precios[:5])                                          # el distrito b vale un veinte por ciento más
    assert precios[-1][0] > precios[19][0]                                              # la fiesta lo empuja hacia arriba


def test_la_opcion_del_juego_y_las_del_servidor():
    assert config.POR_DEFECTO["mercado_precios"] == "consulta" and config.OPCIONES["mercado_precios"] == ["consulta", "vivo", "no"]
    assert "mercado_precios" in opciones_dep.FOTO
    o = opciones_servidor.POR_CLAVE["mercado_precios"]
    assert o.defecto == "no" and o.seccion == "negocios" and opciones_servidor.POR_CLAVE["mercado_ventana"].defecto == 10


# ------------------------------------------------------------------ sin conexión
def test_la_opcion_esta_en_vida_reputacion_y_consecuencias_con_su_ayuda(robot):
    robot.nueva_partida()
    o = opciones_del_menu(robot)["mercado_precios"]
    assert o.ayuda and "móvil" in o.ayuda and "vivo" in o.ayuda
    seccion = next(t for t, claves in secciones_del_menu(robot) if "mercado_precios" in claves)
    assert seccion.startswith("Vida, reputación y consecuencias")


def test_una_casa_un_negocio_un_arma_y_un_vehiculo_cambian_con_los_dias_y_segun_el_distrito(robot):
    p = _vivo(robot)
    mk = p.sis.mercado_precios
    casas = [_de(mk, "casa", dist="centro")[0], _de(mk, "casa", dist="colina")[0]]
    negocios = [_de(mk, "negocio", dist="poligono")[0], _de(mk, "negocio", dist="torres")[0]]
    pistolas = [_de(mk, "arma", "pistola", "centro")[0], _de(mk, "arma", "pistola", "colina")[0]]
    motos = [_de(mk, "vehiculo", "todoterreno", "torres")[0], _de(mk, "vehiculo", "todoterreno", "mf_alto")[0]]
    for pareja in (casas, negocios, pistolas, motos):
        a, b = pareja
        ra, rb = mk.precio(a["id"]) / a["base"], mk.precio(b["id"]) / b["base"]
        assert abs(ra - rb) > 0.1, (a["id"], b["id"], ra, rb)                       # el distrito se nota
    vistos = {a["id"]: {mk.precio(a["id"])} for pareja in (casas, negocios, pistolas, motos) for a in pareja}
    for d in range(p.dia + 1, p.dia + 15):
        _dia(p, d)
        for aid in vistos:
            vistos[aid].add(mk.precio(aid))
    assert all(len(v) > 1 for v in vistos.values()), vistos                          # y cada uno se mueve con los días
    a = casas[0]
    assert "por encima de lo normal" in " ".join(mk.porque(casas[1])) and mk.tendencia_txt(a)


def test_el_movil_y_el_portatil_dicen_lo_mismo(robot):
    p = _vivo(robot)
    mk = p.sis.mercado_precios
    portatil.estado(p)["modelo"] = portatil.modelos(p)[0]["id"]
    casa = _de(mk, "casa", dist="colina")[0]
    mk.filtro.update(cat="casa", dist="colina")

    def ficha_desde(abrir):
        while robot.app.pila and robot.app.pila[-1] is not p:
            robot.app.cerrar(robot.app.pila[-1])
        abrir()
        elegir(robot, "Mercado: casas")
        assert getattr(robot.app.pila[-1], "es_mercado", False)
        elegir(robot, "Ver lo que encaja")
        elegir(robot, casa["nombre"])
        return [texto(o) for o in robot.app.pila[-1].opciones]
    movil = ficha_desde(lambda: menus_movil.movil(p))
    pc = ficha_desde(lambda: portatil.abrir(p))
    assert movil == pc
    assert movil[0].startswith(casa["nombre"]) and str(mk.precio(casa["id"])) in movil[0].replace(".", "")


def test_la_tienda_cobra_lo_que_dice_el_mercado_y_avisa_si_ha_cambiado(robot):
    p = _vivo(robot)
    mk = p.sis.mercado_precios
    l = p.lug("armeria_colina")
    aid = "arma:pistola@" + l.id
    p.j.armas.pop("pistola", None)
    p.cfg["armas_categorias"] = False                      # todo seguido; por categorías, en test_armas_por_categorias.py
    menus_lugar._armeria(p, l)
    nombre = next(a["nombre"] for a in p.datos["armas"] if a["id"] == "pistola")
    o = next(o for o in robot.app.pila[-1].opciones if texto(o).startswith(nombre + ":"))
    n = mk.precio(aid)
    assert texto(o).startswith("%s: %d euros" % (nombre, n))
    while mk.precio(aid) == n:                                 # mientras está en la tienda, cambia el día y el precio
        _dia(p, p.dia + 1)
    nuevo = mk.precio(aid)
    antes = p.j.dinero
    elegir(robot, nombre + ":")
    assert p.j.dinero == antes and "pistola" not in p.j.armas                # no cobra: dice el precio nuevo
    assert "ha cambiado" in robot.dicho() and str(nuevo) in robot.dicho().replace(".", "")
    elegir(robot, nombre + ":")
    assert p.j.dinero == antes - nuevo and "pistola" in p.j.armas


def test_el_concesionario_y_la_casa_cobran_la_cotizacion(robot):
    p = _vivo(robot)
    mk = p.sis.mercado_precios
    l = p.lug("motos_pb")
    menus_lugares.concesionario(p, l)
    n = mk.precio("vehiculo:moto@motos_pb")
    antes = p.j.dinero
    elegir(robot, "%s: %d euros" % (next(v for v in p.datos["vehiculos"] if v["id"] == "moto")["nombre"], n))
    assert p.j.dinero == antes - n
    while robot.app.pila and robot.app.pila[-1] is not p:
        robot.app.cerrar(robot.app.pila[-1])
    casa = p.lug("casa_ronda")
    n = mk.precio("casa:casa_ronda")
    assert n != int(casa.get("precio"))                       # en La Colina vale más que en los datos
    menus_lugar._casa(p, casa)
    antes = p.j.dinero
    elegir(robot, "Comprar por %d euros" % n)
    assert "casa_ronda" in p.j.propiedades and p.j.dinero == antes - n and mk.pagado(casa) == n
    assert p.hon_hipoteca_datos(p.lug("piso_playa"))[0] == int(mk.precio("casa:piso_playa") * honrado.AJ("hipoteca_entrada") / 100.0)


def test_con_consulta_los_precios_son_los_de_siempre_y_con_no_no_hay_aplicacion(robot):
    p = partida(robot, dinero=10 ** 6)
    mk = p.sis.mercado_precios
    assert mk.modo() == "consulta" and not mk.vivo()
    l = p.lug("casa_ronda")
    assert mk.precio("casa:casa_ronda") == int(l.get("precio")) and mk.precio_lugar(l) == int(l.get("precio"))
    arma = next(a for a in p.datos["armas"] if a["id"] == "pistola")
    assert mk.precio("arma:pistola@armeria_centro") == int(arma["precio"] * p.mercado("armas", "armeria_centro"))
    menus_movil.movil(p)
    assert any(texto(o).startswith("Mercado: casas") for o in robot.app.pila[-1].opciones)
    robot.app.cerrar(robot.app.pila[-1])
    p.cfg["mercado_precios"] = "no"
    menus_movil.movil(p)
    assert not any(texto(o).startswith("Mercado: casas") for o in robot.app.pila[-1].opciones)


def test_la_ficha_de_un_negocio_dice_ventas_costes_y_lo_que_deja(robot):
    p = _vivo(robot)
    mk = p.sis.mercado_precios
    a = mk.activo("negocio:lavanderia")
    n = mk.precio(a["id"])
    e = mk.estimacion(a, n)
    assert e["bruto"] > e["costes"] > 0 and abs(e["bruto"] - e["costes"] - e["neto"]) <= 3 and e["min"] < e["neto"] < e["max"]
    lineas = " ".join(MM.lineas_ficha(p, a["id"]))
    for trozo in ("Da unos", "clientes al día", "ventas de", "Género", "Sueldo de un encargado", "Impuestos", "Alquiler del local", "Por qué", "vale hasta"):
        assert trozo in lineas, trozo
    casa = mk.activo("casa:piso_centro")
    lineas = " ".join(MM.lineas_ficha(p, casa["id"]))
    for trozo in ("Alquilada, deja unos", "Renta de un inquilino", "Arreglos", "Contribución"):
        assert trozo in lineas, trozo
    moto = mk.activo("vehiculo:moto@motos_pb")
    assert "Si lo revendes" in " ".join(MM.lineas_ficha(p, moto["id"]))


def test_comparar_y_seguir_un_precio_con_aviso_en_el_movil(robot):
    p = _vivo(robot)
    mk = p.sis.mercado_precios
    st = p.j.mercado_precios
    st.comparar[:] = ["casa:piso_centro", "casa:casa_ronda", "negocio:lavanderia"]
    lineas = MM.lineas_comparar(p)
    assert len(lineas) == 5 and lineas[3].startswith("Lo más barato") and lineas[4].startswith("Lo que más da")
    aid = "casa:casa_ronda"
    n = mk.precio(aid)
    mk.seguir(aid, n - 1, "baja")
    st.vigila[aid]["ul"] = n + 1000                                         # venía de más arriba: ahora cruza el umbral
    st.vigila[aid]["u"] = n + 10
    oidos = []
    antes = p.son
    p.son = lambda nombre, *a, **kw: (oidos.append(nombre), antes(nombre, *a, **kw))[1]
    mk.vigilar()
    assert "movil" in oidos and "Mercado:" in robot.dicho()
    oidos.clear()
    mk.vigilar()
    assert "movil" not in oidos                                             # una sola vez


def test_una_partida_guardada_se_lee_sin_migrar_nada(robot):
    p = _vivo(robot)
    mk = p.sis.mercado_precios
    _dia(p, p.dia + 3)
    mk.seguir("casa:piso_centro", 1, "baja")
    d = p.j.a_dict()
    assert {"mkp_estado", "mkp_vigila", "mkp_comparar"} <= set(d)
    otro = Jugador()
    otro.de_dict(d)
    assert otro.mercado_precios.estado == p.j.mercado_precios.estado and "casa:piso_centro" in otro.mercado_precios.vigila
    vieja = {k: v for k, v in d.items() if not k.startswith("mkp_")}           # una partida de antes de esta versión
    j = Jugador()
    j.de_dict(vieja)
    assert j.mercado_precios.estado == {} and j.mercado_precios.vigila == {}
    p.j.mercado_precios = EstadoMercadoPrecios()
    mk._hora = None
    assert mk.precio("casa:piso_centro") > 0 and p.j.mercado_precios.estado["dia"] == p.dia      # empieza el mercado de hoy


def test_en_linea_el_juego_no_calcula_ni_cambia_precios(robot):
    p = _vivo(robot)
    mk = p.sis.mercado_precios
    enviados = []
    p.red = type("Red", (), {"enviar": lambda self, m: enviados.append(m)})()
    sv = p.sv
    p.sv = dict(sv or {}, territorios={"barrios": []})
    p.en_servidor = True
    try:
        mk._cat_de = None
        mk.del_servidor({"t": "mk", "si": True, "n": 9, "hasta": 300, "cot": {"casa:piso_centro": 7777}, "idx": {}, "ev": []})
        l = p.lug("piso_centro")
        assert mk.precio("casa:piso_centro") == 7777 and mk.precio_lugar(l) == 7777 and mk.cot_red() == {"cot": 9}
        p.j.mercado_precios.estado = {"dia": p.dia, "n": 1, "ev": [], "i": {"casa|centro": [9.0, 9.0, 0, 0, 1, []]}}     # tocar lo de casa no cambia nada
        p.cfg["mercado_precios"] = "no"
        assert mk.precio("casa:piso_centro") == 7777
        mk._red["hasta"] = time.monotonic() - 1                              # ha caducado: antes de cobrar, se pide el de ahora
        assert not mk.confirmar("casa:piso_centro", 7777) and enviados[-1] == {"t": "mk"}
        mk.del_servidor({"t": "mk", "si": False})
        assert mk.precio_lugar(l) == int(l.get("precio"))                    # un servidor sin mercado: como siempre
    finally:
        p.en_servidor = False
        p.red = None
        p.sv = sv
        mk._cat_de = None


# ------------------------------------------------------------------ el servidor
@pytest.fixture
def banco(tmp_path):
    from test_servidor import Banco
    b = Banco(tmp_path, mercado_precios="si", economia="si")
    yield b
    b.parar()


def test_el_servidor_lleva_los_precios_y_un_juego_no_los_cambia(banco):
    from test_servidor import Cli
    c = Cli(banco, "Ana")
    assert c.ok, c.rechazo
    c.estado(x=300, y=300, di=100000)
    c.enviar({"t": "mk"})
    m = c.leer("mk")
    assert m["si"] and m["hasta"] > 0 and "casa:piso_centro" in m["cot"] and "arma:pistola@armeria_colina" in m["cot"]
    cot = dict(m["cot"])
    assert cot["arma:pistola@armeria_colina"] != cot["arma:pistola@armeria_centro"]          # el distrito, también en el servidor
    time.sleep(2.1)                                                                            # quien pregunta sin parar no recibe nada
    c.enviar({"t": "mk", "cot": {"casa:piso_centro": 1}, "precio": 1, "n": 999})               # un juego tramposo
    m2 = c.leer("mk")
    assert m2["cot"] == cot and banco.hacer(lambda: banco.srv.mk_cache["cot"]["casa:piso_centro"]) == cot["casa:piso_centro"]
    # al día siguiente cambian los precios; una compra con la versión vista hace poco paga lo que vio
    vista = m["n"]

    def otro_dia():
        banco.srv.dia += 1
        banco.srv.mercado_paso(forzar=True)
        return banco.srv.mk_cache["n"]
    nueva = banco.hacer(otro_dia)
    assert nueva != vista
    casa = banco.hacer(lambda: banco.srv.lugares["piso_centro"])
    assert banco.hacer(lambda: banco.srv.mk_precio_lugar(casa, {"cot": vista})) == cot["casa:piso_centro"]
    ahora = banco.hacer(lambda: banco.srv.mk_cache["cot"]["casa:piso_centro"])
    assert banco.hacer(lambda: banco.srv.mk_precio_lugar(casa, {"cot": 12345})) == ahora       # una versión que no existe: la de ahora
    c.enviar({"t": "prop_comprar", "lugar": "piso_centro", "cot": vista})
    fin = time.time() + 5
    while time.time() < fin and "piso_centro" not in banco.hacer(lambda: banco.srv.jugadores[c.id].prop_pend):
        time.sleep(0.05)
    assert banco.hacer(lambda: banco.srv.jugadores[c.id].prop_pend["piso_centro"][1]) == cot["casa:piso_centro"]
    c.cerrar()


def test_con_el_mercado_apagado_el_servidor_es_como_antes(tmp_path):
    from test_servidor import Banco, Cli
    b = Banco(tmp_path)
    try:
        c = Cli(b, "Blas")
        c.enviar({"t": "mk"})
        assert c.leer("mk") == {"t": "mk", "si": False}
        casa = b.hacer(lambda: b.srv.lugares["piso_centro"])
        assert b.hacer(lambda: b.srv.mk_precio_lugar(casa, {"cot": 3})) == int(casa["precio"])
        c.cerrar()
    finally:
        b.parar()
