"""PR 109 (1.8.5): un componente se instala todo o nada. Si uno de sus archivos está en uso (una voz que suena), Windows
no deja sustituirlo; antes se sustituían los archivos uno a uno y quedaban mezcladas dos versiones. Ahora no cambia
nada, se dice qué archivo está en uso, y al volver a intentarlo se instala entero. Sin cerrar el juego."""
import base64
import hashlib
import io
import os
import sys
import zipfile

import pytest

from juego import actualizador as A, componentes as C, ed25519

from pruebas.test_componentes_automaticos import PUBLICA, SEMILLA, URL, aislar, red
from pruebas.test_actualizador import _edicion_oficial

pytestmark = pytest.mark.usefixtures("_edicion_oficial")


def _paquete(version, texto):
    flujo = io.BytesIO()
    with zipfile.ZipFile(flujo, "w") as z:
        z.writestr("data/mods/reparacion.json", '{"nombre":"%s"}' % texto)
        z.writestr("data/idiomas/en/reparacion.json", '{"hello":"%s"}' % texto)
    contenido = flujo.getvalue()
    entrada = dict(id="mod-reparacion", tipo="mod", nombre="Reparación", version=version, file="reparacion.zip", size=len(contenido),
                   sha256=hashlib.sha256(contenido).hexdigest(), url=URL, requiere_juego="1.0")
    m = {"componentes": [entrada]}
    m[A.CAMPO_FIRMA] = base64.b64encode(ed25519.firmar(SEMILLA, A.serializar_canonico(m))).decode()
    return m, contenido


def _instalar(version, texto):
    m, contenido = _paquete(version, texto)
    c = C.consultar("github", abrir=red(m, contenido), claves=(PUBLICA,))["mod-reparacion"]
    return C.instalar(c, abrir=red(m, contenido))


@pytest.mark.skipif(sys.platform != "win32", reason="el bloqueo de archivos en uso es de Windows")
def test_un_archivo_en_uso_no_deja_dos_versiones_mezcladas(monkeypatch, tmp_path):
    aislar(monkeypatch, tmp_path)
    _instalar(3, "v3")
    uno, otro = tmp_path / "data/mods/reparacion.json", tmp_path / "data/idiomas/en/reparacion.json"
    abierto = open(otro, "rb")                                   # como una voz que está sonando
    try:
        with pytest.raises(A.ErrorActualizacion) as e:
            _instalar(4, "v4")
        assert "en uso" in str(e.value) and "reparacion.json" in str(e.value)
    finally:
        abierto.close()
    assert "v3" in uno.read_text(encoding="utf-8") and "v3" in otro.read_text(encoding="utf-8")       # ni uno cambiado
    assert C.instalados()["mod-reparacion"] == 3
    restos = [n for _, _, fs in os.walk(tmp_path / "data") for n in fs if n.endswith((".nuevo", ".anterior"))]
    assert not restos, restos
    _instalar(4, "v4")                                           # sin el archivo en uso, entero
    assert "v4" in uno.read_text(encoding="utf-8") and "v4" in otro.read_text(encoding="utf-8") and C.instalados()["mod-reparacion"] == 4


def test_sin_nada_en_uso_se_instala_y_no_deja_restos(monkeypatch, tmp_path):
    aislar(monkeypatch, tmp_path)
    _instalar(3, "v3")
    _instalar(4, "v4")
    assert "v4" in (tmp_path / "data/mods/reparacion.json").read_text(encoding="utf-8")
    restos = [n for _, _, fs in os.walk(tmp_path / "data") for n in fs if n.endswith((".nuevo", ".anterior"))]
    assert not restos, restos
