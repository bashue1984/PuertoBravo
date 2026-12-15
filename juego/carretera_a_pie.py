"""Bajarse del vehículo en la carretera y explorar a pie (issue 166).

En el viaje por carretera (carretera_viaje.py), la F aparta el vehículo al arcén, en el carril derecho y despacio, y te
bajas: con el piloto puesto, se lo pide al piloto, que se aparta y para. Entonces se abre esta pantalla: el vehículo se
queda en el arcén con el motor al ralentí y las luces de emergencia, que suenan y sirven de faro para volver; el tráfico
sigue pasando, el tiempo corre y la carga sigue en el tráiler.

A la izquierda queda la carretera y a la derecha el campo, el monte o los cerros, según el tramo. Por ahí hay cosas que
encontrar (un mirador, un arroyo, una fuente, una ermita, animales, fruta silvestre...): cada una suena desde donde está y
da algo pequeño, nunca dinero.

Teclas: las flechas andan (arriba, hacia donde ibas; abajo, hacia atrás; derecha, hacia el campo; izquierda, hacia la
carretera), y mantenidas siguen andando; Intro dice lo que hay cerca y, junto a una cosa, la usa; la V dice a qué distancia
y hacia dónde queda el vehículo; F1 lo explica; Escape o la F te suben y sigues el viaje donde lo dejaste.

Lo que se encuentra en cada tipo de tramo, los números y las frases están en data/datos/carreteras.json (secciones
hallazgos_carretera y ajuste_carretera_pie) y en el editor. Opciones «carretera_bajarse» y «carretera_bajarse_multa».
"""
import math
import random

import pygame

from . import carretera as C, mundo as M, tiempo_real
from .ajustes import Ajustes
from .i18n import tr

AJP = Ajustes("ajuste_carretera_pie", {
    "paso_m": 1.5, "paso_s": 0.45, "andar_ms": 1.3, "lejos_max": 400, "calzada_m": 1.5, "subir_m": 4, "tocar_m": 5, "cerca_m": 40,
    "oir_m": 150, "ref_m": 12, "hallazgos_n": 4, "compresion": 4, "vol_motor": 0.35, "vol_emergencia": 0.5, "vol_ambiente": 0.45,
    "vol_hallazgo": 0.6, "llamada_s": 6, "trafico_cada_s": 20, "trafico_vol": 0.6, "multa": 200, "multa_metros": 120,
    "multa_minutos": 20, "multa_pct": 50,
}, {
    "sonidos_paso_campo": ["paso_hierba0", "paso_hierba1"],
    "sonidos_paso_tierra": ["grava_pasos"],
    "sonidos_paso_arcen": ["paso_calzada0", "paso_calzada1"],
    "ambiente_noche": ["amb_noche"],
    "frases_bajas": [tr("Te apartas al arcén, dejas el motor al ralentí, pones las luces de emergencia y te bajas en el kilómetro {km}.")],
    "frases_paisaje": [tr("A la izquierda, la carretera; a la derecha, el campo.")],
    "frases_vuelves": [tr("Te subes, quitas las luces de emergencia y sigues el viaje en el kilómetro {km}.")],
    "frases_vuelves_andando": [tr("Vuelves andando hasta el vehículo: {metros}.")],
    "frases_calzada": [tr("Ahí empieza la calzada y pasan vehículos: no la cruzas.")],
    "frases_lejos": [tr("No te alejas más: perderías de oído el vehículo.")],
    "frases_llegas": [tr("Junto a ti: {nombre}. Pulsa Intro.")],
    "frases_nada": [tr("Aquí no hay nada a mano. Lo más cerca: {nombre}, a {metros}, {hacia}.")],
    "frases_nada_todo": [tr("Por aquí no queda nada más que ver.")],
    "frases_vehiculo": [tr("El vehículo está a {metros}, {hacia}.")],
    "frases_junto_vehiculo": [tr("Estás junto al vehículo. Escape o la F para subir.")],
    "frases_ya_usado": [tr("Ya has estado aquí. {desc}")],
    "frases_multa": [tr("A lo lejos, una patrulla de tráfico se para junto a tu vehículo y, al no verte, deja una multa en el parabrisas por "
                        "dejarlo mal parado en el arcén.")],
    "frases_sin": [tr("Con la opción de bajarse en la carretera quitada en Opciones, solo se para en las paradas.")],
    "frases_arcen_lejos": [tr("Para bajarte, ponte en el carril derecho y baja de {vel} por hora; con el piloto puesto, la F le pide que se aparte.")],
    "frases_arcen_pide": [tr("El piloto se aparta al arcén y para; luego te bajas.")],
    "frases_arcen_anula": [tr("El piloto sigue el viaje sin pararse.")],
}, cero=("hallazgos_n", "vol_ambiente", "vol_hallazgo", "trafico_vol", "multa", "multa_minutos", "multa_pct", "compresion"))

MOMENTOS = ("", "dia", "noche")


def hallazgos(datos):
    return [h for h in datos.get("hallazgos_carretera", []) if isinstance(h, dict) and h.get("id") and h.get("nombre")]


def _num(x, serie):
    return C._num(x, serie)


def del_tramo(tipo):
    """El tipo de tramo sin su _sube, _baja o _dos: «puerto_sube» es «puerto»."""
    for fin in ("_sube", "_baja", "_dos"):
        if tipo.endswith(fin):
            return tipo[:-len(fin)]
    return tipo


def sirve(h, tipo, noche):
    tramos = [str(x) for x in (h.get("tramos") or []) if str(x).strip()]
    if tramos and tipo not in tramos and del_tramo(tipo) not in tramos:
        return False
    momento = h.get("momento") or ""
    return momento == "" or (momento == "noche") == noche


def hacia(dx, dy):
    """Hacia dónde queda algo: delante es hacia donde ibas, la derecha el campo y la izquierda la carretera."""
    if math.hypot(dx, dy) < 1.0:
        return tr("aquí mismo")
    i = int(((math.degrees(math.atan2(dx, dy)) % 360.0) + 22.5) // 45) % 8
    return (tr("delante"), tr("delante a la derecha"), tr("a la derecha"), tr("detrás a la derecha"), tr("detrás"),
            tr("detrás a la izquierda"), tr("a la izquierda"), tr("delante a la izquierda"))[i]


def puede(p):
    return C._cfg(p, "carretera_bajarse", True) is True and not getattr(p, "en_servidor", False)


class Paseo:
    """A pie junto a la carretera. El vehículo está en (0, 0); x crece hacia el campo (la derecha) e y hacia delante."""
    pausa_mundo = True

    def __init__(self, viaje, azar=None):
        self.viaje, self.p, self.app = viaje, viaje.p, viaje.app
        self.azar = azar or random.Random()
        self.tramo = viaje.tramo()
        self.km = viaje.km
        self.x, self.y = AJP("calzada_m") + 0.5, 0.0
        self.t_paso = 0.0
        self.t_fuera = 0.0                       # segundos del mundo desde que te bajaste
        self.multado = False
        self.hecho = False
        self.pie = 0
        self.cosas = self._repartir()
        self.t_coche = self._siguiente_coche()
        self.coche = None                        # el vehículo que pasa ahora: {"y", "vel", "canal"}
        self.emergencia = self.ambiente = None
        self.canales = {}

    # ------------------------------------------------------------------ lo que hay
    def _repartir(self):
        noche = self.p.es_noche()
        cand = [h for h in hallazgos(self.p.datos) if sirve(h, self.tramo["tipo"], noche)]
        out = []
        for _ in range(min(len(cand), max(0, AJP.entero("hallazgos_n")))):
            h = self.azar.choices(cand, weights=[max(0.01, _num(c.get("peso"), 1)) for c in cand])[0]
            cand.remove(h)
            lo, hi = sorted((max(5.0, _num(h.get("lejos_min"), 30)), max(5.0, _num(h.get("lejos_max"), 180))))
            d = min(AJP("lejos_max") - 5, self.azar.uniform(lo, hi))
            a = math.radians(self.azar.uniform(-75, 75))
            out.append({"h": h, "x": AJP("calzada_m") + 4 + d * math.cos(a), "y": d * math.sin(a), "usado": False, "llegado": False})
        return out

    def dist_vehiculo(self):
        return math.hypot(self.x, self.y)

    def _cerca(self, radio):
        return sorted((c for c in self.cosas if math.hypot(c["x"] - self.x, c["y"] - self.y) <= radio),
                      key=lambda c: math.hypot(c["x"] - self.x, c["y"] - self.y))

    def paisaje(self):
        return str(self.tramo.get("paisaje") or "") or AJP.frase("frases_paisaje")

    def ayuda_txt(self):
        return tr("Exploras a pie junto a la carretera. El vehículo se ha quedado en el arcén con las luces de emergencia: su tic tac y el motor al "
                  "ralentí te dicen dónde está. Las flechas andan, y mantenidas siguen andando: arriba, hacia donde ibas; abajo, hacia atrás; derecha, "
                  "hacia el campo; izquierda, hacia la carretera, que no se cruza. Lo que hay por ahí suena desde donde está. Intro dice lo que tienes "
                  "cerca y, junto a una cosa, la usas: beber, descansar, mirar, hacer una foto. La V dice a qué distancia y hacia dónde queda el "
                  "vehículo. Escape o la F te suben y sigues el viaje donde lo dejaste. El tiempo corre y el tráfico sigue pasando; si te alejas "
                  "mucho y tardas, te pueden multar por dejar el vehículo mal parado.")

    # ------------------------------------------------------------------ la pantalla
    def al_entrar(self):
        vj, app = self.viaje, self.app
        if vj.rodar is not None:
            vj.rodar.volumen(0.0)
        if vj.ruido is not None:
            vj.ruido.parar()
            vj.ruido = None
        vj.callar_fuera()
        if vj.motor is not None:
            vj.motor.tono(vj.v.modelo.get("tono", 1.0) * 0.55)
        self.emergencia = app.son("intermitente", bucle=True, vol=0.0)
        amb = (AJP.lista("ambiente_noche") or [""])[0] if self.p.es_noche() else ""
        self.ambiente = app.son(amb or self.tramo.get("ambiente") or "amb_campo", bucle=True, vol=AJP("vol_ambiente"))
        for c in self.cosas:
            if c["h"].get("sonido") and c["h"].get("bucle"):
                self.canales[id(c)] = app.son(str(c["h"]["sonido"]), bucle=True, vol=0.0)
            c["t"] = self.azar.uniform(0, AJP("llamada_s"))
        app.son("puerta_coche", vol=0.6)
        self.app.decir(AJP.frase("frases_bajas", km=C.km_txt(self.km)) + " " + self.paisaje() + " "
                       + tr("Las flechas andan, Intro dice lo que hay cerca, la V dónde queda el vehículo y Escape te sube. F1 lo explica."), True)
        self._sonar(0.0)

    def tecla(self, ev):
        k = ev.key
        if self.hecho:
            return
        if k == pygame.K_F1:
            self.app.decir(self.ayuda_txt(), True)
        elif k in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT):
            self.andar(k)
            self.t_paso = AJP("paso_s")
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.intro()
        elif k == pygame.K_v:
            self.app.decir(self.vehiculo_txt(), True)
        elif k in (pygame.K_ESCAPE, pygame.K_f):
            self.volver()

    def vehiculo_txt(self):
        if self.dist_vehiculo() <= AJP("subir_m"):
            return AJP.frase("frases_junto_vehiculo")
        return AJP.frase("frases_vehiculo", metros=M.metros(self.dist_vehiculo()), hacia=hacia(-self.x, -self.y))

    def andar(self, k):
        dx, dy = {pygame.K_UP: (0, 1), pygame.K_DOWN: (0, -1), pygame.K_LEFT: (-1, 0), pygame.K_RIGHT: (1, 0)}[k]
        nx, ny = self.x + dx * AJP("paso_m"), self.y + dy * AJP("paso_m")
        if nx < -AJP("calzada_m"):
            self.app.son("menu_borde", vol=0.5)
            self.app.decir(AJP.frase("frases_calzada"), True)
            return False
        if math.hypot(nx, ny) > AJP("lejos_max"):
            self.app.son("menu_borde", vol=0.5)
            self.app.decir(AJP.frase("frases_lejos"), True)
            return False
        self.x, self.y = nx, ny
        if self.x <= AJP("calzada_m"):
            sonidos = AJP.lista("sonidos_paso_arcen")
        elif self.tramo.get("firme") == "tierra":
            sonidos = AJP.lista("sonidos_paso_tierra")
        else:
            sonidos = AJP.lista("sonidos_paso_campo")
        if sonidos:
            self.pie += 1
            self.app.son(sonidos[self.pie % len(sonidos)], vol=0.5)
        for c in self._cerca(AJP("tocar_m")):
            if not c["llegado"]:
                c["llegado"] = True
                self.app.decir(AJP.frase("frases_llegas", nombre=c["h"]["nombre"]), True)
                break
        return True

    def intro(self):
        a_mano = self._cerca(AJP("tocar_m"))
        if a_mano:
            return self.usar(a_mano[0])
        cerca = self._cerca(AJP("cerca_m"))
        if cerca:
            partes = [tr("{nombre}, a {metros}, {hacia}.").format(nombre=C.mayus(c["h"]["nombre"]), metros=M.metros(math.hypot(c["x"] - self.x, c["y"] - self.y)),
                                                               hacia=hacia(c["x"] - self.x, c["y"] - self.y)) for c in cerca]
            self.app.decir(" ".join(partes), True)
            return None
        if self.dist_vehiculo() <= AJP("subir_m"):
            texto = AJP.frase("frases_junto_vehiculo") + " "
        else:
            texto = ""
        quedan = sorted((c for c in self.cosas if not c["usado"]), key=lambda c: math.hypot(c["x"] - self.x, c["y"] - self.y))
        if quedan:
            c = quedan[0]
            texto += AJP.frase("frases_nada", nombre=c["h"]["nombre"], metros=M.metros(math.hypot(c["x"] - self.x, c["y"] - self.y)),
                               hacia=hacia(c["x"] - self.x, c["y"] - self.y))
        else:
            texto += AJP.frase("frases_nada_todo")
        self.app.decir(texto, True)
        return None

    def usar(self, c):
        """Lo que da cada cosa, una vez por parada: beber, comer, descansar, ánimo o solo lo que se ve. Nunca dinero."""
        h, p = c["h"], self.p
        desc = str(h.get("desc") or "")
        if c["usado"]:
            self.app.decir(AJP.frase("frases_ya_usado", desc=desc).strip(), True)
            return None
        c["usado"] = True
        if h.get("usar_sonido"):
            self.app.son(str(h["usar_sonido"]), vol=0.7)
        hambre, sed = max(0.0, _num(h.get("hambre"), 0)), max(0.0, _num(h.get("sed"), 0))
        if hambre or sed:
            p.tomar(hambre, sed)
        minutos = max(0.0, _num(h.get("minutos"), 0))
        if minutos:
            self._pasar(minutos * 60.0)
        texto = " ".join(x for x in (desc, str(h.get("frase") or "")) if x)
        self.app.decir(texto, True)
        animo = _num(h.get("animo"), 0)
        if animo:
            p.cambiar_animo(animo)
        return texto

    def volver(self):
        """Te subes al vehículo y sigues el viaje en el mismo kilómetro; si estás lejos, vuelves andando y pasa ese rato."""
        if self.hecho:
            return
        d = self.dist_vehiculo()
        texto = ""
        if d > AJP("subir_m"):
            self._pasar(d / max(0.1, AJP("andar_ms")) * max(1.0, AJP("compresion")))
            texto = AJP.frase("frases_vuelves_andando", metros=M.metros(d)) + " "
        self.hecho = True
        self._callar()
        self.app.cerrar(self)
        self.app.son("puerta_coche", vol=0.6)
        self.viaje.al_volver(texto + AJP.frase("frases_vuelves", km=C.km_txt(self.viaje.km)))

    def cerrado(self):
        if not self.hecho:                                       # si algo cierra la pantalla por fuera, vuelves igual
            self.hecho = True
            self._callar()
            self.viaje.al_volver("")

    def _callar(self):
        canales = [self.emergencia, self.ambiente, *self.canales.values()]
        if self.coche is not None:
            canales.append(self.coche["canal"])
        for c in canales:
            if c is not None:
                c.parar()
        self.emergencia = self.ambiente = self.coche = None
        self.canales = {}

    # ------------------------------------------------------------------ cada momento
    def _pasar(self, segundos):
        self.viaje.t_mundo += segundos
        self.t_fuera += segundos

    def actualizar(self, dt):
        if self.hecho:
            return
        self.t_paso -= dt
        if self.t_paso <= 0:
            for k in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT):
                if k in self.app.teclas:
                    self.andar(k)
                    self.t_paso = AJP("paso_s")
                    break
        self._pasar(dt * tiempo_real.compresion(self.app.cfg, AJP("compresion")))
        self._trafico(dt)
        self._multa()
        self._sonar(dt)

    def _siguiente_coche(self):
        densidad = self.tramo["trafico"] * C.factor_trafico(self.p)
        if densidad <= 0:
            return None
        return self.azar.expovariate(densidad / max(1.0, AJP("trafico_cada_s")))

    def _trafico(self, dt):
        """El tráfico sigue pasando por la carretera: se oye acercarse, pasar por tu izquierda y alejarse."""
        co = self.coche
        if co is not None:
            co["y"] += co["vel"] * dt
            if co["y"] > 200:
                co["canal"].parar()
                self.coche = None
            return
        if self.t_coche is None:
            return
        self.t_coche -= dt
        if self.t_coche > 0:
            return
        self.t_coche = self._siguiente_coche()
        camion = self.azar.random() * 100 < self.tramo["camiones"]
        vel = self.azar.uniform(0.6, 0.95) * min(self.tramo["limite"], 85 if camion else self.tramo["limite"]) / 3.6
        self.coche = {"y": -200.0, "vel": vel, "canal": self.app.son("motor_camion" if camion else "motor_coche", bucle=True, vol=0.0)}

    def _multa(self):
        if self.multado or C._cfg(self.p, "carretera_bajarse_multa", True) is not True:
            return
        if self.dist_vehiculo() < AJP("multa_metros") or self.t_fuera < AJP("multa_minutos") * 60:
            return
        self.multado = True                                      # una tirada por parada
        if self.azar.random() * 100 >= AJP("multa_pct"):
            return
        self.app.son("sirena_lejana", vol=0.5)
        self.app.decir(AJP.frase("frases_multa"), True)
        self.p.multar(tr("dejar el vehículo mal parado en el arcén"), AJP.entero("multa"), 0)

    def _situar(self, canal, x, y, vol):
        """Un sonido en (x, y), oído desde donde estás: más bajo cuanto más lejos y a su lado."""
        if canal is None:
            return
        dx, dy = x - self.x, y - self.y
        d = math.hypot(dx, dy)
        canal.volumen(vol * AJP("ref_m") / (AJP("ref_m") + d) if d <= AJP("oir_m") else 0.0)
        canal.pan = max(-0.9, min(0.9, dx / max(5.0, d)))

    def _sonar(self, dt):
        vj = self.viaje
        self._situar(self.emergencia, 0.0, 0.0, AJP("vol_emergencia"))
        self._situar(vj.motor, 0.0, 0.0, AJP("vol_motor"))
        if self.coche is not None:
            self._situar(self.coche["canal"], -AJP("calzada_m") - 2.0, self.coche["y"], AJP("trafico_vol"))
        for c in self.cosas:
            h = c["h"]
            canal = self.canales.get(id(c))
            if canal is not None:
                self._situar(canal, c["x"], c["y"], AJP("vol_hallazgo"))
            elif h.get("sonido") and not h.get("bucle"):
                c["t"] = c.get("t", 0.0) - dt
                d = math.hypot(c["x"] - self.x, c["y"] - self.y)
                if c["t"] <= 0 and d <= AJP("oir_m"):
                    c["t"] = AJP("llamada_s") * self.azar.uniform(0.7, 1.5)
                    dx = c["x"] - self.x
                    self.app.son(str(h["sonido"]), vol=AJP("vol_hallazgo") * AJP("ref_m") / (AJP("ref_m") + d),
                                 pan=max(-0.9, min(0.9, dx / max(5.0, d))))
