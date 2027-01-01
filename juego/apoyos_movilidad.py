"""Ayudas de movilidad compartidas: cuerpos canónicos, marcha nativa y energía finita."""
import math
import copy

from . import ciclo_vida as C, espiritu_estado as E, familia_cuidados as F
from . import necesidades_npc as N, trucos_robo, movilidad_personal, encuentros
from . import trucos_supervivencia as TS
from . import apoyo_economico as AE
from .i18n import tr
from . import baterias_truco as BI
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

def numero(n, defecto=0.0):
    try:
        n = float(n)
        return n if math.isfinite(n) else defecto
    except (TypeError, ValueError, OverflowError):
        return defecto


@registrar
class ApoyosMovilidad(Subsistema):
    nombre = "apoyos_movilidad"

    def __init__(self, p):
        super().__init__(p)
        self.ultima = {}
        self.t = 0.0
        self.cursor = 0

    def conectar(self, eventos):
        eventos.escuchar("jugador", self.paso)
        eventos.escuchar("espiritu_cambia", self.cambio)

    def cambio(self, **kw):
        self.ultima.clear()

    def local(self):
        return F.local(self.p) and getattr(self.p.app, "partida", None) is self.p

    def catalogo(self):
        return [r for r in self.p.datos.get("ayudas_movilidad", ())
                if isinstance(r, dict) and r.get("id") and r.get("nombre")
                and r.get("tipo") in ("baston", "manual", "motor")]

    def ficha(self, ident):
        return next((r for r in self.catalogo() if r["id"] == ident), None)

    def estado(self, q=None, crear=False):
        c = C.cuerpo(self.p, q)
        s = c.get("apoyo_movilidad")
        if not isinstance(s, dict):
            s = {"equipo": {}, "activo": None}
            if crear:
                c["apoyo_movilidad"] = s
        if not isinstance(s.get("equipo"), dict):
            s["equipo"] = {}
        return s

    def elegible(self, q=None):
        salud = getattr(self.p.sis, "salud_social", None)
        return C.edad(self.p, q) >= 65 or bool(salud and salud.limitacion(q))

    def actual(self, q=None):
        s = self.estado(q)
        ident = s.get("activo")
        f = self.ficha(ident)
        e = s["equipo"].get(ident)
        if f and isinstance(e, dict):
            if f["tipo"] == "motor" and BI.activo(self.p, q):
                e["carga"] = 100.0
            return f, e
        return None, None

    def factor(self, q=None):
        p = self.p
        if not self.local() or q is None and (E.en_espiritu(p) or p.j.veh or movilidad_personal.activo(p)):
            return 1.0
        salud = getattr(p.sis, "salud_social", None)
        base = max(.05, min(1.0, numero(salud.movilidad(q), 1))) if salud else 1.0
        f, e = self.actual(q)
        if not p.cfg.v.get("ayudas_movilidad", True):
            return base
        if f is None:
            return base
        alivio = max(0., min(1., numero(f.get("alivio"))))
        velocidad = max(.1, min(1.5, numero(f.get("velocidad"), 1)))
        if f["tipo"] == "motor" and numero(e.get("carga")) <= 0:
            alivio, velocidad = .6, .65
        return max(.05, min(1.5, (base + (1 - base) * alivio) * velocidad))

    def urgencia(self, q):
        """Solo la parte final del trayecto al servicio, sin anular la ayuda ni el tratamiento."""
        if not self.local() or not self.elegible(q):
            return 1.
        mayor = C.edad(self.p, q) >= 65
        return 1. + (.5 if mayor else 0.) + 2. * max(0., 1. - self.factor(q))

    def descripcion(self, q=None):
        if not self.local():
            return ""
        f, e = self.actual(q)
        if f is None:
            return ""
        return (tr("Usa {equipo}. Batería: {n} por ciento.").format(equipo=tr(f["nombre"]), n=int(numero(e.get("carga"))))
                if f["tipo"] == "motor" else tr("Usa {equipo}.").format(equipo=f["nombre"]))

    def _tienda(self, l):
        p = self.p
        return (self.local() and p.cfg.v.get("ayudas_movilidad", True) and not E.observador(p) and C.adulto(p) and l is not None
                and l.tipo in ("hospital", "farmacia") and F._aqui(p, l) and p.lugar_abierto(l)
                and encuentros.local_abierto(p, l)[0] and not (p.j.locales_vetados.get(l.id) and p.dia <= numero(p.j.locales_vetados[l.id].get("hasta")))
                and (p.j.veh is None or p.truco_en_vehiculo_al_sitio()))

    def _stock(self, l, f):
        s = self.j.comunidad.movilidad.get("stock", {}).get(l.id, {})
        r = copy.deepcopy(s.get(f["id"], {"dia": self.p.dia, "cantidad": int(numero(f.get("existencias"), 3))}))
        if self.p.dia > int(numero(r.get("dia"), self.p.dia)):
            r.update(dia=self.p.dia, cantidad=int(numero(f.get("existencias"), 3)))
        return r

    def comprar(self, l, ident):
        f = self.ficha(ident)
        if not self._tienda(l) or f is None:
            return False
        e = self.estado()
        r = self._stock(l, f)
        if ident in e["equipo"] or r["cantidad"] <= 0 or not self.p.pagar(max(0, int(numero(f.get("precio"))))):
            return False
        r["cantidad"] -= 1
        self.j.comunidad.movilidad.setdefault("stock", {}).setdefault(l.id, {})[f["id"]] = r
        self.j.comunidad.movilidad["ventas"] = self.j.comunidad.movilidad.get("ventas", 0) + max(0, int(numero(f.get("precio"))))
        e = self.estado(crear=True)
        e["equipo"][ident] = {"carga": 100.0}
        e["activo"] = ident
        return True

    def equipar(self, ident):
        if not self.local() or not self.p.cfg.v.get("ayudas_movilidad", True) or E.observador(self.p) or (self.j.veh is not None and not self.p.truco_en_vehiculo_al_sitio()) or movilidad_personal.activo(self.p):
            return False
        s = self.estado(crear=True)
        if ident is not None and (ident not in s["equipo"] or self.ficha(ident) is None):
            return False
        s["activo"] = ident
        return True

    def cargar(self):
        p = self.p
        f, e = self.actual()
        if (not self.local() or E.observador(p) or not f or f["tipo"] != "motor"
                or (p.j.veh is not None and not p.truco_en_vehiculo_al_sitio()) or p.ritmo_reloj() <= 0 or numero(e.get("carga")) >= 100):
            return False
        l = p.lugar_al_alcance()
        if l is None or not F._aqui(p, l) or l.tipo not in ("hospital", "farmacia", "casa", "casa_pareja", "hotel"):
            return False
        if l.tipo == "casa" and l.id not in p.j.propiedades:
            return False
        if l.tipo in ("hospital", "farmacia", "hotel") and (not p.lugar_abierto(l) or not encuentros.local_abierto(p, l)[0]):
            return False
        cuerpo, jugador, origen = C.cuerpo(p)["id"], p.j, p.mundo
        minutos = max(1, min(1440, numero(f.get("carga_minutos"), 120)))
        precio = max(0, int(numero(f.get("carga_precio"), 2)))
        if not p.pagar(precio):
            return False
        espera = {"minutos": 0.0, "valida": True}
        def vigente():
            return (self.local() and not E.observador(p) and p.j is jugador and p.mundo is origen
                    and C.cuerpo(p)["id"] == cuerpo and self.actual()[1] is e and F._aqui(p, l))
        def tiempo(minutos, dt=0.0):
            espera["valida"] = espera["valida"] and vigente()
            if espera["valida"]:
                espera["minutos"] += max(0., numero(minutos))
        p.eventos.escuchar("tiempo", tiempo)
        try:
            p.pasar_horas(minutos / 60)
        finally:
            p.eventos.dejar("tiempo", tiempo)
        if not espera["valida"] or not vigente() or espera["minutos"] < minutos - 1e-7:
            return False
        e["carga"] = 100.
        return True

    def _gastar(self, q, dt):
        if q is self.j and (E.en_espiritu(self.p) or q.veh or movilidad_personal.activo(self.p)):
            return
        f, e = self.actual(None if q is self.j else q)
        if not f:
            return
        ident = C.cuerpo(self.p, q)["id"]
        xy = q.x, q.y, self.p.mundo.id
        anterior = self.ultima.get(ident)
        self.ultima[ident] = xy
        if anterior is None or anterior[2] != xy[2]:
            return
        distancia = math.hypot(xy[0] - anterior[0], xy[1] - anterior[1])
        if not .0001 < distancia <= 25:
            return
        if f["tipo"] == "motor":
            if BI.activo(self.p, q):
                e["carga"] = 100.0
                return
            autonomia = max(1., numero(f.get("autonomia_minutos"), 240))
            e["carga"] = max(0., min(100., numero(e.get("carga"))) - 100 * dt / (60 * autonomia))
        elif f["tipo"] == "manual" and q is self.j and not TS.activo(self.p, "reservas_fisicas"):
            self.p.aliento = max(0., numero(self.p.aliento, 100) - dt * max(0., numero(f.get("esfuerzo"), .1)))

    def _npc(self, q):
        if (not N.humano(q) or q.muerto or not self.elegible(q)
                or self.estado(q).get("activo") or not N._libre(self.p, q)):
            return
        bolsillo = trucos_robo._bolsillo(self.p, q)
        salud = getattr(self.p.sis, "salud_social", None)
        movilidad = salud.movilidad(q) if salud else 1.
        propias = numero(bolsillo.get("dinero"))
        aptas = [f for f in self.catalogo() if movilidad <= numero(f.get("factor_npc_max"), 1.)]
        ofertas = [f for f in aptas if numero(f.get("precio")) <= propias]
        if not ofertas:
            presupuesto = propias + AE.respaldo(self.p, q)
            ofertas = [f for f in aptas if numero(f.get("precio")) <= presupuesto]
        if not ofertas:
            return
        grave = movilidad < 1.
        f = (max(ofertas, key=lambda f: numero(f.get("alivio"))) if grave
             else min(ofertas, key=lambda f: numero(f.get("precio"))))
        l = next((l for l in self.p.mundo.lugares.values() if l.tipo in ("hospital", "farmacia")
                  and q.dist(l.x, l.y) <= 10 and self.p.lugar_abierto(l) and encuentros.local_abierto(self.p, l)[0]), None)
        if l is None:
            return
        r = self._stock(l, f)
        if r["cantidad"] <= 0:
            return
        if not AE.cobrar_npc(self.p, q, bolsillo, max(0, int(numero(f.get("precio"))))):
            return
        r["cantidad"] -= 1
        self.j.comunidad.movilidad.setdefault("stock", {}).setdefault(l.id, {})[f["id"]] = r
        self.j.comunidad.movilidad["ventas"] = self.j.comunidad.movilidad.get("ventas", 0) + max(0, int(numero(f.get("precio"))))
        s = self.estado(q, crear=True)
        s["equipo"][f["id"]] = {"carga": 100.}
        s["activo"] = f["id"]

    def paso(self, dt):
        if not self.local() or not self.p.cfg.v.get("ayudas_movilidad", True):
            return
        dt = max(0., min(.25, numero(dt)))
        self._gastar(self.j, dt)
        actores = [q for q in N.actores(self.p) if N.humano(q) and not q.muerto]
        for q in actores:
            if getattr(q, "ciclo_vida", {}).get("apoyo_movilidad"):
                self._gastar(q, dt)
        self.t += dt
        if self.t >= 1 and actores:
            self.t = 0.
            for n in range(min(8, len(actores))):
                self._npc(actores[(self.cursor + n) % len(actores)])
            self.cursor = (self.cursor + 8) % len(actores)
        presentes = {C.cuerpo(self.p)["id"]} | {getattr(q, "ciclo_vida", {}).get("id") for q in actores}
        for ident in tuple(self.ultima):
            if ident not in presentes:
                self.ultima.pop(ident, None)

    def menu(self, l=None):
        p, cuerpo, jugador = self.p, C.cuerpo(self.p)["id"], self.j
        def vigente():
            return self.local() and p.j is jugador and C.cuerpo(p)["id"] == cuerpo and not E.observador(p)
        def hacer(fn):
            if vigente():
                p.decir(tr("Operación completada.") if fn() else tr("No se pudo completar. Comprueba tu equipo, tu ubicación, el reloj y el dinero."), True)
                if m in p.app.pila:
                    m.refrescar(False)
        def opciones():
            if not vigente():
                return []
            ops = []
            s = self.estado()
            for f in self.catalogo():
                if f["id"] in s["equipo"]:
                    ops.append(Opcion(tr(f["nombre"]), lambda f=f: hacer(lambda: self.equipar(f["id"])),
                                      ayuda=tr("Equipo guardado en este cuerpo. Intro lo equipa para moverte con las flechas habituales.")))
                elif self._tienda(l):
                    ops.append(Opcion(tr("Comprar {equipo}: {precio} euros").format(equipo=f["nombre"], precio=f["precio"]),
                                      lambda f=f: hacer(lambda: self.comprar(l, f["id"])),
                                      ayuda=tr("Compra una unidad del stock del local, paga el precio indicado y la equipa.")))
            ops += [Opcion(tr("Guardar la ayuda de movilidad"), lambda: hacer(lambda: self.equipar(None)), ayuda=tr("Vuelve a moverte sin la ayuda; el equipo sigue guardado para este cuerpo.")),
                    Opcion(tr("Recargar la silla motorizada"), lambda: hacer(self.cargar), ayuda=tr("En una vivienda o un servicio abierto, paga la recarga y espera su duración real. No funciona con el reloj detenido."))]
            return ops
        m = Menu(p.app, tr("Ayudas de movilidad"), opciones, intro=self.descripcion())
        p.app.abrir(m)

    def opciones_lugar(self, l):
        return [Opcion(tr("Ayudas de movilidad"), lambda: self.menu(l), ayuda=tr("Consulta, equipa o recarga tus bastones y sillas de ruedas."))] if self._tienda(l) else []

    def opciones_inventario(self):
        return [Opcion(tr("Ayudas de movilidad"), self.menu, ayuda=tr("Consulta, equipa o recarga tus bastones y sillas de ruedas."))] if self.local() and self.estado()["equipo"] else []

def opciones(si_no):
    return [si_no("ayudas_movilidad", tr("Ayudas de movilidad"),
                  tr("Bastones y sillas de ruedas usan la marcha normal, con compras y baterías finitas. Ayudan a las personas mayores o con limitaciones. Desactivarlo no elimina enfermedades ni el equipo comprado.")),
            si_no("servicios_mayores", tr("Servicios públicos para mayores"),
                  tr("Transporte y comida a domicilio gratuitos desde los 65 años, pagados por un fondo público real. Hay cupos diarios y existencias limitadas. Los pedidos ya enviados terminan aunque desactives esta opción.")),
            si_no("instalaciones_ocio", tr("Piscinas, equipos y cafeterías"),
                  tr("Añade ejercicio, piscinas en gimnasios y hoteles, y cafeterías en locales sin comida. Cada entrenamiento consume tiempo y dinero; la comida comparte existencias con otros clientes."))]
