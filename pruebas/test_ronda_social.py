"""Voces no intrusivas y apoyo entre personas reales del módulo."""
import copy

import pytest

from juego import estres_personas as EP, identidad_prision as IP, ronda_social as R
from pruebas.test_poblacion_prision import entrar_modulo, guardias


def preparar(robot, monkeypatch):
    p, s = entrar_modulo(robot)
    p.cfg["charla_peatones"] = "muchas"
    p.cfg["estres"] = "suave"
    p.t, p.reloj = 250., 9 * 60
    s.ronda = True
    s.xy = (50., 42.)
    for q in s.gente:
        s.posiciones[q] = (50., 61.)
    voces = []
    monkeypatch.setattr(p, "decir", lambda texto, *a, **kw: voces.append((texto, a, kw)))
    return p, s, guardias(s)[0], [q for q in s.gente if not q.prision_guardia], voces


@pytest.mark.parametrize("tipo", ["guardia", "interno"])
def test_saludo_cercano_no_activa_menus_ni_regala_confianza(robot, monkeypatch, tipo):
    p, s, guardia, internos, voces = preparar(robot, monkeypatch)
    q = guardia if tipo == "guardia" else internos[0]
    s.posiciones[q] = (50., 43.)
    s.objetivo = None
    relaciones = copy.deepcopy(p.j.relaciones)
    confianza = p.jus_confianza(internos[0].prision_id)
    pila = list(p.app.pila)
    with s.contexto():
        for _ in range(8):
            R.paso(s, q, .05)
            p.t += 2
    assert len(voces) == 1
    texto, args, kw = voces[0]
    assert q.nombre in texto and "Pulsa J" in texto and not args and kw.get("prioridad") == "secundario"
    assert p.app.pila == pila and s.objetivo is None
    assert p.j.relaciones == relaciones and p.jus_confianza(internos[0].prision_id) == confianza


@pytest.mark.parametrize("pareja", ["guardia-interno", "interno-interno", "interno-guardia"])
def test_escucha_entre_dos_personas_reales_con_descanso_por_pareja(robot, monkeypatch, pareja):
    p, s, guardia, internos, voces = preparar(robot, monkeypatch)
    q = guardia if pareja.startswith("guardia") else internos[0]
    otro = guardia if pareja.endswith("guardia") else internos[1]
    interno = q if not q.prision_guardia else otro
    s.posiciones[q], s.posiciones[otro] = (50., 48.), (51., 48.)
    with s.contexto():
        EP.estado(p, interno)["estres"] = 73
        ruta = q.prision_ruta, otro.prision_ruta, q.estado, otro.estado
        R.paso(s, q, .05)
        nivel = EP.estado(p, interno)["estres"]
        assert 0 < nivel < 73
        R.paso(s, otro, .05)
        assert EP.estado(p, interno)["estres"] == nivel
        assert (q.prision_ruta, otro.prision_ruta, q.estado, otro.estado) == ruta
    assert len(voces) == 1 and all(a.nombre in voces[0][0] for a in (q, otro))
    assert IP.expediente(p, q.prision_id)["ronda_social"]["con"] == otro.prision_id
    assert IP.expediente(p, otro.prision_id)["ronda_social"]["con"] == q.prision_id


def test_sin_charla_aun_hay_apoyo_y_no_se_duplica_al_cargar(robot, monkeypatch):
    p, s, g, internos, voces = preparar(robot, monkeypatch)
    p.cfg["charla_peatones"] = "nada"
    a, b = internos[:2]
    s.posiciones[a], s.posiciones[b] = (50., 48.), (51., 48.)
    with s.contexto():
        EP.estado(p, b)["estres"] = 65
        R.paso(s, a, .1)
        nivel = EP.estado(p, b)["estres"]
        assert nivel < 65 and not voces
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p, s = robot.p, robot.p.app.pila[-1]
    con = {q.prision_id: q for q in s.gente}
    with s.contexto():
        R.paso(s, con[a.prision_id], .05)
        assert EP.estado(p, con[b.prision_id])["estres"] == nivel


def test_nadie_habla_a_traves_del_muro_o_en_pelea_ni_hace_abandonar_el_trabajo(robot, monkeypatch):
    p, s, g, internos, voces = preparar(robot, monkeypatch)
    interno = internos[0]
    s.posiciones[g], s.posiciones[interno] = (50., 48.), (51., 48.)
    with s.contexto():
        EP.estado(p, interno)["estres"] = 65
        for actor, clave, valor in [(g, "hostil", True), (interno, "dormido", True), (interno, "ko", 5),
                                     (interno, "estado", "sigue"), (interno, "necesidades_npc", {"fase": "cuidado"}),
                                     (s, "ronda", False), (p, "en_servidor", True)]:
            antes = getattr(actor, clave, False)
            setattr(actor, clave, valor)
            R.paso(s, g, .05)
            setattr(actor, clave, antes)
            p.t += 5
        monkeypatch.setattr(R.justicia_npc, "linea_visible", lambda *a: False)
        R.paso(s, g, .05)
        assert EP.estado(p, interno)["estres"] == 65 and not voces


def test_turno_normal_de_internos_sin_dejar_de_caminar_y_sin_interrumpirse(robot, monkeypatch):
    p, s, g, internos, voces = preparar(robot, monkeypatch)
    a, b = internos[:2]
    s.posiciones[a], s.posiciones[b] = (50., 48.), (51., 48.)
    s.posiciones[g] = (50., 51.)
    antes = s.posiciones.copy()
    robot.frames(4)
    assert any(s.posiciones[q] != antes[q] for q in (a, b))
    assert IP.expediente(p, a.prision_id)["ronda_social"]["con"] == b.prision_id
    assert sum(a.nombre in texto and b.nombre in texto for texto, *_ in voces) == 1
    assert p.app.pila[-1] is s and not s.parte


def test_no_sugiere_j_si_otra_persona_esta_seleccionada_ni_durante_un_incendio(robot, monkeypatch):
    p, s, g, internos, voces = preparar(robot, monkeypatch)
    s.posiciones[g] = (50., 43.)
    s.objetivo = internos[0]
    with s.contexto():
        R.paso(s, g, .05)
    assert not voces and s.objetivo is internos[0]
    s.objetivo = None
    p.t += 5
    with s.contexto():
        p.vc_fuegos.append({"x": 50., "y": 43., "t": 30.})
        R.paso(s, g, .05)
        p.vc_fuegos.clear()
    assert not voces
