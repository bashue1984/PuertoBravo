"""Descubrimiento y recursos reales; el laboratorio no contiene recetas físicas."""
import copy
import json

import pytest

from juego import ciclo_vida as C, empresa_temporal as ET, laboratorio as L
from juego import produccion_catalogo as PC
from juego.entidades import Persona
from juego.menus import Menu, Opcion
from pruebas.test_historica import partida, ir
from pruebas.test_182_trucos import _elegir


def base(robot, pasado=False, realista=False):
    p = partida(robot, vida_realista=realista, estres="fuerte", voces_interiores="no",
                produccion_sustancias_historicas=True)
    p.cfg["adultos"] = True
    p.app.aplicar_adultos()
    p.cfg["minijuego_laboratorio"] = False
    p.mision = p.trabajo = None
    p.j.dinero = 50000
    if pasado:
        ir(p, "nc_farmacia")
        p.j.dinero = 50000
        p.reloj = 12 * 60
    return p


def taller(p):
    r = PC.receta(p, "laudano")
    assert r is not None
    s = p.sis.produccion_sustancias
    return s, r, s.taller(r, crear=True)


def laboratorio(robot, p, minijuego=False):
    l = ir(p, "nc_casa_irpinia")
    if l.id not in p.j.propiedades:
        p.j.propiedades.append(l.id)
    if l.id not in p.j.laboratorios:
        p.j.laboratorios.append(l.id)
    p.j.material = 1
    p.cfg["minijuego_laboratorio"] = minijuego
    ops = L.opciones_casa(p, l, Menu, Opcion)
    assert [o.texto for o in ops] == ["Entrar en el laboratorio", "Desmontar el laboratorio"]
    ops[0].accion()
    assert isinstance(p.app.pila[-1], Menu)
    _elegir(robot, "Fabricar láudano")
    return l


def test_definicion_legible_y_entrada_sin_descubrimiento(robot):
    p = base(robot)
    assert p.sustancia("laudano")["arquetipo"] == "opioide"
    assert not PC.disponible(p, p.sustancia("laudano"))
    assert any(s["id"] == "laudano" for s in p.dato_adulto("sustancias"))
    assert not ET.conocido(p, "sustancia", "laudano", "presente")
    ir(p, "nc_farmacia")
    assert PC.disponible(p, p.sustancia("laudano"))
    s, r, t = taller(p)
    assert isinstance(s.trabajador(r), Persona)
    assert t["stock"] == 0 and t["producciones"] == 0
    s.menu(p.lugares["nc_farmacia"], r)
    assert not ET.conocido(p, "sustancia", "laudano", "presente")
    assert not ET.conocido(p, "sustancia", "laudano", "1929")


def test_lote_nativo_consume_material_y_desbloquea_ambas_epocas(robot, monkeypatch):
    p = base(robot, pasado=True)
    monkeypatch.setattr(L.random, "random", lambda: .99)
    creador = C.cuerpo(p)["id"]
    laboratorio(robot, p)
    unidades = int(round(4 + 12 * L.CALIDAD_SIN_MINIJUEGO))
    assert p.j.material == 0 and p.j.sustancias["laudano"] == unidades
    assert p.j.stats["fabricado"] == unidades
    assert ET.conocido(p, "sustancia", "laudano", "presente")
    assert ET.conocido(p, "sustancia", "laudano", "1929")
    libro = copy.deepcopy(p.j.comunidad.empresa_temporal["planos"])
    assert creador in json.dumps(libro)
    ir(p, "casa_abuela")
    assert any(s["id"] == "laudano" for s in p.dato_adulto("sustancias"))
    assert PC.fabricable(p, p.sustancia("laudano"))
    # El viaje y sus rentas tienen sus propios recibos; el plano no se vuelve a crear.
    assert p.j.comunidad.empresa_temporal["planos"] == libro
    assert not p.j.sustancias.get("laudano")  # Los inventarios personales siguen separados.


@pytest.mark.parametrize("fallo", ["abandonada", "incendio", "nuevo_cuerpo"])
def test_lote_fallido_o_cuerpo_obsoleto_no_descubre(robot, monkeypatch, fallo):
    p = base(robot, pasado=True)
    laboratorio(robot, p, minijuego=True)
    c = p.app.pila[-1]
    assert isinstance(c, L.Coccion) and p.j.material == 0
    if fallo == "nuevo_cuerpo":
        assert p.sis.espiritu.renacer_hospital()
        c.sin_minijuego()
    elif fallo == "incendio":
        c.alto = 7
        monkeypatch.setattr(c.azar, "random", lambda: 0.)
        c._fin()
    else:
        c._fin(abandonada=True)
    assert not p.j.sustancias.get("laudano")
    assert not ET.conocido(p, "sustancia", "laudano", "presente")


def test_boticario_real_termina_tras_tiempo_y_conserva_cuentas(robot):
    p = base(robot, pasado=True, realista=True)
    s, r, t = taller(p)
    q = s.trabajador(r)
    assert isinstance(q, Persona) and q in p.personas and C.edad(p, q) >= 18
    assert p.sis.bienestar.empleado(q) and not p.sis.bienestar.elegible_paro(q)
    posicion = (q.x, q.y)
    dinero, materiales = t["caja"], t["material"]
    p.pasar_horas((r["minutos"] - 1) / 60)
    assert t["stock"] == 0 and not ET.conocido(p, "sustancia", "laudano", "presente")
    p.pasar_horas(1 / 60)
    from juego import necesidades_npc as N
    detalle = {"minutos": t["minutos"], "actual_minutos": s.taller(r)["minutos"], "actual_stock": s.taller(r)["stock"],
        "mismo_taller": t is s.taller(r), "reloj": p.reloj, "disponible": N.disponible_para_servicio(p, q),
        "fase": q.necesidades_npc.get("fase"), "necesidad": q.necesidades_npc.get("necesidad"),
        "dist": q.dist(p.lugares[r["lugar"]].x, p.lugares[r["lugar"]].y),
        "edad": C.edad(p, q), "activo": s.activo(), "realista": p.cfg["vida_realista"], "presente": q in p.personas}
    assert t["stock"] == r["unidades"] and t["producciones"] == 1, json.dumps(detalle)

    assert (q.x, q.y) == posicion
    assert not C.cuerpo(p, q).get("bienestar", {}).get("paro")
    assert t["material"] == materiales - r["material"]
    assert t["caja"] == dinero - r["coste"] and t["gastado"] == r["coste"]
    assert ET.conocido(p, "sustancia", "laudano", "presente")
    assert C.cuerpo(p, q)["id"] in json.dumps(p.j.comunidad.empresa_temporal)
    assert not p.j.sustancias.get("laudano")


@pytest.mark.parametrize("bloqueo", ["material", "caja", "hostil", "ocupado", "muerto", "opcion"])
def test_boticario_sin_recursos_o_no_disponible_no_produce(robot, bloqueo):
    p = base(robot, pasado=True, realista=True)
    s, r, t = taller(p)
    q = s.trabajador(r)
    if bloqueo == "material":
        t["material"] = 0
    elif bloqueo == "caja":
        t["caja"] = 0
    elif bloqueo == "hostil":
        q.hostil = True
    elif bloqueo == "ocupado":
        q.estado = "sigue"
    elif bloqueo == "muerto":
        p.herir_por_otro(q, 10000, None)
        assert q.muerto
    else:
        p.cfg["produccion_sustancias_historicas"] = False
    s.tiempo(r["minutos"])
    assert t["stock"] == 0 and t["producciones"] == 0
    assert not ET.conocido(p, "sustancia", "laudano", "presente")
    if bloqueo == "muerto":
        p.personas.remove(q)
        assert s.trabajador(r, crear=True) is None


def test_taller_finito_no_acumula_trabajo_sin_material(robot):
    p = base(robot, pasado=True, realista=True)
    s, r, t = taller(p)
    t["material"] = r["material"]
    s.tiempo(r["minutos"] * 1000)
    assert t["producciones"] == 1 and t["material"] == 0 and t["minutos"] == 0
    t["material"] = r["material"]
    s.tiempo(1)
    assert t["producciones"] == 1
    s.tiempo(r["minutos"] - 1)
    assert t["producciones"] == 2


def test_guardar_reencarnar_y_viajar_no_duplican_descubrimiento_o_recursos(robot):
    p = base(robot, pasado=True, realista=True)
    s, r, t = taller(p)
    s.tiempo(r["minutos"])
    esperado = copy.deepcopy(t)
    descubrimiento = copy.deepcopy(p.j.comunidad.empresa_temporal)
    # Guardar captura la fecha activa, ajustada directamente por esta preparación,
    # sin sumar minutos vividos ni cambiar planos, existencias o recibos.
    era = ET.epoca(p)
    assert descubrimiento["relojes"]["actual"] == era
    descubrimiento["relojes"]["epocas"][era].update(dia=p.dia, reloj=float(p.reloj))
    datos = json.loads(json.dumps(p.a_dict()))
    assert datos["jugador"]["empresa_temporal"] == descubrimiento
    p.cargar_dict(datos)
    s = p.sis.produccion_sustancias
    actual = s.taller(r)
    assert actual["stock"] == esperado["stock"] and actual["caja"] == esperado["caja"]
    assert p.j.comunidad.empresa_temporal == descubrimiento
    assert p.sis.espiritu.renacer_hospital()
    assert s.taller(r)["stock"] == esperado["stock"]
    ir(p, "casa_abuela")
    assert ET.conocido(p, "sustancia", "laudano", "presente")
    assert s.taller(r)["caja"] == esperado["caja"]
    ir(p, "nc_farmacia")
    assert s.taller(r)["stock"] == esperado["stock"]
    cuerpos = [C.cuerpo(p, q)["id"] for q in p.personas]
    assert cuerpos.count(esperado["cuerpo"]["id"]) == 1


def test_comprar_existencias_reales_no_consume_ni_alivia(robot):
    p = base(robot, pasado=True, realista=True)
    s, r, t = taller(p)
    s.tiempo(r["minutos"])
    l = p.lugares["nc_farmacia"]
    p.j.x, p.j.y = l.x, l.y
    m = s.menu(l, r)
    op = next(o for o in m.opciones if o.texto.startswith("Comprar una unidad"))
    dinero, caja, stock = p.j.dinero, t["caja"], t["stock"]
    p.mv()["estres"] = 80
    op.accion()
    precio = p.sustancia("laudano")["precio"]
    assert p.j.dinero == dinero - precio and t["caja"] == caja + precio
    assert t["stock"] == stock - 1 and p.j.sustancias["laudano"] == 1
    assert p.mv()["estres"] == 80 and not p.j.efectos
    p.consumir("laudano")
    from juego import mente
    assert p.j.sustancias["laudano"] == 0
    assert p.mv()["estres"] == 80 - mente.AJE("terapia_alivio")
    assert p.j.adiccion["laudano"] > 0 and p.j.efectos[0]["id"] == "laudano"
    t["stock"] = 0
    antes = p.j.dinero
    op.accion()
    assert p.j.dinero == antes and not p.j.sustancias["laudano"]


def test_taller_invalido_no_recrea_dinero_y_red_no_produce(robot):
    p = base(robot, pasado=True, realista=True)
    s, r, t = taller(p)
    t["caja"] = float("nan")
    s.tiempo(r["minutos"])
    assert s.taller(r, crear=True) is None and t["stock"] == 0
    t["caja"] = 100
    p.en_servidor = True
    s.tiempo(r["minutos"])
    assert t["stock"] == 0 and not PC.disponible(p, p.sustancia("laudano"))

def test_mercancia_ya_poseida_se_ve_sin_desbloquear_compra(robot):
    from juego import menus_adultos as MA
    p = base(robot)
    p.j.sustancias["laudano"] = 1
    assert not PC.disponible(p, p.sustancia("laudano"))
    MA.menu_sustancias(p)
    m = p.app.pila[-1]
    assert any(o.texto.startswith("Tomar láudano") for o in m.opciones)
    proveedor = next(l for l in p.mundo.lugares.values() if l.tipo == "proveedor")
    MA.proveedor(p, proveedor)
    m = p.app.pila[-1]
    op = next(o for o in m.opciones if "Láudano" in o.texto)
    op.accion()
    comprar = next(o for o in p.app.pila[-1].opciones if o.texto == "Comprar 1")
    dinero = p.j.dinero
    comprar.accion()
    assert p.j.dinero == dinero and p.j.sustancias["laudano"] == 1
    assert not ET.conocido(p, "sustancia", "laudano", "presente")


def test_menu_laboratorio_obsoleto_no_gasta_material(robot):
    p = base(robot, pasado=True)
    l = ir(p, "nc_casa_irpinia")
    p.j.propiedades.append(l.id)
    p.j.laboratorios.append(l.id)
    p.j.material = 1
    L.opciones_casa(p, l, Menu, Opcion)[0].accion()
    op = next(o for o in p.app.pila[-1].opciones if o.texto == "Fabricar láudano")
    assert p.sis.espiritu.renacer_hospital()
    op.accion()
    assert p.j.material == 1 and not p.j.sustancias.get("laudano")
    assert not ET.conocido(p, "sustancia", "laudano", "presente")


def test_boticario_particiones_fraccionarias_producen_una_sola_vez(robot):
    p = base(robot, pasado=True, realista=True)
    s, r, t = taller(p)
    for _ in range(400):
        s.tiempo(.3)
    assert t["producciones"] == 1 and t["stock"] == r["unidades"]
    assert 0 <= t["minutos"] < 1e-7


@pytest.mark.parametrize("fallo", [None, "sin_material", "incendio", "baja", "copia"])
def test_cocinero_de_banda_descubre_solo_una_tanda_real(robot, monkeypatch, fallo):
    from juego import capo as CA
    p = base(robot, pasado=True)
    casa = p.lugares["nc_casa_irpinia"]
    p.j.propiedades.append(casa.id)
    p.j.laboratorios.append(casa.id)
    p.j.material = 0 if fallo == "sin_material" else 1
    p.j.banda = 1
    f = p.banda_fichas()[0]
    if fallo == "baja":
        f["baja"] = p.dia + 1
    if fallo == "copia":
        f = copy.deepcopy(f)
    eleccion = CA.random.choice
    monkeypatch.setattr(CA.random, "choice", lambda xs:
        next(s for s in xs if s.get("id") == "laudano")
        if xs and isinstance(xs[0], dict) and xs[0].get("arquetipo") else eleccion(xs))
    monkeypatch.setattr(CA.random, "random", lambda: 0. if fallo == "incendio" else .99)
    p._cocinar_cocinero(f, casa.id)
    stock = p.almacen(casa.id)["sust"].get("laudano", 0)
    if fallo is None:
        assert stock > 0 and p.j.material == 0
        assert ET.conocido(p, "sustancia", "laudano", "presente")
        plano = p.j.comunidad.empresa_temporal["planos"]["sustancia"]["laudano"]
        assert plano["actor"] == str(f["id"]) and plano["cantidad"] == stock
    else:
        assert stock == 0 and not ET.conocido(p, "sustancia", "laudano", "presente")
        if fallo in ("baja", "copia"):
            assert p.j.material == 1

def test_botin_del_proveedor_no_inventa_mercancia_no_descubierta(robot, monkeypatch):
    from juego import atracos as A
    from pruebas.test_171_golpes import _armado
    p = base(robot)
    _armado(p)
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "proveedor")
    p.j.x, p.j.y = l.x, l.y
    assert p.asaltar_proveedor(l)
    elegir = A.random.choice
    monkeypatch.setattr(A.random, "choice", lambda xs:
        next((s for s in xs if s.get("id") == "laudano"), xs[0])
        if xs and isinstance(xs[0], dict) and xs[0].get("arquetipo") else elegir(xs))
    p.mision["def"]["al_completar"]()
    assert p.carga() > 0 and not p.j.sustancias.get("laudano")
    assert not ET.conocido(p, "sustancia", "laudano", "presente")

@pytest.mark.parametrize("pasado", [False, True])
def test_cocinero_respeta_disponibilidad_sin_ocultar_recetas_originales(robot, monkeypatch, pasado):
    from juego import capo as CA
    p = base(robot, pasado=pasado)
    casa = p.lugares["nc_casa_irpinia"] if pasado else p.lugares[p.j.propiedades[0]]
    if casa.id not in p.j.propiedades:
        p.j.propiedades.append(casa.id)
    p.j.laboratorios.append(casa.id)
    p.j.material = 1
    p.j.banda = 1
    f = p.banda_fichas()[0]
    p.cfg["produccion_sustancias_historicas"] = False
    elegir = CA.random.choice
    ofertas = []
    def eleccion(xs):
        if xs and isinstance(xs[0], dict) and xs[0].get("arquetipo"):
            ofertas.extend(s["id"] for s in xs)
            return xs[0]
        return elegir(xs)
    monkeypatch.setattr(CA.random, "choice", eleccion)
    monkeypatch.setattr(CA.random, "random", lambda: .99)
    p._cocinar_cocinero(f, casa.id)
    assert ofertas and "laudano" not in ofertas
    assert p.j.material == 0 and sum(p.almacen(casa.id)["sust"].values()) > 0
    assert not ET.conocido(p, "sustancia", "laudano", "presente")

def test_turno_real_permite_cuidados_y_no_reconoce_una_etiqueta_fingida(robot):
    from juego import necesidades_npc as N
    p = base(robot, pasado=True, realista=True)
    s, r, t = taller(p)
    q = s.trabajador(r)
    assert q.tag == "produccion_sustancias" and N.disponible_para_servicio(p, q)
    assert N.salud_referencia(p, q) == 100
    falso = Persona("civil", q.x, q.y, "Una etiqueta no basta")
    falso.tag = "produccion_sustancias"
    p.personas.append(falso)
    assert not N.disponible_para_servicio(p, falso)
    q.hambre = 99
    q.sed = q.sueno = q.suciedad = 0
    assert N.persona(p, q, .1)
    assert q.necesidades_npc.get("fase") and not N.disponible_para_servicio(p, q)
    antes = (q.x, q.y)
    s.tiempo(r["minutos"])
    assert t["stock"] == 0 and (q.x, q.y) == antes


def test_trabajador_desplazado_no_produce_ni_se_teletransporta(robot):
    p = base(robot, pasado=True, realista=True)
    s, r, t = taller(p)
    q = s.trabajador(r)
    q.x += 30
    antes = (q.x, q.y)
    s.tiempo(r["minutos"])
    assert t["stock"] == 0 and t["minutos"] == 0
    assert (q.x, q.y) == antes


def test_cocinero_no_produce_en_casa_de_otra_epoca(robot, monkeypatch):
    from juego import capo as CA
    p = base(robot, pasado=True)
    casa_id = "nc_casa_irpinia"
    ir(p, "casa_abuela")
    p.j.propiedades.append(casa_id)
    p.j.laboratorios.append(casa_id)
    p.j.material = 1
    p.j.banda = 1
    f = p.banda_fichas()[0]
    antes = copy.deepcopy(p.j.comunidad.empresa_temporal)
    monkeypatch.setattr(CA.random, "random", lambda: .99)
    p._cocinar_cocinero(f, casa_id)
    assert p.j.material == 1
    assert not p.almacen(casa_id)["sust"]
    assert p.j.comunidad.empresa_temporal == antes


@pytest.mark.parametrize("productor", ["boticario", "banda"])
def test_observar_no_detiene_produccion_real_de_otros(robot, monkeypatch, productor):
    from juego import capo as CA, espiritu_estado as E
    p = base(robot, pasado=True, realista=True)
    assert p.sis.espiritu.desbloquear_1929()
    assert p.sis.espiritu.entrar()
    assert E.observador(p) and not PC.fabricable(p, p.sustancia("laudano"))
    assert PC.habilitada(p, p.sustancia("laudano"))
    if productor == "boticario":
        s, r, t = taller(p)
        q = s.trabajador(r, crear=True)
        s.tiempo(r["minutos"])
        assert t["stock"] == r["unidades"]
        autor = C.cuerpo(p, q)["id"]
    else:
        casa = p.lugares["nc_casa_irpinia"]
        p.j.propiedades.append(casa.id)
        p.j.laboratorios.append(casa.id)
        p.j.material = 1
        p.j.banda = 1
        f = p.banda_fichas()[0]
        elegir = CA.random.choice
        monkeypatch.setattr(CA.random, "choice", lambda xs:
            next(s for s in xs if s.get("id") == "laudano")
            if xs and isinstance(xs[0], dict) and xs[0].get("arquetipo") else elegir(xs))
        monkeypatch.setattr(CA.random, "random", lambda: .99)
        p._cocinar_cocinero(f, casa.id)
        assert p.almacen(casa.id)["sust"]["laudano"] > 0 and p.j.material == 0
        autor = str(f["id"])
    assert E.observador(p) and not p.j.sustancias.get("laudano")
    plano = p.j.comunidad.empresa_temporal["planos"]["sustancia"]["laudano"]
    assert plano["actor"] == autor and autor != C.cuerpo(p)["id"]
