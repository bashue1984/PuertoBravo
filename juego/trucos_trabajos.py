"""Controles de trabajo en vuelo y continuación optativa tras una entrega real."""
from .i18n import tr
from . import saneamiento


def local(p):
    return (not p.en_servidor and not p.online_activo() and not p.es_anfitrion()
            and getattr(p.app, "enlace", None) is None)


def activo(p):
    return local(p) and p.truco("misiones_continuas")


def marcar(p):
    """El mismo servicio conserva su menú aunque después se quite el vuelo."""
    if local(p) and p.trabajo:
        p.trabajo["tr_menu_j"] = True


def cancelar(p):
    p._tr_siguiente_trabajo = None


def completado(p, tipo, contexto):
    """Solo lo llama el cierre exitoso; nunca cobra ni entrega por su cuenta."""
    if not activo(p) or p.j.salud <= 0:
        return False
    p._tr_siguiente_trabajo = {"tipo": tipo, "contexto": dict(contexto), "mapa": p.mundo.id,
                              "esperar": True}
    return True


def paso(p):
    pendiente = getattr(p, "_tr_siguiente_trabajo", None)
    if pendiente is None:
        return
    ferroviario = getattr(p, "_tr_ferro_cabina", None)
    if (not activo(p) or p.j.salud <= 0 or (p.j.estrellas and not p.truco("trabajar_buscado")) or p.mision or p.trabajo
            or p.vuelo_trabajo or p.guerra or p.secuestro or getattr(p, "reto", None)
            or (ferroviario is not None and not ferroviario.hecho) or p.mundo.id != pendiente["mapa"]):
        cancelar(p)
        return
    # Un menú de llegada o la travesía aún pueden estar cerrándose. No se aceptan encargos desde ellos.
    if p.transicion or not p.app.pila or p.app.pila[-1] is not p:
        return
    if pendiente.pop("esperar", False):
        return
    cancelar(p)                                                 # consumir antes del único intento, incluso si falla
    c, tipo = pendiente["contexto"], pendiente["tipo"]
    if "veh" in c and (p.j.veh is not c["veh"] or (c["veh"] is not None and (c["veh"].muerto or c["veh"].ardiendo >= 0))):
        return
    if not _siguiente(p, tipo, c):
        p.decir(tr("No hay otro encargo compatible aquí. La continuación queda en pausa; usa J para elegir trabajo."), True)


def _siguiente(p, tipo, c):
    if tipo == "ferroviario":
        from . import trucos_ferrocarril
        return trucos_ferrocarril.siguiente(p, c)
    elif tipo == "vuelo":
        campo = p.lug(c.get("campo"))
        if campo is None or campo.mapa != p.mundo.id or p._dist(campo) > 100 or p.piloto_motivo(campo):
            return
        oferta = next((o for o in p.piloto_ofertas(campo)
                       if p.atracadas.get(f"vuelo:{campo.id}:{o['n']}") != p.dia), None)
        if oferta is not None:
            return p.piloto_aceptar(campo, oferta)
    elif tipo == "pizza":
        p.empezar_pizzas()
        marcar(p)
        return p.trabajo is not None
    elif tipo == "limpieza":
        z = p.limpieza_zona_id(c["zona"])
        if z is not None and p._limpieza_sitio_aqui(z) is not None and p.cfg["limpieza_agua"]:
            p.empezar_limpieza(z, c["pagado"], l=p.lug(c.get("lugar")), n=c.get("cuantas"))
            marcar(p)
            return p.trabajo is not None
    elif tipo == "carrera":
        import math
        from . import mundo as M
        carrera = next((q for q in p.datos["carreras"] if q["id"] == c["id"]), None)
        if carrera is None or carrera.get("mapa", "puerto_bravo") != p.mundo.id or p.j.veh is None or getattr(p, "reto", None):
            return False
        x, y = carrera["puntos"][0]
        if not carrera.get("xy"):
            x, y = x * M.B, y * M.B
        px, py = p.pos()
        if math.hypot(px - x, py - y) > 25:
            return False                                       # no traslado a la salida ni premio sin recorrerla
        coste = int(carrera.get("inscripcion", 0) or 0)
        if carrera.get("tipo") == "aire":
            if not p.vuelo_real() or not p.j.veh.modelo.get("vuela") or p._campo_cerca(p.j.veh, radio=100) is None:
                return False
        if not p.pagar(coste):
            return False
        p.empezar_carrera(carrera)
        if p.trabajo and p.trabajo.get("def") is carrera:
            p.trabajo["tr_coste_practica"] = coste
            marcar(p)
            return True
    return False


def _continuar(p, trabajo, vuelo):
    if trabajo is not None:
        if p.trabajo is not trabajo:
            return
        l = trabajo.get("lugar")
        if hasattr(l, "x"):
            p.gps_a_lugar(l, auto=True, callar=True)
        elif trabajo.get("objetivo") is not None:
            o = trabajo["objetivo"]
            if not o.muerto:
                p.fijar_gps(o.x, o.y, o.nombre, sigue=o, auto=True, callar=True)
        p.decir(trabajo.get("texto", tr("El servicio sigue en curso.")), True)
    elif vuelo is not None and p.vuelo_trabajo is vuelo:
        p.decir(p.piloto_txt(), True)


def menu_j(p, pantalla=None):
    """True si J se ocupa de este contexto; False conserva la tecla original."""
    if not local(p):
        return False
    from . import trucos_ferrocarril
    if trucos_ferrocarril.menu_j(p):
        return True
    if pantalla is None and saneamiento.menu_j(p):
        return True
    v = p.j.veh
    trabajo, vuelo = p.trabajo, p.vuelo_trabajo
    aplica = (activo(p) or vuelo is not None or pantalla is not None
              or bool(v and v.modelo.get("vuela")) or bool(trabajo and trabajo.get("tr_menu_j")))
    if not aplica:
        return False
    if trabajo:
        marcar(p)
    from .menus import Menu, Opcion
    app = p.app
    ops = []

    def cerrar():
        app.cerrar(m)

    def vigente():
        return local(p) and p.j.salud > 0 and p.j.veh is v and p.trabajo is trabajo and p.vuelo_trabajo is vuelo

    def continuar():
        cerrar()
        if vigente():
            _continuar(p, trabajo, vuelo)

    def terminar():
        cerrar()
        if not vigente():
            return
        cancelar(p)
        if vuelo is not None:
            p.piloto_dejar()
        elif p.de_servicio():
            p.terminar_turno()
        elif trabajo is not None:
            p.terminar_trabajo(tr("Fin del servicio."))

    def empezar():
        cerrar()
        if vigente() and v is not None and not v.muerto:
            p.alternar_trabajo()
            marcar(p)

    if trabajo is not None or vuelo is not None:
        texto = p.piloto_txt() if vuelo else trabajo.get("texto", tr("Servicio en curso"))
        ops.extend((Opcion(tr("Continuar el servicio"), continuar, ayuda=texto),
                    Opcion(tr("Terminar el servicio"), terminar,
                           ayuda=tr("Dejas el encargo sin cobrar lo pendiente. No se inicia otro automáticamente."))))
    elif v is not None and v.modelo.get("trabajo"):
        ops.append(Opcion(tr("Empezar el trabajo de este vehículo"), empezar,
                          ayuda=tr("Mantiene las recogidas, entregas y condiciones normales del oficio.")))
    elif v is not None and v.modelo.get("vuela"):
        campo = p._campo_cerca(v, radio=100)
        if campo is not None and pantalla is None:
            def ofertas():
                cerrar()
                if vigente() and p._dist(campo) <= 100:
                    from .vuelo_pantalla import menu_piloto
                    menu_piloto(p, campo)
            ops.append(Opcion(tr("Consultar vuelos comerciales de este campo"), ofertas,
                              ayuda=tr("Abre las ofertas reales del campo cercano. Cada vuelo conserva sus requisitos, destinos y pago normal.")))
        else:
            ops.append(Opcion(tr("Acércate a un aeropuerto, aeródromo o helipuerto para aceptar un vuelo comercial."),
                              ayuda=tr("Lleva este vehículo a un campo compatible para consultar sus vuelos. Esta información no inicia ni completa un servicio.")))
    else:
        ops.append(Opcion(tr("Este vehículo no tiene un trabajo propio."),
                          ayuda=tr("Este modelo no ofrece un oficio propio. Puedes seguir conduciéndolo o elegir otro vehículo que tenga trabajo.")))
    m = Menu(app, tr("Trabajo del vehículo"), ops)
    app.abrir(m)
    return True
