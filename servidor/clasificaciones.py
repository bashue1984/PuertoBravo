"""Las clasificaciones de un servidor y su Salón de la Fama (issue 165). Es parte de Servidor (nucleo.py), como mixin.

- Solo si quien lleva el servidor las enciende (opción clasificaciones, apagada de serie), y solo las tablas que deja
  encendidas (clasif_<tabla>). Apagar una tabla no borra nada: al encenderla sigue donde estaba.
- Las calcula el servidor con lo que él guarda y comprueba, nunca con totales que mande el juego: las misiones de la
  historia que ha pagado él, los barrios del personaje guardado que existen en su mundo, el dinero que reconoce, las
  casas y negocios que vio pagar, el palmarés de los vehículos que tiene aparcados, las misiones en grupo que ha
  repartido y las bajas entre jugadores que ha arbitrado.
- Un jugador solo aparece si lo autoriza: con su nombre, como anónimo o no aparecer. Mientras no conteste, no aparece.
  Puede cambiarlo cuando quiera y pedir que se borre su historial. No se guarda ni se enseña nada de la cuenta ni la IP.
- Lo que tiene trucos o va con un juego modificado no puntúa: va aparte, igual que lo que quien administra descalifica.
- Temporadas, si se encienden: cada una dura sus días; al cerrarse se guarda su foto y empieza otra.
- La consulta sin entrar: {"t": "clasif"} como primera línea devuelve las tablas y cierra, como la de «consulta».
- La orden de consola clasificacion (ver, ocultar, descalificar, rehabilitar, borrar con confirmación y cerrar la temporada).

Las tablas, sus nombres, lo que mide cada una y sus desempates están en los datos del juego (clasificaciones.json); aquí,
solo sus identificadores y cómo se miden. Solo la biblioteca de serie.
"""
import json
import time

from .idioma import tr

# Las tablas que sabe medir el servidor, en el orden en que se dicen. Las mismas que «servidor» en clasificaciones.json.
TABLAS = ("historia", "exploracion", "fortuna", "propiedades", "carreras", "grupo", "duelos")
POR_CIUDAD = ("exploracion", "propiedades")       # las que se pueden ver por ciudad
ACUMULA = ("carreras",)                           # se queda lo más alto visto: un vehículo que se retira no quita lo ganado
SALONES = ("puerto_bravo", "san_lucero", "monteferro")      # las ciudades con Salón de la Fama, como «salones_fama» de los datos
# La opción de servidor.conf que enciende cada tabla y cada Salón.
OPCION_TABLA = {"historia": "clasif_historia", "exploracion": "clasif_exploracion", "fortuna": "clasif_fortuna", "propiedades": "clasif_propiedades",
                "carreras": "clasif_carreras", "grupo": "clasif_grupo", "duelos": "clasif_duelos"}
OPCION_SALON = {"puerto_bravo": "clasif_salon_puerto_bravo", "san_lucero": "clasif_salon_san_lucero", "monteferro": "clasif_salon_monteferro"}
PERMISOS = ("nombre", "anonimo", "no")
FILAS = 25                                        # las primeras de cada tabla que se mandan
ALREDEDOR = 3                                     # las de encima y debajo de la tuya
FOTO = 10                                         # las que se guardan de cada tabla al cerrar una temporada
CACHE = 30.0                                      # segundos que vale un cálculo
ANONIMO = ""                                      # el nombre de un anónimo no viaja: el juego dice «Anónimo» en su idioma
NOMBRES = {"historia": tr("Historia"), "exploracion": tr("Exploración"), "fortuna": tr("Fortuna"), "propiedades": tr("Propiedades"),
           "carreras": tr("Carreras ganadas"), "grupo": tr("Misiones en grupo"), "duelos": tr("Duelos entre jugadores")}
ORDENES_EN_CLASIF = {"leaderboard": "clasificacion", "leaderboards": "clasificacion", "clasificaciones": "clasificacion"}
SUBORDENES_EN = {"show": "ver", "hide": "ocultar", "disqualify": "descalificar", "restore": "rehabilitar", "wipe": "borrar", "clear": "borrar",
                 "season": "temporada", "close": "cerrar", "confirm": "confirmar"}
AYUDA_CLASIF = (
    ("clasificacion", tr("las clasificaciones: si están encendidas, sus tablas, la temporada y cuánta gente aparece; clasificacion ver y una tabla "
                         "dice sus primeros; clasificacion ocultar, descalificar o rehabilitar, un nombre y, si se quiere, una tabla detrás; "
                         "clasificacion borrar y una tabla la deja a cero (hay que repetirla con confirmar al final); clasificacion temporada "
                         "cerrar cierra la temporada y guarda su foto")),
)


def _si(v):
    return str(v).strip().lower() in ("si", "sí", "1", "true", "yes")


def _dict(texto):
    try:
        d = json.loads(texto) if texto else {}
    except (ValueError, TypeError):
        return {}
    return d if isinstance(d, dict) else {}


def _entero(v):
    try:
        return max(0, int(v))
    except (TypeError, ValueError, OverflowError):
        return 0


class Clasificaciones:
    """Mixin del servidor."""

    # ------------------------------------------------------------------ qué hay encendido
    def cl_activas(self):
        """Las tablas encendidas, en su orden. Vacío si las clasificaciones están apagadas."""
        if not _si(self.cfg.get("clasificaciones", "no")):
            return []
        out = [t for t in TABLAS if _si(self.cfg.get(OPCION_TABLA[t], "si"))]
        if not _si(self.cfg.get("economia", "si")):
            out = [t for t in out if t != "fortuna"]                # sin economía, el servidor no sabe el dinero de nadie
        return out

    def cl_salones(self):
        return [s for s in SALONES if _si(self.cfg.get(OPCION_SALON[s], "si")) and s in self.mundo.get("mapas", {})] if self.cl_activas() else []

    def cl_con_temporadas(self):
        return _si(self.cfg.get("clasif_temporadas", "no"))

    def cl_temporada(self):
        """La temporada en marcha: {"n", "inicio"}. La primera empieza la primera vez que se pregunta."""
        t = self.alm.meta("clasif_temporada", None)
        if not isinstance(t, dict) or not isinstance(t.get("n"), int):
            t = {"n": 1, "inicio": float(self.ahora())}
            self.alm.poner_meta("clasif_temporada", t)
            self.alm.guardar()
        return t

    def clasif_ok(self, j):
        """Lo que va en la bienvenida (ok["servidor"]["clasif"]); apunta de paso si su juego es el del servidor."""
        if j.cuenta is None or j.bot:
            return {}
        db = self.alm.db
        db.execute("INSERT OR IGNORE INTO clasif_cuentas (cuenta) VALUES (?)", (j.cuenta,))
        db.execute("UPDATE clasif_cuentas SET huella_ok=? WHERE cuenta=?", (1 if self._cl_huella_buena(j.huella) else 0, j.cuenta))
        activas = self.cl_activas()
        if not activas:
            return {"clasif": {"activa": False}}
        return {"clasif": {"activa": True, "permiso": self._cl_permiso(j.cuenta), "tablas": activas, "salones": self.cl_salones(),
                           "temporadas": self.cl_con_temporadas()}}

    def _cl_huella_buena(self, huella):
        """¿Juega con los datos de una versión publicada del juego? Con mods o datos cambiados, no puntúa."""
        return bool(huella) and (huella == self.mundo.get("huella") or huella in self.mundos_conocidos or huella in self.catalogos)

    def _cl_permiso(self, cuenta):
        f = self.alm.db.execute("SELECT permiso FROM clasif_cuentas WHERE cuenta=?", (cuenta,)).fetchone()
        return str(f["permiso"] or "") if f is not None else ""

    # ------------------------------------------------------------------ lo que mide cada tabla
    def _cl_medir(self, fila, extra, props, pal):
        """Lo de una cuenta en cada tabla: {tabla: {"*": total, mapa: lo de esa ciudad, "d": desempate}}."""
        out = {}
        partida = _dict(fila["partida"])
        jd = partida.get("jugador") if isinstance(partida.get("jugador"), dict) else {}
        try:
            pagadas = set(json.loads(fila["misiones"] or "[]"))
        except (ValueError, TypeError):
            pagadas = set()
        mis = self.mundo.get("misiones", {})
        out["historia"] = {"*": sum(1 for m in pagadas if isinstance(m, str) and m in mis and not mis[m].get("repetible"))}
        vistos = {x for x in (jd.get("barrios_vistos") or []) if isinstance(x, str)} if isinstance(jd.get("barrios_vistos"), list) else set()
        por = {}
        for mid, m in self.mundo.get("mapas", {}).items():
            n = sum(1 for b in (m.get("barrios") or []) if isinstance(b, dict) and b.get("id") in vistos)
            if n:
                por[mid] = n
        out["exploracion"] = dict(por, **{"*": sum(por.values())})
        saldo = fila["saldo"] if "saldo" in fila.keys() else None
        if saldo is not None:
            out["fortuna"] = {"*": _entero(saldo)}
        por = {}
        for lugar in props:
            mid = (self.lugares.get(lugar) or {}).get("mapa")
            if mid:
                por[mid] = por.get(mid, 0) + 1
        out["propiedades"] = dict(por, **{"*": sum(por.values())})
        out["carreras"] = {"*": sum(sum(d.values()) for d in pal.values()), "d": sum(len(d) for d in pal.values())}
        out["grupo"] = {"*": _entero(extra["grupo"])}
        out["duelos"] = {"*": _entero(fila["bajas"]), "d": _entero(fila["caidas"])}
        return out

    def _cl_extras(self, cuentas):
        """Las casas y negocios pagados y el palmarés de los vehículos aparcados de esas cuentas: ({cuenta: [lugar]}, {cuenta: {carrera: veces}})."""
        props, pal = {}, {}
        if not cuentas:
            return props, pal
        for f in self.alm.propiedades():
            if f["cuenta"] in cuentas and ("pagada" not in f.keys() or f["pagada"]):
                props.setdefault(f["cuenta"], []).append(f["lugar"])
        for v in self.vehiculos.values():
            if v.get("dueno") in cuentas and isinstance(v.get("palmares"), dict):
                d = pal.setdefault(v["dueno"], {})
                for t in ("legales", "ilegales"):
                    for k, n in (v["palmares"].get(t) or {}).items():
                        d[t + ":" + str(k)] = d.get(t + ":" + str(k), 0) + _entero(n)
        return props, pal

    def _cl_medir_cuenta(self, cuenta, extra, props, pal):
        fila = self.alm.cuenta(cuenta)
        return (fila, None) if fila is None else (fila, self._cl_medir(fila, extra, props.get(cuenta, []), {"x": pal.get(cuenta, {})}))

    def _cl_medidas(self):
        """Lo de cada cuenta que ha dicho que aparezca: {cuenta: {"nombre", "anon", "trucos", "huella_ok", "med", "fechas"}}.
        Se calcula como mucho cada medio minuto, y solo cuando alguien lo pide."""
        ahora = time.monotonic()
        c = getattr(self, "_cl_cache", None)
        if c is not None and ahora - c[0] < CACHE:
            return c[1]
        quienes = {f["cuenta"]: f for f in self.alm.db.execute("SELECT * FROM clasif_cuentas WHERE permiso IN ('nombre', 'anonimo')").fetchall()}
        props, pal = self._cl_extras(set(quienes))
        out = {}
        for cuenta, extra in quienes.items():
            fila, med = self._cl_medir_cuenta(cuenta, extra, props, pal)
            if med is None:
                continue
            jd = _dict(fila["partida"]).get("jugador")
            trucos = isinstance(jd, dict) and isinstance(jd.get("trucos"), dict) and bool(jd["trucos"].get("marcada"))
            out[cuenta] = {"nombre": fila["nombre"], "anon": extra["permiso"] == "anonimo", "trucos": trucos, "huella_ok": bool(extra["huella_ok"]),
                           "med": med, "fechas": {}}
        self._cl_apuntar(out)
        self._cl_cache = (ahora, out)
        return out

    def _cl_bases_ahora(self, temporadas, tablas, cuentas=None):
        """Pone como punto de partida lo de hoy de cada cuenta que ha contestado (o de esas cuentas), en esas tablas."""
        filas = self.alm.db.execute("SELECT * FROM clasif_cuentas").fetchall()
        quienes = {f["cuenta"]: f for f in filas if cuentas is None or f["cuenta"] in cuentas}
        props, pal = self._cl_extras(set(quienes))
        for cuenta, extra in quienes.items():
            _, med = self._cl_medir_cuenta(cuenta, extra, props, pal)
            for t in tablas:
                if med is not None and t in med:
                    for temporada in set(temporadas):
                        self._cl_poner_base(temporada, cuenta, t, med[t])

    def _cl_apuntar(self, medidas):
        """Guarda lo medido de cada tabla con la fecha en que cambió, que es la que se enseña y la que desempata."""
        db = self.alm.db
        guardado = {}
        for f in db.execute("SELECT * FROM clasif_puntos").fetchall():
            guardado[(f["cuenta"], f["tabla"])] = (_dict(f["valor"]), float(f["fecha"] or 0))
        ahora = float(self.ahora())
        for cuenta, x in medidas.items():
            for t, med in x["med"].items():
                antes, fecha = guardado.get((cuenta, t), (None, ahora))
                if t in ACUMULA and antes:
                    med = {k: max(_entero(med.get(k)), _entero(antes.get(k))) for k in set(med) | set(antes)}
                    x["med"][t] = med
                if antes != med:
                    fecha = ahora
                    db.execute("INSERT OR REPLACE INTO clasif_puntos VALUES (?,?,?,?)", (cuenta, t, json.dumps(med, sort_keys=True), fecha))
                x["fechas"][t] = fecha
        self.alm.guardar()

    def _cl_olvidar(self):
        self._cl_cache = None

    # ------------------------------------------------------------------ las bases: desde dónde cuenta cada uno
    def _cl_bases(self, temporada, tabla):
        return {f["cuenta"]: _dict(f["valor"]) for f in self.alm.db.execute("SELECT cuenta, valor FROM clasif_base WHERE temporada=? AND tabla=?",
                                                                            (temporada, tabla)).fetchall()}

    def _cl_poner_base(self, temporada, cuenta, tabla, med):
        self.alm.db.execute("INSERT OR REPLACE INTO clasif_base VALUES (?,?,?,?)", (temporada, cuenta, tabla, json.dumps(med or {}, sort_keys=True)))

    def _cl_marcas(self):
        return {(f["cuenta"], f["tabla"]): f["que"] for f in self.alm.db.execute("SELECT cuenta, tabla, que FROM clasif_marcas").fetchall()}

    # ------------------------------------------------------------------ una tabla
    def cl_tabla(self, tabla, temporada=False, ciudad=None):
        """(filas puntuadas y ordenadas, aparte). Cada fila: {"p", "n", "v", "f", "d", "a", "c"}; «c» es la cuenta y no sale del servidor."""
        medidas = self._cl_medidas()
        marcas = self._cl_marcas()
        reinicio = (self.alm.meta("clasif_reinicio", {}) or {}).get(tabla)
        n_temp = self.cl_temporada()["n"] if temporada else 0
        bases = self._cl_bases(n_temp, tabla)
        clave = ciudad if ciudad and tabla in POR_CIUDAD else "*"
        filas, aparte, nuevas = [], [], False
        for cuenta, x in medidas.items():
            med = x["med"].get(tabla)
            if med is None:
                continue
            de_el = {marcas.get((cuenta, tabla)), marcas.get((cuenta, "*"))}
            if "oculta" in de_el:
                continue
            marca = "descalificada" if "descalificada" in de_el else ""
            base = bases.get(cuenta)
            if base is None and (temporada or reinicio):         # desde que empezó la temporada, o desde que se borró la tabla
                base = dict(med)
                self._cl_poner_base(n_temp, cuenta, tabla, base)
                nuevas = True
            v = max(0, _entero(med.get(clave)) - _entero((base or {}).get(clave)))
            if v <= 0:
                continue
            fila = {"n": ANONIMO if x["anon"] else x["nombre"], "a": 1 if x["anon"] else 0, "v": v, "f": int(x["fechas"].get(tabla, 0)),
                    "d": _entero(med.get("d")), "c": cuenta}
            motivo = "descalificada" if marca == "descalificada" else "trucos" if x["trucos"] else "" if x["huella_ok"] else "modificado"
            if motivo:
                fila["m"] = motivo
                aparte.append(fila)
            else:
                filas.append(fila)
        if nuevas:
            self.alm.guardar()
        signo = -1 if tabla == "carreras" else 1                 # más carreras distintas gana; en los duelos, menos caídas
        filas.sort(key=lambda r: (-r["v"], signo * r["d"] if tabla in ("carreras", "duelos") else 0, r["f"], r["n"].lower()))
        for k, r in enumerate(filas, 1):
            r["p"] = k
        aparte.sort(key=lambda r: -r["v"])
        return filas, aparte

    @staticmethod
    def _cl_publica(r):
        return {k: v for k, v in r.items() if k != "c"}

    def cl_respuesta(self, filtro=None, cuenta=None):
        """Lo que se manda al juego: las tablas encendidas con el filtro pedido (temporada y ciudad)."""
        filtro = filtro if isinstance(filtro, dict) else {}
        activas = self.cl_activas()
        if not activas:
            return {"t": "clasif", "que": "tablas", "activa": False, "nombre": self.cfg["nombre"]}
        con_temp = self.cl_con_temporadas()
        temp = self.cl_temporada() if con_temp else None
        pedida = filtro.get("temporada")
        pasadas = {}
        if con_temp:
            for f in self.alm.db.execute("SELECT numero, inicio, fin, foto FROM clasif_temporadas ORDER BY numero").fetchall():
                pasadas[int(f["numero"])] = {"inicio": f["inicio"], "fin": f["fin"], "foto": _dict(f["foto"])}
        if pedida not in ("actual", "siempre") and not (isinstance(pedida, int) and not isinstance(pedida, bool) and pedida in pasadas):
            pedida = "siempre"
        if not con_temp:
            pedida = "siempre"
        mapas = self.mundo.get("mapas", {})
        ciudad = filtro.get("ciudad") if isinstance(filtro.get("ciudad"), str) and filtro.get("ciudad") in mapas else None
        datos = {}
        for t in activas:
            if isinstance(pedida, int):
                datos[t] = {"filas": [self._cl_publica(r) for r in (pasadas[pedida]["foto"].get(t) or [])], "aparte": []}
                continue
            filas, aparte = self.cl_tabla(t, temporada=(pedida == "actual"), ciudad=ciudad)
            d = {"filas": [self._cl_publica(r) for r in filas[:FILAS]], "aparte": [self._cl_publica(r) for r in aparte[:FILAS]]}
            k = next((i for i, r in enumerate(filas) if r["c"] == cuenta), None) if cuenta is not None else None
            if k is not None:
                d["yo"] = self._cl_publica(filas[k])
                d["alrededor"] = [self._cl_publica(r) for r in filas[max(0, k - ALREDEDOR):k + ALREDEDOR + 1]]
            datos[t] = d
        campeones = []
        for n, x in sorted(pasadas.items()):
            for t, filas in (x["foto"] or {}).items():
                if filas:
                    campeones.append({"temporada": n, "tabla": t, "n": filas[0].get("n"), "a": filas[0].get("a", 0)})
        out = {"t": "clasif", "que": "tablas", "activa": True, "nombre": self.cfg["nombre"], "tablas": activas,
               "por_ciudad": [t for t in POR_CIUDAD if t in activas], "salones": self.cl_salones(),
               "ciudades": [{"id": mid, "nombre": m.get("nombre", mid)} for mid, m in mapas.items() if m.get("tipo") in ("ciudad", "pueblo", "isla")],
               "temporadas": {"si": con_temp, "actual": temp["n"] if temp else 0, "inicio": temp["inicio"] if temp else 0,
                              "dias": int(self.cfg.get("clasif_temporada_dias", 30)), "pasadas": sorted(pasadas)},
               "filtro": {"temporada": pedida, "ciudad": ciudad}, "datos": datos, "campeones": campeones[-40:]}
        if cuenta is not None:
            out["permiso"] = self._cl_permiso(cuenta)
        return out

    # ------------------------------------------------------------------ los mensajes
    def clasif_consulta(self, j, m):
        """Sin entrar, como la «consulta»: las tablas, y se cierra. Con «pub», también dónde está esa identidad."""
        cuenta = None
        pub = str(m.get("pub") or "").lower()
        if len(pub) == 64:
            fila = self.alm.cuenta_por_pub(pub)
            cuenta = fila["id"] if fila is not None else None
        self._enviar(j, self.cl_respuesta(m.get("filtro"), cuenta))
        return False

    def _m_clasif(self, j, m):
        """Dentro: ver las tablas, decir si apareces y cómo, o borrar tu historial."""
        if j.cuenta is None or j.bot:
            return
        que = m.get("que")
        db = self.alm.db
        if que == "permiso" and m.get("v") in PERMISOS:
            db.execute("INSERT OR IGNORE INTO clasif_cuentas (cuenta) VALUES (?)", (j.cuenta,))
            db.execute("UPDATE clasif_cuentas SET permiso=? WHERE cuenta=?", (m["v"], j.cuenta))
            self.alm.guardar()
            self._cl_olvidar()
            self._enviar(j, {"t": "clasif", "que": "permiso", "v": m["v"]})
        elif que == "borrar":
            self.cl_borrar_historial(j.cuenta)
            self._enviar(j, {"t": "clasif", "que": "borrado"})
        elif que == "ver":
            r = self.cl_respuesta(m.get("filtro"), j.cuenta)
            r["ref"] = m.get("ref")
            self._enviar(j, r)

    def clasif_evento(self, j, que, lider=None, vez=None):
        """Algo que ha arbitrado el servidor y cuenta para una tabla: una misión en grupo cobrada por quien ayudó. A quien
        lleva el grupo le cuenta una vez por misión completada (`vez` es lo que la completa), con que cobre alguien."""
        if que != "grupo":
            return
        quienes = [j]
        if lider is not None and getattr(self, "_cl_vez", None) != (lider.id, id(vez)):
            self._cl_vez = (lider.id, id(vez))
            quienes.append(lider)
        db = self.alm.db
        for x in quienes:
            if x is not None and x.cuenta is not None and not x.bot:
                db.execute("INSERT OR IGNORE INTO clasif_cuentas (cuenta) VALUES (?)", (x.cuenta,))
                db.execute("UPDATE clasif_cuentas SET grupo=grupo+1 WHERE cuenta=?", (x.cuenta,))

    # ------------------------------------------------------------------ borrar y cerrar
    def cl_borrar_historial(self, cuenta):
        """Lo que pide un jugador: se le quita de las fotos de las temporadas y todo vuelve a contar desde cero."""
        self._cl_olvidar()
        db = self.alm.db
        db.execute("DELETE FROM clasif_puntos WHERE cuenta=?", (cuenta,))
        db.execute("DELETE FROM clasif_base WHERE cuenta=?", (cuenta,))
        self._cl_bases_ahora(self._cl_ahora_cuentan(), TABLAS, {cuenta})
        for f in db.execute("SELECT numero, foto FROM clasif_temporadas").fetchall():
            foto = _dict(f["foto"])
            limpia = {t: [r for r in filas if r.get("c") != cuenta] for t, filas in foto.items()}
            if limpia != foto:
                db.execute("UPDATE clasif_temporadas SET foto=? WHERE numero=?", (json.dumps(limpia, ensure_ascii=False), f["numero"]))
        self.alm.guardar()

    def _cl_ahora_cuentan(self):
        """La de siempre (0) y, con temporadas, la que está en marcha."""
        return (0, self.cl_temporada()["n"]) if self.cl_con_temporadas() else (0,)

    def cl_borrar_tabla(self, tabla):
        """Deja una tabla a cero para todos: lo de cada uno cuenta desde ahora. Lo de las temporadas pasadas se queda."""
        self._cl_olvidar()
        db = self.alm.db
        db.execute("DELETE FROM clasif_puntos WHERE tabla=?", (tabla,))
        db.execute("DELETE FROM clasif_base WHERE tabla=?", (tabla,))
        reinicio = dict(self.alm.meta("clasif_reinicio", {}) or {})
        reinicio[tabla] = float(self.ahora())
        self.alm.poner_meta("clasif_reinicio", reinicio)
        self._cl_bases_ahora(self._cl_ahora_cuentan(), (tabla,))
        self.alm.guardar()

    def cl_cerrar_temporada(self, quien="consola"):
        """Guarda la foto de la temporada en marcha (las primeras de cada tabla encendida) y empieza otra."""
        temp = self.cl_temporada()
        foto = {}
        for t in self.cl_activas():
            filas, _ = self.cl_tabla(t, temporada=True)
            foto[t] = [{"p": r["p"], "n": r["n"], "a": r["a"], "v": r["v"], "f": r["f"], "c": r["c"]} for r in filas[:FOTO]]
        ahora = float(self.ahora())
        self.alm.db.execute("INSERT OR REPLACE INTO clasif_temporadas VALUES (?,?,?,?)", (temp["n"], temp["inicio"], ahora, json.dumps(foto, ensure_ascii=False)))
        self.alm.poner_meta("clasif_temporada", {"n": temp["n"] + 1, "inicio": ahora})
        self._cl_bases_ahora((temp["n"] + 1,), TABLAS)
        self.alm.guardar()
        self._cl_olvidar()
        self.log(tr("Clasificaciones: se cierra la temporada %d y empieza la %d (%s).") % (temp["n"], temp["n"] + 1, quien))
        for j in list(self.jugadores.values()):                   # el juego lo dice en su idioma; uno anterior no lo mira
            if j.dentro and not j.bot:
                self._enviar(j, {"t": "clasif", "que": "temporada", "n": temp["n"] + 1})
        return temp["n"]

    def clasif_paso(self):
        """Cada minuto: si la temporada ha durado sus días, se cierra sola."""
        if not self.cl_activas() or not self.cl_con_temporadas():
            return
        temp = self.cl_temporada()
        dias = max(1, int(self.cfg.get("clasif_temporada_dias", 30) or 30))
        if float(self.ahora()) - float(temp["inicio"]) >= dias * 86400.0:
            self.cl_cerrar_temporada(tr("automática"))

    # ------------------------------------------------------------------ la orden de consola
    def orden_clasif(self, resto):
        partes = resto.split()
        sub = SUBORDENES_EN.get(partes[0].lower(), partes[0].lower()) if partes else ""
        args = partes[1:]
        if not sub:
            return self._cl_estado_txt()
        if sub == "ver" and args:
            t = args[0].lower()
            if t not in TABLAS:
                return tr("No hay ninguna tabla que se llame %s. Las tablas: %s.") % (t, ", ".join(TABLAS))
            filas, aparte = self.cl_tabla(t)
            if not filas and not aparte:
                return tr("%s: todavía no aparece nadie.") % NOMBRES[t]
            txt = "; ".join("%d, %s, %d" % (r["p"], r["n"] if not r["a"] else "%s (%s)" % (tr("anónimo"), self._cl_nombre_real(r["c"])), r["v"]) for r in filas[:10])
            if aparte:
                txt += ". " + tr("Aparte, sin puntuar: %s") % ", ".join("%s (%s)" % (self._cl_nombre_real(r["c"]), r["m"]) for r in aparte[:10])
            return "%s: %s." % (NOMBRES[t], txt)
        if sub in ("ocultar", "descalificar", "rehabilitar") and args:
            tabla = args[-1].lower() if len(args) > 1 and args[-1].lower() in TABLAS else "*"
            nombre = " ".join(args[:-1] if tabla != "*" else args)
            fila = self.alm.cuenta_por_nombre(nombre)
            if fila is None:
                return tr("No hay nadie con ese nombre.")
            db = self.alm.db
            if sub == "rehabilitar":
                if tabla == "*":
                    db.execute("DELETE FROM clasif_marcas WHERE cuenta=?", (fila["id"],))
                else:
                    db.execute("DELETE FROM clasif_marcas WHERE cuenta=? AND tabla=?", (fila["id"], tabla))
            else:
                db.execute("INSERT OR REPLACE INTO clasif_marcas VALUES (?,?,?,?)", (fila["id"], tabla, "oculta" if sub == "ocultar" else "descalificada", float(self.ahora())))
            self.alm.guardar()
            self._cl_olvidar()
            donde = tr("en todas las tablas") if tabla == "*" else tr("en %s") % NOMBRES[tabla]
            return {"ocultar": tr("%s, oculto %s. Lo suyo se sigue guardando."), "descalificar": tr("%s, descalificado %s: sale aparte y no puntúa."),
                    "rehabilitar": tr("%s vuelve a puntuar %s.")}[sub] % (fila["nombre"], donde)
        if sub == "borrar" and args:
            t = args[0].lower()
            if t not in TABLAS:
                return tr("No hay ninguna tabla que se llame %s. Las tablas: %s.") % (t, ", ".join(TABLAS))
            if len(args) < 2 or SUBORDENES_EN.get(args[1].lower(), args[1].lower()) != "confirmar":
                return tr("Esto deja %s a cero para todos y no se puede deshacer; las temporadas ya cerradas se quedan. Para hacerlo, repite la orden "
                          "con confirmar al final: clasificacion borrar %s confirmar") % (NOMBRES[t], t)
            self.cl_borrar_tabla(t)
            return tr("%s, a cero: desde ahora cuenta lo que haga cada uno.") % NOMBRES[t]
        if sub == "temporada" and args and SUBORDENES_EN.get(args[0].lower(), args[0].lower()) == "cerrar":
            if not self.cl_con_temporadas():
                return tr("Las temporadas están apagadas: enciéndelas con la opción clasif_temporadas.")
            n = self.cl_cerrar_temporada(tr("orden de administración"))
            return tr("Temporada %d cerrada y guardada. Empieza la %d.") % (n, n + 1)
        return tr("Así no. Escribe clasificacion sola, o con ver, ocultar, descalificar, rehabilitar, borrar o temporada cerrar.")

    def _cl_nombre_real(self, cuenta):
        f = self.alm.cuenta(cuenta)
        return f["nombre"] if f is not None else "?"

    def _cl_estado_txt(self):
        activas = self.cl_activas()
        if not activas:
            return tr("Las clasificaciones están apagadas. Se encienden con la opción clasificaciones.")
        n = {f["permiso"]: f["n"] for f in self.alm.db.execute("SELECT permiso, COUNT(*) AS n FROM clasif_cuentas GROUP BY permiso").fetchall()}
        txt = tr("Clasificaciones encendidas. Tablas: %s. Aparecen %d con su nombre y %d como anónimos; %d no quieren aparecer.") % (
            ", ".join(NOMBRES[t] for t in activas), n.get("nombre", 0), n.get("anonimo", 0), n.get("no", 0))
        if self.cl_con_temporadas():
            t = self.cl_temporada()
            txt += " " + tr("Temporada %d, desde el %s, de %d días.") % (t["n"], time.strftime("%Y-%m-%d", time.localtime(t["inicio"])),
                                                                          int(self.cfg.get("clasif_temporada_dias", 30)))
        salones = self.cl_salones()
        txt += " " + (tr("Salones de la Fama: %s.") % ", ".join(self.mundo["mapas"][s].get("nombre", s) for s in salones) if salones else tr("Sin Salones de la Fama."))
        return txt
