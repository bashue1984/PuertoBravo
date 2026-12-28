"""Las alarmas de Monteferro y la salida por una cancela afectan al módulo real."""
import copy

import pygame
import pytest

from juego import i18n, identidad_prision as IP, incendios_persistentes as fuego, justicia as J, trucos_mundo
from pruebas.test_181_justicia_carcel import _elegir
from pruebas.test_poblacion_prision import entrar_modulo, guardias
from pruebas.test_plano_prision import _adulto
from pruebas.test_regreso_monteferro import escapar, visitar


def internos(s):
    return [q for q in s.gente if not q.prision_guardia]


def forzar(robot, s, clave):
    z = s.mundo.plano.por_id[clave]
    s.xy = z["x"], z["y"]
    robot.tecla(pygame.K_RETURN)
    _elegir(robot, "Forzar la cerradura")
    robot.frames(75, dt=.1)


@pytest.mark.parametrize("visita", [False, True])
def test_atacar_a_un_guardia_alerta_a_todos_j_conversa_y_mayus_h_termina(robot, visita):
    if visita:
        p, l = escapar(robot)
        s = visitar(robot, p, l)
    else:
        p, s = entrar_modulo(robot)
    p.cfg["policia_dureza"] = "implacable"
    g, otro = guardias(s)
    gente = internos(s)
    inicial = [p.jus_confianza(q.prision_id) for q in gente]
    with s.contexto():
        p.danar_persona(g, 1.)
        assert all(q.hostil and q.estado == "ataca" and q.activo for q in (g, otro))
        assert not s.parte
        confianza = [p.jus_confianza(q.prision_id) for q in gente]
        assert confianza == [min(100, n + J.AJ.entero("charla_confianza")) for n in inicial]
        p.danar_persona(g, 1.)
        assert confianza == [p.jus_confianza(q.prision_id) for q in gente]
    s.objetivo = gente[0]
    robot.tecla(pygame.K_j)
    assert gente[0].nombre in p.app.pila[-1].titulo
    robot.tecla(pygame.K_ESCAPE)
    assert g.hostil and otro.hostil
    s.objetivo = g
    robot.tecla(pygame.K_j)
    assert p.app.pila[-1] is s and g.hostil and otro.hostil
    robot.tecla(pygame.K_h, pygame.KMOD_SHIFT)
    assert not any(q.hostil or q.provocado for q in guardias(s))
    assert s.objetivo is None and (p.jus_preso() is None) == visita
    with s.contexto():
        p.danar_persona(otro, 1.)
        assert g.hostil and otro.hostil
        assert confianza == [p.jus_confianza(q.prision_id) for q in gente]


def test_no_se_atribuye_al_jugador_una_pelea_ajena_ni_se_despierta_al_incapacitado(robot):
    p, s = entrar_modulo(robot)
    g, otro = guardias(s)
    inicial = [p.jus_confianza(q.prision_id) for q in internos(s)]
    otro.ko = 90
    with s.contexto():
        p._cm_autor_npc = internos(s)[0]
        try:
            p.danar_persona(g, 1.)
        finally:
            p._cm_autor_npc = None
        assert not any(q.hostil for q in guardias(s))
        assert inicial == [p.jus_confianza(q.prision_id) for q in internos(s)]
        p.danar_persona(g, 1.)
        assert g.hostil and not otro.hostil and not s.parte


@pytest.mark.parametrize("prologo,puerta", [(True, "oeste"), (False, "este")])
def test_dos_cerraduras_sin_trucos_conservan_las_identidades_y_contactos(robot, prologo, puerta):
    p, s = entrar_modulo(robot) if prologo else _adulto(robot)
    p.cfg["permitir_trucos"] = False
    p.cfg["pacifismo"] = False
    s.ronda = False
    for g in guardias(s):
        g.ko = 120
    gente = internos(s)
    contacto = next(q for q in gente if q.ficha["oficio"] in ("encargos", "banda"))
    p.jus_sumar_confianza(contacto.prision_id, 99)
    queda = next(q for q in gente if q is not contacto)
    queda.ko = 120
    forzar(robot, s, "principal")
    assert s.ingreso["puerta_forzada"] and not p.jus()["fugado"]
    assert any("¡Ahora la cancela!" in t for t in p.app.voz.registro)
    assert all(q in s.gente and not IP.expediente(p, q.prision_id).get("fuga_ayudada") for q in gente)
    salen = [q for q in gente if q is not queda]
    antes = {q: p.jus_confianza(q.prision_id) for q in salen}
    assert min(antes.values()) > 0
    forzar(robot, s, puerta)
    assert p.jus()["fugado"] and not p.jus_preso() and p.j.stats["fugas"] == 1
    assert contacto.prision_id in p.jus()["contactos"]
    for q in salen:
        assert q not in s.gente and q not in s.posiciones and not q.muerto
        assert IP.expediente(p, q.prision_id)["fuga_ayudada"]
        assert p.jus_confianza(q.prision_id) == min(100, antes[q] + J.AJ.entero("favor_confianza"))
    assert [x["id"] for x in p.jus_presos_modulo()] == [queda.prision_id]
    assert not IP.expediente(p, queda.prision_id).get("fuga_ayudada")


@pytest.mark.parametrize("propagable", [True, False])
def test_solo_los_internos_protegidos_confian_al_ver_que_prendes_fuego(robot, propagable):
    p, s = entrar_modulo(robot)
    p.cfg["permitir_trucos"] = True
    if propagable:
        p.truco_alternar(fuego.OPTION)
    def prender(x, propio):
        if propagable:
            fuego.ignite(p, x, 42., owner="player" if propio else guardias(s)[0])
        else:
            trucos_mundo.prender(p, x, 42., "banco", responsable=propio, autor=None if propio else guardias(s)[0])
    with s.contexto():
        q, hostil = internos(s)[:2]
        hostil.hostil = True
        antes, adversario = p.jus_confianza(q.prision_id), p.jus_confianza(hostil.prision_id)
        prender(42., True)
        assert p.jus_confianza(q.prision_id) == antes
        p.truco_alternar("proteger_presos")
        prender(47., False)
        assert p.jus_confianza(q.prision_id) == antes
        prender(53., True)
        confianza = p.jus_confianza(q.prision_id)
        assert confianza > antes and p.jus_confianza(hostil.prision_id) == adversario
        prender(58., True)
        assert p.jus_confianza(q.prision_id) == confianza
        assert sum("¡Qué locura!" in t for t in p.app.voz.registro) == 1
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    nueva = p.app.partida
    sala = nueva.app.pila[-1]
    with sala.contexto():
        trucos_mundo.prender(nueva, 50., 60., "patio")
        assert nueva.jus_confianza(q.prision_id) == confianza


def test_alarma_durante_la_ganzua_y_rendicion_no_gastan_la_herramienta(robot):
    p, s = entrar_modulo(robot)
    p.cfg["pacifismo"] = False
    p.cfg["invulnerable"] = True
    p.cfg["policia_dureza"] = "implacable"
    p.j.objetos["ganzua"] = 1
    s.xy = (50., 36.)
    g, otro = guardias(s)
    s.posiciones[g], s.posiciones[otro] = (50., 40.), (51., 40.)
    with s.contexto():
        p.danar_persona(g, 1.)
    robot.tecla(pygame.K_RETURN)
    _elegir(robot, "Forzar la cerradura")
    for q in guardias(s):
        q.t_disparo = 0
    robot.frames(2, dt=.05)
    assert g.t_disparo > 0 and otro.t_disparo > 0
    robot.tecla(pygame.K_h, pygame.KMOD_SHIFT)
    assert p.app.pila[-1] is s and not g.hostil and not otro.hostil
    assert p.j.objetos["ganzua"] == 1 and not s.ingreso.get("puerta_forzada")


def test_avisos_en_ingles_y_fuga_tras_guardar_en_la_puerta(robot, monkeypatch):
    p, s = entrar_modulo(robot)
    p.cfg["permitir_trucos"] = True
    p.cfg["pacifismo"] = False
    p.truco_alternar("proteger_presos")
    p.truco_alternar("sin_busqueda")
    p.j.objetos["ganzua"] = 2
    anterior = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        assert i18n.cargar("en") == "en"
        robot.tecla(pygame.K_F1)
        assert "Shift+H" in robot.dicho()
        with s.contexto():
            trucos_mundo.prender(p, 44., 42., "bench")
        assert any("crazy" in t for t in p.app.voz.registro)
        s.xy = (50., 36.)
        robot.tecla(pygame.K_RETURN)
        robot.tecla(pygame.K_RETURN)
        robot.frames(35, dt=.1)
        assert s.ingreso.get("puerta_forzada")
        assert any("Now the gate!" in t for t in p.app.voz.registro)
    finally:
        i18n.cargar(anterior)
    antes = {q.prision_id: p.jus_confianza(q.prision_id) for q in internos(s)}
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    nuevo, sala = robot.p, robot.app.pila[-1]
    assert sala.ingreso["puerta_forzada"] and nuevo.j.objetos["ganzua"] == 1
    forzar(robot, sala, "este")
    assert nuevo.jus()["fugado"] and not nuevo.jus_presos_modulo()
    assert all(nuevo.jus_confianza(ident) == min(100, n + J.AJ.entero("favor_confianza")) for ident, n in antes.items())


def test_prisionero_protegido_no_huye_del_fuego_pero_un_hostil_si_sufre_dano(robot):
    p, s = entrar_modulo(robot)
    p.cfg["permitir_trucos"] = True
    p.cfg["bomberos_acuden"] = True
    p.truco_alternar("proteger_presos")
    with s.contexto():
        q, rival = internos(s)[:2]
        rival.hostil = True
        q.x = rival.x = 49.
        q.y = rival.y = 53.
        antes, enemigo = q.salud, rival.salud
        p.vc_incendio(q.x, q.y, "cama", responsable=True)
        p._vc_fuegos_paso(.1)
        assert q.salud == antes and q.estado != "huye"
        assert rival.salud < enemigo
