"""Recuperación de preparaciones sin reutilizar ni borrar archivos de otro intento."""
import importlib
import io
import json
import os
from pathlib import Path
from types import SimpleNamespace
import subprocess
import sys
import zipfile

import pytest

from juego import actualizacion_carpetas as AC, actualizador as A, menus_actualizar as MA
from pruebas.test_185_actualizacion_preparada import _preparar
from pruebas.test_actualizador import _edicion_oficial, _red, _zip

pytestmark = pytest.mark.usefixtures("_edicion_oficial")


def _restos(raiz):
    archivos = {
        "juego/anterior.bin": b"preparacion de otra sesion",
        "juego/instalar_actualizacion.bat": b"no ejecutar este instalador",
        "nueva/antiguo.dll": b"extraccion pendiente",
        "comunidad-instalar.exe": b"verificador antiguo",
        "descarga.parcial": b"descarga incompleta",
        "anterior/recuperable.dll": b"copia de recuperacion",
        "componentes/diario.json": b"diario de componentes",
        "componentes_conflictos/local.bin": b"conflicto conservado",
        "componentes_reinicio/pendiente.dll": b"componente pendiente",
        "musica_respaldo/radio.mp3": b"musica privada",
        "desconocido.txt": b"archivo no reconocido",
    }
    for relativa, datos in archivos.items():
        p = raiz / relativa
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(datos)
    return archivos


def _conservados(raiz, archivos):
    return {relativa: (raiz / relativa).read_bytes() for relativa in archivos}


def _terminar(tarea):
    tarea.hilo = True
    tarea._correr()
    tarea.actualizar(0)


def test_descarga_real_con_restos_usa_otro_intento_y_no_ejecuta_el_antiguo(robot, tmp_path, monkeypatch):
    app, info, raiz, bajadas, instalados = _preparar(robot, tmp_path, monkeypatch)
    anteriores = _restos(raiz)
    MA.descargar(app, info)
    robot.frames(3)
    assert len(instalados) == 1 and len(bajadas) == 1
    propia = Path(app.act_preparacion["trabajo"])
    assert propia.parent == raiz and propia != raiz / "juego"
    assert Path(instalados[0]).parent == propia
    assert (propia / "nueva" / A.EJECUTABLE).read_bytes() == b"MZ falso"
    assert _conservados(raiz, anteriores) == anteriores
    token = A.token_preparacion(str(propia))
    assert A.limpiar(token=token)
    assert not propia.exists()
    assert _conservados(raiz, anteriores) == anteriores


def test_cancelar_antes_de_reservar_no_limpia_preparacion_anterior(robot, tmp_path, monkeypatch):
    app, info, raiz, bajadas, instalados = _preparar(robot, tmp_path, monkeypatch)
    anteriores = _restos(raiz)
    MA.descargar(app, info)
    tarea = app.act_tarea
    assert isinstance(tarea, MA.Tarea)
    tarea.cancelada = True
    _terminar(tarea)
    assert not bajadas and not instalados
    assert app.act_tarea is None and app.act_preparacion is None
    assert _conservados(raiz, anteriores) == anteriores
    assert not list(raiz.glob("juego-*"))


def test_cancelar_despues_de_reservar_limpia_solo_su_intento(robot, tmp_path, monkeypatch):
    app, info, raiz, bajadas, instalados = _preparar(robot, tmp_path, monkeypatch)
    anteriores = _restos(raiz)
    propia = []
    def cancelar(info_, **opciones):
        p = Path(opciones["carpeta"])
        propia.append(p)
        (p / "descarga.parcial").write_bytes(b"solo este intento")
        raise A.Cancelado("Cancelado.")
    monkeypatch.setattr(A, "descargar", cancelar)
    MA.descargar(app, info)
    robot.frames(3)
    assert len(propia) == 1 and not propia[0].exists()
    assert not instalados and app.act_tarea is None and app.act_preparacion is None
    assert _conservados(raiz, anteriores) == anteriores


def _zip_cambiado():
    entrada, salida = io.BytesIO(_zip()), io.BytesIO()
    with zipfile.ZipFile(entrada) as original, zipfile.ZipFile(salida, "w") as cambiado:
        for ficha in original.infolist():
            datos = original.read(ficha)
            cambiado.writestr(ficha, b"otros" if ficha.filename == "data/datos/ciudad.pbd" else datos)
    return salida.getvalue()


def test_recuperacion_no_omite_huella_del_paquete_firmado(robot, tmp_path, monkeypatch):
    app, info, raiz, bajadas, instalados = _preparar(robot, tmp_path, monkeypatch)
    anteriores = _restos(raiz)
    datos = _zip_cambiado()
    assert len(datos) == info.tamano
    app.act_abrir = _red({info.urls[0]: datos})
    MA.descargar(app, info)
    robot.frames(3)
    assert app.act_abrir.pedidas == [info.urls[0]]
    assert not instalados and app.act_lista is None and app.act_preparacion is None
    assert "no coincide" in robot.dicho()
    assert _conservados(raiz, anteriores) == anteriores
    assert not list(raiz.glob("juego-*"))


def test_fallo_de_extraccion_conserva_restos_y_dice_falta_de_espacio(robot, tmp_path, monkeypatch):
    app, info, raiz, bajadas, instalados = _preparar(robot, tmp_path, monkeypatch)
    anteriores = _restos(raiz)
    def sin_espacio(*args, **kwargs):
        raise A.ErrorDisco("No hay espacio suficiente para extraer.")
    monkeypatch.setattr(A, "extraer", sin_espacio)
    MA.descargar(app, info)
    robot.frames(3)
    assert len(bajadas) == 1 and not instalados
    assert "espacio suficiente" in robot.dicho()
    assert _conservados(raiz, anteriores) == anteriores
    assert not list(raiz.glob("juego-*"))


def test_preparacion_completada_de_otra_sesion_no_se_adopta(robot, tmp_path, monkeypatch):
    app, info, raiz, bajadas, instalados = _preparar(robot, tmp_path, monkeypatch)
    MA.descargar(app, info)
    robot.frames(3)
    anterior = Path(app.act_preparacion["trabajo"])
    antes = {str(p.relative_to(anterior)): p.read_bytes() for p in anterior.rglob("*") if p.is_file()}
    importlib.reload(AC)
    app.act_preparacion = None
    app.act_lista = None
    MA.descargar(app, info)
    robot.frames(3)
    assert len(bajadas) == len(instalados) == 2
    assert Path(app.act_preparacion["trabajo"]) != anterior
    assert instalados[0] != instalados[1]
    assert {str(p.relative_to(anterior)): p.read_bytes() for p in anterior.rglob("*") if p.is_file()} == antes


def test_dos_reservas_activas_no_comparten_ni_sustituyen_la_propiedad(tmp_path):
    raiz, programa = tmp_path / "trabajo", tmp_path / "programa"
    propia = Path(AC.preparar(str(raiz), str(programa)))
    token = AC.token(str(raiz), str(programa), str(propia))
    with pytest.raises(ValueError):
        AC.preparar(str(raiz), str(programa))
    assert Path(AC.carpeta(str(raiz))) == propia
    assert AC.token(str(raiz), str(programa), str(propia)) == token
    assert AC.limpiar(str(raiz), str(programa), token=token)


@pytest.mark.parametrize("argumento", ["--tras-actualizar", "--actualizacion-fallida"])
def test_argumento_de_reinicio_solo_no_autoriza_limpieza(tmp_path, monkeypatch, argumento):
    raiz, programa = tmp_path / "trabajo", tmp_path / "programa"
    anteriores = _restos(raiz)
    propia = Path(AC.preparar(str(raiz), str(programa)))
    token = AC.token(str(raiz), str(programa), str(propia))
    (propia / "paquete.bin").write_bytes(b"propio")
    importlib.reload(AC)
    monkeypatch.setattr(A, "carpeta_trabajo", lambda: str(raiz))
    monkeypatch.setattr(A, "carpeta_programa", lambda: str(programa))
    monkeypatch.setattr(sys, "argv", ["PuertoBravo.exe", argumento, "--preparacion-actualizacion", token])
    assert not A.limpiar()
    assert (propia / "paquete.bin").read_bytes() == b"propio"
    assert _conservados(raiz, anteriores) == anteriores


def test_arranque_normal_no_borra_intento_de_otra_sesion(tmp_path, monkeypatch):
    raiz, programa = tmp_path / "trabajo", tmp_path / "programa"
    propia = Path(AC.preparar(str(raiz), str(programa)))
    token = AC.token(str(raiz), str(programa), str(propia))
    (propia / "conservar.bin").write_bytes(b"sin autoridad de limpieza")
    importlib.reload(AC)
    monkeypatch.setattr(A, "carpeta_trabajo", lambda: str(raiz))
    monkeypatch.setattr(A, "carpeta_programa", lambda: str(programa))
    monkeypatch.setattr(sys, "argv", ["PuertoBravo.exe", "--preparacion-actualizacion", token])
    assert not A.limpiar()
    assert (propia / "conservar.bin").read_bytes() == b"sin autoridad de limpieza"


@pytest.mark.parametrize("token", ["", "../juego", "a" * 31, "g" * 32, "a" * 32])
def test_token_ajeno_o_invalido_no_limpia_la_reserva_actual(tmp_path, token):
    raiz, programa = tmp_path / "trabajo", tmp_path / "programa"
    propia = Path(AC.preparar(str(raiz), str(programa)))
    (propia / "conservar.bin").write_bytes(b"contenido actual")
    assert not AC.limpiar(str(raiz), str(programa), token=token)
    assert (propia / "conservar.bin").read_bytes() == b"contenido actual"
    assert Path(AC.carpeta(str(raiz))) == propia


def test_token_correcto_no_autoriza_limpiar_otra_instalacion(tmp_path):
    raiz, programa = tmp_path / "trabajo", tmp_path / "programa"
    propia = Path(AC.preparar(str(raiz), str(programa)))
    token = AC.token(str(raiz), str(programa), str(propia))
    (propia / "conservar.bin").write_bytes(b"destino propio")
    assert not AC.limpiar(str(raiz), str(tmp_path / "otra"), token=token)
    assert (propia / "conservar.bin").read_bytes() == b"destino propio"


def test_limpiar_un_intento_anterior_no_quita_propiedad_del_nuevo(tmp_path):
    raiz, programa = tmp_path / "trabajo", tmp_path / "programa"
    anterior = Path(AC.preparar(str(raiz), str(programa)))
    token_anterior = AC.token(str(raiz), str(programa), str(anterior))
    importlib.reload(AC)
    nueva = Path(AC.preparar(str(raiz), str(programa)))
    token_nuevo = AC.token(str(raiz), str(programa), str(nueva))
    assert AC.limpiar(str(raiz), str(programa), token=token_anterior)
    assert not anterior.exists() and nueva.is_dir()
    assert Path(AC.carpeta(str(raiz))) == nueva
    assert AC.token(str(raiz), str(programa), str(nueva)) == token_nuevo


@pytest.mark.skipif(os.name != "nt", reason="Uniones de directorios de Windows")
@pytest.mark.parametrize("zona", ["raiz", "descendiente", "antecesor"])
def test_union_de_windows_no_autoriza_reserva_ni_limpieza(tmp_path, zona):
    raiz, programa, externo = tmp_path / "trabajo", tmp_path / "programa", tmp_path / "externo"
    externo.mkdir()
    (externo / "conservar.bin").write_bytes(b"no pertenece al actualizador")
    if zona == "descendiente":
        propia = Path(AC.preparar(str(raiz), str(programa)))
        token = AC.token(str(raiz), str(programa), str(propia))
        enlace = propia / "enlace"
    else:
        enlace = raiz
        if zona == "antecesor":
            raiz = enlace / "intermedia" / "actualizacion"
        token = "a" * 32
    resultado = subprocess.run([A.de_windows("cmd.exe"), "/d", "/c", "mklink", "/J", str(enlace), str(externo)],
                               capture_output=True, check=False, timeout=20,
                               creationflags=subprocess.CREATE_NO_WINDOW)
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr
    if zona == "descendiente":
        assert not AC.limpiar(str(raiz), str(programa), token=token)
        assert propia.is_dir()
    else:
        with pytest.raises(ValueError):
            AC.preparar(str(raiz), str(programa))
    assert (externo / "conservar.bin").read_bytes() == b"no pertenece al actualizador"


def test_limpieza_bloqueada_conserva_el_intento_y_permite_otro(tmp_path, monkeypatch):
    raiz, programa = tmp_path / "trabajo", tmp_path / "programa"
    anterior = Path(AC.preparar(str(raiz), str(programa)))
    token = AC.token(str(raiz), str(programa), str(anterior))
    (anterior / "conservar.bin").write_bytes(b"archivo bloqueado")
    def bloqueado(*args, **kwargs):
        raise PermissionError("El archivo sigue abierto.")
    with monkeypatch.context() as parche:
        parche.setattr(AC.shutil, "rmtree", bloqueado)
        assert not AC.limpiar(str(raiz), str(programa), token=token)
    nueva = Path(AC.preparar(str(raiz), str(programa)))
    assert nueva != anterior and nueva.is_dir()
    assert (anterior / "conservar.bin").read_bytes() == b"archivo bloqueado"


@pytest.mark.parametrize("campo", ["programa", "carpeta", "token", "formato"])
def test_marcador_alterado_no_autoriza_limpieza(tmp_path, campo):
    raiz, programa = tmp_path / "trabajo", tmp_path / "programa"
    propia = Path(AC.preparar(str(raiz), str(programa)))
    token = AC.token(str(raiz), str(programa), str(propia))
    archivo = propia / AC.MARCADOR
    marca = json.loads(archivo.read_text(encoding="utf-8"))
    marca[campo] = "valor ajeno"
    archivo.write_text(json.dumps(marca), encoding="utf-8")
    (propia / "conservar.bin").write_bytes(b"no borrar")
    assert not AC.limpiar(str(raiz), str(programa), token=token)
    assert (propia / "conservar.bin").read_bytes() == b"no borrar"


@pytest.mark.parametrize("argumentos", [
    ["--preparacion-actualizacion"],
    ["--preparacion-actualizacion", "../juego"],
    ["--preparacion-actualizacion", "a" * 32, "--preparacion-actualizacion", "a" * 32],
])
def test_argumentos_ambiguos_no_autorizan_limpieza_legada(tmp_path, monkeypatch, argumentos):
    raiz, programa = tmp_path / "trabajo", tmp_path / "programa"
    antigua = raiz / "juego"
    antigua.mkdir(parents=True)
    marca = dict(formato=1, programa=os.path.normcase(os.path.abspath(programa)),
                 carpeta=os.path.normcase(os.path.abspath(antigua)), pid=os.getpid())
    (antigua / AC.MARCADOR).write_text(json.dumps(marca), encoding="utf-8")
    (antigua / "conservar.bin").write_bytes(b"sin permiso para limpiar legado")
    monkeypatch.setattr(A, "carpeta_trabajo", lambda: str(raiz))
    monkeypatch.setattr(A, "carpeta_programa", lambda: str(programa))
    monkeypatch.setattr(sys, "argv", ["PuertoBravo.exe", "--tras-actualizar", *argumentos])
    assert AC.token_argumentos(argumentos) == ""
    assert not A.limpiar()
    assert (antigua / "conservar.bin").read_bytes() == b"sin permiso para limpiar legado"


def test_colision_de_nombre_reserva_otro_intento_sin_pisar_el_anterior(tmp_path, monkeypatch):
    raiz, programa = tmp_path / "trabajo", tmp_path / "programa"
    ajena = raiz / ("juego-" + "a" * 32)
    ajena.mkdir(parents=True)
    (ajena / "conservar.bin").write_bytes(b"intento anterior")
    valores = iter(["a" * 32, "b" * 32])
    monkeypatch.setattr(AC.uuid, "uuid4", lambda: SimpleNamespace(hex=next(valores)))
    propia = Path(AC.preparar(str(raiz), str(programa)))
    assert propia != ajena and propia.parent == raiz
    assert (ajena / "conservar.bin").read_bytes() == b"intento anterior"
    assert AC.token(str(raiz), str(programa), str(propia)) == "b" * 32


def test_token_acreditado_no_depende_de_reutilizar_pid(tmp_path):
    raiz, programa = tmp_path / "trabajo", tmp_path / "programa"
    propia = Path(AC.preparar(str(raiz), str(programa)))
    token = AC.token(str(raiz), str(programa), str(propia))
    archivo = propia / AC.MARCADOR
    marca = json.loads(archivo.read_text(encoding="utf-8"))
    marca["pid"] = -1
    archivo.write_text(json.dumps(marca), encoding="utf-8")
    importlib.reload(AC)
    assert not AC.limpiar(str(raiz), str(programa))
    assert propia.is_dir()
    assert AC.limpiar(str(raiz), str(programa), token=token)
    assert not propia.exists()
