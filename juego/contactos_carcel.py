"""Tus contactos de la cárcel, fuera (1.8.3, foro). Opcional: Opciones, Vida, reputación y consecuencias, «Llamar a tus
contactos de la cárcel», con lo a menudo que te piden favores o te dan soplos como subopción. Depende de «El juicio y la
cárcel» (justicia.py).

Los presos que te dejaron su contacto (menus_justicia.py) ya te llamaban con encargos. Ahora, en el móvil, Vida, El
juicio y la cárcel, Tus contactos, también:
- les llamas para charlar: cada uno te cuenta su vida fuera (frases de sus datos, según su oficio y su historia, que
  cambian), una vez al día; a veces te pillan de mal humor y la confianza baja;
- quedas con ellos en una taberna o un bar: el GPS te lleva y, si llegas a tiempo, pasáis un rato (más confianza y
  ánimo); si no apareces, plantón;
- alguno te pide un favor (dinero prestado, que te devuelve con algo más... o no) o te da un soplo: una bolsa que nadie
  vigila en un sitio de la ciudad, si llegas antes que otros.
Si pasas muchos días sin dar señales, la confianza se enfría.

Los números y las frases están en data/datos/social_foro.json, sección contactos_carcel; lo que cuenta cada preso de su
vida fuera, en justicia.json (campo «fuera» de cada preso). En un servidor en línea no hay juicio ni cárcel.
"""
import math
import random

from .ajustes import Ajustes
from .i18n import tr
from .menus import Menu, Opcion
from . import justicia
from . import justicia as J, identidad_prision as IP, modo_banda

AJ = Ajustes("contactos_carcel", {
    "llamada_confianza": 3, "llamada_mal_pct": 15, "llamada_mal_confianza": 4,
    "quedar_confianza": 8, "quedar_animo": 4, "quedar_horas": 6, "quedar_metros": 14, "olvido_dias": 10, "olvido_confianza": 2,
    "favor_pct": 25, "favor_pocas": 0.4, "favor_a_menudo": 2.0, "soplo_pct": 25, "favor_min": 150, "favor_max": 600,
    "favor_confianza": 12, "favor_negar": 8, "favor_devuelve_pct": 70, "favor_interes_pct": 20, "favor_dias": 3,
    "soplo_min": 300, "soplo_max": 1200, "soplo_metros": 10, "soplo_horas": 12, "soplo_estrella_pct": 20,
}, {
    "tipos_quedar": ["taberna", "bar"],
    "frases_llamada": [tr("{apodo} contesta al tercer tono: «¿Qué pasa? Pensé que te habías olvidado de mí.»")],
    "frases_llamada_encargos": [tr("{apodo} baja la voz: «Hay movimiento en el puerto. Cuando haya algo para ti, te aviso.»")],
    "frases_llamada_banda": [tr("{apodo} te habla de su gente: «Aquí fuera se respira distinto. Pero los míos siguen siendo los míos.»")],
    "frases_llamada_mal": [tr("{apodo} está de mal humor: «Ahora no es buen momento.» Y cuelga.")],
    "frases_quedar": [tr("Quedas con {apodo} en {lugar}. «Allí estaré», te dice. Tienes unas horas.")],
    "frases_quedada": [tr("{apodo} te espera en una mesa del fondo. Pedís algo y habláis de los viejos tiempos en Monteferro.")],
    "frases_planton": [tr("{apodo} te escribe: «Te he estado esperando. Muy bonito.»")],
    "frases_favor": [tr("{apodo} se pone serio: «Necesito que me prestes {euros} euros. Te los devuelvo en unos días, palabra.»")],
    "frases_favor_si": [tr("{apodo} se guarda el dinero: «No se me olvida. Nunca se me olvida.»")],
    "frases_favor_no": [tr("{apodo} se encoge de hombros, pero se nota que le ha sentado mal: «Ya veo.»")],
    "frases_devuelve": [tr("{apodo} te devuelve lo que le prestaste, y algo más: {euros} euros. «Te dije que cumplo.»")],
    "frases_no_devuelve": [tr("Pasan los días y {apodo} no te devuelve el dinero. Ni contesta.")],
    "frases_soplo": [tr("{apodo} se acerca y te dice al oído: «Hay una bolsa que nadie vigila cerca de {lugar}. Date prisa, que no dura.»")],
    "frases_soplo_cobrar": [tr("Encuentras lo que dijo {apodo}: una bolsa con {euros} euros, bien escondida.")],
    "frases_soplo_tarde": [tr("Llegas tarde: alguien ya se ha llevado lo que te dijo {apodo}.")],
}, cero=("llamada_confianza", "llamada_mal_pct", "llamada_mal_confianza", "quedar_confianza", "quedar_animo", "olvido_confianza", "favor_pct", "soplo_pct",
         "favor_confianza", "favor_negar", "favor_devuelve_pct", "favor_interes_pct", "soplo_estrella_pct"))

FUERA = {}             # {preso: [frases de su vida fuera]}, del campo «fuera» de los presos de justicia.json


def configurar(datos):
    FUERA.clear()
    for d in datos.get("presos") or []:
        if isinstance(d, dict) and d.get("id") and isinstance(d.get("fuera"), list):
            FUERA[str(d["id"])] = [str(x) for x in d["fuera"] if str(x).strip()]


def activo(p):
    from .mudanza import en_otra_epoca
    return bool(p.cfg["contactos_carcel"]) and justicia.activo(p) and not en_otra_epoca(p)


def _g(x):
    return {"genero": x.get("genero", "h"), "nombre": x.get("apodo", "")}


def frase(k, x, **kw):
    from .familia import huecos
    return huecos(AJ.frase(k), _g(x), apodo=x["apodo"], **kw)


def _factor(p):
    return {"pocas": AJ("favor_pocas"), "a_menudo": AJ("favor_a_menudo"), "nunca": 0.0}.get(p.cfg["contactos_carcel_favores"], 1.0)


def ahora(p):
    return p.dia * 1440 + p.reloj


class ContactosCarcel:
    """Mixin de Partida."""

    def cc(self):
        d = self.sf().setdefault("carcel", {})
        d.setdefault("ultima", {})           # {preso: día en que hablasteis por última vez}
        d.setdefault("llamada", {})          # {preso: día de la última llamada tuya}
        d.setdefault("quedada", None)        # {"id", "lugar", "mapa", "hasta"}
        d.setdefault("favor", None)          # {"id", "euros", "dia"}: te ha pedido dinero y espera respuesta
        d.setdefault("deudas", [])           # [{"id", "euros", "vuelve", "devuelve"}]
        d.setdefault("soplo", None)          # {"id", "lugar", "mapa", "hasta", "euros"}
        d.setdefault("olvido", -999)
        return d

    def cc_llamar(self, x):
        """Le llamas para charlar. Devuelve la frase."""
        if J.preso_actual(self, x["id"]) is None:
            return tr("Esa persona no está disponible.")
        d = self.cc()
        if d["llamada"].get(x["id"]) == self.dia and not (self.truco("dia_marmota") and IP.del_nucleo(self, x["id"])):
            return tr("Ya habéis hablado hoy. {apodo} tiene sus cosas.").format(apodo=x["apodo"])
        d["llamada"][x["id"]] = self.dia
        d["ultima"][x["id"]] = self.dia
        self.son("movil", cat="interfaz", vol=0.6)
        if random.random() * 100 < AJ("llamada_mal_pct"):
            if AJ("llamada_mal_confianza"):
                self.jus_sumar_confianza(x["id"], -AJ.entero("llamada_mal_confianza"))
            return frase("frases_llamada_mal", x)
        self.jus_sumar_confianza(x["id"], AJ.entero("llamada_confianza"))
        propias = FUERA.get(x["id"]) or []
        claves = ["frases_llamada"] + (["frases_llamada_" + x["oficio"]] if AJ.l.get("frases_llamada_" + x["oficio"]) else [])
        if propias and random.random() < 0.6:
            from .familia import huecos
            t = huecos(random.choice(propias), _g(x), apodo=x["apodo"])
        else:
            t = frase(random.choice(claves), x)
        return " ".join(s for s in (t, self._cc_algo(x)) if s)

    def _cc_algo(self, x):
        """A veces, al hablar, te pide un favor o te da un soplo."""
        f = _factor(self)
        if not f:
            return ""
        d = self.cc()
        if d["favor"] is None and random.random() * 100 < AJ("favor_pct") * f:
            a, b = sorted((AJ.entero("favor_min"), AJ.entero("favor_max")))
            euros = int(round(random.randint(a, b), -1))
            d["favor"] = {"id": x["id"], "euros": euros, "dia": self.dia}
            return frase("frases_favor", x, euros=euros) + " " + tr("Contéstale en Tus contactos de la cárcel.")
        if d["soplo"] is None and random.random() * 100 < AJ("soplo_pct") * f:
            lugares = [l for l in self.mundo.lugares.values() if l.mapa == self.mundo.id and l.tipo not in ("casa", "salida", "escondite") and not getattr(l, "interior", False)]
            if not lugares or self.mundo.tipo in ("mar", "recinto"):
                return ""
            l = random.choice(lugares)
            a, b = sorted((AJ.entero("soplo_min"), AJ.entero("soplo_max")))
            d["soplo"] = {"id": x["id"], "lugar": l.id, "mapa": l.mapa, "hasta": ahora(self) + AJ("soplo_horas") * 60, "euros": random.randint(a, b)}
            self.gps_a_lugar(l, callar=True)
            return frase("frases_soplo", x, lugar=l.nombre)
        return ""

    def cc_quedar(self, x):
        """Quedas con él o con ella en la taberna o el bar más cercano. Devuelve la frase."""
        d = self.cc()
        if J.preso_actual(self, x["id"]) is None:
            return tr("Esa persona no está disponible.")
        if self.mundo.tipo in ("mar", "recinto"):
            return tr("Desde aquí no puedes quedar con nadie.")
        px, py = self.pos()
        sitios = [l for l in self.mundo.lugares.values() if l.tipo in AJ.lista("tipos_quedar")]
        if not sitios:
            return tr("En esta localidad no hay ninguna taberna ni ningún bar donde quedar.")
        l = min(sitios, key=lambda q: math.hypot(q.x - px, q.y - py))
        d["quedada"] = {"id": x["id"], "lugar": l.id, "mapa": l.mapa, "hasta": ahora(self) + AJ("quedar_horas") * 60}
        self.son("movil", cat="interfaz", vol=0.6)
        self.gps_a_lugar(l, callar=True)
        return frase("frases_quedar", x, lugar=l.nombre)

    def cc_favor(self, si):
        """Le contestas al favor que te pidió. Devuelve la frase."""
        d = self.cc()
        fv = d["favor"]
        d["favor"] = None
        x = J.preso_actual(self, fv["id"]) if fv else None
        if x is None:
            return tr("Ya no hace falta.")
        if not si:
            if AJ("favor_negar"):
                self.jus_sumar_confianza(x["id"], -AJ.entero("favor_negar"))
            return frase("frases_favor_no", x)
        if self.j.dinero < fv["euros"]:
            d["favor"] = fv
            self.app.son("error")
            return tr("No llevas {e} euros encima.").format(e=fv["euros"])
        self.j.dinero -= fv["euros"]
        self.jus_sumar_confianza(x["id"], AJ.entero("favor_confianza"))
        prob = AJ("favor_devuelve_pct") + (self.jus_confianza(x["id"]) - 50) / 2.0
        d["deudas"].append({"id": x["id"], "euros": fv["euros"], "vuelve": self.dia + max(1, AJ.entero("favor_dias")), "devuelve": random.random() * 100 < prob})
        self.son("dinero", cat="interfaz")
        return frase("frases_favor_si", x)

    def cc_actualizar(self):
        """Cada segundo: llegas a la quedada o al soplo, o se pasa la hora."""
        d = self.sf().get("carcel")
        if not d or not activo(self):
            return
        t = ahora(self)
        q = d.get("quedada")
        if q:
            x = J.preso_actual(self, q["id"])
            l = self.lug(q["lugar"])
            if x is None or l is None:
                d["quedada"] = None
            elif t > q["hasta"]:
                d["quedada"] = None
                self.jus_sumar_confianza(x["id"], -max(1, AJ.entero("quedar_confianza") // 2))
                self.son("movil", cat="interfaz", vol=0.5)
                self.decir(frase("frases_planton", x))
            elif self.mundo.id == q["mapa"] and math.hypot(l.x - self.pos()[0], l.y - self.pos()[1]) <= AJ("quedar_metros"):
                d["quedada"] = None
                d["ultima"][x["id"]] = self.dia
                self.jus_sumar_confianza(x["id"], AJ.entero("quedar_confianza"))
                if AJ("quedar_animo"):
                    self.cambiar_animo(AJ.entero("quedar_animo"))
                self.son("murmullo", cat="interfaz", vol=0.6)
                if self.gps and self.gps.get("nombre") == l.nombre:
                    self.cancelar_gps()
                self.decir(" ".join(s for s in (frase("frases_quedada", x), self._cc_algo(x)) if s), True)
        s = d.get("soplo")
        if s:
            x = J.preso_actual(self, s["id"])
            l = self.lug(s["lugar"])
            if x is None or l is None:
                d["soplo"] = None
            elif t > s["hasta"]:
                d["soplo"] = None
                self.decir(frase("frases_soplo_tarde", x))
            elif self.mundo.id == s["mapa"] and math.hypot(l.x - self.pos()[0], l.y - self.pos()[1]) <= max(AJ("soplo_metros"), 16):
                d["soplo"] = None
                euros = int(s["euros"])
                self.dar_dinero(euros)
                h = self.hon() if hasattr(self, "hon") else None
                if isinstance(h, dict):
                    h["negro"] = h.get("negro", 0.0) + euros          # dinero que no se puede explicar
                if self.gps and self.gps.get("nombre") == l.nombre:
                    self.cancelar_gps()
                self.decir(frase("frases_soplo_cobrar", x, euros=euros), True)
                if random.random() * 100 < AJ("soplo_estrella_pct") and self.j.estrellas < 1:
                    self.j.estrellas = 1
                    self.son("estrella_sube", cat="interfaz")

    def cc_dia(self):
        """A medianoche: quien te debe, te paga (o no), y la confianza se enfría si no das señales."""
        d = self.sf().get("carcel")
        if not d or not activo(self):
            return
        quedan = []
        for x_d in d.get("deudas", []):
            x = J.preso_actual(self, x_d["id"])
            if x is None:
                continue
            if self.dia < int(x_d["vuelve"]):
                quedan.append(x_d)
                continue
            self.son("movil", cat="interfaz", vol=0.5)
            if x_d.get("devuelve"):
                euros = int(round(x_d["euros"] * (1 + AJ("favor_interes_pct") / 100.0)))
                self.dar_dinero(euros)
                self.decir(frase("frases_devuelve", x, euros=euros))
            else:
                if x_d["id"]:
                    self.jus_sumar_confianza(x_d["id"], -AJ.entero("favor_negar"))
                self.decir(frase("frases_no_devuelve", x))
        d["deudas"] = quedan
        if d.get("favor") and self.dia - int(d["favor"].get("dia", self.dia)) > 1:
            d["favor"] = None
        if AJ("olvido_confianza"):
            for x in self.jus_contactos_vivos():
                ident = x["id"]
                ultima = int(d["ultima"].get(ident, self.jus().get("salida", self.dia)))
                if self.dia - ultima > AJ("olvido_dias"):
                    self.jus_sumar_confianza(ident, -AJ.entero("olvido_confianza"))


def menu_contacto(p, x, lo_de_siempre):
    """El menú de un contacto de la cárcel, fuera: charlar, quedar, el favor que te pidió y lo de siempre."""
    from .menus_justicia import confianza_txt
    app = p.app

    def decir(t):
        app.decir(t, True)
        m.refrescar(False)

    def ops():
        d = p.cc()
        if J.preso_actual(p, x["id"]) is None:
            return [Opcion(tr("Volver"), lambda: app.cerrar(m))]
        n = p.jus_confianza(x["id"])
        lista = [Opcion(tr("{apodo}: {c}").format(apodo=x["apodo"], c=confianza_txt(n)), ayuda=x["desc"] or None),
                 Opcion(tr("Llamarle para charlar"), lambda: decir(p.cc_llamar(x)),
                        ayuda=tr("Una vez al día. Te cuenta cómo le va fuera y sube la confianza; a veces te pilla de mal humor. Al hablar, a veces te pide un favor o te da un soplo.")),
                 Opcion(tr("Quedar en una taberna"), lambda: decir(p.cc_quedar(x)),
                        ayuda=tr("En la taberna o el bar más cercano: el GPS te lleva. Si llegas en unas horas, pasáis un rato y sube mucho la confianza; si no, plantón."))]
        fv = d.get("favor")
        if fv and fv["id"] == x["id"]:
            lista += [Opcion(tr("Prestarle {e} euros").format(e=fv["euros"]), lambda: decir(p.cc_favor(True)),
                             ayuda=tr("Sube mucho la confianza. Dice que te lo devuelve en unos días, con algo más. Quien se fía de ti suele cumplir.")),
                      Opcion(tr("No prestarle nada"), lambda: decir(p.cc_favor(False)), ayuda=tr("Le sienta mal: baja la confianza."))]
        q = d.get("quedada")
        if q and q["id"] == x["id"]:
            l = p.lug(q["lugar"])
            lista.append(Opcion(tr("Habéis quedado en {lugar}").format(lugar=l.nombre if l else "?"), (lambda: p.gps_a_lugar(l)) if l else None,
                                ayuda=tr("Intro lo marca en el GPS.")))
        if x["oficio"] == "encargos" or (x["oficio"] == "banda" and not modo_banda.nucleo(p)):
            lista.append(Opcion(tr("Pedirle un encargo") if x["oficio"] == "encargos" else tr("Pedirle que entre en tu banda"), lambda: lo_de_siempre(p, x),
                                ayuda=tr("Un contrato como los del tablón de la taberna.") if x["oficio"] == "encargos" else tr("Si hay sitio, entra en tu banda.")))
        lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m)))
        return lista
    m = Menu(app, tr("{nombre}, {apodo}").format(nombre=x["nombre"], apodo=x["apodo"]), ops)
    app.abrir(m)
