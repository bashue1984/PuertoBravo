"""Saltos y paracaídas (issue 58, versión 1.8.0).

- Saltos: rampas escondidas por los mapas (rampas, en vida.json). Cada una está en una vía, a unos metros de un cruce, y
  se salta en un sentido. Al acercarte bien alineado, el juego dice a qué distancia está y a qué velocidad hace falta ir,
  y un toque metálico se repite, más agudo cuando ya llevas esa velocidad. Si pasas por encima lo bastante rápido,
  vuelas: el coche sigue recto, sin mandos, y cae unos metros más allá. Un salto limpio (entrando recto y cayendo en la
  calzada) se premia la primera vez y queda en la lista, que se consulta en el móvil, como los objetos de colección.
- Paracaídas: se compra en los aeropuertos y helipuertos (j.paracaidas, cuántos llevas). Se salta desde un helicóptero o
  una avioneta en vuelo (Mayúsculas S, dos veces para confirmar: el aparato se pierde), y desde lo alto de los sitios de
  los datos (paracaidas_saltos), con Intro en ellos. En caída libre suena el viento y el tono de la altura; las flechas
  te desplazan un poco. La S, Mayúsculas S, Intro o Espacio abren el paracaídas; si no, se abre solo, más abajo, con una
  toma dura. Abierto, izquierda y derecha giran, arriba avanza más y abajo frena; frenar al llegar al suelo es tomar
  tierra con suavidad. El GPS marca la diana más cercana (dianas) y al tomar tierra se cuentan los puntos por anillos.

Los números y las frases están en los datos (vida.json: saltos, rampas, paracaidas, paracaidas_saltos y dianas).
"""
from .i18n import tr
from . import infancia_pertenencias as IP
import math
import random

import pygame

from . import mundo as M
from .ajustes import Ajustes

AJ = Ajustes("saltos", {
    "aviso": 90, "cerca": 25, "angulo": 20, "ancho": 5.5, "limpio": 8, "repite": 0.5, "premio_repetido": 0, "dano_corto": 6, "dano_mal": 25,
}, {
    "frases_alineado": [tr("Rampa delante, a {metros}. Hace falta ir a {velocidad} por hora.")],
    "frases_cerca": [tr("Notas una rampa cerca, {donde}. Ponte en su vía y entra recto.")],
    "frases_corto": [tr("Subes la rampa sin velocidad y caes al otro lado sin despegar. Hacía falta ir a {velocidad} por hora.")],
    "frases_despegue": [tr("¡Al aire!")],
    "frases_limpio": [tr("¡Salto limpio! {metros} por el aire.")],
    "frases_sucio": [tr("Caes torcido: el salto no cuenta como limpio. Entra recto la próxima vez.")],
    "frases_mal": [tr("¡Caes contra algo! El coche se resiente.")],
    "frases_nuevo": [tr("Salto nuevo en tu lista: {nombre}. Llevas {n} de {total}.")],
    "frases_todos": [tr("¡Has hecho todos los saltos de la comarca!")],
    "frases_gps": [tr("El GPS sigue con tu ruta a {nombre}, desde donde has caído.")],
    "frases_gps_piloto": [tr("El piloto sigue con la ruta a {nombre} en cuanto sueltes el acelerador.")],
    "frases_gps_fuera": [tr("Has caído fuera de la calzada: el GPS sigue con {nombre}. Vuelve a una calle y te guía desde allí.")],
}, cero=("premio_repetido", "dano_corto"))

AJP = Ajustes("paracaidas", {
    "precio": 450, "gravedad": 9.8, "terminal": 50, "alt_aparato": 150, "alt_auto": 45, "caida_lateral": 3,
    "bajada": 5, "bajada_frenando": 3.2, "avance": 9, "avance_rapido": 13, "avance_lento": 4, "giro": 70, "viento_max": 5, "paso_altura": 50,
    "radio_1": 5, "puntos_1": 100, "radio_2": 15, "puntos_2": 60, "radio_3": 35, "puntos_3": 30, "radio_4": 70, "puntos_4": 10, "euros_punto": 4,
    "dano_toma": 6, "dano_auto": 18, "dano_tejado": 10, "confirmar": 4, "diana_lejos": 1500,
}, {
    "frases_salto": [tr("Saltas. Caída libre desde {alt} metros. Viento {viento}. Abre el paracaídas con la S o con Intro.")],
    "frases_abre": [tr("Paracaídas abierto a {alt} metros. Izquierda y derecha giran, arriba avanza, abajo frena.")],
    "frases_auto": [tr("¡El abridor automático despliega el paracaídas a {alt} metros! La toma va a ser dura.")],
    "frases_toma": [tr("Tomas tierra con suavidad.")],
    "frases_toma_dura": [tr("Tomas tierra de golpe y ruedas por el suelo.")],
    "frases_tejado": [tr("Caes sobre una azotea y bajas por la escalera de incendios.")],
    "frases_agua": [tr("Caes al agua y te sueltas del arnés.")],
    "frases_diana": [tr("A {metros} del centro de {diana}: {puntos} puntos.")],
    "frases_fuera": [tr("Lejos de cualquier diana: sin puntos.")],
    "frases_aparato": [tr("El aparato sigue sin piloto y se pierde a lo lejos.")],
}, cero=("dano_toma", "dano_auto", "dano_tejado", "viento_max", "euros_punto", "caida_lateral"))

DIRS = {"N": 0, "E": 1, "S": 2, "O": 3}
RAMPAS = []          # [{"id", "nombre", "mapa", "x", "y", "dir", "rumbo", "velocidad", "largo", "premio", "pista"}]
SALTOS_EDIFICIO = {} # lugar -> {"id", "lugar", "altura", "diana", "desc"}
DIANAS = []          # [{"id", "nombre", "mapa", "x", "y"}]


def _num(x, k, serie):
    try:
        return float(x.get(k, serie))
    except (TypeError, ValueError):
        return float(serie)


def configurar(datos):
    RAMPAS.clear()
    for r in datos.get("rampas") or []:
        try:
            i, j = int(r["cruce"][0]), int(r["cruce"][1])
            d = DIRS[str(r.get("hacia", "N")).upper()[:1]]
        except (KeyError, TypeError, ValueError, IndexError):
            continue
        dx, dy = M.DIRS[d]
        metros = _num(r, "metros", 30)
        RAMPAS.append({"id": str(r.get("id")), "nombre": str(r.get("nombre") or r.get("id")), "mapa": str(r.get("mapa") or "puerto_bravo"),
                       "x": i * M.B + dx * metros, "y": j * M.B + dy * metros, "dir": d, "rumbo": d * 90.0,
                       "velocidad": max(10.0, _num(r, "velocidad", 70)), "largo": max(5.0, _num(r, "largo", 25)), "premio": max(0, int(_num(r, "premio", 300))),
                       "pista": str(r.get("pista") or "")})
    SALTOS_EDIFICIO.clear()
    for s in datos.get("paracaidas_saltos") or []:
        if isinstance(s, dict) and s.get("lugar"):
            SALTOS_EDIFICIO[str(s["lugar"])] = {"id": str(s.get("id") or s["lugar"]), "lugar": str(s["lugar"]), "altura": max(30.0, _num(s, "altura", 120)),
                                                "diana": str(s.get("diana") or ""), "desc": str(s.get("desc") or "")}
    DIANAS.clear()
    for d in datos.get("dianas") or []:
        if isinstance(d, dict) and d.get("id") and isinstance(d.get("xy"), (list, tuple)) and len(d["xy"]) >= 2:
            DIANAS.append({"id": str(d["id"]), "nombre": str(d.get("nombre") or d["id"]), "mapa": str(d.get("mapa") or "puerto_bravo"),
                           "x": float(d["xy"][0]), "y": float(d["xy"][1])})


def rampas_de(mapa):
    return [r for r in RAMPAS if r["mapa"] == mapa]


def menu_edificio(p, l):
    """Un sitio alto desde el que se salta en paracaídas y que no tiene menú propio."""
    from .menus import Menu, Opcion
    app = p.app
    ops = [Opcion(l.desc or l.nombre, ayuda=tr("Cómo es este sitio. Intro lo vuelve a leer."))] + opciones_edificio(p, l, Opcion)
    app.abrir(Menu(app, lambda: tr('{nombre}. Tienes {dinero} euros').format(nombre=(l.nombre), dinero=(p.j.dinero)), ops))


def opciones_edificio(p, l, Opcion):
    s = SALTOS_EDIFICIO.get(l.id)
    if s is None or p.j.veh and not p.truco_en_vehiculo_al_sitio():
        return []

    def saltar():
        if IP.bloquear(p) or IP.bloquear(p, "equipo", "paracaidas"):
            return
        if p.j.paracaidas <= 0:
            p.app.son("error")
            p.app.decir(tr("No llevas paracaídas. Se compran en los aeropuertos y los helipuertos."), True)
            return
        while p.app.pila and p.app.pila[-1] is not p:
            p.app.pila.pop()
        p.salir_interior(silencio=True)
        if p.j.veh:
            from . import acceso_vehiculo
            acceso_vehiculo.relevar(p)
            p.j.x, p.j.y = p.mundo.punto_libre(l.x, l.y)
        p.empezar_caida(s["altura"], "edificio", diana=s["diana"])
    return [Opcion(lambda: tr("Subir a lo alto y saltar en paracaídas, desde {alt} metros. Llevas {n}").format(alt=int(s["altura"]), n=p.j.paracaidas), saltar,
                   ayuda=(s["desc"] + " " if s["desc"] else "") + tr("Gastas un paracaídas. Abajo te espera una diana: cuanto más cerca del centro tomes tierra, más puntos."))]


def con_salto(p, l, menu, Opcion):
    """Al menú de un lugar con menú propio (un hotel, por ejemplo) se le añade el salto, si es un sitio de salto."""
    ops = opciones_edificio(p, l, Opcion)
    if ops:
        menu.opciones[max(0, len(menu.opciones) - 1):max(0, len(menu.opciones) - 1)] = ops


class Acrobacias:
    """Mixin de Partida."""

    def acrobacias_iniciar(self):
        self._salto = None               # el coche en el aire: {"r", "t", "limpio", "x0", "y0"}
        self._rampa_avisada = {}         # rampa -> momento del aviso
        self._t_rampa_toque = 0.0
        self.caida = None                # tú en el aire: {"alt", "vz", "abierto", "rumbo", "diana", "auto", "frena"}
        self._canal_caida = None
        self._aparato_cae = None
        self._t_confirma_salto = -99.0

    # ================================================================== saltos con rampa
    def saltos_paso(self, v, x0, y0, dt):
        """Tras mover el vehículo: avisos de las rampas de esta localidad y, si pasas por encima, el despegue."""
        if v.modelo.get("vuela") or v.modelo.get("barco") or self.mundo.tipo == "mar" or self._salto:
            return
        ahora = self.t
        self._t_rampa_toque -= dt
        for r in rampas_de(self.mundo.id) + self.sis.parque_rampas.rampas(self.mundo.id):      # y las del parque de rampas (issue 156)
            dx, dy = M.DIRS[r["dir"]]
            a = (v.x - r["x"]) * dx + (v.y - r["y"]) * dy
            a0 = (x0 - r["x"]) * dx + (y0 - r["y"]) * dy
            lat = abs((v.x - r["x"]) * dy - (v.y - r["y"]) * dx)
            desv = abs(M.norm180(v.rumbo - r["rumbo"]))
            alineado = desv <= AJ("angulo") and lat <= AJ("ancho")
            d = math.hypot(v.x - r["x"], v.y - r["y"])
            if d > AJ("aviso") + 40:
                self._rampa_avisada.pop(r["id"], None)
                self._rampa_avisada.pop(r["id"] + ":cerca", None)
                continue
            if alineado and a0 < 0 <= a and v.vel > 0:
                if getattr(self, "_pilotando", False) and self.piloto_completo() and pygame.K_UP not in self.app.teclas:
                    continue                                     # el piloto del GPS rodea la rampa: saltar es cosa tuya (con el acelerador pisado, conduces tú)
                return self._despegar(v, r, desv, lat)
            if alineado and -AJ("aviso") <= a < 0 and v.vel > 1:
                if r["id"] not in self._rampa_avisada:
                    self._rampa_avisada[r["id"]] = ahora
                    self.decir(AJ.frase("frases_alineado", metros=M.metros(-a), velocidad=int(r["velocidad"])))
                if self._t_rampa_toque <= 0:
                    rapido = v.vel * 3.6 >= r["velocidad"]
                    self._t_rampa_toque = AJ("repite") * (0.6 if rapido else 1.0)
                    self.son("rampa_aviso", cat="interfaz", vol=0.6, tono=1.5 if rapido else 0.85)
            elif d <= AJ("cerca") and r["id"] + ":cerca" not in self._rampa_avisada and r["id"] not in self._rampa_avisada:
                self._rampa_avisada[r["id"] + ":cerca"] = ahora
                self.son("rampa_aviso", xy=(r["x"], r["y"]), vol=0.7)
                self.decir(AJ.frase("frases_cerca", donde=tr("hacia el {c}").format(c=M.cardinal(M.rumbo_a(r["x"] - v.x, r["y"] - v.y)))))

    def _despegar(self, v, r, desv, lat):
        kmh = v.vel * 3.6
        if kmh < r["velocidad"]:
            self.son("salto_aterriza", vol=0.5)
            self.danar_vehiculo(v, AJ("dano_corto"))
            self.decir(AJ.frase("frases_corto", velocidad=int(r["velocidad"])))
            return
        largo = r["largo"] * min(1.5, kmh / r["velocidad"])
        v.rumbo = r["rumbo"] if desv <= AJ("limpio") else v.rumbo
        self._salto = {"r": r, "t": largo / max(1.0, v.vel), "limpio": desv <= AJ("limpio") and lat <= AJ("ancho"), "x0": v.x, "y0": v.y}
        self.son("salto", vol=0.9)
        self.app.vibrar(0.6, 0.4, 300)
        self.decir(AJ.frase("frases_despegue"), True)

    def salto_en_el_aire(self, v, dt):
        """Con el coche en el aire no hay mandos: sigue recto hasta caer. Devuelve True mientras vuela."""
        s = self._salto
        if s is None:
            return False
        if v is not self.j.veh:
            self._salto = None
            return False
        rad = math.radians(v.rumbo)
        v.x += math.sin(rad) * v.vel * dt
        v.y += math.cos(rad) * v.vel * dt
        s["t"] -= dt
        if s["t"] > 0:
            return True
        self._salto = None
        metros = math.hypot(v.x - s["x0"], v.y - s["y0"])
        sup = self.mundo.superficie(v.x, v.y)
        if sup in ("pared", "fuera"):
            v.x, v.y = self.mundo.punto_libre(v.x, v.y)
            self.son("choque", vol=0.9)
            self.danar_vehiculo(v, AJ("dano_mal"))
            v.vel *= 0.3
            self.decir(AJ.frase("frases_mal"))
        else:
            self.son("salto_aterriza", vol=0.9)
            self.app.vibrar(0.9, 0.5, 350)
            if s["limpio"] and sup in ("calzada", "via", "via_tren"):
                self._salto_limpio(s["r"], metros)
            else:
                self.danar_vehiculo(v, AJ("dano_corto"))
                self.decir(AJ.frase("frases_sucio"))
        if self.modo_asistido() and self.mundo.via_cercana(v.x, v.y)[2] <= M.CALZADA:
            self._alinear(v)
            v.aviso_cruce = None
        self._gps_tras_salto(v)
        return False

    def _gps_tras_salto(self, v):
        """Tras caer de un salto con un destino marcado, el GPS no se pierde (foro, 1.8.3): la ruta se calcula de nuevo
        desde donde has caído, sin quedarse con la de antes del salto (que pasaba por el cruce que acabas de sobrevolar), y
        la instrucción se dice al momento, después de lo del salto. Antes, el «¡Al aire!» cortaba la instrucción que se
        estaba diciendo y, como el cruce siguiente no cambiaba, el GPS no la repetía hasta el siguiente: con el lector de
        pantalla parecía que se había perdido. Con el piloto puesto se dice que sigue en cuanto sueltas el acelerador; si
        has caído fuera de la calzada, que te guía en cuanto vuelvas a una calle."""
        g = self.gps
        if not g:
            return
        if g.get("sigue") is None:
            g["ruta"] = []                                       # nada de quedarse con la ruta de antes del salto
        self._recalcular_gps()
        g = self.gps
        if not g:
            return
        clave, texto = self._instruccion()
        g["clave"], g["recordado"] = clave, None
        self.t_gps = 0.7
        self.son("gps_recalcula", cat="interfaz", vol=0.7)
        if self.mundo.via_cercana(v.x, v.y)[2] > M.ACERA + 2:
            aviso = AJ.frase("frases_gps_fuera", nombre=g["nombre"])
        elif self.piloto_completo():
            aviso = AJ.frase("frases_gps_piloto", nombre=g["nombre"])
        else:
            aviso = AJ.frase("frases_gps", nombre=g["nombre"])
        self.decir(aviso + (" " + texto if self.cfg["gps_voz"] else ""))     # sin la voz del GPS, solo el aviso

    def _salto_limpio(self, r, metros):
        j = self.j
        self.decir(AJ.frase("frases_limpio", metros=M.metros(metros)))
        j.stats["saltos_limpios"] = j.stats.get("saltos_limpios", 0) + 1
        if r.get("parque"):                                      # las del parque cuentan en su tanda, no en la colección (parque_rampas.py)
            return self.sis.parque_rampas.salto_limpio(r, metros)
        if r["id"] in j.saltos:
            premio = AJ.entero("premio_repetido")
        else:
            j.saltos.append(r["id"])
            premio = r["premio"]
            total = len(RAMPAS)
            self.son("logro", cat="interfaz", vol=0.6)
            self.decir(AJ.frase("frases_nuevo", nombre=r["nombre"], n=len([x for x in j.saltos if any(q["id"] == x for q in RAMPAS)]), total=total))
            if all(q["id"] in j.saltos for q in RAMPAS):
                self.decir(AJ.frase("frases_todos"))
        if premio > 0:
            if self.en_servidor:
                self.decir(tr("En un servidor en línea el salto cuenta, pero sin premio: el dinero lo lleva el servidor."))
            else:
                self.dar_dinero(premio, tr("Premio del salto"))

    def saltos_txt(self):
        hechos = [r for r in RAMPAS if r["id"] in self.j.saltos]
        return tr("Saltos limpios: {n} de {t}").format(n=len(hechos), t=len(RAMPAS))

    # ================================================================== paracaídas
    def diana_cercana(self, x, y, ident=None):
        cand = [d for d in DIANAS if d["mapa"] == self.mundo.id and (ident is None or d["id"] == ident)]
        if not cand and ident is not None:
            return self.diana_cercana(x, y)
        cand = [d for d in cand if math.hypot(d["x"] - x, d["y"] - y) <= AJP("diana_lejos") or ident is not None]
        return min(cand, key=lambda d: math.hypot(d["x"] - x, d["y"] - y)) if cand else None

    def empezar_caida(self, alt, desde, diana=None):
        if IP.bloquear(self) or IP.bloquear(self, "equipo", "paracaidas"):
            return
        j = self.j
        j.paracaidas = max(0, j.paracaidas - 1)
        j.agachado = False
        x, y = j.x, j.y
        ang = random.uniform(0, 360)
        fuerza = random.uniform(0, AJP("viento_max")) * self.cl_viento()      # con levante, más viento (clima.py)
        d = self.diana_cercana(x, y, diana or None)
        self.caida = {"alt": float(alt), "vz": 0.0, "abierto": False, "rumbo": float(j.rumbo), "diana": d, "auto": False, "frena": 0.0,
                      "viento": (math.sin(math.radians(ang)) * fuerza, math.cos(math.radians(ang)) * fuerza), "desde": desde}
        if self._canal_caida is not None:
            self._canal_caida.parar()
        self._canal_caida = self.son("viento_caida", bucle=True, vol=0.7, cat="ambiente")
        viento = tr("en calma") if fuerza < 1 else tr("del {c}, {f}").format(c=M.cardinal((ang + 180) % 360), f=tr("flojo") if fuerza < 3 else tr("fuerte"))
        self.decir(AJP.frase("frases_salto", alt=int(alt), viento=viento) + (" " + tr("La diana: {situar}.").format(situar=self.situar(d["x"], d["y"], d["nombre"])) if d else ""), True)
        if d:
            self.fijar_gps(d["x"], d["y"], d["nombre"], auto=True, radio=4, callar=True)
        j.stats["saltos_paracaidas"] = j.stats.get("saltos_paracaidas", 0) + 1

    def tecla_caida(self, ev):
        """Las teclas en el aire. Devuelve True si la tecla era para el paracaídas."""
        c = self.caida
        k = ev.key
        if k in (pygame.K_s, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            if not c["abierto"]:
                self._abrir_paracaidas()
            else:
                self.decir(tr("El paracaídas ya está abierto."), True)
            return True
        if k == pygame.K_w:
            d = c["diana"]
            self.decir(tr("{alt} metros.").format(alt=int(c["alt"])) + (" " + self.situar(d["x"], d["y"], d["nombre"]) + "." if d else ""), True)
            return True
        if k in (pygame.K_f, pygame.K_x, pygame.K_u, pygame.K_e):
            self.decir(tr("Estás en el aire."), True)
            return True
        return False

    def _abrir_paracaidas(self, auto=False):
        c = self.caida
        c["abierto"], c["auto"], c["vz"] = True, auto, AJP("bajada")
        if self._canal_caida is not None:
            self._canal_caida.parar()
        self.son("paracaidas_abrir", vol=0.9)
        self.app.vibrar(0.9, 0.3, 300)
        self._canal_caida = self.son("paracaidas_planeo", bucle=True, vol=0.5, cat="ambiente")
        self.decir(AJP.frase("frases_auto" if auto else "frases_abre", alt=int(c["alt"])), True)

    def paso_caida(self, dt):
        c = self.caida
        j = self.j
        t = self.app.teclas
        antes = c["alt"]
        vx, vy = c["viento"]
        if not c["abierto"]:
            c["vz"] = min(AJP("terminal"), c["vz"] + AJP("gravedad") * dt)
            c["alt"] -= c["vz"] * dt
            dx = (pygame.K_RIGHT in t) - (pygame.K_LEFT in t)
            dy = (pygame.K_UP in t) - (pygame.K_DOWN in t)
            mx, my = dx * AJP("caida_lateral") + vx * 0.5, dy * AJP("caida_lateral") + vy * 0.5
            if c["alt"] <= AJP("alt_auto"):
                self._abrir_paracaidas(auto=True)
        else:
            frena = pygame.K_DOWN in t
            c["frena"] = c["frena"] + dt if frena else 0.0
            c["alt"] -= (AJP("bajada_frenando") if frena else AJP("bajada")) * dt
            giro = (pygame.K_RIGHT in t) - (pygame.K_LEFT in t)
            if giro:
                cara = M.cardinal(c["rumbo"])
                c["rumbo"] = (c["rumbo"] + giro * AJP("giro") * dt) % 360
                if M.cardinal(c["rumbo"]) != cara:
                    self.decir(M.cardinal(c["rumbo"]).capitalize(), True)
            avance = AJP("avance_lento") if frena else AJP("avance_rapido") if pygame.K_UP in t else AJP("avance")
            rad = math.radians(c["rumbo"])
            mx, my = math.sin(rad) * avance + vx, math.cos(rad) * avance + vy
            j.rumbo = c["rumbo"]
        nx = max(1.0, min(self.mundo.ancho - 1.0, j.x + mx * dt))
        ny = max(1.0, min(self.mundo.alto - 1.0, j.y + my * dt))
        j.x, j.y = nx, ny
        paso = AJP("paso_altura")
        if int(antes // paso) != int(max(0.0, c["alt"]) // paso):
            self.son("tono_altitud", cat="interfaz", vol=0.6, tono=0.6 + 1.2 * max(0.0, min(1.0, c["alt"] / 1500.0)))
            m = int(round(c["alt"] / paso) * paso)
            if m % 100 == 0 and m > 0:
                self.decir(tr('{m} metros.').format(m=m))
        if c["alt"] <= 0:
            self._tomar_tierra()

    def _tomar_tierra(self):
        c = self.caida
        j = self.j
        self.caida = None
        if self._canal_caida is not None:
            self._canal_caida.parar()
            self._canal_caida = None
        if self.gps and c["diana"] and abs(self.gps["dest"][0] - c["diana"]["x"]) < 0.5:
            self.quitar_gps_auto()
        if self.mundo.tipo == "mar" and self.mundo.superficie(j.x, j.y) == "agua":
            self.son("salpicadura", vol=0.9)
            self.decir(AJP.frase("frases_agua"))
            self.empezar_a_nadar()
            return
        from . import agua_libre
        if not self.mundo.transitable(j.x, j.y) and not agua_libre.tierra_firme(self, j.x, j.y):
            j.x, j.y = self.mundo.punto_libre(j.x, j.y)
            self.son("paracaidas_toma", vol=0.8)
            self.danar_jugador(AJP("dano_tejado"), None)
            self.decir(AJP.frase("frases_tejado"))
            return
        self.son("paracaidas_toma", vol=0.9)
        suave = c["frena"] > 0.3 and not c["auto"]
        dano = (0 if suave else AJP("dano_toma")) + (AJP("dano_auto") if c["auto"] else 0)
        if dano > 0:
            self.danar_jugador(min(dano, max(0.0, j.salud - 5.0)), None)
        texto = AJP.frase("frases_toma" if suave else "frases_toma_dura")
        d = c["diana"]
        if d is not None:
            dist = math.hypot(d["x"] - j.x, d["y"] - j.y)
            puntos = 0
            if not c["auto"]:
                for n in (1, 2, 3, 4):
                    if dist <= AJP("radio_%d" % n):
                        puntos = AJP.entero("puntos_%d" % n)
                        break
            if puntos:
                texto += " " + AJP.frase("frases_diana", metros=M.metros(dist), diana=d["nombre"], puntos=puntos)
                mejor = int(j.paracaidismo.get(d["id"], 0))
                if puntos > mejor:
                    j.paracaidismo[d["id"]] = puntos
                    texto += " " + tr("Tu mejor marca en esta diana.")
                self.son("diana_ok", cat="interfaz", vol=0.6)
            else:
                texto += " " + AJP.frase("frases_fuera")
            self.decir(texto)
            euros = puntos * AJP.entero("euros_punto")
            if euros:
                if self.en_servidor:
                    self.decir(tr("En un servidor en línea los puntos cuentan, pero sin premio: el dinero lo lleva el servidor."))
                else:
                    self.dar_dinero(euros, tr("Premio de la diana"))
        else:
            self.decir(texto)

    def saltar_del_aparato(self):
        """Mayúsculas S volando: saltar en paracaídas. Pide confirmarlo con otra pulsación, porque el aparato se pierde."""
        if IP.bloquear(self) or IP.bloquear(self, "equipo", "paracaidas"):
            return
        v = self.j.veh
        if v is None or not v.modelo.get("vuela"):
            self.decir(tr("Para saltar en paracaídas hay que ir volando en un helicóptero o una avioneta, o subir a lo alto de un sitio de salto."), True)
            return
        if not self.vuelo_real():
            self.decir(tr("Para saltar del aparato hace falta el vuelo real, que tienes apagado en Opciones, Movimiento y conducción."), True)
            return
        alt = float(getattr(v, "alt", 0.0))
        if getattr(v, "fase", "tierra") not in ("vuelo", "sin_motor", "aterrizando") or alt < AJP("alt_aparato"):
            self.son("error", cat="interfaz")
            self.decir(tr("Muy bajo para saltar: hace falta estar a {alt} metros o más.").format(alt=AJP.entero("alt_aparato")), True)
            return
        if self.j.paracaidas <= 0:
            self.son("error", cat="interfaz")
            self.decir(tr("No llevas paracaídas. Se compran en los aeropuertos y los helipuertos."), True)
            return
        if self.t - self._t_confirma_salto > AJP("confirmar"):
            self._t_confirma_salto = self.t
            self.son("alarma_cabina", cat="interfaz", vol=0.5)
            self.decir(tr("¿Saltar? {nombre} se perderá. Pulsa otra vez Mayúsculas S para saltar.").format(nombre=v.nombre), True)
            return
        self._t_confirma_salto = -99.0
        x, y, rumbo = v.x, v.y, v.rumbo
        if self.secuestro and self.secuestro.get("veh") is v:
            self.secuestro = None
        if self.vuelo_trabajo and self.vuelo_trabajo.get("veh") is v:
            self.piloto_dejar(tr("Has saltado del aparato: el vuelo comercial se pierde."))
        self.salir_vehiculo(forzado=True)
        self.j.x, self.j.y, self.j.rumbo = x, y, rumbo
        rad = math.radians(rumbo)
        v.x = max(5.0, min(self.mundo.ancho - 5.0, x + math.sin(rad) * 250))
        v.y = max(5.0, min(self.mundo.alto - 5.0, y + math.cos(rad) * 250))
        if self.mundo.tipo != "mar":
            v.x, v.y = self.mundo.punto_libre(v.x, v.y)
        self._aparato_cae = {"v": v, "t": 5.0}
        self.empezar_caida(alt, "aparato")

    def actualizar_acrobacias(self, dt):
        a = self._aparato_cae
        if a is not None:
            a["t"] -= dt
            if a["t"] <= 0:
                self._aparato_cae = None
                v = a["v"]
                if not v.muerto and v in self.vehiculos and v is not self.j.veh:
                    self.decir(AJP.frase("frases_aparato"))
                    self.explotar(v)
