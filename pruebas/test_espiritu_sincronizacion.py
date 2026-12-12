"""Los cambios de cuerpo toman el mundo vivo, sin guardar ni abrir otro relevo."""
import pytest

from juego import ciclo_vida as C, reparto_npc as RN, menus_juego
from pruebas.test_recursos_oficios import iniciar_npc, efectivo
from pruebas.test_reparto_leche import _libro


def preparar(robot, monkeypatch):
    p, l, s, r, _ = iniciar_npc(robot, monkeypatch)
    q, v = s._npc_persona, s._npc_vehiculo
    q.salud, q.hambre = 61, 42
    v.salud, v.bateria = 73, 11
    assert r["salud"] != q.salud and r["salud_vehiculo"] != v.salud
    return p, l, s, r


def comprobar(registro):
    assert registro["salud"] == 61
    assert registro["salud_vehiculo"] == 73
    assert registro["bateria"] == 11
    assert registro["necesidades"]["hambre"] == 42


def test_copia_sincroniza_actores_una_vez_sin_guardado_recursivo(robot, monkeypatch):
    p, _, s, _ = preparar(robot, monkeypatch)
    ident, dinero, mundo = C.cuerpo(p)["id"], p.j.dinero, p.mundo
    avisos = []
    p.eventos.escuchar("antes_guardar", lambda: avisos.append("guardar"))
    p.eventos.escuchar("espiritu_cambia", lambda **kw: avisos.append("cambiar"))
    def prohibido(*a, **kw):
        pytest.fail("La sincronización no puede guardar ni abrir un cambio de cuerpo")
    monkeypatch.setattr(p, "a_dict", prohibido)
    monkeypatch.setattr(menus_juego, "autoguardar", prohibido)
    monkeypatch.setattr(p.sis.espiritu, "cambiar", prohibido)
    monkeypatch.setattr(p.app, "empezar_partida", prohibido)
    alma = p.sis.espiritu.preparar_cambio()
    assert avisos == ["guardar"]
    assert C.cuerpo(p)["id"] == ident and p.j.dinero == dinero and p.mundo is mundo
    comprobar(alma["mundo_compartido"]["reparto_leche_datos"][s.configuracion()["id"]]["reparto_npc"]["ronda"])
    s._npc_persona.salud = 52
    assert alma["mundo_compartido"]["reparto_leche_datos"][s.configuracion()["id"]]["reparto_npc"]["ronda"]["salud"] == 61


def test_ida_y_vuelta_historica_conserva_dano_inmediato_y_dinero(robot, monkeypatch):
    p, l, s, r = preparar(robot, monkeypatch)
    ident, cuerpo, total = r["id"], C.cuerpo(p)["id"], efectivo(_libro(p))
    destino = p.lugares["pb1929_casa_familiar"]
    p.cambiar_mapa(destino.mapa, destino.x, destino.y)
    assert C.cuerpo(p)["id"] != cuerpo
    comprobar(RN.ronda(p.sis.reparto_leche))
    p.cambiar_mapa(l.mapa, l.x, l.y)
    r = RN.ronda(p.sis.reparto_leche)
    assert C.cuerpo(p)["id"] == cuerpo and r["id"] == ident
    comprobar(r)
    assert efectivo(_libro(p)) == total
    assert p.sis.reparto_leche._npc_persona.salud == 61
    assert p.sis.reparto_leche._npc_vehiculo.salud == 73
    assert sum(q.tag == "reparto_leche" for q in p.personas) == 1


def test_control_negativo_no_sincronizar_pierde_dano_inmediato(robot, monkeypatch):
    p, _, s, _ = preparar(robot, monkeypatch)
    emitir = p.eventos.emitir
    monkeypatch.setattr(p.eventos, "emitir",
        lambda evento, **kw: None if evento == "antes_guardar" else emitir(evento, **kw))
    alma = p.sis.espiritu.preparar_cambio()
    with pytest.raises(AssertionError):
        comprobar(alma["mundo_compartido"]["reparto_leche_datos"][s.configuracion()["id"]]["reparto_npc"]["ronda"])
