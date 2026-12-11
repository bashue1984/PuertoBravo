"""Rondas de leche: mercancía real, hogares con saldo y salario reservado."""
import copy
import math

from . import ciclo_vida as C, equipo_especial, movilidad_personal, necesidades_npc
from .estado_infancia import activa as infancia_activa
from .i18n import tr
from .subsistemas import Subsistema, registrar


def _entero(n, minimo=0, maximo=1000000):
    return isinstance(n, int) and not isinstance(n, bool) and minimo <= n <= maximo


@registrar
class RepartoLeche(Subsistema):
    nombre = "reparto_leche"

    def conectar(self, eventos):
        eventos.escuchar("jugador", self._jugador)

    def _jugador(self, dt=0):
        if getattr(self.p.app, "partida", None) is self.p:
            self.liquidar_ajenos()

    def configuracion(self):
        filas = self.p.datos.get("reparto_leche", [])
        if not isinstance(filas, list) or len(filas) != 1 or not isinstance(filas[0], dict):
            return None
        c = filas[0]
        clientes = c.get("clientes")
        if (not all(isinstance(c.get(k), str) and c[k] for k in ("id", "nombre", "ayuda", "deposito", "producto"))
                or not all(_entero(c.get(k)) for k in ("existencias", "fondos", "salario"))
                or not isinstance(clientes, list) or len(clientes) != 4):
            return None
        ids = []
        for x in clientes:
            if (not isinstance(x, dict) or not isinstance(x.get("lugar"), str)
                    or not _entero(x.get("cantidad"), 1, 20) or not _entero(x.get("saldo"))):
                return None
            l = self.p.lugares.get(x["lugar"])
            if l is None or l.tipo != "casa" or l.mapa != self.p.lugares.get(c["deposito"], l).mapa:
                return None
            ids.append(x["lugar"])
        d = self.p.lugares.get(c["deposito"])
        if (len(set(ids)) != 4 or c["deposito"] in ids or d is None
                or self.p.producto(c["producto"]) is None):
            return None
        return c

    def _libro(self):
        c = self.configuracion()
        if c is None:
            return None
        return self.j.reparto_leche.datos.setdefault(c["id"], {
            "stock": c["existencias"], "caja": c["fondos"],
            "clientes": {x["lugar"]: x["saldo"] for x in c["clientes"]},
            "despensas": {x["lugar"]: [] for x in c["clientes"]},
            "ultimo_dia": -1, "secuencia": 0, "contrato": None})

    def liquidar_ajenos(self):
        """Muerte/cambio de cuerpo: conserva las cuentas y devuelve solo la reserva."""
        cuerpo = (getattr(self.j, "ciclo_vida", {}) or {}).get("jugador", {})
        for b in self.j.reparto_leche.datos.values():
            if not isinstance(b, dict):
                continue
            t = b.get("contrato")
            if (isinstance(t, dict) and t.get("estado") == "activo"
                    and (t.get("cuerpo") != cuerpo.get("id") or cuerpo.get("muerto")
                         or cuerpo.get("desaparecido") or self.j.salud <= 0)):
                self._cerrar(b, "cancelado")

    def heredar(self, viejo, dias=0):
        """Copiar el mundo al heredero, cancelar el contrato y rebasar su fecha una vez."""
        self.j.reparto_leche.de_dict(viejo)
        for b in self.j.reparto_leche.datos.values():
            if not isinstance(b, dict):
                continue
            if isinstance(b.get("contrato"), dict) and b["contrato"].get("estado") == "activo":
                self._cerrar(b, "cancelado")
            if _entero(b.get("ultimo_dia"), -1000000):
                b["ultimo_dia"] += int(dias)

    @staticmethod
    def _cerrar(b, estado):
        t = b["contrato"]
        b["caja"] += t.get("reserva", 0)
        t["reserva"], t["estado"] = 0, estado

    def aqui(self, l, *, jugador=None, cuerpo=None, mundo=None):
        p, j = self.p, self.j
        if (getattr(p.app, "partida", None) is not p or not necesidades_npc.local(p)
                or jugador is not None and j is not jugador or mundo is not None and p.mundo is not mundo
                or l is None or p.lugares.get(l.id) is not l or p.mundo.lugares.get(l.id) is not l
                or p.mapas.get(p.mundo.id) is not p.mundo or l.mapa != p.mundo.id
                or j.veh is not None or p.transicion or p.caida or j.salud <= 0
                or infancia_activa(p) or equipo_especial.incapacitado(p, j)
                or movilidad_personal.activo(p) or math.hypot(l.x - j.x, l.y - j.y) > 7):
            return False
        c = (getattr(j, "ciclo_vida", {}) or {}).get("jugador", {})
        if (c.get("edad_dias", 0) < 18 * C.ANIO or c.get("muerto") or c.get("desaparecido")
                or (getattr(j, "ciclo_vida", {}) or {}).get("muerte_pendiente")
                or cuerpo is not None and c.get("id") != cuerpo):
            return False
        cfg = self.configuracion()
        return (cfg is not None and l.id in [cfg["deposito"]] + [x["lugar"] for x in cfg["clientes"]]
                and (l.id != cfg["deposito"] or p.lugar_abierto(l)))

    def preparar(self, l):
        if getattr(self.p.app, "partida", None) is not self.p or not necesidades_npc.local(self.p):
            return False
        C.cuerpo(self.p)
        self.liquidar_ajenos()
        return self.aqui(l)

    def solicitud(self, l, permiso):
        if not callable(permiso) or not permiso() or not self.aqui(l):
            return None
        c = self.configuracion()
        d = self.p.lugares[c["deposito"]]
        b = self._libro()
        return {"sistema": self, "jugador": self.j, "cuerpo": C.cuerpo(self.p)["id"],
                "mundo": self.p.mundo, "lugar": l, "permiso": permiso, "usada": False,
                "precio": self.p.precio_producto(d, self.p.producto(c["producto"])),
                "secuencia": b["secuencia"], "salario": int(c["salario"] * self.p.mult_trabajo("leche"))}

    def _vigente(self, l, s):
        return (isinstance(s, dict) and s.get("sistema") is self and not s["usada"]
                and s["lugar"] is l and s["permiso"]()
                and self.aqui(l, jugador=s["jugador"], cuerpo=s["cuerpo"], mundo=s["mundo"]))

    def _resultado(self, ok, motivo, **datos):
        return dict(ok=ok, motivo=motivo, **datos)

    def resumen(self):
        self.liquidar_ajenos()
        b = self._libro()
        return copy.deepcopy(b) if b is not None else {}

    def aceptar(self, l, s):
        if not self._vigente(l, s):
            return self._resultado(False, "contexto")
        c, b = self.configuracion(), self._libro()
        t = b.get("contrato")
        if (l.id != c["deposito"] or t and t.get("estado") == "activo"
                or self.p.dia <= b["ultimo_dia"] or self.p.trabajo or self.p.mision or self.j.estrellas):
            return self._resultado(False, "ocupado")
        precio = self.p.precio_producto(l, self.p.producto(c["producto"]))
        salario = int(c["salario"] * self.p.mult_trabajo("leche"))
        n = sum(x["cantidad"] for x in c["clientes"])
        if precio != s["precio"] or salario != s["salario"] or b["secuencia"] != s["secuencia"]:
            return self._resultado(False, "precio")
        if b["stock"] < n or b["caja"] < salario:
            return self._resultado(False, "deposito")
        if any(b["clientes"].get(x["lugar"], 0) < precio * x["cantidad"] for x in c["clientes"]):
            return self._resultado(False, "clientes")
        if self.j.dinero < precio * n:
            return self._resultado(False, "dinero")
        # La consulta nativa sanea lotes: trabaja sobre una copia y restaura ante rechazo.
        original = self.j.encima
        self.j.encima = copy.deepcopy(original)
        try:
            cabe = self.p.encima_cabe(n)
            lotes = self.j.encima
        finally:
            self.j.encima = original
        if cabe < n:
            return self._resultado(False, "capacidad")
        self.p._meter(lotes, self.p._lote_de(self.p.producto(c["producto"]), n))
        if not self.p.pagar(precio * n):
            return self._resultado(False, "dinero")
        s["usada"] = True
        b["stock"] -= n
        b["caja"] += precio * n - salario
        b["ultimo_dia"], b["secuencia"] = self.p.dia, b["secuencia"] + 1
        b["contrato"] = {"id": b["secuencia"], "cuerpo": s["cuerpo"], "estado": "activo",
                         "precio": precio, "producto": c["producto"], "reserva": salario,
                         "clientes": copy.deepcopy(c["clientes"]), "entregados": []}
        self.j.encima = lotes
        self.j.stats["compras"] = self.j.stats.get("compras", 0) + 1
        self.j.stats["gastado_comida"] = self.j.stats.get("gastado_comida", 0) + precio * n
        return self._resultado(True, "aceptado", precio=precio * n, salario=salario)

    def _contrato(self):
        self.liquidar_ajenos()
        b = self._libro()
        t = b.get("contrato") if b else None
        return t if isinstance(t, dict) and t.get("estado") == "activo" else None

    def entregar(self, l, s):
        if not self._vigente(l, s):
            return self._resultado(False, "contexto")
        t, b = self._contrato(), self._libro()
        if t is None or t["id"] != s["secuencia"] or l.id in t["entregados"]:
            return self._resultado(False, "pedido")
        x = next((x for x in t["clientes"] if x["lugar"] == l.id), None)
        if x is None:
            return self._resultado(False, "pedido")
        total = t["precio"] * x["cantidad"]
        if b["clientes"].get(l.id, 0) < total:
            return self._resultado(False, "clientes")
        lotes, falta = copy.deepcopy(self.j.encima), x["cantidad"]
        entregado = []
        for lote in lotes:
            if (lote.get("id") == t["producto"] and _entero(lote.get("n"), 1)
                    and _entero(lote.get("cad")) and (not lote["cad"] or lote["cad"] >= self.p.dia)):
                n = min(falta, lote["n"])
                if n:
                    entregado.append(dict(lote, n=n))
                lote["n"] -= n
                falta -= n
        if falta:
            return self._resultado(False, "carga")
        s["usada"] = True
        self.j.encima = [x for x in lotes if x.get("n", 0) > 0]
        b["clientes"][l.id] -= total
        t["entregados"].append(l.id)
        despensa = b.setdefault("despensas", {}).setdefault(l.id, [])
        for lote in entregado:
            self.p._meter(despensa, lote)
        self.j.stats["leche_entregada"] = self.j.stats.get("leche_entregada", 0) + x["cantidad"]
        self.p.dar_dinero(total)
        self.p.son("timbre", cat="interfaz")
        return self._resultado(True, "entregado", precio=total)

    def cobrar(self, l, s):
        if not self._vigente(l, s):
            return self._resultado(False, "contexto")
        t = self._contrato()
        if (l.id != self.configuracion()["deposito"] or t is None
                or t["id"] != s["secuencia"] or len(t["entregados"]) != 4):
            return self._resultado(False, "pedido")
        s["usada"] = True
        paga = t["reserva"]
        t["reserva"], t["estado"] = 0, "cobrado"
        self.j.stats["servicios"] = self.j.stats.get("servicios", 0) + 1
        self.p.dar_dinero(paga)
        self.p.servicio_hecho("leche", tr("reparto de leche"), base_pension=paga)
        return self._resultado(True, "cobrado", salario=paga)

    def cancelar(self, l, s):
        if not self._vigente(l, s):
            return self._resultado(False, "contexto")
        t = self._contrato()
        if t is None or t["id"] != s["secuencia"]:
            return self._resultado(False, "pedido")
        s["usada"] = True
        self._cerrar(self._libro(), "cancelado")
        return self._resultado(True, "cancelado")

    def siguiente(self):
        t, c = self._contrato(), self.configuracion()
        if t is None or c is None:
            return None
        ident = next((x["lugar"] for x in t["clientes"] if x["lugar"] not in t["entregados"]), c["deposito"])
        return self.p.lugares.get(ident)

    def marcar_destino(self, l, s):
        if not self._vigente(l, s) or (destino := self.siguiente()) is None:
            return self._resultado(False, "contexto")
        s["usada"] = True
        self.p.fijar_gps(destino)
        return self._resultado(True, "gps")
