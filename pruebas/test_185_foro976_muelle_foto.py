"""Foro 976 (1.8.5): la prensa del corazón te pillaba con otra persona, tu pareja lo veía, pero en El Muelle no salía nada.
Ahora la foto sale en el muro, con los titulares de tus citas, unos días."""
from juego import pareja_se_entera as PE

from pruebas.test_184_pareja_se_entera import _partida


def test_la_foto_de_la_prensa_sale_en_el_muelle(robot):
    p, pers = _partida(robot)
    p.cfg["fans_prensa"] = True
    assert PE.descubrir(p, {"quien": "Andrés", "tipo": "cita", "dia": p.dia}, "prensa")
    muro = p.vs_cotilleos_muro()
    assert any("Andrés" in t and p.j.nombre in t for t in muro)
    assert any("Andrés" in t for t in p.vp_muro())


def test_lo_que_cuentan_los_demas_no_sale_en_el_muelle(robot):
    p, pers = _partida(robot)
    p.cfg["fans_prensa"] = True
    PE.descubrir(p, {"quien": "Andrés", "tipo": "cita", "dia": p.dia}, "conocido")
    assert not p.vs_cotilleos_muro()
