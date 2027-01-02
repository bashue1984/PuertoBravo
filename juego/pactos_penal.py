"""Una respuesta por intento de fuga, antes de gastar herramientas o mover a los internos."""
from . import identidad_prision as IP, nucleo_estado as NE, romance_penal, estres_personas as EP
from . import justicia as J, tiempo_juntos, mensajes_pareja
from . import cupo_vecinos, peculio, visita_guardia
from .i18n import tr
from . import identidad_hablada as IH
from .menus import Menu, Opcion


def _relacion(p, ident):
    r = p.j.relaciones.get(IP.clave(ident))
    return r if isinstance(r, dict) else {}


def amor(p, ident):
    return _relacion(p, ident).get("vinculo_penal") == "amor"


def plena(p, ident):
    n = _relacion(p, ident).get("afinidad")
    return isinstance(n, (int, float)) and n >= 100


def _ayuda(p, ident):
    # Iris tiende a colaborar. Raúl teme perder el trabajo hasta que hay confianza plena.
    return amor(p, ident) and (ident == "guardia_galeria" or plena(p, ident))


def _guardias(p, s):
    if not NE.local(p) or not p.vida_sentimental():
        return []
    if s is None:
        # El plan nocturno también se ofrece sin abrir la escena de movimiento.
        return [(f["id"], f["nombre"]) for f in p.datos.get("prision_prologo", ())
                if f.get("guardia") and IP.disponible(p, f["id"]) and IP.expediente(p, f["id"])]
    with s.contexto():
        return [(q.prision_id, q.nombre) for q in s.gente if q.prision_guardia and s.disponible(q)
                and q.salud > 0 and not q.muerto and IP.disponible(p, q.prision_id)]


def acordar(p, *, internos=(), grupo=False):
    """Devuelve None si se interrumpe, False sin ayuda y True si alguien cubre la salida."""
    if not any(isinstance(r, dict) and r.get("vinculo_penal") for r in p.j.relaciones.values()):
        return False
    s = getattr(p, "_combate_interior", None)
    if s is not None and not hasattr(s, "internos_moviles"):
        return False
    turno = _guardias(p, s)
    for ident, nombre in turno:
        if _relacion(p, ident).get("vinculo_penal") != "despecho" or plena(p, ident) or IP.del_nucleo(p, ident):
            continue
        from . import refuerzos_penal
        if not refuerzos_penal.permitido(p):
            continue
        aviso = refuerzos_penal.movilizar(p, ident)
        if s is not None:
            if s.app.pila and isinstance(s.app.pila[-1], Menu) and s.app.pila[-1] is not s:
                s.app.cerrar(s.app.pila[-1])
            g = next(q for q in s.gente if getattr(q, "prision_id", None) == ident)
            s.alertar_guardias(g, resistencia=True)
            s.guardar_fuera_de_turno()
        p.decir(tr("Se bloquea la fuga tras la ruptura.") + " " + aviso, True)
        return None
    if grupo and s is not None:
        with s.contexto():
            internos = [q.prision_id for q in s.internos_moviles()]
    parejas = [i for i in internos if amor(p, i)]
    apoyo = None
    for ident, nombre in turno:
        if not amor(p, ident):
            continue
        if parejas and not (plena(p, ident) and all(plena(p, i) for i in parejas)):
            p.decir(tr("{n} te pide que no ayudes a tu otra pareja a escapar. Habladlo los tres al llegar a 100 de afinidad en ambas relaciones. Nadie ha salido.").format(n=nombre), True)
            return None
        if not _ayuda(p, ident):
            p.decir(tr("«Quédate, por favor. Tengo miedo de lo que pueda pasar». Haces caso a {n}. Podéis volver a hablarlo al llegar a 100 de afinidad.").format(n=nombre), True)
            return None
        apoyo = nombre
    if apoyo:
        mensaje = (tr("Todos estáis de acuerdo. {n} os cubre la salida.") if parejas else
                   tr("{n} te avisa del cambio de turno y te cubre la salida."))
        p.decir(mensaje.format(n=apoyo), True)
    return bool(apoyo)


def conversar(s, q):
    p, ident = s.p, q.prision_id

    def vigente():
        if not s.vigente_en(m) or q not in s.gente or q.hostil or q.muerto or q.salud <= 0:
            return False
        with s.contexto():
            return s.disponible(q) and IP.disponible(p, ident)

    def estado():
        if vigente():
            s.app.cerrar(m)
            if s.vigente_en(s):
                s.menu_estado(p)

    def invitar():
        if not vigente():
            return
        if not cupo_vecinos.puede_socializar(p, q, preso=ident):
            return p.decir(cupo_vecinos.aviso(), True)
        with s.contexto():
            acepta = p.sis.nucleo.agregar(q)
        m.i = 0
        m.refrescar(False)
        if acepta:
            p.decir(tr("{nombre} se incorpora a tu núcleo leal.").format(nombre=q.nombre), True)
        else:
            p.decir(tr("Esa persona todavía no acepta incorporarse al núcleo."), True)

    def pedir_salida():
        if not vigente() or not q.prision_guardia or not NE.miembro(p, q):
            return
        r = IP.expediente(p, ident)
        if r.get("decision_guardia") or not IP.del_nucleo(p, ident):
            return
        # Un turno prefiere conservar su empleo. La preferencia es propia de la partida.
        if romance_penal._turno(p, ident) == p.j.semilla % 2:
            r["decision_guardia"] = "sale"
            texto = tr("{nombre} dice: «Dejaré mi puesto. Cuando salgas, me iré contigo».")
        else:
            r["decision_guardia"] = "se_queda"
            texto = tr("{nombre} dice: «Me gusta mi trabajo. Me quedo aquí, pero sigo de tu lado».")
        m.refrescar(False)
        p.decir(texto.format(nombre=q.nombre), True)

    def hablar():
        if not vigente():
            return
        with s.contexto():
            if not s.disponible(q):
                return
            r = IP.expediente(p, ident)
            if r.get("charla_guardia") != p.dia:
                r["charla_guardia"] = p.dia
                p.jus_sumar_confianza(ident, J.AJ.entero("charla_confianza"))
                EP.aliviar_actividad(p, EP.preparar_alivio(p))
                EP.aliviar_actividad(p, EP.preparar_alivio(p, q))
        respuesta = mensajes_pareja.responder(p, IP.clave(ident))
        m.refrescar(False)
        if respuesta:
            return p.decir(respuesta, True)
        if IP.del_nucleo(p, ident):
            linea = tr("Estoy de tu lado. Aunque suene la alarma, no iré a por ti.")
        elif _relacion(p, ident).get("vinculo_penal") == "despecho":
            linea = tr("Desde que lo dejamos, prefiero mantener las distancias. Si intentas fugarte daré la alarma.")
        elif amor(p, ident):
            linea = (tr("Confío en ti. Si decides salir, te cubriré. Si quieres que salga también otra pareja, necesitamos llegar a 100 de afinidad los tres.")
                     if _ayuda(p, ident) else tr("Me importas. Quédate conmigo. Aún no me veo capaz de ayudarte a salir."))
        elif s.visita is not None:
            linea = tr("Has vuelto. En el patio puedes hablar con los recién llegados. La oficina sigue abierta para ti.")
        elif s.ingreso.get("puerta_forzada"):
            linea = tr("Hay mucho revuelo en el patio. ¿Sabes algo de esa puerta? La ronda revisará las dos cancelas.")
        elif p.j.suciedad >= 70 and p.vida_realista():
            linea = tr("¿Has podido asearte hoy? Habla con el personal si necesitas ayuda.")
        elif romance_penal.en_servicio(p, ident):
            linea = tr("Estoy de ronda. ¿Qué tal llevas el día? Si buscas algo que hacer, pregunta por el taller o la biblioteca.")
        else:
            linea = tr("He terminado el turno. Me apetece un rato de tranquilidad. ¿Damos una vuelta por el patio?")
        mensaje = tr("{nombre} dice: «{texto}»").format(nombre=q.nombre, texto=linea)
        if not IP.del_nucleo(p, ident):
            mensaje += " " + confianza()
        p.decir(mensaje, True)

    def confianza():
        return tr("Confianza del guardia, {n} de 100.").format(n=p.jus_confianza(ident))

    def opciones():
        miembro = IP.del_nucleo(p, ident)
        detalle = tr("Lealtad permanente.") if miembro else confianza()
        lista = [Opcion(tr("Charlar con {n}").format(n=q.nombre) + ". " + detalle, hablar,
                        ayuda=tr("La primera charla del día aumenta la confianza y puede aliviar el estrés. Con 100 de confianza o afinidad puedes invitar a esta persona al núcleo sin iniciar una relación.")),
                 Opcion(tr("Consultar los servicios del módulo") if s.visita is not None else tr("Consultar tu condena y conducta"),
                        estado, ayuda=tr("Accede a las opciones habituales de Monteferro."))]
        lista.extend(peculio.guardia(p, q, lambda: m, vigente))
        lista.extend(tiempo_juntos.opciones(p, lambda: m, q.nombre, ident=ident))
        if miembro and q.prision_guardia:
            decision = IP.expediente(p, ident).get("decision_guardia")
            if decision:
                texto = tr("{nombre} saldrá contigo.") if decision == "sale" else tr("{nombre} prefiere seguir trabajando aquí.")
                lista.append(Opcion(texto.format(nombre=q.nombre)))
                if decision == "se_queda":
                    lista.extend(visita_guardia.invitacion(p, NE.ficha(p, q), vigente, lambda: m))
            else:
                lista.append(Opcion(tr("Pedirle que salga contigo de la prisión"), pedir_salida,
                                    ayuda=tr("Esta persona decide si deja su puesto para acompañarte cuando salgas o si prefiere seguir trabajando aquí. Conservará su lealtad y sus pertenencias.")))
        if not miembro and cupo_vecinos.puede_socializar(p, q, preso=ident) and p.sis.nucleo.acepta(q):
            lista.append(Opcion(tr("Invitar al núcleo: {nombre}").format(nombre=q.nombre), invitar,
                                ayuda=tr("Conservará su puesto y sus pertenencias. Si se une a tu núcleo, nunca se volverá contra ti, ni siquiera durante una fuga.")))
        lista.extend(romance_penal.opciones(p, ident, vigente))
        return lista

    if not NE.local(p):
        return False
    m = Menu(p.app, q.nombre, opciones, intro=IH.presentacion(q))
    p.app.abrir(m)
    return True
