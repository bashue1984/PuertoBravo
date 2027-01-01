"""Desde el baño puedes preguntar por una visita o concertar una cita, sin mover a nadie."""
from . import servicios_calle, listin_nucleo, amistades
from . import contactos_vivos as CV, encuentros, familia_cuidados, familia_origen, identidad_prision
from .i18n import tr
from .menus import Menu, Opcion
from .partida_local import local


def _social(p, pid):
    if (pid not in p.j.relaciones or pid in p.j.ocultos_social
            or not (p.vida_sentimental() or p.modo_adulto())
            or not CV.social(p, pid) or not encuentros.sale_en_vida_social(p, pid)):
        return None
    pers = p.persona_social(pid)
    if not pers or encuentros.retenida(p, pers) or p.sis.agresion_social.le_teme(pid):
        return None
    return pers


def _numero(p, k):
    pid = k.get("social_id")
    return not pid or (pid not in p.j.ocultos_social and pid not in p.j.relaciones
                       and not p.sis.agresion_social.le_teme(pid)
                       and p.fp_retenido("pareja", pid) is None)


def _agenda(p):
    """Una ficha por identidad, incluso si la calle y Vida social guardan el mismo número."""
    vistos = set()
    for pid in p.j.relaciones:
        pers = _social(p, pid)
        if pers:
            social = (p.j.ciclo_vida or {}).get("sociales", {}).get("social:" + pid, {})
            if social.get("cuerpo", {}).get("id"):
                vistos.add(("vida_id", social["cuerpo"]["id"]))
            yield pers["nombre"], pid, None
    for k in reversed(CV.conocidos(p)):
        if not _numero(p, k):
            continue
        claves = {(campo, k[campo]) for campo in ("familia_id", "doble_id", "social_id", "vida_id", "apuro_id")
                  if k.get(campo)}
        if not claves:
            claves.add(("calle", k.get("nombre"), k.get("oficio"), k.get("mapa")))
        if vistos.isdisjoint(claves) and k.get("nombre"):
            vistos.update(claves)
            yield k["nombre"], None, k


def _llamar(p, pers):
    """La rama telefónica de Vida social, incluso si la persona está cerca."""
    pid, nombre = pers["id"], pers["nombre"]
    r = p.relacion(pid)
    if not (encuentros.en_persona_activo(p) or encuentros.juntos(p, pers) or encuentros.misma_localidad(p, pers)):
        sitio = encuentros.base(p, pers)
        return p.app.decir(tr("{nombre} está en {v}. Para quedar tenéis que estar en la misma localidad.").format(
            nombre=nombre, v=p.nombre_lugar(sitio) if sitio else tr("otra localidad")), True)
    if p._hecho_hoy(r, "charla"):
        return p.app.decir(tr("Ya habéis hablado hoy. {nombre} tiene cosas que hacer.").format(nombre=nombre), True)
    p.son("movil", cat="interfaz", vol=0.6)
    if p.hielo_ex(r):
        return p.app.decir(p.frase_hielo("llamada", pers), True)
    p.sumar_afinidad(pid, encuentros.AJ.entero("llamada_afinidad"))
    p.cambiar_animo(1)
    p.app.decir(tr("Llamas a {nombre}. {choice} Ahora {afinidad_txt}.").format(
        nombre=nombre, choice=tr("Habláis un rato de nada en particular."), afinidad_txt=p.afinidad_txt(r)), True)


def _puede_quedar(p, pers, k):
    if identidad_prision.actividad(p) is not None:
        return False
    if k is None:
        r = p.j.relaciones[pers["id"]]
        return not r.get("sep") and not p.hielo_ex(r) and encuentros.base(p, pers) is not None
    return (not k.get("familia_id") and not k.get("doble_id")
            and isinstance(k.get("edad"), (int, float)) and k["edad"] >= 18)


def opciones(p, vigente):
    if not local(p) or not familia_cuidados.jugador_adulto(p):
        return []
    app, j, mundo, veh = p.app, p.j, p.mundo, p.j.veh
    escena, preso = getattr(p, "_combate_interior", None), identidad_prision.actividad(p)
    cuerpo = (j.ciclo_vida or {}).get("jugador")
    titulo = tr("Contactos telefónicos")

    def actual():
        if (app.partida is not p or p.j is not j or p.mundo is not mundo or j.veh is not veh
                or not local(p) or p.transicion or j.salud <= 0 or not familia_cuidados.jugador_adulto(p)
                or cuerpo is not None and (j.ciclo_vida or {}).get("jugador") is not cuerpo
                or identidad_prision.actividad(p) is not preso or getattr(p, "_combate_interior", None) is not escena
                or escena is not None and (escena.terminada or escena not in app.pila or not escena.control_valido())):
            return False
        if p.sis.movil.sin_bateria():
            p.decir(p.sis.movil.sin_bateria_txt(), True)
            return False
        return True

    def abrir():
        if not vigente() or not actual():
            return
        padre = app.pila[-1]
        familia_origen.preparar(p)

        def ficha(nombre, pid, k):
            sitio = servicios_calle.instalacion(p)

            def persona():
                if k is None:
                    return _social(p, pid)
                return k if CV.vigente(p, k) and _numero(p, k) else None

            def preguntar():
                if app.pila[-3:] != [padre, agenda, detalle] or not actual() or persona() is not pers:
                    return
                ahora = servicios_calle.instalacion(p)
                if not ahora or ahora[2] is not sitio[2]:
                    return
                if not p.sis.movil.cobertura():
                    return p.decir(tr("Aquí no hay cobertura."), True)
                presente = ((p.acompanante and p.acompanante.get("pid") == pid)
                            or encuentros.en_el_lugar(p, pers, sitio[2]))
                frase = (tr("{n} contesta. «Sí, estoy en {lugar}».") if presente else
                         tr("{n} contesta. «Ahora no estoy en {lugar}. Podemos quedar para otro momento»."))
                p.son("movil", cat="interfaz", vol=.6)
                p.decir(frase.format(n=nombre, lugar=sitio[2].nombre), True)

            def hacer(cita=False):
                if app.pila[-3:] != [padre, agenda, detalle] or not actual():
                    return
                pers = persona()
                if pers is None:
                    return
                if cita:
                    if _puede_quedar(p, pers, k):
                        if k is None:
                            encuentros.menu_quedar(p, pers)
                        else:
                            encuentros.menu_quedar_conocido(p, k)
                else:
                    miembro = amistades.miembro_nucleo(p, pid) if k is None else CV.del_nucleo(p, k)
                    if CV.disponible_nucleo(p, miembro) and not (k and k.get("familia_id")):
                        listin_nucleo.accion(p, miembro, lambda: detalle)()
                    elif k is None:
                        _llamar(p, pers)
                    else:
                        app.decir(p.llamar_conocido(k), True)

            if app.pila[-2:] != [padre, agenda] or not actual():
                return
            pers = persona()
            if pers is None:
                return
            ops = [Opcion(tr("Llamarle por teléfono"), hacer,
                          ayuda=tr("En persona, charlar os acerca más que una llamada. Una vez al día."))]
            if k is None and sitio and sitio[0] == "local" and preso is None:
                ops.append(Opcion(tr("Preguntar si está aquí"), preguntar))
            if _puede_quedar(p, pers, k):
                ops.append(Opcion(tr("Quedar en un sitio a una hora"), lambda: hacer(True),
                                  ayuda=tr("Elige una hora y un lugar para veros después.")))
            detalle = Menu(app, nombre, ops)
            app.abrir(detalle)

        def filas():
            ops, vistos = [], set()
            for n, pid, k in _agenda(p):
                miembro = amistades.miembro_nucleo(p, pid) if k is None else CV.del_nucleo(p, k)
                if CV.disponible_nucleo(p, miembro):
                    if miembro["id"] in vistos:
                        continue
                    vistos.add(miembro["id"])
                    if pid and p.sis.amistades.es_conyuge(pid):
                        n = listin_nucleo.etiqueta(p, miembro)
                ops.append(Opcion(n, lambda n=n, pid=pid, k=k: ficha(n, pid, k),
                                  ayuda=tr("Abre las opciones de este contacto.")))
            for miembro, _ in CV.agenda(p):
                if miembro and miembro["id"] not in vistos:
                    llamar = listin_nucleo.accion(p, miembro, lambda: agenda)
                    ops.append(Opcion(listin_nucleo.etiqueta(p, miembro), lambda f=llamar: actual() and f(),
                                      ayuda=tr("Llamarle por teléfono")))
            return ops or [Opcion(tr("No hay contactos disponibles."), ayuda=tr("Volver"), accion=lambda: app.cerrar(agenda))]

        agenda = Menu(app, titulo, filas)
        app.abrir(agenda)

    return [Opcion(titulo, abrir, ayuda=tr("Llama por teléfono o queda para más tarde. En prisión solo puedes llamar."))]
