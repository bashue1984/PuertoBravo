"""La confianza de cada guardia y su lealtad sobreviven a alarmas, reingresos y rupturas."""
import copy

import pygame
import pytest

from juego import combate_interiores as CI, identidad_prision as IP, justicia as J, nucleo_estado as NE, pactos_penal
from juego import menus_extra, menus_lugares, menus_trucos, trucos
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_pactos_penal import escena, amor
from pruebas.test_poblacion_prision import guardias
from pruebas.test_regreso_monteferro import escapar, visitar


def hablar(robot, s, q):
    s.objetivo = q
    robot.tecla(pygame.K_j)
    assert robot.app.pila[-1].titulo == q.nombre


def invitacion(q):
    return "Invitar al núcleo: " + q.nombre


def test_confianza_sin_pareja_una_vez_por_dia(robot):
    p, s, g, otro, i = escena(robot)
    p.cfg["adultos"] = p.cfg["pareja_familiar"] = False
    n = J.AJ.entero("charla_confianza")
    p.jus_sumar_confianza(g.prision_id, 99 - n)
    hablar(robot, s, g)
    for _ in range(2):
        _elegir(robot, "Charlar con")
        assert p.jus_confianza(g.prision_id) == 99
        assert invitacion(g) not in _textos(robot)
    robot.tecla(pygame.K_ESCAPE)
    p.dia += 1
    hablar(robot, s, g)
    _elegir(robot, "Charlar con")
    assert p.jus_confianza(g.prision_id) == 100 and not p.jus_confianza(otro.prision_id)
    assert invitacion(g) in _textos(robot)
    _elegir(robot, invitacion(g))
    assert IP.del_nucleo(p, g.prision_id) and IP.clave(g.prision_id) not in p.j.relaciones
    assert not IP.del_nucleo(p, otro.prision_id) and p.jus_preso() is s.ingreso
    assert invitacion(g) not in _textos(robot)


@pytest.mark.parametrize("campo,valor", [("afinidad", 100), ("amor", 104), ("afecto", 100), ("confianza", 100)])
def test_invitacion_por_un_solo_vinculo_y_revalidacion(robot, campo, valor):
    p, s, g, otro, i = escena(robot)
    r = p.relacion(IP.clave(otro.prision_id))
    r[campo] = valor
    hablar(robot, s, otro)
    assert invitacion(otro) in _textos(robot)
    r[campo] = 99
    _elegir(robot, invitacion(otro))
    assert not IP.del_nucleo(p, otro.prision_id)
    robot.tecla(pygame.K_ESCAPE)
    r[campo] = valor
    hablar(robot, s, otro)
    _elegir(robot, invitacion(otro))
    assert NE.ficha(p, otro)["vida"] is IP.expediente(p, otro.prision_id)["cuerpo"]
    assert NE.ficha(p, otro)["prision_id"] == otro.prision_id and not NE.miembro(p, g)


def test_no_admite_guardia_hostil_caido_o_fuera_del_recinto(robot):
    p, s, g, otro, i = escena(robot)
    amor(p, g, 100)
    assert not p.sis.nucleo.agregar(g)
    with s.contexto():
        g.hostil = True
        assert not p.sis.nucleo.agregar(g)
        g.hostil = False
        g.ko = 20
        assert not p.sis.nucleo.agregar(g)
        g.ko = 0
        assert p.sis.nucleo.agregar(g) and not p.sis.nucleo.agregar(g)
    assert len(NE.miembros(p)) == 1


def test_lealtad_tras_ruptura_alarma_y_carga_con_hostilidad_antigua(robot):
    p, s, g, otro, i = escena(robot)
    p.jus_sumar_confianza(g.prision_id, 100)
    arma, salud = g.arma, g.salud
    hablar(robot, s, g)
    _elegir(robot, invitacion(g))
    robot.tecla(pygame.K_ESCAPE)
    amor(p, g, 10, "despecho")
    p.jus_sumar_confianza(g.prision_id, -100)
    assert pactos_penal.acordar(p) is False
    with s.contexto():
        p.danar_persona(g, 30.)
        assert g.salud == salud and g.arma == arma and not otro.hostil
        s.alertar_guardias(otro, aislamiento=True)
        assert otro.hostil and not g.hostil
        g.hostil = g.agresor = g.provocado = g.prision_aislamiento = True
        g.estado, g.tipo = "ataca", "enemigo"
        s.turno_prision(g, .1)
        assert not (g.hostil or g.agresor or g.provocado or g.prision_aislamiento)
        assert g.tipo == "civil" and g.estado == "quieto"
    g.hostil = g.prision_aislamiento = True
    g.estado = "ataca"
    s.parte = {"guardia": g.prision_id, "aislamiento": True}
    s.guardar_fuera_de_turno()
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    nuevo = p.app.partida
    sala = nuevo.app.pila[-1]
    aliado, rival = guardias(sala)
    assert IP.del_nucleo(nuevo, g.prision_id) and NE.miembro(nuevo, aliado)
    assert len(NE.miembros(nuevo)) == 1 and aliado.arma == arma
    assert sala.parte is None and rival.hostil
    assert aliado.tipo == "civil" and aliado.estado == "quieto"
    assert not (aliado.hostil or aliado.provocado or aliado.prision_aislamiento)
    hablar(robot, sala, aliado)
    assert invitacion(aliado) not in _textos(robot)


def pedir_salida(robot, p, s, q):
    p.jus_sumar_confianza(q.prision_id, 100)
    hablar(robot, s, q)
    texto = "Pedirle que salga contigo de la prisión"
    assert texto not in _textos(robot)
    _elegir(robot, invitacion(q))
    boton = next(o for o in p.app.pila[-1].opciones if o.texto == texto)
    q.ko = 5
    boton.accion()
    assert not IP.expediente(p, q.prision_id).get("decision_guardia")
    q.ko = 0
    _elegir(robot, texto)
    assert texto not in _textos(robot)
    robot.tecla(pygame.K_ESCAPE)
    boton.accion()


@pytest.mark.parametrize("fuga", [True, False])
def test_decision_y_escolta_con_la_misma_identidad_tras_guardar(robot, fuga):
    p, s, iris, raul, _ = escena(robot)
    p.j.semilla = int(fuga)
    sale, queda = (raul, iris) if fuga else (iris, raul)
    sale.salud = 33
    sale.dinero = 716
    amor(p, sale, 100)
    sale.ficha.update(le_atraen="h", interes=False, solo_amigos=True)
    for q in (sale, queda):
        pedir_salida(robot, p, s, q)
        with s.contexto():
            s.infraccion_prision(q)
            s.anotar_parte(q)
            assert not s.parte and not any(g.hostil for g in guardias(s))
    assert IP.expediente(p, sale.prision_id)["decision_guardia"] == "sale"
    assert IP.expediente(p, queda.prision_id)["decision_guardia"] == "se_queda"
    assert not any(NE.miembro(p, a) for a in p.personas)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = p.app.partida
    if fuga:
        p.jus_fuga_hecha()
        CI.antes_transicion(p)
    else:
        p.dia, p.reloj = p.jus_salida_dia(), J.AJ("salida_hora") * 60
        assert p.jus_revisar()
        robot.tecla(pygame.K_ESCAPE)
    p.sis.infancia.bloquear()
    assert not p.jus_preso()
    for _ in range(2):
        aliados = [a for a in p.personas if NE.miembro(p, a)]
        assert len(aliados) == 1
        a = aliados[0]
        assert a.tipo == "aliado" and a.estado == "sigue" and not getattr(a, "prision_id", None)
        assert a.ciclo_vida is NE.ficha(p, a)["vida"]
        assert a.necesidades_id == sale.necesidades_id and a.nombre == sale.nombre and a.genero == sale.genero
        assert a.arma == sale.arma and a.salud == 33 and a.dinero == 716
        assert a.ficha["le_atraen"] == "h" and not a.ficha["interes"] and a.ficha["solo_amigos"]
        assert not IP.disponible(p, sale.prision_id) and IP.disponible(p, queda.prision_id)
        assert IP.del_nucleo(p, queda.prision_id)
        if fuga:
            a.x, a.y = 58., p.mundo.alto + 7.5
            assert p.mundo.transitable(a.x, a.y)
        p.app.empezar_partida(copy.deepcopy(p.a_dict()))
        p = p.app.partida
    l = p.lugares[J.PRISION]
    p.cambiar_mapa(l.mapa, l.x, l.y)
    s = visitar(robot, p, l)
    assert [g.prision_id for g in guardias(s)] == [queda.prision_id]


def test_guardia_se_une_al_salir_de_visita_y_no_se_duplica(robot):
    p, l = escapar(robot)
    s = visitar(robot, p, l)
    g = guardias(s)[p.j.semilla % 2]
    pedir_salida(robot, p, s, g)
    assert not any(NE.miembro(p, a) for a in p.personas)
    robot.tecla(pygame.K_ESCAPE)
    IP.acompanar_salida(p)
    aliados = [a for a in p.personas if NE.miembro(p, a)]
    assert len(aliados) == 1 and aliados[0].nombre == g.nombre
    assert not IP.disponible(p, g.prision_id) and not p.jus_preso()
    guardia = aliados[0]
    assert IP.escolta_voluntaria(p, guardia)
    robot.tecla(pygame.K_ESCAPE)
    guardia.x, guardia.y = p.pos()
    assert p.persona_para_hablar() is guardia
    for menu in (menus_extra.servicios, lambda p: menus_lugares.taberna(p, next(l for l in p.lugares.values() if l.tipo == "taberna"))):
        contratado = p.crear_aliado()
        menu(p)
        _elegir(robot, "Despedir a")
        assert guardia in p.personas and contratado not in p.personas
        robot.tecla(pygame.K_ESCAPE)
    menus_trucos.SUBMENUS["guardaespaldas"](p, trucos.POR_ID["guardaespaldas"])
    assert "Guardaespaldas: 0" in _textos(robot)
    robot.tecla(pygame.K_LEFT)
    robot.tecla(pygame.K_ESCAPE)
    contratado = p.crear_aliado()
    p.j.dinero = 0
    p._cobrar_negocios()
    assert guardia in p.personas and contratado not in p.personas
