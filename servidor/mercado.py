"""El mercado de casas, negocios, armas y vehículos en un servidor (issue 171).

El servidor lleva el mercado y cuenta las cotizaciones a quien las pide: el juego de cada jugador no calcula ni escribe
ningún precio. Las cuentas son las de cotizacion.py, las mismas que sin conexión, con la semilla del servidor y sus señales:
la lluvia, las fiestas que lleva en común, un suceso de temporada que pone a la policía a buscar y la demanda de los
negocios de todos. El catálogo (qué se vende, en qué distrito y a qué precio de partida) y los números vienen del mundo
del juego («mercado», que no entra en la huella); con un mundo anterior, solo las casas y los negocios de sus mapas.

- Cada quince segundos mira si ha empezado otro día o han cambiado las señales; si sí, mueve el mercado y saca otra
  versión de las cotizaciones. Una versión vale unos minutos (opción mercado_ventana); al caducar sale otra.
- Las cotizaciones se guardan en caché y se mandan a quien las pidió en esta sesión, cada vez que cambian.
- Al comprar una casa o un negocio, el juego dice qué versión vio: el servidor espera ese precio si la versión ha valido
  hace menos de la ventana; si no, el de ahora.

Opción mercado_precios (apagada de serie): con no, nada cambia y un juego que lo pide oye que aquí no hay mercado. Un
juego anterior no pide nada. Solo la biblioteca de serie.
"""
import random
import time

from . import cotizacion

PASO_SEGUNDOS = 15
VERSIONES = 6                       # las versiones anteriores que se recuerdan, para dar por buena una compra reciente


def _si(v):
    return str(v).strip().lower() in ("si", "sí", "1", "true", "yes")


class MercadoPrecios:
    """Mixin del servidor."""

    def mercado_iniciar(self):
        self.mk_semilla = int(self.alm.meta("mercado_semilla", 0) or 0) or random.SystemRandom().randrange(1, 10 ** 15)
        self.alm.poner_meta("mercado_semilla", self.mk_semilla)
        est = self.alm.meta("mercado", None)
        self.mk_est = cotizacion.comprobar(est if isinstance(est, dict) else None)
        self.mk_subs = set()                    # los jugadores que han pedido el mercado en esta sesión
        self.mk_hist = {}                       # versión -> (cuándo dejó de valer, {activo: precio})
        self.mk_cache = None                    # {"n", "t", "hasta", "cot"}
        self._mk_def = None
        self._mk_de = None
        self._mk_t = 0.0
        self._mk_pedidos = {}                   # cuándo pidió cada jugador por última vez: nadie lo pide sin parar

    def mk_si(self):
        return _si(self.cfg.get("mercado_precios", "no"))

    def mk_ventana(self):
        try:
            return 60.0 * max(1, int(self.cfg.get("mercado_ventana", 10) or 10))
        except (TypeError, ValueError):
            return 600.0

    def mk_def(self):
        """(parámetros, catálogo, claves) del mundo de ahora."""
        if self._mk_de is not self.mundo or self._mk_def is None:
            d = self.mundo.get("mercado") if isinstance(self.mundo, dict) else None
            d = d if isinstance(d, dict) else {}
            prm = cotizacion.parametros(d.get("numeros"), d.get("eventos"), d.get("distritos"))
            cat = cotizacion.activos_validos(d.get("catalogo"))
            if not cat:                                     # un mundo anterior: las casas y los negocios de sus mapas
                cat = [["%s:%s" % (l["tipo"], l["id"]), l["tipo"], "", int(l["precio"])] for l in sorted(self.lugares.values(), key=lambda x: x["id"])]
            claves = sorted({cotizacion.clave(a[1], a[2]) for a in cat})
            self._mk_def, self._mk_de = (prm, cat, claves), self.mundo
        return self._mk_def

    def mk_senales(self):
        """Lo que pasa en el servidor y mueve el mercado."""
        s = {"lluvia": bool(getattr(self, "lluvia", False))}
        try:
            if self.cn_matriz().get("fiestas") == "comun":
                fi = self.cn_techos().get("fiestas") or {}
                ano = max(1, int(fi.get("ano") or 1))
                s["fiesta"] = bool((fi.get("dias") or {}).get(str((self.dia - 1) % ano)))
            s["demanda_negocios"] = float(self.cn_agregados().get("negocios", 1.0))
        except (AttributeError, TypeError, ValueError):
            pass
        sp = self._so_suceso_publico() if hasattr(self, "so_st") else None
        s["redada"] = bool(sp and sp.get("efecto") == "busqueda")
        return s

    def _mk_guardar(self):
        self.alm.poner_meta("mercado", self.mk_est)

    def mercado_paso(self, forzar=False):
        """Cada segundo, desde el reloj del servidor; trabaja cada PASO_SEGUNDOS."""
        if not self.mk_si():
            return
        ahora = time.monotonic()
        if not forzar and ahora - self._mk_t < PASO_SEGUNDOS:
            return
        self._mk_t = ahora
        prm, cat, claves = self.mk_def()
        senales = self.mk_senales()
        cambio = cotizacion.avanzar(self.mk_est, int(self.dia), self.mk_semilla, prm, senales, claves)
        if cambio:
            self._mk_guardar()
        if cambio or self.mk_cache is None or ahora >= self.mk_cache["hasta"]:
            self._mk_nueva(prm, cat, claves, ahora)

    def _mk_nueva(self, prm, cat, claves, ahora):
        """Otra versión de las cotizaciones: la anterior se recuerda un rato, y se manda a quien las sigue."""
        if self.mk_cache is not None:
            self.mk_hist[self.mk_cache["n"]] = (ahora, self.mk_cache["cot"])
            for n in sorted(self.mk_hist)[:-VERSIONES]:
                self.mk_hist.pop(n, None)
        n = max(int(self.mk_est.get("n", 0)), (self.mk_cache or {}).get("n", 0) + 1)
        self.mk_est["n"] = n
        self.mk_cache = {"n": n, "t": ahora, "hasta": ahora + self.mk_ventana(), "cot": cotizacion.cotizar(prm, self.mk_est, cat),
                         "idx": cotizacion.publico(self.mk_est, claves), "ev": list(self.mk_est.get("ev") or [])}
        for jid in list(self.mk_subs):
            j = self.jugadores.get(jid)
            if j is None or not j.dentro:
                self.mk_subs.discard(jid)
            else:
                self._mk_enviar(j)

    def _mk_enviar(self, j):
        if not self.mk_si():
            return self._enviar(j, {"t": "mk", "si": False})
        c = self.mk_cache
        self._enviar(j, {"t": "mk", "si": True, "n": c["n"], "dia": self.mk_est.get("dia"), "hasta": int(max(0, c["hasta"] - time.monotonic())),
                         "cot": c["cot"], "idx": c["idx"], "ev": c["ev"]})

    def _m_mk(self, j, m):
        """Un juego pide las cotizaciones. Lo que traiga el mensaje no cambia nada: solo se contesta."""
        ahora = time.monotonic()
        if j.bot or ahora - self._mk_pedidos.get(j.id, -1e9) < 2.0:
            return
        self._mk_pedidos[j.id] = ahora
        if self.mk_si():
            self.mk_subs.add(j.id)
            if self.mk_cache is None:
                self.mercado_paso(forzar=True)
        self._mk_enviar(j)

    def mk_precio_lugar(self, l, m=None):
        """Lo que cuesta una casa o un negocio. Sin mercado, el de siempre; con él, el de la versión que vio el jugador si
        ha valido hace menos de la ventana, o el de ahora."""
        base = int(l.get("precio", 0) or 0)
        if not self.mk_si():
            return base
        if self.mk_cache is None:
            self.mercado_paso(forzar=True)
        aid = "%s:%s" % (l.get("tipo"), l.get("id"))
        c = self.mk_cache
        if c is None or aid not in c["cot"]:
            return base
        n = m.get("cot") if isinstance(m, dict) else None
        if isinstance(n, int) and n != c["n"] and n in self.mk_hist:
            fin, cot = self.mk_hist[n]
            if time.monotonic() - fin <= self.mk_ventana() and aid in cot:
                return int(cot[aid])
        return int(c["cot"][aid])
