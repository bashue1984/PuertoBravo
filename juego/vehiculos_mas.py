"""Más vehículos (1.8.6, issue 143): conducir con lo que pesa, por dónde y cómo llevas el coche.

- Cambio manual (opcional): Mayúsculas con las flechas arriba y abajo suben y bajan la marcha. Cada marcha llega hasta su
  velocidad; con una marcha demasiado larga para lo que vas, el motor se ahoga y acelera poco. Se dice la marcha y suena
  la palanca. Con la velocidad fija puesta, esas teclas siguen siendo suyas.
- El peso de la carga: la mercancía y lo que llevas en la mochila, y los tuyos sentados contigo, hacen que acelere menos.
- El firme: por tierra, arena o hierba se va más despacio, salvo con un todoterreno.
- La suciedad: los kilómetros, la lluvia y los caminos lo ensucian. Muy sucio, se avisa una vez. Se lava en las
  gasolineras: a mano, que lleva su rato y suena cada paso, o en el túnel, pagando.
- El localizador de los coches robados: a veces el coche que te llevas lo tiene. Con la policía detrás, al rato cortan
  el motor a distancia. Parad[o|a], puedes buscarlo y arrancarlo (desde el móvil, en «Tu vehículo»).
- El registro del maletero: cuando la policía te para por correr, a veces mira el maletero. Si llevas mercancía, cosas
  robadas o un arma sin licencia, te lo encuentran.
- En el mar: fondear (echar el ancla) deja el barco quieto; sin ancla y con el motor apagado, la marea lo va moviendo. Se
  dice si la marea sube o baja.

Los números y las frases están en los datos (evolucion.json, ajuste_vehiculos_mas) y en el editor. Cada parte con su
opción (Opciones, Movimiento y conducción). Solo sin conexión. Subsistema p.sis.vehiculos_mas.
"""
import math
import random

import pygame

from . import contenido
from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import Menu, Opcion
from . import combustible, constructor_carga, cruces

AJ = Ajustes("vehiculos_mas", {
    "marchas": 5, "marcha_base": 0.22, "ahogo_acel": 0.45,
    "carga_por_hueco": 0.015, "carga_por_persona": 0.04, "carga_por_tonelada": 0.08, "carga_min": 0.55,
    "firme_factor": 0.72,
    "suciedad_km": 6, "suciedad_lluvia": 2, "suciedad_tierra": 3, "suciedad_aviso": 70, "lavar_precio": 8, "lavar_minutos": 25,
    "localizador_pct": 35, "corte_segundos": 45, "buscar_minutos": 10,
    "registro_pct": 40, "registro_busqueda": 3,
    "marea_deriva": 0.6,
    "aparcar_metros": 80, "aparcar_vel": 1.5, "aparcar_hueco": 6,      # aparcar junto a la acera (aparcado.py)
    "aparcar_maniobra_vel": 5, "aparcar_maniobra_min": 2.5, "aparcar_maniobra_max": 8, "aparcar_espera": 6,
    "aparcar_olvida_segundos": 120, "aparcar_olvida_metros": 150,
}, {
    "frases_marcha": [tr("{n}.")],
    "frases_ahoga": [tr("El motor se ahoga: baja una marcha.")],
    "frases_sucio": [tr("Tu vehículo está muy sucio. En las gasolineras se lava.")],
    "frases_lavado_mano": [tr("Mojas la carrocería con la manguera, la enjabonas con la esponja y la aclaras. Queda reluciente.")],
    "frases_lavado_tunel": [tr("Los cepillos giran, el agua a presión, el secado. Sale como nuevo.")],
    "frases_corte": [tr("El motor se para de golpe: la policía lo ha cortado a distancia con el localizador.")],
    "frases_localizador": [tr("Debajo del salpicadero encuentras una cajita con un piloto que parpadea: el localizador. Lo arrancas.")],
    "frases_sin_localizador": [tr("Buscas por todas partes y no hay ningún localizador.")],
    "frases_registro": [tr("«Abra el maletero, por favor.» Encuentran {cosas}.")],
    "frases_registro_limpio": [tr("«Abra el maletero, por favor.» Miran, no encuentran nada y te dejan ir.")],
    "frases_ancla": [tr("Echas el ancla. La cadena corre y el barco se queda quieto.")],
    "frases_levar": [tr("Levas el ancla.")],
    "frases_aparcas_en": [tr("Aparcas pegado a la acera de {lugar}.")],
    "frases_aparcas": [tr("Aparcas pegado a la acera.")],
    "frases_aparcar_rapido": [tr("Para primero: en marcha no se aparca.")],
    "frases_aparcar_no": [tr("Aquí no hay acera donde aparcar.")],
    "frases_aparcar_lleno": [tr("No hay ningún hueco libre junto a la acera.")],
    "frases_aparcar_maniobra": [tr("Maniobras para aparcar.")],
    "frases_aparcar_dejas": [tr("Dejas la maniobra.")],
    "frases_aparcar_estorbo": [tr("Hay algo en medio del hueco: dejas la maniobra.")],
    "frases_aparcar_persecucion": [tr("Con la policía detrás no hay tiempo de aparcar.")],
    "frases_aparcar_remolque": [tr("Con un remolque detrás no cabes en el hueco.")],
}, cero=("localizador_pct", "registro_pct", "suciedad_lluvia", "suciedad_tierra", "marea_deriva"))
MARCHAS = [tr("Primera"), tr("Segunda"), tr("Tercera"), tr("Cuarta"), tr("Quinta"), tr("Sexta")]
_AZAR = random.Random()                                         # sus tiradas no tocan el azar del resto del juego


def _cfg(p, k, serie=True):
    try:
        return p.cfg[k]
    except (KeyError, TypeError, AttributeError):
        return serie


def _con_ruedas(v):
    mo = getattr(v, "modelo", {}) or {}
    return not (mo.get("vuela") or mo.get("barco") or mo.get("motor") == "motor_bici")


@registrar
class VehiculosMas(Subsistema):
    nombre = "vehiculos_mas"

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)
        eventos.escuchar("evento", self._al_evento)
        self._metros = 0.0
        self._xy = None

    def si(self, k):
        return _cfg(self.p, k) not in (False, "no") and contenido.permite(self.p, "vehiculos_mas")

    # ------------------------------------------------------------------ el cambio manual
    def manual(self, v):
        return self.si("cambio_manual") and _cfg(self.p, "cambio_manual", False) is True and _con_ruedas(v)

    def marcha(self, v):
        n = int(getattr(v, "marcha_man", 1) or 1)
        return max(1, min(AJ.entero("marchas"), n))

    def tecla(self, k, mayus):
        """conduccion.tecla_coche: Mayúsculas flechas cambian de marcha. True si era suya."""
        v = self.j.veh
        if not mayus or k not in (pygame.K_UP, pygame.K_DOWN) or v is None or not self.manual(v):
            return False
        n = self.marcha(v) + (1 if k == pygame.K_UP else -1)
        if 1 <= n <= AJ.entero("marchas"):
            v.marcha_man = n
            self.p.son("marcha", vol=0.4)
        else:
            self.p.app.son("error")
        self.p.decir(AJ.frase("frases_marcha", n=MARCHAS[self.marcha(v) - 1]), True)
        return True

    def factor_vel(self, v):
        f = 1.0
        if self.manual(v):
            n, total = self.marcha(v), AJ.entero("marchas")
            f *= AJ("marcha_base") + (1 - AJ("marcha_base")) * n / total
        if self.si("firme") and _con_ruedas(v) and not (v.modelo.get("todoterreno") or "todoterreno" in str(v.modelo.get("tipo", ""))):
            try:
                sup = self.p.mundo.superficie(v.x, v.y)
            except (AttributeError, TypeError):
                sup = "asfalto"
            if sup in ("tierra", "arena", "hierba", "barro", "campo"):
                f *= AJ("firme_factor")
        return f

    def factor_acel(self, v):
        f = 1.0
        if self.manual(v):
            n, total = self.marcha(v), AJ.entero("marchas")
            minimo = v.modelo["vel_max"] * (n - 2) / total
            if n > 2 and v.vel < minimo:
                f *= AJ("ahogo_acel")
                if self.p.t - getattr(self, "_t_ahoga", -99) > 6:
                    self._t_ahoga = self.p.t
                    self.p.decir(AJ.frase("frases_ahoga"))
        if self.si("peso_carga"):
            f *= self.factor_carga()
        return f * self.p.sis.carretera.factor_peso(v)          # la carga del tráiler (carretera.py)

    def factor_carga(self):
        p = self.p
        huecos = p.moc_usado() if hasattr(p, "moc_usado") else 0
        v = self.j.veh
        gente = sum(1 for e in p.personas if e.tipo == "aliado" and not e.muerto and v is not None and e.dist(v.x, v.y) < 4)
        obra = constructor_carga.kilos(v) / 1000.0               # los materiales de obra de este vehículo
        return max(AJ("carga_min"), 1.0 - AJ("carga_por_hueco") * huecos - AJ("carga_por_persona") * gente - AJ("carga_por_tonelada") * obra)

    # ------------------------------------------------------------------ cada momento
    def _al_evento(self, cual="", datos=None, **kw):
        p = self.p
        v = p.j.veh
        if cual == "sube_vehiculo" and v is not None:
            v.marcha_man = 1
            if getattr(v, "robado", False) and not getattr(v, "propio", False) and not hasattr(v, "localizador") and _con_ruedas(v):
                v.localizador = _AZAR.random() * 100 < AJ("localizador_pct")
                v.t_corte = None

    def _al_tiempo(self, minutos, dt=0.0, azar=_AZAR):
        p, j = self.p, self.j
        v = j.veh
        if not dt or v is None or getattr(p, "en_servidor", False):
            self._xy = None
            return
        # la suciedad, por los metros recorridos
        if self._xy is not None and _con_ruedas(v) and self.si("suciedad_coche"):
            m = math.hypot(v.x - self._xy[0], v.y - self._xy[1])
            if m < 50:
                extra = (AJ("suciedad_lluvia") if getattr(p, "lluvia", False) else 0)
                try:
                    if p.mundo.superficie(v.x, v.y) in ("tierra", "arena", "barro", "campo"):
                        extra += AJ("suciedad_tierra")
                except (AttributeError, TypeError):
                    pass
                antes = float(getattr(v, "suciedad", 0.0) or 0.0)
                v.suciedad = min(100.0, antes + m / 1000.0 * (AJ("suciedad_km") + extra))
                if antes < AJ("suciedad_aviso") <= v.suciedad:
                    p.decir(AJ.frase("frases_sucio"))
        self._xy = (v.x, v.y)
        # el localizador: con la policía detrás, cortan el motor
        if getattr(v, "localizador", False) and self.si("localizador_corte"):
            if j.estrellas > 0:
                if getattr(v, "t_corte", None) is None:
                    v.t_corte = p.t + AJ("corte_segundos")
                elif p.t >= v.t_corte and not getattr(v, "motor_apagado", False):
                    v.motor_apagado = True
                    v.corte_localizador = True
                    p.son("motor_seco", vol=0.7)
                    p.decir(AJ.frase("frases_corte"), True)
            else:
                v.t_corte = None
        # el mar: la marea mueve el barco sin ancla y con el motor apagado
        if v.modelo.get("barco") and self.si("fondear") and not getattr(v, "ancla", False) and getattr(v, "motor_apagado", False) and abs(v.vel) < 0.5:
            ang = math.radians(self.marea_rumbo())
            v.x += math.sin(ang) * AJ("marea_deriva") * dt
            v.y -= math.cos(ang) * AJ("marea_deriva") * dt
        if getattr(v, "ancla", False):
            v.vel = 0.0

    # ------------------------------------------------------------------ la marea
    def marea_sube(self):
        h = (self.p.reloj / 60.0) % 12.4                         # dos mareas al día, más o menos
        return h < 6.2

    def marea_rumbo(self):
        return 0.0 if self.marea_sube() else 180.0

    def marea_txt(self):
        return tr("La marea sube.") if self.marea_sube() else tr("La marea baja.")

    # ------------------------------------------------------------------ lo que se hace con el vehículo
    def a_mano(self):
        """El vehículo que llevas o, a pie, el tuyo más cerca: el que se lava en una gasolinera o en un lavadero."""
        return self.j.veh or self._ultimo()

    def lavar(self, a_mano=True):
        p, v = self.p, self.a_mano()
        if v is None:
            return tr("No tienes ningún vehículo aquí.")
        if not a_mano:
            if not p.pagar(AJ.entero("lavar_precio")):
                return ""
            p.son("lavado_coches", vol=0.7)
            v.suciedad = 0.0
            return AJ.frase("frases_lavado_tunel")
        p.son("manguera", vol=0.7)
        if hasattr(p, "pasar_horas"):
            p.pasar_horas(AJ("lavar_minutos") / 60.0)
        v.suciedad = 0.0
        return AJ.frase("frases_lavado_mano")

    def _ultimo(self):
        p = self.p
        x, y = p.pos()
        cerca = [v for v in getattr(p, "vehiculos", []) if getattr(v, "propio", False) and not v.muerto and v.dist(x, y) < 25]
        return min(cerca, key=lambda v: v.dist(x, y)) if cerca else None

    def buscar_localizador(self):
        p, v = self.p, self.j.veh
        if v is None or abs(v.vel) > 0.5:
            return tr("Para el vehículo primero.")
        if hasattr(p, "pasar_horas"):
            p.pasar_horas(AJ("buscar_minutos") / 60.0)
        if getattr(v, "localizador", False):
            v.localizador = False
            if getattr(v, "corte_localizador", False):
                v.corte_localizador = False
                v.motor_apagado = False
            return AJ.frase("frases_localizador")
        v.localizador = False
        return AJ.frase("frases_sin_localizador")

    def ancla(self):
        p, v = self.p, self.j.veh
        if v is None or not v.modelo.get("barco"):
            return ""
        v.ancla = not getattr(v, "ancla", False)
        if v.ancla:
            v.vel = 0.0
            p.son("cadenas_grua", vol=0.6)
            return AJ.frase("frases_ancla") + " " + self.marea_txt()
        return AJ.frase("frases_levar")

    def estado_txt(self, v):
        partes = []
        if self.manual(v):
            partes.append(tr("en {m}").format(m=MARCHAS[self.marcha(v) - 1].lower()))
        s = float(getattr(v, "suciedad", 0) or 0)
        if s >= 30 and self.si("suciedad_coche"):
            partes.append(tr("muy sucio") if s >= AJ("suciedad_aviso") else tr("algo sucio"))
        if self.si("peso_carga") and self.factor_carga() < 0.95:
            partes.append(tr("cargado"))
        if constructor_carga.lleva(v):
            partes.append(tr("con materiales de obra: {m}, {k} kilos").format(m=constructor_carga.txt(v), k=int(round(constructor_carga.kilos(v)))))
        if v.modelo.get("barco") and self.si("fondear"):
            partes.append((tr("con el ancla echada") + ". " if getattr(v, "ancla", False) else "") + self.marea_txt())
        return ", ".join(partes)

    # ------------------------------------------------------------------ el registro del maletero
    def registro(self, azar=_AZAR):
        """realismo.vigilar_velocidad, tras la multa: a veces miran el maletero."""
        p, j = self.p, self.j
        if not self.si("registro_maletero") or azar.random() * 100 >= AJ("registro_pct"):
            return
        cosas = p.moc_comprometido() if hasattr(p, "moc_comprometido") else ""
        sin_licencia = [i for i in (j.armas or {}) if p.armas_d.get(i, {}).get("tipo") == "fuego"
                        and not p.sis.carnes.con_licencia(i, p.armas_d)] if hasattr(p.sis, "carnes") else []
        if sin_licencia:
            cosas = (cosas + tr(" y ") if cosas else "") + tr("un arma sin licencia")
        if cruces.activo(p) and p.j.heridas.polvora > p.dia * 1440 + p.reloj:      # la pólvora y el maletero (cruces.py)
            cosas = (cosas + tr(" y ") if cosas else "") + tr("restos de pólvora en tu ropa")
        if not cosas:
            p.decir(AJ.frase("frases_registro_limpio", rng=azar))
            return
        p.decir(AJ.frase("frases_registro", rng=azar, cosas=cosas), True)
        if hasattr(p, "moc_requisar"):
            p.moc_requisar()
        p.delito(AJ("registro_busqueda"), tr("lo que llevabas en el maletero"), siempre=True)

    # ------------------------------------------------------------------ menús
    def opciones_movil(self, Opcion_):
        p, v = self.p, self.j.veh
        if v is None or getattr(p, "en_servidor", False):
            return []
        return [Opcion_(tr("Tu vehículo ahora"), self.menu, ayuda=tr("La marcha, la suciedad, la carga y los materiales de obra, el localizador de un coche robado y, en el mar, el ancla y la marea."))]

    def menu(self):
        p = self.p

        def decir(fn):
            def f():
                t = fn()
                if t:
                    p.app.decir(t, True)
                m.refrescar(False)
            return f

        def ops():
            v = self.j.veh
            if v is None:
                return [Opcion(tr("Volver"), lambda: p.app.cerrar(m))]
            lista = [Opcion(lambda: self.estado_txt(v) or tr("Todo en orden."), ayuda=tr("Cómo va ahora tu vehículo."))]
            if getattr(v, "robado", False) and _con_ruedas(v) and self.si("localizador_corte"):
                lista.append(Opcion(tr("Buscar un localizador"), decir(self.buscar_localizador), ayuda=tr("Parad[o|a]: unos minutos mirando debajo del salpicadero y los asientos.")))
            if constructor_carga.lleva(v):
                lista.append(Opcion(tr("Dejar los materiales aquí"), lambda: self._dejar_materiales(m, v),
                                    ayuda=tr("Parad[o|a]. Los descargas en la calle y se pierden, para dejar libre el vehículo. En tu obra se descargan con la X, y en un almacén de materiales te los "
                                             "compran por menos.")))
            if v.modelo.get("barco") and self.si("fondear"):
                lista.append(Opcion(lambda: tr("Levar el ancla") if getattr(v, "ancla", False) else tr("Echar el ancla"), decir(self.ancla),
                                    ayuda=tr("Con el ancla, el barco no se mueve. Sin ella y con el motor apagado, la marea lo lleva.")))
            lista.append(Opcion(tr("Volver"), lambda: p.app.cerrar(m)))
            return lista
        m = Menu(p.app, tr("Tu vehículo ahora"), ops)
        p.app.abrir(m)

    def _dejar_materiales(self, menu, v):
        """Antes de tirar la carga, se pregunta: lo que se deja, se pierde."""
        p, app = self.p, self.p.app
        if abs(v.vel) > 0.5:
            app.son("error")
            return app.decir(tr("Para el vehículo primero."), True)

        def si():
            app.cerrar(m)
            app.decir(constructor_carga.dejar_material(p, v), True)
            menu.refrescar(False)
        m = Menu(app, tr("¿Dejar aquí {m}? Se pierden").format(m=constructor_carga.txt(v)),
                 [Opcion(tr("No, seguir con la carga"), lambda: app.cerrar(m)), Opcion(tr("Sí, dejarlos aquí"), si, callado=True, ayuda=tr("Los materiales se quedan en el suelo y no se recuperan."))])
        app.abrir(m)

    def opciones_lugar(self, l):
        p = self.p
        if l is None or not (combustible.tiene_surtidor(l) or getattr(l, "tipo", "") == "lavadero") or not self.si("suciedad_coche") or getattr(p, "en_servidor", False):
            return []
        decir = (lambda fn: (lambda: p.app.decir(fn() or "", True)))
        return [Opcion(tr("Lavar tu vehículo a mano"), decir(lambda: self.lavar(True)), ayuda=tr("Gratis, con la manguera y la esponja. Lleva un rato.")),
                Opcion(tr("Lavar tu vehículo en el túnel: {n} euros").format(n=AJ.entero("lavar_precio")), decir(lambda: self.lavar(False)), ayuda=tr("Rápido, pagando."))]


def opciones(si_no):
    return [si_no("cambio_manual", tr("Cambio manual"),
                  tr("Con sí, conduces con marchas: Mayúsculas con las flechas arriba y abajo suben y bajan la marcha. Cada marcha llega hasta su velocidad; con una "
                     "demasiado larga, el motor se ahoga. Con no, que es lo de serie, el cambio es automático.")),
            si_no("peso_carga", tr("El peso de la carga"),
                  tr("Con sí, que es lo de serie, lo que llevas en la mochila y los tuyos sentados contigo hacen que el vehículo acelere menos. Con no, da igual.")),
            si_no("firme", tr("El firme"),
                  tr("Con sí, que es lo de serie, por tierra, arena o hierba se va más despacio, salvo con un todoterreno. Con no, todo es asfalto.")),
            si_no("suciedad_coche", tr("La suciedad y el lavado"),
                  tr("Con sí, que es lo de serie, los kilómetros, la lluvia y los caminos ensucian tu vehículo, y se lava en las gasolineras: a mano, gratis y con su rato, "
                     "o en el túnel, pagando. Con no, siempre está limpio.")),
            si_no("localizador_corte", tr("El localizador de los coches robados"),
                  tr("Con sí, que es lo de serie, algunos coches que robas llevan localizador: con la policía detrás, al rato te cortan el motor. Parad[o|a], puedes "
                     "buscarlo desde el móvil, en Tu vehículo ahora. Con no, nunca.")),
            si_no("registro_maletero", tr("El registro del maletero"),
                  tr("Con sí, que es lo de serie, cuando la policía te para por correr, a veces mira el maletero: si llevas mercancía, cosas robadas o un arma sin "
                     "licencia, te lo encuentran. Con no, solo te multan.")),
            si_no("fondear", tr("Fondear y la marea"),
                  tr("Con sí, que es lo de serie, en el mar puedes echar el ancla desde el móvil; sin ella y con el motor apagado, la marea mueve el barco. Con no, "
                     "el barco se queda donde lo dejas."))]
