"""Los rivales que te recuerdan (1.8.3). Opción «Rivales que te recuerdan» (Opciones, La calle: gente, policía y bandas).

Un enemigo al que hieres (un pandillero, un sicario, un policía corrupto) y que sale vivo del encuentro (huye, se queda
atrás herido, lo dejas ir, se acaba la misión) puede convertirse en tu rival: tiene nombre, su voz de siempre y un
apodo que nace de cómo acabó aquello (con un tiro, un navajazo, un atropello, una explosión), sacado de una tabla de
los datos. Vuelve más tarde: en un tiroteo de barrio, en un golpe o una misión, por la calle de noche, o en el patio
de la cárcel. Al aparecer suena su sintonía y, al tenerte cerca, te dice una frase que recuerda el sitio y lo que
pasó. En el móvil, en La calle y la policía, «Quién te la tiene jurada» dice lo que se sabe de cada uno. Si lo vences
de forma definitiva, se acaba; si te vuelve a ganar (sale vivo otra vez), crece su fama. No hay jerarquías ni ascensos:
solo la memoria del encuentro y lo que hay entre vosotros. En un servidor en línea no hay rivales.

El contenido (números, frases, apodos por cómo acabó y clases de rival) está en data/datos/crimen_memoria.json
(secciones rivales, apodos_rival y clases_rival).
"""
from .i18n import tr
import random

from . import gente as G
from .ajustes import Ajustes
from .crimen_memoria import huecos, may, activo_aqui

AJ = Ajustes("rivales", {
    "pocos_prob": 25, "normal_prob": 45, "muchos_prob": 75, "pocos_max": 2, "normal_max": 4, "muchos_max": 7,
    "vuelve_min": 2, "vuelve_max": 5, "noche_prob": 6, "noche_desde": 21, "noche_hasta": 6, "mision_prob": 40, "carcel_prob": 35,
    "lejos_metros": 90, "salud_extra": 25, "fama_salud": 10, "acompanantes_max": 2, "carcel_dano": 10, "carcel_animo": 5,
    "vence_fama": 2, "gana_animo": 3,
}, {
    "armas_corte": ["navaja", "machete", "katana", "hacha"],
    "frases_nace": [tr("{n} se te ha escapado con vida. No lo va a olvidar: desde hoy te la tiene jurad{o}. Le llamarán {apodo}.")],
    "frases_aparece": [tr("Suena una música que ya conoces: {n}, {apodo}, está aquí.")],
    "frases_vence": [tr("{n}, {apodo}, no se levanta. Se acabó lo que había entre vosotros.")],
    "frases_gana": [tr("{n}, {apodo}, se te ha vuelto a escapar. En la calle se habla de {el}: su fama crece.")],
    "frases_fama": [tr("Y ya van {veces}.")],
    "frases_carcel": [tr("En el patio, alguien te corta el paso: es {n}, {apodo}. Te da un empujón contra la valla."),
                      tr("{n}, {apodo}, también está dentro. Te busca en el patio y te deja un recuerdo en las costillas.")],
}, cero=("noche_prob", "mision_prob", "carcel_prob", "salud_extra", "fama_salud", "acompanantes_max", "carcel_dano", "carcel_animo", "vence_fama", "gana_animo"))

# Cómo acabó el encuentro: {"id", "que" (lo que le hiciste), "apodos_h", "apodos_m", "frases" (lo que dice al volver:
# {donde}, {dias}, {tu}, {apodo})}. Ids que usa el juego: bala, navaja, golpe, atropello, explosion y sucesion.
APODOS_SERIE = [
    {"id": "bala", "que": tr("le metiste un tiro"), "apodos_h": [tr("el Agujereado")], "apodos_m": [tr("la Agujereada")],
     "frases": [tr("¿Te acuerdas de {donde}? Todavía llevo tu bala dentro.")]},
    {"id": "golpe", "que": tr("le diste una paliza"), "apodos_h": [tr("el Chato")], "apodos_m": [tr("la Chata")],
     "frases": [tr("Desde {donde} no respiro bien por la nariz. Hoy me la cobro.")]},
]
APODOS = {a["id"]: dict(a) for a in APODOS_SERIE}
# Qué enemigos pueden ser rivales: {"id", "nombre_h", "nombre_m", "tipos" (tipo de persona: banda, enemigo, policia), "tipo_enemigo" (con qué vuelve)}
CLASES_SERIE = [
    {"id": "banda", "nombre_h": tr("pandillero"), "nombre_m": tr("pandillera"), "tipos": ["banda"], "tipo_enemigo": "pandillero_duro"},
    {"id": "sicario", "nombre_h": tr("sicario"), "nombre_m": tr("sicaria"), "tipos": ["enemigo"], "tipo_enemigo": "sicario"},
    {"id": "policia", "nombre_h": tr("policía corrupto"), "nombre_m": tr("policía corrupta"), "tipos": ["policia"], "tipo_enemigo": "maton"},
]
CLASES = [dict(c) for c in CLASES_SERIE]


def _textos(v):
    return [str(x) for x in v if str(x).strip()] if isinstance(v, list) else []


def configurar(datos):
    lista = [a for a in (datos.get("apodos_rival") or []) if isinstance(a, dict) and a.get("id")]
    APODOS.clear()
    for a in (lista or APODOS_SERIE):
        APODOS[str(a["id"])] = {"id": str(a["id"]), "que": str(a.get("que") or ""), "apodos_h": _textos(a.get("apodos_h")) or [tr("el Marcado")],
                                "apodos_m": _textos(a.get("apodos_m")) or [tr("la Marcada")], "frases": _textos(a.get("frases"))}
    cl = [c for c in (datos.get("clases_rival") or []) if isinstance(c, dict) and c.get("id") and _textos(c.get("tipos"))]
    CLASES[:] = [{"id": str(c["id"]), "nombre_h": str(c.get("nombre_h") or c["id"]), "nombre_m": str(c.get("nombre_m") or c.get("nombre_h") or c["id"]),
                  "tipos": _textos(c.get("tipos")), "tipo_enemigo": str(c.get("tipo_enemigo") or "")} for c in cl] or [dict(c) for c in CLASES_SERIE]


def nivel(p):
    n = p.cfg["rivales"]
    return "nunca" if not activo_aqui(p) or n not in ("pocos", "normal", "muchos") else n


def clase_de(persona):
    return next((c for c in CLASES if persona.tipo in c["tipos"]), None)


class Rivales:
    """Mixin de Partida."""

    def rv_lista(self, todos=False):
        return [r for r in self.cm()["rivales"] if isinstance(r, dict) and (todos or r.get("estado") == "activo")]

    def rv_get(self, rid):
        return next((r for r in self.cm()["rivales"] if isinstance(r, dict) and r.get("id") == rid), None)

    def _rv_vigilados(self):
        v = getattr(self, "_rv_vig", None)
        if v is None:
            v = self._rv_vig = []
        return v

    # ------------------------------------------------------------------ nace un rival
    def rv_herido(self, persona, atropello=False):
        """combate.danar_persona: has herido a un enemigo que sigue vivo. Se le vigila por si sale vivo del encuentro."""
        if nivel(self) == "nunca" or getattr(persona, "inofensivo", False) or getattr(persona, "deportivo", False) or clase_de(persona) is None:
            return
        if atropello:
            como = "atropello"
        else:
            a = self.armas_d.get(self.j.arma or "", {})
            como = "bala" if a.get("tipo") == "fuego" else "explosion" if a.get("tipo") == "explosivo" else "navaja" if a.get("id") in AJ.lista("armas_corte") else "golpe"
        if not getattr(persona, "rv_id", None):
            persona.rv_como = como
            persona.rv_donde = self.cm_donde(persona.x, persona.y)
        vig = self._rv_vigilados()
        if persona not in vig:
            vig.append(persona)

    def rv_nacer(self, persona):
        n = nivel(self)
        if n == "nunca" or len(self.rv_lista()) >= AJ.entero(n + "_max") or random.random() * 100 >= AJ(n + "_prob"):
            return None
        c = clase_de(persona)
        g = "m" if getattr(persona, "tono", 1.0) > 1.1 else "h"
        como = getattr(persona, "rv_como", "golpe")
        return self.rv_crear(c["id"] if c else "banda", g, como, getattr(persona, "rv_donde", self.cm_donde()),
                             banda=getattr(persona, "banda", None) or G.banda_en(persona.nombre) or "", tono=getattr(persona, "tono", 1.0))

    def rv_crear(self, clase, g, como, donde, banda="", tono=1.0, nombre=None, hablar=True):
        """Un rival nuevo, con su nombre, su apodo de cómo acabó y la fecha en que volverá."""
        ap = APODOS.get(como) or next(iter(APODOS.values()))
        r = {"id": self.cm_id(), "nombre": nombre or f"{random.choice(G.nombres(g))} {random.choice(G.lista('apellidos'))}", "genero": g,
             "apodo": random.choice(ap["apodos_m" if g == "m" else "apodos_h"]), "como": ap["id"], "clase": clase, "banda": banda or "",
             "tono": round(float(tono), 3), "donde": donde, "dia": self.dia, "fama": 0, "veces": 0, "estado": "activo",
             "proximo": self.dia + random.randint(*sorted((AJ.entero("vuelve_min"), AJ.entero("vuelve_max")))), "visto": -1}
        self.cm()["rivales"].append(r)
        del self.cm()["rivales"][:-30]
        self.j.stats["rivales"] = self.j.stats.get("rivales", 0) + 1
        if hablar:
            self.son("rival_sintonia", cat="interfaz", vol=0.45, tono=r["tono"])
            self.decir(huecos(AJ.frase("frases_nace"), g, n=r["nombre"], apodo=r["apodo"]))
        return r

    # ------------------------------------------------------------------ cada segundo: quién escapa y quién cae
    def rv_revisar(self):
        vig = self._rv_vigilados()
        x, y = self.pos()
        for q in list(vig):
            rid = getattr(q, "rv_id", None)
            if q.muerto:
                vig.remove(q)
                if rid:
                    self.rv_vencido(rid)
                continue
            fuera = q not in self.personas or q.dist(x, y) > AJ("lejos_metros")
            if not fuera:
                continue
            vig.remove(q)
            if rid:
                self.rv_gana(rid)
            else:
                self.rv_nacer(q)
        if nivel(self) != "nunca":
            self._rv_calle()

    def rv_vencido(self, rid):
        r = self.rv_get(rid)
        if r is None or r.get("estado") != "activo":
            return
        r["estado"], r["fin"] = "vencido", self.dia
        self.j.stats["rivales_vencidos"] = self.j.stats.get("rivales_vencidos", 0) + 1
        if AJ("vence_fama"):
            self.cambiar_reputacion(AJ("vence_fama"))
        self.decir(huecos(AJ.frase("frases_vence"), r["genero"], n=r["nombre"], apodo=r["apodo"]))

    def rv_gana(self, rid):
        r = self.rv_get(rid)
        if r is None or r.get("estado") != "activo":
            return
        r["fama"] = int(r.get("fama", 0)) + 1
        r["proximo"] = self.dia + random.randint(*sorted((AJ.entero("vuelve_min"), AJ.entero("vuelve_max"))))
        if AJ("gana_animo"):
            self.cambiar_animo(-AJ.entero("gana_animo"))
        self.son("rival_sintonia", cat="interfaz", vol=0.3, tono=r["tono"])
        self.decir(huecos(AJ.frase("frases_gana"), r["genero"], n=r["nombre"], apodo=r["apodo"]))

    # ------------------------------------------------------------------ vuelve
    def rv_listos(self, banda=None):
        """Los rivales a los que ya les toca volver; primero los de esa banda."""
        listos = [r for r in self.rv_lista() if self.dia >= int(r.get("proximo", 0)) and r.get("visto") != self.dia]
        if banda:
            listos.sort(key=lambda r: r.get("banda") != banda)
        return listos

    def rv_frase(self, r):
        ap = APODOS.get(r.get("como")) or {}
        frases = ap.get("frases") or [tr("¿Te acuerdas de mí? {donde}. Yo no lo he olvidado.")]
        t = huecos(random.choice(frases), r["genero"], donde=r.get("donde", ""), dias=max(1, self.dia - int(r.get("dia", self.dia))),
                   tu=self.j.nombre, apodo=r["apodo"], n=r["nombre"])
        if r.get("fama"):
            t += " " + huecos(AJ.frase("frases_fama"), r["genero"], veces=int(r["fama"]) + 1)
        return t

    def rv_vestir(self, e, r):
        """Un enemigo pasa a ser tu rival: su nombre, su voz, su frase y algo más de aguante cuanta más fama tiene."""
        e.rv_id = r["id"]
        e.nombre = f"{r['nombre']}, {r['apodo']}"
        e.tono = float(r.get("tono", 1.0))
        e.salud = float(e.salud) + AJ("salud_extra") + AJ("fama_salud") * int(r.get("fama", 0))
        e.salud_entera = e.salud
        e.frases = [self.rv_frase(r)]
        e.ha_gritado = False
        if r.get("banda"):
            e.banda = r["banda"]
        r["visto"] = self.dia
        r["veces"] = int(r.get("veces", 0)) + 1
        r["proximo"] = self.dia + random.randint(*sorted((AJ.entero("vuelve_min"), AJ.entero("vuelve_max"))))
        vig = self._rv_vigilados()
        if e not in vig:
            vig.append(e)
        self.son("rival_sintonia", xy=(e.x, e.y), ref=12, maxd=220, vol=0.8, tono=e.tono)
        self.decir(huecos(AJ.frase("frases_aparece"), r["genero"], n=r["nombre"], apodo=r["apodo"]))

    def rv_en_grupo(self, enemigos, banda=None):
        """En una misión, un golpe o un tiroteo de barrio: a veces uno de ellos es tu rival."""
        if nivel(self) == "nunca" or not enemigos or random.random() * 100 >= AJ("mision_prob"):
            return None
        listos = self.rv_listos(banda)
        cand = [e for e in enemigos if not e.muerto and not getattr(e, "inofensivo", False) and not getattr(e, "deportivo", False)
                and not getattr(e, "intimidar", False) and not getattr(e, "rv_id", None)]
        if not listos or not cand:
            return None
        r = listos[0]
        self.rv_vestir(random.choice(cand), r)
        return r

    def _rv_calle(self):
        """De noche, por la calle: tu rival te encuentra, con alguno de los suyos."""
        h = int(self.reloj // 60) % 24
        de_noche = h >= AJ("noche_desde") or h < AJ("noche_hasta")
        if not de_noche or self.mision or self.trabajo or getattr(self, "guerra", None) or self.j.estrellas or self.mundo.tipo not in ("ciudad", "pueblo"):
            return
        if self.t - getattr(self, "_rv_t_calle", -999.0) < 60:
            return
        self._rv_t_calle = self.t
        listos = self.rv_listos()
        if not listos or random.random() * 100 >= AJ("noche_prob"):
            return
        self.rv_emboscada(listos[0])

    def rv_emboscada(self, r, tag="rival"):
        c = next((c for c in CLASES if c["id"] == r.get("clase")), CLASES[0])
        clase = c.get("tipo_enemigo") or "maton"
        if r.get("banda") and c["id"] == "banda":
            tipos, _ref = G.tipos_de_banda(r["banda"])
            clase = tipos[-1] if tipos else clase
        gente = self.mandar_enemigos(clase, 1, banda=r.get("banda") or None, tag=tag, nombre=f"{r['nombre']}, {r['apodo']}")
        if gente:
            self.rv_vestir(gente[0], r)
            extra = random.randint(0, AJ.entero("acompanantes_max"))
            if extra:
                self.mandar_enemigos(clase, extra, banda=r.get("banda") or None, tag=tag)
        return gente

    def rv_en_carcel(self):
        """En el patio de Monteferro: un rival que también está dentro."""
        if nivel(self) == "nunca" or random.random() * 100 >= AJ("carcel_prob"):
            return False
        listos = self.rv_listos()
        if not listos:
            return False
        r = listos[0]
        r["visto"] = self.dia
        r["proximo"] = self.dia + random.randint(*sorted((AJ.entero("vuelve_min"), AJ.entero("vuelve_max"))))
        self.son("rival_sintonia", cat="interfaz", vol=0.6, tono=r["tono"])
        self.decir(huecos(AJ.frase("frases_carcel"), r["genero"], n=r["nombre"], apodo=r["apodo"]) + " " + f"{r['nombre']}: {self.rv_frase(r)}")
        self.j.salud = max(1.0, self.j.salud - AJ("carcel_dano"))
        if AJ("carcel_animo"):
            self.cambiar_animo(-AJ.entero("carcel_animo"))
        return True

    # ------------------------------------------------------------------ lo que se sabe de cada uno
    def rv_txt(self, r):
        c = next((c for c in CLASES if c["id"] == r.get("clase")), CLASES[0])
        oficio = c["nombre_m"] if r.get("genero") == "m" else c["nombre_h"]
        ap = APODOS.get(r.get("como")) or {}
        t = tr("{n}, {apodo}: {oficio}").format(n=r["nombre"], apodo=r["apodo"], oficio=oficio)
        if r.get("banda"):
            t += tr(" de {banda}").format(banda=r["banda"])
        if ap.get("que"):
            t += ". " + may(tr("{que} en {donde}, {cuando}").format(que=ap["que"], donde=r.get("donde", ""), cuando=_dias(self.dia - int(r.get("dia", self.dia)))))
        if r.get("estado") == "vencido":
            return t + ". " + tr("Ya no te busca: le venciste.")
        veces = int(r.get("veces", 0))
        t += ". " + (tr("Ha vuelto a por ti {n} veces").format(n=veces) if veces > 1 else tr("Ha vuelto a por ti una vez") if veces == 1 else tr("Todavía no ha vuelto"))
        if r.get("fama"):
            t += ". " + tr("Se te ha escapado {n} veces más: en la calle se le respeta").format(n=int(r["fama"]))
        return t


def _dias(n):
    n = max(0, int(n))
    return tr("hoy mismo") if n == 0 else tr("hace 1 día") if n == 1 else tr("hace {n} días").format(n=n)
