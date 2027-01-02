"""Encargar por teléfono ataúdes y flores para tu funeraria (funeraria_propia.py), sin ir hasta allí.

Desde el móvil, o al llamar al encargado de la funeraria: se elige la pieza y cuántas, y si corre prisa. Se paga al
encargarlo, con el porte, y llega al almacén en su plazo aunque estés en otra localidad. En el menú se ve lo que está por
llegar. Si la funeraria deja de ser tuya antes, te devuelven lo pagado.

Opción «Encargar ataúdes por teléfono» (ataudes_distancia): con plazo, al momento o no. Solo sin conexión, como tu
funeraria. Subsistema p.sis.ataudes_distancia; los encargos, en j.ataudes_distancia.pedidos; los números y las frases, en
negocios_ampliar.json (ajuste_ataudes_distancia).
"""
from . import carpinteria_ataudes as CA, funeraria_propia as FP
from .ajustes import Ajustes
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion, pedir_numero
from .subsistemas import Subsistema, registrar

AJ = Ajustes("ajuste_ataudes_distancia", {"plazo_horas": 24, "urgente_horas": 4, "urgente_pct": 25, "porte": 40, "tope": 20, "flores_lote": 10}, {
    "frases_pedido": [tr("Encargado para {local}: {que}, {euros}. Llega en {horas} horas.")],
    "frases_llega": [tr("Ha llegado a {local} lo que encargaste: {que}.")],
    "frases_devuelto": [tr("Lo que encargaste para la funeraria ya no tiene dónde entregarse. Te devuelven {euros}.")],
}, cero=("urgente_pct", "porte"))

FLORES = "flores"


@registrar
class AtaudesDistancia(Subsistema):
    nombre = "ataudes_distancia"

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)

    def activo(self):
        return not self.p.en_servidor and self.p.cfg["ataudes_distancia"] != "no" and self.p.sis.funeraria_propia.activa()

    def _ahora(self):
        return int(self.p.dia * 1440 + self.p.reloj)

    def _mia(self, l):
        return any(x is l or x.id == l.id for x in self.p.sis.funeraria_propia.mias())

    # ------------------------------------------------------------------ el encargo
    def que_txt(self, pid, n):
        if pid == FLORES:
            return tr("{n} ramos de flores").format(n=n)
        x = next((x for x in FP.ataudes() if x["id"] == pid), None)
        return tr("{n} de {pieza}").format(n=n, pieza=str(x["nombre"]).lower() if x else pid)

    def coste(self, pid, n, urgente=False):
        if pid == FLORES:
            uno = FP.AJ("flores_precio")
        else:
            uno = CA._n(next((x for x in FP.ataudes() if x["id"] == pid), {}), "proveedor", 500)
        return int(round(uno * n * (1 + (AJ("urgente_pct") / 100.0 if urgente else 0.0)) + AJ("porte")))

    def por_llegar(self, l, pid=None):
        return [x for x in self.j.ataudes_distancia.pedidos if x.get("local") == l.id and pid in (None, x.get("pieza"))]

    def encargar(self, l, pid, n, urgente=False):
        p = self.p
        if self.p.sis.funeraria_propia.precintada(l):
            p.app.son("error")
            p.decir(tr("{local} está precintada: ahora no puede recibir nada.").format(local=l.nombre), True)
            return False
        n, coste = int(n), self.coste(pid, int(n), urgente)
        if n <= 0 or not p.sis.pagos.pagar(coste):
            return False
        horas = 0 if p.cfg["ataudes_distancia"] == "momento" else AJ.entero("urgente_horas" if urgente else "plazo_horas")
        pedido = {"local": l.id, "pieza": pid, "n": n, "minuto": self._ahora() + horas * 60, "pagado": coste}
        if horas:
            self.j.ataudes_distancia.pedidos.append(pedido)
            p.decir(AJ.frase("frases_pedido", local=l.nombre, que=self.que_txt(pid, n), euros=euros(coste), horas=horas), True)
        else:
            self._entregar(pedido)
        return True

    def _entregar(self, x):
        p = self.p
        l = p.lug(x.get("local"))
        if l is None or not self._mia(l):
            n = int(x.get("pagado", 0))
            p.dar_dinero(n)
            return p.decir(AJ.frase("frases_devuelto", euros=euros(n)))
        if x.get("pieza") == FLORES:
            e = p.sis.funeraria_propia.estado(l)
            e["flores"] = int(e["flores"]) + int(x["n"])
        else:
            p.sis.funeraria_propia.almacenar(l, x["pieza"], int(x["n"]))
        p.son("carga_cajas", cat="interfaz", vol=0.5)
        return p.decir(AJ.frase("frases_llega", local=l.nombre, que=self.que_txt(x["pieza"], int(x["n"]))))

    def _al_tiempo(self, *_, **__):
        st = self.j.ataudes_distancia
        if not st.pedidos or self.p.en_servidor:
            return
        ahora = self._ahora()
        llegan = [x for x in st.pedidos if int(x.get("minuto", 0)) <= ahora]
        if llegan:
            st.pedidos = [x for x in st.pedidos if int(x.get("minuto", 0)) > ahora]
            for x in llegan:
                self._entregar(x)

    # ------------------------------------------------------------------ los menús
    def opciones_llamada(self, l):
        """Al llamar al encargado de tu funeraria."""
        if not self.activo() or not self._mia(l):
            return []
        return [Opcion(tr("Encargar ataúdes y flores al proveedor"), lambda: self.menu(l),
                       ayuda=tr("Por teléfono, sin ir a la funeraria. Se paga al encargarlo y llega al almacén en su plazo."))]

    def opciones_movil(self, Opcion_):
        if not self.activo():
            return []
        mias = list(self.p.sis.funeraria_propia.mias())
        return [Opcion_(tr("Encargar ataúdes y flores para {local}").format(local=l.nombre), lambda l=l: self.menu(l),
                        ayuda=tr("Llamas al proveedor de tu funeraria. Se paga al encargarlo y llega al almacén en su plazo.")) for l in mias]

    def menu(self, l):
        app = self.p.app
        fn = self.p.sis.funeraria_propia

        def texto(pid, nombre, tiene):
            camino = sum(int(x["n"]) for x in self.por_llegar(l, pid))
            t = tr("{que}. Tienes {n}").format(que=nombre, n=tiene)
            return t + (", " + tr("y {n} por llegar").format(n=camino) if camino else "")

        def ops():
            e = fn.estado(l)
            out = [Opcion(lambda x=x: texto(x["id"], x["nombre"], int(e["ataudes"].get(x["id"], 0))), lambda x=x: self.menu_cuantos(l, x["id"]),
                          ayuda=tr("{euros} cada uno, más el porte. Cada entierro de este tipo se cobra a {venta}.").format(
                              euros=euros(int(CA._n(x, "proveedor", 500))), venta=euros(int(CA._n(x, "servicio"))))) for x in FP.ataudes()]
            out.append(Opcion(lambda: texto(FLORES, tr("Ramos de flores"), int(e["flores"])), lambda: self.menu_cuantos(l, FLORES),
                              ayuda=tr("{euros} el ramo, más el porte. Se encargan de {n} en {n}.").format(euros=euros(FP.AJ.entero("flores_precio")), n=AJ.entero("flores_lote"))))
            for x in self.por_llegar(l):
                horas = max(1, -(-(int(x["minuto"]) - self._ahora()) // 60))
                out.append(Opcion(tr("Por llegar: {que}, en unas {horas} horas").format(que=self.que_txt(x["pieza"], int(x["n"])), horas=horas), ayuda=tr("Ya está pagado.")))
            return out
        m = Menu(app, tr("El proveedor de {local}. ¿Qué encargas?").format(local=l.nombre), ops)
        app.abrir(m)
        return m

    def menu_cuantos(self, l, pid):
        app = self.p.app
        lote = AJ.entero("flores_lote") if pid == FLORES else 1
        tope = AJ.entero("tope") * lote

        def elegido(n):
            if self.p.cfg["ataudes_distancia"] == "momento":
                return hacer(n, False)
            m2 = Menu(app, tr("¿Para cuándo?"), [
                Opcion(tr("Normal, en {h} horas: {euros}").format(h=AJ.entero("plazo_horas"), euros=euros(self.coste(pid, n))), lambda: (app.cerrar(m2), hacer(n, False)), callado=True,
                       ayuda=tr("El plazo de siempre.")),
                Opcion(tr("Urgente, en {h} horas: {euros}").format(h=AJ.entero("urgente_horas"), euros=euros(self.coste(pid, n, True))), lambda: (app.cerrar(m2), hacer(n, True)), callado=True,
                       ayuda=tr("Llega antes y cuesta más."))])
            app.abrir(m2)

        def hacer(n, urgente):
            if self.encargar(l, pid, n, urgente):
                app.cerrar(m)
                if isinstance(app.pila[-1], Menu):
                    app.pila[-1].refrescar(False)
        ops = [Opcion(tr("{que}: {euros} con el porte").format(que=self.que_txt(pid, k * lote), euros=euros(self.coste(pid, k * lote))), lambda k=k: elegido(k * lote), ayuda=tr("Luego eliges si corre prisa."))
               for k in (1, 2, 5, 10) if k * lote <= tope]
        ops.append(Opcion(tr("Otra cantidad"), lambda: pedir_numero(app, tr("¿Cuántos? Como mucho, {n}").format(n=tope), elegido, tope=tope), ayuda=tr("Escribes cuántos quieres.")))
        m = Menu(app, tr("¿Cuántos?"), ops)
        app.abrir(m)


def opciones(si_no, lista_p, D):
    """La opción, en Vida, reputación y consecuencias (opciones_mas.py)."""
    return [lista_p("ataudes_distancia", tr("Encargar ataúdes por teléfono"),
                    {"plazo": tr("sí, y llegan en su plazo"), "momento": tr("sí, y llegan al momento"), "no": tr("no")},
                    tr("Si tienes tu propia funeraria, encargas ataúdes y flores desde el móvil o al llamar a su encargado, sin ir hasta allí. Con lo de serie tardan unas horas, "
                       "y puedes pagar más para que lleguen antes. Con no, hay que ir a la funeraria a comprarlos, como antes. Cámbialo con las flechas izquierda y derecha."),
                    depende="funeraria_negocio")]
