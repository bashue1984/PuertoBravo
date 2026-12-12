"""La ciudad en un servidor (desde la 1.8.1): la liga del Atlético Bravo, la misma para todos, y sus apuestas; y que
quien está en mitad de una escena por partes (una clase, un examen, un turno del museo, un partido) quede a salvo.

La liga la lleva el servidor. Las cifras (las categorías, los equipos y su fuerza, el calendario, la hora, los goles)
salen del mundo del juego, en «ciudad», que no entra en la huella. Los resultados salen de una semilla que solo conoce
el servidor y se dan a conocer cuando empieza cada partido: nadie sabe antes cómo va a acabar, ni siquiera un juego
trucado. Cada juego enseña la temporada que le cuenta el servidor, igual para todos.

Las apuestas: el juego pide, el servidor comprueba (que el partido no haya empezado, que la cantidad esté entre sus
límites, que la lleve encima y que no tenga demasiadas a la vez), le cobra, la apunta con la cuenta del jugador y, al
acabar el partido, le paga lo que salga con la cuota que dio él. Lo que paga es dinero justificado: no gasta la
ganancia por hora. Quien no está cuando acaba el partido, cobra al volver a entrar.

La grada cuenta también aquí: cada jugador que ve un partido en el estadio suma un poco de apoyo, y el equipo sale algo
más fuerte la temporada siguiente. Un juego anterior no sabe nada de esto: ni se le manda nada ni cambia lo que ve.

Solo usa la biblioteca de serie, como el resto del servidor.
"""
import json
import math
import random
import time

from .idioma import es, tr

SELECCIONES = ("1", "X", "2")
# Lo que vale si el mundo no lo dice, y entre qué límites se acepta lo que diga: los mismos números que el juego.
AJUSTES = {"cada_dias": (3, 1, 30), "hora": (18, 0, 23), "primer_partido": (1, 0, 30), "descanso_dias": (6, 1, 60), "duracion_minutos": (110, 30, 600),
           "goles_media": (1.3, 0.1, 6.0), "ventaja_local": (15, 0, 100), "fuerza_inicial": (58, 1, 99), "fuerza_ascenso": (7, 0, 50),
           "fuerza_descenso": (5, 0, 50), "fuerza_apoyo": (0.4, 0, 10), "apoyo_max": (6, 0, 50), "apuesta_margen": (12, 0, 90), "simulaciones": (300, 50, 2000)}
MAX_LIGAS, MAX_EQUIPOS = 12, 30
APOYO_PARTIDO = 1.0               # lo que suma cada jugador que ve un partido en el estadio


def _num(v, serie, minimo, maximo):
    try:
        n = float(v)
    except (TypeError, ValueError):
        return serie
    if n != n:                                              # NaN
        return serie
    return max(minimo, min(maximo, n))


def liga_valida(mundo):
    """La liga del Atlético Bravo que trae el mundo, comprobada: {"nombre", "aj": {...}, "ligas": [...]}. None si el
    mundo no la trae (el de una versión anterior a la 1.8.1) o no sirve."""
    try:
        d = (mundo.get("ciudad") or {}).get("liga")
        if not isinstance(d, dict):
            return None
        aj = {k: _num((d.get("ajustes") or {}).get(k), s, a, b) for k, (s, a, b) in AJUSTES.items()}
        ligas = []
        for lg in (d.get("ligas") or [])[:MAX_LIGAS]:
            eq = [{"nombre": str(e["nombre"])[:60], "fuerza": _num(e.get("fuerza"), 50.0, 1.0, 200.0)}
                  for e in (lg.get("equipos") or [])[:MAX_EQUIPOS] if isinstance(e, dict) and e.get("nombre")]
            if eq and isinstance(lg.get("id"), str):
                ligas.append({"id": lg["id"][:40], "nombre": str(lg.get("nombre") or lg["id"])[:60],
                              "ascienden": int(_num(lg.get("ascienden"), 2, 0, 10)), "descienden": int(_num(lg.get("descienden"), 2, 0, 10)), "equipos": eq})
        if not ligas:
            return None
        return {"nombre": str(d.get("nombre") or "Atlético Bravo")[:60], "aj": aj, "ligas": ligas}
    except (TypeError, ValueError, AttributeError, KeyError):
        return None


# ------------------------------------------------------------------ las cuentas de la liga, las mismas que en el juego
def calendario(n, rng):
    """Las jornadas de una liga de n equipos, ida y vuelta: [[(local, visitante), ...], ...]."""
    ids = list(range(n))
    rng.shuffle(ids)
    if n % 2:
        ids.append(None)
    m = len(ids)
    rondas = []
    for r in range(m - 1):
        pares = []
        for i in range(m // 2):
            a, b = ids[i], ids[m - 1 - i]
            if a is None or b is None:
                continue
            pares.append((a, b) if (r + i) % 2 == 0 else (b, a))
        rondas.append(pares)
        ids = [ids[0], ids[-1]] + ids[1:-1]
    return rondas + [[(b, a) for a, b in ronda] for ronda in rondas]


def poisson(lam, rng):
    lam = max(0.05, min(8.0, lam))
    limite, k, prod = math.exp(-lam), 0, rng.random()
    while prod > limite and k < 12:
        k += 1
        prod *= rng.random()
    return k


def lambdas(aj, fl, fv):
    media = aj["goles_media"]
    r = max(0.2, min(5.0, fl / max(1.0, fv)))
    return media * r ** 0.8 * (1 + aj["ventaja_local"] / 100.0), media * (1 / r) ** 0.8


class Ciudad:
    """Mixin del servidor."""

    def ciudad_iniciar(self):
        self.liga_secreto = int(self.alm.meta("liga_secreto", 0) or 0) or random.SystemRandom().randrange(1, 10 ** 15)
        self.alm.poner_meta("liga_secreto", self.liga_secreto)
        st = self.alm.meta("liga", None)
        self.liga_st = st if isinstance(st, dict) and "temporada" in st else None
        self._liga_cache = {}
        self._liga_clave = None

    # ------------------------------------------------------------------ qué hay
    def liga_def(self):
        """La liga del mundo, si aquí se juega: None si el dueño la ha quitado o el mundo no la trae."""
        d = getattr(self, "_liga_def", None)
        return d if d is not None and self._si_cfg("liga_futbol") else None

    def _si_cfg(self, clave):
        return str(self.cfg.get(clave, "si")).strip().lower() in ("si", "sí", "1", "true", "yes", "s", "verdadero")

    def a_salvo(self, j):
        """¿Está dentro de un edificio en mitad de una escena (una clase, un turno del museo, un partido), o en una escena
        privada (instancias.py), donde no entra nadie más?"""
        return (bool(getattr(j, "escena", False)) and self._si_cfg("escenas_a_salvo")) or self.instancia_de(j) is not None

    def escena_estado(self, j, quiere):
        """Su juego dice si está en una escena. Quien está en plena pelea no se libra metiéndose en una."""
        quiere = bool(quiere)
        if quiere == j.escena:
            return
        if quiere:
            ahora = time.monotonic()
            if any(ahora - t < 30 for t in j.golpeado.values()) or any(ahora - t < 30 for t in j.agredio.values()):
                if ahora - getattr(j, "t_aviso_escena", 0.0) > 30:
                    j.t_aviso_escena = ahora
                    self._aviso(j, es("Vienes de una pelea: hasta que pase medio minuto, en esta escena no estás a salvo."), "error")
                return
        j.escena = quiere

    # ------------------------------------------------------------------ el estado de la temporada
    def _liga(self):
        """El estado de la temporada: {"temporada", "liga", "fuerza", "inicio", "apoyo", "vistos", "historial"}."""
        d = self.liga_def()
        if d is None:
            return None
        st = self.liga_st
        if not isinstance(st, dict):
            st = self.liga_st = {"temporada": 1, "liga": 0, "fuerza": float(d["aj"]["fuerza_inicial"]), "inicio": int(self.dia), "apoyo": 0.0,
                                 "vistos": {}, "historial": []}
            self._liga_guardar()
        st["liga"] = max(0, min(len(d["ligas"]) - 1, int(st.get("liga", 0))))
        st.setdefault("vistos", {})
        st.setdefault("historial", [])
        return st

    def _liga_guardar(self):
        self.alm.poner_meta("liga", self.liga_st)

    def _liga_equipos(self, idx, fuerza):
        d = self.liga_def()
        lg = d["ligas"][max(0, min(len(d["ligas"]) - 1, int(idx)))]
        return [{"nombre": d["nombre"], "fuerza": float(fuerza)}] + lg["equipos"]

    def _liga_cal(self, t, idx):
        n = len(self._liga_equipos(idx, 50))
        clave = (int(t), int(idx), n)
        if clave not in self._liga_cache:
            if len(self._liga_cache) > 8:
                self._liga_cache.clear()
            self._liga_cache[clave] = calendario(n, random.Random("liga:%d:%d:%d" % (self.liga_secreto, t, idx)))
        return self._liga_cache[clave]

    def _liga_dia(self, k, inicio):
        aj = self.liga_def()["aj"]
        return int(inicio) + int(aj["primer_partido"]) + int(k) * max(1, int(aj["cada_dias"]))

    def _liga_paso_de(self, k, inicio, mas=0.0):
        """¿Ha pasado ya la hora del partido de la jornada k (más tantos minutos)?"""
        d = self._liga_dia(k, inicio)
        minuto = int(self.liga_def()["aj"]["hora"]) * 60 + mas
        return self.dia > d or (self.dia == d and self.reloj >= minuto)

    def _liga_empezada(self, k, inicio):
        return self._liga_paso_de(k, inicio)

    def _liga_jugada(self, k, inicio):
        return self._liga_paso_de(k, inicio, self.liga_def()["aj"]["duracion_minutos"])

    def _liga_resultado(self, t, idx, k, a, b, fuerza):
        eq = self._liga_equipos(idx, fuerza)
        rng = random.Random("futbol:%d:%d:%d:%d:%d:%d" % (self.liga_secreto, t, idx, k, a, b))
        la, lb = lambdas(self.liga_def()["aj"], eq[a]["fuerza"], eq[b]["fuerza"])
        return poisson(la, rng), poisson(lb, rng)

    def _liga_cuotas(self, t, idx, k, a, b, fuerza):
        aj = self.liga_def()["aj"]
        eq = self._liga_equipos(idx, fuerza)
        la, lb = lambdas(aj, eq[a]["fuerza"], eq[b]["fuerza"])
        rng = random.Random("cuotas:%d:%d:%d" % (self.liga_secreto, t, k))
        cuenta = {"1": 1, "X": 1, "2": 1}
        for _ in range(int(aj["simulaciones"])):
            ga, gb = poisson(la, rng), poisson(lb, rng)
            cuenta["1" if ga > gb else "X" if ga == gb else "2"] += 1
        total = sum(cuenta.values())
        margen = 1 - aj["apuesta_margen"] / 100.0
        return {s: max(1.1, round(total / cuenta[s] * margen * 2) / 2) for s in SELECCIONES}

    def _liga_propio(self, t, idx, k):
        cal = self._liga_cal(t, idx)
        return next(((a, b) for a, b in cal[k] if 0 in (a, b)), None) if 0 <= k < len(cal) else None

    def _liga_tabla(self, st):
        eq = self._liga_equipos(st["liga"], st["fuerza"])
        tabla = [{"i": i, "pts": 0, "gf": 0, "gc": 0, "nombre": e["nombre"]} for i, e in enumerate(eq)]
        for k, jornada in enumerate(self._liga_cal(st["temporada"], st["liga"])):
            if not self._liga_jugada(k, st["inicio"]):
                break
            for a, b in jornada:
                ga, gb = self._liga_resultado(st["temporada"], st["liga"], k, a, b, st["fuerza"])
                for x, gx, gy in ((a, ga, gb), (b, gb, ga)):
                    tabla[x]["gf"] += gx
                    tabla[x]["gc"] += gy
                    tabla[x]["pts"] += 3 if gx > gy else 1 if gx == gy else 0
        return sorted(tabla, key=lambda f: (-f["pts"], -(f["gf"] - f["gc"]), -f["gf"], f["nombre"]))

    def _liga_cerrar(self, st):
        """Si la temporada ha acabado, la cierra: ascenso, descenso o nada, y empieza otra. Devuelve si la cerró."""
        d = self.liga_def()
        n = len(self._liga_cal(st["temporada"], st["liga"]))
        if n == 0 or not self._liga_jugada(n - 1, st["inicio"]):
            return False
        aj = d["aj"]
        tabla = self._liga_tabla(st)
        puesto = next((p + 1 for p, f in enumerate(tabla) if f["i"] == 0), len(tabla))
        lg = d["ligas"][st["liga"]]
        fuerza = float(st["fuerza"]) + min(aj["apoyo_max"], float(st.get("apoyo", 0.0)) * aj["fuerza_apoyo"])
        zona = ""
        if st["liga"] < len(d["ligas"]) - 1 and puesto <= lg["ascienden"]:
            zona, st["liga"], fuerza = "ascenso", st["liga"] + 1, fuerza + aj["fuerza_ascenso"]
        elif st["liga"] > 0 and puesto > len(tabla) - lg["descienden"]:
            zona, st["liga"], fuerza = "descenso", st["liga"] - 1, fuerza - aj["fuerza_descenso"]
        st["historial"] = (st.get("historial") or [])[-19:] + [{"temporada": st["temporada"], "liga": lg["id"], "puesto": puesto, "zona": zona}]
        st["inicio"] = self._liga_dia(n - 1, st["inicio"]) + max(1, int(aj["descanso_dias"])) - int(aj["primer_partido"])
        st["fuerza"] = round(max(20.0, min(99.0, fuerza)), 1)
        st["temporada"] = int(st["temporada"]) + 1
        st["apoyo"], st["vistos"] = 0.0, {}
        self.log(tr("Acaba la temporada del Atlético Bravo: puesto %d%s.") % (puesto, {"ascenso": tr(", sube"), "descenso": tr(", baja")}.get(zona, "")))
        return True

    def _liga_proximo(self, st):
        """(jornada, local, visitante) del próximo partido del Atlético que aún no ha empezado, o None."""
        for k in range(len(self._liga_cal(st["temporada"], st["liga"]))):
            if self._liga_empezada(k, st["inicio"]):
                continue
            par = self._liga_propio(st["temporada"], st["liga"], k)
            if par:
                return (k,) + par
        return None

    def liga_publica(self, j):
        """Lo que el juego necesita para enseñar la temporada: las cifras, el calendario, los resultados de los partidos
        que ya han empezado, las cuotas del próximo y las apuestas de este jugador. None si aquí no hay liga."""
        st = self._liga()
        if st is None:
            return None
        d = self.liga_def()
        cal = self._liga_cal(st["temporada"], st["liga"])
        res = []
        for k, jornada in enumerate(cal):
            if not self._liga_empezada(k, st["inicio"]):
                break
            for a, b in jornada:
                res.append([k, a, b] + list(self._liga_resultado(st["temporada"], st["liga"], k, a, b, st["fuerza"])))
        prox = self._liga_proximo(st)
        aj = d["aj"]
        return {"nombre": d["nombre"], "ligas": [{"id": x["id"], "nombre": x["nombre"], "ascienden": x["ascienden"], "descienden": x["descienden"],
                                                   "equipos": x["equipos"]} for x in d["ligas"]],
                "temporada": st["temporada"], "liga": st["liga"], "fuerza": st["fuerza"], "inicio": st["inicio"],
                "cada_dias": int(aj["cada_dias"]), "primer_partido": int(aj["primer_partido"]), "hora": int(aj["hora"]), "duracion": int(aj["duracion_minutos"]),
                "cal": [[list(par) for par in jornada] for jornada in cal], "res": res, "historial": st["historial"][-20:],
                "proximo": list(prox) if prox else None,
                "cuotas": self._liga_cuotas(st["temporada"], st["liga"], prox[0], prox[1], prox[2], st["fuerza"]) if prox else None,
                "apuestas": self._apuestas_de(j.cuenta), "max": int(self.cfg.get("apuesta_max", 500)), "pendientes_max": int(self.cfg.get("apuestas_a_la_vez", 5)),
                "vistos": sorted(int(k) for k, quien in st["vistos"].items() if j.cuenta in quien)}

    def _liga_enviar(self, j):
        if "ciudad" in j.sabe and not j.bot:
            self._enviar(j, {"t": "liga", "e": self.liga_publica(j)})

    # ------------------------------------------------------------------ cada poco
    def liga_paso(self):
        """Cada pocos segundos: cierra la temporada si ha acabado y, cuando empieza o acaba un partido, se lo cuenta a
        todos y paga las apuestas de los que están dentro."""
        st = self._liga()
        if st is None:
            return
        cerrada = False
        for _ in range(20):                                     # por si el servidor ha estado parado varias temporadas
            if not self._liga_cerrar(st):
                break
            cerrada = True
        n = len(self._liga_cal(st["temporada"], st["liga"]))
        empezadas = sum(1 for k in range(n) if self._liga_empezada(k, st["inicio"]))
        jugadas = sum(1 for k in range(n) if self._liga_jugada(k, st["inicio"]))
        clave = (st["temporada"], st["liga"], empezadas, jugadas)
        if cerrada:
            self._liga_guardar()
        if clave == self._liga_clave:
            return
        self._liga_clave = clave
        for j in list(self.jugadores.values()):
            if j.dentro and not j.bot and j.cuenta is not None and "ciudad" in j.sabe:
                self.apuestas_resolver(j)
                self._liga_enviar(j)

    def ciudad_entra(self, j):
        """Al entrar: lo que haya ganado con sus apuestas mientras no estaba, y cómo va la temporada."""
        if "ciudad" not in j.sabe or j.bot:
            return
        self._liga()
        self.apuestas_resolver(j)
        self._liga_enviar(j)

    # ------------------------------------------------------------------ las apuestas
    def _apuestas_de(self, cuenta):
        f = self.alm.cuenta(cuenta) if cuenta is not None else None
        try:
            lista = json.loads((f["apuestas"] if f is not None and "apuestas" in f.keys() else "") or "[]")
            return [a for a in lista if isinstance(a, dict)] if isinstance(lista, list) else []
        except (ValueError, TypeError):
            return []

    def _apuestas_poner(self, cuenta, lista):
        self.alm.poner(cuenta, apuestas=json.dumps(lista, separators=(",", ":")))

    def apuestas_resolver(self, j):
        """Las apuestas de este jugador cuyo partido ya ha acabado: se le paga lo que haya salido. Se le dice siempre
        cómo han ido, también las que no salen."""
        if self.liga_def() is None or j.cuenta is None:
            return
        lista = self._apuestas_de(j.cuenta)
        if not lista:
            return
        quedan, dichas, total = [], [], 0
        for ap in lista:
            try:
                t, idx, k, a, b = int(ap["t"]), int(ap["liga"]), int(ap["k"]), int(ap["a"]), int(ap["b"])
                euros, cuota, fuerza, inicio = int(ap["euros"]), float(ap["cuota"]), float(ap["fuerza"]), int(ap["inicio"])
            except (KeyError, TypeError, ValueError):
                continue                                        # una apuesta que no se entiende no vale nada
            if not self._liga_jugada(k, inicio):
                quedan.append(ap)
                continue
            ga, gb = self._liga_resultado(t, idx, k, a, b, fuerza)
            sale = "1" if ga > gb else "X" if ga == gb else "2"
            cobro = int(euros * cuota) if sale == ap.get("sel") else 0
            total += cobro
            eq = self._liga_equipos(idx, fuerza)
            dichas.append({"rival": eq[b if a == 0 else a]["nombre"], "a": a, "b": b, "ga": ga, "gb": gb, "sel": ap.get("sel"), "euros": euros, "cobro": cobro,
                           "liga": idx})
        if len(quedan) == len(lista):
            return
        self._apuestas_poner(j.cuenta, quedan)
        self.alm.guardar()
        if total:
            self.log(tr("%s cobra %d euros de sus apuestas al fútbol.") % (j.nombre, total))
        self._enviar(j, {"t": "apuesta_cobro", "n": total, "lista": dichas})

    def _apuesta_no(self, j, motivo):
        self._enviar(j, {"t": "apuesta", "que": "no", "motivo": motivo})

    def _m_apuesta(self, j, m):
        """Una apuesta al próximo partido del Atlético: el servidor comprueba, cobra y la apunta."""
        st = self._liga()
        if st is None or j.cuenta is None or j.bot:
            return self._apuesta_no(j, es("En este servidor no se apuesta al fútbol."))
        prox = self._liga_proximo(st)
        sel = m.get("sel")
        try:
            k, n = int(m.get("k")), int(m.get("n"))
        except (TypeError, ValueError):
            return self._apuesta_no(j, es("Esa apuesta no se entiende."))
        if prox is None or k != prox[0]:
            return self._apuesta_no(j, es("Ese partido ya ha empezado: no se admiten más apuestas."))
        if sel not in SELECCIONES:
            return self._apuesta_no(j, es("Esa apuesta no se entiende."))
        tope = int(self.cfg.get("apuesta_max", 500))
        if n < 1 or n > tope:
            return self._apuesta_no(j, es("En este servidor se apuesta de 1 a %d euros por apuesta.") % tope)
        lista = self._apuestas_de(j.cuenta)
        a_la_vez = int(self.cfg.get("apuestas_a_la_vez", 5))
        if len(lista) >= a_la_vez:
            return self._apuesta_no(j, es("Ya tienes %d apuestas sin resolver, lo más que admite este servidor. Espera a que se jueguen.") % len(lista))
        if j.saldo is None and self._si_cfg("economia"):
            return self._apuesta_no(j, es("El servidor todavía no sabe cuánto llevas. Prueba otra vez dentro de un momento."))
        if j.dinero < n:
            return self._apuesta_no(j, es("No te llega: hacen falta %d euros y llevas %d.") % (n, j.dinero))
        cuota = self._liga_cuotas(st["temporada"], st["liga"], k, prox[1], prox[2], st["fuerza"])[sel]
        ap = {"t": st["temporada"], "liga": st["liga"], "fuerza": st["fuerza"], "inicio": st["inicio"], "k": k, "a": prox[1], "b": prox[2],
              "sel": sel, "euros": n, "cuota": cuota}
        # Se cobra como cualquier cosa del servidor: sale del bolsillo, y su juego lo resta al recibir la respuesta.
        j.dinero -= n
        if j.saldo is not None:
            j.saldo = max(0, j.saldo - n)
            if self._si_cfg("economia"):
                j.cobros.append(n)
                j.t_cobros = time.monotonic()
        lista.append(ap)
        self._apuestas_poner(j.cuenta, lista)
        self._guardar_saldo(j)                                 # la apuesta y lo que cuesta, a la vez en el disco (issue 120, B5b)
        self.alm.guardar()
        self._enviar(j, {"t": "apuesta", "que": "hecha", "n": n, "ap": ap, "apuestas": lista})

    def _m_liga(self, j, m):
        """El juego pide cómo va la temporada, o dice que ha visto un partido en el estadio (la grada cuenta)."""
        if m.get("que") == "visto":
            st = self._liga()
            try:
                k = int(m.get("k"))
            except (TypeError, ValueError):
                return
            if st is None or j.cuenta is None or j.bot or not self._liga_empezada(k, st["inicio"]):
                return
            par = self._liga_propio(st["temporada"], st["liga"], k)
            if not par or par[0] != 0:                          # solo los partidos de casa se ven en el estadio
                return
            quien = st["vistos"].setdefault(str(k), [])
            if j.cuenta not in quien:
                quien.append(j.cuenta)
                st["apoyo"] = float(st.get("apoyo", 0.0)) + APOYO_PARTIDO
                self._liga_guardar()
            return
        self._liga_enviar(j)
