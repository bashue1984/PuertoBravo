"""Llamada local a la oración, con un único canal por partida y texto si falta la grabación."""
import os

from . import rutas, sintesis
from .i18n import tr


SENALES = {
    "musulmana": ("llamada_mezquita", None),
    "cristiana": ("llamada_iglesia", "campanas_misa"),
    "judia": ("llamada_sinagoga", "pasar_pagina"),
    "hindu": ("llamada_hindu", "campanilla"),
    "budista": ("llamada_budista", "campanadas"),
}


def preparar(mez, tipo):
    clave, reserva = SENALES[tipo]
    personal = os.path.join(rutas.PACKS, "comunidad", "player", clave + ".ogg")
    original = os.path.join(rutas.DATOS, "sonidos_comunidad", clave + ".ogg")
    for nombre, ruta in ((clave + "@player", personal), (clave, original)):
        if nombre in mez.sonidos:
            return nombre
        if not os.path.isfile(ruta):
            continue
        try:
            # La llamada puede durar varios minutos. No cargarla al arrancar cada partida.
            datos = sintesis.leer_audio(ruta, mono=False, maximo=600 if tipo == "musulmana" else 15)
        except (ValueError, RuntimeError, OSError):
            continue
        if len(datos) > 8:
            mez.registrar(nombre, datos)
            return nombre
    return reserva


def aviso(tipo):
    if tipo == "musulmana":
        return tr("El almuédano llama a la oración.")
    if tipo == "cristiana":
        return tr("Las campanas de la iglesia llaman a los fieles.")
    if tipo == "judia":
        return tr("En la sala se abren los libros de oraciones.")
    if tipo == "hindu":
        return tr("Suena la campanilla del templo.")
    if tipo == "budista":
        return tr("Una señal invita al grupo a guardar silencio.")
    return ""


class Llamada:
    def __init__(self, p):
        self.p = p
        self.canal = self.lugar = self.turno = None

    def conectar(self, eventos):
        eventos.escuchar("antes_cambiar_mapa", self.parar)
        eventos.escuchar("antes_cambiar_vista_actor", self.parar)
        eventos.escuchar("sale_lugar", self.salir)
        eventos.escuchar("pasar_horas", self.parar)

    def sonando(self):
        return self.canal is not None and self.canal.activo

    def parar(self, **_):
        if self.sonando():
            self.canal.parar()
        self.canal = self.lugar = self.turno = None

    def salir(self, lugar, tipo):
        if self.lugar and self.lugar.id == lugar:
            self.parar()

    def vigente(self):
        p = self.p
        return (self.sonando() and p.mundo.lugares.get(self.lugar.id) is self.lugar
                and self.turno == (id(p.j), p.dia, int(p.reloj // 60))
                and p.cfg["vida_comunidades"] and not p.transicion)

    def sonar(self, l, tipo):
        self.parar()
        p = self.p
        sonido = preparar(p.mez, tipo)
        if sonido and sonido in p.mez.sonidos:
            # Como las ceremonias de iglesia, sigue audible a velocidad normal en los menús.
            self.canal = p.mez.sonar(sonido, cat="interfaz", vol=.8 if tipo == "musulmana" else .55)
            if self.sonando():
                self.lugar = l
                self.turno = (id(p.j), p.dia, int(p.reloj // 60))
                return True
        self.parar()
        return False

    def opcion(self, tipo):
        if self.sonando():
            return tr("Detener la llamada a la oración") if tipo == "musulmana" else tr("Detener el sonido")
        if tipo == "cristiana":
            return tr("Escuchar las campanas de la iglesia")
        if tipo == "judia":
            return tr("Escuchar el paso de las páginas del libro de oraciones")
        if tipo == "hindu":
            return tr("Escuchar la campanilla del templo")
        if tipo == "budista":
            return tr("Escuchar la señal de meditación")
        return tr("Escuchar la llamada a la oración")

    def alternar(self, l, tipo):
        if self.sonando():
            self.parar()
            self.p.decir(tr("Llamada detenida.") if tipo == "musulmana" else tr("Sonido detenido."), True)
        elif not self.sonar(l, tipo):
            if tipo != "musulmana":
                self.p.decir(aviso(tipo), True)
                return
            self.p.decir(tr("El almuédano llama a la oración. No se ha podido reproducir la grabación."), True)
