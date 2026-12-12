"""Issue 141 (1.8.6): la ciudad para adultos, sin nada explícito: despedidas, noches para adultos y oficios de la noche."""
import random

from juego import config, adultos_ciudad as AC, oficios_jugados as OF


def test_la_opcion_y_que_va_con_el_contenido_para_adultos(robot):
    assert config.POR_DEFECTO["ciudad_adultos"] is True and config.POR_DEFECTO["adultos"] is False
    p = robot.nueva_partida()
    assert not AC.activo(p)
    l = next(l for l in p.lugares.values() if getattr(l, "tipo", "") in AC.SITIOS)
    assert p.sis.adultos_ciudad.opciones_lugar(l) == []
    p.cfg["adultos"] = True
    assert AC.activo(p) and p.sis.adultos_ciudad.opciones_lugar(l)
    for o in OF.oficios():
        if o.get("adultos"):
            p.cfg["adultos"] = False
            assert not p.sis.oficios.vale(o)


def test_una_despedida_con_sus_riesgos(robot):
    p = robot.nueva_partida()
    p.cfg["adultos"] = True
    ac = p.sis.adultos_ciudad
    p.j.dinero, p.j.banco = 5000, 5000
    AC.AJ.n.update(resaca_pct=100, foto_pct=100, pelea_pct=100)
    try:
        t = ac.despedida(random.Random(1))
    finally:
        for k in ("resaca_pct", "foto_pct", "pelea_pct"):
            AC.AJ.n[k] = AC.AJ._n[k]
    assert "resaca" in t and p.j.banco < 5000 and p.j.adultos_ciudad.despedidas == 1


def test_las_noches_para_adultos(robot):
    p = robot.nueva_partida()
    p.cfg["adultos"] = True
    ac = p.sis.adultos_ciudad
    l = next(l for l in p.lugares.values() if getattr(l, "tipo", "") == "negocio")
    p.j.propiedades.append(l.id)
    ac.noches(l)
    assert ac.factor(l) > 1
    AC.AJ.n["redada_pct"] = 100
    try:
        banco = p.j.banco
        ac._al_dia(azar=random.Random(2))
    finally:
        AC.AJ.n["redada_pct"] = AC.AJ._n["redada_pct"]
    assert p.j.banco < banco
