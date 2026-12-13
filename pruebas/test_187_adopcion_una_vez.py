"""Foro 1090 (1.8.6): tras adoptar, volver a pulsar en «conocer a vuestro hijo» ya no adopta a otro niño."""
from juego import menus_familia


def test_solo_se_adopta_una_vez_por_solicitud(robot):
    p = robot.nueva_partida()
    p.cfg["tener_hijos"] = True
    f = p.fam()
    f["adopcion"] = {"fase": "lista", "sexo": "m", "edad": "bebe", "pareja": p.j.pareja}
    h = p.fam_adoptar("Paula")
    assert h is not None and h.get("sexo", "m") == "m"
    n = len(f.get("hijos", []))
    assert p.fam_adoptar("Daniel") is None and len(f.get("hijos", [])) == n
    assert menus_familia.conocer(p) is None and "No hay ninguna adopción esperando" in robot.dicho()
