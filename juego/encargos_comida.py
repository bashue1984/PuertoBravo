"""Encargos de comida: te piden unas raciones de un plato para dentro de unas horas, y las cocinas tú (foro).

- Te los hacen los restaurantes que no dan abasto, los clubes, el hospital, los hoteles y quien prepara un acto: un plato de tus
  recetas, cuántas raciones, para cuándo y lo que pagan. Llegan al móvil, y se aceptan o se rechazan allí, en Por contestar
  o en Encargos de comida.
- Se cocinan con la cocina de siempre: en casa, receta a receta (compra.py, cocina_pasos.py), y desde el menú de la cocina
  apartas las raciones; o en la cocina de un negocio tuyo, todas de una vez, con el género que haya (cocina_negocios.py).
- Al entregarlos pagan según cómo han salido: de categoría, más; quemado, mucho menos. Tarde, menos; y si no llegas, nada.
- Cada cliente se acuerda: quien queda contento vuelve a llamar y paga algo más; quien no, llama menos.

Solo en tu partida, sin conexión. Los números, las frases y los clientes, en cocina_negocios.json y en el editor.
Subsistema p.sis.encargos_comida; lo que guarda, en j.encargos_comida (estado_cocina_negocios.py).
"""
import random

from . import cocina_pasos, compra, encuentros, venta_lugares
from .ajustes import Ajustes, quien_es
from .clientela import _minuto
from .cocina_negocios import junta, num
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .peticion import Peticion
from .subsistemas import Subsistema, registrar

MODOS = ("normal", "pocos", "no")

AJ = Ajustes("ajuste_encargos_comida", {
    "abre": 9, "cierra": 21, "prob_hora": 5, "pocos_pct": 35, "maximo": 3, "contestar_horas": 8, "raciones_nivel": 2, "pago_base": 5, "pago_ingredientes": 3,
    "nota_bien": 70, "nota_especial": 100, "nota_quemado": 20, "pago_minimo_pct": 40, "pago_nota_pct": 80, "margen_horas": 3, "tarde_pct": 60, "parcial_pct": 70,
    "fama_bien": 12, "fama_mal": 15, "fama_falla": 25, "fama_pago_pct": 30, "minutos_racion": 3, "prestigio": 1,
}, {
    "frases_llega": [tr("Encargo de comida de {cliente}, en {lugar}: {n} raciones de {plato} en {horas} horas. Pagan {euros}, según cómo salgan.")],
    "frases_acepta": [tr("Aceptas: {n} raciones de {plato} para {lugar}. Cocínalas en casa o en un negocio tuyo con cocina.")],
    "frases_rechaza": [tr("Dices que no puedes. Ya llamarán a otra persona.")],
    "frases_dejas": [tr("Dejas el encargo de {lugar}. No les hace ninguna gracia.")],
    "frases_apartas": [tr("Apartas {n} raciones para {lugar}. Llevas {hay} de {total}.")],
    "frases_cocinas_bien": [tr("Salen {n} raciones de {plato}, listas para llevar.")],
    "frases_cocinas_especial": [tr("Salen {n} raciones de {plato}, de categoría. Listas para llevar.")],
    "frases_cocinas_quemado": [tr("Salen {n} raciones de {plato}, algo quemadas. Puedes llevarlas, pero pagarán menos.")],
    "frases_entrega_especial": [tr("{cliente} prueba {plato} y pide repetir. Te pagan {euros}."), tr("En {lugar} no queda ni una miga. Te pagan {euros}.")],
    "frases_entrega_bien": [tr("Entregas {n} raciones en {lugar}. Todo correcto: {euros}.")],
    "frases_entrega_mal": [tr("En {lugar} ponen mala cara al probarlo. Te pagan {euros} y poco más.")],
    "frases_tarde": [tr("Llegas tarde, y lo descuentan.")],
    "frases_parcial": [tr("Faltan {n} raciones, y también lo descuentan.")],
    "frases_falla": [tr("No llegaste con las raciones de {plato} para {lugar}. Han tenido que apañarse sin ti.")],
    "frases_recuerda": [tr("Queda una hora para entregar las raciones de {plato} en {lugar}.")],
}, cero=("prob_hora", "pocos_pct", "raciones_nivel", "pago_base", "pago_minimo_pct", "margen_horas", "fama_bien", "fama_mal", "fama_falla", "fama_pago_pct", "minutos_racion",
         "prestigio"))

CLIENTES_SERIE = [
    {"id": "restaurante", "nombre": tr("la cocina de un restaurante"), "tipos": ["comida", "pizzeria"], "minimo": 6, "maximo": 14, "horas_min": 8, "horas_max": 20,
     "pago_pct": 100, "peso": 3, "recetas": []},
    {"id": "bar", "nombre": tr("un bar con la cocina averiada"), "tipos": ["bar", "taberna"], "minimo": 5, "maximo": 12, "horas_min": 6, "horas_max": 14, "pago_pct": 95,
     "peso": 3, "recetas": ["tortilla", "tortilla_patata_cebolla", "bocadillo_atun", "patatas_pimenton", "mejillones_vinagre", "migas", "chorizo_sidra"]},
    {"id": "club", "nombre": tr("quien lleva el club"), "tipos": ["club"], "minimo": 8, "maximo": 18, "horas_min": 6, "horas_max": 12, "pago_pct": 125, "peso": 2,
     "recetas": ["hamburguesas", "pizza_casera", "tortilla", "bocadillo_encurtidos", "tabla_quesos_miel"]},
    {"id": "hospital", "nombre": tr("la cocina del hospital"), "tipos": ["hospital"], "minimo": 8, "maximo": 20, "horas_min": 10, "horas_max": 24, "pago_pct": 90, "peso": 2,
     "prestigio": 2, "recetas": ["crema_verduras_caldo", "merluza_plancha", "menestra", "arroz_pollo", "lentejas", "arroz_verduras", "gazpacho"]},
    {"id": "hotel", "nombre": tr("la dirección del hotel"), "tipos": ["hotel"], "minimo": 6, "maximo": 16, "horas_min": 10, "horas_max": 24, "pago_pct": 115, "peso": 2,
     "recetas": []},
    {"id": "evento", "nombre": tr("quien prepara una fiesta"), "tipos": ["club_deportivo", "feria", "bolera", "cine"], "minimo": 10, "maximo": 22, "horas_min": 14,
     "horas_max": 30, "pago_pct": 120, "peso": 2, "recetas": ["paella", "tarta_fruta", "tortilla", "pizza_casera", "arroz_con_leche", "hamburguesas"]},
    {"id": "solidario", "nombre": tr("la gente del comedor solidario"), "tipos": ["ong"], "minimo": 8, "maximo": 20, "horas_min": 10, "horas_max": 24, "pago_pct": 60, "peso": 1,
     "prestigio": 4, "recetas": ["lentejas", "potaje", "macarrones", "arroz_pollo", "guiso_garbanzos", "sopa_ajo"]},
]


def _ahora(p):
    return _minuto(p)


def _abre(p, l, minuto):
    """Si se puede entrar en un sitio en ese minuto, con los horarios de los locales (encuentros.local_abierto, pero a otra hora)."""
    h = encuentros.horario_local(p, l) if encuentros.modo(p) == "todo" else None
    if h is None:
        return True
    abre, cierra, cierra_dias = h
    dia, reloj = divmod(int(minuto), 1440)
    ds = (encuentros.dia_semana(p) + dia - p.dia) % 7
    if cierra < abre or cierra > 24:                             # de madrugada, lo que abrió ayer sigue abierto hasta su hora
        if reloj < (cierra % 24) * 60:
            return (ds - 1) % 7 not in cierra_dias
        return ds not in cierra_dias and reloj >= abre * 60
    return ds not in cierra_dias and abre * 60 <= reloj < cierra * 60


class PasosEncargo(cocina_pasos.CocinaPasos):
    """Cocinar un encargo entero en la cocina de tu negocio, con los pasos de siempre."""

    def __init__(self, p, l, e, receta):
        super().__init__(p, None, receta)
        self.l, self.e = l, e

    def _servir(self, delante=""):
        if self.hecho:
            return
        self.hecho = True
        txt = self.p.sis.encargos_comida.terminar(self.l, self.e, self.mano(), self.rng)
        self.texto = " ".join(x for x in (delante, txt) if x)
        self.app.cerrar(self)


@registrar
class EncargosComida(Subsistema):
    nombre = "encargos_comida"

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)

    def st(self):
        return self.j.encargos_comida

    def modo(self):
        v = self.p.cfg["encargos_comida"]
        return v if v in MODOS and not self.p.en_servidor else "no"

    def si(self):
        return self.modo() != "no"

    def clientes(self):
        return [x for x in self.p.datos.get("clientes_encargo") or [] if isinstance(x, dict) and x.get("id") and x.get("nombre") and x.get("tipos")] or CLIENTES_SERIE

    def cliente(self, ident):
        return next((x for x in self.clientes() if x["id"] == ident), {})

    def receta(self, ident):
        return next((r for r in compra.recetas(self.p) if r["id"] == ident), None)

    def lista(self, aceptados=None):
        """Los encargos que siguen en pie: su sitio y su receta existen."""
        return [e for e in self.st().lista if self.receta(e["receta"]) is not None and self.p.lug(e["lugar"]) is not None
                and (aceptados is None or bool(e.get("aceptado")) == aceptados)]

    def _kw(self, e):
        l = self.p.lug(e["lugar"])
        return {"cliente": self.cliente(e["cliente"]).get("nombre", ""), "lugar": l.nombre, "n": e["n"], "plato": self.receta(e["receta"])["nombre"].lower(),
                "euros": euros(e["pago"])}

    # ------------------------------------------------------------------ llegan
    def _al_tiempo(self, minutos, dt=0.0):
        ahora = _ahora(self.p)
        hora, st = ahora // 60, self.st()
        if st.ultima == hora:
            return
        st.ultima = hora
        self._vencen(ahora)
        if self.si() and AJ("abre") <= hora % 24 < AJ("cierra") and not self.p.mision:
            prob = AJ("prob_hora") * (AJ("pocos_pct") / 100.0 if self.modo() == "pocos" else 1.0)
            if len(st.lista) < AJ.entero("maximo") and random.random() * 100 < prob:
                self.nuevo()

    def nuevo(self, rng=random):
        """Llega un encargo de alguien de la localidad. Devuelve el encargo o None."""
        p, st = self.p, self.st()
        posibles = []
        for c in self.clientes():
            sitios = [l for l in p.lugares.values() if l.tipo in c["tipos"] and l.mapa == p.mundo.id and p.lugar_abierto(l) and not venta_lugares.es_tuyo(p, l)
                      and all(e["lugar"] != l.id for e in st.lista)]
            recetas = [r for r in compra.recetas(p) if not c.get("recetas") or r["id"] in c["recetas"]]
            peso = num(c, "peso", 1) * max(0.1, 1 + num(st.fama, c["id"]) / 100.0)
            if sitios and recetas and peso > 0:
                posibles.append((peso, c, sitios, recetas))
        if not posibles:
            return None
        _, c, sitios, recetas = rng.choices(posibles, weights=[x[0] for x in posibles])[0]
        r, l = rng.choice(recetas), rng.choice(sitios)
        a = max(1, int(num(c, "minimo", 5)))
        n = rng.randint(a, max(a, min(int(num(c, "maximo", 10)), a + 1 + AJ.entero("raciones_nivel") * compra.nivel_cocina(p))))
        b = max(1, int(num(c, "horas_min", 8)))
        horas = rng.randint(b, max(b, int(num(c, "horas_max", 20))))
        horas = next((h for h in range(horas, horas + 72) if _abre(p, l, _ahora(p) + h * 60) and _abre(p, l, _ahora(p) + h * 60 - 60)), None)
        if horas is None:                                        # que esté abierto cuando lo esperan, y la hora de antes
            return None
        st.num += 1
        e = {"uid": str(st.num), "cliente": c["id"], "lugar": l.id, "receta": r["id"], "n": n, "pago": self.precio(c, r) * n,
             "hasta": _ahora(p) + horas * 60, "contestar": _ahora(p) + min(horas, AJ.entero("contestar_horas")) * 60, "aceptado": False, "listo": []}
        st.lista.append(e)
        t = AJ.frase("frases_llega", rng, horas=horas, **self._kw(e))
        p.son("movil", cat="interfaz", vol=0.6)
        p.decir(t)
        p.sis.movil.peticion(t, self.nombre, e["uid"])
        return e

    def precio(self, c, r):
        """Lo que pagan por ración: los ingredientes, tu trabajo, y algo más si ya te conocen y les gusta cómo cocinas."""
        ing = sum(num(self.p.producto(i), "precio", 1) for i in r["ingredientes"]) / max(1.0, num(r, "raciones", 1))
        fama = max(0.0, num(self.st().fama, c["id"])) / 100.0 * AJ("fama_pago_pct") / 100.0
        return max(1, int(round((AJ("pago_base") + ing * AJ("pago_ingredientes")) * num(c, "pago_pct", 100) / 100.0 * (1 + fama))))

    def _vencen(self, ahora):
        for e in list(self.st().lista):
            if e not in self.lista():
                self.st().lista.remove(e)                      # de un mod que ya no está
            elif not e.get("aceptado"):
                if ahora >= e["contestar"]:
                    self._quitar(e, tr("No contestaste a tiempo."))
            elif ahora >= e["hasta"] + AJ("margen_horas") * 60:
                t = AJ.frase("frases_falla", **self._kw(e))
                self._quitar(e, t)
                self._fama(e, -AJ("fama_falla"))
                self._stat("fallados", 1)
                self.p.sis.movil.notificar(t)
                self.p.decir(t)
            elif not e.get("dicho") and ahora >= e["hasta"] - 60:
                e["dicho"] = True
                self.p.decir(AJ.frase("frases_recuerda", **self._kw(e)))

    def _quitar(self, e, estado=""):
        if e in self.st().lista:
            self.st().lista.remove(e)
        self.p.sis.movil.resuelta(self.nombre, e["uid"], estado)

    def _fama(self, e, n):
        f = self.st().fama
        f[e["cliente"]] = max(-100, min(100, int(f.get(e["cliente"], 0)) + int(n)))

    def _stat(self, que, n):
        s = self.st()
        s.stats = dict(s.stats or {}, **{que: int((s.stats or {}).get(que, 0)) + int(n)})

    # ------------------------------------------------------------------ contestar
    def aceptar(self, e):
        e["aceptado"] = True
        self.p.sis.movil.resuelta(self.nombre, e["uid"], tr("Aceptado."))
        return AJ.frase("frases_acepta", **self._kw(e))

    def rechazar(self, e):
        t = AJ.frase("frases_rechaza")
        self._quitar(e, tr("Rechazado."))
        return t

    def dejar(self, e):
        t = AJ.frase("frases_dejas", **self._kw(e))
        self._fama(e, -AJ("fama_mal"))
        self._quitar(e, t)
        return t

    def por_contestar(self):
        return [Peticion("encargo_comida:" + e["uid"], self.texto(e), tr("Las cocinas en casa o en un negocio tuyo con cocina, y las llevas. Pagan según cómo salgan."),
                         aceptar=(tr("Aceptar el encargo"), lambda e=e: self.aceptar(e), tr("Queda en la agenda, con su hora.")),
                         rechazar=(tr("Rechazarlo"), lambda e=e: self.rechazar(e), tr("No pasa nada: llamarán a otra persona."))) for e in self.lista(False)]

    def abrir_peticion(self, ref, al_resolver=None):
        """Intro en Notificaciones."""
        e = next((e for e in self.lista(False) if e["uid"] == str(ref)), None)
        if e is None:
            return False
        self.menu_encargo(e, al_resolver)
        return True

    def horas_txt(self, e):
        m = e["hasta"] - _ahora(self.p)
        if m <= 0:
            return tr("ya vas tarde")
        return tr("quedan {n} minutos").format(n=m) if m < 120 else tr("quedan {n} horas").format(n=m // 60)

    def hechas(self, e):
        return sum(int(x["n"]) for x in e["listo"])

    def texto(self, e):
        k = self._kw(e)
        t = tr("{n} raciones de {plato} para {lugar}, {euros}, {tiempo}").format(n=k["n"], plato=k["plato"], lugar=k["lugar"], euros=k["euros"], tiempo=self.horas_txt(e))
        return t + (". " + tr("Tienes {a} de {b} listas").format(a=self.hechas(e), b=e["n"]) if e.get("aceptado") else "")

    def menu_encargo(self, e, al_resolver=None):
        app = self.p.app

        def hacer(fn):
            def f():
                app.cerrar(m)
                t = fn(e)
                if al_resolver is not None:
                    al_resolver()
                app.decir(t, True)
            return f

        def ops():
            r = self.receta(e["receta"])
            ops = [Opcion(lambda: self.texto(e), lambda: app.decir(self.p.receta_txt(r), True), ayuda=tr("Intro dice la receta: lo que lleva y cuántas raciones salen cada vez."))]
            if e.get("aceptado"):
                ops += [Opcion(tr("Poner el GPS hacia {lugar}").format(lugar=self._kw(e)["lugar"]), lambda: self.p.gps_a_lugar(self.p.lug(e["lugar"]), desvio=True), callado=True,
                               ayuda=tr("Te guía al sitio donde se entrega.")),
                        Opcion(tr("Dejar el encargo"), hacer(self.dejar), callado=True, ayuda=tr("No lo haces. A quien te lo pidió no le gustará, y llamará menos."))]
            else:
                ops += [Opcion(tr("Aceptar el encargo"), hacer(self.aceptar), callado=True, ayuda=tr("Las cocinas en casa o en un negocio tuyo con cocina, y las llevas a su hora.")),
                        Opcion(tr("Rechazarlo"), hacer(self.rechazar), callado=True, ayuda=tr("No pasa nada: llamarán a otra persona."))]
            return ops + [Opcion(tr("Volver"), lambda: app.cerrar(m))]
        m = Menu(app, tr("Encargo de comida"), ops)
        app.abrir(m)
        return m

    def menu(self):
        app = self.p.app

        def ops():
            return [Opcion((lambda e=e: self.texto(e)), (lambda e=e: self.menu_encargo(e, lambda: m.refrescar(False))),
                           ayuda=tr("Intro para ver la receta, aceptarlo, ir o dejarlo.")) for e in self.lista()] + [Opcion(tr("Volver"), lambda: app.cerrar(m))]
        m = Menu(app, tr("Encargos de comida"), ops)
        app.abrir(m)
        return m

    def opciones_movil(self, Opcion_):
        n = len(self.lista())
        if not n:
            return []
        return [Opcion_(lambda: tr("Encargos de comida: {n}").format(n=len(self.lista())), self.menu,
                        ayuda=tr("Las raciones que te han pedido, para cuándo y cuántas tienes listas."))]

    def agenda(self):
        """[(uid, minuto, texto, lugar)] para la agenda del móvil."""
        return [(e["uid"], e["hasta"], tr("Entregar {n} raciones de {plato} en {lugar}").format(**{k: v for k, v in self._kw(e).items() if k in ("n", "plato", "lugar")}), e["lugar"])
                for e in self.lista(True)]

    # ------------------------------------------------------------------ cocinarlo
    def _nota(self, mano):
        return AJ.entero("nota_especial" if mano > 0 else "nota_quemado" if mano < 0 else "nota_bien")

    def _para_apartar(self, casa, e):
        p = self.p
        return [(lista, x) for lista in (p.despensa(casa), p.encima()) for x in lista
                if x.get("plato") == e["receta"] and not (int(x.get("cad") or 0) and p.dia > int(x["cad"]))]

    def opciones_cocina(self, casa, refrescar):
        """En la cocina de tu casa: apartar para un encargo lo que has cocinado (menus_cocina.py)."""
        ops = []
        for e in self.lista(True):
            falta = e["n"] - self.hechas(e)
            hay = sum(int(x["n"]) for _, x in self._para_apartar(casa, e))
            if falta > 0 and hay > 0:
                ops.append(Opcion(tr("Apartar para el encargo de {lugar}: {n} raciones de {plato}").format(lugar=self._kw(e)["lugar"], n=min(hay, falta), plato=self._kw(e)["plato"]),
                                  lambda e=e: (self.apartar(casa, e), refrescar()), callado=True,
                                  ayuda=tr("Van en sus cajas, aparte de lo que llevas encima. Luego las entregas en el sitio.")))
        return ops

    def apartar(self, casa, e):
        total = 0
        for lista, x in self._para_apartar(casa, e):
            n = min(int(x["n"]), e["n"] - self.hechas(e))
            if n <= 0:
                break
            e["listo"].append({"n": n, "nota": self._nota(int(num(x, "calidad"))), "cad": int(x.get("cad") or 0)})
            x["n"] = int(x["n"]) - n
            if x["n"] <= 0:
                lista.remove(x)
            total += n
        if total:
            self.p.app.son("cesta", vol=0.7)
            self.p.app.decir(AJ.frase("frases_apartas", lugar=self._kw(e)["lugar"], n=total, hay=self.hechas(e), total=e["n"]), True)
        return total

    def falta_en(self, l, e):
        """{ingrediente: raciones} que le faltan a la cocina de un negocio tuyo para lo que queda del encargo."""
        cn, quedan = self.p.sis.cocina_negocios, e["n"] - self.hechas(e)
        return {i: quedan - cn.raciones(l, i) for i in self.receta(e["receta"])["ingredientes"] if cn.raciones(l, i) < quedan}

    def opciones_negocio(self, l):
        """En un negocio tuyo con cocina: cocinar allí un encargo, entero."""
        ops, cn = [], self.p.sis.cocina_negocios
        if not cn.platos(l, True):
            return ops
        for e in self.lista(True):
            quedan = e["n"] - self.hechas(e)
            if quedan <= 0:
                continue
            k, falta = self._kw(e), self.falta_en(l, e)
            if not falta:
                ops.append(Opcion(tr("Cocinar aquí el encargo de {lugar}: {n} raciones de {plato}").format(lugar=k["lugar"], n=quedan, plato=k["plato"]),
                                  lambda e=e: self.cocinar(l, e), callado=True, ayuda=tr("Todas de una vez, con el género de esta cocina. Con Cocinar por pasos, las haces paso a paso.")))
            else:
                ops.append(Opcion(tr("Pedir lo que falta para el encargo de {lugar}: {lista}, {euros}").format(
                    lugar=k["lugar"], lista=junta(cn.nombre_ing(i) for i in falta), euros=euros(cn.coste(l, falta, True))),
                    lambda falta=falta: cn.pedir(l, falta, urgente=True), callado=True, ayuda=tr("Un pedido urgente al proveedor de este negocio. Cuando llegue, lo cocinas aquí.")))
        return ops

    def cocinar(self, l, e):
        p, r = self.p, self.receta(e["receta"])
        if self.falta_en(l, e):
            p.app.son("error")
            return p.app.decir(tr("Te falta género para hacerlo aquí."), True)
        if cocina_pasos.modo(p) != "no":
            return p.app.abrir(PasosEncargo(p, l, e, r))
        p.app.son("cocina_cortar", vol=0.8)
        return p.app.decir(self.terminar(l, e, None), True)

    def terminar(self, l, e, mano=None, rng=random):
        """El encargo, hecho en la cocina de tu negocio: gasta el género, pasa el rato y deja las raciones listas."""
        p, cn, r = self.p, self.p.sis.cocina_negocios, self.receta(e["receta"])
        quedan = e["n"] - self.hechas(e)
        if quedan <= 0 or self.falta_en(l, e):
            return tr("Te falta género para hacerlo aquí.")
        cal = cn.gastar_ingredientes(l, r["ingredientes"], quedan)
        if mano is None:                                         # sin pasos, sale según tu práctica, como en casa
            practica = max(0.0, min(100.0, num(vars(p.j), "cocina_practica")))
            dado = rng.random() * 100
            quema = compra.AJ("prob_quemado") * (1 - practica / 100.0 * compra.AJ("practica_quemado") / 100.0) if r.get("fuego", "hervir") != "no" else 0
            mano = -1 if dado < quema else 1 if dado > 100 - compra.AJ("prob_especial") - practica / 100.0 * compra.AJ("practica_especial") else 0
        nota = self._nota(mano)
        if mano >= 0 and cn.completo():
            nota = max(1, min(100, int(nota + (cal - cn.calidad_serie()) / 4.0)))       # con buen género, mejor plato
        e["listo"].append({"n": quedan, "nota": nota, "cad": p.dia + max(0, int(num(r, "caduca", 2)))})
        p.j.cocina_practica = min(100.0, float(p.j.cocina_practica or 0) + compra.AJ("practica_plato"))
        p.son("plato_servido", cat="interfaz")
        p.pasar_horas((num(r, "minutos", 20) + AJ("minutos_racion") * quedan) / 60.0)
        return AJ.frase("frases_cocinas_especial" if mano > 0 else "frases_cocinas_quemado" if mano < 0 else "frases_cocinas_bien", rng, **dict(self._kw(e), n=quedan))

    # ------------------------------------------------------------------ entregarlo
    def opciones_lugar(self, l):
        """En el sitio que lo pidió: entregar lo que lleves. Y en un negocio tuyo, cocinarlo."""
        ops = self.opciones_negocio(l) if self.p.sis.cocina_negocios.lleva(l) else []
        for e in self.lista(True):
            if e["lugar"] == l.id and self.hechas(e) > 0:
                ops.append(Opcion(tr("Entregar el encargo: {a} de {b} raciones de {plato}").format(a=self.hechas(e), b=e["n"], plato=self._kw(e)["plato"]),
                                  lambda e=e: self._entregar_menu(e), callado=True, ayuda=tr("Cobras según cómo ha salido. Si faltan raciones o vas tarde, pagan menos.")))
        return ops

    def _entregar_menu(self, e):
        self.entregar(e)
        m = self.p.app.pila[-1]
        if isinstance(m, Menu):
            m.refrescar(False)

    def entregar(self, e):
        p = self.p
        e["listo"] = [x for x in e["listo"] if not x.get("cad") or p.dia <= x["cad"]]
        n = min(e["n"], self.hechas(e))
        if n <= 0:
            p.app.son("error")
            p.app.decir(tr("Lo que traías se ha echado a perder. Tienes que cocinarlo otra vez."), True)
            return 0
        nota = sum(x["nota"] * x["n"] for x in e["listo"]) / float(self.hechas(e))
        tarde, k = _ahora(p) > e["hasta"], self._kw(e)
        pago = e["pago"] * n / float(e["n"]) * (AJ("pago_minimo_pct") + AJ("pago_nota_pct") * nota / 100.0) / 100.0
        pago *= (AJ("tarde_pct") / 100.0 if tarde else 1) * (AJ("parcial_pct") / 100.0 if n < e["n"] else 1)
        pago = max(1, int(round(pago)))
        p.dar_dinero(pago)
        clase = "especial" if nota >= (AJ("nota_especial") + AJ("nota_bien")) / 2.0 else "bien" if nota >= (AJ("nota_bien") + AJ("nota_quemado")) / 2.0 else "mal"
        bien = clase != "mal" and not tarde and n >= e["n"]
        self._fama(e, AJ("fama_bien") * (2 if clase == "especial" else 1) if bien else -AJ("fama_mal"))
        if bien:
            p.cambiar_ciudadania(num(self.cliente(e["cliente"]), "prestigio", AJ("prestigio")))
        self._stat("hechos", 1)
        self._stat("raciones", n)
        self._stat("euros", pago)
        t = AJ.frase("frases_entrega_" + clase, **dict(k, n=n, euros=euros(pago)))
        if tarde:
            t += " " + AJ.frase("frases_tarde")
        if n < e["n"]:
            t += " " + AJ.frase("frases_parcial", n=e["n"] - n)
        self._quitar(e, t)
        p.son("dinero", cat="interfaz")
        p.app.decir(quien_es(t), True)
        return pago


def opciones(lista_p):
    return [lista_p("encargos_comida", tr("Encargos de comida"),
                    {"normal": tr("de vez en cuando"), "pocos": tr("pocos"), "no": tr("no")},
                    tr("Restaurantes, clubes, el hospital, hoteles y quien prepara una fiesta te piden unas raciones de un plato para dentro de unas horas. Las cocinas en casa o en un "
                       "negocio tuyo con cocina, las llevas y pagan según cómo salgan. Llegan al móvil y puedes decir que no. Con no, no llama nadie, y los que ya tengas siguen. "
                       "Solo jugando sin conexión."))]
