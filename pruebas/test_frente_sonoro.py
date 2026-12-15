"""El doble del proceso no ejecuta programas. Las repeticiones son datos de prueba."""
from datetime import datetime, timedelta
import gzip
import json
from pathlib import Path

import pygame
import pytest

from juego import frente_resultado as lectura, frente_sonoro as frente, i18n
from juego.sedes_banda import AJ
from pruebas.ayudas.menus import elegir
from pruebas.test_sedes_recuperadas import _base_militar, _recargar, vecino as vecino


@pytest.fixture(autouse=True)
def _sin_perfiles(monkeypatch):
    monkeypatch.delenv("FRENTE_DATA", raising=False)


def _grabar(exe, ganador="B", caso="", fecha=None, mapa="plaza"):
    fecha = (fecha or datetime.now()).replace(microsecond=0)
    carpeta = exe.parent / "data" / "repeticiones"
    carpeta.mkdir(parents=True, exist_ok=True)
    archivo = carpeta / f"{fecha:%Y%m%d_%H%M%S}_local_{mapa}.fsrep"
    cab = {"k": "cab", "formato": 1, "fecha": fecha.isoformat(), "origen": "local", "jugador": 8}
    cuadro = {"t": .2, "terminada": False, "ganador": "", "soldados": [
        {"id": 2, "equipo": "A", "bot": True}, {"id": 8, "equipo": "B", "bot": False}]}
    if caso == "red":
        cab["origen"] = "servidor"
    if caso == "espectador":
        cab["jugador"] = None
    if caso == "robot":
        cab["jugador"] = 2
    if caso == "fecha":
        cab["fecha"] = "2001-10-10T23:11:12"
    if caso == "formato":
        cab["formato"] = 99
    if caso == "cuadro":
        cuadro.update(terminada=True, ganador=ganador)
    fin = {"k": "e", "t": 3, "l": [{"tipo": "fin", "ganador": ganador}]}
    filas = [cab, {"k": "c", "c": cuadro}]
    if caso not in ("abandono", "cuadro"):
        filas.append(fin)
    if caso == "contradiccion":
        filas.append({"k": "e", "t": 3, "l": [{"tipo": "fin", "ganador": "A"}]})
    if caso != "incompleto":
        filas.append({"k": "fin", "t": 3})
    cuerpo = b"".join((json.dumps(f, separators=(",", ":")) + "\n").encode() for f in filas)
    contenido = gzip.compress(cuerpo)
    if caso == "truncado":
        contenido = contenido[:-3]
    if caso == "basura":
        contenido += gzip.compress(b"{}\n")
    archivo.write_bytes(contenido)
    return archivo


def _leer(sesion):
    lector = lectura.leer(sesion)
    for _ in range(30):
        try:
            next(lector)
        except StopIteration as fin:
            return fin.value
    pytest.fail("La comprobación de una repetición mínima no acabó")


@pytest.mark.parametrize("caso", ["abandono", "red", "espectador", "robot", "contradiccion", "truncado", "basura",
                                  "incompleto", "fecha", "formato", "antigua", "reutilizada", "archivo", "expansion", "linea"])
def test_nunca_acepta_repeticiones_ajenas_dudosas_o_incompletas(tmp_path, caso, monkeypatch):
    exe = tmp_path / "FrenteSonoro.exe"
    if caso == "reutilizada":
        _grabar(exe)
    sesion = lectura.inicio(exe)
    assert sesion is not None
    if caso == "antigua":
        _grabar(exe, fecha=datetime.now() - timedelta(days=1))
    elif caso != "reutilizada":
        _grabar(exe, caso=caso)
    if caso in ("archivo", "expansion", "linea"):
        limite = {"archivo": "_MAX_ARCHIVO", "expansion": "_MAX_DATOS", "linea": "_MAX_LINEA"}[caso]
        monkeypatch.setattr(lectura, limite, 30)
    assert _leer(sesion) is None


def test_descarta_redirecciones_de_ejecutable_carpeta_o_repeticion(vecino, monkeypatch):
    exe, _, _ = vecino
    exe.touch()
    sesion = lectura.inicio(exe)
    rep = _grabar(exe)
    # Simula un enlace sin pedir a Windows permisos para crear uno.
    real = Path.resolve
    for ruta in (exe, rep, rep.parent):
        monkeypatch.setattr(Path, "resolve", lambda p, **kw: p.parent / "ajena" if p == ruta else real(p, **kw))
        if ruta == exe:
            assert frente._ejecutable() is None
        else:
            assert _leer(sesion) is None


def test_jugar_sin_permiso_no_inspecciona_repeticiones(robot, vecino, monkeypatch):
    exe, _, proceso = vecino
    exe.touch()
    p, menu = _base_militar(robot)
    monkeypatch.setattr(lectura, "inicio", lambda *_: pytest.fail("Enumeró archivos sin permiso"))
    monkeypatch.setattr(lectura, "leer", lambda *_: pytest.fail("Intentó leer sin permiso"))
    elegir(robot, "Abrir Frente Sonoro")
    elegir(robot, "Sí, abrir Frente Sonoro")
    proceso.estado = 0
    p.app.paso(.1)
    assert p.app.pila[-1] is menu
    assert "frente_sonoro" not in p.sis.sedes.lista()[0]


@pytest.mark.parametrize("ganador,resultado", [("B", "victoria"), ("A", "derrota"), ("", "empate")])
def test_componente_interno_vuelve_con_un_solo_resultado_y_lo_guarda(robot, vecino, ganador, resultado):
    antiguo, llamadas, proceso = vecino
    antiguo.touch()
    exe = Path(frente.rutas.base()) / "FrenteSonoro" / "FrenteSonoro.exe"
    exe.parent.mkdir()
    exe.touch()
    p, menu = _base_militar(robot)
    sede = p.sis.sedes.lista()[0]
    anterior, dinero = sede["resistencia"], p.j.dinero
    elegir(robot, "Abrir Frente Sonoro")
    assert str(exe) in p.app.pila[-1].titulo
    elegir(robot, "Jugar y registrar el resultado local")
    espera = p.app.pila[-1]
    assert llamadas == [([str(exe)], str(exe.parent), False)]
    instante = p.dia, p.reloj, p.pos()
    rep = _grabar(exe, ganador)
    antes = rep.read_bytes()
    p.app.paso(.1)
    assert "frente_sonoro" not in sede
    proceso.estado = 0
    for _ in range(20):
        p.app.paso(.1)
        if p.app.pila[-1] is menu:
            break
    assert p.app.pila[-1] is menu and p.app._frente_sonoro is None
    assert instante == (p.dia, p.reloj, p.pos()) and p.j.dinero == dinero
    espera.actualizar(.1)
    assert sede["frente_sonoro"] == {resultado: 1}
    assert any(o.texto.startswith("Frente Sonoro en esta base") for o in menu.opciones)
    esperado = anterior + AJ.entero("refuerzo") if resultado == "victoria" else anterior
    assert sede["resistencia"] == esperado and rep.read_bytes() == antes
    robot.tecla(pygame.K_ESCAPE)
    copia = _recargar(robot, p).sis.sedes.lista()[0]
    assert copia["frente_sonoro"] == {resultado: 1} and copia["resistencia"] == esperado


def test_no_adivina_entre_dos_partidas_simultaneas(tmp_path):
    exe = tmp_path / "FrenteSonoro.exe"
    sesion = lectura.inicio(exe)
    fecha = datetime.now()
    _grabar(exe, "A", fecha=fecha, mapa="a")
    _grabar(exe, "B", fecha=fecha, mapa="b")
    assert _leer(sesion) is None


def test_cancelar_si_cambia_el_ejecutable(robot, vecino):
    exe, llamadas, _ = vecino
    exe.touch()
    p, menu = _base_militar(robot)
    elegir(robot, "Abrir Frente Sonoro")
    exe.write_bytes(b"otro")
    elegir(robot, "Jugar y registrar")
    assert not llamadas and p.app.pila[-1] is menu


def test_solo_ultima_y_hasta_el_tope(robot, vecino, monkeypatch):
    exe, _, proceso = vecino
    exe.touch()
    p, menu = _base_militar(robot)
    sede = p.sis.sedes.lista()[0]
    sede["resistencia"] = AJ.entero("resistencia_max") - 1
    carpeta, vistos, desde = lectura.inicio(exe)
    monkeypatch.setattr(lectura, "inicio", lambda _: (carpeta, vistos, desde - timedelta(minutes=1)))
    elegir(robot, "Abrir Frente Sonoro")
    elegir(robot, "Jugar y registrar")
    fecha = datetime.now()
    _grabar(exe, "A", fecha=fecha - timedelta(seconds=15), mapa="z")
    _grabar(exe, "B", caso="cuadro", fecha=fecha, mapa="b")
    proceso.estado = 0
    for _ in range(20):
        p.app.paso(.1)
        if p.app.pila[-1] is menu:
            break
    assert sede["frente_sonoro"] == {"victoria": 1}
    assert sede["resistencia"] == AJ.entero("resistencia_max")


@pytest.mark.parametrize("caso", ["sin_base", "fallo", "en_linea", "cancelar"])
def test_no_anota_tras_error_cambio_de_base_o_cancelacion(robot, vecino, caso, monkeypatch):
    exe, _, proceso = vecino
    exe.touch()
    p, menu = _base_militar(robot)
    sede = p.sis.sedes.lista()[0]
    antes = sede["resistencia"]
    p.app.mez.vols["maestro"] = .28

    def lento(_):
        yield
        return "victoria"

    monkeypatch.setattr(lectura, "leer", lento)
    elegir(robot, "Abrir Frente Sonoro")
    elegir(robot, "Jugar y registrar")
    proceso.estado = 1 if caso == "fallo" else 0
    p.app.paso(.1)
    if caso == "sin_base":
        sede.pop("militar")
    if caso == "en_linea":
        p.app.enlace = object()
    if caso == "cancelar":
        robot.tecla(pygame.K_ESCAPE)
    elif caso != "fallo":
        p.app.paso(.1)
    if caso == "en_linea":
        p.app.enlace = None
    assert "frente_sonoro" not in sede and sede["resistencia"] == antes
    assert p.app.pila[-1] is menu and p.app._frente_sonoro is None
    assert p.app.mez.vols["maestro"] == .28


def test_opciones_en_ingles(monkeypatch):
    monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
    try:
        i18n.cargar()
        assert i18n.tr("Jugar y registrar el resultado local") == "Play and record the offline result"
        assert i18n.tr("Sí, abrir Frente Sonoro sin registrar resultados") == "Yes, open Frente Sonoro without recording results"
    finally:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "es")
        i18n.cargar()
