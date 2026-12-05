import os
import shutil
import sys

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
os.environ.setdefault("PUERTOBRAVO_IDIOMA", "es")          # las pruebas, en el idioma de origen: el inglés tiene las suyas
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame
import pytest

os.startfile = lambda *a, **k: None      # las pruebas no abren el navegador ni carpetas

from juego import rutas
import datos_por_proceso

# Con varios procesos a la vez (herramientas/probar_rapido.py), cada uno con su propia data: tiene que ir antes de importar
# el resto del juego, que guarda algunas rutas al cargarse. En serie no hace nada.
DATA_PROPIA = datos_por_proceso.montar(rutas.DATA)
if DATA_PROPIA:
    datos_por_proceso.usar(rutas, DATA_PROPIA)

from juego import menus_juego, packs, sintesis
from juego.i18n import tr


def _recordar_sonidos():
    """Cada prueba crea su App, y cada App lee del disco los seiscientos sonidos del juego y mide lo fuerte que suena cada
    uno (packs.nivel): siempre los mismos archivos y las mismas cuentas, más de un segundo por prueba. En las pruebas:

    - un sonido de data/sonidos (o de los mods) ya leído se recuerda mientras el archivo no cambie (misma ruta, tamaño y
      fecha de modificación) y se entrega una copia: quien la modifique no toca la guardada. Un archivo nuevo, cambiado o
      borrado se lee (o falla) como siempre. La música y la radio, que pesan mucho, se leen siempre del disco;
    - el nivel de una de esas copias se recuerda solo si sigue siendo igual, muestra a muestra, a lo leído del disco.

    El juego recibe exactamente las mismas muestras y los mismos niveles que sin esto."""
    import functools
    import weakref

    import numpy as np
    leer_original, nivel_original = sintesis.leer_audio, packs.nivel
    guardados, niveles, entregados = {}, {}, {}

    def _de_sonidos(ruta):
        r = os.path.normcase(os.path.abspath(ruta))
        return any(r.startswith(os.path.normcase(os.path.abspath(c)) + os.sep) for c in (rutas.PACKS, rutas.SONIDOS_MODS))

    @functools.wraps(leer_original)
    def leer_audio(ruta, mono=True, maximo=None, desde=0.0):
        try:
            ruta_txt = os.fspath(ruta)
            if not _de_sonidos(ruta_txt):
                return leer_original(ruta, mono, maximo, desde)
            st = os.stat(ruta_txt)
            clave = (os.path.normcase(os.path.abspath(ruta_txt)), st.st_size, st.st_mtime_ns, bool(mono), maximo, desde)
        except (OSError, TypeError, ValueError):
            return leer_original(ruta, mono, maximo, desde)
        d = guardados.get(clave)
        if d is None:
            d = guardados[clave] = leer_original(ruta, mono, maximo, desde)
        copia = d.copy()
        ident = id(copia)
        entregados[ident] = (weakref.ref(copia, lambda _r, i=ident: entregados.pop(i, None)), clave)
        return copia

    @functools.wraps(nivel_original)
    def nivel(d):
        e = entregados.get(id(d))
        if e is not None and e[0]() is d:
            orig = guardados[e[1]]
            if d.shape == orig.shape and d.dtype == orig.dtype and np.array_equal(d, orig):
                if e[1] not in niveles:
                    niveles[e[1]] = nivel_original(orig)
                return niveles[e[1]]
        return nivel_original(d)

    leer_audio.original, nivel.original = leer_original, nivel_original
    sintesis.leer_audio, packs.nivel = leer_audio, nivel


_recordar_sonidos()

# Con herramientas/probar_rapido.py van varios procesos de pytest a la vez: cada uno trae su número en PUERTOBRAVO_PRUEBAS_ID
# y guarda sus partidas en su propia carpeta, para no borrar las del vecino. Sin la variable, todo como siempre.
ID_PRUEBAS = os.environ.get("PUERTOBRAVO_PRUEBAS_ID", "")
CARPETA_PARTIDAS = "partidas_pruebas" + ("_" + ID_PRUEBAS if ID_PRUEBAS else "")


@pytest.fixture
def app():
    menus_juego.CARPETA = CARPETA_PARTIDAS
    shutil.rmtree(rutas.data(CARPETA_PARTIDAS), ignore_errors=True)
    from juego.app import App
    a = App(pruebas=True)

    def sin_red(url):                    # en las pruebas no se descarga nada: la ronda en inglés entraba en «instalar el modelo local» y bajaba gigas
        raise OSError("sin red en las pruebas")
    a.ia_abrir = sin_red
    yield a
    a.radio.cancelar()         # los hilos que cargan la música deben parar antes de cerrar: si no, el intérprete puede caerse al salir
    a.ambiente.cancelar()
    a.mez.cerrar()
    shutil.rmtree(rutas.data(CARPETA_PARTIDAS), ignore_errors=True)


class Robot:
    """Maneja el juego como lo haría una persona: teclas y fotogramas."""

    def __init__(self, app):
        self.app = app

    @property
    def p(self):
        return self.app.partida

    def tecla(self, k, mod=0, unicode=""):
        self.app.inyectar(k, mod, unicode)

    def frames(self, n=1, mantener=(), dt=1 / 30):
        for _ in range(n):
            for k in mantener:
                self.app.teclas.add(k)
            self.app.paso(dt)
            self.app.mez.render(256)
        for k in mantener:
            self.app.teclas.discard(k)

    def saltar_dialogos(self, tope=40):
        from juego.menus import Dialogo, Menu
        for _ in range(tope):
            cima = self.app.pila[-1]
            if isinstance(cima, Dialogo):
                self.tecla(pygame.K_ESCAPE)
            elif isinstance(cima, Menu) and not cima.escapable and cima is not self.app.pila[0]:
                cima.i = len(cima.opciones) - 1
                self.tecla(pygame.K_RETURN)
            else:
                return

    def nueva_partida(self, personaje="Dani", genero="h"):
        from juego.menus import Menu
        m = self.app.pila[-1]
        assert isinstance(m, Menu)
        m.i = next(k for k, o in enumerate(m.opciones) if o.texto in ("Nueva partida", tr("Nueva partida")))
        self.tecla(pygame.K_RETURN)
        cima = self.app.pila[-1]
        if isinstance(cima, Menu) and cima.titulo in ("Elige tu personaje", tr("Elige tu personaje")):
            cima.i = next((k for k, o in enumerate(cima.opciones) if o.texto.startswith(personaje)), 0)
            self.tecla(pygame.K_RETURN)
            cima = self.app.pila[-1]
            if isinstance(cima, Menu) and cima.titulo.startswith(tr("¿Cómo quieres que te hablen{v}?").split("{")[0]):          # los personajes sin género fijo lo preguntan
                cima.i = 1 if genero == "m" else 0
                self.tecla(pygame.K_RETURN)
        self.saltar_dialogos()
        assert self.app.pila[-1] is self.p
        return self.p

    def dicho(self):
        return " | ".join(self.app.voz.registro[-40:])


@pytest.fixture
def robot(app):
    return Robot(app)


@pytest.fixture(autouse=True)
def biblioteca_personajes_aislada(tmp_path, monkeypatch):
    """También los antiguos tests del creador guardan perfiles, solo en su tmp."""
    from juego import personajes_propios
    monkeypatch.setattr(personajes_propios, "_ruta", lambda: str(tmp_path / "personajes_propios.json"))
