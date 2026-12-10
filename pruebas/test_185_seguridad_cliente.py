"""Issue 118 (A7c, A7d, A7e): las claves de IA protegidas con la cuenta de Windows, el portapapeles sin consola y la versión
del instalador solo con cifras y puntos."""
import base64
import inspect
import json
import os
import subprocess
import sys

import pytest

from juego import actualizador as A, cifrado, ia, portapapeles
from pruebas.test_actualizador import _edicion_oficial


@pytest.fixture
def sin_claves():
    ruta = ia._ruta_clave()
    for r in (ruta, ruta + ".bad"):
        if os.path.exists(r):
            os.remove(r)
    yield ruta
    for r in (ruta, ruta + ".bad"):
        if os.path.exists(r):
            os.remove(r)


@pytest.mark.skipif(sys.platform != "win32", reason="DPAPI es de Windows")
def test_en_windows_las_claves_de_ia_van_protegidas_con_dpapi(sin_claves):
    assert ia.protegidas()
    assert ia.guardar_clave("sk-clave-de-prueba-123", "openai") is True
    d = cifrado.leer_json(sin_claves)
    assert set(d) == {"dpapi"}                               # con el código del juego solo no se puede leer
    assert b"sk-clave" not in base64.b64decode(d["dpapi"])
    assert ia.clave_guardada("openai") == "sk-clave-de-prueba-123"
    # las de antes (solo ofuscadas) se siguen leyendo y pasan a ir protegidas
    cifrado.escribir_json(sin_claves, {"claves": {"gemini": "clave-vieja"}}, cifrado=True)
    assert ia.clave_guardada("gemini") == "clave-vieja"
    assert set(cifrado.leer_json(sin_claves)) == {"dpapi"}


def test_fuera_de_windows_se_dice_que_la_clave_va_legible(sin_claves, monkeypatch):
    from juego import dpapi
    monkeypatch.setattr(dpapi, "disponible", lambda: False)
    assert not ia.protegidas()
    assert ia.guardar_clave("clave-legible", "openai") is False
    assert cifrado.leer_json(sin_claves) == {"claves": {"openai": "clave-legible"}}
    from juego import menus_charla
    fuente = inspect.getsource(menus_charla.opciones_ia)
    assert "sin proteger" in fuente and "no puede protegerla" in fuente


def test_un_archivo_de_claves_danado_se_registra_y_no_se_pierde(sin_claves):
    with open(sin_claves, "wb") as f:
        f.write(b"{roto")
    assert ia.clave_guardada("openai") == ""
    assert ia.PROBLEMA_CLAVES["texto"]                       # no es «sin clave»: se sabe que está dañado
    ia.guardar_clave("nueva", "openai")
    assert open(sin_claves + ".bad", "rb").read() == b"{roto"
    assert ia.clave_guardada("openai") == "nueva" and not ia.PROBLEMA_CLAVES["texto"]


def test_la_cabecera_de_autorizacion_no_se_traduce(sin_claves, monkeypatch):
    from juego import i18n
    monkeypatch.setattr(i18n, "tr", lambda t: "Portador {c}" if t == "Bearer {c}" else t)
    monkeypatch.setattr(ia, "tr", i18n.tr)
    ia.guardar_clave("k", "openai")
    assert ia._cabeceras("openai") == {"Authorization": "Bearer k"}


def test_el_portapapeles_usa_clip_exe_por_su_ruta_y_sin_consola(monkeypatch):
    import juego.menus_enlinea as ME
    import juego.menus_online as MO
    assert ME._copiar is portapapeles.copiar and "portapapeles.copiar" in inspect.getsource(MO.copiar)
    for m in (ME, MO):
        assert "shell=True" not in inspect.getsource(m)
    monkeypatch.setattr(portapapeles, "_con_pygame", lambda t: False)
    llamadas = []
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: llamadas.append((a, k)))
    monkeypatch.setattr(portapapeles, "ruta_clip", lambda: r"C:\Windows\System32\clip.exe")
    assert portapapeles.copiar("hola")
    (args, kw), = llamadas
    assert args[0] == [r"C:\Windows\System32\clip.exe"] and kw["shell"] is False and kw["input"] == "hola".encode("utf-16-le")
    monkeypatch.setattr(portapapeles, "ruta_clip", lambda: None)            # sin clip.exe no se busca otro por el PATH
    assert not portapapeles.copiar("hola") and len(llamadas) == 1


def test_la_version_solo_admite_cifras_y_puntos(_edicion_oficial, tmp_path):
    for mala in ("6&cmd", "1.8.5&calc", "1.8.5-beta", "1..2", "", "1.8 .5"):
        with pytest.raises(ValueError):
            A.clave_version(mala)
        assert not A.version_valida(mala)
    assert A.clave_version("1.8.5") == (1, 8, 5) and A.clave_version("v2") == (2, 0, 0)
    nueva = tmp_path / "actualizacion" / "nueva"
    os.makedirs(nueva)
    with pytest.raises(A.ErrorActualizacion):
        A.escribir_instalador(str(nueva), str(tmp_path), pid=1, version="6&cmd")
    with open(A.escribir_instalador(str(nueva), str(tmp_path), pid=1, version="1.8.6"), encoding="utf-8") as f:
        assert "version 1.8.6" in f.read()


def test_el_manifiesto_con_una_version_rara_se_rechaza():
    m = {"version": "1.9.0&calc", "file": "PuertoBravo.zip", "sha256": "0" * 64, "size": 10}
    with pytest.raises(A.ErrorFirma):
        A._info(m, "https://x/version.json", "servidor", False)
    json.dumps(m)
