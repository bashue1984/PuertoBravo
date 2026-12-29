"""Retos de la escuela de vuelo y de la de navegación, y carreras aéreas (issue 58, versión 1.8.0).

- Retos: en un aeropuerto o un helipuerto, a pie, la escuela de vuelo te presta un aparato para un reto: aterrizar en una
  pista corta, volar bajo un puente, pasar entre dos torres... En un embarcadero, la escuela de navegación te presta una
  lancha: atracar en un muelle, un eslalon entre boyas. Cada reto es una serie de puntos (con su altura, si es en el
  aire) y un final: pasar por el último, aterrizar o atracar junto a un sitio. La nota es el tiempo, más un castigo por
  cada metro que te quedas lejos del sitio del final; con ella se gana una medalla de oro, de plata o de bronce, y su
  premio la primera vez. Las medallas se ven en el móvil.
- Bajo un puente: el punto tiene una altura máxima. Por debajo, pasas; justo a la altura del tablero, te estrellas;
  por encima, no vale y hay que volver a intentarlo.
- Carreras aéreas: son carreras como las de siempre (vehiculos.json, carreras), con el tipo «aire», una altura para
  cada punto y una inscripción, que incluye el aparato si vas a pie. Se apuntan en los campos de su localidad.

Los números y las frases están en los datos (vida.json: escuelas y retos; las carreras, en vehiculos.json).
"""
from . import acceso_vehiculo
from . import acceso_propietarios
from .i18n import tr
import math

from . import mundo as M
from .ajustes import Ajustes
from . import trucos_juegos
from . import acrobacias
from . import menus_lugares as ml

AJ = Ajustes("escuelas", {
    "cuenta": 3, "penal_metro": 1.0, "penal_forzoso": 60, "golpe_muelle": 4, "puente_grosor": 15, "puente_dano": 40, "parado": 0.6,
}, {
    "frases_empieza": [tr("{nombre}. {desc} ¡Ya!")],
    "frases_punto": [tr("Punto {n} de {total}.")],
    "frases_bajo_puente": [tr("¡Por debajo del puente!")],
    "frases_puente_encima": [tr("Por encima no vale: hay que pasar por debajo, a menos de {alt} metros. Da la vuelta y vuelve a intentarlo.")],
    "frases_puente_choque": [tr("¡Te estrellas contra el tablero del puente!")],
    "frases_bajo": [tr("Demasiado bajo: este punto se pasa por encima de {alt} metros.")],
    "frases_final_aterrizar": [tr("Ahora, a aterrizar lo más cerca que puedas de la marca del GPS.")],
    "frases_final_atracar": [tr("Ahora, a atracar: para la lancha lo más cerca que puedas de la marca del GPS.")],
    "frases_golpe_muelle": [tr("¡Llegas demasiado deprisa y golpeas el muelle!")],
    "frases_nota": [tr("Reto terminado en {tiempo} segundos, a {metros} de la marca. Nota: {nota}.")],
    "frases_fallo": [tr("Reto fallido: {motivo}")],
}, cero=("penal_metro", "penal_forzoso", "puente_dano"))

MEDALLAS = {3: tr("oro"), 2: tr("plata"), 1: tr("bronce")}
RETOS = []


def _f(x, k, serie):
    try:
        return float(x.get(k, serie))
    except (TypeError, ValueError):
        return float(serie)


def _xy(v, serie=(0.0, 0.0)):
    try:
        return float(v[0]), float(v[1])
    except (TypeError, ValueError, IndexError, KeyError):
        return serie


def configurar(datos):
    RETOS.clear()
    for r in datos.get("retos") or []:
        if not isinstance(r, dict) or not r.get("id") or not r.get("vehiculo"):
            continue
        puntos = [{"x": _xy(q.get("xy"))[0], "y": _xy(q.get("xy"))[1], "radio": max(5.0, _f(q, "radio", 25)), "alt_min": _f(q, "alt_min", 0), "alt_max": _f(q, "alt_max", 0),
                   "nombre": str(q.get("nombre") or "")} for q in (r.get("puntos") or []) if isinstance(q, dict)]
        final = str(r.get("final") or "pasar")
        RETOS.append({"id": str(r["id"]), "nombre": str(r.get("nombre") or r["id"]), "escuela": "barco" if r.get("escuela") == "barco" else "vuelo",
                      "mapa": str(r.get("mapa") or "puerto_bravo"), "salida": str(r.get("salida") or ""), "vehiculo": str(r["vehiculo"]), "desc": str(r.get("desc") or ""),
                      "puntos": puntos, "final": final if final in ("pasar", "aterrizar", "atracar") else "pasar",
                      "final_x": _xy(r.get("final_xy"))[0], "final_y": _xy(r.get("final_xy"))[1], "final_radio": max(5.0, _f(r, "final_radio", 40)),
                      "limite": max(10.0, _f(r, "limite", 240)),
                      "notas": [_f(r, "oro", 60), _f(r, "plata", 90), _f(r, "bronce", 130)],
                      "premios": [int(_f(r, "premio_oro", 0)), int(_f(r, "premio_plata", 0)), int(_f(r, "premio_bronce", 0))]})


def medalla_txt(n):
    return MEDALLAS.get(int(n or 0), tr("sin medalla"))


def retos_de(p, l, escuela):
    return [r for r in RETOS if r["escuela"] == escuela and (r["salida"] == l.id or (not r["salida"] and r["mapa"] == l.mapa))]


def motivo_reto(p, r):
    if p.mision or p.trabajo or getattr(p, "reto", None) or p.guerra:
        return tr("Termina antes lo que tienes entre manos.")
    if p.j.estrellas and not acceso_propietarios.permite(p, r.get("salida") or getattr(p, "_local", None)):
        return tr("Con la policía buscándote, la escuela no te presta nada.")
    if r["escuela"] == "vuelo" and not p.vuelo_real():
        return tr("Los retos de vuelo necesitan el vuelo real, que tienes apagado en Opciones, Movimiento y conducción.")
    if r["vehiculo"] not in p.modelos:
        return tr("La escuela no tiene hoy el aparato de este reto.")
    return ""


def menu_retos(p, l, escuela):
    from .menus import Menu, Opcion
    app = p.app

    def empezar(r):
        def f():
            motivo = motivo_reto(p, r)
            if motivo:
                app.son("error")
                app.decir(motivo, True)
                return
            while app.pila and app.pila[-1] is not p:
                app.pila.pop()
            p.empezar_reto(r, l)
        return f

    def texto(r):
        e = p.j.retos.get(r["id"]) or {}
        return tr("{nombre}. Tu mejor medalla: {m}").format(nombre=r["nombre"], m=medalla_txt(e.get("m"))) + (tr(", nota {n}").format(n=int(e["s"])) if e.get("s") else "")

    def ayuda(r):
        o, pl, b = (int(x) for x in r["notas"])
        return (r["desc"] + " " if r["desc"] else "") + tr("Oro con una nota de {o} o menos, plata con {pl} y bronce con {b}. La nota son los segundos, más un castigo por cada metro lejos de la marca. "
                                                           "Premios la primera vez: {po}, {pp} y {pb} euros.").format(o=o, pl=pl, b=b, po=r["premios"][0], pp=r["premios"][1], pb=r["premios"][2])
    ops = [Opcion(lambda r=r: texto(r), empezar(r), ayuda=ayuda(r)) for r in retos_de(p, l, escuela)]
    titulo = tr("Escuela de vuelo: retos con medalla") if escuela == "vuelo" else tr("Escuela de navegación: retos con medalla")
    app.abrir(Menu(app, titulo, ops or [Opcion(tr("Aquí no hay retos"), ayuda=tr("Esta escuela no tiene retos."))],
                   intro=tr("Te prestan el aparato. F1 explica cada reto y lo que da cada medalla") if escuela == "vuelo" else tr("Te prestan la lancha. F1 explica cada reto y lo que da cada medalla")))


def carreras_aire(p, mapa):
    return [c for c in p.datos["carreras"] if c.get("tipo") == "aire" and c.get("mapa", "puerto_bravo") == mapa]


def menu_carreras_aire(p, l):
    from .menus import Menu, Opcion
    app, j = p.app, p.j

    def correr(c):
        def f():
            if p.mision or p.trabajo or getattr(p, "reto", None):
                app.son("error")
                return app.decir(tr("Termina antes lo que tienes entre manos."), True)
            if not p.vuelo_real():
                app.son("error")
                return app.decir(tr("Las carreras aéreas necesitan el vuelo real, que tienes apagado en Opciones, Movimiento y conducción."), True)
            propio = j.veh is not None and j.veh.modelo.get("vuela")
            if not p.pagar(int(c.get("inscripcion", 0) or 0)):
                return
            while app.pila and app.pila[-1] is not p:
                app.pila.pop()
            if not propio:
                acceso_vehiculo.relevar(p)
                modelo = c.get("vehiculo") if c.get("vehiculo") in p.modelos else "avioneta"
                x, y, d = p.mundo.plaza_junto_a(l)
                v = p.crear_vehiculo(modelo, x, y, d, None)
                v.cerrado, v.propio, v.alquilado = False, True, True
                p.j.x, p.j.y = x, y
                p._subir(v, False, callar=True)
                p.vuelo_prep(v)
            p.empezar_carrera(c)
            if p.trabajo and p.trabajo.get("def") is c:
                p.trabajo["tr_coste_practica"] = int(c.get("inscripcion", 0) or 0)
            p.decir(tr("Despega y pasa por cada punto a la altura que pide: el GPS te lleva y te dice la altura."))
        return f
    ops = [Opcion(tr('{nombre}: premio de {premio} euros, {tiempo} segundos, inscripción {ins}').format(nombre=c['nombre'], premio=c['premio'], tiempo=c['tiempo'], ins=int(c.get('inscripcion', 0) or 0))
                  + (tr(", ya ganada") if c["id"] in j.stats["carreras"] else ""), correr(c),
                  ayuda=tr("Contra el reloj, por puntos de control en el aire. Si vas a pie, la inscripción incluye el aparato, que te queda alquilado. La primera vez que la ganas cobras el premio entero; las siguientes, un tercio."))
           for c in carreras_aire(p, l.mapa)]
    app.abrir(Menu(app, tr("Carreras aéreas"), ops or [Opcion(tr("Hoy no hay carreras aéreas"), ayuda=tr("En esta localidad no se corre ninguna carrera aérea."))]))


def opciones_campo(p, l):
    """Lo que se añade al menú de un aeropuerto o un helipuerto: la escuela de vuelo, las carreras aéreas y el paracaídas."""
    from .menus import Opcion
    j = p.j
    ops = []
    if retos_de(p, l, "vuelo") and (not j.veh or p.truco_en_vehiculo_al_sitio()):
        ops.append(Opcion(lambda: tr("Escuela de vuelo: retos con medalla. Llevas {n} de oro").format(n=sum(1 for r in RETOS if (j.retos.get(r["id"]) or {}).get("m") == 3)),
                          lambda: menu_retos(p, l, "vuelo"), ayuda=tr("Retos como los de una escuela: aterrizar en una pista corta, volar bajo un puente... Te prestan el aparato.")))
    if carreras_aire(p, l.mapa):
        ops.append(Opcion(tr("Carreras aéreas"), lambda: menu_carreras_aire(p, l), ayuda=tr("Carreras contra el reloj por puntos de control en el aire, con premio.")))
    if not j.veh or p.truco_en_vehiculo_al_sitio():
        def comprar():
            if p.pagar(acrobacias.AJP.entero("precio")):
                j.paracaidas += 1
                p.son("recoger", cat="interfaz")
                p.app.decir(tr("Paracaídas comprado. Llevas {n}.").format(n=j.paracaidas), True)
        ops.append(Opcion(lambda: tr("Comprar un paracaídas: {precio} euros. Llevas {n}").format(precio=acrobacias.AJP.entero("precio"), n=j.paracaidas), comprar,
                          ayuda=tr("Para saltar desde un helicóptero o una avioneta en vuelo, con Mayúsculas S, o desde lo alto de los sitios de salto, con Intro. Cada salto gasta uno.")))
    return ops


def opciones_embarcadero(p, l):
    from .menus import Opcion
    if not retos_de(p, l, "barco"):
        return []
    return [Opcion(tr("Escuela de navegación: retos con medalla"), lambda: menu_retos(p, l, "barco"),
                   ayuda=tr("Retos como los de una escuela: atracar en un muelle, un eslalon entre boyas... Te prestan la lancha."))]


class Escuelas:
    """Mixin de Partida."""

    def escuelas_iniciar(self):
        self.reto = None

    def empezar_reto(self, r, l):
        if r["escuela"] == "barco":
            ml._zarpar(self, l, r["vehiculo"], nombre=tr("Lancha de la escuela"))
        else:
            acceso_vehiculo.relevar(self)
            x, y, d = self.mundo.plaza_junto_a(l)
            v = self.crear_vehiculo(r["vehiculo"], x, y, d, None, tr("Aparato de la escuela"))
            v.cerrado, v.propio, v.alquilado = False, True, True
            self.j.x, self.j.y = x, y
            self._subir(v, False, callar=True)
            self.vuelo_prep(v)
        v = self.j.veh
        self.reto = {"def": r, "i": 0, "t": 0.0, "cuenta": AJ("cuenta"), "veh": v, "avisos": set(), "golpe": False, "parado": 0.0}
        self.son("reloj", cat="interfaz")
        self.decir(tr("{nombre}. Preparad[o|a].").format(nombre=r["nombre"]), True)

    def _reto_gps(self):
        rt = self.reto
        r = rt["def"]
        if rt["i"] < len(r["puntos"]):
            q = r["puntos"][rt["i"]]
            nombre = q["nombre"] or tr("punto {n} de {t}").format(n=rt["i"] + 1, t=len(r["puntos"]))
            self.fijar_gps(q["x"], q["y"], nombre, auto=True, radio=q["radio"], callar=True)
            extra = ""
            if q["alt_max"]:
                extra = " " + tr("Pásalo por debajo de {alt} metros.").format(alt=int(q["alt_max"]))
            elif q["alt_min"]:
                extra = " " + tr("Pásalo por encima de {alt} metros.").format(alt=int(q["alt_min"]))
            self.decir(nombre + "." + extra)
        elif r["final"] != "pasar":
            self.fijar_gps(r["final_x"], r["final_y"], tr("la marca del reto"), auto=True, radio=4, callar=True)
            self.decir(AJ.frase("frases_final_aterrizar" if r["final"] == "aterrizar" else "frases_final_atracar"))

    def _reto_fallar(self, motivo):
        practica = trucos_juegos.resultado(self, "reto_" + self.reto["def"]["id"], False) if self.reto else ""
        self.reto = None
        self.quitar_gps_auto()
        self.app.son("mision_fallo")
        self.decir(practica or AJ.frase("frases_fallo", motivo=motivo))

    def actualizar_reto(self, dt):
        rt = self.reto
        if rt is None:
            return
        r = rt["def"]
        v = rt["veh"]
        if rt["cuenta"] > 0:
            antes = rt["cuenta"]
            rt["cuenta"] -= dt
            if int(antes) != int(max(0.0, rt["cuenta"])) and rt["cuenta"] > 0:
                self.son("reloj", cat="interfaz")
            if rt["cuenta"] <= 0:
                self.son("claxon" if r["escuela"] == "barco" else "tono_altitud", cat="interfaz", vol=0.6)
                self.decir(AJ.frase("frases_empieza", nombre=r["nombre"], desc=r["desc"]), True)
                self._reto_gps()
            return
        if v is None or v.muerto or v.ardiendo >= 0:
            return self._reto_fallar(tr("el aparato ha quedado destrozado."))
        if self.j.veh is not v:
            return self._reto_fallar(tr("has dejado el aparato de la escuela."))
        rt["t"] += dt
        if rt["t"] > r["limite"]:
            return self._reto_fallar(tr("se te ha acabado el tiempo."))
        alt = float(getattr(v, "alt", 0.0)) if r["escuela"] == "vuelo" else 0.0
        if rt["i"] < len(r["puntos"]):
            q = r["puntos"][rt["i"]]
            dentro = math.hypot(q["x"] - v.x, q["y"] - v.y) <= q["radio"]
            clave = rt["i"]
            if not dentro:
                rt["avisos"].discard(clave)
                return
            if clave in rt["avisos"]:
                return
            if q["alt_max"] and alt > q["alt_max"]:
                rt["avisos"].add(clave)
                if alt <= q["alt_max"] + AJ("puente_grosor"):
                    self.son("choque", vol=0.9)
                    self.danar_vehiculo(v, v.salud_max * AJ("puente_dano") / 100.0)
                    return self._reto_fallar(AJ.frase("frases_puente_choque"))
                return self.decir(AJ.frase("frases_puente_encima", alt=int(q["alt_max"])))
            if q["alt_min"] and alt < q["alt_min"]:
                rt["avisos"].add(clave)
                return self.decir(AJ.frase("frases_bajo", alt=int(q["alt_min"])))
            rt["i"] += 1
            if q["alt_max"]:
                self.son("puente_eco", vol=0.9)
                self.decir(AJ.frase("frases_bajo_puente"))
            else:
                self.son("llegada", cat="interfaz")
            if rt["i"] >= len(r["puntos"]) and r["final"] == "pasar":
                return self._reto_terminar(0.0)
            self._reto_gps()
            return
        if r["final"] == "atracar":
            d = math.hypot(r["final_x"] - v.x, r["final_y"] - v.y)
            if d <= 8 and abs(v.vel) > AJ("golpe_muelle") and not rt["golpe"]:
                rt["golpe"] = True
                self.son("choque", vol=0.8)
                self.danar_vehiculo(v, abs(v.vel) * 2.0)
                v.vel = 0.0
                self.decir(AJ.frase("frases_golpe_muelle"))
            if d <= r["final_radio"] and abs(v.vel) <= AJ("parado"):
                rt["parado"] += dt
                if rt["parado"] >= 1.0:
                    self._reto_terminar(d, castigo=AJ("penal_forzoso") if rt["golpe"] else 0.0)
            else:
                rt["parado"] = 0.0

    def reto_al_posarse(self, v, forzoso=False):
        """El aparato toca tierra (vuelo.py): si el reto acaba aterrizando, se mide dónde."""
        rt = self.reto
        if rt is None or rt["veh"] is not v or rt["cuenta"] > 0:
            return
        r = rt["def"]
        if r["final"] != "aterrizar" or rt["i"] < len(r["puntos"]):
            return self._reto_fallar(tr("has aterrizado antes de terminar el recorrido."))
        d = math.hypot(r["final_x"] - v.x, r["final_y"] - v.y)
        if d > r["final_radio"] * 3:
            return self._reto_fallar(tr("has aterrizado lejos de la marca."))
        self._reto_terminar(d, castigo=AJ("penal_forzoso") if forzoso else 0.0)

    def _reto_terminar(self, metros, castigo=0.0):
        rt = self.reto
        r = rt["def"]
        j = self.j
        self.reto = None
        self.quitar_gps_auto()
        nota = rt["t"] + metros * AJ("penal_metro") + castigo
        medalla = 3 if nota <= r["notas"][0] else 2 if nota <= r["notas"][1] else 1 if nota <= r["notas"][2] else 0
        practica = trucos_juegos.resultado(self, "reto_" + r["id"], bool(medalla))
        if practica:
            self.decir(practica)
            return
        self.decir(AJ.frase("frases_nota", tiempo=int(rt["t"]), metros=M.metros(metros), nota=int(nota)))
        antes = j.retos.get(r["id"]) or {}
        mejor = int(antes.get("m", 0) or 0)
        nueva = dict(antes)
        if not antes.get("s") or nota < float(antes["s"]):
            nueva["s"] = round(nota, 1)
        if medalla:
            self.son("medalla", vol=0.8, tono={3: 1.25, 2: 1.0, 1: 0.8}[medalla])
            self.decir(tr("¡Medalla de {m}!").format(m=medalla_txt(medalla)))
        else:
            self.app.son("mision_fallo")
            self.decir(tr("Sin medalla esta vez: para el bronce hace falta una nota de {b} o menos.").format(b=int(r["notas"][2])))
        if medalla > mejor:
            nueva["m"] = medalla
            premio = sum(r["premios"][3 - m] for m in range(mejor + 1, medalla + 1))
            if premio > 0:
                if self.en_servidor:
                    self.decir(tr("En un servidor en línea la medalla cuenta, pero sin premio: el dinero lo lleva el servidor."))
                else:
                    self.dar_dinero(premio, tr("Premio de la escuela"))
        j.retos[r["id"]] = nueva
        j.stats["retos"] = j.stats.get("retos", 0) + 1

    def medallas_txt(self):
        n = {k: sum(1 for r in RETOS if (self.j.retos.get(r["id"]) or {}).get("m") == k) for k in (3, 2, 1)}
        return tr("Medallas de las escuelas: {o} de oro, {p} de plata y {b} de bronce, de {t} retos").format(o=n[3], p=n[2], b=n[1], t=len(RETOS))

    # ------------------------------------------------------------------ carreras aéreas
    def carrera_altura_ok(self, t):
        """En una carrera aérea, ¿vas a la altura que pide este punto? Si no, lo dice una vez por punto."""
        c = t["def"]
        alturas = c.get("alturas") or []
        k = t["idx"] - 1
        if c.get("tipo") != "aire" or k < 0 or k >= len(alturas):
            return True
        try:
            lo, hi = float(alturas[k][0]), float(alturas[k][1])
        except (TypeError, ValueError, IndexError):
            return True
        alt = self.vuelo_alt()
        if (lo and alt < lo) or (hi and alt > hi):
            if t.get("aviso_alt") != t["idx"]:
                t["aviso_alt"] = t["idx"]
                self.decir(tr("Altura equivocada: este punto se pasa entre {lo} y {hi} metros; vas a {alt}.").format(lo=int(lo), hi=int(hi) if hi else tr("lo que quieras"), alt=int(alt)))
            return False
        return True

    def carrera_altura_txt(self, t):
        c = t["def"]
        alturas = c.get("alturas") or []
        k = t["idx"] - 1
        if c.get("tipo") != "aire" or k < 0 or k >= len(alturas):
            return ""
        try:
            lo, hi = int(alturas[k][0]), int(alturas[k][1])
        except (TypeError, ValueError, IndexError):
            return ""
        if lo and hi:
            return tr(", entre {lo} y {hi} metros").format(lo=lo, hi=hi)
        return tr(", por encima de {lo} metros").format(lo=lo) if lo else tr(", por debajo de {hi} metros").format(hi=hi) if hi else ""
