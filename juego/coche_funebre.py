"""El coche fúnebre como oficio (issue 168): la J en el coche fúnebre empieza un turno.

Cada servicio es un entierro:

1. Recoger el ataúd en la funeraria o en el hospital. Al parar delante, lo cargan por el portón de atrás.
2. Llevarlo despacio a la iglesia, con los coches de la familia detrás. Allí esperas parado a que acabe el funeral: las
   campanas, el órgano, el rezo. Si te vas antes, la familia lo nota.
3. Llevarlo al cementerio, donde lo bajan y acaba el servicio. Cobras.

A veces el entierro es en otro pueblo de la comarca: se lleva por carretera hasta su iglesia, que tiene el camposanto
al lado, y se paga mejor. Por el camino puede haber un atasco (te dan más tiempo, pero la familia se impacienta), una
calle cortada por obras (el GPS te lleva por un desvío), lluvia (hay que ir aún más despacio) o un familiar que pide pasar
por última vez por la casa del difunto (paras un momento y te dan una propina).

La paga depende de llegar a tiempo y de la calma: con el ataúd dentro, cada frenazo, cada segundo por encima de la
velocidad tranquila, el claxon y cada golpe la bajan; llegar tarde también. El plazo de cada tramo sale de los metros que
hay por las calles, con margen para los semáforos, así que se llega a tiempo a la velocidad tranquila, que es también a la
que va el piloto del GPS en modo normal. Lo que pesa cada cosa depende de la opción
«Conducir el coche fúnebre» (normal, exigente, sin apurarte o no). Cuenta para el oficio como los demás trabajos con
vehículo (trabajos.py): los servicios suben de rango y valen para el contrato fijo.

Los números, las frases, los nombres de los difuntos y los sitios de cada ruta están en evolucion.json, sección
coche_funebre, y en el editor. Subsistema p.sis.coche_funebre; tus servicios, en j.funeraria.coche (estado_funeraria.py).
"""
import math
import random

from . import accesibilidad, contenido
from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import Menu, Opcion
from . import funeraria_comun as FC
from .trabajos import NOMBRE_TRABAJO

AJ = Ajustes("coche_funebre", {
    "paga": 140, "paga_region": 380, "region_pct": 15, "vel_calma": 12, "vel_lluvia": 9, "radio": 22,
    "plazo_base": 60, "plazo_metro": 0.12, "tranquilo_plazo_pct": 150, "misa_seg": 14, "casa_seg": 6,
    "frenazo_resta": 8, "claxon_resta": 6, "golpe_resta": 12, "rapido_resta": 2, "aviso_seg": 6,
    "exigente_pct": 150, "tranquilo_pct": 50, "tarde_pct": 30, "calma_min_pct": 30, "irse_resta": 25,
    "atasco_pct": 20, "obra_pct": 15, "casa_pct": 20, "atasco_seg": 40, "obra_seg": 30, "propina_casa": 40,
    "cortejo_seg": 20, "impecable": 90,
}, {
    "difuntos": [tr("don Julián Ferrer"), tr("doña Remedios Alcántara"), tr("don Anselmo Prieto"), tr("doña Carmen Vidal"), tr("don Tomás Seoane"),
                 tr("doña Pilar Ortuño"), tr("don Esteban Lloret"), tr("doña Lucía Barragán"), tr("don Mateo Iriarte"), tr("doña Amparo Quiles")],
    "frases_empezar": [tr("Empiezas a trabajar de {oficio}. Pulsa J otra vez para terminar.")],
    "frases_recoger": [tr("Coche fúnebre: recoge el ataúd de {difunto} en {lugar}.")],
    "frases_cargado": [tr("Abren el portón de atrás y cargan el ataúd de {difunto} con cuidado. Detrás arrancan los coches de la familia. Ahora a {lugar}, despacio.")],
    "frases_a_iglesia": [tr("Coche fúnebre: lleva a {difunto} a {lugar}, para el funeral.")],
    "frases_a_cementerio": [tr("Coche fúnebre: lleva a {difunto} a {lugar}.")],
    "frases_region": [tr("Este entierro es en {localidad}: lleva a {difunto} por carretera hasta {lugar}. Es más largo, y se paga mejor.")],
    "frases_misa": [tr("Llegáis a {lugar}. Sacan el ataúd a hombros y empieza el funeral. Espera aquí, parado, a que acabe.")],
    "frases_misa_fin": [tr("Acaba el funeral. Vuelven a meter el ataúd y la familia sube a sus coches. Ahora a {lugar}.")],
    "frases_te_vas": [tr("Te vas antes de que acabe el funeral. La familia tiene que llamarte para que vuelvas a por el ataúd, y no les ha gustado nada.")],
    "frases_entierro": [tr("Llegáis a {lugar}. Bajan el ataúd de {difunto} entre cuatro y la familia lo sigue a pie, en silencio. Tu parte ha terminado.")],
    "frases_frenazo": [tr("El ataúd se desliza dentro. Detrás, alguien de la familia se lleva la mano a la boca."),
                       tr("Un frenazo con el ataúd dentro. Por el retrovisor ves que la familia se mira.")],
    "frases_velocidad": [tr("Para que el cortejo no te pierda, no pases de {kmh} kilómetros por hora.")],
    "frases_rapido": [tr("Vas demasiado deprisa: los coches de la familia se quedan atrás. Levanta el pie."),
                      tr("Más despacio: el cortejo te pierde de vista.")],
    "frases_claxon": [tr("¿El claxon, en un entierro? La familia no da crédito."), tr("Suena el claxon del coche fúnebre. Un silencio incómodo detrás.")],
    "frases_golpe": [tr("¡Un golpe! El ataúd se mueve dentro y la familia se asusta."), tr("Un golpe con el coche fúnebre. Eso no se olvida en un entierro.")],
    "frases_tarde": [tr("Vas con retraso: en {lugar} ya os esperan y la gente mira el reloj.")],
    "frases_plazo": [tr("Te quedan unos {seg} segundos para llegar a {lugar}.")],
    "frases_lluvia": [tr("Llueve: con el suelo mojado hay que ir aún más despacio.")],
    "frases_atasco": [tr("Un atasco: la calle entera parada. Te dan más tiempo, pero detrás la familia se impacienta. Paciencia, y nada de claxon.")],
    "frases_obra": [tr("Calle cortada por obras más adelante. El GPS te lleva por un desvío, junto a {lugar}; luego sigues.")],
    "frases_desvio_hecho": [tr("Desvío hecho. Sigue hacia {lugar}.")],
    "frases_casa_pide": [tr("Un familiar te pide por la ventanilla: «¿Podríamos pasar por su casa una última vez? Está junto a {lugar}»")],
    "frases_casa_llegas": [tr("Paras delante de la casa de {difunto}. Nadie dice nada. Un vecino se asoma al balcón y se santigua.")],
    "frases_casa_hecho": [tr("La familia te da las gracias en voz baja y te deja una propina. Sigue hacia {lugar}.")],
    "frases_casa_no": [tr("Le dices que no hay tiempo. Asiente, sin decir nada.")],
    "frases_cobro": [tr("Servicio terminado: conducción {calma}{tarde}.")],
    "calma_impecable": [tr("impecable")], "calma_tranquila": [tr("tranquila")], "calma_sobresaltos": [tr("con algún sobresalto")], "calma_brusca": [tr("brusca")],
    "frases_tarde_cobro": [tr(", y con retraso")],
    "frases_sin_ruta": [tr("En esta localidad no hay iglesia ni cementerio a los que llevar a nadie: lleva el coche fúnebre a otra.")],
    "frases_sin_recogida": [tr("En esta localidad no hay funeraria ni hospital donde recoger un ataúd.")],
    "frases_apagado": [tr("El trabajo del coche fúnebre está apagado en Opciones, en Vida, reputación y consecuencias.")],
    "recogidas": ["pb_funeraria", "hospital", "clinica", "mf_hospital", "sl_hospital", "vs_consultorio"],
    "iglesias": ["iglesia", "sl_catedral", "vs_iglesia", "ff_ermita"],
    "cementerios": ["cementerio"],
    "region": ["vs_iglesia", "ff_ermita", "sl_catedral"],
    "sonidos_cargar": ["coche_funebre"], "sonidos_misa": ["campanas_misa", "organo", "rezo_murmullo"], "sonidos_entierro": ["toque_difuntos"],
    "sonidos_atasco": ["claxon_lejano"], "sonidos_obra": ["lugar_obra"], "sonidos_casa": ["timbre"], "sonidos_cortejo": ["motor_coche"],
}, cero=("region_pct", "frenazo_resta", "claxon_resta", "golpe_resta", "rapido_resta", "tarde_pct", "calma_min_pct", "irse_resta",
         "atasco_pct", "obra_pct", "casa_pct", "atasco_seg", "obra_seg", "propina_casa", "cortejo_seg", "misa_seg", "casa_seg"))

_AZAR = random.Random()                                         # sus tiradas no tocan el azar del resto del juego
TIPO = "funebre"                                                # el «trabajo» del modelo del coche fúnebre (vehiculos.json)


def _son(lista):
    l = [s for s in AJ.lista(lista) if s]
    return _AZAR.choice(l) if l else None


@registrar
class CocheFunebre(Subsistema):
    nombre = "coche_funebre"

    def conectar(self, eventos):
        eventos.escuchar("claxon", self._al_claxon)
        self.s = None                    # el servicio de ahora (ver nuevo())

    def modo(self):
        return FC.cfg(self.p, "coche_funebre", "normal")

    def activo(self):
        return self.modo() != "no" and contenido.permite(self.p, "oficios_jugados")

    def de_servicio(self):
        t = self.p.trabajo
        return bool(t and t.get("tipo") == TIPO and self.s is not None)

    def st(self):
        d = self.j.funeraria.coche
        for k in ("servicios", "region", "impecables", "tarde"):
            d.setdefault(k, 0)
        return d

    # ------------------------------------------------------------------ dónde
    def _lugares(self, clave, mapa=None):
        p = self.p
        mid = p.mundo.id if mapa is None else mapa
        ls = [p.lug(i) for i in AJ.lista(clave)]
        if clave == "recogidas":
            ls += FC.funerarias(p)
        vistos, out = set(), []
        for l in ls:
            if l is not None and l.mapa == mid and l.id not in vistos:
                vistos.add(l.id)
                out.append(l)
        return out

    def _region(self):
        p = self.p
        out = []
        for i in AJ.lista("region"):
            l = p.lug(i)
            if l is not None and l.mapa != p.mundo.id and l.mapa in p.mapas and p.saltos_por_tierra(p.mundo.id, l.mapa) is not None:
                out.append(l)
        return out

    def _cerca(self, l, radio=None):
        """¿Estás parado delante de ese sitio, en el coche fúnebre?"""
        p = self.p
        if l is None or l.mapa != p.mundo.id:
            return False
        x, y = p.pos()
        tx, ty, _ = p.mundo.plaza_junto_a(l)
        v = p.j.veh
        cerca = min(math.hypot(tx - x, ty - y), math.hypot(l.x - x, l.y - y)) <= (radio or AJ("radio"))
        return cerca and (v is None or abs(v.vel) < 2.5)

    def _plazo(self, l):
        p = self.p
        d = self._metros(p.pos(), l) if l.mapa == p.mundo.id else 1500.0 * max(1, p.saltos_por_tierra(p.mundo.id, l.mapa) or 1)
        return self._holgura() * AJ("plazo_base") + self._segundos(d)

    def _metros(self, desde, l):
        """Lo que hay por las calles desde un punto hasta delante de ese sitio."""
        w = self.p.mundo
        x, y, _ = w.plaza_junto_a(l)
        puntos = [desde, *[(q[0], q[1]) for q in w.ruta(desde[0], desde[1], x, y)], (x, y)]
        return sum(math.dist(a, b) for a, b in zip(puntos, puntos[1:]))

    def _holgura(self):
        """Sin apurarte, los plazos son más largos."""
        return AJ("tranquilo_plazo_pct") / 100.0 if self.modo() == "tranquilo" else 1.0

    def _segundos(self, metros):
        """El plazo que dan esos metros, con lluvia más largo, porque hay que ir más despacio."""
        lluvia = AJ("vel_calma") / max(1.0, AJ("vel_lluvia")) if self.p.lluvia else 1.0
        return self._holgura() * metros * AJ("plazo_metro") * lluvia

    def _por_el_rodeo(self, w, destino):
        """Los segundos de más de pasar por w antes de ir al destino: el margen del desvío y lo que alarga el camino."""
        aqui = self.p.pos()
        x, y, _ = self.p.mundo.plaza_junto_a(w)
        return AJ("obra_seg") + self._segundos(max(0.0, self._metros(aqui, w) + self._metros((x, y), destino) - self._metros(aqui, destino)))

    def limite(self):
        """La velocidad tranquila de ahora: con lluvia, menos."""
        return AJ("vel_lluvia") if self.p.lluvia else AJ("vel_calma")

    def tope_piloto(self, v):
        """A lo que va como mucho el piloto del GPS en modo normal con el ataúd dentro, para no bajar la calma; None si da igual."""
        s = self.s
        if not self.de_servicio() or s["fase"] == "recoger" or v is not self.p.trabajo.get("veh"):
            return None
        return self.limite()

    # ------------------------------------------------------------------ empezar y terminar
    def empezar(self, v):
        """La J en el coche fúnebre (trabajos.alternar_trabajo): empieza el turno, o dice por qué no."""
        p = self.p
        if not self.activo():
            p.app.son("error")
            return p.decir(contenido.motivo(p, "oficios_jugados") if self.modo() != "no" else AJ.frase("frases_apagado"), True)
        if not self._lugares("recogidas"):
            p.app.son("error")
            return p.decir(AJ.frase("frases_sin_recogida"), True)
        if not (self._lugares("cementerios") or self._lugares("iglesias") or self._region()):
            p.app.son("error")
            return p.decir(AJ.frase("frases_sin_ruta"), True)
        if p.trabajo:
            p.terminar_trabajo(None)
        p.trabajo = {"tipo": TIPO, "veh": v, "hechas": 0, "ganado": 0, "limite": None, "texto": ""}
        p.decir(AJ.frase("frases_empezar", oficio=NOMBRE_TRABAJO[TIPO]))
        self.nuevo()
        return None

    def nuevo(self):
        """Un entierro nuevo: dónde se recoge, a dónde va y quién es."""
        p = self.p
        v = p.trabajo["veh"]
        recogidas = self._lugares("recogidas")
        iglesias, cementerios, region = self._lugares("iglesias"), self._lugares("cementerios"), self._region()
        es_region = bool(region) and (_AZAR.random() * 100 < AJ("region_pct") or not (iglesias or cementerios))
        if es_region:
            ruta = [_AZAR.choice(region)]
        else:
            ruta = ([_AZAR.choice(iglesias)] if iglesias else []) + ([_AZAR.choice(cementerios)] if cementerios else [])
        if not ruta or not recogidas:
            return p.terminar_trabajo(AJ.frase("frases_sin_ruta"))
        x, y = p.pos()
        recogida = _AZAR.choice(recogidas)
        self.s = {"fase": "recoger", "lugar": recogida, "ruta": ruta, "region": es_region, "difunto": _AZAR.choice(AJ.lista("difuntos") or [tr("el difunto")]),
                  "calma": 100.0, "faltas": {}, "tarde": False, "plazo": self._plazo(recogida), "avisos": set(), "t_rapido": 0.0, "t_aviso": -99.0,
                  "salud": float(getattr(v, "salud", 0.0)), "frenazo": getattr(p, "t_frenazo", None), "t_cortejo": 0.0, "misa": 0.0,
                  "evento": None, "propina": 0, "volver": None, "espera": 0.0, "t": 0.0}
        self._decir_objetivo(AJ.frase("frases_recoger", difunto=self.s["difunto"], lugar=recogida.nombre))
        p.gps_a_lugar(recogida, auto=True, callar=True)

    def _decir_objetivo(self, texto):
        p = self.p
        p.trabajo["texto"] = texto
        p.decir(texto)

    def _ir(self, l, clave):
        """Marca el tramo siguiente hacia l, con su plazo y lo que puede pasar por el camino."""
        p, s = self.p, self.s
        s.update(lugar=l, plazo=self._plazo(l), tarde=False, avisos=set(), misa=0.0)
        texto = AJ.frase(clave, difunto=s["difunto"], lugar=l.nombre)
        if s["region"] and l.mapa != p.mundo.id:
            texto = AJ.frase("frases_region", difunto=s["difunto"], lugar=l.nombre, localidad=p.mapas[l.mapa].nombre)
        p.trabajo["texto"] = texto
        p.gps_a_lugar(l, auto=True, callar=True)
        return texto

    # ------------------------------------------------------------------ cada fotograma (trabajos.actualizar_trabajo)
    def paso(self, dt):
        p, s = self.p, self.s
        if s is None or not self.de_servicio():
            return
        s["t"] += dt
        v = p.j.veh
        seg = accesibilidad.reloj(p, dt)
        if s["fase"] != "misa" and s["evento"] != "casa_espera":
            antes = s["plazo"]
            s["plazo"] -= seg
            meta = (s.get("volver") if s["fase"] in ("desvio", "casa") else None) or s["lugar"]     # en un desvío, a donde se va de verdad
            for marca in (60, 30):
                if antes > marca >= s["plazo"] and marca not in s["avisos"]:
                    s["avisos"].add(marca)
                    p.decir(AJ.frase("frases_plazo", seg=marca, lugar=meta.nombre))
            if s["plazo"] <= 0 and not s["tarde"]:
                s["tarde"] = True
                p.son("reloj", cat="interfaz")
                p.decir(AJ.frase("frases_tarde", lugar=meta.nombre))
        if s["fase"] != "recoger" and v is not None:
            self._vigilar(v, dt)
        self._evento_paso(dt)
        fase = s["fase"]
        if fase == "recoger" and self._cerca(s["lugar"]):
            self._cargar()
        elif fase == "desvio" and self._cerca(s["lugar"], AJ("radio") * 1.5):
            p.decir(AJ.frase("frases_desvio_hecho", lugar=s["volver"].nombre))
            s["fase"], s["evento"] = s.pop("fase_volver", "llevar"), None
            s["lugar"] = s["volver"]
            p.trabajo["texto"] = AJ.frase("frases_desvio_hecho", lugar=s["lugar"].nombre)
            p.gps_a_lugar(s["lugar"], auto=True, callar=True)
        elif fase == "casa":
            if self._cerca(s["lugar"], AJ("radio") * 1.5):
                if s["evento"] != "casa_espera":
                    s["evento"] = "casa_espera"
                    s["espera"] = 0.0
                    p.son(_son("sonidos_casa") or "timbre", cat="interfaz", vol=0.4)
                    p.decir(AJ.frase("frases_casa_llegas", difunto=s["difunto"]))
                s["espera"] += seg
                if s["espera"] >= AJ("casa_seg"):
                    s["propina"] += AJ.entero("propina_casa")
                    s["fase"], s["evento"] = "llevar", "hecho"
                    s["lugar"] = s["volver"]
                    p.decir(AJ.frase("frases_casa_hecho", lugar=s["lugar"].nombre))
                    p.trabajo["texto"] = AJ.frase("frases_a_cementerio", difunto=s["difunto"], lugar=s["lugar"].nombre)
                    p.gps_a_lugar(s["lugar"], auto=True, callar=True)
        elif fase == "llevar" and self._cerca(s["lugar"]):
            self._llegar()
        elif fase == "misa":
            self._misa(seg)

    def _cargar(self):
        p, s = self.p, self.s
        p.son(_son("sonidos_cargar") or "coche_funebre", cat="interfaz", vol=0.7)
        p.pas_trabajo(p.trabajo.get("veh") or p.j.veh, "ambulancia")     # el portón de atrás (pasajeros.py)
        s["fase"] = "llevar"
        destino = s["ruta"][0]
        clave = "frases_a_iglesia" if (len(s["ruta"]) > 1 and not s["region"]) else "frases_a_cementerio"
        texto = self._ir(destino, clave)
        p.decir(AJ.frase("frases_cargado", difunto=s["difunto"], lugar=destino.nombre) + " " + texto)
        if p.lluvia:
            p.decir(AJ.frase("frases_lluvia"))
        p.decir(AJ.frase("frases_velocidad", kmh=int(round(self.limite() * 3.6))))
        self._quizas_evento()

    def _llegar(self):
        p, s = self.p, self.s
        l = s["ruta"].pop(0)
        if s["ruta"]:                                            # la iglesia: el funeral, parado
            s["fase"], s["misa"], s["iglesia"] = "misa", 0.0, l
            for nombre in AJ.lista("sonidos_misa")[:1]:
                p.son(nombre, cat="interfaz", vol=0.6)
            p.decir(AJ.frase("frases_misa", lugar=l.nombre))
            return
        self._entierro(l)

    def _misa(self, seg):
        p, s = self.p, self.s
        l = s["iglesia"]
        if not self._cerca(l, AJ("radio") * 2):
            s["calma"] = max(0.0, s["calma"] - AJ("irse_resta") * self._peso())
            s["faltas"]["irse"] = s["faltas"].get("irse", 0) + 1
            p.son("error", cat="interfaz")
            p.decir(AJ.frase("frases_te_vas"))
            return self._tras_misa()
        antes = s["misa"]
        s["misa"] += seg
        sonidos = AJ.lista("sonidos_misa")
        tramo = AJ("misa_seg") / max(1, len(sonidos))
        for k, nombre in enumerate(sonidos[1:], 1):
            if antes < tramo * k <= s["misa"]:
                p.son(nombre, cat="interfaz", vol=0.5)
        if s["misa"] >= AJ("misa_seg"):
            self._tras_misa()

    def _tras_misa(self):
        p, s = self.p, self.s
        destino = s["ruta"][0]
        s["fase"] = "llevar"
        texto = self._ir(destino, "frases_a_cementerio")
        if s["misa"] >= AJ("misa_seg"):
            p.decir(AJ.frase("frases_misa_fin", lugar=destino.nombre))
        else:
            p.decir(texto)
        self._quizas_evento()

    def _entierro(self, l):
        p, s = self.p, self.s
        p.son(_son("sonidos_entierro") or "toque_difuntos", cat="interfaz", vol=0.7)
        p.decir(AJ.frase("frases_entierro", lugar=l.nombre, difunto=s["difunto"]))
        paga, calma = self.paga()
        st = self.st()
        st["servicios"] += 1
        st["region"] += 1 if s["region"] else 0
        st["impecables"] += 1 if calma >= AJ("impecable") else 0
        st["tarde"] += 1 if s["tarde"] else 0
        texto = AJ.frase("frases_cobro", calma=self.calma_txt(calma), tarde=AJ.frase("frases_tarde_cobro") if s["tarde"] else "")
        self.s = None
        p._cobrar(paga, texto)                                   # la paga del oficio, el rango y el contrato fijo (trabajos.py)
        if p.trabajo and p.trabajo.get("tipo") == TIPO:
            self.nuevo()

    # ------------------------------------------------------------------ la paga
    def paga(self):
        """(euros, calma) del servicio de ahora: la paga de su ruta por la calma, menos el retraso, más la propina."""
        s = self.s
        base = AJ("paga_region") if s["region"] else AJ("paga")
        calma = max(0.0, min(100.0, s["calma"]))
        f = max(AJ("calma_min_pct"), calma) / 100.0
        if s["tarde"]:
            f *= max(0.0, 1.0 - AJ("tarde_pct") / 100.0)
        return int(round(base * f)) + int(s["propina"]), calma

    def calma_txt(self, calma):
        if calma >= AJ("impecable"):
            return AJ.frase("calma_impecable")
        if calma >= 70:
            return AJ.frase("calma_tranquila")
        if calma >= 40:
            return AJ.frase("calma_sobresaltos")
        return AJ.frase("calma_brusca")

    def _peso(self):
        return {"exigente": AJ("exigente_pct"), "tranquilo": AJ("tranquilo_pct")}.get(self.modo(), 100.0) / 100.0

    # ------------------------------------------------------------------ la calma
    def falta(self, tipo):
        """Una brusquedad con el ataúd dentro: baja la calma y la familia reacciona (sin repetirse a cada momento)."""
        s = self.s
        if s is None or s["fase"] == "recoger":
            return
        s["calma"] = max(0.0, s["calma"] - AJ(tipo + "_resta") * self._peso())
        s["faltas"][tipo] = s["faltas"].get(tipo, 0) + 1
        if s["t"] - s["t_aviso"] >= AJ("aviso_seg"):
            s["t_aviso"] = s["t"]
            self.p.decir(AJ.frase("frases_" + tipo))

    def _al_claxon(self, veh=None, **_):
        if self.de_servicio() and veh is self.p.trabajo.get("veh"):
            self.falta("claxon")

    def _vigilar(self, v, dt):
        p, s = self.p, self.s
        f = getattr(p, "t_frenazo", None)
        if f is not None and f != s["frenazo"]:
            s["frenazo"] = f
            self.falta("frenazo")
        salud = float(getattr(v, "salud", 0.0))
        if salud < s["salud"] - 0.5 and s["t"] - s.get("t_golpe", -99.0) >= 1.0:      # un choque que dura varios fotogramas cuenta una vez
            s["t_golpe"] = s["t"]
            self.falta("golpe")
        s["salud"] = salud
        if abs(v.vel) > self.limite() + 0.5:
            s["t_rapido"] += dt
            while s["t_rapido"] >= 1.0:
                s["t_rapido"] -= 1.0
                self.falta("rapido")
        else:
            s["t_rapido"] = 0.0
        if abs(v.vel) > 2.5 and AJ("cortejo_seg"):
            s["t_cortejo"] += dt
            if s["t_cortejo"] >= AJ("cortejo_seg"):              # los coches de la familia, detrás
                s["t_cortejo"] = 0.0
                nombre = _son("sonidos_cortejo")
                if nombre:
                    p.son(nombre, cat="interfaz", vol=0.15)

    # ------------------------------------------------------------------ lo que pasa por el camino
    def _quizas_evento(self):
        """Al salir hacia la iglesia o el cementerio, como mucho una cosa por servicio."""
        p, s = self.p, self.s
        if s.get("hubo") or s["lugar"].mapa != p.mundo.id:
            return
        r = _AZAR.random() * 100
        a, o, c = AJ("atasco_pct"), AJ("obra_pct"), AJ("casa_pct")
        if r < a:
            s["hubo"] = True
            s["evento"] = "atasco"
            s["t_atasco"] = _AZAR.uniform(4.0, 10.0)
        elif r < a + o:
            s["hubo"] = True
            self._obra()
        elif r < a + o + c:
            s["hubo"] = True
            self._casa_pide()

    def _evento_paso(self, dt):
        p, s = self.p, self.s
        if s["evento"] == "atasco":
            s["t_atasco"] -= dt
            if s["t_atasco"] <= 0:
                s["evento"] = "hecho"
                s["plazo"] += AJ("atasco_seg")
                p.son(_son("sonidos_atasco") or "claxon_lejano", cat="interfaz", vol=0.5)
                p.decir(AJ.frase("frases_atasco"))

    def _desvio_lugar(self, cerca_de):
        p = self.p
        x, y = p.pos()
        cand = [l for l in p.mundo.lugares.values() if l.tipo not in ("salida", "muelle", "embarcadero") and "xy" not in l.d and l is not cerca_de
                and 60 <= math.hypot(l.x - x, l.y - y) <= 400]
        return _AZAR.choice(cand) if cand else None

    def _obra(self):
        p, s = self.p, self.s
        w = self._desvio_lugar(s["lugar"])
        if w is None:
            return
        p.son(_son("sonidos_obra") or "lugar_obra", cat="interfaz", vol=0.5)
        s["volver"], s["fase_volver"] = s["lugar"], s["fase"]
        s["fase"], s["lugar"], s["evento"] = "desvio", w, "obra"
        s["plazo"] += self._por_el_rodeo(w, s["volver"])
        texto = AJ.frase("frases_obra", lugar=w.nombre)
        p.trabajo["texto"] = texto
        p.decir(texto)
        p.gps_a_lugar(w, auto=True, callar=True)

    def _casa_pide(self):
        p, s = self.p, self.s
        w = self._desvio_lugar(s["lugar"])
        if w is None or s["fase"] != "llevar":
            return
        app = p.app
        hecho = [False]

        def si():
            hecho[0] = True
            app.cerrar(m)
            s["volver"], s["fase"], s["lugar"], s["evento"] = s["lugar"], "casa", w, "casa"
            s["plazo"] += self._por_el_rodeo(w, s["volver"])
            p.trabajo["texto"] = AJ.frase("frases_casa_pide", lugar=w.nombre)
            p.gps_a_lugar(w, auto=True, callar=True)
            p.decir(tr("Vamos a la casa, junto a {lugar}.").format(lugar=w.nombre))

        def no():
            if not hecho[0]:
                hecho[0] = True
                p.decir(AJ.frase("frases_casa_no"))

        def no_y_cerrar():
            no()
            app.cerrar(m)
        m = Menu(app, AJ.frase("frases_casa_pide", lugar=w.nombre),
                 [Opcion(tr("Sí, pasamos por su casa"), si, ayuda=tr("Te desvías un poco, paras unos segundos delante de la casa y la familia te deja una propina. "
                                                                  "Te dan algo más de tiempo.")),
                  Opcion(tr("No, seguimos"), no_y_cerrar, ayuda=tr("Sigues hacia el destino. También con Escape."))], al_cerrar=no)
        app.abrir(m)
