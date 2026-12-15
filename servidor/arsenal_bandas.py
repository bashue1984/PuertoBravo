"""El taller de armas y el armero de las bandas de jugadores, en el servidor (issue 171, apartado 3.4). Es parte de Servidor
(nucleo.py), como mixin, a través de Contenido.

Todo lo lleva el servidor, y cada miembro de la banda ve lo mismo:

- El armero guarda las armas y la munición de la banda. Solo entra en él lo que sale del taller y lo que devuelve quien
  llevaba un arma del armero: el juego de nadie puede meter armas ni dinero.
- El taller trabaja por modelos, como sin conexión (taller_modelos.py): cada modelo pide su material y sus horas de banco.
  El jefe o la mano derecha compran el material con la caja de la banda y ponen en la cola qué fabricar, cuántas, con qué
  acabado (normal o fino, que tarda más, gasta un lote más y sale con el doble de balas) y adónde va (al armero o a quien
  lo encarga). El banco trabaja las horas de la opción taller_horas_dia en cada día del servidor, a ritmo de cada hora.
- Cada miembro puede llevar un arma del armero: se la da el jefe o la mano derecha, o la coge él. Le llega como cualquier
  arma que te dan en mano; si no está conectado, al volver. La devuelve él, se la recoge el jefe o vuelve sola al armero
  si deja la banda, le echan, la banda se disuelve, cae o le detienen (lo dice su juego), y su juego se la quita.

Los modelos, el material y las balas salen del mundo del servidor (techos["taller_armas"], que exporta el juego de sus
datos); uno anterior que no los trae usa los de serie. El estado se guarda con el resto del servidor (meta
«arsenal_bandas») y sobrevive a un reinicio.

Mensajes {"t": "cn", "que": "arsenal", "op": ver | material | encargar | cancelar | coger | asignar | retirar | devolver}.
Solo la biblioteca de serie.
"""
import math

from .idioma import es, tr

# Los modelos de serie, si el mundo no los trae (uno exportado por un juego anterior a la 1.8.7): los de taller_modelos.py.
MODELOS_DE_SERIE = {"pistola": {"material": 2, "horas": 2}, "silenciada": {"material": 3, "horas": 3}, "revolver": {"material": 3, "horas": 3},
                    "escopeta": {"material": 3, "horas": 3}, "escopeta_corredera": {"material": 4, "horas": 4}, "subfusil": {"material": 4, "horas": 4},
                    "uzi": {"material": 3, "horas": 3}, "rifle": {"material": 5, "horas": 6}, "carabina": {"material": 5, "horas": 5}}
TALLER_DE_SERIE = {"material_precio": 80, "material_tope": 60, "balas": 24}
CALIDADES = ("normal", "fina")
DESTINOS = ("armero", "yo")
HISTORIAL = 12
POR_PEDIDO = 10                   # lo más que se encarga de una vez de un modelo


def _entero(v, defecto=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        return defecto


def _si(v):
    return str(v).strip().lower() in ("si", "sí", "1", "true", "yes")


class ArsenalBandas:
    """Mixin de Servidor."""

    def arsenal_iniciar(self):
        d = self.alm.meta("arsenal_bandas", {}) or {}
        self.ar_bandas = d if isinstance(d, dict) else {}
        p = self.alm.meta("arsenal_pendiente", {}) or {}
        self.ar_pend = p if isinstance(p, dict) else {}       # por cuenta: {"dar": [[arma, balas]...], "quitar": [arma...]}

    def arsenal_activo(self):
        return _si(self.cfg.get("taller_bandas", "si"))

    def _ar_guardar(self, ya=True):
        self.alm.poner_meta("arsenal_bandas", self.ar_bandas)
        self.alm.poner_meta("arsenal_pendiente", self.ar_pend)
        if ya:
            self.alm.guardar()                                # es de varios jugadores: no espera al próximo guardado

    # ------------------------------------------------------------------ los datos
    def _ar_taller(self):
        t = self.cn_techos().get("taller_armas") or {}
        armas = self.mundo.get("armas") or {}
        suyos = t.get("modelos") if isinstance(t.get("modelos"), dict) else {}
        modelos = {k: v for k, v in (suyos or MODELOS_DE_SERIE).items() if k in armas and isinstance(v, dict)}
        cifras = {k: max(1, _entero(t.get(k), v)) for k, v in TALLER_DE_SERIE.items()}
        return modelos, cifras

    def _ar_de(self, banda, crear=True):
        clave = str(banda)
        st = self.ar_bandas.get(clave)
        if st is None and crear:
            st = self.ar_bandas[clave] = {}
        if st is not None:
            for k, v in (("armas", {}), ("balas", {}), ("material", 0), ("cola", []), ("llevan", {}), ("hist", [])):
                st.setdefault(k, v)
        return st

    def _ar_apuntar(self, st, texto, *huecos):
        """Lo que pasa en el armero, con el día: la frase ya hecha, en español, que el juego de cada uno dice en el suyo."""
        st["hist"] = (list(st["hist"]) + [[self.dia, texto % huecos]])[-HISTORIAL:]

    def _ar_arma(self, arma):
        return str(((self.mundo.get("armas") or {}).get(arma) or {}).get("nombre", arma)).lower()

    def _ar_nombre_cuenta(self, cuenta):
        f = self.alm.cuenta(cuenta)
        return f["nombre"] if f is not None else "?"

    def _ar_publico(self, j):
        """Lo que ve un miembro: lo mismo para todos, más lo suyo y su rango."""
        st = self._ar_de(j.banda)
        modelos, cifras = self._ar_taller()
        f = self.alm.banda(j.banda)
        cola = []
        for x in st["cola"]:
            mo = modelos.get(x["modelo"]) or {}
            horas = self._ar_horas_de(mo, x.get("calidad"))
            cola.append({"modelo": x["modelo"], "n": int(x["n"]), "hechas": int(x.get("hechas", 0)), "calidad": x.get("calidad", "normal"),
                         "destino": x.get("destino", "armero"), "de": self._ar_nombre_cuenta(x.get("de")) if x.get("destino") == "yo" else "",
                         "pct": int(100 * float(x.get("horas", 0)) / max(1, horas)), "parada": x.get("parada", "")})
        llevan = [{"cuenta": int(c), "nombre": self._ar_nombre_cuenta(int(c)), "arma": e["arma"], "balas": int(e.get("balas", 0))}
                  for c, e in sorted(st["llevan"].items())]
        return {"ok": True, "banda": f["nombre"] if f is not None else "", "rango": j.rango, "caja": int(f["caja"]) if f is not None else 0,
                "armas": {k: int(v) for k, v in st["armas"].items() if int(v) > 0}, "balas": {k: int(v) for k, v in st["balas"].items() if int(v) > 0},
                "material": int(st["material"]), "cola": cola, "llevan": llevan, "tuya": st["llevan"].get(str(j.cuenta)),
                "modelos": [{"id": k, "material": int(v.get("material", 1)), "horas": int(v.get("horas", 1))} for k, v in sorted(modelos.items())],
                "precio_material": cifras["material_precio"], "material_tope": cifras["material_tope"], "balas_arma": cifras["balas"],
                "horas_dia": int(self.cfg.get("taller_horas_dia", 6)), "cola_max": int(self.cfg.get("taller_cola_max", 10)),
                "armero_max": int(self.cfg.get("armero_max", 200)), "hist": st["hist"][-HISTORIAL:],
                "miembros": [{"cuenta": m["cuenta"], "nombre": m["nombre"]} for m in self.alm.miembros(j.banda)]}

    @staticmethod
    def _ar_horas_de(mo, calidad):
        h = max(1, _entero(mo.get("horas"), 1))
        return int(math.ceil(h * 1.5)) if calidad == "fina" else h

    @staticmethod
    def _ar_material_de(mo, calidad):
        return max(1, _entero(mo.get("material"), 1)) + (1 if calidad == "fina" else 0)

    def _ar_difundir(self, banda):
        """A todos los de la banda que están dentro, el armero tal como queda: todos ven lo mismo."""
        for o in list(self.jugadores.values()):
            if o.dentro and o.banda == banda and getattr(o, "cn", None) is not None and not o.bot:
                self._cn_enviar(o, "arsenal", **self._ar_publico(o))

    # ------------------------------------------------------------------ entregar y quitar armas a los jugadores
    def _ar_jugador(self, cuenta):
        return next((o for o in self.jugadores.values() if o.dentro and o.cuenta == cuenta and not o.bot), None)

    def _ar_dar(self, cuenta, arma, balas, de):
        """Le llega el arma, como una que te dan en mano; si no está, al volver."""
        o = self._ar_jugador(cuenta)
        if o is None or getattr(o, "cn", None) is None:
            self.ar_pend.setdefault(str(cuenta), {}).setdefault("dar", []).append([arma, int(balas)])
            return False
        self._enviar(o, {"t": "recibe", "de": 0, "nombre": de, "clase": "arma", "id": arma, "n": 1})
        if balas > 0:
            self._enviar(o, {"t": "recibe", "de": 0, "nombre": de, "clase": "balas", "id": arma, "n": int(balas)})
        return True

    def _ar_quitar(self, cuenta, arma, por):
        """Su juego le quita el arma que era del armero; si no está, al volver."""
        o = self._ar_jugador(cuenta)
        if o is None or getattr(o, "cn", None) is None:
            self.ar_pend.setdefault(str(cuenta), {}).setdefault("quitar", []).append(arma)
            return
        self._cn_enviar(o, "arsenal_quita", arma=arma, por=por)

    def _ar_vuelve(self, banda, cuenta, por, balas=0, quitar=True):
        """El arma que llevaba esa cuenta vuelve al armero de su banda. Devuelve el arma, o None si no llevaba ninguna."""
        st = self._ar_de(banda, crear=False)
        if st is None:
            return None
        e = st["llevan"].pop(str(cuenta), None)
        if not e:
            return None
        arma = e["arma"]
        st["armas"][arma] = int(st["armas"].get(arma, 0)) + 1
        balas = max(0, min(int(balas), int(e.get("balas", 0))))
        if balas:
            st["balas"][arma] = int(st["balas"].get(arma, 0)) + balas
        self._ar_apuntar(st, es("%s devuelve %s al armero."), self._ar_nombre_cuenta(cuenta), self._ar_arma(arma))
        if quitar:
            self._ar_quitar(cuenta, arma, por)
        return arma

    # ------------------------------------------------------------------ cada hora del servidor
    def arsenal_hora(self):
        """El banco de cada banda trabaja su parte de las horas del día."""
        if self.arsenal_activo() and self.ar_bandas:
            self.arsenal_avanzar(int(self.cfg.get("taller_horas_dia", 6)) / 24.0)

    def arsenal_avanzar(self, horas):
        """Avanza la cola de cada taller con esas horas de banco. Lo que sale va al armero o a quien lo encargó."""
        modelos, cifras = self._ar_taller()
        tope = int(self.cfg.get("armero_max", 200))
        cambia = False
        for clave, st in list(self.ar_bandas.items()):
            banda = _entero(clave, -1)
            if self.alm.banda(banda) is None:
                self.ar_bandas.pop(clave, None)
                continue
            st = self._ar_de(banda)
            h = float(horas)
            hechas = {}
            while h > 1e-9 and st["cola"]:
                x = st["cola"][0]
                mo = modelos.get(x["modelo"])
                if mo is None:                                 # un modelo que este mundo ya no tiene: fuera de la cola
                    st["cola"].pop(0)
                    continue
                destino = x.get("destino", "armero")
                if destino == "armero" and sum(int(v) for v in st["armas"].values()) >= tope:
                    x["parada"] = "lleno"
                    break
                if not x.get("empezada"):
                    gasta = self._ar_material_de(mo, x.get("calidad"))
                    if int(st["material"]) < gasta:
                        if x.get("parada") != "material":
                            x["parada"] = "material"
                            self._a_banda(banda, {"t": "cn", "que": "arsenal_parado", "modelo": x["modelo"], "falta": gasta - int(st["material"])})
                        break
                    st["material"] = int(st["material"]) - gasta
                    x["empezada"], x["parada"] = True, ""
                necesita = self._ar_horas_de(mo, x.get("calidad"))
                pon = min(h, necesita - float(x.get("horas", 0)))
                x["horas"] = float(x.get("horas", 0)) + pon
                h -= pon
                cambia = True
                if x["horas"] < necesita - 1e-6:
                    continue
                x["horas"], x["empezada"] = 0.0, False
                x["hechas"] = int(x.get("hechas", 0)) + 1
                balas = cifras["balas"] * (2 if x.get("calidad") == "fina" else 1)
                if destino == "yo" and self.alm.miembro(_entero(x.get("de"), -1)) is not None:
                    self._ar_dar(int(x["de"]), x["modelo"], balas, es("El taller de tu banda"))
                    self._ar_apuntar(st, es("El taller entrega %s a %s."), self._ar_arma(x["modelo"]), self._ar_nombre_cuenta(int(x["de"])))
                else:
                    st["armas"][x["modelo"]] = int(st["armas"].get(x["modelo"], 0)) + 1
                    st["balas"][x["modelo"]] = int(st["balas"].get(x["modelo"], 0)) + balas
                    self._ar_apuntar(st, es("El taller deja %s en el armero."), self._ar_arma(x["modelo"]))
                hechas[x["modelo"]] = hechas.get(x["modelo"], 0) + 1
                if x["hechas"] >= int(x["n"]):
                    st["cola"].pop(0)
            if hechas:
                self._a_banda(banda, {"t": "cn", "que": "arsenal_hecho", "hechas": hechas})
                self._ar_difundir(banda)
        if cambia:
            self._ar_guardar(ya=False)

    # ------------------------------------------------------------------ al entrar, al dejar la banda
    def arsenal_entra(self, j):
        """Lo que le esperaba: las armas que le dio el armero o el taller mientras no estaba, y las que tiene que devolver. Y el
        armero de su banda tal como está, para que su juego sepa qué arma suya es del armero."""
        if self.arsenal_activo() and j.banda is not None and str(j.banda) in self.ar_bandas and self.alm.banda(j.banda) is not None:
            self._cn_enviar(j, "arsenal", **self._ar_publico(j))
        p = self.ar_pend.pop(str(j.cuenta), None)
        if not p:
            return
        for arma in p.get("quitar") or []:
            self._cn_enviar(j, "arsenal_quita", arma=arma, por="fuera")
        for arma, balas in p.get("dar") or []:
            if arma in (self.mundo.get("armas") or {}):
                self._ar_dar(j.cuenta, arma, _entero(balas), es("El armero de tu banda"))
        self._ar_guardar()

    def arsenal_fuera(self, cuenta):
        """Deja la banda (se va, le echan o se disuelve): el arma del armero que llevaba vuelve al armero."""
        mi = self.alm.miembro(cuenta)
        if mi is not None and self._ar_vuelve(mi["banda"], cuenta, "fuera") is not None:
            self._ar_guardar()
            self._ar_difundir(mi["banda"])

    def arsenal_disolver(self, banda):
        if self.ar_bandas.pop(str(banda), None) is not None:
            self._ar_guardar()

    # ------------------------------------------------------------------ los mensajes
    def _cn_m_arsenal(self, j, m):
        op = str(m.get("op", "ver"))[:12]

        def no(motivo, *huecos):
            self._cn_enviar(j, "arsenal_no", motivo=motivo % huecos if huecos else motivo)
        if not self.arsenal_activo():
            return self._cn_enviar(j, "arsenal", ok=False, motivo=es("Quien lleva este servidor tiene apagados el taller de armas y el armero de las bandas."))
        if j.banda is None or self.alm.banda(j.banda) is None:
            return self._cn_enviar(j, "arsenal", ok=False, motivo=es("No estás en ninguna banda: el armero y el taller son de la banda."))
        if op != "ver" and not self.por_minuto(j, "arsenal", 30):
            return no(es("Estás pidiendo demasiadas cosas al armero seguidas. Espera un poco."))
        st = self._ar_de(j.banda)
        manda = j.rango in ("jefe", "mano")
        modelos, cifras = self._ar_taller()
        armas = self.mundo.get("armas") or {}
        if op == "ver":
            return self._cn_enviar(j, "arsenal", **self._ar_publico(j))
        if op in ("material", "encargar", "cancelar", "asignar", "retirar") and not manda and not (op == "asignar" and _entero(m.get("a"), -1) == j.cuenta):
            return no(es("Eso lo deciden el jefe y su mano derecha."))
        if op == "material":
            n = max(1, min(100, _entero(m.get("n"), 1)))
            n = min(n, cifras["material_tope"] - int(st["material"]))
            if n <= 0:
                return no(es("El taller ya tiene todo el material que cabe."))
            coste = n * cifras["material_precio"]
            f = self.alm.banda(j.banda)
            if int(f["caja"]) < coste:
                return no(es("En la caja hay %d euros y %d lotes de material cuestan %d."), int(f["caja"]), n, coste)
            self.alm.apunte(j.banda, j.nombre, -coste, es("material del taller"))
            st["material"] = int(st["material"]) + n
            for x in st["cola"]:
                if x.get("parada") == "material":
                    x["parada"] = ""
            self._ar_apuntar(st, es("%s compra %d lotes de material."), j.nombre, n)
        elif op == "encargar":
            mid = str(m.get("modelo", ""))[:40]
            calidad = m.get("calidad") if m.get("calidad") in CALIDADES else "normal"
            destino = m.get("destino") if m.get("destino") in DESTINOS else "armero"
            n = max(1, min(POR_PEDIDO, _entero(m.get("n"), 1)))
            if mid not in modelos or mid not in armas:
                return no(es("El taller no sabe hacer ese modelo."))
            if len(st["cola"]) >= int(self.cfg.get("taller_cola_max", 10)):
                return no(es("La cola del banco está llena: en este servidor caben %d encargos."), int(self.cfg.get("taller_cola_max", 10)))
            st["cola"].append({"modelo": mid, "n": n, "hechas": 0, "horas": 0.0, "calidad": calidad, "destino": destino, "de": j.cuenta, "empezada": False, "parada": ""})
            self._ar_apuntar(st, es("%s encarga %d de %s."), j.nombre, n, self._ar_arma(mid))
        elif op == "cancelar":
            st["cola"] = []
            self._ar_apuntar(st, es("%s vacía la cola del banco."), j.nombre)
        elif op in ("coger", "asignar"):
            a = j.cuenta if op == "coger" else _entero(m.get("a"), -1)
            arma = str(m.get("arma", ""))[:40]
            mi = self.alm.miembro(a)
            if mi is None or mi["banda"] != j.banda:
                return no(es("Esa persona no es de tu banda."))
            if str(a) in st["llevan"]:
                return no(es("%s ya lleva un arma del armero: que la devuelva antes."), self._ar_nombre_cuenta(a))
            if int(st["armas"].get(arma, 0)) <= 0 or arma not in armas:
                return no(es("En el armero no queda de esa arma."))
            st["armas"][arma] = int(st["armas"][arma]) - 1
            balas = min(int(st["balas"].get(arma, 0)), cifras["balas"])
            st["balas"][arma] = int(st["balas"].get(arma, 0)) - balas
            st["llevan"][str(a)] = {"arma": arma, "balas": balas, "dia": self.dia}
            self._ar_dar(a, arma, balas, es("El armero de tu banda"))
            self._ar_apuntar(st, es("%s se lleva %s del armero."), self._ar_nombre_cuenta(a), self._ar_arma(arma))
        elif op == "retirar":
            a = _entero(m.get("a"), -1)
            if self._ar_vuelve(j.banda, a, "retirada") is None:
                return no(es("Esa persona no lleva ningún arma del armero."))
        elif op == "devolver":
            por = m.get("por") if m.get("por") in ("muerte", "detenido") else "devuelta"
            balas = 0 if por != "devuelta" else max(0, _entero(m.get("balas")))
            if self._ar_vuelve(j.banda, j.cuenta, por, balas, quitar=por == "devuelta") is None:
                return no(es("No llevas ningún arma del armero."))
        else:
            return None
        self._ar_guardar()
        self._ar_difundir(j.banda)
        return None

    def arsenal_texto(self):
        """Para la orden de consola instancias: cuántas bandas tienen armero y cuántas armas hay en todos."""
        if not self.ar_bandas:
            return tr("Ninguna banda tiene armas en su armero.")
        armas = sum(int(v) for st in self.ar_bandas.values() for v in (st.get("armas") or {}).values())
        cola = sum(len(st.get("cola") or []) for st in self.ar_bandas.values())
        llevan = sum(len(st.get("llevan") or {}) for st in self.ar_bandas.values())
        return tr("Armeros de las bandas: %d bandas, %d armas guardadas, %d llevadas por sus miembros y %d encargos en los talleres.") % (
            len(self.ar_bandas), armas, llevan, cola)
