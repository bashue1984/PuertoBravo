"""La agencia de recados (1.8.3). Opción «Recados de los vecinos» (Opciones, Golpes, oficios y encargos): normal (lo de
serie), a menudo, pocas veces o nunca.

Cada mañana pueden llegar al móvil (Encargos y oficios, Recados de los vecinos) encargos ligeros: la abuela que ha salido a
por el pan y no vuelve, el gato que no baja del tejado, llevarle la compra a quien no puede, ayudar en una mudanza... Cada
uno reutiliza lo que ya hay: buscar por el oído, como las mascotas perdidas (lo que buscas suena en su sitio y lo coges
con Intro), acompañar o llevar algo con el GPS, como un reparto, o cargar unas cajas que suenan alrededor. Pagan poco,
pero suben el prestigio entre los vecinos. Igual para protagonistas hombres y mujeres, y los vecinos son de los dos sexos.
En un servidor en línea no hay recados.

Los números y las frases (sección agencia_recados) y los encargos (encargos_recados) están en
data/datos/golpes_oficios.json.
"""
import math
import random

from . import contenido
from .i18n import tr
from . import alivio_actividades as AA
from .ajustes import Ajustes, quien_es
from . import golpes_comun as C

AJ = Ajustes("agencia_recados", {
    "prob": 70, "poco": 0.4, "a_menudo": 1.6, "max": 3, "radio": 30, "llegar_metros": 12, "horas": 30, "prestigio": 1, "animo": 2,
}, {
    "vecinos": ["Remedios|m", "Anselmo|h", "Puri|m", "Ginés|h", "Charo|m", "Fermín|h"],
    "frases_aceptar": [tr("Le dices a {vecino} que te encargas. «¡Gracias, de verdad!»")],
    "frases_hecho": [tr("{vecino} te da las gracias y {euros} euros por las molestias."), tr("«Eres un sol», dice {vecino}, y te mete {euros} euros en el bolsillo.")],
    "frases_caduca": [tr("{vecino} ya lo ha resuelto por su cuenta. El recado se cierra.")],
    "frases_dejar": [tr("Le escribes a {vecino} que no puedes. Lo entiende.")],
}, cero=("prestigio", "animo"))

# {"id", "tipo" (buscar, llevar o cargar), "titulo", "aviso" ({vecino}, {lugar}), "donde" (tipos de lugar donde ocurre),
# "sonido" (lo que suena donde está), "cosa" (cómo se llama), "encontrar" (al cogerla), "desde" (tipos donde se recoge, al
# llevar), "n" (cajas), "pago_min", "pago_max"}
RECADOS_SERIE = [
    {"id": "gato_tejado", "tipo": "buscar", "titulo": tr("El gato que no baja del tejado"), "aviso": tr("{vecino}: mi gato lleva toda la mañana en el tejado, cerca de {lugar}, y no baja."),
     "donde": ["casa", "tienda", "comida"], "sonido": "mascota_gato", "cosa": tr("el gato"), "encontrar": tr("Subes por la escalera de mano y bajas con el gato en brazos."),
     "volver": True, "pago_min": 20, "pago_max": 50},
]
RECADOS = [dict(x) for x in RECADOS_SERIE]


def configurar(d):
    v = [x for x in d.get("encargos_recados", []) if isinstance(x, dict) and x.get("id") and x.get("tipo") in ("buscar", "llevar", "cargar")]
    RECADOS[:] = v or [dict(x) for x in RECADOS_SERIE]


def activo(p):
    return p.cfg["recados_vecinos"] != "nunca" and contenido.permite(p, "recados")


def vecino_de(linea):
    n, _, g = str(linea).partition("|")
    return {"nombre": n.strip() or tr("un vecino"), "genero": g.strip() if g.strip() in ("h", "m") else "h"}


class Recados:
    """Mixin de Partida."""

    def rcd(self):
        return C.estado(self, "recados", ofertas=[], actual=None, hechos=0)

    def dia_recados(self):
        if not activo(self):
            return
        d = self.rcd()
        d["ofertas"] = [o for o in d["ofertas"] if o.get("dia", 0) >= self.dia - 1][-AJ.entero("max"):]
        prob = AJ("prob") * {"poco": AJ("poco"), "a_menudo": AJ("a_menudo")}.get(self.cfg["recados_vecinos"], 1.0)
        if len(d["ofertas"]) >= AJ.entero("max") or random.random() * 100 >= prob or not RECADOS:
            return
        r = random.choice(RECADOS)
        v = vecino_de(random.choice(AJ.lista("vecinos") or ["Remedios|m"]))
        euros = int(round(random.uniform(*sorted((C.num(r.get("pago_min"), 20), C.num(r.get("pago_max"), 60))))))
        d["ofertas"].append({"id": r["id"], "vecino": v, "euros": euros, "dia": self.dia})

    def rcd_lugar_azar(self, tipos):
        ls = C.lugares_de(self, tipos) or [l for l in self.lugares.values() if l.mapa == self.mundo.id and l.tipo not in ("salida",) and not getattr(l, "interior", False)]
        return random.choice(ls) if ls else None

    def rcd_aceptar(self, of):
        d = self.rcd()
        r = C.por_id(RECADOS, of["id"])
        if r is None or d["actual"]:
            return
        a = self.rcd_lugar_azar(C.textos(r.get("donde")) or ["casa"])
        if a is None:
            return
        casa = self.rcd_lugar_azar(["casa", "tienda", "comida", "monumento"])
        if of in d["ofertas"]:
            d["ofertas"].remove(of)
        act = {"id": r["id"], "vecino": of["vecino"], "euros": of["euros"], "lugar": a.id, "casa": (casa or a).id, "fase": "ir", "hasta": C.ahora(self) + AJ("horas") * 60,
               "pos": [], "hechos": []}
        if r["tipo"] == "llevar":
            desde = self.rcd_lugar_azar(C.textos(r.get("desde")) or ["tienda"])
            act["lugar"] = (desde or a).id
        d["actual"] = act
        self.gps_a_lugar(self.lug(act["lugar"]), auto=True, callar=True)
        self.son("red_notificacion", cat="interfaz", vol=0.6)
        self.decir(C.huecos(AJ.frase("frases_aceptar", vecino=of["vecino"]["nombre"]), of["vecino"]) + " " +
                   C.huecos(r.get("aviso", ""), of["vecino"], vecino=of["vecino"]["nombre"], lugar=self.lug(act["lugar"]).nombre), True)

    def rcd_dejar(self):
        d = self.rcd()
        a = d["actual"]
        if not a:
            return
        d["actual"] = None
        C.quitar(self, "recado")
        self.cancelar_gps()
        self.decir(C.huecos(AJ.frase("frases_dejar", vecino=a["vecino"]["nombre"]), a["vecino"]), True)

    def actualizar_recados(self, dt):
        d = self.rcd()
        a = d.get("actual")
        if not a:
            return
        r = C.por_id(RECADOS, a["id"])
        if r is None or not activo(self):
            d["actual"] = None
            C.quitar(self, "recado")
            return
        if C.ahora(self) > a.get("hasta", 0):
            d["actual"] = None
            C.quitar(self, "recado")
            self.decir(C.huecos(AJ.frase("frases_caduca", vecino=a["vecino"]["nombre"]), a["vecino"]))
            return
        destino = self.lug(a["casa"] if a["fase"] == "volver" else a["lugar"])
        if destino is None or destino.mapa != self.mundo.id:
            return
        x, y = self.pos()
        cerca = math.hypot(destino.x - x, destino.y - y)
        if a["fase"] == "volver":
            if cerca <= AJ("llegar_metros"):
                self._rcd_hecho(a, r)
            return
        if r["tipo"] == "llevar":
            if cerca <= AJ("llegar_metros"):
                a["fase"] = "volver"
                self.son("recoger", cat="interfaz")
                self.gps_a_lugar(self.lug(a["casa"]), auto=True, callar=True)
                self.decir(quien_es(r.get("encontrar") or tr("Lo recoges.")) + " " + tr("Ahora llévaselo a {v}, en {l}.").format(v=a["vecino"]["nombre"], l=self.lug(a["casa"]).nombre), True)
            return
        if cerca > AJ("radio") * 3 or C.objetos(self, "recado"):
            return
        n = int(C.num(r.get("n"), 1)) if r["tipo"] == "cargar" else 1
        while len(a["pos"]) < n:
            a["pos"].append(list(C.punto_cerca(self, destino.x, destino.y, 4, AJ("radio"))))
        for k in range(n):
            if k not in a["hechos"]:
                C.poner(self, "recado", quien_es(r.get("cosa") or tr("Lo que buscas")), a["pos"][k][0], a["pos"][k][1], r.get("sonido") or "loc_objeto", k=k)

    def rcd_tocar(self, o):
        """Intro junto a lo que buscas o a una caja."""
        d = self.rcd()
        a = d.get("actual")
        if o in self.objetos:
            self.objetos.remove(o)
        if not a:
            return
        r = C.por_id(RECADOS, a["id"])
        if r is None:
            return
        a["hechos"].append(o.tag.get("k", 0))
        if r["tipo"] == "cargar":
            self.son("saco_cargar", xy=(o.x, o.y))
            falta = int(C.num(r.get("n"), 1)) - len(a["hechos"])
            if falta > 0:
                return self.decir(tr("Una menos. Quedan {n}.").format(n=falta))
            self.decir(quien_es(r.get("encontrar") or ""), True)
            return self._rcd_hecho(a, r)
        self.son("recoger", cat="interfaz")
        if r.get("volver"):
            a["fase"] = "volver"
            self.gps_a_lugar(self.lug(a["casa"]), auto=True, callar=True)
            return self.decir(quien_es(r.get("encontrar") or "") + " " + tr("Ahora, a casa de {v}, en {l}.").format(v=a["vecino"]["nombre"], l=self.lug(a["casa"]).nombre), True)
        self.decir(quien_es(r.get("encontrar") or ""), True)
        self._rcd_hecho(a, r)

    def _rcd_hecho(self, a, r):
        d = self.rcd()
        if d["actual"] is not a:
            return
        alivio = AA.preparar(self, a)
        d["actual"] = None
        d["hechos"] += 1
        C.quitar(self, "recado")
        self.cancelar_gps()
        self.dar_dinero(int(a["euros"]))
        if AJ("prestigio"):
            self.cambiar_ciudadania(AJ("prestigio"))
        if AJ("animo"):
            self.cambiar_animo(AJ.entero("animo"))
        self.j.stats["recados"] = self.j.stats.get("recados", 0) + 1
        AA.terminar(self, alivio)
        self.son("mascota_entregar", cat="interfaz")
        self.decir(C.huecos(AJ.frase("frases_hecho", vecino=a["vecino"]["nombre"], euros=a["euros"]), a["vecino"]), True)


def menu_movil(p):
    from .menus import Menu, Opcion
    app = p.app
    d = p.rcd()

    def ops():
        lista = []
        a = d.get("actual")
        if a:
            r = C.por_id(RECADOS, a["id"]) or {}
            lista.append(Opcion(tr("En curso: {t}, de {v}").format(t=quien_es(r.get("titulo", "")), v=a["vecino"]["nombre"]),
                                lambda: p.gps_a_lugar(p.lug(a["casa"] if a["fase"] == "volver" else a["lugar"])), ayuda=tr("Intro lo vuelve a marcar en el GPS.")))
            lista.append(Opcion(tr("Dejar el recado"), lambda: (p.rcd_dejar(), m.refrescar(False)),
                                ayuda=tr("Dejas el recado que tienes en curso.")))
        for of in list(d["ofertas"]):
            r = C.por_id(RECADOS, of["id"])
            if r is None:
                continue
            lista.append(Opcion(tr("{t}. De {v}, {e}").format(t=quien_es(r.get("titulo", "")), v=of["vecino"]["nombre"], e=C.euros(of["euros"])),
                                (lambda of=of: (app.cerrar(m), p.rcd_aceptar(of))) if not a else None,
                                ayuda=tr("Intro para encargarte. El GPS te lleva.") if not a else tr("Acaba antes el que tienes en curso.")))
        return lista or [Opcion(tr("Hoy nadie te ha pedido nada"), ayuda=tr("Los vecinos piden recados algunas mañanas."))]
    m = Menu(app, tr("Recados de los vecinos: hechos {n}").format(n=d["hechos"]), ops)
    app.abrir(m)
