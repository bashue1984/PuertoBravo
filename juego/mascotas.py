"""Las mascotas perdidas (1.8.3, issue 82). Opcional: Opciones, Vida, reputación y consecuencias, «Mascotas perdidas».

Algunas mañanas alguien pide ayuda en El Muelle, la red social del móvil: se le ha perdido el gato o el perro por un
barrio de la ciudad. En El Muelle, «Se busca», aceptas buscarlo: el GPS te lleva a donde lo vieron por última vez, y a
partir de ahí se le encuentra por el oído (maúlla o ladra de vez en cuando, en su sitio) o con el radar del Tabulador.
Con Intro, a su lado, lo coges; a veces se asusta y se escapa unos metros. Si llevas a tu perro, avisa cuando lo huele.
Luego se lo llevas a quien lo perdió, donde te espera, y te da la recompensa. Si tardas demasiado, lo encuentra por su
cuenta. Igual para protagonistas hombres y mujeres. En un servidor en línea no hay mascotas perdidas.

Todo el contenido (números, frases, dueños y mascotas) está en data/datos/vida_protagonista.json (secciones mascotas y
mascotas_perdidas), que un mod puede cambiar.
"""
from . import contenido
from .i18n import tr
import math
import random

from .ajustes import Ajustes

AJ = Ajustes("mascotas", {
    "aviso_prob": 30, "poco": 0.4, "a_menudo": 2.0, "radio": 70, "radio_min": 15, "horas": 30, "recompensa_min": 40,
    "recompensa_max": 150, "prestigio": 1, "animo": 8, "escapa_prob": 30, "escapa_max": 2, "escapa_min_m": 10,
    "escapa_max_m": 25, "olfato_metros": 45, "entrega_metros": 10,
}, {
    "duenos": ["Carmen", "Andrés", "Lola", "Paco", "Marisa", "Julio", "Nerea", "Óscar", "Consuelo", "Iker"],
    "frases_aviso": [tr("Se busca {mascota} perdid{o} por {barrio}. Responde a {nombre}. Hay recompensa: {euros} euros."),
                     tr("¿Alguien ha visto a {nombre}? Es {mascota} y se escapó ayer por {barrio}. Damos {euros} euros a quien l{o} traiga.")],
    "frases_aceptar": [tr("Le escribes a {dueno} que buscas a {nombre}. Te contesta enseguida: l{o} vieron por última vez cerca de {lugar}, en {barrio}. Te espera allí. Escucha bien: {suena}.")],
    "frases_cerca": [tr("Por aquí vieron a {nombre}. Escucha: {suena}. El Tabulador también l{o} encuentra.")],
    "frases_coger": [tr("Te agachas despacio, le hablas bajito y coges a {nombre}. Ya está a salvo."),
                     tr("{nombre} te mira, duda un momento y se deja coger. Ya l{o} tienes.")],
    "frases_escapa": [tr("{nombre} se asusta y sale corriendo. No ha ido lejos: escucha."),
                      tr("Casi l{o} tienes, pero {nombre} se escurre y se esconde un poco más allá.")],
    "frases_llevar": [tr("Llévale a {nombre} a {dueno}, que te espera en {lugar}.")],
    "frases_entregar": [tr("{dueno} abraza a {nombre} y casi llora. «Gracias, de verdad.» Te da {euros} euros de recompensa."),
                        tr("{nombre} reconoce a {dueno} y se le tira encima. {dueno} te da {euros} euros y no para de darte las gracias.")],
    "frases_tarde": [tr("{dueno} ha encontrado a {nombre} por su cuenta. Ya no hace falta buscarl{o}.")],
    "frases_perro": [tr("{perro} levanta el hocico y tira hacia un lado: huele a {nombre} cerca.")],
    "frases_dejar": [tr("Le escribes a {dueno} que no puedes seguir buscando a {nombre}. Te da las gracias igual.")],
}, cero=("prestigio", "animo", "escapa_prob", "escapa_max", "olfato_metros"))

# Las mascotas que se pueden perder: {"id", "especie" (gato o perro), "nombre", "desc" (con su artículo: «un gato
# atigrado»), "genero" (h o m, para {o}), "sonido" (el que suena en bucle donde está)}
MASCOTAS_SERIE = [
    {"id": "bigotes", "especie": "gato", "nombre": "Bigotes", "desc": tr("un gato atigrado"), "genero": "h", "sonido": "mascota_gato"},
    {"id": "luna_gata", "especie": "gato", "nombre": "Luna", "desc": tr("una gata negra con una mancha blanca"), "genero": "m", "sonido": "mascota_gato"},
    {"id": "rufo", "especie": "perro", "nombre": "Rufo", "desc": tr("un perro pequeño de pelo largo"), "genero": "h", "sonido": "mascota_perro"},
    {"id": "canela", "especie": "perro", "nombre": "Canela", "desc": tr("una perra marrón con collar rojo"), "genero": "m", "sonido": "mascota_perro"},
]
MASCOTAS = [dict(m) for m in MASCOTAS_SERIE]
ESPECIES = ("gato", "perro")


def configurar(datos):
    v = datos.get("mascotas_perdidas")
    lista = [m for m in v if isinstance(m, dict) and m.get("id") and m.get("nombre") and m.get("especie") in ESPECIES] if isinstance(v, list) else []
    MASCOTAS[:] = lista or [dict(m) for m in MASCOTAS_SERIE]


def activo(p):
    return p.cfg["mascotas_perdidas"] != "nunca" and contenido.permite(p, "mascotas") and p.cfg["red_social_movil"]


def huecos(t, m, **kw):
    """{nombre} y lo que cambia si es macho o hembra: {o} en español y portugués, {h:él|ella} en cualquier idioma."""
    from .familia import huecos as _huecos
    return _huecos(t, m, nombre=m.get("nombre", ""), **kw)


def suena_txt(m):
    return tr("maúlla de vez en cuando") if m.get("especie") == "gato" else tr("ladra y gime de vez en cuando")


class Mascotas:
    """Mixin de Partida."""

    def masc(self):
        d = self.j.mascotas
        if not isinstance(d, dict):
            d = self.j.mascotas = {}
        d.setdefault("aviso", None)          # {"m": la mascota, "dueno", "lugar", "barrio", "euros", "hasta", "dia"}
        d.setdefault("busca", False)         # la estás buscando
        d.setdefault("cogida", False)        # ya la llevas contigo
        d.setdefault("escapes", 0)
        d.setdefault("pos", None)            # [x, y] donde está ahora, en el mapa del lugar
        d.setdefault("olida", False)
        return d

    def masc_ahora(self):
        return self.dia * 1440 + self.reloj

    # ------------------------------------------------------------------ el aviso, cada mañana
    def dia_mascotas(self):
        """A medianoche: se acaba el aviso que ha caducado y, a veces, se pierde otra mascota."""
        if not activo(self):
            return
        d = self.masc()
        if d["aviso"] is not None and self.masc_ahora() > d["aviso"].get("hasta", 0):
            self._masc_caduca()
        if d["aviso"] is not None or not MASCOTAS:
            return
        prob = AJ("aviso_prob") * {"poco": AJ("poco"), "a_menudo": AJ("a_menudo")}.get(self.cfg["mascotas_perdidas"], 1.0)
        if random.random() * 100 >= prob:
            return
        lugares = [l for l in self.lugares.values() if l.mapa == self.mundo.id and not getattr(l, "interior", False)]
        if self.mundo.tipo == "mar" or not lugares:
            return
        l = random.choice(lugares)
        m = random.choice(MASCOTAS)
        euros = int(round(random.uniform(*sorted((AJ("recompensa_min"), AJ("recompensa_max"))))))
        d.update(aviso={"m": dict(m), "dueno": random.choice(AJ.lista("duenos")), "lugar": l.id, "mapa": l.mapa,
                        "barrio": self.mundo.barrio(l.x, l.y)["nombre"], "euros": euros,
                        "hasta": self.masc_ahora() + AJ("horas") * 60, "dia": self.dia},
                 busca=False, cogida=False, escapes=0, pos=None, olida=False)

    def masc_aviso_txt(self):
        """El texto de la publicación de El Muelle, o cadena vacía si hoy no se busca a nadie."""
        a = self.masc()["aviso"] if activo(self) else None
        if not a:
            return ""
        m = a["m"]
        return tr("{autor}: {texto}").format(autor=a["dueno"], texto=huecos(AJ.frase("frases_aviso", rng=random.Random(a["dia"])), m, mascota=m.get("desc", ""),
                                                                                      barrio=a["barrio"], euros=a["euros"]))

    def masc_opcion_txt(self):
        a = self.masc()["aviso"]
        m = a["m"]
        if self.masc()["cogida"]:
            return huecos(tr("Se busca: {nombre}. L{o} llevas tú: llévasel{o} a {dueno}"), m, dueno=a["dueno"])
        if self.masc()["busca"]:
            return huecos(tr("Se busca: {nombre}. L{o} estás buscando por {barrio}"), m, barrio=a["barrio"])
        return huecos(tr("Se busca: {nombre}, {mascota}, por {barrio}. Recompensa: {euros} euros"), m, mascota=m.get("desc", ""), barrio=a["barrio"], euros=a["euros"])

    # ------------------------------------------------------------------ buscarla
    def masc_lugar(self):
        a = self.masc()["aviso"]
        return self.lugares.get(a["lugar"]) if a else None

    def masc_aceptar(self):
        """Aceptas buscarla. Devuelve la frase."""
        d = self.masc()
        a, l = d["aviso"], self.masc_lugar()
        if not a or l is None:
            return tr("Ya no hace falta: esa publicación es antigua.")
        m = a["m"]
        d["busca"] = True
        if d["pos"] is None:
            x, y = self._masc_punto(l.x, l.y, AJ("radio_min"), AJ("radio"))
            d["pos"] = [x, y]
        self.gps_a_lugar(l, auto=True, callar=True)
        self.son("red_notificacion", cat="interfaz", vol=0.6)
        return huecos(AJ.frase("frases_aceptar"), m, dueno=a["dueno"], lugar=l.nombre, barrio=a["barrio"], suena=suena_txt(m))

    def masc_dejar(self):
        d = self.masc()
        a = d["aviso"]
        if not a:
            return ""
        t = huecos(AJ.frase("frases_dejar"), a["m"], dueno=a["dueno"])
        self._masc_quitar_objeto()
        d.update(aviso=None, busca=False, cogida=False, pos=None)
        self.cancelar_gps()
        return t

    def _masc_punto(self, x0, y0, rmin, rmax):
        for _ in range(20):
            ang = random.uniform(0, 2 * math.pi)
            r = random.uniform(rmin, max(rmin, rmax))
            x, y = x0 + r * math.cos(ang), y0 + r * math.sin(ang)
            try:
                x, y = self.mundo.punto_libre(x, y)
            except Exception:
                continue
            return x, y
        return x0, y0

    def _masc_objeto(self):
        return next((o for o in self.objetos if o.tipo == "mascota"), None)

    def _masc_quitar_objeto(self):
        o = self._masc_objeto()
        if o is not None:
            if o.canal:
                o.canal.parar()
            self.objetos.remove(o)

    def actualizar_mascotas(self, dt):
        """Pone la mascota en su sitio cuando estás en su localidad, el olfato de tu perro, la entrega y lo que caduca."""
        if not activo(self):
            return
        d = self.masc()
        a = d["aviso"]
        if not a or not d["busca"]:
            return
        if self.masc_ahora() > a.get("hasta", 0):
            self._masc_caduca()
            return
        if self.mundo.id != a.get("mapa"):
            return
        x, y = self.pos()
        m = a["m"]
        if d["cogida"]:
            l = self.masc_lugar()
            if l is not None and math.hypot(l.x - x, l.y - y) <= AJ("entrega_metros"):
                self._masc_entregar()
            return
        o = self._masc_objeto()
        if o is None and d["pos"]:
            from .entidades import Objeto
            o = Objeto("mascota", huecos(tr("{nombre}, {mascota}"), m, mascota=m.get("desc", "")), d["pos"][0], d["pos"][1],
                       m.get("sonido") if m.get("sonido") in self.mez.sonidos else ("mascota_gato" if m.get("especie") == "gato" else "mascota_perro"))
            o.no_auto = True
            self.objetos.append(o)
        if o is not None and not d["olida"] and AJ("olfato_metros") and o.dist(x, y) <= AJ("olfato_metros"):
            perro = self.perro() if hasattr(self, "perro") else None
            if perro is not None and not getattr(perro, "muerto", False):
                d["olida"] = True
                self.son("perro_olfatea", xy=(perro.x, perro.y))
                self.decir(huecos(AJ.frase("frases_perro"), m, perro=perro.nombre))

    def masc_coger(self, o):
        """Intro a su lado: la coges, o se escapa unos metros."""
        d = self.masc()
        a = d["aviso"]
        if not a:
            return
        m = a["m"]
        if d["escapes"] < AJ.entero("escapa_max") and random.random() * 100 < AJ("escapa_prob"):
            d["escapes"] += 1
            x, y = self._masc_punto(o.x, o.y, AJ("escapa_min_m"), AJ("escapa_max_m"))
            d["pos"] = [x, y]
            if o.canal:
                o.canal.parar()
                o.canal = None
            o.x, o.y = x, y
            if o not in self.objetos:
                self.objetos.append(o)
            self.son("mascota_huye", xy=(x, y))
            self.decir(huecos(AJ.frase("frases_escapa"), m), True)
            return
        if o in self.objetos:
            self.objetos.remove(o)
        d["cogida"], d["pos"] = True, None
        self.son("mascota_coger", cat="interfaz")
        l = self.masc_lugar()
        t = huecos(AJ.frase("frases_coger"), m)
        if l is not None:
            t += " " + huecos(AJ.frase("frases_llevar"), m, dueno=a["dueno"], lugar=l.nombre)
            self.gps_a_lugar(l, auto=True, callar=True)
        self.decir(t, True)

    def _masc_entregar(self):
        d = self.masc()
        a = d["aviso"]
        m = a["m"]
        euros = int(a["euros"])
        self.dar_dinero(euros)
        if AJ("prestigio") and hasattr(self, "cambiar_ciudadania"):
            self.cambiar_ciudadania(AJ("prestigio"))
        if AJ("animo"):
            self.cambiar_animo(AJ.entero("animo"))
        self.j.stats["mascotas"] = self.j.stats.get("mascotas", 0) + 1
        self.son("mascota_entregar", cat="interfaz")
        self.cancelar_gps()
        d.update(aviso=None, busca=False, cogida=False, pos=None, escapes=0, olida=False)
        self.decir(huecos(AJ.frase("frases_entregar"), m, dueno=a["dueno"], euros=euros), True)

    def _masc_caduca(self):
        d = self.masc()
        a = d["aviso"]
        if d["busca"] and a:
            self.decir(huecos(AJ.frase("frases_tarde"), a["m"], dueno=a["dueno"]))
            if d["cogida"] or self._masc_objeto() is not None:
                self.cancelar_gps()
        self._masc_quitar_objeto()
        d.update(aviso=None, busca=False, cogida=False, pos=None, escapes=0, olida=False)
