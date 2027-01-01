"""Dormir en la calle (1.8.3, foro). Opcional: Opciones, Vida, reputación y consecuencias, «Dormir en la calle», con el
riesgo y dónde se puede como subopciones.

Cuando no tienes casa o no llegas a ella, en el móvil, «Dormir aquí»: echas una cabezada de un par de horas o pasas la
noche donde estés. El sitio sale de lo que tienes cerca (los sitios de los datos): el asiento de atrás de tu coche, el
cajero de un banco, un portal, los escalones de una iglesia, la arena de la playa o un banco de la calle. Cada sitio
abriga y deja descansar a su manera.

Al despertar, según el barrio (los de una banda, más), la hora, el tiempo, el sitio y la opción de riesgo, puede pasar:
- que te vacíen los bolsillos mientras duermes (parte del dinero que llevas encima);
- que te despierte la policía: una multa o que te mande circular (y no descansas); si te buscan, te reconocen;
- que la lluvia o el frío del invierno te bajen la salud y el ánimo, si el sitio no abriga;
- o algo amable: alguien te deja una manta y un café.
Y nunca descansas como en una cama: el sueño de la vida realista se recupera solo en parte.

Los números, las frases y los sitios están en data/datos/social_foro.json (secciones dormir_calle y sitios_dormir). En un
servidor en línea no se puede (el reloj es de todos), ni en una localidad de otra época.
"""
import math
import random

from . import afecto_cotidiano as AC, hacienda_local as HL
from . import contenido, policia_personal
from .ajustes import Ajustes
from .i18n import tr

AJ = Ajustes("dormir_calle", {
    "horas_cabezada": 2, "horas_noche": 7, "riesgo_bajo": 0.5, "riesgo_alto": 1.8,
    "robo_pct": 14, "policia_pct": 12, "amable_pct": 12, "noche_factor": 1.3, "banda_factor": 1.5, "busqueda_policia": 100,
    "robo_min_pct": 30, "robo_max_pct": 80, "multa": 90, "multa_pct": 50,
    "descanso": 0.7, "descanso_lluvia": 0.5, "descanso_frio": 0.7,
    "lluvia_salud": 8, "lluvia_animo": 6, "frio_salud": 6, "frio_animo": 4, "animo_dormir": 3, "salud_dormir": 15, "manta_alivio": 0.5,
}, {
    "estaciones_frias": ["invierno"],
    "barrios_peligrosos": [],
    "barrios_tranquilos": [],
    "frases_acostarse": [tr("Te acomodas como puedes en {sitio}. Cierras los ojos y escuchas la ciudad.")],
    "frases_despertar": [tr("Te despiertas en {sitio} a las {hora}, con el cuerpo dolorido. {descanso}")],
    "frases_robo": [tr("Al despertar te falta algo: alguien te ha vaciado los bolsillos mientras dormías. Te han quitado {euros} euros.")],
    "frases_policia_multa": [tr("Una linterna en la cara. Dos agentes te piden la documentación: aquí no se puede dormir. Te ponen una multa de {euros} euros.")],
    "frases_policia_circular": [tr("Unos golpecitos con la porra: «Aquí no se puede dormir. Venga, circule.» Te levantas a las {hora}, sin haber descansado del todo.")],
    "frases_policia_buscado": [tr("Te despierta una patrulla. Te miran, miran la tableta y te reconocen.")],
    "frases_lluvia": [tr("La lluvia te cala hasta los huesos. Te levantas tiritando.")],
    "frases_frio": [tr("El frío de la madrugada se te mete dentro. Apenas has pegado ojo.")],
    "frases_amable": [tr("Al despertar tienes una manta por encima y un café caliente a tu lado. Alguien ha pasado por aquí y se ha acordado de ti.")],
    "descansos": [tr("Has dormido fatal."), tr("Has dormido regular."), tr("No has dormido mal, para ser la calle.")],
}, cero=("robo_pct", "policia_pct", "amable_pct", "lluvia_salud", "lluvia_animo", "frio_salud", "frio_animo", "animo_dormir", "salud_dormir",
         "multa", "multa_pct", "manta_alivio", "robo_min_pct"))

SITIOS_SERIE = [
    {"id": "coche", "nombre": tr("el asiento de atrás de tu coche"), "coche": True, "riesgo": 0.5, "abrigo": 0.9, "descanso": 0.85},
    {"id": "cajero", "nombre": tr("el cajero de {lugar}"), "tipos_lugar": ["banco"], "metros": 25, "riesgo": 1.1, "abrigo": 0.7, "descanso": 0.6},
    {"id": "portal", "nombre": tr("un portal junto a {lugar}"), "tipos_lugar": ["casa", "tienda"], "metros": 20, "riesgo": 0.9, "abrigo": 0.6, "descanso": 0.65},
    {"id": "banco_calle", "nombre": tr("un banco de la calle"), "defecto": True, "riesgo": 1.0, "abrigo": 0.1, "descanso": 0.6},
]
SITIOS = []


def _num(v, serie):
    try:
        return float(v)
    except (TypeError, ValueError):
        return serie


def configurar(datos):
    lista = []
    for x in datos.get("sitios_dormir") or []:
        if not isinstance(x, dict) or not x.get("id") or not x.get("nombre"):
            continue
        lista.append({"id": str(x["id"]), "nombre": str(x["nombre"]), "coche": bool(x.get("coche")), "defecto": bool(x.get("defecto")),
                      "tipos_lugar": [str(t) for t in x.get("tipos_lugar") or [] if str(t).strip()], "barrios": [str(t) for t in x.get("barrios") or [] if str(t).strip()],
                      "metros": max(1.0, _num(x.get("metros"), 20)), "riesgo": max(0.0, _num(x.get("riesgo"), 1.0)),
                      "abrigo": max(0.0, min(1.0, _num(x.get("abrigo"), 0.0))), "descanso": max(0.05, min(1.0, _num(x.get("descanso"), 0.6)))})
    if not any(s["defecto"] for s in lista):
        lista += [dict({"tipos_lugar": [], "barrios": [], "metros": 20.0, "coche": False}, **s) for s in SITIOS_SERIE if s.get("defecto")]
    SITIOS[:] = lista or [dict({"tipos_lugar": [], "barrios": [], "metros": 20.0, "coche": False, "defecto": False}, **s) for s in SITIOS_SERIE]


def activo(p):
    from .mudanza import en_otra_epoca
    return bool(p.cfg["dormir_calle"]) and contenido.permite(p, "dormir_calle") and not en_otra_epoca(p)


def en_vuelo(p):
    if (p.en_servidor or p.online_activo() or p.es_anfitrion() or p.transicion or p.caida or p.interior
            or getattr(p, "_combate_interior", None) or p.j.salud <= 0 or not p.en_el_aire()
            or p.sis.posesion.vista_remota()):
        return False
    fase = getattr(p.j.veh, "fase", "") if p.j.veh else (getattr(p, "_movilidad_personal", None) or {}).get("fase")
    return fase == "vuelo"


def _riesgo_opcion(p):
    return {"bajo": AJ("riesgo_bajo"), "alto": AJ("riesgo_alto")}.get(p.cfg["dormir_calle_riesgo"], 1.0)


def hora_txt(p):
    m = int(p.reloj) % 1440
    return "%d:%02d" % (m // 60, m % 60)


class DormirCalle:
    """Mixin de Partida."""

    def dc_sitio(self):
        """(ficha del sitio, nombre con el lugar puesto) donde dormirías ahora, o (None, por qué no)."""
        if en_vuelo(self) and not (self.mision or self.trabajo):
            nombre = self.j.veh.nombre if self.j.veh else tr("En vuelo")
            return dict(riesgo=0.0, descanso=1.0, abrigo=1.0, vuelo=True, coche=bool(self.j.veh), nombre=nombre, id="vuelo"), nombre
        if self.en_el_aire() or self.caida:
            return None, tr("Aquí no se puede dormir.")
        if not activo(self):
            return None, tr("Dormir en la calle está desactivado en Opciones.")
        if self.mision or self.trabajo:
            return None, tr("Ahora no: estás en mitad de algo.")
        if self.mundo.tipo in ("mar", "recinto"):
            return None, tr("Aquí no se puede dormir.")
        if getattr(self, "interior", None) is not None:
            return None, tr("Aquí dentro no te dejan dormir. Sal a la calle.")
        donde = self.cfg["dormir_calle_donde"]
        v = self.j.veh
        if v is not None:
            if donde == "calle":
                return None, tr("Con la opción de dónde dormir en solo en la calle, en el coche no. Bájate.")
            if not self.es_mio(v) and not getattr(v, "traido", False) and not getattr(v, "propio", False):
                return None, tr("Este vehículo no es tuyo: aquí no te quedas a dormir.")
            if abs(getattr(v, "vel", 0.0)) > 0.5 or v.modelo.get("barco") or v.modelo.get("vuela") or v.modelo.get("dos_ruedas") or v.modelo.get("masa") in ("moto", "bici"):
                return None, tr("Para dormir en el vehículo tiene que ser un coche, y estar parado.")
            s = next((x for x in SITIOS if x["coche"]), None)
            if s is None:
                return None, tr("En el coche no se puede dormir.")
            return s, s["nombre"]
        if donde == "coche":
            return None, tr("Con la opción de dónde dormir en solo en tu coche, súbete a un coche tuyo y páralo.")
        x, y = self.pos()
        try:
            barrio = self.mundo.barrio(x, y).get("id")
        except Exception:
            barrio = None
        for s in SITIOS:
            if s["coche"]:
                continue
            if s["barrios"] and barrio in s["barrios"]:
                return s, s["nombre"]
            if s["tipos_lugar"]:
                cerca = [l for l in self.mundo.lugares.values() if l.tipo in s["tipos_lugar"] and math.hypot(l.x - x, l.y - y) <= s["metros"]]
                if cerca:
                    l = min(cerca, key=lambda q: math.hypot(q.x - x, q.y - y))
                    return s, s["nombre"].replace("{lugar}", l.nombre)
        s = next((x for x in SITIOS if x["defecto"]), SITIOS[-1] if SITIOS else None)
        if s is None:
            return None, tr("Aquí no hay dónde echarse.")
        return s, s["nombre"].replace("{lugar}", "")

    def dc_riesgo(self, s):
        """Lo que multiplica la probabilidad de que pase algo malo: el sitio, el barrio, la hora y la opción."""
        f = s["riesgo"] * _riesgo_opcion(self)
        try:
            b = self.mundo.barrio(*self.pos())
        except Exception:
            b = {}
        if b.get("banda") or b.get("id") in AJ.lista("barrios_peligrosos"):
            f *= AJ("banda_factor")
        if b.get("id") in AJ.lista("barrios_tranquilos"):
            f /= max(0.1, AJ("banda_factor"))
        if self.es_noche():
            f *= AJ("noche_factor")
        return f

    def dc_frio(self):
        try:
            from . import ocio
            return ocio.estacion(self)[0] in AJ.lista("estaciones_frias")
        except Exception:
            return False

    def dc_dormir(self, noche=True):
        """Duermes donde estás. Devuelve el texto de lo que ha pasado (o el motivo por el que no)."""
        s, nombre = self.dc_sitio()
        if s is None:
            self.app.son("error")
            return nombre
        j = self.j
        horas = AJ("horas_noche") if noche else AJ("horas_cabezada")
        self.son("calle_acostarse", cat="interfaz")
        partes = [AJ.frase("frases_acostarse", sitio=nombre)]
        riesgo = self.dc_riesgo(s)
        lluvia = bool(getattr(self, "lluvia", False)) and random.random() >= s["abrigo"]
        frio = self.dc_frio() and random.random() >= s["abrigo"]
        manta = not s.get("vuelo") and random.random() * 100 < AJ("amable_pct")
        policia = not s.get("vuelo") and ((j.estrellas > 0 and random.random() * 100 < AJ("busqueda_policia"))
                                          or random.random() * 100 < AJ("policia_pct") * riesgo)
        if policia and not self._agentes_cerca() and any(policia_personal.leal(self, q) and not q.muerto
                                                        and q.dist(*self.pos()) < 70 for q in self.personas):
            policia = False
        robo = not policia and random.random() * 100 < AJ("robo_pct") * riesgo and j.dinero > 0
        descanso = s["descanso"] * AJ("descanso")
        if lluvia:
            descanso *= AJ("descanso_lluvia")
        if frio:
            descanso *= AJ("descanso_frio")
        if policia and j.estrellas == 0 and random.random() * 100 >= AJ("multa_pct"):
            horas_reales = max(0.5, horas * random.uniform(0.3, 0.6))      # te mandan circular: no acabas de dormir
            descanso *= 0.5
        else:
            horas_reales = horas
        if horas_reales == horas:
            AC.descansar(self, horas_reales)
        else:
            self.pasar_horas(horas_reales, dormir=True)
        if self.vida_realista():                                 # en la calle no se descansa como en una cama
            j.sueno = min(100.0, j.sueno + horas_reales * 60 * 100.0 / (7 * 60) * (1.0 - max(0.0, min(1.0, descanso))))
        j.salud = min(j.salud_max, j.salud + AJ("salud_dormir") * descanso)
        if AJ("animo_dormir"):
            j.animo = max(0.0, min(100.0, j.animo - AJ("animo_dormir")))
        j.stats["noches_calle"] = j.stats.get("noches_calle", 0) + 1
        k = 0 if descanso < 0.35 else 1 if descanso < 0.6 else 2
        lista = AJ.lista("descansos") or [""]
        partes.append(AJ.frase("frases_despertar", sitio=nombre, hora=hora_txt(self), descanso=lista[min(k, len(lista) - 1)]))
        alivio = AJ("manta_alivio") if manta else 1.0
        if lluvia:
            self.son("calle_frio", cat="interfaz")
            j.salud = max(1.0, j.salud - AJ("lluvia_salud") * alivio)
            j.animo = max(0.0, j.animo - AJ("lluvia_animo") * alivio)
            partes.append(AJ.frase("frases_lluvia"))
        elif frio:
            self.son("calle_frio", cat="interfaz")
            j.salud = max(1.0, j.salud - AJ("frio_salud") * alivio)
            j.animo = max(0.0, j.animo - AJ("frio_animo") * alivio)
            partes.append(AJ.frase("frases_frio"))
        if policia:
            self.son("calle_policia", cat="interfaz")
            if j.estrellas > 0:
                partes.append(AJ.frase("frases_policia_buscado"))
                self.decir(" ".join(partes), True)
                self.detener()                                   # te detienen, como siempre (combate.py)
                return ""
            if horas_reales < horas:
                partes.append(AJ.frase("frases_policia_circular", hora=hora_txt(self)))
            else:
                euros = HL.multa(self, min(j.dinero, AJ.entero("multa")))
                j.dinero -= euros
                partes.append(AJ.frase("frases_policia_multa", euros=euros))
        elif robo:
            self.son("calle_robo", cat="interfaz")
            a, b = sorted((AJ("robo_min_pct"), AJ("robo_max_pct")))
            euros = max(1, int(j.dinero * random.uniform(a, b) / 100.0))
            j.dinero -= euros
            partes.append(AJ.frase("frases_robo", euros=euros))
            partes.append(__import__("juego.portatil", fromlist=["x"]).al_robo_calle(self))      # y el portátil, si lo llevas (portatil.py, 1.8.4)
        if manta:
            self.son("calle_manta", cat="interfaz")
            j.animo = max(0.0, min(100.0, j.animo + 4))
            partes.append(AJ.frase("frases_amable"))
        from .ajustes import quien_es
        return quien_es(" ".join(p for p in partes if p))
