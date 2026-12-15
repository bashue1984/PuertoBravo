"""Biblioteca opcional. Todos los documentos y sonidos de prueba se generan en tmp_path."""
import stat
from types import SimpleNamespace

import numpy as np
import pygame
import pytest
import soundfile as sf

from juego import i18n, rutas, testamento as lector, testamento_archivo as archivo
from pruebas.ayudas.menus import elegir
from pruebas.test_182_trucos import _partida


@pytest.fixture
def biblioteca(tmp_path, monkeypatch):
    carpeta = tmp_path / "data" / "truestar"
    carpeta.mkdir(parents=True)
    monkeypatch.setattr(rutas, "base", lambda: str(tmp_path))
    return carpeta


def _ficha(nombre, partes=()):
    raiz = archivo.instalada()
    entradas = archivo.listar(raiz, partes)[0]
    firma = next(firma for n, _, firma in entradas if n == nombre)
    return raiz, partes + (nombre,), firma


def test_sin_coleccion_avisa_y_no_deja_un_menu_vacio(robot, monkeypatch, tmp_path):
    p = _partida(robot)
    monkeypatch.setattr(rutas, "base", lambda: str(tmp_path))
    antes = list(tmp_path.iterdir())
    assert lector.menu_testamento(p) is None
    assert p.app.pila[-1] is p and "colección local" in robot.dicho()
    assert list(tmp_path.iterdir()) == antes
    (tmp_path / "truestar").mkdir()
    assert archivo.instalada() == ("truestar",)
    (tmp_path / "data" / "truestar").mkdir(parents=True)
    assert archivo.instalada() == ("data", "truestar")


def test_exclusion_solo_en_la_raiz_y_sin_abrir_otros_formatos(biblioteca):
    seminario = "Adult Feeling Easy Seminar"
    (biblioteca / seminario).mkdir()
    (biblioteca / seminario / "fuente.txt").write_text("privado", encoding="utf-8")
    (biblioteca / "Notas" / seminario).mkdir(parents=True)
    (biblioteca / "Notas" / seminario / "nota.TXT").write_text("Lectura", encoding="utf-8")
    for nombre in ("ejemplo.exe", "otro.pdf", "probar.js", "enlace.url", "local.mp3.cmd"):
        (biblioteca / nombre).write_bytes(b"sin visor")
    raiz = archivo.instalada()
    assert archivo.listar(raiz, ()) == ([("Notas", "carpeta", None)], 5, False)
    with pytest.raises(ValueError):
        archivo.listar(raiz, (seminario,))
    with pytest.raises(ValueError):
        archivo.listar(raiz, (seminario.upper(),))
    texto = _ficha("nota.TXT", ("Notas", seminario))
    assert archivo.fragmentos(texto) == (["Lectura"], False, False)


@pytest.mark.parametrize("nombre", ["..", ".", "C:", "otra/carpeta", r"..\otra", "nombre:datos", "\x00"])
def test_no_admite_rutas_ajenas(biblioteca, nombre):
    with pytest.raises(ValueError):
        archivo.listar(archivo.instalada(), (nombre,))


@pytest.mark.parametrize("atributos", [0x400, 0x1000, 0x40000, 0x400000])
def test_rechaza_uniones_y_archivos_que_habrian_de_descargarse(biblioteca, atributos, monkeypatch):
    carpeta = biblioteca / "Sección"
    carpeta.mkdir()
    (carpeta / "tema.txt").write_bytes(b"Tema")
    ficha = _ficha("tema.txt", ("Sección",))
    normal = archivo.os.lstat

    def marca(ruta, *args, **kw):
        if str(ruta).endswith("Sección"):
            return SimpleNamespace(st_file_attributes=atributos, st_mode=stat.S_IFDIR, st_nlink=1)
        return normal(ruta, *args, **kw)

    monkeypatch.setattr(archivo.os, "lstat", marca)
    with pytest.raises(ValueError):
        archivo.fragmentos(ficha)
    assert archivo.listar(ficha[0], ())[0] == []


def test_html_solo_texto_sin_red_con_aviso_de_referencia_y_original_intacto(biblioteca):
    pagina = biblioteca / "visita.HTM"
    datos = b"""<head><title>No se lee</title></head><body><h1>Un &amp; dos</h1>
        <style>no mostrar</style><script>window.open("no abrir")</script>
        <iframe src="https://invalid.example">ni esto</iframe>
        <a href="Adult%20Feeling%20Easy%20Seminar/uno.htm">Enlace</a><p>Visita</p></body>"""
    pagina.write_bytes(datos)
    fragmentos, parcial, excluida = archivo.fragmentos(_ficha(pagina.name))
    assert fragmentos == ["Un & dos Enlace Visita"] and not parcial and excluida
    assert pagina.read_bytes() == datos and list(biblioteca.iterdir()) == [pagina]


def test_lectura_acotada_cambio_de_archivo_y_datos_binarios(biblioteca, monkeypatch):
    ruta = biblioteca / "Notas.txt"
    ruta.write_bytes(("Niñez " * 15).encode("utf-8"))
    monkeypatch.setattr(archivo, "_BYTES", 3)
    ficha = _ficha(ruta.name)
    assert archivo.fragmentos(ficha) == (["Ni"], True, False)
    ruta.write_bytes(b"Otro")
    with pytest.raises(ValueError):
        archivo.fragmentos(ficha)
    ruta.write_bytes(b"MZ\0datos")
    with pytest.raises(ValueError):
        archivo.fragmentos(_ficha(ruta.name))


def test_teclado_paginas_marca_y_vuelta_sin_escribir(robot, biblioteca, monkeypatch):
    p = _partida(robot)
    datos = b"Texto del lector. " * 100
    for nombre in ("A.txt", "B.txt", "C.txt"):
        (biblioteca / nombre).write_bytes(datos)
    monkeypatch.setattr(lector, "_PAGINA", 2)
    menu = lector.menu_testamento(p)
    antes = (p.dia, p.reloj, p.pos())
    elegir(robot, "Página siguiente")
    assert p.app.pila[-1] is menu and menu.opciones[0].texto.startswith("C.txt")
    elegir(robot, "Página anterior")
    elegir(robot, "A.txt")
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1].i == 1
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "A.txt")
    assert p.app.pila[-1].i == 1
    robot.tecla(pygame.K_ESCAPE)
    (biblioteca / "B.txt").unlink()
    elegir(robot, "B.txt")
    assert p.app.pila[-1] is menu and "No se puede abrir este elemento" in robot.dicho()
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p and (p.dia, p.reloj, p.pos()) == antes
    assert (biblioteca / "A.txt").read_bytes() == datos


def test_reproduccion_real_en_el_mezclador_con_permiso_pausa_reanudacion_y_salida(robot, biblioteca, monkeypatch):
    p = _partida(robot)
    pista = biblioteca / "Audio.mp3"
    pcm = .1 * np.sin(2 * np.pi * 330 * np.arange(44100 * 3) / 44100)
    sf.write(str(pista), pcm, 44100, format="MP3", subtype="MPEG_LAYER_III")
    original = pista.read_bytes()
    monkeypatch.setattr(archivo, "_TRAMO", 1)
    menu = lector.menu_testamento(p)
    elegir(robot, "Audio.mp3")
    pantalla = p.app.pila[-1]
    assert pantalla.canal is None and not pantalla.usados
    elegir(robot, "Reproducir la grabación local")
    canal = pantalla.canal
    assert canal.activo and 0 < canal.largo <= 44100
    assert np.max(np.abs(canal.datos)) > .01
    p.app.mez.render(2048)
    robot.tecla(pygame.K_RETURN)
    assert not canal.activo and pantalla.canal is None and pantalla.desde > 0
    marca = pantalla.desde
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Audio.mp3")
    pantalla = p.app.pila[-1]
    assert pantalla.desde == marca and pantalla.canal is None
    elegir(robot, "Reanudar")
    canal = pantalla.canal
    canal.fin = True
    pantalla.actualizar(.1)
    assert pantalla.canal is not canal and pantalla.desde > marca
    canal = pantalla.canal
    robot.tecla(pygame.K_ESCAPE)
    assert not canal.activo and p.app.pila[-1] is menu
    assert not any(n.startswith("_testamento_") for n in p.app.mez.sonidos)
    assert pista.read_bytes() == original and list(biblioteca.iterdir()) == [pista]


def test_mp3_no_valido_y_salida_por_teclado(robot, biblioteca):
    p = _partida(robot)
    (biblioteca / "Malo.mp3").write_bytes(b"sin audio")
    menu = lector.menu_testamento(p)
    elegir(robot, "Malo.mp3")
    elegir(robot, "Reproducir la grabación local")
    assert p.app.pila[-1].canal is None and "No se ha podido reproducir" in robot.dicho()
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is menu


def test_lector_en_ingles(monkeypatch):
    monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
    try:
        i18n.cargar()
        assert i18n.tr("El Testamento de la Verdad") == "The Testament of Truth"
        assert i18n.tr("Reproducir la grabación local") == "Play the local recording"
    finally:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "es")
        i18n.cargar()
