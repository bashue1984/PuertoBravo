"""Ampliar tus negocios con máquinas e instalaciones.

Cada clase de negocio (la de afluencia.py, la de negocios_mas.py o el edificio que construiste) tiene las suyas en los
datos: un horno para la panadería, un grupo electrógeno, una terraza para el bar, placas en el tejado... Cada una cuesta un
dinero, tarda unos días en montarse y luego sube lo que da el negocio, ahorra gasto o trae encargos especiales. A cambio,
su mantenimiento se paga cada noche y, si no se revisa, se acaba averiando: averiada no hace nada hasta que la arreglas.
Se puede vender de segunda mano.

Opción «Ampliar tus negocios» (ampliar_negocios): con averías, sin averías o no. Solo sin conexión. Subsistema
p.sis.ampliaciones; lo comprado, en j.ampliaciones.negocios; lo que hay para comprar y los números, en
negocios_ampliar.json (ampliaciones_negocio y ajuste_ampliaciones). De lo que suma se ocupa cuenta_negocio.py.
"""
import random

from . import afluencia, constructor, negocios_mas
from .ajustes import Ajustes
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("ajuste_ampliaciones", {"venta_pct": 50, "revision_dias": 15, "revision_pct": 4, "averia_suma_pct": 1, "averia_min_pct": 8, "averia_max_pct": 25}, {
    "frases_compra": [tr("Encargado para {local}: {cosa}. Estará funcionando en {dias}.")],
    "frases_lista": [tr("En {local} ya funciona {cosa}.")],
    "frases_averia": [tr("En {local} se ha averiado {cosa}. Arreglarlo cuesta {euros}.")],
    "frases_encargo": [tr("{local} ha sacado un encargo gracias a {cosa}: {euros} más.")],
}, cero=("averia_suma_pct", "revision_pct"))


def _num(d, k, serie=0.0):
    try:
        return float(d.get(k, serie))
    except (TypeError, ValueError):
        return float(serie)


def _dias(n):
    return tr("un día") if n == 1 else tr("{n} días").format(n=n)


@registrar
class Ampliaciones(Subsistema):
    nombre = "ampliaciones"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)

    def activo(self):
        return not self.p.en_servidor and self.p.cfg["ampliar_negocios"] != "no"

    # ------------------------------------------------------------------ qué hay y qué tienes
    def clases(self, l):
        """Las clases con que se buscan las ampliaciones de un negocio. Una funeraria no es solo «un negocio cualquiera»: la suya va antes."""
        mas = negocios_mas.tipo_de(l)
        pr = constructor.proyecto(self.p, l.d.get("constructor")) if constructor.es_edificio(l) else None
        propias = {mas["id"]} if mas else set()
        if pr and pr.get("edificio"):
            propias.add(str(pr["edificio"]))
        return propias | {str(afluencia.tipo_de(self.p, l).get("id"))}

    def catalogo(self, l):
        cl = self.clases(l)
        return [x for x in self.p.datos.get("ampliaciones_negocio", []) if x.get("id") and x.get("nombre") and ("todos" in (x.get("negocios") or []) or cl & set(x.get("negocios") or []))]

    def _mias(self, l):
        return self.j.ampliaciones.negocios.get(l.id) or {}

    def funcionan(self, l):
        """Las que están montadas y sin averiar."""
        if not self.activo():
            return []
        e = self._mias(l)
        return [x for x in self.catalogo(l) if x["id"] in e and int(e[x["id"]].get("lista", 0)) <= self.p.dia and not e[x["id"]].get("averia")]

    def precio(self, l, x):
        """Un tanto fijo y los días de lo que da de base: una máquina para un negocio grande es más grande."""
        return int(_num(x, "precio") + _num(x, "precio_dias") * self.p.sis.cuenta_negocio.base(l))

    def mantenimiento(self, x):
        return int(_num(x, "mantenimiento"))

    # ------------------------------------------------------------------ lo que hacen (cuenta_negocio.py)
    def factor(self, l):
        return 1.0 + sum(_num(x, "ingreso_pct") for x in self.funcionan(l)) / 100.0

    def neto(self, l):
        """Euros de cada noche: lo que ahorran menos lo que cuesta mantenerlas."""
        return sum(int(_num(x, "ahorro")) - self.mantenimiento(x) for x in self.funcionan(l))

    def encargo(self, l, rng=random):
        """(euros, frase) si esta noche alguna ha traído un encargo; (0, "") si no."""
        for x in self.funcionan(l):
            if rng.random() * 100 < _num(x, "encargo_pct"):
                a, b = sorted((int(_num(x, "encargo_min")), int(_num(x, "encargo_max"))))
                n = rng.randint(a, b)
                if n > 0:
                    frase = str(x.get("encargo") or AJ.frase("frases_encargo"))
                    for k, v in {"local": l.nombre, "cosa": self._nombre(x), "euros": euros(n)}.items():
                        frase = frase.replace("{" + k + "}", v)
                    return n, frase
        return 0, ""

    def _nombre(self, x):
        t = str(x["nombre"])
        return t[:1].lower() + t[1:]

    def _mio(self, lid):
        e = (self.j.locales or {}).get(lid)
        return lid in self.j.propiedades or (isinstance(e, dict) and e.get("modo") == "propio")

    # ------------------------------------------------------------------ cada día
    def _al_dia(self, dia, rng=random):
        p, st = self.p, self.j.ampliaciones
        for lid in [x for x in st.negocios if not self._mio(x)]:
            del st.negocios[lid]                                 # el negocio ya no es tuyo: se fue con lo que tenía
        if not self.activo():
            return
        for lid, suyas in st.negocios.items():
            l = p.lugares.get(lid)
            if l is None:
                continue
            for x in self.catalogo(l):
                e = suyas.get(x["id"])
                if e is None or e.get("averia"):
                    continue
                if int(e.get("lista", 0)) == dia:
                    e["revision"] = dia
                    p.decir(AJ.frase("frases_lista", local=l.nombre, cosa=self._nombre(x)))
                elif int(e.get("lista", 0)) < dia and p.cfg["ampliar_negocios"] == "averias" and rng.random() * 100 < self.riesgo(e, x, dia):
                    pct = rng.uniform(AJ("averia_min_pct"), max(AJ("averia_min_pct"), AJ("averia_max_pct")))
                    e["averia"] = max(20, int(self.precio(l, x) * pct / 100.0))
                    p.decir(AJ.frase("frases_averia", local=l.nombre, cosa=self._nombre(x), euros=euros(e["averia"])))

    def riesgo(self, e, x, dia):
        """Por ciento de averiarse hoy: lo suyo, y más cada día que pasa de la revisión."""
        tarde = max(0, dia - int(e.get("revision", dia)) - AJ.entero("revision_dias"))
        return _num(x, "averia_pct") + tarde * AJ("averia_suma_pct") if _num(x, "averia_pct") > 0 else 0.0

    # ------------------------------------------------------------------ los menús
    def comprar(self, l, x):
        e = self._mias(l)
        if x["id"] in e or not self.p.sis.pagos.pagar(self.precio(l, x)):
            return False
        dias = max(0, int(_num(x, "dias", 1)))
        self.j.ampliaciones.negocios.setdefault(l.id, {})[x["id"]] = {"lista": self.p.dia + dias, "revision": self.p.dia + dias}
        self.p.son("carga_cajas", cat="interfaz", vol=0.7)
        self.p.decir(AJ.frase("frases_compra", local=l.nombre, cosa=self._nombre(x), dias=_dias(dias)) if dias else AJ.frase("frases_lista", local=l.nombre, cosa=self._nombre(x)), True)
        return True

    def arreglar(self, l, x):
        e = self._mias(l).get(x["id"]) or {}
        if not e.get("averia") or not self.p.sis.pagos.pagar(int(e["averia"])):
            return False
        e.pop("averia")
        e["revision"] = self.p.dia
        self.p.son("carraca", cat="interfaz", vol=0.7)
        self.p.decir(tr("Arreglado: vuelve a funcionar."), True)
        return True

    def coste_revision(self, l, x):
        return max(5, int(self.precio(l, x) * AJ("revision_pct") / 100.0))

    def revisar(self, l, x):
        e = self._mias(l).get(x["id"])
        if not e or not self.p.sis.pagos.pagar(self.coste_revision(l, x)):
            return False
        e["revision"] = self.p.dia
        self.p.son("carraca", cat="interfaz", vol=0.5)
        self.p.decir(tr("Revisado. La próxima revisión, dentro de {dias}.").format(dias=_dias(AJ.entero("revision_dias"))), True)
        return True

    def venta(self, l, x):
        e = self._mias(l).get(x["id"]) or {}
        return max(0, int(self.precio(l, x) * AJ("venta_pct") / 100.0) - int(e.get("averia") or 0))

    def vender(self, l, x):
        n = self.venta(l, x)
        if self.j.ampliaciones.negocios.get(l.id, {}).pop(x["id"], None) is None:
            return False
        if n:
            self.p.dar_dinero(n)
        self.p.decir(tr("Lo vendes de segunda mano por {euros}.").format(euros=euros(n)), True)
        return True

    def efecto_txt(self, l, x):
        """Lo que hace una ampliación, en una frase corta."""
        out = []
        if _num(x, "ingreso_pct"):
            out.append(tr("sube lo que da el negocio un {n} por ciento").format(n=int(_num(x, "ingreso_pct"))))
        if _num(x, "ahorro"):
            out.append(tr("ahorra {euros} al día").format(euros=euros(int(_num(x, "ahorro")))))
        if _num(x, "encargo_pct"):
            out.append(tr("trae encargos de {a} a {b}").format(a=euros(int(_num(x, "encargo_min"))), b=euros(int(_num(x, "encargo_max")))))
        if self.mantenimiento(x):
            out.append(tr("mantenerla cuesta {euros} al día").format(euros=euros(self.mantenimiento(x))))
        return ", ".join(out)

    def estado_txt(self, l, x):
        e = self._mias(l).get(x["id"])
        if e is None:
            return tr("{nombre}: {euros}").format(nombre=x["nombre"], euros=euros(self.precio(l, x)))
        if e.get("averia"):
            return tr("{nombre}: con una avería. Arreglarla cuesta {euros}").format(nombre=x["nombre"], euros=euros(int(e["averia"])))
        falta = int(e.get("lista", 0)) - self.p.dia
        if falta > 0:
            return tr("{nombre}: la están montando, queda {dias}").format(nombre=x["nombre"], dias=_dias(falta))
        if self.p.cfg["ampliar_negocios"] == "averias" and _num(x, "averia_pct") and self.p.dia - int(e.get("revision", self.p.dia)) >= AJ.entero("revision_dias"):
            return tr("{nombre}: funciona, pero le toca revisión").format(nombre=x["nombre"])
        return tr("{nombre}: funciona").format(nombre=x["nombre"])

    def opciones_negocio(self, l):
        """La entrada en el menú del negocio."""
        if not self.activo() or not self._mio(l.id):
            return []
        cat = self.catalogo(l)
        if not cat:
            return []
        return [Opcion(lambda: tr("Ampliar el negocio: máquinas e instalaciones. Tienes {n} de {total}").format(n=sum(1 for x in cat if x["id"] in self._mias(l)), total=len(cat)),
                       lambda: self.menu(l), ayuda=tr("Lo que puedes montar en este negocio para que dé más, gaste menos o saque encargos. Cada cosa tiene su precio y su mantenimiento."))]

    def idea(self):
        """Para «Qué puedo hacer ahora» (avisos_juego.py): una máquina averiada que espera arreglo."""
        for lid, suyas in self.j.ampliaciones.negocios.items() if self.activo() else ():
            l = self.p.lugares.get(lid)
            x = next((x for x in self.catalogo(l) if (suyas.get(x["id"]) or {}).get("averia")), None) if l is not None else None
            if x:
                return tr("En {local} hay una avería por arreglar: {cosa}.").format(local=l.nombre, cosa=self._nombre(x))
        return ""

    def menu(self, l):
        app = self.p.app

        def ops():
            out = []
            for x in self.catalogo(l):
                tiene = x["id"] in self._mias(l)
                out.append(Opcion(lambda x=x: self.estado_txt(l, x), (lambda x=x: self.menu_una(l, x)) if tiene else (lambda x=x: self.comprar(l, x) and m.refrescar(False)), callado=True,
                                  ayuda=(str(x.get("desc") or "") + " " + self._ayuda_efecto(l, x)).strip()))
            return out
        m = Menu(app, tr("Ampliar {local}").format(local=l.nombre), ops)
        app.abrir(m)
        return m

    def _ayuda_efecto(self, l, x):
        t = self.efecto_txt(l, x)
        return t[:1].upper() + t[1:] + "." if t else ""

    def menu_una(self, l, x):
        app = self.p.app

        def hacer(f):
            def g():
                if f(l, x):
                    (app.cerrar(m) if x["id"] not in self._mias(l) else m.refrescar(False))
                    if app.pila and isinstance(app.pila[-1], Menu) and app.pila[-1] is not m:
                        app.pila[-1].refrescar(False)
            return g

        def ops():
            e = self._mias(l).get(x["id"]) or {}
            out = [Opcion(lambda: self.estado_txt(l, x), ayuda=self._ayuda_efecto(l, x))]
            if e.get("averia"):
                out.append(Opcion(tr("Arreglarla: {euros}").format(euros=euros(int(e["averia"]))), hacer(self.arreglar), callado=True, ayuda=tr("Hasta que no la arregles, no hace nada.")))
            elif int(e.get("lista", 0)) <= self.p.dia and self.p.cfg["ampliar_negocios"] == "averias" and _num(x, "averia_pct"):
                out.append(Opcion(tr("Pasarle una revisión: {euros}").format(euros=euros(self.coste_revision(l, x))), hacer(self.revisar), callado=True,
                                  ayuda=tr("Sin revisiones se avería cada vez más fácil. Le toca cada {dias}.").format(dias=_dias(AJ.entero("revision_dias")))))
            out.append(Opcion(tr("Venderla de segunda mano: {euros}").format(euros=euros(self.venta(l, x))), hacer(self.vender), callado=True,
                              ayuda=tr("Te dan una parte de lo que costó, menos si está averiada.")))
            return out
        m = Menu(app, str(x["nombre"]), ops)
        app.abrir(m)
        return m


def opciones(si_no, lista_p, D):
    """La opción, en Vida, reputación y consecuencias (opciones_mas.py)."""
    return [lista_p("ampliar_negocios", tr("Ampliar tus negocios"),
                    {"averias": tr("sí, con revisiones y averías"), "sin_averias": tr("sí, sin averías"), "no": tr("no")},
                    tr("En el menú de cada negocio tuyo puedes comprar máquinas e instalaciones propias de ese negocio: suben lo que da, ahorran gasto o traen encargos. "
                       "Con lo de serie hay que revisarlas de vez en cuando o se averían; sin averías, solo pagas su mantenimiento. Con no, los negocios se quedan "
                       "como estaban y lo que hubieras montado no cuenta, aunque no lo pierdes. Solo sin conexión. Cámbialo con las flechas izquierda y derecha."))]
