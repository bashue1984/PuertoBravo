"""Llevar mejor tus negocios: las ampliaciones (ampliar_negocios.py), la cuenta de la noche (cuenta_negocio.py), de dónde se
paga (pagar_de.py), los ataúdes por teléfono (ataudes_distancia.py), el precio de coste en tu gasolinera
(gasolinera_propia.py) y, en tu taller, los encargos según tus máquinas (encargos_taller.py), la cabina de pintura
(cabina_pintura.py) y pasar género a piezas (genero_piezas.py)."""
import json
import random

import pytest

from ayudas import al_juego, elegir, partida, texto
from ayudas.menus import cambiar_opcion
from juego import ampliar_negocios as AN, cabina_pintura as CP, constructor as C, encargos_taller as ET, genero_piezas as GP, locales, menus_lugar
from juego import menus_taller as MT, pagar_de, talleres as T, vehiculos_electricos as EL, combustible
from test_gasolinera_construida import _Azar, _gasolinera

OPCIONES = ("cuenta_negocios", "ampliar_negocios", "pagar_negocios", "pagar_medianoche", "gasolinera_coste", "taller_perdidos", "taller_niveles", "cabina_pintura",
            "genero_piezas", "ataudes_distancia")


def _textos(robot):
    return [texto(o) for o in robot.app.pila[-1].opciones]


def _taller(robot, *maquinas, **opciones):
    p = partida(robot, dinero=100000, **opciones)
    l = p.lugares["taller_chispas"]
    locales.tomar(p, l, "sin_dueno", elegir=False)
    locales.cambiar_modo(p, l, "propio")
    p.j.x, p.j.y = l.x, l.y
    p.tal_mio(l)["maquinas"] = list(maquinas)
    return p, l


def _negocio(robot, **opciones):
    """Una partida con un negocio comprado que da dinero."""
    p = partida(robot, dinero=100000, **opciones)
    l = next(l for l in p.lugares.values() if l.tipo == "negocio" and int(l.get("ingresos", 0) or 0) >= 100 and l.get("especial") is None)
    p.j.propiedades.append(l.id)
    return p, l


def _amp(p, l, ident):
    return next(x for x in p.sis.ampliaciones.catalogo(l) if x["id"] == ident)


# ---------------------------------------------------------------------- las opciones
@pytest.mark.parametrize("clave", OPCIONES)
def test_cada_cosa_tiene_su_opcion(robot, clave):
    partida(robot)
    assert cambiar_opcion(robot, clave).seccion == "Vida, reputación y consecuencias"


# ---------------------------------------------------------------------- los encargos del taller
def test_sin_la_maquina_el_encargo_no_entra(robot):
    p, l = _taller(robot)
    t = MT.Turno(p, l, propio=p.tal_mio(l), rng=random.Random(3))
    assert all(not t._elegir_averia()[0]["requiere"] for _ in range(300))
    p.tal_mio(l)["maquinas"] = ["elevador"]
    t = MT.Turno(p, l, propio=p.tal_mio(l), rng=random.Random(3))
    assert {t._elegir_averia()[0]["requiere"] for _ in range(300)} == {"", "elevador"}


def test_lo_remolcado_espera_hasta_tener_la_maquina(robot):
    p, l = _taller(robot)
    p.tal_mio(l)["cola"] = ["embrague", "pastillas"]
    t = MT.Turno(p, l, propio=p.tal_mio(l), rng=random.Random(3))
    assert t._elegir_averia()[0]["id"] == "pastillas" and p.tal_mio(l)["cola"] == ["embrague"]
    p.tal_mio(l)["maquinas"] = ["elevador"]
    t = MT.Turno(p, l, propio=p.tal_mio(l), rng=random.Random(3))
    assert t._elegir_averia() == (T.averia("embrague"), True) and p.tal_mio(l)["cola"] == []


def test_se_dice_lo_que_se_pierde_una_vez_por_turno(robot):
    p, l = _taller(robot, taller_perdidos="siempre")
    t = MT.Turno(p, l, propio=p.tal_mio(l), rng=random.Random(3))
    assert "se ha ido a otro taller" in t.nuevo_coche()
    t.coche = None
    assert "se ha ido a otro taller" not in t.nuevo_coche()
    p.cfg["taller_perdidos"] = "no"
    assert "se ha ido a otro taller" not in MT.Turno(p, l, propio=p.tal_mio(l), rng=random.Random(3)).nuevo_coche()


def test_un_coche_aceptado_sin_maquina_se_devuelve_sin_castigo(robot):
    p, l = _taller(robot)
    t = MT.Turno(p, l, propio=p.tal_mio(l), rng=random.Random(3))
    t.n = 1
    t.coche = t._coche(T.averia("embrague"), T.CLIENTES[0], "sedán", False)
    t.coche["fase"] = "desmontar"
    fama = p.tal_fama(l)
    assert "devolver el coche" in t.hacer_paso("0")
    pant = MT.PantallaTaller(p, t, lambda _: "")
    robot.app.abrir(pant)
    pant.menu()
    elegir(robot, "Devolver el coche")
    assert t.coche is None and t.notas == [] and p.tal_fama(l) == fama and t.nota() >= T.AJ("nota_buena") and not t.enfadados


def test_los_clientes_piden_frenos_y_motor_mejores_y_los_pagan(robot):
    p, l = _taller(robot)
    t = MT.Turno(p, l, propio=p.tal_mio(l), rng=random.Random(5))
    tuneo = [a for a in T.AVERIAS if a["clase"] == "tuneo" and not a["requiere"]]
    vistos = {a["pieza"]: a for a in (ET.elegir(t, tuneo) for _ in range(600))}
    assert {"bomba_gasolina", "inyectores_mejorados", "latiguillos_metalicos", "bomba_freno"} <= set(vistos)
    assert vistos["bomba_freno"]["precio"] > vistos["latiguillos_metalicos"]["precio"] > vistos["discos_freno"]["precio"] == 650
    assert vistos["bomba_freno"]["trabajo"] != vistos["discos_freno"]["trabajo"]
    p.cfg["taller_niveles"] = False
    assert {a["precio"] for a in (ET.elegir(t, tuneo) for _ in range(300)) if a["id"] == "tuneo_frenos"} == {650}


# ---------------------------------------------------------------------- género y piezas
def test_pasar_genero_a_piezas_y_al_reves_sin_ganar_dinero(robot):
    p, l = _taller(robot)
    e, piezas = locales.estado(p, l), p.tal_mio(l)["piezas"]
    sid, _, cu = GP.secciones(p, l)[0]
    e.setdefault("genero", {})[sid] = 8
    piezas["pastillas"] = 0
    dan, reciben = GP.cambio(cu, 30)
    assert GP.a_piezas(p, l, sid, "pastillas") and e["genero"][sid] == 8 - dan and piezas["pastillas"] == reciben
    for a, b in ((7, 30), (30, 7), (30, 30), (480, 9)):
        d, r = GP.cambio(a, b)
        assert r * b <= d * a
        d, r = GP.cambio_inverso(a, b)
        assert r * a <= d * b
    e["genero"][sid] = 0
    assert GP.a_piezas(p, l, sid, "pastillas") == "" and piezas["pastillas"] == reciben      # sin género no sale nada
    MT.menu_negocio(p, l)
    elegir(robot, "Pasar género del mostrador a piezas")
    assert any(t.startswith("Del mostrador a la estantería") for t in _textos(robot))


# ---------------------------------------------------------------------- la cabina
def _pintar(robot, buena=True):
    """Pinta eligiendo en cada paso la forma buena (o la peor) hasta el final."""
    pasos = {x["nombre"].lower(): x for x in robot.p.sis.cabina.pasos_datos()}
    n = 0
    while ", paso " in str(getattr(robot.app.pila[-1], "titulo", "")):
        x = pasos[robot.app.pila[-1].titulo.split(": ")[-1]]
        if x["id"] == CP.MASCARILLA:
            elegir(robot, "Ponerte una mascarilla" if buena else "Pintar sin mascarilla")
        else:
            ops = sorted(x["opciones"], key=lambda o: o["resta"])
            elegir(robot, ops[0 if buena else -1]["texto"])
        n += 1
        assert n < 20
    return n


def test_la_cabina_pide_el_titulo_y_luego_se_pinta_para_clientes(robot):
    p, l = _taller(robot, "cabina")
    cab = p.sis.cabina
    assert cab.hay(l) and not cab.sabe() and "academia" in cab.motivo(l) and "academia" in p.sis.avisos.ideas_txt()
    x = cab.encargos_hoy(l)[0]
    cab.encargo(l, x)
    assert cab.quedan_hoy() == CP.AJ.entero("encargos_dia")       # sin saber, no se hace
    p.j.titulos["pintor_cabina"] = {"s": 3, "ok": p.dia}
    p.j.cabina.mascarillas = 1
    dinero, fama = p.j.dinero, p.tal_fama(l)
    p.tal_mio(l)["piezas"]["pintura"] = 5
    precio = cab.precio(l, x)
    cab.encargo(l, x)
    assert _pintar(robot) == 9
    assert p.j.dinero == dinero + precio and p.tal_fama(l) > fama and p.j.cabina.mascarillas == 0
    assert cab.estado(l)["filtros"] == 90 and p.tal_mio(l)["piezas"]["pintura"] == 5 - x["pintura"]
    assert cab.quedan_hoy() == 1 and x["id"] not in [e["id"] for e in cab.encargos_hoy(l)]


def test_pintar_mal_paga_menos_quita_fama_y_sin_mascarilla_hace_dano(robot):
    p, l = _taller(robot, "cabina")
    p.j.titulos["pintor_cabina"] = {"s": 3, "ok": p.dia}
    cab = p.sis.cabina
    x = cab.encargos_hoy(l)[0]
    p.tal_mio(l)["piezas"]["pintura"] = 5
    dinero, fama, precio, salud = p.j.dinero, p.tal_fama(l), cab.precio(l, x), p.j.salud
    cab.encargo(l, x)
    _pintar(robot, buena=False)
    assert 0 < p.j.dinero - dinero < precio / 2 and p.tal_fama(l) < fama and p.j.salud < salud
    cab.estado(l)["filtros"] = 0
    assert "filtros" in cab.motivo(l)


def test_tu_vehiculo_en_la_cabina_y_a_mano_sin_ella(robot):
    p, l = _taller(robot, "cabina", cabina_pintura="sencilla")
    v = p.crear_vehiculo("sedan", l.x, l.y, 0, None)
    v.color = "rojo"
    v.salud = v.salud_max / 2
    textos = {texto(o).split(":")[0]: o for o in MT.opciones_vehiculo(p, l, v)}
    assert "Pintarlo en tu cabina y cambiarle las matrículas" in textos and "Pintarlo tú y cambiarle las matrículas" in textos
    dinero = p.j.dinero
    textos["Pintarlo en tu cabina y cambiarle las matrículas"].accion()
    assert _pintar(robot) == 7                                   # en la sencilla, sin temperatura ni mascarilla, y sin título
    assert v.color is None and v.salud > v.salud_max / 2 and p.j.dinero < dinero
    p.tal_mio(l)["maquinas"] = []
    textos = [texto(o).split(":")[0] for o in MT.opciones_vehiculo(p, l, v)]
    assert "Pintarlo en tu cabina y cambiarle las matrículas" not in textos and "Pintarlo tú y cambiarle las matrículas" in textos


# ---------------------------------------------------------------------- las ampliaciones
def test_ampliar_un_negocio_sube_lo_que_da_y_se_averia(robot):
    p, l = _negocio(robot)
    amp, cuenta = p.sis.ampliaciones, p.sis.cuenta_negocio
    x = next(x for x in amp.catalogo(l) if x["ingreso_pct"] and x["averia_pct"])
    antes, dinero = cuenta.hoy(l), p.j.dinero
    assert amp.comprar(l, x) and p.j.dinero == dinero - amp.precio(l, x)
    assert cuenta.hoy(l) == antes                                # aún la están montando
    p.dia += x["dias"]
    amp._al_dia(p.dia, rng=random.Random(1))
    factor = 1 + x["ingreso_pct"] / 100.0
    assert amp.factor(l) == pytest.approx(factor) and "ya funciona" in robot.dicho()
    assert any("las ampliaciones" in t for t in cuenta.lineas(l))

    class Mala(random.Random):
        def random(self):
            return 0.0
    p.dia += 1
    amp._al_dia(p.dia, rng=Mala())
    assert amp.factor(l) == 1.0 and amp._mias(l)[x["id"]]["averia"] > 0
    assert "avería por arreglar" in p.sis.avisos.ideas_txt()
    assert amp.arreglar(l, x) and amp.factor(l) == pytest.approx(factor)
    p.cfg["ampliar_negocios"] = "no"
    assert amp.factor(l) == 1.0 and amp.neto(l) == 0 and amp.opciones_negocio(l) == []


def test_las_ampliaciones_son_de_cada_clase_y_se_venden_con_el_negocio(robot):
    p, l = _gasolinera(robot)
    amp = p.sis.ampliaciones
    ids = {x["id"] for x in amp.catalogo(l)}
    assert {"tunel_lavado", "cargadores", "placas_tejado"} <= ids and not ids & {"piscina", "luces_pista", "equilibradora"}
    amp.comprar(l, _amp(p, l, "placas_tejado"))
    dinero = p.j.dinero
    n = amp.venta(l, _amp(p, l, "placas_tejado"))
    assert amp.vender(l, _amp(p, l, "placas_tejado")) and p.j.dinero == dinero + n > dinero
    amp.comprar(l, _amp(p, l, "placas_tejado"))
    p.j.propiedades.remove(l.id)
    amp._al_dia(p.dia + 1)
    assert l.id not in p.j.ampliaciones.negocios


def test_cada_clase_de_negocio_tiene_sus_ampliaciones(robot):
    from juego import afluencia, negocios_mas
    p = partida(robot)
    dichas = {n for x in p.datos["ampliaciones_negocio"] for n in x["negocios"]}
    clases = {t["id"] for t in afluencia.tipos(p)} | {t["id"] for t in negocios_mas.tipos()} | {"hotel", "gasolinera", "gimnasio", "granja", "nave"}
    assert clases <= dichas
    assert dichas - {"todos"} <= clases, "una clase que no existe no saldría nunca"


def test_el_menu_del_negocio_las_ofrece(robot):
    p, l = _negocio(robot)
    menus_lugar.lugar(p, l)
    elegir(robot, "Ampliar el negocio")
    x = p.sis.ampliaciones.catalogo(l)[0]
    elegir(robot, x["nombre"])
    assert x["id"] in p.j.ampliaciones.negocios[l.id]


# ---------------------------------------------------------------------- de dónde sale la cifra
def test_la_cuenta_cuadra_con_lo_que_se_cobra(robot):
    p, l = _negocio(robot, clientela_escala="antes")
    cuenta = p.sis.cuenta_negocio
    p.hon_emp(l).update(nivel=2, emp=2, precios="altos", encargado=True)
    suma = cuenta.base(l) + sum(v for _, v in cuenta._pasos(l))
    assert abs(suma - cuenta.hoy(l)) <= 2
    lineas = cuenta.lineas(l)
    assert lineas[0].startswith("De base: ") and any("los sueldos" in t for t in lineas) and lineas[-1].startswith("En total: ")
    n = cuenta.noche(l)
    assert p.j.cuenta_negocio.anoche[l.id]["total"] == n
    menus_lugar.lugar(p, l)
    elegir(robot, "De dónde sale lo que da")
    assert any(t.startswith("La cuenta de anoche") for t in _textos(robot))


def test_si_no_da_nada_se_dice_por_que(robot, monkeypatch):
    p, l = _negocio(robot)
    cuenta = p.sis.cuenta_negocio
    monkeypatch.setattr(p.sis.licitaciones, "precintado", lambda _: p.dia + 5)
    assert cuenta.noche(l) == 0 and "precintado" in robot.dicho()
    n = len(robot.app.voz.registro)
    cuenta.noche(l)
    assert not any("precintado" in t for t in robot.app.voz.registro[n:])      # no se repite cada noche
    monkeypatch.undo()
    assert cuenta.noche(l) > 0


def _hotel(robot):
    p = partida(robot, dinero=5000000)
    p.reloj = 600
    C.colocar(p, forzar=True)
    pid = "par_pb_poligono"
    assert C.comprar_parcela(p, pid)
    pr = C.proyecto(p, pid)
    pr["edificio"] = "hotel"
    pr["plano"] = C.plano_de_datos(next(x for x in p.datos["planos_constructor"] if x["id"] == "hotel_pequeno"), C.parcela(pid))
    assert C.empezar_obra(p, pid, "media", rng=_Azar())
    for _ in range(200):
        if not C.proyecto(p, pid).get("obra"):
            break
        p.dia += 1
        C.dia(p, _Azar())
    C.colocar(p, forzar=True)
    return p, next(l for l in p.lugares.values() if l.get("parcela") == pid and l.tipo == "negocio"), pr


def test_el_hotel_construido_da_dinero_lo_explica_y_sigue_al_cargar(robot):
    p, l, pr = _hotel(robot)
    cuenta = p.sis.cuenta_negocio
    assert cuenta.hoy(l) > 0
    lineas = " ".join(cuenta.lineas(l))
    assert "una habitación del hotel: 3" in lineas
    if not pr["hecho"].get("uso_ok"):
        assert "permiso de uso" in lineas
    d = json.loads(json.dumps(p.a_dict(), default=str))
    antes = cuenta.neto(l)
    C.limpiar_mapas(p.mapas)
    p.lugares.pop(l.id, None)
    p.cargar_dict(d)
    l2 = p.lugares[l.id]
    assert l.id in p.j.propiedades and p.sis.cuenta_negocio.neto(l2) == antes and p.sis.cuenta_negocio.noche(l2) > 0


# ---------------------------------------------------------------------- de dónde se paga
def test_mejorar_y_sobornar_desde_el_banco_segun_la_opcion(robot):
    p = partida(robot)
    pagos = p.sis.pagos
    p.j.dinero, p.j.banco = 100, 1000
    p.cfg["pagar_negocios"] = "bolsillo"
    assert pagos.pagar(300) and (p.j.dinero, p.j.banco) == (0, 800)
    p.j.dinero = 100
    p.cfg["pagar_negocios"] = "banco"
    assert pagos.pagar(850) and (p.j.dinero, p.j.banco) == (50, 0)
    assert not pagos.pagar(51) and p.j.dinero == 50 and "No te llega" in robot.dicho()
    p.j.banco = 1000
    p.cfg["pagar_negocios"] = "encima"
    assert not pagos.pagar(60) and (p.j.dinero, p.j.banco) == (50, 1000)


def test_un_soborno_desde_el_banco_deja_rastro(robot, monkeypatch):
    p = partida(robot)
    subidas = []
    monkeypatch.setattr(p, "hon_sospechar", subidas.append)
    p.j.dinero, p.j.banco = 500, 500
    assert p.sis.pagos.pagar_soborno(400) and not subidas
    assert p.sis.pagos.pagar_soborno(400) and subidas == [pagar_de.AJ("soborno_rastro")]


def test_los_pagos_de_medianoche_salen_del_banco_o_como_antes(robot):
    p = partida(robot)
    pagos = p.sis.pagos
    p.j.dinero, p.j.banco = 100, 1000
    p.cfg["pagar_medianoche"] = "banco"
    assert pagos.pagar_noche(300) and (p.j.dinero, p.j.banco) == (100, 700)
    p.cfg["pagar_medianoche"] = "antes"
    assert not pagos.pagar_noche(300) and (p.j.dinero, p.j.banco) == (100, 700)
    assert p.hon_cobrar_de_cuentas(750) == 0 and (p.j.dinero, p.j.banco) == (50, 0)          # los impuestos, antes: del banco y luego de lo que llevas
    p.j.dinero, p.j.banco = 100, 1000
    p.cfg["pagar_medianoche"] = "bolsillo"
    assert p.hon_cobrar_de_cuentas(300) == 0 and (p.j.dinero, p.j.banco) == (0, 800)
    assert p.hon_cobrar_de_cuentas(1000) == 200


# ---------------------------------------------------------------------- los ataúdes por teléfono
def _funeraria(robot, **opciones):
    p = partida(robot, dinero=100000, **opciones)
    l = p.lug("pb_funeraria")
    p.j.propiedades.append(l.id)
    return p, l


def test_encargar_ataudes_por_telefono_con_su_plazo(robot):
    p, l = _funeraria(robot)
    fn, ad = p.sis.funeraria_propia, p.sis.ataudes_distancia
    from juego import funeraria_propia as FP
    pieza = FP.ataudes()[0]["id"]
    antes, dinero = int(fn.estado(l)["ataudes"].get(pieza, 0)), p.j.dinero
    ad.menu(l)
    elegir(robot, FP.ataudes()[0]["nombre"])
    elegir(robot, "2 de ")
    elegir(robot, "Normal")
    assert p.j.dinero == dinero - ad.coste(pieza, 2) and int(fn.estado(l)["ataudes"].get(pieza, 0)) == antes
    assert any(t.startswith("Por llegar") for t in _textos(robot))
    al_juego(robot)
    guardado = json.loads(json.dumps(p.j.ataudes_distancia.a_dict()))
    p.j.ataudes_distancia.de_dict(guardado)
    p.dia += 1
    p.reloj += 1
    ad._al_tiempo()
    assert int(fn.estado(l)["ataudes"][pieza]) == antes + 2 and p.j.ataudes_distancia.pedidos == [] and "Ha llegado" in robot.dicho()


def test_si_la_funeraria_ya_no_es_tuya_devuelven_el_dinero(robot):
    p, l = _funeraria(robot)
    ad = p.sis.ataudes_distancia
    dinero = p.j.dinero
    assert ad.encargar(l, "flores", 10, urgente=True) and p.j.dinero < dinero
    p.j.propiedades.remove(l.id)
    p.dia += 2
    ad._al_tiempo()
    assert p.j.dinero == dinero and p.j.ataudes_distancia.pedidos == []
    assert ad.opciones_movil(lambda *a, **k: a) == []


# ---------------------------------------------------------------------- tu gasolinera
def test_en_tu_gasolinera_pagas_lo_que_te_cuesta(robot):
    p, l = _gasolinera(robot)

    def bidon():
        antes = p.j.dinero
        next(o for o in menus_lugar.opciones_tienda(p, l) if texto(o).startswith("Bidón")).accion()
        return antes - p.j.dinero
    barato = bidon()
    p.cfg["gasolinera_coste"] = False
    assert 0 < barato < bidon() == combustible.PRECIO_BIDON
    p.cfg["gasolinera_coste"] = True
    p.j.propiedades.remove(l.id)
    assert bidon() == combustible.PRECIO_BIDON and EL.precio_kwh(l) > 0


# ---------------------------------------------------------------------- partidas de antes
def test_una_partida_de_antes_carga_sin_nada_de_esto(robot):
    p, l = _negocio(robot)
    d = json.loads(json.dumps(p.a_dict(), default=str))
    for k in [k for k in d["jugador"] if k.startswith(("amp_", "cab_", "cnt_")) or k == "fn_pedidos"]:
        del d["jugador"][k]
    p.cargar_dict(d)
    assert p.j.ampliaciones.negocios == {} and p.j.cabina.mascarillas == 0 and p.j.ataudes_distancia.pedidos == [] and p.j.cuenta_negocio.anoche == {}
    p.dia_nuevo(p.dia + 1)
    assert AN.AJ("venta_pct") > 0
