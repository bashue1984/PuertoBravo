"""El parque de rampas (issue 156): un recinto cerrado, sin tráfico ni policía, con solo rampas para saltar.

Se entra desde su puerta, en lo alto de La Colina de Puerto Bravo, al volante de lo que lleves o a pie (dentro te dejan
un buggy). Las rampas son como las escondidas de la comarca (acrobacias.py): avisan al acercarte bien alineado, dicen la
velocidad que hace falta y suenan más agudas cuando la llevas. Aquí no cuentan para la colección: cuentan para la tanda,
unos minutos en los que cada salto limpio se paga, con un récord que se guarda. En la caseta se empieza la tanda, se
marca en el GPS cualquier rampa y se sale.

Los números y las frases están en carreteras.json (ajuste_parque_rampas) y las rampas en rampas_parque, con el editor.
Opción «parque_rampas». Subsistema p.sis.parque_rampas; el récord, en j.carretera. Solo sin conexión.
"""
from .i18n import tr
from . import acrobacias, contenido, mundo as M
from .ajustes import Ajustes
from .formato import euros
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("ajuste_parque_rampas", {"tanda_segundos": 180, "premio_salto": 40, "premio_record": 150, "entrada": 25}, {
    "frases_entrar": [tr("Pasas la barrera del parque de rampas. Aquí no hay tráfico ni policía: solo rampas, tierra y espacio para caer.")],
    "frases_tanda": [tr("¡Empieza la tanda! Tienes {segundos} segundos: cada salto limpio cuenta.")],
    "frases_tanda_salto": [tr("Llevas {n} en la tanda.")],
    "frases_tanda_fin": [tr("¡Se acabó la tanda! {n} saltos limpios. Cobras {euros}.")],
    "frases_record": [tr("¡Récord del parque! Antes era {antes}. Te dan {euros} más.")],
    "frases_salir": [tr("Sales del parque de rampas.")],
}, cero=("premio_salto", "premio_record", "entrada"))

MAPA = "parque_rampas"
PUERTA = "parque_rampas"           # el «especial» de la puerta, fuera
CASETA = "caseta_rampas"           # el «especial» de la caseta, dentro
VEHICULO = "buggy"


def es_suyo(l):
    return l is not None and l.get("especial") in (PUERTA, CASETA)


def _rampa(r):
    """Una rampa del parque, en la forma de las de acrobacias.py, con la marca «parque»."""
    try:
        i, j = int(r["cruce"][0]), int(r["cruce"][1])
        d = acrobacias.DIRS[str(r.get("hacia", "N")).upper()[:1]]
    except (KeyError, TypeError, ValueError, IndexError):
        return None
    dx, dy = M.DIRS[d]
    metros = acrobacias._num(r, "metros", 30)
    return {"id": str(r.get("id")), "nombre": str(r.get("nombre") or r.get("id")), "mapa": str(r.get("mapa") or MAPA),
            "x": i * M.B + dx * metros, "y": j * M.B + dy * metros, "dir": d, "rumbo": d * 90.0,
            "velocidad": max(10.0, acrobacias._num(r, "velocidad", 60)), "largo": max(5.0, acrobacias._num(r, "largo", 25)), "premio": 0,
            "pista": str(r.get("pista") or ""), "parque": True}


@registrar
class ParqueRampas(Subsistema):
    nombre = "parque_rampas"

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)
        self.tanda = None                # {"hasta": segundos de la partida, "n": saltos limpios}
        self._cache = (None, [])

    def activo(self):
        try:
            si = self.p.cfg["parque_rampas"] is True
        except (KeyError, TypeError):
            si = True
        return si and not getattr(self.p, "en_servidor", False)

    def todas(self):
        datos = self.p.datos
        if self._cache[0] is not datos:
            self._cache = (datos, [x for x in (_rampa(r) for r in datos.get("rampas_parque", []) if isinstance(r, dict)) if x is not None])
        return self._cache[1]

    def rampas(self, mapa):
        """acrobacias.saltos_paso: las rampas del parque que hay en esta localidad."""
        if not self.activo():
            return []
        return [r for r in self.todas() if r["mapa"] == mapa]

    # ------------------------------------------------------------------ la tanda
    def empezar_tanda(self):
        p = self.p
        self.tanda = {"hasta": p.t + AJ("tanda_segundos"), "n": 0}
        p.son("crucero_fijar", cat="interfaz", vol=0.6)
        return AJ.frase("frases_tanda", segundos=AJ.entero("tanda_segundos"))

    def salto_limpio(self, r, metros):
        """acrobacias._salto_limpio, para una rampa del parque: cuenta en la tanda, no en la colección."""
        if self.tanda is None:
            return
        self.tanda["n"] += 1
        self.p.son("logro", cat="interfaz", vol=0.4)
        self.p.decir(AJ.frase("frases_tanda_salto", n=self.tanda["n"]))

    def _al_tiempo(self, minutos=0.0, dt=0.0):
        t = self.tanda
        if t is None:
            return
        p = self.p
        if p.mundo.id != MAPA or p.t >= t["hasta"]:
            self.acabar_tanda()

    def acabar_tanda(self):
        p, t = self.p, self.tanda
        if t is None:
            return
        self.tanda = None
        est = self.j.carretera
        paga = t["n"] * AJ.entero("premio_salto")
        texto = AJ.frase("frases_tanda_fin", n=t["n"], euros=euros(paga))
        if t["n"] > int(est.record_rampas):
            antes = int(est.record_rampas)
            est.record_rampas = t["n"]
            if antes > 0:
                paga += AJ.entero("premio_record")
                texto += " " + AJ.frase("frases_record", antes=antes, euros=euros(AJ.entero("premio_record")))
        p.son("mision_ok", cat="interfaz", vol=0.6)
        if paga > 0:
            p.j.dinero += paga
            p.j.stats["dinero_ganado"] = p.j.stats.get("dinero_ganado", 0) + paga
        p.decir(texto, True)

    # ------------------------------------------------------------------ entrar y salir
    def entrar(self, l):
        p = self.p
        if MAPA not in p.mapas:
            return tr("El parque de rampas está cerrado.")
        if not p.pagar(AJ.entero("entrada")):
            return ""
        m = p.mapas[MAPA]
        caseta = next((q for q in m.lugares.values() if q.get("especial") == CASETA), None) or next(iter(m.lugares.values()))
        x, y, d = m.plaza_junto_a(caseta)
        if p.j.veh is not None:
            x, y = (x, m.carril("H", m._idx(y, m.NY), d)) if d in (1, 3) else (m.carril("V", m._idx(x, m.NX), d), y)
        p.cambiar_mapa(MAPA, x, y, d * 90.0, AJ.frase("frases_entrar") + " " + tr("La caseta está aquí mismo: Intro en ella para empezar una tanda o marcar una rampa."))
        return ""

    def salir(self):
        p = self.p
        self.acabar_tanda()
        puerta = next((q for q in p.lugares.values() if q.get("especial") == PUERTA and q.mapa in p.mapas), None)
        if puerta is None:
            return tr("No hay salida.")
        m = p.mapas[puerta.mapa]
        x, y, d = m.plaza_junto_a(puerta)
        if p.j.veh is not None:
            x, y = (x, m.carril("H", m._idx(y, m.NY), d)) if d in (1, 3) else (m.carril("V", m._idx(x, m.NX), d), y)
        p.cambiar_mapa(puerta.mapa, x, y, d * 90.0, AJ.frase("frases_salir"))
        return ""

    def buggy(self, l):
        p = self.p
        if p.j.veh is not None:
            return tr("Ya vas al volante.")
        x, y, d = p.mundo.plaza_junto_a(l)
        v = p.crear_vehiculo(VEHICULO, x, y, d, None)
        p.j.x, p.j.y = v.x, v.y
        p._subir(v, False, callar=True)
        return tr("Te dejan un buggy del parque, ligero y rápido. Es para saltar aquí dentro.")

    def marcar(self, r):
        dx, dy = M.DIRS[r["dir"]]
        self.p.fijar_gps(r["x"] - dx * 60, r["y"] - dy * 60, r["nombre"], callar=True)
        return tr("{nombre}: te guío hasta su entrada. Hace falta ir a {v} por hora. {pista}").format(nombre=r["nombre"], v=int(r["velocidad"]), pista=r["pista"])

    # ------------------------------------------------------------------ los menús
    def menu(self, l):
        p, app = self.p, self.p.app
        if not self.activo():
            app.son("error")
            app.decir(tr("{nombre}. Está cerrado.").format(nombre=l.nombre) + " " + ((contenido.fuera(p, "parque_rampas") or tr("En un servidor en línea no se juega aquí.")) if getattr(p, "en_servidor", False)
                                                                                      else tr("Con el parque de rampas quitado en Opciones, no abre.")), True)
            return

        def hacer(fn, cerrar=False):
            def f():
                if cerrar:
                    app.cerrar(m)
                t = fn()
                if t:
                    app.decir(t, True)
                if not cerrar:
                    m.refrescar(False)
            return f

        def ops():
            if l.get("especial") == PUERTA:
                return [Opcion(l.desc or l.nombre, ayuda=tr("Cómo es este sitio.")),
                        Opcion(tr("Entrar en el parque: {e}").format(e=euros(AJ.entero("entrada"))), hacer(lambda: self.entrar(l), True),
                               ayuda=tr("Con lo que lleves, o a pie: dentro te dejan un buggy.")),
                        Opcion(tr("Cómo funciona el parque"), lambda: app.decir(self.explica(), True), ayuda=tr("Las reglas de las tandas, los saltos y los premios.")),
                        Opcion(tr("Volver"), lambda: app.cerrar(m))]
            out = [Opcion(lambda: tr("Tu récord: {n} saltos limpios en una tanda").format(n=int(self.j.carretera.record_rampas)), ayuda=tr("El mejor de tus tandas."))]
            if self.tanda is None:
                out.append(Opcion(tr("Empezar una tanda de {s} segundos").format(s=AJ.entero("tanda_segundos")), hacer(self.empezar_tanda, True),
                                  ayuda=tr("Cada salto limpio se paga a {e}; si bates tu récord, un premio de más.").format(e=euros(AJ.entero("premio_salto")))))
            else:
                out.append(Opcion(tr("Acabar la tanda ya"), hacer(lambda: (self.acabar_tanda(), "")[1], True), ayuda=tr("Cierras la tanda ahora y cobras los saltos limpios que lleves.")))
            for r in sorted(self.todas(), key=lambda r: r["velocidad"]):
                out.append(Opcion(tr("{nombre}: a {v} por hora").format(nombre=r["nombre"], v=int(r["velocidad"])), hacer(lambda r=r: self.marcar(r), True),
                                  ayuda=tr("La marca en el GPS para ir hasta ella. {pista}").format(pista=r["pista"])))
            if p.j.veh is None:
                out.append(Opcion(tr("Coger un buggy del parque"), hacer(lambda: self.buggy(l), True), ayuda=tr("Gratis, para saltar aquí dentro.")))
            out += [Opcion(tr("Cómo funciona el parque"), lambda: app.decir(self.explica(), True), ayuda=tr("Las reglas de las tandas, los saltos y los premios.")),
                    Opcion(tr("Salir del parque"), hacer(self.salir, True), ayuda=tr("Vuelves a la puerta, con lo que lleves.")),
                    Opcion(tr("Volver"), lambda: app.cerrar(m))]
            return out
        m = Menu(app, lambda: tr("{nombre}. Tienes {dinero} euros").format(nombre=l.nombre, dinero=p.j.dinero), ops)
        app.abrir(m)

    def explica(self):
        return tr("El parque de rampas es un recinto cerrado, sin tráfico ni policía, con {n} rampas por sus pistas de tierra. Como las rampas escondidas de la "
                  "comarca, al acercarte bien alineado se dice a qué distancia está y a qué velocidad hay que ir, y el toque metálico suena más agudo cuando "
                  "la llevas. Entra recto y cae en la pista para que el salto sea limpio. En la caseta empiezas una tanda de {s} segundos: cada salto limpio "
                  "se paga y el mejor resultado queda como récord. También marcas en el GPS cualquier rampa, coges un buggy si has entrado a pie y sales.").format(
                      n=len(self.todas()), s=AJ.entero("tanda_segundos"))


def opciones(si_no):
    return [si_no("parque_rampas", tr("El parque de rampas"),
                  tr("Con sí, que es lo de serie, en lo alto de La Colina de Puerto Bravo abre el parque de rampas: un recinto sin tráfico ni policía, con solo rampas "
                     "para saltar con lo que lleves, tandas pagadas por cada salto limpio y tu récord. Con no, está cerrado. En un servidor en línea no abre."))]
