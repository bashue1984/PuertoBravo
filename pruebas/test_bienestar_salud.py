"""Cuerpos y cuentas reales: atención, enfermedad, desempleo y terapias nativas."""
import copy
import json
import math

import pygame
import pytest

from juego import ciclo_vida as C, familia_cuidados as F, menus_honrado, menus_iglesia
from juego import menus_mente_vida, mundo as M, salud_social as S, bienestar as B, terapia as T
from juego.entidades import Jugador
from juego.menus import Menu, Opcion
from pruebas.test_necesidades_npc import _base, _persona
from pruebas.test_182_trucos import _poner
from pruebas.test_herencia_personaje import hijo, elegir


def preparar(robot):
    p = _base(robot)
    p.app.pila[:] = [p]
    p.datos = copy.deepcopy(p.datos)
    p.cfg["permitir_trucos"] = False
    p.cfg["estres"] = "fuerte"
    p.cfg["muerte_permanente"] = False
    p.cfg["impuestos_facturas"] = False
    p.cfg["brotes_ficticios"] = p.cfg["brotes_delictivos"] = False
    p.j.estrellas = p.j.puntos_busqueda = 0
    p.j.dinero, p.j.banco = 500, 0
    p.trabajo, p.mision = None, None
    C.cuerpo(p)["edad_dias"] = 30 * C.ANIO
    p.sis.bienestar.estado()
    return p


def poner_lugar(p, tipo):
    from juego import iglesias
    l = next(l for l in p.mundo.lugares.values() if (iglesias.templo(l) is not None if tipo == "iglesia" else l.tipo == tipo))
    p.j.x, p.j.y = l.x, l.y
    p.j.veh = None
    p.reloj = 12 * 60
    return l


def fecha(p, n=1):
    p.dia += n
    p.eventos.emitir("dia_nuevo", dia=p.dia)


def test_reserva_finita_y_dos_viajes_reales_por_fecha(robot):
    p = preparar(robot)
    C.cuerpo(p)["edad_dias"] = 70 * C.ANIO
    s = p.sis.bienestar
    s.estado()["saldo"] = 25
    assert s.financiar("transporte_mayor", 10)
    assert s.financiar("transporte_mayor", 10)
    assert not s.financiar("transporte_mayor", 1)
    assert not s.financiar("comida_mayor", 6)
    assert s.estado()["saldo"] == 5 and s.estado()["gastado"] == 20
    assert s.financiar("comida_mayor", 5)
    assert s.estado()["saldo"] == 0 and s.estado()["gastado"] == 25
    s.recibir_impuestos(30)
    p.dia += 1
    assert s.financiar("transporte_mayor", 10)
    assert s.estado()["saldo"] == 20 and s.estado()["recaudado"] == 30


@pytest.mark.parametrize("coste", [-1, True, float("inf"), float("nan"), "3"])
def test_servicio_rechaza_costes_sin_tocar_la_caja(robot, coste):
    p = preparar(robot)
    s = p.sis.bienestar
    antes = copy.deepcopy(s.estado())
    assert not s.financiar("consulta", coste)
    assert s.estado() == antes


def test_capacidad_identidad_edad_y_recibos_futuros(robot):
    p = preparar(robot)
    s = p.sis.bienestar
    assert not s.financiar("comida_mayor", 5)
    q = _persona(p)
    C.cuerpo(p, q)["edad_dias"] = 70 * C.ANIO
    assert s.financiar("comida_mayor", 5, C.cuerpo(p, q))
    assert not s.financiar("comida_mayor", 5, q)
    p.dia -= 1
    assert not s.financiar("comida_mayor", 5, q)
    C.cuerpo(p, q)["muerto"] = True
    assert not s.financiar("consulta", 5, q)


def test_paro_solo_oficina_y_dia_real_sin_duplicar_ni_trabajo(robot):
    p = preparar(robot)
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "empleo")
    s = p.sis.bienestar
    p.j.x, p.j.y = l.x + 100, l.y + 100
    assert not s.inscribir_paro(l)
    p.j.x, p.j.y = l.x, l.y
    assert s.inscribir_paro(l) and not s.inscribir_paro(l)
    dinero, caja = p.j.dinero, s.estado()["saldo"]
    fecha(p)
    assert p.j.dinero + p.j.banco == dinero + B.AJ.entero("paro_diario")
    assert s.estado()["saldo"] == caja - B.AJ.entero("paro_diario")
    cuentas = copy.deepcopy(s.estado())
    p.eventos.emitir("dia_nuevo", dia=p.dia)
    assert s.estado() == cuentas
    p.j.contrato = {"id": "trabajo"}
    fecha(p)
    assert not s._persona()[1]["paro"] and s.estado()["saldo"] == caja - B.AJ.entero("paro_diario")


def test_menu_empleo_cubierto_y_otro_cuerpo_no_inscriben(robot):
    p = preparar(robot)
    l = poner_lugar(p, "empleo")
    menus_honrado.menu_empleos(p, l)
    m = p.app.pila[-1]
    op = next(o for o in m.opciones if o.texto == "Solicitar ayuda de desempleo")
    encima = Menu(p.app, "Otra pantalla", [Opcion("Nada")])
    p.app.abrir(encima)
    op.accion()
    assert not p.sis.bienestar._persona()[1]["paro"]
    p.app.cerrar(encima)
    op.accion()
    assert p.sis.bienestar._persona()[1]["paro"]
    assert p.sis.espiritu.renacer_hospital()
    op.accion()
    assert not p.sis.bienestar._persona()[1]["paro"]


def test_npc_desempleado_camino_oficina_paga_y_trabajador_aporta_impuesto(robot):
    p = preparar(robot)
    l = poner_lugar(p, "empleo")
    q = _persona(p, lugar=l, dinero=10)
    C.cuerpo(p, q)["edad_dias"] = 30 * C.ANIO
    q.hambre = q.sed = q.sueno = q.suciedad = 0
    p.sis.bienestar._al_tiempo(1, dt=1)
    assert p.sis.bienestar._persona(q)[1]["paro"]
    trabajador = _persona(p, tipo="medico", lugar=l, dinero=100)
    C.cuerpo(p, trabajador)
    # La prestación y la cuota se miden sin una compra aleatoria de tabaco ese día.
    for persona in (q, trabajador):
        p.sis.salud_social.estado(persona)["fuma"] = False
    antes = p.sis.bienestar.estado()["saldo"]
    fecha(p)
    assert q.tr_bolsillo["dinero"] == 10 + B.AJ.entero("paro_diario")
    assert trabajador.tr_bolsillo["dinero"] == 100 - B.AJ.entero("impuesto_npc")
    assert p.sis.bienestar.estado()["saldo"] == antes + B.AJ.entero("impuesto_npc") - B.AJ.entero("paro_diario")
    q.tr_bolsillo["dinero"] = 2000
    fecha(p)
    assert not p.sis.bienestar._persona(q)[1]["paro"]


def test_impuestos_nativos_no_convierten_facturas_en_fondos_publicos(robot):
    p = preparar(robot)
    p.cfg["impuestos_facturas"] = True
    p.j.propiedades.append("casa_abuela")
    p.j.dinero = 100000
    p.hon()["caja"] = 10000
    p.hon()["cobro"] = p.dia
    partes = p.hon_cobro_detalle()
    impuestos = sum(n for c, n in partes if c in ("contribución de tus viviendas", "impuesto de tus negocios"))
    assert impuestos > 0 and sum(n for _, n in partes) > impuestos
    antes = p.sis.bienestar.estado()["saldo"]
    p._hon_dia_cobro()
    assert p.sis.bienestar.estado()["saldo"] == antes + impuestos


def test_salud_artritis_afecta_cuerpo_y_tratamiento_consume_fondos(robot):
    p = preparar(robot)
    s = p.sis.salud_social
    assert s.enfermar("artritis")
    assert s.movilidad() == .6 and s.limitacion()
    s.estado()["afecciones"]["artritis"]["severidad"] = 90
    assert not s.puede_combatir()
    antes = p.sis.bienestar.estado()["saldo"]
    p.j.x = p.j.y = -1000
    assert not s.tratar()
    l = poner_lugar(p, "hospital")
    ident = C.cuerpo(p)["id"]
    p.j.salud = 30
    p.j.heridas.sangra, p.j.heridas.zonas = 10, {"pierna": 1}
    assert p.sis.salud.enfermar("gripe")
    assert s.tratar()
    assert s.movilidad() == .9 and s.puede_combatir()
    assert p.j.salud == p.j.salud_max and not p.j.heridas.zonas and not p.j.heridas.sangra
    assert not p.sis.salud.actual() and C.cuerpo(p)["id"] == ident
    assert p.sis.bienestar.estado()["saldo"] == antes - S.AJ.entero("tratamiento_precio")
    assert not s.tratar()


@pytest.mark.parametrize("truco", ["inmortal", "inmunidad_enfermedades"])
def test_inmunidad_solo_jugador_y_cronica_186_limpia(robot, truco):
    p = preparar(robot)
    p.cfg["permitir_trucos"] = True
    q = _persona(p)
    s = p.sis.salud_social
    assert s.enfermar("neumonia") and s.enfermar("neumonia", q)
    p.j.vida_mas.cronica, p.j.vida_mas.diagnosticada = "asma", True
    _poner(p, truco)
    fecha(p)
    assert not s.afecciones() and not p.j.vida_mas.cronica
    assert s.afecciones(q) and not s.enfermar("artritis")
    assert s.enfermar("artritis", q)


def test_hospital_cura_genetica_y_no_pasa_heridas_del_difunto(robot):
    p = preparar(robot)
    r = hijo(p)
    s = p.sis.salud_social
    assert s.enfermar("asma", r)
    s.estado(r)["afecciones"]["asma"]["hereditaria"] = True
    p.j.heridas.sangra, p.j.heridas.zonas = 30, {"pierna": 1}
    p.j.vida_mas.cronica = "tension"
    p.j.salud = 0
    p.morir()
    elegir(robot, "Continuar como Elena")
    robot.saltar_dialogos()
    assert p.j.nombre == "Elena" and "asma" in s.afecciones()
    assert not p.j.heridas.zonas and not p.j.vida_mas.cronica
    poner_lugar(p, "hospital")
    assert s.tratar()
    assert not s.afecciones() and "asma" in s.estado()["curadas"]


def test_fumar_consume_dinero_exposicion_y_no_es_para_menores(robot):
    p = preparar(robot)
    s = p.sis.salud_social
    dinero = p.j.dinero
    assert s.fumar()
    assert p.j.dinero == dinero - S.AJ.entero("tabaco_precio") and s.estado()["tabaco"] == 1
    C.cuerpo(p)["edad_dias"] = 17 * C.ANIO
    assert not s.fumar() and s.estado()["tabaco"] == 1
    q = _persona(p, dinero=50)
    C.cuerpo(p, q)["edad_dias"] = 25 * C.ANIO
    assert s.fumar(q) and q.tr_bolsillo["dinero"] == 50 - S.AJ.entero("tabaco_precio")


def test_enfermedad_npc_grave_tiene_agonia_nativa_y_cura_antes_de_morir(robot):
    p = preparar(robot)
    l = poner_lugar(p, "hospital")
    q = _persona(p, lugar=l)
    q.x += 40
    s = p.sis.salud_social
    assert s.enfermar("neumonia", q)
    a = s.estado(q)["afecciones"]["neumonia"]
    a["dias"] = 21
    fecha(p)
    c = C.cuerpo(p, q)
    assert c["agonia"]["causa"] == "enfermedad" and not c["enfermedad"]["causa_jugador"]
    q.x, q.y = l.x, l.y
    assert s.tratar(q) and not c.get("agonia") and not c.get("enfermedad")


def test_guardado_conserva_caja_condiciones_y_recibos_sin_repetir_pago(robot):
    p = preparar(robot)
    l = poner_lugar(p, "empleo")
    assert p.sis.bienestar.inscribir_paro(l)
    assert p.sis.salud_social.enfermar("artritis")
    fecha(p)
    saved = json.loads(json.dumps(p.a_dict()))
    expected = copy.deepcopy(p.sis.bienestar.estado())
    body = copy.deepcopy(C.cuerpo(p))
    robot.app.empezar_partida(saved)
    n = robot.p
    assert n.sis.bienestar.estado() == expected
    assert C.cuerpo(n)["bienestar"] == body["bienestar"]
    assert C.cuerpo(n)["salud_social"] == body["salud_social"]
    n.eventos.emitir("dia_nuevo", dia=n.dia)
    assert n.sis.bienestar.estado() == expected


def test_terapia_clinica_religion_telefono_mismo_alivio_y_cobro(robot):
    p = preparar(robot)
    t = p.sis.terapia
    resultados = []
    for tipo in ("hospital", "iglesia", "telefono"):
        l = poner_lugar(p, "hospital" if tipo == "telefono" else tipo)
        p.mv()["estres"] = 80
        p.mv()["secuelas"] = {"temblor": p.dia + 3, "insomnio": p.dia + 3}
        dinero, reloj = p.j.dinero, p.reloj
        if tipo == "telefono":
            menu = t.menu_telefono()
            ok, frase = t.sesion(telefono=True, permiso=lambda: p.app.pila[-1] is menu)
        else:
            ok, frase = t.sesion(l)
        assert ok and frase and p.reloj > reloj
        assert not p.mv()["secuelas"]
        resultados.append(p.mv()["estres"])
        assert dinero - p.j.dinero == (0 if tipo == "iglesia" else MENTEPRECIO(p))
    assert resultados[0] == resultados[1] == resultados[2]


def MENTEPRECIO(p):
    from juego import mente
    return mente.AJE.entero("terapia_precio")


def test_terapia_callback_cubierto_no_cobra_y_sesion_interrumpida_no_beneficia(robot, monkeypatch):
    p = preparar(robot)
    l = poner_lugar(p, "hospital")
    menu = Menu(p.app, l.nombre, [])
    p.app.abrir(menu)
    op = p.sis.terapia.opcion_lugar(l, menu)
    p.app.abrir(Menu(p.app, "Otra", []))
    antes = p.j.dinero, copy.deepcopy(p.mv())
    op.accion()
    assert (p.j.dinero, p.mv()) == antes
    p.app.cerrar(p.app.pila[-1])
    original = p.pasar_horas
    def salir(horas):
        original(horas / 2)
        p.j.x += 1000
        original(horas / 2)
        p.j.x -= 1000
    monkeypatch.setattr(p, "pasar_horas", salir)
    p.mv()["estres"] = 80
    oyentes = p.eventos.oyentes("tiempo")
    ok, _ = p.sis.terapia.sesion(l)
    assert not ok and p.mv()["afronta"].get("terapia", 0) == 0
    assert p.eventos.oyentes("tiempo") == oyentes


def test_confesion_real_alivia_una_vez_por_fecha(robot):
    p = preparar(robot)
    l = poner_lugar(p, "iglesia")
    from juego import iglesias
    ig = iglesias.templo(l.id)
    assert ig is not None
    p.mv()["estres"] = 80
    c = menus_iglesia.confesion(p, ig, l)
    c.t = 0
    c.actualizar(.01)
    elegir(robot, "Responder:")
    c.t = 0
    c.actualizar(.01)
    elegir(robot, "Contarle las pequeñas cosas")
    c.acabar()
    assert p.mv()["afronta"]["terapia"] == 1
    valor = p.mv()["estres"]
    assert not p.sis.terapia.confesion(l, C.cuerpo(p)["id"])
    assert p.mv()["estres"] == valor


def test_opciones_terapia_no_duplicadas_en_lugar_y_telefono(robot):
    p = preparar(robot)
    l = poner_lugar(p, "hospital")
    menu = Menu(p.app, l.nombre, [])
    menus_mente_vida.opciones_lugar(p, l, menu)
    menus_mente_vida.opciones_lugar(p, l, menu)
    assert sum("Terapia:" in o.texto for o in menu.opciones) == 1
    assert sum(o.texto == "Llamar a una terapeuta" for o in menus_mente_vida.opciones_movil(p)) == 1

def test_enfermedad_severa_bloquea_ataque_nativo_sin_gastar_municion(robot):
    from pruebas.test_182_trucos import _enemigo
    p = preparar(robot)
    q = _enemigo(p, p.j.x + 1, p.j.y, 100)
    p.objetivo = q
    p.j.arma = "punos"
    assert p.sis.salud_social.enfermar("artritis")
    p.sis.salud_social.estado()["afecciones"]["artritis"]["severidad"] = 90
    salud, ataque = q.salud, p.j.t_ataque
    p.atacar()
    assert q.salud == salud and p.j.t_ataque == ataque
    p.sis.salud_social.estado()["afecciones"].clear()
    assert p.sis.salud_social.enfermar("artritis", q)
    p.sis.salud_social.estado(q)["afecciones"]["artritis"]["severidad"] = 90
    vida = p.j.salud
    p.actualizar_personas(1)
    assert p.j.salud == vida and not q.muerto


def test_malformado_no_crea_fondos_ni_rompe_salud(robot):
    p = preparar(robot)
    p.j.comunidad.bienestar = {"v": 1, "saldo": float("inf"), "gastado": -3, "recaudado": "mal"}
    assert p.sis.bienestar.estado()["saldo"] == 0
    assert not p.sis.bienestar.financiar("consulta", 1)
    C.cuerpo(p)["salud_social"] = {"afecciones": {"artritis": None, "ajena": {}}}
    assert p.sis.salud_social.movilidad() == 1

def test_cambio_de_cuerpo_conserva_fondo_no_copia_reclamacion(robot):
    p = preparar(robot)
    l = poner_lugar(p, "empleo")
    assert p.sis.bienestar.inscribir_paro(l)
    p.sis.bienestar.estado()["saldo"] = 123
    ident = C.cuerpo(p)["id"]
    assert p.sis.espiritu.renacer_hospital()
    assert C.cuerpo(p)["id"] != ident
    assert p.sis.bienestar.estado()["saldo"] == 123
    assert not p.sis.bienestar._persona()[1]["paro"]

def test_datos_editor_e_ingles_cubren_salud_y_servicios():
    from pathlib import Path
    from editor import esquema
    from herramientas.i18n.fusionar import problema
    datos = M.cargar_datos(con_mods=False, traducir=False)
    secciones = {fila[0] for fila in esquema.SECCIONES}
    for clave, tipo in (("salud_social", "salud_social"), ("afecciones_sociales", "afeccion_social"),
                         ("bienestar", "bienestar")):
        assert clave in secciones and datos[clave]
        campos = {c["k"] for c in esquema.ESQUEMAS[tipo]["campos"]}
        for d in datos[clave]:
            assert set(d) <= campos
    base = Path(__file__).resolve().parents[1]
    textos = json.loads((base / "data/idiomas/en/mods/bienestar_salud.json").read_text(encoding="utf-8"))["textos"]
    for es, en in textos.items():
        assert not problema(es, en), (es, en)
    assert textos["Llamar a una terapeuta"] == "Call a therapist"
