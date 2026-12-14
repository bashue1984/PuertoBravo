"""Cesta física del NPC: dinero y lotes propios, caja real y callbacks caducados."""
import copy
import uuid

import pygame
import pytest

from juego import combate_interiores as CI, ciclo_vida as C, necesidades_npc as N
from juego import compra_actor as CA, inventario_npc as I, inventario_lotes as L
from juego import menus_juego as MJ, negocio_legalidad as NL
from pruebas.test_posesion_controles import _preparar, _recursos
from pruebas.test_interiores_fisicos import elegir, caminar, situar
from pruebas.test_necesidades_npc import _persona
from pruebas.test_171_cocina import _sin_azar


def preparar(robot, finito=False):
    p, q = _preparar(robot)
    p.datos = copy.deepcopy(p.datos)
    _sin_azar()
    p.cfg["horarios"], p.cfg["vida_realista"] = "nada", False
    p.reloj = 12 * 60
    l = p.lugares["tienda_paco"]
    q.x, q.y = l.x, l.y
    l.d["edificio_id"] = l.id
    assert p.sis.posesion.entrar(q)
    q.dinero = I.preparar(p, q)["dinero"] = 500
    q.tr_bolsillo[L.CLAVE] = []
    p.j.encima = [p._lote_de(p.producto("agua_botella"), 3)]
    if finito:
        productos = [prod["id"] for _, genero in p.surtido(l) for prod in genero
                     if prod.get("hambre", 0) > 0][:2]
        assert len(productos) == 2
        p.datos.setdefault("comercios_historicos", []).append({
            "id": "mostrador_poseido", "lugar": l.id, "negocio": l.id,
            "productos": productos, "existencias": 1, "reposicion": 1,
            "modos": ["llevar"], "estilo": "mostrador", "minutos": 0,
        })
    assert CI.entrar_poseido(p)
    s = p.app.pila[-1]
    assert isinstance(s, CI.Escena) and s.controlador() is q and s.plano is not None
    assert CA.actor(p, s) is q
    return p, q, l, s


def fuente(p):
    return copy.deepcopy((_recursos(p), p.j.encima, p.j.hambre, p.j.sed, p.j.x, p.j.y, p.j.rumbo))


def estante(robot, p, s, prod=None, veces=1, andando=False):
    ofertas = CA.ofertas(p, s.l)
    prod = prod or next(o["producto"] for o in ofertas.values() if o["producto"].get("hambre", 0) > 0)
    punto = next(o for o in s.plano.puntos
                 if o["tipo"] == "estante" and (not o.get("pasillos") or prod["pasillo"] in o["pasillos"]))
    if andando:
        caminar(robot, s, (punto["x"], punto["y"]))
    else:
        situar(s, punto["id"])
    robot.tecla(pygame.K_RETURN)
    for _ in range(veces):
        elegir(robot, prod["nombre"] + ":")
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is s
    return prod


def caja(robot, s, andando=False):
    if andando:
        caminar(robot, s, (s.plano.mostrador["x"], s.plano.mostrador["y"]))
    else:
        situar(s, "mostrador")
    robot.tecla(pygame.K_RETURN)
    return next(o.accion for o in s.p.app.pila[-1].opciones if o.texto == "Pagar el pedido")


def pagar(robot, s):
    caja(robot, s)
    return elegir(robot, "Pagar el pedido")


def test_caminar_estante_caja_y_salida_entrega_solo_lotes_al_cuerpo(robot):
    p, q, l, s = preparar(robot)
    alma = fuente(p)
    cuerpo, cartera = C.cuerpo(p, q)["id"], q.dinero
    prod = estante(robot, p, s, andando=True)
    assert q.dinero == cartera and L.guardados(q) == [] and fuente(p) == alma
    caja(robot, s, andando=True)
    repetir = elegir(robot, "Pagar el pedido")
    esperado = dict(p._lote_de(prod), procedencia_negocio=NL.procedencia(p, l))
    assert L.guardados(q) == [esperado], "COMPRA_CUSTODIA_NPC"
    assert q.dinero == q.tr_bolsillo["dinero"] == cartera - p.precio_producto(l, prod)
    assert fuente(p) == alma and C.cuerpo(p, q)["id"] == cuerpo
    despues = copy.deepcopy((q.tr_bolsillo, q.dinero, q.necesidades_compras))
    repetir()
    assert (q.tr_bolsillo, q.dinero, q.necesidades_compras) == despues
    caminar(robot, s, s.plano.entrada)
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is p and p.sis.posesion.actor() is q
    assert L.guardados(q) == [esperado] and fuente(p) == alma
    robot.tecla(pygame.K_m)
    elegir(robot, "Compra que lleva este cuerpo")
    assert any(prod["nombre"] in o.texto for o in p.app.pila[-1].opciones)
    assert fuente(p) == alma and L.guardados(q) == [esperado]


@pytest.mark.parametrize("cancelacion", ["cesta", "salida", "guardar"])
def test_cancelacion_sin_cobro_stock_ni_entrega(robot, cancelacion):
    p, q, l, s = preparar(robot, finito=True)
    if cancelacion == "guardar":
        # El primer guardado crea los índices vacíos de minas y fuegos en
        # trucos. Comparar dos guardados incluye ambos índices en la prueba.
        p.a_dict()
    antes = copy.deepcopy((q.tr_bolsillo, q.dinero, p.j.comercio_local.datos))
    alma = fuente(p)
    estante(robot, p, s)
    if cancelacion == "cesta":
        caja(robot, s)
        elegir(robot, "Vaciar el pedido")
    elif cancelacion == "salida":
        situar(s, "salida")
        robot.tecla(pygame.K_RETURN)
    else:
        assert MJ.escribir_ranura(p, "1")
    assert (q.tr_bolsillo, q.dinero, p.j.comercio_local.datos) == antes
    assert fuente(p) == alma


@pytest.mark.parametrize("cambio", ["distancia", "cierre", "cuerpo", "bolsillo", "dependiente",
                                   "precio", "modo", "dia", "otra_escena", "liberar"])
def test_callback_caducado_no_cobra_ni_entrega(robot, monkeypatch, cambio):
    p, q, l, s = preparar(robot, finito=True)
    prod = estante(robot, p, s)
    accion = caja(robot, s)
    if cambio == "distancia":
        s.xy = s.plano.entrada
    elif cambio == "cierre":
        monkeypatch.setattr(N, "_abierto", lambda p, l: False)
    elif cambio == "cuerpo":
        C.cuerpo(p, q)["id"] = "cuerpo_nuevo"
    elif cambio == "bolsillo":
        q.tr_bolsillo = copy.deepcopy(q.tr_bolsillo)
    elif cambio == "dependiente":
        s._dependiente_fisico.salud = 0
    elif cambio == "precio":
        p.producto(prod["id"])["precio"] += 17
    elif cambio == "modo":
        ident, modo, gen = NL.firma(p, l)
        p.j.comunidad.negocios_operacion.setdefault("modos", {})[ident] = {"modo": modo, "generacion": gen + 2}
    elif cambio == "dia":
        p.dia += 1
    elif cambio == "otra_escena":
        p.app.cerrar(p.app.pila[-1])
        p.app.cerrar(s)
        assert CI.entrar_poseido(p)
    else:
        assert p.sis.posesion.liberar()
    antes = copy.deepcopy((q.tr_bolsillo, q.dinero, p.j.comercio_local.datos, p.j.encima, p.j.dinero))
    accion()
    assert (q.tr_bolsillo, q.dinero, p.j.comercio_local.datos, p.j.encima, p.j.dinero) == antes, "COMPRA_CONTEXTO_VIGENTE"


@pytest.mark.parametrize("falta", ["dinero", "capacidad"])
def test_limites_del_host_no_toman_cheats_ni_bienes_del_alma(robot, falta):
    p, q, l, s = preparar(robot)
    prod = estante(robot, p, s)
    if falta == "dinero":
        q.dinero = q.tr_bolsillo["dinero"] = 0
        p.j.dinero = 1000000
    else:
        q.tr_bolsillo[L.CLAVE] = [p._lote_de(prod, CA.COCINA.entero("capacidad_encima"))]
        p.j.trucos["activos"].append("capacidad_ilimitada")
    antes, alma = copy.deepcopy((q.tr_bolsillo, q.dinero)), fuente(p)
    pagar(robot, s)
    assert (q.tr_bolsillo, q.dinero) == antes and fuente(p) == alma


def test_cesta_mixta_compromete_una_vez_existencias_y_caja_nativas(robot):
    p, q, l, s = preparar(robot, finito=True)
    ofertas = list(CA.ofertas(p, l).values())
    assert len(ofertas) == 2
    for o in ofertas:
        estante(robot, p, s, o["producto"])
    anterior, alma = q.dinero, fuente(p)
    repetir = pagar(robot, s)
    total = sum(o["precio"] for o in ofertas)
    c = p.sis.comercio_local
    assert q.dinero == anterior - total and len(L.guardados(q)) == 2
    assert c.caja(l)["saldo"] == c.caja(l)["ventas"] == total, "COMPRA_CAJA_ATOMICA"
    assert all(o["disponibles"] == 0 for o in c.ofertas(l, "mostrador_poseido", "llevar"))
    assert len(c.datos["recibos"]) == 2 and len(q.tr_bolsillo["compras_recibos"]) == 1
    estado = copy.deepcopy((q.tr_bolsillo, c.datos))
    repetir()
    assert (q.tr_bolsillo, c.datos) == estado and fuente(p) == alma


@pytest.mark.parametrize("finito", [False, True])
def test_copia_del_presupuesto_consumido_no_repite_el_recibo(robot, monkeypatch, finito):
    p, q, l, s = preparar(robot, finito=finito)
    estante(robot, p, s)
    original, copias = CA.pagar, []

    def capturar(partida, escena, presupuesto, permiso):
        copias.append(dict(presupuesto, consumido=False))
        return original(partida, escena, presupuesto, permiso)

    monkeypatch.setattr(CA, "pagar", capturar)
    pagar(robot, s)
    assert p.app.pila[-1] is s and len(copias) == 1
    repetido = copias[0]
    assert not repetido["consumido"]
    assert q.tr_bolsillo["compras_recibos"] == [repetido["ident"]]
    estado = copy.deepcopy((q.tr_bolsillo, q.dinero, q.necesidades_compras,
                            p.j.comercio_local.datos))
    alma = fuente(p)
    # El cuerpo y la escena siguen vigentes: rechaza el recibo, no un menú cerrado.
    assert not original(p, s, repetido, lambda: p.app.pila[-1] is s and CA.actor(p, s) is q)
    assert (q.tr_bolsillo, q.dinero, q.necesidades_compras, p.j.comercio_local.datos) == estado, "COMPRA_RECIBO_UNICO"
    assert fuente(p) == alma


def test_otro_cliente_gana_ultima_unidad_sin_compra_parcial_del_host(robot):
    p, q, l, s = preparar(robot, finito=True)
    ofertas = list(CA.ofertas(p, l).values())
    for o in ofertas:
        estante(robot, p, s, o["producto"])
    accion = caja(robot, s)
    otro = _persona(p, lugar=l, dinero=100)
    N._preparar(p, otro)
    otro.necesidades_npc = {"fase": "camino", "lugar": l.id, "necesidad": "hambre",
                            "solicitud_comercio": uuid.uuid4().hex}
    c = p.sis.comercio_local
    oferta = next(o for o in c.ofertas_npc(l, "hambre") if o["producto"] == ofertas[-1]["producto"]["id"])
    assert c.comprar_npc(otro, l, oferta)["ok"]
    estado, alma = copy.deepcopy((q.tr_bolsillo, q.dinero, c.datos)), fuente(p)
    accion()
    assert (q.tr_bolsillo, q.dinero, c.datos) == estado and fuente(p) == alma, "COMPRA_ULTIMA_UNIDAD"
    assert L.guardados(q) == []


@pytest.mark.parametrize("muerte", [False, True])
def test_carga_fresca_y_salida_entregan_lotes_validos_una_vez_sin_borrar_mods(robot, muerte):
    p, q, l, s = preparar(robot)
    prod = estante(robot, p, s)
    pagar(robot, s)
    desconocido = {"id": "comida_de_mod_ausente", "n": 2, "cad": 93, "detalle": {"original": True}}
    q.tr_bolsillo[L.CLAVE].append(copy.deepcopy(desconocido))
    ident = C.cuerpo(p, q)["id"]
    lotes = copy.deepcopy(L.guardados(q))
    assert MJ.escribir_ranura(p, "1") and MJ.cargar(robot.app, "1")
    robot.frames(1, dt=.01)
    p = robot.app.partida
    q = p.sis.posesion.actor()
    s = p._combate_interior
    assert q is not None and C.cuerpo(p, q)["id"] == ident and L.guardados(q) == lotes
    assert len([a for a in N.actores(p) if C.cuerpo(p, a)["id"] == ident]) == 1
    origen = copy.deepcopy(p.j.encima)
    if muerte:
        with s.contexto():
            p.danar_jugador(q.salud + 1., None)
            p.sis.posesion.vigilar()
    else:
        assert p.sis.posesion.liberar()
    assert p.j.encima == origen + [lotes[0]], "COMPRA_TRANSFERENCIA_UNICA"
    assert L.guardados(q) == [desconocido] and q.muerto is muerte
    assert not I.transferir(p, q)
    assert p.j.encima == origen + [lotes[0]]


def test_procedencia_distinta_no_fusiona_lotes_con_misma_caducidad(robot):
    p, q, l, s = preparar(robot)
    prod = estante(robot, p, s)
    pagar(robot, s)
    primero = copy.deepcopy(L.guardados(q)[0])
    ident, _, gen = NL.firma(p, l)
    p.j.comunidad.negocios_operacion.setdefault("modos", {})[ident] = {"modo": "criminal", "generacion": gen + 1}
    estante(robot, p, s, prod)
    pagar(robot, s)
    assert len(L.guardados(q)) == 2, "COMPRA_PROCEDENCIA_LOTES"
    assert L.guardados(q)[0] == primero and L.guardados(q)[1]["procedencia_negocio"] == NL.procedencia(p, l)
    assert all(o["n"] == 1 and o["cad"] == primero["cad"] for o in L.guardados(q))


def test_nucleo_conserva_su_compra_y_no_recibe_compras_manuales(robot):
    p, q, l, s = preparar(robot)
    prod = estante(robot, p, s)
    pagar(robot, s)
    p.app.cerrar(s)
    assert p.sis.posesion.liberar()
    q.ficha = {"confianza": 100}
    q.salud = 1000
    assert p.sis.nucleo.agregar(q)
    q.tr_bolsillo[L.CLAVE] = [dict(p._lote_de(prod), procedencia_negocio=NL.procedencia(p, l))]
    assert p.sis.posesion.entrar(q) and p.sis.posesion.supervisando()
    antes = copy.deepcopy((q.tr_bolsillo, p.j.encima, p.j.dinero))
    assert CA.actor(p, s) is None and not CA.menu_lotes(p, q)
    assert not I.transferir(p, q)
    assert (q.tr_bolsillo, p.j.encima, p.j.dinero) == antes


def test_veto_del_alma_no_se_presta_al_cliente_poseido(robot):
    p, q, l, s = preparar(robot)
    p.j.locales_vetados[l.id] = {"hasta": p.dia + 2}
    antes = q.dinero
    estante(robot, p, s)
    pagar(robot, s)
    assert q.dinero < antes and L.guardados(q)


def test_fallo_al_preparar_segundo_lote_no_compromete_la_primera_linea(robot, monkeypatch):
    p, q, l, s = preparar(robot, finito=True)
    ofertas = list(CA.ofertas(p, l).values())
    for o in ofertas:
        estante(robot, p, s, o["producto"])
    accion = caja(robot, s)
    antes = copy.deepcopy((q.tr_bolsillo, q.dinero, p.j.comercio_local.datos))
    ultimo = ofertas[-1]["producto"]["id"]
    original_valido = L.valido
    monkeypatch.setattr(L, "valido", lambda partida, lote: lote.get("id") != ultimo and original_valido(partida, lote))
    accion()
    assert (q.tr_bolsillo, q.dinero, p.j.comercio_local.datos) == antes, "COMPRA_PREPARACION_ATOMICA"


def test_compra_caducada_conserva_fecha_y_no_modifica_estadisticas_del_alma(robot):
    p, q, l, s = preparar(robot)
    prod = next(o["producto"] for o in CA.ofertas(p, l).values() if o["producto"].get("caduca", 0) > 0)
    estante(robot, p, s, prod)
    pagar(robot, s)
    lote = copy.deepcopy(L.guardados(q)[0])
    p.dia = lote["cad"] + 1
    antes = fuente(p)
    assert CA.menu_lotes(p, q)
    assert any("caducado" in o.texto for o in p.app.pila[-1].opciones)
    assert L.guardados(q) == [lote] and fuente(p) == antes


def test_lote_desconocido_no_impide_comprar_ni_se_normaliza(robot):
    p, q, l, s = preparar(robot)
    desconocidos = ["registro_del_mod", {"id": "comida_desconocida", "n": 2, "cad": 0, "extra": [1, 2]}]
    q.tr_bolsillo[L.CLAVE] = copy.deepcopy(desconocidos)
    estante(robot, p, s)
    pagar(robot, s)
    assert L.guardados(q)[:2] == desconocidos and len(L.guardados(q)) == 3
    assert len(q.tr_bolsillo["compras_recibos"]) == 1
