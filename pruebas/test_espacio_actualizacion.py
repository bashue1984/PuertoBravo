"""El espacio de una actualización depende del destino y de cada archivo."""
import errno
import os
from types import SimpleNamespace
import zipfile

import pytest

from juego import espacio_actualizacion as E


@pytest.mark.parametrize("unidad", [4096, 2 * 1024 * 1024])
def test_archivos_pequenos_y_vacios_se_cuentan_por_separado(tmp_path, unidad):
    (tmp_path / "uno").write_bytes(b"a")
    (tmp_path / "dos").write_bytes(b"b" * 4097)
    (tmp_path / "vacio").write_bytes(b"")
    (tmp_path / "ignorar").mkdir()
    (tmp_path / "ignorar" / "oculto").write_bytes(b"x")
    esperado = unidad + E.asignado(4097, unidad)
    assert E.archivos(tmp_path, ["uno", "dos", "vacio", "ausente"], unidad) == esperado
    assert E.tamano(tmp_path, unidad, excluir=("ignorar",)) == esperado + unidad
    assert E.tamano(tmp_path / "no_existe", unidad) == 0
    assert E.archivos(tmp_path / "no_existe", None, unidad) == 0


@pytest.mark.parametrize("longitud,unidad,esperado", [(0, 4096, 0), (1, 4096, 4096),
                         (4096, 4096, 4096), (4097, 4096, 8192),
                         (3 * 1024 * 1024, 2 * 1024 * 1024, 4 * 1024 * 1024)])
def test_redondeo_por_archivo(longitud, unidad, esperado):
    assert E.asignado(longitud, unidad) == esperado


def paquete(ruta):
    with zipfile.ZipFile(ruta, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("PuertoBravo.exe", b"x")
        z.writestr("data/sonidos/a.flac", b"a" * 10)
        z.writestr("data/sonidos/b.flac", b"b" * 10)
        z.writestr("data/vacio/", b"")


def test_zip_incluye_directorios_implicitos_sin_duplicarlos(tmp_path):
    ruta = tmp_path / "prueba.zip"
    paquete(ruta)
    with zipfile.ZipFile(ruta) as z:
        resultado = E.inventario_zip(z.infolist(), 2 * 1024 * 1024)
    assert resultado == {"archivos": 3, "directorios": 4, "requerido": 7 * 2 * 1024 * 1024}


def test_preflight_usa_destino_y_no_modifica_una_extraccion_existente(tmp_path, monkeypatch):
    ruta = tmp_path / "prueba.zip"
    paquete(ruta)
    destino = tmp_path / "destino"
    destino.mkdir()
    protegido = destino / "conservar.txt"
    protegido.write_text("ya existe", encoding="utf-8")
    consultas = []
    def unidad(r):
        consultas.append(os.fspath(r))
        return 2 * 1024 * 1024
    monkeypatch.setattr(E, "unidad", unidad)
    monkeypatch.setattr(E.shutil, "disk_usage", lambda p: SimpleNamespace(free=10 * 1024 * 1024))
    with pytest.raises(OSError) as e:
        E.comprobar_extraccion(ruta, destino, margen=4096)
    assert e.value.errno == errno.ENOSPC
    assert e.value.requerido == 14 * 1024 * 1024 + 4096
    assert e.value.libre == 10 * 1024 * 1024
    assert consultas == [str(destino)]
    assert protegido.read_text(encoding="utf-8") == "ya existe"
    assert list(destino.iterdir()) == [protegido]


def test_preflight_positivo_no_crea_carpeta_y_admite_limite_exacto(tmp_path, monkeypatch):
    ruta = tmp_path / "prueba.zip"
    paquete(ruta)
    destino = tmp_path / "nueva" / "extraida"
    monkeypatch.setattr(E, "unidad", lambda p: 4096)
    monkeypatch.setattr(E.shutil, "disk_usage", lambda p: SimpleNamespace(free=7 * 4096))
    resultado = E.comprobar_extraccion(ruta, destino)
    assert resultado["libre"] == resultado["requerido"] == 7 * 4096
    assert not destino.exists()


def test_unidad_desconocida_no_acepta_la_extraccion(tmp_path, monkeypatch):
    def fallo(r):
        raise OSError(errno.EIO, "volumen no disponible")
    monkeypatch.setattr(E, "unidad", fallo)
    with pytest.raises(OSError, match="volumen no disponible"):
        E.comprobar_extraccion(tmp_path / "no.zip", tmp_path / "destino")
    assert not (tmp_path / "destino").exists()


def test_error_de_lectura_no_se_confunde_con_carpeta_vacia(tmp_path, monkeypatch):
    (tmp_path / "dato").write_bytes(b"x")
    def fallo(r):
        raise PermissionError("archivo no legible")
    monkeypatch.setattr(E.os.path, "getsize", fallo)
    with pytest.raises(PermissionError, match="no legible"):
        E.tamano(tmp_path, 4096)


def test_unidad_real_de_una_carpeta_futura_coincide_con_su_volumen(tmp_path):
    assert E.unidad(tmp_path) > 0
    assert E.unidad(tmp_path / "futura" / "interior") == E.unidad(tmp_path)


@pytest.mark.skipif(os.name != "nt", reason="Consulta de volumen Win32")
def test_windows_consulta_el_punto_de_montaje_y_calcula_sectores(monkeypatch):
    consultas = []
    class Funcion:
        def __init__(self, accion):
            self.accion = accion
        def __call__(self, *args):
            return self.accion(*args)
    def volumen(ruta, salida, capacidad):
        consultas.append(("volumen", ruta))
        salida.value = "D:\\montaje\\"
        return 1
    def espacio(raiz, sectores, tamano, libres, total):
        consultas.append(("espacio", raiz))
        sectores._obj.value = 4096
        tamano._obj.value = 512
        return 1
    api = SimpleNamespace(GetVolumePathNameW=Funcion(volumen), GetDiskFreeSpaceW=Funcion(espacio))
    monkeypatch.setattr(E.ctypes, "WinDLL", lambda *a, **kw: api)
    assert E._unidad_windows("D:\\montaje\\juego") == 2 * 1024 * 1024
    assert consultas == [("volumen", "D:\\montaje\\juego"), ("espacio", "D:\\montaje\\")]
