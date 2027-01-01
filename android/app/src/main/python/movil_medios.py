"""Motor de recursos de Android. Los archivos quedan dentro de la aplicación."""
from collections import defaultdict
import json
import random
import time
import types

from movil_idioma import actual, t as texto


PACKS = {"por_defecto": "Original", "alternativo": "Alternative", "envolvente": "Surround",
         "realista": "Realistic", "alquimia": "Alchemy", "genny": "Genny",
         "modelado_fisico": "Physical modelling", "retro": "Retro"}
IDIOMAS = {"en": "English", "es": "Spanish", "de": "German", "pl": "Polish"}


# Límite conservador de muestras PCM de 16 bits por pista corta en SoundPool.
_MAX_CORTA = 475000
_MOTORES = ("motor", "sirena", "rodadura", "tranvia", "helicoptero", "tren", "avion", "freno_tren", "grava_ruedas")
_PREPARAR = ("motor_coche", "rodadura", "motor_moto", "motor_camion", "sirena", "motor_deportivo")


_GUIAS = ("baliza", "radar", "marcador_radar", "detector_radar", "loc_", "lugar_", "mision", "objetivo", "tono_objetivo", "sonar")


class _Guia(list):
    """No cambia el formato de las pisadas ni el de las muestras de otros modos."""
    __slots__ = ("clave", "ms")


def lote_sonoro(sonidos, entorno):
    # Un pulso puede incluir tres fotogramas recuperados. Agrupar por el aviso
    # lógico incluso si cada fotograma ha elegido una toma distinta del paquete.
    if not sonidos:
        return []
    guias = {}
    otros = []
    for fila in sonidos:
        if isinstance(fila, _Guia):
            anterior = guias.get(fila.clave)
            if anterior is None or fila[1] >= anterior[1]:
                guias[fila.clave] = fila
        else:
            otros.append(fila)
    if guias or len(otros) > 12:
        pies = [fila for fila in otros if len(fila) == 5]
        otros = pies + list(guias.values()) + [fila for fila in otros if len(fila) != 5]
        if guias:
            entorno["guias"] = {str(i): [fila.clave, fila.ms] for i, fila in enumerate(otros[:12])
                                if isinstance(fila, _Guia)}
    return otros[:12]


class Biblioteca:
    def __init__(self, indice, opciones):
        self.opciones = opciones
        self.fichas = json.loads(indice.read_bytes()) if indice.is_file() else {}
        self.packs = defaultdict(lambda: defaultdict(list))
        self.voces = defaultdict(dict)
        self.radio = defaultdict(list)
        self.fondo = defaultdict(list)
        self.ultimas = {}
        self.azar = random.Random()
        self.contador = 0
        self.subtitulos = True
        self.seguidas = False
        self.locucion = -1
        self.precargado = None
        self.anterior = None
        self.ajustes = dict(pack="por_defecto", idioma=actual(), idioma_auto=True, fondo=False, emisoras=False,
                            ambiente=True, nivel=60, efectos=100, dialogo=100, musica=40)
        try:
            datos = json.loads(opciones.read_bytes())
            for clave, v in self.ajustes.items():
                nuevo = datos.get(clave)
                if type(nuevo) is type(v) and (type(v) is not int or 0 <= nuevo <= 100):
                    self.ajustes[clave] = nuevo
            if "idioma_auto" not in datos:
                self.ajustes["idioma_auto"] = self.ajustes["idioma"] == "en"
        except (ValueError, OSError, AttributeError):
            pass
        for ruta in self.fichas:
            base, grupo, *resto = ruta.split("/")
            nombre = ruta.rsplit("/", 1)[1].rsplit(".", 1)[0]
            if base == "voces":
                self.voces[grupo.rsplit("_", 1)[-1]][nombre.lower()] = ruta
            elif base == "musica":
                self.fondo[grupo].append(ruta)
            elif base == "radio":
                self.radio[nombre.split("_")[0]].append(ruta)
            else:
                if grupo == "sonidos_meridiano" and base == "datos":
                    nombre = "meridiano_" + nombre
                banco = self.packs[grupo if base == "sonidos" else "por_defecto"]
                if resto[0] == "tomas":
                    banco[resto[1]].append(ruta)
                else:
                    banco[nombre].insert(0, ruta)
        if self.ajustes["pack"] not in self.packs:
            self.ajustes["pack"] = "por_defecto"
        if self.ajustes["idioma_auto"]:
            self.ajustes["idioma"] = actual()
        if self.ajustes["idioma"] not in self.voces:
            self.ajustes["idioma"] = ""

    def voz(self, app, ruta):
        if isinstance(ruta, str) and ruta in self.fichas and self.ajustes["dialogo"]:
            for c in app.mez.canales:
                if c.nombre == "_voz_escena":
                    c.parar()
            return app.mez.sonar("_voz_escena", cat="interfaz", archivo=ruta)

    def aplicar(self, app):
        if not self.fichas:
            return
        x = self.ajustes
        idioma = x["idioma"]
        app.cfg.v.update(voces_grabadas=bool(idioma), voces_idioma=idioma or "auto",
                         voces_subtitulos="siempre" if self.subtitulos else "no", voces_seguidas=self.seguidas,
                         musica_ambiente=x["fondo"], pack_sonidos=x["pack"] if x["pack"] != "por_defecto" else "",
                         vol_efectos=x["efectos"] / 100, vol_musica=x["musica"] / 100,
                         vol_ambiente=x["nivel"] / 100 if x["ambiente"] else 0., vol_dialogo=x["dialogo"] / 100)
        # La salida Android ajusta también canales que siguen sonando con el motor
        # en pausa. La mezcla espacial previa no debe volver a multiplicar el nivel.
        app.mez.vols.update(efectos=1., musica=1., ambiente=1.)
        app.mez.vol_grupos["dialogo"] = 1.
        app.mez.sonidos = {**self.packs["por_defecto"], **self.packs[x["pack"]]}
        self.actuales = self.voces.get(idioma, {})
        for c in app.mez.canales:
            if not c.activo:
                continue
            if c.bucle and c.nombre in app.mez.sonidos:
                c.archivo = app.mez.sonidos[c.nombre][0]
            if c.cat == "musica" and not x["fondo"] and c.nombre == "_fondo":
                c.parar()
            if c.cat == "musica" and not x["emisoras"] and c.nombre == "_radio":
                c.parar()
        if not x["emisoras"] and hasattr(app, "radio"):
            app.radio.canal = None
        self.anterior = None

    def instalar(self, app):
        if not self.fichas:
            return
        from juego import voces
        self.aplicar(app)
        # El catálogo está en el APK, no en un directorio que pueda recorrer os.walk.
        voces._archivos = lambda: self.actuales
        voces.sonar = self.voz
        emisora = app.radio
        for ident, rutas in self.radio.items():
            if ident in emisora.pistas:
                emisora.pistas[ident] = rutas
                emisora.listas.add(ident)
        emisora._pedir = types.MethodType(self._pedir_radio, emisora)
        emisora.actualizar = types.MethodType(self._radio, emisora)
        emisora._recordar = lambda: None
        app.ambiente.actualizar = types.MethodType(self._fondo, app.ambiente)
        app.ambiente.callar = types.MethodType(lambda obj: self._fondo(obj, 0, None, 0), app.ambiente)

    def _pedir_radio(self, radio, ruta, desde=0):
        if radio.canal:
            radio.canal.parar()
        radio.sonando = ruta
        if ruta in self.fichas and self.ajustes["emisoras"]:
            radio.canal = radio.mez.sonar("_radio", cat="musica", archivo=ruta, vol=radio.nivel)

    def _radio(self, radio, dt):
        if self.ajustes["emisoras"] and radio.sonando and not (radio.canal and radio.canal.activo):
            if radio.pistas.get(radio.id_actual()):
                self._pedir_radio(radio, radio._elegir(radio.id_actual()))

    def _fondo(self, motor, dt, deseada, volumen):
        c = getattr(motor, "_movil", None)
        if not self.ajustes["fondo"] or not self.fondo.get(deseada):
            deseada = None
        if c and (motor.actual != deseada or not c.activo):
            c.parar()
            motor._movil = c = None
        motor.actual = deseada
        if deseada and not c:
            ruta = self.elegir(deseada, self.fondo[deseada])
            motor._movil = motor.mez.sonar("_fondo", cat="musica", archivo=ruta, vol=volumen,
                                            bucle=deseada == "menu")

    def elegir(self, clave, archivos):
        if len(archivos) < 2:
            return archivos[0]
        # El azar del sonido es independiente de los sucesos de la partida.
        anterior = self.ultimas.get(clave)
        self.ultimas[clave] = self.azar.choice([ruta for ruta in archivos if ruta != anterior])
        return self.ultimas[clave]

    def nivel(self, c):
        if c.nombre == "_voz_escena":
            return self.ajustes["dialogo"] / 100
        if c.cat == "musica":
            return self.ajustes["musica"] / 100
        if c.cat == "ambiente":
            return self.ajustes["nivel"] / 100 if self.ajustes["ambiente"] else 0
        return self.ajustes["efectos"] / 100

    def enviar(self, mez, c, sonidos, toma, archivo):
        if archivo is None and self.fichas:
            opciones = mez.sonidos.get(c.nombre)
            if not opciones:
                c.fin = True
                return c
            archivo = (toma if toma in opciones else opciones[0] if c.bucle else self.elegir(c.nombre, opciones))
        c.muestra = c.archivo = archivo or c.nombre
        segundos, longitud = self.fichas.get(archivo, (0, 0))
        # SoundPool limita cada muestra a un MiB descodificado. Una voz, una
        # grabación larga o un ambiente se conserva entero en MediaPlayer.
        if archivo and (c.bucle or longitud >= _MAX_CORTA or archivo.startswith(("voces/", "radio/", "musica/"))):
            self.contador += 1
            c.identificador = self.contador
            c.hasta = time.monotonic() + segundos / max(.5, c.rate_obj)
            mez.canales.append(c)
            return c
        mayor = max(c.gl_obj, c.gr_obj)
        if mayor > .001 and (c.cat != "musica" or self.ajustes["fondo"]):
            balance = 0. if mez.mono else (c.gr_obj - c.gl_obj) / mayor
            volumen = min(1., mayor * mez.vols["maestro"] * self.nivel(c))
            if volumen > .001 and (not c.bucle or c.cat == "interfaz"):
                tono = max(.5, min(2., c.rate_obj))
                fila = [("media/" + archivo) if archivo else c.nombre, volumen, balance, tono]
                if c.nombre.startswith(_GUIAS):
                    fila = _Guia(fila)
                    fila.clave = c.nombre
                    fila.ms = max(60, round(1000 * (segundos or .4) / tono))
                    fila[1] = min(.5, volumen)
                sonidos.append(fila)
        c.fin = True
        return c

    def _corta(self, archivo):
        return 0 < self.fichas.get(archivo, (0, 0))[1] < _MAX_CORTA

    def entorno(self, app, pantalla):
        if not self.fichas:
            return {}
        mez = app.mez
        activos = []
        # Un trayecto suspende el mundo exterior, pero mantiene su motor y su rodadura.
        pausa = getattr(pantalla, "pausa_mundo", True)
        propios = set()
        if pausa and getattr(pantalla, "motor", None) is not None:
            propios.update(id(getattr(pantalla, k, None)) for k in
                           ("motor", "rodar", "freno_c", "paso_c", "aire", "ambiente", "ruido"))
            propios.update(id(c) for c in (getattr(pantalla, "canales", None) or ()))
        ahora = time.monotonic()
        guias = {}
        for c in mez.canales:
            # El reloj del índice arranca antes de que prepareAsync abra la pista.
            # En las escenas sólo MediaPlayer sabe cuándo ha sonado la última muestra.
            dialogo = c.nombre == "_voz_escena" and getattr(pantalla, "canal", None) is c
            if not c.activo or (not c.bucle and not dialogo and ahora >= c.hasta):
                c.fin = True
                continue
            if pausa and c.bucle and c.cat in ("efectos", "ambiente") and id(c) not in propios:
                continue
            nivel = mez.vols["maestro"] * self.nivel(c) * c.fundido
            if c.cat == "musica" and c.nombre not in ("_radio", "_fondo") and not self.ajustes["fondo"]:
                continue
            izq, der = [round(max(0, min(1, n * nivel)), 3) for n in (c.gl_obj, c.gr_obj)]
            if max(izq, der) <= .002:
                if dialogo:
                    c.parar()  # No esperar una notificación que nunca podrá llegar.
                continue
            if mez.mono:
                izq = der = max(izq, der)
            vehiculo = c.bucle and c.nombre.startswith(_MOTORES)
            propio = vehiculo and c.xy is None
            prioridad = (5 if c.nombre == "_voz_escena" else 4 if propio else 3 if c.cat in ("interfaz", "musica") or c.protegido
                         else 2 if c.propio or not c.bucle else 1)
            fila = [c.identificador, "media/" + c.archivo, izq, der, round(min(2., max(.5, c.rate_obj)), 3),
                    c.bucle, vehiculo and self._corta(c.archivo)]
            if c.nombre.startswith(_GUIAS):
                # También hay packs con avisos largos. Conservar la atenuación
                # y el panorama del aviso más claro sin reiniciar el anterior.
                anterior = guias.get(c.nombre)
                if anterior is None or max(izq, der) > anterior[1]:
                    guias[c.nombre] = (prioridad, max(izq, der), fila)
            else:
                activos.append((prioridad, max(izq, der), fila))
        if guias:
            factor = min(1., .5 / sum(v for _, v, _ in guias.values()))
            for prioridad, pico, fila in guias.values():
                fila[2] *= factor
                fila[3] *= factor
                activos.append((prioridad, pico * factor, fila))
        mez.canales = [c for c in mez.canales if c.activo]
        seleccion = [s for _, _, s in sorted(activos, reverse=True)[:8]]
        envio = {}
        if self.precargado != self.ajustes["pack"]:
            self.precargado = self.ajustes["pack"]
            envio["precarga"] = ["media/" + mez.sonidos[n][0] for n in _PREPARAR
                                 if mez.sonidos.get(n) and self._corta(mez.sonidos[n][0])]
        if self.anterior != seleccion:
            self.anterior = seleccion
            envio["entorno"] = seleccion
        return envio

    def menu(self, app):
        from juego.menus import Menu, Opcion
        x = self.ajustes

        def poner(clave, valor):
            if clave == "idioma":
                x["idioma_auto"] = valor == "auto"
                if x["idioma_auto"]:
                    valor = actual() if actual() in self.voces else ""
            x[clave] = valor
            self.aplicar(app)
            temporal = self.opciones.with_suffix(".tmp")
            temporal.write_text(json.dumps(x), encoding="utf8")
            temporal.replace(self.opciones)
            if app.pila[-1] is not principal:
                app.cerrar(app.pila[-1])
            principal.refrescar(False)
            app.decir(etiquetas()[clave], True)

        def lista(clave, titulo, opciones):
            filas = [Opcion(texto(nombre), lambda v=v: poner(clave, v)) for v, nombre in opciones]
            app.abrir(Menu(app, texto(titulo), filas))

        def grabada():
            voces = self.actuales or self.voces.get("en", {})
            if voces:
                ruta = voces.get("a01_1_1") or next(iter(voces.values()))
                self.voz(app, ruta)

        def etiquetas():
            return {"pack": texto("Sound pack") + ", " + texto(PACKS.get(x["pack"], x["pack"])),
                    "idioma": texto("Recorded story voices") + ", " + texto(IDIOMAS.get(x["idioma"], "off")),
                    "ambiente": texto("Street ambience") + ", " + texto("on" if x["ambiente"] else "off"),
                    "fondo": texto("Background music") + ", " + texto("on" if x["fondo"] else "off"),
                    "emisoras": texto("Music on the radio") + ", " + texto("on" if x["emisoras"] else "off"),
                    **{k: f"{texto(nombre)}, {x[k]} " + texto("percent") for k, nombre in (
                        ("efectos", "Effects volume"), ("nivel", "Ambience volume"),
                        ("dialogo", "Recorded speech volume"), ("musica", "Music and radio volume"))}}

        def filas():
            t = etiquetas()
            ops = [Opcion(t["pack"], lambda: lista("pack", "Sound pack", [
                       (k, PACKS.get(k, k)) for k in PACKS if k in self.packs])),
                   Opcion(texto("Test sound pack"), lambda: app.mez.sonar("paso_acera0", cat="interfaz")),
                   Opcion(t["idioma"], lambda: lista("idioma", "Recorded story voices",
                       [("auto", "Match game language"), ("", "Off, use text to speech")] + [(k, IDIOMAS[k]) for k in IDIOMAS if k in self.voces])),
                   Opcion(texto("Test recorded voice"), grabada)]
            for k in ("ambiente", "fondo", "emisoras"):
                ops.append(Opcion(t[k], lambda k=k: poner(k, not x[k])))
            for k in ("efectos", "nivel", "dialogo", "musica"):
                ops.append(Opcion(t[k], lambda k=k: lista(k, t[k], [(n, str(n) + " " + texto("percent")) for n in range(0, 101, 10)])))
            return ops
        principal = Menu(app, texto("Game audio"), filas, intro=texto("Changes save automatically. Back returns to the previous screen."))
        app.abrir(principal)
