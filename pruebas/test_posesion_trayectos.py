"""Los viajes y los víveres siguen en el mismo cuerpo, sin préstamos del alma."""
import copy

import pygame
import pytest

from juego import ciclo_vida as C, espiritu_estado as E, inventario_npc as I
from juego import compra_actor as CA, inventario_lotes as L, necesidades_npc as N
from juego import trayecto_actor as TA, vehiculo_actor as VA, vuelo as V
from juego.entidades import Objeto
from pruebas.test_182_trucos import _poner
from pruebas.test_interiores_fisicos import elegir
from pruebas.test_posesion_agua import _fuente, _cargar_dict
from pruebas.test_posesion_compras import preparar as tienda, estante, pagar, fuente
from pruebas.test_posesion_controles import _preparar
from pruebas.test_posesion_vuelo import preparar as aeropuerto


def test_compra_fisica_consumida_por_el_cliente_y_entrega_solo_del_resto(robot):
    p, q, l, s = tienda(robot)
    prod = estante(robot, p, s, veces=2)
    pagar(robot, s)
    lote, = L.guardados(q)
    restante = dict(copy.deepcopy(lote), n=1)
    q.hambre = 85.
    dinero, perfil = q.dinero, fuente(p)
    assert CA.menu_lotes(p, q)
    accion = p.app.pila[-1].opciones[0].accion
    robot.tecla(pygame.K_RETURN)
    accion()
    assert q.hambre == pytest.approx(max(0., 85. - prod["hambre"]))
    assert L.guardados(q) == [restante] and q.dinero == dinero and fuente(p) == perfil
    antes = copy.deepcopy(p.j.encima)
    assert p.sis.posesion.liberar()
    accion()
    assert not I.transferir(p, q)
    assert p.j.encima == antes + [restante] and L.guardados(q) == []


def test_bebida_solo_del_cuerpo_y_callbacks_caducados(robot):
    p, q = _preparar(robot)
    assert p.sis.posesion.entrar(q)
    agua = p._lote_de(p.producto("agua_botella"))
    lotes = q.tr_bolsillo[L.CLAVE] = [agua, {"id": "mod_ausente", "n": 1, "cad": 0}]
    q.sed = 75.
    perfil, alivio = fuente(p), p.lote_info(agua)["sed"]
    assert alivio > 0 and CA.menu_lotes(p, q)
    menu = p.app.pila[-1]
    assert menu.opciones[1].accion is None
    obsoleta = menu.opciones[0].accion
    lotes[0] = dict(agua)
    obsoleta()
    assert q.sed == 75. and len(lotes) == 2
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_m)
    elegir(robot, "Compra que lleva este cuerpo")
    robot.tecla(pygame.K_RETURN)
    assert q.sed == max(0., 75. - alivio) and fuente(p) == perfil
    assert lotes == [{"id": "mod_ausente", "n": 1, "cad": 0}]


def _estacion(robot):
    p, q = _preparar(robot)
    _poner(p, "invencible", "inmortal")
    p.cfg["mundo_se_abre"] = p.cfg["mientras_no_estabas"] = False
    p.cfg["horarios"], p.cfg["vida_realista"] = "nada", False
    p.reloj = 12 * 60
    l = p.lugares["puerto_bravo_tren"]
    q.x, q.y = l.x, l.y
    p.personas[:], p.vehiculos[:] = [q], []
    assert p.sis.posesion.entrar(q)
    q.dinero = q.tr_bolsillo["dinero"] = 100
    return p, q


@pytest.mark.parametrize("muerte", [False, True])
def test_pasajero_conserva_cuerpo_billete_y_bienes_hasta_el_fin(robot, muerte):
    p, q = _estacion(robot)
    q.tr_bolsillo[L.CLAVE] = [p._lote_de(p.producto("agua_botella"), 2)]
    bienes = copy.deepcopy(L.guardados(q))
    alma, reloj, dinero, salud = _fuente(p), p.reloj, p.j.dinero, p.j.salud
    mochila = copy.deepcopy(p.j.encima)
    ident = C.cuerpo(p, q)["id"]
    robot.tecla(pygame.K_m)
    elegir(robot, "Viajar en tren con este cuerpo")
    repetir = elegir(robot, "Villaseca, ")
    repetir()
    assert p.app.pila[-1] is p and p.mundo.id == q.mapa == "villaseca"
    assert _fuente(p) == alma and p.j.dinero == dinero and p.reloj == pytest.approx(reloj + 30.)
    assert q.tr_bolsillo["dinero"] == q.dinero == 78 and L.guardados(q) == bienes
    assert p.sis.posesion.actor() is q and not p.truco("invencible")
    p = _cargar_dict(robot, p.a_dict())
    q = p.sis.posesion.actor()
    assert q and _fuente(p) == alma and q.dinero == 78 and L.guardados(q) == bienes
    assert [a for a in N.actores(p) if C.cuerpo(p, a)["id"] == ident] == [q]
    if muerte:
        p.danar_jugador(q.salud + 1., None)
        p.sis.posesion.vigilar()
    else:
        assert p.sis.posesion.liberar()
    assert q.muerto is muerte and p.j.salud == salud and p.j.mapa == "villaseca"
    assert E.en_espiritu(p) and p.truco("invencible") and not p.sis.posesion.activa()
    assert not I.transferir(p, q) and p.j.dinero == dinero + 78 and p.j.encima == mochila + bienes


@pytest.mark.parametrize("causa", ["sin_saldo", "alejado", "detenido", "servicio", "huelga"])
def test_no_hay_billete_sin_viaje(robot, monkeypatch, causa):
    p, q = _estacion(robot)
    assert TA.menu(p, q, None)
    ir = p.app.pila[-1].opciones[0].accion
    if causa == "sin_saldo":
        q.dinero = q.tr_bolsillo["dinero"] = 0
    elif causa == "alejado":
        q.x += 100
    elif causa == "detenido":
        monkeypatch.setattr(p, "truco_tiempo", lambda dt: 0.)
    elif causa == "huelga":
        monkeypatch.setattr(p.sis.mundo_vida, "huelga_transporte", lambda: True)
    else:
        objeto = Objeto("dinero", "Encargo", q.x, q.y)
        objeto.servicio = object()
        p.objetos.append(objeto)
    antes = p.mundo, p.reloj, q.dinero, copy.deepcopy(q.tr_bolsillo)
    ir()
    assert (p.mundo, p.reloj, q.dinero, q.tr_bolsillo) == antes


@pytest.mark.parametrize("muerte", [False, True])
def test_vuelo_directo_aparato_unico_guardado_y_regreso_al_ancla(robot, muerte):
    p, q, v, _ = aeropuerto(robot)
    p.cfg["horarios"] = "nada"
    q.dinero = q.tr_bolsillo["dinero"] = 17
    fuente_inicial, reloj, dinero = _fuente(p), p.reloj, p.j.dinero
    vid, ident, fuel = v._rv_id, C.cuerpo(p, q)["id"], v.queroseno
    datos = next(d for d in p.vuelo_destinos(v) if d["mapa"].id == "cala_brava")
    modelo = V.aeronave(v.modelo)
    robot.tecla(pygame.K_m)
    elegir(robot, "Volar a otra localidad con este cuerpo")
    repetir = elegir(robot, "Cala Brava, ")
    repetir()
    assert p.mundo.id == "cala_brava" and _fuente(p) == fuente_inicial
    assert VA.vehiculo(p, q) is v and v.fase == "tierra" and v.alt == v.vel == 0
    assert v.queroseno == pytest.approx(fuel - 100. * datos["km"] / modelo["autonomia"])
    assert p.reloj == pytest.approx(reloj + 60. * max(.05, datos["km"] / modelo["crucero"]))
    assert p.j.veh is None and p.j.dinero == dinero and q.dinero == 17
    p = _cargar_dict(robot, p.a_dict())
    q = p.sis.posesion.actor()
    assert q and C.cuerpo(p, q)["id"] == ident
    v = VA.vehiculo(p, q)
    assert v and v.pasajeros == [q] and v._rv_id == vid and v.queroseno < fuel
    assert [a for a in p.vehiculos if getattr(a, "_rv_id", None) == vid] == [v]
    if muerte:
        p.herir_por_otro(q, q.salud + 1., None)
        p.sis.posesion.vigilar()
    else:
        assert p.sis.posesion.liberar()
    assert q.muerto is muerte and p.mundo.id == fuente_inicial[0] and _fuente(p) == fuente_inicial
    assert E.en_espiritu(p) and p.truco("invencible") and not p.sis.posesion.activa()
    assert q not in v.pasajeros and v not in p.vehiculos
    assert not I.transferir(p, q) and p.j.dinero == dinero + 17


@pytest.mark.parametrize("causa", ["motor", "queroseno", "altura", "permiso"])
def test_revalidar_vuelo_antes_de_gastar_combustible(robot, causa):
    p, q, v, _ = aeropuerto(robot)
    p.cfg["horarios"] = "nada"
    assert TA.menu(p, q, v)
    ir = p.app.pila[-1].opciones[0].accion
    if causa == "motor":
        v.motor_apagado = True
    elif causa == "queroseno":
        v.queroseno = .001
    elif causa == "altura":
        v.alt, v.fase = 10., "vuelo"
    else:
        p.cfg["permitir_trucos"] = False
    antes = p.mundo, p.reloj, q.dinero, v.queroseno
    ir()
    assert (p.mundo, p.reloj, q.dinero, v.queroseno) == antes
    assert "ancla_aerea" not in p.j.posesion.datos
