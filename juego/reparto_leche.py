"""Rondas de leche: mercancía real, hogares con saldo y salario reservado."""
import copy
import math
from dataclasses import dataclass
import weakref

from . import ciclo_vida as C, equipo_especial, movilidad_personal, necesidades_npc, encuentros
from . import infancia_pertenencias as IP, registro
from . import reparto_npc as RN, envases_leche as EL, energia_vehiculos as EV
from .recursos_oficios import AJ as RECURSOS
from .compra import AJ as COCINA
from .trucos_supervivencia import capacidad
from .estado_infancia import activa as infancia_activa
from . import acceso_propietarios
from .i18n import tr
from .subsistemas import Subsistema, registrar


def _entero(n, minimo=0, maximo=1000000):
    return isinstance(n, int) and not isinstance(n, bool) and minimo <= n <= maximo


def _aplicar(destino, origen):
    """Mantiene identidades de estados, diccionarios y listas ya usados por el motor."""
    for k in list(destino):
        if k not in origen:
            del destino[k]
    for k, v in origen.items():
        actual = destino.get(k)
        if actual == v:
            continue
        if isinstance(actual, dict) and isinstance(v, dict):
            _aplicar(actual, v)
        elif isinstance(actual, list) and isinstance(v, list):
            actual[:] = copy.deepcopy(v)
        elif type(actual) is type(v) and hasattr(actual, "__dict__"):
            _aplicar(actual.__dict__, v.__dict__)
        else:
            destino[k] = copy.deepcopy(v)


@dataclass(eq=False)
class Solicitud:
    jugador: object
    cuerpo: str
    generacion: int
    mundo: object
    lugar: object
    menu: object
    permiso: object
    datos: object
    libro: object
    copia: dict
    precio: int
    salario: int
    secuencia: int
    dinero: object
    encima: list
    mochila: list
    configuracion: dict
    cantidad: int
    vehiculo: object


@registrar
class RepartoLeche(Subsistema):
    nombre = "reparto_leche"

    def __init__(self, p):
        super().__init__(p)
        self._solicitudes = weakref.WeakKeyDictionary()
        self._contabilizando = False

    def conectar(self, eventos):
        eventos.escuchar("jugador", self._jugador)
        eventos.escuchar("tiempo", self._tiempo)
        eventos.escuchar("antes_guardar", self._guardar_npc)
        eventos.escuchar("antes_cambiar_mapa", self._salir_npc)
        eventos.escuchar("mapa_cargado", self._entrar_npc)
        eventos.escuchar("espiritu_cambia", self._cambio_cuerpo)

    def _cambio_cuerpo(self, antes, despues, motivo):
        self.liquidar_ajenos()

    def _tiempo(self, minutos, dt):
        if not self._contabilizando:
            RN.actualizar(self, minutos, dt)

    def _guardar_npc(self):
        if self.j.reparto_leche.datos:
            RN.guardar(self)

    def _salir_npc(self):
        if self.j.reparto_leche.datos:
            RN.retirar(self)

    def _entrar_npc(self):
        RN.restaurar(self)

    def recoger_envases(self, l, s):
        return EL.recoger(self, l, s)

    def devolver_envases(self, l, s):
        return EL.devolver(self, l, s)

    def cargar_electrico(self, l, s):
        if not self._vigente(l, s) or l.id != self.configuracion()["deposito"]:
            return self._resultado(False, "contexto")
        v = EV.cercano(self.p, l)
        self._solicitudes[s] = True
        return self._resultado(bool(EV.cargar(self.p, v, l)), "recarga")

    def alternar_npc(self, l, s):
        if not self._vigente(l, s):
            return self._resultado(False, "contexto")
        def cambiar(b):
            e = b.setdefault("reparto_npc", {"v": 1, "habilitado": True, "ultimo": -1, "ronda": None, "salarios": 0})
            e["habilitado"] = not e["habilitado"]
        return self._commit(l, s, cambiar, self._resultado(True, "npc"))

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
        datos = self.j.reparto_leche.datos
        if c is None or not isinstance(datos, dict) or datos and c["id"] not in datos:
            return None
        if not datos:
            datos[c["id"]] = {
                "stock": c["existencias"], "caja": c["fondos"],
                "clientes": {x["lugar"]: x["saldo"] for x in c["clientes"]},
                "despensas": {x["lugar"]: [] for x in c["clientes"]},
                "ultimo_dia": -1, "secuencia": 0, "contrato": None}
        b = datos[c["id"]]
        return b if self._valido(b, c) else None

    def _valido(self, b, c):
        ids = {x["lugar"] for x in c["clientes"]}
        if (not isinstance(b, dict) or not all(_entero(b.get(k)) for k in ("stock", "caja", "secuencia"))
                or not _entero(b.get("ultimo_dia"), -1000000)
                or not isinstance(b.get("clientes"), dict) or set(b["clientes"]) != ids
                or not all(_entero(v) for v in b["clientes"].values())
                or not isinstance(b.get("despensas"), dict) or set(b["despensas"]) != ids):
            return False
        for lotes in b["despensas"].values():
            if (not isinstance(lotes, list) or any(not isinstance(x, dict)
                    or not _entero(x.get("n"), 1) or not _entero(x.get("cad"), -1000000)
                    or not isinstance(x.get("id"), str) or self.p.producto(x.get("id")) is None for x in lotes)):
                return False
        if "envases" in b and EL.estado(b) is None:
            return False
        t = b.get("contrato")
        if t is None:
            return True
        if (not isinstance(t, dict) or t.get("estado") not in ("activo", "cancelado", "cobrado")
                or not _entero(t.get("id"), 1) or t["id"] != b["secuencia"]
                or not isinstance(t.get("cuerpo"), str) or not t["cuerpo"]
                or not _entero(t.get("generacion")) or not _entero(t.get("reserva"))
                or not _entero(t.get("precio"), 1) or self.p.producto(t.get("producto")) is None
                or not isinstance(t.get("clientes"), list) or len(t["clientes"]) != 4
                or not isinstance(t.get("entregados"), list)
                or any(not isinstance(x, str) for x in t["entregados"])
                or len(set(t["entregados"])) != len(t["entregados"]) or not set(t["entregados"]) <= ids):
            return False
        return (all(isinstance(x, dict) and isinstance(x.get("lugar"), str) and x.get("lugar") in ids and _entero(x.get("cantidad"), 1, 20)
                    for x in t["clientes"]) and {x["lugar"] for x in t["clientes"]} == ids
                and (t["estado"] == "activo" or t["reserva"] == 0))

    def liquidar_ajenos(self):
        """Muerte/cambio de cuerpo: conserva las cuentas y devuelve solo la reserva."""
        if self._contabilizando:
            return
        cuerpo = (getattr(self.j, "ciclo_vida", {}) or {}).get("jugador", {})
        c = self.configuracion()
        if c is None:
            return
        b = self.j.reparto_leche.datos.get(c["id"])
        if not self._valido(b, c):
            return
        t = b.get("contrato")
        if (t and t["estado"] == "activo" and (t["cuerpo"] != cuerpo.get("id")
                or t["generacion"] != self.j.stats.get("generacion", 0) or cuerpo.get("muerto")
                or cuerpo.get("desaparecido") or self.j.salud <= 0)):
            self._cerrar(b, "cancelado")

    def heredar(self, viejo, dias=0):
        """Copiar el mundo al heredero, cancelar el contrato y rebasar su fecha una vez."""
        self.j.reparto_leche.de_dict(viejo)
        c = self.configuracion()
        b = self.j.reparto_leche.datos.get(c["id"]) if c else None
        if c is None or not self._valido(b, c):
            return
        if b.get("contrato") and b["contrato"]["estado"] == "activo":
            self._cerrar(b, "cancelado")
        if b["ultimo_dia"] != -1:
            b["ultimo_dia"] += int(dias)
        for lotes in b["despensas"].values():
            for lote in lotes:
                if lote["cad"]:
                    lote["cad"] += int(dias)

    @staticmethod
    def _cerrar(b, estado):
        t = b["contrato"]
        b["caja"] += t.get("reserva", 0)
        t["reserva"], t["estado"] = 0, estado

    def _junto_al_local(self, l):
        p, v = self.p, self.j.veh
        if v is not None and (not p.truco_en_vehiculo_al_sitio() or v not in p.vehiculos or v.muerto):
            return False
        x, y = (v.x, v.y) if v is not None else (self.j.x, self.j.y)
        if not all(isinstance(n, (int, float)) and math.isfinite(n) for n in (l.x, l.y, x, y)):
            return False
        if v is None:
            return math.hypot(l.x - x, l.y - y) <= 7
        return abs(v.vel) < 2.5 and p._cerca_lugar(l, x, y, 7)

    def aqui(self, l, *, jugador=None, cuerpo=None, mundo=None):
        p, j = self.p, self.j
        if (getattr(p.app, "partida", None) is not p or not necesidades_npc.local(p)
                or jugador is not None and j is not jugador or mundo is not None and p.mundo is not mundo
                or l is None or p.lugares.get(l.id) is not l or p.mundo.lugares.get(l.id) is not l
                or p.mapas.get(p.mundo.id) is not p.mundo or l.mapa != p.mundo.id
                or p.transicion or p.caida or j.salud <= 0
                or infancia_activa(p) or equipo_especial.incapacitado(p, j)
                or movilidad_personal.activo(p) or IP.menor(p)
                or not self._junto_al_local(l)):
            return False
        c = (getattr(j, "ciclo_vida", {}) or {}).get("jugador", {})
        if (c.get("edad_dias", 0) < 18 * C.ANIO or c.get("muerto") or c.get("desaparecido")
                or (getattr(j, "ciclo_vida", {}) or {}).get("muerte_pendiente")
                or cuerpo is not None and c.get("id") != cuerpo):
            return False
        cfg = self.configuracion()
        return (cfg is not None and l.id in [cfg["deposito"]] + [x["lugar"] for x in cfg["clientes"]]
                and (l.id != cfg["deposito"] or (p.lugar_abierto(l) and encuentros.local_abierto(p, l)[0]
                     and not p.entrada_vetada(l) and not p.portero_no_deja(l))))

    def preparar(self, l):
        if getattr(self.p.app, "partida", None) is not self.p or not necesidades_npc.local(self.p):
            return False
        C.cuerpo(self.p)
        self.liquidar_ajenos()
        return self.aqui(l)

    def solicitud(self, l, permiso):
        if not callable(permiso) or not permiso() or not self.aqui(l) or not self.p.app.pila:
            return None
        c, b = self.configuracion(), self._libro()
        if b is None:
            return None
        d = self.p.lugares[c["deposito"]]
        s = Solicitud(self.j, C.cuerpo(self.p)["id"], self.j.stats.get("generacion", 0),
                      self.p.mundo, l, self.p.app.pila[-1], permiso, self.j.reparto_leche.datos,
                      b, copy.deepcopy(b), self.p.precio_producto(d, self.p.producto(c["producto"])),
                      int(c["salario"] * self.p.mult_trabajo("leche")), b["secuencia"], self.j.dinero, copy.deepcopy(self.j.encima), copy.deepcopy(self.j.mochila),
                      copy.deepcopy(c), sum(x["cantidad"] for x in c["clientes"]), self.j.veh)
        self._solicitudes[s] = False
        return s

    def _vigente(self, l, s):
        def igual():
            return (isinstance(s, Solicitud) and self._solicitudes.get(s) is False
                    and not self._contabilizando and s.lugar is l and s.jugador is self.j
                    and s.vehiculo is self.j.veh
                    and s.generacion == self.j.stats.get("generacion", 0)
                    and s.datos is self.j.reparto_leche.datos and self._libro() is s.libro
                    and s.configuracion == self.configuracion()
                    and s.copia == s.libro and s.dinero == self.j.dinero and s.encima == self.j.encima
                    and s.mochila == self.j.mochila
                    and bool(self.p.app.pila) and self.p.app.pila[-1] is s.menu)
        return (igual() and bool(s.permiso()) and igual()
                and self.aqui(l, jugador=s.jugador, cuerpo=s.cuerpo, mundo=s.mundo))

    def _commit(self, l, s, cambiar, resultado):
        """Contabilidad nativa sobre una copia; el estado queda confirmado antes de la voz."""
        if not self._vigente(l, s):
            return self._resultado(False, "contexto")
        p, j = self.p, self.j
        # La contabilidad no debe clonar la furgoneta del mundo, sus
        # pasajeros ni los canales de sonido activos de su motor.
        copia = copy.deepcopy(j, {id(j.veh): j.veh} if j.veh is not None else {})
        avisos, restaurar = [], []
        caches = [(k, hasattr(p, k), getattr(p, k, None)) for k in ("_sucesion_actores", "_sucesion_empleados")]
        for k, _, _ in caches:
            setattr(p, k, {})
        for obj, nombre in ((p, "son"), (p, "decir"), (p.app, "son"), (p.app, "decir"), (p.app, "abrir")):
            propio, original = nombre in obj.__dict__, getattr(obj, nombre)
            restaurar.append((obj, nombre, propio, original))
            setattr(obj, nombre, lambda *args, f=original, **kw: avisos.append((f, args, kw)))
        propio, incidente = "_hon_incidencia" in p.__dict__, p._hon_incidencia
        restaurar.append((p, "_hon_incidencia", propio, incidente))
        p._hon_incidencia = lambda c, ct: avisos.append((incidente, (c, j.contrato), {}))
        self._contabilizando = True
        try:
            p.j = copia
            cambiar(copia.reparto_leche.datos[self.configuracion()["id"]])
            if (p.j is not copia or copia.veh is not s.vehiculo
                    or copia.stats.get("generacion", 0) != s.generacion
                    or copia.ciclo_vida.get("jugador", {}).get("id") != s.cuerpo
                    or not self._valido(copia.reparto_leche.datos[self.configuracion()["id"]], self.configuracion())):
                raise ValueError("identidad o cuentas cambiadas durante la contabilidad")
        except Exception:
            registro.excepcion("reparto_leche", "Contabilidad del reparto cancelada antes de confirmar")
            return self._resultado(False, "contabilidad")
        finally:
            p.j = j
            self._contabilizando = False
            for k, existia, valor in caches:
                if existia:
                    setattr(p, k, valor)
                else:
                    p.__dict__.pop(k, None)
            for obj, nombre, propio, original in reversed(restaurar):
                if propio:
                    setattr(obj, nombre, original)
                else:
                    delattr(obj, nombre)
        if not self._vigente(l, s):
            return self._resultado(False, "contexto")
        _aplicar(j.__dict__, copia.__dict__)
        self._solicitudes[s] = True
        for f, args, kw in avisos:
            try:
                f(*args, **kw)
            except Exception:
                registro.excepcion("reparto_leche", "Aviso del reparto fallido tras confirmar la contabilidad")
        return resultado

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
        if b is None:
            return self._resultado(False, "deposito")
        t = b.get("contrato")
        if (l.id != c["deposito"] or t and t.get("estado") == "activo"
                or self.p.dia <= b["ultimo_dia"] or self.p.trabajo or self.p.mision or (self.j.estrellas and not self.p.truco("trabajar_buscado") and not acceso_propietarios.permite(self.p, l))):
            return self._resultado(False, "ocupado")
        precio = self.p.precio_producto(l, self.p.producto(c["producto"]))
        salario = int(c["salario"] * self.p.mult_trabajo("leche"))
        n = sum(x["cantidad"] for x in c["clientes"])
        if precio != s.precio or salario != s.salario or b["secuencia"] != s.secuencia:
            return self._resultado(False, "precio")
        if b["stock"] < n or b["caja"] < salario:
            return self._resultado(False, "deposito")
        if any(b["clientes"].get(x["lugar"], 0) < (precio + int(RECURSOS("fianza_envase"))) * x["cantidad"] for x in c["clientes"]):
            return self._resultado(False, "clientes")
        if self.j.dinero < precio * n:
            return self._resultado(False, "dinero")
        lotes = copy.deepcopy(self.j.encima)
        self.p._sanear(lotes)
        usado = self.p._total(lotes)
        if usado + n > capacidad(self.p, COCINA.entero("capacidad_encima"), usado, n):
            return self._resultado(False, "capacidad")
        self.p._meter(lotes, self.p._lote_de(self.p.producto(c["producto"]), n))
        if (not self._vigente(l, s) or precio != self.p.precio_producto(l, self.p.producto(c["producto"]))
                or salario != int(c["salario"] * self.p.mult_trabajo("leche"))
                or not IP.permitido(self.p, "comida", c["producto"], n)):
            return self._resultado(False, "contexto")

        def cambiar(libro):
            if not self.p.pagar(precio * n):
                raise ValueError("pago rechazado")
            libro["stock"] -= n
            libro["caja"] += precio * n - salario
            libro["ultimo_dia"], libro["secuencia"] = self.p.dia, libro["secuencia"] + 1
            libro["contrato"] = {"id": libro["secuencia"], "cuerpo": s.cuerpo, "generacion": s.generacion,
                                 "estado": "activo", "precio": precio, "producto": c["producto"], "reserva": salario,
                                 "clientes": copy.deepcopy(c["clientes"]), "entregados": []}
            self.j.encima = lotes
            self.j.stats["compras"] = self.j.stats.get("compras", 0) + 1
            self.j.stats["gastado_comida"] = self.j.stats.get("gastado_comida", 0) + precio * n
        return self._commit(l, s, cambiar, self._resultado(True, "aceptado", precio=precio * n, salario=salario))

    def _contrato(self):
        self.liquidar_ajenos()
        b = self._libro()
        t = b.get("contrato") if b else None
        return t if isinstance(t, dict) and t.get("estado") == "activo" else None

    def entregar(self, l, s):
        if not self._vigente(l, s):
            return self._resultado(False, "contexto")
        t, b = self._contrato(), self._libro()
        if t is None or t["id"] != s.secuencia or l.id in t["entregados"]:
            return self._resultado(False, "pedido")
        x = next((x for x in t["clientes"] if x["lugar"] == l.id), None)
        if x is None:
            return self._resultado(False, "pedido")
        total = t["precio"] * x["cantidad"]
        if b["clientes"].get(l.id, 0) < total + int(RECURSOS("fianza_envase")) * x["cantidad"]:
            return self._resultado(False, "clientes")
        lotes, falta = copy.deepcopy(self.j.encima), x["cantidad"]
        entregado = []
        for lote in lotes:
            if (lote.get("id") == t["producto"] and _entero(lote.get("n"), 1)
                    and _entero(lote.get("cad"), -1000000) and (not lote["cad"] or lote["cad"] >= self.p.dia)):
                n = min(falta, lote["n"])
                if n:
                    entregado.append(dict(lote, n=n))
                lote["n"] -= n
                falta -= n
        if falta:
            return self._resultado(False, "carga")
        if not IP.permitido(self.p, "comida", t["producto"], x["cantidad"]):
            return self._resultado(False, "contexto")
        def cambiar(libro):
            self.j.encima = [x for x in lotes if x.get("n", 0) > 0]
            libro["clientes"][l.id] -= total
            if not EL.emitir(self, libro, l.id, x["cantidad"]):
                raise ValueError("fianza no respaldada")
            libro["contrato"]["entregados"].append(l.id)
            for lote in entregado:
                self.p._meter(libro["despensas"][l.id], lote)
            self.j.stats["leche_entregada"] = self.j.stats.get("leche_entregada", 0) + x["cantidad"]
            self.p.dar_dinero(total)
            self.p.son("timbre", cat="interfaz")
        return self._commit(l, s, cambiar, self._resultado(True, "entregado", precio=total))

    def cobrar(self, l, s):
        if not self._vigente(l, s):
            return self._resultado(False, "contexto")
        t = self._contrato()
        if (l.id != self.configuracion()["deposito"] or t is None
                or t["id"] != s.secuencia or len(t["entregados"]) != 4):
            return self._resultado(False, "pedido")
        paga = t["reserva"]
        def cambiar(libro):
            libro["contrato"]["reserva"], libro["contrato"]["estado"] = 0, "cobrado"
            self.j.stats["servicios"] = self.j.stats.get("servicios", 0) + 1
            self.p.dar_dinero(paga)
            self.p.servicio_hecho("leche", tr("reparto de leche"), base_pension=paga)
        return self._commit(l, s, cambiar, self._resultado(True, "cobrado", salario=paga))

    def cancelar(self, l, s):
        if not self._vigente(l, s):
            return self._resultado(False, "contexto")
        t = self._contrato()
        if t is None or t["id"] != s.secuencia:
            return self._resultado(False, "pedido")
        return self._commit(l, s, lambda b: self._cerrar(b, "cancelado"), self._resultado(True, "cancelado"))

    def siguiente(self):
        t, c = self._contrato(), self.configuracion()
        if t is None or c is None:
            return None
        ident = next((x["lugar"] for x in t["clientes"] if x["lugar"] not in t["entregados"]), c["deposito"])
        return self.p.lugares.get(ident)

    def marcar_destino(self, l, s):
        if not self._vigente(l, s) or (destino := self.siguiente()) is None:
            return self._resultado(False, "contexto")
        self._solicitudes[s] = True
        anterior = self.p.gps
        self.p.gps_a_lugar(destino, elegido=True)
        if self.p.gps is anterior:
            return self._resultado(False, "contexto")
        return self._resultado(True, "gps")
