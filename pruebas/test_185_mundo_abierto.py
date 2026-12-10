"""1.8.5: el mundo que se abre poco a poco, guardar cada poco, mientras no estabas y la ficha de los mods
(mundo_abierto.py); la paga del camión según la distancia; y la auditoría de las órdenes del servidor."""
import os
import time

from juego import mundo_abierto


def test_una_localidad_cerrada_dice_que_falta_y_se_abre_al_cumplirlo(robot):
    p = robot.nueva_partida()
    p.cfg["mundo_se_abre"] = True
    p.j.barcos = []
    assert "barco" in p.sis.mundo_abierto.cerrada("isla_tortuga")
    p.cfg["mundo_se_abre"] = False
    assert p.sis.mundo_abierto.cerrada("isla_tortuga") == ""
    p.cfg["mundo_se_abre"] = True
    p.j.dinero = 10 ** 6
    p.sis.mundo_abierto._al_dia(p.dia + 1)
    assert "san_lucero" in p.j.mundo_abierto.abiertas and p.sis.mundo_abierto.cerrada("san_lucero") == ""


def test_mientras_no_estabas_tus_negocios_dan_algo(robot):
    p = robot.nueva_partida()
    l = next(x for x in p.lugares.values() if x.tipo == "negocio")
    p.j.propiedades.append(l.id)
    banco = p.j.banco
    p.cfg["mientras_no_estabas"] = True
    p.sis.mundo_abierto.al_cargar(time.time() - 5 * 86400)
    assert p.j.banco > banco


def test_la_ficha_de_un_mod_dice_lo_que_necesita():
    mod = {"info": {"requiere": ["otro_mod"], "juego_min": "9.0.0"}}
    assert "versión" in mundo_abierto.problema_mod(mod, "a.json", ["a.json"], "1.8.5")
    mod["info"].pop("juego_min")
    assert "otro_mod" in mundo_abierto.problema_mod(mod, "a.json", ["a.json"], "1.8.5")
    assert mundo_abierto.problema_mod(mod, "a.json", ["a.json", "otro_mod.json"], "1.8.5") == ""
    assert "no se lleva bien" in mundo_abierto.problema_mod({"info": {"incompatible": ["b"]}}, "a.json", ["a.json", "b.pbm"], "1.8.5")


def test_las_ordenes_quedan_en_la_auditoria(tmp_path):
    from servidor.nucleo import Servidor
    s = Servidor.__new__(Servidor)
    s.cfg = {"datos": str(tmp_path)}
    s._auditar("admin_prueba", "expulsar", "fulano")
    texto = open(os.path.join(tmp_path, "auditoria.txt"), encoding="utf-8").read()
    assert "admin_prueba\texpulsar\tfulano" in texto
