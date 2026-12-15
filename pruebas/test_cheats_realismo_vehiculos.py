"""Recursos de todos los vehículos locales y reparación del vehículo exacto."""
import copy
import json
import math

import pytest

from juego import combustible as C, realismo as R, realismo_vehiculos as RV, talleres
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner


def test_astillero_183_remolque_conserva_deposito_y_estado_real_comunitario(robot):
    from juego import astillero as A, equipo_especial as E, menus_juego
    from pruebas.test_183_foro_mejoras import _barco, _ir, _elegir
    p = _partida(robot, combustible=True, astillero=True)
    l, emb, b = _barco(p, astillero={"deposito_barco": 1})
    p.j.dinero = 5000
    _ir(robot, p, emb.id)
    menus_juego.lugar(p, emb)
    _elegir(robot, "Zarpar con tu barco")
    v = p.j.veh
    assert C.capacidad(v) == pytest.approx(A.deposito(v.modelo) * 1.35)
    E.estado(v)["chaff"] = 7.
    v.km = 12.5
    v.litros = 0
    assert p.ast_remolque()
    ficha = p.j.barcos[-1]
    assert p.j.barco_actual is None and p.j.veh is None and v not in p.vehiculos
    assert ficha["astillero"] == {"deposito_barco": 1}
    assert ficha["equipo_especial"]["chaff"] == 7. and ficha["km"] == 12.5
    assert ficha["litros"] >= A.AJ("remolque_litros")
    d = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(d)
    q = p.app.partida
    assert q.j.barcos[-1]["equipo_especial"] == ficha["equipo_especial"]
    assert q.j.barcos[-1]["astillero"] == ficha["astillero"]


def _veh(p, ident="sedan", ia="trafico"):
    v = p.crear_vehiculo(ident, p.j.x+2, p.j.y, 0, ia)
    v.vel = v.vel_obj = 10.
    v.ocupado = True
    v.cerrado = False
    v.litros = C.capacidad(v)
    if v.modelo.get("vuela"):
        v.queroseno, v.alt, v.fase = 80., 30., "vuelo"
    if ia == "barco":
        v.destino = (v.x+100,v.y)
    return v


def _paso(p,v,dt=1.,metros=10.):
    RV.antes(p,dt)
    v.x += metros
    RV.despues(p,dt)


@pytest.mark.parametrize("ident", ["sedan","moto","lancha","helicoptero","ferro_mercancias","ferro_tranvia"])
def test_todas_las_clases_gastan_su_recurso_real_y_kilometraje(robot,ident):
    p = _partida(robot,combustible=True,averias=True,vuelo_combustible=True)
    # Resolver el identificador de la moto/barco del catálogo real, también con mods.
    if ident == "moto":
        ident = next(k for k,m in p.modelos.items() if m.get("motor") == "motor_moto")
    if ident == "lancha":
        ident = next(k for k,m in p.modelos.items() if m.get("barco") and not m.get("sin_motor"))
    v = _veh(p,ident)
    litros, queroseno = v.litros,getattr(v,"queroseno",None)
    _paso(p,v)
    assert v.km == pytest.approx(.01)
    if v.modelo.get("vuela"):
        assert 0 < v.queroseno < queroseno and v.litros == 0
    elif C.capacidad(v):
        assert 0 < v.litros < litros
    else:
        assert v.litros == litros == 0


def test_opciones_apagadas_y_tiempo_cero_no_gastan_ni_crean_averias(robot):
    p = _partida(robot,combustible=False,averias=False,vuelo_combustible=False)
    v = _veh(p)
    litros = v.litros
    _paso(p,v)
    assert v.litros == litros and not getattr(v,"km",0)
    p.cfg["combustible"] = p.cfg["averias"] = True
    RV.antes(p,0)
    RV.despues(p,0)
    assert v.litros == litros and not getattr(v,"km",0)
    assert not RV.npc_motor(p,v,0)


@pytest.mark.parametrize("red",["pendiente","servidor","amigos","ajeno","id_cero","id_positivo"])
def test_no_muta_vehiculos_remotos_ni_mundo_conectado(robot,monkeypatch,red):
    p = _partida(robot,combustible=True,averias=True)
    v = _veh(p)
    v.litros = 0.
    if red == "pendiente":
        monkeypatch.setattr(p.app,"enlace",object())
    elif red == "servidor":
        p.en_servidor = True
    elif red == "amigos":
        monkeypatch.setattr(p,"online_activo",lambda:True)
    elif red == "ajeno":
        v.red_dueno = True
    else:
        v.id_red = 0 if red == "id_cero" else 42
    RV.antes(p,1)
    RV.despues(p,1)
    assert not RV.npc_motor(p,v,60)
    assert v.litros == 0 and not getattr(v,"km",0) and not getattr(v,"rv_asistencia",0)


def test_los_trucos_de_combustible_y_reparacion_solo_protegen_el_ocupado(robot):
    p = _partida(robot,combustible=True,averias=True)
    _poner(p,"combustible_infinito","vehiculo_indestructible")
    propio, otro = _veh(p),_veh(p)
    propio.salud = otro.salud = 20.
    p._subir(propio,False,callar=True)
    assert propio.salud == propio.salud_max and otro.salud == 20
    propio.vel = 10.
    fuel = propio.litros
    p.gastar_combustible(propio,1)
    p.rodar(propio,1)
    _paso(p,otro)
    assert propio.litros == fuel and not getattr(propio,"km",0)
    assert otro.litros < C.capacidad(otro) and otro.km > 0 and otro.salud == 20


@pytest.mark.parametrize("ident",["sedan","helicoptero","ferro_mercancias"])
def test_entrar_repara_prestamo_npc_sin_robo_ni_regalar_propiedad(robot,ident):
    p = _partida(robot)
    _poner(p,"vehiculo_indestructible")
    v = _veh(p,ident,"policia")
    v.salud,v.revision_debida,v.rv_averiado = 15.,True,True
    q = Persona("civil",v.x,v.y,"Pasajero")
    v.pasajeros = [q]
    estrellas, robados = p.j.estrellas,p.j.stats["vehiculos_robados"]
    p._subir(v,True,callar=True)
    assert p.j.veh is v and v.salud == v.salud_max
    assert not v.revision_debida and not v.rv_averiado
    assert not v.propio and not v.robado
    assert v.pasajeros == [q] and not q.muerto
    assert p.j.estrellas == estrellas and p.j.stats["vehiculos_robados"] == robados
    ficha = json.loads(json.dumps(p._veh_fuera_dict(v)))
    restaurado = p._veh_de_dict(ficha)
    assert not restaurado.propio and not restaurado.robado


def test_f_real_permite_coche_danado_pero_patrulla_sana_y_opcion_off_no(robot):
    p = _partida(robot)
    v = _veh(p,ia="policia")
    v.vel = 0.
    v.salud = 15.
    p._entrar_salir()
    assert p.j.veh is None
    _poner(p,"vehiculo_indestructible")
    v.salud = v.salud_max
    p._entrar_salir()
    assert p.j.veh is None
    v.salud = 15.
    p._entrar_salir()
    assert p.j.veh is v and v.salud == v.salud_max and not v.propio


def test_componentes_se_gastan_segun_dano_y_no_fabrican_fuel(robot):
    p = _partida(robot)
    v = _veh(p)
    v.vel = 0
    v.salud = v.salud_max/2
    v.pinchada,v.revision_debida,v.rv_averiado = True,True,True
    v.litros = 3.
    n = RV.componentes_necesarios(p,v)
    assert n == 9
    p.j.objetos[RV.COMPONENTES] = n-1
    assert not RV.reparar_con_componentes(p,v)["ok"]
    assert v.salud == v.salud_max/2 and p.j.objetos[RV.COMPONENTES] == n-1
    p.j.objetos[RV.COMPONENTES] = n+4
    r = RV.reparar_con_componentes(p,v)
    assert r["ok"] and r["usados"] == n and p.j.objetos[RV.COMPONENTES] == 4
    assert v.salud == v.salud_max and v.litros == 3 and not v.rv_averiado and not v.pinchada
    assert not RV.reparar_con_componentes(p,v)["ok"] and p.j.objetos[RV.COMPONENTES] == 4


def test_reparacion_al_subir_liquida_solo_objetivo_real_una_vez(robot):
    p = _partida(robot)
    _poner(p,"vehiculo_indestructible")
    v = _veh(p,ia="aparcado")
    v.tag = "grua"
    t = p.trabajo = {"tipo":"grua","fase":"averia","objetivo":v,"hechas":0,"ganado":0,"texto":"Auxilio"}
    antes = p.j.stats.get("servicios",0)
    p._subir(v,False,callar=True)
    assert t["hechas"] == 1 and t["ganado"] > 0 and p.j.stats["servicios"] == antes+1
    assert p.j.veh is v and not v.muerto and t.get("objetivo") is not v
    RV.al_subir(p,v)
    assert t["hechas"] == 1 and p.j.stats["servicios"] == antes+1


def test_npc_agotado_para_y_recibe_solo_auxilio_finito(robot):
    p = _partida(robot,combustible=True,averias=False)
    v = _veh(p)
    v.litros = 0
    dinero = p.j.dinero
    assert RV.npc_motor(p,v,1) and v.vel == 0 and v.litros == 0
    assert RV.npc_motor(p,v,58) and v.litros == 0
    assert RV.npc_motor(p,v,1) and v.litros == min(C.capacidad(v),C.LITROS_ASISTENCIA)
    assert p.j.dinero == dinero and not RV.npc_motor(p,v,1)


def test_aeronave_sin_fuel_desciende_antes_de_asistencia_y_no_pierde_estado(robot):
    p = _partida(robot,vuelo_combustible=True)
    v = _veh(p,"helicoptero")
    v.queroseno = 0.
    assert RV.npc_motor(p,v,.5)
    assert 0 < v.alt < 30 and v.fase == "sin_motor" and not getattr(v,"rv_asistencia",0)
    d = RV.guardar_vehiculo(v,{},movimiento=True)
    otro = _veh(p,"helicoptero")
    RV.cargar_vehiculo(otro,json.loads(json.dumps(d)),movimiento=True)
    assert (otro.alt,otro.queroseno,otro.fase) == (v.alt,0,"sin_motor")
    for _ in range(200):
        RV.npc_motor(p,v,.5)
    assert v.queroseno > 0 and v.alt == 30 and v.fase == "vuelo"


def test_guardado_ambiente_conserva_fuel_cero_km_y_averia_sin_duplicados(robot):
    p = _partida(robot,combustible=True,averias=True)
    v = _veh(p)
    v.litros,v.km,v.km_revision,v.rv_asistencia = 0.,51.234,42.345,27.
    v._rv_servicio = "combustible"
    v._rn_causa_jugador = False
    d = RV.guardar(p,{})
    token = v._rv_id
    RV.cargar(p,json.loads(json.dumps(d)))
    vivos = [q for q in p.vehiculos if not q.muerto and getattr(q,"_rv_id",None) == token]
    assert len(vivos) == 1
    q = vivos[0]
    RV.entrando_mapa(p)
    assert q in p.vehiculos and not q.muerto
    assert (q.litros,q.km,q.km_revision,q.rv_asistencia) == (0.,51.234,42.345,27.)
    assert q._rn_causa_jugador is False
    RV.cambiar_mapa(p)
    guardado = copy.deepcopy(p._rv_mapas)
    assert guardado[p.mundo.id]["vehiculos"][0]["realismo_vehiculo"]["rv_asistencia"] == 27.


def test_tranvia_electrico_necesita_revision_pero_no_combustible(robot):
    p = _partida(robot,combustible=True,averias=True)
    t = {"realismo":{"km":R.aj("revision_km")-.001,"revision":0.,"asistencia":0.}}
    RV.rail_rodar(p,t,2.)
    assert t["realismo"]["asistencia"] == 60.
    assert RV.rail_parado(p,t,30.) and "litros" not in t["realismo"]
    assert RV.rail_parado(p,t,30.)
    assert t["realismo"]["revision"] == t["realismo"]["km"]
    assert not RV.rail_parado(p,t,1.)


def test_fotogramas_reales_pausan_combustible_npc_con_mundo_cero(robot):
    p = _partida(robot,combustible=True,averias=True)
    v = _veh(p)
    _poner(p,"velocidad_mundo")
    p.tru()["velocidad"] = 0
    fuel,xy = v.litros,(v.x,v.y)
    robot.frames(8,dt=.05)
    assert v.litros == fuel and (v.x,v.y) == xy and not getattr(v,"km",0)
    p.tru()["velocidad"] = 100
    robot.frames(8,dt=.05)
    assert v.litros < fuel


def test_repuesto_policial_no_hereda_recurso_de_otro_vehiculo(robot):
    p = _partida(robot,combustible=True)
    viejo = _veh(p,ia="policia")
    viejo.litros = 0.
    ficha = RV._fila(p,viejo)
    p.quitar_vehiculo(viejo)
    nuevo = _veh(p,ia="policia")
    fuel = nuevo.litros
    p._rv_pendientes = [ficha]
    RV._pendientes(p)
    assert nuevo.litros == fuel and not getattr(nuevo,"_rv_id",None)
    nuevo._rv_id = ficha["realismo_vehiculo"]["_rv_id"]
    RV._pendientes(p)
    assert nuevo.litros == 0 and not p._rv_pendientes


def test_guardar_en_hangar_no_restaura_altura_ni_despegue_antiguos(robot):
    p = _partida(robot,vuelo_combustible=True)
    v = _veh(p,"helicoptero")
    v._rv_retomar_alt = 80.
    d = RV.guardar_vehiculo(v,{})
    assert "vuelo_fisico" not in d and "rv_movimiento" not in d
    otro = _veh(p,"helicoptero")
    otro.alt,otro.fase = 0.,"tierra"
    RV.cargar_vehiculo(otro,json.loads(json.dumps(d)))
    assert otro.alt == 0 and otro.fase == "tierra" and not hasattr(otro,"_rv_retomar_alt")
    assert otro.queroseno == v.queroseno


@pytest.mark.parametrize("modelo", ["helicoptero", "avioneta"])
def test_ficha_antigua_solo_recupera_el_vuelo_para_un_actor_en_movimiento(robot, modelo):
    p = _partida(robot, vuelo_combustible=True)
    v = _veh(p, modelo)
    v.fase, v._vl_vel_caida, v._rv_retomar_alt = "caida_libre", 12., 80.
    d = json.loads(json.dumps(RV.guardar_vehiculo(v, {}, movimiento=True)))
    assert d["vuelo_fisico"]["alt"] == 30. and d["rv_movimiento"]["_rv_retomar_alt"] == 80.

    guardado = _veh(p, modelo)
    guardado.alt, guardado.fase, guardado.queroseno = 0., "tierra", 0.
    RV.cargar_vehiculo(guardado, d)
    assert (guardado.alt, guardado.fase, guardado.queroseno) == (0., "tierra", 80.)
    assert not hasattr(guardado, "_rv_retomar_alt") and not getattr(guardado, "_vl_vel_caida", 0.)

    activo = _veh(p, modelo)
    activo.alt, activo.fase = 0., "tierra"
    RV.cargar_vehiculo(activo, d, movimiento=True)
    assert (activo.alt, activo.fase, activo._vl_vel_caida, activo._rv_retomar_alt) == (30., "caida_libre", 12., 80.)
    RV.guardar_vehiculo(guardado, d)
    assert "vuelo_fisico" not in d and "rv_movimiento" not in d


def test_hangar_repostado_y_revisado_prevalece_sobre_copia_auxiliar_al_sacar(robot):
    from pruebas.test_171_vuelo import _vuelo, _aparato
    p = _vuelo(robot)
    p.j.dinero = 100000
    v, campo = _aparato(p)
    v.queroseno, v.salud = 40., v.salud_max * .6
    v._rv_id, v._rv_retomar_alt = "nave-en-hangar", 65.
    assert p.hangar_contratar(campo, False)
    assert p.hangar_guardar(campo, v)
    ficha = p.hangar(campo)["naves"][0]
    assert ficha["realismo_vehiculo"]["queroseno"] == 40.
    assert p.hangar_repostar(ficha) and p.hangar_revisar(ficha)
    assert ficha["queroseno"] == 100. and ficha["salud"] == v.salud_max
    guardado = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(guardado)
    nuevo = robot.p
    campo = nuevo.lugares[campo.id]
    ficha = nuevo.hangar(campo)["naves"][0]
    sacado = nuevo.hangar_sacar(campo, ficha)
    assert sacado is not None and sacado.queroseno == 100.
    assert sacado.salud == sacado.salud_max and sacado.fase == "tierra" and sacado.alt == 0.
    assert not hasattr(sacado, "_rv_retomar_alt") and sacado._rv_id == "nave-en-hangar"
    assert nuevo.hangar_sacar(campo, ficha) is None
    assert len([x for x in nuevo.vehiculos if getattr(x, "_rv_id", None) == "nave-en-hangar"]) == 1


def test_cabina_diesel_y_vehiculo_fisico_comparten_recurso_sin_reset(robot):
    from pruebas.test_cheats_ferrocarril import _servicio
    from juego import trucos_servicio_ferro as SF
    p,c = _servicio(robot,"mercancias")
    p.cfg["combustible"] = p.cfg["averias"] = True
    assert not RV.cabina_antes(c,.1)
    c.sv["realismo_vehiculo"].update(litros=12.345,km=7.891,km_revision=2.345)
    assert SF.sacar(c)
    v = p.j.veh
    assert (v.litros,v.km,v.km_revision) == (12.345,7.891,2.345)
    v.litros,v.km = 8.765,8.901
    RV.vehiculo_a_cabina(c,v)
    assert c.sv["realismo_vehiculo"]["litros"] == 8.765
    assert c.sv["realismo_vehiculo"]["km"] == 8.901
    antes = c.sv["realismo_vehiculo"]["litros"]
    RV.cabina_despues(c,1.,10.)
    assert c.sv["realismo_vehiculo"]["litros"] < antes


def test_prestamo_reparado_devuelve_el_mismo_controlador_al_bajarse(robot):
    p = _partida(robot,combustible=True)
    _poner(p,"vehiculo_indestructible")
    v = _veh(p,ia="trafico")
    v.salud = 15
    p._subir(v,False,callar=True)
    fuel = v.litros
    assert v.ia is None and p.j.veh is v and not v.propio
    p.salir_vehiculo()
    RV.antes(p,1.)
    assert v.ia == "trafico" and v.ocupado and not v.propio and v.litros == fuel
    v.x += 10
    RV.despues(p,1.)
    assert v.litros < fuel


@pytest.mark.parametrize("modelo", ["sedan", "helicoptero"])
def test_equipo_guardado_en_ficha_real_persiste_y_ficha_antigua_limpia_objeto_reutilizado(robot, modelo):
    p = _partida(robot, averias=True)
    campos = ("salud", "salud_max", *RV.NUMEROS, *RV.BOOLEANOS, "fase", "alt")

    def motor(v):
        return {k: (hasattr(v, k), getattr(v, k, None)) for k in campos}

    for recorrido in (0., 10.):
        v = _veh(p, modelo)
        # El kilometraje nace al rodar con averías; un vehículo nuevo no tiene km.
        p.rodar(v, 1., metros=recorrido)
        assert hasattr(v, "km") is bool(recorrido)
        v.equipo_especial = {"chaff": 7.5, "chaff_permanente": True}
        ficha = p._ficha_nave(v) if v.modelo.get("vuela") else p._ficha_garaje(v)
        ficha = json.loads(json.dumps(ficha))
        assert ficha["equipo_especial"] == v.equipo_especial
        q = p._veh_de_dict(ficha, v.x + 20, v.y)
        assert q.equipo_especial == v.equipo_especial and q.equipo_especial is not v.equipo_especial
        assert hasattr(q, "km") is bool(recorrido)
        if recorrido:
            assert q.km == pytest.approx(recorrido / 1000.)
        antes = motor(q)
        antiguo = dict(ficha)
        antiguo.pop("equipo_especial")
        RV.cargar_vehiculo(q, antiguo)
        assert not getattr(q, "equipo_especial", None)
        assert motor(q) == antes
        RV.cargar_vehiculo(q, ficha)
        assert q.equipo_especial == {"chaff": 7.5, "chaff_permanente": True}
        assert motor(q) == antes
