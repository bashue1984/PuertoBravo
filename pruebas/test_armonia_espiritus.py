"""Interrumpir una invocación es posible con cualquier dominio, incluso al recargar."""
import json
from pathlib import Path

import pygame
import pytest

from herramientas.i18n.fusionar import problema
from juego import armonia_espiritus as A, crisis_cotidianas as CC, karma_vidas as K, magia
from juego import menus_espiritu, menus_juego, ultratumba as U
from juego.entidades import Persona
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_ayuda_cotidiana import _abrir
from pruebas.test_hechiceros_npc import _invocar
from pruebas.test_nucleo_leal import _poner, miembro, partida


def _calle(robot):
    p = partida(robot, pacifismo=False, influencias_hostiles=True, crisis_cotidianas=True, invulnerable=False)
    p.j.x, p.j.y = 100., 90.
    assert A.disponible(p)
    return p


def _elegida(p, rebelde):
    return next((k, a) for k, a in A.opciones(p) if a["rebelde"] == rebelde)


def _menu(p, robot):
    menus_espiritu.abrir(p)
    _elegir(robot, "Invocar y armonizar espíritus")


@pytest.mark.parametrize("rebelde", [True, False])
def test_grimorio_rezar_en_el_umbral_y_no_repetir_premio(robot, rebelde):
    p = _calle(robot)
    arma = p.j.arma
    menus_juego.menu_armas(p)
    _elegir(robot, "Hechizos")
    assert any(t.startswith("Invocar espíritus. Dominio, 0 ") for t in _textos(robot))
    assert not U.consultar(p)
    _elegir(robot, "Invocar espíritus")
    clave, a = _elegida(p, rebelde)
    m = p.app.pila[-1]
    _elegir(robot, "Establecer un vínculo con " + a["nombre"])
    assert A.activa(p) == clave and a["enlace"] == "vinculo"
    assert magia.dominio(p, magia.INVOCAR) == 5 and p.j.arma == arma
    assert not A.atacantes(p)
    antes = K._resumen(p, None)
    vieja = next(o for o in m.opciones if o.texto.startswith("Armonizar a "))
    _elegir(robot, "Armonizar a ")
    despues = K._resumen(p, None)
    assert despues[0] > antes[0]
    assert not A.activa(p) and not A.enlazar(p, clave) and not U.influye(p, clave)
    assert a["reino"] == ("custodia" if rebelde else "cielo")
    assert bool(a.get("entregada")) == rebelde
    vieja.accion()
    assert K._resumen(p, None) == despues and U.consultar(p)["auxilios"] == 1


@pytest.mark.parametrize("protegido", [False, True])
def test_se_puede_cortar_el_ataque_incluso_con_trucos(robot, protegido):
    p = _calle(robot)
    if protegido:
        _poner(p, "invencible")
    _menu(p, robot)
    clave, a = _elegida(p, True)
    _elegir(robot, "Establecer un vínculo con " + a["nombre"])
    _elegir(robot, "Dejar que " + a["nombre"] + " entre")
    assert clave in dict(A.atacantes(p))
    demora = magia.ficha(p, magia.GUARDIA)["intervalo"]
    salud = p.j.salud
    p.eventos.emitir("tiempo", minutos=0., dt=0.)
    assert p.j.salud == salud
    p.eventos.emitir("tiempo", minutos=0., dt=demora)
    assert (p.j.salud == salud) == protegido
    assert a["nombre"] in robot.dicho()
    _elegir(robot, "Armonizar a " + a["nombre"])
    assert a["reino"] == "custodia" and not A.atacantes(p)
    despues = p.j.salud
    p.eventos.emitir("tiempo", minutos=0., dt=demora)
    assert p.j.salud == despues


def test_regreso_tras_cargar_y_desactivar_sin_perder_el_control(robot):
    p = _calle(robot)
    _poner(p, "todos_hechizos")
    _menu(p, robot)
    clave, a = _elegida(p, True)
    _elegir(robot, "Establecer un vínculo con " + a["nombre"])
    assert magia.dominio(p, magia.INVOCAR) == 100
    _elegir(robot, "Dejar que " + a["nombre"] + " entre")
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    assert A.activa(p) == clave
    p.cfg["influencias_hostiles"] = False
    _menu(p, robot)
    _elegir(robot, "Devolver a " + a["nombre"])
    assert not A.activa(p) and not A.atacantes(p)
    assert U.consultar(p)["almas"][clave]["reino"] == "infierno"


def test_liberar_al_poseido_y_respetar_al_nucleo(robot):
    p = _calle(robot)
    q = Persona("civil", 103., 90.)
    p.personas.append(q)
    aliado = miembro(p, nombre="Pilar")
    _menu(p, robot)
    clave, a = _elegida(p, True)
    _elegir(robot, "Establecer un vínculo con " + a["nombre"])
    assert q in A.candidatos(p, clave) and aliado not in A.candidatos(p, clave)
    assert not A.poseer(p, clave, aliado)
    _elegir(robot, "Dejar que " + a["nombre"] + " posea a ")
    assert CC.tipo(p, q) == "espiritu" and A.activa(p) == clave
    _elegir(robot, "Armonizar a " + a["nombre"])
    assert not A.activa(p) and not U.influye(p, clave)
    assert q in p.personas and not q.muerto and CC.tipo(p, q) != "espiritu"


def test_cortar_el_pacto_de_un_agresor_y_no_volver_a_invocarlo(robot):
    p, q, s, clave = _invocar(robot)
    alma = U.consultar(p)["almas"][clave]
    assert clave in dict(A.atacantes(p))
    _menu(p, robot)
    _elegir(robot, "Armonizar a " + alma["nombre"])
    assert clave not in s.aliados and alma["reino"] == "custodia"
    s.considerar(q, 100.)
    assert clave not in s.aliados and not A.enlazar(p, clave)


def test_catalogos_del_ritual():
    originales = None
    for idioma in ("en", "de", "pt", "pl", "ru", "vi", "zh"):
        ruta = Path("data/idiomas") / idioma / "mods/armonia_espiritus.json"
        textos = json.loads(ruta.read_bytes())["textos"]
        if originales is None:
            originales = set(textos)
        assert set(textos) == originales and "Invocar espíritus" in textos
        for k, v in textos.items():
            assert not problema(k, v), (idioma, k)


def test_influencia_con_nombre_desde_el_movil(robot, monkeypatch):
    p = _calle(robot)
    _poner(p, "invencible")
    for _ in range(10):
        K.registrar(p, acto="muerte")
        U.dia(p, 365)
    e = U.inicializar(p)
    monkeypatch.setattr(U.AZAR, "random", lambda: 0.)
    U.dia(p, 1)
    clave = e["influencia_origen"]
    a = e["almas"][clave]
    assert clave in dict(A.atacantes(p)) and not A.enlazar(p, clave)
    _menu(p, robot)
    _elegir(robot, "Armonizar a " + a["nombre"])
    assert not e.get("influencia_origen") and not e.get("influencia")
    assert not U.influye(p, clave) and not A.atacantes(p)


def test_visita_pacifica_y_oraciones_despues_de_entrar(robot):
    p = _calle(robot)
    _menu(p, robot)
    clave, a = _elegida(p, False)
    _elegir(robot, "Establecer un vínculo con " + a["nombre"])
    _elegir(robot, "Dejar que " + a["nombre"] + " entre")
    assert A.activa(p) == clave and not A.atacantes(p) and not A.candidatos(p, clave)
    salud = p.j.salud
    p.eventos.emitir("tiempo", minutos=0., dt=magia.ficha(p, magia.GUARDIA)["intervalo"])
    assert p.j.salud == salud
    _elegir(robot, "Armonizar a " + a["nombre"])
    assert not A.activa(p) and a["reino"] == "cielo"


def test_oraciones_desde_peticiones_cortan_tambien_el_enlace(robot):
    p = _calle(robot)
    q = Persona("civil", 103., 90.)
    p.personas.append(q)
    A.preparar(p)
    clave, a = _elegida(p, True)
    assert A.enlazar(p, clave) and A.poseer(p, clave, q)
    _abrir(robot)
    _elegir(robot, "Rezar las oraciones de la Estrella por ")
    assert a["reino"] == "custodia" and not A.activa(p) and not CC.tipo(p, q)
    assert U.consultar(p)["auxilios"] == 1


def test_no_hay_nuevos_enlaces_con_la_magia_desactivada(robot):
    p = _calle(robot)
    p.cfg["epoca_magia"] = False
    assert not A.preparar(p) and not A.opciones(p)
    menus_juego.menu_armas(p)
    _elegir(robot, "Hechizos")
    assert not any(t.startswith("Invocar espíritus") for t in _textos(robot))
