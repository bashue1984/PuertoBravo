"""De las capturas a los platos, incluidos los capítulos y las mesas de los vecinos."""
import json

import pygame

from juego import comercio_fauna as C, catalogo_fauna, i18n, necesidades_npc as N, produccion_alimentos as F, redes_urbanas as R
from juego.menus import Menu
from pruebas.test_comunidades import entrar, elegir, fila
from pruebas.test_historica import partida
from pruebas.test_necesidades_npc import _base, _persona, _restaurante
from pruebas.test_produccion_alimentos import _ir


def test_entregar_cobrar_y_pedir_una_vez(robot, monkeypatch):
    p = partida(robot, horarios="nada")
    antes = p.j.dinero
    venta = C.precio(p, "pulpo", "carne", "restaurante")
    assert venta and C.entregar(p, "pulpo", "carne", "restaurante")
    assert p.j.dinero == antes + venta
    p.j.salud = 60
    entrar(p, "bar_gaviota")
    elegir(robot, "Especialidades de pesca y caza")
    saldo = p.j.dinero
    with monkeypatch.context() as m:
        m.setattr(p, "pagar", lambda n: False)
        elegir(robot, "Caldereta")
    assert p.j.dinero == saldo and p.j.salud == 60
    vieja = fila(p, "Caldereta").accion
    elegir(robot, "Caldereta")
    tras = p.j.dinero
    vieja()
    assert p.j.dinero == tras < saldo and p.j.salud == 72
    assert fila(p, "No quedan especialidades")
    assert not list(C.ofertas(p))


def test_planta_matadero_y_reserva_tras_guardar(robot):
    p = partida(robot, horarios="nada")
    p.j.dinero = 50000
    for clase, destino, especie in (("pieza", "fabrica", "pulpo"), ("vivo", "matadero", "raton")):
        saldo = p.j.dinero
        assert C.entregar(p, especie, clase, destino, npc=True)
        assert p.j.dinero == saldo
        sitio = "f_carne" if destino == "fabrica" else "f_matadero"
        d = _ir(p, sitio)
        F._menu(p, d)
        assert fila(p, "Envíos a los restaurantes").ayuda
        robot.tecla(pygame.K_ESCAPE)
    esperadas = {k: catalogo_fauna.ficha(p, k)["raciones"] for k in ("pulpo", "raton")}
    assert {k: n for k, _, n, _ in C.ofertas(p)} == esperadas
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    assert {k: n for k, _, n, _ in C.ofertas(robot.p)} == esperadas


def test_mercancias_invalidas_averias_y_red(robot):
    p = partida(robot)
    saldo = p.j.dinero
    for especie in ("tortuga", "chinche", "inexistente"):
        for clase in ("vivo", "pieza", "carne"):
            assert not C.destinos(p, especie, clase)
    assert not C.entregar(p, "pulpo", "vivo", "matadero")
    assert not C.entregar(p, "pulpo", "pieza", "restaurante")
    assert not C.entregar(p, "pulpo", "carne", "otro")
    assert not C.entregar(p, "pulpo", "carne", "restaurante", -150000000)
    R.averias(p).append("linea")
    assert not C.entregar(p, "pulpo", "carne", "fabrica")
    R.averias(p).remove("linea")
    p.en_servidor = True
    assert not C.entregar(p, "pulpo", "carne", "restaurante")
    p.en_servidor = False
    p.cfg["fauna_viva"] = False
    assert not C.entregar(p, "pulpo", "carne", "restaurante")
    assert p.j.dinero == saldo


def test_comedor_de_otra_epoca_con_reloj_independiente(robot):
    p = partida(robot)
    assert C.entregar(p, "gamba", "carne", "fabrica", 410)
    assert not list(C.ofertas(p)) and not list(C.ofertas(p, 411))
    fecha = p.dia, p.reloj
    p.app.abrir(Menu(p.app, "Expedición", C.opciones_epoca(p, 410)))
    elegir(robot, "Especialidades de pesca y caza")
    elegir(robot, "Caldereta")
    assert not list(C.ofertas(p, 410)) and fecha == (p.dia, p.reloj)


def test_un_vecino_come_sin_cargar_al_protagonista(robot):
    p = _base(robot)
    l = _restaurante(p)
    q = _persona(p, lugar=l)
    assert C.entregar(p, "salmon", "carne", "restaurante", npc=True, cantidad=2)
    saldo = p.j.dinero
    N._preparar(p, q)
    q.hambre = 95
    assert N._planear(p, q, destino=l.id) and N._entrar(p, q)
    assert q.necesidades_npc["oferta"]["especialidad"] == "salmon"
    assert not N._entrar(p, q)
    assert next(C.ofertas(p))[2] == 1 and p.j.dinero == saldo
    N._terminar(p, q)
    assert q.hambre < 95


def test_insectos_y_ventas_en_lote_sin_cobros_falsos(robot, monkeypatch):
    p = partida(robot, horarios="nada")
    antes = p.j.dinero
    cocina = C._red(p, None, True)["cocina"] = {"grillo": -7, "gamba": True, "tortuga": 5, "sin_nombre": 5}
    assert not list(C.ofertas(p))
    for n in (0, -3, True, 1.5):
        assert not C.entregar(p, "grillo", "carne", "fabrica", cantidad=n)
    assert p.j.dinero == antes and not C.destinos(p, "grillo", "vivo")
    precio = C.precio(p, "grillo", "carne", "fabrica")
    assert C.entregar(p, "grillo", "carne", "fabrica", cantidad=3)
    assert p.j.dinero == antes + 3 * precio and cocina["grillo"] == 3
    idioma = i18n.actual()
    try:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
        assert i18n.cargar("en") == "en"
        assert C.destinos(p, "grillo", "carne")["restaurante"].startswith("Sell to the restaurant")
        entrar(p, "bar_gaviota")
        elegir(robot, "Fish and game specials")
        assert fila(p, "Crispy Cricket").ayuda
        elegir(robot, "Crispy Cricket")
        assert cocina["grillo"] == 2
    finally:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", idioma)
        i18n.cargar(idioma)
