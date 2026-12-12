"""Reemplazos personales: reproducción real y límites privados de distribución."""
from pathlib import Path
import zipfile

import numpy as np
import pytest
import soundfile as sf

from juego import actualizador as A, edicion_comunidad as E, musica, musica_personal as MP
from juego.audio import Mezclador
from herramientas import comprobar_limpio as L, publicar as P, publicar_componentes as PC, verificar_release as V
from pruebas.test_actualizador import _zip


def _audio(ruta, segundos=1.0):
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    t = np.arange(int(musica.SR * segundos)) / musica.SR
    sf.write(ruta, .15 * np.sin(2 * np.pi * 440 * t), musica.SR)


@pytest.mark.parametrize("rel", [
    "data/musica/exploracion/player/exploracion_1.mp3",
    "DATA/MUSICA/MENU/PLAYER/sub/cualquier.txt", "data/radio/player",
    r"data\radio\sub\Player\tema.ogg", "data/radio/mi_musica/player/cancion.flac",
])
def test_player_es_privado_a_cualquier_profundidad_y_con_cualquier_mayuscula(rel):
    assert MP.es_personal(rel)
    assert V.private(rel.replace("\\", "/"))


@pytest.mark.parametrize("rel", [
    "data/radio/player.mp3", "data/radio/myplayer/tema.ogg",
    "data/musica/menu/tema.wav", "data/sonidos/player/efecto.wav",
    "lib/player/module.py", "player/data/radio/tema.mp3",
])
def test_reserva_player_no_altera_otras_carpetas(rel):
    assert not MP.es_personal(rel)


def test_sustitucion_exige_mismo_nombre_extension_y_archivo(tmp_path):
    original = tmp_path / "tema.wav"
    original.write_bytes(b"original")
    (tmp_path / "player").mkdir()
    (tmp_path / "player/tema.ogg").write_bytes(b"otra extension")
    assert MP.sustituir(str(original)) == str(original)
    reemplazo = tmp_path / "player/tema.wav"
    reemplazo.mkdir()
    assert MP.sustituir(str(original)) == str(original)
    reemplazo.rmdir()
    reemplazo.write_bytes(b"personal")
    assert MP.sustituir(str(original)) == str(reemplazo)
    reemplazo.unlink()
    assert MP.sustituir(str(original)) == str(original)
    assert original.read_bytes() == b"original"


def test_ambiente_usa_solo_la_sustitucion_correspondiente_y_restaura_al_reabrir(tmp_path):
    for situacion in musica.AMBIENTES:
        sub = tmp_path / situacion
        _audio(sub / "tema.wav")
        (sub / "_originales.txt").write_text("originales presentes")
    _audio(tmp_path / "exploracion/otra.wav", 1.5)
    privado = tmp_path / "exploracion/player/tema.wav"
    _audio(privado, 2.25)
    _audio(tmp_path / "exploracion/player/no_existe.wav", 3)
    clave = "musica_exploracion_tema"
    for con_privado in (True, False):
        mezclador = Mezclador(dispositivo=False)
        ambiente = musica.MusicaAmbiente(mezclador, str(tmp_path))
        try:
            ambiente.esperar()
            assert len(ambiente.pistas["exploracion"]) == 2
            assert ambiente.rutas[clave] == str(privado if con_privado else tmp_path / "exploracion/tema.wav")
            assert ambiente.rutas["musica_exploracion_otra"] == str(tmp_path / "exploracion/otra.wav")
            assert ambiente.cargar_ahora(clave)
            esperado = 2.25 if con_privado else 1
            assert len(mezclador.sonidos[clave]) / musica.SR == pytest.approx(esperado)
            assert abs(musica.nivel_musica(mezclador.sonidos[clave]) - musica.NIVEL_AMBIENTE) < .01
        finally:
            ambiente.callar()
            ambiente.cancelar()
        if con_privado:
            privado.unlink()


def test_radio_conserva_emisora_rotacion_y_mi_musica_sin_duplicados(tmp_path):
    for emisora in musica.EMISORAS:
        if "estilo" in emisora:
            _audio(tmp_path / (emisora["id"] + ".wav"))
    _audio(tmp_path / "bravo_1.wav")
    _audio(tmp_path / "extra.wav")
    _audio(tmp_path / "player/bravo.wav", 2)
    _audio(tmp_path / "player/extra.wav", 2)
    _audio(tmp_path / "player/nunca_emisora.wav")
    _audio(tmp_path / "mi_musica/tema.wav")
    _audio(tmp_path / "mi_musica/player/tema.wav", 2)
    radio = musica.Radio(Mezclador(dispositivo=False), str(tmp_path))
    try:
        radio.esperar()
        assert radio.pistas["bravo"] == [str(tmp_path / "player/bravo.wav"), str(tmp_path / "bravo_1.wav")]
        assert radio.pistas["latina"] == [str(tmp_path / "latina.wav")]
        extras = [e for e in radio.emisoras if e["id"].startswith("extra_")]
        assert len(extras) == 1 and extras[0]["id"] == "extra_extra"
        assert extras[0]["archivo"] == str(tmp_path / "player/extra.wav")
        assert radio.pistas_usuario == [str(tmp_path / "mi_musica/player/tema.wav")]
        for ident in ("extra_extra", "usuario"):
            radio.sintonizar(next(i for i, e in enumerate(radio.emisoras) if e["id"] == ident))
            radio.esperar()
            assert radio.canal is not None
            assert "/player/" in radio.sonando.replace("\\", "/")
            assert len(radio.mez.sonidos[radio._nombre_pista]) / musica.SR == pytest.approx(2)
        radio.apagar()
        (tmp_path / "mi_musica/player/tema.wav").unlink()
        radio.sintonizar(next(i for i, e in enumerate(radio.emisoras) if e["id"] == "usuario"))
        radio.esperar()
        assert radio.sonando == str(tmp_path / "mi_musica/tema.wav")
        assert len(radio.mez.sonidos[radio._nombre_pista]) / musica.SR == pytest.approx(1)
    finally:
        radio.apagar()
        radio.cancelar()


def test_radio_personal_larga_sigue_leyendo_por_tramos(tmp_path, monkeypatch):
    # Mantener la prueba corta: se reduce el umbral, no se sustituye el lector real.
    monkeypatch.setattr(musica, "LARGA", 5)
    monkeypatch.setattr(musica, "TROZO", 5)
    monkeypatch.setattr(musica, "SOLAPE", .25)
    for emisora in musica.EMISORAS:
        if "estilo" in emisora:
            _audio(tmp_path / (emisora["id"] + ".wav"))
    privado = tmp_path / "player/latina.wav"
    _audio(privado, 20)
    radio = musica.Radio(Mezclador(dispositivo=False), str(tmp_path))
    try:
        radio.esperar()
        radio.sintonizar(next(i for i, e in enumerate(radio.emisoras) if e["id"] == "latina"))
        radio.esperar()
        assert radio._larga["ruta"] == str(privado)
        assert radio._larga["dur"] == pytest.approx(20)
        assert radio._larga["total"] == 4
        assert len(radio.mez.sonidos[radio._nombre_pista]) / musica.SR == pytest.approx(5.25)
        assert radio._leer_trozo(radio._larga, 1) is not None
    finally:
        radio.apagar()
        radio.cancelar()


def test_extraccion_y_paquetes_no_importan_player(tmp_path, monkeypatch):
    monkeypatch.setattr(E, "activa", lambda: False)
    privada = "data/musica/menu/Player/tema.wav"
    zip_path = tmp_path / "entrada.zip"
    zip_path.write_bytes(_zip({privada: b"personal entrante", "data/radio/tema.wav": b"serie"}))
    extraida = Path(A.extraer(str(zip_path), str(tmp_path / "nueva")))
    assert not (extraida / privada).exists()
    assert (extraida / "data/radio/tema.wav").read_bytes() == b"serie"
    (extraida / privada).parent.mkdir(parents=True)
    (extraida / privada).write_bytes(b"privado local")
    (extraida / "data/sonidos/player").mkdir(parents=True)
    (extraida / "data/sonidos/player/efecto.wav").write_bytes(b"efecto valido")
    salida = tmp_path / "publicar.zip"
    P.comprimir(str(extraida), str(salida))
    with zipfile.ZipFile(salida) as archivo:
        assert privada not in archivo.namelist()
        assert archivo.read("data/radio/tema.wav") == b"serie"
        assert archivo.read("data/sonidos/player/efecto.wav") == b"efecto valido"
    assert PC._archivos(str(extraida), "data/musica") == []
    assert PC._archivos(str(extraida), privada) == []
    assert PC._archivos(str(extraida), "data/radio") == ["data/radio/tema.wav"]
    assert any("Música personal:" in problema and "tema.wav" in problema for problema in L.comprobar(str(extraida)))
