"""Physical mines, saved fires and optional height-free player area effects."""
import copy
import json

import pytest

from juego import minas_persistentes as M, incendios_persistentes as F, riesgos_persistentes as R
from juego import trucos_mundo as TM
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner, _enemigo


@pytest.mark.parametrize("proteccion", ["ninguna", "invulnerable", "invencible"])
def test_fraude_183_usa_dano_real_y_respeta_proteccion_jugador(robot, monkeypatch, proteccion):
    from juego import fraude_seguro as FS
    p = _partida(robot, invulnerable=proteccion == "invulnerable", fraude_seguro="realista")
    if proteccion == "invencible":
        _poner(p, "invencible")
    monkeypatch.setattr(FS.random, "random", lambda: .99)
    v = p.crear_vehiculo("sedan", *p.pos(), 0, "trafico")
    v.vel = FS.AJ("vel_buena")
    p.fs_empezar()
    salud, dinero = p.j.salud, p.j.dinero
    assert p.fs_atropello(v)
    if proteccion == "ninguna":
        assert 0 < p.j.salud < salud
    else:
        assert p.j.salud == salud and not p.j.lesion
    assert p.j.dinero > dinero and p.fs()["veces"] == 1
    assert not p.fs_atropello(v) and p.fs()["veces"] == 1


def _mine(p):
    p.dar_arma("mina_incendiaria", 4)
    p.j.arma = "mina_incendiaria"
    p.j.t_ataque = 0
    p.atacar()
    return M._state(p)


def test_mina_cruce_rapido_lejos_del_jugador_y_una_sola_explosion(robot):
    p = _partida(robot)
    _poner(p, "minas")
    x, y = p.pos()
    state = _mine(p)
    assert len(state["mines"]) == 1
    p.j.x, p.j.y = x + 200, y + 200
    v = p.crear_vehiculo("sedan", x-20, y, 90, "aparcado")
    M.begin(p); M.step(p, 1.1)
    assert state["mines"]
    M.begin(p)
    v.x = x+20
    M.step(p, .1)
    for _ in range(8):
        M.begin(p); M.step(p, .1)
    assert state["detonations"] == 1 and not state["mines"]
    assert v.salud < v.salud_max
    assert F._state(p)["flames"]


@pytest.mark.parametrize("tipo", ["aliado", "perro", "civil"])
def test_mina_cualquier_persona_real_activa_sin_filtro_de_bando(robot, tipo):
    p = _partida(robot)
    _poner(p, "minas")
    x, y = p.pos()
    state = _mine(p)
    p.j.x, p.j.y = x+100, y+100
    M.begin(p); M.step(p, 1.1)
    q = Persona(tipo, x+.2, y, "Contacto")
    p.personas.append(q)
    for _ in range(8):
        M.begin(p); M.step(p, .1)
    assert state["detonations"] == 1


def test_mina_pegada_q_preferente_y_portador_propio_no_la_activa(robot):
    p = _partida(robot)
    _poner(p, "minas", "minas_vehiculos", "armas_desde_vehiculo")
    x, y = p.pos()
    own = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
    p._subir(own, False)
    other = p.crear_vehiculo("sedan", x+8, y, 0, "aparcado")
    p.objetivo = other
    state = _mine(p)
    row = next(iter(state["mines"].values()))
    assert row["carrier"] == other._player_mine_carrier
    p.objetivo = None
    _mine(p)
    assert any(m["carrier"] == own._player_mine_carrier for m in state["mines"].values())
    p.j.garajes.setdefault("garaje_prueba", []).append(p._ficha_garaje(other))
    p.quitar_vehiculo(other)
    for _ in range(20):
        M.begin(p); M.step(p, .1)
    assert state["detonations"] == 0
    R.guardar(p)
    saved = json.loads(json.dumps(p.tru()["minas_estado"]))
    M.load(p, saved)
    assert len(M._state(p)["mines"]) == 2
    M.retirar_vehiculo(p, own)
    assert len(M._state(p)["mines"]) == 1


def test_mina_caida_altura_y_opcion_apagada_conservan_reloj(robot):
    p = _partida(robot, vuelo_real=True)
    p.app.vuelo_en_pruebas = True
    _poner(p, "minas", "armas_desde_vehiculo")
    x,y=p.pos()
    v=p.crear_vehiculo("helicoptero",x,y,0,"aparcado")
    p._subir(v,False)
    v.fase,v.alt="vuelo",100.
    state=_mine(p)
    row=next(iter(state["mines"].values()))
    assert row["land_at"]>4 and row["z"]==0
    q=_enemigo(p,x,y,100)
    M.begin(p); M.step(p,1.)
    assert not state["detonations"]
    p.truco_alternar("minas")
    before=M.dump(p)
    M.begin(p); M.step(p,20.)
    assert M.dump(p)==before
    p.truco_alternar("minas")
    p.j.veh=None; p.j.x,p.j.y=x+100,y+100
    for _ in range(60):
        M.begin(p); M.step(p,.1)
    assert state["detonations"]==1 and q.muerto


def test_mina_sin_testigo_no_denuncia_pero_conserva_causa_y_robo(robot):
    p=_partida(robot)
    _poner(p,"minas","robar_agresores","crecer_con_bajas")
    x,y=p.pos()
    state=_mine(p)
    assert next(iter(state["mines"].values()))["blame"] is False
    p.j.x,p.j.y=x+150,y+150
    q=_enemigo(p,x,y,30,tipo="policia")
    q.tr_atacante=True
    p.j.puntos_busqueda=0
    for _ in range(20):
        M.begin(p); M.step(p,.1)
    assert q.muerto and q.tr_robo_tomado
    assert q._causa_baja_jugador is True
    assert p.j.puntos_busqueda==0
    assert not getattr(p,"_riesgo_sin_testigo",False)


def test_fuego_alcanza_borde_lejano_se_guarda_y_su_extincion_persiste(robot):
    p=_partida(robot,bomberos_acuden=False)
    _poner(p,"fuego_propagable")
    # A small real map shape keeps this deterministic stress case inexpensive;
    # the production grid bounds work, never the eventual extent.
    p.mundo.ancho,p.mundo.alto=90,90
    p.personas=[]; p.vehiculos=[]
    p.j.x,p.j.y=1000,1000
    F.ignite(p,1,1,damage=12,owner="player")
    for _ in range(300):
        F.step(p,.25)
    state=F._state(p)
    assert F._row(p,state,89,89) is not None
    saved=json.loads(json.dumps(F.dump(p)))
    F.load(p,saved)
    assert F.dump(p)==saved
    assert F.extinguish(p,89,89,radius=8,power=100)>0
    quenched=copy.deepcopy(F.dump(p))
    F.load(p,quenched)
    for _ in range(60):
        F.step(p,.25)
    assert F._row(p,F._state(p),89,89) is None
    F.ignite(p,89,89,owner="player")
    F.step(p,.25)
    assert F._row(p,F._state(p),89,89) is not None


def test_fuego_mar_pausa_de_opcion_y_mapa_conservan_estado(robot):
    p=_partida(robot,bomberos_acuden=False)
    _poner(p,"fuego_propagable")
    p.mundo.tipo="mar"
    x,y=p.pos()
    TM.prender(p,x+40,y,"Mar")
    before=F.dump(p)
    assert before
    p.truco_alternar("fuego_propagable")
    F.step(p,10.)
    assert F.dump(p)==before
    p.vc_cambio_mapa()
    assert F.dump(p)==before


def test_extintor_solo_alcanza_altura_real_y_no_causa_dano(robot):
    p=_partida(robot,bomberos_acuden=False,vuelo_real=True)
    p.app.vuelo_en_pruebas=True
    _poner(p,"armas_incendio","fuego_propagable")
    x,y=p.pos()
    v=p.crear_vehiculo("helicoptero",x,y,0,"aparcado")
    v.fase,v.alt="vuelo",100.
    F.burn_vehicle(p,v,damage=12,owner="player")
    F.ignite(p,x,y,owner="player")
    p.dar_arma("extintor",0); p.j.arma="extintor"
    p.objetivo=v
    p.atacar()
    assert v._world_fire_attached
    assert v.salud==v.salud_max
    p._subir(v,False); v.fase,v.alt="vuelo",100.
    _poner(p,"armas_desde_vehiculo")
    p.j.t_ataque=0
    p.atacar()
    assert not v._world_fire_attached
    assert v.salud==v.salud_max


def test_guardado_cifrado_nativo_conserva_minas_fuegos_y_recinto_real(robot, tmp_path):
    from juego import cifrado
    from juego.combate_interiores import Recinto, es_edificio
    p=_partida(robot,bomberos_acuden=False)
    _poner(p,"minas","fuego_propagable")
    exterior=p.mundo
    _mine(p)
    F.ignite(p,p.j.x+40,p.j.y,owner="player")
    l=next(l for l in exterior.lugares.values() if es_edificio(l))
    p.mundo=Recinto(exterior,l)
    p.j.x,p.j.y=50.,50.
    _mine(p)
    F.ignite(p,55.,55.,owner="player")
    interior=p.mundo.id
    p.mundo=exterior
    before_m,before_f=M.dump(p),F.dump(p)
    path=tmp_path/'r.pbs'
    cifrado.escribir_json(str(path),p.a_dict(),cifrado=True)
    M.load(p,{}); F.load(p,{})
    p.cargar_dict(cifrado.leer_json(str(path)))
    assert M.dump(p)==before_m
    assert F.dump(p)==before_f
    assert interior in p._player_mines and interior in p._world_fires
    assert R.mapa(p,"interior:inexistente") is None


def test_apagar_proxy_finita_paga_una_vez_y_expirar_no_paga(robot):
    p=_partida(robot,bomberos_acuden=False)
    _poner(p,"minas")
    x,y=p.pos()
    f=TM.prender(p,x+30,y,"Prueba")
    before=p.j.stats.get("fuegos_apagados",0)
    p.vc_apagar(f,por_ti=True)
    p.vc_apagar(f,por_ti=True)
    assert p.j.stats.get("fuegos_apagados",0)==before+1
    assert not p.vc_fuegos and not F._state(p)["flames"]
    for i in range(36):
        TM.prender(p,20+(i%6)*10,20+(i//6)*10,"Prueba")
    assert len(p.vc_fuegos)<=32
    assert all(f.get("canal") is None for f in p.vc_fuegos)
    p.j.x,p.j.y=1000,1000
    for _ in range(48):
        F.step(p,.25)
    assert not p.vc_fuegos
    assert len(getattr(p,"_world_fire_audio",()))<=4
    assert p.j.stats.get("fuegos_apagados",0)==before+1


def test_autor_no_visto_conserva_baja_sin_provocacion_represalia_ni_blindado(robot,monkeypatch):
    p=_partida(robot)
    _poner(p,"minas","crecer_con_bajas")
    x,y=p.pos()
    q=Persona("banda",x+20,y,"Miembro")
    q.banda="Los Calaveras"
    q.hostil,q.activo,q.provocado=False,False,False
    q.salud=1000
    p.personas.append(q)
    R.con_causa(p,False,p.danar_persona,q,5)
    assert not q.provocado and not q.hostil and not q.activo
    blame=[]
    monkeypatch.setattr(p,"cambiar_rep_banda",lambda *args:blame.append("reputacion"))
    monkeypatch.setattr(p,"guerra_baja",lambda *args:blame.append("guerra"))
    R.con_causa(p,False,p.danar_persona,q,2000)
    assert q.muerto and q._causa_baja_jugador
    assert p.tru()["bajas"]>=1 and not blame
    v=p.crear_vehiculo("blindado",x+300,y,0,"aparcado")
    p.j.puntos_busqueda=0
    R.con_causa(p,False,p.explotar,v)
    assert p.j.puntos_busqueda==0
    assert not getattr(p,"_riesgo_sin_testigo",False)


def test_mina_no_roba_autoria_de_fuego_anterior_y_reparacion_la_limpia(robot):
    from juego import trucos
    p=_partida(robot)
    _poner(p,"minas")
    x,y=p.pos()
    v=p.crear_vehiculo("sedan",x+30,y,0,"aparcado")
    original={"jugador":False,"autor":"anterior","proteger":False,"causa":{"tipo":"otro"}}
    v.salud,v.ardiendo=0,4.
    v._world_fire_owner,v._world_fire_blame=original,True
    R.explosion_mina(p,(v.x,v.y,0.),False)
    assert v._world_fire_owner==original and v._world_fire_blame is True
    trucos.reparar(v)
    assert not hasattr(v,"_world_fire_owner") and not hasattr(v,"_world_fire_blame")
    assert not hasattr(v,"_world_fire_attached")
    v._world_fire_owner,v._world_fire_blame="player",False
    R.cargar_vehiculo(v,{})
    assert not hasattr(v,"_world_fire_owner") and not hasattr(v,"_world_fire_blame")


def test_contacto_pendiente_reenlaza_vehiculo_real_tras_guardar(robot,monkeypatch):
    p=_partida(robot)
    _poner(p,"minas")
    x,y=p.pos()
    _mine(p)
    p.j.x,p.j.y=x+200,y+200
    v=p.crear_vehiculo("sedan",x-20,y,90,"aparcado")
    M.begin(p); M.step(p,1.1)
    with monkeypatch.context() as patch:
        patch.setattr(M,"CONTACT_WORK",0)
        M.begin(p); v.x=x+20; M.step(p,.1)
    saved=json.loads(json.dumps(M.dump(p)))
    ficha=p._ficha_garaje(v)
    old_id=id(v)
    p.quitar_vehiculo(v)
    nuevo=p.crear_vehiculo("sedan",x+20,y,90,"aparcado")
    p.averias_de_dict(nuevo,ficha)
    assert id(nuevo)!=old_id
    R.sincronizar(p)
    M.load(p,saved)
    for _ in range(15):
        M.begin(p); M.step(p,.1)
    assert M._state(p)["detonations"]==1 and nuevo.salud<nuevo.salud_max


@pytest.mark.parametrize("mapwide", [False, True])
def test_mina_altura_capturada_sobrevive_guardado_y_cambio_de_opcion(robot, mapwide):
    p=_partida(robot,vuelo_real=True,bomberos_acuden=False)
    p.app.vuelo_en_pruebas=True
    _poner(p,"minas")
    if mapwide:
        _poner(p,"alcance_mapa")
    x,y=p.pos()
    state=_mine(p)
    row=next(iter(state["mines"].values()))
    assert row["alcance"] is mapwide
    p.j.x,p.j.y=x+200,y+200
    v=p.crear_vehiculo("helicoptero",x,y,0,"aparcado")
    v.fase,v.alt="vuelo",100.
    distant=p.crear_vehiculo("helicoptero",x+100,y,0,"aparcado")
    distant.fase,distant.alt="vuelo",100.
    saved=json.loads(json.dumps(M.dump(p)))
    p.truco_alternar("alcance_mapa")
    M.load(p,saved)
    state=M._state(p)
    assert M._detonate(p,state,row["id"])
    assert (v.salud<v.salud_max) is mapwide
    assert distant.salud==distant.salud_max
    health=v.salud
    assert not M._detonate(p,state,row["id"]) and v.salud==health


def test_fuego_altura_respeta_autor_guardado_y_cadencia_parcial(robot):
    p=_partida(robot,vuelo_real=True,bomberos_acuden=False)
    p.app.vuelo_en_pruebas=True
    _poner(p,"armas_incendio","alcance_mapa")
    x,y=p.pos()
    p.j.x,p.j.y=x+200,y+200
    v=p.crear_vehiculo("helicoptero",x,y,0,"aparcado")
    v.fase,v.alt="vuelo",100.
    npc=Persona("civil",x+40,y,"Causa ajena")
    p.personas.append(npc)
    F.ignite(p,x,y,damage=50,owner=npc)
    F.ignite(p,x,y,damage=12,owner="player")
    F.step(p,.15)
    assert v.salud==v.salud_max
    saved=json.loads(json.dumps(F.dump(p)))
    p.truco_alternar("alcance_mapa")
    F.load(p,saved)
    F.step(p,.1)
    assert v.salud==pytest.approx(v.salud_max-3.)
    F.extinguish(p,x,y,radius=10,power=100)
    F.ignite(p,x,y,damage=50,owner=npc)
    p.truco_alternar("alcance_mapa")
    before=v.salud
    F.step(p,.25)
    assert v.salud==before


def test_extintor_y_manguera_alcance_mapa_apagan_a_distinta_altura(robot):
    p=_partida(robot,vuelo_real=True,bomberos_acuden=False)
    p.app.vuelo_en_pruebas=True
    _poner(p,"armas_incendio","alcance_mapa")
    x,y=p.pos()
    v=p.crear_vehiculo("helicoptero",x,y,0,"aparcado")
    v.fase,v.alt="vuelo",100.
    F.burn_vehicle(p,v,owner="player")
    p.dar_arma("extintor",0); p.j.arma="extintor"
    p.objetivo=None
    # Facing the fire within the ground radius; the aircraft is far above it.
    p.j.rumbo=0
    v.y=y+5
    p.atacar()
    assert not v._world_fire_attached and v.salud==v.salud_max
    truck=p.crear_vehiculo("bomberos",x,y,0,"aparcado")
    p._subir(truck,False)
    F.burn_vehicle(p,v,owner="player")
    p.vc_alternar_manguera()
    p._vc_manguera_paso(1.)
    assert not v._world_fire_attached and v.salud==v.salud_max


def test_incendio_causado_por_pnj_se_guarda_con_identidad_plana(robot):
    from juego import equipo_especial as E
    p=_partida(robot)
    _poner(p,"fuego_propagable","alcance_mapa")
    x,y=p.pos()
    q=Persona("banda",x+30,y,"Autor real")
    q.banda="Los Calaveras"
    p.personas.append(q)
    v=p.crear_vehiculo("sedan",x+20,y,0,"aparcado")
    p.danar_vehiculo(v,100000,responsable=False,autor=q)
    ficha=json.loads(json.dumps(p._ficha_garaje(v)))
    assert ficha["world_burn"]["owner"]==E.fuente_id(q)
    assert ficha["world_burn"]["alcance"] is False
    nuevo=p.crear_vehiculo("sedan",x+50,y,0,"aparcado")
    p.averias_de_dict(nuevo,ficha)
    R.sincronizar(p)
    assert R.autor(p,nuevo._world_fire_owner) is q
    assert not R.jugador(nuevo._world_fire_owner) and nuevo._tr_alcance_area is False
    assert nuevo._gp_causa["banda"]==q.banda


@pytest.mark.parametrize("modelo", ["sedan", "lancha", "helicoptero", "ferro_regional"])
def test_vehiculo_intacto_sigue_ocupacion_frente_fuego_mina_y_explosion(robot, modelo):
    p = _partida(robot, invulnerable=True, bomberos_acuden=False, vuelo_real=True)
    p.app.vuelo_en_pruebas = True
    if modelo == "lancha":
        p.cambiar_mapa("mar", 1200., 800.)
    _poner(p, "vehiculo_indestructible", "fuego_propagable", "minas", "sin_busqueda")
    x, y = p.pos()
    v = p.crear_vehiculo(modelo, x, y, 0, "aparcado")
    v.salud = 20.
    p._subir(v, False, callar=True)
    assert v.salud == v.salud_max                 # reparación real al ocuparlo, incluso si pertenecía a otro
    p.danar_vehiculo(v, 500., responsable=False)
    R.explosion_mina(p, (x, y, 0.), culpable=False)
    assert not F.burn_vehicle(p, v, owner=None)
    F.ignite(p, x, y, damage=18., owner=None)
    F.step(p, .25)
    assert v.salud == v.salud_max and v.ardiendo < 0
    p.explotar(v)                                # también la ruta directa, sin pasar por danar_vehiculo
    assert p.j.veh is v and v in p.vehiculos and not v.muerto
    assert not getattr(v, "_world_fire_attached", None)
    p.salir_vehiculo(forzado=True)
    antes = v.salud
    F.step(p, .25)
    assert v.salud < antes                       # el coche abandonado no conserva ninguna excepción
    otro = p.crear_vehiculo(modelo, x, y, 0, "aparcado")
    otro.salud = 20.
    p._subir(otro, False, callar=True)
    antes = v.salud
    F.step(p, .25)
    assert otro.salud == otro.salud_max and v.salud < antes
    p.truco_alternar("vehiculo_indestructible")
    F.step(p, .25)
    assert otro.salud < otro.salud_max
    assert F.burn_vehicle(p, otro, owner=None)    # apagado no impide ni adjuntar llamas ni destruirlo
    p.explotar(otro)
    assert otro.muerto and otro not in p.vehiculos and p.j.veh is None


def test_choque_real_y_fuego_posterior_sin_perder_salud_con_opcion_de_vehiculo(robot):
    import pygame
    from pruebas.test_cheats import _calle_despejada
    p = _partida(robot, invulnerable=True, fuego_amigo=True, bomberos_acuden=False, motor_al_subir=True)
    _calle_despejada(p)
    _poner(p, "choque_explosivo", "vehiculo_indestructible", "fuego_propagable", "sin_busqueda")
    x, y = p.pos()
    v = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
    p._subir(v, False, callar=True)
    blanco = p.crear_vehiculo("sedan", x, y + 2, 0, "aparcado")
    salud = v.salud
    v.vel, v.rumbo, v.t_choque = 8., 0., 0.
    robot.frames(1, mantener=(pygame.K_UP,), dt=.05)
    assert blanco.muerto and blanco not in p.vehiculos and v.salud == salud
    v.vel, v.en_marcha = 0., False
    robot.frames(90, dt=.05)                     # primer daño y propagación real, no solo el estallido inmediato
    assert F._state(p)["cells"] and v.salud == salud and p.j.veh is v
    p.salir_vehiculo(forzado=True)
    F.step(p, .25)
    assert v.salud < salud


def test_proteccion_ocupacion_guardado_cifrado_no_guarda_inmunidad_en_el_incendio(robot, tmp_path):
    from juego import cifrado
    p = _partida(robot, invulnerable=True, bomberos_acuden=False)
    _poner(p, "vehiculo_indestructible", "fuego_propagable")
    x, y = p.pos()
    v = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
    p._subir(v, False, callar=True)
    F.ignite(p, x, y, owner=None)
    estado = copy.deepcopy(F.dump(p))
    path = tmp_path / "ocupacion.pbs"
    cifrado.escribir_json(str(path), p.a_dict(), cifrado=True)
    robot.app.empezar_partida(cifrado.leer_json(str(path)))
    p, anterior = robot.p, v
    v = p.j.veh
    assert v is not anterior and p.truco("vehiculo_indestructible")
    assert F.dump(p) == estado
    assert all(not fila[3].get("proteger") and "proteccion" not in fila[3]
               for mapa in estado.values() for fila in mapa["cells"].values())
    F.step(p, .25)
    assert v.salud == v.salud_max
    p.salir_vehiculo(forzado=True)
    F.step(p, .25)
    assert v.salud < v.salud_max
    p._subir(v, False, callar=True)
    assert v.salud == v.salud_max
    p.truco_alternar("vehiculo_indestructible")
    F.step(p, .25)
    assert v.salud < v.salud_max


def test_activar_proteccion_a_bordo_repara_fusible_real_y_no_al_otro_coche(robot):
    p = _partida(robot, invulnerable=True, bomberos_acuden=False)
    _poner(p, "fuego_propagable")
    x, y = p.pos()
    v = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
    otro = p.crear_vehiculo("sedan", x + 60, y, 0, "aparcado")
    p._subir(v, False, callar=True)
    p.danar_vehiculo(v, 1000., responsable=False)
    p.danar_vehiculo(otro, 1000., responsable=False)
    assert v.ardiendo > 0 and otro.ardiendo > 0
    _poner(p, "vehiculo_indestructible")
    assert v.salud == v.salud_max and v.ardiendo < 0 and otro.ardiendo > 0
    p.actualizar_vehiculos(8.)
    assert otro.muerto and not v.muerto and p.j.veh is v


def test_cascada_control_no_protege_coche_abandonado_al_cambiar_ocupacion(robot):
    from pruebas.test_cheats_obstaculos import _calle, _control
    from juego import trucos_obstaculos as O, incendios_persistentes as F
    p = _partida(robot, invulnerable=True, bomberos_acuden=False)
    x, y = _calle(p)
    _poner(p, "choque_explosivo", "vehiculo_indestructible", "fuego_propagable", "sin_busqueda")
    v = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
    p._subir(v, False, callar=True)
    c = _control(p, x, y + 4)
    secundario = p.crear_vehiculo("sedan", x, y + 5, 0, "aparcado")
    secundario.salud = 1.
    v.vel, v.t_choque = 8., 0.
    assert O.choque(p, v, c) and secundario.ardiendo > 0
    assert v.salud == v.salud_max
    p.salir_vehiculo(forzado=True)
    otro = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
    p._subir(otro, False, callar=True)
    p.actualizar_vehiculos(5.)
    assert v.vel == 0. and (v.x, v.y) == (x, y)
    F.step(p, .25)                           # los restos dañan al aparcado por el despachador de fuego real
    assert secundario.muerto and v.salud < v.salud_max
    assert otro.salud == otro.salud_max and p.j.veh is otro


@pytest.mark.parametrize("activo", [False, True])
def test_pinchos_averia_y_disparo_a_ruedas_respetan_opcion_y_ocupacion(robot, monkeypatch, activo):
    from juego import trucos as T, persecucion, tuneo
    p = _partida(robot)
    if activo:
        _poner(p, "vehiculo_indestructible")
    v = p.crear_vehiculo("sedan", *p.pos(), 0, "aparcado")
    p._subir(v, False, callar=True)
    monkeypatch.setattr(persecucion.random, "random", lambda: 0.)
    monkeypatch.setattr(tuneo.random, "random", lambda: 0.)
    estadistica = p.j.stats.get("pinchazos_policia", 0)
    p._pol_pisar(v, {"calle": "Calle de prueba"})
    assert bool(getattr(v, "pinchada", False)) is not activo
    assert p.j.stats.get("pinchazos_policia", 0) == estadistica + (not activo)
    T.reparar(v)
    p.tiro_a_ruedas(v)
    assert bool(getattr(v, "reventada", False)) is not activo
    T.reparar(v)
    p.pinchar(v)
    assert bool(getattr(v, "pinchada", False)) is not activo
    T.reparar(v)
    p.salir_vehiculo(forzado=True)
    p.pinchar(v)
    assert v.pinchada                             # la opción puesta no protege el coche aparcado


@pytest.mark.parametrize("activo", [False, True])
@pytest.mark.parametrize("ruta", ["forzoso", "caida", "crucero_dano", "crucero_forzoso", "llegada_dura"])
def test_dano_aereo_directo_respeta_ocupacion_sin_saltar_aterrizaje(robot, activo, ruta):
    from pruebas.test_171_vuelo import _crucero
    p = _partida(robot, vuelo_real=True, invulnerable=True)
    p.app.vuelo_en_pruebas = True
    if activo:
        _poner(p, "vehiculo_indestructible")
    v = p.crear_vehiculo("helicoptero", *p.pos(), 0, "aparcado")
    p._subir(v, False, callar=True)
    v.alt, v.fase = 40., "vuelo"
    salud = v.salud
    if ruta == "forzoso":
        v.forzoso = True
        p._vuelo_toca_tierra(v)
    elif ruta == "caida":
        p._vuelo_caida(v)
    else:
        c = _crucero(robot, p, v, "cala_brava")
        if ruta == "crucero_dano":
            c._dano(20., "Roce de prueba")
            assert c in p.app.pila and not c.hecho
        elif ruta == "crucero_forzoso":
            c._forzoso()
            assert c.hecho and c not in p.app.pila
        else:
            c.duro = True
            c._llegar()
            assert c.hecho and p.mundo.id == "cala_brava" and c not in p.app.pila
    assert (v.salud == salud) is activo
    if ruta != "crucero_dano":
        assert v.fase == "tierra" and v.alt == 0
