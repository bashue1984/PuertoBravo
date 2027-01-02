"""Admisión y caja de clientes reales, con el cobro nativo una sola vez."""
import copy
import math

from . import ciclo_vida as C, necesidades_npc as N, nucleo_estado as NE


class CajaClientes:
    def __init__(self, sistema):
        self.sistema, self.p = sistema, sistema.p
        self.pendientes = {}

    def _escena(self):
        return getattr(self.p, "_combate_interior", None)

    def admitir(self, q, l):
        """Solo aplaza una admisión nueva, ya validada por necesidades_npc."""
        s, p = self._escena(), self.p
        if (s is None or s.plano is None or s.plano.datos.get("fachada") or s.l is not l or not self.sistema.vigente(s)
                or p.mundo is not s.mundo.origen or s._contexto is not None
                or q in self.pendientes or getattr(q, "necesidades_lugar", None)
                or not N.humano(q) or not N._libre(p, q) or NE.espiritual(p, q)):
            return False
        a = getattr(q, "necesidades_npc", {})
        if a.get("fase") != "camino" or a.get("lugar") != l.id or a.get("pagado") or a.get("recibo_comercio"):
            return False
        self.pendientes[q] = {"escena": s, "cuerpo": C.cuerpo(p, q)["id"], "estado": a,
                             "retorno": copy.deepcopy(a.get("retorno")), "cobrando": False}
        q.necesidades_lugar, q.necesidades_mapa = l.id, l.mapa
        return True

    def _valido(self, q, r):
        s = r["escena"]
        return (self.pendientes.get(q) is r and self.sistema.vigente(s)
                and q in N.actores(self.p) and N.humano(q) and N._libre(self.p, q)
                and not NE.espiritual(self.p, q) and C.cuerpo(self.p, q)["id"] == r["cuerpo"]
                and getattr(q, "necesidades_npc", None) is r["estado"]
                and r["estado"].get("fase") == "camino"
                and q.necesidades_lugar == s.l.id and q.necesidades_mapa == s.l.mapa)

    def esperando(self, q):
        r = self.pendientes.get(q)
        return r is not None and not r["cobrando"] and self._valido(q, r)

    def primero(self, s):
        return next((q for q, r in self.pendientes.items() if r["escena"] is s and self._valido(q, r)), None)

    def destino(self, s, q):
        if not self.esperando(q):
            return None
        punto = s.plano.mostrador if self.primero(s) is q else s.plano.datos["clientes"][0]
        return punto["x"], punto["y"]

    def _retirar(self, q, r, caminar):
        if self.pendientes.get(q) is not r:
            return
        self.pendientes.pop(q)
        if (not N.humano(q) or C.cuerpo(self.p, q)["id"] != r["cuerpo"]
                or getattr(q, "necesidades_npc", None) is not r["estado"]):
            return
        retorno = r["retorno"]
        if not N._libre(self.p, q):
            q.necesidades_npc = {}
            if q not in r["escena"].gente:
                q.necesidades_lugar = q.necesidades_mapa = None
            return
        if caminar:
            q.necesidades_npc = {"fase": "salir", "mapa": r["escena"].l.mapa,
                                 "retorno": retorno or {"xy": [r["escena"].l.x, r["escena"].l.y],
                                                        "bloque": q.bloque, "u": q.u, "estado": "paseo"}}
            return
        N.interrumpir(self.p, q)
        if retorno:
            x, y = retorno["xy"]
            q.necesidades_npc = {"fase": "volver", "mapa": r["escena"].l.mapa, "retorno": retorno,
                                 "ruta": [list(punto) for punto in r["escena"].mundo.origen.ruta(q.x, q.y, x, y)] or [[x, y]]}

    def vigilar(self, s):
        for q, r in list(self.pendientes.items()):
            if r["escena"] is s and not self._valido(q, r):
                self._retirar(q, r, caminar=False)
            elif r["escena"] is s and (not N._abierto(self.p, s.l) or self.sistema.dependiente(s) is None):
                self._retirar(q, r, caminar=True)

    def cobrar(self, s):
        """El exterior restaurado valida su puerta; el plano acredita la caja."""
        p = self.p
        if s._contexto is not None or p.mundo is not s.mundo.origen or not self.sistema.vigente(s):
            return False
        q = self.primero(s)
        if q is None or q not in s.gente or q not in s.posiciones:
            return False
        r = self.pendientes[q]
        caja = s.plano.mostrador
        if math.dist(s.posiciones[q], (caja["x"], caja["y"])) > s.plano.datos["radio_interaccion"]:
            return False
        dependiente = self.sistema.dependiente(s)
        if dependiente is None or dependiente is q or not N._abierto(self.p, s.l):
            self._retirar(q, r, caminar=True)
            return False
        r["cobrando"] = True
        try:
            comprado = N._entrar(p, q)
        finally:
            r["cobrando"] = False
        if comprado and q.necesidades_npc is r["estado"] and q.necesidades_npc.get("fase") == "cuidado":
            self.pendientes.pop(q, None)
            return True
        # El cobro nativo puede interrumpir al detectar un precio, género o
        # bolsillo ya inválido. Sale sin cobrar por una ruta física propia.
        if N.humano(q) and C.cuerpo(p, q)["id"] == r["cuerpo"] and N._libre(p, q):
            q.necesidades_npc = r["estado"]
            q.necesidades_lugar, q.necesidades_mapa = s.l.id, s.l.mapa
        self._retirar(q, r, caminar=True)
        return False

    def cancelar(self, s=None):
        """Guardar o salir conserva el retorno sin convertirlo en una compra."""
        for q, r in list(self.pendientes.items()):
            if s is None or r["escena"] is s:
                self._retirar(q, r, caminar=False)
