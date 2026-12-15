"""Instalaciones con entrenamiento efectivo, reloj nativo y recibos por actividad."""
from . import cafeterias, ciclo_vida as C, espiritu_estado as E, familia_cuidados as F
from . import encuentros, movilidad_personal, equipo_especial, trucos_supervivencia as TS
from .i18n import tr
from . import alivio_actividades as AA
from .menus import Menu, Opcion
from .menus_comercio_local import MenuComercio, MenuNegocio
from .subsistemas import Subsistema, registrar
from .apoyos_movilidad import numero


class MenuCafeteria(MenuComercio):
    def opciones_comercio(self):
        ops = [o for o in super().opciones_comercio() if not getattr(o, "comercio_negocio", False)]
        if self.aqui() and self.s.es_dueno(self.l):
            ops.append(Opcion(tr("Caja de la cafetería"),
                self.accion(lambda: self.app.abrir(MenuNegocio(self.p, self.l))),
                ayuda=tr("Recoge las ventas reales de comida. La gestión y la compra del edificio siguen en su menú habitual.")))
        return ops


@registrar
class OcioInstalaciones(Subsistema):
    nombre = "ocio_instalaciones"

    def actividades(self, l):
        if l is None:
            return []
        return [a for a in self.p.datos.get("instalaciones_ocio", ())
                if isinstance(a, dict) and a.get("id") and l.tipo in a.get("tipos", ())
                and not (a.get("piscina") and ("motel" in l.id.lower() or "motel" in l.nombre.lower()
                                             or l.get("sin_piscina")))]

    def aqui(self, l):
        p = self.p
        return (p.cfg.v.get("instalaciones_ocio", True) and F.local(p) and getattr(p.app, "partida", None) is p and not E.observador(p)
                and C.adulto(p) and p.j.salud > 0 and (not p.j.veh or p.truco_en_vehiculo_al_sitio()) and not p.caida
                and not movilidad_personal.activo(p) and not equipo_especial.incapacitado(p, p.j)
                and F._aqui(p, l) and p.lugar_abierto(l) and encuentros.local_abierto(p, l)[0]
                and not (p.j.locales_vetados.get(l.id) and p.dia <= numero(p.j.locales_vetados[l.id].get("hasta"))))

    def hecho(self, l, ident):
        return C.cuerpo(self.p).get("ocio_instalaciones", {}).get(l.id + ":" + ident) == self.p.dia

    def entrenar(self, l, ident):
        p = self.p
        a = next((a for a in self.actividades(l) if a["id"] == ident), None)
        if a is None or not self.aqui(l) or self.hecho(l, ident) or p.ritmo_reloj() <= 0:
            return False
        precio = max(0, int(numero(a.get("precio"))))
        if p.j.dinero < precio:
            return False
        alivio = AA.preparar(p)
        jugador, cuerpo, mapa = p.j, C.cuerpo(p), p.mundo
        def vigente():
            return (p.j is jugador and C.cuerpo(p) is cuerpo and p.mundo is mapa
                    and self.aqui(l) and not self.hecho(l, ident))
        minutos = max(1, min(180, numero(a.get("minutos"), 30)))
        if not p.sis.cuidados_mayores._pasar(l, minutos, comprobar=vigente) or not vigente():
            return False
        if not p.pagar(precio):
            return False
        cuerpo.setdefault("ocio_instalaciones", {})[l.id + ":" + ident] = p.dia
        if numero(p.vp().get("forma")) < 100:
            p.vp_ganar_forma(max(0, min(10, numero(a.get("forma"), 1))))
        p.j.animo = max(p.j.animo, min(100, p.j.animo + max(0, min(10, numero(a.get("animo"), 2)))))
        if not TS.higiene(p):
            p.j.suciedad = max(0, p.j.suciedad - 15) if a.get("piscina") else min(100, p.j.suciedad + 5)
        p.j.stats["sesiones_" + ident] = p.j.stats.get("sesiones_" + ident, 0) + 1
        p.son("menu_ok", cat="interfaz")
        AA.terminar(p, alivio)
        return True

    def abrir(self, l):
        if not self.aqui(l):
            return
        p, jugador, cuerpo = self.p, self.j, C.cuerpo(self.p)["id"]
        def vigente():
            return p.j is jugador and C.cuerpo(p)["id"] == cuerpo and self.aqui(l)
        def hacer(ident):
            if vigente():
                ok = self.entrenar(l, ident)
                p.decir(tr("Sesión completada.") if ok else tr("La sesión no se ha completado. Comprueba el horario, el reloj y el dinero."), True)
                if m in p.app.pila:
                    m.refrescar(False)
        def opciones():
            if not vigente():
                return []
            return [Opcion(tr("{nombre}: {minutos} minutos, {precio} euros{estado}").format(
                nombre=tr(a["nombre"]), minutos=a.get("minutos", 30), precio=a.get("precio", 0),
                estado=tr(", completado hoy") if self.hecho(l, a["id"]) else ""),
                lambda ident=a["id"]: hacer(ident), ayuda=tr(a.get("ayuda", "")))
                for a in self.actividades(l)]
        m = Menu(p.app, tr("Piscina y equipos de ejercicio"), opciones)
        p.app.abrir(m)

    def cafeteria(self, l):
        if not self.aqui(l) or cafeterias.plantilla(self.p, l) is None:
            return
        self.p.sis.comercio_local.preparar(l)
        m = MenuCafeteria(self.p, l, "cafeteria:" + l.id)
        if m.aqui():
            self.p.app.abrir(m)

    def opciones_lugar(self, l):
        if not self.aqui(l):
            return []
        ops = []
        if self.actividades(l):
            ops.append(Opcion(tr("Piscina y equipos de ejercicio"), lambda: self.abrir(l), ayuda=tr("Elige una actividad; cada sesión tiene su propio progreso diario, tiempo y precio.")))
        if cafeterias.plantilla(self.p, l) is not None:
            ops.append(Opcion(tr("Cafetería"), lambda: self.cafeteria(l), ayuda=tr("Abre el mostrador del local. La comida se paga y usa las mismas existencias que los demás clientes.")))
        return ops
