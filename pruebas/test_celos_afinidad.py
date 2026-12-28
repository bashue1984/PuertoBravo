"""La afinidad que cuenta es la de quien se pondría celoso, no la del acompañante."""
import pytest

from juego import amistades, encuentros, pareja_se_entera as PE
from pruebas.test_184_pareja_se_entera import _partida


def _pendiente(p, r):
    r.update(secretos=[{"dia": p.dia, "pid": "andres", "tipo": "gesto"}], sospecha=65,
             detective_hasta=p.dia + 3, detective_hora=9, desconfia_hasta=p.dia + 4)


@pytest.mark.parametrize("modo,nivel", [("al_momento", 100), ("realista", 100), ("dificil", 125)])
def test_afinidad_plena_evitar_celos_directos_prensa_y_rumores(robot, monkeypatch, modo, nivel):
    p, pers = _partida(robot)
    p.cfg["pareja_se_entera"] = modo
    pid = pers["id"]
    r = p.relacion(pid)
    r.update(estado="pareja", afinidad=nivel)
    _pendiente(p, r)
    animo = p.j.animo
    monkeypatch.setattr(PE.random, "random", lambda: 0.)
    assert amistades.sin_celos(p) and p.sis.amistades.tipo_celos("andres", "gesto") is None
    for tipo in ("cita", "gesto", "aventura", "club", "noche"):
        assert not p.celos("andres", tipo)
    assert not PE.indiscrecion(p, "andres", "cita")
    assert not PE.descubrir(p, {"tipo": "gesto", "pid": "andres"}, "prensa")
    assert not p.celos_descubre("No se debería reproducir este reproche.")
    assert "No se debería reproducir" not in robot.dicho()
    assert p.j.pareja == pid and r["afinidad"] == nivel and p.j.animo == animo
    assert not r.get("secretos") and not p.j.stats.get("pillado_pareja")
    assert not r.get("sospecha") and r.get("detective_hasta", -1) < p.dia and not encuentros.desconfianza(p, pid)


def test_una_subida_a_cien_descarta_pistas_sin_borrar_otros_vinculos(robot):
    p, pers = _partida(robot)
    pid = pers["id"]
    r, otro = p.relacion(pid), p.relacion("andres")
    r.update(afinidad=99, enganos=2, compromiso=True)
    _pendiente(p, r)
    _pendiente(p, otro)
    p.sumar_afinidad(pid, 2)
    assert r["afinidad"] == 100 and r["compromiso"] and r["enganos"] == 2
    assert not r["secretos"] and not r.get("sospecha") and not encuentros.desconfianza(p, pid)
    assert otro["secretos"] and otro["sospecha"] == 65 and otro["detective_hasta"] > p.dia
    p.sumar_afinidad(pid, -1)
    PE.dia(p)
    assert r["afinidad"] == 99 and not r["secretos"]
    assert not amistades.sin_celos(p) and p.cfg["celos_pareja"] == "normales"


def test_el_detective_de_una_partida_anterior_ya_no_puede_generar_avisos(robot, monkeypatch):
    p, pers = _partida(robot)
    pid = pers["id"]
    r = p.relacion(pid)
    r.update(estado="pareja", afinidad=100)
    _pendiente(p, r)
    robot.app.empezar_partida(p.a_dict())
    p = robot.app.partida
    r = p.relacion(pid)
    monkeypatch.setattr(PE, "_azar", lambda n: pytest.fail("Se investigó a una pareja con afinidad plena"))
    PE.actualizar(p, 1)
    PE.dia(p)
    assert p.j.pareja == pid and r["afinidad"] == 100 and not r.get("secretos")
    assert not r.get("sospecha") and r.get("detective_hasta", -1) < p.dia
    assert "detective_hora" not in r and not encuentros.desconfianza(p, pid)


@pytest.mark.parametrize("nivel,grado", [(100, "normales"), (86, "nunca")])
def test_ni_la_casa_comun_puede_romper_la_relacion_si_no_hay_celos(robot, monkeypatch, nivel, grado):
    p, pers = _partida(robot)
    p.cfg["celos_pareja"] = grado
    casa = p.lugares["casa_abuela"]
    pid = pers["id"]
    p.j.convive, p.j.convive_casa = pid, casa.id
    r = p.relacion(pid)
    r.update(estado="pareja", afinidad=nivel)
    monkeypatch.setattr(p, "pareja_en_casa", lambda: True)
    assert p.conviviente() is not None
    assert not p.aventura_en_casa(casa)
    assert not PE.descubrir(p, {"tipo": "noche"}, "en_casa")
    assert r["afinidad"] == nivel and p.j.convive == p.j.pareja == pid


def test_otra_persona_con_cien_no_impide_celos_de_la_pareja_a_noventa_y_nueve(robot, monkeypatch):
    p, pers = _partida(robot)
    p.cfg["pareja_se_entera"] = "al_momento"
    r = p.relacion(pers["id"])
    r["afinidad"] = 99
    p.relacion("andres")["afinidad"] = 100
    monkeypatch.setattr(PE.random, "random", lambda: 0.)
    assert p.celos("andres", "gesto")
    assert r["afinidad"] == 64 and p.relacion("andres")["afinidad"] == 100


def test_sin_heridas_incluso_antes_del_primer_frame_de_una_partida_guardada(robot):
    p, pers = _partida(robot)
    pid = pers["id"]
    r = p.relacion(pid)
    r.update(estado="pareja", afinidad=100, enganos=1)
    _pendiente(p, r)
    robot.app.empezar_partida(p.a_dict())
    p = robot.app.partida
    r = p.relacion(pid)
    assert not encuentros.desconfianza(p, pid) and not r.get("secretos")
    assert not encuentros.herir(p, pid)
    assert r["enganos"] == 1 and not r.get("desconfia_hasta")


def test_el_perdon_que_alcanza_cien_termina_las_sospechas(robot, monkeypatch):
    p, pers = _partida(robot)
    pid = pers["id"]
    r = p.relacion(pid)
    r.update(afinidad=98, enganos=1)
    _pendiente(p, r)
    r["desconfia_hasta"] = p.dia + 10
    monkeypatch.setattr(encuentros.random, "random", lambda: 0.)
    assert encuentros.pedir_perdon(p, pers)
    assert r["afinidad"] == 100 and not r.get("secretos")
    assert not r.get("sospecha") and not encuentros.desconfianza(p, pid)
