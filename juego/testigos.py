"""Los testigos que corren a denunciar (1.8.3). Opción «Los testigos» (Opciones, La calle: gente, policía y bandas).

De serie («denuncian al momento»), si alguien de la calle ve un delito, la búsqueda sube en el acto, como siempre. Con
la opción en «corren a denunciar», quien lo ha visto grita «¡Policía!» y sale corriendo: se le oye gritar y sus pasos se alejan desde
donde va, el juego dice hacia qué calle ha salido y el Tabulador lo encuentra. Tienes unos segundos para alcanzarlo: a
su lado se para, y con Intro (o el menú de acciones, con mando) eliges asustarlo, pagarle o dejarlo ir. Si llega a una
patrulla o pasan los segundos, te denuncia y la búsqueda sube como siempre. Si te tienen respeto en el barrio (tu fama,
un barrio tuyo, los grupos de la ciudad que te aprecian), alguno ni corre. Con un agente o una patrulla cerca no hay
carrera: te ven ellos. Con «no denuncian», solo cuenta lo que ve la policía.
En un servidor en línea es siempre al momento: la búsqueda la lleva el servidor.

Los números y las frases están en data/datos/crimen_memoria.json (sección testigos_corren).
"""
from . import contenido, policia_personal, nucleo_estado as NE
from . import equipo_especial as E, necesidades_npc as N, justicia_npc as J, denuncias_npc as D
from .entidades import Persona
from .menus import Menu, Opcion
from .i18n import tr
import math
import random

from .ajustes import Ajustes
from .crimen_memoria import huecos

AJ = Ajustes("testigos_corren", {
    "radio": 35, "segundos": 25, "velocidad": 4.2, "alcance": 2.5, "parado_segundos": 10, "patrulla_metros": 10, "patrulla_busca": 160,
    "no_corre_base": 5, "no_corre_fama": 30, "no_corre_barrio": 25, "no_corre_grupo": 20, "no_corre_max": 70, "no_corre_aviso": 40,
    "asustar_base": 50, "asustar_fama": 35, "asustar_arma": 20, "asustar_puntos": 1,
    "pagar_base": 40, "pagar_punto": 30, "pagar_ok": 85, "dejar_calla": 30, "joven": 30, "mayor": 62,
}, {
    "quien_h": [tr("un hombre")], "quien_m": [tr("una mujer")],
    "quien_joven_h": [tr("un chaval")], "quien_joven_m": [tr("una chica")],
    "quien_mayor_h": [tr("un señor mayor")], "quien_mayor_m": [tr("una señora mayor")],
    "frases_sale": [tr("{Quien} grita «¡Policía!» y sale corriendo hacia {calle}. Si l{o} alcanzas antes de que llegue a una patrulla, puedes hablar con {el}.")],
    "frases_no_corre": [tr("{Quien} lo ha visto todo, pero baja la mirada y sigue su camino: aquí nadie quiere líos contigo.")],
    "frases_alcanzado": [tr("Alcanzas a {quien}, que se para jadeando. Pulsa Intro: asustarl{o}, pagarle o dejarl{o} ir.")],
    "frases_sigue": [tr("{Quien} aprovecha que dudas y vuelve a correr.")],
    "frases_asusta_ok": [tr("Le dices muy despacio lo que les pasa a los que hablan. {Quien} asiente temblando: no ha visto nada.")],
    "frases_asusta_no": [tr("{Quien} no se deja asustar: te esquiva y sale corriendo otra vez, gritando más fuerte.")],
    "frases_paga_ok": [tr("{Quien} mira los billetes, se los guarda y se va por donde ha venido. No ha visto nada.")],
    "frases_paga_no": [tr("{Quien} te aparta la mano: «Con dinero no». Y vuelve a correr.")],
    "frases_deja_calla": [tr("Le dejas ir. {Quien} te mira un momento, se lo piensa y se marcha a casa sin decir nada.")],
    "frases_deja_denuncia": [tr("Le dejas ir, y {quien} se va derech{o} a la policía.")],
    "frases_denuncia": [tr("{Quien} ha llegado a una patrulla y te ha denunciado.")],
    "frases_lejos": [tr("{Quien} se ha perdido de vista: ya habrá llamado a la policía.")],
}, cero=("no_corre_base", "no_corre_fama", "no_corre_barrio", "no_corre_grupo", "no_corre_max", "asustar_fama", "asustar_arma",
         "asustar_puntos", "pagar_punto", "dejar_calla", "patrulla_metros"))

NIVELES = ("corren", "momento", "no")


def modo(p):
    """corren, momento o no. En un servidor, siempre al momento."""
    m = p.cfg["testigos"]
    if not contenido.permite(p, "testigos") or m not in NIVELES:
        return "momento"
    return m


class Testigos:
    """Mixin de Partida."""

    def tm_testigo(self):
        return getattr(self, "_tm", None)

    def tm_disponible(self, q):
        """Un testigo real consciente; una persona transportada no corre por la calle."""
        from .trucos_robo import portador
        if (getattr(q, "muerto", False) or getattr(q, "desaparecido", False)
                or getattr(q, "dormido", False) or getattr(q, "inconsciente", False)
                or getattr(q, "t_gas", 0) or E.incapacitado(self, q) or policia_personal.leal(self, q)):
            return False
        if isinstance(q, Persona) and getattr(getattr(self.sis, "nucleo", None), "aviso_ensayo", False) and NE.interlocutor(self, q):
            return False
        if isinstance(q, Persona) and (N.oculto(self, q) or J.sometido(self, q) or portador(self, q) is not None):
            return False
        tripulantes = getattr(q, "pasajeros", ())
        return not tripulantes or any(not getattr(a, "muerto", False)
                and not getattr(a, "dormido", False) and not getattr(a, "inconsciente", False)
                and not getattr(a, "t_gas", 0) and not E.incapacitado(self, a) for a in tripulantes)

    def tm_ve(self, q, x, y, radio):
        return (self.tm_disponible(q) and q.dist(x, y) < radio * self.cl_vista()
                and E.observa(self, q, self.j))

    def tm_hecho_denunciado(self, ident, q):
        """El testigo original relata un hecho guardado; no fabrica una nueva agresión."""
        if not J.local(self) or not self.tm_disponible(q):
            return None
        token = J._identidad(self, q)
        return next((h for h in D._estado(self).get("hechos", [])
                     if h["id"] == ident and h["autor"] == "jugador"
                     and not h.get("aplicado") and token in h["testigos"]), None)

    def tm_corre(self, puntos, texto, tope, x, y, *, hecho=None):
        """Desde combate.delito, cuando un civil ha visto el delito y ningún agente: ¿se lo lleva un testigo que corre (o
        que no denuncia)? Devuelve True si el delito no cuenta ahora."""
        m = modo(self)
        if m == "momento" or self.de_servicio() or self.mundo.tipo == "mar":
            return False
        agente = any(q.tipo == "policia" and self.tm_ve(q, x, y, 80) for q in self.personas) or \
            any(self.es_patrulla(v) and self.tm_ve(v, x, y, 80) for v in self.vehiculos) or self.vg_te_ve(x, y)
        if agente:
            return False
        if m == "no":
            return True
        t = self.tm_testigo()
        if t is not None:                                        # sólo suma hechos que este testigo realmente vio
            if (self.tm_ve(t["p"], x, y, AJ("radio")) if hecho is None
                    else J._identidad(self, t["p"]) in hecho["testigos"]):
                if hecho is None:
                    t["anonimos"] = t.get("anonimos", t["puntos"]) + puntos
                elif hecho["id"] in t.setdefault("hechos", []):
                    return True
                else:
                    t["hechos"].append(hecho["id"])
                t["puntos"] += puntos
                t["texto"] = texto or t["texto"]
                return True
            return False
        civiles = [q for q in self.personas if q.tipo == "civil" and not q.muerto and not q.tag and not getattr(q, "acecha", False)
                   and not NE.miembro(self, q) and self.tm_ve(q, x, y, AJ("radio"))]
        if hecho is not None:
            civiles = [q for q in civiles if J._identidad(self, q) in hecho["testigos"]]
        if not civiles:
            return False
        q = min(civiles, key=lambda q: q.dist(x, y))
        from .charla import ficha
        f = ficha(q)
        g = f.get("genero", "h")
        quien = self._tm_quien(g, f.get("edad", 40))
        if random.random() * 100 < self.tm_no_corre(x, y):
            if self.t - getattr(self, "_tm_aviso", -999.0) >= AJ("no_corre_aviso"):
                self._tm_aviso = self.t
                self.decir(huecos(AJ.frase("frases_no_corre"), g, quien=quien))
            return True
        self._tm = {"p": q, "puntos": float(puntos), "texto": texto, "tope": tope, "g": g, "quien": quien, "hasta": self.t + AJ("segundos"),
                    "parado": 0.0, "alcanzado": False, "t_paso": 0.0, "nombre": q.nombre,
                    "hechos": [hecho["id"]] if hecho else [], "anonimos": 0.0 if hecho else float(puntos)}
        q.acecha = True                                          # lo mueve este módulo, no la calle
        q.estado = "huye"
        q.bloque = None
        q.nombre = huecos(tr("Testigo que corre a denunciar: {quien}"), g, quien=quien)
        self.voz_persona(q, "grito", vol=0.8)
        calle = self._tm_calle(q, x, y)
        self.decir(huecos(AJ.frase("frases_sale"), g, quien=quien, calle=calle), True)
        return True

    def _tm_quien(self, g, edad):
        sufijo = "_m" if g == "m" else "_h"
        clave = "quien_joven" if edad < AJ("joven") else "quien_mayor" if edad >= AJ("mayor") else "quien"
        return AJ.frase(clave + sufijo)

    def _tm_calle(self, q, x, y):
        """Hacia dónde sale corriendo: la calle que tiene delante, lejos de ti."""
        dx, dy = q.x - x, q.y - y
        n = math.hypot(dx, dy) or 1.0
        tx, ty = q.x + dx / n * 25, q.y + dy / n * 25
        try:
            return self._pol_calle_de(tx, ty)
        except Exception:
            return self.cm_donde(tx, ty)

    def tm_no_corre(self, x, y):
        """Probabilidad, por ciento, de que quien te ha visto no corra a denunciarte: tu fama, un barrio tuyo y los grupos."""
        pct = AJ("no_corre_base") + AJ("no_corre_fama") * min(1.0, max(0.0, self.j.reputacion) / 100.0)
        b = self.cm_barrio(x, y)
        if b and b["id"] in self.j.territorios:
            pct += AJ("no_corre_barrio")
        pct += AJ("no_corre_grupo") * self.gr_factor_barrio(b)
        return max(0.0, min(AJ("no_corre_max"), pct))

    # ------------------------------------------------------------------ la carrera
    def _tm_hacia_policia(self, q):
        """La patrulla o el agente más cercano al testigo, si hay alguno a su alcance: (x, y) o None."""
        cand = [(v.x, v.y) for v in self.vehiculos if self.es_patrulla(v) and self.tm_disponible(v)]
        cand += [(e.x, e.y) for e in self.personas if e.tipo == "policia" and self.tm_disponible(e)]
        cand = [c for c in cand if math.hypot(c[0] - q.x, c[1] - q.y) <= AJ("patrulla_busca")]
        return min(cand, key=lambda c: math.hypot(c[0] - q.x, c[1] - q.y)) if cand else None

    def tm_actualizar(self, dt):
        t = self.tm_testigo()
        if t is None:
            return
        q = t["p"]
        if q.muerto or getattr(q, "desaparecido", False):          # ya no va a contar nada
            self._tm = None
            return
        if NE.miembro(self, q):
            self._tm_soltar()
            return
        if not self.tm_disponible(q):
            t["hasta"] += max(0.0, dt)
            return
        if q not in self.personas:                               # se ha ido de la calle: ha llegado a algún sitio
            self._tm_denunciar("frases_lejos")
            return
        px, py = self.pos()
        d = q.dist(px, py)
        if self.t < t["parado"]:                                 # lo has alcanzado: espera a ver qué haces
            return
        if t["alcanzado"]:                                       # no has hecho nada: vuelve a correr
            t["alcanzado"] = False
            t["hasta"] = max(t["hasta"], self.t + AJ("segundos") / 2)
            self.decir(huecos(AJ.frase("frases_sigue"), t["g"], quien=t["quien"]))
        if self.t >= t["hasta"]:
            self._tm_denunciar("frases_lejos")
            return
        if not self.j.veh and d <= AJ("alcance"):
            t["alcanzado"] = True
            t["parado"] = self.t + AJ("parado_segundos")
            self.son("testigo_alcanzado", xy=(q.x, q.y), ref=3, maxd=30)
            self.decir(huecos(AJ.frase("frases_alcanzado"), t["g"], quien=t["quien"]), True)
            return
        meta = self._tm_hacia_policia(q)
        vel = AJ("velocidad")
        if meta is not None:
            if math.hypot(meta[0] - q.x, meta[1] - q.y) <= AJ("patrulla_metros"):
                self._tm_denunciar("frases_denuncia")
                return
            self._tm_paso_hacia(q, meta[0], meta[1], vel * dt)
        else:
            self._huir(q, px, py, d, dt, vel=vel)
        t["t_paso"] -= dt
        if t["t_paso"] <= 0:                                     # sus pasos, que se alejan desde donde va
            t["t_paso"] = 0.3
            self.son("paso_npc", xy=(q.x, q.y), ref=3, maxd=45, vol=0.8, tono=random.uniform(0.95, 1.1))

    def _tm_paso_hacia(self, q, tx, ty, paso):
        dx, dy = tx - q.x, ty - q.y
        n = math.hypot(dx, dy) or 1.0
        for ux, uy in ((dx / n, dy / n), (-dy / n, dx / n), (dy / n, -dx / n)):
            nx, ny = q.x + ux * paso, q.y + uy * paso
            if self.mundo.transitable(nx, ny):
                q.x, q.y = nx, ny
                return

    def _tm_soltar(self):
        """El testigo deja de correr y vuelve a ser alguien de la calle."""
        t = self.tm_testigo()
        self._tm = None
        if t is None:
            return
        q = t["p"]
        q.acecha = False
        q.nombre = t["nombre"]
        q.estado, q.t_estado = "huye", 6.0
        NE.calmar(self, q)

    def _tm_denunciar(self, clave):
        t = self.tm_testigo()
        self._tm_soltar()
        self.son("testigo_denuncia", cat="interfaz", vol=0.7)
        self.decir(huecos(AJ.frase(clave), t["g"], quien=t["quien"]), True)
        for ident in t.get("hechos", ()):
            self.delito(0, denuncia=True, tope=t["tope"], hecho_denunciado=ident, testigo_denuncia=t["p"])
        anonimos = t.get("anonimos", t["puntos"])
        if anonimos > 0:
            self.delito(anonimos, t["texto"], tope=t["tope"], denuncia=True)

    # ------------------------------------------------------------------ a su lado: Intro
    def tm_intro(self):
        """Intro junto al testigo que has alcanzado: el menú para asustarlo, pagarle o dejarlo ir. True si lo abre."""
        t = self.tm_testigo()
        if t is None or self.j.veh or not t["alcanzado"]:
            return False
        q = t["p"]
        if q.dist(*self.pos()) > 3.5:
            return False
        app = self.app
        t["parado"] = max(t["parado"], self.t + 30)              # mientras decides, no se mueve
        g, quien = t["g"], t["quien"]
        precio = self.tm_precio()

        def cerrar_y(f):
            def h():
                app.cerrar(m)
                f()
            return h

        def al_cerrar():
            if self.tm_testigo() is t:                           # Escape sin decidir: tienes unos segundos más
                t["parado"] = self.t + 3
        ops = [Opcion(huecos(tr("Asustarl{o}: sale bien {n} de cada 100 veces"), g, n=int(self.tm_prob_asustar())), cerrar_y(self.tm_asustar),
                      ayuda=tr("Le dejas claro lo que les pasa a los que hablan. Si sale mal, vuelve a correr y lo que cuente será peor: también te acusará de amenazas.")),
               Opcion(tr("Pagarle {e} euros por su silencio").format(e=precio), cerrar_y(self.tm_pagar),
                      ayuda=tr("Más caro cuanto más grave es lo que ha visto. Casi siempre acepta; si no, vuelve a correr y no pierdes el dinero.")),
               Opcion(huecos(tr("Dejarl{o} ir"), g), cerrar_y(self.tm_dejar),
                      ayuda=tr("No le haces nada. A veces se va a casa y no cuenta nada; lo normal es que vaya a la policía."))]
        m = Menu(app, huecos(tr("{Quien} te mira, asustad{o}"), g, quien=quien), ops, al_cerrar=al_cerrar)
        app.abrir(m)
        return True

    def tm_precio(self):
        t = self.tm_testigo()
        return int(round((AJ("pagar_base") + AJ("pagar_punto") * (t["puntos"] if t else 1)) / 5.0) * 5)

    def tm_prob_asustar(self):
        a = self.armas_d.get(self.j.arma or "", {})
        arma = AJ("asustar_arma") if a.get("tipo") in ("fuego", "explosivo") or (a.get("tipo") == "cuerpo" and a.get("id") != "punos") else 0.0
        return max(0.0, min(95.0, AJ("asustar_base") + AJ("asustar_fama") * min(1.0, max(0.0, self.j.reputacion) / 100.0) + arma))

    def tm_asustar(self):
        t = self.tm_testigo()
        if t is None:
            return
        if random.random() * 100 < self.tm_prob_asustar():
            self._tm_soltar()
            self.son("golpe_aire", vol=0.4)
            self.decir(huecos(AJ.frase("frases_asusta_ok"), t["g"], quien=t["quien"]), True)
            self.j.stats["testigos_callados"] = self.j.stats.get("testigos_callados", 0) + 1
            return
        t["puntos"] += AJ("asustar_puntos")
        t["anonimos"] = t.get("anonimos", 0.0) + AJ("asustar_puntos")
        t["alcanzado"], t["parado"] = False, 0.0
        t["hasta"] = max(t["hasta"], self.t + AJ("segundos") / 2)
        self.voz_persona(t["p"], "grito", vol=0.9)
        self.decir(huecos(AJ.frase("frases_asusta_no"), t["g"], quien=t["quien"]), True)

    def tm_pagar(self):
        t = self.tm_testigo()
        if t is None:
            return
        precio = self.tm_precio()
        if self.j.dinero < precio:
            self.app.son("error")
            self.decir(tr("No llevas tanto dinero encima."), True)
            t["parado"] = self.t + 3
            return
        if random.random() * 100 < AJ("pagar_ok"):
            self.j.dinero -= precio
            self._tm_soltar()
            self.son("caja", cat="interfaz", vol=0.5)
            self.decir(huecos(AJ.frase("frases_paga_ok"), t["g"], quien=t["quien"]), True)
            self.j.stats["testigos_callados"] = self.j.stats.get("testigos_callados", 0) + 1
            return
        t["alcanzado"], t["parado"] = False, 0.0
        self.decir(huecos(AJ.frase("frases_paga_no"), t["g"], quien=t["quien"]), True)

    def tm_dejar(self):
        t = self.tm_testigo()
        if t is None:
            return
        if random.random() * 100 < AJ("dejar_calla"):
            self._tm_soltar()
            self.decir(huecos(AJ.frase("frases_deja_calla"), t["g"], quien=t["quien"]), True)
            return
        self.decir(huecos(AJ.frase("frases_deja_denuncia"), t["g"], quien=t["quien"]))
        self._tm_denunciar("frases_denuncia")
