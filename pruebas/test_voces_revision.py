"""Bytes publicados, caché exacta y cola nativa; el backend sintético no prueba naturalidad."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from herramientas import cifrar_datos
from juego import rutas, sonidos_personaje as S, voces, voces_revision as R, vozgen
from juego.menus import Dialogo
from pruebas.test_sonidos_personaje import entorno, _esperar, _ruta_prueba  # noqa: F401

_IDIOMA_NATIVO = vozgen.idioma
_REPARTO_NATIVO = vozgen.reparto


def _partes(nombre):
    base, _, forma = nombre.partition("@")
    if not forma:
        base = base.removesuffix(".ogg")
    else:
        forma = "@" + forma.removesuffix(".ogg")
    mision, paso, frase = base.rsplit("_", 2)
    return mision, int(paso) - 1, int(frase) - 1, forma


@pytest.mark.parametrize("idioma", ["es", "en", "pl"])
def test_solo_los_bytes_publicados_revisados_se_rechazan(idioma, monkeypatch):
    meta = R.catalogo()
    assert len(meta["archivos"]) == 84 and len(meta["lineas"]) == 13
    monkeypatch.setitem(voces._cfg, "ref", {"voces_idioma": idioma})
    voces.refrescar()
    filas = {r: d for r, d in meta["archivos"].items() if r.startswith("new_calder_" + idioma + "/")}
    assert len(filas) == (20 if idioma == "en" else 32)
    for rel, dato in filas.items():
        ruta = Path(rutas.DATA) / "voces" / rel
        contenido = ruta.read_bytes()
        assert len(contenido) == dato["bytes"]
        assert hashlib.sha1(b"blob " + str(len(contenido)).encode("ascii") + b"\0" + contenido,
                           usedforsecurity=False).hexdigest() == dato["sha1_git"]
        assert R.obsoleta(str(ruta))
        partes = _partes(ruta.name)
        assert R.revisada(*partes[:3]) and voces.buscar(*partes) is None
    assert not R.revisada("nc00", 0, 0)
    intacta = voces.buscar("nc00", 0, 0)
    assert intacta and not R.obsoleta(intacta)


@pytest.mark.parametrize("idioma", ["es", "en", "pl"])
def test_reemplazo_valido_y_grabacion_propia_tienen_prioridad(idioma, monkeypatch, tmp_path):
    rel = next(r for r in R.catalogo()["archivos"] if r.startswith("new_calder_" + idioma + "/"))
    original = (Path(rutas.DATA) / "voces" / rel).read_bytes()
    monkeypatch.setattr(rutas, "DATA", str(tmp_path))
    monkeypatch.setitem(voces._cfg, "ref", {"voces_idioma": idioma})
    destino = tmp_path / "voces" / rel
    destino.parent.mkdir(parents=True)
    destino.write_bytes(original)
    voces.refrescar()
    partes = _partes(destino.name)
    assert voces.buscar(*partes) is None
    pcm = .2 * np.sin(np.arange(24000, dtype=np.float32) * (2 * np.pi * 220 / 24000))
    sf.write(destino, pcm, 24000, format="OGG", subtype="VORBIS")
    assert not R.obsoleta(str(destino)) and voces.buscar(*partes) == str(destino)
    with sf.SoundFile(destino) as audio:
        assert audio.frames == 24000 and audio.samplerate == 24000
    destino.write_bytes(original)
    propia = tmp_path / "voces" / "propias" / destino.name
    propia.parent.mkdir()
    propia.write_bytes(original)
    voces.refrescar()
    assert not R.obsoleta(str(propia)) and voces.buscar(*partes) == str(propia)
    assert propia.read_bytes() == original and destino.read_bytes() == original
    voces.refrescar()


def test_metadata_protegida_conserva_el_mismo_contrato(monkeypatch, tmp_path):
    meta = R.catalogo()
    datos = tmp_path / "data" / "datos"
    archivo = datos / "metadatos_voces" / "revisadas.json"
    archivo.parent.mkdir(parents=True)
    archivo.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    assert cifrar_datos.recorrer(str(tmp_path / "data")) == 1
    assert not archivo.exists() and archivo.with_suffix(".pbd").is_file()
    monkeypatch.setattr(rutas, "DATOS", str(datos))
    assert R.catalogo() == meta and R.revisada("nc00", 0, 2)


def test_marca_legada_de_otro_texto_no_se_reproduce(entorno, monkeypatch):
    p, g, llamadas, idioma, tmp = entorno
    monkeypatch.setattr(voces, "buscar", lambda *args: None)
    p.j.personaje, p.j.nombre = "propio", "Noa"
    pj = vozgen.Personaje.de_jugador(p.j)
    ruta = str(Path(pj.carpeta()) / "nombre_1_1.ogg")
    vieja = (ruta, "encarna", "Hasta luego, Noa.", "nombre")
    assert g._guardar(vieja)
    antes = _ruta_prueba(ruta).read_bytes(), _ruta_prueba(ruta + ".txt").read_bytes()
    lineas = [("Encarna", "Hola, Dani.")]
    assert voces.de_dialogo("nombre", 0, lineas, p.j) is None
    assert (_ruta_prueba(ruta).read_bytes(), _ruta_prueba(ruta + ".txt").read_bytes()) == antes
    assert len(llamadas) == 1
    actual = (ruta, "encarna", pj.texto("Hola, Dani."), "nombre")
    assert g._guardar(actual)
    assert voces.de_dialogo("nombre", 0, lineas, p.j) == [g.ruta_generada(actual)]
    assert len(llamadas) == 2


@pytest.mark.parametrize("grabado,motor", [("es", "es"), ("en", "en"), ("pl", "es")])
def test_frase_revisada_usa_reparto_real_y_reutiliza_su_cache(entorno, monkeypatch, grabado, motor):
    p, g, llamadas, idioma, tmp = entorno
    monkeypatch.setattr(voces, "buscar", lambda *args: None)
    monkeypatch.setitem(voces._cfg, "ref", {"voces_idioma": grabado})
    monkeypatch.setattr(vozgen, "idioma", _IDIOMA_NATIVO)
    monkeypatch.setattr(vozgen, "reparto", _REPARTO_NATIVO)
    assert vozgen.idioma() == motor
    reparto = _REPARTO_NATIVO()
    voz = reparto["personajes"]["Encarna"]
    _ruta_prueba(tmp / (voz + ".safetensors")).write_bytes(("fixture-" + voz).encode())
    # Solo la voz auténtica del NPC: el protagonista no tiene reparto en este caso.
    reparto["protagonista"] = {}
    monkeypatch.setattr(vozgen, "reparto", lambda: reparto)
    texto = "Tu abuel[o|a] guardó ese silencio toda la vida. Ahora decides tú si se sigue guardando o si, por fin, se cuenta."
    lineas = [("Sin reparto", "Sin voz."), ("Encarna", "Una frase ordinaria."),
              ("Encarna", "Otra frase ordinaria."), ("Encarna", texto)]
    resultado = voces.de_dialogo("nce1", 6, lineas, p.j, p=p)
    assert resultado[:3] == [None] * 3
    _esperar(resultado[3].peticion)
    assert resultado[3] and len(llamadas) == 1
    esperado = vozgen.Personaje.de_jugador(p.j).texto(vozgen.texto_en_idioma(texto))
    assert llamadas[0] == (voz, esperado, motor)
    assert S.vale(resultado[3].peticion.frase)
    ruta = resultado[3].peticion.ruta
    p.cfg["voces_propias"] = False
    del p.app._voces_protagonista
    monkeypatch.setattr(vozgen, "disponible", lambda: pytest.fail("Una caché válida no carga el motor"))
    segunda = voces.de_dialogo("nce1", 6, lineas, p.j, p=p)
    _esperar(segunda[3].peticion)
    assert segunda[3] and segunda[3].peticion.ruta == ruta and len(llamadas) == 1
    p.j.nombre = "Identidad distinta"
    assert not resultado[3] and not segunda[3]


def test_revisada_sin_reparto_y_opciones_apagadas_no_inventan_audio(entorno, monkeypatch, robot):
    p, g, llamadas, idioma, tmp = entorno
    monkeypatch.setattr(voces, "buscar", lambda *args: None)
    lineas = [("Sin reparto", "Uno."), ("Sin reparto", "Dos."),
              ("Pilar", "Su abuel[o|a] dejó un baúl.")]
    assert voces.de_dialogo("nc00", 0, lineas, p.j, p=p) is None
    assert not llamadas
    narracion = [("Narrador", "El diario cuenta la vida de tu abuelo.")]
    grabadas = voces.de_dialogo("nc01", 0, narracion, p.j, p=p)
    assert grabadas is None
    dialogo = Dialogo(p.app, narracion, voces=grabadas)
    p.app.abrir(dialogo)
    assert "El diario cuenta la vida de tu abuelo." in robot.dicho()
    assert dialogo.canal is None
    p.app.cerrar(dialogo)
    lineas = [("Sin reparto", "Uno.")] * 3 + [("Encarna", "Tu abuel[o|a] volvió.")]
    p.cfg["voces_propias"] = False
    resultado = voces.de_dialogo("nce1", 6, lineas, p.j, p=p)
    _esperar(resultado[3].peticion)
    assert resultado[3].peticion.datos is None and not llamadas
    p.cfg["voces_grabadas"] = False
    assert voces.de_dialogo("nce1", 6, lineas, p.j, p=p) is None
    assert not llamadas
