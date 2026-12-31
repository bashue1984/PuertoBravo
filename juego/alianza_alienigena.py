"""Señales de auxilio, aliados y naves. Los rumores del Círculo OVNI siguen siendo independientes."""
import math

from . import asamblea_aurora, armas_alienigenas, ayuda_alienigena, emisiones_alienigenas, flota_visitantes, orbita
from . import hogar_aurora, traje_sigilo_estado as TS
from . import espiritu_estado as EE, nucleo_estado as NE, pacifismo
from . import escolta_alienigena as escolta, nave_alienigena as nave
from .estado_infancia import en_curso as infancia_activa
from .entidades import Persona
from .i18n import tr
from . import karma_vidas
from .menus import Menu, Opcion


# Cada rescate tiene un destino físico y una sola identidad, también tras guardar.
TRIPULACION = {"mirador_puerto": "Iriax", "desguace": "Oru", "faro": "Néval"}


def estado(p, crear=False):
    d = p.j.comunidad.nucleo
    a = d.get("alianza_alienigena") if isinstance(d, dict) else None
    if isinstance(a, dict) and a.get("v") == 1:
        return a
    if not crear:
        return {}
    a = {"v": 1, "confianza": 0, "rescatados": [], "miembros": {}, "escoltas": []}
    p.sis.nucleo.estado()["alianza_alienigena"] = a
    return a


def disponible(p):
    return NE.local(p) and EE.puede_actuar(p) and not infancia_activa(p) and p.j.salud > 0


def _calle(p):
    return (disponible(p) and not p.transicion and not p.interior and not getattr(p, "_combate_interior", None)
            and not getattr(p, "_local", None) and not p.jus_preso() and not p.sis.posesion.vista_remota()
            and p.mundo.tipo not in ("recinto", "mar") and not getattr(p, "nadando", False))


def _cerca(p, clave):
    l = p.lugares.get(clave)
    return (clave in TRIPULACION and l is not None and p.mundo.id == l.mapa and _calle(p)
            and math.dist(p.pos(), (l.x, l.y)) <= 16 and not p.j.veh and not p.caida and not p.vuelo_alt())


def _pendientes(p):
    a = estado(p)
    if hogar_aurora.liberada(a):
        return []
    return [k for k in TRIPULACION if k in p.lugares and k not in a.get("rescatados", ())
            and k not in a.get("entregados", ()) and k not in a.get("civiles", ())]


def _unir(p, a):
    """Un rescate anterior también cuenta si la confianza llega a cien más tarde."""
    if a["confianza"] < 100 or not _calle(p):
        return ""
    altas = []
    for k in a["rescatados"]:
        if k not in TRIPULACION or k in a["miembros"]:
            continue
        x, y = escolta._cerca(p)
        q = Persona("civil", x, y, TRIPULACION[k])
        q.estado, q.salud, q.arma = "quieto", 100., "pistola"
        p.personas.append(q)
        ident = escolta.reclutar(p, q)
        if ident:
            a["miembros"][k] = ident
            altas.append(q.nombre)
        elif q in p.personas:
            p.personas.remove(q)
    if not altas:
        return ""
    return " " + tr("Se incorporan a tu núcleo leal: {nombres}. Ya puedes pedir escolta.").format(nombres=", ".join(altas))


def conversion(p):
    """Solo desde la tecla de conversión y después de cobrar, nunca al cotizar."""
    if not disponible(p):
        return ""
    a = estado(p, True)
    a["confianza"] += 100
    return " " + tr("Confianza alienígena: {n}.").format(n=a["confianza"]) + _unir(p, a)


def rescatar(p, k):
    if not _cerca(p, k) or k not in _pendientes(p):
        return ""
    a = estado(p, True)
    ayuda_alienigena.decidir(p, a, "ayuda")
    a["rescatados"].append(k)
    karma_vidas.registrar(p, acto="rescate")
    p.sis.socorro.recordar(k)
    if a.get("baliza") == k:
        a.pop("baliza")
    a["confianza"] += 50
    p.son("notificacion", cat="interfaz")
    texto = tr("Apagas el dispositivo de tortura y abres la celda. {nombre} está a salvo. Confianza alienígena: {n}.").format(
        nombre=TRIPULACION[k], n=a["confianza"])
    if a["confianza"] < 100:
        return texto + " " + tr("La tripulación te espera. Con cien puntos de confianza se unirá a tu núcleo leal.")
    return texto + _unir(p, a)


def _identidades(a):
    return list(dict.fromkeys(a.get("miembros", {}).values()))


def pedir(p):
    a = estado(p)
    if not _calle(p) or not a.get("miembros"):
        return tr("Para reunirte con la escolta sal al exterior.")
    for ident in _identidades(a):
        if ident not in a["escoltas"] and escolta.llamar(p, ident) is not None:
            a["escoltas"].append(ident)
    if not a.get("escoltas"):
        return tr("Nadie puede acudir en este momento.")
    if pacifismo.activo(p):
        return tr("La escolta te acompaña sin atacar mientras siga activo el modo pacifista.")
    return tr("Escolta alienígena en camino. Miembros de guardia: {n}.").format(n=len(a["escoltas"]))


def despedir(p):
    a = estado(p)
    for ident in list(a.get("escoltas", ())):
        escolta.retirar(p, ident)
        a["escoltas"].remove(ident)
    return tr("La escolta se retira. La tripulación sigue en tu núcleo leal.")


def _patrulla(p, a, dt):
    """Se comparte el tiempo entre mapas. Nunca se suman patrullas a una que siga con vida."""
    if dt <= 0 or EE.en_espiritu(p) or TS.activo(p) or not a.get("entregados"):
        return
    a["espera"] = max(0., a.get("espera", 0.) - dt)
    if a["espera"] > 0:
        return
    a["espera"] = 5.
    if any(q.tag == "guardia_alienigena" and not q.muerto for q in p.personas):
        return
    n = len(a["entregados"])
    guardias = p.mandar_enemigos("maton", 1 + n, tag="guardia_alienigena", nombre=tr("Guardia de la Aurora"))
    for q in guardias:
        q.salud = q.salud_entera = 150. + n * 25
        q.arma, q.punteria, q.t_disparo = "fusil", .86, .45
    a["espera"] = 120. / n
    p.son("notificacion", cat="interfaz")
    p.decir(tr("La guardia de la Aurora te ha localizado. Se acercan {n} combatientes.").format(n=len(guardias)))


def _entregar(p, k):
    if not _cerca(p, k) or k not in _pendientes(p) or pacifismo.activo(p):
        return ""
    a = estado(p, True)
    ayuda_alienigena.decidir(p, a, "captura")
    a.setdefault("entregados", []).append(k)
    karma_vidas.registrar(p, acto="agresion")
    if a.get("baliza") == k:
        a.pop("baliza")
    a["espera"] = 0.
    a["confianza"] = max(0, a["confianza"] - 100)
    return tr("Entregas a {nombre} al laboratorio. La guardia de la Aurora te atacará en cuanto te vea.").format(nombre=TRIPULACION[k])


def paso(p, dt):
    if getattr(p, "_vuelos_visitantes", None) and dt > 0 and _calle(p):
        flota_visitantes.paso(p, dt)
    a = estado(p)
    if not hogar_aurora.liberada(a):
        ayuda_alienigena.paso(p, dt)
    if a and p.j.veh and not a.get("aurora", {}).get("ofrecido"):
        hogar_aurora.embarcar(p, a)
    if not a or not (a.get("baliza") or a.get("entregados") or a["escoltas"]
                     or len(a["miembros"]) < len(a["rescatados"])) or not _calle(p):
        return
    _patrulla(p, a, dt)
    if len(a["miembros"]) < len(a["rescatados"]) and a["confianza"] >= 100:
        aviso = _unir(p, a)
        if aviso:
            p.decir(aviso.strip())
    for ident in tuple(a["escoltas"]):
        escolta.paso(p, ident, dt)
    k = a.get("baliza")
    if k and _cerca(p, k) and getattr(p, "_senal_alienigena", None) != k:
        p._senal_alienigena = k
        p.son("notificacion", cat="interfaz")
        p.decir(tr("Señal de auxilio de {nombre}. Pulsa Intro para decidir qué hacer.").format(nombre=TRIPULACION[k]))


def _contacto(p):
    q = getattr(p, "objetivo", None)
    ident = getattr(q, "_aliado_alienigena", None)
    if (ident and ident in _identidades(estado(p)) and q in p.personas and not q.muerto and q.salud > 0
            and _calle(p) and not p.j.veh and math.dist(p.pos(), (q.x, q.y)) <= 6):
        return q
    return None


def interactuar(p):
    """Una señal marcada consume una sola pulsación. No bloquea la puerta del lugar."""
    a = estado(p)
    if not a or not disponible(p):
        return False
    k = a.get("baliza")
    if k and _cerca(p, k):
        a.pop("baliza")
        menu(p)
        return True
    q = _contacto(p)
    if q is None:
        return False
    menu(p, q)
    return True


def agradecer_orbita(p, enemigo, puntos):
    a = estado(p)
    contactos = [k for k in a.get("rescatados", ()) if k in TRIPULACION]
    if not contactos:
        return ""
    a["confianza"] += puntos
    mensaje = (tr("{nombre} te da las gracias por detener a los corsarios humanos. Confianza, {n}.")
               if enemigo == "humano" else
               tr("{nombre} te da las gracias. Los alienígenas de la Flota Sable también son nuestros enemigos. Confianza, {n}."))
    return mensaje.format(nombre=TRIPULACION[contactos[0]], n=a["confianza"])


def opciones_orbita(p):
    return orbita.opciones(p, agradecer_orbita)


def opcion(p):
    op = Opcion(tr("Contacto alienígena"), lambda: menu(p),
                ayuda=tr("Sigue una señal de auxilio con el GPS. Rescata a la tripulación, consulta su confianza y pide escolta o una nave."))
    op.grupo_movil = "gente"
    return op


def menu(p, contacto=None):
    if not disponible(p):
        return
    jugador, mapa = p.j, p.mundo

    def valido():
        return (disponible(p) and p.j is jugador and p.mundo is mapa
                and (contacto is None or _contacto(p) is contacto))

    def ejecutar(accion, salir=False):
        if not valido() or not p.app.pila or p.app.pila[-1] is not pantalla:
            return
        mensaje = accion()
        if salir:
            p.app.cerrar(pantalla)
        else:
            pantalla.refrescar(hablar=False)
        if mensaje:
            p.decir(mensaje, True)

    def seguir(k):
        if k not in _pendientes(p):
            return ""
        l = p.lugares[k]
        anterior = p.gps
        p.gps_a_lugar(l, elegido=True)
        if not p.gps or p.gps is anterior:
            return ""
        estado(p, True)["baliza"] = k
        p._senal_alienigena = None
        return tr("Señal de {nombre} en {lugar}. Acércate a pie y pulsa Intro.").format(nombre=TRIPULACION[k], lugar=l.nombre)

    def resumen():
        a = estado(p)
        return tr("Confianza alienígena: {n}. Rescates: {r}. En el núcleo leal: {m}. De escolta: {e}.").format(
            n=a.get("confianza", 0), r=len(a.get("rescatados", ())), m=len(a.get("miembros", {})), e=len(a.get("escoltas", ())))

    def confirmar(k):
        if not valido() or not _cerca(p, k) or k not in _pendientes(p) or pacifismo.activo(p):
            return

        def aceptar():
            p.app.cerrar(aviso)
            ejecutar(lambda: _entregar(p, k), True)

        aviso = Menu(p.app, tr("¿Entregar a {nombre} para los experimentos? La guardia te perseguirá incluso sin estrellas.").format(
            nombre=TRIPULACION[k]), [
            Opcion(tr("No, volver"), lambda: p.app.cerrar(aviso), ayuda=tr("Vuelve sin entregar a nadie.")),
            Opcion(tr("Sí, colaborar con el laboratorio"), aceptar,
                   ayuda=tr("Perderás cien puntos de confianza. No podrás rescatar a esta persona y la guardia te perseguirá de forma permanente."))])
        p.app.abrir(aviso)

    def opciones():
        if not valido():
            return []
        a = estado(p)
        ops = [Opcion(resumen(), lambda: p.decir(resumen(), True),
                      ayuda=tr("Cada rescate suma cincuenta. Cada conversión con Mayúsculas y acento grave suma cien. A partir de cien se unen quienes hayas rescatado."))]
        if a.get("entregados"):
            alerta = tr("La guardia de la Aurora te persigue. Entregas al laboratorio: {n}.").format(n=len(a["entregados"]))
            ops.append(Opcion(alerta, lambda: p.decir(alerta, True),
                              ayuda=tr("Cada entrega atrae una patrulla más numerosa y frecuente. Tus aliados conservan su lealtad.")))
        ops.extend(hogar_aurora.opciones(p, a))
        for k in _pendientes(p):
            nombre, lugar = TRIPULACION[k], p.lugares[k].nombre
            if _cerca(p, k):
                ops.append(Opcion(tr("Liberar a {nombre} en {lugar}").format(nombre=nombre, lugar=lugar),
                                  lambda k=k: ejecutar(lambda: rescatar(p, k)),
                                  ayuda=tr("Desactiva la celda y rescata a la persona cautiva sin combatir.")))
                if not pacifismo.activo(p):
                    ops.append(Opcion(tr("Ayudar a los captores de {nombre}").format(nombre=nombre),
                                      lambda k=k: confirmar(k),
                                      ayuda=tr("Pide confirmación antes de ayudar a los humanos a torturar a la persona cautiva y experimentar con ella.")))
            else:
                ops.append(Opcion(tr("GPS a la señal de {nombre} en {lugar}").format(nombre=nombre, lugar=lugar),
                                  lambda k=k: ejecutar(lambda: seguir(k), True),
                                  ayuda=tr("Marca la señal de auxilio. A pie, a menos de dieciséis metros, pulsa Intro y elige liberar.")))
        if a.get("miembros"):
            if len(a["escoltas"]) < len(a["miembros"]):
                ops.append(Opcion(tr("Pedir escolta alienígena"), lambda: ejecutar(lambda: pedir(p), True),
                    ayuda=tr("Tus aliados acuden para defenderte de agresores. En modo pacifista no atacan.")))
            if a["escoltas"]:
                ops.append(Opcion(tr("Despedir a la escolta alienígena"), lambda: ejecutar(lambda: despedir(p), True),
                    ayuda=tr("Dejan de acompañarte y conservan sus pertenencias y su lugar en el núcleo leal.")))
            ops.extend(nave.opciones_flota(p, ejecutar))
        ops.append(asamblea_aurora.opcion(p, lambda: _unir(p, estado(p)), valido))
        ops.extend(armas_alienigenas.opciones(p, valido))
        ops.extend(emisiones_alienigenas.opciones(p))
        if contacto is None:
            ops.extend(opciones_orbita(p))
        return ops

    titulo = tr("Contacto alienígena") if contacto is None else tr("Hablar con {nombre}").format(nombre=contacto.nombre)
    pantalla = Menu(p.app, titulo, opciones)
    p.app.abrir(pantalla)
