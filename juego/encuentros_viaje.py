"""Una invitación a bordo no reserva hotel, adelanta la noche ni abandona el vehículo."""
import math
import random

from . import amistades, citas_entorno, encuentros, espiritu_estado, higiene_citas, justicia_npc, necesidades_npc, noches
from . import nucleo_estado as NE
from . import hablar_vehiculos as HV, piloto_vehiculos, posesion_estado, trato_privado
from .aviso_encuentro import Aviso
from .i18n import tr
from .menus import Menu, Opcion


def _cabina(p):
    s = getattr(p, "_combate_interior", None)
    if getattr(s, "a_bordo", False) and not getattr(s, "terminal", False):
        return s


def _juntos(p, s, v, q):
    if s is not None:
        # J puede abrir la charla dentro del contexto temporal, L desde el exterior.
        dentro = s._contexto is not None
        xy = (q.x, q.y) if dentro else s.posiciones[q]
        return s.vehiculo is v and math.dist(p.pos() if dentro else s.xy, xy) <= 3.5
    if v is None or q not in HV._ocupantes(v):
        return False
    if v is p.j.veh:
        return True
    # Por la ventanilla cabe conversar despacio. Para aceptar desde fuera,
    # los dos vehículos deben estar parados y a nivel de la calle o del muelle.
    return all(not a.vel and not getattr(a, "alt", 0) and not getattr(a, "profundidad", 0)
               for a in (v, p.j.veh) if a)


def _pueden(p, q, f, pid):
    # No inventar otra edad o identidad al subir. Hay que conocerse primero con J.
    edad = getattr(q, "edad", 18)
    if (not espiritu_estado.local(p) or espiritu_estado.en_espiritu(p) or posesion_estado.activa(p)
            or not p.vida_sentimental() or not noches.activo(p) or p.nivel_deterioro() >= 3
            or not necesidades_npc.humano(q) or justicia_npc.sometido(p, q)
            or any(getattr(q, k, None) for k in ("rehen", "reducido", "dormido", "provocado", "inconsciente", "ko", "t_gas"))
            or not isinstance(edad, (int, float)) or not math.isfinite(edad) or edad < 18
            or getattr(q, "ficha", None) is not f
            or not trato_privado._perfil(f) or not math.isfinite(f["confianza"])
            or not noches.presencia_actual(p, q=q, solo_estado=True)
            or not p._interes_mutuo(f) or not p.puede_proponer(q)
            or (f.get("encuentro_viaje") == p.dia and not NE.interlocutor(p, q))):
        return False
    if (getattr(q, "_vida_social_id", None) or f.get("contacto_id")) != pid:
        return False
    return not pid or _relacion(p, pid)


def _relacion(p, pid, pers=None):
    r = p.j.relaciones.get(pid)
    pers = pers or p.persona_social(pid)
    nucleo = amistades.miembro_nucleo(p, pid)
    return bool(r and pers and not p.mision and not r.get("sep") and not p.hielo_ex(r)
                and (nucleo or r.get("afinidad", 0) >= 55 or p.j.pareja == pid)
                and noches.atraccion_contacto(p, pers) and not p.sis.agresion_social.le_teme(pid)
                and not encuentros.dias_de_planton(p, r) and not encuentros.retenida(p, pers)
                and not p.sis.esquiva.veto(pid, "noche") and (nucleo or r.get("hoy", {}).get("noche") != p.dia))


def _mando(s, v, q, conduciendo):
    """Nadie toca los mandos de un tercero. El personal de servicio debe tener relevo antes de volar."""
    conductor = s.conductor if s else getattr(v, "conductor", None)
    if not ((conduciendo and s is None) or conductor is q):
        return "pasaje"
    if v is None or getattr(v, "alt", 0) > 0 or getattr(v, "profundidad", 0) > 0:
        return "ocupado"
    if not v.vel:
        return "parado"
    if v.modelo.get("vuela") or v.modelo.get("barco") or v.modelo.get("ferroviario"):
        return "parar"
    return "riesgo" if q.ficha.get("caracter") == "chulo" else "parar"


def _parar(p, v):
    if v is p.j.veh:
        p.crucero_quitar(hablar=False)
        if p.piloto_completo():
            p.piloto_en_pausa = True
    piloto_vehiculos.quitar(p, v, "manual")
    v.vel = 0.


def _invitar(p, v, q, f, pid, mando, valido, cita_bano):
    if not valido():
        return
    if q is not None and trato_privado.buscados(p, q):
        trato_privado.aplazar(p, q)
        return
    nombre = f["nombre"]
    aviso = Aviso(p, nombre, pid, q)
    confianza = f["confianza"] if q is not None else p.j.relaciones[pid]["afinidad"]
    if confianza + random.uniform(-10, 20) < 45:
        p.decir(tr("{nombre} prefiere seguir charlando.").format(nombre=nombre), True)
        return

    def vigentes():
        return valido() and (q is None or not trato_privado.buscados(p, q))

    def cancelar():
        if p.app.pila and p.app.pila[-1] is menu:
            p.app.cerrar(menu)
            return True
        return False

    def decidir(riesgo=False):
        if not cancelar() or not vigentes():
            return

        def terminar():
            if not vigentes():
                return
            if riesgo:
                if random.random() < .25:
                    _parar(p, v)
                    p.cambiar_animo(-3)
                    p.decir(tr("Un frenazo os da un susto. Decidís dejarlo para otro día."), True)
                    return
            elif mando in ("parar", "riesgo"):
                _parar(p, v)
            if q is not None:
                f["encuentro_viaje"] = p.dia
                p._trato(f, 4)
            if pid:
                p._hecho_hoy(p.relacion(pid), "noche")
                p.sumar_afinidad(pid, 4)
            else:
                p.j.stats["aventuras"] = p.j.stats.get("aventuras", 0) + 1
            if p.j.pareja and p.j.pareja != pid and not aviso.sustituye_aviso_posterior():
                p.celos(con_quien=pid, tipo="aventura", nombre=nombre)
            p.cambiar_animo(5)
            p.son("noche_juntos", cat="interfaz")
            texto = citas_entorno.relato(p, "barco", nombre) if v and v.modelo.get("barco") else ""
            texto = texto or tr("Tú y {nombre} compartís un momento de intimidad a bordo. El resto queda entre vosotros.").format(nombre=nombre)
            if cita_bano:
                texto = cita_bano.inicio(nombre, f, q, pid) + texto
            p.decir(texto + p._proteccion(not pid), True)

        if not higiene_citas.ofrecer(p, q, nombre, vigentes, terminar, pid=pid):
            terminar()

    parar = mando in ("parar", "riesgo")
    filas = [Opcion(tr("Parar primero y aceptar") if parar else tr("Aceptar la invitación"), decidir,
                    ayuda=tr("Compartir un momento en privado sin saltar el viaje."))]
    if mando == "riesgo":
        filas.append(Opcion(tr("Seguir en marcha y aceptar"), lambda: decidir(True),
                            ayuda=tr("Una distracción puede obligaros a frenar y cancelar el encuentro.")))
    filas.append(Opcion(tr("Dejarlo para otro día"), cancelar, ayuda=tr("Cancelar sin perder afinidad.")))
    menu = Menu(p.app, tr("{nombre} acepta. ¿Quieres seguir?").format(nombre=nombre), filas)
    aviso.anunciar(menu)
    p.app.abrir(menu)


def _propuesta(p, v, q, f, pid, mando, valido, cita_bano):
    return Opcion(tr("Proponer un encuentro a bordo con {nombre}").format(nombre=f["nombre"]),
                  lambda: _invitar(p, v, q, f, pid, mando, valido, cita_bano),
                  ayuda=tr("Solo entre adultos con interés mutuo. Quien conduce puede parar y cualquiera puede decir que no."))


def chofer(p, pers, vigente, *, cita_bano=None):
    """El conductor social tiene su propia relación. No se duplica en el pasaje."""
    j, v, pid = p.j, p.j.veh, pers["id"]
    if not v or not encuentros.en_su_coche(p, pers):
        return []
    r = j.relaciones.get(pid)

    def valido():
        if (not vigente() or p.j is not j or j.veh is not v or not encuentros.en_su_coche(p, pers)
                or not espiritu_estado.local(p) or not p.vida_sentimental() or not p.modo_adulto()
                or espiritu_estado.en_espiritu(p) or posesion_estado.activa(p) or p.nivel_deterioro() >= 3
                or (j.estrellas and not amistades.miembro_nucleo(p, pid))
                or v.vel or getattr(v, "alt", 0) or getattr(v, "profundidad", 0)
                or v not in p.vehiculos or not HV._seguro(v, p.mundo)
                or not noches.presencia_actual(p, pers=pers, solo_estado=True)
                or j.relaciones.get(pid) is not r):
            return False
        return _relacion(p, pid, pers)

    return [_propuesta(p, v, None, pers, pid, "parado", valido, cita_bano)] if valido() else []


def opciones(p, personas, vehiculo=None, *, conduciendo=False, cita_bano=None, vigente=None):
    s = _cabina(p)
    v = vehiculo
    lista = []
    for q in dict.fromkeys(personas):
        f = getattr(q, "ficha", None)
        if not isinstance(f, dict):
            continue
        pid = getattr(q, "_vida_social_id", None) or f.get("contacto_id")
        mando = _mando(s, v, q, conduciendo)

        def valido(q=q, f=f, pid=pid, mando=mando, presente=HV.contexto(p, q), *, al_listar=False):
            return ((al_listar or vigente is None or vigente()) and presente is not None and presente()
                    and _juntos(p, s, v, q) and _pueden(p, q, f, pid)
                    and _mando(s, v, q, conduciendo) == mando)

        # El menú todavía se está construyendo. La vigencia se comprueba al pulsar.
        if mando == "ocupado" or not valido(al_listar=True):
            continue
        lista.append(_propuesta(p, v, q, f, pid, mando, valido, cita_bano))
    return lista


def en_charla(p, q):
    s = _cabina(p)
    if s:
        return opciones(p, [q], s.vehiculo)
    if not getattr(p, "_combate_interior", None):
        v = HV.vehiculo(p, q)
        if v is not None:
            return opciones(p, [q], v, conduciendo=v is p.j.veh and not p.chofer_conduce())
        if p.j.veh:
            return []
    return None
