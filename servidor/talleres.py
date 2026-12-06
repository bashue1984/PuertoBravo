"""El oficio de mecánico entre jugadores en un servidor (desde la 1.8.1, issue 72).

Sin conexión, el turno de mecánico se juega con coches de la gente del juego (juego/menus_taller.py). En un servidor,
además, los coches pueden ser de otros jugadores, y lo que está en juego (el dinero y el estado del coche) lo lleva el
servidor, no el juego de cada cual:

- Reparar el coche de otro jugador. Quien trabaja de mecánico en un taller (su juego dice que está de turno allí) lo
  anuncia; quien llega a ese taller con su coche dañado lo pide. El servidor comprueba que el coche es suyo, que el
  coche, el cliente y el mecánico están en el mismo taller, y pone el precio con la tarifa del mundo del juego (según
  el daño) y la de quien lleva el servidor. Al coger el coche el mecánico, el servidor le cobra al cliente y guarda el
  dinero; el mecánico encuentra la avería y la arregla paso a paso, y el servidor apunta cada paso (en orden, solo los
  suyos y no más deprisa de lo que se puede). Cuando están todos, el coche queda arreglado en el servidor y el mecánico
  cobra. Mientras nadie lo ha cogido, el cliente puede irse sin pagar.
- Avisos de avería. Quien tiene el coche muy dañado lo pide desde el móvil; el servidor avisa a los mecánicos de guardia
  (en un taller o con la grúa) de su localidad, y el primero que acepta va a buscarle: lo arregla allí, o lo remolca a
  un taller, y el servidor lo comprueba (que esté a su lado, que vaya en un vehículo para remolcar, que llegue al taller).
  Si nadie lo acepta a tiempo, se le dice y sigue la grúa de siempre, la que va sin jugadores.
- Trabajar juntos. En una reparación grande, otro mecánico de turno en el mismo taller puede unirse: el servidor reparte
  los pasos que quedan y, al acabar, la paga según lo que ha hecho cada uno.

Las cifras salen del mundo del juego («talleres», que no entra en la huella) y las opciones de quien lleva el servidor
(«mecanicos_jugadores», «taller_precio_pct», «taller_precio_max», «aviso_espera»). Con un mundo anterior a la 1.8.1, o
con la opción quitada, no hay nada de esto: el taller repara como siempre. A un juego anterior no se le manda nada.

Solo usa la biblioteca de serie, como el resto del servidor.
"""
import math
import time

from .idioma import es, tr

# Lo que vale si el mundo no lo dice, y entre qué límites se acepta lo que diga: los mismos números que el juego
# (data/datos/talleres.json, «talleres_en_linea»).
AJUSTES = {"metros_taller": (30, 5, 200), "tarifa_base": (40, 0, 100000), "tarifa_punto": (6, 0, 10000), "tarifa_grande": (60, 0, 100000),
           "dano_minimo": (5, 0, 100), "dano_chapa": (25, 1, 100), "dano_grande": (55, 1, 100), "segundos_paso": (2, 0, 120),
           "espera_cliente": (600, 30, 7200), "auxilio_base": (90, 0, 100000), "auxilio_punto": (3, 0, 10000), "remolque_extra": (60, 0, 100000),
           "espera_aviso": (90, 10, 3600), "dano_aviso": (30, 0, 100), "metros_auxilio": (20, 5, 200), "auxilio_max": (900, 60, 7200),
           "parte_diagnostico": (2, 0, 20), "juntos_max": (3, 2, 6)}
# Las averías que puede tener un coche que llega, si el mundo no las trae: id -> (clase, pasos).
AVERIAS_SERIE = {"pastillas": ("pequena", 6)}
CLASES = ("pequena", "chapa", "grande")
MAX_LUGARES, MAX_AVERIAS = 200, 200


def _num(v, serie, minimo, maximo):
    try:
        n = float(v)
    except (TypeError, ValueError):
        return serie
    if n != n:                                              # NaN
        return serie
    return max(minimo, min(maximo, n))


def talleres_validos(mundo):
    """Lo del oficio de mecánico que trae el mundo, comprobado: {"lugares": {id: {m, x, y, nombre}}, "averias": {clase:
    [(id, pasos)]}, "aj": {...}}. None si el mundo no lo trae (el de una versión anterior a la 1.8.1) o no sirve."""
    try:
        d = mundo.get("talleres")
        if not isinstance(d, dict):
            return None
        ids = {str(x)[:40] for x in (d.get("lugares") or [])[:MAX_LUGARES] if isinstance(x, str)}
        lugares = {}
        for mid, m in (mundo.get("mapas") or {}).items():
            for l in m.get("lugares") or []:
                if l.get("id") in ids:
                    lugares[l["id"]] = {"m": mid, "x": float(l["x"]), "y": float(l["y"]), "nombre": str(l.get("nombre") or l["id"])[:60]}
        if not lugares:
            return None
        averias = {c: [] for c in CLASES}
        for ident, a in list((d.get("averias") or {}).items())[:MAX_AVERIAS]:
            if isinstance(ident, str) and isinstance(a, dict) and a.get("clase") in CLASES:
                averias[a["clase"]].append((ident[:40], int(_num(a.get("pasos"), 4, 2, 40))))
        if not any(averias.values()):
            for ident, (clase, pasos) in AVERIAS_SERIE.items():
                averias[clase].append((ident, pasos))
        aj = {k: _num((d.get("ajustes") or {}).get(k), s, a, b) for k, (s, a, b) in AJUSTES.items()}
        return {"lugares": lugares, "averias": averias, "aj": aj}
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


class Talleres:
    """Mixin del servidor."""

    def talleres_iniciar(self):
        self.tl_guardia = {}          # id de sesión -> {"modo": "taller" o "grua", "lugar": id o None}
        self.tl_trabajos = {}         # id -> una reparación en un taller
        self.tl_avisos = {}           # id -> un aviso de avería en la carretera
        self.tl_remolcados = {}       # id del aviso -> el vehículo que va enganchado a una grúa
        self._tl_n = 0
        self._tl_visto = None

    # ------------------------------------------------------------------ qué hay
    def tl_def(self):
        """Lo del mundo, si aquí hay mecánicos entre jugadores: None si el dueño lo ha quitado o el mundo no lo trae."""
        d = getattr(self, "_tl_def", None)
        if d is None or not self._si_cfg("mecanicos_jugadores"):
            return None
        return d

    def _tl_ahora(self):
        return time.monotonic()

    def _tl_aj(self, k):
        d = self.tl_def()
        return (d["aj"] if d else {}).get(k, AJUSTES[k][0])

    def _tl_sabe(self, j):
        return j is not None and j.dentro and not j.bot and "talleres" in j.sabe

    def _tl_enviar(self, j, que, **mas):
        if self._tl_sabe(j):
            self._enviar(j, dict({"t": "taller", "que": que}, **mas))

    def _tl_no(self, j, motivo, para=""):
        self._tl_enviar(j, "no", motivo=motivo, para=para)

    def _tl_lugar(self, lid):
        d = self.tl_def()
        return (d["lugares"].get(lid) if d and isinstance(lid, str) else None)

    def _tl_cerca(self, j, l, metros=None):
        """¿Está el jugador en ese taller (en su localidad y a menos de los metros de la tarifa)?"""
        metros = self._tl_aj("metros_taller") if metros is None else metros
        return j.mapa == l["m"] and math.hypot(j.x - l["x"], j.y - l["y"]) <= metros

    def _tl_veh_pos(self, v):
        o = self.jugadores.get(v.get("por")) if v.get("por") is not None else None
        if o is not None and o.vid == v["id"]:
            return o.mapa, o.x, o.y
        return v.get("m"), float(v.get("x", 0)), float(v.get("y", 0))

    def _tl_salud_max(self, v, dicho=None):
        """La salud de un coche como nuevo: la de su modelo, o la que diga su juego si tiene blindaje (con un tope)."""
        base = float((self.mundo["modelos"].get(v.get("modelo")) or {}).get("salud", 100) or 100)
        try:
            return max(base, min(2000.0, float(dicho))) if dicho is not None else base
        except (TypeError, ValueError):
            return base

    def _tl_dano(self, v, salud, maximo):
        return max(0, min(100, int(round(100.0 * (1.0 - salud / maximo))))) if maximo > 0 else 0

    def _tl_pct(self):
        try:
            return max(0.1, int(self.cfg.get("taller_precio_pct", 100)) / 100.0)
        except (TypeError, ValueError):
            return 1.0

    def _tl_tope(self):
        try:
            return max(1, int(self.cfg.get("taller_precio_max", 3000)))
        except (TypeError, ValueError):
            return 3000

    def tl_precio(self, dano, grande):
        """Lo que cuesta reparar un coche con ese daño, en euros: la tarifa del mundo, por la de quien lleva el servidor."""
        n = (self._tl_aj("tarifa_base") + self._tl_aj("tarifa_punto") * dano + (self._tl_aj("tarifa_grande") if grande else 0)) * self._tl_pct()
        return max(1, min(self._tl_tope(), int(round(n))))

    def tl_paga_auxilio(self, dano, remolque=False):
        n = (self._tl_aj("auxilio_base") + self._tl_aj("auxilio_punto") * dano + (self._tl_aj("remolque_extra") if remolque else 0)) * self._tl_pct()
        return max(1, min(self._tl_tope(), int(round(n))))

    def _tl_espera_aviso(self):
        try:
            n = int(self.cfg.get("aviso_espera", 0) or 0)
        except (TypeError, ValueError):
            n = 0
        return float(n) if n > 0 else self._tl_aj("espera_aviso")

    def _tl_averia(self, dano):
        d = self.tl_def()
        clase = "grande" if dano >= self._tl_aj("dano_grande") else "chapa" if dano >= self._tl_aj("dano_chapa") else "pequena"
        lista = d["averias"].get(clase) or [x for c in CLASES for x in d["averias"].get(c, [])]
        ident, pasos = self.rng.choice(lista)
        return ident, pasos, clase

    def tl_publico(self):
        """Quién está de mecánico y dónde: {"lugares": {id: [nombres]}, "grua": cuántos con la grúa}."""
        lugares, grua = {}, 0
        for ident, g in self.tl_guardia.items():
            o = self.jugadores.get(ident)
            if o is None or not o.dentro:
                continue
            if g["modo"] == "taller" and g.get("lugar"):
                lugares.setdefault(g["lugar"], []).append(o.nombre)
            elif g["modo"] == "grua":
                grua += 1
        return {"lugares": lugares, "grua": grua}

    def _tl_difundir(self, a=None):
        """Quién está de mecánico, a todos los que lo entienden (o a uno, al entrar). Solo si ha cambiado."""
        if self.tl_def() is None:
            return
        pub = self.tl_publico()
        if a is not None:
            return self._tl_enviar(a, "mecanicos", **pub)
        if pub == self._tl_visto:
            return
        self._tl_visto = pub
        for o in list(self.jugadores.values()):
            self._tl_enviar(o, "mecanicos", **pub)

    def talleres_entra(self, j):
        if self._tl_sabe(j) and self.tl_def() is not None:
            self._tl_difundir(j)

    # ------------------------------------------------------------------ los mensajes
    def _m_taller(self, j, m):
        if not self._tl_sabe(j):
            return
        if self.tl_def() is None:
            return self._tl_no(j, es("En este servidor no hay mecánicos entre jugadores: los talleres reparan como siempre."), str(m.get("que", ""))[:20])
        f = getattr(self, "_tl_" + str(m.get("que")), None) if str(m.get("que", "")).isalpha() else None
        if f is not None and str(m.get("que")) in ("guardia", "pedir", "cancelar", "coger", "diagnostico", "paso", "listo", "unirse", "dejar",
                                                   "auxilio", "anular", "aceptar", "arreglado", "remolcar", "entregar"):
            f(j, m)

    # ------------------------------------------------------------------ de guardia
    def _tl_guardia(self, j, m):
        """Su juego dice que está de turno en un taller, de guardia con la grúa, o que ya no."""
        modo = m.get("modo")
        antes = self.tl_guardia.get(j.id)
        if modo == "taller":
            l = self._tl_lugar(m.get("lugar"))
            if l is None or not self._tl_cerca(j, l):
                return self._tl_no(j, es("Para estar de turno tienes que estar en el taller."), "guardia")
            self.tl_guardia[j.id] = {"modo": "taller", "lugar": m.get("lugar"), "avisos": m.get("avisos") is not False}
            if antes is None or antes.get("lugar") != m.get("lugar"):
                for t in self.tl_trabajos.values():           # los coches que ya esperan en ese taller
                    if t["lugar"] == m.get("lugar") and t["estado"] == "espera":
                        self._tl_enviar(j, "coche", **self._tl_coche(t))
        elif modo == "grua":
            self.tl_guardia[j.id] = {"modo": "grua", "lugar": None, "avisos": True}
            for a in self.tl_avisos.values():
                if a["estado"] == "espera" and a["m"] == j.mapa:
                    self._tl_enviar(j, "aviso", **self._tl_aviso_pub(a))
        else:
            self.tl_guardia.pop(j.id, None)
            self._tl_suelta(j, es("%s ha terminado su turno."))
        self._tl_difundir()

    def _tl_de_turno(self, j, lugar=None):
        g = self.tl_guardia.get(j.id)
        return g is not None and g["modo"] == "taller" and (lugar is None or g.get("lugar") == lugar)

    def _tl_ocupado(self, j):
        return next((t for t in self.tl_trabajos.values() if j.id in t["mecanicos"] and t["estado"] != "espera"), None) or \
            next((a for a in self.tl_avisos.values() if a.get("mecanico") == j.id), None)

    # ------------------------------------------------------------------ 1. reparar el coche de otro jugador
    def _tl_coche(self, t):
        return {"trabajo": t["id"], "cliente": t["nombre"], "modelo": t["modelo"], "dano": t["dano"], "precio": t["precio"],
                "averia": t["averia"], "pasos": t["pasos"], "grande": t["grande"], "lugar": t["lugar"]}

    def _tl_pedir(self, j, m):
        l = self._tl_lugar(m.get("lugar"))
        if l is None:
            return self._tl_no(j, es("Esto no es un taller."), "pedir")
        if any(t["cliente"] == j.id for t in self.tl_trabajos.values()):
            return self._tl_no(j, es("Ya tienes un coche en un taller."), "pedir")
        v = self.vehiculos.get(m.get("id")) if isinstance(m.get("id"), int) else None
        if v is None or v.get("dueno") != j.cuenta or v.get("por") not in (None, j.id):
            return self._tl_no(j, es("Ese coche no es tuyo, o no está aquí."), "pedir")
        mapa, x, y = self._tl_veh_pos(v)
        if not self._tl_cerca(j, l) or mapa != l["m"] or math.hypot(x - l["x"], y - l["y"]) > self._tl_aj("metros_taller"):
            return self._tl_no(j, es("Tu coche y tú tenéis que estar en la puerta del taller."), "pedir")
        if (self.mundo["modelos"].get(v.get("modelo")) or {}).get("vuela"):
            return self._tl_no(j, es("Esto no se arregla en un taller de coches."), "pedir")
        mecs = [o for o in self.jugadores.values() if o.dentro and o is not j and self._tl_de_turno(o, m.get("lugar")) and self._tl_cerca(o, l)]
        if not mecs:
            return self._tl_no(j, es("Ahora no hay ningún jugador de turno en este taller: te lo reparan como siempre, sin esperas."), "pedir")
        maximo = self._tl_salud_max(v, m.get("max"))
        try:
            dicha = float(m.get("salud", v["salud"]))
        except (TypeError, ValueError):
            dicha = float(v["salud"])
        salud = max(0.0, min(maximo, dicha if v.get("por") == j.id else min(dicha, float(v["salud"]))))
        dano = self._tl_dano(v, salud, maximo)
        if dano < self._tl_aj("dano_minimo"):
            return self._tl_no(j, es("Tu coche está bien: no hay nada que arreglar."), "pedir")
        averia, pasos, clase = self._tl_averia(dano)
        grande = dano >= self._tl_aj("dano_grande")
        self._tl_n += 1
        t = {"id": self._tl_n, "cliente": j.id, "cuenta": j.cuenta, "nombre": j.nombre, "vid": v["id"], "modelo": v.get("nombre") or v.get("modelo"),
             "lugar": m.get("lugar"), "dano": dano, "max": maximo, "precio": self.tl_precio(dano, grande), "averia": averia, "pasos": pasos,
             "clase": clase, "grande": grande, "estado": "espera", "mecanicos": [], "partes": {}, "por": {}, "hechos": 0, "diag": None,
             "cobrado": 0, "t0": self._tl_ahora(), "t_paso": 0.0}
        self.tl_trabajos[t["id"]] = t
        self._tl_enviar(j, "en_cola", trabajo=t["id"], precio=t["precio"], dano=dano, mecanicos=[o.nombre for o in mecs], lugar=t["lugar"])
        for o in mecs:
            self._tl_enviar(o, "coche", **self._tl_coche(t))
        self.log(tr("%s deja su %s en el taller para que lo arregle un jugador: %d euros.") % (j.nombre, t["modelo"], t["precio"]))

    def _tl_trabajo(self, j, m, de_cliente=False):
        t = self.tl_trabajos.get(m.get("trabajo")) if isinstance(m.get("trabajo"), int) else None
        if t is None or (de_cliente and t["cliente"] != j.id) or (not de_cliente and j.id not in t["mecanicos"]):
            return None
        return t

    def _tl_cancelar(self, j, m):
        """El cliente se va. Si nadie ha cogido aún el coche, no paga nada; si ya están con él, no se puede."""
        t = self._tl_trabajo(j, m, de_cliente=True)
        if t is None:
            return
        if t["estado"] != "espera" or t["cobrado"]:
            return self._tl_no(j, es("Ya están reparando tu coche: espera a que acaben."), "cancelar")
        self._tl_cerrar(t, es("%s se ha llevado su coche sin arreglar."), avisar_cliente=False)
        self._tl_enviar(j, "cancelado", trabajo=t["id"], motivo=es("Te llevas el coche sin arreglar. No pagas nada."))

    def _tl_coger(self, j, m):
        """El mecánico coge un coche que espera en su taller: ahora se le cobra al cliente, y el dinero lo guarda el servidor."""
        t = self.tl_trabajos.get(m.get("trabajo")) if isinstance(m.get("trabajo"), int) else None
        if t is None or t["estado"] != "espera":
            return self._tl_no(j, es("Ese coche ya no espera: se lo han llevado o lo ha cogido otro."), "coger")
        l = self._tl_lugar(t["lugar"])
        if not self._tl_de_turno(j, t["lugar"]) or l is None or not self._tl_cerca(j, l):
            return self._tl_no(j, es("Para coger un coche tienes que estar de turno en ese taller."), "coger")
        if j.id == t["cliente"]:
            return self._tl_no(j, es("Tu propio coche no te lo puedes cobrar."), "coger")
        if self._tl_ocupado(j):
            return self._tl_no(j, es("Termina antes el coche que tienes entre manos."), "coger")
        c = self.jugadores.get(t["cliente"])
        if not t["cobrado"]:
            if c is None or not c.dentro:
                return self._tl_cerrar(t, es("El dueño de ese coche se ha ido."))
            if not self._cobrar(c, t["precio"], es("la reparación de tu coche en el taller")):
                return self._tl_cerrar(t, es("%s no puede pagar la reparación y se lleva el coche."))
            t["cobrado"] = t["precio"]
        t["estado"] = "diagnostico" if t["diag"] is None else "reparacion"
        if j.id not in t["mecanicos"]:
            t["mecanicos"].append(j.id)
        self._tl_repartir(t)
        t["t_paso"] = self._tl_ahora()
        self._tl_enviar(c, "cogido", trabajo=t["id"], mecanico=j.nombre, precio=t["precio"])
        self._tl_partes(t)
        for o in self.jugadores.values():                      # a los demás mecánicos de ese taller: ya no espera
            if o is not j and self._tl_de_turno(o, t["lugar"]):
                self._tl_enviar(o, "fuera", trabajo=t["id"], por=j.nombre)

    def _tl_repartir(self, t):
        """Reparte los pasos que quedan entre los mecánicos del coche, por turnos: uno cada uno, en orden."""
        mecs = [i for i in t["mecanicos"] if i in self.jugadores and self.jugadores[i].dentro]
        t["mecanicos"] = mecs
        t["partes"] = {i: [] for i in mecs}
        if mecs:
            for k in range(t["hechos"], t["pasos"]):
                t["partes"][mecs[(k - t["hechos"]) % len(mecs)]].append(k)

    def _tl_partes(self, t):
        nombres = {str(i): self.jugadores[i].nombre for i in t["mecanicos"] if i in self.jugadores}
        for i in t["mecanicos"]:
            self._tl_enviar(self.jugadores.get(i), "partes", trabajo=t["id"], partes={str(k): v for k, v in t["partes"].items()}, nombres=nombres,
                            hechos=t["hechos"], diag=t["diag"] is not None, **{k: v for k, v in self._tl_coche(t).items() if k != "trabajo"})

    def _tl_diagnostico(self, j, m):
        t = self._tl_trabajo(j, m)
        if t is None or t["estado"] != "diagnostico":
            return
        if m.get("averia") != t["averia"]:
            return self._tl_no(j, es("No era eso."), "diagnostico")
        t["diag"] = j.id
        t["estado"] = "reparacion"
        t["t_paso"] = self._tl_ahora()
        self._tl_enviar(self.jugadores.get(t["cliente"]), "diagnostico", trabajo=t["id"], averia=t["averia"], mecanico=j.nombre)
        for i in t["mecanicos"]:
            if i != j.id:
                self._tl_enviar(self.jugadores.get(i), "diagnostico", trabajo=t["id"], averia=t["averia"], mecanico=j.nombre)

    def _tl_paso(self, j, m):
        """Un paso de la reparación. Vale solo si es el que toca, si es de los suyos y si no va más deprisa de lo que se puede."""
        t = self._tl_trabajo(j, m)
        if t is None:
            return
        n = m.get("n")
        if t["estado"] != "reparacion" or n != t["hechos"] or n not in t["partes"].get(j.id, []):
            return self._tl_no(j, es("Ese paso no te toca ahora."), "paso")
        ahora = self._tl_ahora()
        if ahora - t["t_paso"] < self._tl_aj("segundos_paso"):
            return self._tl_no(j, es("Más despacio: ese paso no se hace tan deprisa."), "paso")
        t["hechos"] += 1
        t["t_paso"] = ahora
        t["por"][j.id] = t["por"].get(j.id, 0) + 1
        aviso = {"trabajo": t["id"], "n": n, "hechos": t["hechos"], "pasos": t["pasos"], "por": j.nombre, "por_id": j.id}
        for i in t["mecanicos"]:
            self._tl_enviar(self.jugadores.get(i), "paso", **aviso)
        self._tl_enviar(self.jugadores.get(t["cliente"]), "paso", **aviso)

    def _tl_listo(self, j, m):
        """La prueba final: si están todos los pasos y el coche sigue en el taller, queda arreglado y se paga."""
        t = self._tl_trabajo(j, m)
        if t is None:
            return
        if t["estado"] != "reparacion" or t["hechos"] < t["pasos"]:
            return self._tl_no(j, es("Aún no está: faltan pasos por hacer."), "listo")
        v = self.vehiculos.get(t["vid"])
        l = self._tl_lugar(t["lugar"])
        if v is None or l is None:
            return self._tl_cerrar(t, es("El coche ya no está en el taller."))
        mapa, x, y = self._tl_veh_pos(v)
        if mapa != l["m"] or math.hypot(x - l["x"], y - l["y"]) > self._tl_aj("metros_taller") * 1.5:
            return self._tl_cerrar(t, es("El coche ya no está en el taller."))
        v["salud"] = float(t["max"])
        c = self.jugadores.get(t["cliente"])
        self._tl_enviar(c, "listo", trabajo=t["id"], id=v["id"], salud=v["salud"], mecanico=j.nombre)
        self._tl_pagar(t, es("la reparación del coche de %s") % t["nombre"])
        self.tl_trabajos.pop(t["id"], None)
        for o in self.jugadores.values():                      # a los demás de turno allí: ya no se le puede ayudar
            if o.id not in t["mecanicos"] and self._tl_de_turno(o, t["lugar"]):
                self._tl_enviar(o, "acabado", trabajo=t["id"])
        self.log(tr("%s ha arreglado el %s de %s en el taller.") % (j.nombre, t["modelo"], t["nombre"]))

    def _tl_pagar(self, t, motivo):
        """El dinero guardado, a los mecánicos: a cada uno según los pasos que ha hecho (y quien encontró la avería, su parte)."""
        presentes = [i for i in t["mecanicos"] if i in self.jugadores and self.jugadores[i].dentro]
        if not presentes or not t["cobrado"]:
            return
        diag = self._tl_aj("parte_diagnostico")
        unidades = {i: t["por"].get(i, 0) + (diag if t["diag"] == i else 0) for i in presentes}
        total = sum(unidades.values())
        if total <= 0:
            unidades = {i: 1 for i in presentes}
            total = len(presentes)
        pagas = {i: int(t["cobrado"] * unidades[i] / total) for i in presentes}
        mayor = max(presentes, key=lambda i: unidades[i])
        pagas[mayor] += t["cobrado"] - sum(pagas.values())
        for i, n in pagas.items():
            o = self.jugadores[i]
            if n > 0:
                self._enviar(o, {"t": "taller_paga", "n": n, "motivo": motivo, "trabajo": t["id"], "parte": unidades[i], "de": total})
        t["cobrado"] = 0

    def _tl_unirse(self, j, m):
        """Otro mecánico de turno en el mismo taller se une a una reparación grande: los pasos que quedan, a medias."""
        t = self.tl_trabajos.get(m.get("trabajo")) if isinstance(m.get("trabajo"), int) else None
        if t is None or t["estado"] == "espera":
            return self._tl_no(j, es("Esa reparación ya no está en marcha."), "unirse")
        if not t["grande"]:
            return self._tl_no(j, es("Es un trabajo pequeño: no hace falta ayuda."), "unirse")
        l = self._tl_lugar(t["lugar"])
        if not self._tl_de_turno(j, t["lugar"]) or l is None or not self._tl_cerca(j, l):
            return self._tl_no(j, es("Para ayudar tienes que estar de turno en ese taller."), "unirse")
        if j.id == t["cliente"] or j.id in t["mecanicos"] or self._tl_ocupado(j):
            return self._tl_no(j, es("Ahora no puedes ayudar en ese coche."), "unirse")
        if len(t["mecanicos"]) >= int(self._tl_aj("juntos_max")):
            return self._tl_no(j, es("En ese coche ya no cabe nadie más."), "unirse")
        if t["pasos"] - t["hechos"] < 2:
            return self._tl_no(j, es("A ese coche ya le queda muy poco."), "unirse")
        t["mecanicos"].append(j.id)
        self._tl_repartir(t)
        self._tl_partes(t)
        self._tl_enviar(self.jugadores.get(t["cliente"]), "ayuda", trabajo=t["id"], mecanico=j.nombre)

    def _tl_dejar(self, j, m):
        """El mecánico deja un coche a medias: si queda otro, sigue él; si no, vuelve a esperar con lo hecho."""
        t = self._tl_trabajo(j, m)
        if t is not None:
            self._tl_quitar_mecanico(t, j)

    def _tl_quitar_mecanico(self, t, j):
        if j.id in t["mecanicos"]:
            t["mecanicos"].remove(j.id)
        t["por"].pop(j.id, None)
        if t["diag"] == j.id:
            t["diag"] = "otro"                                # la avería ya está encontrada: lo que cuenta ya no lo cobra nadie
        if t["mecanicos"]:
            self._tl_repartir(t)
            self._tl_partes(t)
            for i in t["mecanicos"]:
                self._tl_enviar(self.jugadores.get(i), "solo", trabajo=t["id"], quien=j.nombre)
            return
        t["estado"] = "espera"
        t["t0"] = self._tl_ahora()
        c = self.jugadores.get(t["cliente"])
        self._tl_enviar(c, "espera", trabajo=t["id"], motivo=es("%s ha dejado tu coche a medias. Espera a que lo coja otro mecánico.") % j.nombre)
        l = self._tl_lugar(t["lugar"])
        for o in self.jugadores.values():
            if o is not j and self._tl_de_turno(o, t["lugar"]) and l is not None and self._tl_cerca(o, l):
                self._tl_enviar(o, "coche", **self._tl_coche(t))

    def _tl_cerrar(self, t, motivo, avisar_cliente=True):
        """Se acaba una reparación sin hacer: al cliente se le devuelve lo que pagó (al volver, si no está)."""
        self.tl_trabajos.pop(t["id"], None)
        texto = motivo % t["nombre"] if "%s" in motivo else motivo
        c = self.jugadores.get(t["cliente"])
        if t["cobrado"]:
            if c is not None and c.dentro:
                self._enviar(c, {"t": "taller_paga", "n": t["cobrado"], "motivo": es("lo que pagaste por una reparación que no se ha hecho"), "devuelto": 1})
            elif t.get("cuenta") is not None:
                self.alm.dejar_pendiente(t["cuenta"], {"que": "taller", "n": int(t["cobrado"])})
            t["cobrado"] = 0
        if avisar_cliente:
            self._tl_enviar(c, "cancelado", trabajo=t["id"], motivo=texto)
        for i in set(t["mecanicos"]) | {o.id for o in self.jugadores.values() if self._tl_de_turno(o, t["lugar"])}:
            if i != t["cliente"]:
                self._tl_enviar(self.jugadores.get(i), "cancelado", trabajo=t["id"], motivo=texto)

    def _tl_suelta(self, j, motivo):
        """Ya no está de guardia (o se ha ido): los coches que tenía vuelven a esperar y sus avisos, a los demás."""
        for t in list(self.tl_trabajos.values()):
            if j.id in t["mecanicos"]:
                self._tl_quitar_mecanico(t, j)
        for a in list(self.tl_avisos.values()):
            if a.get("mecanico") == j.id:
                self._tl_auxilio_fin(a, es("%s ya no puede ir a buscarte. Sigue la grúa de siempre.") % j.nombre, devolver=True)

    def talleres_sale(self, j):
        """Se va del servidor: deja de estar de guardia; lo que pidió como cliente, si nadie lo había cogido, se anula."""
        if j.id in self.tl_guardia:
            self.tl_guardia.pop(j.id, None)
            self._tl_suelta(j, "")
            self._tl_difundir()
        for t in list(self.tl_trabajos.values()):
            if t["cliente"] == j.id and t["estado"] == "espera" and not t["cobrado"]:
                self._tl_cerrar(t, es("%s se ha ido y se ha llevado su coche."), avisar_cliente=False)
        for a in list(self.tl_avisos.values()):
            if a["cliente"] == j.id:
                self._tl_auxilio_fin(a, es("%s se ha ido."), devolver=True)

    def talleres_detener(self):
        """El servidor se para: las reparaciones y las asistencias ya cobradas no se quedan a medias. Viven solo en memoria,
        así que al cliente se le devuelve lo que pagó, apuntado para cuando vuelva (issue 120, B5). Al mecánico no se le paga
        un trabajo que no ha terminado."""
        for t in list(self.tl_trabajos.values()):
            if t["cobrado"] and t.get("cuenta") is not None:
                self.alm.dejar_pendiente(t["cuenta"], {"que": "taller", "n": int(t["cobrado"])})
                self.log(tr("El servidor se para con el coche de %s en el taller: se le devuelven %d euros.") % (t["nombre"], int(t["cobrado"])))
                t["cobrado"] = 0
            self.tl_trabajos.pop(t["id"], None)
        for a in list(self.tl_avisos.values()):
            if a["cobrado"] and a.get("cuenta") is not None:
                self.alm.dejar_pendiente(a["cuenta"], {"que": "taller", "n": int(a["cobrado"])})
                a["cobrado"] = 0
            self._tl_auxilio_fin(a, "", devolver=False, avisar_cliente=False)      # el coche remolcado vuelve a la calle

    # ------------------------------------------------------------------ 2. avisos de avería en la carretera
    def _tl_aviso_pub(self, a):
        return {"aviso": a["id"], "nombre": a["nombre"], "modelo": a["modelo"], "x": round(a["x"], 1), "y": round(a["y"], 1), "m": a["m"],
                "dano": a["dano"], "paga": a["paga"], "remolque": a["remolque"], "cliente": a["cliente"], "vid": a["vid"],
                "averia": a["averia"]}

    def _tl_auxilio(self, j, m):
        """Pide asistencia desde el móvil, con su coche dañado al lado: se avisa a los mecánicos de guardia de su localidad."""
        if any(a["cliente"] == j.id for a in self.tl_avisos.values()):
            return self._tl_no(j, es("Ya has pedido asistencia: espera."), "auxilio")
        v = self.vehiculos.get(m.get("id")) if isinstance(m.get("id"), int) else None
        if v is None or v.get("dueno") != j.cuenta or v.get("por") not in (None, j.id):
            return self._tl_no(j, es("La asistencia es para un coche tuyo."), "auxilio")
        mapa, x, y = self._tl_veh_pos(v)
        if mapa != j.mapa or math.hypot(x - j.x, y - j.y) > self._tl_aj("metros_auxilio"):
            return self._tl_no(j, es("Tienes que estar en tu coche o a su lado."), "auxilio")
        maximo = self._tl_salud_max(v, m.get("max"))
        try:
            dicha = float(m.get("salud", v["salud"]))
        except (TypeError, ValueError):
            dicha = float(v["salud"])
        salud = max(0.0, min(maximo, dicha if v.get("por") == j.id else min(dicha, float(v["salud"]))))
        dano = self._tl_dano(v, salud, maximo)
        if dano < self._tl_aj("dano_aviso") and not m.get("pinchada"):
            return self._tl_no(j, es("Tu coche aún anda bien: la asistencia es para un coche averiado o muy dañado."), "auxilio")
        mecs = [o for o in self.jugadores.values() if o.dentro and o is not j and o.id in self.tl_guardia and self.tl_guardia[o.id].get("avisos", True)
                and o.mapa == mapa and not self._tl_ocupado(o)]
        if not mecs:
            return self._tl_enviar(j, "nadie", aviso=0, motivo=es("Ahora no hay ningún jugador de mecánico en esta localidad."))
        averia, _pasos, clase = self._tl_averia(dano)
        self._tl_n += 1
        a = {"id": self._tl_n, "cliente": j.id, "cuenta": j.cuenta, "nombre": j.nombre, "vid": v["id"], "modelo": v.get("nombre") or v.get("modelo"),
             "m": mapa, "x": x, "y": y, "dano": dano, "max": maximo, "averia": averia, "clase": clase, "paga": self.tl_paga_auxilio(dano),
             "remolque": self.tl_paga_auxilio(dano, remolque=True), "estado": "espera", "mecanico": None, "cobrado": 0, "t0": self._tl_ahora()}
        self.tl_avisos[a["id"]] = a
        self._tl_enviar(j, "aviso_enviado", aviso=a["id"], mecanicos=len(mecs), espera=int(self._tl_espera_aviso()), paga=a["paga"], remolque=a["remolque"])
        for o in mecs:
            self._tl_enviar(o, "aviso", **self._tl_aviso_pub(a))

    def _tl_anular(self, j, m):
        a = self.tl_avisos.get(m.get("aviso")) if isinstance(m.get("aviso"), int) else None
        if a is None or a["cliente"] != j.id:
            return
        if a["estado"] != "espera":
            return self._tl_no(j, es("Ya viene alguien: espera a que llegue."), "anular")
        self._tl_auxilio_fin(a, es("%s ya no necesita asistencia."), avisar_cliente=False)
        self._tl_enviar(j, "auxilio_fin", aviso=a["id"], como="anulado", motivo=es("Anulas el aviso. No pagas nada."))

    def _tl_aceptar(self, j, m):
        a = self.tl_avisos.get(m.get("aviso")) if isinstance(m.get("aviso"), int) else None
        if a is None or a["estado"] != "espera":
            return self._tl_no(j, es("Ese aviso ya no está: lo ha cogido otro mecánico o lo han anulado."), "aceptar")
        if j.id not in self.tl_guardia or not self.tl_guardia[j.id].get("avisos", True) or j.mapa != a["m"] or j.id == a["cliente"]:
            return self._tl_no(j, es("Para aceptar un aviso tienes que estar de mecánico en esa localidad."), "aceptar")
        if self._tl_ocupado(j):
            return self._tl_no(j, es("Termina antes lo que tienes entre manos."), "aceptar")
        c = self.jugadores.get(a["cliente"])
        if c is None or not c.dentro:
            return self._tl_auxilio_fin(a, es("Quien pidió asistencia se ha ido."))
        if not self._cobrar(c, a["paga"], es("la asistencia en carretera")):
            return self._tl_auxilio_fin(a, es("%s no puede pagar la asistencia."))
        a.update(estado="camino", mecanico=j.id, cobrado=a["paga"], t0=self._tl_ahora())
        self._tl_enviar(c, "aceptado", aviso=a["id"], mecanico=j.nombre, mecanico_id=j.id)
        self._tl_enviar(j, "tuyo", **self._tl_aviso_pub(a))
        for o in self.jugadores.values():
            if o is not j and o.id in self.tl_guardia:
                self._tl_enviar(o, "aviso_fuera", aviso=a["id"], por=j.nombre)

    def _tl_auxilio_mio(self, j, m):
        a = self.tl_avisos.get(m.get("aviso")) if isinstance(m.get("aviso"), int) else None
        return a if a is not None and a.get("mecanico") == j.id else None

    def _tl_al_lado(self, j, a):
        """¿Está el mecánico al lado del coche averiado?"""
        v = self.vehiculos.get(a["vid"])
        if v is None:
            return None
        mapa, x, y = self._tl_veh_pos(v)
        return v if mapa == j.mapa and math.hypot(x - j.x, y - j.y) <= self._tl_aj("metros_auxilio") else False

    def _tl_arreglado(self, j, m):
        """Lo ha arreglado allí mismo: tiene que estar a su lado y haber tardado lo que se tarda."""
        a = self._tl_auxilio_mio(j, m)
        if a is None or a["estado"] != "camino":
            return
        if m.get("averia") != a["averia"]:
            return self._tl_no(j, es("No era eso."), "arreglado")
        v = self._tl_al_lado(j, a)
        if v is None:
            return self._tl_auxilio_fin(a, es("El coche ya no está."), devolver=True)
        if v is False:
            return self._tl_no(j, es("Tienes que estar al lado del coche."), "arreglado")
        if a["clase"] == "grande":
            return self._tl_no(j, es("Esto no se arregla en la carretera: hay que remolcarlo a un taller."), "arreglado")
        if self._tl_ahora() - a["t0"] < self._tl_aj("segundos_paso") * 3:
            return self._tl_no(j, es("Más despacio: eso no se arregla tan deprisa."), "arreglado")
        v["salud"] = float(a["max"])
        self._tl_enviar(self.jugadores.get(a["cliente"]), "auxilio_fin", aviso=a["id"], como="arreglado", id=v["id"], salud=v["salud"], mecanico=j.nombre)
        self._enviar(j, {"t": "taller_paga", "n": a["cobrado"], "motivo": es("la asistencia en carretera a %s") % a["nombre"], "aviso": a["id"]})
        a["cobrado"] = 0
        self.tl_avisos.pop(a["id"], None)

    def _tl_remolcar(self, j, m):
        """Lo engancha a su grúa: el coche desaparece de la calle hasta que lo deje en un taller."""
        a = self._tl_auxilio_mio(j, m)
        if a is None or a["estado"] != "camino":
            return
        v = self._tl_al_lado(j, a)
        if v is None:
            return self._tl_auxilio_fin(a, es("El coche ya no está."), devolver=True)
        if v is False:
            return self._tl_no(j, es("Tienes que estar al lado del coche."), "remolcar")
        if v.get("por") is not None:
            self._tl_enviar(self.jugadores.get(a["cliente"]), "bajate", aviso=a["id"], motivo=es("Bájate del coche para que te lo enganchen."))
            return self._tl_no(j, es("Su dueño está dentro: tiene que bajarse para engancharlo."), "remolcar")
        if j.veh is None:
            return self._tl_no(j, es("Para remolcarlo tienes que ir en la grúa."), "remolcar")
        c = self.jugadores.get(a["cliente"])
        if c is not None and a["remolque"] > a["cobrado"]:             # el remolque cuesta algo más: se cobra ahora
            if self._cobrar(c, a["remolque"] - a["cobrado"], es("el remolque de tu coche al taller")):
                a["cobrado"] = a["remolque"]
        self.vehiculos.pop(v["id"], None)
        self._a_todos({"t": "veh_fuera", "id": v["id"]})
        self.tl_remolcados[a["id"]] = v
        a.update(estado="remolque", t0=self._tl_ahora())
        self._tl_enviar(c, "remolcado", aviso=a["id"], mecanico=j.nombre)
        self._tl_enviar(j, "enganchado", aviso=a["id"])

    def _tl_entregar(self, j, m):
        """Lo deja en un taller: allí se lo arreglan, y queda aparcado en la puerta para su dueño."""
        a = self._tl_auxilio_mio(j, m)
        if a is None or a["estado"] != "remolque":
            return
        l = self._tl_lugar(m.get("lugar"))
        if l is None or not self._tl_cerca(j, l):
            return self._tl_no(j, es("Déjalo en la puerta de un taller."), "entregar")
        v = self.tl_remolcados.pop(a["id"], None)
        if v is None:
            return self._tl_auxilio_fin(a, es("El coche ya no está."), devolver=True)
        v.update(m=l["m"], x=l["x"], y=l["y"], salud=float(a["max"]), por=None, t=self.ahora())
        self.vehiculos[v["id"]] = v
        self._a_todos({"t": "veh_libre", "v": self._veh_publico(v)})
        c = self.jugadores.get(a["cliente"])
        self._tl_enviar(c, "auxilio_fin", aviso=a["id"], como="remolcado", id=v["id"], salud=v["salud"], lugar=m.get("lugar"), mecanico=j.nombre)
        self._enviar(j, {"t": "taller_paga", "n": a["cobrado"], "motivo": es("el remolque del coche de %s") % a["nombre"], "aviso": a["id"]})
        a["cobrado"] = 0
        self.tl_avisos.pop(a["id"], None)

    def _tl_auxilio_fin(self, a, motivo, devolver=True, avisar_cliente=True):
        """Se acaba un aviso sin hacer: lo pagado vuelve a su dueño, y el coche remolcado, a donde estaba."""
        self.tl_avisos.pop(a["id"], None)
        texto = motivo % a["nombre"] if "%s" in motivo else motivo
        v = self.tl_remolcados.pop(a["id"], None)
        if v is not None:                                      # se queda donde lo enganchó, sin arreglar
            v.update(por=None, t=self.ahora())
            self.vehiculos[v["id"]] = v
            self._a_todos({"t": "veh_libre", "v": self._veh_publico(v)})
        c = self.jugadores.get(a["cliente"])
        if devolver and a["cobrado"]:
            if c is not None and c.dentro:
                self._enviar(c, {"t": "taller_paga", "n": a["cobrado"], "motivo": es("lo que pagaste por una asistencia que no se ha hecho"), "devuelto": 1})
            elif a.get("cuenta") is not None:
                self.alm.dejar_pendiente(a["cuenta"], {"que": "taller", "n": int(a["cobrado"])})
            a["cobrado"] = 0
        if avisar_cliente:
            self._tl_enviar(c, "nadie" if a["estado"] == "espera" else "auxilio_fin", aviso=a["id"], como="fallido", motivo=texto)
        for o in self.jugadores.values():
            if o.id in self.tl_guardia and o.id != a["cliente"]:
                self._tl_enviar(o, "aviso_fuera", aviso=a["id"], motivo=texto if o.id == a.get("mecanico") else "")

    # ------------------------------------------------------------------ cada segundo
    def talleres_paso(self):
        """Lo que espera demasiado se acaba: un coche que nadie coge, un aviso que nadie acepta, un auxilio que no llega.
        Y un coche que se va del taller antes de que lo cojan, no espera más."""
        if not (self.tl_trabajos or self.tl_avisos or self.tl_guardia):
            return
        ahora = self._tl_ahora()
        for ident in list(self.tl_guardia):                    # quien de turno en un taller se ha ido de él, ya no está de turno
            g, o = self.tl_guardia[ident], self.jugadores.get(ident)
            l = self._tl_lugar(g.get("lugar")) if g["modo"] == "taller" else None
            if o is None or not o.dentro or (l is not None and not self._tl_cerca(o, l, self._tl_aj("metros_taller") * 3)):
                self.tl_guardia.pop(ident, None)
                if o is not None:
                    self._tl_suelta(o, "")
                    self._tl_enviar(o, "fuera_turno", motivo=es("Te has alejado del taller: ya no estás de turno."))
        for t in list(self.tl_trabajos.values()):
            if t["estado"] != "espera":
                continue
            c = self.jugadores.get(t["cliente"])
            v = self.vehiculos.get(t["vid"])
            l = self._tl_lugar(t["lugar"])
            fuera = v is None or l is None
            if not fuera:
                mapa, x, y = self._tl_veh_pos(v)
                fuera = mapa != l["m"] or math.hypot(x - l["x"], y - l["y"]) > self._tl_aj("metros_taller") * 1.5
            if fuera:
                self._tl_cerrar(t, es("%s se ha llevado su coche del taller."))
            elif ahora - t["t0"] > self._tl_aj("espera_cliente"):
                self._tl_cerrar(t, es("Nadie ha cogido el coche de %s a tiempo: se lo reparan como siempre."))
            elif not any(self._tl_de_turno(o, t["lugar"]) for o in self.jugadores.values() if o.dentro) and c is not None:
                self._tl_cerrar(t, es("Ya no queda ningún jugador de turno en el taller. Te lo reparan como siempre, sin esperas."))
        for a in list(self.tl_avisos.values()):
            if a["estado"] == "espera" and ahora - a["t0"] > self._tl_espera_aviso():
                self._tl_auxilio_fin(a, es("Ningún mecánico ha aceptado tu aviso a tiempo. Sigue la grúa de siempre."))
            elif a["estado"] != "espera" and ahora - a["t0"] > self._tl_aj("auxilio_max"):
                self._tl_auxilio_fin(a, es("La asistencia tarda demasiado: se anula y te devuelven lo pagado."))
        self._tl_difundir()
