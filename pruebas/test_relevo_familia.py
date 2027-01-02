"""Continuidad de la familia al cambiar de generación por las rutas locales."""
import copy

import pygame

from juego import ciclo_vida as C, espiritu_estado as E, familia as F
from juego import menus_mente_vida as MV
from juego.menus import Menu
from pruebas.test_182_trucos import _poner
from pruebas.test_herencia_personaje import preparar, hijo, elegir


def partida(robot, modo="preguntar"):
    p = preparar(robot)
    p.cfg["muerte_permanente"] = p.cfg["familia_prota"] = True
    p.cfg["muerte_permanente_relevo"] = modo
    return p


def nacer(p, nombre, sexo, edad=18, extra=0, pareja=None):
    dias = p.fam_dias_para(edad) + extra
    return p.fam_nacer(nombre, sexo=sexo, edad=dias, pareja=pareja)


def morir(p):
    p.j.salud = 0
    p.morir()


def familia(p):
    return {x["nombre"]: x for x in p.sis.familia_prota.miembros()}


def test_relevo_con_hermanos_menores_testamento_prioritario_y_carga(robot):
    p = partida(robot)
    p.j.pareja = p.j.convive = "lucia"
    p.relacion("lucia")["estado"] = "pareja"
    nacer(p, "Nora", "m", extra=20)
    leo = nacer(p, "Leo", "h", extra=1)
    nacer(p, "Sara", "m", 10)
    nacer(p, "Pablo", "h", 7, pareja="sin_contacto")
    p.mv()["testamento"] = {"relevo": "h:" + str(leo["id"])}
    p.j.dinero, p.j.banco = 3000, 4500
    casas = list(p.j.propiedades)
    morir(p)
    m = p.app.pila[-1]
    assert isinstance(m, Menu)
    assert m.opciones[0].texto.startswith("Continuar como Leo, tu hijo, hombre de 18 años")
    assert m.opciones[1].texto.startswith("Continuar como Nora, tu hija")
    assert m.opciones[2].texto.startswith("Continuar como Lucía Ferrer, tu pareja")
    assert not any("Nico" in o.texto for o in m.opciones)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is m
    elegir(robot, "Continuar como Leo")
    robot.saltar_dialogos()
    assert (p.j.dinero, p.j.banco, p.j.propiedades) == (3000, 4500, casas)
    assert not p.fam_hijos() and not p.j.pareja and p.j.relaciones["lucia"]["parentesco"] == "progenitor"
    parientes = familia(p)
    assert parientes["Nora"]["parentesco"] == "tu hermana"
    assert parientes["Sara"]["vive_con"] == "Lucía Ferrer, su madre"
    assert parientes["Pablo"]["vive_con"] == "Carmen, tu abuela"
    assert parientes["Nico"]["parentesco"] == "tu tío"
    assert parientes["Lola"]["parentesco"] == "una pariente tuya"
    robot.app.empezar_partida(p.a_dict())
    nuevo = robot.app.partida
    assert familia(nuevo)["Nora"]["parentesco"] == "tu hermana"
    nuevo.sis.familia_prota.menu()
    assert any(o.texto.startswith("Llamar a Nora, tu hermana") for o in nuevo.app.pila[-1].opciones)


def test_hermano_de_serie_se_puede_elegir_y_no_se_llama_a_si_mismo(robot):
    p = partida(robot)
    fp = p.sis.familia_prota
    fp.llamar(fp.miembro("hermano"))
    morir(p)
    elegir(robot, "Continuar como Nico")
    assert p.j.nombre == "Nico" and p.vs_edad() == 21
    assert "Nico" not in familia(p)
    assert familia(p)["Carmen"]["parentesco"] == "tu madre"
    assert familia(p)["Lola"]["parentesco"] == "tu prima"


def test_hermano_automatico_exige_testamento_expreso(robot):
    p = partida(robot, "heredero")
    assert p.vs_relevo_elegido() is None
    assert ("f:hermano", "Nico") in p.vs_herederos()
    p.j.dinero = 10000
    MV.menu_testamento(p)
    m = p.app.pila[-1]
    quien = next(o for o in m.opciones if o.texto.startswith("Quién sigue tu historia"))
    quien.ajuste(1)
    elegir(robot, "Firmar ante notario")
    assert p.vs_relevo_elegido() == "f:hermano"
    dinero = p.j.dinero
    morir(p)
    assert p.j.nombre == "Nico" and p.j.dinero == dinero


def test_tutela_no_convierte_al_hermano_en_hijo_y_termina_al_crecer(robot):
    p = partida(robot, "heredero")
    p.j.personaje = "propio"
    nacer(p, "Clara", "m", extra=1)
    menor = nacer(p, "Teo", "h", 17)
    morir(p)
    robot.saltar_dialogos()
    assert p.fam_hijos() == [menor] and menor["tutela"] == "hermano" and menor["custodia"] == "tuya"
    assert "Teo: tu hermano" in p.sis.historia_mas.arbol()
    assert not p.sis.historia_mas.candidatos()
    menor.update(edad=p.fam_dias_para(F.ETAPAS[-1]["edad_desde"]) + 1, edad_dia=p.dia)
    assert not any(k.startswith("h:") for k, _ in p.vs_relevos())
    p.sis.familia_prota._al_dia(p.dia)
    assert not p.fam_hijos() and familia(p)["Teo"]["parentesco"] == "tu hermano"
    assert p.sis.familia_prota.es_adulto(familia(p)["Teo"])


def test_hermano_comunitario_conserva_identidad_y_desaparece_si_muere(robot):
    p = partida(robot)
    mayor, otro = hijo(p, "Elena", 30), hijo(p, "Luis", 22)
    morir(p)
    elegir(robot, "Continuar como Elena")
    robot.saltar_dialogos()
    assert C.cuerpo(p)["id"] == mayor["id"]
    assert familia(p)["Luis"]["familia_id"] == otro["id"]
    assert any(x["nombre"] == "Luis" for x in p.vs_candidatos())
    p.sis.familia_prota.menu()
    menu = p.app.pila[-1]
    accion = next(o.accion for o in menu.opciones if o.texto.startswith("Llamar a Luis"))
    antes = copy.deepcopy(p.j.familia_prota.gente)
    otro["cuerpo"]["muerto"] = True
    accion()
    assert p.j.familia_prota.gente == antes and "Luis" not in familia(p)
    assert not any(x["nombre"] == "Luis" for x in p.vs_candidatos())


def test_espiritu_precede_al_relevo_y_no_cambia_los_parentescos(robot):
    p = partida(robot)
    _poner(p, "envejecimiento_espiritual")
    h = nacer(p, "Ana", "m", extra=1)
    morir(p)
    assert E.en_espiritu(p) and p.fam_hijos() == [h] and not p.j.familia_prota.extra


def test_pasar_el_testigo_voluntario_excluye_menores_y_conserva_el_arbol(robot):
    p = partida(robot)
    nacer(p, "Eva", "m", extra=1)
    nacer(p, "Gael", "h", 12)
    hm = p.sis.historia_mas
    candidatos = hm.candidatos()
    assert [c["nombre"] for c in candidatos] == ["Eva"]
    hm.pasar_testigo(candidatos[0])
    assert p.j.nombre == "Eva" and p.j.genero == "m"
    assert "Gael: tu hermano" in hm.arbol()
    antes = p.j.dinero
    hm.pasar_testigo(candidatos[0])
    assert p.j.dinero == antes

def test_relevo_comunitario_reutiliza_cuerpo_del_hermano_sin_duplicarlo(robot):
    p = partida(robot)
    hijo(p, "Lara", 28)
    hermano = hijo(p, "Biel", 23)
    morir(p)
    elegir(robot, "Continuar como Lara")
    robot.saltar_dialogos()
    assert C.cuerpo(p)["id"] != hermano["id"]
    ident = hermano["cuerpo"]["id"]
    morir(p)
    elegir(robot, "Continuar como Biel")
    assert C.cuerpo(p)["id"] == ident and p.j.nombre == "Biel"
    assert "Biel" not in familia(p)
    assert not any((getattr(q, "ciclo_vida", None) or {}).get("id") == ident for q in p.personas)
