"""Encuentros voluntarios desde Baños, sin cambiar de mapa ni consumir una necesidad."""
import math

from . import citas_entorno, encuentros_viaje, familia_cuidados, justicia_npc, necesidades_npc, servicios_calle
from . import noches, nucleo_estado, posesion_estado, romance_penal, trato_privado
from .i18n import tr
from .menus import Menu, Opcion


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


def _opciones(p, s, vigente):
    if not _puede(p):
        return []
    gente = [q for q in dict.fromkeys(_presentes(p, s)) if necesidades_npc.humano(q)]
    if getattr(s, "a_bordo", False) and not getattr(s, "terminal", False):
        return encuentros_viaje.opciones(p, gente, s.vehiculo)
    if not s and p.j.veh:
        return encuentros_viaje.opciones(p, gente, p.j.veh, conduciendo=not p.chofer_conduce())

    def invitar(q, f):
        if not vigente() or q not in _presentes(p, s) or not _cerca(p, s, q, f):
            return p.decir(tr("Esa persona no está disponible."), True)
        p.proponer_aventura(q, aqui=True)

    lista = []
    objetivo = s.objetivo if s else p.objetivo
    for q in sorted(gente, key=lambda a: (a is not objetivo, not nucleo_estado.miembro(p, a))):
        if getattr(q, "prision_id", None):
            lista.extend(romance_penal.opciones(p, q.prision_id, vigente, solo_privado=True))
            continue
        f = getattr(q, "ficha", None)
        if not _cerca(p, s, q, f):
            continue
        etiqueta = f["nombre"] + (", " + tr("Núcleo leal") if nucleo_estado.miembro(p, q) else "")
        lista.append(Opcion(etiqueta, lambda q=q, f=f: invitar(q, f),
                            ayuda=tr("Propón pasar un rato aquí si ambos queréis. No hay viaje ni coste de hotel.")))
    return lista


def opciones(p, vigente):
    if not _puede(p):
        return []
    s, j, mundo, v = getattr(p, "_combate_interior", None), p.j, p.mundo, p.j.veh
    titulo = tr("Proponer un encuentro privado")

    def abrir():
        if not vigente() or not _puede(p):
            return
        padre = p.app.pila[-1]

        def actual():
            return (p.j is j and p.mundo is mundo and j.veh is v and getattr(p, "_combate_interior", None) is s
                    and p.app.pila[-2:] == [padre, menu] and _puede(p)
                    and (s is None or not s.terminada and s in p.app.pila and s.control_valido()))

        def filas():
            return _opciones(p, s, actual) or [Opcion(tr("No hay nadie disponible para un encuentro aquí."))]

        menu = Menu(p.app, titulo, filas)
        p.app.abrir(menu)

    return [Opcion(titulo, abrir, ayuda=tr("Elige a alguien presente. En prisión también puedes preguntar a internos y guardias fuera de servicio. Ambos debéis estar de acuerdo."))]
