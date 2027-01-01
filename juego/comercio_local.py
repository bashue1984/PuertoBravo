"""Compras presenciales con lotes nativos, existencias compartidas y caja exacta."""
import copy
import math
import uuid
import weakref
from dataclasses import dataclass

from . import ciclo_vida, equipo_especial, encuentros, familia_cuidados, trucos_robo, necesidades_npc
from . import negocio_legalidad as NL
from . import comercio_catalogo as catalogo, navegacion_interiores
from .compra import AJ as COCINA
from . import apoyo_economico as AE
from . import plantas_comerciales as PL
from .i18n import tr
from .subsistemas import Subsistema, registrar
from .suenos import regalado_a
from .trucos_supervivencia import capacidad


def _entero(n, minimo=0):
    return isinstance(n, int) and not isinstance(n, bool) and n >= minimo


def _finito(n):
    return isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n)


def _resultado(motivo="", **campos):
    textos = {
        "contexto": tr("Este pedido ya no corresponde a tu situación actual. Abre de nuevo el mostrador."),
        "pedido": tr("Ese pedido no es válido para este mostrador."),
        "precio_cambiado": tr("El precio ha cambiado. Revisa la carta y confirma un pedido nuevo."),
        "agotado": tr("No quedan suficientes unidades de ese producto."),
        "dinero": tr("No llevas dinero suficiente para este pedido."),
        "capacidad": tr("No puedes cargar con toda esta compra. Guarda algo antes."),
        "consumo": tr("Ahora no puedes consumir ese producto. No se ha cobrado el pedido."),
        "dueno": tr("Esta caja no te pertenece."),
        "vacia": tr("La caja de ventas está vacía."),
        "venta": tr("Este negocio no está en venta."),
        "servicio": tr("El servicio de mesa no terminó. No se ha cobrado ni servido el pedido."),
    }
    return dict(ok=not motivo, motivo=motivo, precio=0, cantidad=0, texto=textos.get(motivo, ""), **campos)


@dataclass(eq=False)
class Solicitud:
    ident: str
    jugador: object
    cuerpo: str
    mundo: object
    lugar: object
    edificio: object
    vehiculo: object
    menu: object
    permiso: object
    servicio: str
    modo: str
    precios: dict
    datos: object
    operacion: tuple


@registrar
class ComercioLocal(Subsistema):
    nombre = "comercio_local"

    def __init__(self, p):
        super().__init__(p)
        self._servicios = weakref.WeakKeyDictionary()

    @property
    def datos(self):
        return self.j.comercio_local.datos

    def servicios(self, l):
        return catalogo.servicios(self.p, l)

    def negocio(self, l):
        return catalogo.negocio(self.p, l)

    def es_dueno(self, l):
        n = self.negocio(l)
        return bool(n and (n.id in self.j.propiedades
                           or self.j.locales.get(n.id, {}).get("modo") == "propio"))

    def _abierto(self, l, *, partida=None):
        p = self.p if partida is None else partida
        n = self.negocio(l)
        edificio = navegacion_interiores.edificio(p, l)
        return bool(n and edificio is not None and self.negocio(edificio) is n
                    and all(p.lugar_abierto(x) and encuentros.local_abierto(p, x)[0]
                              for x in (l, n)))

    def _aqui(self, l):
        p = self.p
        if not navegacion_interiores.presente(p, l) or not self._abierto(l):
            return False
        ciclo_vida.cuerpo(p)
        return ciclo_vida.edad(p) >= 18

    def preparar(self, l):
        """Inicializa la identidad nativa antes de capturar el contexto del menú."""
        return self._aqui(l)

    def _contexto(self, l, s, *, permiso=True):
        p = self.p
        def coincide():
            cuerpo = getattr(self.j, "ciclo_vida", {}).get("jugador", {})
            return (isinstance(s, Solicitud) and s.jugador is self.j and s.mundo is p.mundo
                    and s.lugar is l and self.negocio(l) is s.edificio and s.vehiculo is self.j.veh
                    and s.operacion == NL.firma(p, s.edificio)
                    and s.cuerpo == cuerpo.get("id") and bool(p.app.pila) and p.app.pila[-1] is s.menu)
        return (coincide() and callable(s.permiso) and (not permiso or bool(s.permiso()))
                and coincide() and (self._aqui(l) or p.sis.infancia_compras.contexto(l, s)))

    def solicitud(self, l, servicio_id, modo, permiso):
        if not callable(permiso) or not permiso() or not self._aqui(l) or not self.p.app.pila:
            return None
        if modo == "caja":
            if servicio_id or not self.es_dueno(l):
                return None
            precios = {}
        elif modo == "negocio":
            oferta = self.oferta_negocio(l)
            if servicio_id or not oferta["disponible"]:
                return None
            precios = {oferta["id"]: oferta["precio"]}
        else:
            precios = {o["id"]: o["precio"] for o in self.ofertas(l, servicio_id, modo)}
            if not precios:
                return None
        s = Solicitud(uuid.uuid4().hex, self.j, ciclo_vida.cuerpo(self.p)["id"], self.p.mundo, l, self.negocio(l),
                      self.j.veh, self.p.app.pila[-1], permiso, servicio_id, modo, precios, self.datos, NL.firma(self.p, l))
        servicio = self._servicio(l, servicio_id, modo)
        if servicio is not None and modo == "comer" and servicio.get("estilo") == "mesa":
            self._servicios[s] = dict(estado="pendiente", servicio=copy.deepcopy(servicio), minutos=0.0)
        return s

    def esperar(self, l, solicitud, contexto):
        """Certifica minutos del reloj nativo; nunca cobra ni reserva existencias."""
        s = solicitud
        if not isinstance(s, Solicitud) or not callable(contexto):
            return False
        e = self._servicios.get(s)
        if e is None or e["estado"] != "pendiente" or self.p.ritmo_reloj() <= 0:
            return False
        def vigente():
            return (self._contexto(l, s, permiso=False) and bool(contexto())
                    and self._contexto(l, s, permiso=False)
                    and self._servicio(l, s.servicio, s.modo) == e["servicio"])
        if not vigente():
            e["estado"] = "cancelado"
            return False
        duracion, valida = e["servicio"]["minutos"], True
        e["estado"] = "esperando"
        def tiempo(minutos, dt=0.0):
            nonlocal valida
            valida = valida and vigente()
            if valida and _finito(minutos) and minutos > 0:
                e["minutos"] += minutos
        eventos = self.p.eventos
        eventos.escuchar("tiempo", tiempo)
        try:
            self.p.pasar_horas(duracion / 60.0)
            completa = valida and vigente() and e["minutos"] >= duracion - 1e-7
            e["estado"] = "servido" if completa else "cancelado"
            return completa
        finally:
            eventos.dejar("tiempo", tiempo)
            if e["estado"] == "esperando":
                e["estado"] = "cancelado"

    def _servido(self, s, servicio):
        if s.modo != "comer" or servicio.get("estilo") != "mesa":
            return True
        e = self._servicios.get(s)
        return bool(e and e["estado"] == "servido" and e["servicio"] == servicio)

    def _servicio(self, l, ident, modo):
        s = next((s for s in self.servicios(l) if s["id"] == ident), None)
        if (s is None or modo not in s.get("modos", ()) or modo not in ("llevar", "comer")
                or not isinstance(s.get("productos"), list) or len(set(s["productos"])) != len(s["productos"])
                or not _entero(s.get("existencias")) or not _entero(s.get("reposicion"))):
            return None
        estilo, minutos = s.get("estilo", "mostrador"), s.get("minutos", 0)
        if (estilo not in ("mostrador", "mesa", "automat") or not _entero(minutos)
                or estilo == "mesa" and not 1 <= minutos <= 60
                or estilo in ("mostrador", "automat") and minutos != 0):
            return None
        return s

    def _producto(self, pid):
        prod = self.p.producto(pid)
        if (not isinstance(prod, dict) or prod.get("id") != pid or not _entero(prod.get("caduca", 0))
                or not _finito(prod.get("precio")) or prod["precio"] < 0
                or not all(_finito(prod.get(k, 0)) for k in ("hambre", "sed", "salud", "animo", "cafeina"))):
            return None
        return prod

    def _almacen(self, s, datos=None):
        datos = self.datos if datos is None else datos
        previo = datos.get("almacenes", {}).get(s["id"])
        if previo is None:
            return dict(dia=self.p.dia, stock={pid: s["existencias"] for pid in s["productos"]})
        e = copy.deepcopy(previo)
        if not isinstance(e, dict) or not _entero(e.get("dia")) or not isinstance(e.get("stock"), dict):
            raise ValueError("invalid commerce stock")
        if not all(_entero(n) for n in e["stock"].values()):
            raise ValueError("invalid commerce quantity")
        if self.p.dia > e["dia"]:
            e["dia"] = self.p.dia
            e["stock"] = {pid: max(e["stock"].get(pid, 0), s["reposicion"]) for pid in s["productos"]}
        return e

    def ofertas(self, l, servicio_id, modo):
        s = self._servicio(l, servicio_id, modo)
        if s is None:
            return []
        stock, out = self._almacen(s)["stock"], []
        for pid in s["productos"]:
            prod = self._producto(pid)
            if prod is None:
                continue
            # Construir el lote antes de cualquier débito también valida la caducidad.
            lote = self.p._lote_de(prod, 1)
            info = self.p.lote_info(lote)
            # Los consumibles de aseo se usan desde el inventario, nunca como comida del local.
            if info is None or modo == "comer" and (not info["comestible"] or info.get("aseo") or info.get("perfume")):
                continue
            precio = self.p.precio_producto(l, prod)
            if not _entero(precio, 1):
                continue
            n = stock.get(pid, 0)
            out.append(dict(id=pid, nombre=prod["nombre"], precio=precio, disponibles=n,
                            maximo=min(n, 1) if modo == "comer" or s.get("estilo") == "automat" else n, info=info))
        return out

    def caja(self, l):
        n = self.negocio(l)
        if n is None:
            return dict(saldo=0, ventas=0, cobrado=0)
        return copy.deepcopy(self.datos.get("cajas", {}).get(n.id, dict(saldo=0, ventas=0, cobrado=0)))

    def _repetido(self, ident, firma):
        r = self.datos.get("recibos", {}).get(ident)
        if r is None:
            return None
        return copy.deepcopy(r["resultado"]) if r.get("firma") == firma else _resultado("pedido")

    def _anotar(self, ident, firma, servicio, item, cantidad, total, datos=None):
        return self._anotar_cesta(ident, firma, servicio, {item: cantidad}, total, datos)

    def _anotar_cesta(self, ident, firma, servicio, pedido, total, datos=None):
        # Todas las estructuras se preparan antes de modificar el estado visible.
        d = copy.deepcopy(self.datos if datos is None else datos)
        almacen = self._almacen(servicio, d)
        cantidad = sum(pedido.values())
        for item, unidades in pedido.items():
            almacen["stock"][item] -= unidades
        caja = copy.deepcopy(d.get("cajas", {}).get(servicio["negocio"], dict(saldo=0, ventas=0, cobrado=0)))
        caja["saldo"] += total
        caja["ventas"] += total
        r = _resultado()
        lid = servicio["negocio"]
        n = self.p.lugares.get(lid)
        if NL.convertido(self.p, n):
            r["procedencia_negocio"] = NL.procedencia(self.p, n)
            if NL.criminal(self.p, n):
                marcas = d.setdefault("ventas_delictivas", {})
                marcas[lid] = marcas.get(lid, 0) + total
        r.update(precio=total, cantidad=cantidad, recibo=ident,
                 texto=tr("Pedido pagado: {cantidad} unidades por {precio} euros.").format(cantidad=cantidad, precio=total))
        d.setdefault("almacenes", {})[servicio["id"]] = almacen
        d.setdefault("cajas", {})[servicio["negocio"]] = caja
        d.setdefault("recibos", {})[ident] = dict(firma=firma, resultado=r)
        return d, r

    def comprar(self, l, servicio_id, item_id, cantidad=1, modo="llevar", permiso=None, solicitud=None):
        if not isinstance(item_id, str):
            return _resultado("pedido")
        return self.comprar_cesta(l, servicio_id, {item_id: cantidad}, modo, permiso, solicitud)

    def comprar_cesta(self, l, servicio_id, pedido, modo="llevar", permiso=None, solicitud=None):
        """Prepara todos los lotes y un recibo. La caja, el stock y las entregas se comprometen juntos."""
        s = solicitud
        if not self._contexto(l, s) or (permiso is not None and permiso is not s.permiso):
            return _resultado("contexto")
        if (s.servicio != servicio_id or s.modo != modo or not isinstance(pedido, dict) or not pedido
                or any(not isinstance(pid, str) or not _entero(n, 1) for pid, n in pedido.items())
                or modo == "comer" and sum(pedido.values()) != 1):
            return _resultado("pedido")
        pedido = dict(pedido)
        infancia = self.p.sis.infancia_compras
        if not self._aqui(l) and not infancia.autoriza(l, s, servicio_id, pedido, modo):
            return _resultado("pedido")
        firma = [s.cuerpo, l.id, servicio_id, pedido, modo]
        if len(pedido) == 1:
            item_id, cantidad = next(iter(pedido.items()))
            firma = [s.cuerpo, l.id, servicio_id, item_id, cantidad, modo]
        previo = self._repetido(s.ident, firma)
        if previo is not None:
            return previo
        servicio = self._servicio(l, servicio_id, modo)
        ofertas = {o["id"]: o for o in self.ofertas(l, servicio_id, modo)}
        if servicio is None or any(pid not in ofertas or pid not in s.precios for pid in pedido):
            return _resultado("pedido")
        if any(ofertas[pid]["precio"] != s.precios[pid] for pid in pedido):
            return _resultado("precio_cambiado")
        if not self._servido(s, servicio):
            return _resultado("servicio")
        if servicio.get("estilo") == "automat" and any(n != 1 for n in pedido.values()):
            return _resultado("pedido")
        if any(n > ofertas[pid]["disponibles"] for pid, n in pedido.items()):
            return _resultado("agotado")
        total = sum(ofertas[pid]["precio"] * n for pid, n in pedido.items())
        familiar = infancia.familiar(s)
        if not _finito(self.j.dinero) or self.j.dinero < 0 or not familiar and not AE.alcanza(self.p, total):
            return _resultado("dinero")
        productos = {pid: copy.deepcopy(self.p.producto(pid)) for pid in pedido}
        bolsas, necesidades = {}, {}
        for pid, cantidad in pedido.items():
            lote = self.p._lote_de(productos[pid], cantidad)
            if NL.convertido(self.p, s.edificio):
                lote["procedencia_negocio"] = NL.procedencia(self.p, s.edificio)
            if modo == "llevar":
                casa = infancia.entrega(s, pid)
                clave = casa.id if casa is not None else None
                if clave not in bolsas:
                    destino = self.p.despensa(casa) if casa is not None else self.j.encima
                    bolsas[clave] = destino, copy.deepcopy(destino), copy.deepcopy(destino)
                sitio = ofertas[pid]["info"]["sitio"] if casa is not None else None
                necesidades[sitio] = necesidades.get(sitio, 0) + cantidad
                if casa is not None:
                    # La entrega familiar incluye el espacio para el pedido completo.
                    if not familiar and self.p.sitio_cabe(casa, sitio, necesidades[sitio]) < necesidades[sitio]:
                        return _resultado("capacidad")
                else:
                    usado = self.p._total(self.j.encima)
                    if usado + necesidades[None] > capacidad(self.p, COCINA.entero("capacidad_encima"), usado, necesidades[None]):
                        return _resultado("capacidad")
                self.p._meter(bolsas[clave][2], lote)
        d, r = self._anotar_cesta(s.ident, firma, servicio, pedido, total)
        stats = dict(self.j.stats)
        stats["compras"] = stats.get("compras", 0) + 1
        stats["gastado_comida"] = stats.get("gastado_comida", 0) + total
        dinero, anterior = self.j.dinero, self.datos
        def confirmar():
            if (not self._contexto(l, s) or self.datos is not anterior or self.j.dinero != dinero
                    or self._servicio(l, servicio_id, modo) != servicio or not self._servido(s, servicio)
                    or any((self.j.despensa.get(k) if k is not None else self.j.encima) is not destino
                           or destino != previa for k, (destino, previa, _) in bolsas.items())):
                return False
            stock = self._almacen(servicio)["stock"]
            if any(self.p.producto(pid) != productos[pid]
                   or self.p.precio_producto(l, productos[pid]) != ofertas[pid]["precio"]
                   or stock.get(pid, 0) != ofertas[pid]["disponibles"] for pid in pedido):
                return False
            if dinero < total and not AE.completar(self.p, total):
                if not familiar:
                    return False
                h = self.p.hon()
                if not h["fiado"]:
                    h["fiado_dia"] = self.p.dia
                r["fiado"] = total - dinero
                h["fiado"] += r["fiado"]
                self.j.dinero = 0
            else:
                self.j.dinero -= total
            self.j.stats = stats
            self.j.comercio_local.datos = d
            s.datos = d
            if s in self._servicios:
                self._servicios[s]["estado"] = "consumido"
            for destino, _, bolsa in bolsas.values():
                destino[:] = bolsa
            return True
        if modo == "comer":
            texto = self.p.comer_lote([lote], lote, confirmar=confirmar)
            if texto is None:
                return _resultado("consumo")
            r["texto"] = texto
        elif not confirmar():
            return _resultado("contexto")
        # La caja, el inventario y el recibo ya están comprometidos si falla el sonido.
        self.p.son("caja")
        if servicio.get("estilo") == "automat":
            self.p.son("puerta", cat="interfaz")
            r["texto"] = tr("Abres el compartimento de la ración pagada. ") + r["texto"]
        return copy.deepcopy(r)

    def oferta_negocio(self, l):
        n = self.negocio(l)
        precio = n.get("precio", 0) if n is not None else 0
        dueno = self.es_dueno(l)
        servicios = self.servicios(l)
        anexo = bool(servicios) and all(s.get("anexo") is True for s in servicios)
        return dict(id=n.id if n else "", nombre=n.nombre if n else "", precio=precio, dueno=dueno,
                    disponible=bool(n and _entero(precio, 1) and not dueno and not anexo and not regalado_a(self.p, n)))

    def comprar_negocio(self, l, permiso=None, solicitud=None):
        s = solicitud
        if not self._contexto(l, s) or s.modo != "negocio" or (permiso is not None and permiso is not s.permiso):
            return _resultado("contexto")
        n = self.negocio(l)
        firma = [s.cuerpo, n.id, "negocio"]
        previo = self._repetido(s.ident, firma)
        if previo is not None:
            return previo
        oferta = self.oferta_negocio(l)
        if not oferta["disponible"]:
            return _resultado("venta")
        total = oferta["precio"]
        if s.precios.get(n.id) != total:
            return _resultado("precio_cambiado")
        dinero, anterior = self.j.dinero, self.datos
        propiedades = list(self.j.propiedades)
        if not _finito(dinero) or not AE.alcanza(self.p, total):
            return _resultado("dinero")
        d = copy.deepcopy(anterior)
        r = _resultado()
        r.update(precio=total, cantidad=1, recibo=s.ident,
                 texto=tr("Compras {nombre} por {precio} euros. Sus ventas reales quedan en la caja.").format(
                     nombre=n.nombre, precio=total))
        d.setdefault("recibos", {})[s.ident] = dict(firma=firma, resultado=r)
        if (not self._contexto(l, s) or self.negocio(l) is not n or self.oferta_negocio(l) != oferta
                or self.datos is not anterior or self.j.dinero != dinero or self.j.propiedades != propiedades):
            return _resultado("contexto")
        if dinero < total and not AE.completar(self.p, total):
            return _resultado("dinero")
        self.j.dinero -= total
        if n.tipo == "negocio":
            NL.registrar(self.p, n)
        else:
            self.j.propiedades.append(n.id)
        self.j.comercio_local.datos = d
        s.datos = d
        self.p.son("mision_ok")
        return copy.deepcopy(r)

    def cobrar(self, l, permiso=None, solicitud=None):
        s = solicitud
        if not self._contexto(l, s) or s.modo != "caja" or (permiso is not None and permiso is not s.permiso):
            return _resultado("contexto")
        if not self.es_dueno(l):
            return _resultado("dueno")
        n = self.negocio(l)
        firma = [s.cuerpo, n.id, "caja"]
        previo = self._repetido(s.ident, firma)
        if previo is not None:
            return previo
        anterior, dinero = self.datos, self.j.dinero
        caja = self.caja(l)
        caja_previa = copy.deepcopy(caja)
        total = caja["saldo"]
        if not total:
            return _resultado("vacia")
        d = copy.deepcopy(self.datos)
        caja["saldo"] = 0
        caja["cobrado"] += total
        marcado = min(total, d.get("ventas_delictivas", {}).pop(n.id, 0))
        d.setdefault("cajas", {})[n.id] = caja
        if (not self._contexto(l, s) or not self.es_dueno(l) or self.datos is not anterior
                or self.caja(l) != caja_previa or self.j.dinero != dinero):
            return _resultado("contexto")
        total = PL.repartir(self.p, n.id, total)
        r = _resultado()
        r.update(precio=total, cantidad=1, recibo=s.ident,
                 texto=tr("Recoges {precio} euros de ventas reales.").format(precio=total))
        d.setdefault("recibos", {})[s.ident] = dict(firma=firma, resultado=r)
        self.j.dinero += total
        self.j.comercio_local.datos = d
        if marcado:
            self.p.hon_negro(min(total, marcado))
        s.datos = d
        self.p.son("caja")
        return copy.deepcopy(r)

    def ofertas_npc(self, l, necesidad):
        if not self._abierto(l):
            return []
        out = []
        for s in self.servicios(l):
            # Un alimento para llevar también puede consumirlo después su comprador NPC.
            modo = "comer" if "comer" in s.get("modos", ()) else "llevar"
            for o in self.ofertas(l, s["id"], modo):
                if o["disponibles"] and o["info"]["comestible"] and o["info"].get(necesidad, 0) > 0:
                    minutos = 4 if o["info"]["bebida"] else 8
                    if modo == "comer" and s.get("estilo") == "mesa":
                        minutos += s["minutos"]
                    out.append(dict(accion="comer", comercio=s["id"], producto=o["id"], precio=o["precio"],
                                    procedencia_negocio=NL.procedencia(self.p, l),
                                    nombre=o["nombre"], hambre=o["info"]["hambre"], sed=o["info"]["sed"],
                                    cafeina=o["info"].get("cafeina", 0.), minutos=minutos))
        return out

    def comprar_npc(self, q, l, oferta):
        p = self.p
        a = getattr(q, "necesidades_npc", {})
        if (not familia_cuidados.local(p) or getattr(p.app, "partida", None) is not p
                or q not in p.personas or not necesidades_npc.humano(q) or not necesidades_npc._libre(p, q)
                or q.salud <= 0 or getattr(q, "muerto", False)
                or getattr(q, "desaparecido", False) or equipo_especial.incapacitado(p, q)
                or any(getattr(q, k, None) is not None for k in ("po_id", "pe_id", "id_red"))
                or p.mundo.lugares.get(l.id) is not l or not self._abierto(l)
                or q.dist(l.x, l.y) > 2.5 or a.get("fase") != "camino" or a.get("lugar") != l.id):
            return _resultado("contexto")
        ident = a.get("solicitud_comercio")
        if not isinstance(ident, str):
            return _resultado("pedido")
        firma = [getattr(q, "necesidades_id", ""), l.id, oferta.get("comercio"), oferta.get("producto"), 1, "npc"]
        previo = self._repetido(ident, firma)
        if previo is not None:
            return previo
        s = next((s for s in self.servicios(l) if s["id"] == oferta.get("comercio")), None)
        fresca = next((o for o in self.ofertas_npc(l, a.get("necesidad"))
                       if (o["comercio"], o["producto"]) == (oferta.get("comercio"), oferta.get("producto"))), None)
        if s is None or fresca is None:
            return _resultado("agotado")
        if fresca["procedencia_negocio"] != oferta.get("procedencia_negocio"):
            return _resultado("contexto")
        if fresca["precio"] != oferta["precio"]:
            return _resultado("precio_cambiado")
        bolsillo = trucos_robo._bolsillo(p, q)
        total = fresca["precio"]
        d, r = self._anotar(ident, firma, s, fresca["producto"], 1, total)
        if not AE.cobrar_npc(p, q, bolsillo, total):
            return _resultado("dinero")
        self.j.comercio_local.datos = d
        return copy.deepcopy(r)
