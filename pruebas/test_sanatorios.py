"""Sedes, visitas, cuidados y expedientes de alta independientes de la otra época."""
import json
from pathlib import Path

import pygame
import pytest

from herramientas.i18n.fusionar import problema
from juego import cabildos, categorias_lugar, combate_interiores, menus_civicos, menus_lugar, mundo
from juego import sanatorios, sanatorios_datos as SD
from pruebas.test_184_epocas import _a_new_calder
from pruebas.test_agenda_municipal import elegir
from pruebas.test_comunidades import fila, partida
from pruebas.test_interiores_fisicos import caminar, situar


def preparar(robot, mapa="puerto_bravo"):
    p = partida(robot)
    p.cfg["politica_municipal"] = "efectos"
    p.cfg["movimiento"] = "brujula"
    p.cfg["vida_realista"] = False
    l = p.lugares[SD.CENTROS[mapa][0]]
    if mapa != p.mundo.id:
        p.cambiar_mapa(mapa, l.x, l.y)
    assert p.mundo.id == mapa
    p.j.dinero = 200
    return p, l


def abrir(p, l):
    p.j.x, p.j.y = l.x, l.y
    menus_lugar.lugar(p, l)
    assert fila(p, "Cuidados y derechos").ayuda
    assert fila(p, "Terapia: una hora").ayuda


def test_lugares_solo_locales_respetan_mapas_ausentes_y_mods():
    d = mundo.cargar_datos(traducir=False)
    SD.instalar(d)
    for mapa, (clave, nombre, _, _) in SD.CENTROS.items():
        ms = next(m for m in d["mapas"] if m["id"] == mapa)
        l, = [x for x in ms["lugares"] if x["id"] == clave]
        assert l["nombre"] == nombre and clave in d["solo_sin_conexion"]["lugares"]
    vacio = {"mapas": []}
    SD.instalar(vacio)
    assert vacio == {"mapas": []}


@pytest.mark.parametrize("mapa", list(SD.CENTROS))
def test_cada_puerta_en_salud_gps_terapia_y_rescate(robot, mapa):
    p, l = preparar(robot, mapa)
    categorias = categorias_lugar.para(p.datos, p.mundo)
    assert l in categorias_lugar.agrupar(p, p.mundo.lugares.values(), categorias)["salud"]
    assert p.mundo.transitable(l.x, l.y)
    assert all(q is l or abs(q.x - l.x) + abs(q.y - l.y) > 7 for q in p.mundo.lugares.values())
    p.j.x, p.j.y = l.x, l.y + 17
    menus_civicos.abrir(p)
    elegir(robot, "Marcar " + l.nombre)
    assert p.gps["dest"] == (l.x, l.y)
    robot.tecla(pygame.K_ESCAPE)
    abrir(p, l)
    p.mv()["estres"] = 80
    dinero = p.j.dinero
    elegir(robot, "Terapia: una hora")
    assert p.mv()["estres"] < 80 and p.j.dinero < dinero, (p.j.dinero, p.reloj, p.sis.terapia.contexto(l), robot.dicho()[-520:])
    elegir(robot, "Asamblea y crónica local")
    elegir(robot, "Abrir asamblea")
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Cuidados y derechos")
    viejo = elegir(robot, "Hablar con la persona")
    elegir(robot, "Solicitar una revisión")
    viejo()
    assert sanatorios._fase(p, l) == 2 and not cabildos.consultar(p)["ayuda"]
    rescate = elegir(robot, "Acompañar a la persona")
    d = cabildos.consultar(p)
    assert sanatorios._fase(p, l) == 3 and d["ayuda"] and d["activa"]
    n = len(d["cronica"])
    rescate()
    assert len(d["cronica"]) == n
    assert fila(p, "Alta voluntaria").ayuda


def test_en_paseo_libre_puerta_recepcion_sala_y_consulta(robot):
    p, l = preparar(robot)
    abrir(p, l)
    elegir(robot, "Paseo libre dentro del edificio")
    s = p.app.pila[-1]
    assert isinstance(s, combate_interiores.Escena) and s.plano is not None
    robot.tecla(pygame.K_l)
    assert fila(p, "Recepción del sanatorio").ayuda
    assert fila(p, "Consulta de terapia").ayuda
    robot.tecla(pygame.K_ESCAPE)
    caminar(robot, s, (8, 3))
    robot.tecla(pygame.K_RETURN)
    assert fila(p, "Cuidados y derechos").ayuda
    robot.tecla(pygame.K_ESCAPE)
    situar(s, "sala")
    robot.tecla(pygame.K_RETURN)
    elegir(robot, "Hablar con la persona")
    assert sanatorios._fase(p, l) == 1
    robot.tecla(pygame.K_ESCAPE)
    situar(s, "consulta")
    robot.tecla(pygame.K_RETURN)
    dinero = p.j.dinero
    situar(s, "sala")
    elegir(robot, "Terapia: una hora")
    assert p.j.dinero == dinero
    situar(s, "consulta")
    p.mv()["estres"] = 80
    elegir(robot, "Terapia: una hora")
    assert p.mv()["estres"] < 80
    robot.tecla(pygame.K_ESCAPE)
    situar(s, "puerta")
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is p and p._combate_interior is None


def test_una_visita_no_afecta_a_otra_epoca_ni_a_otro_cuerpo(robot):
    p, l = preparar(robot)
    abrir(p, l)
    elegir(robot, "Cuidados y derechos")
    elegir(robot, "Hablar con la persona")
    revisar = fila(p, "Solicitar una revisión").accion
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    revisar()
    assert sanatorios._fase(p, l) == 1
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    q = robot.app.partida
    assert sanatorios._fase(q, q.lugares[l.id]) == 1
    _a_new_calder(q)
    assert sanatorios._fase(q, q.lugares["sanatorio_bahia_1929"]) == 0


def test_no_hay_atencion_a_distancia_o_en_red(robot):
    p, l = preparar(robot)
    abrir(p, l)
    elegir(robot, "Cuidados y derechos")
    hablar = fila(p, "Hablar con la persona").accion
    p.j.x += 50
    hablar()
    assert sanatorios._fase(p, l) == 0
    p.j.x = l.x
    p.en_servidor = True
    hablar()
    assert sanatorios._fase(p, l) == 0 and not sanatorios.rutas(p, None)


def test_alta_previa_y_posterior_ayuda_a_familias_cuentan_una_sola_vez(robot):
    p, l = preparar(robot)
    abrir(p, l)
    elegir(robot, "Cuidados y derechos")
    for frase in ("Hablar con la persona", "Solicitar una revisión", "Acompañar a la persona"):
        elegir(robot, frase)
    assert not cabildos.consultar(p)
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Asamblea y crónica")
    elegir(robot, "Abrir asamblea")
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Cuidados y derechos")
    ayudar = elegir(robot, "Acompañar a las familias")
    d = cabildos.consultar(p)
    assert d["ayuda"] and d["activa"]
    n = len(d["cronica"])
    ayudar()
    assert len(d["cronica"]) == n


def test_centros_y_puntos_en_ingles():
    raiz = Path(__file__).resolve().parents[1]
    textos = json.loads((raiz / "data/idiomas/en/mods/sanatorios.json").read_text(encoding="utf-8"))["textos"]
    for es, en in textos.items():
        assert not problema(es, en), (es, en)
    assert {textos[nombre] for _, nombre, _, _ in SD.CENTROS.values()} == {
        "Bay Sanatorium", "Olive Grove Sanatorium", "Calder Sanatorium"}
    assert textos["Cuidados y derechos de los pacientes"] == "Patient care and rights"
    assert textos["Sala de pacientes"] == "Patients’ lounge"
