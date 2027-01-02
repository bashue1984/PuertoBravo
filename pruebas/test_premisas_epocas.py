"""Dos puertas reales y una sola empresa, después de cruces temporales nativos."""
import copy
import json
import math

import pygame
import pytest

from editor import modelo
from editor.esquema import SECCIONES
from juego import patrimonio_epocas as P, premisas_epocas as F, premisas_identidad as I
from juego import nucleo_espiritu as NS
from pruebas.test_nucleo_espiritu import escenario as nucleo
from juego import premisas_reservas as R, ciclo_vida as C, vidas_epocas as V, empresa_temporal as ET
from juego import categorias_lugar, menus_juego, combate_interiores as CI, plano_interior, locales as LO, necesidades_npc as N
from juego.mundo import Lugar
from juego import mundo
from juego.personal_interiores import clave
from juego.menus import Menu
from pruebas.test_historica import partida, pasado, ir
from pruebas.test_interiores_fisicos import elegir, caminar
from pruebas.test_171_cocina import _sin_azar
from pruebas.test_esquemas_de_datos import _claves_desconocidas


def preparar(robot):
    p = partida(robot, permitir_trucos=False)
    p.datos = copy.deepcopy(p.datos)
    p.cfg["horarios"], p.cfg["vida_realista"], p.cfg["movimiento"] = "nada", False, "brujula"
    p.vehiculos, p.explosiones, p.objetos = [], [], []
    _sin_azar()
    return p


def adquirir(p, origen):
    l = p.lugares[origen]
    p.j.dinero = P.precio(p, l) + 10000
    assert P.comprar(p, l)
    return l


def puerta(p, origen):
    grupo = [l for l in p.lugares.values() if I.es_alias(l) and I.origen(p, l) is p.lugares[origen]]
    assert len(grupo) == 1
    return grupo[0]


def cruzar(p, origen):
    if origen == "tienda_paco":
        adquirir(p, origen)
        pasado(p)
    else:
        pasado(p)
        adquirir(p, origen)
        ir(p, "casa_abuela")
    return puerta(p, origen)


def entrar(robot, p, l):
    p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    p.app.pila[:] = [p]
    menus_juego.lugar(p, l)
    elegir(robot, "Recorrer la tienda entre épocas")
    s = p.app.pila[-1]
    assert isinstance(s, CI.Escena) and s.l is l and s.plano is not None
    return s


@pytest.mark.parametrize("origen", ["tienda_paco", "nc_panaderia"])
def test_cruce_real_puerta_caja_y_titulo_unico(robot, origen):
    p = preparar(robot)
    l = cruzar(p, origen)
    original = p.lugares[origen]
    r = next(r for r in p.sis.premisas_epocas.filas().values() if r["id"] == l.id)
    assert r["estado"] == "activa" and r["viaje"]["id"] == ET.consultar(p)["viajes"]["ultimo"]["id"]
    assert R.validar(p.mapas[l.mapa], l, r["reserva"])
    assert l.id not in p.j.propiedades and l.id not in p.j.locales and l.id not in p.imp()["locales"]
    assert not P.edificio(p, l) and LO.clase_de(p, l) is None
    titulos = copy.deepcopy(P.cartera(p))
    s = entrar(robot, p, l)
    q = s._dependiente_fisico
    assert q is not None and q.necesidades_lugar == l.id and q.necesidades_mapa == l.mapa
    assert C.cuerpo(p, q)["id"] != C.cuerpo(p)["id"]
    assert p.sis.comercio_local.negocio(l) is None
    p.j.dinero, p.j.encima = 1000, []
    punto = next(o for o in s.plano.puntos if o["tipo"] == "estante")
    caminar(robot, s, (punto["x"], punto["y"]))
    robot.tecla(pygame.K_RETURN)
    prod = next(prod for pa, genero in p.surtido(l) if not punto["pasillos"] or pa["id"] in punto["pasillos"] for prod in genero)
    assert p.tipo_tienda(l) == p.tipo_tienda(original)
    assert p.oferta_de(l) == p.oferta_de(original)
    assert p.agotado(l, prod) == p.agotado(original, prod)
    precio = p.precio_producto(original, prod)
    assert p.precio_producto(l, prod) == precio
    elegir(robot, prod["nombre"] + ":")
    robot.tecla(pygame.K_ESCAPE)
    caminar(robot, s, (s.plano.mostrador["x"], s.plano.mostrador["y"]))
    robot.tecla(pygame.K_RETURN)
    repetir = elegir(robot, "Pagar el pedido")
    assert p.j.dinero == 1000 - precio and p.j.encima == [p._lote_de(prod)]
    estado = copy.deepcopy((p.j.dinero, p.j.encima, p.j.stats))
    repetir()
    assert (p.j.dinero, p.j.encima, p.j.stats) == estado
    assert P.cartera(p) == titulos
    caminar(robot, s, s.plano.entrada)
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is p and p.pos() == (l.x, l.y)
    assert p.j.puntos_busqueda == 0


def test_carga_y_repeticion_no_crean_otra_puerta_ni_liquidan(robot):
    p = preparar(robot)
    l = cruzar(p, "nc_panaderia")
    s = entrar(robot, p, l)
    q = s._dependiente_fisico
    q.tr_bolsillo["objetos"] = [{"id": "linterna", "marca": {"serie": 71}}]
    identidad, bolsillo = C.cuerpo(p, q)["id"], copy.deepcopy(q.tr_bolsillo)
    s.xy = s.plano.entrada
    robot.tecla(pygame.K_RETURN)
    recibo = copy.deepcopy(ET.consultar(p)["viajes"]["ultimo"])
    antes = copy.deepcopy((p.j.dinero, p.j.banco, P.libro(p)))
    for _ in range(3):
        p.eventos.emitir("viaje_temporal_completado", viaje=recibo)
    assert (p.j.dinero, p.j.banco, P.libro(p)) == antes
    guardado = json.loads(json.dumps(p.a_dict(), allow_nan=False))
    p.app.empezar_partida(guardado)
    p = robot.p
    otra = puerta(p, "nc_panaderia")
    assert otra.id == l.id and p.mapas[otra.mapa].lugares_todos[otra.id] is otra
    assert (p.j.dinero, p.j.banco, P.libro(p)) == antes
    s = entrar(robot, p, otra)
    q2 = s._dependiente_fisico
    assert C.cuerpo(p, q2)["id"] == identidad and q2.tr_bolsillo == bolsillo
    assert sum(getattr(a, "ciclo_vida", {}).get("id") == identidad for a in p.personas) == 1


def test_reserva_ocupada_queda_pendiente_y_no_mueve_edificios(robot):
    p = preparar(robot)
    d = next(d for d in p.datos["premisas_epocas"] if d["origen"] == "tienda_paco")
    m = p.mapas[d["mapa"]]
    obstaculo = Lugar({"id": "prueba_fachada_ocupada", "tipo": "tienda", "nombre": "Puerta existente",
                      "bloque": [8, 5], "lado": "O", "pos": 36}, m)
    m.lugares[obstaculo.id] = m.lugares_todos[obstaculo.id] = obstaculo
    p.reconstruir_lugares()
    fotos = {i: (l.x, l.y) for i, l in m.lugares.items()}
    adquirir(p, "tienda_paco")
    pasado(p)
    r = p.sis.premisas_epocas.filas()[d["id"]]
    assert r["estado"] == "pendiente" and r["id"] not in p.lugares
    assert {i: (l.x, l.y) for i, l in m.lugares.items()} == fotos
    m.lugares.pop(obstaculo.id)
    m.lugares_todos.pop(obstaculo.id)
    p.reconstruir_lugares()
    p.sis.premisas_epocas.reconciliar()
    assert r["estado"] == "pendiente"  # Se necesita otra llegada real.
    ir(p, "casa_abuela")
    pasado(p)
    assert puerta(p, "tienda_paco").mapa == "new_calder"


def test_recibo_falso_y_gestion_remota_no_construyen(robot):
    p = preparar(robot)
    adquirir(p, "tienda_paco")
    origen = p.lugares["tienda_paco"]
    P.menu_inmueble(p, origen)
    assert isinstance(p.app.pila[-1], Menu)
    p.sis.premisas_epocas.reconciliar()
    falso = {"id": "inventado", "numero": 4, "linea": V.actual(p)["id"],
             "origen": "presente", "destino": "1929", "cuerpo_id": C.cuerpo(p)["id"], "cuerpo_destino": "otro"}
    assert not p.sis.premisas_epocas.llegada(falso)
    assert not any(I.es_alias(l) for l in p.lugares.values())


def test_compra_directa_distante_y_menu_obsoleto_no_pagan(robot):
    p = preparar(robot)
    l = cruzar(p, "tienda_paco")
    p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    p.app.pila[:] = [p]
    menus_juego.lugar(p, l)
    accion = next(o.accion for o in p.app.pila[-1].opciones if o.texto == "Recorrer la tienda entre épocas")
    prod = next(prod for _, genero in p.surtido(l) for prod in genero)
    p.j.dinero = 1000
    p.j.x += 90
    antes = copy.deepcopy((p.j.dinero, p.j.encima, p.j.stats))
    assert not p.comprar_productos(l, {prod["id"]: 1})
    accion()
    assert not isinstance(p.app.pila[-1], CI.Escena)
    assert (p.j.dinero, p.j.encima, p.j.stats) == antes
    p.j.x = l.x
    s = entrar(robot, p, l)
    assert not p.comprar_productos(l, {prod["id"]: 1})  # La puerta no es la caja.
    assert p.j.dinero == 1000
    s.xy = (s.plano.mostrador["x"], s.plano.mostrador["y"])
    p.j.locales_vetados["tienda_paco"] = {"hasta": p.dia + 2, "modo": "cerrado"}
    assert not p.comprar_productos(l, {prod["id"]: 1})
    assert p.local_te_recuerda(l) is p.j.locales_vetados["tienda_paco"]


def test_venta_cede_dependiente_real_con_bolsillo_una_vez(robot):
    p = preparar(robot)
    l = cruzar(p, "tienda_paco")
    s = entrar(robot, p, l)
    q = s._dependiente_fisico
    ident = C.cuerpo(p, q)["id"]
    bolsillo = copy.deepcopy(q.tr_bolsillo)
    s.xy = s.plano.entrada
    robot.tecla(pygame.K_RETURN)
    menus_juego.lugar(p, l)
    menu = p.app.pila[-1]
    gestionar = next(o.accion for o in menu.opciones if o.texto == "Gestionar la empresa original")
    assert categorias_lugar._pasa(p, "propio", l, None)
    p.j.propiedades.remove("tienda_paco")
    p.j.locales.pop("tienda_paco", None)
    p.imp()["locales"][:] = [k for k in p.imp()["locales"] if k != "tienda_paco"]
    p.sis.premisas_epocas.reconciliar()
    assert puerta(p, "tienda_paco") is l and p.mapas[l.mapa].lugares_todos[l.id] is l
    assert not categorias_lugar._pasa(p, "propio", l, None)
    gestionar()
    assert p.app.pila[-1] is menu
    menu.refrescar(False)
    assert not any(o.texto == "Gestionar la empresa original" for o in menu.opciones)
    robot.tecla(pygame.K_ESCAPE)
    assert q in p.personas and q.tag is None and q.tr_bolsillo == bolsillo
    assert (q.x, q.y) == (l.x, l.y)
    recibo = p.sis.premisas_epocas.filas()["paco_calder"]["ultima_cesion"]
    assert recibo["rol"] == "cedido" and recibo["cuerpo_id"] == ident
    for _ in range(3):
        p.sis.premisas_epocas.reconciliar()
    datos = json.loads(json.dumps(p.a_dict(), allow_nan=False))
    filas = [r for r in datos["necesidades_npc"]["mapas"][l.mapa]
             if r.get("cuerpo", {}).get("ciclo_vida", {}).get("id") == ident]
    assert len(filas) == 1 and filas[0]["cuerpo"]["tr_bolsillo"] == bolsillo
    p.app.empezar_partida(datos)
    p = robot.p
    nueva = puerta(p, "tienda_paco")
    assert (nueva.id, nueva.x, nueva.y) == (l.id, l.x, l.y)
    assert sum(getattr(a, "ciclo_vida", {}).get("id") == ident for a in p.personas) == 1
    s = entrar(robot, p, nueva)
    q2 = s._dependiente_fisico
    assert q2 is not None and C.cuerpo(p, q2)["id"] != ident
    robot.frames(3)
    assert s._dependiente_fisico is q2 and not P.propio(p, "tienda_paco")
    assert p.sis.premisas_epocas.filas()["paco_calder"]["ultima_cesion"] == recibo
    assert p.surtido(nueva) == p.surtido(p.lugares["tienda_paco"])


def test_puerta_retirada_de_partida_antigua_reabre_sin_recuperar_el_titulo(robot):
    p = preparar(robot)
    l = cruzar(p, "nc_panaderia")
    p.j.propiedades.remove("nc_panaderia")
    p.j.locales.pop("nc_panaderia", None)
    p.imp()["locales"][:] = [k for k in p.imp()["locales"] if k != "nc_panaderia"]
    p.sis.premisas_epocas.reconciliar()
    fila = p.sis.premisas_epocas.filas()["sorrentino_bravo"]
    fila["estado"] = "retirada"
    fila.pop("cedida", None)
    datos = json.loads(json.dumps(p.a_dict(), allow_nan=False))
    p.app.empezar_partida(datos)
    p = robot.p
    nueva = puerta(p, "nc_panaderia")
    assert (nueva.id, nueva.x, nueva.y) == (l.id, l.x, l.y)
    assert not P.propio(p, "nc_panaderia") and not categorias_lugar._pasa(p, "propio", nueva, None)
    assert entrar(robot, p, nueva)._dependiente_fisico is not None


def test_esquema_y_reservas_nativas_no_solapan_fachadas(robot):
    p = preparar(robot)
    definiciones = p.datos["premisas_epocas"]
    assert {d["origen"] for d in definiciones} == {"tienda_paco", "nc_panaderia"}
    catalogo = modelo.Catalogo(p.datos)
    assert "premisas_epocas" in {k for k, _, _ in SECCIONES}
    mod = modelo.Mod.desde_crudo({"premisas_epocas": definiciones})
    errores, _ = modelo.comprobar(mod, catalogo)
    assert errores == []
    assert _claves_desconocidas(mod.secciones["premisas_epocas"], "premisas_epocas", []) == []
    for d in definiciones:
        m = p.mapas[d["mapa"]]
        r = d["reservas"][0]
        l = Lugar({"id": "reserva_prueba", "nombre": "Prueba", "tipo": "tienda",
                   "bloque": r["bloque"], "lado": r["lado"], "pos": r["pos"]}, m)
        assert R.validar(m, l, r)
        assert m.superficie(l.x, l.y) == "acera" and math.dist((l.x, l.y), (727.5, 495)) < .01
        cercano = min(m.lugares.values(), key=lambda q: math.dist((q.x, q.y), (l.x, l.y)))
        assert cercano.get("bloque") == [8, 5] and cercano.get("lado") in ("S", "N")
        anterior = cercano.get("huella")
        cercano.d["huella"] = {"x_min": 727, "x_max": 728, "y_min": 480, "y_max": 510}
        try:
            assert not R.validar(m, l, r)
        finally:
            if anterior is None:
                cercano.d.pop("huella")
            else:
                cercano.d["huella"] = anterior


def test_adquisicion_nativa_presente_incorpora_titulo_al_salir(robot):
    p = preparar(robot)
    l = p.lugares["tienda_paco"]
    LO.tomar(p, l, "sin_dueno", elegir=False)
    LO.cambiar_modo(p, l, "propio")
    assert P.propio(p, l.id)
    assert l.id not in P.cartera(p, crear=False).get("titulos", {})
    pasado(p)
    assert P.propio(p, l.id) and l.id in P.cartera(p)["titulos"]
    alias = puerta(p, l.id)
    assert alias.mapa == "new_calder" and alias.id not in p.j.locales


def test_venta_desde_otra_epoca_cede_fila_sin_duplicar_ni_perder_metadatos(robot):
    p = preparar(robot)
    l = cruzar(p, "tienda_paco")
    s = entrar(robot, p, l)
    q = s._dependiente_fisico
    q.ficha["confianza"] = 67
    q.tr_bolsillo["objetos"] = [{"id": "objeto_de_mod", "serie": {"n": 19}}]
    ident, bolsillo = C.cuerpo(p, q)["id"], copy.deepcopy(q.tr_bolsillo)
    s.xy = s.plano.entrada
    robot.tecla(pygame.K_RETURN)
    ir(p, "casa_abuela")
    assert p.j.comunidad.interiores["personal"][clave(l)]["cuerpo"]["ciclo_vida"]["id"] == ident
    p.j.propiedades.remove("tienda_paco")
    p.j.locales.pop("tienda_paco", None)
    p.imp()["locales"][:] = [k for k in p.imp()["locales"] if k != "tienda_paco"]
    p.sis.premisas_epocas.reconciliar()
    assert puerta(p, "tienda_paco").id == l.id and not P.propio(p, "tienda_paco")
    fila = next(r for r in N._estado(p)["mapas"][l.mapa] if r["cuerpo"]["ciclo_vida"]["id"] == ident)
    assert fila["cuerpo"]["tr_bolsillo"] == bolsillo
    assert fila["cuerpo"]["ficha"] == {"confianza": 67}
    assert clave(l) not in p.j.comunidad.interiores["personal"]
    datos = json.loads(json.dumps(p.a_dict(), allow_nan=False))
    p.app.empezar_partida(datos)
    p = robot.p
    pasado(p)
    p.cambiar_mapa(l.mapa, l.x, l.y)
    gente = [a for a in p.personas if getattr(a, "ciclo_vida", {}).get("id") == ident]
    assert len(gente) == 1
    q = gente[0]
    assert q.tr_bolsillo == bolsillo and q.ficha == {"confianza": 67} and q.tag is None
    assert puerta(p, "tienda_paco").id == l.id and not P.propio(p, "tienda_paco")


def test_dos_epocas_conservan_dependientes_distintos_y_una_sola_caja(robot):
    p = preparar(robot)
    original = p.lugares["tienda_paco"]
    p.cambiar_mapa(original.mapa, original.x, original.y)
    p.j.x, p.j.y = original.x, original.y
    assert CI.abrir(p, original)
    s = p.app.pila[-1]
    q = s._dependiente_fisico
    origen_id = C.cuerpo(p, q)["id"]
    q.tr_bolsillo["objetos"] = [{"id": "objeto_de_mod", "serie": "original"}]
    s.xy = s.plano.entrada
    robot.tecla(pygame.K_RETURN)
    l = cruzar(p, "tienda_paco")
    s = entrar(robot, p, l)
    otro = s._dependiente_fisico
    destino_id = C.cuerpo(p, otro)["id"]
    assert destino_id != origen_id and otro.tr_bolsillo.get("objetos") != q.tr_bolsillo["objetos"]
    s.xy = s.plano.entrada
    robot.tecla(pygame.K_RETURN)
    ir(p, "casa_abuela")
    p.cambiar_mapa(original.mapa, original.x, original.y)
    p.j.x, p.j.y = original.x, original.y
    assert CI.abrir(p, original)
    s = p.app.pila[-1]
    q2 = s._dependiente_fisico
    assert C.cuerpo(p, q2)["id"] == origen_id
    assert q2.tr_bolsillo["objetos"] == [{"id": "objeto_de_mod", "serie": "original"}]
    assert p.j.comunidad.interiores["personal"][clave(l)]["cuerpo"]["ciclo_vida"]["id"] == destino_id


def personal_nucleo(robot):
    p, q, r = nucleo(robot)
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "tienda")
    q.tag = "interior_tienda"
    q.x, q.y = l.x + 2., l.y
    q.ficha["empleo"] = l.id
    q.necesidades_lugar, q.necesidades_mapa = l.id, l.mapa
    personal = p.sis.interiores_fisicos.personal
    personal.actores[clave(l)] = q
    personal._guardar(l, q)
    return p, q, r, l, personal


def test_cesion_valida_migracion_antes_de_elegir_identidad(robot):
    p, q, r, l, personal = personal_nucleo(robot)
    viejo = copy.deepcopy(C.cuerpo(p, q))
    bienes = copy.deepcopy(q.tr_bolsillo)
    assert NS.entrar(p, q) and NS.reencarnar(p, q)
    fila = personal.datos[clave(l)]
    assert fila["nucleo_transicion"]["anterior"] == viejo["id"]
    fila["cuerpo"]["ciclo_vida"] = viejo
    personal.actores.pop(clave(l))
    assert personal.retirar(l)
    assert personal.datos[clave(l)]["cuerpo_id"] == r["cuerpo"], "STAFF_CURRENT_BODY"
    assert C.cuerpo(p, q) is r["vida"] and q.tag is None and q.tr_bolsillo == bienes
    assert sum(C.cuerpo(p, a)["id"] == r["cuerpo"] for a in N.actores(p)) == 1
    assert not any(C.cuerpo(p, a)["id"] == viejo["id"] for a in N.actores(p))


@pytest.mark.parametrize("en_cache", [False, True])
def test_cesion_no_mueve_cuerpo_supervisado(robot, en_cache):
    p, q, r, l, personal = personal_nucleo(robot)
    # El puesto no autoriza poseer una persona oculta dentro del edificio.
    assert N.oculto(p, q) and not p.sis.posesion.entrar(q)
    # El mismo empleado sale a la calle sin perder su trabajo ni sus bienes.
    q.necesidades_lugar = q.necesidades_mapa = None
    assert not N.oculto(p, q)
    assert p.sis.posesion.entrar(q) and p.sis.posesion.supervisando()
    if not en_cache:
        personal.actores.pop(clave(l))
    datos, xy, bolsillo = copy.deepcopy(personal.datos), (q.x, q.y), copy.deepcopy(q.tr_bolsillo)
    assert not personal.retirar(l), "STAFF_ACTIVE_CONTROLLER"
    assert personal.datos == datos and (q.x, q.y) == xy and q.tr_bolsillo == bolsillo
    assert p.sis.posesion.actor() is q and q.tag == "interior_tienda"
    assert p.sis.posesion.liberar()
    assert personal.retirar(l) and q.tag is None


@pytest.mark.parametrize("en_cache", [False, True])
def test_cesion_espera_que_tripulante_real_desembarque(robot, en_cache):
    p, q, r, l, personal = personal_nucleo(robot)
    v = p.crear_vehiculo("sedan", q.x + 20., q.y, 0, "aparcado")
    v.pasajeros, v.ocupado = [q], True
    p.personas.remove(q)
    q.x, q.y = v.x, v.y
    if not en_cache:
        personal.actores.pop(clave(l))
    datos, bolsillo = copy.deepcopy(personal.datos), copy.deepcopy(q.tr_bolsillo)
    assert not personal.retirar(l), "STAFF_REAL_PASSENGER"
    assert personal.datos == datos and (q.x, q.y) == (v.x, v.y)
    assert v.pasajeros == [q] and q not in p.personas and q.tr_bolsillo == bolsillo
    v.pasajeros.remove(q)
    v.ocupado = False
    p.personas.append(q)
    assert personal.retirar(l) and q.tag is None and q.tr_bolsillo == bolsillo


def test_cache_ausente_no_descarta_la_unica_ficha_del_dependiente(robot):
    p, q, r, l, personal = personal_nucleo(robot)
    p.personas.remove(q)
    datos = copy.deepcopy(personal.datos)
    bolsillo = copy.deepcopy(q.tr_bolsillo)
    assert not personal.retirar(l), "STAFF_NATIVE_CUSTODY"
    assert personal.datos == datos and personal.actores[clave(l)] is q
    assert q.tr_bolsillo == bolsillo and q.tag == "interior_tienda"
    p.personas.append(q)
    assert personal.retirar(l) and q.tag is None


def test_base_sin_mod_tiene_seccion_vacia_sin_referencias_ajenas():
    datos = mundo.cargar_datos(con_mods=False, traducir=False)
    assert datos["premisas_epocas"] == []
    assert datos["infancia_autonomia"][0]["edad_min"] == 16
    assert not any(f.get("id") == "new_calder" for f in datos["mapas"])
