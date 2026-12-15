"""Los dos recibos de un idioma reflejan la versión publicada, incluso con textos propios."""
import json
from types import SimpleNamespace

from herramientas import incluir_componentes_comunidad as I, publicar_componentes as PC
from juego import VERSION_BASE, componentes as C, rutas


def _compilacion(tmp_path, monkeypatch):
    destino = tmp_path / "PuertoBravo"
    (destino / "data/idiomas/en").mkdir(parents=True)
    monkeypatch.setattr(rutas, "DATA", str(destino / "data"))
    monkeypatch.setattr(rutas, "base", lambda: str(destino))
    monkeypatch.setattr(PC, "DIST", str(destino))
    monkeypatch.setattr(PC, "ESTADO", str(tmp_path / "estado.json"))
    monkeypatch.setattr(PC, "EXTRAS", set())
    monkeypatch.setattr(PC, "definir_extra", lambda: [])
    return destino


def test_idioma_de_serie_no_oculta_la_siguiente_actualizacion(tmp_path, monkeypatch):
    destino = _compilacion(tmp_path, monkeypatch)
    t = destino / "data/idiomas/en/textos.json"
    t.write_bytes(b'{"local":"Community"}')
    (tmp_path / "estado.json").write_text(
        json.dumps({"idioma-en": {"version": 19, "huella": "otra"}}), encoding="utf-8")
    definir = PC.definir
    monkeypatch.setattr(PC, "definir", lambda: definir(str(destino)))
    assert PC.main(["de-serie"]) == 0
    assert C.manifiestos()["idioma-en"]["version"] == 20

    m = {"componentes": {}, "version_base": VERSION_BASE,
         "versiones_autor": {"idioma-en": 19, "idioma-pl": 13}}
    I.registrar(destino, tmp_path, m)
    assert C.manifiestos()["idioma-en"] == {
        "id": "idioma-en", "version": 19, "requiere_juego": VERSION_BASE, "de_serie": True}
    assert C.instalada("idioma-en") == (19, C.RECIBO)
    assert C.instalada("idioma-pl") == (0, C.NO_ESTA)
    nueva = SimpleNamespace(id="idioma-en", nombre="English", tipo="idioma", version=20, requiere=VERSION_BASE)
    assert C.novedades({nueva.id: nueva}) == [(nueva, 19)]
    assert t.read_bytes() == b'{"local":"Community"}'

    # Una carpeta copiada manualmente sí conserva su versión superior.
    ficha = t.with_name(C.MANIFIESTO)
    ficha.write_text(json.dumps(PC.manifiesto_idioma("idioma-en", 21)), encoding="utf-8")
    I.registrar(destino, tmp_path, m)
    assert C.instalada("idioma-en") == (21, C.DE_LA_CARPETA)
    assert C.novedades({nueva.id: nueva}) == []


def test_una_lista_solo_con_musica_personal_no_genera_recibo(tmp_path, monkeypatch):
    destino = _compilacion(tmp_path, monkeypatch)
    monkeypatch.setattr(PC, "definir", lambda: [
        ("idioma-en", "idioma", "English", ["data/radio/PLAYER/uno.ogg"]),
        ("musica-local", "musica", "Local", ["data/musica/menu/player/dos.mp3"]),
    ])
    assert PC.main(["de-serie"]) == 0
    assert json.loads((destino / "data" / C.ARCHIVO_SERIE).read_bytes()) == {"de_serie": {}, "archivos": {}}
    assert C.manifiestos() == {}
