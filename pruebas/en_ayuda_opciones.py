"""Opciones y Trucos en inglés, con F1 nativo y sin ejecutar sus acciones."""
import copy
import json
import re
from pathlib import Path

import pygame
import pytest

from herramientas.i18n import fugas
from juego import genero, i18n, menus_juego, menus_trucos, palabras, rutas, trucos
from juego.menus import Menu, SALIDAS
from pruebas.ayudas.menus import _camino, _ir_a, abrir_opciones
from pruebas.test_182_trucos import _partida


def _catalogo_ingles(monkeypatch):
    """El catálogo que carga el juego incluye fragmentos, no solo textos.json."""
    estado = i18n._estado.copy()
    try:
        with monkeypatch.context() as cambios:
            cambios.setenv("PUERTOBRAVO_IDIOMA", "en")
            assert i18n.cargar("en") == "en"
            return i18n._estado["textos"].copy()
    finally:
        i18n._estado.clear()
        i18n._estado.update(estado)


def _leer_f1(robot, menu, opcion, fugas_encontradas=None):
    _ir_a(robot, menu, opcion, opcion.texto)
    ayuda = opcion.ayuda
    if not ayuda:
        ayuda = i18n.tr("Sale de este menú y vuelve a donde estabas. También sirve Escape.") if opcion.texto.startswith(SALIDAS) else i18n.tr(
            "Flechas arriba y abajo para moverte, Intro para elegir, izquierda y derecha para cambiar un valor, Escape para volver.")
    assert isinstance(ayuda, str) and ayuda
    robot.app.voz.registro.clear()
    robot.tecla(pygame.K_F1)
    dicho = robot.app.voz.registro
    assert len(dicho) == 1, (opcion.texto, dicho)
    assert dicho[0] == palabras.pulir(genero.resolver(ayuda)), (opcion.texto, ayuda, dicho)
    # «Cafés», «órdago» y el nombre del juego «chinchón» se conservan en inglés.
    muestra = re.sub(r"\bcafés\b", "cafes", dicho[0])
    muestra = re.sub(r"\bórdago\b", "all-in bet", muestra)
    muestra = re.sub(r"\bchinchón\b", "Chinchon", muestra, flags=re.IGNORECASE)
    malas = fugas.fugas(muestra)
    if fugas_encontradas is not None:
        fugas_encontradas.extend((opcion.texto, frase) for frase in malas)
    else:
        assert not malas, f"Spanish F1 help: {opcion.texto}: {malas}"
    assert robot.app.pila[-1] is menu
    return dicho[0]


def _opcion_real(robot, clave):
    menu = abrir_opciones(robot)
    camino = _camino(menu.opciones, clave)
    assert camino, clave
    for opcion in camino[:-1]:
        _ir_a(robot, menu, opcion, opcion.texto)
        robot.tecla(pygame.K_RETURN)
        nuevo = robot.app.pila[-1]
        assert isinstance(nuevo, Menu) and nuevo is not menu
        menu = nuevo
    return menu, camino[-1]


def test_opciones_f1_en_ingles(robot):
    assert i18n.actual() == "en"
    robot.app.cfg["detalle_voz"] = "normal"
    permitido = robot.app.cfg["permitir_trucos"]
    menu, opcion = _opcion_real(robot, "permitir_trucos")
    dicho = _leer_f1(robot, menu, opcion)
    assert "cheat" in dicho.lower() and "F1" in dicho
    assert robot.app.cfg["permitir_trucos"] == permitido
    # El constructor entrega también las opciones ocultas por dependencias.
    # Se leen sus objetos reales en un menú, sin ejecutar ninguna acción.
    bloques = menus_juego.opciones(robot.app, abrir=False, construir=True)
    leidas = 0
    malas = []

    def recorrer(opciones):
        nonlocal leidas
        pantalla = Menu(robot.app, "Options help", opciones)
        robot.app.abrir(pantalla)
        for indice in range(len(pantalla.opciones)):
            fila = pantalla.opciones[indice]
            _leer_f1(robot, pantalla, fila, malas)
            leidas += 1
            hijas = getattr(fila, "hijas", None)
            if hijas:
                recorrer(hijas)
        robot.tecla(pygame.K_ESCAPE)
        assert pantalla not in robot.app.pila

    recorrer(bloques)
    assert leidas >= 200, leidas
    assert robot.app.cfg["permitir_trucos"] == permitido
    print(f"Native English F1: {leidas} constructed Options rows checked.")
    print(json.dumps({"spanish_options_help": malas}, ensure_ascii=False))
    assert not malas, f"Spanish F1 help: {malas}"


def test_trucos_f1_en_ingles(robot, monkeypatch):
    assert i18n.actual() == "en"
    p = _partida(robot)
    p.cfg["detalle_voz"] = "normal"
    antes = copy.deepcopy(p.tru()), p.j.dinero
    origen = json.loads((Path(rutas.DATOS) / "trucos.json").read_text(encoding="utf-8"))
    fuentes = {t["id"]: t for t in origen["trucos"]}
    categorias = {c["id"]: c for c in origen["categorias_trucos"]}
    catalogo = _catalogo_ingles(monkeypatch)
    menus_trucos.menu_principal(p)
    principal = p.app.pila[-1]
    leidas = set()
    for categoria in trucos.categorias_con_trucos():
        fuente = categorias[categoria["id"]]
        fila = next(o for o in principal.opciones if o.texto == categoria["nombre"])
        assert fila.ayuda == catalogo[fuente["ayuda"]] != fuente["ayuda"]
        _leer_f1(robot, principal, fila)
        robot.tecla(pygame.K_RETURN)
        menu = p.app.pila[-1]
        assert isinstance(menu, Menu) and menu is not principal
        definiciones = trucos.de_categoria(categoria["id"])
        assert len(menu.opciones) == len(definiciones) + 1
        for t, opcion in zip(definiciones, menu.opciones):
            fuente = fuentes[t["id"]]
            assert opcion.ayuda == catalogo[fuente["ayuda"]] != fuente["ayuda"], t["id"]
            _leer_f1(robot, menu, opcion)
            leidas.add(t["id"])
        robot.tecla(pygame.K_ESCAPE)
        assert p.app.pila[-1] is principal
    assert leidas == {t["id"] for t in trucos.TRUCOS}
    assert len(leidas) >= 100
    assert (p.j.trucos, p.j.dinero) == antes
    print(f"Native English F1: {len(categorias)} cheat categories and {len(leidas)} cheat definitions checked.")


@pytest.mark.parametrize("clave", ["permitir_trucos", "movimiento_vehiculo"])
@pytest.mark.parametrize("cambio", ["ausente", "reemplazado"])
def test_control_negativo_f1_detecta_catalogo_perdido(robot, monkeypatch, cambio, clave):
    assert i18n.actual() == "en"
    robot.app.cfg["detalle_voz"] = "normal"
    construido = menus_juego.opciones(robot.app, abrir=False)
    ayuda = _camino(construido.opciones, clave)[-1].ayuda
    catalogo = i18n._estado["textos"]
    originales = [es for es, en in catalogo.items() if en == ayuda]
    assert originales and all(es != ayuda for es in originales)
    if clave == "movimiento_vehiculo":
        fragmento = json.loads((Path(i18n.carpeta("en")) / "mods" / "movimiento_medios.json").read_text(encoding="utf-8"))["textos"]
        assert any(es in fragmento for es in originales), "La ayuda debe estar cubierta por un fragmento"
    for es in originales:
        if cambio == "ausente":
            monkeypatch.delitem(catalogo, es)
        else:
            monkeypatch.setitem(catalogo, es, es)
    menu, opcion = _opcion_real(robot, clave)
    # Al abrir la opción se añade la frase de estado, que sigue traducida.
    estado = " " + i18n.tr("Ahora la tienes como viene de serie.")
    assert opcion.ayuda in [original + estado for original in originales]
    with pytest.raises(AssertionError, match="Spanish F1 help:"):
        _leer_f1(robot, menu, opcion)
    assert fugas.fugas(robot.app.voz.registro[-1])
    print(f"PASS negative control: native F1 detects a {cambio} English catalog help entry for {clave}.")
