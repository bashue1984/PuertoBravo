"""El ambiente de fondo de cada barrio y el general de la localidad.

Cada barrio tiene su sonido de fondo («ambiente»). Al pasar de uno a otro, el que se va baja mientras sube el que llega, en
los segundos que diga la opción (de golpe, suave o muy suave). Una localidad puede llevar además un ambiente general
(«ambiente_general», con su «ambiente_general_volumen»), más bajo, que suena debajo del de todos sus barrios: el viento de
una sierra, el mar de una isla. Si el barrio en el que estás ya tiene ese mismo sonido, el general calla para no sonar dos veces.

El fundido lo lleva cada canal (audio.Canal.fundir) y lo mueven los dos motores de sonido, así que el que se va acaba solo
aunque la partida deje de pasar por aquí. Volver al barrio de antes a medio fundido recupera su canal, y nunca hay más de
los que diga «salientes» yéndose a la vez.

Los segundos están en calle_cielo.json, sección ambiente_barrios."""
from .ajustes import Ajustes
from .i18n import tr
from .subsistemas import Subsistema, registrar

AJ = Ajustes("ambiente_barrios", {"suave": 3, "muy_suave": 8, "salientes": 2, "retirada": 0.3})
VOLUMEN, VOLUMEN_NOCHE = 0.5, 0.22       # el del barrio, de día y de noche: de noche suena encima el ambiente de la noche


def opciones(vol, lista_p):
    return [
        vol("vol_ambiente_general", tr("Volumen del ambiente general de la localidad"),
            tr("Algunas localidades llevan un fondo propio, más bajo, que suena debajo del de cada barrio: en Monteferro, por ejemplo, el viento de la sierra. "
               "Se aplica además del volumen del ambiente. Con cero, no suena. Las localidades que no lo llevan suenan igual con cualquier valor. Cámbialo con las flechas izquierda y derecha.")),
        lista_p("ambiente_fundido", tr("Al cambiar de barrio, el sonido de fondo cambia"),
                {"golpe": tr("de golpe"), "suave": tr("suave"), "muy_suave": tr("muy suave")},
                tr("Cada barrio tiene su sonido de fondo. Con suave, que es lo de serie, al pasar de uno a otro el que dejas se va apagando mientras sube el nuevo, en unos tres segundos. "
                   "Con muy suave, tarda unos ocho. Con de golpe, uno se corta y empieza el otro: notas al momento que has cambiado de barrio. "
                   "Vale con los dos motores de sonido.")),
    ]


class Capa:
    """Un fondo que suena siempre en bucle y cambia de sonido con un fundido."""

    def __init__(self, p):
        self.p = p
        self.sonido = None
        self.canal = None
        self.salientes = []

    def poner(self, nombre, vol, segundos):
        """Que suene `nombre` (None, nada) a ese volumen. Devuelve si ha cambiado de sonido."""
        mez = self.p.mez
        self.salientes = [c for c in self.salientes if c.activo]
        cambia = nombre != self.sonido and (nombre is None or mez.pedir(nombre))      # los ambientes largos se cargan al entrar en el barrio
        if cambia:
            if self.canal is not None and self.canal.activo:
                self.canal.fundir(segundos, 0.0, parar=True)
                self.salientes.append(self.canal)
            self.sonido = nombre
            self.canal = self._entra(nombre, vol, segundos)
            for c in self.salientes[:-AJ.entero("salientes")]:
                c.fundir(min(segundos, AJ("retirada")), 0.0, parar=True)
        if self.canal is not None:
            self.canal.volumen(vol)
        return cambia

    def _entra(self, nombre, vol, segundos):
        if nombre is None:
            return None
        viejo = next((c for c in self.salientes if c.nombre == nombre and c.activo), None)
        if viejo is None:
            return self.p.son(nombre, bucle=True, cat="ambiente", vol=vol, entrada=segundos)
        self.salientes.remove(viejo)                             # aún se estaba yendo: vuelve a subir desde donde iba
        viejo.fundir(segundos)
        return viejo

    def callar(self):
        for c in self.salientes + [self.canal]:
            if c is not None:
                c.parar()
        self.__init__(self.p)


@registrar
class AmbienteBarrios(Subsistema):
    nombre = "ambiente_barrios"

    def __init__(self, p):
        super().__init__(p)
        self.barrio = Capa(p)
        self.general = Capa(p)
        self.por_soltar = False

    def segundos(self):
        grado = self.p.cfg["ambiente_fundido"]
        return AJ(grado) if grado in ("suave", "muy_suave") else 0.0

    def poner(self, barrio, noche, lluvia):
        """Cada fotograma: el fondo del barrio en que estás y, debajo, el de la localidad."""
        p = self.p
        nombre, seg, base = barrio["ambiente"], self.segundos(), VOLUMEN_NOCHE if noche else VOLUMEN
        general = p.mundo.ambiente_general if p.mundo.ambiente_general != nombre else None
        cambio = self.barrio.poner(nombre, base, seg)
        cambio = self.general.poner(general, base * p.mundo.ambiente_general_volumen * p.cfg["vol_ambiente_general"], seg) or cambio
        self.por_soltar = self.por_soltar or cambio
        if self.por_soltar and not self.barrio.salientes and not self.general.salientes:      # el que se iba ya no ocupa memoria
            self.por_soltar = False
            p.mez.soltar({self.barrio.sonido, self.general.sonido} | ({"amb_noche", "lluvia"} if noche or lluvia else set()))

    def callar(self):
        self.barrio.callar()
        self.general.callar()
