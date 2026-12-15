"""Rondas reales de leche: mercancía, contabilidad, guardados y acciones capturadas."""
import copy
import json
from pathlib import Path

import pytest

from juego import ciclo_vida as C, herencia_personaje as H, infancia_pertenencias as IP
from juego import menus_reparto_leche as M, menus_lugar
from juego.entidades import Vehiculo
from juego.menus import Menu, Opcion
from pruebas.ayudas import elegir, al_juego
from pruebas.test_171_cocina import _sin_azar
from pruebas.test_menus_comercio_local import _base as base_menu
from pruebas.test_navegacion_interiores import colocar, recargar
from pruebas.test_herencia_personaje import hijo

RAIZ = Path(__file__).resolve().parents[1]
HOGARES = ("piso_centro", "piso_playa", "casa_ronda", "casa_puerto")


def _base(robot, edad=25):
    p, l = base_menu(robot, "mercado_pb", edad)
    _sin_azar()
    p.personas = []
    p.t_evento = p.t_poblar = p.t_policia = 1e9
    p.j.encima = []
    assert p.sis.reparto_leche.configuracion()
    return p, l


def _abrir(robot, p, ident="mercado_pb"):
    al_juego(robot)
    l = colocar(p, ident)
    assert M.menu(p, l)
    assert isinstance(p.app.pila[-1], M.MenuReparto)
    return l, p.app.pila[-1]


def _aceptar(robot, p):
    l, m = _abrir(robot, p)
    elegir(robot, "Aceptar cuatro")
    assert _libro(p)["contrato"]["estado"] == "activo"
    return l, m


def _libro(p):
    return p.j.reparto_leche.datos["leche_pb"]


def _cuentas(p):
    return copy.deepcopy((p.j.dinero, p.j.encima, p.j.reparto_leche.datos, p.j.stats, p.j.honra))


def _solicitud(p, l):
    return p.sis.reparto_leche.solicitud(l, lambda: True)


def _entregar_todo(robot, p):
    for ident in HOGARES:
        _abrir(robot, p, ident)
        elegir(robot, "Entregar la leche")
    _abrir(robot, p)


def test_ronda_real_compra_cuatro_lotes_transfiere_a_hogares_y_paga_solo_una_vez(robot):
    p, l = _base(robot)
    dinero, precio = p.j.dinero, p.precio_producto(l, p.producto("leche"))
    _aceptar(robot, p)
    b = _libro(p)
    paga = b["contrato"]["reserva"]
    assert p.j.dinero == dinero - 4 * precio
    assert p.j.encima == [p._lote_de(p.producto("leche"), 4)]
    assert b["stock"] == 60 and b["caja"] == 128 + 4 * precio - paga
    _entregar_todo(robot, p)
    assert not p.j.encima and p.j.dinero == dinero
    assert all(b["clientes"][h] == 20 - precio - 1 for h in HOGARES)
    assert b["envases"]["caja"] == 4
    assert all(b["despensas"][h] == [p._lote_de(p.producto("leche"), 1)] for h in HOGARES)
    m = p.app.pila[-1]
    repetir = next(o.accion for o in m.opciones if o.texto.startswith("Cobrar salario"))
    elegir(robot, "Cobrar salario")
    assert p.j.dinero == dinero + paga
    assert p.j.stats["serv_leche"] == 1 and p.j.stats["servicios"] == 1
    assert p.j.honra["carreras_pension"]["leche"]["turnos"] == 1
    assert p.j.honra["carreras_pension"]["leche"]["muestras"] == 0
    assert b["contrato"]["estado"] == "cobrado" and b["contrato"]["reserva"] == 0
    antes = _cuentas(p)
    repetir()
    assert _cuentas(p) == antes


def test_cancelar_deja_la_compra_y_devuelve_solo_la_reserva_sin_repetir_el_dia(robot):
    p, l = _base(robot)
    _aceptar(robot, p)
    dinero, carga = p.j.dinero, copy.deepcopy(p.j.encima)
    b = _libro(p)
    reserva, caja = b["contrato"]["reserva"], b["caja"]
    elegir(robot, "Cancelar el reparto")
    assert (p.j.dinero, p.j.encima) == (dinero, carga)
    assert b["caja"] == caja + reserva and b["stock"] == 60
    assert not p.j.stats.get("serv_leche")
    antes = _cuentas(p)
    elegir(robot, "Aceptar cuatro")
    assert _cuentas(p) == antes
    p.dia += 1
    _aceptar(robot, p)
    assert b["stock"] == 56 and b["secuencia"] == 2


def test_guardar_media_ronda_conserva_carga_saldos_y_completadas(robot):
    p, _ = _base(robot)
    _aceptar(robot, p)
    for h in HOGARES[:2]:
        _abrir(robot, p, h)
        elegir(robot, "Entregar la leche")
    antes = _cuentas(p)
    q = recargar(robot, p)
    assert _cuentas(q) == antes
    for h in HOGARES[2:]:
        _abrir(robot, q, h)
        elegir(robot, "Entregar la leche")
    _abrir(robot, q)
    elegir(robot, "Cobrar salario")
    assert q.j.stats["serv_leche"] == 1


@pytest.mark.parametrize("edad,permite", [(17, False), (18, True), (64, True), (65, True)])
def test_edad_adulta_y_transicion_no_se_saltan(robot, edad, permite):
    p, l = _base(robot, edad)
    assert bool(M.menu(p, l)) is permite
    al_juego(robot)
    p.j.infancia.datos["fase"] = "transicion"
    assert M.menu(p, l) is None


@pytest.mark.parametrize("cambio", ["cerrado", "cubierto", "movido", "muerto", "generacion", "datos"])
def test_ningun_callback_antiguo_compra_carga(robot, cambio):
    p, l = _base(robot)
    _, m = _abrir(robot, p)
    accion = next(o.accion for o in m.opciones if o.texto.startswith("Aceptar cuatro"))
    if cambio == "cerrado":
        p.app.cerrar(m)
    elif cambio == "cubierto":
        p.app.abrir(Menu(p.app, "Otro menú", [Opcion("Volver")]))
    elif cambio == "movido":
        p.j.x += 20
    elif cambio == "muerto":
        p.j.salud = 0
    elif cambio == "generacion":
        p.j.stats["generacion"] = p.j.stats.get("generacion", 0) + 1
    else:
        p.j.reparto_leche.datos = copy.deepcopy(p.j.reparto_leche.datos)
    antes = _cuentas(p)
    accion()
    assert _cuentas(p) == antes


@pytest.mark.parametrize("campo,valor", [("stock", -1), ("caja", True), ("clientes", []), ("contrato", "roto")])
def test_guardado_malformado_no_recrea_dinero_ni_existencias(robot, campo, valor):
    p, l = _base(robot)
    p.sis.reparto_leche.preparar(l)
    p.sis.reparto_leche.resumen()
    _libro(p)[campo] = valor
    antes = _cuentas(p)
    assert p.sis.reparto_leche.solicitud(l, lambda: True) is None
    assert _cuentas(p) == antes


@pytest.mark.parametrize("cantidad", [True, 0, -1, 21, 1.5])
def test_cantidades_invalidas_no_generan_carga(robot, cantidad):
    p, l = _base(robot)
    p.datos["reparto_leche"] = copy.deepcopy(p.datos["reparto_leche"])
    p.datos["reparto_leche"][0]["clientes"][0]["cantidad"] = cantidad
    assert p.sis.reparto_leche.configuracion() is None
    assert M.menu(p, l) is None


def test_leche_caducada_y_custodia_no_se_entregan(robot, monkeypatch):
    p, _ = _base(robot)
    p.dia = 10
    _aceptar(robot, p)
    l, _ = _abrir(robot, p, HOGARES[0])
    p.j.encima[0]["cad"] = p.dia - 1
    antes = _cuentas(p)
    assert p.sis.reparto_leche.entregar(l, _solicitud(p, l))["motivo"] == "carga"
    assert _cuentas(p) == antes
    p.j.encima[0]["cad"] = p.dia + 2
    monkeypatch.setattr(IP, "permitido", lambda *a, **k: False)
    antes = _cuentas(p)
    assert not p.sis.reparto_leche.entregar(l, _solicitud(p, l))["ok"]
    assert _cuentas(p) == antes


def test_capacidad_y_saldo_agotado_no_cobran_y_no_sanean_la_bolsa(robot):
    p, l = _base(robot)
    _abrir(robot, p)
    p.j.encima = [{"id": "pan", "n": 999, "cad": 0}]
    antes = _cuentas(p)
    assert p.sis.reparto_leche.aceptar(l, _solicitud(p, l))["motivo"] == "capacidad"
    assert _cuentas(p) == antes
    p.j.encima = []
    _libro(p)["clientes"][HOGARES[0]] = 0
    antes = _cuentas(p)
    assert p.sis.reparto_leche.aceptar(l, _solicitud(p, l))["motivo"] == "clientes"
    assert _cuentas(p) == antes


def test_precio_y_contexto_se_revalidan_tras_preparar_lotes(robot, monkeypatch):
    p, l = _base(robot)
    _abrir(robot, p)
    s = _solicitud(p, l)
    original = p._lote_de
    def cambiar(prod, n=1):
        resultado = original(prod, n)
        _libro(p)["stock"] -= 1
        return resultado
    monkeypatch.setattr(p, "_lote_de", cambiar)
    dinero, bolsa = p.j.dinero, copy.deepcopy(p.j.encima)
    assert not p.sis.reparto_leche.aceptar(l, s)["ok"]
    assert (p.j.dinero, p.j.encima, _libro(p)["stock"]) == (dinero, bolsa, 63)


@pytest.mark.parametrize("fase", ["aceptar", "entregar", "cobrar"])
def test_fallo_de_sonido_no_pierde_carga_dinero_o_credito(robot, monkeypatch, fase):
    p, l = _base(robot)
    _abrir(robot, p)
    if fase != "aceptar":
        _aceptar(robot, p)
        if fase == "entregar":
            l, _ = _abrir(robot, p, HOGARES[0])
        else:
            _entregar_todo(robot, p)
            l = p.lugares["mercado_pb"]
    def roto(*a, **k):
        raise RuntimeError("sonido deliberadamente roto")
    monkeypatch.setattr(p, "son", roto)
    token = _solicitud(p, l)
    r = getattr(p.sis.reparto_leche, fase)(l, token)
    assert r["ok"]
    antes = _cuentas(p)
    assert not getattr(p.sis.reparto_leche, fase)(l, token)["ok"]
    assert _cuentas(p) == antes
    if fase == "cobrar":
        assert p.j.stats["serv_leche"] == 1


def test_error_contable_despues_de_pagar_revierte_todo_y_permite_reintento(robot, monkeypatch):
    p, l = _base(robot)
    _abrir(robot, p)
    token = _solicitud(p, l)
    antes, original = _cuentas(p), p.pagar
    def roto(n):
        assert original(n)
        raise RuntimeError("contabilidad interrumpida")
    monkeypatch.setattr(p, "pagar", roto)
    assert p.sis.reparto_leche.aceptar(l, token)["motivo"] == "contabilidad"
    assert _cuentas(p) == antes
    monkeypatch.setattr(p, "pagar", original)
    assert p.sis.reparto_leche.aceptar(l, token)["ok"]


def test_error_de_profesion_no_paga_parcial_y_conserva_alias_nativos(robot, monkeypatch):
    p, l = _base(robot)
    _aceptar(robot, p)
    _entregar_todo(robot, p)
    token = _solicitud(p, l)
    original, antes = p.servicio_hecho, _cuentas(p)
    registro = p.j.honra.setdefault("registro_test", {"turnos": 0})
    actores = p._sucesion_actores = {"test": registro}
    antes = _cuentas(p)
    def roto(*a, **k):
        original(*a, **k)
        raise RuntimeError("profesión interrumpida")
    monkeypatch.setattr(p, "servicio_hecho", roto)
    assert p.sis.reparto_leche.cobrar(l, token)["motivo"] == "contabilidad"
    assert _cuentas(p) == antes and p._sucesion_actores is actores
    assert p._sucesion_actores["test"] is p.j.honra["registro_test"]
    monkeypatch.setattr(p, "servicio_hecho", original)
    assert p.sis.reparto_leche.cobrar(l, token)["ok"]
    assert p._sucesion_actores["test"] is p.j.honra["registro_test"]


def test_muerte_cancela_reserva_una_vez_sin_reembolsar_leche(robot):
    p, _ = _base(robot)
    _aceptar(robot, p)
    b = _libro(p)
    caja, reserva, dinero, leche = b["caja"], b["contrato"]["reserva"], p.j.dinero, copy.deepcopy(p.j.encima)
    p.j.salud = 0
    p.sis.reparto_leche._jugador()
    p.sis.reparto_leche._jugador()
    b = _libro(p)
    assert b["caja"] == caja + reserva and b["contrato"]["estado"] == "cancelado"
    assert p.j.dinero == dinero and p.j.encima == leche and not p.j.stats.get("serv_leche")


def test_reloj_detenido_y_groundhog_no_reponen_las_cuentas(robot):
    p, l = _base(robot)
    # La contabilidad incluye todas las estadísticas. No sortear una enfermedad
    # al simular el aviso de medianoche sin avanzar la fecha.
    p.cfg["enfermedades"] = "no"
    _aceptar(robot, p)
    elegir(robot, "Cancelar el reparto")
    antes = _cuentas(p)
    for _ in range(2):
        p.eventos.emitir("dia_nuevo", dia=p.dia)
        p.sis.reparto_leche._jugador(dt=0)
        assert not p.sis.reparto_leche.aceptar(l, _solicitud(p, l))["ok"]
    assert _cuentas(p) == antes
    p.dia -= 1
    assert not p.sis.reparto_leche.aceptar(l, _solicitud(p, l))["ok"]


def test_vehiculo_real_transporta_al_repartidor_pero_la_entrega_es_a_pie(robot):
    p, _ = _base(robot)
    _aceptar(robot, p)
    v = Vehiculo(p.modelos["furgoneta"], p.j.x, p.j.y)
    p.vehiculos.append(v)
    p._subir(v, False)
    l = colocar(p, HOGARES[0])
    al_juego(robot)
    assert M.menu(p, l) is None
    p.j.veh = None
    assert M.menu(p, l)
    elegir(robot, "Entregar la leche")
    assert _libro(p)["contrato"]["entregados"] == [HOGARES[0]]


def test_heredero_real_recibe_leche_y_cuentas_sin_el_contrato_del_difunto(robot):
    p, _ = _base(robot)
    p.dia = 100
    _aceptar(robot, p)
    _abrir(robot, p, HOGARES[0])
    elegir(robot, "Entregar la leche")
    f = hijo(p, "Elena", 25)
    antes = copy.deepcopy(_libro(p))
    carga = copy.deepcopy(p.j.encima)
    dia, dinero = p.dia, p.j.dinero
    p.j.salud = 0
    assert H.muerte_natural(p)
    elegir(robot, "Continuar como Elena")
    robot.saltar_dialogos()
    q = robot.p
    b = _libro(q)
    assert q is p and C.cuerpo(q)["id"] == f["id"]
    assert q.j.dinero == dinero and b["stock"] == antes["stock"]
    assert b["caja"] == antes["caja"] + antes["contrato"]["reserva"]
    assert b["clientes"] == antes["clientes"] and b["contrato"]["estado"] == "cancelado"
    assert b["ultimo_dia"] == antes["ultimo_dia"] + q.dia - dia
    assert q.j.encima == [dict(x, cad=x["cad"] + q.dia - dia) for x in carga]
    assert b["despensas"][HOGARES[0]][0]["cad"] == q.dia + 6
    assert not q.j.stats.get("serv_leche")


def test_fragmento_ingles_cubre_las_frases_del_reparto():
    from herramientas import candidato_ci
    pares = candidato_ci.translation_pairs(RAIZ)
    fragmento = json.loads((RAIZ / "data/idiomas/en/mods/reparto_leche.json").read_text(encoding="utf-8"))["textos"]
    instalado = json.loads((RAIZ / "data/idiomas/en/textos.json").read_text(encoding="utf-8"))["textos"]
    for origen, destino in fragmento.items():
        assert destino and destino != origen and pares.get(origen, instalado.get(origen)) == destino


def test_entrada_nativa_cubierta_refrescada_o_menor_no_abre_reparto(robot):
    p, l = _base(robot)
    menus_lugar.lugar(p, l)
    padre = p.app.pila[-1]
    o = next(o for o in padre.opciones if o.texto == "Reparto de leche")
    padre.refrescar(False)
    o.accion()
    assert p.app.pila[-1] is padre
    nuevo = next(o for o in padre.opciones if o.texto == "Reparto de leche")
    assert nuevo is not o and nuevo.ayuda
    p.app.abrir(Menu(p.app, "Cubierto", [Opcion("Volver")]))
    nuevo.accion()
    assert not isinstance(p.app.pila[-1], M.MenuReparto)
    al_juego(robot)
    C.cuerpo(p)["edad_dias"] = 17 * C.ANIO
    assert M.opciones_lugar(p, l, padre=padre) == []


def test_veto_o_cierre_tardio_del_deposito_no_acepta_carga(robot, monkeypatch):
    from juego import encuentros
    p, l = _base(robot)
    _abrir(robot, p)
    token, antes = _solicitud(p, l), _cuentas(p)
    monkeypatch.setattr(encuentros, "local_abierto", lambda *a: (False, "Cerrado"))
    assert not p.sis.reparto_leche.aceptar(l, token)["ok"]
    assert _cuentas(p) == antes


def test_relevo_nativo_mismo_jugador_invalida_el_contrato_y_la_solicitud(robot):
    p, l = _base(robot)
    _aceptar(robot, p)
    token = _solicitud(p, l)
    jugador = p.j
    b = _libro(p)
    caja, reserva = b["caja"], b["contrato"]["reserva"]
    p.fam()["hijos"].append({"id": "leche_heredero", "nombre": "Luis", "genero": "h",
                             "nacio": p.dia - 30 * 365, "pareja": "", "salud": 100})
    p.vs_relevar("h:leche_heredero", {}, p.j.nombre)
    assert p.j is jugador and p.j.stats["generacion"] == token.generacion + 1
    assert not p.sis.reparto_leche.cancelar(l, token)["ok"]
    p.sis.reparto_leche._jugador()
    b = _libro(p)
    assert b["caja"] == caja + reserva and b["contrato"]["estado"] == "cancelado"
    p.sis.reparto_leche._jugador()
    b = _libro(p)
    assert b["caja"] == caja + reserva and not p.j.stats.get("serv_leche")


@pytest.mark.parametrize("campo", ["encima", "dinero"])
def test_permiso_final_no_pisa_cambios_nuevos_de_carga_o_dinero(robot, campo):
    p, l = _base(robot)
    _abrir(robot, p)
    token = _solicitud(p, l)
    libro, dinero = copy.deepcopy(_libro(p)), p.j.dinero
    llamadas = 0
    def permiso():
        nonlocal llamadas
        llamadas += 1
        if llamadas == 4:
            if campo == "encima":
                p.j.encima.append({"id": "pan", "n": 1, "cad": 0})
            else:
                p.j.dinero -= 7
        return True
    token.permiso = permiso
    assert not p.sis.reparto_leche.aceptar(l, token)["ok"]
    assert llamadas == 4 and _libro(p) == libro
    assert p.j.encima == ([{"id": "pan", "n": 1, "cad": 0}] if campo == "encima" else [])
    assert p.j.dinero == dinero - (7 if campo == "dinero" else 0)


def test_pedido_guardado_con_destino_malformado_se_rechaza_sin_resembrar(robot):
    p, l = _base(robot)
    _aceptar(robot, p)
    _libro(p)["contrato"]["clientes"][0]["lugar"] = []
    antes = _cuentas(p)
    assert p.sis.reparto_leche.solicitud(l, lambda: True) is None
    assert _cuentas(p) == antes


def test_cambio_tardio_de_cantidad_no_cobra_mas_que_la_oferta_mostrada(robot):
    p, l = _base(robot)
    _abrir(robot, p)
    p.datos["reparto_leche"] = copy.deepcopy(p.datos["reparto_leche"])
    p.datos["reparto_leche"][0]["clientes"][0]["cantidad"] = 2
    antes = _cuentas(p)
    elegir(robot, "Aceptar cuatro")
    assert _cuentas(p) == antes
