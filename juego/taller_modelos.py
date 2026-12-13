"""El taller de armas por modelos (1.8.5, foro, mensaje 1012). Opción «taller_armas_modelos» (Opciones, Tu banda, tu
armero y tu taller).

Antes el taller oculto (imperio.py, la cerrajería) fabricaba tres «armas» cada noche, sin modelo, y un pedido de rifles
se cumplía con cualquier cosa. Ahora:

- El banco trabaja por horas cada noche, y cada modelo pide las suyas y su material: una pistola es rápida y barata; un
  rifle de precisión, lento y caro. Eliges qué fabricar y cuántas en una cola, que avanza cada noche; se puede pedir
  «todas las que dé el material».
- Las existencias van por modelo y por categoría (pistolas, revólveres, escopetas, subfusiles, rifles...). Un pedido de
  una banda exige su modelo y se dice cuántas faltan.
- Mejoras del taller (un torno mejor, un segundo armero, el turno de noche): más horas cada noche o más calidad, que se
  paga mejor; el turno de noche hace que se hable más del taller.
- Cada modelo tiene su destino: se queda en el taller o pasa solo al armero de tu banda (arsenal_banda.py). Desde aquí
  también se pasa al armero o se coge una para ti.
- Lo que vendes a una banda la arma: su fuerza sube en la reconquista y sus asaltos a tus barrios son más duros. Los
  clientes que repiten pagan algo más.

Con «como antes», el taller de siempre. Subsistema p.sis.taller_armas; el estado en j.taller_armas (estado_evolucion.py).
Los números, los modelos, las mejoras y las frases, en los datos (evolucion.json, secciones taller_modelos,
modelos_taller y mejoras_taller) y en el editor.
"""
import math

from . import empresa_encargos as EC, espiritu_estado as E, produccion_anexos as PA
from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import Menu, Opcion

AJ = Ajustes("taller_modelos", {
    "horas_noche": 6, "calidad_pct": 10, "fiel_pct": 5, "fiel_max": 25, "fuerza_por_arma": 0.6, "historial": 30, "calor_turno": 0.5,
}, {
    "frases_hecho": [tr("En el taller: {cosas}. Existencias: {total}.")],
    "frases_parado": [tr("El banco del taller está parado: para {modelo} hacen falta {m} lotes de material y quedan {q}.")],
    "frases_al_armero": [tr("{n} de {modelo} pasan al armero de tu banda.")],
    "frases_arma_banda": [tr("Con las armas que les vendiste, {banda} se han hecho más fuertes.")],
}, cero=("calidad_pct", "fiel_pct", "fiel_max", "fuerza_por_arma", "calor_turno"))

# Los modelos de serie, por si los datos no los traen: el arma (armas.json), su categoría, material y horas de banco.
MODELOS_SERIE = [
    {"id": "pistola", "categoria": "pistolas", "material": 2, "horas": 2},
    {"id": "silenciada", "categoria": "pistolas", "material": 3, "horas": 3},
    {"id": "revolver", "categoria": "revólveres", "material": 3, "horas": 3},
    {"id": "escopeta", "categoria": "escopetas", "material": 3, "horas": 3},
    {"id": "escopeta_corredera", "categoria": "escopetas", "material": 4, "horas": 4},
    {"id": "subfusil", "categoria": "subfusiles", "material": 4, "horas": 4},
    {"id": "uzi", "categoria": "subfusiles", "material": 3, "horas": 3},
    {"id": "rifle", "categoria": "rifles", "material": 5, "horas": 6},
    {"id": "carabina", "categoria": "rifles", "material": 5, "horas": 5},
]
MEJORAS_SERIE = [
    {"id": "torno", "nombre": tr("Un torno mejor"), "precio": 9000, "horas": 3, "calidad": 1, "calor": 0, "desc": tr("Más rápido y más fino: más horas cada noche y mejor acabado.")},
    {"id": "segundo_armero", "nombre": tr("Un segundo armero"), "precio": 6000, "horas": 4, "calidad": 0, "calor": 0, "desc": tr("Otra persona en el banco: muchas más horas cada noche.")},
    {"id": "turno_noche", "nombre": tr("El turno de noche"), "precio": 3000, "horas": 4, "calidad": 0, "calor": 1, "desc": tr("El banco no para, pero se oye más: se habla más del taller.")},
    {"id": "banco_pulido", "nombre": tr("Un banco de pulido y pavonado"), "precio": 7000, "horas": 0, "calidad": 2, "calor": 0, "desc": tr("Las armas salen como de fábrica: se pagan mejor.")},
]
_DATOS = {"modelos": [dict(x) for x in MODELOS_SERIE], "mejoras": [dict(x) for x in MEJORAS_SERIE]}


def configurar(d):
    """mundo.cargar_datos: los modelos y las mejoras de los datos y los mods (o los de serie)."""
    for clave, seccion, serie in (("modelos", "modelos_taller", MODELOS_SERIE), ("mejoras", "mejoras_taller", MEJORAS_SERIE)):
        v = [x for x in d.get(seccion, []) if isinstance(x, dict) and x.get("id")]
        _DATOS[clave] = v or [dict(x) for x in serie]


def modelos(p=None):
    base = _DATOS["modelos"]
    return base if p is None else base + PA.modelos_nuevos(p, base)


def modelo(mid, p=None):
    return next((x for x in modelos(p) if x.get("id") == mid), None)


def mejoras():
    return _DATOS["mejoras"]


def activo(p):
    try:
        return p.cfg["taller_armas_modelos"] != "antes"
    except (KeyError, TypeError, AttributeError):
        return True


@registrar
class TallerArmas(Subsistema):
    nombre = "taller_armas"

    # ------------------------------------------------------------------ lo que hay
    def nombre_modelo(self, mid):
        return (self.p.armas_d.get(mid) or {}).get("nombre", mid).lower()

    def _arm(self):
        return self.p.arm() if hasattr(self.p, "arm") else {"armas": 0, "material": 0}

    def sincronizar(self):
        """Las existencias por modelo cuadran con el total del taller (imperio.py): tras una redada, cero; las «armas» de
        una partida de antes pasan a ser pistolas."""
        st, arm = self.j.taller_armas, self._arm()
        total = sum(int(v) for v in st.stock.values())
        objetivo = int(arm.get("armas", 0))
        if total == objetivo:
            return
        if objetivo > total:
            base = modelos()[0]["id"] if modelos() else "pistola"
            st.stock[base] = int(st.stock.get(base, 0)) + objetivo - total
            return
        sobra = total - objetivo
        for mid in sorted(st.stock, key=lambda k: int(st.stock[k])):
            quita = min(sobra, int(st.stock[mid]))
            st.stock[mid] = int(st.stock[mid]) - quita
            sobra -= quita
        st.stock = {k: v for k, v in st.stock.items() if int(v) > 0}

    def _cambia(self, mid, n):
        st, arm = self.j.taller_armas, self._arm()
        st.stock[mid] = int(st.stock.get(mid, 0)) + n
        if st.stock[mid] <= 0:
            st.stock.pop(mid)
        arm["armas"] = max(0, int(arm.get("armas", 0)) + n)

    def horas(self):
        return int(AJ("horas_noche") + sum(int(m.get("horas", 0)) for m in mejoras() if m["id"] in self.j.taller_armas.mejoras))

    def calidad(self):
        return sum(int(m.get("calidad", 0)) for m in mejoras() if m["id"] in self.j.taller_armas.mejoras)

    def stock_txt(self):
        self.sincronizar()
        st = self.j.taller_armas
        if not st.stock:
            return tr("No hay armas hechas.")
        por_cat = {}
        for mid, n in st.stock.items():
            cat = (modelo(mid, self.p) or {}).get("categoria", tr("otras"))
            por_cat.setdefault(cat, []).append(tr("{n} de {m}").format(n=n, m=self.nombre_modelo(mid)))
        return " ".join(tr("{cat}: {lista}.").format(cat=c.capitalize(), lista=", ".join(v)) for c, v in sorted(por_cat.items()))

    def cola_txt(self):
        cola = self.j.taller_armas.cola
        if not cola:
            return tr("El banco no tiene nada encargado.")
        partes = []
        for x in cola:
            mo = modelo(x["modelo"], self.p) or {}
            partes.append(tr("{m}: {h} de {n}, la siguiente al {pct} por ciento").format(m=self.nombre_modelo(x["modelo"]), h=x.get("hechas", 0), n=x["n"],
                                                                                         pct=int(100 * float(x.get("horas", 0)) / max(0.001, float(mo.get("horas", 1))))))
        return tr("En el banco, por orden: ") + "; ".join(partes) + tr(". Cada noche, {h} horas de trabajo.").format(h=self.horas())

    # ------------------------------------------------------------------ la cola
    def encargar(self, mid, n):
        mo = modelo(mid, self.p)
        if (mo is None or not isinstance(n, int) or isinstance(n, bool) or n <= 0
                or not E.puede_actuar(self.p) or not PA.disponible_arma(self.p, mid)):
            return ""
        cola = self.j.taller_armas.cola
        if cola and cola[-1]["modelo"] == mid:
            cola[-1]["n"] = int(cola[-1]["n"]) + n
        else:
            cola.append({"modelo": mid, "n": int(n), "hechas": 0, "horas": 0.0})
        EC.autorizar(self.p, cola[-1])
        self.p.son("taller_golpe", cat="interfaz", vol=0.7)
        dias = max(1, math.ceil(float(mo.get("horas", 1)) * n / max(1, self.horas())))
        falta = max(0, int(mo.get("material", 1)) * n - int(self._arm().get("material", 0)))
        return tr("Encargas al banco {n} de {m}. Con el ritmo de ahora, unas {d} noches.").format(n=n, m=self.nombre_modelo(mid), d=dias) + (
            tr(" Faltan {f} lotes de material para todas.").format(f=falta) if falta else "")

    def maximo(self, mid):
        mo = modelo(mid, self.p) or {}
        return int(self._arm().get("material", 0)) // max(1, int(mo.get("material", 1)))

    def cancelar(self):
        self.j.taller_armas.cola = []
        return tr("Vacías la cola del banco. El material de lo que no se había empezado sigue ahí.")

    def fabricar(self, l, tope):
        """Cada noche (imperio.py, en vez de las tres de siempre): avanza la cola con las horas del banco. Devuelve los avisos."""
        if l is not None and not PA.lugar_armas(self.p, l):
            return []
        self.sincronizar()
        st, arm = self.j.taller_armas, self._arm()
        horas = float(self.horas())
        hechas = {}
        avisos = []
        while horas > 0 and st.cola:
            x = st.cola[0]
            mo = modelo(x["modelo"], self.p)
            if mo is None:
                st.cola.pop(0)
                continue
            if not PA.disponible_arma(self.p, x["modelo"]):
                break
            if sum(int(v) for v in st.stock.values()) >= tope:
                break
            if float(x.get("horas", 0)) <= 0:                      # empieza una: gasta su material
                if int(arm.get("material", 0)) < int(mo.get("material", 1)):
                    avisos.append(AJ.frase("frases_parado", modelo=self.nombre_modelo(x["modelo"]), m=mo.get("material", 1), q=arm.get("material", 0)))
                    break
                material_antes = int(arm["material"])
                arm["material"] = material_antes - int(mo.get("material", 1))
                EC.iniciar(self.p, x, l, material_antes)
                x["horas"] = 0.001
            pon = min(horas, float(mo.get("horas", 1)) - float(x["horas"]) + 0.001)
            x["horas"] = float(x["horas"]) + pon
            horas -= pon
            if x["horas"] >= float(mo.get("horas", 1)):
                recibo = EC.preparar(self.p, x, l)
                x["horas"], x["hechas"] = 0.0, int(x.get("hechas", 0)) + 1
                hechas[x["modelo"]] = hechas.get(x["modelo"], 0) + 1
                self.p.j.stats["armas_fabricadas"] = self.p.j.stats.get("armas_fabricadas", 0) + 1
                if st.destino.get(x["modelo"]) == "banda" and hasattr(self.p, "sis"):
                    self.p.sis.arsenal.meter(x["modelo"], 1, quien=tr("tu taller"))
                else:
                    self._cambia(x["modelo"], 1)
                EC.confirmar(self.p, recibo)
                if x["hechas"] >= int(x["n"]):
                    st.cola.pop(0)
        if hechas:
            cosas = ", ".join(tr("{n} de {m}").format(n=n, m=self.nombre_modelo(k)) + (tr(", al armero") if st.destino.get(k) == "banda" else "") for k, n in hechas.items())
            avisos.insert(0, AJ.frase("frases_hecho", cosas=cosas, total=sum(int(v) for v in st.stock.values())))
        if "turno_noche" in st.mejoras and AJ("calor_turno"):
            arm["calor"] = float(arm.get("calor", 0.0)) + AJ("calor_turno") * sum(int(m.get("calor", 0)) for m in mejoras() if m["id"] in st.mejoras)
        return avisos

    # ------------------------------------------------------------------ los pedidos
    def reservar(self, pedido):
        """Al entregar un pedido (imperio.arm_entregar): None si va como antes; False si no hay de ese modelo; True si se apartan."""
        if not activo(self.p):
            return None
        self.sincronizar()
        st = self.j.taller_armas
        mid, n = pedido.get("arma"), int(pedido.get("n", 0))
        if int(st.stock.get(mid, 0)) < n:
            return False
        st.stock[mid] = int(st.stock[mid]) - n
        if st.stock[mid] <= 0:
            st.stock.pop(mid)
        return True

    def falta_txt(self, pedido):
        tiene = int(self.j.taller_armas.stock.get(pedido.get("arma"), 0))
        return tr("{banda} quiere {n} de {m} y tienes {t}. Encárgalas al banco del taller.").format(banda=pedido.get("banda", ""), n=pedido.get("n", 0),
                                                                                                    m=self.nombre_modelo(pedido.get("arma")), t=tiene)

    def factor_precio(self, pedido):
        if not activo(self.p):
            return 1.0
        fiel = min(AJ("fiel_max"), AJ("fiel_pct") * int(self.j.taller_armas.clientes.get(pedido.get("banda", ""), 0)))
        return 1.0 + (self.calidad() * AJ("calidad_pct") + fiel) / 100.0

    def vendido(self, pedido):
        """Cobrado el pedido: un cliente que repite y una banda más armada."""
        st = self.j.taller_armas
        banda, n = pedido.get("banda", ""), int(pedido.get("n", 0))
        st.clientes[banda] = int(st.clientes.get(banda, 0)) + 1
        st.armadas[banda] = int(st.armadas.get(banda, 0)) + n
        st.ventas.append(tr("Día {d}: {n} de {m} a {b}").format(d=self.p.dia, n=n, m=self.nombre_modelo(pedido.get("arma")), b=banda))
        del st.ventas[:-AJ.entero("historial")]
        if activo(self.p) and AJ("fuerza_por_arma") and hasattr(self.p, "rec_banda") and banda:
            try:
                b = self.p.rec_banda(banda)
                b["fuerza"] = round(min(100.0, float(b.get("fuerza", 0)) + n * AJ("fuerza_por_arma")), 1)
                self.p.decir(AJ.frase("frases_arma_banda", banda=banda))
            except (AttributeError, KeyError, IndexError, TypeError, ValueError):      # (sin reconquista, no pasa nada)
                pass

    def vender_suelto(self, k):
        """Las sueltas salen de los modelos de los que más hay (imperio.arm_vender_suelto)."""
        if not activo(self.p):
            return
        self.sincronizar()
        st = self.j.taller_armas
        for _ in range(k):
            if not st.stock:
                break
            mid = max(st.stock, key=lambda m: int(st.stock[m]))
            st.stock[mid] = int(st.stock[mid]) - 1
            if st.stock[mid] <= 0:
                st.stock.pop(mid)

    # ------------------------------------------------------------------ el menú
    def menu(self, l):
        p, app = self.p, self.p.app
        st = self.j.taller_armas

        def hablar(t):
            app.decir(t, True)
            m.refrescar(False)

        def menu_encargar():
            def cuantas(mid):
                def g():
                    mx = self.maximo(mid)
                    ops2 = [Opcion(tr("{n}").format(n=n), lambda n=n: (app.cerrar(mm2), app.cerrar(mm), hablar(self.encargar(mid, n))), ayuda=tr("Cuántas armas de este modelo encargas al banco del taller.")) for n in (1, 2, 3, 5, 10)]
                    if mx:
                        ops2.insert(0, Opcion(tr("Todas las que dé el material: {n}").format(n=mx), lambda: (app.cerrar(mm2), app.cerrar(mm), hablar(self.encargar(mid, mx))), ayuda=tr("Encargas todas las armas de este modelo que dé el material que tienes.")))
                    ops2.append(Opcion(tr("Volver"), lambda: app.cerrar(mm2), ayuda=tr("Vuelve atrás. También sirve Escape.")))
                    mm2 = Menu(app, tr("¿Cuántas de {m}?").format(m=self.nombre_modelo(mid)), ops2)
                    app.abrir(mm2)
                return g
            ops1 = []
            for mo in modelos(p):
                if mo["id"] in p.armas_d and PA.disponible_arma(p, mo["id"]):
                    ops1.append(Opcion(tr("{m}, {cat}: {mat} lotes de material y {h} horas de banco cada una").format(m=self.nombre_modelo(mo["id"]), cat=mo.get("categoria", ""),
                                                                                                                       mat=mo.get("material", 1), h=mo.get("horas", 1)),
                                       cuantas(mo["id"]), ayuda=tr("Se pone al final de la cola del banco.")))
            ops1.append(Opcion(tr("Volver"), lambda: app.cerrar(mm), ayuda=tr("Vuelve atrás. También sirve Escape.")))
            mm = Menu(app, tr("Encargar al banco"), ops1)
            app.abrir(mm)

        def menu_mejoras():
            def comprar(mj):
                def g():
                    if mj["id"] in st.mejoras or not p.pagar(int(mj.get("precio", 0))):
                        return
                    st.mejoras.append(mj["id"])
                    p.son("taller_armas_listo", cat="interfaz")
                    app.cerrar(mm)
                    hablar(tr("{n}: hecho. Ahora el banco trabaja {h} horas cada noche.").format(n=mj.get("nombre", mj["id"]), h=self.horas()))
                return g
            ops1 = [Opcion(tr("{n}: {e} euros. {d}").format(n=mj.get("nombre", mj["id"]), e=mj.get("precio", 0), d=mj.get("desc", "")) if mj["id"] not in st.mejoras
                           else tr("{n}: ya la tienes").format(n=mj.get("nombre", mj["id"])), comprar(mj), ayuda=tr("Una mejora del taller: su precio y lo que hace. Intro para encargarla.")) for mj in mejoras()]
            ops1.append(Opcion(tr("Volver"), lambda: app.cerrar(mm), ayuda=tr("Vuelve atrás. También sirve Escape.")))
            mm = Menu(app, tr("Mejoras del taller"), ops1)
            app.abrir(mm)

        def menu_existencias():
            def mover(mid, que):
                def g():
                    if int(st.stock.get(mid, 0)) <= 0:
                        return
                    self._cambia(mid, -1)
                    if que == "banda":
                        p.sis.arsenal.meter(mid, 1, quien=tr("tu taller"))
                        t = AJ.frase("frases_al_armero", n=1, modelo=self.nombre_modelo(mid))
                    else:
                        d = p.armas_d.get(mid) or {}
                        if mid in p.j.armas:
                            p.j.armas[mid]["reserva"] = int(p.j.armas[mid].get("reserva", 0)) + int(d.get("cargador", 0) or 0)
                        else:
                            p.j.armas[mid] = {"cargador": int(d.get("cargador", 0) or 0), "reserva": 0}
                        t = tr("Te llevas {m}, con un cargador.").format(m=self.nombre_modelo(mid))
                    app.cerrar(mm)
                    hablar(t)
                return g

            def destino(mid):
                def g():
                    st.destino[mid] = "taller" if st.destino.get(mid) == "banda" else "banda"
                    app.cerrar(mm)
                    hablar(tr("Las próximas de {m} irán al armero de tu banda.").format(m=self.nombre_modelo(mid)) if st.destino[mid] == "banda"
                           else tr("Las próximas de {m} se quedarán en el taller.").format(m=self.nombre_modelo(mid)))
                return g
            self.sincronizar()
            ops1 = []
            for mid, n in sorted(st.stock.items()):
                ops1 += [Opcion(tr("{m}: hay {n}. Pasar una al armero de tu banda").format(m=self.nombre_modelo(mid), n=n), mover(mid, "banda"), ayuda=tr("Pasas una de estas armas al armero de tu banda.")),
                         Opcion(tr("{m}: coger una para ti").format(m=self.nombre_modelo(mid)), mover(mid, "tu"), ayuda=tr("Te quedas con una de estas armas."))]
            for mo in modelos(p):
                if mo["id"] in p.armas_d and PA.disponible_arma(p, mo["id"]):
                    ops1.append(Opcion(tr("Lo que se haga de {m}: {d}. Intro lo cambia").format(m=self.nombre_modelo(mo["id"]),
                                                                                                 d=tr("al armero de tu banda") if st.destino.get(mo["id"]) == "banda" else tr("se queda en el taller")),
                                       destino(mo["id"]), ayuda=tr("Qué se hace con las armas de este modelo cuando salen del banco: guardarlas, venderlas o pasarlas a la banda. Intro para cambiarlo.")))
            ops1.append(Opcion(tr("Volver"), lambda: app.cerrar(mm), ayuda=tr("Vuelve atrás. También sirve Escape.")))
            mm = Menu(app, tr("Existencias y destino"), ops1)
            app.abrir(mm)

        def ops():
            lista = [Opcion(lambda: self.stock_txt(), ayuda=tr("Las armas hechas, por categoría y modelo. Los pedidos exigen su modelo.")),
                     Opcion(lambda: self.cola_txt(), ayuda=tr("Lo que tiene el banco por hacer, en orden. Cada modelo pide sus horas y su material.")),
                     Opcion(tr("Encargar al banco un modelo"), menu_encargar, ayuda=tr("Eliges el modelo y cuántas; también todas las que dé el material.")),
                     Opcion(tr("Existencias: pasar al armero de tu banda, coger una para ti y el destino de cada modelo"), menu_existencias, ayuda=tr("Las armas que ya ha hecho el taller: pasarlas al armero, coger una para ti o elegir el destino de cada modelo.")),
                     Opcion(lambda: tr("Mejoras del taller: {n} de {t}").format(n=len(st.mejoras), t=len(mejoras())), menu_mejoras,
                            ayuda=tr("Más horas de banco cada noche o más calidad, que se paga mejor.")),
                     Opcion(tr("Vaciar la cola del banco"), lambda: hablar(self.cancelar()), ayuda=tr("Quita todo lo que espera en la cola del banco del taller."))]
            if st.ventas:
                lista.append(Opcion(tr("Lo último que has vendido"), lambda: app.decir(". ".join(reversed(st.ventas[-8:])) + ".", True), ayuda=tr("Las últimas armas que has vendido del taller y a quién.")))
            lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve atrás. También sirve Escape.")))
            return lista
        m = Menu(app, tr("El banco del taller, por modelos"), ops)
        app.abrir(m)

    def opciones_lugar(self, l, Opcion):
        """La entrada en el menú del taller de armas (menus_imperio.py)."""
        if not activo(self.p):
            return []
        return [Opcion(tr("El banco por modelos: qué fabricar, existencias y mejoras"), lambda: self.menu(l),
                       ayuda=tr("Eliges qué modelos fabricar y cuántos; cada noche el banco avanza con sus horas. Los pedidos de las bandas exigen su modelo."))]


def opciones(lista_p):
    return [lista_p("taller_armas_modelos", tr("El taller de armas"),
                    {"modelos": tr("por modelos"), "antes": tr("como antes")},
                    tr("Con por modelos, que es lo de serie, en tu taller de armas eliges qué fabricar y cuántas en una cola: cada modelo pide su material y sus horas de "
                       "banco, y cada noche el banco avanza. Las armas se guardan por modelo y categoría, los pedidos de las bandas exigen su modelo, las mejoras del taller "
                       "dan más horas o más calidad, y lo que se haga de cada modelo puede ir solo al armero de tu banda. Lo que vendes a una banda la hace más fuerte. "
                       "Con como antes, el taller fabrica tres armas cada noche sin modelo y cualquiera vale para un pedido."))]
