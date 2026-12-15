"""Préstamo de taller. El vehículo existe solo en el puesto del cliente o en la calle, nunca en los dos."""
import pygame

from . import ajustes_vehiculo as ajustes, realismo_vehiculos as RV, trucos
from .i18n import tr
from .menus import Menu, Opcion
from .misiones_captura import completo

MODOS = ("normal", "medio", "noche", "suelto_taller")
ACCIONES = ("reparar_vehiculo", "quitar_averias", "mejoras_al_maximo", "ajustar_vehiculo")


def posible(t):
    return bool(not t.terminado and not t.p.en_servidor and t.modo in MODOS and not t.suelto
                and t.coche and t.coche.get("cliente") and not t.coche.get("red") and not t.tarea)


def entrar(pant):
    t, p, app = pant.turno, pant.p, pant.app
    if not posible(t) or not app.pila or app.pila[-1] is not pant:
        return pant.decir(tr("Espera a que un cliente del taller te deje su vehículo."))
    if t.elevado or t.olvidada or t.pieza_mano or t.coche["desmontados"] > t.coche["montados"]:
        return pant.decir(tr("Baja el elevador, monta las piezas y revisa el vano antes de subir."))
    from . import espiritu, posesion_estado
    if espiritu.observador(p) or posesion_estado.activa(p):
        return pant.decir(tr("Debes estar en tu propio cuerpo para conducir el vehículo del cliente."))
    c = t.coche
    v = c.get("vehiculo")
    if v is None:
        modelo = c.get("modelo_id")
        if modelo not in p.modelos:
            return pant.decir(tr("Este modelo no está disponible. Puedes repararlo a mano."))
        x, y, rumbo = p.mundo.plaza_junto_a(t.l)
        v = p.crear_vehiculo(modelo, x, y, rumbo, tag="taller_cliente")
        v.propio = v.mio = v.robado = v.cerrado = v.puente = False
        if c["fase"] != "probar" and c["averia"]["clase"] != "tuneo":
            v.salud = max(1., v.salud_max * .55)
        c["vehiculo"] = v
        c["serie"] = {k: ajustes.valor(v, k) for k in ajustes.CAMPOS}
    elif not v.muerto and v not in p.vehiculos:
        p.vehiculos.append(v)
    if v.muerto or v is p.j.veh:
        return
    if c["fase"] == "probar":
        trucos.reparar(v)
    # El taller está parado. No arrancar, mover la radio ni reemplazar el GPS del conductor.
    anterior = p.j.veh
    p.j.veh = v
    RV.al_subir(p, v)
    p.son_puerta(v)
    menu = CabinaCliente(pant, c, v, anterior)
    app.abrir(menu)


def _prima(t, c, v):
    if c["gratis"] or c["engano"] or c["nota"] < 60:
        return 0
    base = t.precio_lista()
    # Una mejora ha de ser positiva, sin empeorar otra prestación ni recortar la salud máxima.
    serie = c["serie"]
    cambios = [ajustes.valor(v, k) - valor for k, valor in serie.items()]
    if min(cambios) < 0:
        return 0
    extra = 2 * base if completo(v, t.p) else base if max(cambios) > 0 else 0
    return extra + (max(1, base // 2) if c["minutos"] <= 5 and c["fase"] != "probar" else 0)


class CabinaCliente(Menu):
    def __init__(self, pant, c, v, anterior):
        self.pant, self.c, self.v, self.anterior = pant, c, v, anterior
        self.p, self.t = pant.p, pant.turno
        self.devuelto = False
        self.saliendo = False
        super().__init__(pant.app, self.resumen, [
            Opcion(tr("Trucos del vehículo del cliente"), self.trucos, ayuda=tr("Abre los ajustes de este vehículo mientras lo tienes a tu cargo.")),
            Opcion(tr("Probar y devolver el vehículo al cliente"), self.entregar, ayuda=tr("Comprueba el estado del vehículo y entrégaselo al cliente.")),
            Opcion(tr("Llevarte el vehículo y abandonar el turno"), self.avisar, ayuda=tr("Pide confirmación antes de terminar el turno con el vehículo.")),
            Opcion(tr("Volver al puesto de trabajo"), self._volver),
        ])

    def cerrado(self):
        if self.c.get("vehiculo") is self.v and not self.saliendo:
            self.aparcar()

    def vigente(self):
        return (not self.devuelto and self.app.partida is self.p and self.pant in self.app.pila
                and self in self.app.pila and self.t.coche is self.c and posible(self.t)
                and self.c.get("vehiculo") is self.v and self.p.j.veh is self.v
                and RV.actor(self.p, self.v) and self.v.tag == "taller_cliente")

    def resumen(self):
        return tr("{nombre} del cliente. Estado {salud} por ciento. M para trucos. F o Escape para volver.").format(
            nombre=self.v.nombre, salud=int(100 * self.v.salud / max(1, self.v.salud_max)))

    def tecla(self, ev):
        if ev.key == pygame.K_f:
            if getattr(ev, "nueva_pulsacion", True):
                return self._volver()
            return
        if ev.key == pygame.K_m:
            return self.trucos()
        return super().tecla(ev)

    def aparcar(self):
        if self.devuelto:
            return
        self.devuelto = True
        if self.p.j.veh is self.v:
            self.p.j.veh = self.anterior if self.anterior in self.p.vehiculos and not self.anterior.muerto else None
        if self.v in self.p.vehiculos and self.v.tag == "taller_cliente":
            self.v.callar()
            self.p.vehiculos.remove(self.v)
        self.p.son_puerta(self.v)

    def trucos(self):
        if not self.vigente() or self.app.pila[-1] is not self:
            return
        motivo = self.p.trucos_motivo()
        if motivo:
            return self.pant.decir(motivo)
        from .menus_trucos import opcion_truco
        m = None

        def opcion(ident):
            original = opcion_truco(self.p, trucos.POR_ID[ident])

            def hacer():
                if self.vigente() and self.app.pila[-1] is m:
                    original.accion()
            return Opcion(lambda: original.texto, hacer, ayuda=original.ayuda, callado=True)
        m = Menu(self.app, tr("Trucos del vehículo del cliente"), [opcion(i) for i in ACCIONES if i in trucos.POR_ID])
        self.app.abrir(m)

    def entregar(self):
        if not self.vigente() or self.app.pila[-1] is not self:
            return
        t, c, v = self.t, self.c, self.v
        if RV.danado(self.p, v) or v.salud_max < c["serie"]["salud"]:
            return self.pant.decir(tr("El vehículo sigue dañado. Repáralo o vuelve al puesto de trabajo."))
        extra = _prima(t, c, v)
        if c["averia"]["clase"] == "tuneo" and c["fase"] != "probar" and not (
                completo(v, self.p) or any(ajustes.valor(v, k) > n for k, n in c["serie"].items())):
            return self.pant.decir(tr("El cliente pidió una mejora. Ajusta el vehículo antes de devolverlo."))
        if c["fase"] in ("diagnostico", "presupuesto"):
            c["precio"] = t.precio_fijo if t.precio_fijo is not None else t.precio_lista()
        # Con el vehículo parado solo pueden completarse aquí mediante reparación o ajuste instantáneo.
        c["instantaneo"] = c["fase"] != "probar"
        c["fase"] = "probar"
        c["prima_cliente"] = extra
        self._volver()
        if self.app.pila and self.app.pila[-1] is self.pant and self.t.coche is c:
            self.pant.intro()

    def avisar(self):
        if not self.vigente() or self.app.pila[-1] is not self:
            return

        def salir():
            if not self.vigente() or self.app.pila[-1] is not aviso:
                return
            from .taller_prueba import salir_con_coche
            self.app.cerrar(aviso)
            self.saliendo = True
            self.app.cerrar(self)
            if salir_con_coche(self.pant, self.v):
                self.devuelto = True
            else:
                self.aparcar()
        aviso = Menu(self.app, tr("¿Abandonar el turno con el vehículo? Es un robo y no cobrarás este encargo."), [
            Opcion(tr("No, seguir trabajando"), lambda: self.app.cerrar(aviso)),
            Opcion(tr("Sí, llevarte el vehículo"), salir, ayuda=tr("Confirma que dejas el trabajo y te llevas el vehículo del cliente.")),
        ])
        self.app.abrir(aviso)


def abonar(t, c, contento):
    cantidad = c.pop("prima_cliente", 0)
    if not cantidad or not contento:
        return ""
    if t.propio is None:
        t.propinas += cantidad
    else:
        t.cobrado += cantidad
    return tr("El cliente añade {n} euros por la rapidez o las mejoras.").format(n=cantidad)
