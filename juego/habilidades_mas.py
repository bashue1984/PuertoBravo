"""Habilidades con nombre, talentos y el ritmo de la experiencia (1.8.5, del estudio de otros juegos accesibles). Opción
«ritmo_experiencia» (Opciones, Combate y dificultad).

- Cada nivel tiene su nombre, además del número: aprendiz, aficionado, oficial, experto y maestro.
- Talentos: al llegar al nivel 5 de conducción, puntería, resistencia o pesca eliges uno de sus dos talentos, y al
  nivel 10 te llega el otro. Cada talento hace algo concreto: el piloto corre más al volante, el conductor fino daña
  menos el coche al chocar, el tirador certero acierta más, quien sabe cubrirse recibe menos daño...
- En Habilidades salen también las que antes iban sueltas: la mano en la joyería y la práctica en la cocina.
- El ritmo de la experiencia: lento, normal o rápido.

Subsistema p.sis.habilidades; el estado en j.talentos (estado_evolucion.py). Los talentos y los nombres de los niveles,
en los datos (evolucion.json, secciones habilidades_mas y talentos) y en el editor.
"""
import math

from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .extras2 import HABILIDADES
from . import joyeria

AJ = Ajustes("habilidades_mas", {"lento": 0.6, "normal": 1.0, "rapido": 1.6, "primer_talento": 5, "segundo_talento": 10, "xp_curso": 320}, {
    "niveles": [tr("0=aprendiz"), tr("3=aficionado"), tr("5=oficial"), tr("8=experto"), tr("10=maestro")],
    "frases_talento": [tr("Ya puedes elegir un talento de {hab}: en el móvil, Habilidades y logros, Habilidades.")],
    "frases_elegido": [tr("Talento nuevo: {nombre}. {desc}")],
})

TALENTOS_SERIE = [
    {"id": "piloto", "habilidad": "conduccion", "efecto": "velocidad", "valor": 0.05, "nombre": tr("Piloto"), "desc": tr("Al volante sacas un cinco por ciento más de velocidad.")},
    {"id": "fino", "habilidad": "conduccion", "efecto": "choques", "valor": 0.25, "nombre": tr("Conductor fino"), "desc": tr("Al chocar, tu vehículo se daña una cuarta parte menos.")},
    {"id": "certero", "habilidad": "punteria", "efecto": "acierto", "valor": 0.06, "nombre": tr("Tirador certero"), "desc": tr("Aciertas algo más con cualquier arma.")},
    {"id": "cubierto", "habilidad": "punteria", "efecto": "golpes", "valor": 0.06, "nombre": tr("Sabes cubrirte"), "desc": tr("En un tiroteo recibes algo menos de daño.")},
    {"id": "duro", "habilidad": "resistencia", "efecto": "golpes", "valor": 0.1, "nombre": tr("Duro de pelar"), "desc": tr("Recibes un diez por ciento menos de daño.")},
    {"id": "fondo", "habilidad": "resistencia", "efecto": "carrera", "valor": 0.08, "nombre": tr("Buen fondo"), "desc": tr("A pie, corres un ocho por ciento más.")},
    {"id": "paciente", "habilidad": "pesca", "efecto": "picada", "valor": 0.25, "nombre": tr("Paciente"), "desc": tr("Los peces pican antes.")},
    {"id": "buen_ojo", "habilidad": "pesca", "efecto": "valor_pez", "valor": 0.2, "nombre": tr("Buen ojo"), "desc": tr("Lo que pescas vale un veinte por ciento más.")},
]
_DATOS = {"talentos": [dict(x) for x in TALENTOS_SERIE]}


def configurar(d):
    v = [x for x in d.get("talentos", []) if isinstance(x, dict) and x.get("id") and x.get("habilidad")]
    _DATOS["talentos"] = v or [dict(x) for x in TALENTOS_SERIE]


def talentos(hab=None):
    return [t for t in _DATOS["talentos"] if hab is None or t["habilidad"] == hab]


@registrar
class Habilidades(Subsistema):
    nombre = "habilidades"

    def ritmo(self):
        try:
            v = self.p.cfg["ritmo_experiencia"]
        except (KeyError, TypeError, AttributeError):
            v = "normal"
        return AJ(v) if v in ("lento", "normal", "rapido") else 1.0

    def nombre_nivel(self, n):
        nombre = ""
        for x in AJ.lista("niveles"):
            k, _, t = str(x).partition("=")
            try:
                if n >= int(k):
                    nombre = t
            except ValueError:
                continue
        return nombre

    def tiene(self):
        return [t for t in talentos() if t["id"] in self.j.talentos.elegidos]

    def extra(self, efecto):
        """Lo que suman tus talentos a un efecto: velocidad, choques, acierto, golpes, carrera, picada o valor_pez."""
        return sum(float(t.get("valor", 0)) for t in self.tiene() if t.get("efecto") == efecto)

    def falta(self, hab):
        """La experiencia que te falta para el nivel siguiente, redondeada hacia arriba; cero con el nivel máximo."""
        p = self.p
        n = p.nivel(hab)
        return 0 if n >= 10 else max(1, math.ceil(60.0 * (n + 1) ** 2 - p.j.hab.get(hab, 0.0)))

    def xp_curso(self):
        """Lo que de verdad da un curso de la academia, con el ritmo de la experiencia de Opciones."""
        return max(1, round(self.p.xp_real(AJ("xp_curso"))))

    def falta_txt(self, hab, curso=False):
        """Cuánto te falta para subir y, con lo que da cada curso, cuántos son: cada nivel pide más que el anterior, y sin
        decirlo parecía que el curso no servía de nada."""
        falta = self.falta(hab)
        if not falta:
            return tr("Tienes el nivel máximo.")
        n = self.p.nivel(hab) + 1
        t = tr("Para el nivel {n} te falta 1 punto de experiencia.").format(n=n) if falta == 1 else tr("Para el nivel {n} te faltan {x} puntos de experiencia.").format(n=n, x=falta)
        if curso:
            veces = math.ceil(falta / self.xp_curso())
            t += " " + (tr("Con un curso más, subes.") if veces <= 1 else tr("Son unos {c} cursos más, o practicando.").format(c=veces))
        return t

    def pendientes(self, hab):
        """Cuántos talentos de esa habilidad te tocan y aún no has elegido."""
        n = self.p.nivel(hab)
        tocan = (1 if n >= AJ("primer_talento") else 0) + (1 if n >= AJ("segundo_talento") else 0)
        return max(0, tocan - sum(1 for t in talentos(hab) if t["id"] in self.j.talentos.elegidos))

    def al_subir(self, hab, antes, ahora):
        """extras2.ganar_xp: al llegar al nivel de un talento, se avisa."""
        if any(antes < AJ(k) <= ahora for k in ("primer_talento", "segundo_talento")) and talentos(hab):
            self.p.decir(AJ.frase("frases_talento", hab=HABILIDADES.get(hab, (hab,))[0].lower()))

    def elegir(self, t):
        if t["id"] in self.j.talentos.elegidos or not self.pendientes(t["habilidad"]):
            return ""
        self.j.talentos.elegidos.append(t["id"])
        if self.p.nivel(t["habilidad"]) >= AJ("segundo_talento"):               # en el nivel 10, también el otro
            for o in talentos(t["habilidad"]):
                if o["id"] not in self.j.talentos.elegidos and self.pendientes(t["habilidad"]):
                    self.j.talentos.elegidos.append(o["id"])
        self.p.son("nivel", cat="interfaz")
        return AJ.frase("frases_elegido", nombre=t["nombre"], desc=t.get("desc", ""))

    def opciones_habilidades(self, Opcion, refrescar):
        """Lo que se añade al menú de Habilidades (menus_extra.progreso)."""
        p = self.p
        ops = []
        for hab in HABILIDADES:
            if self.pendientes(hab):
                for t in talentos(hab):
                    if t["id"] not in self.j.talentos.elegidos:
                        ops.append(Opcion(tr("Elegir el talento {n}, de {h}").format(n=t["nombre"], h=HABILIDADES[hab][0].lower()),
                                          lambda t=t: (p.app.decir(self.elegir(t), True), refrescar()), ayuda=t.get("desc", "")))
        for t in self.tiene():
            ops.append(Opcion(tr("Talento: {n}").format(n=t["nombre"]), ayuda=t.get("desc", "")))
        if joyeria.activo(p):
            ops.append(Opcion(tr("Joyería: mano {n} de 100").format(n=int(joyeria.habilidad(p))), ayuda=tr("Sube con cada pieza que haces y cada turno en el taller de la joyería.")))
        practica = int(float(getattr(p.j, "cocina_practica", 0.0) or 0.0))
        ops.append(Opcion(tr("Cocina: práctica {n} de 100").format(n=practica), ayuda=tr("Sube con cada plato que cocinas en casa: menos se quema y sale mejor.")))
        return ops


def opciones(lista_p):
    return [lista_p("ritmo_experiencia", tr("Ritmo de la experiencia"),
                    {"normal": tr("normal"), "lento": tr("lento"), "rapido": tr("rápido")},
                    tr("Lo deprisa que suben tus habilidades con la práctica. Con normal, que es lo de serie, como siempre; con lento, algo más de la mitad; con rápido, "
                       "vez y media y algo más. Al llegar al nivel 5 de conducción, puntería, resistencia o pesca eliges un talento, y al 10 te llega el otro."))]
