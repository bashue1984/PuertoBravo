"""Teclas reales, cotización finita y retirada del vehículo exacto."""
import copy
import json
from types import SimpleNamespace

import pygame
import pytest

from juego import vehicle_conversion as V, vehicle_values as VV, teclado, realismo_vehiculos as RV
from juego import menus_lugares, trucos_mundo as TM, trucos_ferrocarril as TF
from juego.entidades import Jugador, Persona
from juego.menus import Opcion
from juego.pantallas import Viaje, LineaTranvia
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_cheats_ferrocarril import _servicio


def _subir(p, modelo="sedan"):
    v = p.crear_vehiculo(modelo, *p.pos(), 0, None)
    p._subir(v, False, callar=True)
    return v


def test_interruptor_guardado_apagado_red_y_motor_no_cambian_por_tecla(robot, monkeypatch):
    p = _partida(robot)
    v = _subir(p)
    saldo = p.j.dinero
    robot.tecla(pygame.K_BACKQUOTE, pygame.KMOD_SHIFT, unicode="¬")
    assert p.j.veh is v and p.j.dinero == saldo and not p.truco("convertir_vehiculo")
    _poner(p, "convertir_vehiculo")
    guardado = Jugador()
    guardado.de_dict(json.loads(json.dumps(p.j.a_dict())))
    assert "convertir_vehiculo" in guardado.trucos["activos"]
    for atributo in ("en_servidor", "online_activo", "es_anfitrion", "enlace"):
        with monkeypatch.context() as m:
            if atributo == "enlace":
                m.setattr(p.app, atributo, object())
            else:
                m.setattr(p, atributo, True if atributo == "en_servidor" else lambda: True)
            assert not V.convert_occupied(p)[0]
            assert p.j.veh is v and p.j.dinero == saldo and not v.muerto
    p.cfg["permitir_trucos"] = False
    assert not V.convert_occupied(p, action=True)[0]
    assert p.j.veh is v and p.j.dinero == saldo


def test_cada_modelo_real_se_convierte_por_referencia_una_vez_sin_clonar(robot):
    p = _partida(robot, sin_policia=True)
    _poner(p, "convertir_vehiculo")
    modelos = list(p.modelos)
    assert {"sedan", "lancha", "helicoptero", "ferro_regional", "ferro_tranvia", "ferro_mercancias",
            "helicoptero_noticias", "helicoptero_medico"} <= set(modelos)
    for ident in modelos:
        v = _subir(p, ident)
        v.salud = min(3., v.salud_max)
        saldo, precio = p.j.dinero, V.quote(p, v)
        assert precio > 0
        robot.tecla(pygame.K_BACKQUOTE, pygame.KMOD_SHIFT, unicode="¬")
        assert p.j.veh is None and v.muerto and v not in p.vehiculos, ident
        assert p.j.dinero == saldo + precio, ident
        robot.tecla(pygame.K_BACKQUOTE, pygame.KMOD_SHIFT)
        assert p.j.dinero == saldo + precio, ident
    assert p.j.stats["vehiculos_convertidos"] == len(modelos)


def test_reasignacion_y_repeticion_no_venden_el_siguiente_vehiculo(robot):
    p = _partida(robot)
    _poner(p, "convertir_vehiculo")
    assert any(k == pygame.K_BACKQUOTE for k, _, _ in teclado.funciones())
    teclado.cambiar(p.cfg, pygame.K_BACKQUOTE, pygame.K_F8)
    v = _subir(p)
    saldo = p.j.dinero
    ev = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F8, mod=pygame.KMOD_SHIFT, unicode="¬", repeat=False)
    p.app.evento_tecla(ev)
    assert v.muerto and p.j.dinero == saldo + VV.REFERENCE_EUROS["sedan"]
    otro = _subir(p)
    p.app.evento_tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F8, mod=pygame.KMOD_SHIFT, unicode="¬", repeat=True))
    assert p.j.veh is otro and not otro.muerto
    p.app.teclas.discard(pygame.K_BACKQUOTE)
    robot.tecla(pygame.K_F8, pygame.KMOD_SHIFT)
    assert otro.muerto and p.j.dinero == saldo + 2 * VV.REFERENCE_EUROS["sedan"]


@pytest.mark.parametrize("modelo,volar", [("sedan", False), ("sedan", True), ("lancha", True), ("helicoptero", False), ("ferro_tranvia", True)])
def test_teletransporte_motor_apagado_antes_despegue_conserva_carrier(robot, modelo, volar):
    p = _partida(robot, vuelo_real=True, sin_policia=True)
    _poner(p, "teletransporte_u")
    v = _subir(p, modelo)
    if volar:
        _poner(p, "volar_con_cualquiera")
        TM.volar_sincronizar(p)
    v.motor_apagado = True
    fase, alt = getattr(v, "fase", None), getattr(v, "alt", None)
    destino = p.mundo.punto_libre(v.x + 35, v.y + 20)
    p.fijar_gps(*destino, "Destino", callar=True)
    robot.tecla(pygame.K_BACKQUOTE)
    assert p.j.veh is v and p.pos() == (v.x, v.y)
    assert (v.x, v.y) == destino and v.motor_apagado
    assert (getattr(v, "fase", None), getattr(v, "alt", None)) == (fase, alt)
    anterior = (v.x, v.y)
    p.fijar_gps(*p.mundo.punto_libre(v.x + 25, v.y), "Otro", callar=True)
    robot.tecla(pygame.K_u, pygame.KMOD_SHIFT)
    assert p.j.veh is v and (v.x, v.y) != anterior and v.motor_apagado
    assert (getattr(v, "fase", None), getattr(v, "alt", None)) == (fase, alt)


def test_conversion_barco_en_mar_no_remolca_ni_restaura_el_vendido(robot):
    p = _partida(robot)
    _poner(p, "convertir_vehiculo")
    l = next(l for l in p.lugares.values() if l.tipo in ("embarcadero", "muelle") and l.get("a_lugar") and p.lug(l.get("a_lugar")))
    menus_lugares._zarpar(p, l, "lancha", propio={"modelo":"lancha", "nombre":"Propia", "salud":100})
    v = p.j.veh
    assert p.mundo.tipo == "mar"
    mapa, posicion = p.mundo.id, (v.x, v.y)
    saldo = p.j.dinero
    barcos = copy.deepcopy(p.j.barcos)
    robot.tecla(pygame.K_BACKQUOTE, pygame.KMOD_SHIFT)
    assert p.mundo.id == mapa and p.nadando and p.pos() == posicion
    assert p.j.veh is None and p.j.barco_actual is None
    assert p.j.barcos == barcos and v.muerto and p.j.dinero == saldo + VV.REFERENCE_EUROS["lancha"]
    p.nadar(.01)
    assert p.mundo.id == mapa and p.nadando and p.pos() == posicion
    d = json.loads(json.dumps(p.a_dict()))
    assert not d.get("veh") and not d.get("veh_fuera")
    robot.app.empezar_partida(d)
    assert robot.p.j.veh is None and robot.p.j.barcos == barcos
    assert robot.p.mundo.id == mapa and robot.p.pos() == posicion and robot.p.nadando


def test_conversion_retira_identidad_y_cierra_callback_mercado_antiguo(robot):
    p = _partida(robot)
    _poner(p, "convertir_vehiculo", "mercado_vehiculos")
    v = _subir(p)
    p.hacer_mio(v, callar=True)
    otra = p.crear_vehiculo("sedan", v.x + 10, v.y, 0, None)
    p.hacer_mio(otra, callar=True)
    p.ultimo_veh = v
    p.fijar_gps(v.x, v.y, "Vendido", sigue=v, callar=True)
    l = next(iter(p.lugares.values()))
    opciones = TM.opciones_mercado(p, l, Opcion, lambda: None)
    accion = next(o.accion for o in opciones if o.texto.startswith("Mercado de segunda mano: vender"))
    saldo = p.j.dinero
    robot.tecla(pygame.K_BACKQUOTE, pygame.KMOD_SHIFT)
    assert otra in p.vehiculos and p.es_mio(otra) and not p.gps and p.ultimo_veh is not v
    despues = copy.deepcopy(p.tru().get("mercado"))
    accion()
    assert p.j.dinero == saldo + VV.REFERENCE_EUROS["sedan"] and p.tru().get("mercado") == despues
    d = json.loads(json.dumps(p.a_dict()))
    assert not d.get("veh") and all(f.get("n") != v.mio_n for f in d.get("mis_vehiculos", []))


def test_policia_conserva_referencia_real_al_guardar_y_ficha_vieja_limpia(robot):
    p = _partida(robot)
    p._heli_llega()
    v = p.heli["veh"]
    p._subir(v, True, callar=True)
    assert v.conversion_reference == "helicoptero_policia"
    d = RV.guardar_vehiculo(v, {"modelo":"helicoptero"})
    otro = p._veh_de_dict(json.loads(json.dumps(d)), *p.pos())
    assert V.quote(p, otro) == VV.REFERENCE_EUROS["helicoptero_policia"]
    RV.cargar_vehiculo(otro, {"modelo":"helicoptero"})
    assert V.quote(p, otro) == VV.REFERENCE_EUROS["helicoptero"]


@pytest.mark.parametrize("medio,autobus,vuelo,ident", [(None,False,False,"taxi"),(None,True,False,"autobus"),(None,False,True,"helicoptero"),
    ("tren",False,False,"tren"),("tranvia",False,False,"tranvia"),("avion",False,True,"avion_pasajeros"),("avioneta",False,True,"avioneta")])
def test_viaje_publico_real_conversion_y_reasignacion_una_llegada(robot, medio, autobus, vuelo, ident):
    p = _partida(robot)
    _poner(p, "convertir_vehiculo")
    teclado.cambiar(p.cfg, pygame.K_BACKQUOTE, pygame.K_F8)
    p.cfg["teclas_menus"] = False
    llegadas = []
    pantalla = Viaje(p.app, 15, lambda: llegadas.append(p.mundo.id), autobus, "Destino", vuelo, medio)
    p.app.abrir(pantalla)
    saldo = p.j.dinero
    robot.tecla(pygame.K_F8, pygame.KMOD_SHIFT, unicode="¬")
    assert pantalla.hecho and p.app.pila[-1] is p and len(llegadas) == 1
    assert p.j.dinero == saldo + VV.REFERENCE_EUROS[ident]
    assert not V._viaje(p, pantalla)[0] and len(llegadas) == 1
    assert p.j.dinero == saldo + VV.REFERENCE_EUROS[ident]


def test_tranvia_publico_retira_solo_embarcado(robot):
    from juego import transporte
    p = _partida(robot)
    _poner(p, "convertir_vehiculo")
    paradas = p.mundo.linea_tranvia()
    transporte.preparar(p)
    assert len(paradas) > 1 and len(p.tranvias) > 1
    embarcado = transporte.subir(p,paradas[0])
    otro = next(t for t in p.tranvias if t is not embarcado)
    llegadas = []
    def llegar(l,n):
        transporte.bajar(p,l)
        p.teletransportar(l.x,l.y)
        llegadas.append((l.id,n))
    pantalla = LineaTranvia(p.app, paradas, llegar)
    p.app.abrir(pantalla)
    robot.tecla(pygame.K_BACKQUOTE, pygame.KMOD_SHIFT)
    assert llegadas == [(paradas[0].id,1)] and embarcado not in p.tranvias and otro in p.tranvias


@pytest.mark.parametrize("tipo", ["pasajeros", "tranvia", "mercancias"])
def test_cabina_servicio_real_se_convierte_sin_pagar_mision(robot, tipo):
    p, c = _servicio(robot, tipo)
    _poner(p, "convertir_vehiculo")
    saldo = p.j.dinero
    servicios = p.j.stats.get("servicios", 0)
    robot.tecla(pygame.K_BACKQUOTE, pygame.KMOD_SHIFT)
    assert c.hecho and c not in p.app.pila and p.j.veh is None
    assert p.j.stats.get("servicios", 0) == servicios
    assert p.j.dinero == saldo + VV.REFERENCE_EUROS["tranvia" if tipo == "tranvia" else "tren"]
    assert not V._viaje(p,c)[0]


def test_f_fallback_gps_toma_carrier_real_y_q_tiene_prioridad(robot):
    p = _partida(robot)
    _poner(p, "entrar_en_cualquiera")
    x,y = p.pos()
    gps = p.crear_vehiculo("sedan", *p.mundo.punto_libre(x+70,y), 0, None)
    q = p.crear_vehiculo("furgoneta", *p.mundo.punto_libre(x+40,y), 0, None)
    p.fijar_gps(gps.x,gps.y,"Sigue",sigue=gps,callar=True)
    p.objetivo = q
    robot.tecla(pygame.K_f)
    assert p.j.veh is q
    p.objetivo = None
    robot.tecla(pygame.K_f)
    assert p.j.veh is gps
    gps.muerto = True
    p.salir_vehiculo(forzado=True)
    assert not p.truco_entrar()


@pytest.mark.parametrize("tipo", ["pasajeros", "tranvia", "mercancias"])
def test_teletransporte_cabina_llega_a_proxima_real_no_salta_servicios(robot, tipo):
    p,c = _servicio(robot,tipo)
    _poner(p,"teletransporte_u")
    st = c.proxima()
    saldo,tiempo,viajeros,k = p.j.dinero,c.t,c.a_bordo,c.k
    robot.tecla(pygame.K_BACKQUOTE)
    assert p.app.pila[-1] is c and not c.hecho
    assert c.en_anden and c.anden is st and c.s == st["s"] and c.v == 0 and c.mando == 0
    assert c.k == k+1 and c.t == tiempo and c.a_bordo == viajeros
    assert p.j.dinero == saldo and not st.get("abierta")
    assert all(not s["hecha"] for s in c.R["paradas"][c.k:])
    antes = (c.s,c.k,c.llegadas,p.j.dinero)
    c.tecla(SimpleNamespace(key=pygame.K_BACKQUOTE,mod=0,nueva_pulsacion=False))
    assert (c.s,c.k,c.llegadas,p.j.dinero) == antes


def test_teletransporte_trayecto_publico_usa_destino_real_sin_conversion(robot):
    p = _partida(robot)
    _poner(p,"teletransporte_u")
    llamadas=[]
    destino = p.mundo.punto_libre(p.j.x+40,p.j.y)
    def llegada():
        llamadas.append(True)
        p.teletransportar(*destino)
    c = Viaje(p.app,20,llegada,destino="Destino ya elegido",medio="tren")
    p.app.abrir(c)
    saldo = p.j.dinero
    robot.tecla(pygame.K_u,pygame.KMOD_SHIFT)
    assert c.hecho and p.app.pila[-1] is p and p.pos() == destino and llamadas == [True]
    assert p.j.dinero == saldo and not p.j.stats.get("vehiculos_convertidos")
    c.tecla(SimpleNamespace(key=pygame.K_BACKQUOTE,mod=0,nueva_pulsacion=True))
    assert llamadas == [True]


@pytest.mark.parametrize("venta",[False,True])
def test_crucero_real_teletransporte_o_conversion_no_duplica_aeronave(robot,venta):
    from juego.vuelo_pantalla import Crucero
    p = _partida(robot,vuelo_real=True,sin_policia=True)
    p.app.vuelo_en_pruebas=True
    _poner(p,"convertir_vehiculo","teletransporte_u")
    v = _subir(p,"helicoptero")
    p.fijar_gps(v.x+20,v.y,"GPS anterior de la calle")
    destino = next(d for d in p.vuelo_destinos(v) if d["mapa"].id != p.mundo.id)
    c = Crucero(p,v,destino)
    p.app.abrir(c)
    saldo = p.j.dinero
    travesias = p.j.stats.get("travesias",0)
    robot.tecla(pygame.K_BACKQUOTE,pygame.KMOD_SHIFT if venta else 0)
    assert c.hecho and c not in p.app.pila and p.app.pila[-1] is p
    if venta:
        assert p.j.veh is None and v.muerto and v not in p.vehiculos
        assert p.j.dinero == saldo + VV.REFERENCE_EUROS["helicoptero"]
        assert not p.a_dict().get("veh")
    else:
        assert p.j.veh is v and p.vehiculos.count(v) == 1 and not v.muerto
        assert p.mundo.id == destino["mapa"].id and p.j.dinero == saldo
        assert p.j.stats["travesias"] == travesias+1
        c.tecla(SimpleNamespace(key=pygame.K_BACKQUOTE,mod=0,nueva_pulsacion=True))
        assert p.j.stats["travesias"] == travesias+1 and p.j.dinero == saldo


def test_conversion_pasajero_real_sigue_vivo_sin_doble_pago(robot):
    p = _partida(robot)
    _poner(p,"convertir_vehiculo")
    v = _subir(p,"furgoneta")
    q = Persona("civil",v.x,v.y,"Pasajero")
    q.salud=37
    v.pasajeros=[q]
    saldo = p.j.dinero
    robot.tecla(pygame.K_BACKQUOTE,pygame.KMOD_SHIFT)
    assert p.personas.count(q)==1 and not q.muerto and q.salud==37 and not v.pasajeros
    assert p.mundo.transitable(q.x,q.y) and p.j.dinero==saldo+VV.REFERENCE_EUROS["furgoneta"]
