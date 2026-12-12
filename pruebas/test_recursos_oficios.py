"""Rutas físicas, dinero finito, baterías y objetos nativos reparados."""
import copy
import json
import math
from pathlib import Path

import pytest

from editor import modelo
from juego import reparto_npc as RN, envases_leche as EL, energia_vehiculos as EV
from juego import realismo_vehiculos as RV, muebles_portatiles as MP, mochila
from juego.recursos_oficios import AJ
from pruebas.test_182_trucos import _poner
from pruebas.test_reparto_leche import _base, _abrir, _aceptar, _libro, _entregar_todo, _solicitud
from pruebas.test_trapero import puesto, token, foto, abrir


def paso(p, segundos=1):
    p.eventos.emitir("tiempo", minutos=segundos / p.segundos_por_minuto(), dt=segundos)


def iniciar_npc(robot, monkeypatch):
    p, l = _base(robot)
    p.cfg["vida_realista"] = p.cfg["combustible"] = True
    p.j.dinero = 10000
    p.j.mochila = []
    monkeypatch.setitem(AJ.n, "hora_salida", 0)
    antes = p.pos()
    paso(p, .5)
    s = p.sis.reparto_leche
    r = RN.ronda(s)
    assert r is not None and r["carga"] == 4
    return p, l, s, r, antes


def efectivo(b):
    e = b.get("reparto_npc", {})
    r = e.get("ronda") or {}
    return (b["caja"] + sum(b["clientes"].values()) + b.get("envases", {}).get("caja", 0)
            + r.get("reserva", 0) + r.get("bolsillo", {}).get("dinero", 0) + e.get("electricidad", 0))


def test_ronda_npc_se_mueve_y_entrega_solo_al_llegar_sin_dinero_creado(robot, monkeypatch):
    p, l, s, r, antes = iniciar_npc(robot, monkeypatch)
    b = _libro(p)
    assert not r["entregados"]
    assert 0 < math.dist((r["x"], r["y"]), (l.x, l.y)) <= AJ("velocidad_reparto") * .5 + .01
    assert math.dist(p.pos(), antes) == 0
    total, dinero = efectivo(b), p.j.dinero
    assert not RN.llegada(s, r, p.lugares[r["clientes"][0]["lugar"]])
    assert not r["entregados"]
    for _ in range(100):
        paso(p, 30)
        if r["estado"] != "activo":
            break
    assert r["estado"] == "cobrado" and len(r["entregados"]) == 4 and r["carga"] == 0
    assert b["stock"] == 60 and b["reparto_npc"]["salarios"] == 8
    assert efectivo(b) == total and p.j.dinero == dinero
    assert r["bolsillo"]["dinero"] == 8 and r["bateria"] < AJ("bateria_kwh")
    for _ in range(5):
        paso(p, 30)
    assert b["stock"] == 60 and b["reparto_npc"]["salarios"] == 8 and efectivo(b) == total


@pytest.mark.parametrize("dia,genero", [(1, "m"), (2, "h")])
def test_personal_de_reparto_de_ambos_generos(robot, monkeypatch, dia, genero):
    p, _ = _base(robot)
    p.cfg["vida_realista"] = True
    p.dia = dia
    monkeypatch.setitem(AJ.n, "hora_salida", 0)
    paso(p, .5)
    q = p.sis.reparto_leche._npc_persona
    assert q in p.personas and q.genero == genero
    assert RN.ronda(p.sis.reparto_leche)["cuerpo"]["id"] == q.ciclo_vida["id"]


def test_reparto_guardado_no_duplica_vehiculo_carga_salario_ni_necesidades(robot, monkeypatch):
    p, l, s, r, _ = iniciar_npc(robot, monkeypatch)
    paso(p, 10)
    s._npc_persona.hambre = 42
    s._npc_persona.suciedad = 31
    dato = copy.deepcopy(p.a_dict())
    json.dumps(dato, allow_nan=False)
    p.app.empezar_partida(dato)
    q = robot.p
    q.sis.reparto_leche._entrar_npc()
    q.sis.reparto_leche._entrar_npc()
    r2 = RN.ronda(q.sis.reparto_leche)
    assert r2["id"] == r["id"] and r2["carga"] == r["carga"]
    assert len([x for x in q.personas if x.tag == "reparto_leche"]) == 1
    assert len([v for v in q.vehiculos if v.modelo["id"] == "flotador_leche"]) == 1
    assert q.sis.reparto_leche._npc_persona.hambre == 42
    assert q.sis.reparto_leche._npc_persona.suciedad == 31
    assert _libro(q)["stock"] == 60


def test_flota_robada_no_mueve_vehiculo_del_jugador_ni_regala_salario(robot, monkeypatch):
    p, l, s, r, _ = iniciar_npc(robot, monkeypatch)
    v = s._npc_vehiculo
    p.j.veh = v
    pos = v.x, v.y
    caja = _libro(p)["caja"]
    paso(p, 30)
    assert (v.x, v.y) == pos
    assert r["estado"] == "interrumpido" and r["reserva"] == 0
    assert _libro(p)["caja"] == caja + 8 and _libro(p)["stock"] == 60
    assert _libro(p)["reparto_npc"]["salarios"] == 0
    p.dia += 1
    paso(p, 30)
    assert _libro(p)["stock"] == 60


@pytest.mark.parametrize("campo,valor", [("carga", -1), ("reserva", 999999), ("ruta", [[float("nan"), 0]]), ("entregados", [[]]), ("mapa", []), ("genero", []), ("nombre", {})])
def test_estado_npc_invalido_no_produce_ingresos(robot, monkeypatch, campo, valor):
    p, l, s, r, _ = iniciar_npc(robot, monkeypatch)
    r[campo] = valor
    antes = _libro(p)["caja"], _libro(p)["stock"], copy.deepcopy(_libro(p)["clientes"])
    paso(p, 30)
    assert (_libro(p)["caja"], _libro(p)["stock"], _libro(p)["clientes"]) == antes
    assert RN.ronda(s) is None


def test_bateria_nativa_jugador_npc_guardada_y_proteccion_solo_ocupado(robot):
    p, l = _base(robot)
    p.cfg["combustible"] = True
    a = p.crear_vehiculo("flotador_leche", l.x, l.y, 0)
    b = p.crear_vehiculo("flotador_leche", l.x + 10, l.y, 0)
    assert p.gastar_combustible(a, 10, metros=1000)
    assert p.gastar_combustible(b, 10, metros=1000)
    assert EV.bateria(a) == EV.bateria(b) < EV.capacidad(a)
    ficha = RV.guardar_vehiculo(a, {})
    a.bateria = 0
    RV.cargar_vehiculo(a, ficha)
    assert a.bateria == b.bateria
    p.cfg["permitir_trucos"] = True
    _poner(p, "combustible_infinito")
    p.j.veh = a
    antes = a.bateria
    p.gastar_combustible(a, 10, metros=1000)
    p.gastar_combustible(b, 10, metros=1000)
    assert a.bateria == antes and b.bateria < antes


def test_recarga_nativa_cobra_y_adelanta_tiempo_sin_repetir_credito(robot):
    p, l = _base(robot)
    p.j.dinero = 1000
    v = p.crear_vehiculo("flotador_leche", l.x, l.y, 0)
    v.bateria = 6
    antes = p.dia * 1440 + p.reloj
    assert EV.cargar(p, v, l)
    assert v.bateria == pytest.approx(20) and v.bateria_credito == pytest.approx(0)
    assert p.j.dinero == 993
    assert p.dia * 1440 + p.reloj - antes == pytest.approx(120)
    assert not EV.cargar(p, v, l) and p.j.dinero == 993
    v.bateria = float("nan")
    assert EV.bateria(v) == 0


def test_fianzas_respaldadas_botella_real_y_duplicado_sin_segundo_pago(robot):
    p, _ = _base(robot)
    p.j.dinero = 1000
    p.j.mochila = []
    _aceptar(robot, p)
    _entregar_todo(robot, p)
    b = _libro(p)
    assert b["envases"]["caja"] == 4
    p.pasar_horas(24)
    EL.consumir(p.sis.reparto_leche)
    hogar = next(iter(b["clientes"]))
    l, _ = _abrir(robot, p, hogar)
    token = _solicitud(p, l)
    assert p.sis.reparto_leche.recoger_envases(l, token)["ok"]
    botella = next(x for x in p.j.mochila if x["id"] == EL.OBJETO)
    p.j.mochila.append(copy.deepcopy(botella))
    l, _ = _abrir(robot, p)
    antes = p.j.dinero
    solicitud = _solicitud(p, l)
    assert p.sis.reparto_leche.devolver_envases(l, solicitud)["ok"]
    assert p.j.dinero == antes + 1 and b["envases"]["caja"] == 3
    assert not p.sis.reparto_leche.devolver_envases(l, _solicitud(p, l))["ok"]
    assert p.j.dinero == antes + 1
    assert sum(x.get("id") == EL.OBJETO for x in p.j.mochila) == 1


def test_reparar_mueble_portatil_consume_componentes_dinero_y_tiempo(puesto):
    p, l, s = puesto
    x = {"id": "mueble_silla", "condicion": 40, "robado": True, "procedencia": "recuperado"}
    p.j.mochila.append(x)
    p.j.objetos["componentes_vehiculo"] = 8
    o = next(o for o in s.ofertas(l, "vender") if o["id"] == x["id"])
    antes = p.j.dinero, p.reloj, p.moc_precio(x, l)
    solicitud = token(p, l, s, o)
    coste = s.reparacion(l, o)
    r = s.reparar(l, solicitud)
    assert r["ok"] and MP.condicion(x) == 100
    assert p.j.dinero == antes[0] - coste["precio"]
    assert p.j.objetos["componentes_vehiculo"] == 8 - coste["componentes"]
    assert p.reloj > antes[1] and p.moc_precio(x, l) > antes[2]
    assert x["robado"] and x["procedencia"] == "recuperado"
    dinero = p.j.dinero
    assert not s.reparar(l, solicitud)["ok"] and p.j.dinero == dinero


def test_reparacion_menu_obsoleto_no_toca_objeto(puesto):
    p, l, s = puesto
    p.j.mochila.append({"id": "mueble_silla", "condicion": 25, "robado": False})
    p.j.objetos["componentes_vehiculo"] = 8
    o = next(o for o in s.ofertas(l, "vender") if o["id"] == "mueble_silla")
    solicitud = token(p, l, s, o)
    antes = foto(p)
    abrir(p, l)
    assert not s.reparar(l, solicitud)["ok"] and foto(p) == antes


def test_muebles_danados_se_compran_del_stock_real_y_se_guardan(puesto):
    p, l, s = puesto
    o = next(o for o in s.ofertas(l, "comprar") if o["id"] == "mueble_mesa")
    assert MP.condicion(o["objeto"]) == 25
    assert s.transferir(l, token(p, l, s, o))["ok"]
    x = next(x for x in p.j.mochila if x["id"] == "mueble_mesa")
    assert MP.condicion(x) == 25
    datos = copy.deepcopy(p.a_dict())
    p.app.empezar_partida(datos)
    assert MP.condicion(next(x for x in p.app.partida.j.mochila if x["id"] == "mueble_mesa")) == 25


def test_datos_de_recursos_pasan_editor_sin_excepciones(robot):
    p, _ = _base(robot)
    datos = {"oficios_recursos": p.datos["oficios_recursos"]}
    errores, avisos = modelo.comprobar(modelo.Mod.desde_crudo(datos), modelo.Catalogo())
    assert not errores, (errores, avisos)

def test_ingles_carga_los_textos_del_reparto(monkeypatch):
    from juego import i18n
    raiz = Path(__file__).resolve().parents[1]
    datos = json.loads((raiz / "data/idiomas/en/mods/oficios_recursos.json").read_text(encoding="utf-8"))["textos"]
    base = json.loads((raiz / "data/idiomas/en/textos.json").read_text(encoding="utf-8"))
    principal = base.get("textos", base)
    anterior = i18n.actual()
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    try:
        i18n.cargar("en")
        for origen, destino in datos.items():
            assert i18n.tr(origen) == principal.get(origen, destino)
    finally:
        i18n.cargar(anterior)


def test_reparacion_revalida_materiales_tras_el_permiso(puesto):
    p, l, s = puesto
    x = {"id": "mueble_silla", "condicion": 40, "robado": False}
    p.j.mochila.append(x)
    p.j.objetos["componentes_vehiculo"] = 8
    o = next(o for o in s.ofertas(l, "vender") if o["id"] == x["id"])
    n = [0]
    def cambiar_materiales():
        n[0] += 1
        if n[0] == 3:
            p.j.objetos["componentes_vehiculo"] = 0
        return p.app.pila[-1] is p
    solicitud = token(p, l, s, o, permiso=cambiar_materiales)
    dinero = p.j.dinero
    assert not s.reparar(l, solicitud)["ok"]
    assert x["condicion"] == 40 and p.j.dinero == dinero
    assert p.j.objetos["componentes_vehiculo"] == 0

def test_recarga_interrumpida_guarda_credito_y_no_cobra_dos_veces(robot, monkeypatch):
    p, l = _base(robot)
    p.j.dinero = 1000
    v = p.crear_vehiculo("flotador_leche", l.x, l.y, 0)
    v.bateria = 6
    pasar = p.pasar_horas
    monkeypatch.setattr(p, "pasar_horas", lambda horas: pasar(min(horas, 1)))
    assert EV.cargar(p, v, l)
    assert v.bateria == pytest.approx(13) and v.bateria_credito == pytest.approx(7)
    assert p.j.dinero == 993
    assert EV.cargar(p, v, l)
    assert v.bateria == pytest.approx(20) and v.bateria_credito == pytest.approx(0)
    assert p.j.dinero == 993


def test_ajuste_infinito_no_crea_bateria_infinita(robot, monkeypatch):
    p, l = _base(robot)
    v = p.crear_vehiculo("flotador_leche", l.x, l.y, 0)
    monkeypatch.setitem(AJ.n, "bateria_kwh", float("inf"))
    assert EV.capacidad(v) == 20
    assert math.isfinite(EV.bateria(v))

def test_lecturas_de_envases_no_crean_cuentas_y_serie_invalida_no_paga(robot):
    p, l = _base(robot)
    s = p.sis.reparto_leche
    b = s._libro()
    antes = copy.deepcopy(b)
    assert EL.disponibles(s, "piso_centro") == [] and b == antes
    l, _ = _abrir(robot, p)
    p.j.mochila.append({"id": EL.OBJETO, "serie_envase": []})
    dinero = p.j.dinero
    assert not s.devolver_envases(l, _solicitud(p, l))["ok"]
    assert p.j.dinero == dinero

def test_envases_no_pisan_mochila_cambiada_por_el_ultimo_permiso(robot):
    p, _ = _base(robot)
    p.j.dinero = 1000
    p.j.mochila = []
    _aceptar(robot, p)
    _entregar_todo(robot, p)
    p.pasar_horas(24)
    s = p.sis.reparto_leche
    EL.consumir(s)
    l, _ = _abrir(robot, p, "piso_centro")
    solicitud = _solicitud(p, l)
    llamadas = [0]
    permiso = solicitud.permiso
    def cambiar():
        llamadas[0] += 1
        if llamadas[0] == 3:
            p.j.mochila.append({"id": "reloj", "robado": False})
        return permiso()
    solicitud.permiso = cambiar
    antes = copy.deepcopy(_libro(p))
    assert not s.recoger_envases(l, solicitud)["ok"]
    assert p.j.mochila == [{"id": "reloj", "robado": False}]
    assert _libro(p) == antes

def test_recarga_intercalada_no_gasta_credito_sin_anadir_energia(robot, monkeypatch):
    p, l = _base(robot)
    p.j.dinero = 1000
    v = p.crear_vehiculo("flotador_leche", l.x, l.y, 0)
    v.bateria = 6
    pasar = p.pasar_horas
    def carga_intercalada(horas):
        pasar(horas)
        v.bateria = 18
    monkeypatch.setattr(p, "pasar_horas", carga_intercalada)
    assert EV.cargar(p, v, l)
    assert v.bateria == pytest.approx(20) and v.bateria_credito == pytest.approx(12)
    assert p.j.dinero == 993 and not v.bateria_cargando


def test_cargador_manual_no_cobra_tambien_a_la_caja_del_deposito(robot, monkeypatch):
    p, l, s, r, _ = iniciar_npc(robot, monkeypatch)
    for _ in range(100):
        paso(p, 30)
        if r["estado"] != "activo":
            break
    assert r["estado"] == "cobrado"
    v = s._npc_vehiculo
    p.j.x, p.j.y = l.x, l.y
    caja = _libro(p)["caja"]
    assert EV.cargar(p, v, l)
    assert _libro(p)["caja"] == caja
    assert v.bateria == pytest.approx(EV.capacidad(v))

def test_flota_y_personal_no_desaparecen_al_alejarse_el_jugador(robot, monkeypatch):
    p, l, s, r, _ = iniciar_npc(robot, monkeypatch)
    v, q = s._npc_vehiculo, s._npc_persona
    p.j.x, p.j.y = l.x + 500, l.y + 500
    p._poblar()
    assert v in p.vehiculos and q in p.personas
    paso(p, 10)
    assert s._npc_vehiculo is v and s._npc_persona is q
    assert len([x for x in p.personas if x.tag == "reparto_leche"]) == 1

def test_modelo_de_reparto_respeta_la_exclusion_nativa_en_linea(robot):
    from juego import mundo
    p, _ = _base(robot)
    assert "flotador_leche" in mundo.solo_sin_conexion(p.datos, "vehiculos")

def test_segunda_ronda_conserva_persona_salario_ganado_y_danos_del_vehiculo(robot, monkeypatch):
    p, l, s, r, _ = iniciar_npc(robot, monkeypatch)
    ident = r["id"]
    total = efectivo(_libro(p))
    for _ in range(100):
        paso(p, 30)
        if r["estado"] != "activo":
            break
    assert r["estado"] == "cobrado"
    s._npc_vehiculo.salud -= 20
    salud = s._npc_vehiculo.salud
    paso(p, 3600)
    p.dia += 1
    paso(p, .5)
    nueva = RN.ronda(s)
    assert nueva is not None and nueva is not r and nueva["id"] == ident
    assert nueva["bolsillo"]["dinero"] == 8 and s._npc_vehiculo.salud == salud
    assert efectivo(_libro(p)) == total
    for _ in range(100):
        paso(p, 30)
        if nueva["estado"] != "activo":
            break
    assert nueva["estado"] == "cobrado"
    assert nueva["bolsillo"]["dinero"] == 16 and _libro(p)["stock"] == 56
    assert efectivo(_libro(p)) == total
