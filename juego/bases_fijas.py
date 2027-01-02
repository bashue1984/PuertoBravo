"""La dirección de la base y el estado del inmueble no dependen del dueño."""
from . import conservacion_urbana as CU, estado_redes, modo_banda
from .i18n import tr
from .menus import Menu, Opcion


def historia(mapa, lid):
    if sum(map(ord, mapa + ":" + lid)) % 2:
        return tr("La construyó una banda de la antigüedad.")
    return tr("La construyó el ejército hace mucho tiempo.")


def direcciones(s, mapa, prefijo):
    """Incluye las antiguas sedes propias y los inmuebles de bandas ya desaparecidas."""
    inicio = s._clave(mapa, "")
    for k in s.j.sedes.xy:
        if k.startswith(inicio + prefijo):
            yield k[len(inicio):]


def desocupar(s, x, puerta, *, libre=True):
    """Cambia la matrícula de la puerta. Los desperfectos pertenecen a la parcela."""
    p, st, mid = s.p, s.j.sedes, x["mapa"]
    xy = st.xy.get(puerta)
    if not xy:
        return None
    ident = x.get("base_rival")
    if not ident:
        # No reciclar el uid de la banda como id del inmueble tras mudanzas sucesivas.
        n = len(st.parcelas) + 1
        while s._clave(mid, "base_rival_solar_" + str(n)) in st.xy:
            n += 1
        ident = "base_rival_solar_" + str(n)
    k = s._clave(mid, ident)
    st.xy[k] = list(xy)
    registro = st.parcelas.setdefault(k, {})
    mapa = p.mapas.get(mid)
    barrio = mapa.barrio(*xy) if mapa else None
    registro.update(cedida=libre, ejercito=False, anterior=p.banda_de_barrio(barrio) if barrio else None)
    for clave, zona in estado_redes.cuenta(p).get("zonas", {}).items():
        if clave.partition(":")[2] == mid:
            for campo in ("estado", "causas"):
                fila = zona.get("conservacion", {}).get(campo, {})
                if puerta in fila:
                    fila[ident] = fila.pop(puerta)
    return ident


def titular(s, mapa, lid, barrio):
    """La cesión militar y el abandono explícito sobreviven al reparto del barrio."""
    registro = s.j.sedes.parcelas.get(s._clave(mapa, lid), {})
    if registro.get("ejercito"):
        return None, True
    if barrio["id"] in s.j.territorios:
        return None, False
    b = s.p.banda_de_barrio(barrio) if hasattr(s.p, "banda_de_barrio") else barrio.get("banda")
    if registro.get("cedida") and registro.get("anterior") == b:
        return None, False
    return b, False


def precio(p, l):
    if not CU.activo(p):
        return 0
    return max(0, 100 - CU.salud(p, CU.edif(l.id))) * CU.regla(p, "tarifa", 2)


def presupuesto(p, l, coste):
    if not coste:
        return ""
    return " ".join((tr("Estado del edificio: {n} por ciento. El nuevo propietario debe reparar todos los daños.").format(
        n=CU.salud(p, CU.edif(l.id))), tr("Reparar y reclamar por {e} euros").format(e=coste)))


def reparar(p, l, coste):
    if precio(p, l) != coste:
        p.decir(tr("Los daños han cambiado. Vuelve a consultar el presupuesto."), True)
        return False
    if coste:
        if not p.pagar_sin_fiar(coste):
            p.decir(tr("No tienes dinero para las reparaciones."), True)
            return False
        CU.reparar(p, CU.edif(l.id))
    return True


def obras(s):
    """Una jornada de obra a cargo del ocupante, sin tocar el dinero del jugador."""
    p = s.p
    if not CU.activo(p):
        return
    for lid, (mapa, datos, _) in s._rivales(p.mundo).items():
        l = p.mundo.lugares.get(lid)
        if not l or not (datos.get("banda") or datos.get("ejercito")) or s._clave(mapa, lid) in s._pendientes():
            continue
        coste = precio(p, l)
        if coste and CU.reparar(p, CU.edif(lid)):
            r = s.j.sedes.parcelas.setdefault(s._clave(mapa, lid), {})
            r["obras"] = r.get("obras", 0) + coste
            r["reparo"] = datos.get("banda") or "ejercito"
            if s._aqui(l, ocupacion=True):
                p.decir(tr("La banda se hace cargo de las reparaciones.") if datos.get("banda") else
                        tr("La guarnición se hace cargo de las reparaciones."))


def ceder(s, l, anterior, vigente):
    p = s.p
    if estado_redes.era(p) < 1900:
        return []
    def aceptar():
        if not vigente():
            return p.decir(tr("Esta base ya no está disponible."), True)
        r = s.j.sedes.parcelas.setdefault(s._clave(l.mapa, l.id), {})
        r.update(ejercito=True, cedida=False)
        p.app.cerrar(anterior())
        s.colocar(forzar=True)
        p.decir(tr("La guarnición se hace cargo de las reparaciones."), True)
    return [Opcion(tr("Ceder la base al ejército actual"), aceptar,
                   ayuda=tr("La guarnición se hace cargo de las reparaciones."))]


def dejar(s, x, l, padre):
    p = s.p
    if x.get("lugar") or l.id not in s.j.sedes.xy:
        return []

    def confirmar():
        if not disponible(padre()):
            return
        def si():
            if not disponible(menu) or len(p.app.pila) < 2 or p.app.pila[-2] is not padre():
                return
            ident = desocupar(s, x, l.id)
            if not ident:
                return
            s.j.sedes.xy.pop(l.id, None)
            if s.j.sedes.asalto.get("uid") == x["uid"]:
                s.j.sedes.asalto = {}
            s.lista().remove(x)
            if not x.get("nucleo_leal"):
                otras = [a for a in s.lista() if not a.get("nucleo_leal") and not a.get("lugar")]
                p.bp()["sede"] = max(otras, key=lambda a: s.def_tipo(a["tipo"]).get("plazas", 0))["tipo"] if otras else ""
            p.app.cerrar(menu)
            p.app.cerrar(padre())
            s.colocar(forzar=True)
            p.lugar_act = p.lugares.get(ident)
            p.decir(tr("Dejar la base sin dueño"), True)

        menu = Menu(p.app, tr("Dejar la base sin dueño"), [
            Opcion(tr("No"), lambda: p.app.cerrar(menu)), Opcion(tr("Sí"), si)])
        p.app.abrir(menu)

    def disponible(menu):
        return (p.app.partida is p and p.app.pila and p.app.pila[-1] is menu and s._aqui(l)
                and s.sede_de_lugar(l) is x and modo_banda.nucleo(p) == bool(x.get("nucleo_leal"))
                and not getattr(p, "golpe", None) and not p.transicion)

    if modo_banda.nucleo(p) != bool(x.get("nucleo_leal")):
        return []
    return [Opcion(tr("Dejar la base sin dueño"), confirmar, ayuda=tr("La base es permanente. Cambia de dueño, pero no de sitio."))]
