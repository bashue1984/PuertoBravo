"""Issue 140 (1.8.6): los de tu banda llevan tus negocios, de día y de noche."""
import random

from juego import banda_negocios as BN, config
from juego.menus import Opcion
from pruebas.test_185_sedes import _banda
from pruebas.test_186_negocios_mas import _mio


def _con_banda(robot, lid="pb_taxis", modo="cuenta"):
    p, l = _mio(robot, lid)
    _banda(p)
    p.cfg["banda_negocios"] = modo
    return p, l


def test_la_opcion_existe_con_sus_grados():
    assert config.POR_DEFECTO["banda_negocios"] == "cuenta" and config.OPCIONES["banda_negocios"] == ["cuenta", "caja", "no"]


def test_llevar_un_negocio_desde_el_menu_de_tareas(robot):
    p, l = _con_banda(robot)
    f = p.banda_fichas()[0]
    hecho = []

    def poner(t, texto):
        return lambda: (f.__setitem__("tarea", t), hecho.append(texto))
    ops = p.sis.banda_negocios.opciones_tarea(f, poner)
    assert ops and "Llevar un negocio" in ops[0].texto
    ops[0].accion()
    m = robot.app.pila[-1]
    o = next(o for o in m.opciones if l.nombre in o.texto and "noche" in o.texto)
    o.accion()
    assert BN.leer_tarea(f["tarea"]) == (l.id, "noche") and hecho
    assert p.sis.banda_negocios.quien(l, "noche") is f and p.sis.banda_negocios.lleva(l)
    assert "turno de noche" in p.bp_tarea_txt(f["tarea"])
    # otro al mismo turno deja sin tarea al de antes
    g = p.banda_fichas()[1]
    p.sis.banda_negocios._asignar(g, l, "noche", lambda t, x: (lambda: g.__setitem__("tarea", t)))()
    assert f["tarea"] == "" and p.sis.banda_negocios.quien(l, "noche") is g


def test_al_acabar_el_turno_deja_lo_hecho_en_tu_cuenta_o_en_la_caja(robot):
    p, l = _con_banda(robot)
    f = p.banda_fichas()[0]
    f["tarea"], f["lealtad"] = BN.tarea(l.id, "dia"), 90
    banco = p.j.banco
    n = p.sis.banda_negocios._turno(l, f, "dia", azar=random.Random(1))
    assert n > 0 and p.j.banco == banco + n
    assert f["practica_neg"][l.id] == 1 and int(f.get("meritos", 0)) >= 1
    p.cfg["banda_negocios"] = "caja"
    caja = p.bp()["caja"]
    n = p.sis.banda_negocios._turno(l, f, "dia", azar=random.Random(1))
    assert p.bp()["caja"] == caja + n


def test_cuenta_lo_que_sabe_hacer_y_la_practica(robot):
    p, l = _con_banda(robot)
    bueno, malo = dict(p.banda_fichas()[0]), dict(p.banda_fichas()[1])
    bueno["conduccion"], malo["conduccion"] = 95, 5
    assert p.sis.banda_negocios.rinde(bueno, l) > p.sis.banda_negocios.rinde(malo, l)
    antes = p.sis.banda_negocios.rinde(bueno, l)
    bueno["practica_neg"] = {l.id: 20}
    assert p.sis.banda_negocios.rinde(bueno, l) > antes


def test_de_noche_el_negocio_no_cierra_y_entra_menos_gente(robot):
    p, l = _con_banda(robot, lid="pb_restaurante")
    assert not p.sis.clientela.abierto(l, 3)
    f = p.banda_fichas()[0]
    f["tarea"] = BN.tarea(l.id, "noche")
    assert p.sis.clientela.abierto(l, 3)
    assert p.sis.clientela._demanda(l, 3) < p.sis.clientela._demanda(l, 10)
    assert p.sis.clientela._empresa(l)[3]                   # cuenta como plantilla: te llaman
    p.reloj = 3 * 60
    assert p.sis.clientela._quien(l) == f["n"]               # quien llama es el de los tuyos que está de turno


def test_quien_sisa_y_le_pillan_se_decide_en_el_movil(robot):
    p, l = _con_banda(robot)
    f = p.banda_fichas()[0]
    f["tarea"], f["lealtad"] = BN.tarea(l.id, "dia"), 10
    BN.AJ.n["sisa_prob"], BN.AJ.n["pillar_prob"] = 100, 100
    try:
        p.sis.banda_negocios._turno(l, f, "dia", azar=random.Random(3))
    finally:
        BN.AJ.n["sisa_prob"], BN.AJ.n["pillar_prob"] = BN.AJ._n["sisa_prob"], BN.AJ._n["pillar_prob"]
    st = p.j.banda_negocios
    assert len(st.pillados) == 1 and p.sis.banda_negocios.opciones_movil(Opcion)
    x = st.pillados[0]
    banco = p.j.banco
    p.sis.banda_negocios.resolver(x, "descontar")
    assert p.j.banco == banco + x["euros"] and f["lealtad"] == 0 and not st.pillados


def test_de_noche_puede_pasar_algo(robot):
    p, l = _con_banda(robot)
    f = p.banda_fichas()[0]
    f["tarea"] = BN.tarea(l.id, "noche")
    vistos = set()
    for semilla in range(60):
        f["baja"] = 0
        _, texto = p.sis.banda_negocios._riesgo(l, f, 100, random.Random(semilla))
        vistos.add(texto.split()[0])
        assert f["n"] in texto
    assert len(vistos) >= 3


def test_si_el_negocio_deja_de_ser_tuyo_se_queda_sin_tarea_y_sirve_de_tapadera(robot):
    p, l = _con_banda(robot)
    f = p.banda_fichas()[0]
    f["tarea"] = BN.tarea(l.id, "dia")
    p.j.propiedades.remove(l.id)
    p.sis.banda_negocios._al_dia(p.dia)
    assert f["tarea"] == ""


def test_con_la_opcion_en_no_no_se_puede(robot):
    p, l = _con_banda(robot, modo="no")
    assert p.sis.banda_negocios.opciones_tarea(p.banda_fichas()[0], lambda t, x: (lambda: None)) == []
