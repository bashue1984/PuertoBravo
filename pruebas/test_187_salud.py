"""Issue 141 (1.8.6): la salud de cada día: enfermedades, médico de cabecera, farmacia, dentista, seguro, muletas y cicatrices."""
import random

from juego import config, salud as S


def _p(robot, modo="normales"):
    p = robot.nueva_partida()
    p.cfg["enfermedades"] = modo
    return p


def test_la_opcion_existe():
    assert config.POR_DEFECTO["enfermedades"] == "normales" and config.OPCIONES["enfermedades"] == ["normales", "suaves", "no"]
    assert {e["id"] for e in S.enfermedades()} >= {"resfriado", "gripe", "intoxicacion", "resaca", "quemadura", "alergia", "muelas"}


def test_enfermar_se_nota_y_se_cura_sola(robot):
    p = _p(robot)
    sa = p.sis.salud
    v0, a0 = p.mod_velocidad(), p.mod_punteria()
    assert sa.enfermar("gripe")
    assert p.mod_velocidad() < v0 and p.mod_punteria() < a0 and "gripe" in sa.estado_txt()
    p.dia = int(p.j.salud_vida.enferma["hasta"])
    sa._al_dia(p.dia, azar=random.Random(1))
    assert sa.actual() is None


def test_la_gripe_pide_receta_y_la_farmacia_la_cura_antes(robot):
    p = _p(robot)
    sa = p.sis.salud
    p.j.dinero = 1000
    sa.enfermar("gripe")
    gripe = S.enfermedad("gripe")
    hasta = p.j.salud_vida.enferma["hasta"]
    sa.remedio(gripe)()
    assert p.j.salud_vida.enferma["hasta"] == hasta                 # sin receta, no te la venden
    assert "antiviral" in sa.consulta() and p.j.salud_vida.receta == "gripe"
    sa.remedio(gripe)()
    assert p.j.salud_vida.enferma["hasta"] == p.dia + 1


def test_el_seguro_abarata_y_la_muela_la_arregla_el_dentista(robot):
    p = _p(robot)
    sa = p.sis.salud
    p.j.dinero = 5000
    assert sa.precio_consulta() > 0 and sa.factor_hospital() == 1.0
    p.j.salud_vida.seguro = True
    assert sa.precio_consulta() == 0 and sa.factor_hospital() < 1.0 and sa.precio_dentista() < S.AJ.entero("dentista")
    sa.enfermar("muelas")
    sa.dentista()
    assert sa.actual() is None


def test_la_resaca_viene_al_dia_siguiente(robot):
    p = _p(robot)
    sa = p.sis.salud
    for _ in range(4):
        sa.al_beber()
    sa._al_dia(p.dia + 1, azar=random.Random(1))
    assert sa.actual() and sa.actual()["id"] == "resaca"


def test_muletas_y_cicatrices(robot):
    p = _p(robot)
    sa = p.sis.salud
    v0 = p.mod_velocidad()
    assert sa.al_escayolar() and p.mod_velocidad() < v0
    S.AJ.n["cicatriz_pct"] = 100
    try:
        assert sa.al_caer(azar=random.Random(1))
    finally:
        S.AJ.n["cicatriz_pct"] = S.AJ._n["cicatriz_pct"]
    assert "cicatriz" in sa.aspecto_txt()


def test_comer_algo_a_punto_de_caducar_puede_sentar_mal(robot):
    p = _p(robot)
    sa = p.sis.salud
    for semilla in range(200):
        sa.al_comer({}, justo=True, azar=random.Random(semilla))
        if sa.actual():
            break
    assert sa.actual()["id"] == "intoxicacion"


def test_con_no_nada(robot):
    p = _p(robot, "no")
    assert not p.sis.salud.enfermar("gripe") and p.sis.salud.opciones_farmacia() == [] and p.sis.salud.opciones_hospital() == []
