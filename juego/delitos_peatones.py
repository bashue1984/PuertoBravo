"""Hurtos locales de peatones, incluidos los conductores que ya dejaron su vehículo."""
import math
import random
import uuid

from . import ciclo_vida, equipo_especial, estado_infancia, estres_personas, familia_cuidados
from . import justicia_npc as J, necesidades_npc as N, nucleo_estado, posesion_estado
from . import traje_sigilo_estado, trucos_armas, trucos_robo
from .entidades import Persona, Vehiculo
from .i18n import tr


def desembarcar(p, v, *, otros=False):
    """Si el tráfico llevaba una persona real, conserva su identidad, bolsillo y expediente."""
    if (not J.local(p) or v.tag or getattr(v, "conductor_npc", None)
            or getattr(v, "tr_id", None) is not None or v not in p.vehiculos):
        return None
    pasajeros = getattr(v, "pasajeros", ())
    q = getattr(v, "conductor", None)
    if q is None and len(pasajeros) == 1:
        q = pasajeros[0]
    ladron = getattr(v, "_conductor_robo", None) is q
    if (not N.humano(q) or (not ladron and ((not otros and q.tipo != "civil") or q.tag)) or q not in pasajeros
            or getattr(q, "veh", None) not in (None, v) or posesion_estado.dirigido(p, q)):
        return None
    v.conductor = None
    v.__dict__.pop("_conductor_robo", None)
    v.__dict__.pop("_devolver_en", None)
    return bajar_pasajero(p, v, q)


def bajar_pasajero(p, v, q):
    """Devuelve a pie a la misma persona sin cambiar su historial ni los demás asientos."""
    v.pasajeros = [a for a in v.pasajeros if a is not q]
    q.veh = None
    q.x, q.y = p.mundo.punto_libre(v.x + 2, v.y + 2)
    q.bloque = None
    if q not in p.personas:
        p.personas.append(q)
    return q


def _calle(p):
    return (J.local(p) and p.cfg["sucesos"] and p.cfg["caos_peatones"]
            and p.mundo.tipo == "ciudad" and not p.transicion and not estado_infancia.en_curso(p)
            and getattr(p, "_combate_interior", None) is None
            and not ((p.mision or {}).get("def") or {}).get("tutorial"))


def protegido(p, q):
    return nucleo_estado.estate(p, q) or por_edad_o_familia(p, q)


def por_edad_o_familia(p, q):
    ficha = getattr(q, "ficha", None) or {}
    return (familia_cuidados.protegido(p, q)
            or trucos_robo._entero(getattr(q, "edad", 18)) < 18
            or trucos_robo._entero(ficha.get("edad", 18)) < 18 or not ciclo_vida.adulto(p, q))


def _libre(p, q, *, autor=False):
    # La lealtad protege a la víctima. Un miembro libre y adulto aún decide por sí mismo.
    propio = autor and nucleo_estado.miembro(p, q)
    if (not N.humano(q) or q not in p.personas or q.tipo not in ("civil", "banda", "enemigo")
            or q.tag or not q.activo or getattr(q, "mapa", p.mundo.id) != p.mundo.id
            or any(getattr(q, k, None) for k in ("veh", "de_banda", "puesto", "rehen", "deportivo", "inofensivo",
                                                "reducido", "ko", "_cuidados_compartidos", "_visita_local", "prision_id",
                                                "inocente"))
            or getattr(q, "_vida_social_id", None) and not propio
            or getattr(q, "banda", None) and q.banda == getattr(p.j, "banda_nombre", None)
            or posesion_estado.dirigido(p, q) or N._ocupado(p, q) or N.oculto(p, q)
            or not J._despierto(p, q) or J.sometido(p, q) or J.reformado(p, q)
            or (por_edad_o_familia(p, q) if propio else protegido(p, q)) or p._va_contigo(q)):
        return False
    if propio and (nucleo_estado.espiritual(p, q) or q in getattr(getattr(p.sis.nucleo, "asalto", None), "pareja", ())):
        return False
    return not trucos_robo.tomado(q)


def _autor(p, q):
    return (_libre(p, q, autor=True) and q.estado in ("quieto", "pasea") and not q.hostil
            and not (q.necesidades_npc or {}).get("fase") and not p.sis.rutinas_vehiculos.reserva_trayecto(q)
            and N._libre(p, q) and p.sis.salud_social.puede_combatir(q)
            and p.t >= getattr(q, "_proximo_hurto", 0) and estres_personas.actitud(p, q) == "disfruta")


def _coche(p, v):
    return (p.cfg["coches_a_la_vista"] and v in p.vehiculos and v.ia == "aparcado" and not v.tag
            and getattr(v, "mapa", p.mundo.id) == p.mundo.id
            and not v.muerto and v.salud > 0 and v.ardiendo < 0 and abs(v.vel) < .1
            and not v.ocupado and not getattr(v, "pasajeros", ()) and not getattr(v, "conductor", None)
            and not any(getattr(v, k, None) is not None for k in ("po_id", "sv_id", "id_red", "tr_id"))
            and v is not p.j.veh and not p.es_patrulla(v) and not p._vehiculo_autorizado(v)
            and not p.sis.rutinas_vehiculos.propietario(v) and not getattr(v, "remolcado_por", None)
            and not getattr(v, "desplegado", False) and p._vista_de(v) is not None)


def _denunciado(p, q):
    # Una acusación sin pruebas no convierte a un inocente en blanco de otro delincuente.
    return (J.denunciado(p, q) and any(isinstance(h, dict) and h.get("denunciado")
                                      for h in J._estado(q).get("confesables", ()))
            and not traje_sigilo_estado.activo(p, q) and _libre(p, q))


def hurtar(p, q, blanco):
    """Se transfiere el bien real antes de los avisos. No se usa la ruta de robo del jugador."""
    coche = isinstance(blanco, Vehiculo)
    if (not _calle(p) or q is blanco or not _autor(p, q)
            or not (_coche(p, blanco) if coche else isinstance(blanco, Persona) and _denunciado(p, blanco))
            or math.dist(trucos_armas.posicion(p, q), trucos_armas.posicion(p, blanco)) > (3.5 if coche else 1.8)
            or not J.linea_visible(p, q, blanco)):
        return False
    bolsillo = trucos_robo._bolsillo(p, q)
    if coche:
        objeto = p._vista_de(blanco)[1]
        if not isinstance(bolsillo.setdefault("objetos", []), list):
            return False
        blanco.a_la_vista = None
        bolsillo["objetos"].append({"id": objeto["id"], "robado": True})
        texto = tr("{autor} roba {objeto} de un vehículo aparcado.").format(autor=q.nombre, objeto=objeto["nombre"])
    else:
        origen = trucos_robo._bolsillo(p, blanco)
        efectivo = trucos_robo._entero(origen.get("dinero"))
        cantidad = min(30, efectivo)
        if not cantidad:
            return False
        origen["dinero"] = efectivo - cantidad
        bolsillo["dinero"] = trucos_robo._entero(bolsillo.get("dinero")) + cantidad
        for actor, cartera in ((blanco, origen), (q, bolsillo)):
            if hasattr(actor, "dinero"):
                actor.dinero = cartera["dinero"]
        texto = tr("{autor} le quita {euros} euros a {victima}.").format(autor=q.nombre, euros=cantidad, victima=blanco.nombre)
    q._proximo_hurto = p.t + 90.
    visto = J.observado(p, q, blanco)
    J.registrar(p, q, blanco, tipo="robo_vehiculo" if coche else "hurto", justificable=False,
                evento="hurto:" + uuid.uuid4().hex, testigo=visto)
    xy = (blanco.x, blanco.y)
    if coche and blanco.cerrado:
        p.son("cristal", xy=xy)
        if blanco.con_alarma and blanco.alarma is None:
            blanco.alarma = p.son("alarma", bucle=True, xy=xy, ref=8, maxd=110, vol=.8)
            blanco.t_alarma = 18.
    else:
        p.son("recoger" if coche else "carterista_tiron", xy=xy)
    if visto and J._ve(p, p.j, q):
        p.decir(texto)
    return True


def paso(p, dt):
    """Una oportunidad por intervalo de simulación. La rutina de viaje conserva el control del peatón."""
    if dt <= 0 or not _calle(p):
        return
    p._espera_hurto = getattr(p, "_espera_hurto", 3.) - dt
    if p._espera_hurto > 0:
        return
    p._espera_hurto = 3.
    blancos = [v for v in p.vehiculos if getattr(v, "a_la_vista", None) and v.ia == "aparcado"]
    blancos += [q for q in p.personas if getattr(q, "equipo_especial", None) and J._estado(q).get("puntos")]
    if not blancos:
        return
    for q in p.personas:
        if q.tipo not in ("civil", "banda", "enemigo") or q.estado not in ("quieto", "pasea"):
            continue
        for b in blancos:
            if (b is not q and q.dist(b.x, b.y) <= (3.5 if isinstance(b, Vehiculo) else 1.8)
                    and random.random() < .35 and hurtar(p, q, b)):
                return
