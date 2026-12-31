"""Visitas al patrimonio recreado con tiempo, caja y premios diarios por persona."""
import copy
import math

from . import acceso_propietarios, ciclo_vida as C, espiritu_estado as E, navegacion_interiores as N
from .i18n import tr
from .menus import Menu, Opcion
from .formato import euros
from .subsistemas import Subsistema, registrar


def numero(n, minimo=0, maximo=None):
    return (isinstance(n, (int, float)) and not isinstance(n, bool)
            and (isinstance(n, int) or math.isfinite(n)) and n >= minimo
            and (maximo is None or n <= maximo))


@registrar
class Patrimonio(Subsistema):
    nombre = "patrimonio"

    def __init__(self, p):
        super().__init__(p)
        self._ocupado = False

    def lugares(self):
        return {f["lugar"]: f for f in self.p.datos.get("patrimonio_lugares", [])
                if isinstance(f, dict) and isinstance(f.get("lugar"), str)}

    def actividades(self, l):
        if l is None:
            return []
        return [a for a in self.p.datos.get("patrimonio_actividades", [])
                if isinstance(a, dict) and a.get("lugar") == l.id]

    def presente(self, l):
        return (self.p.cfg["patrimonio_visitas"] and not E.observador(self.p) and N.presente(self.p, l)
                and C.edad(self.p) >= 18 and (not self.j.estrellas or acceso_propietarios.permite(self.p, l)))

    def _estado(self):
        d = self.j.comunidad.patrimonio
        return d if isinstance(d, dict) else None

    def _actividad(self, l, ident):
        filas = [a for a in self.actividades(l) if a.get("id") == ident]
        if len(filas) != 1:
            return None
        a = filas[0]
        if (not all(isinstance(a.get(k), str) and a[k] for k in ("id", "nombre", "ayuda", "texto"))
                or not numero(a.get("precio"), 0) or int(a["precio"]) != a["precio"]
                or not numero(a.get("minutos"), 1, 720)
                or not numero(a.get("animo"), 0, 100)
                or not numero(a.get("hora_inicio"), 0, 24)
                or not numero(a.get("hora_fin"), 0, 24)
                or a["hora_fin"] <= a["hora_inicio"]):
            return None
        return a

    def _horario(self, a):
        hora = (self.p.reloj % 1440) / 60
        return a["hora_inicio"] <= hora < a["hora_fin"]

    def participar(self, l, ident, permiso, oferta=None):
        p, j = self.p, self.j
        a = self._actividad(l, ident)
        if (a is None or not callable(permiso) or not permiso() or not self.presente(l)
                or self._ocupado or self._estado() is None or p.ritmo_reloj() <= 0
                or not self._horario(a) or oferta is not None and a != oferta
                or not numero(j.dinero) or j.dinero < a["precio"]):
            return False
        cuerpo, mapa = N.cuerpo_actual(p), p.mundo
        datos, ficha = self._estado(), copy.deepcopy(a)
        dia, transcurrido, valido = p.dia, 0.0, True

        def vigente():
            return (p.j is j and p.mundo is mapa and N.cuerpo_actual(p) == cuerpo
                    and self._estado() is datos and self.presente(l)
                    and self._actividad(l, ident) == ficha and permiso())

        def tiempo(minutos=0.0, dt=0.0):
            nonlocal transcurrido, valido
            valido = valido and vigente()
            if valido and numero(minutos, 0):
                transcurrido += minutos

        self._ocupado = True
        p.eventos.escuchar("tiempo", tiempo)
        try:
            p.pasar_horas(ficha["minutos"] / 60)
        finally:
            p.eventos.dejar("tiempo", tiempo)
            self._ocupado = False
        if (not valido or not vigente() or transcurrido + 1e-7 < ficha["minutos"]
                or not numero(j.dinero) or j.dinero < ficha["precio"]):
            return False
        recibos = datos.get("personas", {})
        cajas = datos.get("cajas", {})
        if not isinstance(recibos, dict) or not isinstance(cajas, dict):
            return False
        diario = recibos.get(cuerpo, {})
        caja = cajas.get(l.id, 0)
        if not isinstance(diario, dict) or not numero(caja):
            return False
        previo = diario.get(ident, -1)
        if not numero(previo, -1):
            return False
        comercio = self.p.sis.comercio_local
        negocio = comercio.negocio(l)
        if negocio is None:
            return False
        saldo = comercio.caja(l)
        if not all(numero(saldo.get(k)) for k in ("saldo", "ventas", "cobrado")):
            return False
        if ficha["precio"] and not p.pagar(ficha["precio"]):
            return False
        if ficha["precio"]:
            saldo["saldo"] += ficha["precio"]
            saldo["ventas"] += ficha["precio"]
            self.j.comercio_local.datos.setdefault("cajas", {})[negocio.id] = saldo
        datos.setdefault("cajas", {})[l.id] = caja + ficha["precio"]
        if previo < dia:
            datos.setdefault("personas", {}).setdefault(cuerpo, {})[ident] = max(dia, p.dia)
            p.cambiar_animo(ficha["animo"])
        j.stats["visitas_patrimonio"] = j.stats.get("visitas_patrimonio", 0) + 1
        p.son("pasan_horas", cat="interfaz")
        p.decir(tr(ficha["texto"]), True)
        return True

    def opciones_lugar(self, l, padre):
        if l.id not in self.lugares() or not self.presente(l):
            return []
        jugador, cuerpo, mundo = self.j, N.cuerpo_actual(self.p), self.p.mundo

        def abrir():
            if (self.j is jugador and N.cuerpo_actual(self.p) == cuerpo
                    and self.p.mundo is mundo and self.presente(l)
                    and self.p.app.pila and self.p.app.pila[-1] is padre):
                self.p.app.abrir(MenuPatrimonio(self.p, l))

        return [Opcion(tr("Visitas y actividades históricas"), abrir,
                       ayuda=tr("Consulta la historia de esta recreación y sus actividades. Cada opción anuncia precio y duración; la mejora de ánimo es independiente una vez al día."))]


class MenuPatrimonio(Menu):
    def __init__(self, p, l):
        self.p, self.l, self.s = p, l, p.sis.patrimonio
        self.jugador, self.cuerpo, self.mundo = p.j, N.cuerpo_actual(p), p.mundo
        self.generacion = 0
        super().__init__(p.app, l.nombre, self.filas)

    def vigente(self, generacion=None):
        return (self.p.j is self.jugador and N.cuerpo_actual(self.p) == self.cuerpo
                and self.p.mundo is self.mundo and self.s.presente(self.l)
                and self.app.pila and self.app.pila[-1] is self
                and (generacion is None or generacion == self.generacion))

    def refrescar(self, hablar=True):
        self.generacion += 1
        super().refrescar(hablar)

    def accion(self, a):
        generacion, oferta, usado = self.generacion, copy.deepcopy(a), False

        def hacer():
            nonlocal usado
            if usado or not self.vigente(generacion):
                return
            usado = True
            ok = self.s.participar(self.l, oferta["id"], lambda: self.vigente(generacion), oferta)
            if self.vigente(generacion):
                self.refrescar(False)
                if not ok:
                    self.app.decir(tr("La actividad no pudo completarse; no se cobra ni se entrega su recompensa."), True)
        return hacer

    def filas(self):
        if not self.s.presente(self.l):
            return [Opcion(tr("Volver"), self._volver)]
        f = self.s.lugares()[self.l.id]
        ops = [Opcion(tr("Historia de esta recreación"),
                      lambda: self.app.decir(tr(f["historia"]), True), ayuda=tr(f["historia"]))]
        for a in self.s.actividades(self.l):
            if self.s._actividad(self.l, a.get("id")) is None:
                continue
            ops.append(Opcion(tr("{nombre}: {precio}, {minutos} minutos").format(
                nombre=tr(a["nombre"]), precio=euros(a["precio"]), minutos=a["minutos"]),
                self.accion(a), ayuda=tr(a["ayuda"])))
        ops.append(Opcion(tr("Volver"), self._volver, ayuda=tr("Vuelve atrás. También sirve Escape.")))
        return ops

def opciones(si_no):
    return [si_no("patrimonio_visitas", tr("Visitas históricas de adultos"),
                  tr("Permite las visitas, tertulias y atracciones de las recreaciones históricas. Cada actividad anuncia horario, precio y duración; solo mejora el ánimo una vez al día. Las compras de comida y las salidas infantiles acompañadas siguen sus reglas propias."))]
