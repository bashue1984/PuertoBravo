"""Jubilación voluntaria: trabajo probado, paga nativa, calendario y guardado."""
import copy
import json
import random

import pygame
import pytest

from juego import agente, honrado, menus_honrado, pensiones as P, vida
from juego.menus import Menu
from pruebas.test_182_trucos import _partida, _poner


def _base(robot):
    p = _partida(robot, trucos=False, vida_realista=False, impuestos_facturas=False,
                 consecuencias="suave", oficio_policia=True, sin_policia=True)
    p.j.ciudadania = p.j.animo = 100
    p.j.estrellas = p.j.puntos_busqueda = 0
    for t in p.datos.get("titulos", []):
        p.j.titulos[t["id"]] = {"s": int(t["sesiones"]), "ok": p.dia}
    return p


def _contrato(p, ident="hosteleria", maximo=True):
    c = p.hon_empleo(ident)
    assert c and p.hon_firmar(c)
    ct = p.j.contrato
    # Un contrato heredado en el puesto indicado: no inventa trabajo anterior.
    ct["puesto"] = len(c["puestos"]) - (1 if maximo else 2)
    ct.pop("pension_carrera", None)
    ct["caracter"] = "justo"
    return c, ct


def _turno(p, c):
    clave = c["cuenta"][0]
    for _ in range(3 if clave.startswith("oficio:") else 1):
        p.hon_turno(clave)


def _calificar(p, c):
    s = P.situacion(p)
    for _ in range(s["progreso"]["requisito"]):
        _turno(p, c)
    assert P.situacion(p)["lista"]


def _elegir(robot, prefijo):
    m = robot.app.pila[-1]
    assert isinstance(m, Menu)
    m.i = next(i for i, o in enumerate(m.opciones) if o.texto.startswith(prefijo))
    robot.tecla(pygame.K_RETURN)
    return m


def test_reserva_policial_183_multiplia_base_real_una_vez_sin_primas(robot):
    p = _base(robot)
    cada = agente.AJ.entero("ascenso_cada")
    p.j.stats["serv_policia"] = cada * (len(agente.AJ.lista("rangos")) - 1)
    p.j.policia = {"alta": p.dia, "avisos": 0}
    p.trabajo = dict(tipo="policia", hechas=0, ganado=0, aviso=dict(
        tipo="pelea", detenidos=1, abatidos=0, escapados=0, pacifico=True,
        excesos=0, t0=p.t, plazo=120, extra=700, paga_mult=1.75))
    p.trabajo["aviso"]["def"] = {"paga": 123}
    base = int(123 * (1 + agente.AJ("rango_extra") / 100 * p.rango_policia()) * 1.1 * 1.75)
    p._aviso_fin("Aviso resuelto")
    d = P.situacion_servicio(p, "policia")["progreso"]
    assert d["base"] == base and d["muestras"] == 1 and p.trabajo["ganado"] > base


@pytest.mark.parametrize("camilla", [False, True])
def test_entrega_ambulancia_183_conserva_base_pension_y_puerta_nativa(robot, camilla):
    p = _base(robot)
    p.cfg["ambulancia_camilla"] = camilla
    p.j.stats["serv_ambulancia"] = 8 * (len(vida.RANGOS) - 1)
    v = p.crear_vehiculo("ambulancia", *p.pos(), 0, None)
    p._subir(v, False, callar=True)
    h = next(l for l in p.mundo.lugares.values() if l.tipo == "hospital")
    v.x, v.y, v.vel = h.x, h.y, 0
    p.trabajo = dict(tipo="ambulancia", veh=v, hechas=0, ganado=0,
                    fase="llevar", lugar=h, dist=200., limite=20., pedida=False)
    base = int(int(p.precio("paga_ambulancia", 60) + 30) * p.mult_trabajo("ambulancia"))
    if camilla:
        p.trabajo["camilla"] = "lista"
        p.camilla_x()
    else:
        p.actualizar_trabajo(0)
    d = P.situacion_servicio(p, "ambulancia")["progreso"]
    assert d["base"] == base and d["muestras"] == 1
    assert p.trabajo["hechas"] == 1 and p.trabajo["ganado"] > base
    assert p.trabajo["fase"] == "recoger"


def test_jubilacion_captura_trabajo_ultimo_ascenso_no_espera_y_es_voluntaria(robot, monkeypatch):
    p = _base(robot)
    monkeypatch.setattr(honrado.random, "random", lambda: 1.)  # sin incidencias interactivas ajenas
    c, ct = _contrato(p, maximo=False)
    P.firmado(p, c, ct)  # punto conocido de comienzo del penúltimo rango
    for _ in range(5):
        _turno(p, c)
    ct["meritos"] = honrado.AJ.entero("meritos_ascenso")
    p._hon_ascenso(c, ct)
    assert ct["puesto"] == len(c["puestos"]) - 1
    assert ct["pension_carrera"]["requisito"] == 5 and ct["pension_carrera"]["turnos"] == 0
    assert not P.jubilar(p, ct) and not P._libro(p)
    # El paso del tiempo y cobrar una nómina no sustituyen el trabajo.
    antes = copy.deepcopy(ct["pension_carrera"])
    p._hon_nomina(200, buena=True)
    p.pasar_horas(1)
    assert ct["pension_carrera"] == antes
    for _ in range(4):
        _turno(p, c)
    assert not P.jubilar(p, ct)
    _turno(p, c)
    assert P.situacion(p)["lista"] and p.j.contrato is ct and not P._libro(p)
    menus_honrado.menu_contrato(p)
    _elegir(robot, "Jubilación voluntaria")
    _elegir(robot, "No, seguir trabajando")
    assert p.j.contrato is ct and not P._libro(p)
    _elegir(robot, "Jubilación voluntaria")
    _elegir(robot, "Sí, jubilarme")
    assert not p.j.contrato and list(P._libro(p)) == ["contrato:hosteleria"]
    assert any(o.texto.startswith("Pensión de ") for o in robot.app.pila[-1].opciones)
    assert not P.jubilar(p, ct)


@pytest.mark.parametrize("ident", ["hosteleria", "comercio", "industria", "transporte", "emergencias",
                                  "mineria", "campo", "naviera", "museos", "talleres"])
def test_cada_contrato_nativo_migra_maximo_y_pide_turnos_reales(robot, monkeypatch, ident):
    p = _base(robot)
    monkeypatch.setattr(honrado.random, "random", lambda: 1.)
    c, ct = _contrato(p, ident)
    s = P.situacion(p)
    esperado = P._requisito_anterior(p, c, len(c["puestos"]) - 1)
    assert s["progreso"]["turnos"] == 0 and s["progreso"]["requisito"] == esperado
    p.hon_turno("oficio:inexistente")
    assert ct["pension_carrera"]["turnos"] == 0 and not P.jubilar(p, ct)
    _calificar(p, c)
    sueldo = P._sueldo_final(p, c)
    assert P.jubilar(p, ct)
    d = P._libro(p)["contrato:" + ident]
    assert d["sueldo"] == sueldo and d["periodo"] == honrado.AJ.entero("periodo_dias")
    assert not p.j.contrato and d["ultimo_dia"] == p.dia


def test_nomina_final_completa_fracciones_multiples_pensiones_y_carga_real(robot, monkeypatch):
    p = _base(robot)
    monkeypatch.setattr(honrado.random, "random", lambda: 1.)
    for ident in ("hosteleria", "mineria"):
        c, ct = _contrato(p, ident)
        if c.get("mejora_mision"):
            p.completadas.append(c["mejora_mision"])
        _calificar(p, c)
        assert P.jubilar(p, ct)
    libro = copy.deepcopy(P._libro(p))
    assert len(libro) == 2
    total_semana = sum(d["sueldo"] for d in libro.values())
    banco = p.j.banco
    for _ in range(7):
        p.dia += 1
        P.dia(p)
        assert P.dia(p) == 0
    assert p.j.banco == banco + total_semana
    assert all(d["resto"] == 0 for d in P._libro(p).values())
    guardado = json.loads(json.dumps(p.a_dict(), ensure_ascii=False))
    libro = copy.deepcopy(P._libro(p))
    p.app.empezar_partida(guardado)
    p = p.app.partida
    assert P._libro(p) == libro and not p.j.contrato and P.dia(p) == 0
    # Volver a contratarse nunca vuelve a conceder la misma pensión.
    c, ct = _contrato(p)
    _calificar(p, c)
    assert not P.jubilar(p, ct) and len(P._libro(p)) == 2


def test_jornada_real_apunta_base_y_turno_sin_usar_pago_como_ascenso(robot):
    p = _base(robot)
    assert p.hon_firmar(p.hon_empleo("hosteleria"))
    j = next(x for x in p.datos["jornadas"] if x["id"] == "camarero")
    p.j.jornada_dia = -1
    p.jornada(j["id"], j["nombre"], int(j["paga"]), float(j.get("salud", 0)))
    assert p.j.contrato["pension_carrera"]["turnos"] == 1
    assert P._carreras(p)["jornada"]["turnos"] == 1
    assert not P._libro(p)


def test_oficio_promociones_cobro_nativo_excluye_bonos_y_promedia_dias_trabajados(robot):
    p = _base(robot)
    p.trabajo = dict(tipo="taxi", hechas=0, ganado=0)
    # Las 32 entregas nativas atraviesan los cuatro ascensos; cobrar extras no añade servicios.
    for _ in range(8 * (len(vida.RANGOS) - 1)):
        p._cobrar(150, "Entrega", base_pension=60)
    d = P._carreras(p)["taxi"]
    assert d["puesto"] == len(vida.RANGOS) - 1 and d["requisito"] == 8 and d["turnos"] == 0
    base = 0
    for i in range(8):
        if i == 4:
            p.dia += 1
        base += int(60 * p.mult_trabajo("taxi"))
        p._cobrar(150, "Entrega con propina", base_pension=60)
    s = P.situacion_servicio(p, "taxi")
    assert s["lista"] and s["progreso"]["base"] == base and len(s["progreso"]["dias"]) == 2
    p._tr_siguiente_trabajo = dict(tipo="taxi", contexto={}, mapa=p.mundo.id)
    ganado = p.j.dinero
    assert P.jubilar_servicio(p, "taxi", d)
    assert p.trabajo is None and p._tr_siguiente_trabajo is None and p.j.dinero == ganado
    pension = P._libro(p)["oficio:taxi"]
    assert pension["sueldo"] == base and pension["periodo"] == 2
    banco = p.j.banco
    p.dia += 2
    assert P.dia(p) == base and p.j.banco == banco + base
    assert not P.jubilar_servicio(p, "taxi", d)
    # Un trabajo nuevo aceptado después no borra ni duplica la pensión anterior.
    p.trabajo = dict(tipo="taxi", hechas=0, ganado=0)
    p._cobrar(100, "Nueva entrega", base_pension=100)
    assert len(P._libro(p)) == 1 and not P.jubilar_servicio(p, "taxi", d)


def test_policia_real_resuelve_aviso_base_sin_rapidez_ni_extras_y_entrega_placa(robot):
    p = _base(robot)
    cada = agente.AJ.entero("ascenso_cada")
    p.j.stats["serv_policia"] = cada * (len(agente.AJ.lista("rangos")) - 1)
    p.j.policia = {"alta": p.dia, "avisos": 0}
    p.trabajo = dict(tipo="policia", hechas=0, ganado=0, aviso=None)
    total_base = 0
    for _ in range(cada):
        p.trabajo["aviso"] = dict(tipo="pelea", detenidos=1, abatidos=0, escapados=0,
                                  pacifico=True, excesos=0, t0=p.t, plazo=120, extra=700)
        p.trabajo["aviso"]["def"] = {"paga": 123}
        total_base += int(123 * (1 + agente.AJ("rango_extra") / 100 * p.rango_policia()) * 1.1)
        p._aviso_fin("Aviso resuelto")
    s = P.situacion_servicio(p, "policia")
    assert s["lista"] and s["progreso"]["base"] == total_base
    assert p.trabajo["ganado"] > total_base
    assert P.jubilar_servicio(p, "policia", s["progreso"])
    assert not p.j.policia and p.trabajo is None
    assert P._libro(p)["oficio:policia"]["sueldo"] == total_base


def test_jornada_jugada_bono_de_ascenso_no_inventa_turnos_y_propina_no_es_base(robot):
    from juego import dependiente as D
    from pruebas.test_180_locales import _atender_bien
    p = _base(robot)
    p.j.stats["serv_jornada"] = 24
    # Un rango empezado de forma conocida; seis jornadas anteriores reales.
    for _ in range(6):
        p.servicio_hecho("jornada", "trabajador", base_pension=70)
    d = P._carreras(p)["jornada"]
    d["parcial"] = False
    l = p.lug("tienda_centro")
    t = D.Turno(p, l, D.mostrador_de(p, l, empleo=True), rng=random.Random(7))
    while True:
        t.nuevo_cliente()
        if not t.cliente:
            break
        _atender_bien(t)
    assert t.atendidos == t.n and t.nota() >= D.AJ("nota_buena")
    D.terminar(p, t)
    d = P._carreras(p)["jornada"]
    assert p.rango("jornada") == len(vida.RANGOS) - 1
    assert d["requisito"] == 7 and d["turnos"] == 0 and d["muestras"] == 0
    # Otra jornada jugada en el máximo: sueldo real, sin su caja/propinas/extras.
    t = D.Turno(p, l, D.mostrador_de(p, l, empleo=True), rng=random.Random(7))
    while True:
        t.nuevo_cliente()
        if not t.cliente:
            break
        _atender_bien(t)
    base = int(t.mo.get("sueldo", 85) * p.mult_trabajo("jornada") * min(1., t.atendidos / max(1, t.n)))
    D.terminar(p, t)
    assert d["turnos"] == d["muestras"] == 1 and d["base"] == max(0, base - t.falta)


@pytest.mark.parametrize("tipo,oficio", [("tranvia", "tranviario"), ("pasajeros", "maquinista"), ("mercancias", "mercancias")])
def test_retirarse_con_cabina_real_no_finaliza_ruta_ni_cobra_y_cancela_solo_su_continuacion(robot, tipo, oficio):
    from pruebas.test_cheats_ferrocarril import _servicio
    p, c = _servicio(robot, tipo, activo=False)
    p.j.stats["serv_" + oficio] = 8 * (len(vida.RANGOS) - 1)
    for _ in range(8):
        p.servicio_hecho(oficio, oficio, base_pension=50)
    d = P._carreras(p)[oficio]
    modelo = {"tranviario": "ferro_tranvia", "maquinista": "ferro_regional", "mercancias": "ferro_mercancias"}[oficio]
    p._tr_siguiente_trabajo = dict(tipo="ferroviario", contexto={"modelo": modelo})
    dinero, n = p.j.dinero, p.servicios_de(oficio)
    assert P.jubilar_servicio(p, oficio, d)
    assert c.hecho and c not in p.app.pila and p._tr_siguiente_trabajo is None
    assert p.j.dinero == dinero and p.servicios_de(oficio) == n


@pytest.mark.parametrize("tipo", ["tranviario", "mercancias", "maquinista", "mensajeria", "limpieza", "jornada", "oficio_de_mod"])
def test_todos_los_rangos_dinamicos_y_guardado_antiguo_piden_trabajo_nuevo(robot, tipo):
    p = _base(robot)
    p.j.stats["serv_" + tipo] = 8 * (len(vida.RANGOS) - 1) + 400
    for _ in range(8):
        p.servicio_hecho(tipo, tipo)  # un contador antiguo/desconocido no inventa salario
    s = P.situacion_servicio(p, tipo)
    assert s["maximo"] and not s["lista"] and s["progreso"]["base"] == 0
    for _ in range(8):
        p.servicio_hecho(tipo, tipo, base_pension=25)
    s = P.situacion_servicio(p, tipo)
    assert s["lista"] and s["progreso"]["base"] == 200
    assert P.jubilar_servicio(p, tipo, s["progreso"])


def test_retiro_no_cancela_trabajo_de_otra_carrera_ni_acepta_callback_viejo(robot, monkeypatch):
    p = _base(robot)
    monkeypatch.setattr(honrado.random, "random", lambda: 1.)
    c, ct = _contrato(p)
    _calificar(p, c)
    anterior = copy.deepcopy(ct)
    p.trabajo = dict(tipo="taxi", hechas=0, ganado=0)
    trabajo = p.trabajo
    pendiente = dict(tipo="taxi", contexto={})
    p._tr_siguiente_trabajo = pendiente
    assert not P.jubilar(p, anterior)
    assert P.jubilar(p, ct)
    assert p.trabajo is trabajo and p._tr_siguiente_trabajo is pendiente


def test_pensiones_red_y_datos_invalidos_no_inventan_dinero(robot, monkeypatch):
    p = _base(robot)
    monkeypatch.setattr(honrado.random, "random", lambda: 1.)
    c, ct = _contrato(p)
    _calificar(p, c)
    anterior = copy.deepcopy(p.j.honra), copy.deepcopy(ct), p.j.banco
    for atributo, valor in (("en_servidor", True), ("online_activo", lambda: True), ("es_anfitrion", lambda: True)):
        with monkeypatch.context() as m:
            m.setattr(p, atributo, valor)
            P.turno(p, c, ct)
            P.servicio(p, "taxi", "taxista", 999, 4, 4)
            assert not P.jubilar(p, ct) and P.dia(p) == 0 and P.opciones(p, lambda: None) == []
        assert (p.j.honra, ct, p.j.banco) == anterior
    with monkeypatch.context() as m:
        m.setattr(p.app, "enlace", object())
        assert not P.jubilar(p, ct) and P.dia(p) == 0
    assert P.jubilar(p, ct)
    bueno = P._libro(p)["contrato:hosteleria"]
    for n, cambio in enumerate(({"sueldo": float("inf")}, {"periodo": 0}, {"resto": -1}, {"ultimo_dia": "ayer"})):
        P._libro(p)["invalido:" + str(n)] = dict(bueno, **cambio)
    p.dia += 7
    banco = p.j.banco
    assert P.dia(p) == bueno["sueldo"] and p.j.banco == banco + bueno["sueldo"]


def test_calendario_nativo_paga_una_vez_marmota_y_mundo_parado_no_pagan(robot, monkeypatch):
    p = _base(robot)
    monkeypatch.setattr(honrado.random, "random", lambda: 1.)
    c, ct = _contrato(p)
    _calificar(p, c)
    assert P.jubilar(p, ct)
    pension = P._libro(p)["contrato:hosteleria"]
    inicio = copy.deepcopy(pension)
    p.cfg["permitir_trucos"] = True
    _poner(p, "dia_marmota", "velocidad_mundo")
    p.tru()["velocidad"] = 0
    reloj = p.dia, p.reloj
    for _ in range(20):
        p.actualizar(.05)
    assert (p.dia, p.reloj) == reloj and pension == inicio
    p.pasar_horas(48)
    assert p.dia == reloj[0] and pension == inicio
    p.truco_alternar("dia_marmota")
    p.truco_alternar("velocidad_mundo")
    p.pasar_horas(24)
    assert pension["ultimo_dia"] == reloj[0] + 1
    assert pension["cobrado"] == pension["sueldo"] // pension["periodo"]
    cobrado = pension["cobrado"]
    p._cobrar_negocios()
    assert pension["cobrado"] == cobrado
