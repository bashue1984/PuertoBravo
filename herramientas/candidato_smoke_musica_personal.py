"""Sondas de reproducción y extracción con los módulos nativos compilados."""
import json
from pathlib import Path
import tempfile
import zipfile

COMPROBACIONES = (
    "private_ambient_native_decode",
    "private_radio_native_decode",
    "private_music_update_extraction",
)


def _audio(ruta, segundos):
    import numpy as np
    import soundfile as sf
    from juego import musica

    ruta.parent.mkdir(parents=True, exist_ok=True)
    t = np.arange(int(musica.SR * segundos)) / musica.SR
    sf.write(ruta, .15 * np.sin(2 * np.pi * 440 * t), musica.SR)


def ejecutar(app, pygame, recibo, comprobar, elegir):
    from juego import VERSION, VERSION_BASE, actualizador as A, edicion_comunidad as E, musica
    from juego.audio import Mezclador

    with tempfile.TemporaryDirectory(prefix="puertobravo-musica-sonda-") as carpeta:
        raiz = Path(carpeta)
        ambiente_dir, radio_dir = raiz / "musica", raiz / "radio"
        for situacion in musica.AMBIENTES:
            _audio(ambiente_dir / situacion / "tema.wav", .5)
            (ambiente_dir / situacion / "_originales.txt").write_text("originales presentes")
        original = ambiente_dir / "exploracion/tema.wav"
        privado = ambiente_dir / "exploracion/player/tema.wav"
        _audio(privado, 1.25)
        _audio(ambiente_dir / "exploracion/player/no_existe.wav", 1.5)
        clave, resultados = "musica_exploracion_tema", []
        for con_privado in (True, False):
            mez = Mezclador(dispositivo=False)
            ambiente = musica.MusicaAmbiente(mez, str(ambiente_dir))
            try:
                ambiente.esperar()
                esperado = privado if con_privado else original
                cargada = ambiente.cargar_ahora(clave)
                duracion = len(mez.sonidos.get(clave, [])) / musica.SR
                resultados.append(cargada and len(ambiente.pistas["exploracion"]) == 1
                                  and ambiente.rutas.get(clave) == str(esperado)
                                  and abs(duracion - (1.25 if con_privado else .75)) < .001)
            finally:
                ambiente.callar()
                ambiente.cancelar()
            if con_privado:
                privado.unlink()
                _audio(original, .75)
        comprobar(recibo, "private_ambient_native_decode", all(resultados),
                  override_and_updated_original=resultados)

        for emisora in musica.EMISORAS:
            if "estilo" in emisora:
                _audio(radio_dir / (emisora["id"] + ".wav"), .5)
        _audio(radio_dir / "bravo_1.wav", .5)
        _audio(radio_dir / "player/bravo.wav", 1.25)
        _audio(radio_dir / "player/nunca_emisora.wav", 1)
        _audio(radio_dir / "mi_musica/tema.wav", .5)
        _audio(radio_dir / "mi_musica/player/tema.wav", 1.25)
        radio = musica.Radio(Mezclador(dispositivo=False), str(radio_dir))
        try:
            radio.esperar()
            nombres = [e["id"] for e in radio.emisoras]
            orden = radio.pistas["bravo"] == [str(radio_dir / "player/bravo.wav"),
                                             str(radio_dir / "bravo_1.wav")]
            radio.sintonizar(nombres.index("usuario"))
            radio.esperar()
            sustitucion = (radio.canal is not None
                           and radio.sonando == str(radio_dir / "mi_musica/player/tema.wav")
                           and abs(len(radio.mez.sonidos[radio._nombre_pista]) / musica.SR - 1.25) < .001)
            radio.apagar()
            (radio_dir / "mi_musica/player/tema.wav").unlink()
            radio.sintonizar(nombres.index("usuario"))
            radio.esperar()
            restaurado = (radio.sonando == str(radio_dir / "mi_musica/tema.wav")
                          and abs(len(radio.mez.sonidos[radio._nombre_pista]) / musica.SR - .5) < .001)
            comprobar(recibo, "private_radio_native_decode",
                      orden and sustitucion and restaurado and "extra_nunca_emisora" not in nombres,
                      native_rotation=orden, private_decoded=sustitucion, original_restored=restaurado)
        finally:
            radio.apagar()
            radio.cancelar()

        local = raiz / "instalada/data/musica/exploracion/player/tema.wav"
        _audio(local, 1.25)
        antes = local.read_bytes()
        marker = {"formato": 1, "edicion": E.ID, "repositorio": E.REPOSITORIO,
                  "canal": E.CANAL, "version": VERSION, "version_base": VERSION_BASE}
        paquete = raiz / "actualizacion.zip"
        with zipfile.ZipFile(paquete, "w") as archivo:
            archivo.writestr(A.EJECUTABLE, b"MZ fixture")
            archivo.writestr("data/" + E.MARCADOR, json.dumps(marker))
            archivo.writestr("data/musica/exploracion/tema.wav", b"original actualizado")
            archivo.writestr("data/musica/exploracion/player/tema.wav", b"no instalar")
            archivo.writestr("data/radio/PLAYER/latina.wav", b"no instalar")
            archivo.writestr("data/sonidos/player/efecto.wav", b"efecto normal")
        extraida = Path(A.extraer(str(paquete), str(raiz / "nueva")))
        comprobar(recibo, "private_music_update_extraction",
                  not (extraida / "data/musica/exploracion/player/tema.wav").exists()
                  and not (extraida / "data/radio/PLAYER/latina.wav").exists()
                  and (extraida / "data/musica/exploracion/tema.wav").read_bytes() == b"original actualizado"
                  and (extraida / "data/sonidos/player/efecto.wav").read_bytes() == b"efecto normal"
                  and local.read_bytes() == antes)
