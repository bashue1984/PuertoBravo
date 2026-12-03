"""1.8.4, foro: con el doblaje en otro idioma, que el lector lea también el texto, como unos subtítulos (voces_subtitulos)."""
import os


from juego import config, i18n, voces
from juego.menus import Dialogo as Escena


class _Canal:
    activo = True

    def parar(self):
        self.activo = False


def _escena(app, monkeypatch, carpeta, modo):
    app.cfg["voces_grabadas"] = True
    app.cfg["voces_subtitulos"] = modo
    monkeypatch.setattr(voces, "sonar", lambda a, r: _Canal())
    ruta = os.path.join("data", "voces", carpeta, "oc01_1_1.ogg")
    leidos = []
    monkeypatch.setattr(app, "decir", lambda t, *a, **k: leidos.append(t))
    e = Escena(app, [("Encarna", "Hola, Dani.")], voces=[ruta])
    app.abrir(e)
    app.cerrar(e)
    monkeypatch.undo()
    return any("Hola, Dani." in x for x in leidos)


def test_la_opcion():
    assert config.POR_DEFECTO["voces_subtitulos"] == "no"
    assert config.OPCIONES["voces_subtitulos"] == ["no", "otro_idioma", "siempre"]
    assert voces.idioma_de_ruta(os.path.join("x", "historia_principal_en", "a.ogg")) == "en"
    assert voces.idioma_de_ruta(os.path.join("x", "mi_mod", "a.ogg")) is None


def test_leer_el_texto_con_la_voz(app, monkeypatch):
    otro = "en" if i18n.actual() != "en" else "es"
    propio = i18n.actual()
    try:
        assert not _escena(app, monkeypatch, f"historia_principal_{otro}", "no")              # como antes: solo la voz
        assert _escena(app, monkeypatch, f"historia_principal_{otro}", "otro_idioma")         # doblaje en otro idioma: y el texto
        assert not _escena(app, monkeypatch, f"historia_principal_{propio}", "otro_idioma")   # en tu idioma, no
        assert not _escena(app, monkeypatch, "mi_mod", "otro_idioma")                         # sin idioma en la carpeta, no
        assert _escena(app, monkeypatch, f"historia_principal_{propio}", "siempre")
    finally:
        app.cfg["voces_subtitulos"] = "no"
