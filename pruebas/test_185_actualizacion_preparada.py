"""PR 106 (1.8.5): las actualizaciones ya preparadas se reutilizan y el menú de Actualizaciones se pone al día solo.

- Si se vuelve a pedir la misma versión en la misma sesión, se comprueba la huella de lo preparado y se reutiliza, sin
  descargar ni extraer otra vez.
- Si lo preparado ha cambiado, no se instala.
- Los restos de otra sesión se conservan: no se mezclan con componentes ni se borran como si fueran propios.
- Los enlaces se miran solo dentro de la carpeta de la preparación, no en las carpetas de encima.
- El menú de Actualizaciones abierto ofrece instalar en cuanto la descarga en segundo plano termina."""
import json
import os
import pytest

from juego import actualizacion_preparada as P, actualizador as A, menus_actualizar as MA

from pruebas.test_actualizador import PUBLICA, _edicion_oficial, _manifiesto, _red, _zip

pytestmark = pytest.mark.usefixtures("_edicion_oficial")


def _preparar(robot, tmp_path, monkeypatch):
    app = robot.app
    datos = _zip()
    m = _manifiesto(datos=datos)
    info = A.comprobar("servidor", abrir=_red({A.URL_SERVIDOR: json.dumps(m).encode()}), claves=(PUBLICA,))
    trabajo = tmp_path / "data" / "actualizacion"
    programa = tmp_path / "PuertoBravo"
    programa.mkdir()
    monkeypatch.setattr(A, "carpeta_trabajo", lambda: str(trabajo))
    monkeypatch.setattr(A, "puede_instalar", lambda: True)
    monkeypatch.setattr(A, "carpeta_programa", lambda: str(programa))
    bajadas = []
    red = _red({info.urls[0]: datos})
    app.act_abrir = lambda *a, **k: (bajadas.append(1), red(*a, **k))[1]
    instalados = []
    monkeypatch.setattr(MA, "_instalar", lambda app_, bat: instalados.append(bat))
    for k in ("act_lista", "act_preparacion", "act_tarea"):
        monkeypatch.setattr(app, k, None, raising=False)
    return app, info, trabajo, bajadas, instalados


def test_la_misma_version_ya_preparada_se_reutiliza(robot, tmp_path, monkeypatch):
    app, info, trabajo, bajadas, instalados = _preparar(robot, tmp_path, monkeypatch)
    MA.descargar(app, info)
    robot.frames(3)
    assert len(instalados) == 1 and app.act_preparacion is not None and app.act_lista[1] == info.version
    n = len(bajadas)
    MA.descargar(app, info)                                      # la misma versión otra vez: se comprueba y se reutiliza
    robot.frames(3)
    assert len(instalados) == 2 and instalados[1] == instalados[0] and len(bajadas) == n


def test_si_lo_preparado_cambia_no_se_instala(robot, tmp_path, monkeypatch):
    app, info, trabajo, bajadas, instalados = _preparar(robot, tmp_path, monkeypatch)
    MA.descargar(app, info)
    robot.frames(3)
    with open(os.path.join(app.act_preparacion["trabajo"], "nueva", A.EJECUTABLE), "ab") as f:
        f.write(b"tocado")
    MA.descargar(app, info)
    robot.frames(3)
    assert len(instalados) == 1 and "ha cambiado" in robot.dicho()


def test_los_restos_de_otra_sesion_se_conservan_y_se_descarga_aparte(robot, tmp_path, monkeypatch):
    app, info, trabajo, bajadas, instalados = _preparar(robot, tmp_path, monkeypatch)
    os.makedirs(trabajo / "nueva")
    (trabajo / "de_otra_sesion.parcial").write_bytes(b"x" * 10)
    MA.descargar(app, info)
    robot.frames(3)
    assert len(instalados) == len(bajadas) == 1
    assert (trabajo / "de_otra_sesion.parcial").read_bytes() == b"x" * 10
    assert os.path.dirname(instalados[0]) == app.act_preparacion["trabajo"]
    assert os.path.dirname(instalados[0]) != str(trabajo)
    assert not (trabajo / "juego").exists()


def test_los_enlaces_solo_se_miran_dentro_de_la_preparacion(tmp_path, monkeypatch):
    raiz = tmp_path / "juego" / "data" / "actualizacion"
    os.makedirs(raiz / "nueva")
    (raiz / "instalar_actualizacion.bat").write_text("x")
    mirados = []
    original = P._sin_enlace
    monkeypatch.setattr(P, "_sin_enlace", lambda r: (mirados.append(os.path.abspath(r)), original(r))[1])
    P._huella(str(raiz))
    dentro = os.path.normcase(os.path.abspath(raiz))
    assert mirados and all(os.path.normcase(r).startswith(dentro) for r in mirados)


def test_el_menu_abierto_ofrece_instalar_al_terminar_la_descarga(robot, monkeypatch):
    app = robot.app
    monkeypatch.setattr(app, "act_lista", None, raising=False)
    MA.opciones(app)
    m = app.pila[-1]
    assert not any("Instalar la versión descargada" in (o.texto() if callable(o.texto) else o.texto) for o in m.opciones)
    app.act_lista = ("instalar_actualizacion.bat", "99.0.0")      # la descarga en segundo plano termina con el menú abierto
    robot.frames(2)
    assert any("Instalar la versión descargada, la 99.0.0" in (o.texto() if callable(o.texto) else o.texto) for o in m.opciones)
