"""Tienda ganada a bordo y crecimiento aplicado al impacto real una vez."""
import copy
import json

import pygame
import pytest

from juego import menus_trucos as MT, trucos as T, tienda_portatil as TP, trucos_armas as TA
from juego.menus import Menu
from pruebas.test_182_trucos import _partida, _poner, _enemigo, _elegir, _cerrar


def _tienda(p):
    MT.SUBMENUS["tienda_campana"](p, T.POR_ID["tienda_campana"])
    return p.app.pila[-1]


def test_tienda_aerea_exige_edificios_y_no_baja_ni_cambia_altura(robot):
    p = _partida(robot, vuelo_real=True, necesidades=False, vida_realista=False)
    _poner(p, "ultima_casa_y_tienda")
    v = p.crear_vehiculo("helicoptero", *p.pos(), 0, None)
    p._subir(v, False, callar=True)
    v.alt, v.fase, v.vel = 50., "vuelo", 0.
    assert _tienda(p) is p
    _poner(p, "edificios_desde_vehiculo")
    pose = (v.x,v.y,v.alt,v.fase)
    assert isinstance(_tienda(p), Menu)
    _elegir(robot, "El armario de la tienda")
    p.j.dinero = 73
    _elegir(robot, "Guardar todo el dinero")
    assert p.j.dinero == 0 and p.almacen(TP.STORAGE)["dinero"] == 73
    _elegir(robot, "Sacar el dinero")
    assert p.j.dinero == 73 and p.almacen(TP.STORAGE)["dinero"] == 0
    assert p.j.veh is v and (v.x,v.y,v.alt,v.fase) == pose
    _cerrar(robot)
    p.truco_alternar("ultima_casa_y_tienda")
    p.j.salud = 41
    antes = p.dia*1440+p.reloj
    _tienda(p)
    _elegir(robot,"Descansar")
    assert p.j.salud == p.j.salud_max and p.dia*1440+p.reloj == pytest.approx(antes+T.AJ("tienda_horas")*60)
    assert p.j.veh is v and (v.x,v.y,v.alt,v.fase) == pose


def test_tienda_callbacks_guardado_almacen_y_mochila_revalidan_red_mision(robot, monkeypatch):
    p = _partida(robot)
    _poner(p,"ultima_casa_y_tienda")
    _tienda(p)
    _elegir(robot,"El armario de la tienda")
    menu = p.app.pila[-1]
    accion = next(o.accion for o in menu.opciones if o.texto.startswith("Guardar todo el dinero"))
    saldo = p.j.dinero
    with monkeypatch.context() as m:
        m.setattr(p.app,"enlace",object())
        accion()
    assert p.j.dinero == saldo and p.almacen(TP.STORAGE)["dinero"] == 0
    p.moc_meter("reloj")
    _elegir(robot,"Guardar objetos de la mochila")
    submenu = p.app.pila[-1]
    guardar = next(o.accion for o in submenu.opciones if "Intro lo guarda" in o.texto)
    mochila = copy.deepcopy(p.j.mochila)
    with monkeypatch.context() as m:
        m.setattr(p,"online_activo",lambda: True)
        guardar()
    assert p.j.mochila == mochila and p.almacen(TP.STORAGE)["objetos"] == []
    guardar()
    assert len(p.j.mochila) == len(mochila)-1 and len(p.almacen(TP.STORAGE)["objetos"]) == 1
    _cerrar(robot)
    _tienda(p)
    _elegir(robot,"Guardar la partida")
    ranura = p.app.pila[-1].opciones[0].accion
    escritos = []
    monkeypatch.setattr("juego.menus_partidas.escribir_ranura", lambda *a: escritos.append(a) or True)
    p.mision = {"id":"ocupada"}
    ranura()
    assert not escritos
    p.mision = None
    ranura()
    assert len(escritos) == 1


def test_tienda_armario_guardado_y_nueva_partida_copia_profunda_solo_optin(robot):
    p = _partida(robot)
    _poner(p,"ultima_casa_y_tienda","partida_nueva_con_estudios")
    p.almacen(TP.STORAGE).update(dinero=83,objetos=[{"id":"reloj","robado":False}],armas={"pistola":{"cargador":4,"reserva":19}},sust={"cannabis":3})
    viejo = json.loads(json.dumps(p.j.a_dict()))
    copia = copy.deepcopy(viejo["almacen"][TP.STORAGE])
    p.j.almacen = {}
    assert p.truco_conservar(viejo)
    assert p.j.almacen[TP.STORAGE] == copia
    p.j.almacen[TP.STORAGE]["objetos"].clear()
    assert viejo["almacen"][TP.STORAGE] == copia
    p.j.almacen = {}
    p.cfg["permitir_trucos"] = False
    assert not p.truco_conservar(viejo) and p.j.almacen == {}


def test_tienda_accion_antigua_no_actua_sobre_otro_personaje(robot):
    p = _partida(robot)
    _poner(p,"ultima_casa_y_tienda")
    _tienda(p)
    descanso = p.app.pila[-1].opciones[0].accion
    d = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(d)
    nuevo = p.app.partida
    antes = (nuevo.dia,nuevo.reloj,nuevo.j.salud)
    descanso()
    assert (nuevo.dia,nuevo.reloj,nuevo.j.salud) == antes


def test_tienda_muerte_natural_durante_descanso_no_cura_ni_anuncia_exito(robot,monkeypatch):
    from pruebas.test_ciclo_vida import _base
    from juego import ciclo_vida as C
    p = _base(robot,monkeypatch)
    _poner(p,"ultima_casa_y_tienda")
    c = C.cuerpo(p)
    C._terminal(c,"vejez")
    c["agonia"]["restante"] = .5
    anuncios=[]
    real=p.truco_hecho
    def decir(texto,*args):
        anuncios.append(texto)
        return real(texto,*args)
    monkeypatch.setattr(p,"truco_hecho",decir)
    _tienda(p)
    _elegir(robot,"Descansar")
    assert c["muerto"] and C.estado(p)["muerte_pendiente"]
    assert p.reloj == pytest.approx(.5) and not anuncios


@pytest.mark.parametrize("mapa",[False,True])
def test_crecimiento_explosion_real_una_vez_antes_de_distancia(robot,mapa):
    p = _partida(robot,sin_policia=True)
    _poner(p,"crecer_con_bajas","comer_saciado","invencible")
    if mapa:
        _poner(p,"alcance_mapa")
    p.tru().update(bajas=7,comidas=11,espiritu=0)
    bonus = p.truco_bonus()[0]
    x,y = p.pos()
    q = _enemigo(p,x+50,y,salud=10000)
    v = p.crear_vehiculo("sedan",x+50,y+2,0,None)
    v.salud = 10000
    e = {"x":x+50,"y":y,"z":0.,"radio":10.,"dano":30.,"arma":"granada","t":0.,"tr_alcance":mapa}
    antes = copy.deepcopy(e)
    p._estallar(e)
    assert e == antes
    assert q.salud == pytest.approx(10000-(30+bonus))
    assert v.salud == pytest.approx(10000-(30+bonus)*1.3*(1-.5*2/12))
    ya = p.truco_explosion(e)
    assert p.truco_explosion(ya) is ya and ya["dano"] == 30+bonus
    p.truco_alternar("crecer_con_bajas")
    p.truco_alternar("comer_saciado")
    q.salud=v.salud=10000
    p._estallar(e)
    assert q.salud == 9970 and v.salud == pytest.approx(10000-30*1.3*(1-.5*2/12))


def test_crecimiento_vehiculo_solo_impacto_arma_sin_cambiar_fichas(robot):
    p = _partida(robot,sin_policia=True)
    _poner(p,"crecer_con_bajas","comer_saciado")
    p.tru().update(bajas=5,comidas=9,espiritu=0)
    bonus = p.truco_bonus()[0]
    fichas = copy.deepcopy(p.armas_d)
    v = p.crear_vehiculo("sedan",p.j.x+20,p.j.y,0,None)
    v.salud=10000
    p.danar_vehiculo(v,20,arma_jugador=True)
    assert v.salud == 10000-20-bonus
    p.danar_vehiculo(v,20,responsable=False)
    assert v.salud == 10000-40-bonus
    p.danar_vehiculo(v,0,arma_jugador=True)
    assert v.salud == 10000-40-bonus
    assert p.armas_d == fichas
    p.truco_alternar("crecer_con_bajas")
    p.truco_alternar("comer_saciado")
    p.danar_vehiculo(v,20,arma_jugador=True)
    assert v.salud == 10000-60-bonus
