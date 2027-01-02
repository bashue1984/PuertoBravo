"""Avisos que se oyen mejor (1.8.5, del estudio de otros juegos accesibles). Varias opciones en Opciones, Orientación y
avisos; F1 lo explica en cada una.

- «A tiro»: un tono cuando alguien que va a por ti entra en el alcance del arma que llevas en la mano, y otro cuando sale.
  Para apuntar sin ver: sabes si ya le alcanzas antes de disparar.
- Primero el sonido y luego la voz: en los avisos importantes (un logro, un reto cumplido) la frase espera a que acabe su
  sonido, para que no se pisen.
- El parte de la noche: lo que pasa a medianoche (tus negocios, tu banda, el banco, la familia...) se dice todo junto, sin
  repetir lo mismo dos veces, y se puede volver a oír en el móvil, en Parte de la noche. O solo cuántas cosas han pasado,
  o uno detrás de otro como antes.
- Buscar en lo que se ha dicho: en el móvil, escribes una palabra y salen los mensajes del historial que la tienen.
- Control F7 calla un rato la música y el ambiente, para oír bien una conversación; Control F8 los devuelve.
- Qué puedo hacer ahora: en el móvil, junto al objetivo, unas pocas ideas según cómo va tu partida (un pedido que
  caduca, un ascenso que espera, la cita a la que te han citado, un barrio que flojea...).
- Los retos de la semana: cada lunes del juego, uno o dos retos con su premio, si quieres (opción «retos_semana»).

Subsistema p.sis.avisos; el estado en j.avisos (estado_evolucion.py). Los números, los retos y las frases están en los
datos (evolucion.json, secciones avisos_juego y retos_semana) y en el editor.
"""
import random

from . import contenido
from . import registro
from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import EntradaTexto, Menu, Opcion

AJ = Ajustes("avisos_juego", {
    "pausa_voz": 0.7, "parte_min": 3, "parte_guardar": 40, "ideas": 3, "retos": 2, "reto_dias": 7,
}, {
    "frases_parte": [tr("Esta noche: {texto}")],
    "frases_parte_resumen": [tr("Han pasado {n} cosas esta noche. Las oyes en el móvil, en Parte de la noche.")],
    "frases_reto_nuevo": [tr("Retos de esta semana: {lista}. Los ves en el móvil, en Qué puedo hacer ahora.")],
    "frases_reto_hecho": [tr("Reto cumplido: {reto}. Te llevas {euros} euros.")],
    "frases_silencio": [tr("La música y el ambiente callan. Control F8 los devuelve.")],
    "frases_sonido": [tr("Vuelven la música y el ambiente.")],
}, cero=("retos",))

# Los retos de serie: lo que se cuenta (una cifra de las estadísticas), cuánto en la semana y el premio
RETOS_SERIE = [
    {"id": "misiones", "stat": "misiones", "n": 3, "euros": 1500, "texto": tr("completa {n} misiones")},
    {"id": "vendidos", "stat": "coches_vendidos", "n": 2, "euros": 1200, "texto": tr("vende {n} coches en el concesionario")},
    {"id": "armas", "stat": "armas_vendidas", "n": 6, "euros": 2000, "texto": tr("vende {n} armas de tu taller")},
    {"id": "peces", "stat": "peces", "n": 10, "euros": 600, "texto": tr("pesca {n} peces")},
    {"id": "robados", "stat": "vehiculos_robados", "n": 3, "euros": 800, "texto": tr("roba {n} vehículos")},
    {"id": "joyas", "stat": "joyas_regaladas", "n": 1, "euros": 500, "texto": tr("regala {n} joya a alguien de tu vida social")},
    {"id": "atracos", "stat": "atracos_locales", "n": 2, "euros": 900, "texto": tr("atraca {n} locales")},
    {"id": "taxi", "stat": "carreras_taxi", "n": 5, "euros": 700, "texto": tr("haz {n} carreras de taxi")},
]
_RETOS = {"lista": [dict(x) for x in RETOS_SERIE]}


def configurar(d):
    v = [x for x in d.get("retos_semana", []) if isinstance(x, dict) and x.get("id") and x.get("stat")]
    _RETOS["lista"] = v or [dict(x) for x in RETOS_SERIE]


def _cfg(p, k, serie):
    try:
        return p.cfg[k]
    except (KeyError, TypeError, AttributeError):
        return serie


@registrar
class Avisos(Subsistema):
    nombre = "avisos"

    def __init__(self, p):
        super().__init__(p)
        self._a_tiro = False
        self._cola = []                                          # [[segundos, texto]]: la voz que espera a su sonido
        self._silencio = False

    def conectar(self, eventos):
        eventos.escuchar("jugador", self._al_tiempo)
        eventos.escuchar("dia_nuevo", self._al_dia)

    # ------------------------------------------------------------------ primero el sonido
    def sonar_y_decir(self, sonido, texto, interrumpir=False):
        """Suena y, al acabar, lo dice. Con la opción apagada, a la vez, como siempre."""
        p = self.p
        p.son(sonido, cat="interfaz")
        if not _cfg(p, "voz_tras_sonido", True):
            p.decir(texto, interrumpir)
            return
        self._cola.append([AJ("pausa_voz"), texto, interrumpir])

    # ------------------------------------------------------------------ a tiro
    def _blancos(self):
        p = self.p
        j = p.j
        if j.veh is not None or getattr(p, "transicion", None):
            return False
        d = p.armas_d.get(j.arma) or {}
        alcance = float(d.get("alcance", 0) or 0)
        if alcance <= 0:
            return False
        x, y = p.pos()
        for q in p.personas:
            if q.muerto or q.tipo in ("aliado", "perro", "perro_policia", "civil") and not getattr(q, "hostil", False):
                continue
            if (getattr(q, "hostil", False) or q.tipo in ("enemigo", "banda")) and q.dist(x, y) <= alcance:
                return True
        return False

    def _al_tiempo(self, minutos=0.0, dt=0.0):
        p = self.p
        if self._cola:
            for x in self._cola:
                x[0] -= dt
            listos = [x for x in self._cola if x[0] <= 0]
            self._cola = [x for x in self._cola if x[0] > 0]
            for _, texto, interrumpir in listos:
                p.decir(texto, interrumpir)
        if not _cfg(p, "aviso_a_tiro", True):
            self._a_tiro = False
            return
        ahora = self._blancos()
        if ahora != self._a_tiro:
            self._a_tiro = ahora
            p.son("a_tiro_entra" if ahora else "a_tiro_sale", cat="interfaz", vol=0.6)

    # ------------------------------------------------------------------ el parte de la noche
    def agrupar(self, fn):
        """Lo que se dice mientras corre fn (la medianoche) se junta en un parte. Con «uno a uno», como antes."""
        p = self.p
        modo = _cfg(p, "parte_noche", "agrupado")
        if modo == "uno_a_uno" or "decir" in vars(p):
            return fn()
        dicho = []
        p.decir = lambda texto, *a, **kw: dicho.append(str(texto)) if texto else None
        try:
            return fn()
        finally:
            del p.decir
            vistos, lista = set(), []
            for t in dicho:
                if t.strip() and t not in vistos:
                    vistos.add(t)
                    lista.append(t.strip())
            if lista:
                st = self.j.avisos
                st.parte = lista[-AJ.entero("parte_guardar"):]
                st.parte_dia = p.dia
                if len(lista) < AJ("parte_min"):
                    for t in lista:
                        p.decir(t)
                elif modo == "resumen":
                    p.decir(AJ.frase("frases_parte_resumen", n=len(lista)))
                else:
                    p.decir(AJ.frase("frases_parte", texto=" ".join(lista)))

    def menu_parte(self):
        app = self.p.app
        st = self.j.avisos
        ops = [Opcion(t, ayuda=tr("Una de las cosas que pasaron esta noche.")) for t in st.parte] or [Opcion(tr("Esta noche no ha pasado nada que contar"), ayuda=tr("Esta noche no ha pasado nada que contar."))]
        ops.append(Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve atrás. También sirve Escape.")))
        m = Menu(app, tr("Parte de la noche del día {d}").format(d=st.parte_dia) if st.parte else tr("Parte de la noche"), ops)
        app.abrir(m)

    # ------------------------------------------------------------------ buscar en el historial
    def buscar(self, palabra):
        palabra = str(palabra or "").strip().lower()
        if not palabra:
            return []
        return [t for t in reversed(list(self.p.voz.historial)) if palabra in t.lower()]

    def menu_buscar(self):
        app = self.p.app

        def hecho(texto):
            hallados = self.buscar(texto)
            ops = [Opcion(t, ayuda=tr("Lo que se dijo en la partida y tiene lo que buscas.")) for t in hallados[:60]] or [Opcion(tr("Nada de lo dicho tiene «{p}»").format(p=texto), ayuda=tr("No se ha dicho nada con lo que buscas. Prueba con otra palabra."))]
            ops.append(Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve atrás. También sirve Escape.")))
            m = Menu(app, tr("Lo dicho con «{p}»: {n}").format(p=texto, n=len(hallados)), ops, intro=tr("Lo más reciente primero"))
            app.abrir(m)
        app.abrir(EntradaTexto(app, tr("Buscar en lo que se ha dicho: escribe una palabra y pulsa Intro"), hecho))

    # ------------------------------------------------------------------ silencio
    def silencio(self, volver):
        """Control F7 calla la música y el ambiente (sin tocar Opciones); Control F8 los devuelve."""
        p = self.p
        if volver or self._silencio:
            self._silencio = False
            p.app.aplicar_volumenes()
            p.decir(AJ.frase("frases_sonido"), True)
            return
        self._silencio = True
        for k in ("musica", "ambiente"):
            p.app.mez.vols[k] = 0.0
        p.decir(AJ.frase("frases_silencio"), True)

    # ------------------------------------------------------------------ qué puedo hacer ahora
    def ideas(self):
        """Unas pocas ideas según cómo va tu partida: lo que caduca o espera primero."""
        p, out = self.p, []

        def probar(fn):
            try:
                t = fn()
                if t:
                    out.append(t)
            except Exception:      # noqa: BLE001  (frontera: se registra y se sigue)
                registro.excepcion("avisos", "Fallo al mirar una idea")
                pass

        def pedido():
            if not p.imp_tuyos("taller_armas"):
                return ""
            for x in p.arm_pedidos():
                if int(x["hasta"]) <= p.dia + 1:
                    return tr("{b} espera {n} de {a} y el pedido caduca mañana: está en tu taller de armas.").format(b=x["banda"], n=x["n"], a=p.arm_nombre(x["arma"]))
            return ""

        def cita():
            st = p.j.esquiva
            if st.prueba and int(st.prueba.get("dia", -1)) == p.dia:
                l = p.lug(st.prueba.get("lugar"))
                return tr("{n} te ha citado hoy a las {h} en {l}.").format(n=p.sis.esquiva.su_nombre(), h=st.prueba.get("hora", "?"), l=l.nombre if l else "?")
            return ""

        def ascenso():
            n = len(p.sis.ascensos.esperan()) if p.bp_activa() else 0
            return tr("En tu banda, {n} esperan un ascenso para el que no hay hueco: Tu banda, Rangos.").format(n=n) if n else ""

        def joyas():
            listos = [x for x in p.j.joyeria.get("encargos", []) if int(x.get("dia", 99999)) <= p.dia] if isinstance(getattr(p.j, "joyeria", None), dict) else []
            return tr("Tienes {n} encargos listos en la joyería.").format(n=len(listos)) if listos else ""

        def barrio():
            flojos = [b for b, v in (p.rec().get("lealtad", {}) or {}).items() if b in p.j.territorios and float(v) < 30] if hasattr(p, "rec") else []
            return tr("Tu barrio {b} flojea: invertir en él sube su lealtad.").format(b=flojos[0]) if flojos else ""

        def retos():
            st = self.j.avisos
            pendientes = [r for r in st.retos if not r.get("hecho")]
            return (tr("Retos de la semana: ") + "; ".join(self.reto_txt(r) for r in pendientes) + ".") if pendientes else ""

        def apagon():
            return p.sis.apagones.idea()

        def temblor():
            return p.sis.temblores.idea()
        for fn in (pedido, cita, ascenso, joyas, barrio, p.sis.ampliaciones.idea, p.sis.cabina.idea, apagon, temblor, retos):
            probar(fn)
        return out[:max(1, AJ.entero("ideas") + (1 if self.j.avisos.retos else 0))]

    def ideas_txt(self):
        lista = self.ideas()
        return " ".join(lista) if lista else tr("Nada urgente. Mira las misiones, los encargos de tus negocios o da una vuelta por la ciudad.")

    # ------------------------------------------------------------------ los retos de la semana
    def _stat(self, reto):
        return int(self.p.j.stats.get(reto.get("stat", ""), 0) or 0)

    def reto_txt(self, r):
        d = next((x for x in _RETOS["lista"] if x["id"] == r.get("id")), {})
        hecho = max(0, self._stat(d) - int(r.get("base", 0)))
        return tr("{texto}: llevas {h} de {n}, premio {e} euros").format(texto=str(d.get("texto", r.get("id"))).format(n=r.get("n", 1)), h=min(hecho, int(r.get("n", 1))),
                                                                          n=r.get("n", 1), e=r.get("euros", 0))

    def _al_dia(self, dia):
        p, st = self.p, self.j.avisos
        if not contenido.permite(p, "avisos_juego") or not _cfg(p, "retos_semana", True):
            st.retos = []
            return
        for r in st.retos:
            d = next((x for x in _RETOS["lista"] if x["id"] == r.get("id")), None)
            if d is not None and not r.get("hecho") and self._stat(d) - int(r.get("base", 0)) >= int(r.get("n", 1)):
                r["hecho"] = True
                p.dar_dinero(int(r.get("euros", 0)))
                self.sonar_y_decir("logro", AJ.frase("frases_reto_hecho", reto=str(d.get("texto", "")).format(n=r.get("n", 1)), euros=r.get("euros", 0)))
        if st.semana < 0 or dia - st.semana >= AJ("reto_dias"):
            st.semana = dia
            rng = random.Random(f"retos:{getattr(p.j, 'semilla', 0)}:{dia}")
            cand = list(_RETOS["lista"])
            st.retos = [{"id": d["id"], "n": int(d.get("n", 1)), "euros": int(d.get("euros", 0)), "base": self._stat(d), "hecho": False}
                        for d in rng.sample(cand, min(len(cand), AJ.entero("retos")))]
            if st.retos:
                p.decir(AJ.frase("frases_reto_nuevo", lista="; ".join(self.reto_txt(r) for r in st.retos)))

    # ------------------------------------------------------------------ el móvil
    def opciones_movil(self, Opcion):
        """Arriba del móvil, junto al objetivo actual (menus_movil.py)."""
        return [Opcion(tr("Qué puedo hacer ahora"), lambda: self.p.app.decir(self.ideas_txt(), True),
                       ayuda=tr("Unas pocas ideas según cómo va tu partida: lo que caduca, lo que espera y los retos de la semana.")),
                Opcion(lambda: tr("Parte de la noche: {n}").format(n=len(self.j.avisos.parte)), self.menu_parte,
                       ayuda=tr("Lo que pasó la última medianoche, una cosa por línea.")),
                Opcion(tr("Buscar en lo que se ha dicho"), self.menu_buscar, ayuda=tr("Escribes una palabra y salen los mensajes del historial que la tienen, lo último primero."))]


def opciones(lista_p, si_no):
    """En Opciones, Orientación y avisos (menus_opciones.py)."""
    return [
        si_no("aviso_a_tiro", tr("Aviso de a tiro"),
              tr("Con sí, que es lo de serie, suena un tono cuando alguien que va a por ti entra en el alcance del arma que llevas en la mano, y otro distinto "
                 "cuando sale. Así sabes si ya le alcanzas antes de disparar. Con no, no suena.")),
        si_no("voz_tras_sonido", tr("En los avisos importantes, primero el sonido y luego la voz"),
              tr("Con sí, que es lo de serie, en un logro o un reto cumplido la frase espera a que acabe su sonido, para que no se pisen. Con no, a la vez, como antes.")),
        lista_p("parte_noche", tr("El parte de la noche"),
                {"agrupado": tr("todo junto"), "resumen": tr("solo cuántas cosas"), "uno_a_uno": tr("uno a uno, como antes")},
                tr("Lo que pasa a medianoche: lo que dan tus negocios, tu banda, el banco, la familia, los pedidos... Con todo junto, que es lo de serie, se dice "
                   "seguido y sin repetir lo mismo; con solo cuántas cosas, se dice cuántas y las oyes en el móvil, en Parte de la noche; con uno a uno, cada "
                   "cosa por su lado, como antes. Siempre se pueden volver a oír en el móvil.")),
        si_no("retos_semana", tr("Retos de la semana"),
              tr("Con sí, que es lo de serie, cada semana del juego hay uno o dos retos con su premio: completar misiones, vender coches, pescar... Se ven en el "
                 "móvil, en Qué puedo hacer ahora, y al cumplirlos se cobra al momento. Con no, no hay retos. En un servidor en línea no hay.")),
    ]
