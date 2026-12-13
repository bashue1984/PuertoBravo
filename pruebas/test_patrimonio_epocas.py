"""Propiedad real, liquidación repetible por viaje y menús remotos persistentes."""
import copy
import json

import pytest

from juego import patrimonio_epocas as P, empresa_temporal as ET, viajes_temporales as VT
from juego import ciclo_vida as C, vidas_epocas as V
from juego.menus import Menu
from pruebas.test_historica import partida, pasado, ir


def negocio(p):
    return next(l for l in p.lugares.values() if l.tipo == "negocio"
                and p.mapas[l.mapa].epoca is None and int(l.get("ingresos", 0)) > 0)


@pytest.mark.parametrize("cobro", ["mano", "banco", "recoger"])
def test_propiedad_y_97_anios_por_cada_regreso_real(robot, cobro):
    p = partida(robot, permitir_trucos=False)
    p.j.cobro_negocios = cobro
    moderno = C.cuerpo(p)["id"]
    antes = p.j.dinero, p.j.banco
    pasado(p)
    l = negocio(p)
    p.j.dinero = P.precio(p, l) + 1000
    assert P.comprar(p, l)
    assert not P.comprar(p, l)
    tasa = P.ingreso_diario(p, l)
    assert tasa > 0 and P.dias_acumulados() == 97 * C.ANIO
    ir(p, "casa_abuela")
    assert C.cuerpo(p)["id"] == moderno and l.id in p.j.propiedades
    monto = tasa * P.dias_acumulados()
    if cobro == "mano":
        assert p.j.dinero == antes[0] + monto
    elif cobro == "banco":
        assert p.j.banco == antes[1] + monto
    else:
        assert p.j.cajas[l.id] == monto
        p.repartir_ingresos_negocios(tasa)
        assert p.j.cajas[l.id] >= monto
    original = copy.deepcopy((p.j.dinero, p.j.banco, p.j.cajas, ET.consultar(p)))
    viaje = copy.deepcopy(ET.estado(p)["viajes"]["ultimo"])
    assert not VT.llegar(p, viaje)
    p.eventos.emitir("viaje_temporal_completado", viaje=viaje)
    assert (p.j.dinero, p.j.banco, p.j.cajas, ET.consultar(p)) == original
    pasado(p)
    tasa2 = P.ingreso_diario(p, l)
    ir(p, "casa_abuela")
    assert len([v for v in P.libro(p)["llegadas"].values() if v["dias"]]) == 2
    assert sum(v["negocios"] for v in P.libro(p)["llegadas"].values()) == monto + tasa2 * P.dias_acumulados()


def test_guardado_y_venta_no_restauran_titulo_ni_repiten_cobro(robot):
    p = partida(robot, permitir_trucos=False)
    pasado(p)
    l = negocio(p)
    p.j.dinero = P.precio(p, l) + 10
    assert P.comprar(p, l)
    ir(p, "casa_abuela")
    dinero = p.j.dinero
    datos = copy.deepcopy(p.a_dict())
    json.dumps(datos, allow_nan=False)
    p.app.empezar_partida(datos)
    q = robot.p
    assert q.j.dinero == dinero and l.id in q.j.propiedades
    q.j.propiedades.remove(l.id)
    q.a_dict()
    pasado(q)
    assert l.id not in q.j.propiedades
    ir(q, "casa_abuela")
    assert l.id not in q.j.propiedades and q.j.dinero == dinero


def test_titulo_vacio_sin_alquiler_no_inventa_ingresos(robot):
    p = partida(robot, permitir_trucos=False)
    actual = p.j.dinero
    pasado(p)
    l = next(l for l in p.lugares.values() if l.tipo == "monumento")
    p.j.dinero = P.precio(p, l)
    assert P.comprar(p, l)
    ir(p, "casa_abuela")
    assert l.id in p.j.propiedades and p.j.dinero == actual
    assert sum(v["rentas"] + v["negocios"] for v in P.libro(p)["llegadas"].values()) == 0


def test_menu_compra_sigue_abierto_sin_viaje_ni_servicios(robot):
    p = partida(robot, permitir_trucos=False)
    pasado(p)
    l = negocio(p)
    p.j.dinero = P.precio(p, l) * 10
    cuerpo, mapa, pos, reloj = C.cuerpo(p), p.mundo, p.pos(), p.reloj
    P.menu_inmueble(p, l)
    m = p.app.pila[-1]
    assert isinstance(m, Menu)
    comprar = next(o.accion for o in m.opciones if o.texto.startswith("Comprar el inmueble:"))
    comprar()
    assert p.app.pila[-1] is m and l.id in p.j.propiedades
    saldo = p.j.dinero
    comprar()
    assert p.j.dinero == saldo
    assert C.cuerpo(p) is cuerpo and p.mundo is mapa and p.pos() == pos and p.reloj == reloj
    assert any(o.texto == "Cambiar precios" for o in m.opciones)
    next(o.accion for o in m.opciones if o.texto == "Cambiar precios")()
    assert p.app.pila[-1] is m and p.j.empresa[l.id]["precios"] != "normales"


def test_compra_rechazada_y_callback_de_otro_cuerpo_no_gastan(robot):
    p = partida(robot, permitir_trucos=False)
    l = negocio(p)
    p.j.dinero = 0
    assert not P.comprar(p, l) and l.id not in p.j.propiedades
    p.j.dinero = P.precio(p, l) * 2
    P.menu_inmueble(p, l)
    m = p.app.pila[-1]
    accion = next(o.accion for o in m.opciones if o.texto.startswith("Comprar el inmueble:"))
    pasado(p)
    antes = copy.deepcopy((p.j.dinero, p.j.propiedades))
    accion()
    assert (p.j.dinero, p.j.propiedades) == antes


def test_salida_falsificada_no_registra_ingresos(robot):
    p = partida(robot)
    pasado(p)
    l = V.actual(p)
    viaje = VT.preparar(p, l, "1929", "presente")
    falso = dict(viaje, numero=viaje["numero"] + 1)
    antes = copy.deepcopy(P.libro(p))
    p.sis.patrimonio_epocas.preparar(falso)
    assert P.libro(p) == antes


def test_alquiler_real_y_embargo_conservan_contrato(robot, monkeypatch):
    p = partida(robot, permitir_trucos=False)
    pasado(p)
    l = next(l for l in p.lugares.values() if l.tipo == "casa" and l.id not in p.j.propiedades)
    p.j.dinero = P.precio(p, l) + 1000
    assert P.comprar(p, l)
    p.j.alquiladas[l.id] = {"desde": p.dia, "renta": 31, "inquilino": "Inquilino", "cobrado": 17}
    embargo = []
    nativo = p._hon_embargar
    def retener(n):
        embargo.append(n)
        return nativo(n)
    monkeypatch.setattr(p, "_hon_embargar", retener)
    ir(p, "casa_abuela")
    total = 31 * P.dias_acumulados()
    assert p.j.alquiladas[l.id]["cobrado"] == 17 + total
    assert total in embargo
    llegada = ET.estado(p)["viajes"]["ultimo"]
    antes = copy.deepcopy((p.j.alquiladas, p.j.dinero, p.hon()))
    p.sis.patrimonio_epocas.completado(llegada)
    assert (p.j.alquiladas, p.j.dinero, p.hon()) == antes


def test_local_nativo_y_taller_armas_conservan_titulos_no_existencias(robot):
    from juego import locales as L
    p = partida(robot, permitir_trucos=False)
    pasado(p)
    l = next(l for l in p.lugares.values() if (L.clase_de(p, l) or {}).get("id") == "bar" and not L.gestionado(p, l)
        and l.tipo not in P.TIPOS_IMPERIO and l.tipo != "negocio" and not P.RH.ficha(l))
    w = next(l for l in p.lugares.values() if l.tipo == "taller_armas")
    p.j.dinero = P.precio(p, l) + P.precio(p, w) + 100
    assert P.comprar(p, l) and P.comprar(p, w)
    assert p.j.locales[l.id]["modo"] == "propio" and p.imp_tuyo(w)
    p.j.taller_armas.stock["pistola"] = 9
    tasa = int(L.ingreso(p, l) * p.sis.clientela.factor(l))
    assert tasa > 0
    ir(p, "casa_abuela")
    assert p.imp_tuyo(w) and p.j.locales[l.id]["modo"] == "propio"
    assert p.j.taller_armas.stock.get("pistola", 0) == 0
    ultimo = P.libro(p)["llegadas"][ET.estado(p)["viajes"]["ultimo"]["id"]]
    assert ultimo["negocios"] == tasa * P.dias_acumulados()


def test_antiguo_propietario_metadata_y_sueldo_nativo(robot):
    from juego import propietarios_contratados as PC
    p = partida(robot, permitir_trucos=False)
    l = negocio(p)
    p.j.dinero = P.precio(p, l) * 2
    personas = list(p.personas)
    assert P.comprar(p, l)
    e = p.j.empresa[l.id]
    puesto = e["antiguo_propietario"]
    assert puesto["rol"] == "encargado" and puesto["id"] is None and e["encargado"]
    assert p.personas == personas
    assert p.ingreso_negocio(l, detalle=True)[1] >= PC.sueldo(p, l) > 0
    p.hon_encargado(l)
    assert e["encargado"]
    saldo = p.j.dinero
    assert not P.comprar(p, l) and p.j.dinero == saldo
    p.dia += 1
    p.eventos.emitir("dia_nuevo", dia=p.dia)
    assert puesto["cobrado"] == PC.sueldo(p, l)
    p.eventos.emitir("dia_nuevo", dia=p.dia)
    assert puesto["cobrado"] == PC.sueldo(p, l)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    assert robot.p.j.empresa[l.id]["antiguo_propietario"] == puesto


def test_titular_real_conserva_actor_y_empleo_tras_cargar(robot):
    from juego import sucesion_laboral as S, propietarios_contratados as PC
    p = partida(robot, permitir_trucos=False)
    l = negocio(p)
    # Un registro canónico real, cargado por el mismo cargador de jefes nativo.
    jefe = {"id": "titular-nativo", "lugar": l.id, "mapa": l.mapa,
        "nombre": "Titular real", "x": l.x, "y": l.y, "salud": 73.,
        "muerto": False, "resuelto": False, "empleados": [], "ultimo_dia": p.dia,
        "ingresos": 300, "saldo": 900, "dinero": 23}
    p.j.honra.setdefault(S.CLAVE, {})[l.id] = jefe
    ir(p, l.id)
    S.entrando_mapa(p)
    q = next(q for q, e in p._sucesion_actores.items() if e is jefe)
    cuerpo = C.cuerpo(p, q)
    p.j.dinero = P.precio(p, l) * 2
    coste = P.precio(p, l)
    assert P.comprar(p, l)
    assert q in p.personas and not q.muerto and q.salud == 73
    assert C.cuerpo(p, q) is cuerpo and q.empleo_temporal["id"] == jefe["id"]
    assert q.ficha["empleo"] == l.id
    assert jefe["dinero"] == 23 + coste
    assert not jefe["resuelto"] and not P.comprar(p, l)
    p.dia += 1
    p.eventos.emitir("dia_nuevo", dia=p.dia)
    assert q.dinero == 23 + coste + PC.sueldo(p, l)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    r = robot.p
    actores = [q for q in r.personas if getattr(q, "_sucesion_jefe", None) == jefe["id"]]
    assert len(actores) == 1 and actores[0].salud == 73
    assert actores[0].empleo_temporal["id"] == jefe["id"]
    assert actores[0].ficha["empleo"] == l.id


def test_permiso_en_linea_y_cuerpo_observador_rechazan_compra(robot):
    p = partida(robot)
    l = negocio(p)
    p.j.dinero = P.precio(p, l) * 2
    antes = p.j.dinero
    p.en_servidor = True
    assert not P.comprar(p, l) and not P.opciones_movil(p)
    p.en_servidor = False
    assert p.sis.espiritu.entrar("voluntario", truco=True)
    assert not P.comprar(p, l) and p.j.dinero == antes


def test_dos_oyentes_de_la_misma_llegada_solo_cobran_una_vez(robot):
    p = partida(robot, permitir_trucos=False)
    antes = p.j.dinero
    pasado(p)
    l = negocio(p)
    p.j.dinero = P.precio(p, l) + 1
    assert P.comprar(p, l)
    tasa = P.ingreso_diario(p, l)
    p.eventos.escuchar("viaje_temporal_completado", lambda viaje: p.sis.patrimonio_epocas.completado(viaje))
    ir(p, "casa_abuela")
    assert p.j.dinero == antes + tasa * P.dias_acumulados()


def test_encargado_se_conserva_en_mejoras_y_dos_epocas(robot):
    p = partida(robot, permitir_trucos=False)
    pasado(p)
    l = negocio(p)
    p.j.dinero = P.precio(p, l) * 100
    assert P.comprar(p, l)
    puesto = copy.deepcopy(p.j.empresa[l.id]["antiguo_propietario"])
    p.hon_mejorar(l)
    p.hon_empleado(l, 1)
    p.hon_empleado(l, -1)
    p.hon_encargado(l)
    assert p.j.empresa[l.id]["encargado"]
    ir(p, "casa_abuela")
    assert p.j.empresa[l.id]["antiguo_propietario"]["nombre"] == puesto["nombre"]
    assert p.j.empresa[l.id]["encargado"]
    pasado(p)
    assert p.j.empresa[l.id]["antiguo_propietario"]["nombre"] == puesto["nombre"]
    assert p.j.empresa[l.id]["encargado"]


def test_muchos_regresos_cobran_cada_viaje_con_historial_acotado(robot):
    from juego import propietarios_contratados as PC
    p = partida(robot, permitir_trucos=False)
    inicial = p.j.dinero
    pasado(p)
    l = negocio(p)
    p.j.dinero = P.precio(p, l) + 1
    assert P.comprar(p, l)
    total = 0
    limite = P.AJ.entero("historial_recibos")
    for n in range(limite + 3):
        tasa = P.ingreso_diario(p, l)
        total += tasa * P.dias_acumulados()
        ir(p, "casa_abuela")
        assert not P.libro(p)["salidas"]
        assert len(P.libro(p)["llegadas"]) <= limite
        assert len(p.j.empresa[l.id]["antiguo_propietario"]["recibos"]) <= limite
        if n < limite + 2:
            pasado(p)
    assert p.j.dinero == inicial + total
    assert PC.sueldo(p, l) > 0
    datos = p.a_dict()
    json.dumps(datos, allow_nan=False)
    p.app.empezar_partida(copy.deepcopy(datos))
    assert robot.p.j.dinero == p.j.dinero


def test_compra_remota_retiene_titular_del_perfil_de_su_epoca(robot):
    from juego import sucesion_laboral as S
    p = partida(robot, permitir_trucos=False)
    l = negocio(p)
    jefe = {"id": "titular-era", "lugar": l.id, "mapa": l.mapa, "nombre": "Titular de otra época",
        "x": l.x, "y": l.y, "salud": 69., "muerto": False, "resuelto": False,
        "empleados": [], "ultimo_dia": p.dia, "ingresos": 300, "saldo": 900, "dinero": 11}
    p.j.honra.setdefault(S.CLAVE, {})[l.id] = jefe
    ir(p, l.id)
    S.entrando_mapa(p)
    antes = next(q for q, registro in p._sucesion_actores.items() if registro is jefe)
    ident = C.cuerpo(p, antes)["id"]
    pasado(p)
    p.j.dinero = P.precio(p, l) + 1
    assert P.comprar(p, l)
    assert not any(getattr(q, "_sucesion_jefe", None) == jefe["id"] for q in p.personas)
    ir(p, l.id)
    vivos = [q for q in p.personas if getattr(q, "_sucesion_jefe", None) == jefe["id"]]
    assert len(vivos) == 1 and vivos[0].salud == 69.
    assert C.cuerpo(p, vivos[0])["id"] == ident
    assert vivos[0].empleo_temporal["id"] == jefe["id"]


def test_compra_anexo_y_banco_permanecen_en_gestion_remota(robot, monkeypatch):
    from juego import produccion_anexos as A
    p = partida(robot, permitir_trucos=False)
    p.cfg["produccion_temporal"] = True
    pasado(p)
    l = negocio(p)
    p.j.dinero = P.precio(p, l) + 100000
    identidad, mapa, lugar = C.cuerpo(p), p.mundo, p.pos()
    P.menu_inmueble(p, l)
    m = p.app.pila[-1]
    next(o.accion for o in m.opciones if o.texto.startswith("Comprar el inmueble:"))()
    assert p.app.pila[-1] is m
    cobros = []
    pagar = p.pagar_sin_fiar
    def pago(n):
        cobros.append(n)
        return pagar(n)
    monkeypatch.setattr(p, "pagar_sin_fiar", pago)
    next(o.accion for o in m.opciones if o.texto.startswith("Instalar anexo de producción:"))()
    assert p.app.pila[-1] is m
    assert A.taller(p, l)["epoca"] == "presente"
    next(o.accion for o in m.opciones if o.texto.startswith("Añadir banco de armas:"))()
    assert p.app.pila[-1] is m and A.taller(p, l)["armas"]
    assert cobros == [A.AJ.entero("instalacion_precio"), A.AJ.entero("banco_precio")]
    assert C.cuerpo(p) is identidad and p.mundo is mapa and p.pos() == lugar
    assert l.tipo == "negocio"
    assert not any(o.texto.startswith(("Fabricar lote", "Recoger producto")) for o in m.opciones)


def test_restauracion_remota_no_cierra_menu_y_exige_tiempo_completo(robot, monkeypatch):
    p = partida(robot, permitir_trucos=False)
    pasado(p)
    l = next(l for l in p.lugares.values() if P.RH.ficha(l) and P.RH.ficha(l)["reciclaje"])
    f = P.RH.ficha(l)
    p.j.dinero = P.precio(p, l) + f["obras"] + 100000
    P.menu_inmueble(p, l)
    m = p.app.pila[-1]
    next(o.accion for o in m.opciones if o.texto.startswith("Comprar el inmueble:"))()
    saldo = p.j.dinero
    nativo = p.pasar_horas
    monkeypatch.setattr(p, "pasar_horas", lambda horas: None)
    next(o.accion for o in m.opciones if o.texto.startswith("Restaurar el edificio:"))()
    assert p.app.pila[-1] is m and p.j.dinero == saldo and not P.RH.restaurado(p, l)
    monkeypatch.setattr(p, "pasar_horas", nativo)
    next(o.accion for o in m.opciones if o.texto.startswith("Restaurar el edificio:"))()
    assert p.app.pila[-1] is m and P.RH.restaurado(p, l)
    assert p.j.empresa[l.id]["encargado"]
    assert p.j.stats["edificios_restaurados"] == 1
    assert any(o.texto == "Mejorar el negocio" for o in m.opciones)


@pytest.mark.parametrize("estado", ["pendiente", "muerto", "desaparecido"])
def test_muerte_pendiente_o_cuerpo_retirado_no_compra(robot, estado):
    p = partida(robot, permitir_trucos=False)
    l = negocio(p)
    p.j.dinero = P.precio(p, l) + 1
    antes = p.j.dinero
    if estado == "pendiente":
        C.estado(p)["muerte_pendiente"] = True
    else:
        C.cuerpo(p)[estado] = True
    assert not P.comprar(p, l)
    assert p.j.dinero == antes and l.id not in p.j.propiedades


@pytest.mark.parametrize("cubierto", [False, True])
@pytest.mark.parametrize("gestion", ["compra", "anexo"])
def test_callback_de_gestion_cerrada_o_cubierta_no_gasta(robot, cubierto, gestion):
    from juego import produccion_anexos as A
    p = partida(robot, permitir_trucos=False)
    p.cfg["produccion_temporal"] = True
    l = negocio(p)
    p.j.dinero = P.precio(p, l) + 100000
    if gestion == "anexo":
        assert P.comprar(p, l)
    P.menu_inmueble(p, l)
    m = p.app.pila[-1]
    prefijo = "Comprar el inmueble:" if gestion == "compra" else "Instalar anexo de producción:"
    accion = next(o.accion for o in m.opciones if o.texto.startswith(prefijo))
    if cubierto:
        cobertura = Menu(p.app, "Otra gestión", [])
        p.app.abrir(cobertura)
    else:
        p.app.cerrar(m)
    antes = copy.deepcopy((p.j.dinero, p.j.propiedades, ET.consultar(p), p.reloj))
    accion()
    assert (p.j.dinero, p.j.propiedades, ET.consultar(p), p.reloj) == antes
    if cubierto:
        assert p.app.pila[-1] is cobertura
        p.app.cerrar(cobertura)
        assert p.app.pila[-1] is m
        accion()
        assert p.j.dinero < antes[0] and p.app.pila[-1] is m
        if gestion == "anexo":
            assert A.taller(p, l)


def test_muebles_hijos_funcionan_y_devuelven_a_gestion_persistente(robot):
    from juego import sistemas
    p = partida(robot, permitir_trucos=False)
    l = next(l for l in p.lugares.values() if l.tipo == "casa" and l.id not in p.j.propiedades)
    p.j.dinero = P.precio(p, l) + 100000
    assert P.comprar(p, l)
    p.j.muebles[l.id] = []
    P.menu_inmueble(p, l)
    m = p.app.pila[-1]
    next(o.accion for o in m.opciones if o.texto == "Amueblar la vivienda")()
    hijo = p.app.pila[-1]
    assert hijo is not m and m in p.app.pila
    mu = next(mu for mu in sistemas.MUEBLES if mu[1] != "garaje")
    saldo = p.j.dinero
    next(o.accion for o in hijo.opciones if o.texto.startswith(mu[2] + ":"))()
    assert mu[0] in p.j.muebles[l.id] and p.j.dinero == saldo - mu[3]
    assert p.app.pila[-1] is hijo
    p.app.cerrar(hijo)
    assert p.app.pila[-1] is m
    assert any(o.texto == "Amueblar la vivienda" for o in m.opciones)
