"""Oferta voluntaria de cuidados y ocio en los lugares que ya existen."""
from . import ciclo_vida as C, familia_cuidados as F, ocio_mesa
from .i18n import tr
from .menus import Menu, Opcion


def es_suyo(p, l):
    s = p.sis.cuidados_mayores
    return s.residencia(l) or bool(s.actividades(l))


def opciones_lugar(p, l, menu_padre=None):
    if not es_suyo(p, l):
        return []
    j, cuerpo = p.j, C.cuerpo(p)["id"]
    origen = menu_padre if menu_padre is not None else (p.app.pila[-1] if p.app.pila else None)
    def abrir():
        if (origen is not None and p.app.pila and p.app.pila[-1] is origen
                and p.sis.cuidados_mayores.vigente(j, cuerpo) and es_suyo(p, l)):
            menu(p, l)
    residencia = p.sis.cuidados_mayores.residencia(l)
    publicas = [p.sis.cuidados_mayores.edad_minima(a)
                for a in p.sis.cuidados_mayores.actividades(l)
                if a["tipo"] in ("tertulia", "paseo") and p.sis.cuidados_mayores.edad_minima(a) < 65]
    titulo = (tr("Cuidados voluntarios para mayores") if residencia else
              tr("Actividades del parque y del centro cívico") if publicas else tr("Actividades para mayores"))
    ayuda = (tr("Desde los {edad} años y tras la infancia, en persona y a pie. Las actividades avanzan el reloj; cada beneficio se concede una vez al día.").format(edad=f"{min(publicas):g}")
             if publicas else tr("Desde los 65 años, en persona. Participar es voluntario; puedes marcharte cuando quieras."))
    opcion = Opcion(titulo, abrir, ayuda=ayuda)
    opcion.cuidados_mayores = True
    return [opcion]


def menu_lugar(p, l):
    from .menus_lugar import _menu_lugar
    return _menu_lugar(p, l, [Opcion(l.desc or l.nombre,
                                   ayuda=tr("Escucha la descripción del lugar. Las opciones siguientes muestran sus servicios disponibles."))])


def menu(p, l):
    s, j, cuerpo = p.sis.cuidados_mayores, p.j, C.cuerpo(p)["id"]
    if not es_suyo(p, l):
        return None

    def vigente():
        return s.vigente(j, cuerpo) and es_suyo(p, l)

    def accion_vigente():
        return bool(p.app.pila and p.app.pila[-1] is m) and vigente()

    def cerrar():
        if p.app.pila and p.app.pila[-1] is m:
            p.app.cerrar(m)

    def hacer(accion, exito):
        if not accion_vigente():
            return
        ok = accion()
        if not accion_vigente():
            return
        p.decir(exito if ok else tr("No se pudo completar. Comprueba el reloj, el pago, los suministros y que haya personal disponible."), True)
        if m in p.app.pila:
            m.refrescar(False)

    def jugar(a):
        if not accion_vigente():
            return
        g = ocio_mesa.juego_def(p, a.get("juego"))
        if g and ocio_mesa.juego_activo(p, g["id"]):
            ocio_mesa.menu_preparar(p, l, g)

    def opciones():
        if not vigente():
            return [Opcion(tr("Volver"), cerrar)]
        ops = []
        if s.residencia(l):
            r = s.estado(l)
            if r is None:
                ops.append(Opcion(tr("Inscribirme voluntariamente: {euros} euros por día").format(euros=F.PROGRAMAS["residencia"]["precio"]),
                    lambda: hacer(lambda: s.inscribir(l), tr("Te inscribes voluntariamente en los cuidados de este centro.")),
                    ayuda=tr("Se cobra hoy y cada nuevo día mientras permaneces aquí. El mismo personal y los suministros del centro atienden a todos.")))
            else:
                ops.append(Opcion(tr("Atenciones completadas: {n}. Faltan {minutos} minutos de cuidados.").format(
                    n=r["atendido"], minutos=int(r["restante"])),
                    ayuda=tr("Indica los cuidados completados y el tiempo de atención que falta. Solo cuenta el tiempo con pago, personal y suministros disponibles.")))
                ops.append(Opcion(tr("Permanecer aquí 24 horas para recibir cuidados"),
                    lambda: hacer(lambda: s.usar(l), tr("Has recibido cuidados del personal del centro.")),
                    ayuda=tr("Avanza el tiempo normal del mundo y puedes morir por causas naturales. El reloj detenido, la falta de pago, de personal o de suministros impiden los cuidados.")))
                ops.append(Opcion(tr("Dejar los cuidados voluntariamente"),
                    lambda: hacer(lambda: s.salir(l), tr("Terminas tus cuidados aquí. Puedes volver a inscribirte.")),
                    ayuda=tr("No te transporta ni te encierra. Marcharte del centro también detiene los cuidados y los cobros; lo ya pagado no se devuelve.")))
        for a in s.actividades(l):
            if a["tipo"] == "mesa":
                g = ocio_mesa.juego_def(p, a.get("juego"))
                if g and ocio_mesa.juego_activo(p, g["id"]):
                    ops.append(Opcion(a["nombre"], lambda a=a: jugar(a), ayuda=a.get("ayuda", "")))
            else:
                ops.append(Opcion(a["nombre"],
                    lambda a=a: hacer(lambda: s.actividad(l, a["id"], permiso=accion_vigente), a.get("texto", "")),
                    ayuda=a.get("ayuda", "")))
        ops.append(Opcion(tr("Volver"), cerrar))
        return ops

    m = Menu(p.app, tr("Actividades y cuidados en {local}").format(local=l.nombre), opciones)
    p.app.abrir(m)
    return m
