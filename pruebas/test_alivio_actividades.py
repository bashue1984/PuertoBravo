"""Alivio por éxitos reales; recibos de cuerpo, sustancias y daños posteriores."""
import copy
import json

import pytest

from juego import ciclo_vida as C, estres_personas as EP, mente as MN, menus_adultos
from juego import salud_social as SS
from pruebas.test_estres_personas import preparar, npc
from pruebas.test_182_trucos import _poner
from pruebas.test_sustancias_arquetipos import _activar


def base(robot):
    p = preparar(robot)
    _activar(robot)
    p.app.pila[:] = [p]
    p.cfg["muerte_permanente"] = False
    p.j.dinero = 1000
    C.cuerpo(p)["edad_dias"] = 30 * C.ANIO
    p.mv()["estres"] = 80.
    return p


def test_recibo_una_vez_misma_cantidad_terapia_sin_curacion(robot, monkeypatch):
    p = base(robot)
    monkeypatch.setitem(MN.AJE.n, "terapia_alivio", 23)
    d = p.mv()
    d["secuelas"] = {"temblor": p.dia + 2, "insomnio": p.dia + 3}
    d["habitos"] = {"copa": p.dia}
    p.j.efectos = [{"id": "alcohol", "t": 20, "total": 40}]
    p.j.adiccion = {"alcohol": 50}
    p.j.salud = 71
    antes = copy.deepcopy((d, p.j.efectos, p.j.adiccion, p.j.salud, p.j.animo))
    r = EP.preparar_alivio(p)
    assert r is not None and p.mv()["estres"] == 80
    assert EP.aliviar_actividad(p, r) == 23
    assert p.mv()["estres"] == 57
    assert EP.aliviar_actividad(p, r) == 0 and p.mv()["estres"] == 57
    esperado = antes[0]
    esperado["estres"] = 57
    assert p.mv() == esperado
    assert (p.j.efectos, p.j.adiccion, p.j.salud, p.j.animo) == antes[1:]


@pytest.mark.parametrize("nivel", [0., 5., 40., 80.])
def test_alivio_no_exige_un_minimo_y_no_es_negativo(robot, nivel):
    p = base(robot)
    p.mv()["estres"] = nivel
    assert EP.aliviar_actividad(p, EP.preparar_alivio(p)) == min(nivel, MN.AJE("terapia_alivio"))
    assert p.mv()["estres"] == max(0, nivel - MN.AJE("terapia_alivio"))


@pytest.mark.parametrize("truco", ["estres_seguro", "sin_estres_salud", "sin_estres_peligro", "sin_estres_delitos"])
def test_interruptores_propios_no_impiden_alivio_ni_protegen_a_npc(robot, truco):
    p = base(robot)
    _poner(p, truco)
    q = npc(p)
    EP.estado(p, q)["estres"] = 80
    assert EP.aliviar_actividad(p, EP.preparar_alivio(p)) == MN.AJE("terapia_alivio")
    assert EP.aliviar_actividad(p, EP.preparar_alivio(p, q)) == MN.AJE("terapia_alivio")
    EP.sumar_npc(p, q, 5)
    assert EP.estado(p, q)["estres"] == pytest.approx(80 - MN.AJE("terapia_alivio") + 5 * p.mv_factor_estres())


@pytest.mark.parametrize("forma", ["actor", "cuerpo", "registro"])
def test_npc_canonico_no_alivia_al_jugador_y_se_guarda(robot, forma):
    p = base(robot)
    q = npc(p)
    c = C.cuerpo(p, q)
    EP.estado(p, q)["estres"] = 80
    if forma == "registro":
        r = {"id": "prueba", "nombre": q.nombre, "cuerpo": c}
        C.estado(p)["familia"]["prueba"] = r
    else:
        r = q if forma == "actor" else c
    recibo = EP.preparar_alivio(p, r)
    assert recibo is not None
    assert EP.aliviar_actividad(p, recibo) == MN.AJE("terapia_alivio")
    assert EP.estado(p, q)["estres"] == 80 - MN.AJE("terapia_alivio")
    assert p.mv()["estres"] == 80
    from juego import necesidades_npc as N
    guardado = json.loads(json.dumps(N.guardar_persona(q)))
    assert guardado["ciclo_vida"]["estres_social"]["estres"] == 80 - MN.AJE("terapia_alivio")


@pytest.mark.parametrize("cambio", ["cuerpo", "cargar", "otra_partida", "npc_muerto", "npc_fuera", "copia"])
def test_recibo_rechaza_contextos_obsoletos(robot, cambio):
    p = base(robot)
    q = npc(p)
    EP.estado(p, q)["estres"] = 80
    objetivo = q if cambio.startswith("npc") or cambio == "copia" else None
    if cambio == "copia":
        assert EP.preparar_alivio(p, copy.deepcopy(C.cuerpo(p, q))) is None
        return
    r = EP.preparar_alivio(p, objetivo)
    assert r is not None
    if cambio == "cuerpo":
        assert p.sis.espiritu.renacer_hospital()
        p.mv()["estres"] = 80
    elif cambio == "cargar":
        p.cargar_dict(json.loads(json.dumps(p.a_dict())))
        p.mv()["estres"] = 80
    elif cambio == "otra_partida":
        p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
        nuevo = p.app.partida
        assert nuevo is not p
        nuevo.mv()["estres"] = 80
    elif cambio == "npc_muerto":
        q.muerto = True
        C.cuerpo(p, q)["muerto"] = True
    else:
        p.personas.remove(q)
    assert EP.aliviar_actividad(p, r) == 0
    assert p.mv()["estres"] == 80


def test_espiritu_poderoso_si_observador_no(robot):
    p = base(robot)
    _poner(p, "envejecimiento_espiritual")
    assert p.sis.espiritu.entrar("muerte")
    p.mv()["estres"] = 80
    assert EP.preparar_alivio(p) is None
    _poner(p, "espiritu_poderes")
    assert EP.aliviar_actividad(p, EP.preparar_alivio(p)) == MN.AJE("terapia_alivio")


@pytest.mark.parametrize("red", ["servidor", "enlace"])
def test_red_no_modifica_estres(robot, red):
    p = base(robot)
    r = EP.preparar_alivio(p)
    if red == "servidor":
        p.en_servidor = True
    else:
        p.app.enlace = object()
    assert EP.preparar_alivio(p) is None
    assert EP.aliviar_actividad(p, r) == 0 and p.mv()["estres"] == 80


@pytest.mark.parametrize("sonido", ["tomar_copa", "cita", "lugar_gimnasio", "pareja", "organo", "pez_pica"])
def test_sonido_y_apertura_no_son_consumo_ni_interaccion(robot, sonido):
    p = base(robot)
    p.mv_al_sonar(sonido)
    assert p.mv()["estres"] == 80
    menus_adultos.menu_sustancias(p)
    assert p.mv()["estres"] == 80
    p.app.cerrar(p.app.pila[-1])
    assert p.mv()["estres"] == 80


def test_cada_sustancia_consume_una_dosis_y_alivia_exactamente_una_sesion(robot):
    p = base(robot)
    sustancias = p.dato_adulto("sustancias")
    assert sustancias and any(s["id"] == "alcohol" for s in sustancias)
    for s in sustancias:
        ident = s["id"]
        p.j.efectos = []
        p.j.sustancias[ident] = 1
        p.mv()["estres"] = 80
        contador = p.j.stats.get("consumos", 0)
        adiccion = p.j.adiccion.get(ident, 0)
        p.consumir(ident)
        assert p.j.sustancias[ident] == 0, ident
        assert p.j.stats["consumos"] == contador + 1, ident
        assert p.mv()["estres"] == max(0, 80 - MN.AJE("terapia_alivio")), ident
        assert p.j.adiccion[ident] == min(100, adiccion + s.get("adiccion", 0)), ident
        assert p.j.ultima_dosis[ident] == p.dia, ident
        assert any(e["id"] == ident and e["fase"] == "subida" for e in p.j.efectos), ident
        p.mv()["estres"] = 80
        p.consumir(ident)
        assert p.j.stats["consumos"] == contador + 1 and p.mv()["estres"] == 80, ident
    p.consumir("sustancia_inexistente")
    assert p.mv()["estres"] == 80


def test_bajon_abstinencia_y_estres_posterior_siguen(robot):
    p = base(robot)
    p.j.sustancias["polvo"] = 6
    for _ in range(6):
        p.j.efectos = []
        p.consumir("polvo")
    assert p.j.adiccion["polvo"] >= 40
    p.j.efectos = []
    p.dia += 2
    assert p._abstinencia() and p.mod_dano() > 1
    animo = p.j.animo
    p.dia_adultos()
    assert p.j.animo < animo
    p.mv()["estres"] = 10
    p.mv_al_sonar("factura")
    assert p.mv()["estres"] > 10
    p.j.sustancias["pastillas"] = 1
    p.consumir("pastillas")
    p.actualizar_adultos(p.sustancia("pastillas")["duracion"] + 1)
    assert any(e["id"] == "pastillas" and e.get("bajon") for e in p.j.efectos)


def test_sobredosis_mantiene_dano_coste_y_tiempo(robot):
    p = base(robot)
    p.j.sustancias["polvo"] = 5
    p.mv()["estres"] = 80
    dinero, reloj = p.j.dinero, p.dia * 1440 + p.reloj
    for _ in range(int(p.sustancia("polvo")["sobredosis"])):
        p.consumir("polvo")
    assert p.j.stats["sobredosis"] == 1 and p.j.salud < p.j.salud_max
    assert p.j.dinero < dinero and p.dia * 1440 + p.reloj >= reloj + 12 * 60
    assert not p.j.efectos


@pytest.mark.parametrize("jugador", [True, False])
def test_tabaco_pagado_alivia_y_conserva_exposicion_y_cartera(robot, jugador):
    p = base(robot)
    q = None if jugador else npc(p)
    if q is not None:
        q.dinero = 100
        from juego import trucos_robo
        bolsillo = trucos_robo._bolsillo(p, q)
        bolsillo["dinero"] = 100
        C.cuerpo(p, q)["edad_dias"] = 30 * C.ANIO
        EP.estado(p, q)["estres"] = 80
    precio = SS.AJ.entero("tabaco_precio")
    dinero = p.j.dinero if jugador else bolsillo["dinero"]
    previo = p.sis.salud_social.estado(q)["tabaco"]
    assert p.sis.salud_social.fumar(q)
    assert p.sis.salud_social.estado(q)["tabaco"] == previo + 1
    assert (p.j.dinero if jugador else bolsillo["dinero"]) == dinero - precio
    assert (p.mv() if jugador else EP.estado(p, q))["estres"] == 80 - MN.AJE("terapia_alivio")
    if not jugador:
        assert p.mv()["estres"] == 80


def test_tabaco_sin_dinero_o_menor_no_da_alivio(robot):
    p = base(robot)
    p.j.dinero = p.j.banco = 0
    previo = p.sis.salud_social.estado()["tabaco"]
    assert not p.sis.salud_social.fumar()
    p.j.dinero = 100
    C.cuerpo(p)["edad_dias"] = 17 * C.ANIO
    assert not p.sis.salud_social.fumar()
    assert p.sis.salud_social.estado()["tabaco"] == previo and p.mv()["estres"] == 80


def test_movimiento_continuo_particion_guardado_y_ritmo_propio(robot):
    p = base(robot)
    p.nadando = True
    p.cfg["duracion_dia"] = "normal"
    ritmo = p.ritmo_reloj()
    segundos = MN.AJE("terapia_horas") * 60 / ritmo
    for _ in range(4):
        EP.aliviar_continuo(p, segundos / 8)
    medio = p.mv()["estres"]
    assert medio == pytest.approx(80 - MN.AJE("terapia_alivio") / 2)
    guardado = json.loads(json.dumps(p.a_dict()))
    p.cargar_dict(guardado)
    p.nadando = True
    assert p.mv()["estres"] == medio
    EP.aliviar_continuo(p, segundos / 2)
    assert p.mv()["estres"] == pytest.approx(80 - MN.AJE("terapia_alivio"))
    recibo = C.cuerpo(p)["alivio_actividad"]["nadar"]
    assert recibo["minutos"] == pytest.approx(MN.AJE("terapia_horas") * 60)
    assert recibo["alivio"] == pytest.approx(MN.AJE("terapia_alivio"))


@pytest.mark.parametrize("segundos", [0, -1, True, float("nan"), float("inf"), "2"])
def test_continuo_invalido_no_crea_recompensa(robot, segundos):
    p = base(robot)
    p.nadando = True
    assert EP.aliviar_continuo(p, segundos) == 0
    assert p.mv()["estres"] == 80 and "alivio_actividad" not in C.cuerpo(p)


def test_continuo_rechaza_tierra_vehiculo_y_cambio_de_cuerpo(robot, monkeypatch):
    p = base(robot)
    p.nadando = False
    assert EP.aliviar_continuo(p, 60) == 0
    p.nadando = True
    v = p.crear_vehiculo("sedan", *p.pos(), 0, None)
    p.j.veh = v
    assert EP.aliviar_continuo(p, 60) == 0
    p.j.veh = None
    viejo = C.cuerpo(p)
    def cambiar():
        assert p.sis.espiritu.renacer_hospital()
        return .5
    monkeypatch.setattr(p, "ritmo_reloj", cambiar)
    assert EP.aliviar_continuo(p, 60) == 0
    assert "alivio_actividad" not in viejo and "alivio_actividad" not in C.cuerpo(p)


def test_fumador_npc_autonomo_paga_una_vez_por_dia_y_no_cura_enfermedad(robot):
    p = base(robot)
    p.cfg["vida_realista"] = True
    q = npc(p)
    from juego import trucos_robo
    bolsillo = trucos_robo._bolsillo(p, q)
    bolsillo["dinero"] = q.dinero = 100
    C.cuerpo(p, q)["edad_dias"] = 40 * C.ANIO
    s = p.sis.salud_social.estado(q)
    s["fuma"] = True
    assert p.sis.salud_social.enfermar("asma", q)
    p.dia += 1
    EP.estado(p, q)["estres"] = 80
    p.sis.salud_social._al_dia(p.dia)
    assert s["tabaco"] == 1
    assert bolsillo["dinero"] == 100 - SS.AJ.entero("tabaco_precio")
    dolor = MN._sucesos()["dolor"] * p.mv_factor_estres()
    assert dolor > 0
    assert EP.estado(p, q)["estres"] == pytest.approx(80 - MN.AJE("terapia_alivio") + dolor)
    assert "asma" in s["afecciones"] and s["afecciones"]["asma"]["dias"] > 0
    p.sis.salud_social._al_dia(p.dia)
    assert s["tabaco"] == 1 and bolsillo["dinero"] == 100 - SS.AJ.entero("tabaco_precio")


def test_registro_muerto_no_se_alivia_con_cuerpo_desfasado(robot):
    p = base(robot)
    q = npc(p)
    c = C.cuerpo(p, q)
    r = {"id": "prueba", "nombre": q.nombre, "cuerpo": c}
    C.estado(p)["familia"]["prueba"] = r
    EP.estado(p, q)["estres"] = 80
    recibo = EP.preparar_alivio(p, r)
    assert recibo is not None
    r["muerto"] = True
    assert EP.preparar_alivio(p, r) is None
    assert EP.aliviar_actividad(p, recibo) == 0
    assert c["estres_social"]["estres"] == 80
