"""Una visita al baño no exige compañía. La parte compartida requiere acuerdo."""
import math

from . import ayuda_bano, amistades, citas_entorno, contactos_vivos, encuentros, encuentros_viaje, familia_cuidados, justicia_npc
from . import menus_adultos, necesidades_npc, servicios_calle, bano, bano_reaccion, ciclo_vida
from . import noches, nucleo_estado, posesion_estado, romance_penal, trato_privado
from .i18n import tr
from .menus import Menu, Opcion


class Visita:
    """Solo existe mientras se elige una cita en Baños. No cambia las opciones de otras citas."""

    def __init__(self, p):
        self.p, self.j = p, p.j
        self.agua = False
        self.con_ganas = False
        self.cuerpo = (p.j.ciclo_vida or {}).get("jugador")

    def vigente(self):
        return (self.p.j is self.j and self.p.app.partida is self.p and not self.p.transicion
                and (self.cuerpo is None or (self.j.ciclo_vida or {}).get("jugador") is self.cuerpo))

    def atender(self):
        """Una sola descarga, sin cobrar una segunda entrada ni adelantar el turno."""
        if not self.vigente():
            return
        self.con_ganas = bano.activo(self.p) and self.j.bano.ganas >= 1
        if self.con_ganas:
            self.p.sis.bano.ir(automatico=True)
        else:
            self.j.bano.ganas = 0.
            bano_reaccion.fin_busqueda(self.p)

    def opcion(self, vigente):
        def cambiar(_):
            if vigente() and self.vigente() and _puede(self.p):
                self.agua = not self.agua

        return Opcion(lambda: tr("Proponer juegos de agua al empezar") + ": " + (tr("sí") if self.agua else tr("no")),
                      ajuste=cambiar, ayuda=tr("Solo para esta visita. Si la otra persona no quiere, se omiten. Podéis ir al baño igualmente."))

    def _atender_pareja(self, q, pid):
        p = self.p
        tuvo = False
        if q is not None and not getattr(q, "muerto", False):
            tuvo = getattr(q, "ganas_bano", 0) >= 1
            ayuda_bano.aliviar(p, q)
        if not pid:
            return tuvo
        # Un contacto con horario puede estar en el local sin avatar en la calle.
        # Nunca se escribe en la ficha común del catálogo ni se busca por nombre.
        social = ciclo_vida.social(p, pid)
        if social and not social.get("muerto") and isinstance(social.get("cuerpo"), dict):
            tuvo = tuvo or social["cuerpo"].get("ganas_bano", 0) >= 1
            social["cuerpo"]["ganas_bano"] = 0.
        for actor in necesidades_npc.actores(p):
            if not actor.muerto and ayuda_bano.contacto(actor) == pid:
                tuvo = tuvo or getattr(actor, "ganas_bano", 0) >= 1
                ayuda_bano.aliviar(p, actor)
        return tuvo

    def inicio(self, nombre, perfil, q=None, pid=None):
        """Se llama después de la aceptación, también en las escenas con confirmación propia."""
        if not self.vigente() or not _puede(self.p):
            return ""
        otra = self._atender_pareja(q, pid)
        if self.agua:
            if ("juegos_agua" in (perfil.get("no_quiere") or ())
                    or noches.gusto_base(self.p, perfil, "juegos_agua") == "no"):
                return tr("{n} prefiere saltarse los juegos de agua. Lo respetas y ambos vais al baño en privado.").format(n=nombre) + " "
            if self.con_ganas and not otra:
                return tr("{n} y tú aceptáis empezar con juegos de agua en privado. «Yo no necesito ir al baño, pero puedo ayudarte». Le devuelves el cariño con besos y caricias.").format(n=nombre) + " "
            return tr("{n} y tú aceptáis empezar con juegos de agua en privado. Os ayudáis mutuamente a ir al baño.").format(n=nombre) + " "
        if self.con_ganas and not otra:
            return tr("{n} no necesita ir al baño, pero se ofrece a ayudarte. Aceptas y le devuelves el cariño con besos y caricias.").format(n=nombre) + " "
        return tr("{n} y tú vais al baño en privado antes de seguir.").format(n=nombre) + " "

    def al_volver(self, q, pid, despues):
        def fin():
            # La noche salta varias horas. No dejar un segundo apuro ni contabilizar dos usos.
            if self.vigente():
                self.j.bano.ganas = 0.
                bano_reaccion.fin_busqueda(self.p)
                self._atender_pareja(q, pid)
            if despues:
                despues()
        return fin


def _puede(p):
    return (p.vida_sentimental() and noches.activo(p) and citas_entorno.permite(p) and familia_cuidados.jugador_adulto(p)
            and not posesion_estado.activa(p) and p.nivel_deterioro() < 3)


def _presentes(p, s):
    if s:
        return list(s.gente) + list(getattr(s, "visitantes", ()))
    if p.j.veh:
        v = p.j.veh
        return list(getattr(v, "pasajeros", ())) + [getattr(v, "conductor", None)]
    if p.interior or getattr(p, "_local", None) or servicios_calle.instalacion(p):
        return []
    return p.personas


def _cerca(p, s, q, f):
    edad = getattr(q, "edad", 18)
    if (not necesidades_npc.humano(q) or getattr(q, "ficha", None) is not f
            or not trato_privado._perfil(f) or not math.isfinite(f["edad"])
            or not math.isfinite(f["confianza"]) or not p._interes_mutuo(f)
            or not noches.presencia_actual(p, q=q) or not p.puede_proponer(q)
            or not trato_privado.contacto_disponible(p, q, f)
            or any(getattr(q, k, None) for k in ("rehen", "reducido", "dormido", "provocado", "inconsciente", "ko", "t_gas"))
            or justicia_npc.sometido(p, q) or not isinstance(edad, (int, float)) or not math.isfinite(edad) or edad < 18):
        return False
    if s:
        with s.contexto():
            return q in p.personas and justicia_npc.linea_visible(p, p.j, q)
    return (not getattr(q, "veh", None) and not necesidades_npc.oculto(p, q)
            and justicia_npc.linea_visible(p, p.j, q))


def _del_local(p, s, vigente, visita):
    """La ficha social en su local no tiene por qué tener un peatón en la sala."""
    sitio = servicios_calle.instalacion(p)
    if not sitio or sitio[0] != "local":
        return []
    lugar, j, mundo = sitio[2], p.j, p.mundo
    lista, vistos = [], set()
    for pers in p.dato_adulto("personas"):
        pid = pers["id"]
        r = j.relaciones.get(pid)
        if not r or pid in vistos:
            continue
        vistos.add(pid)

        def disponible(pers=pers, pid=pid, r=r):
            actual = servicios_calle.instalacion(p)
            return (p.j is j and p.mundo is mundo and p.app.partida is p and _puede(p)
                    and actual and actual[2] is lugar and getattr(p, "_combate_interior", None) is s
                    and (s is None or not s.terminada and s in p.app.pila and s.control_valido())
                    and j.relaciones.get(pid) is r and contactos_vivos.social(p, pid)
                    and (p.acompanante and p.acompanante.get("pid") == pid or encuentros.en_el_lugar(p, pers, lugar))
                    and p.persona_social(pid) is pers
                    and not any(ayuda_bano.contacto(q) == pid for q in _presentes(p, s))
                    and all(f.get("interes", True) and f.get("disponible", True)
                            and not f.get("calabazas") and not f.get("ofendido") for f in (pers, r))
                    and encuentros_viaje._relacion(p, pid, pers) and noches.presencia_actual(p, pers=pers))

        if not disponible():
            continue

        def invitar(pid=pid, disponible=disponible):
            if not vigente() or not disponible():
                return p.decir(tr("Esa persona no está disponible."), True)
            menu = p.app.pila[-1]
            menus_adultos.vida_social(p, directo=pid, encuentro_aqui=lambda: menu in p.app.pila and disponible(),
                                      cita_bano=visita)

        etiqueta = pers["nombre"] + (", " + tr("Núcleo leal") if amistades.miembro_nucleo(p, pid) else "")
        lista.append(Opcion(etiqueta, invitar, ayuda=tr("Propón pasar un rato aquí si ambos queréis. No hay viaje ni coste de hotel.")))
    return lista


def _opciones(p, s, vigente, visita):
    if not _puede(p):
        return []
    gente = [q for q in dict.fromkeys(_presentes(p, s)) if necesidades_npc.humano(q)]
    if getattr(s, "a_bordo", False) and not getattr(s, "terminal", False):
        return encuentros_viaje.opciones(p, gente, s.vehiculo, cita_bano=visita, vigente=vigente)
    if not s and p.j.veh:
        lista = encuentros_viaje.opciones(p, gente, p.j.veh, conduciendo=not p.chofer_conduce(), cita_bano=visita, vigente=vigente)
        chofer = getattr(p, "chofer", None) or {}
        pid = chofer.get("pareja") or chofer.get("conocido")
        if pid and not any(ayuda_bano.contacto(q) == pid for q in gente):
            pers = p.persona_social(pid)
            if pers:
                lista.extend(encuentros_viaje.chofer(p, pers, lambda: vigente() and p.persona_social(pid) is pers, cita_bano=visita))
        return lista

    def invitar(q, f):
        if not vigente() or q not in _presentes(p, s) or not _cerca(p, s, q, f):
            return p.decir(tr("Esa persona no está disponible."), True)
        p.proponer_aventura(q, aqui=True, cita_bano=visita)

    lista = []
    objetivo = s.objetivo if s else p.objetivo
    for q in sorted(gente, key=lambda a: (a is not objetivo, not nucleo_estado.miembro(p, a))):
        if getattr(q, "prision_id", None):
            lista.extend(romance_penal.opciones(p, q.prision_id, vigente, solo_privado=True, cita_bano=visita))
            continue
        f = getattr(q, "ficha", None)
        if not _cerca(p, s, q, f):
            continue
        etiqueta = f["nombre"] + (", " + tr("Núcleo leal") if nucleo_estado.miembro(p, q) else "")
        lista.append(Opcion(etiqueta, lambda q=q, f=f: invitar(q, f),
                            ayuda=tr("Propón pasar un rato aquí si ambos queréis. No hay viaje ni coste de hotel.")))
    return lista + _del_local(p, s, vigente, visita)


def opciones(p, vigente, visita=None):
    if not _puede(p):
        return []
    visita = visita or Visita(p)
    s, j, mundo, v = getattr(p, "_combate_interior", None), p.j, p.mundo, p.j.veh
    local = servicios_calle.local_de_visita(p)
    titulo = tr("Proponer un encuentro privado")

    def abrir():
        if not vigente() or not visita.vigente() or not _puede(p) or servicios_calle.local_de_visita(p) is not local:
            return
        visita.atender()
        padre = p.app.pila[-1]
        menu = None

        def actual():
            return (visita.vigente() and p.j is j and p.mundo is mundo and j.veh is v and getattr(p, "_combate_interior", None) is s
                    and servicios_calle.local_de_visita(p) is local and p.app.pila[-2:] == [padre, menu] and _puede(p)
                    and (s is None or not s.terminada and s in p.app.pila and s.control_valido()))

        def filas():
            lista = _opciones(p, s, actual, visita) if servicios_calle.local_de_visita(p) is local else []
            return lista or [Opcion(tr("No hay nadie disponible para un encuentro aquí."))]

        menu = Menu(p.app, titulo, filas)
        p.app.abrir(menu)

    return [Opcion(titulo, abrir, ayuda=tr("Primero vas al baño, aunque nadie pueda acompañarte. Elige a alguien presente. Ambos debéis estar de acuerdo.")),
            visita.opcion(vigente)]
