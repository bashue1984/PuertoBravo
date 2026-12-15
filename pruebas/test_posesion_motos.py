"""Moto física, casco comprado y caída sobre el cuerpo canónico, no sobre el alma."""
import copy

import pygame
import pytest

from juego import vehiculo_actor as VA, moto_actor as MA, motos as MT
from juego import ciclo_vida as C, necesidades_npc as N, menus_juego as MJ
from juego import realismo_npc as RN, realismo_vehiculos as RV, inventario_npc as I
from juego import equipo_especial as EE, movimiento_modos as MM
from pruebas.test_posesion_controles import _preparar, _recursos, _pulsar
from pruebas.test_171_calle import _al_descubierto
from pruebas.test_182_trucos import _poner


def preparar(robot):
    p, q = _preparar(robot)
    _poner(p, "vehiculo_indestructible", "combustible_infinito", "invencible", "inmortal")
    p.cfg["combustible"] = True
    p.cfg["movimiento_vehiculo"] = "brujula"
    p.cfg["motor_al_subir"] = True
    p.cfg["caidas_moto"] = "normal"
    p.cfg["atropellos_realistas"] = False
    p.j.objetos[MT.id_casco()] = 1  # No es el casco del NPC.
    assert p.sis.posesion.entrar(q)
    return p, q


def comprar(p, q):
    origen = q.x, q.y
    p.reloj = 12 * 60
    l = next(l for l in p.mundo.lugares.values() if MT.vende_cascos(p, l) and p.lugar_abierto(l))
    q.x, q.y = l.x, l.y
    precio = MT.objeto_casco(p)["precio"]
    q.dinero = I.preparar(p, q)["dinero"] = precio + 19
    fuente = _recursos(p)
    p.sis.posesion.menu()
    opcion = next(o for o in p.app.pila[-1].opciones if o.texto.startswith("Comprar casco para este cuerpo:"))
    opcion.accion()
    assert MA.tiene_casco(q), "MOTO_CASCO_COMPRA_REAL"
    assert q.dinero == I.preparar(p, q)["dinero"] == 19
    assert _recursos(p) == fuente
    p.sis.posesion._cerrar_menus()
    q.x, q.y = origen
    return precio


def montar(robot, p, q, modelo="moto"):
    v = p.crear_vehiculo(modelo, q.x, q.y, 0, "aparcado")
    p.vehiculos[:] = [v]  # Escenario sin tráfico aleatorio; la colisión añadida sigue siendo real.
    v.cerrado, v.ocupado, v.motor_apagado = False, False, False
    v.litros, v.en_marcha = 5., True
    robot.tecla(pygame.K_f)
    assert VA.vehiculo(p, q) is v and v.conductor is q, "MOTO_ADMISION_NATIVA"
    assert v.pasajeros == [q] and q not in p.personas and p.j.veh is None
    return v


def chocar(robot, p, q, v, velocidad=18.):
    otro = p.crear_vehiculo("sedan", v.x, v.y + 2., 0, "aparcado")
    otro.cerrado, otro.ocupado = False, False
    otro.en_marcha, otro.motor_apagado = False, True
    v.rumbo, v.vel, v.t_choque = 0., velocidad, 0.
    robot.frames(1, dt=.05)
    return otro


@pytest.mark.parametrize("modelo", ["moto", "chopper", "moto_electrica", "moto_rayo", "trail", "ciclomotor", "quad"])
def test_mandos_reales_mueven_moto_y_gastan_su_combustible(robot, modelo):
    p, q = preparar(robot)
    v = montar(robot, p, q, modelo)
    fuente, pose = _recursos(p), (p.j.x, p.j.y, p.j.rumbo)
    origen, combustible = (v.x, v.y), v.litros
    assert MT.dos_ruedas(v.modelo) or MT.puede_caer(v.modelo)
    assert not MA.tiene_casco(q)
    _pulsar(p, pygame.K_UP)
    robot.frames(5, dt=.05)
    assert v.y > origen[1] and v.vel > 0
    if p.gasta(v):
        assert v.litros < combustible
    assert (q.x, q.y) == (v.x, v.y) and p.pos() == (q.x, q.y)
    assert MM.dueno(p)[:2] == (q, v)
    assert _recursos(p) == fuente and (p.j.x, p.j.y, p.j.rumbo) == pose


@pytest.mark.parametrize("modelo", ["moto", "chopper", "moto_electrica"])
def test_choque_nativo_desmonta_y_lanza_solo_al_cuerpo(robot, modelo):
    p, q = preparar(robot)
    v = montar(robot, p, q, modelo)
    fuente, pose, salud = _recursos(p), (p.j.x, p.j.y, p.j.rumbo), q.salud
    viejo = VA.guardar(p, v)
    otro = chocar(robot, p, q, v)
    assert getattr(v, "tumbada", False), "MOTO_CAIDA_NATIVA"
    assert q in p.personas and q not in v.pasajeros and VA.vehiculo(p, q) is None
    assert v.conductor is None and v.vel == 0 and v.motor_apagado and not v.en_marcha
    assert 0 < q.salud < salud and otro.salud < otro.salud_max
    assert q.dist(v.x, v.y) > 1., "MOTO_POSICION_TRAS_CAIDA"
    assert p.mundo.transitable(q.x, q.y) and p.pos() == (q.x, q.y)
    assert _recursos(p) == fuente and (p.j.x, p.j.y, p.j.rumbo) == pose
    assert not VA.cargar(p, v, viejo)
    assert sum(a is q for a in N.actores(p)) == 1
    assert not MA.tiene_casco(q)  # Tener casco en el alma no protege al cuerpo.


def test_casco_comprado_reduce_caida_y_se_transfiere_una_sola_vez(robot):
    p, q = preparar(robot)
    v = montar(robot, p, q)
    antes = q.salud
    chocar(robot, p, q, v)
    sin_casco = antes - q.salud
    assert sin_casco > 0
    comprar(p, q)
    # La misma persona vuelve a un tramo equivalente con su casco realmente pagado.
    q.x, q.y = v.x, v.y
    p.vehiculos[:] = [v]
    v.salud, v.motor_apagado, v.en_marcha = v.salud_max, False, True
    robot.tecla(pygame.K_f)
    assert VA.vehiculo(p, q) is v and not v.tumbada
    antes = q.salud
    chocar(robot, p, q, v)
    con_casco = antes - q.salud
    assert 0 < con_casco < sin_casco, "MOTO_CASCO_PROPIO"
    assert con_casco == pytest.approx(sin_casco * (1. - MT.AJ("casco_pct") / 100.))
    cantidad = p.j.objetos[MT.id_casco()]
    assert p.sis.posesion.liberar()
    assert p.j.objetos[MT.id_casco()] == cantidad + 1 and not MA.tiene_casco(q)
    assert not I.transferir(p, q) and p.j.objetos[MT.id_casco()] == cantidad + 1


@pytest.mark.parametrize("bloqueo", ["lejos", "cerrado", "sin_dinero", "otro_cuerpo", "mundo_parado"])
def test_compra_no_usa_distancia_dinero_ni_permisos_del_alma(robot, monkeypatch, bloqueo):
    p, q = preparar(robot)
    p.reloj = 12 * 60
    l = next(l for l in p.mundo.lugares.values() if MT.vende_cascos(p, l) and p.lugar_abierto(l))
    q.x, q.y = l.x, l.y
    precio = MT.objeto_casco(p)["precio"]
    q.dinero = I.preparar(p, q)["dinero"] = precio + 19
    if bloqueo == "lejos":
        q.x += 10.
    elif bloqueo == "cerrado":
        monkeypatch.setattr(p, "lugar_abierto", lambda lugar: False)
    elif bloqueo == "sin_dinero":
        q.dinero = q.tr_bolsillo["dinero"] = 0
    elif bloqueo == "otro_cuerpo":
        assert p.sis.posesion.liberar()
    else:
        monkeypatch.setattr(p, "truco_tiempo", lambda dt: 0.)
    fuente, dinero = _recursos(p), q.dinero
    assert not MA.comprar_casco(p, q)
    assert not MA.tiene_casco(q) and q.dinero == dinero and _recursos(p) == fuente


def test_compra_obsoleta_y_compra_repetida_no_crean_otro_casco(robot):
    p, q = preparar(robot)
    comprar(p, q)
    p.reloj = 12 * 60
    l = next(l for l in p.mundo.lugares.values() if MT.vende_cascos(p, l) and p.lugar_abierto(l))
    q.x, q.y = l.x, l.y
    antes = q.dinero
    assert not MA.comprar_casco(p, q) and q.dinero == antes
    p.sis.posesion.menu()
    accion = next(o.accion for o in p.app.pila[-1].opciones if o.texto.startswith("Comprar casco para este cuerpo:"))
    assert p.sis.posesion.liberar()
    assert p.sis.posesion.entrar(q)
    q.dinero = I.preparar(p, q)["dinero"] = 500
    accion()
    assert not MA.tiene_casco(q) and q.dinero == 500


@pytest.mark.parametrize("nivel,velocidad,cae", [("sin", 18., False), ("leve", 11., False),
                                               ("normal", 10., True), ("realista", 8., True)])
def test_niveles_de_caida_nativos_se_aplican_al_cuerpo(robot, nivel, velocidad, cae):
    p, q = preparar(robot)
    p.cfg["caidas_moto"] = nivel
    v = montar(robot, p, q)
    chocar(robot, p, q, v, velocidad)
    assert bool(getattr(v, "tumbada", False)) is cae
    assert (VA.vehiculo(p, q) is None) is cae


def test_lesion_nativa_se_queda_en_el_npc_y_no_en_el_espiritu(robot, monkeypatch):
    p, q = preparar(robot)
    p.cfg["atropellos_realistas"] = True
    v = montar(robot, p, q)
    fuente, lesion_alma = _recursos(p), copy.deepcopy(p.j.lesion)
    monkeypatch.setattr(MT.random, "random", lambda: 0.)
    chocar(robot, p, q, v)
    assert q.lesion_npc and RN.factor_paso(p, q) < 1.
    assert _recursos(p) == fuente and p.j.lesion == lesion_alma


@pytest.mark.parametrize("modelo", ["avioneta", "helicoptero"])
def test_aeronaves_en_vuelo_no_se_abordan_desde_el_suelo(robot, modelo):
    p, q = preparar(robot)
    v = p.crear_vehiculo(modelo, q.x, q.y, 0, "aparcado")
    v.cerrado, v.ocupado = False, False
    v.alt, v.fase = 60., "vuelo"
    assert not VA.entrar(p, q, v)
    assert not getattr(q, "veh", None) and p.j.veh is None
    assert not getattr(v, "pasajeros", ())


def test_guardado_fresco_conserva_casco_cuerpo_y_moto_antes_y_despues_de_caer(robot):
    p, q = preparar(robot)
    comprar(p, q)
    v = montar(robot, p, q, "chopper")
    cuerpo, moto = C.cuerpo(p, q)["id"], v._rv_id
    bolsa, equipo = copy.deepcopy(q.tr_bolsillo), copy.deepcopy(q.equipo_especial)
    v.litros = 2.25
    assert MJ.escribir_ranura(p, "1") and MJ.cargar(robot.app, "1")
    robot.frames(1, dt=.01)
    p = robot.app.partida
    q = p.sis.posesion.actor()
    v = VA.vehiculo(p, q)
    assert q is not None and C.cuerpo(p, q)["id"] == cuerpo and v is not None and v._rv_id == moto
    assert q.tr_bolsillo == bolsa and q.equipo_especial == equipo and MA.tiene_casco(q)
    assert v.litros <= 2.25 and v.litros > 2.24 and p.j.veh is None
    chocar(robot, p, q, v)
    salud, lugar = q.salud, (q.x, q.y)
    assert v.tumbada and VA.vehiculo(p, q) is None
    assert MJ.escribir_ranura(p, "1") and MJ.cargar(robot.app, "1")
    robot.frames(1, dt=.01)
    p = robot.app.partida
    q = p.sis.posesion.actor()
    vs = [o for o in p.vehiculos if getattr(o, "_rv_id", None) == moto]
    assert len(vs) == 1 and getattr(vs[0], "tumbada", False), "MOTO_CAIDA_PERSISTENTE"
    assert q is not None and C.cuerpo(p, q)["id"] == cuerpo and MA.tiene_casco(q)
    assert q.salud == salud and (q.x, q.y) == lugar and not getattr(q, "veh", None)
    assert sum(C.cuerpo(p, a)["id"] == cuerpo for a in N.actores(p)) == 1
    q.x, q.y = vs[0].x, vs[0].y
    robot.tecla(pygame.K_f)
    assert VA.vehiculo(p, q) is vs[0] and not vs[0].tumbada


def test_pared_real_activa_caida_sin_teletransportar_el_alma(robot):
    p, q = preparar(robot)
    v = montar(robot, p, q)
    # Encuentra la fachada de esta manzana a través del mapa nativo.
    posiciones = [(v.x, v.y + k / 10.) for k in range(1, 200)]
    x, y = next((x, y) for x, y in posiciones
                if p.mundo.transitable(x, y) and p.mundo.superficie(x, y + .8) == "pared")
    v.x, v.y, v.rumbo, v.vel = x, y, 0., 18.
    q.x, q.y = x, y
    fuente, pose = _recursos(p), (p.j.x, p.j.y, p.j.rumbo)
    robot.frames(1, dt=.05)
    assert v.tumbada and VA.vehiculo(p, q) is None and q.salud < 1000., "MOTO_PARED_NATIVA"
    assert p.mundo.transitable(q.x, q.y)
    assert _recursos(p) == fuente and (p.j.x, p.j.y, p.j.rumbo) == pose


def test_jugador_normal_conserva_su_caida_casco_y_estadistica_nativos(robot):
    p = robot.nueva_partida()
    p.cfg["invulnerable"], p.cfg["caidas_moto"], p.cfg["atropellos_realistas"] = False, "normal", False
    p.cfg["conduccion"], p.cfg["sucesos"] = "libre", False
    _al_descubierto(p)
    v = p.crear_vehiculo("moto", p.j.x, p.j.y, 0, None)
    v.cerrado = False
    p._subir(v, False, callar=True)
    p.vehiculos[:] = [v]
    p.crear_vehiculo("sedan", v.x, v.y + 2., 0, "aparcado")
    antes, salud = p.j.stats.get("caidas_moto", 0), p.j.salud
    v.vel = 18.
    robot.frames(1, dt=.05)
    assert p.j.veh is None and v.tumbada and p.j.salud < salud
    assert p.j.stats["caidas_moto"] == antes + 1


def test_control_regresion_detecta_colision_sin_caida(robot, monkeypatch):
    monkeypatch.setattr(MA, "caer", lambda *args, **kwargs: False)
    with pytest.raises(AssertionError, match="MOTO_CAIDA_NATIVA"):
        test_choque_nativo_desmonta_y_lanza_solo_al_cuerpo(robot, "chopper")


def test_control_regresion_detecta_moto_caida_no_guardada(robot, monkeypatch):
    monkeypatch.setattr(RV, "BOOLEANOS", tuple(k for k in RV.BOOLEANOS if k != "tumbada"))
    with pytest.raises(AssertionError, match="MOTO_CAIDA_PERSISTENTE"):
        test_guardado_fresco_conserva_casco_cuerpo_y_moto_antes_y_despues_de_caer(robot)


def test_caida_mortal_entrega_casco_una_vez_y_no_hiere_al_alma(robot):
    p, q = preparar(robot)
    comprar(p, q)
    v = montar(robot, p, q)
    q.salud = 1.
    salud, dinero, equipo = p.j.salud, p.j.dinero, p.j.objetos[MT.id_casco()]
    efectivo = q.dinero
    chocar(robot, p, q, v)
    p.sis.posesion.vigilar()
    assert q.muerto and not p.sis.posesion.activa()
    assert q in p.personas and not getattr(q, "veh", None) and not v.pasajeros
    assert p.j.salud == salud and p.j.dinero == dinero + efectivo
    assert p.j.objetos[MT.id_casco()] == equipo + 1
    assert not I.transferir(p, q) and not p.sis.posesion.liberar()
    assert p.j.objetos[MT.id_casco()] == equipo + 1 and p.j.dinero == dinero + efectivo


def test_buggy_con_motor_de_moto_conserva_exclusion_nativa_de_caida(robot):
    p, q = preparar(robot)
    v = montar(robot, p, q, "buggy")
    assert MT.dos_ruedas(v.modelo) and not MT.puede_caer(v.modelo)
    chocar(robot, p, q, v)
    assert VA.vehiculo(p, q) is v and not getattr(v, "tumbada", False)


@pytest.mark.parametrize("modelo", ["chopper", "bici"])
def test_visita_al_nucleo_no_se_convierte_en_conduccion_forzada(robot, modelo):
    from pruebas.test_posesion_nucleo import miembro
    from pruebas.test_espiritu_acciones import preparar as crear
    p = crear(robot, True)
    q = miembro(p)
    assert p.sis.posesion.entrar(q) and p.sis.posesion.supervisando()
    v = p.crear_vehiculo(modelo, q.x, q.y, 0, "aparcado")
    v.cerrado = False
    antes = copy.deepcopy(q.equipo_especial) if hasattr(q, "equipo_especial") else None
    assert not VA.entrar(p, q, v) and not MA.comprar_casco(p, q)
    assert not getattr(q, "veh", None) and getattr(q, "equipo_especial", None) == antes


def test_menu_del_cuerpo_dentro_del_local_no_compra_equipo_exterior(robot):
    from juego import combate_interiores as CI
    p, q = preparar(robot)
    p.reloj = 12 * 60
    l = p.mundo.lugares["tienda_paco"]
    q.x, q.y = l.x, l.y
    assert CI.entrar_poseido(p) and p._combate_interior is not None
    fuente, dinero = _recursos(p), q.dinero
    p.sis.posesion.menu()
    accion = next(o.accion for o in p.app.pila[-1].opciones if o.texto.startswith("Comprar casco para este cuerpo:"))
    accion()
    assert not MA.tiene_casco(q) and q.dinero == dinero and _recursos(p) == fuente
