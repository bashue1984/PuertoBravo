"""Policías ordinarios y pacíficos en la misma partida, sin mezclar sus decisiones."""
import pygame
import pytest

from juego import policia_personal as PP, navegacion_partida, justicia_npc, necesidades_npc
from juego import charla, denuncias_npc, justicia_entrega
from pruebas.test_171_calle import _persona
from pruebas.test_180_policia import _buscado, _comisaria, _en_coche
from pruebas.test_182_trucos import _partida, _cerrar
from pruebas.test_183_foro856_social import _ajustes


def _agente(p):
    q = _persona(p, "policia", .4, arma="pistola", estado="quieto", t_disparo=0.)
    PP.marcar(p, q)
    return q


def _reclutar(p, q):
    charla.ficha(q)["confianza"] = 100
    assert p.sis.nucleo.agregar(q)
    assert PP.leal(p, q)


def test_agente_leal_no_detiene_ni_sostiene_la_busqueda(robot):
    p = _partida(robot, multas=False)
    _buscado(p, 5)
    q = _agente(p)
    assert not PP.paso(p, q, .4, 19.)
    _reclutar(p, q)
    assert not q.pacifico_espera and not PP.pendiente(p, q)
    assert not p.tm_ve(q, *p.pos(), 80) and not p._agente_cerca(*p.pos(), 80)
    assert not p.pol_hay_contacto() and not p._policia_mirando()
    assert not denuncias_npc._agente_valido(p, q) and not justicia_entrega.agente(p, q)
    assert not p.rendirse()
    p.rendido = {"t": 300., "arresto": 0., "dicho": False}
    assert not PP.interviene(p, q) and not p.agente_detiene(q, .4, 10.)
    assert not p.sis.policia_equipo.rendicion(p.rendido)
    p.rendido = None
    p.actualizar_policia(.5)
    assert p.t_evasion > 0
    p._fin_persecucion()
    assert q in p.personas
    q.x += 60
    p.actualizar_personas(.1)
    assert q in p.personas
    q.x -= 60
    assert p.seguirte(q)
    _buscado(p, 5)
    PP.provocar(p, q)
    p.actualizar_personas(.1)
    assert q.estado == "sigue" and not p.denunciar(q) and not p.pegarte(q)
    assert not PP.paso(p, q, .4, 22.) and not q.hostil and not q.t_arresto
    otro = _agente(p)
    assert justicia_entrega.agente(p, otro) and p.rendirse()


def test_agente_reclutado_no_se_va_con_su_patrulla(robot):
    p = _partida(robot)
    _buscado(p, 3)
    v = _patrulla(p)
    PP.marcar(p, v)
    v.x, v.y = p.pos()
    v.agentes = dict(v.agentes, ocupantes=2)
    q, otro = p.agentes_a_pie(*p.pos(), v)
    _reclutar(p, q)
    assert v.ia == "policia" and p._agentes_cerca()
    assert v.agentes["ocupantes"] == 1
    _reclutar(p, otro)
    assert not p._agentes_cerca()
    assert q.coche is None and otro.coche is None
    p._fin_persecucion()
    assert q in p.personas and otro in p.personas


def test_agente_leal_no_detiene_al_dormir(robot, monkeypatch):
    p = _partida(robot)
    _ajustes(monkeypatch, busqueda_policia=100, policia_pct=0, robo_pct=0, amable_pct=0)
    q = _agente(p)
    _reclutar(p, q)
    _buscado(p, 2)
    detenido = []
    monkeypatch.setattr(p, "detener", lambda *a, **k: detenido.append(True))
    assert p.dc_dormir() and not detenido
    _agente(p)
    _buscado(p, 2)
    assert p.dc_dormir() == "" and detenido


def _patrulla(p):
    antes = len(p.vehiculos)
    for _ in range(20):
        p._llegar_patrulla(*p.pos())
        if len(p.vehiculos) > antes:
            return p.vehiculos[-1]
    pytest.fail("No se pudo colocar la patrulla")


@pytest.mark.parametrize("nivel", [1, 5])
def test_estrellas_sin_agresion_en_comisaria(robot, nivel):
    p = _partida(robot, multas=False)
    l = _comisaria(p)
    p.j.x, p.j.y = l.x, l.y
    _buscado(p, nivel)
    q = _agente(p)
    salud, antes = p.j.salud, p.j.stats["detenciones"]
    robot.frames(145)
    assert not p.transicion and p.j.stats["detenciones"] == antes and p.j.salud == salud
    assert q in p.personas and not q.hostil and q.estado == "quieto" and not q.t_arresto
    assert p.j.estrellas == nivel and not PP.provocado(p, q)


def test_solo_responde_el_agente_atacado_y_se_calma_al_perder_la_busqueda(robot):
    p = _partida(robot)
    _buscado(p, 5)
    uno, dos = _agente(p), _agente(p)
    p.danar_persona(uno, 1)
    p.actualizar_personas(.1)
    assert PP.provocado(p, uno) and uno.hostil and uno.t_disparo > 0
    assert not PP.provocado(p, dos) and not dos.hostil and dos.estado == "quieto"
    p.limpiar_busqueda(False)
    _buscado(p, 1)
    p.actualizar_personas(.1)
    assert not PP.provocado(p, uno) and not uno.hostil and not uno.t_arresto


def test_el_dano_de_otro_no_te_convierte_en_agresor(robot):
    p = _partida(robot)
    _buscado(p, 5)
    q = _agente(p)
    p._cm_autor_npc = _persona(p, "civil")
    p.danar_persona(q, 1)
    p._cm_autor_npc = None
    p.actualizar_personas(.1)
    assert not PP.provocado(p, q) and not q.hostil


def test_patrulla_no_embiste_ni_contagia_a_otra_dotacion(robot):
    p = _partida(robot)
    coche = _en_coche(p)
    coche.vel = 10
    _buscado(p, 5)
    p.t = 3.
    a, b = _patrulla(p), _patrulla(p)
    PP.marcar(p, a)
    PP.marcar(p, b)
    p.actualizar_policia(.1)
    salud = coche.salud
    p._ia_patrulla(a, 3., .1)
    assert coche.salud == salud and not a.hostil and not b.hostil
    p.danar_vehiculo(a, 1, arma_jugador=True)
    p._ia_patrulla(a, 3., .1)
    assert coche.salud < salud
    atacados = p.agentes_a_pie(*p.pos(), a)
    neutrales = p.agentes_a_pie(*p.pos(), b)
    assert atacados and all(PP.provocado(p, q) and q.hostil for q in atacados)
    assert neutrales and all(not q.hostil and q.estado == "quieto" for q in neutrales)


def test_si_embistes_una_patrulla_solo_reacciona_esa_dotacion(robot):
    p = _partida(robot)
    coche = _en_coche(p)
    _buscado(p, 2)
    a, b = _patrulla(p), _patrulla(p)
    PP.marcar(p, a)
    PP.marcar(p, b)
    a.x, a.y, a.vel = coche.x, coche.y + 2, 0.
    p.t, coche.vel, coche.t_choque = 5., 8., 0.
    p._choques_jugador(coche)
    assert a.salud < a.salud_max
    assert PP.provocado(p, a) and not PP.provocado(p, b)


def test_los_agentes_del_control_siguen_el_operativo_habitual(robot):
    p = _partida(robot)
    _buscado(p, 5)
    x, y = p.pos()
    p._pol_control_agentes(dict(agentes=False, x=x, y=y))
    grupo = [q for q in p.personas if q.tipo == "policia"]
    assert grupo and all(q.hostil and q.estado == "ataca" and not PP.pacifico(p, q) for q in grupo)


def test_no_entra_en_el_local_un_agente_que_no_ha_sido_provocado(robot):
    p = _partida(robot, calle_ausencia="seguir")
    _buscado(p, 5)
    q = _agente(p)
    visitas = p.sis.interiores_fisicos.visitas
    assert not visitas._persigue(q, p.j)
    PP.provocar(p, q)
    assert visitas._persigue(q, p.j)


def test_las_dos_dotaciones_se_distinguen_en_radar_y_al_bajarse(robot):
    p = _partida(robot, radar_filtro="todo")
    _buscado(p, 5)
    a, b = _patrulla(p), _patrulla(p)
    a.x, a.y = b.x, b.y = p.pos()
    a.vel = b.vel = 0.
    p.actualizar_policia(.1)
    assert a.hostil and not b.hostil and PP.pacifico(p, b)
    filas = {o: texto for texto, _, _, o in p._radar_construir() if o in (a, b)}
    assert "pacíficos" not in filas[a] and filas[b].count("Vehículo policial con agentes pacíficos") == 1
    p._ia_patrulla(b, 0., .1)
    p._ia_patrulla(b, 0., .1)
    grupo = [q for q in p.personas if getattr(q, "coche", None) is b]
    assert len(grupo) == b.agentes["ocupantes"]
    assert "agentes pacíficos" not in navegacion_partida._vehiculo_radar(b)
    for q in grupo:
        assert not q.hostil and PP.pacifico(p, q)
        assert PP.nombre(q, navegacion_partida._opis_radar(q)).count("Agente pacífico") == 1
        assert "Agente pacífico" in navegacion_partida._opis_radar(q)


def test_avisa_y_detiene_solo_tras_ignorar_el_plazo_de_juego(robot):
    p = _partida(robot, multas=False)
    _buscado(p, 5)
    q = _agente(p)
    antes = p.j.stats["detenciones"]
    salud = p.j.salud
    p.actualizar_personas(.1)
    assert "20 segundos" in robot.dicho()
    for _ in range(220):
        p.actualizar_personas(0.)
    for _ in range(195):
        p.actualizar_personas(.1)
    assert p.j.stats["detenciones"] == antes and not q.hostil and p.j.salud == salud
    for _ in range(10):
        p.actualizar_personas(.1)
        if p.transicion:
            break
    assert p.j.stats["detenciones"] == antes + 1


def test_j_exime_solo_al_interlocutor_hasta_la_proxima_busqueda(robot):
    p = _partida(robot, multas=False)
    _buscado(p, 1)
    uno, dos = _agente(p), _agente(p)
    p.actualizar_personas(.1)
    robot.tecla(pygame.K_j)
    assert not PP.pendiente(p, uno) and PP.pendiente(p, dos)
    _cerrar(robot)
    robot.tecla(pygame.K_j)
    assert not PP.pendiente(p, dos)
    _cerrar(robot)
    for _ in range(230):
        p.actualizar_personas(.1)
    assert not p.transicion and p.j.estrellas == 1 and not uno.hostil and not dos.hostil
    p.limpiar_busqueda(False)
    _buscado(p, 1)
    assert PP.pendiente(p, uno) and PP.pendiente(p, dos)


def test_el_agente_ordinario_actua_con_estrellas_y_no_contagia_al_pacifico(robot):
    p = _partida(robot)
    _buscado(p, 5)
    pacifico = _agente(p)
    normal = _persona(p, "policia", .7, arma="pistola", estado="quieto", t_disparo=0.)
    p.actualizar_personas(.1)
    assert normal.hostil and normal.t_disparo > 0 and not PP.pacifico(p, normal)
    assert not pacifico.hostil and not PP.provocado(p, pacifico)


def test_una_pared_impide_el_aviso_y_la_detencion(robot, monkeypatch):
    p = _partida(robot, multas=False)
    _buscado(p, 1)
    q = _agente(p)
    assert justicia_npc.linea_visible(p, q, p.j)
    with monkeypatch.context() as m:
        m.setattr(p.mundo, "superficie", lambda x, y: "pared")
        assert not justicia_npc.linea_visible(p, q, p.j)
        for _ in range(22):
            PP.paso(p, q, .4, 1.)
        assert not p.transicion and not getattr(q, "pacifico_espera", 0.)
    p.actualizar_personas(.1)
    assert 0. < q.pacifico_espera < 1.
    assert PP.hablar(p, q) and not PP.hablar(p, q)
    q.x, q.y = p.j.x + 15, p.j.y
    p.actualizar_personas(.1)
    assert PP.pendiente(p, q)
    copia = _persona(p, "policia")
    necesidades_npc.cargar_persona(copia, necesidades_npc.guardar_persona(q))
    assert PP.pacifico(p, copia) and PP.pendiente(p, copia)


def test_la_patrulla_pacifica_frena_a_tiempo_y_se_baja_a_hablar(robot):
    p = _partida(robot)
    coche = _en_coche(p)
    _buscado(p, 5)
    v = _patrulla(p)
    PP.marcar(p, v)
    v.x, v.y, v.dir, v.rumbo = coche.x, coche.y - 35., 0, 0.
    # A la velocidad elegida hacen falta 27 metros para frenar. Hay 35.
    v.vel = (2 * v.modelo["freno"] * 27.) ** .5
    for _ in range(200):
        p.actualizar_vehiculos(.05, [v])
        assert v.dist(*p.pos()) > 3.4 and not v.hostil
        if v.desplegado:
            break
    assert v.desplegado and any(PP.pacifico(p, q) for q in p.personas)


def test_agente_neutral_acepta_la_rendicion_voluntaria(robot):
    p = _partida(robot, multas=False)
    _buscado(p, 1)
    _agente(p)
    antes = p.j.stats["detenciones"]
    assert p.rendirse()
    robot.frames(95)
    assert p.j.stats["detenciones"] == antes + 1
