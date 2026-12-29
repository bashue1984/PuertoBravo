"""Segunda mano presencial con objetos nativos, caja finita y recibos exactos."""
import copy
import json
import math
import uuid
import weakref
from dataclasses import dataclass
from types import SimpleNamespace

from . import ciclo_vida, infancia_pertenencias as IP, mochila, navegacion_interiores as N
from . import social_red, honrado, mercado_vivo, muebles_portatiles as MP
from . import recursos_infinitos as RI
from .recursos_oficios import AJ as RECURSOS
from .i18n import tr
from .subsistemas import Subsistema, registrar

COMPONENTES = RI.COMPONENTES


def entero(n, minimo=0, maximo=10**9):
    return isinstance(n, int) and not isinstance(n, bool) and minimo <= n <= maximo


def finito(n):
    return isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n) and n >= 0


def resultado(motivo="", **extra):
    textos = {
        "contexto": tr("Este intercambio ya no corresponde a tu situación actual. Abre de nuevo la trapería."),
        "estado": tr("Las cuentas de esta trapería no son válidas. No se ha movido nada."),
        "objeto": tr("Ese objeto ya no está disponible para este intercambio."),
        "precio": tr("La tasación ha cambiado. Revisa el precio y confirma de nuevo."),
        "cantidad": tr("Esa cantidad no está disponible."),
        "dinero": tr("No llevas suficiente dinero para esta compra."),
        "caja": tr("Al trapero no le queda suficiente dinero para comprar eso."),
        "capacidad": tr("No hay espacio suficiente para este intercambio."),
        "custodia": tr("Ese objeto no está disponible para venderlo ahora."),
    }
    return dict(ok=not motivo, motivo=motivo, texto=textos.get(motivo, ""), importe=0, cantidad=0, **extra)


def es_suyo(p, l):
    return l is not None and l.tipo == "trapero"


def ficha(p, l):
    if (not es_suyo(p, l) or l.get("sin_conexion") is not True or l.get("edificio_id") != l.id):
        return None
    filas = p.datos.get("traperos", [])
    if not isinstance(filas, list):
        return None
    filas = [s for s in filas if isinstance(s, dict) and s.get("lugar") == l.id]
    if len(filas) != 1:
        return None
    s = filas[0]
    if sum(isinstance(x, dict) and x.get("id") == s.get("id") for x in p.datos["traperos"]) != 1:
        return None
    if not isinstance(s.get("id"), str) or not s["id"]:
        return None
    for k, minimo, maximo in (("efectivo", 0, 10**9), ("capacidad", 1, 10000),
                              ("componentes", 0, 10000), ("compra_componentes", 1, 10**6),
                              ("venta_componentes", 1, 10**6), ("margen_pct", 1, 1000)):
        if not entero(s.get(k), minimo, maximo):
            return None
    if s["venta_componentes"] <= s["compra_componentes"]:
        return None
    ids, iniciales = s.get("valores"), s.get("iniciales")
    if (not isinstance(ids, list) or not ids or not all(isinstance(i, str) and i in mochila.CATALOGO for i in ids)
            or len(set(ids)) != len(ids) or not isinstance(iniciales, list)):
        return None
    if any(not isinstance(x, dict) or x.get("objeto") not in ids
           or not entero(x.get("cantidad"), 1, 10000) or not entero(x.get("condicion", 100), 0, 100) for x in iniciales):
        return None
    if s["componentes"] + sum(x["cantidad"] for x in iniciales) > s["capacidad"]:
        return None
    return copy.deepcopy(s)


def payload(x):
    if not isinstance(x, dict) or not isinstance(x.get("id"), str):
        return None
    if "robado" in x and not isinstance(x["robado"], bool):
        return None
    try:
        return json.dumps(x, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    except (TypeError, ValueError):
        return None


@dataclass(eq=False, frozen=True)
class Solicitud:
    ident: str
    jugador: object
    cuerpo: str
    ciclo: int
    generacion: int
    mundo: object
    lugar: object
    vehiculo: object
    menu: object
    permiso: object
    datos: object
    bolsa: object
    objetos: object
    oferta: dict
    cantidad: int


@registrar
class Trapero(Subsistema):
    nombre = "trapero"

    def __init__(self, p):
        super().__init__(p)
        self._solicitudes = weakref.WeakKeyDictionary()

    @property
    def datos(self):
        return self.j.trapero.datos

    def preparar(self, l):
        if ficha(self.p, l) is None or not N.presente(self.p, l):
            return False
        ciclo_vida.cuerpo(self.p)
        return ciclo_vida.edad(self.p) >= 18 and not IP.bloquear(self.p)

    def _contexto(self, l, s):
        def coincide():
            return (s in self._solicitudes and self.p.app.partida is self.p and self.j is s.jugador
                    and N.cuerpo_actual(self.p) == s.cuerpo and self.j.ciclo == s.ciclo
                    and self.j.stats.get("generacion", 0) == s.generacion and self.p.mundo is s.mundo and l is s.lugar
                    and self.j.veh is s.vehiculo and self.p.app.pila and self.p.app.pila[-1] is s.menu)
        return (isinstance(s, Solicitud) and coincide() and callable(s.permiso) and bool(s.permiso())
                and coincide() and self.preparar(l))

    def _almacen(self, f):
        d = self.datos
        if not isinstance(d, dict) or d and (d.get("version") != 1
                or not isinstance(d.get("puestos"), dict) or not isinstance(d.get("recibos"), dict)):
            return None
        e = d.get("puestos", {}).get(f["id"])
        if e is None:
            if f["id"] in d.get("puestos", {}):
                return None
            valores = []
            for fila in f["iniciales"]:
                for _ in range(fila["cantidad"]):
                    valores.append(dict(uid="inicial-" + str(len(valores) + 1),
                                        objeto=dict(id=fila["objeto"], robado=False, **({"condicion": fila["condicion"]} if "condicion" in fila else {})), pagado=0))
            return dict(efectivo=f["efectivo"], componentes=f["componentes"], valores=valores)
        if (not isinstance(e, dict) or not entero(e.get("efectivo"))
                or not entero(e.get("componentes")) or not isinstance(e.get("valores"), list)):
            return None
        vistos = set()
        for x in e["valores"]:
            if (not isinstance(x, dict) or not isinstance(x.get("uid"), str) or not x["uid"]
                    or x["uid"] in vistos or payload(x.get("objeto")) is None or not entero(x.get("pagado"))):
                return None
            vistos.add(x["uid"])
        return copy.deepcopy(e)

    def cuentas(self, l):
        f = ficha(self.p, l)
        e = self._almacen(f) if f else None
        return (dict(efectivo=e["efectivo"], unidades=e["componentes"] + len(e["valores"]),
                     capacidad=f["capacidad"]) if e is not None else None)

    def _valor(self, x, f, l):
        if payload(x) is None or x["id"] not in f["valores"] or x["id"] not in mochila.CATALOGO:
            return None
        n = self.p.moc_precio(x, l)
        return n if entero(n, 1) else None

    def ofertas(self, l, direccion):
        f = ficha(self.p, l)
        e = self._almacen(f) if f else None
        if e is None or direccion not in ("vender", "comprar"):
            return []
        filas = []
        valores = self.j.mochila if direccion == "vender" else e["valores"]
        for k, v in enumerate(valores):
            x = v if direccion == "vender" else v["objeto"]
            precio = self._valor(x, f, l)
            if precio is None:
                continue
            if direccion == "comprar":
                precio = math.ceil(max(precio, v["pagado"]) * (100 + f["margen_pct"]) / 100)
            filas.append(dict(direccion=direccion, tipo="valor", id=x["id"],
                clave=str(k) if direccion == "vender" else v["uid"], objeto=x,
                nombre=mochila.CATALOGO[x["id"]]["nombre"], robado=bool(x.get("robado")),
                precio=precio, disponibles=1, peso=mochila.CATALOGO[x["id"]]["peso"]))
        n = self.j.objetos.get(COMPONENTES, 0) if direccion == "vender" else e["componentes"]
        if entero(n, 1):
            filas.append(dict(direccion=direccion, tipo="componentes", id=COMPONENTES, clave=COMPONENTES,
                objeto=None, nombre=tr("componentes de vehículos"), robado=False, precio=f[
                    "compra_componentes" if direccion == "vender" else "venta_componentes"],
                disponibles=n, peso=0))
        return filas

    def _oferta_actual(self, l, oferta):
        for o in self.ofertas(l, oferta.get("direccion")):
            if o["tipo"] != oferta.get("tipo"):
                continue
            if o["tipo"] == "valor" and o["direccion"] == "vender":
                if o["objeto"] is oferta.get("objeto"):
                    return o
            elif o["clave"] == oferta.get("clave"):
                return o
        return None

    def solicitud(self, l, oferta, cantidad, permiso):
        if (not callable(permiso) or not permiso() or not self.preparar(l)
                or not self.p.app.pila or not isinstance(oferta, dict) or not entero(cantidad, 1, 10000)):
            return None
        original = self._oferta_actual(l, oferta)
        if original is None:
            return None
        # La referencia de la mochila sigue siendo la nativa; la firma fija su contenido.
        o = dict(oferta)
        s = Solicitud(uuid.uuid4().hex, self.j, N.cuerpo_actual(self.p), self.j.ciclo, self.j.stats.get("generacion", 0), self.p.mundo, l,
                      self.j.veh, self.p.app.pila[-1], permiso, self.datos, self.j.mochila, self.j.objetos, o, cantidad)
        self._solicitudes[s] = self._firma(s)
        return s

    def _firma(self, s):
        o = s.oferta
        return [s.cuerpo, s.ciclo, s.generacion, s.lugar.id, o.get("direccion"), o.get("tipo"), o.get("id"), o.get("clave"),
                s.cantidad, o.get("precio"), payload(o.get("objeto")) if o.get("tipo") == "valor" else None]

    def transferir(self, l, s):
        if not self._contexto(l, s):
            return resultado("contexto")
        firma = self._firma(s)
        if firma != self._solicitudes[s]:
            return resultado("objeto")
        f = ficha(self.p, l)
        e = self._almacen(f) if f else None
        if e is None:
            return resultado("estado")
        previo = self.datos.get("recibos", {}).get(s.ident)
        if previo is not None:
            if (not isinstance(previo, dict) or not isinstance(previo.get("resultado"), dict)
                    or previo["resultado"].get("ok") is not True):
                return resultado("estado")
            return copy.deepcopy(previo["resultado"]) if previo.get("firma") == firma else resultado("objeto")
        if self.datos is not s.datos or self.j.mochila is not s.bolsa or self.j.objetos is not s.objetos:
            return resultado("contexto")
        o = self._oferta_actual(l, s.oferta)
        if o is None or o["id"] != s.oferta.get("id"):
            return resultado("objeto")
        if o["precio"] != s.oferta.get("precio"):
            return resultado("precio")
        n = s.cantidad
        if n > o["disponibles"] or o["tipo"] == "valor" and n != 1:
            return resultado("cantidad")
        if o["tipo"] == "valor" and payload(o["objeto"]) != firma[-1]:
            return resultado("objeto")
        if not IP.permitido(self.p, "mochila" if o["tipo"] == "valor" else "objetos", o["id"], n):
            return resultado("custodia")
        if o["tipo"] == "componentes" and not entero(self.j.objetos.get(COMPONENTES, 0)):
            return resultado("estado")
        total, vender = o["precio"] * n, o["direccion"] == "vender"
        if not entero(total, 1) or not entero(e["efectivo"] + (-total if vender else total)):
            return resultado("caja")
        datos_previos = copy.deepcopy(self.datos)
        bolsa_contenido = copy.deepcopy(self.j.mochila)
        stats_previos = copy.deepcopy(self.j.stats)
        honra_previa = copy.deepcopy(self.j.honra)
        ventas_previas = copy.deepcopy(self.j.mercado_vivo.ventas)
        mercado_activo = self.p.sis.mercado.activo()
        cuentas = SimpleNamespace(j=SimpleNamespace(honra=copy.deepcopy(honra_previa),
            mercado_vivo=SimpleNamespace(ventas=copy.deepcopy(ventas_previas))),
            dia=self.p.dia, cfg=self.p.cfg, en_servidor=self.p.en_servidor)
        cuentas.hon = lambda: honrado.Honrado.hon(cuentas)
        if vender and o["robado"]:
            # Los métodos nativos calculan sobre copias aisladas antes del compromiso.
            honrado.Honrado.hon_negro(cuentas, total)
            mercado_vivo.Mercado(cuentas).vendido("robado", n)
        dinero, bolsa_previa, objetos_previos = self.j.dinero, list(self.j.mochila), dict(self.j.objetos)
        if not finito(dinero) or not vender and dinero < total:
            return resultado("dinero")
        if vender and e["efectivo"] < total:
            return resultado("caja")
        unidades = e["componentes"] + len(e["valores"])
        if vender and unidades + n > f["capacidad"]:
            return resultado("capacidad")
        if not vender and o["tipo"] == "valor" and self.p.moc_libre() < o["peso"]:
            return resultado("capacidad")
        bolsa, objetos = list(bolsa_previa), dict(objetos_previos)
        if o["tipo"] == "valor":
            if vender:
                k = next(i for i, x in enumerate(bolsa) if x is o["objeto"])
                entregado = bolsa.pop(k)
                e["valores"].append(dict(uid=s.ident, objeto=copy.deepcopy(entregado), pagado=total))
            else:
                e["valores"] = [x for x in e["valores"] if x["uid"] != o["clave"]]
                bolsa.append(copy.deepcopy(o["objeto"]))
        else:
            objetos[COMPONENTES] = objetos.get(COMPONENTES, 0) + (-n if vender else n)
            e["componentes"] += n if vender else -n
        e["efectivo"] += -total if vender else total
        d = copy.deepcopy(self.datos) if self.datos else dict(version=1, puestos={}, recibos={})
        d["puestos"][f["id"]] = e
        r = resultado()
        r.update(importe=total, cantidad=n, recibo=s.ident, texto=tr(
            "Intercambio completado: {cantidad} unidades, {euros} euros.").format(cantidad=n, euros=total))
        d["recibos"][s.ident] = dict(firma=firma, resultado=r)
        stats = dict(stats_previos)
        if vender:
            stats["dinero_ganado"] = stats.get("dinero_ganado", 0) + total
        # Último control tras el callback: ninguna operación de dinero ni inventario lo precede.
        if (not self._contexto(l, s) or self.datos is not s.datos or ficha(self.p, l) != f
                or self.j.mochila is not s.bolsa or self.j.objetos is not s.objetos or self.p.dia != cuentas.dia
                or self.j.dinero != dinero or self.j.mochila != bolsa_contenido or self.j.objetos != objetos_previos
                or len(self.j.mochila) != len(bolsa_previa)
                or any(a is not b for a, b in zip(self.j.mochila, bolsa_previa))
                or self.datos != datos_previos or self.j.stats != stats_previos or self._firma(s) != firma
                or self.j.honra != honra_previa or self.j.mercado_vivo.ventas != ventas_previas
                or self.p.sis.mercado.activo() != mercado_activo
                or self._oferta_actual(l, s.oferta) != o
                or not vender and o["tipo"] == "valor" and self.p.moc_libre() < o["peso"]):
            return resultado("contexto")
        self.j.dinero = dinero + (total if vender else -total)
        self.j.mochila[:] = bolsa
        self.j.objetos.clear()
        self.j.objetos.update(objetos)
        # Las fichas laborales mantienen alias a los valores anidados de honra.
        # Solo se instalan las diferencias contables calculadas, no sus copias.
        for destino, calculado in ((self.j.stats, stats), (self.j.honra, cuentas.j.honra),
                                   (self.j.mercado_vivo.ventas, cuentas.j.mercado_vivo.ventas)):
            for clave, valor in calculado.items():
                if clave not in destino or destino[clave] != valor:
                    destino[clave] = valor
        self.j.trapero.datos = d
        if vender and o["robado"]:
            social_red.venta_mercado(self.p, "empenos_robado", n)
        self.p.son("dinero" if vender else "caja", cat="interfaz")
        return copy.deepcopy(r)

    def reparacion(self, l, o):
        if (o.get("tipo") != "valor" or o.get("direccion") != "vender"
                or not MP.es_mueble(o.get("objeto")) or MP.condicion(o["objeto"]) >= 100):
            return None
        base = mochila.CATALOGO.get(o["id"], {}).get("valor", 0)
        desgaste = (100 - MP.condicion(o["objeto"])) / 100
        return {"precio": max(1, math.ceil(base * desgaste * RECURSOS("reparacion_pct") / 100)),
                "componentes": 0 if RI.piezas(self.p) else max(1, math.ceil(desgaste * 100 / max(1., RECURSOS("componentes_reparacion"))))}

    def reparar(self, l, s):
        if not self._contexto(l, s) or self._firma(s) != self._solicitudes.get(s):
            return resultado("contexto")
        if self.datos is not s.datos or self.j.mochila is not s.bolsa or self.j.objetos is not s.objetos:
            return resultado("contexto")
        o = self._oferta_actual(l, s.oferta)
        coste = self.reparacion(l, o) if o else None
        f = ficha(self.p, l)
        almacen = self._almacen(f) if f else None
        if coste is None or almacen is None or s.cantidad != 1:
            return resultado("objeto")
        precio, componentes = coste["precio"], coste["componentes"]
        n = self.j.objetos.get(COMPONENTES, 0)
        if not entero(n) or n < componentes:
            return resultado("cantidad")
        if not finito(self.j.dinero) or self.j.dinero < precio:
            return resultado("dinero")
        objeto = o["objeto"]
        if objeto not in self.j.mochila or not IP.permitido(self.p, "mochila", o["id"], 1):
            return resultado("custodia")
        firma, dinero = self._firma(s), self.j.dinero
        estado_objeto, estado_datos = copy.deepcopy(objeto), copy.deepcopy(self.datos)
        if (not self._contexto(l, s) or self._firma(s) != firma or self.j.dinero != dinero
                or self.j.objetos.get(COMPONENTES, 0) != n or self.datos != estado_datos
                or self.datos is not s.datos or self.j.mochila is not s.bolsa or self.j.objetos is not s.objetos
                or not any(x is objeto for x in self.j.mochila) or objeto != estado_objeto):
            return resultado("contexto")
        almacen["efectivo"] += precio
        d = copy.deepcopy(self.datos) if self.datos else dict(version=1, puestos={}, recibos={})
        d["puestos"][f["id"]] = almacen
        r = resultado()
        r.update(importe=precio, cantidad=1, recibo=s.ident,
                 texto=tr("Mueble reparado al cien por cien. Pagas {euros} euros y {piezas} componentes.").format(
                     euros=precio, piezas=componentes))
        d["recibos"][s.ident] = dict(firma=firma, resultado=r, tipo="reparacion")
        self.j.dinero -= precio
        if componentes:
            self.j.objetos[COMPONENTES] -= componentes
        objeto["condicion"] = 100
        self.j.trapero.datos = d
        self._solicitudes.pop(s, None)
        self.p.son("herramientas", cat="interfaz")
        self.p.pasar_horas(max(0., RECURSOS("minutos_reparacion")) / 60)
        return r
