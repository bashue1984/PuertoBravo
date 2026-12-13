"""Issue 143 (1.8.6): los trabajos turbios con el motor de los oficios, y los bajos fondos (cara nueva, condena por otro,
recursos, la sociedad de la cárcel e infiltrados)."""
import random

from juego import config, bajos_fondos as BF, oficios_jugados as OF
from juego.menus import Menu


def _contestar(robot, nota="bien", tope=20):
    for _ in range(tope):
        m = robot.app.pila[-1]
        if not isinstance(m, Menu) or m.escapable:
            return
        caso = next(c for o in OF.oficios() for c in o["casos"] if c["texto"] == m.titulo)
        buena = next(x["t"] for x in caso["opciones"] if x["nota"] == nota)
        next(o for o in m.opciones if o.texto == buena).accion()


def test_los_turbios_estan_en_los_datos(robot):
    robot.nueva_partida()
    turbios = [o for o in OF.oficios() if o.get("turbio")]
    assert len(turbios) >= 13 and config.POR_DEFECTO["trabajos_turbios"] is True
    claves = {"busqueda", "fama", "prestigio", "animo", "salud", "antecedente", "gravedad"}
    for o in turbios:
        assert o.get("movil") or o.get("lugares"), o["id"]
        for c in o["casos"]:
            assert sorted(x["nota"] for x in c["opciones"]) == ["bien", "mal", "regular"]
            assert all(isinstance(x.get("efectos", {}), dict) and set(x.get("efectos", {})) <= claves for x in c["opciones"])


def test_un_trabajo_turbio_desde_el_movil_cobra_en_negro(robot):
    p = robot.nueva_partida()
    ops = p.sis.oficios.opciones_movil(lambda t, f, **kw: (t, f))
    assert ops and ops[0][0] == "Trabajos turbios"
    o = OF.oficio("estafador")
    dinero = p.j.dinero + p.j.banco
    p.sis.oficios.jornada(o)
    _contestar(robot)
    assert p.j.dinero + p.j.banco > dinero
    p.cfg["trabajos_turbios"] = False
    assert not p.sis.oficios.opciones_movil(lambda t, f, **kw: (t, f)) and not p.sis.oficios.vale(o)


def test_las_respuestas_malas_traen_consecuencias(robot):
    p = robot.nueva_partida()
    p.j.estrellas = 0
    OF.aplicar_efectos(p, {"busqueda": 2, "antecedente": "hurto", "gravedad": 1})
    assert p.j.estrellas == 2 and p.hon_antecedentes()


def test_el_pirata_necesita_un_portatil_y_el_tahur_la_noche(robot):
    p = robot.nueva_partida()
    of = p.sis.oficios
    assert "portátil" in of.motivo(OF.oficio("pirata"))
    p.reloj = 12 * 60
    assert of.motivo(OF.oficio("tahur"))
    p.reloj = 23 * 60
    assert not of.motivo(OF.oficio("tahur"))


def test_la_cara_nueva(robot):
    p = robot.nueva_partida()
    bf = p.sis.bajos_fondos
    p.j.dinero = 20000
    p.j.estrellas = 3
    bf.cara_nueva()
    assert p.j.estrellas == 0 and p.j.dinero == 20000 - BF.AJ.entero("cara_precio")
    assert "vuelve" in bf.cara_nueva()                            # no se repite tan pronto


def test_cumplir_condena_por_otro_y_recurrir(robot):
    p = robot.nueva_partida()
    p.cfg["justicia_carcel"] = True
    bf = p.sis.bajos_fondos
    BF.AJ.n["oferta_pct"] = 100
    try:
        bf._al_dia(azar=random.Random(1))
    finally:
        BF.AJ.n["oferta_pct"] = BF.AJ._n["oferta_pct"]
    o = dict(p.j.bajos_fondos.oferta)
    assert o and o["euros"] > 0
    dinero = p.j.dinero
    bf.aceptar_oferta()
    preso = p.jus_preso()
    assert preso and p.j.dinero == dinero + o["euros"] and preso["dias"] == o["dias"]
    p.j.dinero = 5000
    assert bf.puede_recurrir(preso)
    bf.recurrir()
    assert not bf.puede_recurrir(preso) and p.j.bajos_fondos.recurso
    BF.AJ.n["recurso_pct"] = 100
    try:
        p.dia = p.j.bajos_fondos.recurso["dia"]
        bf._al_dia(azar=random.Random(2))
    finally:
        BF.AJ.n["recurso_pct"] = BF.AJ._n["recurso_pct"]
    assert p.jus_preso()["dias"] < o["dias"] or o["dias"] <= 2


def test_negocios_del_patio_y_motin(robot):
    p = robot.nueva_partida()
    p.cfg["justicia_carcel"] = True
    bf = p.sis.bajos_fondos
    p.jus_ingresar(20)
    preso = p.jus_preso()
    textos = [t for t, *_ in bf.opciones_carcel(lambda t, f=None, **kw: (t, f))]
    assert "Los negocios del patio" in textos
    p.j.dinero = 1000
    bf.sobornar()
    assert preso["guardia"]
    BF.AJ.n["pillado_guardia_pct"] = 0
    try:
        bf.trapichear(random.Random(3))
    finally:
        BF.AJ.n["pillado_guardia_pct"] = BF.AJ._n["pillado_guardia_pct"]
    assert preso["peculio"] > 0 and "Mañana" in bf.trapichear()
    preso["motin"] = p.dia
    assert any("Motín" in t for t, *_ in bf.opciones_carcel(lambda t, f=None, **kw: (t, f)))
    c = preso["conducta"]
    bf.motin("ayudar")
    assert preso["conducta"] > c and preso["motin"] == -1


def test_el_infiltrado(robot):
    p = robot.nueva_partida()
    bf = p.sis.bajos_fondos
    p.j.banda = 4
    fichas = p.banda_fichas()
    assert len(fichas) == 4
    BF.AJ.n["infiltrado_pct"] = 100
    try:
        bf._al_dia(azar=random.Random(4))
    finally:
        BF.AJ.n["infiltrado_pct"] = BF.AJ._n["infiltrado_pct"]
    inf = p.j.bajos_fondos.infiltrado
    assert inf
    otro = next(f for f in fichas if f["id"] != inf["id"])
    leal = int(otro.get("lealtad", 50))
    bf.senalar(otro)
    assert int(otro["lealtad"]) < leal and p.j.bajos_fondos.infiltrado
    culpable = p.banda_ficha(inf["id"])
    bf.senalar(culpable)
    assert not p.j.bajos_fondos.infiltrado and p.j.banda == 3
