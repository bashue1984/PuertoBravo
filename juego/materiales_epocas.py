"""Las acciones de una página del tomo afectan a su población, nunca a la calle de origen."""
from . import materiales_inventario as MI, productos_limpieza as PL, fenomenos_locales as FL
from . import ecologia_local, estado_redes as ER, entorno_activo, conservacion_urbana as CU
from . import grafiti, infancia_pertenencias, maquinas_limpieza, pacifismo, infraestructura_epocas
from .i18n import tr
from .menus import Menu, Opcion


def opciones(p, anio, vigente):
    if not MI._permitido(p):
        return []
    app, j, mundo = p.app, p.j, p.mundo

    def disponible():
        return (app.partida is p and p.j is j and p.mundo is mundo and vigente()
                and ER.disponible(p) and MI._permitido(p))

    def abrir():
        if not disponible():
            return
        origen = app.pila[-1]
        e = ecologia_local.Paraje(p, anio)

        def aqui():
            return disponible() and origen in app.pila and menu in app.pila

        def activa():
            return aqui() and app.pila[-1] is menu

        def permitido():
            return (not pacifismo.activo(p) and entorno_activo.fenomenos(p)
                    and CU.opcion(p, "incendios_campo") and CU.opcion(p, "danos_urbanos")
                    and CU.opcion(p, "emergencias_edificios") and CU.mantenimiento(p)
                    and not infraestructura_epocas.protegida(p, anio)
                    and not FL._vigente(e) and FL._estado(e).get("inicio") != FL._reloj(e))

        def resolver(marcas):
            lista = MI.inventario(p)
            if not aqui() or not permitido() or not marcas or not marcas.issubset(lista) or infancia_pertenencias.bloquear(p):
                return False
            fuerza = 3 if len(marcas) > 1 else 2
            texto = FL.evento(e, "matorral", intensidad=fuerza)
            if not texto:
                return False
            for k in marcas:
                lista[k][1][k] -= 1
            e.d["ultimo_incendio_provocado"] = {"turno": FL._reloj(e), "intensidad": fuerza}
            e._cubierta(-4 * fuerza)
            if anio >= -300000:
                texto += " " + e._infraccion("incendio")
            p.decir(texto, True)
            return True

        def materiales():
            if activa() and permitido():
                MI.abrir(p, permiso=permitido, resolver=resolver)

        def pintar():
            if not activa() or "envase_aerosol" not in maquinas_limpieza.productos(p):
                return
            if not PL.gastar(p, "aerosol", "arma"):
                return
            if not PL._usos(p, "aerosol") and j.arma == "envase_aerosol":
                j.arma = "punos"
            e.d["grafiti"] = grafiti._marca(e.d.get("grafiti")) % 4 + 1
            mensaje = marca()
            if anio >= -300000:
                mensaje += " " + e._infraccion("grafiti")
            p.son("salpicon", cat="interfaz")
            menu.refrescar(False)
            p.decir(mensaje, True)

        def marca():
            return tr("Grafiti en el punto de llegada, {dibujo}.").format(dibujo=grafiti._dibujo(e.d["grafiti"]))

        def filas():
            yield Opcion(tr("Equipo de viaje, año {anio}").format(anio=anio), ayuda=ayuda)
            if grafiti._marca(e.d.get("grafiti")):
                yield Opcion(marca(), ayuda=ayuda)
            if "envase_aerosol" in maquinas_limpieza.productos(p):
                yield Opcion(tr("Pintar el punto de llegada, {n} usos").format(n=PL._usos(p, "aerosol")), pintar,
                             ayuda=tr("Deja una marca en este mapa. Los vecinos pueden perder confianza en ti."))
            yield from MI.opciones_mercader(p, lambda: menu, activa)
            yield from MI.opciones_sustancias(p, lambda: menu, solo_venta=True)
            if MI.inventario(p) and not pacifismo.activo(p):
                if permitido():
                    yield Opcion(tr("Materiales inflamables"), materiales, ayuda=ayuda)
                else:
                    yield Opcion(tr("Fuego no disponible en este turno."), ayuda=tr(
                        "Comprueba la alerta local, la protección del mapa y las opciones de incendios y emergencias."))

        menu = Menu(app, titulo, filas)
        app.abrir(menu)

    titulo = tr("Objetos del viajero")
    ayuda = tr("El comerciante y el equipo usan tu inventario. Las marcas y los daños se quedan en esta época.")
    return [Opcion(titulo, abrir, ayuda=ayuda)]
