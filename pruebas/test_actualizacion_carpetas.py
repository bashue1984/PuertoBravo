"""La preparación principal no pertenece a los componentes ni a otro instalador."""
import errno
import hashlib
import json
import os
from pathlib import Path

import pytest

from juego import actualizador as A, actualizacion_carpetas as AC
from juego import edicion_comunidad as E
from pruebas.test_cheats_componentes_origen import _base, _pack, _instalar


def _sha(datos):
    return hashlib.sha256(datos).hexdigest()


def test_componente_firmado_instalado_no_bloquea_preparacion_principal(monkeypatch, tmp_path):
    _base(monkeypatch, tmp_path)
    monkeypatch.setattr(A, "carpeta_programa", lambda: str(tmp_path))
    m, datos = _pack([("data/sonidos/prueba/s.wav", b"sonido")])
    _instalar(m, datos)
    raiz = Path(A.carpeta_trabajo())
    assert (raiz / "componentes").is_dir()
    conservados = {}
    for nombre in ("componentes_conflictos", "musica_respaldo", "componentes_reinicio"):
        archivo = raiz / nombre / "conservar.bin"
        archivo.parent.mkdir()
        archivo.write_bytes(nombre.encode())
        conservados[archivo] = archivo.read_bytes()
    A.comprobar_preparacion()
    propia = Path(A.preparar_preparacion())
    assert propia.parent == raiz and propia != raiz / "juego"
    assert A.token_preparacion(str(propia))
    (propia / "paquete.zip").write_bytes(b"descarga")
    assert A.limpiar()
    assert not propia.exists()
    assert (raiz / "componentes").is_dir()
    assert all(p.read_bytes() == b for p, b in conservados.items())
    assert (tmp_path / "data/sonidos/prueba/s.wav").read_bytes() == b"sonido"


@pytest.mark.parametrize("rel", ["archivo_ajeno.txt", "nueva/datos.bin", "comunidad-instalar.exe", "juego/ajeno.txt"])
def test_restos_ajenos_no_se_borran_ni_se_mezclan(tmp_path, rel):
    raiz, programa = tmp_path / "trabajo", tmp_path / "programa"
    ajeno = raiz / rel
    ajeno.parent.mkdir(parents=True)
    ajeno.write_bytes(b"ajeno")
    propia = Path(AC.preparar(str(raiz), str(programa)))
    assert propia.parent == raiz and propia != raiz / "juego"
    assert ajeno.read_bytes() == b"ajeno"
    assert AC.limpiar(str(raiz), str(programa))
    assert not propia.exists()
    assert ajeno.read_bytes() == b"ajeno"


def test_marcador_de_otra_instalacion_no_autoriza_limpieza(tmp_path):
    raiz = tmp_path / "trabajo"
    propia = Path(AC.preparar(str(raiz), str(tmp_path / "uno")))
    contenido = propia / "paquete.zip"
    contenido.write_bytes(b"uno")
    assert not AC.limpiar(str(raiz), str(tmp_path / "dos"))
    assert contenido.read_bytes() == b"uno"


def _legado(tmp_path):
    programa = tmp_path / "programa"
    raiz = programa / "data" / "actualizacion"
    raiz.mkdir(parents=True)
    marca = b"marca instalada"
    (programa / "data" / E.MARCADOR).write_bytes(marca)
    ejecutable, config = b"verificador conocido", b"config conocida"
    (raiz / "comunidad-instalar.exe").write_bytes(ejecutable)
    (raiz / "comunidad-instalar.exe.config").write_bytes(config)
    mods = b'{"mod.json":"huella"}'
    (raiz / A.REGISTRO_MODS).write_bytes(mods)
    (programa / "data" / A.REGISTRO_MODS).write_bytes(mods)
    plan = dict(programa=str(programa), nueva=str(raiz / "nueva"),
                marca_nueva=_sha(marca), guardia_sha256=_sha(ejecutable),
                guardia_config_sha256=_sha(config))
    (raiz / "comunidad-instalar.json").write_text(json.dumps(plan), encoding="utf-8")
    return programa, raiz, _sha(marca)


def test_metadatos_legados_verificados_se_conservan_y_no_bloquean_proxima_actualizacion(tmp_path):
    programa, raiz, marca = _legado(tmp_path)
    originales = {p.name: p.read_bytes() for p in raiz.iterdir()}
    musica = raiz / "musica_respaldo" / "radio.mp3"
    musica.parent.mkdir()
    musica.write_bytes(b"musica privada")
    assert AC.archivar_legado(str(raiz), str(programa), marca, A.REGISTRO_MODS)
    archivos = list((programa / "data/recuperacion_actualizaciones").glob("legado-*"))
    assert len(archivos) == 1
    assert {p.name: p.read_bytes() for p in archivos[0].iterdir()} == originales
    assert musica.read_bytes() == b"musica privada"
    AC.comprobar(str(raiz))
    AC.preparar(str(raiz), str(programa))


@pytest.mark.parametrize("cambio", ["verificador", "marca", "pendiente", "programa"])
def test_legado_ambiguo_o_pendiente_se_conserva_completo(tmp_path, cambio):
    programa, raiz, marca = _legado(tmp_path)
    if cambio == "verificador":
        (raiz / "comunidad-instalar.exe").write_bytes(b"otro")
    elif cambio == "marca":
        marca = "f" * 64
    elif cambio == "pendiente":
        (raiz / "nueva").mkdir()
    else:
        plan = raiz / "comunidad-instalar.json"
        datos = json.loads(plan.read_text())
        datos["programa"] = str(tmp_path / "otro")
        plan.write_text(json.dumps(datos))
    antes = {p.name: p.read_bytes() for p in raiz.iterdir() if p.is_file()}
    assert not AC.archivar_legado(str(raiz), str(programa), marca, A.REGISTRO_MODS)
    assert {p.name: p.read_bytes() for p in raiz.iterdir() if p.is_file()} == antes


def test_archivar_legado_no_reconoce_archivos_desconocidos(tmp_path):
    programa, raiz, marca = _legado(tmp_path)
    otro = raiz / "no_es_del_instalador.txt"
    otro.write_bytes(b"conservar")
    assert AC.archivar_legado(str(raiz), str(programa), marca, A.REGISTRO_MODS)
    assert otro.read_bytes() == b"conservar"
    AC.comprobar(str(raiz))
    assert otro.read_bytes() == b"conservar"


@pytest.mark.parametrize("unidad", [4096, 2 * 1024 * 1024])
def test_reserva_de_copia_cuenta_archivos_pequenos_por_unidad(monkeypatch, tmp_path, unidad):
    programa, nueva = tmp_path / "programa", tmp_path / "nueva"
    for carpeta in (programa, nueva):
        (carpeta / "lib").mkdir(parents=True)
        (carpeta / A.EJECUTABLE).write_bytes(b"x")
        for n in range(100):
            (carpeta / "lib" / str(n)).write_bytes(b"x")
    monkeypatch.setattr(E, "activa", lambda: False)
    monkeypatch.setattr(A.EA, "unidad", lambda _: unidad)
    requerido = A.espacio_para_instalar(str(nueva), str(programa))
    # Aunque el tamaño lógico apenas supera cien bytes y no crece, el respaldo
    # necesita al menos una unidad por archivo, más el margen de escritura.
    assert requerido >= 102 * unidad + A.MARGEN_DISCO
    assert A.problemas_para_instalar(str(nueva), str(programa), libre=requerido - 1,
                                     tareas=[], servidores=[], copias=1)


def test_preflight_fallido_conserva_zip_y_extraccion_existente(monkeypatch, tmp_path):
    archivo = tmp_path / "paquete.zip"
    import zipfile
    with zipfile.ZipFile(archivo, "w") as z:
        z.writestr(A.EJECUTABLE, b"archivo conservado")
    original = archivo.read_bytes()
    nueva = tmp_path / "nueva"
    nueva.mkdir()
    anterior = nueva / "conservar.bin"
    anterior.write_bytes(b"contenido anterior")
    def insuficiente(*args):
        raise OSError(errno.ENOSPC, "Espacio insuficiente comprobado")
    monkeypatch.setattr(A.EA, "comprobar_extraccion", insuficiente)
    with pytest.raises(A.ErrorDisco, match="Espacio insuficiente comprobado"):
        A.extraer(str(archivo), str(nueva))
    assert archivo.read_bytes() == original
    assert anterior.read_bytes() == b"contenido anterior"


def test_unidad_desconocida_no_autoriza_descargar_ni_instalar(monkeypatch, tmp_path):
    def desconocida(*args):
        raise OSError(errno.EIO, "No se pudo consultar la unidad")
    monkeypatch.setattr(A.EA, "unidad", desconocida)
    monkeypatch.setattr(E, "activa", lambda: False)
    info = type("Info", (), {"tamano": 123})()
    assert "No se pudo consultar" in A.problema_para_descargar(info, str(tmp_path), escribible=True)
    problemas = A.problemas_para_instalar(str(tmp_path / "nueva"), str(tmp_path),
                                          tareas=[], servidores=[], copias=1)
    assert any("No se pudo consultar" in p for p in problemas)
