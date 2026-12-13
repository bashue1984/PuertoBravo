"""Ejecuta el instalador generado en copias privadas; no abre ningún juego real."""
import ctypes
import importlib
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

import pytest

from juego import actualizador as A, edicion_comunidad as E, instalador_comunidad as IC
from juego import actualizacion_carpetas as AC, actualizacion_finalizar as AF
from pruebas.test_cheats_actualizaciones import _edicion, _marca


pytestmark = pytest.mark.skipif(os.name != "nt", reason="Instalador nativo de Windows")


@pytest.fixture(scope="session")
def _verificador_nativo(tmp_path_factory):
    if getattr(sys, "frozen", False):
        ruta = Path(IC.ruta_guardia())
        assert ruta.is_file(), "La compilación debe contener su verificador nativo"
        return ruta
    from herramientas.compilar_actualizador_comunidad import compile_helper
    carpeta = tmp_path_factory.mktemp("verificador_comunidad")
    origen = Path(__file__).resolve().parents[1] / "herramientas/actualizacion_comunidad.cs"
    recibo = compile_helper(origen, carpeta / IC.EJECUTABLE)
    (carpeta / "compilacion.json").write_text(json.dumps(recibo, indent=2), encoding="utf-8")
    assert recibo["passed"], recibo
    return Path(recibo["output"])


@pytest.fixture(autouse=True)
def _usar_verificador_nativo(monkeypatch, _verificador_nativo):
    monkeypatch.setattr(IC, "ruta_guardia", lambda: str(_verificador_nativo))


def _io_largo(ruta):
    """Solo la E/S de la prueba: el instalador recibe las rutas normales reales."""
    texto = os.path.abspath(ruta)
    if os.name == "nt" and not texto.startswith("\\\\?\\"):
        texto = "\\\\?\\UNC\\" + texto[2:] if texto.startswith("\\\\") else "\\\\?\\" + texto
    return Path(texto)


def _poner(raiz, relativa, contenido):
    p = _io_largo(raiz / relativa)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(contenido if isinstance(contenido, bytes) else contenido.encode("utf-8"))


def _archivos(raiz):
    raiz = _io_largo(raiz)
    return {str(p.relative_to(raiz)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in raiz.rglob("*") if p.is_file()}


def _paquete(monkeypatch, tmp_path):
    programa, nueva = tmp_path / "edicion", tmp_path / "trabajo" / "nueva"
    programa.mkdir()
    nueva.mkdir(parents=True)
    _edicion(monkeypatch, programa)
    monkeypatch.setattr(A, "EJECUTABLE", "continuar.cmd")
    monkeypatch.setattr(A, "OTROS_PROGRAMAS", {})
    anterior, siguiente = _marca(), dict(_marca(), version="9.0.0")
    for raiz, marca, nombre in ((programa, anterior, "anterior"), (nueva, siguiente, "nueva")):
        _poner(raiz, "continuar.cmd", '@echo off\r\necho %* > "%~dp0arranque.txt"\r\nexit 0\r\n')
        _poner(raiz, "data/" + E.MARCADOR, json.dumps(marca))
        _poner(raiz, "data/source/data/" + E.MARCADOR, json.dumps(marca))
        _poner(raiz, "data/source/juego/__init__.py", "VERSION = " + repr(marca["version"]))
        _poner(raiz, "data/source/bloqueado.py", "contenido " + nombre)
        _poner(raiz, "lib/juego/__init__.pyc", nombre + " compilada")
        _poner(raiz, "data/datos/version.txt", nombre)
        _poner(raiz, "data/docs/manual.txt", nombre)
        _poner(raiz, "data/idiomas/en/textos.json", json.dumps({"Texto": nombre}))
    _poner(programa, "data/source/quitado.py", "edición local que no se debe perder")
    _poner(programa, "lib/retirado.pyc", "módulo anterior")
    _poner(programa, "data/config/opciones.json", "opciones privadas inalteradas")
    _poner(programa, "data/partidas/ficha.pbs", b"partida privada inalterada")
    _poner(programa, "data/mods/editado.pbm", b"mod propio inalterado")
    _poner(programa, "data/idiomas/en/retirado.json", "catálogo anterior")
    _poner(nueva, "data/source/agregado.py", "módulo nuevo")
    _poner(nueva, "nuevo.dll", b"biblioteca nueva")
    _poner(nueva, "data/idiomas/pl/textos.json", "catálogo nuevo")
    return programa, nueva


def _generar(programa, nueva):
    bat = A.escribir_instalador(str(nueva), str(programa), pid=2147483647, version="9.0.0")
    d = json.loads((nueva.parent / "comunidad-instalar.json").read_text(encoding="utf-8"))
    return bat, Path(d["copia"])


def _ejecutar(bat, programa):
    r = subprocess.run([A.de_windows("cmd.exe"), "/d", "/c", bat], cwd=str(Path(bat).parent),
                       capture_output=True, timeout=150, creationflags=subprocess.CREATE_NO_WINDOW)
    registro = Path(A.ruta_registro_instalador(str(programa))).read_text(encoding="utf-8-sig", errors="replace")
    assert r.returncode == 0, (r.returncode, r.stdout, r.stderr, registro)
    limite = time.monotonic() + 5
    while not (programa / "arranque.txt").exists() and time.monotonic() < limite:
        time.sleep(.02)
    assert (programa / "arranque.txt").exists(), registro
    return registro, (programa / "arranque.txt").read_text().strip()


def _bloquear(ruta, compartir):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p,
                                  ctypes.c_uint32, ctypes.c_uint32, ctypes.c_void_p]
    kernel.CreateFileW.restype = ctypes.c_void_p
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    h = kernel.CreateFileW(str(ruta), 0x80000000, compartir, None, 3, 0, None)
    assert h != ctypes.c_void_p(-1).value, ctypes.get_last_error()
    return kernel, h


def _enlace(tmp_path, ruta):
    fuera = tmp_path / "fuera"
    fuera.mkdir()
    (fuera / "intacto.txt").write_text("inalterado")
    r = subprocess.run([A.de_windows("cmd.exe"), "/d", "/c", "mklink", "/J", str(ruta), str(fuera)],
                       capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=20)
    assert r.returncode == 0, r.stderr


def test_instalador_comunidad_real_sustituye_fuentes_exactas_y_conserva_edicion_anterior(monkeypatch, tmp_path):
    programa, nueva = _paquete(monkeypatch, tmp_path)
    vieja = _archivos(programa / "data/source")
    esperada = _archivos(nueva / "data/source")
    privados = {r: _archivos(programa / "data" / r) for r in ("config", "partidas", "mods")}
    marca_nueva = (nueva / "data" / E.MARCADOR).read_bytes()
    bat, copia = _generar(programa, nueva)
    assert not copia.is_relative_to(Path(A.carpeta_trabajo()))
    registro, arranque = _ejecutar(bat, programa)
    assert "TERMINADA bien" in registro and "comunidad_nueva codigo=0" in registro
    assert arranque == A.ARG_TRAS_ACTUALIZAR
    assert _archivos(programa / "data/source") == esperada
    assert _archivos(copia / "data/source") == vieja
    assert (programa / "data" / E.MARCADOR).read_bytes() == marca_nueva
    assert json.loads((copia / "data" / E.MARCADOR).read_text()) == _marca()
    assert not (programa / "lib/retirado.pyc").exists()
    assert (programa / "lib/juego/__init__.pyc").read_text() == "nueva compilada"
    assert (copia / "comunidad-recuperacion.json").is_file()
    assert {r: _archivos(programa / "data" / r) for r in privados} == privados
    A.limpiar()
    assert _archivos(copia / "data/source") == vieja


def test_limpieza_183_conserva_componentes_y_copia_recuperable_de_la_edicion(monkeypatch, tmp_path):
    programa, nueva = _paquete(monkeypatch, tmp_path)
    obsoleto = "data/docs/crear_mods.html"
    de_componente = "data/docs/novedades_pt.html"
    _poner(programa, obsoleto, "guía antigua recuperable")
    _poner(programa, de_componente, "documentación de un componente")
    _poner(programa, "data/componentes.json", json.dumps({
        "archivos": {"documentacion_propia": [de_componente]}}))
    esperada = _archivos(nueva / "data/source")
    marca = (nueva / "data" / E.MARCADOR).read_bytes()
    privados = {r: _archivos(programa / "data" / r) for r in ("config", "partidas", "mods")}
    bat, copia = _generar(programa, nueva)
    registro, arranque = _ejecutar(bat, programa)
    assert "comunidad_nueva codigo=0" in registro and "TERMINADA bien" in registro
    assert registro.index("comunidad_nueva codigo=0") < registro.index("PASO borrar_obsoletos")
    assert arranque == A.ARG_TRAS_ACTUALIZAR
    assert not (programa / obsoleto).exists()
    assert (copia / obsoleto).read_text(encoding="utf-8") == "guía antigua recuperable"
    assert (programa / de_componente).read_text(encoding="utf-8") == "documentación de un componente"
    assert _archivos(programa / "data/source") == esperada
    assert (programa / "data" / E.MARCADOR).read_bytes() == marca
    assert {r: _archivos(programa / "data" / r) for r in privados} == privados


@pytest.mark.parametrize("bloqueo", ["lectura", "escritura"])
def test_instalador_comunidad_real_aborta_o_revierte_sin_mezclar_versiones(monkeypatch, tmp_path, bloqueo):
    programa, nueva = _paquete(monkeypatch, tmp_path)
    carpetas = ("lib", "data/source", "data/datos", "data/docs", "data/idiomas", "data/mods", "data/config", "data/partidas")
    antes = {r: _archivos(programa / r) for r in carpetas}
    marca = (programa / "data" / E.MARCADOR).read_bytes()
    bat, copia = _generar(programa, nueva)
    kernel, h = _bloquear(programa / "data/source/bloqueado.py", 0 if bloqueo == "lectura" else 5)
    try:
        registro, arranque = _ejecutar(bat, programa)
    finally:
        kernel.CloseHandle(h)
    assert "TERMINADA mal" in registro and arranque == "--actualizacion-fallida"
    assert {r: _archivos(programa / r) for r in carpetas} == antes
    assert (programa / "data" / E.MARCADOR).read_bytes() == marca
    assert not (programa / "nuevo.dll").exists()
    if bloqueo == "escritura":
        assert "FALLO paso=copiar_nueva" in registro and "comunidad_restaurar codigo=0" in registro
        assert _archivos(copia / "data/source") == antes["data/source"]
    else:
        assert "PASO copiar_nueva" not in registro


@pytest.mark.parametrize("fallo", ["otra_edicion", "fuentes_de_otra_version", "enlace"])
def test_instalador_comunidad_rechaza_otras_ediciones_y_enlaces_antes_de_generarse(monkeypatch, tmp_path, fallo):
    programa, nueva = _paquete(monkeypatch, tmp_path)
    if fallo == "otra_edicion":
        _poner(nueva, "data/" + E.MARCADOR, json.dumps(dict(_marca(), edicion="otra")))
    elif fallo == "fuentes_de_otra_version":
        _poner(nueva, "data/source/data/" + E.MARCADOR, json.dumps(_marca()))
    else:
        _enlace(tmp_path, programa / "lib/enlace")
    with pytest.raises(A.ErrorActualizacion):
        _generar(programa, nueva)
    assert not (nueva.parent / "instalar_actualizacion.bat").exists()
    assert (programa / "data/source/quitado.py").read_text(encoding="utf-8") == "edición local que no se debe perder"


@pytest.mark.parametrize("cambio", ["marcador", "enlace"])
def test_instalador_comunidad_revalida_marcador_y_enlaces_al_ejecutar(monkeypatch, tmp_path, cambio):
    programa, nueva = _paquete(monkeypatch, tmp_path)
    antes = _archivos(programa / "data/source")
    bat, copia = _generar(programa, nueva)
    if cambio == "marcador":
        _poner(nueva, "data/" + E.MARCADOR, json.dumps(dict(_marca(), edicion="otra")))
    else:
        _enlace(tmp_path, nueva / "data/source/enlace")
    registro, arranque = _ejecutar(bat, programa)
    assert "PASO copiar_nueva" not in registro and arranque == "--actualizacion-fallida"
    assert _archivos(programa / "data/source") == antes and not copia.exists()


def test_instalador_comunidad_nunca_usa_el_propio_programa_como_carpeta_extraida(monkeypatch, tmp_path):
    programa, nueva = _paquete(monkeypatch, tmp_path)
    antes = _archivos(programa)
    with pytest.raises(A.ErrorActualizacion):
        A.escribir_instalador(str(programa), str(programa), pid=2147483647)
    assert _archivos(programa) == antes


@pytest.mark.parametrize("nombre", ["comunidad-instalar.exe", "comunidad-instalar.exe.config"])
def test_instalador_no_sobrescribe_ningun_destino_del_verificador(monkeypatch, tmp_path, nombre):
    programa, nueva = _paquete(monkeypatch, tmp_path)
    destino = nueva.parent / nombre
    destino.write_bytes(b"preexistente inalterado")
    antes = _archivos(nueva.parent)
    with pytest.raises(A.ErrorActualizacion, match="Ya existe un verificador"):
        _generar(programa, nueva)
    assert _archivos(nueva.parent) == antes


@pytest.mark.parametrize("nombre", ["PuertoBravo.exe", "python315.dll"])
@pytest.mark.parametrize("misma_fecha", [False, True])
def test_instalador_verifica_bytes_de_binarios_aunque_robocopy_considera_iguales(monkeypatch, tmp_path, nombre, misma_fecha):
    programa, nueva = _paquete(monkeypatch, tmp_path)
    anterior, siguiente = b"binario anterior", b"binario renovado"
    assert len(anterior) == len(siguiente)
    _poner(programa, nombre, anterior)
    _poner(nueva, nombre, siguiente)
    _poner(programa, "herramienta_personal.dll", b"archivo ajeno al paquete")
    fecha = 1_700_000_000_000_000_000
    os.utime(programa / nombre, ns=(fecha, fecha))
    nueva_fecha = fecha if misma_fecha else fecha + 10_000_000_000
    os.utime(nueva / nombre, ns=(nueva_fecha, nueva_fecha))
    fuentes_anteriores = _archivos(programa / "data/source")
    fuentes_nuevas = _archivos(nueva / "data/source")
    privados = {r: _archivos(programa / "data" / r) for r in ("config", "partidas", "mods")}
    bat, copia = _generar(programa, nueva)
    registro, arranque = _ejecutar(bat, programa)
    assert (copia / nombre).read_bytes() == anterior
    assert (programa / "herramienta_personal.dll").read_bytes() == b"archivo ajeno al paquete"
    assert {r: _archivos(programa / "data" / r) for r in privados} == privados
    if misma_fecha:
        assert "Inventario distinto:" in registro and nombre in registro
        assert "FALLO paso=comunidad_nueva" in registro
        assert "comunidad_restaurar codigo=0" in registro
        assert arranque == "--actualizacion-fallida"
        assert (programa / nombre).read_bytes() == anterior
        assert _archivos(programa / "data/source") == fuentes_anteriores
    else:
        assert "TERMINADA bien" in registro and "comunidad_nueva codigo=0" in registro
        assert arranque == A.ARG_TRAS_ACTUALIZAR
        assert (programa / nombre).read_bytes() == siguiente
        assert _archivos(programa / "data/source") == fuentes_nuevas


@pytest.mark.parametrize("fallar", [False, True])
def test_instalador_nativo_admite_rutas_largas_sin_cambiar_politicas(monkeypatch, tmp_path, fallar):
    programa, nueva = _paquete(monkeypatch, tmp_path)
    relativa = "data/source/" + "/".join("carpeta_" + str(i) + "_" + "x" * 55 for i in range(4)) + "/modulo.py"
    assert len(str(programa / relativa)) > 260
    _poner(programa, relativa, "fuente anterior larga")
    _poner(nueva, relativa, "fuente nueva y larga")
    nueva_larga = str(Path(relativa).with_name("modulo_nuevo.py"))
    retirada_larga = str(Path(relativa).with_name("modulo_retirado.py"))
    _poner(nueva, nueva_larga, "módulo profundo nuevo")
    _poner(programa, retirada_larga, "módulo profundo anterior")
    anterior = _archivos(programa / "data/source")
    siguiente = _archivos(nueva / "data/source")
    assert not str(programa).startswith("\\\\?\\") and not str(nueva).startswith("\\\\?\\")
    bat, copia = _generar(programa, nueva)
    assert "powershell" not in Path(bat).read_text(encoding="utf-8").lower()
    kernel, bloqueo = _bloquear(programa / "data/source/bloqueado.py", 5) if fallar else (None, None)
    try:
        registro, arranque = _ejecutar(bat, programa)
    finally:
        if kernel is not None:
            kernel.CloseHandle(bloqueo)
    if fallar:
        assert "FALLO paso=copiar_nueva" in registro and "comunidad_restaurar codigo=0" in registro
        assert "TERMINADA mal" in registro and arranque == "--actualizacion-fallida"
        assert _io_largo(programa / relativa).read_text() == "fuente anterior larga"
        assert not _io_largo(programa / nueva_larga).exists()
    else:
        assert "TERMINADA bien" in registro and arranque == A.ARG_TRAS_ACTUALIZAR
        assert _io_largo(programa / relativa).read_text() == "fuente nueva y larga"
        assert not _io_largo(programa / retirada_larga).exists()
    assert _archivos(programa / "data/source") == (anterior if fallar else siguiente)
    assert _archivos(copia / "data/source") == anterior
    assert _io_largo(copia / relativa).read_text() == "fuente anterior larga"


@pytest.mark.parametrize("fallar", [False, True])
def test_catalogos_idiomas_se_sustituyen_exactos_o_se_recuperan_con_sus_fuentes(monkeypatch, tmp_path, fallar):
    programa, nueva = _paquete(monkeypatch, tmp_path)
    espacio = A.tamano_copia(str(programa), str(nueva))
    extra = b"traduccion local que debe conservar la recuperacion"
    _poner(programa, "data/idiomas/en/edicion_local.json", extra)
    assert A.tamano_copia(str(programa), str(nueva)) == espacio + len(extra)
    anterior = _archivos(programa / "data/idiomas")
    siguiente = _archivos(nueva / "data/idiomas")
    privados = {r: _archivos(programa / "data" / r) for r in ("config", "partidas", "mods")}
    bat, copia = _generar(programa, nueva)
    if fallar:
        # Fallo posterior a la copia/mirror real de los catálogos, antes de las
        # fuentes: exige restaurar la traducción anterior y quitar la nueva.
        ruta = Path(bat)
        texto = ruta.read_text(encoding="utf-8-sig")
        punto = "set PASO=copiar_fuentes"
        assert texto.count(punto) == 1
        with ruta.open("w", encoding="utf-8", newline="\r\n") as salida:
            salida.write(texto.replace(punto, "set RC=8\ngoto fallo\n" + punto, 1))
    registro, arranque = _ejecutar(bat, programa)
    assert "RESULTADO copiar_idiomas codigo=" in registro
    assert _archivos(copia / "data/idiomas") == anterior
    assert _archivos(programa / "data/idiomas") == (anterior if fallar else siguiente)
    assert arranque == ("--actualizacion-fallida" if fallar else A.ARG_TRAS_ACTUALIZAR)
    assert ("comunidad_restaurar codigo=0" if fallar else "TERMINADA bien") in registro
    assert {r: _archivos(programa / "data" / r) for r in privados} == privados
    A.limpiar()
    assert _archivos(copia / "data/idiomas") == anterior


@pytest.mark.parametrize("fallar", [False, True])
def test_instalador_y_recuperacion_nativos_conservan_player(monkeypatch, tmp_path, fallar):
    programa, nueva = _paquete(monkeypatch, tmp_path)
    personales = ("data/musica/menu/player/tema.ogg", "data/radio/Player/sub/notas.txt")
    for rel in personales:
        _poner(programa, rel, b"musica personal intocable")
        _poner(nueva, rel, b"entrada que no debe instalarse")
    bat, copia = _generar(programa, nueva)
    kernel, handle = _bloquear(programa / "data/source/bloqueado.py", 5) if fallar else (None, None)
    try:
        registro, _ = _ejecutar(bat, programa)
    finally:
        if kernel is not None:
            kernel.CloseHandle(handle)
    assert ("TERMINADA mal" if fallar else "TERMINADA bien") in registro
    if fallar:
        assert "comunidad_restaurar codigo=0" in registro
    for rel in personales:
        assert (programa / rel).read_bytes() == b"musica personal intocable"
        assert not (copia / rel).exists()
    assert not A.obsoleto_borrable("data/musica/menu/player", str(programa))
    assert not A.obsoleto_borrable("data/radio/PLAYER/sub/notas.txt", str(programa))


def _intento_aislado(monkeypatch, tmp_path):
    programa, nueva = _paquete(monkeypatch, tmp_path)
    monkeypatch.setattr(A, "carpeta_programa", lambda: str(programa))
    raiz = Path(A.carpeta_trabajo())
    _poner(raiz, "juego/antiguo.bin", b"descarga anterior conservada")
    _poner(raiz, "componentes/diario.json", b"diario de componentes conservado")
    propia = Path(A.preparar_preparacion())
    token = A.token_preparacion(str(propia))
    destino = propia / "nueva"
    nueva.rename(destino)
    return programa, raiz, propia, token, destino


@pytest.mark.parametrize("fallar", [False, True])
def test_instalador_aislado_reabre_con_token_y_limpia_solo_su_preparacion(monkeypatch, tmp_path, fallar):
    programa, raiz, propia, token, nueva = _intento_aislado(monkeypatch, tmp_path)
    antes = _archivos(programa / "data/source")
    siguiente = _archivos(nueva / "data/source")
    bat, copia = _generar(programa, nueva)
    kernel, handle = _bloquear(programa / "data/source/bloqueado.py", 5) if fallar else (None, None)
    try:
        registro, arranque = _ejecutar(bat, programa)
    finally:
        if kernel is not None:
            kernel.CloseHandle(handle)
    esperado = "--actualizacion-fallida" if fallar else A.ARG_TRAS_ACTUALIZAR
    assert arranque.split() == [esperado, "--preparacion-actualizacion", token]
    assert ("TERMINADA mal" if fallar else "TERMINADA bien") in registro
    assert _archivos(programa / "data/source") == (antes if fallar else siguiente)
    importlib.reload(AC)
    monkeypatch.setattr(sys, "argv", [str(programa / A.EJECUTABLE), *arranque.split()])
    AF.finalizar(str(programa), sys.argv)
    assert propia.is_dir() and copia.is_dir()
    if not fallar:
        monkeypatch.setattr(E, "VERSION", "9.0.0")
        activa = Path(A.preparar_preparacion())
        (activa / "descarga.parcial").write_bytes(b"otro intento activo")
        AF.finalizar(str(programa), sys.argv)
        assert not propia.exists() and not copia.exists()
        assert (activa / "descarga.parcial").read_bytes() == b"otro intento activo"
        assert Path(A.carpeta_preparacion()) == activa
        assert (programa / "data/partidas/ficha.pbs").read_bytes() == b"partida privada inalterada"
    else:
        assert _archivos(copia / "data/source") == antes
    assert (raiz / "juego/antiguo.bin").read_bytes() == b"descarga anterior conservada"
    assert (raiz / "componentes/diario.json").read_bytes() == b"diario de componentes conservado"


def test_finalizacion_rechaza_inventarios_cambiados_y_reintenta_solo_al_restaurarlos(monkeypatch, tmp_path):
    programa, raiz, propia, token, nueva = _intento_aislado(monkeypatch, tmp_path)
    bat, copia = _generar(programa, nueva)
    _, arranque = _ejecutar(bat, programa)
    monkeypatch.setattr(E, "VERSION", "9.0.0")
    argumentos = [str(programa / A.EJECUTABLE), *arranque.split()]
    instalado = programa / "data/source/agregado.py"
    datos = instalado.read_bytes()
    instalado.write_bytes(b"instalacion modificada")
    AF.finalizar(str(programa), argumentos)
    assert propia.is_dir() and copia.is_dir()
    instalado.write_bytes(datos)
    respaldo = copia / "data/source/quitado.py"
    original = respaldo.read_bytes()
    respaldo.write_bytes(b"copia modificada")
    AF.finalizar(str(programa), argumentos)
    assert propia.is_dir() and copia.is_dir()
    respaldo.write_bytes(original)
    desconocido = copia / "nota_personal.txt"
    desconocido.write_bytes(b"archivo que no pertenece al respaldo")
    AF.finalizar(str(programa), argumentos)
    assert propia.is_dir() and copia.is_dir()
    assert desconocido.read_bytes() == b"archivo que no pertenece al respaldo"
    desconocido.unlink()
    _enlace(tmp_path, copia / "enlace")
    AF.finalizar(str(programa), argumentos)
    assert propia.is_dir() and copia.is_dir()
    assert (tmp_path / "fuera/intacto.txt").read_text() == "inalterado"
    os.rmdir(copia / "enlace")
    AF.finalizar(str(programa), argumentos)
    assert not propia.exists() and not copia.exists()
    assert (raiz / "juego/antiguo.bin").read_bytes() == b"descarga anterior conservada"


def test_limpieza_pendiente_por_bloqueo_se_reintenta_sin_instalar_otra_vez(monkeypatch, tmp_path):
    programa, raiz, propia, token, nueva = _intento_aislado(monkeypatch, tmp_path)
    bat, copia = _generar(programa, nueva)
    _, arranque = _ejecutar(bat, programa)
    monkeypatch.setattr(E, "VERSION", "9.0.0")
    argumentos = [str(programa / A.EJECUTABLE), *arranque.split()]
    actualizado = _archivos(programa / "data/source")
    bloqueado = copia / "data/source/quitado.py"
    kernel, handle = _bloquear(bloqueado, 1)
    try:
        AF.finalizar(str(programa), argumentos)
        assert copia.is_dir() and bloqueado.is_file()
    finally:
        kernel.CloseHandle(handle)
    importlib.reload(AC)
    AF.finalizar(str(programa), [str(programa / A.EJECUTABLE)])
    assert not propia.exists() and not copia.exists()
    assert _archivos(programa / "data/source") == actualizado
    assert (raiz / "componentes/diario.json").read_bytes() == b"diario de componentes conservado"
    propia.mkdir()
    copia.mkdir()
    (propia / "no_reclamar.txt").write_bytes(b"preparacion posterior")
    (copia / "no_reclamar.txt").write_bytes(b"copia posterior")
    AF.finalizar(str(programa), [str(programa / A.EJECUTABLE)])
    assert _archivos(programa / "data/source") == actualizado
    assert (propia / "no_reclamar.txt").read_bytes() == b"preparacion posterior"
    assert (copia / "no_reclamar.txt").read_bytes() == b"copia posterior"


def test_plan_cambiado_no_autoriza_borrar_otra_copia_de_la_misma_version(monkeypatch, tmp_path):
    programa, raiz, propia, token, nueva = _intento_aislado(monkeypatch, tmp_path)
    bat, copia = _generar(programa, nueva)
    _, arranque = _ejecutar(bat, programa)
    monkeypatch.setattr(E, "VERSION", "9.0.0")
    ajena = copia.parent / ("juego-" + ("0" * 32 if token != "0" * 32 else "1" * 32))
    shutil.copytree(copia, ajena)
    datos_ajenos = _archivos(ajena)
    archivo = propia / "comunidad-instalar.json"
    original = archivo.read_bytes()
    plan = json.loads(original)
    plan["copia"] = str(ajena)
    archivo.write_text(json.dumps(plan), encoding="utf-8")
    AF.finalizar(str(programa), [str(programa / A.EJECUTABLE), *arranque.split()])
    assert propia.is_dir() and copia.is_dir() and ajena.is_dir()
    assert _archivos(ajena) == datos_ajenos
    archivo.write_bytes(original)
    AF.finalizar(str(programa), [str(programa / A.EJECUTABLE), *arranque.split()])
    assert not propia.exists() and not copia.exists()
    assert _archivos(ajena) == datos_ajenos



def test_instalacion_antigua_verificada_retira_copia_y_preparacion_fija(monkeypatch, tmp_path):
    programa, nueva = _paquete(monkeypatch, tmp_path)
    monkeypatch.setattr(A, "carpeta_programa", lambda: str(programa))
    raiz = Path(A.carpeta_trabajo())
    propia = raiz / "juego"
    propia.mkdir(parents=True)
    marca = {"formato": 1, "programa": AC._normal(str(programa)),
             "carpeta": AC._normal(str(propia)), "pid": -1}
    (propia / AC.MARCADOR).write_text(json.dumps(marca), encoding="utf-8")
    destino = propia / "nueva"
    nueva.rename(destino)
    _poner(raiz, "componentes/diario.json", b"diario conservado")
    bat, copia = _generar(programa, destino)
    assert copia.name.isascii() and copia.name.isdigit()
    _, arranque = _ejecutar(bat, programa)
    assert arranque == A.ARG_TRAS_ACTUALIZAR
    monkeypatch.setattr(E, "VERSION", "9.0.0")
    AF.finalizar(str(programa), [str(programa / A.EJECUTABLE), arranque])
    assert not propia.exists() and not copia.exists()
    assert (raiz / "componentes/diario.json").read_bytes() == b"diario conservado"
    assert (programa / "data/config/opciones.json").read_text() == "opciones privadas inalteradas"
    assert (programa / "data/partidas/ficha.pbs").read_bytes() == b"partida privada inalterada"


def test_cancelacion_de_limpieza_conserva_copia_hasta_el_arranque_siguiente(monkeypatch, tmp_path):
    programa, raiz, propia, token, nueva = _intento_aislado(monkeypatch, tmp_path)
    bat, copia = _generar(programa, nueva)
    _, arranque = _ejecutar(bat, programa)
    monkeypatch.setattr(E, "VERSION", "9.0.0")
    argumentos = [str(programa / A.EJECUTABLE), *arranque.split()]
    respaldo, preparacion = _archivos(copia), _archivos(propia)
    AF.finalizar(str(programa), argumentos, cancelado=lambda: True)
    assert _archivos(copia) == respaldo and _archivos(propia) == preparacion
    AF.finalizar(str(programa), argumentos)
    assert not propia.exists() and not copia.exists()
    assert (programa / "data/partidas/ficha.pbs").read_bytes() == b"partida privada inalterada"
    assert (programa / "data/config/opciones.json").read_text() == "opciones privadas inalteradas"
