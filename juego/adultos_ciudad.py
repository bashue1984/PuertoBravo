"""La ciudad para adultos (1.8.6, issue 141): la noche de Puerto Bravo, sin nada explícito.

Solo con la opción «Contenido para adultos» activada, y además con la suya, «La ciudad para adultos». Igual para
protagonistas hombres y mujeres.

- Despedidas de soltero o de soltera: en un bar, una taberna o una discoteca, organizas la de alguien de tu gente. Sube
  mucho el ánimo y la fama, cuesta dinero y tiene sus riesgos: una resaca de las que duran, una foto que alguien guarda
  para chantajearte o una pelea a la salida.
- Noches para adultos en tus locales: si tienes una discoteca o un bar, puedes programar noches para adultos. Dan más, pero
  a veces hay redada o inspección, y la gente de bien lo comenta.
- Oficios de la noche: van con el motor de los oficios (oficios_jugados.py), en los datos con la marca «adultos»: de
  relaciones públicas de un club, de portero o portera, o en el escenario de un club de baile. Casos con sus decisiones y
  sus consecuencias, nunca explícitos.

Los números y las frases están en los datos (evolucion.json, ajuste_adultos_ciudad) y en el editor. Solo sin conexión.
Subsistema p.sis.adultos_ciudad; el estado en j.adultos_ciudad.
"""
import random

from . import contenido, hacienda_local as HL
from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import Opcion
from .formato import euros

AJ = Ajustes("adultos_ciudad", {
    "despedida_precio": 600, "despedida_animo": 20, "despedida_fama": 1, "despedida_horas": 6,
    "resaca_pct": 50, "resaca_animo": 10, "foto_pct": 15, "foto_chantaje": 1500, "pelea_pct": 15, "pelea_salud": 20,
    "noches_extra": 0.4, "redada_pct": 8, "redada_multa": 2000, "noches_prestigio": 0.5,
}, {
    "frases_despedida": [tr("Una despedida de las que se cuentan: música, disfraces, brindis y alguna promesa que nadie va a cumplir.")],
    "frases_resaca": [tr("Al día siguiente, la cabeza te da vueltas: menuda resaca.")],
    "frases_foto": [tr("Alguien guardó una foto de la noche, y ahora pide {euros} para que no salga a la luz.")],
    "frases_pelea": [tr("A la salida, un grupo busca bronca. Acabas con un ojo morado.")],
    "frases_noches_on": [tr("Programas noches para adultos en {local}. Vendrá otra clientela.")],
    "frases_noches_off": [tr("Vuelves a la programación de siempre en {local}.")],
    "frases_redada": [tr("Redada en {local} durante la noche para adultos: multa de {euros}.")],
}, cero=("resaca_pct", "foto_pct", "pelea_pct", "redada_pct"))
SITIOS = ("bar", "taberna", "discoteca")
_AZAR = random.Random()                                         # sus tiradas no tocan el azar del resto del juego


def _cfg(p, k, serie=True):
    try:
        return p.cfg[k]
    except (KeyError, TypeError, AttributeError):
        return serie


def activo(p):
    return _cfg(p, "adultos", False) is True and _cfg(p, "ciudad_adultos", True) is not False and contenido.permite(p, "adultos_ciudad")


@registrar
class AdultosCiudad(Subsistema):
    nombre = "adultos_ciudad"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)

    def st(self):
        return self.j.adultos_ciudad

    def despedida(self, azar=_AZAR):
        p = self.p
        if not p.pagar(AJ.entero("despedida_precio")):
            return ""
        p.son("musica_local", vol=0.6)
        if hasattr(p, "pasar_horas"):
            p.pasar_horas(AJ("despedida_horas"))
        if hasattr(p, "cambiar_animo"):
            p.cambiar_animo(AJ("despedida_animo"))
        if hasattr(p, "cambiar_reputacion"):
            p.cambiar_reputacion(AJ("despedida_fama"))
        partes = [AJ.frase("frases_despedida", rng=azar)]
        if azar.random() * 100 < AJ("resaca_pct"):
            self.st().resaca = p.dia + 1
            partes.append(AJ.frase("frases_resaca", rng=azar))
        if azar.random() * 100 < AJ("foto_pct"):
            n = min(int(p.j.banco), AJ.entero("foto_chantaje"))
            p.j.banco -= n
            partes.append(AJ.frase("frases_foto", rng=azar, euros=euros(AJ.entero("foto_chantaje"))))
        if azar.random() * 100 < AJ("pelea_pct"):
            p.j.salud = max(1.0, float(p.j.salud) - AJ("pelea_salud"))
            partes.append(AJ.frase("frases_pelea", rng=azar))
        self.st().despedidas += 1
        return " ".join(partes)

    def noches(self, l):
        st = self.st()
        if l.id in st.noches:
            st.noches.remove(l.id)
            return AJ.frase("frases_noches_off", local=l.nombre)
        st.noches.append(l.id)
        return AJ.frase("frases_noches_on", local=l.nombre)

    def factor(self, l):
        """clientela, vía negocios_vivos: las noches para adultos dan más."""
        return 1 + AJ("noches_extra") if activo(self.p) and l.id in self.st().noches else 1.0

    def _al_dia(self, dia=None, azar=_AZAR):
        p, st = self.p, self.st()
        if not activo(p):
            return
        if int(st.resaca) == p.dia and hasattr(p, "cambiar_animo"):
            p.cambiar_animo(-AJ("resaca_animo"))
        for lid in list(st.noches):
            l = p.lugares.get(lid)
            if l is None or lid not in p.j.propiedades:
                st.noches.remove(lid)
                continue
            if hasattr(p, "cambiar_ciudadania"):
                p.cambiar_ciudadania(-AJ("noches_prestigio"))
            if azar.random() * 100 < AJ("redada_pct"):
                multa = HL.multa(p, AJ.entero("redada_multa"), l.mapa)
                p.j.banco -= multa
                t = AJ.frase("frases_redada", rng=azar, local=l.nombre, euros=euros(multa))
                try:
                    p.sis.movil.notificar(t)
                except AttributeError:
                    pass
                p.decir(t)

    def opciones_lugar(self, l):
        p = self.p
        if l is None or not activo(p) or getattr(l, "tipo", "") not in SITIOS + ("negocio",):
            return []
        out = []
        decir = (lambda fn: (lambda: p.app.decir(fn() or "", True)))
        if getattr(l, "tipo", "") in SITIOS:
            out.append(Opcion(tr("Organizar una despedida de soltero o de soltera: {euros}").format(euros=euros(AJ.entero("despedida_precio"))), decir(self.despedida),
                              ayuda=tr("Para alguien de tu gente. Sube mucho el ánimo y la fama; puede haber resaca, una foto comprometida o una pelea.")))
        if l.id in p.j.propiedades and (getattr(l, "tipo", "") in SITIOS or "discoteca" in str(l.get("especial", "")) or "bar" in str(l.get("especial", ""))):
            out.append(Opcion(lambda: tr("Quitar las noches para adultos") if l.id in self.st().noches else tr("Programar noches para adultos"),
                              decir(lambda: self.noches(l)), ayuda=tr("Dan más dinero, pero a veces hay redada, y tu prestigio baja un poco cada día.")))
        return out


def opciones(si_no, depende=None):
    return [si_no("ciudad_adultos", tr("La ciudad para adultos"),
                  tr("Solo con el contenido para adultos activado. Con sí, que es lo de serie, hay despedidas de soltero o de soltera, noches para adultos en tus "
                     "locales y oficios de la noche, nunca explícitos y con sus riesgos. Con no, nada de esto."), depende=depende)]
