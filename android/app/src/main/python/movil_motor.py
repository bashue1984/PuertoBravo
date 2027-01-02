"""Adaptación de las salidas de escritorio a una actividad Android sin SDL."""
from contextlib import contextmanager
import math
import os
from pathlib import Path
import shutil
import sys
from types import SimpleNamespace

import movil_entrada
import movil_idioma
from movil_medios import Biblioteca


def preparar(carpeta):
    codigo = movil_idioma.actual()
    os.environ["PUERTOBRAVO_IDIOMA"] = codigo
    from juego import rutas
    base = Path(rutas.base()) / "data"
    datos = Path(carpeta).resolve() / "data"
    # No trasladar perfiles ni escribir en los archivos extraídos por Chaquopy.
    carpetas = ["datos"]
    if codigo != "es":
        carpetas.append("idiomas/" + codigo)
    for sub in carpetas:
        if not (base / sub).is_dir():
            raise FileNotFoundError(base / sub)
        for archivo in (base / sub).rglob("*.json"):
            destino = datos / archivo.relative_to(base)
            destino.parent.mkdir(parents=True, exist_ok=True)
            temporal = destino.with_suffix(".partial")
            shutil.copyfile(archivo, temporal)
            temporal.replace(destino)
    anterior = rutas.DATA
    for clave, valor in tuple(vars(rutas).items()):
        if clave.isupper() and isinstance(valor, str) and valor.startswith(anterior + os.sep):
            setattr(rutas, clave, str(datos / os.path.relpath(valor, anterior)))
    rutas.DATA = str(datos)
    # Las ampliaciones integradas se leen en el paquete sin tocar descargas ni partidas.
    rutas.MODS = str(base / "mods")
    rutas.SONIDOS_MODS = str(base / "mods/sonidos")
    movil_entrada.aplicar()
    return Biblioteca(base / "medios.json", Path(carpeta) / "audio-movil.json")


@contextmanager
def sin_dispositivos():
    """Importar sólo la geometría de audio y los datos, sin salidas de escritorio.

    El juego comparte módulos de secuenciación con el sintetizador de escritorio.
    En Android los búferes PCM y las grabaciones los maneja SoundPool. Los únicos
    valores numéricos que necesita el motor sin dispositivo son pi y los índices.
    """
    def sin_archivo(*args, **kwargs):
        raise OSError("Optional audio file not installed")

    valores = {"numpy": SimpleNamespace(pi=math.pi, float64=float, arange=lambda n, dtype: range(n)),
               "soundfile": SimpleNamespace(info=sin_archivo, read=sin_archivo)}
    pendientes = [k for k in valores if k not in sys.modules]
    try:
        for nombre in pendientes:
            sys.modules[nombre] = valores[nombre]
        yield
    finally:
        for nombre in pendientes:
            sys.modules.pop(nombre, None)


class _Frase(str):
    """El registro de pruebas conserva el texto. El puente también necesita su canal."""
    def __new__(cls, texto, canal):
        frase = super().__new__(cls, texto)
        frase.canal = canal
        return frase


def _guardar_canal(voz):
    from juego import registro

    # La corrección automática de palabras sueltas es para el narrador.
    # En dictados, mensajes y charlas hay que conservar lo que escribió el jugador.
    preparar_frase = voz._a_punto

    def respetar_texto(texto):
        if registro._privado:
            return str(texto)
        return preparar_frase(texto)

    voz._a_punto = respetar_texto
    emitir = voz.decir

    def decir(texto, interrumpir=False, guardar=True, hablar=True, canal=None, **kwargs):
        desde = len(voz.registro)
        emitir(texto, interrumpir, guardar, hablar, canal=canal, **kwargs)
        if canal:
            for i in range(desde, len(voz.registro)):
                voz.registro[i] = _Frase(voz.registro[i], "gps" if canal == "gps" else "avisos")
    voz.decir = decir


def crear(carpeta, sonidos, ocultas, contar=True, describir=False):
    biblioteca = preparar(carpeta)
    with sin_dispositivos():
        from juego import app, audio, audio_al, menus_actualizar, acustica, testamento_archivo
    from juego.config import Config
    from juego.menus import Dialogo, Menu, Opcion
    from juego.i18n import tr
    escritorio = {tr(t) for t in ocultas}
    prefijo_idioma = tr("Idioma: {nombre}").partition("{nombre}")[0]

    def visible(o):
        return o.texto not in escritorio and not (prefijo_idioma and o.texto.startswith(prefijo_idioma))

    class MezcladorMovil(audio.Mezclador):
        instante_paso = None
        llegada = False

        def __init__(self):
            super().__init__(dispositivo=False)
            self.sincrono = True
            self.biblioteca = biblioteca

        def sonar(self, nombre, vol=1., tono=1., bucle=False, xy=None, pan=0., ref=5., maxd=70.,
                  cat="efectos", toma=None, reflejo=False, entrada=0., archivo=None):
            # Observar la señal original antes de resolver su archivo o volumen.
            if nombre == "llegada" and xy is None and not reflejo:
                self.llegada = True
            if nombre.removesuffix("_interior").removesuffix("_lejos") in audio.SONIDOS_MUSICALES:
                cat = "musica"
            c = audio.Canal()
            c.nombre, c.cat, c.xy, c.pan, c.vol = nombre, cat, xy, pan, vol
            c.rate = c.rate_obj = tono
            c.ref, c.maxd, c.bucle, c.reflejo = ref, maxd, bucle, reflejo
            c.senal = nombre.startswith(audio.SENALES)
            c.protegido = c.senal or acustica.protegido(nombre)
            c.grupo = acustica.grupo_sonoro(nombre, cat)
            # Conserva atenuación, dirección, oclusiones y niveles del propio juego.
            # El filtro de muestras sólo se aplica en el mezclador de escritorio.
            c.apag = ()
            self._calcular(c)
            c.propio = self.es_propio(xy, bucle, cat, c.protegido)
            c.callar_dentro = acustica.callar_dentro(nombre) if bucle else False
            if entrada > 0:
                c.fundido = 0.
                c.fundir(entrada)
            antes = len(sonidos)
            canal = biblioteca.enviar(self, c, sonidos, toma, archivo)
            # Las dos capas del mismo pie se reproducen juntas. No agrupar
            # transeúntes, avisos, el catálogo de sonidos ni ecos lejanos.
            if (self.instante_paso is not None and xy is None and cat == "efectos" and not reflejo
                    and len(sonidos) > antes and (nombre == "pie_arrastra" or nombre.startswith("suela_") or
                    (nombre.startswith("paso_") and nombre.endswith(("0", "1"))))):
                sonidos[-1].append(self.instante_paso)
            return canal

    class Juego(app.App):
        abrir_voz = False
        posiciones = bool(contar)
        detalles = bool(describir)

        def pedir_voz(self):
            self.abrir_voz = True

        def decir_menu(self, texto, entero=None):
            if entero and self.pila and isinstance(self.pila[-1], Menu):
                menu = self.pila[-1]
                if menu.opciones and 0 <= menu.i < len(menu.opciones):
                    fila = menu.opciones[menu.i]
                    if entero == fila.texto:
                        # La presentación inicial del menú incluye el índice aun sin activarlo.
                        if not self.posiciones:
                            larga = tr('{texto}. {v} de {len}').format(texto=entero, v=menu.i + 1, len=len(menu.opciones))
                            if texto.endswith(larga):
                                texto = texto[:-len(larga)] + entero
                        if self.detalles and fila.ayuda and not texto.endswith(fila.ayuda):
                            texto += ". " + fila.ayuda
            super().decir_menu(texto, entero)

        ritmo_tactil = True

        def abrir(self, pantalla):
            if isinstance(pantalla, Dialogo) and pantalla.escena:
                # Usar la pausa, la navegación y el margen entre frases del propio Dialogo.
                # Se aplica sólo a escenas, nunca a elecciones, avisos o pantallas de paseo.
                pantalla.seguida = lambda: biblioteca.seguidas

                def terminada():
                    if pantalla.canal is not None and pantalla.canal.activo:
                        return False
                    if pantalla._como == "grabada" and not biblioteca.subtitulos:
                        return True
                    if biblioteca.locucion >= 0:
                        return not biblioteca.locucion
                    # Con TalkBack no hay evento de fin. Dar tiempo a leer también
                    # las frases para las que no hay una grabación en este idioma.
                    texto = self.subtitulo[1] if self.subtitulo and self.subtitulo[0] is pantalla else ""
                    return pantalla._t >= pantalla.LECTOR_BASE + len(texto) / pantalla.LECTOR_LETRAS

                pantalla._acabada = terminada
            # Filtrar la fuente antes del primer anuncio y de cada actualización.
            # Así coinciden siempre la voz, el índice y el botón de Android.
            if isinstance(pantalla, Menu) and not getattr(pantalla, "_android", False):
                pantalla._android = True
                if any(not visible(o) for o in pantalla.opciones):
                    fuente = pantalla._fuente
                    if callable(fuente):
                        pantalla._fuente = lambda: [o for o in fuente() if visible(o)]
                    else:
                        pantalla._fuente = [o for o in fuente if visible(o)]
                # Una fila real mantiene el mismo índice al tocar, deslizar o usar el teclado.
                ajustes = getattr(pantalla, "registro", None) is not None
                if ajustes or (biblioteca.fichas and not self.pila and self.partida is None):
                    voz = Opcion(movil_idioma.t("Speech settings"), self.pedir_voz)
                    sonido = Opcion(movil_idioma.t("Game audio"), lambda: biblioteca.menu(self))
                    secciones = pantalla._fuente

                    def con_audio():
                        filas = list(secciones() if callable(secciones) else secciones)
                        if ajustes:
                            return [sonido, voz, *filas] if biblioteca.fichas else [voz, *filas]
                        sitio = next((i for i, o in enumerate(filas) if o.texto == tr("Opciones")), None)
                        if sitio is not None:
                            filas.insert(sitio + 1, sonido)
                        return filas
                    pantalla._fuente = con_audio
            super().abrir(pantalla)

        def decir(self, texto, interrumpir=False, guardar=True, entero=None, prioridad="normal"):
            if interrumpir and self.pila and isinstance(self.pila[-1], Menu):
                self.voz.registro.clear()
            super().decir(texto, interrumpir, guardar, entero=entero, prioridad=prioridad)

        def aplicar_volumenes(self):
            if not getattr(self, "_config_movil", False):
                self._config_movil = True
                self.cfg = Config()
                self.voz.cfg = self.cfg
                from juego import voces
                voces.usar_config(self.cfg)
            self.cfg.v.update(menu_posicion=self.posiciones, detalle_voz="normal", voz_sapi=False, voces_grabadas=False, voces_propias=False,
                              voces_seguidas=False, musica_ambiente=False, ia_activa=False,
                              red_upnp=False, teclas={}, teclas_menus=False, cuadro_windows="no")
            super().aplicar_volumenes()
            biblioteca.aplicar(self)

    # El constructor sin ventana es el del banco de pruebas del juego. Cambiar
    # sólo los puntos de inicio. Nada de generar música, buscar actualizaciones
    # o inicializar bibliotecas de Windows, ni siquiera en segundo plano.
    def omitir(*args, **kw):
        return None
    cambios = [
        (app.packs, "cargar", lambda *args: {}),
        (app.Radio, "_preparar", omitir),
        (app.MusicaAmbiente, "_preparar", omitir),
        (menus_actualizar, "al_arrancar", omitir),
        (audio_al, "crear", lambda *args: MezcladorMovil()),
    ]
    anteriores = [(obj, nombre, getattr(obj, nombre)) for obj, nombre, _ in cambios]
    try:
        for obj, nombre, valor in cambios:
            setattr(obj, nombre, valor)
        juego = Juego(pruebas=True)
        _guardar_canal(juego.voz)
        biblioteca.instalar(juego)
        return juego
    finally:
        for obj, nombre, valor in anteriores:
            setattr(obj, nombre, valor)
