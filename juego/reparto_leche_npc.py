"""Personal de reparto local: caminar, entregar mercancía y conservar cuentas reales."""
import copy
import math
import random
import uuid

from . import ciclo_vida as C, necesidades_npc as N, encuentros, equipo_especial
from . import gente, justicia_npc, registro, infancia_pertenencias as IP
from .estado_infancia import activa as infancia_activa
from .entidades import Persona, Objeto
from .compra import AJ as COCINA
from .trucos_supervivencia import capacidad
from .i18n import tr

TAG = "reparto_leche"
CAMPOS = set(N.CAMPOS + N._EXTRAS + N._BASE) | {"salud", "muerto", "ficha", "genero", "apellido"}
IDENTIDADES = (("reparto:a", "m"), ("reparto:b", "h"))


def entero(n, minimo=0, maximo=1000000):
    return isinstance(n, int) and not isinstance(n, bool) and minimo <= n <= maximo


def finito(n):
    return isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n)


def vivo(r):
    return not (r.get("muerto") or r["cuerpo"].get("muerto") or r["cuerpo"].get("desaparecido")
                or r["fisico"].get("desaparecido") or r["fisico"].get("salud", 0) <= 0)


def lotes_validos(lotes, producto):
    return (isinstance(lotes, list) and len(lotes) <= 100
            and all(isinstance(x, dict) and x.get("id") == producto and entero(x.get("n"), 1, 1000000)
                    and entero(x.get("cad"), -1000000) for x in lotes))


def validar(d, c):
    """La ausencia es una partida anterior; un registro roto nunca se repuebla."""
    if d is None:
        return True
    if (not isinstance(d, dict) or d.get("v") != 1 or not entero(d.get("turno"), 0, 1)
            or not isinstance(d.get("gente"), list) or len(d["gente"]) != 2
            or not isinstance(d.get("paquetes"), list)):
        return False
    ids = []
    for r in d["gente"]:
        if (not isinstance(r, dict) or r.get("id") not in dict(IDENTIDADES)
                or not isinstance(r.get("cuerpo"), dict) or r["cuerpo"].get("id") != r["id"]
                or not finito(r["cuerpo"].get("edad_dias")) or r["cuerpo"]["edad_dias"] < 0
                or not all(isinstance(r.get(k), str) for k in ("nombre", "apellido", "genero", "mapa"))
                or r["genero"] not in ("h", "m") or not all(finito(r.get(k)) for k in ("x", "y"))
                or not isinstance(r.get("fisico"), dict) or not finito(r["fisico"].get("salud"))
                or not isinstance(r["fisico"].get("tr_bolsillo"), dict)
                or not entero(r["fisico"]["tr_bolsillo"].get("dinero"))
                or not lotes_validos(r.get("carga"), c["producto"])):
            return False
        ids.append(r["id"])
    if len(set(ids)) != 2:
        return False
    t = d.get("ruta")
    if t is not None:
        destinos = {x["lugar"] for x in c["clientes"]}
        if (not isinstance(t, dict) or t.get("persona") not in ids or not entero(t.get("id"), 1)
                or t.get("estado") not in ("activo", "completo", "cancelado")
                or not entero(t.get("reserva")) or not entero(t.get("precio"), 1)
                or not isinstance(t.get("clientes"), list) or len(t["clientes"]) != 4
                or not isinstance(t.get("entregados"), list)
                or any(not isinstance(x, str) for x in t["entregados"])
                or len(t["entregados"]) != len(set(t["entregados"]))
                or not set(t["entregados"]) <= destinos
                or any(not isinstance(x, dict) or x.get("lugar") not in destinos
                       or not entero(x.get("cantidad"), 1, 20) for x in t["clientes"])
                or {x["lugar"] for x in t["clientes"]} != destinos
                or not isinstance(t.get("camino"), list)
                or any(not isinstance(x, list) or len(x) != 2 or not all(finito(v) for v in x) for x in t["camino"])
                or not finito(t.get("atasco")) or t["atasco"] < 0
                or (t["estado"] != "activo" and t["reserva"] != 0)):
            return False
    vistos = set()
    for x in d["paquetes"]:
        if (not isinstance(x, dict) or not isinstance(x.get("id"), str) or x["id"] in vistos
                or not isinstance(x.get("mapa"), str) or not all(finito(x.get(k)) for k in ("x", "y"))
                or not isinstance(x.get("recogido"), bool) or not lotes_validos(x.get("lotes"), c["producto"])):
            return False
        vistos.add(x["id"])
    return True


class Repartidor(Persona):
    """Los campos nativos serializables comparten el registro; no hay otra copia de la cartera."""

    def __init__(self, r):
        super().__init__("civil", r["x"], r["y"], r["nombre"])
        self.estado, self.tag = "quieto", TAG
        self.genero, self.apellido = r["genero"], r["apellido"]
        self.tono = 1.3 if self.genero == "m" else .9
        N.cargar_persona(self, r["fisico"])
        for k, v in r["fisico"].items():
            if k in CAMPOS and k != "ciclo_vida":
                setattr(self, k, copy.deepcopy(v))
        self.ciclo_vida = r["cuerpo"]
        self._reparto_registro = r
        for k in CAMPOS:
            if hasattr(self, k) and k != "ciclo_vida":
                r["fisico"][k] = getattr(self, k)
        self.tag = TAG

    def __setattr__(self, k, v):
        super().__setattr__(k, v)
        r = getattr(self, "_reparto_registro", None)
        if r is not None:
            if k in ("x", "y"):
                r[k] = v
            elif k == "ciclo_vida":
                r["cuerpo"] = v
            elif k in CAMPOS:
                r["fisico"][k] = v


class Paquete(Objeto):
    def __init__(self, r):
        super().__init__("leche_reparto", tr("Leche del reparto en el suelo"), r["x"], r["y"])
        self.registro = r


class Personal:
    def __init__(self, sistema):
        self.s = sistema
        self.actores = {}

    @property
    def p(self):
        return self.s.p

    def _libro(self):
        c = self.s.configuracion()
        datos = self.s.j.reparto_leche.datos
        b = datos.get(c["id"]) if c and isinstance(datos, dict) else None
        return b if c and self.s._valido(b, c) else None

    def datos(self):
        b = self._libro()
        return b.get("personal") if b else None

    def activo(self):
        d = self.datos()
        return bool(d and d.get("ruta") and d["ruta"]["estado"] == "activo")

    def registros(self):
        d = self.datos()
        return [(r, r["cuerpo"]) for r in d["gente"]] if d else []

    def propio(self, q):
        d = self.datos()
        return (isinstance(q, Repartidor) and d is not None
                and any(q._reparto_registro is r for r in d["gente"])
                and self.actores.get(q._reparto_registro["id"]) is q)

    def guardar(self):
        for q in list(self.actores.values()):
            if not self.propio(q):
                continue
            r = q._reparto_registro
            r["x"], r["y"] = N.posicion_guardada(self.p, q)
            r["fisico"] = N.guardar_persona(q)
            r["fisico"].update({k: copy.deepcopy(getattr(q, k)) for k in CAMPOS
                               if hasattr(q, k) and k != "ciclo_vida"})
            r["fisico"].pop("ciclo_vida", None)
            r["muerto"] = bool(q.muerto)
            r["cuerpo"] = q.ciclo_vida
            # Mantener una sola cartera mutable tras la instantánea.
            r["fisico"]["tr_bolsillo"] = q.tr_bolsillo
        b = self._libro()
        if b and b.get("personal"):
            self._bajas(b, b["personal"])

    def cargar(self):
        for q in list(self.actores.values()):
            if q in self.p.personas:
                self.p.personas.remove(q)
        self.actores.clear()
        for o in list(self.p.objetos):
            if isinstance(o, Paquete):
                self.p.objetos.remove(o)

    def cambiar_mapa(self):
        self.guardar()
        self.cargar()

    def baja(self, q):
        if self.propio(q):
            q._reparto_registro["muerto"] = True
            self.guardar()

    def _local(self):
        p = self.p
        return (getattr(p.app, "partida", None) is p and N.local(p)
                and not self.s._contabilizando and not p.transicion
                and not infancia_activa(p) and p.j.salud > 0
                and p.mapas.get(p.mundo.id) is p.mundo)

    def _nuevos(self, l):
        personas = []
        for ident, gen in IDENTIDADES:
            nombre, apellido = random.choice(gente.nombres(gen)), random.choice(gente.lista("apellidos"))
            ficha = dict(nombre=nombre, apellido=apellido, genero=gen, edad=30,
                         oficio=tr("Reparto de leche"), caracter="amable", confianza=0,
                         frases=0, disponible=False, le_atraen="", invitado=False,
                         limosna=False, presentado=False, ofendido=False)
            personas.append(dict(id=ident, nombre=nombre, apellido=apellido, genero=gen,
                mapa=l.mapa, lugar=None, x=l.x, y=l.y, cuerpo=C.nuevo_cuerpo(self.p, 30, ident),
                muerto=False, carga=[], fisico=dict(salud=50., dinero=32,
                    tr_bolsillo=dict(dinero=32, objetos=[], municion=0), ficha=ficha)))
        return dict(v=1, turno=0, gente=personas, ruta=None, paquetes=[])

    def despachar(self, l, solicitud):
        s, p = self.s, self.p
        if not s._vigente(l, solicitud):
            return dict(ok=False, motivo="contexto")
        c, b = s.configuracion(), self._libro()
        if (l.id != c["deposito"] or self.activo() or p.dia <= b["ultimo_dia"]
                or b.get("contrato") and b["contrato"]["estado"] == "activo"
                or p.trabajo or p.mision or p.j.estrellas):
            return dict(ok=False, motivo="ocupado")
        d = copy.deepcopy(b.get("personal")) if b.get("personal") is not None else self._nuevos(l)
        elegibles = [(i, d["gente"][i]) for i in (d["turno"], 1-d["turno"])
                    if vivo(d["gente"][i]) and d["gente"][i]["cuerpo"]["edad_dias"] >= 18*C.ANIO]
        if not elegibles:
            return dict(ok=False, motivo="personal")
        i, r = elegibles[0]
        q = self.actores.get(r["id"])
        if (r["mapa"] != l.mapa or math.hypot(r["x"]-l.x, r["y"]-l.y) > 2.5
                or q is not None and not self._disponible(q)):
            return dict(ok=False, motivo="personal")
        precio = p.precio_producto(l, p.producto(c["producto"]))
        n, paga = sum(x["cantidad"] for x in c["clientes"]), c["salario"]
        usados = p._total(r["carga"])
        if usados + n > COCINA.entero("capacidad_encima"):
            return dict(ok=False, motivo="capacidad")
        if b["stock"] < n or b["caja"] < paga:
            return dict(ok=False, motivo="deposito")
        if any(b["clientes"][x["lugar"]] < precio*x["cantidad"] for x in c["clientes"]):
            return dict(ok=False, motivo="clientes")
        bolsillo = r["fisico"]["tr_bolsillo"]
        if bolsillo["dinero"] < precio*n:
            return dict(ok=False, motivo="personal_dinero")
        p._meter(r["carga"], p._lote_de(p.producto(c["producto"]), n))
        if (precio != p.precio_producto(l, p.producto(c["producto"]))
                or precio != solicitud.precio or not s._vigente(l, solicitud)):
            return dict(ok=False, motivo="contexto")
        bolsillo["dinero"] -= precio*n
        r["fisico"]["dinero"] = bolsillo["dinero"]
        d["turno"] = 1-i
        d["ruta"] = dict(id=b["secuencia"]+1, persona=r["id"], estado="activo",
            precio=precio, reserva=paga, clientes=copy.deepcopy(c["clientes"]),
            entregados=[], camino=[], atasco=0.)
        # Sin callbacks entre las escrituras: primero toda la contabilidad, luego la voz.
        b["stock"] -= n
        b["caja"] += precio*n-paga
        b["secuencia"] += 1
        b["ultimo_dia"], b["contrato"], b["personal"] = p.dia, None, d
        s._solicitudes[solicitud] = True
        self.actualizar()
        return dict(ok=True, motivo="personal_enviado", nombre=r["nombre"])

    def _disponible(self, q):
        p = self.p
        return (self._local() and self.propio(q) and q in p.personas and N.humano(q)
                and q.activo and not q.hostil and q.estado not in ("huye", "sigue", "ataca")
                and not justicia_npc.sometido(p, q) and not equipo_especial.incapacitado(p, q)
                and not getattr(q, "t_gas", 0) and not getattr(q, "acecha", False)
                and not getattr(q, "_tr_conflictos_objetivo", None) and not N.oculto(p, q)
                and not any(q in getattr(v, "pasajeros", ()) for v in p.vehiculos)
                and all(getattr(q, k, None) is None for k in ("po_id", "pe_id", "id_red")))

    def _cerrar(self, b, t):
        b["caja"] += t["reserva"]
        t["reserva"], t["estado"], t["camino"] = 0, "cancelado", []

    def _bajas(self, b, d):
        for r in d["gente"]:
            if vivo(r):
                continue
            r["muerto"] = True
            if r["carga"]:
                d["paquetes"].append(dict(id=uuid.uuid4().hex, mapa=r["mapa"],
                    x=r["x"], y=r["y"], lotes=r["carga"], recogido=False))
                r["carga"] = []
            t = d.get("ruta")
            if t and t["estado"] == "activo" and t["persona"] == r["id"]:
                self._cerrar(b, t)

    def actualizar(self, dt=0):
        if getattr(getattr(self.p, "_combate_interior", None), "_contexto", None):
            return
        b = self._libro()
        d = b.get("personal") if b else None
        actuales = {r["id"]: r for r in d["gente"]} if d else {}
        for ident, q in list(self.actores.items()):
            r = actuales.get(ident)
            if (r is not getattr(q, "_reparto_registro", None) or not self._local()
                    or r["mapa"] != self.p.mundo.id):
                if q in self.p.personas:
                    self.p.personas.remove(q)
                self.actores.pop(ident)
        if not d or not N.local(self.p):
            return
        self._bajas(b, d)
        if not self._local():
            return
        for r in d["gente"]:
            if vivo(r) and r["mapa"] == self.p.mundo.id and r["id"] not in self.actores:
                q = next((q for q in self.p.personas if isinstance(q, Repartidor)
                          and q._reparto_registro is r), None)
                if q is None:
                    q = Repartidor(r)
                    self.p.personas.append(q)
                self.actores[r["id"]] = q
        for o in list(self.p.objetos):
            if isinstance(o, Paquete) and (not any(o.registro is r for r in d["paquetes"])
                    or o.registro["recogido"] or o.registro["mapa"] != self.p.mundo.id):
                self.p.objetos.remove(o)
        for r in d["paquetes"]:
            if not r["recogido"] and r["mapa"] == self.p.mundo.id:
                if not any(isinstance(o, Paquete) and o.registro is r for o in self.p.objetos):
                    self.p.objetos.append(Paquete(r))

    def tiempo(self, minutos, dt):
        self.actualizar()
        # Saltar horas no inventa trayectos. La edad y la caducidad siguen el calendario.

    def destino(self):
        d = self.datos()
        if not d or not d.get("ruta") or d["ruta"]["estado"] != "activo":
            return None
        t = d["ruta"]
        return next((x["lugar"] for x in t["clientes"] if x["lugar"] not in t["entregados"]),
                    self.s.configuracion()["deposito"])

    def persona(self, q, dt):
        if not self.propio(q) or not self.activo() or dt <= 0:
            return False
        d = self.datos()
        if d["ruta"]["persona"] != q._reparto_registro["id"] or not self._disponible(q):
            return False
        # Cuidados nativos antes de reanudar la ruta, sin cobrar ni mover dos veces.
        if N.activo(self.p) and (q.necesidades_npc.get("fase")
                or any(getattr(q, k, 0) >= (70 if k == "suciedad" else 60) for k in N.CAMPOS)):
            d["ruta"]["camino"] = []
            return False
        t, p = d["ruta"], self.p
        l = p.mundo.lugares.get(self.destino())
        if l is None or p.lugares.get(l.id) is not l:
            return True
        if q.dist(l.x, l.y) <= 2.5:
            self.llegar(q, l)
            return True
        if not t["camino"]:
            t["camino"] = [list(x) for x in p.mundo.ruta(q.x, q.y, l.x, l.y)]
        restante = min(float(dt), 1.)
        while t["camino"] and restante > 0:
            tx, ty = t["camino"][0]
            distancia = q.dist(tx, ty)
            if distancia <= .5:
                t["camino"].pop(0)
                continue
            tramo = min(restante, .1, distancia/max(.1, q.vel*N.paso_total(p, q)))
            antes = (q.x, q.y)
            p._andar_hacia(q, tx, ty, q.vel, tramo)
            t["atasco"] = t["atasco"]+tramo if antes == (q.x, q.y) else 0.
            restante -= tramo
            if t["atasco"] >= 10:
                t["camino"], t["atasco"] = [], 0.
                break
        if q.dist(l.x, l.y) <= 2.5:
            self.llegar(q, l)
        q.t_paso -= dt
        if q.t_paso <= 0:
            q.t_paso = .55
            p.son("paso_npc", xy=(q.x, q.y), ref=3, maxd=28, vol=.7, tono=q.tono)
        return True

    def llegar(self, q, l):
        p = self.p
        if (not self._disponible(q) or p.mundo.lugares.get(l.id) is not l
                or p.lugares.get(l.id) is not l or q.dist(l.x, l.y) > 2.5
                or l.mapa != p.mundo.id or self.destino() != l.id):
            return False
        b, d = self._libro(), self.datos()
        if not d or not self.activo() or d["ruta"]["persona"] != q._reparto_registro["id"]:
            return False
        t, r = d["ruta"], q._reparto_registro
        bolsillo = q.tr_bolsillo
        antes = copy.deepcopy(b)
        def vigente():
            return (self._libro() is b and b == antes and self._disponible(q)
                    and p.mundo.lugares.get(l.id) is l and p.lugares.get(l.id) is l
                    and q.dist(l.x, l.y) <= 2.5 and self.destino() == l.id)
        if l.id == self.s.configuracion()["deposito"]:
            if not N._abierto(p, l) or len(t["entregados"]) != 4 or not vigente():
                return False
            paga = t["reserva"]
            bolsillo["dinero"] += paga
            q.dinero = bolsillo["dinero"]
            t["reserva"], t["estado"], t["camino"] = 0, "completo", []
            self._avisar(tr("{nombre} termina el reparto y cobra {salario} euros.").format(nombre=q.nombre, salario=paga))
            return True
        pedido = next((x for x in t["clientes"] if x["lugar"] == l.id), None)
        if pedido is None or l.tipo != "casa" or l.id in t["entregados"]:
            return False
        total = t["precio"]*pedido["cantidad"]
        if b["clientes"][l.id] < total:
            return False
        falta, nuevos, dados = pedido["cantidad"], copy.deepcopy(r["carga"]), []
        for x in nuevos:
            n = min(falta, x["n"]) if not x["cad"] or x["cad"] >= p.dia else 0
            if n:
                dados.append(dict(x, n=n))
                x["n"] -= n
                falta -= n
        if falta:
            return False
        despensa = copy.deepcopy(b["despensas"][l.id])
        for lote in dados:
            p._meter(despensa, lote)
        if not vigente():
            return False
        # Ninguna función ajena se ejecuta entre estos cambios duraderos.
        b["clientes"][l.id] -= total
        b["despensas"][l.id] = despensa
        r["carga"] = [x for x in nuevos if x["n"]]
        bolsillo["dinero"] += total
        q.dinero = bolsillo["dinero"]
        t["entregados"].append(l.id)
        t["camino"] = []
        self._avisar(tr("{nombre} entrega la leche y recibe {precio} euros.").format(nombre=q.nombre, precio=total))
        return True

    def _avisar(self, texto):
        try:
            self.p.decir(texto)
        except Exception:
            registro.excepcion("reparto_leche_npc", "Aviso posterior a la contabilidad")

    def recoger(self, o):
        if not isinstance(o, Paquete):
            return False
        p, d = self.p, self.datos()
        r = o.registro
        if (not self._local() or d is None or not any(r is x for x in d["paquetes"])
                or o not in p.objetos or r["recogido"] or r["mapa"] != p.mundo.id
                or not p.truco("recoger_todo") and (p.j.veh or o.dist(*p.pos()) > 3)):
            return True
        n = p._total(r["lotes"])
        if not IP.permitido(p, "comida", self.s.configuracion()["producto"], n):
            return True
        jugador, mundo = p.j, p.mundo
        cuerpo = (getattr(jugador, "ciclo_vida", {}) or {}).get("jugador", {}).get("id")
        generacion = jugador.stats.get("generacion", 0)
        antes, dinero, recibo = copy.deepcopy(jugador.encima), jugador.dinero, copy.deepcopy(r)
        nuevos = copy.deepcopy(antes)
        p._sanear(nuevos)
        usado = p._total(nuevos)
        if usado+n > capacidad(p, COCINA.entero("capacidad_encima"), usado, n):
            return True
        for lote in r["lotes"]:
            p._meter(nuevos, lote)
        if (not self._local() or p.j is not jugador or p.mundo is not mundo or self.datos() is not d
                or p.j.encima != antes or p.j.dinero != dinero or r != recibo or r["recogido"]
                or p.j.stats.get("generacion", 0) != generacion
                or (p.j.ciclo_vida or {}).get("jugador", {}).get("id") != cuerpo
                or not any(r is x for x in d["paquetes"]) or o not in p.objetos
                or not p.truco("recoger_todo") and (p.j.veh or o.dist(*p.pos()) > 3)):
            return True
        p.j.encima = nuevos
        r["recogido"], o.recogido = True, True
        p.objetos.remove(o)
        if o.canal:
            o.canal.parar()
            o.canal = None
        self._avisar(tr("Recoges la leche del reparto; conserva su fecha de caducidad."))
        return True

    def heredar(self, dias):
        d = self.datos()
        if not d:
            return
        for r in d["gente"]:
            for x in r["carga"]:
                if x["cad"]:
                    x["cad"] += int(dias)
        for r in d["paquetes"]:
            for x in r["lotes"]:
                if x["cad"]:
                    x["cad"] += int(dias)
        self.actualizar()
