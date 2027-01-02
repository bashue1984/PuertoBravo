"""La calle mientras pasan horas sin ti: dormir, esperar, comer o un rato largo en una casa, una oficina o cualquier sala.

Con un menú abierto la calle está en pausa (Partida.actualizar no corre). Al pasar horas de golpe (Partida.pasar_horas)
los modos «no» y «seguir» conservan a los perseguidores. Con la opción de serie, al pasar una hora o más:

- se van los que te atacaban en la calle (bandas, matones, gente que se te ha encarado), salvo la policía, tu gente y tu
  perro, y los de una misión, una guerra, un golpe o un suceso (los que llevan su etiqueta), que siguen a lo suyo;
- si te buscaban de verdad (una represalia, un rival o el familiar de alguien a quien heriste), uno se queda acechando
  junto a la puerta, y al salir se te avisa con su grito y su frase;
- el vehículo que traía enemigos se va con ellos, y la patrulla que acudía a la pelea se va con sus agentes y su sirena
  (si hace falta, saldrá otra); a las demás patrullas, si no te buscan, se les calla la sirena;
- la ambulancia y los bomberos que iban a acudir ya han venido y se han ido, con cualquier valor de la opción
  (calle.auxilios_pasar_horas).

La sirena que pasaba mientras estás dentro sin que pasen horas la calla el mezclador (acustica.callar_dentro).

Subsistema p.sis.calle_ausencia. Escucha «pasar_horas», que emite Partida.pasar_horas, y «tiempo», que solo corre con la
calle en marcha: el primero tras pasar las horas es el de la salida. Los números y las frases están en los datos
(evolucion.json, sección calle_ausencia) y en el editor.
"""
import math
import random

from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar

AJ = Ajustes("calle_ausencia", {"horas_min": 1, "acecho_min": 6, "acecho_max": 12, "acecho_espera": 3}, {
    "frases_acecha": [tr("{nombre} no se ha cansado de esperar: estaba junto a la puerta y, en cuanto sales, viene a por ti."),
                      tr("Al salir, alguien se despega de la pared junto a la puerta: {nombre} te estaba esperando.")],
})

# Los que vienen a por ti de verdad (atracos.py, rivales.py y rumores.py): si se van, uno se queda esperándote fuera.
TE_BUSCAN = ("represalia", "familiar", "rival")             # de menos a más: el que se queda, el último que haya
# Los que nunca se retiran: los agentes, tu gente y tu perro.
NUNCA = ("policia", "aliado", "perro")


def se_retira(q):
    """¿Se va de la calle mientras pasan las horas? Quien te estaba atacando sin más (sin etiqueta) o porque te buscaba."""
    return (not q.muerto and q.hostil and q.estado == "ataca" and q.tipo not in NUNCA
            and (q.tag is None or q.tag in TE_BUSCAN))


@registrar
class CalleAusencia(Subsistema):
    nombre = "calle_ausencia"

    def __init__(self, p):
        super().__init__(p)
        self.acecha = None                                       # quien te espera junto a la puerta, hasta que sales

    def conectar(self, eventos):
        eventos.escuchar("pasar_horas", self._al_pasar_horas)
        eventos.escuchar("tiempo", self._al_tiempo)

    def _al_pasar_horas(self, horas, dormir=False):
        if horas >= AJ("horas_min"):
            self.p.auxilios_pasar_horas()                        # la ambulancia y los bomberos que iban a venir ya se fueron
        modo = self.p.cfg["calle_ausencia"]
        if modo in ("acecho", "retirar") and horas >= AJ("horas_min"):
            self.retirar(acechar=modo == "acecho")

    def retirar(self, acechar=True):
        """Los que te atacaban se van, las patrullas que acudían también, y queda uno acechando si te buscaban."""
        p = self.p
        idos = [q for q in p.personas if se_retira(q)]
        for v in list(p.vehiculos):
            if v is p.j.veh:
                continue
            if v.ia == "enemigos":                                # los que venían a por ti, aún dentro
                dentro = [q for q in getattr(v, "pasajeros", []) if not q.muerto]
                if all(se_retira(q) for q in dentro):
                    idos += dentro
                    p.quitar_vehiculo(v)
            elif v.ia == "policia" and (getattr(v, "auxilio", None) or (v.desplegado and not p.j.estrellas)):
                for q in [q for q in p.personas if q.tipo == "policia" and getattr(q, "coche", None) is v]:
                    p.personas.remove(q)
                    if p.objetivo is q:
                        p.objetivo = None
                p.quitar_vehiculo(v)                             # la pelea ya no está: si vuelve a hacer falta, vendrá otra
            elif v.ia == "policia" and v.sirena is not None and not p.j.estrellas:
                v.sirena.parar()
                v.sirena = None
        for q in idos:
            if q in p.personas:
                p.personas.remove(q)
            if p.objetivo is q:
                p.objetivo = None
        buscan = [q for q in idos if q.tag in TE_BUSCAN]
        if buscan and acechar:
            self._acechar(max(buscan, key=lambda q: TE_BUSCAN.index(q.tag)))
        return idos

    def _acechar(self, q):
        """Se queda uno a unos metros de la puerta, listo para seguir: te da un momento al salir antes de atacar."""
        p = self.p
        x, y = p.pos()
        a0, d = random.uniform(0, 2 * math.pi), AJ.entre("acecho_min", "acecho_max")
        puntos = [p.mundo.punto_libre(x + d * math.cos(a0 + k * math.pi / 4), y + d * math.sin(a0 + k * math.pi / 4)) for k in range(8)]
        q.x, q.y = min(puntos, key=lambda xy: abs(math.dist(xy, (x, y)) - d))      # en la acera, a esos metros de la puerta
        q.hostil, q.estado, q.activo = True, "ataca", True
        q.t_disparo = max(q.t_disparo, AJ("acecho_espera"))
        p.personas.append(q)
        self.acecha = q

    def _al_tiempo(self, minutos, dt):
        q = self.acecha
        if q is None:
            return
        self.acecha = None
        if q.muerto or q not in self.p.personas:
            return
        self.p.son("grito", xy=(q.x, q.y), vol=0.7, tono=q.tono)
        self.p.decir(AJ.frase("frases_acecha", nombre=q.nombre), True)


def opciones(lista_p):
    """La opción, en La calle: gente, policía y bandas (menus_opciones.py)."""
    return [lista_p("calle_ausencia", tr("Al pasar horas dentro, la calle sigue"),
                    {"acecho": tr("sí, y quien te buscaba te espera fuera"), "retirar": tr("sí, y nadie te espera"),
                     "no": tr("no, la calle sigue como la dejaste"), "seguir": tr("Los enemigos entran detrás de ti")},
                    tr("Qué pasa en la calle mientras duermes, esperas o pasas un buen rato dentro de una casa, una oficina o cualquier sala. Con «sí, y quien te buscaba "
                       "te espera fuera», que es lo de serie, se van los que te estaban atacando y las patrullas que acudían a la pelea, pero si alguien venía a por ti "
                       "de verdad (una represalia, un rival o el familiar de alguien a quien heriste) se queda junto a la puerta: al salir le oyes gritar y te da un "
                       "momento antes de atacar. Con «sí, y nadie te espera», se van todos. Con no, al salir todo sigue donde estaba. La policía que te busca, tu gente, "
                       "tu perro y los enemigos de una misión, una guerra o un golpe no se van nunca. Cámbialo con las flechas izquierda y derecha.") + " " +
                    tr("Con «Los enemigos entran detrás de ti», los enemigos y policías cercanos que te persiguen pueden seguirte por las puertas, incluso al volver a prisión, "
                       "y por las salidas que conectan los mapas. Observar a distancia no revela dónde estás.") + " " +
                    tr("Con cualquier opción, los peatones pueden entrar y salir por su cuenta. Con Vida realista, los adultos disponibles también pueden trabajar por turnos."))]
