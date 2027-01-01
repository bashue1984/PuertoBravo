"""Las dos patrullas hablan en la calle aunque no haya expediente municipal abierto."""
import random
from weakref import WeakKeyDictionary

from . import ciclo_vida as C, equipo_especial, espiritu_estado as E, estado_infancia, justicia_npc
from . import necesidades_npc, posesion_estado, seguimiento_remoto
from .i18n import tr
from .menus import Opcion


AZAR = random.Random()
CLAVE = "predicacion_rondas"


def activa(p):
    return (p.j.comunidad.nucleo or {}).get(CLAVE, True) is not False


def permitida(p):
    return (activa(p) and E.local(p) and not p.transicion and E.puede_actuar(p)
            and not E.en_espiritu(p) and not posesion_estado.activa(p)
            and not p.interior and not getattr(p, "_combate_interior", None)
            and not estado_infancia.en_curso(p) and not p.jus_preso()
            and p.j.salud > 0 and not p.j.ciclo_vida.get("muerte_pendiente")
            and p.mapas.get(p.mundo.id) is p.mundo and bool(p.mundo.lugares)
            and getattr(p.mundo, "tipo", None) not in ("mar", "aire"))


def ajuste(p, vigente):
    actor = p.j

    def titulo():
        return (tr("Guerra religiosa. Predicación en la calle, activada") if activa(p)
                else tr("Guerra religiosa. Predicación en la calle, desactivada"))

    def cambiar():
        if not vigente() or p.j is not actor or not E.local(p) or E.observador(p):
            return
        if opcion not in getattr(p.app.pila[-1], "opciones", ()):
            return
        actor.comunidad.nucleo[CLAVE] = not activa(p)
        rondas = p.sis.cabildos.rondas
        if not activa(p) and (rondas.caso or {}).get("predicacion"):
            rondas.salir()
        p.app.pila[-1].refrescar(False)
        p.decir(titulo(), True)

    opcion = Opcion(titulo, cambiar, ayuda=tr("Las dos patrullas intentan ganar adeptos incluso sin asamblea. Desactivarlo conserva las investigaciones en curso."))
    return opcion


def afiliacion(p, q):
    c = p.j.ciclo_vida.get("jugador", {}) if q is p.j else getattr(q, "ciclo_vida", None) or {}
    return c.get("faccion_ronda", "")


def propuesta(tipo):
    if tipo == "inquisicion":
        return tr("Nuestra orden busca en la fe una guía para la ciudad. ¿Quieres predicar con nosotros?")
    return tr("Defendemos que la razón y la atención clínica guíen la ciudad. ¿Te unes a nuestra brigada?")


def invitacion(grupo, tipo):
    return tr("{grupo}. {mensaje} Pulsa J para responder.").format(grupo=grupo, mensaje=propuesta(tipo))


def opciones(p, q, grupo, vigente):
    """Escuchar no implica aceptación y rechazar la invitación nunca inicia una persecución."""
    if not activa(p):
        return []
    tipo = q.ronda_cabildo
    anterior = afiliacion(p, p.j)

    def fila(texto, eleccion):
        def responder():
            if (not vigente() or not activa(p) or not p.app.pila or opcion not in getattr(p.app.pila[-1], "opciones", ())
                    or afiliacion(p, p.j) != anterior):
                return
            if eleccion is None:
                return p.decir(propuesta(tipo), True)
            if eleccion:
                C.cuerpo(p)["faccion_ronda"] = tipo
                respuesta = tr("Te unes a {grupo}.").format(grupo=grupo)
            elif anterior == tipo:
                C.cuerpo(p).pop("faccion_ronda", None)
                respuesta = tr("Dejas el grupo. Respetan tu decisión.")
            else:
                respuesta = tr("Rechazas la invitación. Respetan tu decisión.")
            p.app.pila[-1].refrescar(False)
            p.decir(respuesta, True)
        opcion = Opcion(texto, responder, ayuda=propuesta(tipo))
        return opcion

    filas = [fila(tr("Escuchar su propuesta"), None)]
    if anterior == tipo:
        filas.append(fila(tr("Dejar el grupo. {grupo}").format(grupo=grupo), False))
    else:
        filas += [fila(tr("Unirme a {grupo}").format(grupo=grupo), True), fila(tr("Rechazar la invitación"), False)]
    return filas


def _oyente(p, e):
    if (e is p.j or e.tipo != "civil" or e.tag or not e.activo or e.hostil or getattr(e, "veh", None)
            or not necesidades_npc.humano(e) or necesidades_npc.oculto(p, e)
            or equipo_especial.incapacitado(p, e) or getattr(e, "rehen", False)
            or getattr(e, "prision_id", None) or getattr(e, "de_mision", False)
            or getattr(e, "inconsciente", False) or afiliacion(p, e)):
        return False
    ficha = getattr(e, "ficha", None) or {}
    vida = getattr(e, "ciclo_vida", None) or {}
    return all(type(n) in (int, float) and n >= limite for n, limite in (
        (getattr(e, "edad", 18), 18), (ficha.get("edad", 18), 18), (vida.get("edad_dias", 18 * C.ANIO), 18 * C.ANIO)))


class Predica:
    """Un portavoz por equipo. El reloj avanza con el mundo y no interrumpe los menús."""
    def __init__(self):
        self.t = 0.
        self.turnos = {}
        self.oyentes = WeakKeyDictionary()

    def paso(self, p, grupos, dt, libres):
        if dt <= 0 or not activa(p):
            return
        self.t += dt
        for tipo, agentes in grupos.items():
            if self.t < self.turnos.get(tipo, 0.):
                continue
            self.turnos[tipo] = self.t + 1.
            pares = [(q.dist(e.x, e.y), q, e) for q in agentes if q in libres
                     for e in p.personas if e is not q and q.dist(e.x, e.y) <= 8.
                     and self.t >= self.oyentes.get(e, 0.) and _oyente(p, e)
                     and justicia_npc.linea_visible(p, q, e)]
            if not pares:
                continue
            _, q, vecino = min(pares, key=lambda fila: fila[0])
            self.turnos[tipo] = self.t + 15.
            self.oyentes[vecino] = self.t + 60.
            if AZAR.random() < .35:
                C.cuerpo(p, vecino)["faccion_ronda"] = tipo
                texto = tr("{persona} escucha a {agente} y se une a su grupo.")
            else:
                texto = tr("{persona} escucha a {agente} y declina la invitación.")
            if seguimiento_remoto.distancia_audio(p, q.x, q.y) < 22:
                p.decir(texto.format(persona=vecino.nombre, agente=q.nombre))
