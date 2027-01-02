"""El fuego que se extiende a lo que tiene al lado (opción «fuego_extiende»: no, poco, normal o mucho).

Los fuegos son los de la calle (vehiculos_calle.py), con sus bomberos y su manguera: aquí solo se decide a qué saltan.

- Lo que arde: un vehículo parado que está pegado, la fachada de al lado o la basura y los toldos de la calle. Nunca salta a
  la nada, ni a un vehículo de una misión. La gente que está cerca huye, y a quien se queda le quema sin matarle.
- El límite: cada grado dice cuántos fuegos puede haber a la vez, cuántos saltos da desde el primero y cuántos en total en un
  mismo incendio. Un fuego que nace de otro dura menos que el primero, y con lluvia casi no se extiende.
- De dónde sale: de los restos de un vehículo, de un helicóptero que cae en llamas (calle.py), a veces de una explosión
  (trucos_mundo.explosion) y de un temblor (temblores.py).
- Cómo se apaga: los bomberos, la manguera de un camión, el extintor, que se vende en las armerías con la opción puesta, o
  solo, al cabo de un rato.
- Si alcanza una casa o un negocio tuyo, la fachada queda por arreglar, como cualquier otra avería (desgaste.py): gratis con
  el seguro de hogar.

Con el truco de los fuegos que se extienden puesto manda él (trucos_mundo._fuego). En un servidor en línea no hay. Los números
y las frases, en calle_cielo.json, sección fuego_vecino.
"""
import math
import random

from . import mundo, trucos_mundo
from .ajustes import Ajustes
from .i18n import tr
from .subsistemas import Subsistema, registrar

GRADOS = ("no", "poco", "normal", "mucho")
AJ = Ajustes("fuego_vecino", {
    "fuegos_poco": 2, "fuegos_normal": 4, "fuegos_mucho": 7,
    "saltos_poco": 1, "saltos_normal": 2, "saltos_mucho": 3,
    "total_poco": 3, "total_normal": 7, "total_mucho": 14,
    "cada_poco": 18, "cada_normal": 12, "cada_mucho": 8,
    "explosion_poco": 15, "explosion_normal": 35, "explosion_mucho": 60,
    "alcance": 6, "hijo_segundos": 40, "lluvia_frena": 3, "calle_pct": 35,
    "gente_metros": 12, "quema_metros": 2.5, "quema_gente": 4, "gente_suelo": 15, "aviso_metros": 90,
}, {
    "frases_vehiculo": [tr("El fuego alcanza {que}, {donde}. Va a reventar: apártate.")],
    "frases_fachada": [tr("El fuego sube por {que}, {donde}."), tr("Las llamas prenden {que}, {donde}.")],
    "frases_calle": [tr("El fuego salta a unos contenedores, {donde}."), tr("Arde un toldo, {donde}: el fuego se extiende.")],
    "frases_tuya": [tr("El fuego ha llegado a la fachada de {lugar}, que es tu propiedad. Habrá que arreglarla: con el seguro de hogar sale gratis.")],
    "frases_consejo": [tr("Aléjate del fuego: los bomberos lo apagan, y tú también puedes, con un extintor de la armería o la manguera de su camión.")],
    "averia": [tr("la fachada quemada")],
}, cero=("explosion_poco", "explosion_normal", "explosion_mucho", "calle_pct", "quema_gente", "gente_suelo"))


def opciones(lista_p):
    return [lista_p("fuego_extiende", tr("El fuego se extiende a lo que tiene al lado"),
                    {"no": tr("no"), "poco": tr("poco"), "normal": tr("normal"), "mucho": tr("mucho")},
                    tr("Cuando arde algo en la calle, como los restos de un coche o un helicóptero que cae en llamas, el fuego puede saltar al vehículo parado de al lado, a una fachada o a "
                       "unos contenedores. Se dice a qué salta y dónde está, y la gente huye. Los bomberos lo apagan, y tú también, con la manguera de su camión o con un extintor, que "
                       "con esta opción se vende en las armerías. Siempre tiene un límite: con poco da un solo salto; con normal, que es lo de serie, unos cuantos; con mucho, más y más deprisa. "
                       "Con lluvia casi no se extiende. Si llega a una casa o un negocio tuyo, la fachada queda por arreglar, gratis con el seguro de hogar. Con no, cada fuego se queda donde "
                       "está, como antes. En un servidor en línea no se extiende."))]


def grado(p):
    """El grado de la opción, o «no» donde no vale: en un servidor, en el mar o en un recinto."""
    if getattr(p, "en_servidor", False) or getattr(p.mundo, "tipo", "") in ("mar", "recinto"):
        return "no"
    g = p.cfg["fuego_extiende"]
    return g if g in GRADOS else "no"


def donde_txt(p, x, y):
    """A cuánto está y hacia dónde: «a doce metros, a tu derecha»."""
    d = math.hypot(x - p.pos()[0], y - p.pos()[1])
    return tr("aquí mismo") if d < 1.5 else f"{mundo.metros(d)}, {p.direccion_txt(x, y)}"


@registrar
class FuegoVecino(Subsistema):
    nombre = "fuego_vecino"

    def __init__(self, p):
        super().__init__(p)
        self.total = 0                           # los saltos que ha dado el incendio de ahora
        self.t = 0.0
        self.aconsejado = False

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)

    def activo(self):
        return grado(self.p) != "no"

    # ------------------------------------------------------------------ de dónde sale
    def prender(self, x, y, nombre, *, responsable=False, autor=None):
        """Algo empieza a arder en (x, y), si la opción está puesta."""
        return trucos_mundo.prender(self.p, x, y, nombre, responsable=responsable, autor=autor) if self.activo() else None

    def explosion(self, x, y, azar=random, *, responsable=False, autor=None):
        """Una explosión: a veces deja un fuego."""
        g = grado(self.p)
        if g != "no" and azar.random() * 100 < AJ("explosion_" + g):
            return self.prender(x, y, tr("el fuego de una explosión"), responsable=responsable, autor=autor)
        return None

    # ------------------------------------------------------------------ el paso
    def _al_tiempo(self, minutos=0, dt=0.0, **_):
        fuegos = getattr(self.p, "vc_fuegos", None)
        if not fuegos:
            self.total, self.aconsejado = 0, False
            return
        self.t += dt
        if self.t < 0.5:
            return
        paso, self.t = self.t, 0.0
        g = grado(self.p)
        if g == "no" or self.p.truco("fuego_propagable"):
            return
        for f in list(fuegos):
            if f not in fuegos:
                continue
            self._conocer(f, fuegos)
            self._gente(f, paso)
            f["t_salta"] = f.get("t_salta", AJ("cada_" + g) * random.uniform(0.7, 1.3)) - paso / (AJ("lluvia_frena") if self.p.lluvia else 1.0)
            if f["t_salta"] <= 0:
                f["t_salta"] = AJ("cada_" + g) * random.uniform(0.7, 1.3)
                self.saltar(f, g)

    def _conocer(self, f, fuegos):
        """Un fuego nuevo que nace junto a otro (los restos de un coche que ha alcanzado) cuenta como un salto más de aquel."""
        if "salto" in f:
            return
        cerca = [o["salto"] for o in fuegos if o is not f and "salto" in o and math.hypot(o["x"] - f["x"], o["y"] - f["y"]) <= 2 * AJ("alcance")]
        f["salto"] = min(cerca) + 1 if cerca else 0

    def _gente(self, f, paso):
        for q in self.p.personas:
            if q.muerto or q.tipo != "civil":
                continue
            d = math.hypot(q.x - f["x"], q.y - f["y"])
            if d > AJ("gente_metros"):
                continue
            self.p.asustar(q, 10)
            if d <= AJ("quema_metros") and q.salud > AJ("gente_suelo"):
                q.salud = max(AJ("gente_suelo"), q.salud - AJ("quema_gente") * paso)

    # ------------------------------------------------------------------ a qué salta
    def saltar(self, f, g=None, azar=random):
        """Un salto del fuego a lo que tiene al lado. Devuelve «vehiculo», «fachada», «calle» o «» si no salta."""
        p = self.p
        g = g or grado(p)
        if g == "no" or len(p.vc_fuegos) >= AJ("fuegos_" + g) or f.get("salto", 0) >= AJ("saltos_" + g) or self.total >= AJ("total_" + g):
            return ""
        v = self._vehiculo(f)
        if v is not None:
            self.total += 1
            p.danar_vehiculo(v, v.salud + 1, responsable=f.get("rn_jugador", False), autor=f.get("rn_autor"))
            self._contar("frases_vehiculo", v.x, v.y, que=v.nombre.lower())
            return "vehiculo"
        pared = self._pared(f, azar)
        if pared is not None:
            l = self._lugar(*pared)
            if self._nace(f, pared, tr("la fachada de {lugar}").format(lugar=l.nombre) if l is not None else tr("una fachada")):
                self._contar("frases_fachada", *pared, que=tr("la fachada de {lugar}").format(lugar=l.nombre) if l is not None else tr("la fachada de al lado"))
                self._tuya(l)
                return "fachada"
        elif azar.random() * 100 < AJ("calle_pct"):
            sitio = self._calle(f, azar)
            if sitio is not None and self._nace(f, sitio, tr("unos contenedores")):
                self._contar("frases_calle", *sitio)
                return "calle"
        return ""

    def _nace(self, f, sitio, nombre):
        antes = len(self.p.vc_fuegos)
        nuevo = trucos_mundo.prender(self.p, sitio[0], sitio[1], nombre,
                                     responsable=f.get("rn_jugador", False), autor=f.get("rn_autor"))
        if nuevo is None or len(self.p.vc_fuegos) == antes:
            return False
        nuevo.update(salto=f.get("salto", 0) + 1, t=min(float(nuevo["t"]), AJ("hijo_segundos")))
        self.total += 1
        return True

    def _vehiculo(self, f):
        p = self.p
        lista = [v for v in p.vehiculos if v is not p.j.veh and not v.muerto and v.ardiendo < 0 and not v.ocupado and not v.tag and abs(v.vel) < 0.5
                 and not v.modelo.get("vuela") and not v.modelo.get("barco") and v.dist(f["x"], f["y"]) <= AJ("alcance")]
        return min(lista, key=lambda v: v.dist(f["x"], f["y"])) if lista else None

    def _libre(self, x, y):
        return all(math.hypot(o["x"] - x, o["y"] - y) >= 3 for o in self.p.vc_fuegos)

    def _alrededor(self, f, azar):
        inicio = azar.uniform(0, 2 * math.pi)
        for radio in (0.6, 1.0):
            for k in range(8):
                a = inicio + k * math.pi / 4
                yield f["x"] + math.sin(a) * AJ("alcance") * radio, f["y"] + math.cos(a) * AJ("alcance") * radio

    def _pared(self, f, azar):
        return next(((x, y) for x, y in self._alrededor(f, azar) if self.p.mundo.superficie(x, y) == "pared" and self._libre(x, y)), None)

    def _calle(self, f, azar):
        return next(((x, y) for x, y in self._alrededor(f, azar) if self.p.mundo.superficie(x, y) == "acera" and self._libre(x, y)), None)

    def _lugar(self, x, y):
        """El sitio cuya fachada es: el más cercano a menos de quince metros."""
        cerca = [(math.hypot(l.x - x, l.y - y), l.id, l) for l in self.p.mundo.lugares.values() if l.tipo != "salida" and math.hypot(l.x - x, l.y - y) <= 15]
        return min(cerca)[2] if cerca else None

    def _tuya(self, l):
        p = self.p
        if l is None or l.id not in p.j.propiedades or l.tipo not in ("casa", "negocio") or p.sis.desgaste.averia_de(l.id):
            return
        p.j.desgaste.locales[l.id] = AJ.frase("averia")
        p.decir(AJ.frase("frases_tuya", lugar=l.nombre))

    # ------------------------------------------------------------------ lo que se dice
    def _contar(self, clave, x, y, **kw):
        p = self.p
        p.son("fuego_propaga", xy=(x, y), ref=8, maxd=120)
        px, py = p.pos()
        if math.hypot(x - px, y - py) > AJ("aviso_metros"):
            return
        t = AJ.frase(clave, donde=donde_txt(p, x, y), **kw)
        p.sis.avisos_voz.entorno(t, x, y, breve=tr("El fuego se extiende."))
        if not self.aconsejado:
            self.aconsejado = True
            p.decir(AJ.frase("frases_consejo"), prioridad="secundario")
        if self.total >= 2:
            p.pe_apuntar("incendio_calle", que=p.mundo.barrio(x, y)["nombre"])
