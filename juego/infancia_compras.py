"""Compras narradas con un tutor real, sin abrir la circulación ni las cajas adultas."""
import copy
import math
import uuid
import weakref

from . import ciclo_vida as C, infancia_familia as F, infancia_pertenencias as IP, infancia_autonomia as A
from . import negocio_legalidad as NL
from .comercio_local import Solicitud
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar


@registrar
class InfanciaCompras(Subsistema):
    nombre = "infancia_compras"

    def __init__(self, p):
        super().__init__(p)
        self._pedidos = weakref.WeakKeyDictionary()
        self._confirmacion = None

    def ficha(self, actividad):
        return next((x for x in self.p.datos.get("infancia_compras", [])
                     if x.get("id") == actividad), None)

    def confirmacion(self, actividad, funcion):
        if self.ficha(actividad) is None:
            return funcion is None
        return self._confirmacion == (actividad, funcion) and callable(funcion)

    def _tutor(self):
        s = self.p.sis.infancia
        return next((r for r in F._registros(s) if r.get("id") == s.datos.get("guardian_id")
                     and F._vivo(r) and C.edad(self.p, r) >= 18
                     and r.get("salud", 100) > 0 and not r.get("cuerpo", {}).get("agonia")), None)

    def autonoma(self, actividad):
        s = self.p.sis.infancia
        ficha = next((a for a in s.reglas.opciones(s.edad) if a["id"] == actividad), {})
        return A.permitida(self.p, ficha)

    def _vigente(self, v):
        p, s = self.p, self.p.sis.infancia
        c, r = C.cuerpo(p), self._tutor()
        return (p.app.partida is p and self.j is v["jugador"] and s.activa()
                and s.datos.get("fase") == "infancia" and not s.avanzando and not c.get("muerto")
                and not c.get("desaparecido") and not c.get("agonia") and self.j.salud > 0
                and c.get("id") == v["cuerpo"] and p.mundo is v["mundo"] and p.dia == v["dia"]
                and F._hogar(s) is v["hogar"]
                and (self.j.x, self.j.y) == v["posicion"] and self.j.veh is None
                and bool(p.app.pila) and p.app.pila[-1] is v.get("menu")
                and 0 <= s.edad < 18 and self.autonoma(v["actividad"]) == v["autonoma"]
                and (v["autonoma"] or r is not None and r.get("id") == v["tutor"]
                     and r["cuerpo"].get("id") == v["tutor_cuerpo"])
                and p.lugares.get(v["lugar"].id) is v["lugar"]
                and self.ficha(v["actividad"]) == v["ficha"]
                and p.sis.comercio_local._abierto(v["lugar"]))

    def seguro(self, ficha, producto):
        if producto not in ficha.get("productos", ()) or IP.restringido(self.p, "comida", producto):
            return False
        c = self.p.sis.comercio_local
        prod = c._producto(producto)
        if prod is None:
            return False
        if any(prod.get(k) for k in ("alcohol", "cafeina", "aseo", "perfume", "sustancia", "tabaco", "droga", "adulto")):
            return False
        info = self.p.lote_info(self.p._lote_de(prod, 1))
        return bool(info and info["comestible"] and all(
            isinstance(info.get(k, 0), (int, float)) and math.isfinite(info.get(k, 0))
            and info.get(k, 0) >= 0 for k in ("hambre", "sed", "salud")))

    def contexto(self, l, solicitud):
        v = self._pedidos.get(solicitud)
        return bool(v and self._vigente(v) and solicitud.lugar is l is v["lugar"]
                    and solicitud.servicio == v["ficha"]["servicio"] and solicitud.modo == "llevar"
                    and solicitud.precios == {v["producto"]: v["precio"]}
                    and self.seguro(v["ficha"], v["producto"])
                    and self.p.producto(v["producto"]) == v["ficha_producto"])

    def autoriza(self, l, solicitud, servicio, producto, cantidad, modo):
        v = self._pedidos.get(solicitud)
        return bool(v and self.contexto(l, solicitud) and servicio == v["ficha"]["servicio"]
                    and producto == v["producto"] and type(cantidad) is int and cantidad == v["cantidad"]
                    and modo == "llevar")

    def entrega(self, solicitud):
        """Solo el pedido infantil vigente puede cambiar la bolsa por la cocina de casa."""
        v = self._pedidos.get(solicitud)
        return v["hogar"] if v and v["cantidad"] > 1 else None

    def _opcion(self, v, oferta):
        cantidad, usado = 1, False
        producto = self.p.producto(oferta["id"])
        oferta = dict(oferta, ficha_producto=copy.deepcopy(producto))

        def texto():
            if cantidad == 1:
                return tr("Comprar {nombre}: {precio}. Quedan {n}.").format(
                    nombre=oferta["nombre"], precio=euros(oferta["precio"]), n=oferta["disponibles"])
            return tr("Comprar {nombre}: {cantidad} unidades para casa por {precio}. Quedan {n}.").format(
                nombre=oferta["nombre"], cantidad=cantidad, precio=euros(cantidad * oferta["precio"]),
                n=oferta["disponibles"])

        def ajustar(delta):
            nonlocal cantidad
            if not usado and self._vigente(v):
                cantidad = max(1, min(oferta["maximo"], cantidad + delta))

        def comprar(n):
            nonlocal usado
            if usado or not self._vigente(v):
                return
            usado = True
            self.comprar(v, oferta, n)

        ayuda = tr("Izquierda y derecha cambian la cantidad. Intro compra. Mayúsculas más Intro permite escribir la cantidad. Una unidad va a tu bolsa. Dos o más van a la cocina familiar. Cada unidad adicional aumenta la confianza de quienes viven contigo, incluso si compras dulces.")
        return Opcion(texto, lambda: comprar(cantidad), ajuste=ajustar, varios=comprar, callado=True,
                      ayuda=ayuda + " " + self.p.producto_ayuda(producto))

    def abrir(self, actividad, origen):
        p, s = self.p, self.p.sis.infancia
        ficha, tutor = self.ficha(actividad), self._tutor()
        autonoma = self.autonoma(actividad)
        if (not ficha or tutor is None and not autonoma or not s.activa() or s.avanzando
                or not p.app.pila or p.app.pila[-1] is not origen
                or p.app.partida is not p or C.edad(p) >= 18):
            p.decir(tr("Esta compra necesita un familiar adulto disponible para acompañarte."), True)
            return False
        prueba = s.reglas.realizar(s.datos_actividad(), s.edad, actividad, p.dia, acierto=False)
        l = p.lugares.get(ficha.get("lugar"))
        actividad_nativa = next((a for a in s.reglas.opciones(s.edad) if a["id"] == actividad), {})
        if (not prueba["ok"] or s.motivo_lugar(actividad) or l is None
                or actividad_nativa.get("lugar") != l.id or not p.sis.comercio_local._abierto(l)):
            return False
        v = dict(actividad=actividad, ficha=copy.deepcopy(ficha), lugar=l, jugador=self.j,
                 cuerpo=C.cuerpo(p)["id"], autonoma=autonoma, tutor=tutor["id"] if tutor and not autonoma else None,
                 tutor_cuerpo=tutor["cuerpo"]["id"] if tutor and not autonoma else None,
                 mundo=p.mundo, posicion=(self.j.x, self.j.y), hogar=F._hogar(s), dia=p.dia)
        def opciones():
            if not self._vigente(v):
                return []
            return [self._opcion(v, o) for o in p.sis.comercio_local.ofertas(l, ficha["servicio"], "llevar")
                    if self.seguro(ficha, o["id"])]
        menu = Menu(p.app, (tr("Compras por tu cuenta en {lugar}. Tienes {dinero}.") if autonoma else tr("Compras acompañadas en {lugar}. Tienes {dinero}.")).format(
            lugar=l.nombre, dinero=euros(self.j.dinero)), opciones,
            intro=(tr("Puedes comprar por tu cuenta. Regresas a casa después de la visita narrada; se mantienen las restricciones escolares demostradas y los productos y acciones para adultos siguen bloqueados.") if autonoma else tr("Tu familiar te acompaña y regresas a casa después de comprar. Esta visita es narrada; no abre la exploración libre ni las acciones adultas.")))
        v["menu"] = menu
        menu._infancia_jugador = self.j
        menu._compra_infantil = v
        p.app.abrir(menu)
        return True

    def comprar(self, v, oferta, cantidad=1):
        if not self._vigente(v):
            return False
        p, s, c = self.p, self.p.sis.infancia, self.p.sis.comercio_local
        producto, precio = oferta["id"], oferta["precio"]
        actual = next((o for o in c.ofertas(v["lugar"], v["ficha"]["servicio"], "llevar")
                       if o["id"] == producto), None)
        if (type(cantidad) is not int or not 1 <= cantidad <= oferta["maximo"]
                or not self.seguro(v["ficha"], producto) or actual is None or actual["maximo"] < cantidad
                or actual["precio"] != precio or p.producto(producto) != oferta["ficha_producto"]
                or self.j.dinero < precio * cantidad or (cantidad == 1 and p.encima_cabe(1) < 1)
                or (cantidad > 1 and (v["hogar"] is None or
                    p.sitio_cabe(v["hogar"], actual["info"]["sitio"], cantidad) < cantidad))):
            p.app.son("error")
            p.decir(tr("Revisa la cantidad, el precio, el dinero, las existencias y el espacio en casa o en tu bolsa. No se ha comprado nada."), True)
            v["menu"].refrescar(False)
            return False
        resultado = {}
        def confirmar():
            if not self._vigente(v):
                return False
            pedido = Solicitud(uuid.uuid4().hex, self.j, v["cuerpo"], p.mundo, v["lugar"],
                               c.negocio(v["lugar"]), None, v["menu"], lambda: self._vigente(v),
                               v["ficha"]["servicio"], "llevar", {producto: precio}, c.datos, NL.firma(p, v["lugar"]))
            self._pedidos[pedido] = dict(v, producto=producto, precio=precio, cantidad=cantidad,
                                         ficha_producto=oferta["ficha_producto"])
            try:
                resultado.update(c.comprar(v["lugar"], pedido.servicio, producto, cantidad=cantidad, solicitud=pedido))
                if resultado["ok"] and cantidad > 1:
                    resultado["texto"] += " " + tr("Guardas la compra en la cocina para toda la familia.")
                    if F.aportar(s, resultado["cantidad"] - 1):
                        resultado["texto"] += " " + tr("Tu familia confía más en ti.")
                return resultado["ok"]
            finally:
                self._pedidos.pop(pedido, None)
        self._confirmacion = (v["actividad"], confirmar)
        try:
            actividad = s.realizar(v["actividad"], confirmar=confirmar)
        finally:
            self._confirmacion = None
        if self._vigente(v):
            if actividad["ok"]:
                p.app.cerrar(v["menu"])
                p.decir(tr(actividad["texto"]) + " " + resultado["texto"], True)
            else:
                p.decir(resultado.get("texto") or tr("La compra se interrumpió. No recibes objetos ni progreso anual."), True)
                v["menu"].refrescar(False)
        return actividad["ok"]
