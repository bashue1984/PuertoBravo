"""Auxilio bilateral sin sustitutos, requisas ni traslados de personas detenidas."""
import copy

from juego import alianza_alienigena as AA, auxilio_nucleo as AN, estres_personas as EP
from juego import nucleo_estado as NE, sistemas as S
from pruebas.test_escolta_alienigena import amigo
from pruebas.test_nucleo_banda_cuerpo import preparado, actuales
from pruebas.test_nucleo_leal import miembro, partida, persona
from pruebas.test_pactos_penal import escena, amor


def test_peticion_y_respuesta_sin_tocar_al_homonimo_ni_los_bolsillos(robot):
    p = partida(robot, estres="normal")
    q = miembro(p, nombre="Iris Costa")
    m = NE.ficha(p, q)
    otro = persona(p, nombre=q.nombre)
    q.salud = otro.salud = p.j.salud = 5
    p.mv()["estres"] = EP.estado(p, q)["estres"] = EP.estado(p, otro)["estres"] = 79.
    p.sis.heridas.st().sangra = 3.
    antes = copy.deepcopy((q.tr_bolsillo, q.arma, p.j.objetos))
    assert q.nombre in AN.ayuda_jugador(p, m)
    assert p.j.salud == p.j.salud_max / 2 and p.mv()["estres"] < 79
    assert p.sis.heridas.st().sangra == 0 and q.salud == 5
    assert q.nombre in AN.ayudar_miembro(p, m)
    assert q.salud == 25 and EP.estado(p, q)["estres"] < 79
    assert otro.salud == 5 and EP.estado(p, otro)["estres"] == 79
    assert (q.tr_bolsillo, q.arma, p.j.objetos) == antes


def test_ficha_antigua_red_y_persona_ausente_no_dan_salud(robot):
    p = partida(robot)
    q = miembro(p)
    m = NE.ficha(p, q)
    q.salud = p.j.salud = 4
    for ficha, red, baja in ((dict(m), False, False), (m, True, False), (m, False, True)):
        p.en_servidor, m["vida"]["muerto"] = red, baja
        assert AN.ayuda_jugador(p, ficha)
        assert AN.ayudar_miembro(p, ficha)
        assert p.j.salud == q.salud == 4


def test_aliado_fuera_recibe_auxilio_y_acude_una_sola_vez(robot):
    p, f, q = preparado(robot)
    q.salud = 2
    m = NE.ficha(p, q)
    bolsillo = copy.deepcopy(q.tr_bolsillo)
    S.despedir(p)
    assert AN.ayudar_miembro(p, m)
    assert not actuales(p, m["cuerpo"])
    for _ in range(2):
        assert AN.ayuda_jugador(p, m)
        unico, = actuales(p, m["cuerpo"])
        assert 2 < unico.salud <= 47 and unico.tr_bolsillo == bolsillo
        assert NE.banda(p, f) is NE.ficha(p, unico) is m


def test_aliado_detenido_no_escapa_por_la_llamada(robot):
    p, f, q = preparado(robot)
    m = NE.ficha(p, q)
    S.despedir(p)
    f["detenido"] = True
    p.j.salud = 4
    assert AN.ayuda_jugador(p, m)
    assert not actuales(p, m["cuerpo"]) and f["detenido"] and p.j.salud > 4


def test_escolta_solo_del_rescatado_que_se_ha_elegido(robot):
    p = partida(robot)
    ident, q = amigo(p)
    a = AA.estado(p, crear=True)
    a["miembros"]["mirador_puerto"] = ident
    m = NE.ficha(p, q)
    q.tr_bolsillo["municion"] = 2
    for _ in range(2):
        assert AN.ayuda_jugador(p, m)
        assert a["escoltas"] == [ident] and actuales(p, m["cuerpo"]) == [q]
        assert q.tr_bolsillo["municion"] == 2


def test_guardia_y_preso_se_ayudan_sin_salir_del_modulo(robot):
    p, s, g, _, _ = escena(robot)
    amor(p, g, 100)
    with s.contexto():
        assert p.sis.nucleo.agregar(g)
        m = NE.ficha(p, g)
    g.salud = p.j.salud = 1
    ubicacion, ingreso = s.posiciones[g], p.jus_preso()
    assert AN.ayudar_miembro(p, m) and AN.ayuda_jugador(p, m)
    assert g.salud > 1 and p.j.salud > 1
    assert s.posiciones[g] == ubicacion and p.jus_preso() is ingreso
    assert g in s.gente and g not in p.personas


def test_auxilio_levanta_al_noqueado_pero_no_resucita_ni_llama_a_un_sustituto(robot):
    p, f, q = preparado(robot)
    m = NE.ficha(p, q)
    q.salud = 0.
    q.noqueado = 20.
    assert AN.ayudar_miembro(p, m)
    assert q.salud >= p.salud_max_aliado(q) / 2 and not q.noqueado
    q.muerto, q.salud, q.noqueado = True, 0., 20.
    p.j.salud = 3
    assert AN.ayudar_miembro(p, m) and AN.ayuda_jugador(p, m)
    assert q.muerto and not q.salud and p.j.salud == 3
    assert [a for a in p.personas if NE.identidad(p, a) == m["cuerpo"]] == [q]


def test_alivio_entre_epocas_sin_adelantar_el_reloj_ni_desplazar_al_amigo(robot):
    p = partida(robot, estres="normal", epoca_presente="pausa")
    q = miembro(p)
    m = NE.ficha(p, q)
    d = EP.estado(p, q)
    d["estres"] = 78.
    p.personas.remove(q)
    m["vida"]["epoca_vida"] = "1929"
    antes = copy.deepcopy(m["vida"])
    assert AN.ayudar_miembro(p, m)
    assert d["estres"] < 78.
    antes["estres_social"]["estres"] = d["estres"]
    assert antes == m["vida"] and not actuales(p, m["cuerpo"])
