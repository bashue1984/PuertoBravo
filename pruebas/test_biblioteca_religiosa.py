"""Instalación, retirada, lectura y permanencia de las decisiones de la biblioteca."""
from hashlib import sha256
import io
import json
import shutil
from types import SimpleNamespace
import zipfile

import pygame
import pytest

from juego import actualizador as A, biblioteca_religiosa as B, menus_actualizar as MA
from juego import i18n, menus_civicos, rutas, testamento_archivo as lector
from pruebas.test_182_trucos import _partida


def tarea():
    return SimpleNamespace(cancelada=False, estado="")


def construir(monkeypatch, archivos, extra=False):
    memoria = io.BytesIO()
    entradas = [[k, len(v), sha256(v).hexdigest()] for k, v in archivos.items()]
    raw = json.dumps({"version": 1, "files": entradas}).encode()
    with zipfile.ZipFile(memoria, "w") as z:
        z.writestr(B.PREFIJO + B.RECIBO, raw)
        for k, datos in archivos.items():
            z.writestr(B.PREFIJO + "truestar/" + k, datos)
        if extra:
            z.writestr("data/config/otro.txt", b"x")
    contenido = memoria.getvalue()
    for clave, valor in dict(TAMANO=len(contenido), SHA256=sha256(contenido).hexdigest(),
                            SELLO=sha256(raw).hexdigest(), TOTAL=sum(len(v) for v in archivos.values()),
                            CANTIDAD=len(entradas)).items():
        monkeypatch.setattr(B, clave, valor)
    return contenido


@pytest.fixture
def paquete(tmp_path, monkeypatch):
    monkeypatch.setattr(rutas, "base", lambda: str(tmp_path))
    (tmp_path / "data").mkdir()
    return construir(monkeypatch, {"index.htm": b"original", "AUDIO/uno.mp3": b"abc", "libro/documento.pdf": b"pdf"})


def test_instalar_quitar_reinstalar_sin_red_y_lectura_privada(tmp_path, paquete):
    copia = tmp_path / B.ARCHIVO
    copia.write_bytes(paquete)
    assert B.estado() == "ausente"
    assert B.instalar(tarea()) == "instalada"
    assert B.estado() == "instalada"
    raiz = lector.instalada()
    assert raiz == ("data", B.CARPETA, "truestar")
    filas, omitidos, _ = lector.listar(raiz, ())
    assert any(k == "index.htm" for k, *_ in filas) and not omitidos
    particular = tmp_path / "truestar"
    particular.mkdir()
    (particular / "apuntes.txt").write_bytes(b"privado")
    assert lector.instalada() == ("truestar",)
    assert B.quitar(tarea()) == "ausente"
    assert B.estado() == "ausente"
    assert copia.read_bytes() == paquete
    assert (particular / "apuntes.txt").read_bytes() == b"privado"
    assert B.instalar(tarea()) == "instalada"


def test_canal_fijo_con_descarga_y_comprobacion(tmp_path, paquete):
    llamadas = []

    def abrir(url, tiempo=0):
        llamadas.append(url)
        return io.BytesIO(paquete)

    assert B.instalar(tarea(), abrir) == "instalada"
    assert llamadas == [B.E.BASE_URL + B.ARCHIVO]
    assert list((tmp_path / "data").iterdir()) == [tmp_path / "data" / B.CARPETA]
    with pytest.raises(B.Conservada):
        B.instalar(tarea(), abrir)
    assert len(llamadas) == 1


@pytest.mark.parametrize("cambio", ["nuevo", "cambiado", "borrado", "sello", "carpeta", "cancelar"])
def test_no_borra_cambios_ni_copias_ajenas(tmp_path, paquete, cambio):
    (tmp_path / B.ARCHIVO).write_bytes(paquete)
    B.instalar(tarea())
    base = tmp_path / "data" / B.CARPETA
    indice = base / "truestar/index.htm"
    t = tarea()
    if cambio == "nuevo":
        (base / "propio.txt").write_bytes(b"mio")
    elif cambio == "cambiado":
        indice.write_bytes(b"cambiado")
    elif cambio == "borrado":
        indice.unlink()
    elif cambio == "sello":
        (base / B.RECIBO).write_bytes(b"{}")
    elif cambio == "carpeta":
        (base / "truestar/privado").mkdir()
    else:
        t.cancelada = True
    antes = {p: p.read_bytes() if p.is_file() else None for p in base.rglob("*")}
    with pytest.raises(A.Cancelado if t.cancelada else B.Conservada):
        B.quitar(t)
    assert {p: p.read_bytes() if p.is_file() else None for p in base.rglob("*")} == antes


@pytest.mark.parametrize("nombre", ["../otro", "A/../B", "A\\B", "x:alt", "CON", "a.", "/prueba",
                                   "Adult Feeling Easy Seminar/privado", "extra"])
def test_rechaza_rutas_inseguras_y_archivos_ajenos(tmp_path, paquete, monkeypatch, nombre):
    (tmp_path / B.ARCHIVO).write_bytes(construir(monkeypatch, {nombre: b"datos"}, nombre == "extra"))
    with pytest.raises(B.Conservada):
        B.instalar(tarea())
    assert not list((tmp_path / "data").iterdir())


def test_falta_espacio_cancelar_y_hash_incorrecto(tmp_path, paquete, monkeypatch):
    t = tarea()
    destino = tmp_path / B.ARCHIVO
    destino.write_bytes(paquete)
    with monkeypatch.context() as mp:
        mp.setattr(shutil, "disk_usage", lambda base: SimpleNamespace(free=1))
        with pytest.raises(A.ErrorDisco):
            B.instalar(t)
    t.cancelada = True
    with pytest.raises(A.Cancelado):
        B.instalar(t)
    destino.write_bytes(paquete[:-1] + bytes([paquete[-1] ^ 1]))
    with pytest.raises(B.Conservada):
        B.instalar(tarea())
    assert B.estado() == "ausente" and not list((tmp_path / "data").iterdir())


def test_menu_en_ambas_rutas_y_decision_de_quitar(robot, tmp_path, paquete):
    (tmp_path / B.ARCHIVO).write_bytes(paquete)
    p = _partida(robot)
    app = p.app
    menus_civicos.abrir(p)

    def pulsar(nombre):
        menu = app.pila[-1]
        filas = [k for k, o in enumerate(menu.opciones) if o.texto.startswith(nombre)]
        assert len(filas) == 1, [o.texto for o in menu.opciones]
        menu.i = filas[0]
        robot.tecla(pygame.K_RETURN)

    pulsar("Componentes religiosos")
    pulsar("Instalar El Testamento")
    robot.tecla(pygame.K_RETURN)
    assert B.estado() == "ausente"
    pulsar("Instalar El Testamento")
    pulsar("Instalar")
    robot.frames(3)
    assert B.estado() == "instalada"
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    MA.opciones(app)
    pulsar("Componentes religiosos")
    pulsar("Desinstalar El Testamento")
    pulsar("Desinstalar")
    robot.frames(3)
    assert B.estado() == "ausente"


def test_ingles(monkeypatch):
    anterior = i18n.actual()
    try:
        with monkeypatch.context() as mp:
            mp.setenv("PUERTOBRAVO_IDIOMA", "en")
            assert i18n.cargar() == "en"
            assert i18n.tr("Componentes religiosos") == "Religious components"
    finally:
        i18n.cargar(anterior)

def test_no_activa_una_descarga_desde_una_sesion_anterior(robot):
    p = _partida(robot)
    menus_civicos.abrir(p)
    menu = p.app.pila[-1]
    anterior = next(o for o in menu.opciones if o.texto == "Componentes religiosos")
    robot.tecla(pygame.K_ESCAPE)
    anterior.accion()
    assert p.app.pila[-1] is p


def test_la_red_no_instala_contenido_incorrecto(tmp_path, paquete):
    with pytest.raises(A.ErrorFirma):
        B.instalar(tarea(), lambda url: io.BytesIO(b"?" + paquete[1:]))
    assert B.estado() == "ausente"
    assert not list((tmp_path / "data").iterdir())

@pytest.mark.parametrize("nombre,codec,frase", [
    ("windows-1250", "cp1250", "Šťastný deň"),
    ("x-sjis", "cp932", "日本語"),
    ("euc-kr", "euc_kr", "한국어"),
    ("gb_2312-80", "gbk", "简体中文"),
])
def test_paginas_heredadas_sin_reescribir_el_original(nombre, codec, frase):
    original = ('<meta http-equiv="Content-Type" content="text/html; charset=' + nombre + '">' + frase).encode(codec)
    assert lector._decodificar(original, False).endswith(frase)
