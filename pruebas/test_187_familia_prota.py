"""Issue 141 (1.8.6): la familia del protagonista: madre, hermanos y primos en los pueblos."""
import random

from juego import config, familia_prota as FP


def test_dani_tiene_madre_hermano_y_prima(robot):
    p = robot.nueva_partida()
    assert config.POR_DEFECTO["familia_prota"] is True
    ids = {x["id"] for x in p.sis.familia_prota.miembros()}
    assert ids == {"madre", "hermano", "prima"}


def test_llamar_visitar_y_los_favores(robot):
    p = robot.nueva_partida()
    fp = p.sis.familia_prota
    madre = next(x for x in fp.miembros() if x["id"] == "madre")
    c = fp.reg(madre)["carino"]
    assert "Carmen" in fp.llamar(madre) and fp.reg(madre)["carino"] > c
    assert "Hoy ya" in fp.llamar(madre)
    l = p.lugares[madre["lugar"]]
    assert any("Carmen" in o.texto for o in fp.opciones_lugar(l))
    assert "Carmen" in fp.visitar(madre)
    FP.AJ.n["favor_pct"] = 100
    try:
        fp._al_dia(p.dia + 1, azar=random.Random(1))
    finally:
        FP.AJ.n["favor_pct"] = FP.AJ._n["favor_pct"]
    assert p.j.familia_prota.favor


def test_si_andas_en_lios_se_preocupan(robot):
    p = robot.nueva_partida()
    fp = p.sis.familia_prota
    p.j.estrellas = 2
    fp._al_dia(p.dia + 1)
    assert "preocupad" in robot.dicho()
