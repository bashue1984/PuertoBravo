"""Buscado donde no hay policía (issues 177 y 179): la búsqueda se pierde porque te has ido de su jurisdicción.

En una localidad sin policía (policia: false, o un perfil con "activa": false, policia_mapa.py), o en el mar sin una huida
por mar, no sale nadie a por ti. Si aun así te buscan (has atracado el banco de un pueblo sin policía, o has llegado
huyendo), al cabo de unos segundos (jurisdiccion_seg, en la sección «Persecuciones» de vida.json) el juego lo dice y la
búsqueda se acaba. Así una misión que espera a que despistes a la policía (el atraco al banco, y cualquier paso
«policia») siempre termina. Opción «La búsqueda se pierde donde no hay policía» (Opciones, La calle); con no, la búsqueda
se pierde despistando, como en cualquier otro sitio. En un servidor con policía común lo lleva el servidor.
"""
from . import persecucion
from . import policia_mapa as PM
from .subsistemas import Subsistema, registrar

AJ = persecucion.AJ


@registrar
class Jurisdiccion(Subsistema):
    nombre = "jurisdiccion"

    def __init__(self, p):
        super().__init__(p)
        self.t_sin = 0.0                                 # segundos seguidos buscado donde no puede salir la policía

    def paso(self, dt):
        p = self.p
        if self.j.estrellas <= 0 or not p.cfg["policia_jurisdiccion"] or not p.pol_local() or p.pol_actua():
            self.t_sin = 0.0
            return
        if (p.mundo.tipo == "interior" and p.cfg["calle_ausencia"] == "seguir"
                and any(q.tipo == "policia" and q.hostil and not q.muerto and q.salud > 0 for q in p.personas)):
            # La planta carece de patrullas propias, pero ha entrado una desde la calle.
            self.t_sin = 0.
            return
        self.t_sin += dt
        if self.t_sin < AJ("jurisdiccion_seg"):
            return
        self.perder()

    def perder(self):
        """Te has ido de su jurisdicción: se dice, y la búsqueda se acaba (y con ella el paso de la misión que la esperaba)."""
        p = self.p
        self.t_sin = 0.0
        p.son("policia_perdida", cat="interfaz")
        p.decir(AJ.frase("frases_jurisdiccion", localidad=p.mundo.nombre, jurisdiccion=PM.jurisdiccion(p.mundo)))
        p.limpiar_busqueda(False)
