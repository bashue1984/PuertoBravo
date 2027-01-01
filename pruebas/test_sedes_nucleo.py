"""Las sedes conservan al titular del momento de la ocupación, incluso en partidas mixtas."""
import pygame
import pytest

from juego import banda_propia as BP, menus_banda, modo_banda, sedes_banda
from juego.menus import Menu, Opcion
from pruebas.ayudas.menus import elegir
from pruebas.test_185_sedes import _comprar
from pruebas.test_base_desguarnecida import _desguarnecida, _intentar
from pruebas.test_bodas_nucleo import _alta
from pruebas.test_sedes_recuperadas import _ciudad, _recargar, _tiene, _visitar


@pytest.mark.parametrize("movil", [False, True])
def test_nucleo_ocupa_sin_barrios_y_conserva_base_militar(robot, movil):
    p, base = _desguarnecida(robot, solo=True)
    assert modo_banda.elegir(p, "nucleo")
    _intentar(robot, p, base, movil)
    elegir(robot, "Ocupar esta base sin combatir para el núcleo leal")
    x, = p.sis.sedes.lista()
    assert x["nucleo_leal"] and x["base_rival"] == base.id
    assert "sin límite" in p.app.pila[-1].opciones[0].texto.lower()
    elegir(robot, "Designar esta sede")
    robot.tecla(pygame.K_ESCAPE)
    assert modo_banda.elegir(p, "regular")
    p = _recargar(robot, p)
    assert not modo_banda.nucleo(p)
    x, = p.sis.sedes.lista()
    assert x["militar"] and x["nucleo_leal"] and base.id not in p.lugares
    nueva = p.lugares[sedes_banda.PREFIJO + str(x["uid"])]
    assert (nueva.x, nueva.y) == (base.x, base.y)
    assert nueva.nombre.startswith("Base militar. Base del núcleo leal.")
    assert p.bp_mantenimiento() == p.sis.sedes.def_tipo("piso_franco")["mantenimiento"]
    assert sedes_banda.plazas(p.j) == 0 and BP.sede(p.j) is None
    assert _tiene(_visitar(p, nueva), "Abrir Frente Sonoro")


def test_ocupar_tras_ganar_y_disolver_banda_ordinaria(robot):
    p, base = _ciudad(robot)
    _visitar(p, base)
    elegir(robot, "Dar un golpe a la base")
    p._completar_mision()
    robot.saltar_dialogos()
    p = _recargar(robot, p)
    assert modo_banda.elegir(p, "nucleo")
    _alta(p, "Iris", "m", "hm")
    _visitar(p, p.lugares[base.id])
    elegir(robot, "Convertir esta base en sede del núcleo leal")
    x, = p.sis.sedes.lista()
    assert x["base_rival"] == base.id and x["nucleo_leal"]
    assert _tiene(p.app.pila[-1], "Núcleo leal")
    elegir(robot, "Pasar lista")
    elegir(robot, "Designar esta sede")
    robot.tecla(pygame.K_ESCAPE)
    assert modo_banda.elegir(p, "regular")
    p.bp_disolver()
    p.sis.sedes.colocar(forzar=True)
    assert p.sis.sedes.lista() == [x] and x["militar"]
    assert base.id not in p.lugares


def test_sedes_compradas_y_locales_no_mezclan_los_cupos(robot):
    p, _ = _ciudad(robot)
    _comprar(p)
    original = BP.cupo(p.j), BP.tope(p.j), p.bp_devolucion()
    assert modo_banda.elegir(p, "nucleo")
    p.cfg["sedes_barrio"] = "auto"
    menus_banda.menu_sede(p, Menu, Opcion)
    menu = p.app.pila[-1]
    assert _tiene(menu, "Bases del núcleo leal, 0.")
    assert all("plazas" not in o.texto and "Podéis ser" not in o.texto for o in menu.opciones)
    menu.opciones[1].accion()
    primera, segunda = p.sis.sedes.lista()
    assert not primera.get("nucleo_leal") and segunda["nucleo_leal"]
    assert _tiene(menu, "Bases del núcleo leal, 1.")
    robot.tecla(pygame.K_ESCAPE)
    l = next(x for x in p.lugares.values() if x.tipo == "negocio")
    p.j.propiedades.append(l.id)
    opciones = p.sis.sedes.opciones_lugar(l)
    assert "núcleo" in opciones[0].texto
    opciones[0].accion()
    assert p.sis.sedes.sede_de_lugar(l)["nucleo_leal"]
    assert modo_banda.elegir(p, "regular")
    assert (BP.cupo(p.j), BP.tope(p.j), p.bp_devolucion()) == original
    assert "núcleo" in p.sis.sedes.opciones_lugar(l)[0].texto
    menus_banda.menu_sede(p, Menu, Opcion)
    assert _tiene(p.app.pila[-1], "Ahora:")
    assert _tiene(p.app.pila[-1], "Un piso franco: tienes 1.")


def test_sede_abstracta_de_la_banda_normal_no_se_reemplaza_con_el_nucleo(robot):
    p, _ = _ciudad(robot)
    p.cfg["sedes_mapa"] = "antes"
    _comprar(p)
    anterior = p.j.dinero
    assert modo_banda.elegir(p, "nucleo")
    menus_banda.menu_sede(p, Menu, Opcion)
    assert _tiene(p.app.pila[-1], "Para comprar bases del núcleo")
    assert not p.bp_comprar_sede(BP.SEDES[1])[0] and p.j.dinero == anterior
    p.cfg["sedes_mapa"] = "mapa"
    _comprar(p, "trastienda")
    anterior, segunda = p.sis.sedes.lista()
    assert not anterior.get("nucleo_leal") and segunda["nucleo_leal"]
    assert BP.sede(p.j)["id"] == "piso_franco"


def test_caja_y_puestos_del_nucleo_no_anuncian_nomina_ni_ascensos(robot):
    p, _ = _ciudad(robot)
    assert modo_banda.elegir(p, "nucleo")
    _comprar(p)
    x, = p.sis.sedes.lista()
    nueva = p.lugares[sedes_banda.PREFIJO + str(x["uid"])]
    _visitar(p, nueva)
    elegir(robot, "Para qué la usáis")
    assert x["uso"] == "escondite"
    elegir(robot, "La caja de la banda")
    assert "mantenimiento" in p.app.pila[-1].opciones[0].texto
    assert "paga" not in p.bp_meter_caja(100)
    p.dia_banda_propia()
    assert p.bp()["caja"] == 100 - p.bp_mantenimiento()
    assert modo_banda.elegir(p, "regular")
    f = p.banda_fichas()[0]
    p.sis.ascensos.dar_mando(f)
    assert not x.get("mando")
    _comprar(p)
    p.sis.ascensos.dar_mando(f)
    assert p.sis.sedes.lista()[-1]["mando"] == f["id"]


def test_olvidar_cumpleanos_solo_penaliza_banda_regular_activa(robot):
    p, _ = _ciudad(robot)
    _comprar(p)
    f = p.banda_fichas()[0]
    anterior, dia = f["lealtad"], p.sis.sedes.cumple_de(f)
    assert modo_banda.elegir(p, "nucleo")
    p.sis.sedes._cumples(dia + 1)
    assert f["lealtad"] == anterior
    assert modo_banda.elegir(p, "regular")
    p.sis.sedes._cumples(dia + 1)
    assert f["lealtad"] < anterior
