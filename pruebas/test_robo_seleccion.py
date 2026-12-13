"""E sigue la elección expresa y los contratos nativos de contenido finito."""
import copy
import math

import pygame
import pytest

from juego import seleccion_robo as S, trucos_robo as R
from juego.entidades import Objeto, Persona
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_cheats_robo import _bolsillo
from pruebas.test_cheats_robo_vehiculos import _objeto_visible
from pruebas.test_tutorial_combate import _empezar_desde_el_movil, _acercarse


def elegir(robot, objetivo, via):
    p = robot.p
    if via == "q":
        p.tru()["cat_objetivo"] = "objetos" if isinstance(objetivo, Objeto) else "personas" if isinstance(objetivo, Persona) else "vehiculos"
        for _ in range(100):
            robot.tecla(pygame.K_q)
            if S.obtener_seleccion(p) is objetivo:
                return
    else:
        p.cfg["radar_filtro"] = "todo"
        for _ in range(100):
            robot.tecla(pygame.K_TAB)
            if S.obtener_seleccion(p) is objetivo:
                if via == "b":
                    # Otra Q posterior no debe ganar a la nueva orden B sobre el radar.
                    p.tru()["cat_objetivo"] = "personas"
                    robot.tecla(pygame.K_q)
                    robot.tecla(pygame.K_b)
                assert S.obtener_seleccion(p) is objetivo
                return
    raise AssertionError((via, objetivo, robot.dicho()))


def partida(robot):
    p = _partida(robot, sin_policia=True)
    _poner(p, "robar_objetivo", "categorias_objetivo")
    p.objetos.clear()
    return p


@pytest.mark.parametrize("via", ["q", "tab", "b"])
@pytest.mark.parametrize("clase", ["persona", "vehiculo", "objeto"])
def test_selecciones_reales_vacian_solo_su_contenido(robot, monkeypatch, via, clase):
    p = partida(robot)
    x, y = p.pos()
    cerca = _bolsillo(Persona("civil", x + 1, y, "No elegido"), arma=None)
    p.personas.append(cerca)
    if clase == "persona":
        objetivo = _bolsillo(Persona("civil", x + 20, y, "Elegido"), dinero=23, arma=None)
        p.personas.append(objetivo)
    elif clase == "vehiculo":
        objetivo = p.crear_vehiculo("sedan", x + 20, y, 0, None)
        objetivo.tr_guantera_tomada = True
        ident = _objeto_visible(objetivo)
    else:
        objetivo = Objeto("dinero", "Dinero real", x + 20, y)
        objetivo.valor = 23
        p.objetos.append(objetivo)
    elegir(robot, objetivo, via)
    saldo, mochila = p.j.dinero, len(p.j.mochila)
    robot.tecla(pygame.K_e)
    assert not R.tomado(cerca) and cerca.dinero == 37
    if clase == "vehiculo":
        assert objetivo.a_la_vista is None and len(p.j.mochila) == mochila + 1
        assert p.j.mochila[-1]["id"] == ident and p.j.dinero == saldo
    else:
        assert p.j.dinero == saldo + 23
    despues = copy.deepcopy((p.j.dinero, p.j.mochila, p.j.armas))
    robot.tecla(pygame.K_e)
    assert (p.j.dinero, p.j.mochila, p.j.armas) == despues


def test_gps_automatico_no_sustituye_tab_y_b_vuelve_a_elegir(robot):
    p = partida(robot)
    x, y = p.pos()
    a = _bolsillo(Persona("civil", x+5, y, "Radar"), dinero=11, arma=None)
    b = _bolsillo(Persona("civil", x+8, y, "Combate"), dinero=17, arma=None)
    p.personas += [a, b]
    elegir(robot, a, "tab")
    p.objetivo = b
    p.fijar_gps(b.x, b.y, b.nombre, sigue=b, cosa=b, callar=True)
    robot.tecla(pygame.K_e)
    assert a.dinero == 0 and b.dinero == 17
    elegir(robot, b, "q")
    robot.tecla(pygame.K_b)
    assert S.obtener_seleccion(p) is a
    robot.tecla(pygame.K_e)
    assert b.dinero == 17


@pytest.mark.parametrize("cambio", ["borrado", "mapa", "cuerpo", "jugador"])
def test_seleccion_obsoleta_no_roba_vecino_ni_objeto_otra_vez(robot, cambio):
    p = partida(robot)
    x,y = p.pos()
    q = Objeto("dinero", "Billete", x+4,y)
    q.valor = 29
    p.objetos.append(q)
    elegir(robot,q,"tab")
    saldo = p.j.dinero
    if cambio == "borrado":
        p.objetos.remove(q)
    elif cambio == "mapa":
        p.mundo = next(m for m in p.mapas.values() if m is not p.mundo)
    elif cambio == "cuerpo":
        p.j.comunidad.ciclo_vida["jugador"] = copy.deepcopy(p.j.comunidad.ciclo_vida["jugador"])
    else:
        p.app.partida = None
    assert S.obtener_seleccion(p) is None
    if cambio != "jugador":
        assert R.objetivo(p)
    else:
        assert not R.objetivo(p)
    assert p.j.dinero == saldo


def test_sin_seleccion_e_conserva_alineacion_y_no_adopta_objetivo_automatico(robot):
    p = partida(robot)
    x,y=p.pos()
    v=p.crear_vehiculo("sedan",x,y,27,None)
    p._subir(v,False,callar=True)
    p.cfg["conduccion"]="libre"
    v.rumbo=27
    q=_bolsillo(Persona("civil",x+3,y,"Automático"),arma=None)
    p.personas.append(q)
    p.objetivo=q
    robot.tecla(pygame.K_e)
    assert v.rumbo == 0 and q.dinero == 37
    elegir(robot,q,"tab")
    v.rumbo=27
    robot.tecla(pygame.K_e)
    assert q.dinero == 0 and v.rumbo == 27


def test_vacio_y_marcador_no_son_otra_victima(robot):
    p=partida(robot)
    x,y=p.pos()
    q=_bolsillo(Persona("civil",x+1,y,"Vacío"),dinero=0,arma="pies")
    p.personas.append(q)
    elegir(robot,q,"tab")
    antes=copy.deepcopy((p.j.dinero,p.j.armas,p.j.mochila))
    robot.tecla(pygame.K_e)
    assert "no queda nada" in robot.dicho()
    assert q.arma == "pies" and (p.j.dinero,p.j.armas,p.j.mochila)==antes
    l=next(l for l in p.mundo.lugares.values() if not p.local_atracable(l))
    p.teletransportar(l.x,l.y)
    elegir(robot,l,"tab")
    robot.tecla(pygame.K_e)
    assert "no queda nada" in robot.dicho() and (p.j.dinero,p.j.armas,p.j.mochila)==antes


def test_caja_seleccionada_usa_atraco_nativo_una_vez_sin_arma(robot):
    p=partida(robot)
    l=next(l for l in p.mundo.lugares.values() if p.local_atracable(l) and not p.caja_de_local(l)["enemigos"])
    p.teletransportar(l.x,l.y)
    p.j.arma="punos"
    caja=p.caja_de_local(l)
    elegir(robot,l,"tab")
    saldo=p.j.dinero
    robot.tecla(pygame.K_e)
    assert p.j.dinero == saldo + int(caja["dinero"]) and p.atracadas[l.id] == p.dia
    assert p.j.stats["atracos_locales"] == 1
    robot.tecla(pygame.K_e)
    assert p.j.dinero == saldo + int(caja["dinero"]) and p.j.stats["atracos_locales"] == 1


def test_muñeco_manual_no_activa_robo_automatico_ni_crea_cartera(robot):
    p=partida(robot)
    _poner(p,"robar_agresores")
    _empezar_desde_el_movil(robot)
    robot.saltar_dialogos()
    robot.frames(5)
    q=p.mision["enemigos"][0]
    assert q.inofensivo
    assert not R.al_atacar(p,q) and not R.antes_de_dano(p,q,1)
    robot.tecla(pygame.K_q)
    saldo=p.j.dinero
    robot.tecla(pygame.K_e)
    assert R.tomado(q) and p.j.dinero == saldo and not q.muerto
    assert p.j.estrellas == 0 and not getattr(q,"provocado",False)
    robot.tecla(pygame.K_e)
    assert p.j.dinero == saldo


def test_robar_no_impide_completar_tutorial_con_recompensa_exacta(robot):
    p = robot.nueva_partida()
    p.cfg["permitir_trucos"] = True
    _poner(p, "robar_objetivo")
    club = p.lugares["club_tiro"]
    assert math.hypot(club.x - p.j.x, club.y - p.j.y) > 300                       # se empieza lejos, junto al bar
    dinero, abatidos = p.j.dinero, p.j.stats["enemigos"]
    _empezar_desde_el_movil(robot)
    assert robot.app.pila[-1] is not p                                            # el diálogo del tutorial
    assert any("galería cerrada del club de tiro" in t for t in robot.app.voz.registro[-6:]), robot.dicho()
    assert p.mundo.id == "galeria_tiro" and p.mundo.tipo == "recinto"             # dentro del club, como dice el narrador (issue 71)
    assert not [x for x in p.personas if not x.muerto and x not in p.mision["enemigos"] and x.tipo != "aliado"]
    robot.saltar_dialogos()
    robot.frames(5)
    assert "bate" in p.j.armas and p.j.arma == "bate" and len(p.mision["enemigos"]) == 1
    assert any("Hay un objetivo de prácticas" in t and "Pulsa Q para fijarlo" in t for t in robot.app.voz.registro[-4:]), robot.dicho()
    e = p.mision["enemigos"][0]
    assert e.dist(*p.pos()) < 40
    # la Q lo fija y dice dónde está
    robot.tecla(pygame.K_q)
    robot.tecla(pygame.K_e)
    robot.frames(2)
    assert any(t.startswith("Fijado: Muñeco de prácticas") for t in robot.app.voz.registro[-5:]) and p.objetivo is e
    assert "No hay enemigos cerca" not in robot.dicho()
    # acercarse con las flechas y pegar con Espacio
    _acercarse(robot, e, 1.8)
    for _ in range(40):
        robot.tecla(pygame.K_SPACE)
        robot.frames(25)
        if e.muerto:
            break
    assert e.muerto and any(t == "Muñeco de prácticas: al suelo." for t in robot.app.voz.registro[-6:]), robot.dicho()
    robot.saltar_dialogos()
    robot.frames(5)
    # las dos dianas, con la pistola
    assert p.j.arma == "pistola" and len(p.mision["enemigos"]) == 2
    assert any("Hay 2 objetivos de prácticas" in t for t in robot.app.voz.registro[-4:])
    for vuelta in range(2):
        robot.tecla(pygame.K_q)
        robot.tecla(pygame.K_e)
        robot.frames(2)
        o = p.objetivo
        assert o is not None and not o.muerto and any(t.startswith("Fijado: Diana de prácticas") for t in robot.app.voz.registro[-5:])
        _acercarse(robot, o, 6)
        for _ in range(60):
            robot.tecla(pygame.K_SPACE)
            robot.frames(20)
            if o.muerto:
                break
        assert o.muerto
        if vuelta == 0:
            assert any(t == "Queda uno. Pulsa Q para fijarlo." for t in robot.app.voz.registro[-5:]), robot.dicho()
        robot.frames(3)
    robot.saltar_dialogos()
    robot.frames(5)
    assert "tut02" in p.completadas and p.mision is None
    assert p.mundo.id == club.mapa and math.hypot(club.x - p.j.x, club.y - p.j.y) < 20   # al acabar, a la puerta del club
    assert p.j.estrellas == 0 and p.j.stats["enemigos"] == abatidos               # muñecos: ni policía ni cuentan como enemigos
    assert p.j.dinero == dinero + 50                                              # la recompensa, y nada de botín por el suelo
    assert "abatido" not in " ".join(robot.app.voz.registro[-60:])



def test_seleccion_no_revive_al_volver_al_mapa_y_los_vacios_la_limpian(robot):
    p=partida(robot)
    l=next(iter(p.mundo.lugares.values()))
    p.teletransportar(l.x,l.y)
    elegir(robot,l,"tab")
    mapa=p.mundo
    otro=next(m for m in p.mapas.values() if m.id != mapa.id and m.tipo == "ciudad")
    p.cambiar_mapa(otro.id,*otro.punto_libre(otro.ancho/2,otro.alto/2))
    p.cambiar_mapa(mapa.id,l.x,l.y)
    assert S.estado(p) == (True,None)
    p.radar_lista=[]
    p.radar_idx=-1
    robot.tecla(pygame.K_b)
    assert S.estado(p) == (False,None)
    p.objetos.clear()
    p.tru()["cat_objetivo"]="objetos"
    robot.tecla(pygame.K_q)
    assert S.estado(p) == (False,None)


@pytest.mark.parametrize("lleno", [False, True])
def test_e_roba_comida_real_a_bolsillo_ya_vacio_sin_duplicar_ni_omitir_consecuencias(robot,monkeypatch,lleno):
    from juego import comida_peligrosa as CP, ciclo_vida as C
    from pruebas.test_171_calle import _al_descubierto
    p=partida(robot)
    p.cfg["comida_peligrosa"]=True
    p.dia=20
    C.cuerpo(p)
    _al_descubierto(p)
    x,y=p.pos()
    q=_bolsillo(Persona("civil",x+3,y,"Custodio"),dinero=0,arma=None)
    q.tr_robo_tomado=q.atracado=True
    q.salud=q.salud_entera=100.
    p.personas.append(q)
    elegir(robot,q,"q")
    l={"id":"sandwich","n":1,"cad":19}
    p.j.encima.append(l)
    assert p.sis.comida_peligrosa.alterar(l)
    l=p.j.encima[-1]
    marca=copy.deepcopy(l["comida_alterada"])
    monkeypatch.setattr(CP.random,"random",lambda:0.)
    assert p.sis.comida_peligrosa.lanzar(l)
    p.eventos.emitir("jugador",dt=2.)
    assert CP.observar_comida(p,q) and not p.j.encima
    saldo=p.j.dinero
    delitos=[]
    delito_nativo=p.delito
    def delito(*args,**kw):
        delitos.append((args,kw))
        return delito_nativo(*args,**kw)
    monkeypatch.setattr(p,"delito",delito)
    if lleno:
        with monkeypatch.context() as m:
            m.setattr(p,"encima_cabe",lambda n:0)
            robot.tecla(pygame.K_e)
            assert CP.observar_comida(p,q) and not p.j.encima and not delitos
    robot.tecla(pygame.K_e)
    assert q.provocado and len(delitos)==1 and "Atracas a Custodio: 0 euros y 1 objetos." in robot.dicho()
    assert len(p.j.encima)==1 and p.j.encima[0]==dict(l,n=1)
    assert p.j.encima[0]["comida_alterada"]==marca and p.j.dinero==saldo and q.dinero==0
    assert CP.observar_comida(p,q) is None
    robot.tecla(pygame.K_e)
    assert len(p.j.encima)==1 and p.j.encima[0]["n"]==1 and p.j.dinero==saldo and len(delitos)==1
    p.sis.comida_peligrosa.tiempo(60)
    assert q.salud==100 and not CP._estado(q).get("efectos")


def test_caja_con_guardias_inicia_mision_sin_regalar_el_dinero(robot):
    p=partida(robot)
    l=next(l for l in p.mundo.lugares.values() if p.local_atracable(l) and p.caja_de_local(l)["enemigos"])
    p.teletransportar(l.x,l.y)
    elegir(robot,l,"tab")
    saldo=p.j.dinero
    robot.tecla(pygame.K_e)
    assert p.mision and p.mision["def"]["id"] == "atraco_local"
    assert p.mision["enemigos"] and p.j.dinero == saldo
    assert p.atracadas[l.id] == p.dia


def test_tab_sin_resultados_limpia_seleccion_anterior(robot):
    p=partida(robot)
    x,y=p.pos()
    o=Objeto("dinero","Billete",x+4,y)
    p.objetos.append(o)
    elegir(robot,o,"q")
    p.objetos.clear()
    p.cfg["radar_filtro"]="objetos"
    robot.tecla(pygame.K_TAB)
    assert S.estado(p)==(False,None)


def test_objeto_decorativo_y_barrera_no_se_convierten_en_botin(robot):
    from juego import trucos_obstaculos as OB
    from pruebas.test_cheats import _calle_despejada
    p=partida(robot)
    x,y=_calle_despejada(p)
    p.teletransportar(x,y)
    o=Objeto("marcador","Señal sin botín",x+5,y)
    o.valor=100
    p.objetos.append(o)
    _poner(p,"obstaculos_jugador")
    for rumbo in (0,90,180,270):
        p.j.rumbo=rumbo
        OB.desplegar(p,"barrera")
        if OB._lista(p):
            break
    assert OB._lista(p)
    barrera=next(q for q in p.objetos if getattr(q,"tr_obstaculo",None) is not None)
    for objeto in (o,barrera):
        elegir(robot,objeto,"tab")
        saldo=p.j.dinero
        robot.tecla(pygame.K_e)
        assert objeto in p.objetos and not getattr(objeto,"recogido",False) and p.j.dinero==saldo
        assert "no queda nada" in robot.dicho()
    assert OB._lista(p)


def test_objeto_valioso_sin_hueco_permanece_y_se_recoge_una_sola_vez(robot,monkeypatch):
    p=partida(robot)
    x,y=p.pos()
    o=Objeto("valor","Reloj real",x+5,y)
    o.item,o.robado="reloj",True
    p.objetos.append(o)
    elegir(robot,o,"q")
    antes=len(p.j.mochila)
    with monkeypatch.context() as m:
        m.setattr(p,"moc_libre",lambda:0)
        robot.tecla(pygame.K_e)
        assert o in p.objetos and not getattr(o,"recogido",False) and len(p.j.mochila)==antes
    robot.tecla(pygame.K_e)
    assert o not in p.objetos and len(p.j.mochila)==antes+1
    assert p.j.mochila[-1]["id"]=="reloj" and p.j.mochila[-1]["robado"]
    robot.tecla(pygame.K_e)
    assert len(p.j.mochila)==antes+1
