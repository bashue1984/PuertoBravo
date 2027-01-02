"""El ambiente de dentro de cada clase de sitio (issue 342): la estación, la comisaría, la armería, el bar...

Al entrar en un local suena un fondo suyo mientras estás dentro. Cuál, lo dice la sección «ambientes_interior» de
acustica.json: cada entrada trae un sonido y a qué sitios se les pone, por su identificador («lugares»), por su tipo
(«tipos») o por la señal que se oye desde la calle («senales», para los negocios, que son de un mismo tipo y por dentro
no se parecen). «desde» y «hasta» son años: en una localidad de 1929 no pita la caja de la tienda. Un lugar puede pedir el
suyo con «sonido_dentro», y ese manda sobre todos.

Las iglesias, el estadio, la universidad, la biblioteca, los museos y el cementerio tienen su sonido desde antes (vida.py)
y siguen con él. Un sitio que no sale en la tabla suena dentro como siempre: con su propia señal.

La estación de tren, la de autobuses y el aeropuerto se abren sin pasar por ninguna puerta (menus_lugar.py): su vestíbulo
suena mientras tienes su menú delante.

La opción «Ambiente dentro de los sitios» tiene grados: suave, normal, fuerte, como antes (la señal del sitio) y no. Los
volúmenes, en acustica.json, sección ajuste_ambientes_interior. El sonido va con el volumen del ambiente."""
from .ajustes import Ajustes
from .i18n import tr
from .subsistemas import Subsistema, registrar

AJ = Ajustes("ajuste_ambientes_interior", {"suave": 50, "normal": 100, "fuerte": 170}, {"vestibulos": ["tren", "estacion", "aeropuerto"]})
ANTES, NO = "antes", "no"
VOLUMEN = 0.45                  # el de una entrada que no dice el suyo
_TABLA = []


def _textos(v):
    return tuple(str(x).strip() for x in v if str(x).strip()) if isinstance(v, list) else ()


def _anio(v):
    try:
        return int(v or 0)
    except (TypeError, ValueError):
        return 0


def configurar(d):
    """Pone la tabla con lo que traen los datos y los mods (mundo.configurar_modulos)."""
    _TABLA.clear()
    for x in d.get("ambientes_interior") or []:
        if not isinstance(x, dict) or not str(x.get("sonido") or "").strip():
            continue
        try:
            vol = max(0.0, min(2.0, float(x.get("volumen", VOLUMEN * 100)) / 100.0))
        except (TypeError, ValueError):
            vol = VOLUMEN
        _TABLA.append({"sonido": str(x["sonido"]).strip(), "volumen": vol, "entorno": str(x.get("entorno") or "").strip(), "desde": _anio(x.get("desde")),
                       "hasta": _anio(x.get("hasta")), "lugares": _textos(x.get("lugares")), "tipos": _textos(x.get("tipos")), "senales": _textos(x.get("senales"))})


def de_lugar(l, epoca=None):
    """La entrada que le toca a un lugar, o None. Lo más concreto manda: el propio lugar, su tipo y, lo último, su señal;
    y entre dos iguales, la última, que así un mod se pone encima."""
    vale = [x for x in _TABLA if (not x["desde"] or not epoca or epoca >= x["desde"]) and (not x["hasta"] or (epoca or 9999) <= x["hasta"])]
    for clave, valor in (("lugares", l.id), ("tipos", l.tipo), ("senales", l.sonido)):
        for x in reversed(vale):
            if valor in x[clave]:
                return x
    return None


def opciones(lista_p):
    return [lista_p("ambiente_interiores", tr("Ambiente dentro de los sitios"),
                    {"normal": tr("normal"), "suave": tr("suave"), "fuerte": tr("fuerte"), "antes": tr("la señal del sitio, como antes"), "no": tr("sin ambiente")},
                    tr("Al entrar en un sitio suena su propio ambiente mientras estás dentro: la cafetera y los vasos del bar, los teléfonos de la comisaría, los cerrojos de la armería, "
                       "los avisos de la estación. Con suave suena más bajo, por si te tapa al lector, y con fuerte, más alto. Con como antes, dentro sigue sonando la misma señal que se oye desde la calle, "
                       "y en las estaciones y el aeropuerto, nada. Con sin ambiente, dentro no suena ningún fondo. No cambia las iglesias, el estadio, la universidad, la biblioteca ni los museos, que ya tenían el suyo. "
                       "Va además con el volumen del ambiente."))]


@registrar
class AmbienteInteriores(Subsistema):
    nombre = "ambiente_interiores"

    def sala(self, l, con_suyo=False):
        """(sonido, volumen, entorno) del ambiente de dentro de un lugar, o None si suena como siempre. `con_suyo`: el sitio
        ya tiene su sonido de dentro (una iglesia, un museo), y solo lo cambia uno pedido para ese lugar."""
        modo = self.p.cfg["ambiente_interiores"]
        if modo == ANTES:
            return None
        propio = str(l.get("sonido_dentro") or "").strip()
        if con_suyo and not propio:
            return None
        if modo == NO:
            return None if con_suyo else (l.sonido, 0.0, "")      # el canal hace falta: por él sabe el juego que estás dentro
        x = {"sonido": propio, "volumen": VOLUMEN, "entorno": ""} if propio else de_lugar(l, getattr(self.p.mundo, "epoca", None))
        if x is None or x["sonido"] not in self.p.mez.sonidos:
            return None
        return x["sonido"], x["volumen"] * AJ(modo if modo in ("suave", "fuerte") else "normal") / 100.0, x["entorno"]

    def poner(self, sala):
        """Hace sonar el ambiente y devuelve su canal. Un pack largo lo trae sin cargar: se lee ahora, que tarda un instante."""
        sonido, vol, _ = sala
        mez = self.p.mez
        mez.pedir_ya(sonido)
        canal = mez.sonar(sonido, bucle=True, cat="interfaz", vol=vol)
        canal.grupo = "ambiente"                                 # con el volumen del ambiente, y baja mientras habla la voz
        return canal

    def vestibulo(self, l):
        """Acabas de abrir el menú de una estación o del aeropuerto: su vestíbulo, si tiene ambiente."""
        if l.tipo in AJ.lista("vestibulos") and self.p.interior is None and self.p.cfg["ambiente_interiores"] != NO and self.sala(l):
            self.p.entrar_interior(l)
