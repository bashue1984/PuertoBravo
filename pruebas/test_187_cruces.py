"""Issues 147 y 148 (1.8.6): los sistemas se cruzan."""
from juego import config, cruces as CR, oficios_jugados as OF


def test_la_opcion():
    assert config.POR_DEFECTO["cruces"] is True


def test_las_heridas_y_el_trabajo(robot):
    p = robot.nueva_partida()
    o = next(x for x in OF.oficios() if x.get("requisito_habilidad") == "resistencia")
    p.j.heridas.zonas["pierna"] = 0
    assert "herida" in CR.herida_impide(p, o) and CR.factor_paga(p) < 1
    p.cfg["cruces"] = False
    assert CR.herida_impide(p, o) == "" and CR.factor_paga(p) == 1.0


def test_los_antecedentes_y_el_banco(robot):
    p = robot.nueva_partida()
    p.cfg["antecedentes"] = True
    assert CR.credito(p) == ("", 0.0)
    p.hon_antecedente(1, "hurto")
    no, extra = CR.credito(p)
    assert not no and extra > 0 and CR.factor_seguro(p) > 1
    p.hon_antecedente(3, "atraco")
    assert CR.credito(p)[0]


def test_el_tiempo_y_los_vuelos(robot):
    p = robot.nueva_partida()
    p.cl_es = lambda ident: ident == "temporal"
    assert CR.vuelos(p)[1] == 0
    p.cl_es = lambda ident: ident == "levante"
    assert CR.vuelos(p)[1] > 1


def test_la_huelga_y_los_alquileres(robot):
    p = robot.nueva_partida()
    p.j.mundo_vida.huelga = True
    assert CR.factor_alquiler(p) > 1
