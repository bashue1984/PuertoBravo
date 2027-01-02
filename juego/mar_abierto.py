"""Alta mar: lo que hay más allá del Mar de Poniente, con su tiempo, sus olas, su gasóleo y la manera de volver.

- Se pasa navegando: al cruzar el borde del mar, por el sur, por el este o por el oeste, sigues en otro mapa mucho mayor, sin
  parar el motor. La costa está siempre al norte y se vuelve igual, navegando. Desde cualquiera de los dos mares hay además
  un sitio de paso, «Recalada», que sale en la lista de lugares y adonde lleva el GPS.
- La mar cambia sola, de la calma al temporal, y más cuanto más lejos. Lo que viene se avisa con tiempo. Con mar gruesa o
  temporal llegan olas: suenan y se dice por qué lado, y unos segundos después rompen. De proa y despacio no hacen daño; de
  costado, sí, y te cambian el rumbo.
- El gasóleo: ahí fuera todos los barcos gastan. Despacio se llega bastante más lejos. Se avisa cuando lo que queda da
  justo para volver. Sin gasóleo, te remolcan pagando.
- Para orientarse: la radiobaliza de la costa, que suena hacia donde está; la C, que dice a cuánto queda; y el móvil, en
  El mar, con el GPS a la costa o al barco faro, donde se reposta, se consulta el parte y se espera a que pase el temporal.

Opciones: «mar_abierto» (no, como siempre; tranquilo; normal; duro) y «mar_abierto_guia» (cuánto te ayuda la radiobaliza).
Solo sin conexión: en un servidor el mar acaba donde siempre, y se dice. Los números y las frases, en mar_abierto.json.
Subsistema p.sis.mar_abierto, en j.mar_abierto. El mapa, en mapas/alta_mar.json: «mar_costero» dice qué mar tiene dentro y
«mar_costero_xy», en qué punto."""
import math
import random

from . import agua_libre, combustible
from . import mundo as M
from .ajustes import Ajustes
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

GRADOS = ("no", "tranquilo", "normal", "duro")
GUIAS = ("no", "normal", "siempre")
GRUESA, TEMPORAL = 3, 4

IDEAS = ("alta_mar", "botin_pirata", "golpe_pirata")      # las ideas de «qué hacer» del mar (agenda.py)
AJ = Ajustes("mar_abierto", {
    "margen_paso": 15, "aviso_borde": 120, "aviso_cartas": 200,
    "minutos_min": 90, "minutos_max": 240, "aviso_minutos": 25, "lejos_metros": 1800, "sube_pct": 42, "sube_lejos_pct": 15,
    "ola_cada_gruesa": 22, "ola_cada_temporal": 14, "ola_aviso": 3, "ola_dano_gruesa": 5, "ola_dano_temporal": 11, "ola_velocidad": 9, "ola_giro": 25, "ola_duro": 1.5,
    "deposito": 120, "reserva_vuelta": 1.3, "ritmo_cuenta": 0.5, "faro_litro": 2.2, "abrigo_metros": 60, "espera_horas": 6,
    "baliza_cada": 9, "baliza_siempre": 5, "voz_cada": 60, "remolque_km": 120, "remolque_base": 250,
    "pesca_banco": 1.8, "pesca_banco_metros": 250, "pesca_mar_pct": 25,
}, {
    "frases_entra": [tr("Dejas atrás el Mar de Poniente y sales a alta mar.")],
    "frases_explica": [tr("Aquí la mar cambia, el barco gasta gasóleo y la costa queda siempre al norte. La radiobaliza suena hacia ella. Con la C oyes a cuánto estás, y en el móvil, en El mar, "
                          "tienes el parte y cómo volver.")],
    "frases_vuelve": [tr("Entras en el Mar de Poniente: la costa está al norte."), tr("Vuelves a las aguas de la costa, el Mar de Poniente.")],
    "frases_borde": [tr("Más allá empieza alta mar.")],
    "frases_cartas": [tr("Aquí acaban las cartas: más allá no hay nada que buscar. Da la vuelta.")],
    "frases_cartas_cerca": [tr("Estás llegando al final de las cartas.")],
    "frases_costa": [tr("Las rocas de la costa te cierran el paso. Da la vuelta: a tierra se baja en un muelle.")],
    "frases_viene_sube": [tr("El viento rola y se carga el horizonte: dentro de un rato habrá {mar}. Aún tienes tiempo de volver o de ponerte al abrigo."),
                          tr("Los pájaros se van hacia la costa y baja la presión: se acerca {mar}.")],
    "frases_viene_baja": [tr("El cielo empieza a abrirse: la mar irá a menos.")],
    "frases_cambia": [tr("Ahora hay {mar}.")],
    "frases_olas": [tr("Cuando rompa una ola, ponle la proa y ve despacio: así no te hace nada.")],
    "frases_ola_bien": [tr("La pasas de proa.")],
    "frases_ola_regular": [tr("La coges demasiado deprisa y el casco golpea.")],
    "frases_ola_popa": [tr("Te levanta por la popa y cruje el casco.")],
    "frases_ola_mal": [tr("Te da de costado y te cambia el rumbo.")],
    "frases_gasoil": [tr("Cuidado: el gasóleo que te queda da justo para volver. La costa está a {costa}. Ve despacio, que gastas menos.")],
    "frases_gasoil_faro": [tr("Cuidado: el gasóleo no te llega a la costa, a {costa}, pero sí al barco faro, a {faro}. Ve despacio, que gastas menos.")],
    "frases_lleno": [tr("Te pasan la manguera y llenas el depósito: {litros} litros, {euros}.")],
    "frases_espera": [tr("Pasas {horas} horas al abrigo del barco faro, con café y cartas. Ahora hay {mar}.")],
    "frases_remolque": [tr("Salvamento te echa un cabo y te remolca hasta {lugar}. Son {euros}.")],
}, cero=("sube_lejos_pct", "ola_dano_gruesa", "ola_dano_temporal", "ola_giro", "pesca_mar_pct", "remolque_km", "remolque_base"))


def nombres_mar():
    """Cómo está la mar, de la calma al temporal: como va detrás de «hay»."""
    return (tr("mar en calma"), tr("marejadilla"), tr("marejada"), tr("mar gruesa"), tr("temporal"))


@registrar
class MarAbierto(Subsistema):
    nombre = "mar_abierto"

    def __init__(self, p):
        super().__init__(p)
        self.ola = None                          # {"t": segundos hasta que rompe, "rumbo": de dónde viene}
        self.t_ola = 15.0
        self.t_guia = 3.0
        self.t_voz = 30.0
        self.t_mira = 2.0                        # lo que no hace falta mirar en cada fotograma
        self.dicho = set()                       # los avisos ya dados en este tramo

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)

    # ------------------------------------------------------------------ cuándo vale
    def st(self):
        return self.j.mar_abierto

    def grado(self):
        g = self.p.cfg["mar_abierto"]
        return g if g in GRADOS else "normal"

    def en_red(self):
        return bool(self.p.en_servidor or self.p.online_activo())

    def mapa(self, mundo=None):
        """El mapa de alta mar que rodea ese mar (o el de ahora), o None. Desde tierra, el que haya."""
        mundo = mundo or self.p.mundo
        return next((m for m in self.p.mapas.values() if getattr(m, "costero", None) and (m.costero == mundo.id or mundo.tipo != "mar")), None)

    def fuera(self):
        """¿Estás en alta mar?"""
        return bool(getattr(self.p.mundo, "costero", None))

    def se_ve(self, mundo):
        """¿Sale en las listas de sitios? Con la opción apagada, o en un servidor, alta mar no."""
        return not getattr(mundo, "costero", None) or (self.grado() != "no" and not self.en_red())

    def idea(self, con):
        """¿Encaja ahora esa idea de la línea de «qué hacer»? (agenda.ideas_ahora)"""
        s = self.p.sis.piratas
        if con == "alta_mar":
            return not self.fuera() and not self.no_se_cruza()
        if not s.activo():
            return False
        return bool(s.st().encima) if con == "botin_pirata" else s.dentro() and not s.st().encima and s.golpe is None and bool(s.golpes_hoy())

    def vale_idea(self, con, l):
        """Los sitios de cada una: un muelle que dé al mar de la costa, o la cala y el patio de los piratas."""
        if con == "alta_mar":
            m = self.mapa()
            return m is not None and l.get("a_mapa") == m.costero
        return bool(l.get("refugio") or l.get("piratas"))

    def no_se_cruza(self):
        """Por qué no se puede pasar ahora a alta mar, o vacío."""
        p = self.p
        if self.en_red():
            return tr("En línea no se sale a alta mar: el mar acaba aquí. Da la vuelta.")
        m = self.mapa()
        if m is None or self.grado() == "no":
            return tr("Alta mar está apagada en Opciones, en El campo, la caza y la pesca.") if m is not None else tr("De aquí no se pasa.")
        if p.mision and not p.mision["def"].get("alta_mar"):
            return tr("Lo que tienes entre manos está de este lado: acaba la misión antes de salir a alta mar.")
        if p.trabajo:
            return tr("Acaba antes el trabajo: a alta mar se sale sin nada pendiente.")
        return p.sis.mundo_abierto.cerrada(m.id)

    # ------------------------------------------------------------------ pasar de un mar a otro
    def _navegando(self, v):
        """Misma regla para Recalada y el borde. Si se apaga el truco en alta mar, se puede volver."""
        return bool(v is not None and v is self.p.j.veh and agua_libre.en_agua(self.p, v)
                    and (agua_libre.modelo(v).get("barco") or self.fuera() or agua_libre.puede_navegar(self.p, v)))

    def borde(self, v, nx, ny, superficie):
        """Un barco ha llegado a donde no hay agua (conduccion.py). True si aquí se ha hecho lo que tocaba."""
        m = self.p.mundo
        if superficie != "fuera" or not self._navegando(v):
            return False                                         # una isla: encalla, como siempre
        if ny > m.alto and not self.fuera():
            return self._parar(v, "costa", "frases_costa", True)
        if self.fuera():
            if m.en_costa(nx, ny):
                return self.volver(v, nx, ny)
            if ny > m.alto:
                return self._parar(v, "costa", "frases_costa", True)
            return self._parar(v, "cartas", "frases_cartas", False)
        if self.mapa() is None or self.grado() == "no":
            return False                                         # como antes: fin del mapa
        motivo = self.no_se_cruza()
        if motivo:
            if "motivo" not in self.dicho:
                self.dicho.add("motivo")
                self.p.app.son("error")
                self.p.decir(motivo, True)
            v.vel = -v.vel * 0.2
            return True
        return self.salir(v, nx, ny)

    def _parar(self, v, clave, frase, golpe):
        imp = abs(v.vel)
        if imp > 2:
            if golpe:
                self.p.son("choque" if imp > 8 else "choque_leve")
                self.p.danar_vehiculo(v, imp * 1.2)
            self.p.decir(AJ.frase(frase))
        v.vel = -v.vel * 0.2
        return True

    def _cruzar(self, v, destino, x, y, texto):
        """El barco sigue como iba: ni se para ni cambia de rumbo."""
        p = self.p
        vel, rumbo = v.vel, v.rumbo
        self.dicho, self.ola, self.t_ola = set(), None, 15.0
        ev = p.evento
        p.cambiar_mapa(destino, x, y, rumbo, texto + (" " + tr("Lo que pasaba por aquí se queda atrás.") if ev else ""))
        v.vel = vel
        p.son("sirena_barco", cat="interfaz", vol=0.35)
        return True

    def salir(self, v, nx, ny):
        """Del mar de la costa a alta mar, por donde hayas llegado al borde."""
        p, st, m = self.p, self.st(), self.mapa()
        cx, cy = m.costa_xy
        x, y = cx + nx, cy + ny
        g = AJ("margen_paso")
        x = x - g if nx < 0 else x + g if nx > p.mundo.ancho else x
        y = y - g if ny < 0 else y
        st.salidas = int(st.salidas) + 1
        if agua_libre.modelo(v).get("barco"):
            self._poner_gasoleo(v)
        self._quiza_cambia(True)
        t = AJ.frase("frases_entra") + " " + tr("Hay {mar}.").format(mar=self.mar_txt())
        if not st.explicado:
            st.explicado = True
            t += " " + AJ.frase("frases_explica")
        return self._cruzar(v, m.id, *m.punto_libre(x, y), t)

    def volver(self, v, nx, ny):
        """De alta mar al mar de la costa."""
        m = self.p.mundo
        mar = self.p.mapas.get(m.costero)
        if mar is None:
            return self._parar(v, "cartas", "frases_cartas", False)
        g = AJ("margen_paso")
        x = max(g, min(mar.ancho - g, nx - m.costa_xy[0]))
        y = max(g, min(mar.alto - g, ny - m.costa_xy[1]))
        if agua_libre.modelo(v).get("barco"):
            v.gasoleo_mar = False                                # en la costa no se cuenta: la próxima vez sale otra vez lleno
        return self._cruzar(v, mar.id, *mar.punto_libre(x, y), AJ.frase("frases_vuelve"))

    # ------------------------------------------------------------------ dónde estás
    def costa_punto(self, x=None, y=None):
        """El punto del borde de la costa más cercano a ti, en alta mar."""
        m = self.p.mundo
        if x is None:
            x, y = self.p.pos()
        x0, y0, x1, _y1 = m.costa_caja
        return max(x0 + 20, min(x1 - 20, x)), max(y0, y)

    def costa_metros(self):
        x, y = self.p.pos()
        cx, cy = self.costa_punto(x, y)
        return math.hypot(cx - x, cy - y)

    def donde_txt(self):
        """Lo que añade la C en alta mar: a cuánto y hacia dónde está la costa, cómo está la mar y si llega el gasóleo."""
        if not self.fuera():
            return ""
        cx, cy = self.costa_punto()
        t = " " + tr("La costa, a {metros}, {donde}. Hay {mar}.").format(metros=M.metros(self.costa_metros()), donde=self.p.direccion_txt(cx, cy), mar=self.mar_txt())
        v = self.p.j.veh
        if v is not None and self.gasta(v):
            t += " " + tr("Con el gasóleo que llevas haces {metros}.").format(metros=M.metros(self.alcance(v)))
        return t

    def _lugar(self, que):
        """El sitio de alta mar que hace de «paso» o de «faro»."""
        m = self.p.mundo if self.fuera() else self.mapa(self.p.mapas.get("mar"))
        return next((l for l in m.lugares.values() if l.get("mar_abierto") == que), None) if m is not None else None

    def muelles(self, naufragio=False):
        """Los muelles adonde te pueden llevar desde donde estás, del más cercano al más lejano. En alta mar, los de la costa,
        y el refugio de los piratas solo si eres de los suyos (partida.naufragar, astillero.ast_remolque)."""
        p = self.p
        if naufragio:
            p.sis.piratas.al_naufragar()
        x, y = p.pos()
        out = [(math.hypot(l.x - x, l.y - y), l) for l in p.mundo.lugares.values()
               if l.get("a_mapa") in p.mapas and p.lug(l.get("a_lugar")) and not l.get("mar_abierto") and (not l.get("refugio") or p.sis.piratas.dentro())]
        mar = p.mapas.get(getattr(p.mundo, "costero", None) or "")
        if mar is not None:
            cx, cy = p.mundo.costa_xy
            out += [(math.hypot(l.x + cx - x, l.y + cy - y), l) for l in mar.lugares.values()
                    if l.tipo == "muelle" and l.get("a_mapa") in p.mapas and p.lug(l.get("a_lugar"))]
        return [l for _d, l in sorted(out, key=lambda t: t[0])]

    # ------------------------------------------------------------------ el gasóleo
    def gasta(self, v):
        """En alta mar gasta cualquier barco, tuyo o no, salvo con «tranquilo», que es como diga la opción del combustible."""
        if v is None or not v.modelo.get("barco") or not self.fuera() or self.grado() not in ("normal", "duro"):
            return False
        if not getattr(v, "gasoleo_mar", False):                 # un barco que ya estaba fuera: una partida guardada en alta mar
            self._poner_gasoleo(v, zarpa=False)
        return True

    def _poner_gasoleo(self, v, zarpa=True):
        """El depósito al salir. Un barco que no lleva la cuenta sale lleno, una vez cada vez que zarpa; si ya estaba fuera, con lo que tenía."""
        if self.grado() not in ("normal", "duro"):
            return
        if not float(getattr(v, "deposito_barco", 0) or 0):
            v.deposito_barco = AJ("deposito")
        if not self.p.combustible_activo() and not getattr(v, "gasoleo_mar", False) and (zarpa or not getattr(v, "litros", None)):
            v.litros = combustible.capacidad(v)
        elif getattr(v, "litros", None) is None:
            v.litros = combustible.capacidad(v)
        v.gasoleo_mar = True

    def alcance(self, v):
        """Los metros que se hacen con lo que queda, yendo despacio."""
        cap = combustible.capacidad(v)
        if cap <= 0:
            return 0.0
        r = AJ("ritmo_cuenta")
        return self.p.litros(v) / cap * combustible.AUTONOMIA / (0.75 + 0.9 * r * r)

    def _mirar_gasoleo(self, v):
        if not self.gasta(v) or getattr(v, "seco", False):
            return
        costa, hay = self.costa_metros(), self.alcance(v)
        f = self._lugar("faro")
        x, y = self.p.pos()
        faro = math.hypot(f.x - x, f.y - y) if f is not None else 1e9
        if hay > min(costa, faro) * AJ("reserva_vuelta") * 1.3:
            self.dicho.discard("gasoil")
        if "gasoil" in self.dicho or hay > costa * AJ("reserva_vuelta"):
            return
        self.dicho.add("gasoil")
        self.p.son("reserva", cat="interfaz")
        al_faro = hay < costa and faro < hay
        self.p.decir(AJ.frase("frases_gasoil_faro" if al_faro else "frases_gasoil", costa=M.metros(costa), faro=M.metros(faro)), prioridad="urgente")

    def remolque_precio(self):
        return int(AJ("remolque_base") + AJ("remolque_km") * self.costa_metros() / 1000.0)

    def remolcar(self):
        """Salvamento, en alta mar: te lleva al muelle de la costa más cercano, con tu barco. True si aquí se ha resuelto."""
        p = self.p
        v = p.j.veh
        if not self.fuera() or not self._navegando(v):
            return False
        dest = next((p.lug(l.get("a_lugar")) for l in self.muelles() if not l.get("refugio")), None)
        if dest is None:
            return False
        if p.j.estrellas or p.sis.piratas.perseguido():
            p.app.son("error")
            p.decir(tr("Con alguien detrás de ti, Salvamento no se acerca."), True)
            return True
        n = self.remolque_precio()
        if not p.pagar(n):
            return True
        p.pasar_horas(2)
        texto = AJ.frase("frases_remolque", lugar=dest.nombre, euros=euros(n))
        if (getattr(v, "_agua_libre", False) and not getattr(v, "barco_de_puerto", False)
                and not p.j.barco_actual):
            # Un vehículo físico no está en el registro del astillero: no lo borres.
            if self._navegando(v) and agua_libre.traer_a_tierra(p, v, dest):
                p.decir(texto, True)
            return True
        extra = p.remolcar_barco(dest.mapa)
        p.salir_vehiculo(forzado=True)
        if v in p.vehiculos:
            p.quitar_vehiculo(v)
        p.cambiar_mapa(dest.mapa, dest.x, dest.y, None, (texto + " " + extra).strip())
        return True

    # ------------------------------------------------------------------ cómo está la mar
    def ahora(self):
        return self.p.dia * 1440 + self.p.reloj

    def fuerza(self):
        """De 0 a 4. Con la opción tranquila no pasa de marejada."""
        try:
            f = int(self.st().fuerza)
        except (TypeError, ValueError):
            f = 1
        return max(0, min(2 if self.grado() == "tranquilo" else TEMPORAL, f))

    def mar_txt(self, f=None):
        return nombres_mar()[self.fuerza() if f is None else max(0, min(TEMPORAL, int(f)))]

    def _siguiente(self):
        """La mar que viene: un grado más o uno menos; más veces a más cuanto más lejos de la costa o con temporal en la ciudad."""
        f = self.fuerza()
        sube = AJ("sube_pct")
        if self.fuera():
            sube += AJ("sube_lejos_pct") * min(3.0, self.costa_metros() / max(1.0, AJ("lejos_metros")))
        t = self.p.cl_tiempo()
        if t is not None and t.get("temporal"):
            sube += 40
        sube += {"tranquilo": -15, "duro": 15}.get(self.grado(), 0) - 12 * max(0, f - 1)
        n = f + (1 if random.random() * 100 < sube else -1)
        tope = 2 if self.grado() == "tranquilo" else TEMPORAL
        return f - 1 if n > tope else max(0, n) if n >= 0 else 1

    def _plazo(self):
        return AJ.entre("minutos_min", "minutos_max") * (0.7 if self.grado() == "duro" else 1.0)

    def _quiza_cambia(self, callar=False):
        """Cambia cuando toca, y avisa antes de lo que viene. Tras mucho tiempo en tierra, se echa a suertes de nuevo."""
        st, hoy = self.st(), self.ahora()
        if not isinstance(st.viene, dict) or hoy - float(st.viene.get("cuando", 0)) > 2 * AJ("minutos_max"):
            if st.viene is not None or st.cambia < 0:
                st.fuerza = random.choices((0, 1, 2, 3), weights=(25, 40, 25, 10))[0]
            st.viene = {"cuando": hoy + self._plazo(), "fuerza": self._siguiente()}
            st.rumbo_ola = random.uniform(0, 360)
            st.cambia = st.viene["cuando"]
            return
        falta = float(st.viene["cuando"]) - hoy
        if falta <= 0:
            antes = self.fuerza()
            st.fuerza = int(st.viene["fuerza"])
            st.rumbo_ola = (float(st.rumbo_ola) + random.uniform(-50, 50)) % 360
            st.viene = {"cuando": hoy + self._plazo(), "fuerza": self._siguiente()}
            st.cambia = st.viene["cuando"]
            self.dicho.discard("viene")
            if not callar and self.fuerza() != antes:
                self.p.son("trueno" if self.fuerza() >= TEMPORAL else "viento_playa", cat="ambiente", vol=0.7)
                self.p.decir(AJ.frase("frases_cambia", mar=self.mar_txt()) + (" " + AJ.frase("frases_olas") if antes < GRUESA <= self.fuerza() else ""),
                             prioridad="urgente" if self.fuerza() >= GRUESA else "normal")
        elif falta <= AJ("aviso_minutos") and not callar and "viene" not in self.dicho:
            self.dicho.add("viene")
            n, f = int(st.viene["fuerza"]), self.fuerza()
            if n > f and n >= 2 and self.grado() != "tranquilo":
                self.p.son("gaviota", cat="ambiente", vol=0.6)
                self.p.decir(AJ.frase("frases_viene_sube", mar=self.mar_txt(n)), prioridad="urgente" if n >= GRUESA else "normal")
            elif n < f and f >= GRUESA:
                self.p.decir(AJ.frase("frases_viene_baja"))

    def parte_txt(self):
        """El parte: cómo está, qué viene y cuándo."""
        st = self.st()
        self._quiza_cambia(True)
        falta = max(1, int(round((float(st.viene["cuando"]) - self.ahora()) / 60.0)))
        horas = tr("una hora") if falta == 1 else tr("{n} horas").format(n=falta)
        return tr("Ahora hay {mar}. Dentro de {horas}, más o menos, {luego}.").format(mar=self.mar_txt(), horas=horas,
                                                                                    luego=self.mar_txt(min(int(st.viene["fuerza"]), 2) if self.grado() == "tranquilo" else st.viene["fuerza"]))

    def al_abrigo(self):
        """Junto al barco faro o a un muelle no rompen las olas."""
        x, y = self.p.pos()
        r = AJ("abrigo_metros")
        return any(abs(l.x - x) < r and abs(l.y - y) < r and (l.tipo == "muelle" or l.get("mar_abierto") == "faro") for l in self.p.mundo.lugares.values())

    # ------------------------------------------------------------------ las olas
    def _lado(self, rumbo, v):
        """Por qué lado viene algo que llega desde ese rumbo."""
        a = M.norm180(rumbo - v.rumbo)
        return tr("por la proa") if abs(a) <= 45 else tr("por la popa") if abs(a) >= 135 else tr("por la derecha") if a > 0 else tr("por la izquierda")

    def _olas(self, v, dt):
        f = self.fuerza()
        if self.ola is not None:
            self.ola["t"] -= dt
            if self.ola["t"] <= 0:
                rumbo, self.ola = self.ola["rumbo"], None
                self.rompe(v, rumbo, f)
            return
        if f < GRUESA:
            return
        self.t_ola -= dt
        if self.t_ola > 0:
            return
        self.t_ola = AJ("ola_cada_temporal" if f >= TEMPORAL else "ola_cada_gruesa") * random.uniform(0.75, 1.25) * (0.8 if self.grado() == "duro" else 1.0)
        if self.al_abrigo():
            return
        rumbo = (float(self.st().rumbo_ola) + random.uniform(-15, 15)) % 360
        self.ola = {"t": AJ("ola_aviso"), "rumbo": rumbo}
        x, y = self.p.pos()
        r = math.radians(rumbo)
        self.p.son("temporal_ola", xy=(x + math.sin(r) * 30, y + math.cos(r) * 30), ref=14, maxd=160, vol=0.9)
        self.p.decir(tr("Ola, {lado}.").format(lado=self._lado(rumbo, v)), prioridad="urgente")

    def rompe(self, v, rumbo, f):
        """La ola llega: según cómo la cojas. Devuelve el daño."""
        a = abs(M.norm180(rumbo - v.rumbo))
        dano = AJ("ola_dano_temporal" if f >= TEMPORAL else "ola_dano_gruesa") * (AJ("ola_duro") if self.grado() == "duro" else 1.0)
        rapido = abs(v.vel) > AJ("ola_velocidad")
        if a <= 45:
            dano, frase = (dano * 0.5, "frases_ola_regular") if rapido else (0.0, "frases_ola_bien")
        elif a >= 135:
            dano, frase = dano * 0.4, "frases_ola_popa"
        else:
            frase = "frases_ola_mal"
            v.rumbo = (v.rumbo + math.copysign(AJ("ola_giro"), -M.norm180(rumbo - v.rumbo))) % 360
        self.p.son("salpicadura", vol=0.4 if not dano else 0.9)
        if dano:
            v.vel *= 0.6
            self.p.app.vibrar(0.6, 0.6, 300)
            self.p.danar_vehiculo(v, dano)
        self.p.decir(AJ.frase(frase), prioridad="normal" if dano else "secundario")
        return dano

    # ------------------------------------------------------------------ cada fotograma
    def _al_tiempo(self, minutos=0.0, dt=0.0):
        p = self.p
        if p.mundo.tipo != "mar" or p.transicion:
            return
        fuera = self.fuera()
        v = p.j.veh
        if v is not None and agua_libre.modelo(v).get("barco") and agua_libre.en_agua(p, v):
            self.t_mira -= dt
            if self.t_mira <= 0:                                 # dos veces por segundo basta: navegando, cada fotograma cuenta
                self.t_mira = 0.5
                self._mirar(v, fuera)
            if fuera:
                self._olas(v, dt)
        if fuera:
            self._guia(dt)

    def _mirar(self, v, fuera):
        m = self.p.mundo
        x, y = v.x, v.y
        if not fuera:
            if self.grado() == "no" or self.mapa() is None:
                return
            r = AJ("aviso_borde")
            cerca = min(x, m.ancho - x, y) < r                   # el norte es la costa
            if not cerca:
                self.dicho -= {"borde", "motivo"}
            elif "borde" not in self.dicho:
                self.dicho.add("borde")
                self.p.decir(AJ.frase("frases_borde") + ("" if not self.en_red() else " " + self.no_se_cruza()))
            return
        st = self.st()
        self._quiza_cambia()
        st.lejos = max(int(st.lejos), int(self.costa_metros()))
        self._mirar_gasoleo(v)
        cerca = min(x, m.ancho - x, y) < AJ("aviso_cartas")
        if not cerca:
            self.dicho.discard("cartas")
        elif "cartas" not in self.dicho:
            self.dicho.add("cartas")
            self.p.decir(AJ.frase("frases_cartas_cerca"))

    def _guia(self, dt):
        """La radiobaliza de la costa: suena hacia ella y, con «siempre», además se dice cada poco."""
        p = self.p
        guia = p.cfg["mar_abierto_guia"]
        if guia == "no" or not self.st().faro or p.gps or p.pesca:
            return
        self.t_guia -= dt
        self.t_voz -= dt
        cx, cy = self.costa_punto()
        if self.t_guia <= 0:
            self.t_guia = AJ("baliza_siempre" if guia == "siempre" else "baliza_cada")
            x, y = p.pos()
            d = math.hypot(cx - x, cy - y) or 1.0
            f = min(d, 22.0) / d
            p.son("radiobaliza_mar", xy=(x + (cx - x) * f, y + (cy - y) * f), ref=8, maxd=70, vol=0.7, cat="interfaz")
        if self.t_voz <= 0:
            self.t_voz = AJ("voz_cada")
            if guia == "siempre":
                p.decir(tr("La costa, a {metros}, {donde}.").format(metros=M.metros(self.costa_metros()), donde=p.direccion_txt(cx, cy)), prioridad="secundario")

    # ------------------------------------------------------------------ la pesca
    def pesca_espera(self):
        """Lo que tarda en picar en alta mar: con mala mar, más."""
        return 1.0 + AJ("pesca_mar_pct") / 100.0 * max(0, self.fuerza() - 1) if self.fuera() else 1.0

    def pesos_peces(self, peces, pesos):
        """En un banco de pesca de alta mar pican más los peces de valor."""
        if not self.fuera():
            return pesos
        x, y = self.p.pos()
        r = AJ("pesca_banco_metros")
        if not any(l.tipo == "pesca" and math.hypot(l.x - x, l.y - y) <= r for l in self.p.mundo.lugares.values()):
            return pesos
        return [w * (AJ("pesca_banco") if float(z.get("valor", 0) or 0) >= 45 else 1.0) for z, w in zip(peces, pesos)]

    # ------------------------------------------------------------------ los sitios y el móvil
    def es_suyo(self, l):
        return bool(l.get("mar_abierto"))

    def menu_lugar(self, p, l):
        """La recalada (pasar de un mar a otro) y el barco faro."""
        if l.get("mar_abierto") == "paso":
            return self._paso(l)
        app, v = p.app, p.j.veh

        def hecho(fn):
            def f():
                t = fn()
                if t:
                    app.decir(t, True)
                m.refrescar(False)
            return f

        def ops():
            out = [Opcion(self.parte_txt, ayuda=l.desc or l.nombre)]
            if v is not None and combustible.capacidad(v) > 0 and (self.gasta(v) or p.gasta(v)):
                out.append(Opcion(tr("Llenar el depósito.") + p.combustible_txt(v), hecho(self.repostar), callado=True,
                                  ayuda=tr("El gasóleo de alta mar es caro: {precio} el litro.").format(precio=str(AJ("faro_litro")).replace(".", ",") + " " + tr("euros"))))
            out.append(Opcion(tr("Esperar al abrigo {n} horas").format(n=AJ.entero("espera_horas")), hecho(self.esperar), callado=True,
                              ayuda=tr("Dejas pasar el mal tiempo. Aquí no rompen las olas. El reloj del juego corre.")))
            out.append(Opcion(tr("Seguir navegando"), lambda: app.cerrar(m), ayuda=tr("También sirve Escape.")))
            return out
        m = Menu(app, l.nombre, ops)
        app.abrir(m)
        return m

    def _paso(self, l):
        p = self.p
        v = p.j.veh
        if not self._navegando(v):
            p.decir(tr("{nombre}. {desc}").format(nombre=l.nombre, desc=l.desc), True)
            return None
        if self.fuera():
            return self.volver(v, l.x, l.y + 30)
        motivo = self.no_se_cruza()
        if motivo:
            p.app.son("error")
            p.decir(motivo, True)
            return None
        return self.salir(v, v.x, -1.0)

    def repostar(self):
        p = self.p
        v = p.j.veh
        n = p.repostar(v, precio=AJ("faro_litro"))
        if not n:
            return tr("El depósito está lleno.") if combustible.capacidad(v) - p.litros(v) < 0.5 else ""
        self.dicho.discard("gasoil")
        return AJ.frase("frases_lleno", litros=int(round(n)), euros=euros(max(1, int(round(n * AJ("faro_litro"))))))

    def esperar(self):
        """Al abrigo: pasan las horas y la mar va a menos."""
        p, st = self.p, self.st()
        p.pasar_horas(AJ("espera_horas"))
        st.fuerza = max(0, min(self.fuerza(), 2) - (1 if random.random() < 0.5 else 0))
        st.viene = {"cuando": self.ahora() + self._plazo(), "fuerza": self._siguiente()}
        self.ola = None
        return AJ.frase("frases_espera", horas=AJ.entero("espera_horas"), mar=self.mar_txt())

    def a_la_costa(self):
        """El GPS al muelle de la costa más cercano."""
        l = next((x for x in self.muelles() if not x.get("refugio")), None)
        if l is None:
            self.p.app.son("error")
            return
        self.p.gps_a_lugar(l)

    def aplicacion_movil(self, Opcion_):
        """«El mar», en el móvil: estando en el mar, o si tienes algo con los piratas."""
        p = self.p
        if self.en_red() or not (p.mundo.tipo == "mar" and self.grado() != "no" or p.sis.piratas.en_movil()):
            return []
        o = Opcion_(tr("El mar. Hay {mar}").format(mar=self.mar_txt()) if self.fuera() else tr("El mar"), self.menu,
                    ayuda=tr("El parte, volver a la costa, la radiobaliza, pedir remolque y, si andas con piratas, lo tuyo con ellos."))
        o.grupo_movil = "moverse"
        return [o]

    def menu(self):
        p, app, st = self.p, self.p.app, self.st()

        def a_navegar(fn):
            def f():
                while len(app.pila) > 1 and app.pila[-1] is not p:
                    app.cerrar(app.pila[-1])
                fn()
            return f

        def ops():
            out = []
            if p.mundo.tipo == "mar" and self.grado() != "no":
                out.append(Opcion(self.parte_txt, ayuda=tr("El parte de alta mar: cómo está ahora y lo que viene. Se sale navegando hacia el sur, el este o el oeste, o por Recalada, en la lista de lugares.")))
            if self.fuera():
                out.append(Opcion(tr("Volver a la costa: a {metros}").format(metros=M.metros(self.costa_metros())), a_navegar(self.a_la_costa), callado=True,
                                  ayuda=tr("El GPS te lleva al muelle más cercano de la costa.")))
                f = self._lugar("faro")
                if f is not None:
                    out.append(Opcion(tr("Ir al {nombre}").format(nombre=f.nombre[:1].lower() + f.nombre[1:]), a_navegar(lambda: p.gps_a_lugar(f)), callado=True,
                                      ayuda=tr("Allí se reposta, se consulta el parte y se espera al abrigo.")))
                out.append(Opcion(lambda: tr("Radiobaliza de la costa: {v}").format(v=tr("encendida") if st.faro else tr("apagada")), self._cambiar_faro, callado=True,
                                  ayuda=tr("Suena hacia la costa mientras no tengas un destino en el GPS. Cada cuánto, en Opciones.")))
                out.append(Opcion(tr("Pedir remolque a Salvamento: {euros}").format(euros=euros(self.remolque_precio())), a_navegar(self.remolcar), callado=True,
                                  ayuda=tr("Te llevan, con el barco, al muelle más cercano de la costa. Cuesta más cuanto más lejos.")))
            out += p.sis.piratas.opciones_mar(a_navegar)
            out.append(Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve al móvil. También sirve Escape.")))
            return out
        m = Menu(app, tr("El mar"), ops)
        app.abrir(m)
        return m

    def _cambiar_faro(self):
        st = self.st()
        st.faro = not st.faro
        self.t_guia = 0.0
        self.p.app.decir(tr("Radiobaliza encendida.") if st.faro else tr("Radiobaliza apagada."), True)
        if self.p.app.pila and hasattr(self.p.app.pila[-1], "refrescar"):
            self.p.app.pila[-1].refrescar(False)


def opciones(si_no, lista_p, D):
    return [
        lista_p("mar_abierto", tr("Alta mar"),
                {"no": tr("no, el mar acaba donde siempre"), "tranquilo": tr("tranquilo"), "normal": tr("normal"), "duro": tr("duro")},
                tr("Más allá del Mar de Poniente, navegando hacia el sur, el este o el oeste. Con normal, que es lo de serie, sales a un mar mucho mayor, con otros peces, gente en apuros, un barco faro y "
                   "piratas; la mar cambia y puede acabar en temporal, las olas dañan el barco si no les pones la proa despacio, y se gasta gasóleo aunque tengas apagado el combustible. Con tranquilo, "
                   "no hay temporal ni olas que dañen, y el gasóleo solo cuenta si tienes puesto el combustible. Con duro, el tiempo cambia antes y las olas hacen más daño. Con no, al llegar al borde hay que dar la vuelta, como antes. "
                   "En un servidor en línea no se usa.")),
        lista_p("mar_abierto_guia", tr("La radiobaliza que te guía a la costa"),
                {"no": tr("no"), "normal": tr("normal"), "siempre": tr("seguida, y además hablada")},
                tr("En alta mar, un sonido que llega desde donde está la costa. Con normal, que es lo de serie, suena cada pocos segundos mientras no tengas un destino en el GPS. Con seguida, suena más a menudo "
                   "y cada minuto se dice a cuánto y hacia dónde queda. Con no, no suena: la C y el móvil siguen diciéndotelo."),
                depende=D("mar_abierto", cuando=lambda c: c["mar_abierto"] != "no")),
    ]
