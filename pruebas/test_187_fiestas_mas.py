"""Issue 141 (1.8.6): las fiestas que faltaban, con lo que se vive en ellas."""
import random

from juego import config, fiestas, fiestas_mas as FM
from juego.menus import Opcion


def _dia_de(p, ident):
    f = p.sis.fiestas_mas.fiesta(ident)
    return next(d for d in range(1, 200) if p.fi_es_dia(f, d))


def test_las_fiestas_nuevas_estan_en_los_datos_y_la_opcion_existe(robot):
    p = robot.nueva_partida()
    ids = {f["id"] for f in fiestas.FIESTAS}
    assert ids >= {"navidad", "san_valentin", "dia_padre", "dia_madre", "semana_santa", "calabazas", "todos_santos", "nochevieja"}
    assert config.POR_DEFECTO["fiestas_mas"] is True


def test_nochebuena_cena_regalos_y_el_sorteo(robot):
    p = robot.nueva_partida()
    fm = p.sis.fiestas_mas
    p.dia = _dia_de(p, "navidad")
    p.reloj = 20 * 60
    p.j.dinero = 10000
    textos = [o.texto for o in fm.opciones_movil(Opcion, lambda: None)]
    assert any("cenar" in t for t in textos)
    animo = p.j.animo
    assert "Encarna" in fm.cena() and p.j.animo > animo
    assert "ya habéis cenado" in fm.cena()
    p.dia -= 2
    p.reloj = 10 * 60
    assert any("décimo" in o.texto for o in fm.opciones_movil(Opcion, lambda: None))
    fm.comprar_decimo()
    assert len(p.j.fiestas_mas.decimos) == 1
    FM.AJ.n["gordo_pct"] = 100
    try:
        banco = p.j.banco
        assert "premio gordo" in fm.sorteo(random.Random(1)) and p.j.banco == banco + FM.AJ.entero("premio_gordo")
    finally:
        FM.AJ.n["gordo_pct"] = FM.AJ._n["gordo_pct"]
    assert not p.j.fiestas_mas.decimos


def test_todos_los_santos_flores_en_el_cementerio(robot):
    p = robot.nueva_partida()
    fm = p.sis.fiestas_mas
    p.dia = _dia_de(p, "todos_santos")
    l = p.lugares["cementerio"]
    p.j.x, p.j.y = l.x, l.y
    p.j.dinero = 100
    assert any("flores" in o.texto for o in fm.opciones_movil(Opcion, lambda: None))
    animo = p.j.animo
    assert "tumba de tu padre" in fm.flores() and p.j.animo >= animo


def test_las_fiestas_nuevas_con_no(robot):
    p = robot.nueva_partida()
    p.cfg["fiestas_mas"] = False
    p.dia = _dia_de(p, "navidad")
    p.reloj = 20 * 60
    assert p.sis.fiestas_mas.opciones_movil(Opcion, lambda: None) == []
