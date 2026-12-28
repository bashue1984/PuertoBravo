"""El desgaste ordinario se comparte, pero las herramientas y el estado de cada arma no."""
import random

from juego import mecanico_mas as MM, menus_juego, necesidades_npc as N, trucos_conflictos as TC
from pruebas.test_181_talleres import _mi_taller
from pruebas.test_182_trucos import _poner
from pruebas.test_nucleo_leal import partida, persona, miembro


def test_tiro_sin_blanco_cuenta_pero_vacio_no(robot):
    p = partida(robot, desgaste_armas="suave")
    p.dar_arma("pistola")
    p.j.arma, p.j.t_ataque, p.objetivo = "pistola", 0, None
    m = p.j.armas["pistola"]
    m.update(cargador=1, reserva=0)
    p.atacar()
    assert m["cargador"] == 0
    assert p.sis.desgaste.estado_arma("pistola") == 99.85
    p.j.t_ataque = 0
    p.atacar()
    assert p.sis.desgaste.estado_arma("pistola") == 99.85


def test_desgaste_armas_por_tirador_guardado_y_trucos(robot):
    p = partida(robot, desgaste_armas="realista")
    q, aliado = persona(p), miembro(p)
    _poner(p, "armas_limpias")
    d = p.sis.desgaste
    assert d.disparo("pistola", q) == 0
    assert q.desgaste_armas == {"pistola": 99.6}
    assert d.disparo("pistola", aliado) == d.disparo("pistola") == 0
    assert not getattr(aliado, "desgaste_armas", None) and not p.j.desgaste.armas
    guardado = N.guardar_persona(q)
    otro = persona(p)
    N.cargar_persona(otro, guardado)
    p.cfg["desgaste_armas"] = "suave"
    d.disparo("pistola", otro)
    d.disparo("punos", otro)
    assert otro.desgaste_armas == {"pistola": 99.45}
    assert q.desgaste_armas == {"pistola": 99.6}
    q.desgaste_armas["pistola"] = 30.05
    d.disparo("pistola", q)
    assert not p.j.desgaste.avisar
    p.cfg["desgaste_armas"] = "no"
    d.disparo("pistola", q)
    assert q.desgaste_armas["pistola"] == 29.9
    p.cfg["desgaste_armas"] = "realista"
    p.en_servidor = True
    d.disparo("pistola", q)
    assert q.desgaste_armas["pistola"] == 29.9


def test_disparo_real_npc_sucio_pierde_punteria_y_no_gasta_en_espera(robot, monkeypatch):
    p = partida(robot, desgaste_armas="realista")
    q, objetivo = persona(p), persona(p)
    q.x += 1
    q.punteria, q.t_disparo = .6, 0
    q.desgaste_armas = {"pistola": .4}
    vida = objetivo.salud
    monkeypatch.setattr(random, "random", lambda: .52)
    TC.combatir(p, q, objetivo, .01)
    assert q.desgaste_armas["pistola"] == 0
    assert objetivo.salud == vida
    q.desgaste_armas["pistola"] = 100
    TC.combatir(p, q, objetivo, .01)
    assert q.desgaste_armas["pistola"] == 100
    q.t_disparo = 0
    TC.combatir(p, q, objetivo, .01)
    assert q.desgaste_armas["pistola"] == 99.6
    assert objetivo.salud < vida


def test_caja_de_plantilla_por_taller_sin_gastar_la_del_jugador(robot):
    p = partida(robot, vida_talleres=True, taller_desgaste="rapido")
    _poner(p, "herramientas_indestructibles")
    assert MM.f_desgaste(p) == 0
    l = _mi_taller(p)
    e = p.tal_mio(l)
    e["mecanicos"] = 2
    p.dia_talleres()
    v = e["herramienta_plantilla"]
    x = MM.entrada_caja(v["id"])
    assert v["usos"] == x["aguante"] - 4
    assert not MM.caja(p)
    p.cfg["taller_desgaste"] = "no"
    p.dia_talleres()
    assert e["herramienta_plantilla"]["usos"] == x["aguante"] - 4
    p.cfg["taller_desgaste"] = "lento"
    e["herramienta_plantilla"]["usos"] = 1
    assert MM.uso_plantilla(p, e, 2) == x["precio"]
    assert e["herramienta_plantilla"]["usos"] == x["aguante"]
    e["mecanicos"] = 0
    p.dia_talleres()
    assert e["herramienta_plantilla"]["usos"] == x["aguante"]


def test_desgaste_visible_para_la_plantilla_incluso_con_solo_turno(robot):
    cfg = robot.app.cfg
    cfg["vida_talleres"] = True
    cfg["taller_formas"] = "solo_turno"
    menus_juego.opciones(robot.app)
    reg = robot.app.pila[-1].registro
    opcion = reg.por_clave["taller_desgaste"]
    assert reg.efectiva(opcion)
    cfg["vida_talleres"] = False
    assert not reg.efectiva(opcion)


def test_reposicion_solo_con_beneficios_y_sin_cobrar_si_no_hay_trabajo(robot, monkeypatch):
    p = partida(robot, vida_talleres=True, taller_desgaste="normal")
    l = _mi_taller(p)
    e = p.tal_mio(l)
    e.update(mecanicos=2, fama=100)
    x = MM.entrada_caja("carraca_sencilla")
    e["herramienta_plantilla"] = {"id": x["id"], "usos": 2}
    monkeypatch.setattr(p.sis.clientela, "factor_taller", lambda *args: 0)
    p.dia_talleres()
    assert e["herramienta_plantilla"]["usos"] == 2
    monkeypatch.setattr(p.sis.clientela, "factor_taller", lambda *args: 1)
    banco = p.j.banco
    p.dia_talleres()
    ganancia_neta = p.j.banco - banco
    assert e["herramienta_plantilla"]["usos"] == x["aguante"]
    e["fama"] = 100
    banco = p.j.banco
    p.dia_talleres()
    assert ganancia_neta > 0 and p.j.banco - banco == ganancia_neta + x["precio"]
