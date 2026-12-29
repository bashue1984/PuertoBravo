"""Última entrada del diario. El Ciudad de Brava solo existe durante la maniobra."""
from . import pasaje
from .entidades import Vehiculo
from .i18n import tr
from .menus import Opcion


def _disponible(t):
    return (t["anio"] == 1929 and len(t["prensa"]) == 16
            and type(t.get("ordenes", 0)) is int and 0 <= t.get("ordenes", 0) < 3
            and {r["anio"] for r in t["prensa"]} == set(range(1913, 1929)))


def _ayuda():
    return tr("Pulsa L para localizar el puente y da cada orden con Intro. F vuelve al diario y conserva las órdenes dadas.")


def opciones(diario):
    if not _disponible(diario.t) or "fl_olympic" not in diario.p.modelos:
        return []
    return [Opcion(tr("Entrar en New Calder al mando del Ciudad de Brava"), lambda: _embarcar(diario), ayuda=_ayuda())]


def _embarcar(diario):
    p = diario.p
    if not diario.activo(1929) or not _disponible(diario.t) or p.j.veh or getattr(p, "_combate_interior", None):
        return
    if diario.vehiculo is None:
        # El vapor comparte las dimensiones del trasatlántico, pero lleva su propia tripulación.
        modelo = dict(p.modelos["fl_olympic"], nombre="Ciudad de Brava")
        modelo.pop("familia_local", None)
        diario.vehiculo = Vehiculo(modelo, *p.pos())
    s = pasaje.abrir(p, "crucero", tr("Ciudad de Brava. Septiembre de 1929."), vehiculo=diario.vehiculo, mando=True)
    s.encargo = Maniobra(diario, s)
    s.travesia_vigente = s.encargo.vigente
    p.son("motor_barco", cat="interfaz", tono=.7, vol=.3)
    p.app.decir(s.encargo.aviso() + " " + _ayuda())


class Maniobra:
    def __init__(self, diario, sala):
        self.diario, self.sala = diario, sala
        self.ordenes = (tr("Puente de mando. Pedir al remolcador que abra paso."),
                        tr("Puente de mando. Dar la señal a los barcos de tu flota."),
                        tr("Puente de mando. Llevar el Ciudad de Brava al muelle, con toda la flota a popa."))

    def vigente(self):
        s, diario = self.sala, self.diario
        return (not s.terminada and diario in s.app.pila and s in s.app.pila and diario.vigente()
                and s.p._combate_interior is s and s.vehiculo is diario.vehiculo and _disponible(diario.t))

    def zona(self):
        return "mando"

    def aviso(self):
        return self.ordenes[self.diario.t.get("ordenes", 0)]

    def usar(self, k):
        s, diario = self.sala, self.diario
        if (k != self.zona() or not self.vigente() or not s.control_valido() or s.sentado
                or s.app.pila[-2:] != [diario, s] or s.mundo.plano.cerca(*s.xy) != k):
            return False
        turno = diario.t.get("ordenes", 0) + 1
        diario.t["ordenes"] = turno
        if turno == 1:
            s.p.son("sirena_barco", cat="interfaz", vol=.4, tono=1.2, pan=-.65)
        elif turno == 2:
            s.p.son("nc_sirena_vapor", cat="interfaz", vol=.4)
            s.p.son("sirena_barco", cat="interfaz", vol=.3, tono=.84, pan=.65)
        else:
            s.p.son("lugar_embarcadero", cat="interfaz", vol=.5)
            s.app.cerrar(s)
            if diario.activo(1929):
                diario.saltar()
            return True
        s.app.decir(self.aviso(), True)
        return True
