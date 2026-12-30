"""Emisoras de locales fuera de su atención pública; recepción elegida, sin arranque automático."""
import pygame

from . import ciclo_vida as C, encuentros, espiritu_estado as E, retransmisiones
from . import canales_juegos, emisiones_campo, emisiones_alienigenas
from .apoyos_movilidad import numero
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar


def en_horario(minuto, desde, hasta):
    return encuentros._en_franja(minuto % 1440, numero(desde), numero(hasta, 24))


def ayuda():
    return tr("Elige radio o televisión y una emisora. Solo emite en su franja, fuera de la atención pública de su local. Los horarios de emisión se mantienen aunque permitas entrar en locales a cualquier hora. Suena música de tus carpetas y sus sustituciones player; no se descarga nada. H lee informes guardados, sin fingir sonidos en directo. Escape apaga. El mundo sigue funcionando.")


@registrar
class EmisorasLocales(Subsistema):
    nombre = "emisoras_locales"

    def disponible(self, aparato="movil", casa=None):
        p = self.p
        if (not p.cfg.v.get("emisoras_locales", True) or p.app.partida is not p
                or not E.local(p) or p.transicion or p.j.salud <= 0):
            return False
        if aparato == "salon":
            return casa is not None and p.mundo.lugares.get(casa.id) is casa and getattr(p, "_local", None) is casa
        if aparato == "movil":
            return E.en_espiritu(p) or not p.sis.movil.sin_bateria()
        if aparato == "radio":
            return p.j.objetos.get("walkman", 0) > 0
        if aparato == "televisor":
            return p.j.objetos.get(retransmisiones.TELEVISOR, 0) > 0
        return False

    def catalogo(self):
        p = self.p
        epoca = getattr(p.mundo, "epoca", None)
        return [e for e in p.datos.get("emisoras_locales", ())
                if isinstance(e, dict) and e.get("id") and e.get("nombre")
                and e.get("mapa") in p.mapas
                and getattr(p.mapas[e["mapa"]], "epoca", None) == epoca
                and e.get("lugar") in p.mapas[e["mapa"]].lugares]

    def estacion(self, ident):
        return next((e for e in self.catalogo() if e["id"] == ident), None)

    def motivo(self, e):
        p = self.p
        if e is None:
            return tr("La emisora no existe en esta época.")
        if not en_horario(p.reloj, e.get("desde", 18), e.get("hasta", 6)):
            return tr("Fuera de la franja de emisión.")
        if e.get("cerrado", True):
            l = p.mapas[e["mapa"]].lugares[e["lugar"]]
            horario = encuentros.horario_propio(p, l) or encuentros.horario_local(p, l)
            if horario is None:
                abierto = en_horario(p.reloj, e.get("atencion_desde", 9), e.get("atencion_hasta", 18))
            else:
                abre, cierra, dias = horario
                dia = encuentros.dia_semana(p)
                if (cierra < abre or cierra > 24) and p.reloj % 1440 < (cierra % 24) * 60:
                    dia = (dia - 1) % 7
                abierto = dia not in dias and en_horario(p.reloj, abre, cierra)
            if abierto:
                return tr("El local está atendiendo al público; su emisora está fuera de antena.")
        return ""

    def ficha(self, e):
        razon = self.motivo(e)
        return tr("{nombre}. De {desde} a {hasta}. {estado}").format(
            nombre=tr(e["nombre"]), desde=e.get("desde", 18), hasta=e.get("hasta", 6),
            estado=razon or tr("En antena: programación musical, no un suceso en directo."))

    def _contexto(self):
        p = self.p
        return p.j, C.cuerpo(p)["id"], p.mundo, E.en_espiritu(p)

    def vigente(self, contexto, aparato):
        return self.disponible(aparato) and contexto == self._contexto()

    def abrir(self, aparato="movil"):
        if not self.disponible(aparato):
            return
        p, contexto = self.p, self._contexto()
        def elegir(ident, medio):
            if not self.vigente(contexto, aparato) or p.app.pila[-1] is not menu:
                return
            e = self.estacion(ident)
            razon = self.motivo(e)
            if razon:
                p.decir(razon, True)
                return
            p.app.abrir(Receptor(self, ident, aparato, medio))
        def opciones():
            if not self.vigente(contexto, aparato):
                return []
            out = []
            for e in self.catalogo():
                medios = (tr("Radio"), tr("Televisión")) if aparato == "movil" else (
                    tr("Televisión") if aparato == "televisor" else tr("Radio"),)
                for medio in medios:
                    out.append(Opcion(tr("{medio}: {emisora}").format(medio=medio, emisora=self.ficha(e)),
                        lambda ident=e["id"], medio=medio: elegir(ident, medio), ayuda=ayuda()))
            out.extend(emisiones_campo.canales(p, aparato, lambda: self.vigente(contexto, aparato)))
            if not out:
                out.append(Opcion(tr("No hay emisoras de locales en esta época."), ayuda=ayuda()))
            return out + canales_juegos.opciones(p, aparato) + self.opciones_aurora(aparato)
        menu = Menu(p.app, tr("Emisoras de locales"), opciones, espiritu=True)
        p.app.abrir(menu)
        return menu

    def _abrir_vigente(self, aparato):
        contexto = self._contexto()
        def abrir():
            if self.vigente(contexto, aparato):
                return self.abrir(aparato)
        return abrir

    def opciones_aurora(self, aparato="movil"):
        return emisiones_alienigenas.opciones(self.p, aparato)

    def opciones_movil(self):
        return [Opcion(tr("Emisoras de locales"), self._abrir_vigente("movil"), ayuda=ayuda())] if self.disponible() else []

    def opciones_inventario(self):
        out = []
        for aparato, texto in (("radio", tr("Emisoras de locales por auriculares")),
                               ("televisor", tr("Emisoras de locales en el televisor portátil"))):
            if self.disponible(aparato):
                out.append(Opcion(texto, self._abrir_vigente(aparato), ayuda=ayuda()))
        return out


class Receptor:
    """Usa la radio nativa, que ya resuelve player, volumen y cancelación de cargas."""
    pausa_mundo = False

    def __init__(self, sistema, ident, aparato, medio):
        self.s, self.p, self.app = sistema, sistema.p, sistema.p.app
        self.ident, self.aparato, self.medio = ident, aparato, medio
        self.contexto = sistema._contexto()
        self.cerrada, self.audio = False, None

    def valido(self):
        return (not self.cerrada and self.s.vigente(self.contexto, self.aparato)
                and not self.s.motivo(self.s.estacion(self.ident)))

    def al_entrar(self):
        if not self.valido():
            self.cerrar()
            return
        e, radio = self.s.estacion(self.ident), self.app.radio
        self.audio = str(e.get("musica", ""))
        indice = next((k for k, r in enumerate(radio.emisoras) if r["id"] == self.audio
                       and r["id"] not in ("apagada", "noticias")), None)
        if indice is None:
            self.audio = None
            self.app.decir(tr("No está disponible la música de esta emisora."), True)
            self.cerrar()
            return
        radio.poner_nivel(self.p.ambiente_cfg()["walkman"])
        radio.sintonizar(indice)
        self.app.decir(tr("{medio}. {emisora} {programa} {ayuda}").format(
            medio=self.medio, emisora=self.s.ficha(e), programa=tr(e.get("programa", "")), ayuda=ayuda()), True)

    def _parar(self):
        if self.audio is not None and self.app.radio.id_actual() == self.audio:
            self.app.radio.sintonizar(0)
        self.audio = None

    def cerrar(self):
        self._parar()
        self.app.cerrar(self)

    def cerrado(self):
        self.cerrada = True
        self._parar()
        self.app.teclas.clear()

    def informes(self):
        # Solo registros que ya existen: consultar no genera un diario, efectos ni recompensas.
        lista = [e for e in retransmisiones.informes(self.p) if e.get("mapa", self.p.mundo.id) == self.p.mundo.id]
        registro = self.p.mc().get("registro", ())
        lista += [dict(e, texto=e["texto"]) for e in registro if isinstance(e, dict) and e.get("texto")
                  and e.get("mapa", self.p.mundo.id) == self.p.mundo.id]
        lista = sorted(lista, key=lambda e: numero(e.get("dia")))
        texto = tr("Informes guardados del mundo, no una transmisión en directo.")
        if lista:
            texto += " " + " ".join(tr("Día {dia}: {texto}").format(
                dia=e.get("dia", "?"), texto=e["texto"]) for e in lista[-6:])
        else:
            texto += " " + tr("No hay informes guardados.")
        self.app.decir(texto, True)

    def tecla(self, ev):
        if not self.valido():
            self.cerrar()
        elif ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            self.cerrar()
        elif ev.key == pygame.K_h:
            self.informes()
        elif ev.key == pygame.K_F1:
            self.app.decir(ayuda(), True)
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_PERIOD):
            self.app.decir(self.s.ficha(self.s.estacion(self.ident)), True)

    def actualizar(self, dt):
        if not self.valido():
            self.app.decir(self.s.motivo(self.s.estacion(self.ident)) or tr("La recepción ha terminado."), True)
            self.cerrar()
            return
        retransmisiones.avanzar_mundo(self.p, dt)
        if not self.valido() or not self.app.pila or self.app.pila[-1] is not self:
            self.cerrar()


def opciones(si_no):
    return [si_no("emisoras_locales", tr("Emisoras de locales"),
                  tr("Emisoras musicales de clubes y estudios fuera de su horario público. Se eligen desde el móvil o un receptor del inventario; nunca se encienden solas. Los informes guardados se distinguen del directo."))]
