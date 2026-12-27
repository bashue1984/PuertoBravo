"""Ayuda vecinal local. La radio sólo divulga lo que consta en el parte público."""
import math
import uuid

from . import alianza_alienigena as AA, epocas, equipo_especial as E
from . import justicia_npc as J, retransmisiones, traje_sigilo_estado as TS, vehiculos_delincuentes as VD
from . import menus_socorro, socorro_vial as vial, socorro_aurora as aurora
from .i18n import tr
from .subsistemas import Subsistema, registrar


@registrar
class Socorro(Subsistema):
    nombre = "socorro"

    def __init__(self, p):
        super().__init__(p)
        self.roles = {}
        self.aviso = 0.

    def recordar(self, lugar):
        aurora.recordar(self, lugar)

    def desvio(self, v, i, j):
        return vial.desvio(self.p, v, i, j)

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self.tiempo)
        eventos.escuchar("antes_cambiar_mapa", self.limpiar)

    def limpiar(self):
        self.roles.clear()
        self.aviso = 0.

    def datos(self, crear=False):
        d = self.j.comunidad.nucleo
        if crear:
            return self.p.sis.nucleo.estado().setdefault("socorro", {})
        return d.get("socorro", {}) if isinstance(d, dict) else {}

    def estado(self, crear=False):
        ident = self.p.mundo.id
        if crear:
            return self.datos(True).setdefault("mapas", {}).setdefault(ident, {})
        return self.datos().get("mapas", {}).get(ident, {})

    def activo(self):
        return AA.disponible(self.p) and self.datos().get("activo", True)

    def calle(self):
        p = self.p
        return (self.activo() and AA._calle(p) and not p.sis.posesion.vista_remota()
                and not getattr(p, "_directo_portatil", False) and not getattr(p, "pasajero", None))

    def viaje(self):
        p = self.p
        return (self.calle() and not p.mision and not p.trabajo and not p.caida and not p.vuelo_alt()
                and not p.chofer and not p.sis.posesion.vista_remota()
                and not getattr(p, "rendido", False) and not getattr(p, "capturado", False))

    def puede_oir(self):
        p = self.p
        return (self.calle() and self.datos().get("voz", True)
                and (not p.app.pila or p.app.pila[-1] is p))

    def avisar(self, texto, xy=None, sonido="notificacion"):
        p = self.p
        if not self.puede_oir() or xy and math.dist(p.pos(), xy) > 42:
            return
        if xy:
            p.son(sonido, xy=xy, ref=8)
        else:
            p.son(sonido, cat="interfaz")
        p.decir(texto)

    def publicar(self, tipo, dato="", clave=""):
        """El historial de radio no contiene identidades internas ni al presunto responsable."""
        d = self.estado(True)
        parte = {"tipo": tipo, "dato": dato, "clave": clave or uuid.uuid4().hex}
        partes = d.setdefault("partes", [])
        partes[:] = [a for a in partes if a["clave"] != parte["clave"]][-11:] + [parte]
        retransmisiones.emitir(self.p, boletin(parte))

    def leer(self, parte):
        return boletin(parte)

    def ultimo(self):
        partes = self.estado().get("partes")
        return boletin(partes[-1]) if partes and self.activo() else ""

    def expediente(self, c):
        """Un expediente en investigación no identifica al responsable."""
        p = self.p
        if not self.activo() or p.mundo.tipo == "recinto":
            return
        clave = c["id"]
        if c["estado"] in ("falsa_demostrada", "sin_pruebas"):
            self.publicar("correccion", clave=clave)
        elif c["estado"] == "confirmada" and c.get("hecho") and c.get("declaraciones"):
            if c["acusado"] == "jugador":
                if retransmisiones.fuera_de_vista(p) or p.sis.mascaras.nombre_callado():
                    self.publicar("parcial", clave=clave)
                    return
                nombre = p.j.nombre
            else:
                nombre = c["nombre_acusado"]
            self.publicar("confirmado", nombre, clave)
        elif c["estado"] == "investigando":
            self.publicar("investigando", clave=clave)

    def golpe(self, v, otro, fuerza, autor=None):
        """No imputa culpa ni llama a delito. Huellas y defensa propia conservan su propia lógica."""
        p = self.p
        if not self.activo() or p.mundo.tipo in ("recinto", "mar") or getattr(p, "_combate_interior", None):
            return
        if autor is None:
            autor = p.j if p.j.veh is v and not VD.chofer_npc(p, v) else VD.conductor(p, v)
        visible = autor is not None and not TS.activo(p, autor)
        if autor is p.j:
            visible = visible and self.calle() and not retransmisiones.fuera_de_vista(p)
        oye = False
        cerca = False
        visto = False
        for q in p.personas:
            if (q is autor or q in getattr(v, "pasajeros", ()) or q in getattr(otro, "pasajeros", ())
                    or q.tipo not in ("policia", "civil")
                    or q.dist(v.x, v.y) > 52 or not J._despierto(p, q)):
                continue
            oye = True
            if visible and J._ve(p, q, autor):
                visto = True
                cerca = cerca or q.dist(v.x, v.y) < 9
                if cerca:
                    break
        if oye:
            if cerca and (autor is not p.j or not p.sis.mascaras.nombre_callado()):
                self.publicar("conductor", autor.nombre)
            elif visto:
                self.publicar("vehiculo", v.nombre)
            else:
                via, idx, _ = p.mundo.via_cercana(v.x, v.y)
                self.publicar("choque", p.mundo.nombre_via(via, idx))
        if autor is p.j and self.calle() and fuerza <= 8:
            vial.roce(self, otro, fuerza)

    def ayuda(self, v):
        """Un conductor voluntario se aparta sólo mientras haya una obstrucción cercana."""
        return self.roles.get(v)

    def tiempo(self, minutos, dt=0.):
        if not self.activo():
            self.limpiar()
            return
        if not getattr(self.p, "_combate_interior", None):
            self.exterior(dt)

    def exterior(self, dt):
        p = self.p
        if dt <= 0 or p.transicion or p.mundo.tipo in ("recinto", "mar") or not self.activo():
            return
        self.aviso -= dt
        if self.aviso > 0:
            return
        paso = min(3., 1. - self.aviso)
        self.aviso = 1.
        vial.actualizar(self, paso)
        aurora.actualizar(self, paso)

    def opciones_movil(self):
        return menus_socorro.opciones_movil(self) if AA.disponible(self.p) else []


def boletin(parte):
    return {
        "investigando": tr("Se investiga un aviso. Identidad sin confirmar."),
        "confirmado": tr("Un testimonio confirma la identidad de {dato}."),
        "correccion": tr("Rectificación de la central. Se retira la acusación por falta de pruebas o por una coartada."),
        "parcial": tr("Se confirma el incidente. No hay identificación pública."),
        "conductor": tr("Colisión. Un testigo ha reconocido a {dato} al volante. La responsabilidad sigue sin determinarse."),
        "vehiculo": tr("Colisión. Descripción parcial del vehículo, {dato}. No se distingue la cara."),
        "choque": tr("Se ha oído una colisión en {dato}. Conductor sin identificar."),
        "rescate": tr("Aurora confirma el rescate en {dato}."),
        "senal": tr("Aurora no ha podido verificar la señal de {dato}. La búsqueda continúa."),
        "civil": tr("Una persona a la que ayudó {dato} le ha devuelto el favor en carretera."),
        "vecino": tr("{dato} se ha hecho cargo del último paquete. Reparto terminado."),
        "servicio": tr("Asistencia en carretera ha recogido la carga pendiente."),
        "despejado": tr("La carretera vuelve a estar despejada."),
    }[parte["tipo"]].format(dato=parte["dato"])
