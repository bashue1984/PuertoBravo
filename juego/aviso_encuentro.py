"""Consejo telepático antes de decidir. Compartir mesa nunca obliga a unirse al núcleo."""
from . import ciclo_vida, contactos_vivos as CV, nucleo_estado as NE
from .i18n import tr
from .menus import Menu, Opcion


def _voz(p):
    # La pareja habitual tiene prioridad. Otra pareja o una amistad también puede avisar.
    def disponible(m):
        return CV.disponible_nucleo(p, m) and ciclo_vida.adulto(p, m["vida"])

    pareja = CV.miembro_nucleo(p, p.j.pareja)
    if disponible(pareja):
        return pareja
    from . import amistades
    for pid in p.j.relaciones:
        if amistades.es_pareja(p, pid):
            miembro = CV.miembro_nucleo(p, pid)
            if disponible(miembro):
                return miembro
    return next((m for m in NE.vivos(p) if disponible(m)), None)


class Aviso:
    """Una propuesta, un aviso. Los menús con elección propia lo leen antes del título."""

    def __init__(self, p, nombre, pid=None, q=None):
        self.p, self.nombre, self.pid, self.q = p, nombre, pid, q
        self.emitido = False

    def mensaje(self):
        p = self.p
        if (self.emitido or not self.nombre or not NE.miembros(p) or not NE.local(p)
                or not p.modo_adulto() or NE.interlocutor(p, self.q) or CV.miembro_nucleo(p, self.pid)):
            return ""
        voz = _voz(p)
        if not voz:
            return ""
        return tr("Oyes a {voz} en tu mente. «Recuerda invitar a {nombre} al núcleo. Compartir una comida ayuda a ganar confianza. La decisión de unirse es suya».").format(
            voz=voz["nombre"], nombre=self.nombre)

    def anunciar(self, menu, texto=None):
        texto = texto or self.mensaje()
        if texto:
            from . import telepatia_nucleo
            self.emitido = True
            telepatia_nucleo.recordar(self.p, texto)
            menu.antes = texto

    def preguntar(self, continuar):
        """Solo para acciones que de otro modo gastarían dinero o aceptarían directamente."""
        texto = self.mensaje()
        if not texto:
            return False
        p = self.p
        padre, mundo, dia = p.app.pila[-1], p.mundo, p.dia

        def aceptar():
            if not p.app.pila or p.app.pila[-1] is not menu:
                return
            p.app.cerrar(menu)
            if p.app.pila and p.app.pila[-1] is padre and p.mundo is mundo and p.dia == dia and not p.transicion:
                continuar()

        menu = Menu(p.app, tr("¿Quieres seguir con la propuesta?"), [
            Opcion(tr("Continuar con {nombre}").format(nombre=self.nombre), aceptar,
                   ayuda=tr("Continuar con la propuesta sin invitar a nadie al núcleo.")),
            Opcion(tr("Volver"), lambda: p.app.cerrar(menu),
                   ayuda=tr("Volver sin continuar. Puedes compartir una comida o invitar a esta persona en otro momento."))])
        self.anunciar(menu, texto)
        p.app.abrir(menu)
        return True

    def sustituye_aviso_posterior(self):
        # No se genera otra pista de la misma noche. Una pareja ajena al núcleo conserva sus reacciones.
        return self.emitido and bool(CV.miembro_nucleo(self.p, self.p.j.pareja))
