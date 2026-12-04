"""Cuerpos reales: confirmación, muerte nativa y una sola entrega guardada."""
import copy
import pygame
from juego import recoleccion_cuerpos as R, equipo_especial as E, menus_juego as MJ
from pruebas.test_equipo_especial import preparar, enemigo, estallar
from pruebas.test_182_trucos import _elegir, _poner


def test_persona_viva_despierta_no_es_cuerpo_recolectable(robot):
    p=preparar(robot)
    q=enemigo(p)
    antes=copy.deepcopy(p.j.objetos)
    assert not R.valido(p,q) and not R.recoger(p,q)
    R.menu(p)
    assert any(o.texto.startswith("No hay cuerpos") for o in p.app.pila[-1].opciones)
    assert not q.muerto and p.j.objetos==antes


def test_dormido_se_selecciona_y_confirmar_mata_roba_antes_y_entrega_una_vez(robot):
    p=preparar(robot)
    q=enemigo(p)
    q.tr_atacante=True
    _poner(p,"robar_agresores")
    estallar(p,"somnifero",q)
    assert R.valido(p,q) and not q.muerto
    R.menu(p)
    _elegir(robot,"Objetivo real:")
    assert p.objetivo is q
    _elegir(robot,"No, volver")
    assert not q.muerto and not p.j.objetos.get(R.ORGANOS,0)
    _elegir(robot,"Objetivo real:")
    _elegir(robot,"Sí, recolectar")
    from juego import trucos_robo
    assert q.muerto and q._causa_baja_jugador and trucos_robo.tomado(q)
    assert R.tomado(p,q) and (p.j.objetos[R.ORGANOS],p.j.objetos[R.CARNE])==(1,1)
    antes=(p.j.dinero,p.j.stats["enemigos"],p.truco_espiritu())
    assert not R.recoger(p,q)
    assert antes==(p.j.dinero,p.j.stats["enemigos"],p.truco_espiritu())


def test_cadaver_ajeno_no_se_convierte_en_baja_del_jugador_y_guardado_no_duplica(robot):
    p=preparar(robot)
    q=enemigo(p)
    q.agresor=False
    p.herir_por_otro(q,q.salud,None)
    bajas=p.j.stats["enemigos"]
    assert R.valido(p,q) and R.recoger(p,q)
    assert q._causa_baja_jugador is False and p.j.stats["enemigos"]==bajas
    tokens=list(E.estado(p.j)["cuerpos"])
    assert MJ.escribir_ranura(p,"8")
    MJ.cargar(p.app,"8")
    assert E.estado(robot.p.j)["cuerpos"]==tokens
    assert robot.p.j.objetos[R.ORGANOS]==robot.p.j.objetos[R.CARNE]==1
    assert not R.recoger(robot.p,q)  # el actor de la instancia anterior no existe aquí


def test_mercado_negro_vende_solo_unidad_real_y_comida_se_consume_por_via_nativa(robot):
    from juego import inventario, tactica
    p=preparar(robot)
    q=enemigo(p)
    p.herir_por_otro(q,q.salud,None)
    assert R.recoger(p,q)
    p.cfg["mercado_negro"]=True
    dinero=p.j.dinero
    tactica.menu_movil(p)
    _elegir(robot,"Vender órganos:")
    assert p.j.dinero==dinero+R.PRECIO_ORGANO and p.j.objetos[R.ORGANOS]==0
    assert not R.vender(p) and p.j.dinero==dinero+R.PRECIO_ORGANO
    p.cfg["vida_realista"]=True
    p.j.hambre=70
    p.j.salud=70
    inventario.comida(p)
    _elegir(robot,"Comer carne recolectada:")
    assert p.j.objetos[R.CARNE]==0 and p.j.hambre<70 and p.j.salud==80
    assert not R.comer(p)


def test_confirmacion_caducada_red_y_cuerpo_alejado_no_entregan_objetos(robot,monkeypatch):
    p=preparar(robot)
    q=enemigo(p)
    p.herir_por_otro(q,q.salud,None)
    R.confirmar(p,q)
    q.x+=100
    _elegir(robot,"Sí, recolectar")
    assert not R.tomado(p,q) and not p.j.objetos.get(R.ORGANOS)
    q.x-=100
    R.confirmar(p,q)
    monkeypatch.setattr(p.app,"enlace",object())
    _elegir(robot,"Sí, recolectar")
    assert not getattr(q,"cuerpo_recolectado",False)


def test_inventario_interior_recolecta_solo_el_cuerpo_real_de_la_sala(robot):
    from pruebas.test_combate_interiores import preparar as interior, ocupante, abrir
    p,l=interior(robot)
    q=ocupante(p,l)
    E.estado(q)["dormido"]=15
    fuera=enemigo(p,p.j.x,p.j.y)
    fuera.muerto=True
    fuera.nombre="Cadáver exterior"
    s=abrir(p,l)
    s.xy=(50,50)
    s.posiciones[q]=(50,52)
    exterior=p.mundo,p.personas,p.pos()
    robot.tecla(pygame.K_i)
    _elegir(robot,"Cuerpos cercanos")
    assert any(o.texto.startswith("Cliente real:") for o in p.app.pila[-1].opciones)
    assert not any("Cadáver exterior" in o.texto for o in p.app.pila[-1].opciones)
    _elegir(robot,"Cliente real:")
    _elegir(robot,"Sí, recolectar")
    assert q.muerto and R.tomado(p,q) and not R.tomado(p,fuera)
    assert p.j.objetos[R.ORGANOS]==p.j.objetos[R.CARNE]==1
    assert (p.mundo,p.personas,p.pos())==exterior
    assert s._contexto is None and (q.x,q.y)==(l.x,l.y)


def test_confirmacion_de_cuerpo_no_sobrevive_al_cierre_de_su_recinto(robot):
    from pruebas.test_combate_interiores import preparar as interior, ocupante, abrir
    from juego import combate_interiores as CI
    p,l=interior(robot)
    q=ocupante(p,l)
    E.estado(q)["dormido"]=15
    s=abrir(p,l)
    s.xy=(50,50)
    s.posiciones[q]=(50,52)
    robot.tecla(pygame.K_i)
    _elegir(robot,"Cuerpos cercanos")
    _elegir(robot,"Cliente real:")
    accion=next(o.accion for o in p.app.pila[-1].opciones if o.texto.startswith("Sí, recolectar"))
    CI.antes_transicion(p)
    accion()
    assert not q.muerto and not R.tomado(p,q) and not p.j.objetos.get(R.ORGANOS)
    assert not p.j.objetos.get(R.ORGANOS)
