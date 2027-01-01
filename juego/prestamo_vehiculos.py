"""Prestar vehículos a tu banda (1.8.3, lo que pidieron en el foro). Opcional: Opciones, La calle, «Prestar vehículos a tu
banda», con sus subopciones (el riesgo y si uno poco leal puede quedarse con todo).

Desde el móvil, en Territorios, Tu banda, «Prestar un vehículo»: eliges a uno de los tuyos, un vehículo tuyo que esté
guardado (un coche o una moto de tu garaje, un barco amarrado o una aeronave de tu hangar) y otra localidad. Se lleva
mercancía de los armarios de tus casas para venderla allí, donde se paga mejor que en la calle de aquí, según la
localidad y el vehículo (en barco o por el aire cabe más y se gana más, y a una isla solo se llega así). Vuelve al día
siguiente, a medianoche, con el dinero, menos su parte. Por el camino puede pasar de todo: un control policial (se
quedan la mercancía y el vehículo, y a él lo detienen), un accidente (el vehículo vuelve dañado, y algo de mercancía
se pierde) o que alguien poco leal se quede con todo y desaparezca con tu vehículo.

Necesita el contenido para adultos (la mercancía es la de tus armarios) y no hay nada de esto en un servidor. Igual
para protagonistas hombres y mujeres. Los números, las frases, las clases de vehículo y lo que paga cada localidad están
en data/datos/foro_banda.json (prestamo_vehiculos, clases_prestamo y localidades_prestamo), que un mod puede cambiar.
"""
from . import pacifismo
from . import contenido, nucleo_banda as NB
from .i18n import tr
from . import nucleo_lealtad as NL
import random

from .ajustes import Ajustes

AJ = Ajustes("prestamo_vehiculos", {
    "dias": 1, "comision_pct": 25, "control_pct": 7, "accidente_pct": 6, "fuga_lealtad": 35, "fuga_pct": 35,
    "dano_min": 15, "dano_max": 45, "perdida_accidente_pct": 25, "lealtad_bien": 2, "merito": 2, "riesgo_bajo_pct": 50, "riesgo_alto_pct": 170,
    "ganancia_minima_pct": 100,
}, {
    "frases_sale": [tr("{n} coge las llaves de {veh}, carga {u} unidades y sale hacia {destino}. Vuelve mañana a medianoche."),
                    tr("{n} arranca {veh} con {u} unidades bien escondidas. Rumbo a {destino}; mañana a medianoche estará de vuelta.")],
    "frases_vuelve": [tr("{n} vuelve de {destino} con {veh}: ha vendido {u} unidades y te da {euros} euros, ya sin su parte."),
                      tr("Ya está aquí {n}. En {destino} se ha vendido todo: {euros} euros para ti, y {veh} de vuelta en su sitio.")],
    "frases_sisa": [tr("Las cuentas de {n} no cuadran del todo: falta algo, pero no dice nada."), tr("{n} te da menos de lo que debería. Se ha quedado con una parte.")],
    "frases_control": [tr("Control de la policía camino de {destino}: a {n} le han encontrado la mercancía. Se quedan {veh} y a {n} se lo llevan detenido."),
                       tr("{n} no ha pasado el control de {destino}: mercancía y {veh} incautados, y {n} detenido.")],
    "frases_accidente": [tr("{n} ha tenido un accidente con {veh} camino de {destino}. Ha salvado parte de la mercancía, pero el vehículo vuelve tocado."),
                         tr("Un golpe en la carretera: {veh} vuelve con abolladuras y {n} ha perdido algo de mercancía por el camino.")],
    "frases_fuga": [tr("{n} no ha vuelto de {destino}. Ni contesta ni volverá: se ha quedado con la mercancía, con el dinero y con {veh}."),
                    tr("De {n} nunca más se supo: desapareció en {destino} con {veh} y todo lo que llevaba.")],
    "frases_sin_sitio": [tr("{veh} no tiene dónde guardarse: {n} lo deja en el desguace y te da {euros} euros por él.")],
}, cero=("control_pct", "accidente_pct", "fuga_lealtad", "fuga_pct", "dano_min", "dano_max", "perdida_accidente_pct", "lealtad_bien", "merito", "comision_pct"))

# Las clases de vehículo (los datos: clases_prestamo): cuánto cabe, cuánto más se gana, y cuánto pesan el control y el accidente.
_CLASES_SERIE = [
    {"id": "tierra", "nombre": tr("por carretera"), "carga": 40, "ganancia_pct": 100, "control_pct": 100, "accidente_pct": 100},
    {"id": "barco", "nombre": tr("por mar"), "carga": 70, "ganancia_pct": 112, "control_pct": 70, "accidente_pct": 110},
    {"id": "aire", "nombre": tr("por el aire"), "carga": 30, "ganancia_pct": 125, "control_pct": 45, "accidente_pct": 140},
]
# Lo que paga cada localidad (los datos: localidades_prestamo). «solo»: las clases que pueden llegar (a una isla, por mar o aire).
_LOCALIDADES_SERIE = [
    {"mapa": "puerto_bravo", "ganancia_pct": 125, "control_pct": 120},
    {"mapa": "san_lucero", "ganancia_pct": 135, "control_pct": 110},
    {"mapa": "monteferro", "ganancia_pct": 150, "control_pct": 130},
    {"mapa": "cala_brava", "ganancia_pct": 130, "control_pct": 70},
    {"mapa": "villaseca", "ganancia_pct": 135, "control_pct": 60},
    {"mapa": "fuentefria", "ganancia_pct": 140, "control_pct": 55},
    {"mapa": "isla_tortuga", "ganancia_pct": 175, "control_pct": 45, "solo": ["barco", "aire"]},
]
CLASES = []
LOCALIDADES = []


def _f(d, k, serie):
    try:
        return max(0.0, float(d.get(k, serie)))
    except (TypeError, ValueError):
        return float(serie)


def configurar(datos):
    CLASES.clear()
    for d in datos.get("clases_prestamo") or _CLASES_SERIE:
        if isinstance(d, dict) and d.get("id") in ("tierra", "barco", "aire"):
            serie = next(x for x in _CLASES_SERIE if x["id"] == d["id"])
            CLASES.append({"id": d["id"], "nombre": str(d.get("nombre") or serie["nombre"]),
                           **{k: _f(d, k, serie[k]) for k in ("carga", "ganancia_pct", "control_pct", "accidente_pct")}})
    for serie in _CLASES_SERIE:
        if not any(c["id"] == serie["id"] for c in CLASES):
            CLASES.append(dict(serie))
    LOCALIDADES.clear()
    for d in datos.get("localidades_prestamo") or _LOCALIDADES_SERIE:
        if isinstance(d, dict) and d.get("mapa"):
            LOCALIDADES.append({"mapa": str(d["mapa"]), "ganancia_pct": _f(d, "ganancia_pct", 130), "control_pct": _f(d, "control_pct", 100),
                                "solo": [str(x) for x in d.get("solo") or [] if str(x) in ("tierra", "barco", "aire")]})


configurar({})


def clase(ident):
    return next((c for c in CLASES if c["id"] == ident), CLASES[0])


def activo(p):
    return bool(p.cfg["prestar_vehiculos"]) and contenido.permite(p, "prestamo_vehiculos")


class PrestamoVehiculos:
    """Mixin de Partida (por medio de foro_banda.ForoBanda)."""

    def pres_lista(self):
        fb = self.foro_banda_estado()
        if not isinstance(fb.get("prestamos"), list):
            fb["prestamos"] = []
        return fb["prestamos"]

    def pres_de(self, f):
        return next((x for x in self.pres_lista() if x.get("f") == f.get("id")), None)

    def pres_motivo(self):
        if pacifismo.activo(self):
            return tr(pacifismo.MOTIVO)
        if not activo(self):
            return tr("Prestar vehículos a tu banda está desactivado. Se activa en Opciones, La calle.") if not self.en_servidor else tr("En un servidor en línea no se prestan vehículos a la banda.")
        if not (self.modo_adulto() and self.capo_activo()):
            return tr("Para mover mercancía hace falta el contenido para adultos, que se activa en Opciones, en una partida que no sea en un servidor.")
        if not self.j.banda:
            return tr("No tienes a nadie en tu banda.")
        if not self._mercancia_guardada():
            return tr("No tienes mercancía guardada en los armarios de tus casas: no hay nada que llevar.")
        return ""

    def pres_clase_de(self, modelo_id):
        mo = self.modelos.get(modelo_id) or {}
        if mo.get("motor") == "motor_bici":
            return None
        return "barco" if mo.get("barco") else "aire" if mo.get("vuela") else "tierra"

    def pres_vehiculos(self):
        """Tus vehículos guardados que se pueden prestar: [(origen, ficha, clase)]. origen: ("garaje", casa) o ("hangar", campo) o ("barco", "")."""
        out = []
        for pid, lista in (self.j.garajes or {}).items():
            for d in lista:
                c = self.pres_clase_de(d.get("modelo"))
                if c:
                    out.append((("garaje", pid), d, c))
        if hasattr(self, "hangares_naves"):
            for l, h, d in self.hangares_naves():
                c = self.pres_clase_de(d.get("modelo"))
                if c:
                    out.append((("hangar", l.id), d, c))
        for b in self.j.barcos or []:
            if isinstance(b, dict) and b.get("modelo") in self.modelos:
                out.append((("barco", ""), b, "barco"))
        return out

    def pres_veh_nombre(self, d):
        from .misvehiculos import nombre_completo, _modelo_nombre
        return nombre_completo(self, d.get("nombre") or _modelo_nombre(self, d.get("modelo")), d.get("modelo"))

    def pres_destinos(self, c):
        """Las localidades a las que se puede llevar en esa clase de vehículo, sin la tuya de ahora: [(localidad, mapa)]."""
        out = []
        for loc in LOCALIDADES:
            m = self.mapas.get(loc["mapa"])
            if m is None or m.id == self.mundo.id or getattr(m, "epoca", None) or m.tipo in ("mar", "recinto"):
                continue
            if loc["solo"] and c not in loc["solo"]:
                continue
            out.append((loc, m))
        return out

    def pres_factor(self):
        r = self.cfg["prestamo_riesgo"]
        return AJ("riesgo_bajo_pct") / 100.0 if r == "bajo" else AJ("riesgo_alto_pct") / 100.0 if r == "alto" else 1.0

    def pres_estimar(self, c, loc):
        """Lo que podría traer, sin contar los riesgos: (unidades, euros para ti)."""
        cl = clase(c)
        quedan = int(cl["carga"])
        bruto, u = 0.0, 0
        for casa, s, n in sorted(self._mercancia_guardada(), key=lambda x: -self.precio_calle(x[1])):
            k = min(n, quedan - u)
            if k <= 0:
                break
            u += k
            bruto += self.precio_calle(s) * k
        bruto *= max(AJ("ganancia_minima_pct"), loc["ganancia_pct"]) / 100.0 * cl["ganancia_pct"] / 100.0
        return u, int(bruto * (1 - AJ("comision_pct") / 100.0))

    def pres_riesgo_txt(self, c, loc):
        cl = clase(c)
        k = self.pres_factor()
        control = AJ("control_pct") * loc["control_pct"] / 100.0 * cl["control_pct"] / 100.0 * k
        accidente = AJ("accidente_pct") * cl["accidente_pct"] / 100.0 * k
        return tr("control policial, {c} de cada 100; accidente, {a} de cada 100").format(c=max(0, int(round(control))), a=max(0, int(round(accidente))))

    def pres_prestar(self, f, origen, d, c, loc):
        """Le prestas el vehículo: se lleva la mercancía y sale. Devuelve (bien, frase)."""
        motivo = self.pres_motivo()
        if motivo:
            return False, motivo
        if f.get("baja", 0) >= self.dia:
            return False, tr("{n} no está disponible hoy.").format(n=f["n"])
        if self.pres_de(f):
            return False, tr("{n} ya está de viaje con un vehículo tuyo.").format(n=f["n"])
        # el vehículo sale de donde estaba guardado
        if origen[0] == "garaje":
            lista = (self.j.garajes or {}).get(origen[1], [])
        elif origen[0] == "hangar":
            l = self.lug(origen[1])
            h = self.hangar(l) if l is not None and hasattr(self, "hangar") else None
            lista = h["naves"] if h else []
        else:
            lista = self.j.barcos
        if d not in lista:
            return False, tr("Ese vehículo ya no está donde estaba.")
        lista.remove(d)
        # la mercancía, de los armarios: primero lo que más vale
        quedan = int(clase(c)["carga"])
        carga = {}
        for casa, s, n in sorted(self._mercancia_guardada(), key=lambda x: -self.precio_calle(x[1])):
            k = min(n, quedan - sum(carga.values()))
            if k <= 0:
                break
            self.almacen(casa)["sust"][s] = n - k
            carga[s] = carga.get(s, 0) + k
        for casa in list(self.j.almacen):
            a = self.j.almacen[casa]
            a["sust"] = {s: n for s, n in (a.get("sust") or {}).items() if n > 0}
        m = self.mapas.get(loc["mapa"])
        destino = m.nombre if m else loc["mapa"]
        self.pres_lista().append({"f": f["id"], "n": f["n"], "veh": d, "origen": list(origen), "clase": c, "mapa": loc["mapa"], "destino": destino,
                                  "carga": carga, "vuelve": self.dia + AJ.entero("dias")})
        f["tarea"] = "prestamo:" + loc["mapa"]
        for e in [e for e in self.personas if getattr(e, "de_banda", False) and getattr(e, "bid", None) == f["id"]]:
            NB.guardar_actor(self, e)
            self.personas.remove(e)                              # se va: deja de ir contigo
        self.j.stats["prestamos_banda"] = self.j.stats.get("prestamos_banda", 0) + 1
        self.son("prestamo_sale", cat="interfaz")
        return True, AJ.frase("frases_sale", n=f["n"], veh=self.pres_veh_nombre(d), u=sum(carga.values()), destino=destino)

    def pres_tarea_txt(self, mapa):
        m = self.mapas.get(mapa)
        x = next((x for x in self.pres_lista() if x.get("mapa") == mapa), None)
        return tr("Lleva mercancía a {destino} en un vehículo tuyo; vuelve el día {dia}").format(destino=m.nombre if m else mapa, dia=int((x or {}).get("vuelve", self.dia)) + 1)

    # ------------------------------------------------------------------ la vuelta, a medianoche
    def dia_prestamos(self, azar=random):
        lista = self.pres_lista()
        if not lista:
            return
        avisos = []
        for x in list(lista):
            if self.dia < int(x.get("vuelve", 0)):
                continue
            lista.remove(x)
            t = self._pres_vuelta(x, azar)
            if t:
                avisos.append(t)
        for t in avisos:
            self.decir(t)

    def _pres_vuelta(self, x, azar):
        f = self.banda_ficha(x.get("f"))
        veh = self.pres_veh_nombre(x["veh"])
        kw = {"n": x.get("n", ""), "veh": veh, "destino": x.get("destino", "")}
        if f is None:                                            # ya no está en la banda: el vehículo vuelve solo, sin mercancía
            self._pres_guardar(x, kw)
            return ""
        if str(f.get("tarea", "")).startswith("prestamo:"):
            f["tarea"] = ""
        loc = next((l for l in LOCALIDADES if l["mapa"] == x.get("mapa")), {"ganancia_pct": 130, "control_pct": 100})
        cl = clase(x.get("clase", "tierra"))
        k = self.pres_factor()
        from .capo import AJ as CAPO
        # se queda con todo y desaparece
        if (not NL.sin_presion(self, f) and self.cfg["prestamo_fugas"] and int(f.get("lealtad", 50)) < AJ("fuga_lealtad")
                and azar.random() * 100 < AJ("fuga_pct") * k):
            self.banda_echar(f["id"])
            self.j.stats["traiciones"] = self.j.stats.get("traiciones", 0) + 1
            self.son("rechazo", cat="interfaz")
            return AJ.frase("frases_fuga", azar, **kw)
        # un control de la policía
        if azar.random() * 100 < AJ("control_pct") * loc["control_pct"] / 100.0 * cl["control_pct"] / 100.0 * k:
            f["baja"] = self.dia + 3
            f["detenido"] = True
            self.son("prestamo_control", cat="interfaz")
            texto = AJ.frase("frases_control", azar, **kw)
            self.det_detener(f, "prestamo")
            self.j.stats["prestamos_perdidos"] = self.j.stats.get("prestamos_perdidos", 0) + 1
            return texto
        carga = dict(x.get("carga") or {})
        partes = []
        if azar.random() * 100 < AJ("accidente_pct") * cl["accidente_pct"] / 100.0 * k:
            d = x["veh"]
            smax = float((self.modelos.get(d.get("modelo")) or {}).get("salud", 100) or 100)
            quita = azar.uniform(*sorted((AJ("dano_min"), AJ("dano_max")))) / 100.0 * smax
            d["salud"] = max(1.0, float(d.get("salud", smax) or smax) - quita)
            for s in list(carga):
                carga[s] = int(carga[s] * (1 - AJ("perdida_accidente_pct") / 100.0))
            partes.append(AJ.frase("frases_accidente", azar, **kw))
        u = sum(carga.values())
        bruto = sum(self.precio_calle(s) * n for s, n in carga.items()) * max(AJ("ganancia_minima_pct"), loc["ganancia_pct"]) / 100.0 * cl["ganancia_pct"] / 100.0
        para_ti = int(bruto * (1 - AJ("comision_pct") / 100.0))
        if not NL.sin_presion(self, f) and int(f.get("lealtad", 50)) < CAPO("sisa_lealtad") and CAPO("sisa_pct"):
            para_ti = int(para_ti * (1 - CAPO("sisa_pct") / 100.0))
            partes.append(AJ.frase("frases_sisa", azar, **kw))
        else:
            NL.poner(self, f, min(100, int(f.get("lealtad", 50)) + AJ.entero("lealtad_bien")))
        self.bp_merito(f, AJ.entero("merito"))
        if para_ti:
            self.j.dinero += para_ti
            self.hon_negro(para_ti)
            self.j.stats["vendido_banda"] = self.j.stats.get("vendido_banda", 0) + para_ti
        sitio = self._pres_guardar(x, kw)
        self.son("prestamo_vuelve", cat="interfaz")
        return " ".join([AJ.frase("frases_vuelve", azar, u=u, euros=para_ti, **kw)] + partes + ([sitio] if sitio else []))

    def _pres_guardar(self, x, kw):
        """El vehículo vuelve a donde estaba; si ya no se puede, a otro sitio tuyo, y si no hay ninguno, al desguace."""
        d = x["veh"]
        tipo, donde = (list(x.get("origen") or ["garaje", ""]) + [""])[:2]
        if tipo == "barco":
            self.j.barcos.append(d)
            return ""
        if tipo == "hangar":
            l = self.lug(donde)
            h = self.hangar(l) if l is not None and hasattr(self, "hangar") else None
            if h is not None:
                h["naves"].append(d)
                return ""
            for l, h, _ in self.hangares_naves():
                h["naves"].append(d)
                return ""
        elif donde in (self.j.propiedades or []):
            self.j.garajes.setdefault(donde, []).append(d)
            return ""
        else:
            casa = self.garaje_con_sitio()
            if casa is not None:
                self.j.garajes.setdefault(casa.id, []).append(d)
                return ""
        euros = int(float((self.modelos.get(d.get("modelo")) or {}).get("precio", 2000) or 2000) * 0.1)
        self.j.dinero += euros
        return AJ.frase("frases_sin_sitio", veh=kw["veh"], n=kw["n"], euros=euros)


# ====================================================================== los menús
def menu_prestar(p, f=None, al_cambiar=None):
    """Prestar un vehículo: a quién (si no viene dado), cuál y adónde."""
    from .menus import Menu, Opcion
    app = p.app
    motivo = p.pres_motivo()
    if motivo:
        app.son("error")
        app.decir(motivo, True)
        return
    if f is None:
        libres = [x for x in p.banda_fichas() if x.get("baja", 0) < p.dia and not p.pres_de(x)]
        if not libres:
            app.son("error")
            return app.decir(tr("No hay nadie de los tuyos libre para el viaje."), True)
        ops = [Opcion(lambda x=x: tr("{n}: lealtad {l}, conducción {c}").format(n=x["n"], l=x["lealtad"], c=x["conduccion"]), lambda x=x: (app.cerrar(mq), menu_prestar(p, x, al_cambiar)),
                      ayuda=tr("Quien sea poco leal puede quedarse con todo. Por debajo de {n} de lealtad, ojo.").format(n=AJ.entero("fuga_lealtad"))) for x in libres]
        mq = Menu(app, tr("¿A quién le prestas un vehículo?"), ops)
        app.abrir(mq)
        return
    vehs = p.pres_vehiculos()
    if not vehs:
        app.son("error")
        return app.decir(tr("No tienes ningún vehículo guardado que prestar: un coche en el garaje de una casa, un barco amarrado o una aeronave en tu hangar."), True)

    def elegir_destino(origen, d, c):
        def g():
            dest = p.pres_destinos(c)
            if not dest:
                app.son("error")
                return app.decir(tr("Con ese vehículo no hay otra localidad a la que llevar la mercancía desde aquí."), True)

            def ir(loc):
                def h():
                    ok, texto = p.pres_prestar(f, origen, d, c, loc)
                    while md in app.pila or mv in app.pila:
                        app.cerrar(app.pila[-1])
                    if not ok:
                        app.son("error")
                    app.decir(texto, True)
                    if al_cambiar:
                        al_cambiar()
                return h
            ops = []
            for loc, m in dest:
                u, euros = p.pres_estimar(c, loc)
                ops.append(Opcion(tr("{destino}: {u} unidades, unos {euros} euros para ti").format(destino=m.nombre, u=u, euros=euros), ir(loc), callado=True,
                                  ayuda=tr("Sin contar lo que pueda pasar por el camino: {riesgo}. Vuelve a medianoche del día siguiente.").format(riesgo=p.pres_riesgo_txt(c, loc))))
            md = Menu(app, tr("¿Adónde lleva {n} la mercancía?").format(n=f["n"]), ops)
            app.abrir(md)
        return g
    ops = [Opcion(tr("{veh}, {clase}. {donde}").format(veh=p.pres_veh_nombre(d), clase=clase(c)["nombre"],
                                                       donde=(tr("En el garaje de {casa}").format(casa=p.nombre_lugar(p.lug(o[1]))) if o[0] == "garaje" and p.lug(o[1])
                                                              else tr("En tu hangar") if o[0] == "hangar" else tr("Amarrado"))),
                  elegir_destino(o, d, c), ayuda=tr("En él caben {carga} unidades. Por mar y por el aire se gana más y hay menos controles, pero un accidente es peor.").format(carga=int(clase(c)["carga"])))
           for o, d, c in vehs]
    mv = Menu(app, tr("¿Qué vehículo le prestas a {n}?").format(n=f["n"]), ops)
    app.abrir(mv)


def prestar_varios(p, fichas, mapa):
    """Desde Tareas, a varios a la vez: a cada uno, el primer vehículo libre que pueda llegar a esa localidad. Devuelve la frase."""
    hechos, sin = [], []
    for f in fichas:
        if not p.pres_vehiculos() or not p._mercancia_guardada():
            sin.append(f["n"])
            continue
        elegido = None
        for o, d, c in p.pres_vehiculos():
            loc = next((loc for loc, m in p.pres_destinos(c) if loc["mapa"] == mapa), None)
            if loc is not None:
                elegido = (o, d, c, loc)
                break
        if elegido is None:
            sin.append(f["n"])
            continue
        ok, texto = p.pres_prestar(f, *elegido)
        (hechos if ok else sin).append(f["n"])
    partes = []
    if hechos:
        partes.append(tr("Salen con un vehículo tuyo y mercancía: {lista}.").format(lista=", ".join(hechos)))
    if sin:
        partes.append(tr("Sin vehículo o sin mercancía para: {lista}.").format(lista=", ".join(sin)))
    return " ".join(partes)
