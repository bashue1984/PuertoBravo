"""Compras narradas con un tutor real, sin abrir la circulación ni las cajas adultas."""
import copy
import math
import uuid
import weakref

from . import ciclo_vida as C, infancia_familia as F, infancia_pertenencias as IP, infancia_autonomia as A
from . import negocio_legalidad as NL
from .comercio_local import Solicitud
from .infancia_actividades import _resultado, anio_calendario
from .formato import euros
from . import apoyo_economico as AE
from .i18n import tr
from .menus import Menu
from .cesta_compras import CestaCompras, repartir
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

    def tienda(self, actividad):
        return actividad == "visita_jugueteria" or self.ficha(actividad) is not None

    def agotada(self, actividad):
        """Una cesta parcial cuenta para el progreso escolar, pero no completa la compra del plan."""
        datos = self.p.sis.infancia.datos
        return datos.get("compras_completas", {}).get(actividad) == anio_calendario(self.p.dia)

    def registrar_agotada(self, actividad):
        datos = self.p.sis.infancia.datos
        datos.setdefault("compras_completas", {})[actividad] = anio_calendario(self.p.dia)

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
        if not A.demostrada(self.p):
            return False
        return any(a["id"] == actividad and a.get("autonomia") is True for a in s.reglas.opciones(s.edad))

    def _vigente(self, v):
        p, s = self.p, self.p.sis.infancia
        c, r = C.cuerpo(p), self._tutor()
        avance = v.get("avance")
        if avance is None:
            if s.avanzando or v["familiar"] != bool(s.datos.get("inicio_prision")):
                return False
        elif not s.avanzando or s.datos["avance"] is not avance or avance.get("pausado"):
            return False
        return (p.app.partida is p and self.j is v["jugador"] and s.activa() and C.local(p)
                and s.datos.get("fase") == "infancia" and not c.get("muerto")
                and not c.get("desaparecido") and not c.get("agonia") and self.j.salud > 0
                and c.get("id") == v["cuerpo"] and p.mundo is v["mundo"] and p.dia == v["dia"]
                and F._hogar(s) is v["hogar"]
                and (not v["familiar"] or v["hogar"] is not None and v["hogar"].id in self.j.propiedades)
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
                    and solicitud.precios == v["precios"]
                    and all(self.seguro(v["ficha"], pid) and self.p.producto(pid) == prod
                            for pid, prod in v["productos"].items()))

    def autoriza(self, l, solicitud, servicio, pedido, modo):
        v = self._pedidos.get(solicitud)
        return bool(v and self.contexto(l, solicitud) and servicio == v["ficha"]["servicio"]
                    and pedido == v["cantidades"] and modo == "llevar")

    def familiar(self, solicitud):
        """Solo se reconoce la solicitud infantil registrada durante la confirmación."""
        v = self._pedidos.get(solicitud)
        return bool(v and v["familiar"])

    def entrega(self, solicitud, ident):
        """El pedido familiar se entrega entero en casa, incluso la última unidad."""
        v = self._pedidos.get(solicitud)
        return v["hogar"] if v and (v["familiar"] or v["cantidades"].get(ident, 0) > 1) else None

    def _caben(self, v, ofertas, cantidades):
        if v["familiar"]:
            return cantidades
        grupos = {}
        for pid, n in cantidades.items():
            sitio = ofertas[pid]["info"]["sitio"] if n > 1 else None
            grupos.setdefault(sitio, {})[pid] = n
        resultado = {}
        for sitio, productos in grupos.items():
            n = sum(productos.values())
            if sitio is None:
                huecos = self.p.encima_cabe(n)
            else:
                huecos = self.p.sitio_cabe(v["hogar"], sitio, n) if v["hogar"] is not None else 0
            resultado.update(repartir(productos, huecos))
        return resultado

    def _opcion(self, cesta, oferta, familiar):
        def texto(cantidad):
            if cantidad == 1:
                return tr("Comprar {nombre}: {precio}. Quedan {n}.").format(
                    nombre=oferta["nombre"], precio=euros(oferta["precio"]), n=oferta["disponibles"])
            return tr("Comprar {nombre}: {cantidad} unidades para casa por {precio}. Quedan {n}.").format(
                nombre=oferta["nombre"], cantidad=cantidad, precio=euros(cantidad * oferta["precio"]),
                n=oferta["disponibles"])
        ayuda = (tr("La compra familiar llega a casa. Si te falta dinero, la tienda te apunta la diferencia.") if familiar else
                 tr("Una unidad de un artículo va a tu bolsa. Dos o más van a la cocina familiar. Cada unidad adicional aumenta la confianza en casa."))
        ayuda += " " + tr("Cada unidad de comida o bebida que llega a casa aumenta un punto el bienestar de cada familiar, hasta el 100%.")
        return cesta.opcion(oferta["id"], oferta["nombre"], oferta["precio"], oferta["maximo"],
                            ayuda + " " + self.p.producto_ayuda(oferta["ficha_producto"]), etiqueta=texto)

    def _visita(self, ficha, l, tutor, autonoma, avance=None):
        p, s = self.p, self.p.sis.infancia
        return dict(actividad=ficha["id"], ficha=copy.deepcopy(ficha), lugar=l, jugador=self.j,
                    cuerpo=C.cuerpo(p)["id"], autonoma=autonoma, tutor=tutor["id"] if tutor and not autonoma else None,
                    tutor_cuerpo=tutor["cuerpo"]["id"] if tutor and not autonoma else None,
                    mundo=p.mundo, posicion=(self.j.x, self.j.y), hogar=F._hogar(s), dia=p.dia, efectivo=self.j.dinero,
                    avance=avance, familiar=avance is not None or bool(s.datos.get("inicio_prision")))

    def _ofertas(self, v):
        ficha = v["ficha"]
        return {o["id"]: dict(o, ficha_producto=copy.deepcopy(self.p.producto(o["id"])))
                for o in self.p.sis.comercio_local.ofertas(v["lugar"], ficha["servicio"], "llevar")
                if self.seguro(ficha, o["id"])}

    def abierta(self, ident, consulta):
        """El mostrador y la entrada del edificio pueden abrir a distinta hora."""
        ficha = self.ficha(ident)
        if ficha is None:
            return True
        l = consulta.lugares.get(ficha["lugar"])
        return l is not None and self.p.sis.comercio_local._abierto(l, partida=consulta)

    def automatica(self, ident, avance):
        """Una visita del plan usa el mismo reloj, tutor, existencias y recibo que la cesta manual."""
        p, s = self.p, self.p.sis.infancia
        ficha = self.ficha(ident)
        if (not ficha or not s.avanzando or avance is not s.datos["avance"] or avance.get("pausado")
                or not p.app.pila or self._confirmacion is not None):
            return _resultado(motivo="compra")
        l = p.lugares.get(ficha.get("lugar"))
        actividad = next((a for a in s.reglas.opciones(s.edad) if a["id"] == ident), None)
        if not actividad or l is None or actividad.get("lugar") != l.id:
            return _resultado(motivo="lugar_no_disponible")
        if not p.sis.comercio_local._abierto(l):
            return _resultado(motivo="lugar_cerrado")
        v = self._visita(ficha, l, self._tutor(), A.permitida(p, actividad), avance)
        v["menu"] = p.app.pila[-1]
        if not self._vigente(v):
            return _resultado(motivo="compra")
        ofertas = self._ofertas(v)
        cantidades = {pid: o["maximo"] for pid, o in ofertas.items() if o["maximo"] > 0}
        if not cantidades:
            return _resultado(motivo="agotado")
        actividad, pedido = self._tramitar(v, ofertas, cantidades)
        if actividad["ok"]:
            actividad["compra"] = pedido
        return actividad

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
        v = self._visita(ficha, l, tutor, autonoma)
        def opciones():
            if not self._vigente(v):
                return []
            ofertas = self._ofertas(v)
            cesta = CestaCompras(p.app, lambda pedido: self.comprar(v, ofertas, pedido), lambda: self._vigente(v),
                                 ajustar_todo=lambda pedido: self._caben(v, ofertas, pedido))
            return [self._opcion(cesta, o, v["familiar"]) for o in ofertas.values()] + [cesta.todo()]
        intro = (tr("Puedes comprar por tu cuenta. Regresas a casa después de la visita narrada; se mantienen las restricciones escolares demostradas y los productos y acciones para adultos siguen bloqueados.") if autonoma else tr("Tu familiar te acompaña y regresas a casa después de comprar. Esta visita es narrada; no abre la exploración libre ni las acciones adultas."))
        if v["familiar"]:
            intro += " " + tr("La compra familiar llega a casa. Si te falta dinero, la tienda te apunta la diferencia.")
        menu = Menu(p.app, (tr("Compras por tu cuenta en {lugar}. Tienes {dinero}.") if autonoma else tr("Compras acompañadas en {lugar}. Tienes {dinero}.")).format(
            lugar=l.nombre, dinero=euros(self.j.dinero)), opciones,
            intro=intro)
        v["menu"] = menu
        menu._infancia_jugador = self.j
        menu._compra_infantil = v
        p.app.abrir(menu)
        return True

    def comprar(self, v, ofertas, cantidades):
        if not self._vigente(v):
            return False
        p, c = self.p, self.p.sis.comercio_local
        actuales = {o["id"]: o for o in c.ofertas(v["lugar"], v["ficha"]["servicio"], "llevar")}
        if (not cantidades or any(type(n) is not int or pid not in ofertas or pid not in actuales
                                   or not 1 <= n <= min(ofertas[pid]["maximo"], actuales[pid]["maximo"])
                                   or not self.seguro(v["ficha"], pid) or actuales[pid]["precio"] != ofertas[pid]["precio"]
                                   or p.producto(pid) != ofertas[pid]["ficha_producto"] for pid, n in cantidades.items())
                or not v["familiar"] and (v["efectivo"] != self.j.dinero or not AE.alcanza(
                    p, sum(ofertas[pid]["precio"] * n for pid, n in cantidades.items())))
                or self._caben(v, ofertas, cantidades) != cantidades):
            p.app.son("error")
            p.decir(tr("Revisa la cantidad, el precio, el dinero, las existencias y el espacio en casa o en tu bolsa. No se ha comprado nada."), True)
            v["menu"].refrescar(False)
            return False
        actividad, resultado = self._tramitar(v, ofertas, cantidades)
        if self._vigente(v):
            if actividad["ok"]:
                p.app.cerrar(v["menu"])
                p.decir(tr(actividad["texto"]) + " " + resultado["texto"], True)
            else:
                p.decir(resultado.get("texto") or tr("La compra se interrumpió. No recibes objetos ni progreso anual."), True)
                v["menu"].refrescar(False)
        return actividad["ok"]

    def _tramitar(self, v, ofertas, cantidades):
        p, s, c = self.p, self.p.sis.infancia, self.p.sis.comercio_local
        resultado = {}
        def confirmar():
            if not self._vigente(v):
                return False
            precios = {pid: ofertas[pid]["precio"] for pid in cantidades}
            pedido = Solicitud(uuid.uuid4().hex, self.j, v["cuerpo"], p.mundo, v["lugar"],
                               c.negocio(v["lugar"]), None, v["menu"], lambda: self._vigente(v),
                               v["ficha"]["servicio"], "llevar", precios, c.datos, NL.firma(p, v["lugar"]))
            self._pedidos[pedido] = dict(v, precios=dict(precios), cantidades=dict(cantidades),
                                         productos={pid: ofertas[pid]["ficha_producto"] for pid in cantidades})
            try:
                casa = v["hogar"]
                antes = p._total(p._sanear(list(self.j.despensa.get(casa.id, ())))) if casa else 0
                if len(cantidades) == 1:
                    pid, n = next(iter(cantidades.items()))
                    resultado.update(c.comprar(v["lugar"], pedido.servicio, pid, cantidad=n, solicitud=pedido))
                else:
                    resultado.update(c.comprar_cesta(v["lugar"], pedido.servicio, cantidades, solicitud=pedido))
                if resultado["ok"] and all(cantidades.get(k, 0) == o["maximo"] for k, o in ofertas.items()):
                    self.registrar_agotada(v["actividad"])
                aportacion = sum(cantidades.values()) - (0 if v["familiar"] else len(cantidades))
                if resultado["ok"] and aportacion:
                    resultado["texto"] += " " + tr("Guardas la compra en la cocina para toda la familia.")
                    # Contar lotes recibidos antes de retirar los caducados, nunca la bolsa personal.
                    entregadas = p._total(self.j.despensa.get(casa.id, ())) - antes if casa else 0
                    if F.abastecer(s, entregadas):
                        resultado["texto"] += " " + tr("Mejora el bienestar de tu familia.")
                    if v["familiar"]:
                        p.tirar_caducado(p.despensa(v["hogar"]))
                    if resultado.get("fiado"):
                        resultado["texto"] += tr(" Debes {fiado} de fiado: se paga en el móvil, en Vida, reputación y consecuencias.").format(fiado=p.hon()["fiado"])
                    if F.aportar(s, aportacion):
                        resultado["texto"] += " " + tr("Tu familia confía más en ti.")
                return resultado["ok"]
            finally:
                self._pedidos.pop(pedido, None)
        self._confirmacion = (v["actividad"], confirmar)
        try:
            actividad = s._realizar(v["actividad"], confirmar=confirmar, avance=v["avance"])
        finally:
            self._confirmacion = None
        return actividad, resultado
