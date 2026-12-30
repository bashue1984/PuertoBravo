"""Las redes de los capítulos se restauran y contratan sin tocar la ciudad."""
import copy
import json

import pygame
import pytest

from juego import conservacion_urbana as CU, ecologia_local as EL, estado_redes as ER, fenomenos_locales as FL
from juego import redes_epocas as RE, infraestructura_epocas as IE, i18n
from juego.almacen_industrial import zona
from juego.entidades import Jugador
from juego.menus import Menu
from pruebas.test_182_trucos import _poner
from pruebas.test_comunidades import elegir, fila
from pruebas.test_cronicas_mundo import tomo
from pruebas.test_diario_guerra import diario
from pruebas.test_historica import partida
from pruebas.test_orbita import telefono
from pruebas.test_travesia_1912 import abrir


@pytest.mark.parametrize("anio", [-183000000, -21000, 410, 1912, 2026, 2550])
def test_impacto_y_reparacion_locales(robot, anio):
    p = partida(robot, fauna_poblados=False)
    e = EL.Paraje(p, anio)
    antes = copy.deepcopy(ER.zona(p)), p.dia, p.reloj, p.pos()
    assert FL.evento(e, "terremoto")
    r = FL._estado(e)
    assert len(r["danos"]) == 4 and any(CU.salud(p, k, anio) == 0 for k in r["danos"])
    assert all(CU.salud(p, k, anio + 1) == 100 for k in r["danos"])
    assert (ER.zona(p), p.dia, p.reloj, p.pos()) == antes
    assert FL._reparar(e) and not FL._reparar(e)
    assert all(CU.salud(p, k, anio) == 100 for k in r["danos"])


def test_plan_visita_y_reparacion_en_roma(robot):
    p = tomo(robot)
    p.cfg["fauna_poblados"] = False
    antes = p.dia, p.reloj, p.pos(), copy.deepcopy(ER.zona(p))
    elegir(robot, "Roma, año")
    elegir(robot, "Servicios de la época")
    menu = p.app.pila[-1]
    e = EL.Paraje(p, 410)
    dinero = p.j.dinero
    caducada = fila(p, "Contratar Río y azud").accion
    elegir(robot, "Contratar Río y azud")
    caducada()
    assert p.j.dinero == dinero - IE.tarifa(e, IE.PUNTOS[0])
    assert FL.evento(e, "tsunami")
    menu.refrescar(False)
    elegir(robot, "Punto 1 de cuatro")
    assert not zona(p, 410).get("paso")
    elegir(robot, "Solicitar visita para Río y azud")
    assert IE.disponible(e, IE.PUNTOS[0]) and not IE.disponible(e, IE.PUNTOS[1])
    elegir(robot, "Punto 1 de cuatro")
    assert zona(p, 410)["paso"] == 1
    elegir(robot, "Riesgos naturales")
    elegir(robot, "Restablecer servicios")
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Punto 2 de cuatro")
    assert zona(p, 410)["paso"] == 2
    assert (p.dia, p.reloj, p.pos(), ER.zona(p)) == antes
    obsoleta = fila(p, "Esperar un turno local").accion
    robot.tecla(pygame.K_ESCAPE)
    previo = copy.deepcopy(zona(p, 410))
    obsoleta()
    assert zona(p, 410) == previo
    j = Jugador()
    j.de_dict(json.loads(json.dumps(p.j.a_dict())))
    assert j.redes.datos["historicas"]["410"] == previo


def _abrir(p, anio, vigente=lambda: True):
    pagina = Menu(p.app, "Capítulo", RE.opciones(p, anio, vigente))
    p.app.abrir(pagina)
    fila(p, "Servicios de la época").accion()
    return EL.Paraje(p, anio)


def test_futuro_nube_caducidad_y_ajustes(robot):
    p = partida(robot, fenomenos_locales=False)
    _poner(p, "servicios_personales_gratis")
    e = _abrir(p, 2550)
    dinero = p.j.dinero
    elegir(robot, "Contratar Nube de la expedición")
    elegir(robot, "Archivar informe")
    assert p.j.dinero == dinero and fila(p, "Informe del turno 0")
    assert not IE.tarifa(EL.Paraje(p, 1912), IE.NUBE)
    p.cfg["almacenamiento"] = False
    FL.paso(e)
    assert not IE.archivar(e)
    p.cfg["almacenamiento"] = True
    assert IE.contrato(e, IE.NUBE)["restan"] == 30
    for _ in range(30):
        FL.paso(e)
    assert not IE.contrato(e, IE.NUBE) and not IE.archivar(e)
    assert IE._cuenta(e)["informe"]["estado"] == [100] * 4
    assert not ER.cuenta(p).get("discos")
    CU.desgaste(p, IE.PUNTOS[3], 100, "uso", e.anio)
    assert not IE.conexion(e)
    p.app.pila[-1].refrescar(False)
    elegir(robot, "Restaurar Enlace de datos óptico a mano")
    assert IE.conexion(e) and fila(p, "Informe del turno 0")


def test_propiedad_y_truco_separados_del_presente_y_otras_epocas(robot):
    p = partida(robot, fauna_poblados=False)
    p.j.dinero = 400000
    e = _abrir(p, 410)
    coste = CU.regla(p, "precio_mapa", 150000)
    assert FL.evento(e, "matorral", intensidad=2) and not CU.salud(p, IE.PUNTOS[3], 410)
    elegir(robot, "Adquirir la infraestructura")
    assert p.j.dinero == 400000 - coste
    elegir(robot, "Truco. Proteger este capítulo")
    assert all(CU.salud(p, k, 410) == 100 for k in IE.PUNTOS) and IE.protegida(p, 410)
    assert not CU.protegida(p) and not IE.protegida(p, 1912)
    FL.paso(e)
    assert FL.evento(e, "inundacion")
    assert FL._estado(e)["nivel"] > 50 and not FL._estado(e)["danos"]
    assert all(IE.disponible(e, k) for k in IE.PUNTOS)
    assert not CU.desgaste(p, "equipo:carbon", 10, "uso", 410)
    assert CU.desgaste(p, "equipo:carbon", 10, "uso", 1912) == 10
    p.cfg["permitir_trucos"] = False
    assert not IE.protegida(p, 410)


def test_prevencion_intensidad_y_restauracion_no_borran_desgaste(robot):
    p = partida(robot, fauna_poblados=False)
    e = EL.Paraje(p, 410)
    k = IE.PUNTOS[3]
    CU.desgaste(p, k, 20, "uso", 410)
    assert FL.refugio(e)
    assert "Intensidad del incendio, 2" in FL.evento(e, "matorral", intensidad=2)
    assert 0 < CU.salud(p, k, 410) < 80
    assert FL._reparar(e) and CU.salud(p, k, 410) == 80
    p.cfg["desastres_urbanos"] = False
    assert FL.evento(EL.Paraje(p, 1250), "terremoto") and not CU._leer(p, 1250).get("estado")
    p.cfg["incendios_campo"] = False
    assert not FL.evento(EL.Paraje(p, 1521), "forestal")


def test_no_interactuar_tras_cambio_de_contexto(robot):
    p = partida(robot)
    acceso = [True]
    e = _abrir(p, 410, lambda: acceso[0])
    accion = fila(p, "Contratar Río y azud").accion
    riesgos = fila(p, "Riesgos naturales").accion
    antes = p.j.dinero, copy.deepcopy(zona(p, 410))
    acceso[0] = False
    accion()
    riesgos()
    assert p.app.pila[-1].titulo.startswith("Servicios de la época")
    acceso[0], p.cfg["servicios_urbanos"] = True, False
    accion()
    assert not FL.paso(e)
    p.cfg["servicios_urbanos"], p.en_servidor = True, True
    accion()
    assert (p.j.dinero, zona(p, 410)) == antes


def test_turnos_y_alertas_en_ingles(robot, monkeypatch):
    p = partida(robot, fauna_poblados=False)
    monkeypatch.setattr(i18n, "_estado", i18n._estado.copy())
    monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
    assert i18n.cargar("en") == "en"
    pagina = Menu(p.app, "Chapter", RE.opciones(p, 2550, lambda: True))
    p.app.abrir(pagina)
    robot.tecla(pygame.K_RETURN)
    menu = p.app.pila[-1]
    espera = fila(p, "Wait one local turn")
    menu.i = menu.opciones.index(espera)
    robot.tecla(pygame.K_F1)
    assert "Advance time in this era only" in robot.dicho()
    assert fila(p, "Subscribe to Expedition cloud storage")
    e = EL.Paraje(p, 2550)
    assert "Fire intensity, 3 out of three." in FL.evento(e, "matorral", intensidad=3)
    menu.refrescar(False)
    assert fila(p, "Archive offline")


def test_1912_y_anuario_no_confunden_menus_ni_anios(robot):
    p = partida(robot)
    abrir(robot, p)
    elegir(robot, "Servicios de la época, 1912")
    elegir(robot, "Esperar un turno local")
    assert zona(p, 1912)["servicios"]["turno"] == 1
    vieja = fila(p, "Esperar un turno local").accion
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Vivir los años")
    elegir(robot, "Servicios de la época, 1913")
    elegir(robot, "Esperar un turno local")
    vieja()
    assert zona(p, 1913)["servicios"]["turno"] == zona(p, 1912)["servicios"]["turno"] == 1


def test_diario_de_guerra_sin_nube_modernizada(robot):
    p = diario(robot)
    elegir(robot, "Primera Guerra")
    elegir(robot, "1914")
    elegir(robot, "Servicios de la época, 1914")
    elegir(robot, "Esperar un turno local")
    assert zona(p, 1914)["servicios"]["turno"] == 1
    assert not any("Nube de la expedición" in o.texto for o in p.app.pila[-1].opciones)


def test_estacion_meridiano_contrata_su_propia_nube(robot):
    p = partida(robot)
    telefono(robot)
    elegir(robot, "Servicios de la época, 2186")
    elegir(robot, "Contratar Nube de la expedición")
    elegir(robot, "Archivar informe")
    assert zona(p, 2186)["servicios"]["informe"]["turno"] == 0
