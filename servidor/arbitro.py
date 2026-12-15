"""Lo que arbitra el servidor del combate de lo que hay sin conexión, lo que repite del azar de los caballos y lo que
valora del botín de los bajos fondos (issue 154). Es parte de Servidor (nucleo.py), como mixin, a través de Contenido.

Todo va detrás de la capacidad «heridas» (y de «azar» y «delitos» para los caballos y el botín), apagada de serie salvo en
los perfiles de realismo y entre amigos:

- Heridas: con las heridas en común para quien recibe un golpe de otro jugador, el servidor, que ya ha decidido si llega y
  cuánto quita, decide también dónde cae (la cabeza, el pecho, un brazo o una pierna) y tira el dado de la hemorragia. El
  juego de quien lo recibe lo aplica con sus opciones («zona» y «rs» en el mensaje «herido» de siempre); a quien pega se le
  dice dónde ha dado.
- Destrozos: con las heridas encendidas para quien golpea, el daño a un coche del tráfico común o a uno aparcado de otro
  jugador se valida: tiene que estar cerca y no pasar de un tope por cada diez segundos. En común, la reacción de quien
  conduce sale del dado del servidor, el coche que huye huye para todos y quien está cerca oye los golpes.
- Peleas con las bandas: el juego la empieza y el servidor la apunta (con su espera entre peleas, fuera de una escena a
  salvo); el resultado lo da por bueno él según lo que ha durado, y paga el premio de los datos con su tope. En común, la
  calle la oye empezar y acabar.
- Caballos: los que corren y sus cuotas salen de la semilla de la casa de apuestas (la misma que la de las tragaperras);
  la carrera, de otra semilla que el servidor solo da después de apostar. Antes de reconocer el premio, repite la carrera.
- El botín de una escena privada de los bajos fondos lo valora el servidor con los precios de los datos.

Mensajes {"t": "cn", "que": "guerra" | "caballo"}. Solo la biblioteca de serie.
"""
import hashlib
import hmac
import math
import time

from . import azar
from .idioma import es, tr

# Lo de serie si el mundo del servidor no trae sus números (uno exportado por un juego anterior a la 1.8.7).
HERIDAS_DE_SERIE = {"zona_pct": 55, "cabeza_pct": 12, "brazo_pct": 28, "pierna_pct": 28}
ALCANCE_DESTROZO = 90.0           # metros: lo más lejos que llega un arma, con margen
VENTANA_DESTROZO = 10.0           # segundos del tope de daño
RADIO_OIDO = 120.0                # metros a los que se oyen los destrozos de otro
RADIO_PELEA = 250.0               # metros a los que se oye una pelea con una banda
APUESTAS_GUARDADAS = 5


def _entero(v, defecto=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        return defecto


def _si(v):
    return str(v).strip().lower() in ("si", "sí", "1", "true", "yes")


class Arbitro:
    """Mixin de Servidor."""

    def arbitro_iniciar(self):
        self.cn_guerras = {}                   # por cuenta: cuándo podrá empezar otra pelea con una banda (monotonic)
        self.cn_destrozos = {}                 # por jugador: [[momento, daño]...] de los últimos diez segundos

    def cn_arbitra(self):
        """Lo que este servidor arbitra, para el perfil que se manda: lo que el juego deja en sus manos si está encendido."""
        out = ["heridas", "bajos_fondos"]
        if _si(self.cfg.get("destrozos_en_linea", "si")):
            out.append("destrozos")
        if _si(self.cfg.get("guerras_en_linea", "si")):
            out.append("guerra")
        return out

    # ------------------------------------------------------------------ heridas
    def cn_golpe(self, j, o, msg):
        """El golpe de j a o, ya arbitrado («herido»): con las heridas en común para o, dónde cae y el dado de la hemorragia."""
        try:
            dano = float(msg.get("dano", 0))
        except (TypeError, ValueError):
            return msg
        if o.bot or getattr(o, "cn", None) is None or dano < 4 or self.cn_modo(o, "heridas") != "comun":
            return msg
        h = dict(HERIDAS_DE_SERIE)
        h.update({k: v for k, v in (self.cn_techos().get("heridas") or {}).items() if k in HERIDAS_DE_SERIE and isinstance(v, (int, float))})
        zona = ""
        if self.rng.random() * 100 < h["zona_pct"]:
            r = self.rng.random() * 100
            zona = "cabeza" if r < h["cabeza_pct"] else "brazo" if r < h["cabeza_pct"] + h["brazo_pct"] else \
                "pierna" if r < h["cabeza_pct"] + h["brazo_pct"] + h["pierna_pct"] else "pecho"
        self.cn_tel["golpes"] += 1
        if zona and getattr(j, "cn", None) is not None and not j.bot:
            self._cn_enviar(j, "herida", a=o.id, nombre=o.nombre, zona=zona)
        return dict(msg, zona=zona, rs=round(self.rng.random() * 100, 2))

    # ------------------------------------------------------------------ destrozos
    def cn_destrozo(self, j, c, n, trafico=True):
        """El daño de j a un vehículo (c: uno del tráfico común o uno aparcado): lo que vale de ese daño. Con las heridas
        apagadas para j, o en un juego que no sabe de esto, todo, como siempre."""
        if getattr(j, "cn", None) is None or j.bot or self.cn_modo(j, "heridas") == "no" or "destrozos" not in self.cn_arbitra():
            return n
        x, y = (self.tr_pos(c)[:2]) if trafico else (float(c.get("x", 0)), float(c.get("y", 0)))
        if math.hypot(x - j.x, y - j.y) > ALCANCE_DESTROZO:
            self.cn_tel["destrozos_mal"] += 1
            return 0.0
        ahora = time.monotonic()
        lista = [d for d in self.cn_destrozos.get(j.id, []) if ahora - d[0] < VENTANA_DESTROZO]
        n = max(0.0, min(float(n), int(self.cfg["destrozos_dano_max"]) - sum(d[1] for d in lista)))
        if n <= 0:
            self.cn_tel["destrozos_mal"] += 1
            self.cn_destrozos[j.id] = lista
            return 0.0
        lista.append([ahora, n])
        self.cn_destrozos[j.id] = lista
        self.cn_tel["destrozos"] += 1
        if trafico and self.cn_modo(j, "heridas") == "comun":
            self._cn_destrozo_comun(j, c, n, x, y)
        return n

    def _cn_destrozo_comun(self, j, c, n, x, y):
        """En común: la primera vez, el dado de cómo reacciona quien conduce; y quien está cerca lo oye."""
        primero = not c.get("cn_caos")
        c["cn_caos"] = True
        salud = max(0.0, float(c.get("salud", 0)) - n)
        tope = float(((self.mundo.get("modelos") or {}).get(c.get("modelo")) or {}).get("salud", 100) or 100)
        r = round(self.rng.random(), 4) if primero else None
        if primero and r is not None and r < 0.4:
            c["vel_obj"] = max(float(c.get("vel_obj", 10)), 16.0)        # el dado manda: quien conduce huye, para todos
        for o in list(self.jugadores.values()):
            if not o.dentro or o.bot or o.mapa != c["m"] or getattr(o, "cn", None) is None or math.hypot(o.x - x, o.y - y) > RADIO_OIDO:
                continue
            m = {"tr": c["id"], "x": round(x, 1), "y": round(y, 1), "pct": round(100.0 * salud / max(1.0, tope)), "de": j.id}
            if o is j and r is not None:
                m["r"] = r
            self._cn_enviar(o, "destrozo", **m)

    # ------------------------------------------------------------------ peleas con las bandas
    def _cn_m_guerra(self, j, m):
        op = m.get("op")
        if op == "empieza":
            return self._cn_guerra_empieza(j, m)
        if op == "fin":
            return self._cn_guerra_fin(j, m)

    def _cn_guerra_empieza(self, j, m):
        def no(motivo):
            self._cn_enviar(j, "guerra_no", motivo=motivo)
        if self.cn_modo(j, "heridas") == "no" or "guerra" not in self.cn_arbitra() or j.cuenta is None:
            return no(es("En este servidor no hay peleas con las bandas de la calle."))
        if self.a_salvo(j) or self.instancia_de(j) is not None:
            return no(es("Aquí no puede venir nadie a buscarte."))
        ahora = time.monotonic()
        espera = self.cn_guerras.get(j.cuenta, 0.0) - ahora
        if espera > 0:
            return no(es("Las bandas todavía se lamen las heridas de la última pelea. Prueba dentro de %d minutos.") % max(1, int(espera // 60) + 1))
        j.cn.guerra = {"t0": ahora, "tandas": max(1, min(6, _entero(m.get("tandas"), 1))), "banda": str(m.get("banda", ""))[:40],
                       "barrio": str(m.get("barrio", ""))[:40], "x": j.x, "y": j.y, "mapa": j.mapa}
        self.cn_guerras[j.cuenta] = ahora + 60.0 * int(self.cfg["guerra_calle_espera"])
        self.cn_tel["guerras"] += 1
        self._cn_enviar(j, "guerra_ok", tandas=j.cn.guerra["tandas"])
        if self.cn_modo(j, "heridas") == "comun":
            self._cn_guerra_oir(j, es("Se oyen gritos y tiros cerca: una banda ha salido a pelear en %s.") % (j.cn.guerra["barrio"] or es("la calle")))

    def _cn_guerra_fin(self, j, m):
        g = j.cn.guerra
        if not g:
            return self._cn_enviar(j, "guerra_fin", res="nada", premio=0)
        j.cn.guerra = None
        dura = time.monotonic() - g["t0"]
        res = "gana" if m.get("res") == "gana" else "pierde"
        premio = 0
        if res == "gana" and dura < g["tandas"] * int(self.cfg["guerra_calle_segundos"]):
            res = "no_vale"                                             # demasiado deprisa para haber tumbado a todos
            self.cn_tel["guerras_mal"] += 1
            self.log(tr("La pelea con una banda de %s ha durado %d segundos: no se da por buena.") % (j.nombre, int(dura)))
        elif res == "gana":
            gt = self.cn_techos().get("guerra") or {}
            premio = max(0, min(_entero(gt.get("premio_pelea"), 0), int(self.cfg["guerra_calle_premio"])))
            if premio:
                self._ins_pagar(j, "guerra", premio)
        self._cn_enviar(j, "guerra_fin", res=res, premio=premio)
        if self.cn_modo(j, "heridas") == "comun" and res == "gana":
            self._cn_guerra_oir(j, es("La pelea de %s se ha acabado: la banda sale corriendo.") % (g["barrio"] or es("la calle")))

    def _cn_guerra_oir(self, j, texto):
        for o in list(self.jugadores.values()):
            if o is j or not o.dentro or o.bot or o.mapa != j.mapa or math.hypot(o.x - j.x, o.y - j.y) > RADIO_PELEA:
                continue
            self._aviso(o, texto, "notificacion")

    # ------------------------------------------------------------------ caballos
    def cn_caballos(self):
        c = self.cn_techos().get("caballos")
        return c if isinstance(c, dict) and isinstance(c.get("caballos"), list) and len(c["caballos"]) >= 2 else None

    def _cn_m_caballo(self, j, m):
        """Una apuesta a una carrera: el servidor rehace los que corren con la semilla de la casa y da la de la carrera."""
        def no(motivo, que="no"):
            self.cn_tel["azar_mal"] += 1
            self._cn_enviar(j, "caballo_no", motivo=motivo, por=que)
        cab = self.cn_caballos()
        s = j.cn.azar.get(_entero(m.get("sid"), -1))
        if cab is None or self.cn_modo(j, "azar") == "no":
            return no(es("En este servidor no se apuesta a los caballos con su semilla."))
        if s is None or s.get("m") != "caballos":
            return no(es("Las carreras han cambiado. Vuelve a mirarlas."), "sid")
        idx = _entero(m.get("idx"), -1)
        tipo = m.get("tipo") if m.get("tipo") in ("ganador", "colocado") else None
        apuesta = _entero(m.get("a"))
        campo = azar.caballos_campo(azar.Generador(s["semilla"], idx), cab["caballos"], _entero(cab.get("n"), 6), float(cab.get("margen", 15)))
        if not 0 <= idx < 2 ** 31 or tipo is None or apuesta <= 0 or apuesta not in [_entero(x) for x in cab.get("apuestas") or []]:
            return no(es("Esa apuesta no vale."))
        if m.get("c") not in [x["id"] for x in campo]:
            return no(es("Ese caballo no corre en esa carrera."))
        n = int(self.alm.meta("cn_caballo_n", 0) or 0) + 1
        self.alm.poner_meta("cn_caballo_n", n)
        semilla = hmac.new(self._cn_secreto.encode("ascii"), ("caballo|%s|%d" % (j.cuenta, n)).encode("ascii"), hashlib.sha256).hexdigest()[:32]
        apuestas = j.cn.apuestas
        for viejo in sorted(apuestas)[:-APUESTAS_GUARDADAS + 1]:
            apuestas.pop(viejo, None)
        apuestas[n] = {"campo": campo, "c": m["c"], "tipo": tipo, "a": apuesta, "semilla": semilla, "gastado": j.cn.gastado, "cobrada": False}
        self._cn_enviar(j, "caballo_ok", bid=n, semilla=semilla)

    def _cn_caballo_premio(self, j, m, n):
        """Repite la carrera de la apuesta: devuelve lo que pudo cobrar de verdad, una sola vez, o 0."""
        cab = self.cn_caballos()
        a = j.cn.apuestas.get(_entero(m.get("ap"), -1))
        if cab is None or a is None or a["cobrada"] or j.cn.gastado - a["gastado"] + 1 < a["a"]:
            self.cn_tel["azar_mal"] += 1
            return 0
        a["cobrada"] = True
        _hist, llegada = azar.caballos_correr(a["campo"], azar.Generador(a["semilla"], 0), _entero(cab.get("pasos"), 60))
        premio, _puesto = azar.caballos_premio(a["campo"], a["c"], a["tipo"], a["a"], llegada, float(cab.get("colocado", 35)))
        pago = min(int(n), int(premio))
        self.cn_tel["azar_ok" if pago == n and pago > 0 else "azar_mal"] += 1
        return pago

    # ------------------------------------------------------------------ el botín que valora el servidor
    def cn_valorar(self, tipo, botin):
        """Lo que vale un botín con los precios de los datos ({"precios", "parte_pct", "max"} de techos["botines"][tipo]), o
        None si ese tipo de escena no tiene precios o el juego no dice qué lleva (uno anterior: vale el techo, como siempre)."""
        b = (self.cn_techos().get("botines") or {}).get(tipo)
        if not isinstance(b, dict) or not isinstance(botin, list) or not botin:
            return None
        precios = b.get("precios") or {}
        tope = max(0, _entero(b.get("max"), 100))
        total = 0
        for cosa in botin[:20]:
            if isinstance(cosa, list) and len(cosa) >= 2 and str(cosa[0]) in precios:
                total += _entero(precios[str(cosa[0])]) * max(0, min(tope, _entero(cosa[1])))
        return int(total * max(0, _entero(b.get("parte_pct"), 100)) / 100.0)
