"""La alcaldía en línea, delegada en el servidor (issue 171, apartado 3.5). Es parte de Servidor (nucleo.py), como mixin.

Sin conexión, la alcaldía es de la partida de cada uno (juego/alcaldia.py). En un servidor, la ciudad es de todos y la lleva
quien lo administra: por eso aquí solo hay alcaldía si la enciende (opción alcaldia, apagada de serie), y con sus reglas.

- El servidor decide cómo se llega (elecciones entre quienes se presentan, o nombramiento de quien administra), cuánto dura
  el mandato, quién puede votar y presentarse (los días de antigüedad de la cuenta), el presupuesto de la ciudad, el
  impuesto (entre el mínimo y el máximo de quien administra) y la lista de proyectos (alcaldia.json, en la carpeta de datos;
  si no está, se escribe con los de serie para que se pueda cambiar).
- Quien gobierna propone el impuesto y los proyectos; el servidor comprueba cada cosa con el presupuesto y las reglas. No
  crea dinero ni toca el mundo de todos: un proyecto se paga del presupuesto, una sola vez (cada petición lleva su
  referencia) y queda en el libro de cuentas (tabla alcaldia_libro). Lo que entra es lo de quien administra (el ingreso de
  cada día) y el impuesto que se retiene de las nóminas que paga el servidor.
- Un proyecto tarda sus horas y acaba bien o mal según su probabilidad: bien, da su efecto a todos durante sus días (las
  tarifas que el juego de cada uno aplica en esa localidad, o un tanto más en las nóminas del servidor); mal, se pierde lo
  gastado salvo lo que se devuelve. Nada de esto entra en la huella del mundo.
- Quien administra puede vetar un proyecto (devuelve lo gastado o quita su efecto), suspender y reanudar la alcaldía, cesar
  y nombrar, convocar elecciones, ajustar el presupuesto, reiniciarla entera y leer el libro: la orden alcaldia.
- Todo se guarda en la base de datos y sigue tras reiniciar el servidor.

Mensajes {"t": "alcaldia", "que": ...}. Solo la biblioteca de serie.
"""
import json
import os
import time

from .idioma import es, tr

ORDENES_EN_ALCALDIA = {"mayor": "alcaldia", "cityhall": "alcaldia"}
SUBORDENES_EN = {"appoint": "nombrar", "remove": "cesar", "election": "elecciones", "elections": "elecciones", "veto": "vetar", "suspend": "suspender",
                 "resume": "reanudar", "reset": "reiniciar", "log": "registro", "adjust": "ajustar", "projects": "proyectos", "reload": "recargar",
                 "confirm": "confirmar"}
AYUDA_ALCALDIA = (
    ("alcaldia", tr("la alcaldía en línea, si está encendida: sola, cómo está; alcaldia nombrar y un nombre lo nombra alcalde o alcaldesa; alcaldia "
                    "cesar; alcaldia elecciones las convoca; alcaldia vetar y el número de un proyecto lo para y devuelve lo gastado, o le quita su "
                    "efecto si ya acabó; alcaldia suspender y alcaldia reanudar; alcaldia ajustar y unos euros (con un menos delante, quita) cambia el "
                    "presupuesto; alcaldia registro y un número dice las últimas cuentas; alcaldia proyectos y alcaldia recargar, la lista de "
                    "alcaldia.json; alcaldia reiniciar confirmar la deja como nueva, sin tocar a ningún personaje")),
)
ARCHIVO = "alcaldia.json"          # en la carpeta de datos del servidor: los proyectos de quien lo lleva
DIA = 86400.0
DIAS_INGRESO_MAX = 3               # días de ingreso que se recuperan como mucho tras tener el servidor parado
OBRAS_GUARDADAS = 30
IMPUESTO_ESPERA = 3600.0           # segundos entre dos cambios del impuesto
# Los proyectos de serie, si quien administra no ha escrito los suyos. Las tarifas son las de vida.json (las mismas obras de
# la alcaldía sin conexión, data/datos/alcaldia.json); el juego de cada uno solo aplica las que conoce, entre 0,5 y 1,5.
PROYECTOS_DE_SERIE = [
    {"id": "linea_autobus", "nombre": es("Una línea de autobús nueva"), "desc": es("El autobús y el tranvía salen más baratos para todos."),
     "coste": 40000, "horas": 24, "exito_pct": 85, "devuelve_pct": 30, "dias_efecto": 7, "mapa": "puerto_bravo",
     "efecto": {"tarifas": {"autobus": 0.8, "tranvia": 0.85}}},
    {"id": "ala_hospital", "nombre": es("Un ala nueva del hospital"), "desc": es("Curarse, las urgencias y la ambulancia salen más baratas para todos."),
     "coste": 60000, "horas": 48, "exito_pct": 75, "devuelve_pct": 30, "dias_efecto": 7, "mapa": "puerto_bravo",
     "efecto": {"tarifas": {"cura_punto": 0.8, "hospital_urgencias": 0.75, "ambulancia": 0.8}}},
    {"id": "polideportivo", "nombre": es("Un polideportivo municipal"), "desc": es("El gimnasio sale más barato para todos."),
     "coste": 35000, "horas": 24, "exito_pct": 85, "devuelve_pct": 30, "dias_efecto": 7, "mapa": "puerto_bravo", "efecto": {"tarifas": {"gimnasio": 0.7}}},
    {"id": "consultorio", "nombre": es("Un consultorio de barrio"), "desc": es("Curarse sale un poco más barato para todos."),
     "coste": 8000, "horas": 12, "exito_pct": 95, "devuelve_pct": 50, "dias_efecto": 5, "mapa": "puerto_bravo", "efecto": {"tarifas": {"cura_punto": 0.85}}},
    {"id": "fomento_empleo", "nombre": es("Un plan de empleo"), "desc": es("Las nóminas que paga el servidor suben un diez por ciento para todos."),
     "coste": 30000, "horas": 24, "exito_pct": 70, "devuelve_pct": 20, "dias_efecto": 5, "mapa": "", "efecto": {"nominas_pct": 10}},
]


def _si(v):
    return str(v).strip().lower() in ("si", "sí", "1", "true", "yes")


def _entero(v, defecto=0):
    try:
        return int(v)
    except (TypeError, ValueError, OverflowError):
        return defecto


def proyecto_valido(p):
    """Un proyecto de alcaldia.json con sus cifras entre sus límites, o None si no vale."""
    if not isinstance(p, dict) or not str(p.get("id", "")).replace("_", "").isalnum() or not p.get("nombre"):
        return None
    ef = p.get("efecto") if isinstance(p.get("efecto"), dict) else {}
    tarifas = {}
    for k, v in (ef.get("tarifas") or {}).items() if isinstance(ef.get("tarifas"), dict) else ():
        try:
            tarifas[str(k)[:40]] = round(max(0.5, min(1.5, float(v))), 3)
        except (TypeError, ValueError):
            continue
    out = {"id": str(p["id"])[:40], "nombre": str(p["nombre"])[:80], "desc": str(p.get("desc", ""))[:200],
           "coste": max(1, _entero(p.get("coste"), 1)), "horas": max(1, min(720, _entero(p.get("horas"), 24))),
           "exito_pct": max(0, min(100, _entero(p.get("exito_pct"), 80))), "devuelve_pct": max(0, min(100, _entero(p.get("devuelve_pct"), 0))),
           "dias_efecto": max(1, min(365, _entero(p.get("dias_efecto"), 7))), "mapa": str(p.get("mapa", "") or "")[:40],
           "efecto": {"tarifas": tarifas, "nominas_pct": max(-50, min(50, _entero(ef.get("nominas_pct"), 0)))}}
    return out if tarifas or out["efecto"]["nominas_pct"] else None


class AlcaldiaServidor:
    """Mixin del servidor."""

    # ------------------------------------------------------------------ el estado
    def alc_activa(self):
        return _si(self.cfg.get("alcaldia", "no"))

    def _alc(self):
        """El estado de la alcaldía (en la base de datos, clave alcaldia), y el libro de cuentas. Se lee la primera vez."""
        st = getattr(self, "_alc_st", None)
        if st is not None:
            return st
        self.alm.db.execute("CREATE TABLE IF NOT EXISTS alcaldia_libro (id INTEGER PRIMARY KEY AUTOINCREMENT, momento REAL, quien TEXT, que TEXT, "
                            "euros INTEGER, saldo INTEGER, ref TEXT, detalle TEXT)")
        st = self.alm.meta("alcaldia", None)
        if not isinstance(st, dict) or st.get("v") != 1:
            st = self._alc_nuevo()
        self._alc_st = st
        return st

    def _alc_nuevo(self):
        return {"v": 1, "alcalde": None, "eleccion": None, "presupuesto": int(self.cfg["alcaldia_presupuesto_inicial"]),
                "impuesto": int(self.cfg["alcaldia_impuesto_min"]), "t_ingreso": float(self.ahora()), "t_impuesto": 0.0, "gasto": {"dia": -1, "n": 0},
                "obras": [], "bonos": [], "suspendida": False, "n": 0, "k": 0}

    def _alc_guardar(self):
        self.alm.poner_meta("alcaldia", self._alc())
        self.alm.guardar()

    def _alc_libro(self, quien, que, euros, ref="", detalle=""):
        """Apunta un movimiento del presupuesto (o algo que hace quien administra) con el saldo que queda."""
        self._alc()
        self.alm.db.execute("INSERT INTO alcaldia_libro (momento, quien, que, euros, saldo, ref, detalle) VALUES (?,?,?,?,?,?,?)",
                            (float(self.ahora()), str(quien)[:40], str(que)[:20], int(euros), int(self._alc()["presupuesto"]), str(ref)[:60], str(detalle)[:200]))

    def alc_libro(self, n=10):
        self._alc()
        filas = self.alm.db.execute("SELECT * FROM alcaldia_libro ORDER BY id DESC LIMIT ?", (max(1, min(200, int(n))),)).fetchall()
        return [dict(f) for f in filas]

    # ------------------------------------------------------------------ los proyectos de quien administra
    def _alc_ruta(self):
        return os.path.join(self.cfg["datos"], ARCHIVO)

    def alc_proyectos(self):
        """La lista de proyectos: la de alcaldia.json si vale; si no está, se escribe con los de serie."""
        lista = getattr(self, "_alc_lista", None)
        if lista is not None:
            return lista
        ruta = self._alc_ruta()
        crudo = None
        try:
            with open(ruta, encoding="utf-8") as f:
                crudo = json.load(f).get("proyectos")
        except FileNotFoundError:
            try:
                with open(ruta, "w", encoding="utf-8") as f:
                    json.dump({"proyectos": PROYECTOS_DE_SERIE}, f, ensure_ascii=False, indent=1)
            except OSError as e:
                self.log(tr("No se ha podido escribir %s: %s.") % (ruta, e))
        except (OSError, ValueError, AttributeError) as e:
            self.log(tr("%s no se puede leer (%s): la alcaldía usa los proyectos de serie hasta que se arregle.") % (ruta, e))
        lista = [p for p in (proyecto_valido(x) for x in (crudo if isinstance(crudo, list) else PROYECTOS_DE_SERIE)[:40]) if p is not None]
        vistos = set()
        self._alc_lista = [p for p in lista if not (p["id"] in vistos or vistos.add(p["id"]))]
        return self._alc_lista

    def _alc_proyecto(self, ident):
        return next((p for p in self.alc_proyectos() if p["id"] == ident), None)

    # ------------------------------------------------------------------ quién puede qué
    def _alc_cuenta_ok(self, cuenta):
        """None si esa cuenta puede votar y presentarse; si no, por qué (en español, para el juego)."""
        fila = self.alm.cuenta(cuenta) if cuenta is not None else None
        if fila is None:
            return es("Hace falta una cuenta en este servidor.")
        dias = int(self.cfg["alcaldia_antiguedad_dias"])
        if dias and float(self.ahora()) - float(fila["creada"] or 0) < dias * DIA:
            return es("Para votar o presentarte en este servidor, tu cuenta tiene que tener %d días.") % dias
        return None

    def _alc_es_alcalde(self, j):
        a = self._alc()["alcalde"]
        return a is not None and j.cuenta is not None and a["cuenta"] == j.cuenta

    def _alc_reglas(self):
        c = self.cfg
        return {"metodo": str(c["alcaldia_metodo"]), "mandato_dias": int(c["alcaldia_mandato_dias"]), "eleccion_horas": int(c["alcaldia_eleccion_horas"]),
                "antiguedad_dias": int(c["alcaldia_antiguedad_dias"]), "reeleccion": _si(c["alcaldia_reeleccion"]),
                "impuesto_min": int(c["alcaldia_impuesto_min"]), "impuesto_max": max(int(c["alcaldia_impuesto_min"]), int(c["alcaldia_impuesto_max"])),
                "ingreso_dia": int(c["alcaldia_ingreso_dia"]), "gasto_max": int(c["alcaldia_gasto_max"]), "gasto_dia": int(c["alcaldia_gasto_dia"]),
                "obras_a_la_vez": int(c["alcaldia_obras_a_la_vez"]), "presupuesto_max": int(c["alcaldia_presupuesto_max"])}

    def _alc_gastado_hoy(self):
        g = self._alc()["gasto"]
        return int(g["n"]) if g["dia"] == int(float(self.ahora()) // DIA) else 0

    def _alc_en_obra(self):
        return [o for o in self._alc()["obras"] if o["estado"] == "obra"]

    def _alc_motivo_proyecto(self, p):
        """None si quien gobierna puede empezar ese proyecto ahora; si no, por qué."""
        st, r = self._alc(), self._alc_reglas()
        if p["coste"] > r["gasto_max"]:
            return es("Cuesta %d euros, y en este servidor un gasto no puede pasar de %d.") % (p["coste"], r["gasto_max"])
        if p["coste"] > st["presupuesto"]:
            return es("Cuesta %d euros y en las arcas hay %d.") % (p["coste"], st["presupuesto"])
        if self._alc_gastado_hoy() + p["coste"] > r["gasto_dia"]:
            return es("Hoy ya se han gastado %d euros, y el tope de cada día es %d.") % (self._alc_gastado_hoy(), r["gasto_dia"])
        if len(self._alc_en_obra()) >= r["obras_a_la_vez"]:
            return es("Ya hay %d proyectos en obras, que es lo más que deja este servidor a la vez.") % r["obras_a_la_vez"]
        if any(o["id"] == p["id"] for o in self._alc_en_obra()):
            return es("Ese proyecto ya está en obras.")
        return None

    # ------------------------------------------------------------------ lo que ve el juego
    def alcaldia_ok(self, j):
        """Lo que va en la bienvenida (ok["servidor"]["alcaldia"])."""
        return {"alcaldia": self.alc_publico(j)}

    def alc_publico(self, j=None):
        if not self.alc_activa():
            return {"activa": False}
        st, ahora = self._alc(), float(self.ahora())
        a, e = st["alcalde"], st["eleccion"]
        out = {"activa": True, "reglas": self._alc_reglas(), "suspendida": bool(st["suspendida"]), "presupuesto": int(st["presupuesto"]),
               "impuesto": int(st["impuesto"]), "gastado_hoy": self._alc_gastado_hoy(), "alcalde": None, "eleccion": None,
               "bonos": [dict(b, quedan=max(0, int(b["hasta"] - ahora))) for b in st["bonos"]],
               "obras": [{k: o.get(k) for k in ("n", "id", "nombre", "coste", "estado", "res")} for o in st["obras"][-10:]]}
        for o, x in zip(out["obras"], st["obras"][-10:]):
            o["quedan"] = max(0, int(x["fin"] - ahora)) if x["estado"] == "obra" else 0
        if a is not None:
            out["alcalde"] = {"nombre": a["nombre"], "como": a["como"], "quedan": max(0, int(a["hasta"] - ahora)), "tu": j is not None and self._alc_es_alcalde(j)}
        if e is not None:
            yo = str(j.cuenta) if j is not None and j.cuenta is not None else None
            out["eleccion"] = {"quedan": max(0, int(e["cierra"] - ahora)), "candidatos": [{"k": c["k"], "nombre": c["nombre"]} for c in e["cand"]],
                               "votado": yo in e["votos"], "candidato": any(str(c["cuenta"]) == yo for c in e["cand"])}
        if j is not None:
            out["puedes"] = self._alc_cuenta_ok(j.cuenta) or ""
            tu = out["alcalde"] is not None and out["alcalde"]["tu"]
            out["proyectos"] = [dict(p, motivo=(self._alc_motivo_proyecto(p) or "") if tu else "") for p in self.alc_proyectos()]
        return out

    def _alc_estado_a(self, j):
        self._enviar(j, {"t": "alcaldia", "que": "estado", "e": self.alc_publico(j)})

    def _alc_a_todos(self):
        for o in list(self.jugadores.values()):
            if o.dentro and not o.bot and "alcaldia" in o.sabe:
                self._alc_estado_a(o)

    def _alc_noticia(self, texto, nivel=1):
        """Lo que pasa en el ayuntamiento, para todos los que están dentro. Un juego que no sabe de la alcaldía en línea lo oye
        como un aviso si es importante; el que sabe, según su opción de las noticias del ayuntamiento."""
        for o in list(self.jugadores.values()):
            if not o.dentro or o.bot:
                continue
            if "alcaldia" in o.sabe:
                self._enviar(o, {"t": "alcaldia", "que": "noticia", "texto": texto, "nivel": nivel})
            elif nivel == 1:
                self._aviso(o, texto, "notificacion")
        self.log(tr("Alcaldía: %s") % texto)

    # ------------------------------------------------------------------ los mensajes del juego
    def _m_alcaldia(self, j, m):
        if j.cuenta is None or j.bot:
            return
        que = m.get("que")

        def no(texto):
            self._enviar(j, {"t": "alcaldia", "que": "hecho", "ok": False, "texto": texto})
        if que == "ver" or not self.alc_activa():
            return self._alc_estado_a(j)
        st = self._alc()
        if st["suspendida"]:
            return no(es("La alcaldía de este servidor está suspendida por quien lo administra."))
        f = {"presentarse": self._alc_presentarse, "votar": self._alc_votar, "impuesto": self._alc_impuesto, "proyecto": self._alc_empezar,
             "dimitir": self._alc_dimitir}.get(que)
        if f is None:
            return
        texto = f(j, m)
        if texto:
            return no(texto)
        self._alc_guardar()
        self._alc_a_todos()

    def _alc_hecho(self, j, texto):
        self._enviar(j, {"t": "alcaldia", "que": "hecho", "ok": True, "texto": texto})

    def _alc_presentarse(self, j, m):
        e = self._alc()["eleccion"]
        if e is None:
            return es("Ahora no hay elecciones convocadas.")
        motivo = self._alc_cuenta_ok(j.cuenta)
        if motivo:
            return motivo
        if any(c["cuenta"] == j.cuenta for c in e["cand"]):
            return es("Ya te has presentado.")
        a = self._alc()["alcalde"]
        if a is not None and a["cuenta"] == j.cuenta and not _si(self.cfg["alcaldia_reeleccion"]):
            return es("En este servidor no se puede repetir mandato.")
        if len(e["cand"]) >= 20:
            return es("Ya hay demasiados candidatos.")
        self._alc()["k"] += 1
        e["cand"].append({"k": self._alc()["k"], "cuenta": j.cuenta, "nombre": j.nombre, "t": float(self.ahora())})
        self._alc_libro(j.nombre, "candidatura", 0)
        self._alc_hecho(j, es("Te presentas a las elecciones a la alcaldía."))
        self._alc_noticia(es("%s se presenta a las elecciones a la alcaldía.") % j.nombre, 2)

    def _alc_votar(self, j, m):
        e = self._alc()["eleccion"]
        if e is None:
            return es("Ahora no hay elecciones convocadas.")
        motivo = self._alc_cuenta_ok(j.cuenta)
        if motivo:
            return motivo
        if str(j.cuenta) in e["votos"]:
            return es("Ya has votado en estas elecciones.")
        c = next((c for c in e["cand"] if c["k"] == _entero(m.get("k"), -1)), None)
        if c is None:
            return es("Esa candidatura no existe.")
        e["votos"][str(j.cuenta)] = c["k"]
        self._alc_hecho(j, es("Tu voto, para %s, ya está en la urna. El recuento será al cerrar las elecciones.") % c["nombre"])

    def _alc_impuesto(self, j, m):
        if not self._alc_es_alcalde(j):
            return es("Solo quien gobierna la ciudad propone el impuesto.")
        st, r = self._alc(), self._alc_reglas()
        v = _entero(m.get("v"), -1)
        if not r["impuesto_min"] <= v <= r["impuesto_max"]:
            return es("En este servidor el impuesto va del %d al %d por ciento.") % (r["impuesto_min"], r["impuesto_max"])
        espera = st["t_impuesto"] + IMPUESTO_ESPERA - float(self.ahora())
        if espera > 0:
            return es("El impuesto se cambió hace poco. Prueba dentro de %d minutos.") % (int(espera // 60) + 1)
        if v == st["impuesto"]:
            return es("El impuesto ya está en el %d por ciento.") % v
        antes = st["impuesto"]
        st["impuesto"], st["t_impuesto"] = v, float(self.ahora())
        self._alc_libro(j.nombre, "impuesto", 0, detalle="%d -> %d" % (antes, v))
        self._alc_hecho(j, es("El impuesto queda en el %d por ciento.") % v)
        self._alc_noticia(es("El ayuntamiento cambia el impuesto de las nóminas: del %d al %d por ciento.") % (antes, v), 2)

    def _alc_empezar(self, j, m):
        """Un proyecto que propone quien gobierna: se comprueba, se paga una sola vez (con su referencia) y empiezan las obras."""
        if not self._alc_es_alcalde(j):
            return es("Solo quien gobierna la ciudad propone proyectos.")
        ref = "%d:%s" % (j.cuenta, str(m.get("ref", ""))[:40])
        if m.get("ref") and self.alm.db.execute("SELECT 1 FROM alcaldia_libro WHERE ref=?", (ref,)).fetchone() is not None:
            return es("Ese proyecto ya está pagado.")                 # la misma petición otra vez: no se paga dos veces
        p = self._alc_proyecto(str(m.get("id", "")))
        if p is None:
            return es("Ese proyecto no está en la lista de este servidor.")
        motivo = self._alc_motivo_proyecto(p)
        if motivo:
            return motivo
        st, ahora = self._alc(), float(self.ahora())
        st["presupuesto"] -= p["coste"]
        hoy = int(ahora // DIA)
        st["gasto"] = {"dia": hoy, "n": self._alc_gastado_hoy() + p["coste"]}
        st["n"] += 1
        st["obras"].append({"n": st["n"], "id": p["id"], "nombre": p["nombre"], "coste": p["coste"], "estado": "obra", "inicio": ahora,
                            "fin": ahora + 3600.0 * p["horas"], "por": j.nombre, "res": ""})
        del st["obras"][:-OBRAS_GUARDADAS]
        self._alc_libro(j.nombre, "proyecto", -p["coste"], ref=ref if m.get("ref") else "", detalle="%d %s" % (st["n"], p["id"]))
        self._alc_hecho(j, es("Empiezan las obras de %s: %d euros del presupuesto. Acabarán dentro de %d horas.") % (p["nombre"], p["coste"], p["horas"]))
        self._alc_noticia(es("El ayuntamiento empieza las obras de %s.") % p["nombre"], 2)

    def _alc_dimitir(self, j, m):
        if not self._alc_es_alcalde(j):
            return es("No gobiernas la ciudad.")
        self._alc()["alcalde"] = None
        self._alc_libro(j.nombre, "dimision", 0)
        self._alc_hecho(j, es("Dejas la alcaldía."))
        self._alc_noticia(es("%s deja la alcaldía. La ciudad se queda sin alcalde ni alcaldesa.") % j.nombre)

    # ------------------------------------------------------------------ las nóminas: el impuesto y los planes de empleo
    def alcaldia_nomina(self, j, paga):
        """La nómina que paga el servidor, con lo que suben los planes de empleo y el impuesto que se queda el ayuntamiento."""
        if paga <= 0 or not self.alc_activa():
            return paga
        st = self._alc()
        pct = sum(int(b.get("nominas_pct", 0)) for b in st["bonos"])
        bruto = max(0, min(int(paga * (100 + pct) / 100.0), max(paga, int(self.cfg.get("nomina_max", paga)))))      # el tope de la nómina, también aquí
        retiene = int(bruto * int(st["impuesto"]) / 100.0)
        if retiene > 0:
            st["presupuesto"] = min(int(self.cfg["alcaldia_presupuesto_max"]), st["presupuesto"] + retiene)
            self._alc_libro(j.nombre, "impuesto", retiene, detalle="nomina")
            self._alc_guardar()
        return bruto - retiene

    # ------------------------------------------------------------------ cada minuto
    def alcaldia_paso(self):
        if not self.alc_activa():
            return
        st, ahora, cambia = self._alc(), float(self.ahora()), False
        dias = int((ahora - st["t_ingreso"]) // DIA)
        if dias > 0:
            st["t_ingreso"] += dias * DIA
            n = int(self.cfg["alcaldia_ingreso_dia"]) * min(dias, DIAS_INGRESO_MAX)
            n = max(0, min(n, int(self.cfg["alcaldia_presupuesto_max"]) - st["presupuesto"]))
            if n:
                st["presupuesto"] += n
                self._alc_libro(tr("servidor"), "ingreso", n)
            cambia = True
        if st["suspendida"]:
            if cambia:
                self._alc_guardar()
            return
        a = st["alcalde"]
        if a is not None and ahora >= a["hasta"]:
            st["alcalde"] = None
            self._alc_libro(a["nombre"], "fin_mandato", 0)
            self._alc_noticia(es("Se acaba el mandato de %s en la alcaldía.") % a["nombre"])
            cambia = True
        e = st["eleccion"]
        if e is not None and ahora >= e["cierra"]:
            self._alc_recuento()
            cambia = True
        elif e is None and st["alcalde"] is None and str(self.cfg["alcaldia_metodo"]) == "elecciones":
            self._alc_convocar()
            cambia = True
        for o in self._alc_en_obra():
            if ahora >= o["fin"]:
                self._alc_acabar(o)
                cambia = True
        vivos = [b for b in st["bonos"] if b["hasta"] > ahora]
        if len(vivos) != len(st["bonos"]):
            for b in st["bonos"]:
                if b not in vivos:
                    self._alc_noticia(es("Se acaba el efecto de %s.") % b["nombre"], 2)
            st["bonos"] = vivos
            cambia = True
        if cambia:
            self._alc_guardar()
            self._alc_a_todos()

    def _alc_convocar(self):
        ahora = float(self.ahora())
        horas = int(self.cfg["alcaldia_eleccion_horas"])
        self._alc()["eleccion"] = {"abre": ahora, "cierra": ahora + 3600.0 * horas, "cand": [], "votos": {}}
        self._alc_libro(tr("servidor"), "elecciones", 0)
        self._alc_noticia(es("Hay elecciones a la alcaldía: quien quiera puede presentarse, en el ayuntamiento o desde el móvil. Se vota durante %d horas.") % horas)

    def _alc_recuento(self):
        """Cierra las elecciones: gana quien más votos tiene; si empatan, quien se presentó antes. Sin candidatos, no hay alcalde."""
        st = self._alc()
        e, st["eleccion"] = st["eleccion"], None
        votos = {}
        for k in e["votos"].values():
            votos[k] = votos.get(k, 0) + 1
        if not e["cand"]:
            self._alc_libro(tr("servidor"), "recuento", 0, detalle=es("sin candidatos"))
            return self._alc_noticia(es("Se cierran las elecciones a la alcaldía sin candidatos."))
        gana = sorted(e["cand"], key=lambda c: (-votos.get(c["k"], 0), c["t"]))[0]
        self._alc_poner(gana["cuenta"], gana["nombre"], "eleccion")
        self._alc_libro(tr("servidor"), "recuento", 0, detalle="%s %d/%d" % (gana["nombre"], votos.get(gana["k"], 0), len(e["votos"])))
        self._alc_noticia(es("%s gana las elecciones a la alcaldía con %d votos de %d. Gobierna %d días.") % (
            gana["nombre"], votos.get(gana["k"], 0), len(e["votos"]), int(self.cfg["alcaldia_mandato_dias"])))

    def _alc_poner(self, cuenta, nombre, como):
        ahora = float(self.ahora())
        self._alc()["alcalde"] = {"cuenta": cuenta, "nombre": nombre, "como": como, "desde": ahora, "hasta": ahora + DIA * int(self.cfg["alcaldia_mandato_dias"])}

    def _alc_acabar(self, o):
        """Un proyecto que acaba: bien, da su efecto; mal, se devuelve una parte de lo gastado."""
        st = self._alc()
        p = self._alc_proyecto(o["id"]) or {"exito_pct": 0, "devuelve_pct": 0, "dias_efecto": 1, "mapa": "", "efecto": {"tarifas": {}, "nominas_pct": 0}}
        if self.rng.random() * 100 < p["exito_pct"]:
            o["estado"], o["res"] = "hecho", "bien"
            st["bonos"].append({"n": o["n"], "id": o["id"], "nombre": o["nombre"], "mapa": p["mapa"], "tarifas": dict(p["efecto"]["tarifas"]),
                                "nominas_pct": int(p["efecto"]["nominas_pct"]), "hasta": float(self.ahora()) + DIA * p["dias_efecto"]})
            self._alc_libro(tr("servidor"), "acaba_bien", 0, detalle="%d %s" % (o["n"], o["id"]))
            self._alc_noticia(es("Acaban bien las obras de %s: se nota en la ciudad durante %d días.") % (o["nombre"], p["dias_efecto"]))
        else:
            o["estado"], o["res"] = "fallido", "mal"
            vuelve = min(int(o["coste"] * p["devuelve_pct"] / 100.0), max(0, int(self.cfg["alcaldia_presupuesto_max"]) - st["presupuesto"]))
            st["presupuesto"] += vuelve
            self._alc_libro(tr("servidor"), "acaba_mal", vuelve, detalle="%d %s" % (o["n"], o["id"]))
            self._alc_noticia(es("Las obras de %s salen mal y se quedan a medias. Vuelven a las arcas %d euros.") % (o["nombre"], vuelve))

    # ------------------------------------------------------------------ la orden de administración
    def orden_alcaldia(self, resto, quien="consola"):
        partes = resto.split()
        sub = SUBORDENES_EN.get(partes[0].lower(), partes[0].lower()) if partes else ""
        args = partes[1:]
        if sub == "registro":
            n = _entero(args[0], 10) if args else 10
            filas = self.alc_libro(n)
            if not filas:
                return tr("El libro de la alcaldía está vacío.")
            return "; ".join("%s, %s, %s, %+d, %s %d%s" % (time.strftime("%Y-%m-%d %H:%M", time.localtime(f["momento"])), f["quien"], f["que"], f["euros"],
                                                          tr("quedan"), f["saldo"], (", " + f["detalle"]) if f["detalle"] else "") for f in filas) + "."
        if not self.alc_activa():
            return tr("La alcaldía en línea está apagada: en este servidor solo se juega sin conexión. Se enciende con la opción alcaldia.")
        if sub == "proyectos" or sub == "recargar":
            if sub == "recargar":
                self._alc_lista = None
            return tr("Proyectos de %s: ") % ARCHIVO + "; ".join("%s (%s), %d euros, %d horas, %d%%" % (p["nombre"], p["id"], p["coste"], p["horas"], p["exito_pct"])
                                                             for p in self.alc_proyectos()) + "."
        st = self._alc()
        if not sub:
            return self._alc_estado_txt()
        if sub == "nombrar" and args:
            fila = self.alm.cuenta_por_nombre(" ".join(args))
            if fila is None:
                return tr("No hay nadie con ese nombre.")
            self._alc_poner(fila["id"], fila["nombre"], "nombramiento")
            st["eleccion"] = None
            self._alc_libro(quien, "nombramiento", 0, detalle=fila["nombre"])
            self._alc_noticia(es("Quien administra el servidor nombra a %s para la alcaldía durante %d días.") % (fila["nombre"], int(self.cfg["alcaldia_mandato_dias"])))
            txt = tr("%s gobierna la ciudad.") % fila["nombre"]
        elif sub == "cesar":
            if st["alcalde"] is None:
                return tr("Ahora no hay nadie en la alcaldía.")
            nombre, st["alcalde"] = st["alcalde"]["nombre"], None
            self._alc_libro(quien, "cese", 0, detalle=nombre)
            self._alc_noticia(es("Quien administra el servidor cesa a %s en la alcaldía.") % nombre)
            txt = tr("%s ya no gobierna.") % nombre
        elif sub == "elecciones":
            self._alc_convocar()
            txt = tr("Elecciones convocadas: cierran dentro de %d horas.") % int(self.cfg["alcaldia_eleccion_horas"])
        elif sub == "vetar" and args:
            txt = self._alc_vetar(_entero(args[0], -1), quien)
        elif sub in ("suspender", "reanudar"):
            st["suspendida"] = sub == "suspender"
            self._alc_libro(quien, sub, 0)
            self._alc_noticia(es("Quien administra el servidor suspende la alcaldía.") if st["suspendida"] else es("La alcaldía vuelve a funcionar."))
            txt = tr("Alcaldía suspendida: nadie puede presentarse, votar ni proponer nada, y las obras esperan.") if st["suspendida"] else tr("Alcaldía reanudada.")
        elif sub == "ajustar" and args:
            n = _entero(args[0], 0)
            n = max(-st["presupuesto"], min(n, int(self.cfg["alcaldia_presupuesto_max"]) - st["presupuesto"]))
            st["presupuesto"] += n
            self._alc_libro(quien, "ajuste", n)
            txt = tr("Presupuesto: %d euros (%+d).") % (st["presupuesto"], n)
        elif sub == "reiniciar":
            if not args or SUBORDENES_EN.get(args[0].lower(), args[0].lower()) != "confirmar":
                return tr("Esto deja la alcaldía como nueva: sin alcalde, sin elecciones, sin obras ni efectos, y con el presupuesto inicial. El libro de "
                          "cuentas se queda y ningún personaje se toca. Para hacerlo: alcaldia reiniciar confirmar")
            self._alc_st = self._alc_nuevo()
            self._alc_libro(quien, "reinicio", 0)
            self._alc_noticia(es("Quien administra el servidor reinicia la alcaldía."))
            txt = tr("Alcaldía reiniciada.")
        else:
            return tr("Así no. Escribe alcaldia sola, o con nombrar, cesar, elecciones, vetar, suspender, reanudar, ajustar, registro, proyectos, recargar o reiniciar.")
        self._alc_guardar()
        self._alc_a_todos()
        return txt

    def _alc_vetar(self, n, quien):
        st = self._alc()
        o = next((x for x in st["obras"] if x["n"] == n), None)
        if o is None:
            return tr("No hay ningún proyecto con ese número. Los números salen en la orden alcaldia.")
        if o["estado"] == "obra":
            vuelve = min(int(o["coste"]), max(0, int(self.cfg["alcaldia_presupuesto_max"]) - st["presupuesto"]))
            st["presupuesto"] += vuelve
            o["estado"], o["res"] = "vetado", "veto"
            self._alc_libro(quien, "veto", vuelve, detalle="%d %s" % (n, o["id"]))
            self._alc_noticia(es("Quien administra el servidor veta las obras de %s. Vuelven a las arcas %d euros.") % (o["nombre"], vuelve))
            return tr("Proyecto %d vetado: vuelven %d euros al presupuesto.") % (n, vuelve)
        if o["estado"] == "hecho":
            st["bonos"] = [b for b in st["bonos"] if b["n"] != n]
            o["estado"], o["res"] = "anulado", "veto"
            self._alc_libro(quien, "anulado", 0, detalle="%d %s" % (n, o["id"]))
            self._alc_noticia(es("Quien administra el servidor anula el efecto de %s.") % o["nombre"])
            return tr("Proyecto %d anulado: ya no tiene efecto. Lo gastado no vuelve; si hace falta, alcaldia ajustar.") % n
        return tr("Ese proyecto ya acabó (%s): no hay nada que vetar.") % o["estado"]

    def _alc_estado_txt(self):
        st, ahora = self._alc(), float(self.ahora())
        a, e = st["alcalde"], st["eleccion"]
        partes = [tr("Alcaldía en línea encendida, por %s.") % (tr("elecciones") if str(self.cfg["alcaldia_metodo"]) == "elecciones" else tr("nombramiento"))]
        if st["suspendida"]:
            partes.append(tr("Está suspendida."))
        partes.append(tr("Gobierna %s, %s, %d horas más.") % (a["nombre"], a["como"], max(0, int(a["hasta"] - ahora)) // 3600) if a else tr("No gobierna nadie."))
        if e is not None:
            partes.append(tr("Elecciones abiertas, %d horas más; candidatos: %s; %d votos.") % (
                max(0, int(e["cierra"] - ahora)) // 3600, ", ".join(c["nombre"] for c in e["cand"]) or tr("ninguno"), len(e["votos"])))
        partes.append(tr("Presupuesto %d euros, impuesto %d por ciento, gastado hoy %d.") % (st["presupuesto"], st["impuesto"], self._alc_gastado_hoy()))
        obras = ["%d %s (%s)" % (o["n"], o["nombre"], o["estado"]) for o in st["obras"][-8:]]
        partes.append(tr("Proyectos: %s.") % (", ".join(obras) if obras else tr("ninguno")))
        if st["bonos"]:
            partes.append(tr("En efecto: %s.") % ", ".join(b["nombre"] for b in st["bonos"]))
        return " ".join(partes)
