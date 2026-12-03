"""La calle habla: rumores con versiones por barrio, y los familiares de tus víctimas (1.8.3). Opción «Rumores de la
calle» (Opciones, La calle: gente, policía y bandas): nunca, pocos, normal o muchos.

- Lo que haces (cada suceso con rumor en los datos) se cuenta por la calle, y no igual en todas partes: en unos barrios
  lo exageran («dicen que mató a tres»), en otros lo suavizan («fue un accidente») y en otros lo cuentan tal cual. Cada
  barrio tiene su forma de contar, distinta en cada partida (o la que digan los datos). Se oye en la charla de la gente
  al pasar, cuando preguntas qué se cuenta (la J), en la peluquería, en el taxi y en El Muelle. Cuanta más gente
  conozcas (tus conocidos), más te enteras. Se olvida poco a poco, cada medianoche.
- Además de lo tuyo, corren chismes de las bandas: uno se puede vender a otra banda (mejora tu relación con ella; si se
  enteran, la del chisme te lo guarda). Lo que se dice de ti se puede desmentir, con más éxito cuanto mejor te ven.
- Si hieres o matas a alguien de la calle que tiene familia, días después puede aparecer un familiar buscándote para
  vengarse, o negarse a atenderte en el local donde trabaja.
En un servidor en línea no hay nada de esto.

Los números y las frases están en data/datos/crimen_memoria.json (sección rumores_calle); las versiones de cada suceso,
en sucesos_crimen.
"""
from .i18n import tr
import math
import random

from . import gente as G
from .ajustes import Ajustes
from .crimen_memoria import SUCESOS, huecos, may, activo_aqui

AJ = Ajustes("rumores_calle", {
    "pocos_prob": 35, "normal_prob": 70, "muchos_prob": 100, "maximo": 12, "olvido_dia": 18, "olvido_muchos": 0.7, "olvido_pocos": 1.5,
    "charla_prob": 25, "conocido_prob": 3, "conocido_max": 40, "exagera_pct": 40, "suaviza_pct": 30, "exagera_min": 2, "exagera_max": 4,
    "fama_nombre": 30, "chismes_dia": 2, "venta_rep": 10, "venta_euros": 60, "venta_pillado": 20, "venta_pillado_rep": 15,
    "desmentir_base": 30, "desmentir_prestigio": 50, "desmentir_quita": 70, "desmentir_coste": 0,
    "familia_pocos": 20, "familia_normal": 40, "familia_muchos": 65, "familia_herido": 40, "familia_dias_min": 2, "familia_dias_max": 5,
    "familia_venganza": 60, "familia_dura": 6, "familia_prob_minuto": 20,
}, {
    "barrios_exageran": [], "barrios_suavizan": [], "barrios_fieles": [],
    "tu_h": [tr("un tipo de fuera")], "tu_m": [tr("una tipa de fuera")],
    "parentescos": [tr("h=hermano"), tr("m=hermana"), tr("m=madre"), tr("h=padre"), tr("h=hijo"), tr("m=hija")],
    "chismes": [tr("Dicen que {banda} guarda armas en {barrio}."), tr("Se comenta que {banda} le debe dinero a {otra}.")],
    "frases_paso": [tr("Al pasar oyes a alguien: «{rumor}»")],
    "frases_peluquero": [tr("Mientras te corta, quien te atiende baja la voz: «{rumor}»")],
    "frases_taxista": [tr("El taxista te da conversación por el camino: «{rumor}»")],
    "frases_venta_ok": [tr("Le cuentas a {banda} lo que se dice: «{chisme}». Toman nota y te dan {euros} euros.")],
    "frases_venta_pillado": [tr("{otra} se ha enterado de que vas contando sus cosas a {banda}. No lo olvidarán.")],
    "frases_desmentir_ok": [tr("Cuentas tu versión a quien quiere oírla. En {donde} ya casi nadie se lo cree.")],
    "frases_desmentir_no": [tr("Intentas desmentirlo, pero nadie te cree: hasta parece que lo confirmas.")],
    "frases_venganza": [tr("¡Tú! ¡Tú le hiciste aquello a mi {parentesco}, {victima}, en {donde}! ¡Esto lo pagas!")],
    "frases_venganza_aviso": [tr("Alguien grita tu nombre a tu espalda: {quien} viene a por ti.")],
    "frases_rechazo": [tr("{quien} te reconoce y se cruza de brazos: «Tú le hiciste daño a mi {parentesco}, {victima}. Aquí no te atiendo»."),],
    "frases_rumor_familia": [tr("Dicen que {quien} anda preguntando por ti. Algo de su {parentesco}, {victima}.")],
}, cero=("conocido_prob", "charla_prob", "exagera_pct", "suaviza_pct", "venta_pillado", "venta_pillado_rep", "desmentir_coste",
         "familia_pocos", "familia_normal", "familia_muchos", "familia_herido", "familia_venganza", "fama_nombre", "chismes_dia"))

VERSIONES = ("fiel", "exagera", "suaviza")


def nivel(p):
    n = p.cfg["rumores_calle"]
    return "nunca" if not activo_aqui(p) or n not in ("pocos", "normal", "muchos") else n


class Rumores:
    """Mixin de Partida."""

    def ru_lista(self):
        return [r for r in self.cm()["rumores"] if isinstance(r, dict) and float(r.get("fuerza", 0)) > 0]

    # ------------------------------------------------------------------ nace un rumor
    def ru_nacer(self, s, b, n=1, x=None, y=None, lugar=None):
        nv = nivel(self)
        if nv == "nunca" or not s.get("rumor") or b is None:
            return None
        hoy = self.cm()["hoy_rumor"]
        if hoy.get(s["id"]) == self.dia:                         # uno por suceso y día: no todo lo que haces es noticia
            return None
        if random.random() * 100 >= AJ(nv + "_prob"):
            return None
        hoy[s["id"]] = self.dia
        r = {"id": self.cm_id(), "suceso": s["id"], "dia": self.dia, "barrio": b["id"], "donde": b["nombre"], "mapa": self.mundo.id,
             "n": max(1, int(n)), "fuerza": 100.0, "desmentido": False}
        lista = self.cm()["rumores"]
        lista.append(r)
        del lista[:-AJ.entero("maximo")]
        return r

    def ru_version(self, barrio_id):
        """Cómo cuenta las cosas un barrio: tal cual, exagerando o suavizando. Lo dicen los datos o, si no, cada partida."""
        for v, clave in (("exagera", "barrios_exageran"), ("suaviza", "barrios_suavizan"), ("fiel", "barrios_fieles")):
            if barrio_id in AJ.lista(clave):
                return v
        rng = random.Random(f"{getattr(self.j, 'semilla', 0)}-version-{barrio_id}")
        x = rng.random() * 100
        return "exagera" if x < AJ("exagera_pct") else "suaviza" if x < AJ("exagera_pct") + AJ("suaviza_pct") else "fiel"

    def ru_tu(self):
        """Cómo te llaman: por tu nombre si tienes fama; si no, «un tipo de fuera»."""
        if self.j.reputacion >= AJ("fama_nombre"):
            return self.j.nombre
        return AJ.frase("tu_m" if getattr(self.j, "genero", "h") == "m" else "tu_h")

    def ru_texto(self, r, barrio_id=None):
        """El rumor tal como se cuenta en un barrio."""
        s = SUCESOS.get(r.get("suceso"))
        if s is None:
            return ""
        v = self.ru_version(barrio_id or r.get("barrio"))
        if r.get("desmentido") and v == "exagera":
            v = "fiel"
        frases = s.get("frases_" + v) or s.get("frases_fiel") or []
        if not frases:
            return ""
        rng = random.Random(f"{r['id']}-{barrio_id}")
        n = int(r.get("n", 1))
        if v == "exagera":
            n = max(n + 1, n * rng.randint(*sorted((AJ.entero("exagera_min"), AJ.entero("exagera_max")))))
        return huecos(rng.choice(frases), getattr(self.j, "genero", "h"), tu=self.ru_tu(), donde=r.get("donde", ""), n=n)

    # ------------------------------------------------------------------ los chismes de las bandas
    def ru_chismes(self):
        d = self.cm()
        c = d["chismes"]
        if c.get("dia") != self.dia:
            bandas = [b for b in G.nombres_bandas() if b != self.j.banda_nombre]
            lista = []
            rng = random.Random(f"{getattr(self.j, 'semilla', 0)}-chismes-{self.dia}")
            barrios = [b["nombre"] for b in getattr(self.mundo, "barrios", []) or []] or [self.mundo.nombre]
            for _ in range(AJ.entero("chismes_dia") if len(bandas) >= 2 else 0):
                banda, otra = rng.sample(bandas, 2)
                lista.append({"banda": banda, "otra": otra, "texto": rng.choice(AJ.lista("chismes")).replace("{banda}", banda).replace("{otra}", otra)
                              .replace("{barrio}", rng.choice(barrios)), "vendido": False})
            d["chismes"] = c = {"dia": self.dia, "lista": lista}
        return [x for x in c.get("lista", []) if isinstance(x, dict)]

    # ------------------------------------------------------------------ oírlos
    def ru_prob_oir(self):
        """Probabilidad de que la gente hable de algo que te interesa: más cuanta más gente conoces."""
        return min(100.0, AJ("charla_prob") + min(AJ("conocido_max"), AJ("conocido_prob") * len(getattr(self.j, "conocidos", []) or [])))

    def ru_algo(self, rng=random, chismes=True):
        """Algo que se cuenta aquí: un rumor tuyo (con la versión de este barrio), lo que dicen de un receptador, un chisme
        de bandas o que un familiar te busca. Cadena vacía si no hay nada."""
        if nivel(self) == "nunca":
            return ""
        b = self.cm_barrio()
        bid = b["id"] if b else None
        cand = []
        for r in self.ru_lista():
            if r.get("mapa") == self.mundo.id or rng.random() < 0.3:
                cand.append((float(r["fuerza"]), lambda r=r: self.ru_texto(r, bid)))
        for c in (self.ru_chismes() if chismes else []):
            cand.append((25.0, lambda c=c: c["texto"]))
        pista = self.ms_pista_txt(rng) if hasattr(self, "ms_pista_txt") else ""
        if pista:
            cand.append((30.0, lambda: pista))
        for f in self.cm()["familiares"]:
            if isinstance(f, dict) and f.get("estado") == "busca":
                cand.append((40.0, lambda f=f: huecos(AJ.frase("frases_rumor_familia"), f.get("genero", "h"), quien=f["nombre"], parentesco=f["parentesco"], victima=f["victima"])))
        if not cand:
            return ""
        total = sum(w for w, _f in cand)
        x = rng.random() * total
        for w, f in cand:
            x -= w
            if x <= 0:
                return f()
        return cand[-1][1]()

    def ru_de_paso(self):
        """calle.frase_de_paso: a veces, lo que oyes al pasar junto a dos personas es un rumor."""
        if nivel(self) == "nunca" or random.random() * 100 >= self.ru_prob_oir():
            return ""
        t = self.ru_algo(chismes=False)                          # al pasar, lo que se dice de ti; los chismes, preguntando
        return AJ.frase("frases_paso", rumor=t) if t else ""

    def ru_contexto(self, clave):
        """Para la peluquería y el taxi: la frase con el rumor, o vacío."""
        if nivel(self) == "nunca" or random.random() * 100 >= max(50.0, self.ru_prob_oir()):
            return ""
        t = self.ru_algo()
        return AJ.frase(clave, rumor=t) if t else ""

    def ru_charla(self):
        """charla.rumor (la J, «qué se cuenta»): lo que se puede contar de esto."""
        t = self.ru_algo() if nivel(self) != "nunca" else ""
        return [t, t] if t else []

    def ru_muro(self, rng):
        """vida_protagonista.vp_muro: El Muelle también se hace eco."""
        if nivel(self) == "nunca":
            return []
        out = []
        for _ in range(2):
            t = self.ru_algo(rng)
            if t and t not in out:
                out.append(t)
        return out

    # ------------------------------------------------------------------ venderlos y desmentirlos
    def ru_vender(self, c, banda):
        """Vendes un chisme a una banda: te llevas bien con ella; la del chisme, si se entera, te lo guarda."""
        if c.get("vendido"):
            self.app.son("error")
            self.decir(tr("Ese chisme ya lo has vendido."), True)
            return False
        c["vendido"] = True
        euros = AJ.entero("venta_euros")
        self.cambiar_rep_banda(banda, AJ("venta_rep"))
        if euros:
            self.dar_dinero(euros)
        self.son("trato", cat="interfaz", vol=0.6)
        self.decir(AJ.frase("frases_venta_ok", banda=banda, chisme=c["texto"], euros=euros), True)
        if c.get("banda") != banda and random.random() * 100 < AJ("venta_pillado"):
            quien = c.get("banda")
            self.cambiar_rep_banda(quien, -AJ("venta_pillado_rep"))
            self.decir(AJ.frase("frases_venta_pillado", banda=banda, otra=quien))
        return True

    def ru_prob_desmentir(self):
        return max(5.0, min(95.0, AJ("desmentir_base") + AJ("desmentir_prestigio") * self.j.ciudadania / 100.0))

    def ru_desmentir(self, r):
        if r.get("desmentido"):
            self.app.son("error")
            self.decir(tr("Eso ya lo has desmentido."), True)
            return False
        coste = AJ.entero("desmentir_coste")
        if coste and not self.pagar(coste):
            return False
        self.pasar_horas(1)
        r["desmentido"] = True
        if random.random() * 100 < self.ru_prob_desmentir():
            r["fuerza"] = max(0.0, float(r["fuerza"]) * (1 - AJ("desmentir_quita") / 100.0))
            self.decir(AJ.frase("frases_desmentir_ok", donde=r.get("donde", "")), True)
            return True
        r["fuerza"] = min(100.0, float(r["fuerza"]) + 15)
        self.decir(AJ.frase("frases_desmentir_no"), True)
        return False

    # ------------------------------------------------------------------ la familia de la víctima
    def ru_familia(self, victima, s, x, y):
        nv = nivel(self)
        if nv == "nunca" or getattr(victima, "tipo", "") != "civil":
            return None
        prob = AJ("familia_" + nv) * (1.0 if victima.muerto else AJ("familia_herido") / 100.0)
        if random.random() * 100 >= prob:
            return None
        from .charla import ficha
        f = ficha(victima)
        pares = []
        for t in AJ.lista("parentescos"):
            if "=" in t:                                         # «h=hermano»: delante, si es hombre (h) o mujer (m)
                g, k = t.split("=", 1)
                pares.append((k.strip(), "m" if g.strip() == "m" else "h"))
        parentesco, g = random.choice(pares or [(tr("hermano"), "h")])
        nombre = f"{random.choice(G.nombres(g))} {f.get('apellido', random.choice(G.lista('apellidos')))}"
        donde = self.cm_donde(x, y)
        venganza = random.random() * 100 < AJ("familia_venganza")
        fam = {"id": self.cm_id(), "nombre": nombre, "genero": g, "parentesco": parentesco, "victima": f"{f.get('nombre', '')} {f.get('apellido', '')}".strip(),
               "muerto": bool(victima.muerto), "donde": donde, "tipo": "venganza" if venganza else "rechazo", "estado": "espera",
               "dia": self.dia + random.randint(*sorted((AJ.entero("familia_dias_min"), AJ.entero("familia_dias_max")))), "lugar": ""}
        if not venganza:
            from .honrado import COMERCIOS
            b = self.cm_barrio(x, y)
            locales = [l for l in self.mundo.lugares.values() if l.tipo in COMERCIOS and b and self.mundo.barrio(l.x, l.y)["id"] == b["id"]]
            if not locales:
                locales = [l for l in self.mundo.lugares.values() if l.tipo in COMERCIOS]
            if not locales:
                return None
            fam["lugar"] = random.choice(locales).id
        lista = self.cm()["familiares"]
        lista.append(fam)
        del lista[:-10]
        return fam

    def ru_revisar(self):
        """El familiar que te busca: su día ha llegado y estás por la calle."""
        if nivel(self) == "nunca" or self.mision or self.trabajo or self.mundo.tipo not in ("ciudad", "pueblo") or self.j.estrellas:
            return
        for f in self.cm()["familiares"]:
            if not isinstance(f, dict):
                continue
            if f.get("estado") == "espera" and self.dia >= int(f.get("dia", 0)):
                f["estado"] = "busca"
            if f.get("estado") == "busca" and self.dia > int(f.get("dia", 0)) + AJ.entero("familia_dura"):
                f["estado"] = "pasado"
            if f.get("estado") != "busca" or f.get("tipo") != "venganza":
                continue
            if self.t - getattr(self, "_ru_t_fam", -999.0) < 60:
                return
            self._ru_t_fam = self.t
            if random.random() * 100 >= AJ("familia_prob_minuto"):
                return
            self._ru_venganza(f)
            return

    def _ru_venganza(self, f):
        f["estado"] = "vino"
        nombre = tr("{n}, {parentesco} de {victima}").format(n=f["nombre"], parentesco=f["parentesco"], victima=f["victima"])
        gente = self.mandar_enemigos("maton", 1, tag="familiar", nombre=nombre)
        for e in gente:
            e.tono = 1.3 if f.get("genero") == "m" else 0.9
            e.frases = [huecos(AJ.frase("frases_venganza"), f.get("genero", "h"), parentesco=f["parentesco"], victima=f["victima"], donde=f.get("donde", ""))]
            e.ha_gritado = False
        self.son("grito", vol=0.7, tono=1.3 if f.get("genero") == "m" else 0.9)
        self.decir(huecos(AJ.frase("frases_venganza_aviso"), f.get("genero", "h"), quien=nombre), True)
        return gente

    def ru_familiar_niega(self, l):
        """honrado.hon_negativa: en el local donde trabaja el familiar de tu víctima, no te atienden."""
        if nivel(self) == "nunca":
            return False
        f = next((f for f in self.cm()["familiares"] if isinstance(f, dict) and f.get("tipo") == "rechazo" and f.get("estado") == "busca"
                  and f.get("lugar") == l.id), None)
        if f is None:
            return False
        self.app.son("error")
        self.decir(f"{l.nombre}. " + huecos(AJ.frase("frases_rechazo"), f.get("genero", "h"), quien=f["nombre"], parentesco=f["parentesco"], victima=f["victima"]), True)
        return True

    # ------------------------------------------------------------------ cada medianoche: se olvida
    def dia_rumores(self):
        nv = nivel(self)
        if nv == "nunca":
            return
        f = AJ("olvido_muchos") if nv == "muchos" else AJ("olvido_pocos") if nv == "pocos" else 1.0
        d = self.cm()
        for r in d["rumores"]:
            if isinstance(r, dict):
                r["fuerza"] = max(0.0, float(r.get("fuerza", 0)) - AJ("olvido_dia") * f)
        d["rumores"] = [r for r in d["rumores"] if isinstance(r, dict) and r.get("fuerza", 0) > 0]
        d["familiares"] = [x for x in d["familiares"] if isinstance(x, dict) and x.get("estado") not in ("pasado", "vino")]

    def ru_fuerza_txt(self, r):
        f = float(r.get("fuerza", 0))
        return tr("se habla mucho") if f >= 70 else tr("se comenta") if f >= 35 else tr("ya casi se ha olvidado")
