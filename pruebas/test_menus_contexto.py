"""Los menús capturados no actúan sobre otra partida ni otro protagonista."""
import copy

import pytest

from juego import combate_sin_armas as S, ciclo_vida as C, menus_infancia as MI
from juego import menus_juego as MJ
from juego.entidades import Jugador
from juego.infancia_actividades import Reglas
from juego.menus import Menu, Opcion
from pruebas.test_182_trucos import _partida
from pruebas.test_infancia_integracion import nueva


def sustituir_jugador(p):
    nuevo = Jugador()
    nuevo.de_dict(copy.deepcopy(p.j.a_dict()))
    p.j = nuevo
    return nuevo


@pytest.mark.parametrize("cambio", ["cerrado", "otro_menu", "jugador", "partida"])
def test_menu_sin_armas_capturado_no_cambia_equipo_ni_cierra_el_actual(robot, cambio):
    p = _partida(robot, trucos=False)
    original = p.j
    menu = S.menu(p)
    accion = menu.opciones[1].accion
    if cambio == "cerrado":
        p.app.cerrar(menu)
    elif cambio == "otro_menu":
        p.app.abrir(Menu(p.app, "Otro menú", [Opcion("Información")]))
    elif cambio == "jugador":
        sustituir_jugador(p)
    else:
        p.app.empezar_partida(None)
    actual = p.app.partida.j
    antes = copy.deepcopy(actual.a_dict())
    equipo_original = copy.deepcopy(original.armas)
    pila = list(p.app.pila)
    accion()
    assert actual.a_dict() == antes
    assert original.armas == equipo_original
    assert p.app.pila == pila


def test_cerrar_padres_no_aplica_el_estilo_a_un_sucesor(robot):
    p = _partida(robot, trucos=False)
    original = p.j
    antes = copy.deepcopy(original.armas)
    menu = S.menu(p, al_elegir=lambda: sustituir_jugador(p))
    menu.opciones[1].accion()
    assert p.j is not original
    assert original.armas == p.j.armas == antes
    assert S.estilo(p.j) == "punos"


@pytest.mark.parametrize("ident", ["punos", "pistola"])
@pytest.mark.parametrize("cambio", ["cerrado", "jugador"])
def test_inventario_capturado_no_abre_submenus_ni_equipa_otro_personaje(robot, ident, cambio):
    p = _partida(robot, trucos=False)
    p.dar_arma("pistola", 8)
    p.elegir_arma("punos")
    MJ.menu_armas(p)
    grupo = "Cuerpo a cuerpo" if ident == "punos" else "A distancia"
    next(o for o in p.app.pila[-1].opciones if o.texto == grupo).accion()
    menu = p.app.pila[-1]
    nombre = "Combate sin armas" if ident == "punos" else p.armas_d[ident]["nombre"]
    accion = next(o.accion for o in menu.opciones if o.texto.startswith(nombre))
    if cambio == "cerrado":
        p.app.cerrar(menu)
    else:
        sustituir_jugador(p)
    antes = copy.deepcopy(p.j.a_dict())
    pila = list(p.app.pila)
    accion()
    assert p.j.a_dict() == antes
    assert p.app.pila == pila


def test_reto_infantil_no_premia_a_un_protagonista_sustituido(robot, monkeypatch):
    p = nueva(robot)
    s = p.sis.infancia
    C.cuerpo(p)["edad_dias"] = 10 * C.ANIO
    menu = p.app.pila[-1]
    menu.refrescar(False)
    ficha = next(a for a in Reglas(p.datos["infancia_actividades"]).opciones(s.edad)
                 if a["id"] == "laser_tag")
    monkeypatch.setattr(MI, "pregunta", lambda *a: ("Blanco a la izquierda", ["izquierda", "derecha"], 0))
    MI.actividad(s, ficha, menu)
    reto = p.app.pila[-1]
    accion = reto.opciones[0].accion
    original = p.j
    sustituir_jugador(p)
    antes = copy.deepcopy(p.j.a_dict())
    calendario = p.dia, p.reloj
    accion()
    assert p.j.a_dict() == antes
    assert (p.dia, p.reloj) == calendario
    assert p.app.pila[-1] is reto
    assert original.infancia.datos.get("vales", 0) == 0


def test_menu_infantil_capturado_no_cobra_ni_programa_al_sucesor(robot):
    p = nueva(robot)
    s = p.sis.infancia
    menu = p.app.pila[-1]
    p.j.infancia.datos["vales"] = 7
    sustituir_jugador(p)
    antes = copy.deepcopy(p.j.a_dict())
    menu.premios()
    menu.anio()
    assert p.j.a_dict() == antes
    assert MI.abrir(s)
    assert p.app.pila[-1] is not menu
    assert p.app.pila[-1]._infancia_jugador is p.j
    p.app.pila[-1].premios()
    assert p.j.dinero == antes["dinero"] + 7
    assert p.j.infancia.datos["vales"] == 0


def test_reto_cerrado_no_avanza_el_reloj_ni_concede_premios(robot, monkeypatch):
    p = nueva(robot)
    s = p.sis.infancia
    C.cuerpo(p)["edad_dias"] = 10 * C.ANIO
    menu = p.app.pila[-1]
    menu.refrescar(False)
    ficha = next(a for a in Reglas(p.datos["infancia_actividades"]).opciones(s.edad)
                 if a["id"] == "laser_tag")
    monkeypatch.setattr(MI, "pregunta", lambda *a: ("Blanco", ["acierto", "fallo"], 0))
    MI.actividad(s, ficha, menu)
    reto = p.app.pila[-1]
    accion = reto.opciones[0].accion
    p.app.cerrar(reto)
    antes = copy.deepcopy(p.j.a_dict())
    calendario = p.dia, p.reloj
    accion()
    assert p.j.a_dict() == antes
    assert (p.dia, p.reloj) == calendario


def test_cerrar_reto_no_realiza_la_actividad_con_un_sucesor(robot, monkeypatch):
    p = nueva(robot)
    s = p.sis.infancia
    C.cuerpo(p)["edad_dias"] = 10 * C.ANIO
    menu = p.app.pila[-1]
    menu.refrescar(False)
    ficha = next(a for a in Reglas(p.datos["infancia_actividades"]).opciones(s.edad)
                 if a["id"] == "laser_tag")
    monkeypatch.setattr(MI, "pregunta", lambda *a: ("Blanco", ["acierto", "fallo"], 0))
    MI.actividad(s, ficha, menu)
    reto = p.app.pila[-1]
    reto.al_cerrar = lambda: sustituir_jugador(p)
    original = p.j
    calendario = p.dia, p.reloj
    reto.opciones[0].accion()
    assert p.j is not original
    assert (p.dia, p.reloj) == calendario
    assert p.j.infancia.datos.get("vales", 0) == 0
    assert original.infancia.datos.get("vales", 0) == 0
