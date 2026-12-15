"""La pausa de la otra época mantiene solo obligaciones de propiedad reales."""
import copy

import pytest

from juego import ciclo_vida as C, empresa_temporal as ET, patrimonio_epocas as PE
from juego import reloj_epocas as RE, propiedades_pausa as P, vidas_epocas as V
from juego import familia_historica as F, constructor as CO, propietarios_contratados as PC
from juego import taller_modelos as TM
from juego.historia_ajustes import AJ
from pruebas.test_historica import partida, pasado, ir
from pruebas.test_patrimonio_epocas import negocio
from pruebas.test_184_constructor import _con_casa, NADA


def base(robot):
    p = partida(robot, vida_realista=False, suenos_noche=False, sucesos=False,
        constructor_inspecciones="nunca", trucos=False)
    p.personas[:] = []
    p.j.dinero = 1000000
    RE.guardar(p)
    return p


def tiempo(p, minutos):
    # Es el evento de tiempo efectivamente transcurrido que recibe el reloj nativo.
    p.eventos.emitir("tiempo", minutos=minutos, dt=0.)
    p.eventos.emitir("pasar_horas", horas=minutos / 60, dormir=False)


def regresar_con_negocio(p, lid, saldo_presente):
    """El día activo es de quien lo vivió. El presente recibe exactamente un salto por cada regreso."""
    assert V.epoca(p) == V.PASADO
    assert lid in P.compartidos(p) and p.j.propiedades.count(lid) == 1
    tasa = PE.ingreso_diario(p, p.lugares[lid])
    assert tasa > 0 and PE.dias_acumulados() == 97 * C.ANIO
    importe = tasa * PE.dias_acumulados()
    recibos = set(PE.libro(p)["llegadas"])
    ir(p, "casa_abuela")
    assert V.epoca(p) == V.PRESENTE and p.j.propiedades.count(lid) == 1
    viaje = ET.consultar(p)["viajes"]["ultimo"]
    assert set(PE.libro(p)["llegadas"]) - recibos == {viaje["id"]}
    recibo = PE.libro(p)["llegadas"][viaje["id"]]
    assert recibo["negocios"] == importe and recibo["dias"] == PE.dias_acumulados()
    assert p.j.dinero == saldo_presente + importe
    antes = copy.deepcopy((p.j.dinero, p.j.banco, p.j.cajas, PE.libro(p)))
    p.eventos.emitir("viaje_temporal_completado", viaje=copy.deepcopy(viaje))
    assert (p.j.dinero, p.j.banco, p.j.cajas, PE.libro(p)) == antes
    return p.j.dinero


def test_negocio_original_cobra_ausencia_real_no_fecha_y_no_otro_bolsillo(robot):
    p = base(robot)
    l = negocio(p)
    p.j.propiedades.append(l.id)
    p.dia, p.reloj = 73, 321
    p.hon_emp(l)
    dinero = p.j.dinero
    pasado(p)
    p.dia, p.reloj = 8, 45
    p.hon_precios(l, "bajos")
    assert p.hon_emp(l)["precios"] == "bajos"
    temporal = p.j.dinero
    tasa = PE.ingreso_diario(p, l)
    tiempo(p, 2880)
    assert p.j.dinero == temporal + tasa * 2
    saldo_pasado = p.j.dinero
    regresar_con_negocio(p, l.id, dinero)
    assert (p.dia, p.reloj) == (73, 321)
    assert p.hon_emp(l)["precios"] == "bajos"
    fin = copy.deepcopy((p.j.dinero, P.estado(p), p.j.propiedades))
    P.volver(p)
    assert (p.j.dinero, P.estado(p), p.j.propiedades) == fin
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = robot.p
    P.volver(q)
    assert q.j.dinero == fin[0]
    pasado(q)
    assert (q.dia, q.reloj) == (8, 45)
    assert q.j.dinero == saldo_pasado
    negocio_actual = q.lugares[l.id]
    q.hon_precios(negocio_actual, "altos")
    nueva_tasa = PE.ingreso_diario(q, negocio_actual)
    assert nueva_tasa > tasa
    tiempo(q, 1440)
    assert q.j.dinero == saldo_pasado + nueva_tasa
    regresar_con_negocio(q, l.id, fin[0])
    assert q.hon_emp(negocio_actual)["precios"] == "altos"


@pytest.mark.parametrize("cobro", ["mano", "banco", "recoger"])
def test_titulos_compartidos_cobran_una_vez_y_conservan_97_anios(robot, cobro):
    p = base(robot)
    p.j.cobro_negocios = cobro
    pasado(p)
    p.j.cobro_negocios = cobro
    l = negocio(p)
    p.j.dinero = PE.precio(p, l) + 1000
    assert PE.comprar(p, l)
    e = p.hon_emp(l)
    e["nivel"], e["emp"], e["encargado"] = 2, 1, True
    tasa = PE.ingreso_diario(p, l)
    antes = p.j.dinero if cobro == "mano" else p.j.banco if cobro == "banco" else p.j.cajas.get(l.id, 0)
    tiempo(p, 1440)
    despues = p.j.dinero if cobro == "mano" else p.j.banco if cobro == "banco" else p.j.cajas.get(l.id, 0)
    assert despues == antes + tasa
    P.dia(p)
    assert (p.j.dinero if cobro == "mano" else p.j.banco if cobro == "banco" else p.j.cajas[l.id]) == despues
    ir(p, "casa_abuela")
    assert l.id in p.j.propiedades and p.hon_emp(l)["nivel"] == 2
    cobros = [r for r in PE.libro(p)["llegadas"].values() if r["dias"]]
    assert len(cobros) == 1 and cobros[0]["negocios"] == tasa * PE.dias_acumulados()
    pasado(p)
    ir(p, "casa_abuela")
    cobros = [r for r in PE.libro(p)["llegadas"].values() if r["dias"]]
    assert len(cobros) == 2 and sum(r["negocios"] for r in cobros) == 2 * tasa * PE.dias_acumulados()


def test_reloj_parado_fecha_falsa_y_marmota_no_duplican_ni_pierden_trabajo(robot):
    p = base(robot)
    pasado(p)
    l = negocio(p)
    p.j.dinero = PE.precio(p, l) + 100
    assert PE.comprar(p, l)
    dinero, tasa = p.j.dinero, PE.ingreso_diario(p, l)
    p.dia += 900
    P.dia(p)
    tiempo(p, 0)
    assert p.j.dinero == dinero
    # El mismo día visible puede contener tiempo real con el calendario detenido.
    fecha = p.dia
    tiempo(p, 720)
    assert p.j.dinero == dinero
    tiempo(p, 720)
    assert p.dia == fecha and p.j.dinero == dinero + tasa
    tiempo(p, 1440)
    assert p.dia == fecha and p.j.dinero == dinero + 2 * tasa


def test_casa_historica_pagada_avanza_fuera_sin_envejecer_familia(robot, monkeypatch):
    p = base(robot)
    s = pasado(p)
    p.j.dinero = 20000
    monkeypatch.setitem(AJ.n, "dias_obra", 2)
    assert F.construir(s)
    familia = copy.deepcopy(V.actual(p)["familia"])
    historico = C.cuerpo(p)["id"]
    ir(p, "casa_abuela")
    cartera = p.j.dinero
    tiempo(p, 1440)
    F.obra_ausencia(p.sis.historica)
    assert not V.actual(p)["familia"]["obra"]["terminada"]
    tiempo(p, 1440)
    F.obra_ausencia(p.sis.historica)
    f = V.actual(p)["familia"]
    assert f["obra"]["terminada"] and f["obra"]["pagado"] == familia["obra"]["pagado"]
    assert f["nacimiento"] == familia["nacimiento"]
    assert p.j.dinero == cartera
    pasado(p)
    assert C.cuerpo(p)["id"] == historico
    assert p.j.propiedades.count("pb1929_casa_familiar") == 1


@pytest.mark.parametrize("contrata", ["media", "obreros", "tu"])
def test_obra_native_ausente_resuelve_con_dueno_material_y_jornal(robot, monkeypatch, contrata):
    p = base(robot)
    CO.colocar(p, forzar=True)
    pr = _con_casa(p)
    assert CO.empezar_obra(p, "par_pb_puerto", contrata, obreros=0 if contrata == "tu" else 2, rng=NADA)
    pr["obra"]["material"] = dict(CO.falta_total(pr))
    o = copy.deepcopy(pr["obra"])
    caja = p.j.dinero
    monkeypatch.setattr(P, "random", NADA)
    pasado(p)
    otro_dinero = p.j.dinero
    tiempo(p, 2880)
    assert p.j.dinero == otro_dinero
    ir(p, "casa_abuela")
    pr = CO.proyecto(p, "par_pb_puerto")
    if contrata == "tu":
        assert pr["obra"] == o and p.j.dinero == caja
    else:
        assert pr.get("hecho") or pr["obra"]["avance"] > o["avance"]
        assert p.j.dinero == caja - (4 * CO.AJ.entero("obrero_jornal") if contrata == "obreros" else 0)
    fotografia = copy.deepcopy((pr, p.j.dinero))
    P.volver(p)
    assert (CO.proyecto(p, "par_pb_puerto"), p.j.dinero) == fotografia


def test_obreros_sin_dinero_no_cobran_al_otro_cuerpo(robot, monkeypatch):
    p = base(robot)
    CO.colocar(p, forzar=True)
    pr = _con_casa(p)
    assert CO.empezar_obra(p, "par_pb_puerto", "obreros", obreros=2, rng=NADA)
    pr["obra"]["material"] = dict(CO.falta_total(pr))
    p.j.dinero = p.j.banco = 0
    pasado(p)
    p.j.dinero = 99999
    tiempo(p, 2880)
    assert p.j.dinero == 99999
    monkeypatch.setattr(P, "random", NADA)
    ir(p, "casa_abuela")
    pr = CO.proyecto(p, "par_pb_puerto")
    assert pr["obra"]["obreros"] == 0 and pr["obra"]["avance"] == 0
    assert p.j.dinero == p.j.banco == 0


@pytest.mark.parametrize("material", [0, 20])
def test_banco_autorizado_real_usa_su_material_y_stock_al_regresar(robot, monkeypatch, material):
    p = base(robot)
    l = next(l for l in p.lugares.values() if l.tipo == "taller_armas" and p.mapas[l.mapa].epoca is None)
    p.imp()["locales"].append(l.id)
    p.arm()["material"] = material
    mid = "pistola"
    receta = TM.modelo(mid, p)
    assert receta and p.sis.taller_armas.encargar(mid, 2)
    monkeypatch.setattr(p, "arm_riesgo", lambda: 0)
    pasado(p)
    tiempo(p, 2880)
    assert p.arm()["material"] == 0 and not p.j.taller_armas.stock
    ir(p, "casa_abuela")
    n = p.j.taller_armas.stock.get(mid, 0)
    assert n == (2 if material else 0)
    assert p.arm()["material"] == material - n * receta["material"]
    stock = copy.deepcopy((p.arm(), p.j.taller_armas.a_dict()))
    P.volver(p)
    assert (p.arm(), p.j.taller_armas.a_dict()) == stock


def test_sueldo_de_encargado_no_confunde_fecha_de_cada_epoca(robot):
    p = base(robot)
    pasado(p)
    l = negocio(p)
    p.j.dinero = PE.precio(p, l)
    assert PE.comprar(p, l)
    p.dia = 400
    puesto = p.j.empresa[l.id]["antiguo_propietario"]
    PC.dia(p)
    assert puesto["cobrado"] == 0
    tiempo(p, 1440)
    assert puesto["cobrado"] == PC.sueldo(p, l)
    PC.dia(p)
    assert puesto["cobrado"] == PC.sueldo(p, l)


def test_sigue_y_red_no_activan_excepcion(robot):
    p = base(robot)
    p.cfg["epoca_presente"] = "sigue"
    antes = copy.deepcopy(ET.consultar(p))
    P.salir(p)
    P.volver(p)
    P.dia(p)
    assert ET.consultar(p) == antes
    p.cfg["epoca_presente"] = "pausa"
    p.en_servidor = True
    P.salir(p)
    P.volver(p)
    P.dia(p)
    assert ET.consultar(p) == antes

@pytest.mark.parametrize("marmota", [False, True])
def test_espera_nativa_real_cobra_sin_doble_pasada_de_eventos(robot, monkeypatch, marmota):
    from pruebas.test_182_trucos import _poner
    p = base(robot)
    pasado(p)
    l = negocio(p)
    p.j.dinero = PE.precio(p, l) + 100
    assert PE.comprar(p, l)
    if marmota:
        p.cfg["permitir_trucos"] = True
        _poner(p, "dia_marmota")
    # Fijar solo el rendimiento: esta prueba mide el calendario y el cobro nativo,
    # no la variación de clientela, desgaste o reputación durante dos días.
    monkeypatch.setattr(P, "_negocio", lambda juego, lugar: 1000 if lugar.id == l.id else 0)
    dinero, tasa, dia = p.j.dinero, 1000, p.dia
    p.pasar_horas(48)
    assert p.j.dinero == dinero + 2 * tasa
    assert p.dia == dia + (0 if marmota else 2)
    p.eventos.emitir("pasar_horas", horas=48, dormir=False)
    assert p.j.dinero == dinero + 2 * tasa


@pytest.mark.parametrize("salto_fecha", [0, 37])
def test_perdon_de_renta_consume_solo_dias_reales_y_conserva_trato(robot, monkeypatch, salto_fecha):
    from juego import alquiler as AL
    p = base(robot)
    l = next(l for l in p.lugares.values() if l.tipo == "casa" and l.id not in p.j.propiedades)
    p.j.propiedades.append(l.id)
    fecha = p.dia
    p.j.alquiladas[l.id] = {"desde": fecha, "renta": 100, "inquilino": "Inquilino",
        "cobrado": 0, "trato": {"nombre": "Inquilino", "confianza": 80, "perdon_hasta": fecha + 2}}
    dinero = p.j.dinero
    monkeypatch.setattr(AL, "random", NADA)
    pasado(p)
    saldo = p.j.dinero
    p.dia += salto_fecha
    P.dia(p)
    assert p.j.alquiladas[l.id]["trato"]["perdon_hasta"] == p.dia + 2
    tiempo(p, 2 * 1440)
    assert p.j.alquiladas[l.id]["cobrado"] == 0 and p.j.dinero == saldo
    assert p.j.alquiladas[l.id]["trato"]["perdon_hasta"] == p.dia
    tiempo(p, 1440)
    assert p.j.alquiladas[l.id]["cobrado"] == 100 and p.j.dinero == saldo + 100
    ir(p, "casa_abuela")
    a = p.j.alquiladas[l.id]
    salto = 100 * PE.dias_acumulados()
    assert p.dia == fecha and a["cobrado"] == 100 + salto and p.j.dinero == dinero + salto
    assert a["trato"]["confianza"] == 80 and a["trato"]["perdon_hasta"] == fecha - 1
    P.volver(p)
    assert a["cobrado"] == 100 + salto and p.j.dinero == dinero + salto
    # Un segundo viaje no repite los días ya perdonados. El plazo se expresa
    # en cada calendario aunque no transcurra ni un minuto durante el cruce.
    a["trato"]["perdon_hasta"] = fecha + 1
    pasado(p)
    assert p.dia == fecha + salto_fecha
    assert p.j.alquiladas[l.id]["trato"]["perdon_hasta"] == p.dia + 1
    tiempo(p, 1440)
    assert p.j.dinero == saldo + 100
    ir(p, "casa_abuela")
    assert p.j.alquiladas[l.id]["trato"]["perdon_hasta"] == fecha
    assert p.j.alquiladas[l.id]["cobrado"] == 100 + 2 * salto
    assert p.j.dinero == dinero + 2 * salto


def test_pisos_construidos_cobran_semana_y_pagan_seguro_del_dueno(robot, monkeypatch):
    from pruebas.test_184_constructor import _plano, _terminar_con_empresa
    p = base(robot)
    CO.colocar(p, forzar=True)
    plano = _plano([["ZZEA", "IIPP", "IIII"], ["IIEI", "IIPI", "IIII"]],
        puertas=((0, 0, 0),), ventanas=((0, 2, 0), (3, 2, 0), (0, 0, 1), (3, 0, 1)))
    _con_casa(p, "par_pb_ensanche", plano=plano, edificio="bloque")
    pr = _terminar_con_empresa(p, "par_pb_ensanche")
    h = pr["hecho"]
    h.update(rentas=0., rentas_n=0, rentas_dia=p.dia, seguro=True)
    tasa = sum(CO.AJ("renta_piso_casilla") * len(piso["celdas"]) * CO.f_precios(p)
        for piso in CO.pisos(pr))
    tasa *= 1 if h.get("uso_ok") else CO.AJ("sin_certificado_ingresos_pct") / 100
    tasa *= max(0., 1 - CO.AJ("averia_ingresos_pct") * len(h["averias"]) / 100)
    seguro, dinero, fecha = CO.cuota_seguro(p, pr), p.j.dinero, p.dia
    monkeypatch.setattr(P, "random", NADA)
    pasado(p)
    otro = p.j.dinero
    tiempo(p, 7 * 1440)
    assert p.j.dinero == otro
    ir(p, "casa_abuela")
    h = CO.proyecto(p, "par_pb_ensanche")["hecho"]
    assert p.dia == fecha and h["rentas"] == 0 and h["seguro"]
    assert p.j.dinero == dinero + round(7 * tasa) - 7 * seguro
    despues = copy.deepcopy((h, p.j.dinero))
    P.volver(p)
    assert (h, p.j.dinero) == despues


def test_reintento_pendiente_actualiza_salida_sin_cobrar_tiempo_del_origen(robot):
    from juego import viajes_temporales as VT
    p = base(robot)
    pasado(p)
    ir(p, "casa_abuela")
    l = negocio(p)
    p.j.propiedades.append(l.id)
    p.hon_emp(l)
    dinero = p.j.dinero
    linea = V.actual(p)
    viaje = VT.preparar(p, linea, V.PRESENTE, V.PASADO)
    p.sis.patrimonio_epocas.preparar(viaje)
    tiempo(p, 1440)
    assert p.j.dinero == dinero
    # No se ha abandonado todavía el presente: el segundo intento parte ahora.
    p.sis.patrimonio_epocas.preparar(viaje)
    assert P.estado(p)["salidas"][C.cuerpo(p)["id"]]["minutos"] == RE.transcurrido(p)
    pasado(p)
    antes, tasa = p.j.dinero, PE.ingreso_diario(p, p.lugares[l.id])
    tiempo(p, 1440)
    assert p.j.dinero == antes + tasa
    regresar_con_negocio(p, l.id, dinero)


def test_casa_pagada_usa_tiempo_real_incluso_con_marmota_y_no_solo_fecha(robot, monkeypatch):
    from pruebas.test_182_trucos import _poner
    p = base(robot)
    s = pasado(p)
    p.j.dinero = 20000
    monkeypatch.setitem(AJ.n, "dias_obra", 2)
    assert F.construir(s)
    resto = p.j.dinero
    p.dia += 100
    F.actualizar(s)
    assert not F.datos(s)["obra"]["terminada"]
    p.cfg["permitir_trucos"] = True
    _poner(p, "dia_marmota")
    fecha = p.dia
    p.pasar_horas(48)
    F.actualizar(s)
    assert p.dia == fecha and F.datos(s)["obra"]["terminada"]
    assert p.j.dinero == resto and p.j.propiedades.count("pb1929_casa_familiar") == 1


@pytest.mark.parametrize("cargar", [False, True])
def test_cambiar_pausa_sigue_y_volver_no_cobra_ausencia_antigua(robot, cargar, monkeypatch):
    p = base(robot)
    l = negocio(p)
    p.j.propiedades.append(l.id)
    p.hon_emp(l)
    inicial = p.j.dinero
    pasado(p)
    tiempo(p, 1440)
    p.cfg["epoca_presente"] = "sigue"
    liquidado = regresar_con_negocio(p, l.id, inicial)
    # Este día ya cobra por la contabilidad nativa del presente.
    assert p.j.dinero == liquidado
    dia = p.dia
    pagos = []
    original = p.repartir_ingresos_negocios

    def registrar(total):
        antes = p.j.dinero
        tasa = PE.ingreso_diario(p, p.lugares[l.id])
        resultado = original(total)
        pagos.append((total, tasa, p.j.dinero - antes))
        return resultado

    p.j.cobro_negocios = "mano"
    with monkeypatch.context() as cambios:
        cambios.setattr(p, "repartir_ingresos_negocios", registrar)
        p.pasar_horas(24)
    assert p.dia == dia + 1, (dia, p.dia, p.j.trucos)
    assert len(pagos) == 1, (pagos, p.j.propiedades)
    total, tasa, abono = pagos[0]
    assert tasa > 0 and total == tasa == abono, (pagos, p.j.propiedades, l.id)
    pagado = p.j.dinero
    pasado(p)
    p.cfg["epoca_presente"] = "pausa"
    if cargar:
        p.app.empezar_partida(copy.deepcopy(p.a_dict()))
        p = robot.p
    segundo = regresar_con_negocio(p, l.id, pagado)
    pasado(p)
    saldo = p.j.dinero
    # Al reanudar la pausa, «tiempo» actualiza la clientela y las ventas del turno.
    # El importe de ese día se liquida después, al recibir «pasar_horas».
    p.eventos.emitir("tiempo", minutos=1440, dt=0.)
    assert p.j.dinero == saldo
    tasa = PE.ingreso_diario(p, p.lugares[l.id])
    assert tasa > 0
    p.eventos.emitir("pasar_horas", horas=24, dormir=False)
    assert p.j.dinero == saldo + tasa
    p.eventos.emitir("pasar_horas", horas=24, dormir=False)
    assert p.j.dinero == saldo + tasa
    regresar_con_negocio(p, l.id, segundo)


def test_nomina_no_se_repite_al_cambiar_dominio_de_reloj(robot):
    p = base(robot)
    l = negocio(p)
    assert PE.comprar(p, l)
    puesto = p.j.empresa[l.id]["antiguo_propietario"]
    salario = PC.sueldo(p, l)
    tiempo(p, 2880)
    p.dia += 2
    PC.dia(p)
    assert puesto["cobrado"] == 2 * salario
    p.cfg["epoca_presente"] = "sigue"
    PC.dia(p)
    assert puesto["cobrado"] == 2 * salario
    tiempo(p, 1440)
    p.dia += 1
    PC.dia(p)
    assert puesto["cobrado"] == 3 * salario
    p.cfg["epoca_presente"] = "pausa"
    PC.dia(p)
    assert puesto["cobrado"] == 3 * salario
    tiempo(p, 1440)
    PC.dia(p)
    assert puesto["cobrado"] == 4 * salario
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = robot.p
    PC.dia(q)
    assert q.j.empresa[l.id]["antiguo_propietario"]["cobrado"] == 4 * salario


def test_primer_intervalo_despues_del_cambio_no_se_pierde(robot, monkeypatch):
    p = base(robot)
    pasado(p)
    l = negocio(p)
    p.j.dinero = PE.precio(p, l) + 100
    assert PE.comprar(p, l)
    monkeypatch.setattr(P, "_negocio", lambda juego, lugar: 1000 if lugar.id == l.id else 0)
    dinero = p.j.dinero
    tiempo(p, 720)
    p.cfg["epoca_presente"] = "sigue"
    tiempo(p, 720)
    antes = RE.transcurrido(p)
    p.cfg["epoca_presente"] = "pausa"
    tiempo(p, 1440)
    assert p.j.dinero == dinero + 1000
    marca = RE.politica(p)
    assert marca["total"] == antes
    marca["epocas"]["1929"] = -100
    assert RE.politica(p)["epocas"]["1929"] >= 0
    P.dia(p)
    assert p.j.dinero == dinero + 1000
