"""Los guardias del núcleo pueden salir de visita sin abandonar su puesto."""
import copy
import random

from . import amistades, ciclo_vida, equipo_especial, espiritu_estado, familia_cuidados
from . import contactos_vivos as CV, identidad_prision as IP, necesidades_npc as N, nucleo_estado as NE
from . import nucleo_espiritu as NS, posesion_estado, romance_penal
from .i18n import tr
from .menus import Opcion


def _visitas(p):
    estado = getattr(p.j.comunidad, "nucleo", None)
    return estado.get("visitas_guardia", {}) if isinstance(estado, dict) else {}


def _salida(p, m, r, sala=None):
    ident = m["prision_id"]
    if (not CV.disponible_nucleo(p, m) or not IP.disponible(p, ident)
            or r.get("decision_guardia") not in (None, "se_queda") or r.get("salud", 100) <= 0
            or p.transicion or p.jus_preso() or p.j.veh or p.mundo.tipo not in ("ciudad", "pueblo")
            or getattr(p, "_combate_interior", None) is not sala or posesion_estado.activa(p)
            or not p.mundo.transitable(*p.pos()) or NS._filas(p, m) or NS._actores(p, m["cuerpo"])):
        return False
    decision = r.get("decision_guardia")
    r["decision_guardia"] = "sale"
    r.setdefault("salud", 100)
    IP.acompanar_salida(p, solo=ident, sala=sala)
    if r.get("decision_guardia") == "fuera":
        return True
    r["decision_guardia"] = decision
    return False


def _iniciar(p, m, r, hora, sala=None):
    ident = m["prision_id"]
    decision = r.get("decision_guardia")
    if romance_penal.en_servicio(p, ident) or not _salida(p, m, r, sala):
        return False
    visitas = p.sis.nucleo.estado().setdefault("visitas_guardia", {})
    visitas[ident] = dict(miembro=m["id"], decision=decision, restante=(hora * 60 - p.reloj) % 1440)
    p.son("paso_npc", xy=p.pos(), vol=.6)
    return True


def tras_boda(p, m, sala, pasear):
    """La guardia libre de servicio conserva la hora de su próximo relevo."""
    ident = m["prision_id"]
    turno = IP.turno_guardia(p, ident)
    if turno is None or ident in _visitas(p):
        return None
    r = IP.expediente(p, ident)
    if (r.get("jubilado") or r.get("decision_guardia") != "se_queda"
            or r.get("cuerpo", {}).get("id") != m["cuerpo"]
            or not _iniciar(p, m, r, 6 if turno == 0 else 18, sala)):
        return None
    q = next((q for q in p.personas if NE.ficha(p, q) is m), None)
    if q is not None:
        if pasear:
            # El paseo de paisano usa las rutas de peatón, sin seguir al jugador como escolta.
            q.tipo, q.estado = "civil", "pasea"
        if sala is not None:
            p.sis.interiores_fisicos.visitas.recibir_cita(sala, q)
    return q


def _aviso(m, hora):
    return tr("{n} está a tu lado hasta las {hora}:00. Pulsa J para hablar.").format(n=m["nombre"], hora=hora)


def invitacion(p, m, vigente, obtener_menu):
    """Se concierta una sola salida con la persona que conservó su puesto."""
    if not CV.disponible_nucleo(p, m):
        return []
    ident = m.get("prision_id")
    r = IP.expediente(p, ident)
    anterior = _visitas(p).get(ident)

    def disponible():
        return (CV.disponible_nucleo(p, m) and r is IP.expediente(p, ident)
                and r.get("decision_guardia") == "se_queda" and not r.get("jubilado")
                and r.get("cuerpo", {}).get("id") == m["cuerpo"] and IP.disponible(p, ident)
                and romance_penal._turno(p, ident) is not None and _visitas(p).get(ident) is anterior)

    if not disponible() or anterior and not anterior.get("pendiente"):
        return []
    ayuda = tr("Os encontraréis cuando termine su turno y estés en la calle a pie. Volverá al trabajo al empezar el siguiente turno.")

    def cambiar():
        if not vigente() or not disponible():
            return
        visitas = p.sis.nucleo.estado().setdefault("visitas_guardia", {})
        if anterior:
            visitas.pop(ident)
            texto = tr("Salida cancelada. {n} conserva su puesto.")
        else:
            visitas[ident] = dict(miembro=m["id"], cuerpo=m["cuerpo"], pendiente=True)
            texto = tr("{n} dice: «Nos vemos en la calle cuando esté fuera de servicio. No voy a dejar mi trabajo».")
        obtener_menu().refrescar(False)
        p.decir(texto.format(n=m["nombre"]), True)

    titulo = tr("Cancelar la salida fuera de servicio") if anterior else tr("Pedirle que salga contigo fuera de servicio")
    return [Opcion(titulo, cambiar, ayuda=ayuda)]


def _despedida(p, m, q):
    pid = IP.clave(m["prision_id"])
    r = p.j.relaciones.get(pid) or {}
    if (not q or not p.vida_sentimental() or p.j.salud <= 0 or posesion_estado.activa(p)
            or espiritu_estado.en_espiritu(p) or q.salud <= 0 or getattr(q, "ko", 0) or q.hostil or not getattr(q, "ficha", None)
            or equipo_especial.incapacitado(p, p.j) or equipo_especial.incapacitado(p, q)
            or r.get("estado") == "ex" or r.get("sep") or r.get("vinculo_penal") == "despecho"
            or not (amistades.es_pareja(p, pid) or r.get("vinculo_penal") == "amor")
            or not ciclo_vida.adulto(p, q.ciclo_vida) or not familia_cuidados.romance_permitido(p, q)
            or q.ficha.get("solo_amigos") or p.sis.amistades.solo_amigos(pid) or not romance_penal._acepta(p, q)):
        return tr("{n} se despide y vuelve a Monteferro para empezar su turno.").format(n=m["nombre"])
    texto = tr("{n} te da un beso y un abrazo antes de volver a Monteferro para empezar su turno.").format(n=m["nombre"])
    if p.j.animo < 40:
        p.cambiar_animo(5)
        texto += " " + tr("Te nota triste y te recuerda por telepatía: «Seguimos en contacto. Podemos enviarnos cariño incluso cuando estamos lejos».")
    return texto


def _regresar(p, m, r, visita):
    ident = m["prision_id"]
    actores = NS._actores(p, m["cuerpo"])
    if len(actores) > 1 or actores and posesion_estado.controlado(p, actores[0]):
        return False
    escena = getattr(p, "_combate_interior", None)
    contexto = getattr(escena, "_contexto", None)
    exterior = contexto[0] if contexto else {}
    if actores:
        q = actores[0]
        fisico = N.guardar_persona(q, actualizar_alias=False)
        r.update(salud=q.salud, arma=q.arma)
        for grupo in (p.personas, exterior.get("personas", [])):
            if q in grupo:
                grupo.remove(q)
        for v in list(p.vehiculos) + list(exterior.get("vehiculos", ())):
            if q in getattr(v, "pasajeros", ()):
                v.pasajeros.remove(q)
        if p.objetivo is q:
            p.objetivo = None
        if exterior.get("objetivo") is q:
            exterior["objetivo"] = None
        p.sis.interiores_fisicos.visitas._soltar(q)
        if escena and q in escena.visitantes:
            if escena.paseo.seguir is q or escena.paseo.baliza is q:
                escena.cancelar_destino()
            escena.visitantes.remove(q)
            escena.posiciones.pop(q, None)
    else:
        fisico = None
    # Al guardar puede quedar también la última foto del mapa. Nunca reponerla
    # como escolta si ya se ha reincorporado al turno.
    for mapa, fila in NS._filas(p, m):
        grupo = N._estado(p)["mapas"].get(mapa, ())
        if any(f is fila for f in grupo):
            if fisico is None:
                fisico = copy.deepcopy(fila["cuerpo"])
                r.update(salud=fila["salud"], arma=fila.get("arma"))
            grupo.remove(fila)
    if fisico is None:
        return False
    for campo in ("ciclo_vida", "necesidades_mapa", "necesidades_lugar", "necesidades_npc"):
        fisico.pop(campo, None)
    perfil = fisico.pop("ficha", None) or {}
    r["fisico"] = fisico
    r["perfil_guardia"] = IP.perfil_guardia(perfil)
    r["decision_guardia"] = visita["decision"]
    relacion = p.j.relaciones.get(IP.clave(ident)) or {}
    contacto = relacion.get("contacto")
    if contacto:
        relacion["lugar_salida_prision"] = contacto.get("lugar")
        contacto["lugar"] = "mf_prision"
    if escena and hasattr(escena, "internos_moviles") and not escena.terminada:
        escena.actualizar_actores(reincorporar=ident)
    p.decir(_despedida(p, m, actores[0] if actores else None))
    return True


def relevo(p, minutos):
    """Una noche, dormir un día entero o detener el reloj conservan el mismo límite."""
    visitas = _visitas(p)
    if not visitas:
        return
    for ident, visita in list(visitas.items()):
        r = IP.expediente(p, ident)
        if visita.get("pendiente"):
            m = NE.miembros(p).get(visita["miembro"])
            turno = romance_penal._turno(p, ident)
            if (turno is None or r.get("jubilado") or r.get("decision_guardia") != "se_queda"
                    or not CV.disponible_nucleo(p, m) or m.get("prision_id") != ident
                    or visita["cuerpo"] != m["cuerpo"] or r.get("cuerpo", {}).get("id") != m["cuerpo"]):
                visitas.pop(ident)
            else:
                hora = 6 if turno == 0 else 18
                if _iniciar(p, m, r, hora):
                    p.decir(_aviso(m, hora))
            # El tiempo anterior al encuentro no cuenta como parte de la visita.
            continue
        if r.get("jubilado") or r.get("decision_guardia") != "fuera":
            visitas.pop(ident)
            continue
        visita["restante"] -= max(0, minutos)
        if visita["restante"] > 0 and not romance_penal.en_servicio(p, ident):
            continue
        visita["restante"] = 0
        m = NE.miembros(p).get(visita["miembro"])
        if m and m.get("prision_id") == ident and _regresar(p, m, r, visita):
            visitas.pop(ident)


def opciones(p, m, vigente, obtener_menu):
    ident = m.get("prision_id")
    turno = romance_penal._turno(p, ident) if ident else None
    if turno is None or not CV.disponible_nucleo(p, m):
        return []
    r = IP.expediente(p, ident)
    if (r.get("cuerpo", {}).get("id") != m["cuerpo"] or r.get("jubilado")
            or r.get("decision_guardia") in ("sale", "fuera") and ident not in _visitas(p)):
        return []
    hora = 6 if turno == 0 else 18
    ayuda = tr("Cuando acabe el turno, llama desde la calle y a pie. Volverá a su puesto a las {hora}:00.").format(hora=hora)

    def decir(texto):
        obtener_menu().refrescar(False)
        p.decir(texto.format(n=m["nombre"], hora=hora), True)

    def invitar():
        if (not vigente() or r is not IP.expediente(p, ident) or romance_penal.en_servicio(p, ident)
                or ident in _visitas(p)):
            return
        if not _iniciar(p, m, r, hora):
            return decir(ayuda)
        obtener_menu().refrescar(False)
        p.decir(_aviso(m, hora), True)

    def jubilarse():
        if (not vigente() or r is not IP.expediente(p, ident) or not r.get("retiro_cubierto") or r.get("jubilado")
                or r.get("consulta_retiro") == p.dia):
            return
        # Una decisión por día, independiente del número de intentos o recargas.
        acepta = random.Random(f"retiro:{p.j.semilla}:{ident}:{p.dia}").choice((True, False))
        if not r.get("perfil_guardia", {}).get("quiere_jubilarse", acepta):
            r["consulta_retiro"] = p.dia
            return decir(tr("{n} dice: «Gracias. Me gusta mi trabajo. Podemos vernos fuera de servicio»."))
        if r.get("decision_guardia") != "fuera" and not _salida(p, m, r, sala):
            return decir(ayuda)
        _visitas(p).pop(ident, None)
        r["jubilado"] = True
        decir(tr("{n} dice: «Ya tengo para vivir. Me jubilo y me quedo contigo»."))

    if _visitas(p).get(ident, {}).get("pendiente"):
        ops = invitacion(p, m, vigente, obtener_menu)
    elif ident in _visitas(p):
        ops = [Opcion(tr("De visita hasta las {hora}:00").format(hora=hora), ayuda=ayuda)]
    elif romance_penal.en_servicio(p, ident):
        ops = [Opcion(tr("De servicio hasta las {hora}:00").format(hora=24 - hora), ayuda=ayuda)]
    else:
        ops = [Opcion(tr("Invitar a pasar el rato hasta las {hora}:00").format(hora=hora), invitar, ayuda=ayuda)]
    if (ident not in _visitas(p) and (romance_penal.en_servicio(p, ident) or p.j.veh or p.jus_preso()
            or getattr(p, "_combate_interior", None))):
        ops.extend(invitacion(p, m, vigente, obtener_menu))
    if r.get("retiro_cubierto") and r.get("consulta_retiro") != p.dia:
        ops.append(Opcion(tr("Proponer la jubilación"), jubilarse,
                          ayuda=tr("Ya tiene dinero suficiente para jubilarse. La decisión es suya.")))
    return ops
