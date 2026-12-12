"""Inventario narrado de la infancia; consulta las existencias nativas."""
from . import infancia_pertenencias as P
from .i18n import tr
from .estado_infancia import activa
from .menus import Menu, Opcion


def _vigente(p, jugador, menu=None):
    return (getattr(p.app, "partida", None) is p and p.j is jugador
            and (menu is None or bool(p.app.pila and p.app.pila[-1] is menu)))


def nombre(p, fila):
    categoria, ident = fila["categoria"], fila["id"]
    if categoria == "armas":
        return tr(getattr(p, "armas_d", {}).get(ident, {}).get("nombre", ident))
    if categoria == "mochila":
        from .mochila import CATALOGO
        return tr(CATALOGO.get(ident, {}).get("nombre", ident))
    if categoria == "equipo":
        return tr("Paracaídas") if ident == "paracaidas" else tr("Equipo de buceo")
    listas = [p.datos.get("objetos", []), p.datos.get("productos", []), p.datos.get("alimentos", []), p.datos.get("platos", [])]
    if categoria in ("sustancias", "intimos"):
        listas += list(p.datos.get("adultos", {}).values())
    for lista in listas:
        if isinstance(lista, list):
            dato = next((r for r in lista if isinstance(r, dict) and r.get("id") == ident), None)
            if dato and dato.get("nombre"):
                return tr(dato["nombre"])
    return ident


def texto(p, fila):
    t = tr("{nombre}: {cantidad}").format(nombre=nombre(p, fila), cantidad=fila["cantidad"])
    if fila["categoria"] == "armas" and fila["id"] != "punos":
        t += ". " + tr("Munición cargada: {cargador}. En reserva: {reserva}.").format(**fila)
    if fila["lugar"]:
        lugar = getattr(p, "lugares", {}).get(fila["lugar"])
        t += ". " + tr("Guardado en {lugar}").format(lugar=p.nombre_lugar(lugar) if lugar else fila["lugar"])
    if fila["bloqueado"]:
        t += ". " + tr("Bloqueado hasta los 18 años")
    return t


def desviar(p):
    if not activa(p) and not P.menor(p):
        return False
    abrir(p)
    return True


def _detalle(p, jugador, fila, anterior):
    if not _vigente(p, jugador, anterior):
        return
    ops = [Opcion(texto(p, fila),
                  ayuda=tr("La cantidad, munición y mejoras pertenecen al inventario real. Consultarlo no consume ni crea objetos."))]
    m = Menu(p.app, tr("Detalle de la pertenencia"), ops)
    p.app.abrir(m)


def _seccion(p, jugador, anterior):
    if not _vigente(p, jugador, anterior):
        return
    def opciones():
        if not _vigente(p, jugador):
            return [Opcion(tr("Esta partida ya no está activa"), ayuda=tr("Vuelve atrás. También sirve Escape."))]
        filas = P.listado(p)
        return [Opcion(texto(p, f), lambda f=f: _detalle(p, jugador, f, m),
                       ayuda=tr("Intro muestra los detalles. F1 explica el estado de esta pertenencia."))
                for f in filas] or [Opcion(tr("No hay pertenencias en esta sección"),
                                          ayuda=tr("Todo sigue siendo tuyo. Los objetos restringidos se anuncian como bloqueados hasta los 18 años."))]
    m = Menu(p.app, tr("Tus pertenencias"), opciones)
    p.app.abrir(m)


def abrir(p):
    jugador = p.j
    if not _vigente(p, jugador):
        return False
    if any(getattr(m, "_pertenencias_jugador", None) is jugador for m in p.app.pila):
        return True
    P.actualizar(p)
    m = Menu(p.app, tr("Tus pertenencias durante la infancia"),
             [Opcion(tr("Tus pertenencias"), lambda: _seccion(p, jugador, m),
                     ayuda=tr("Todo sigue siendo tuyo. Los objetos restringidos se anuncian como bloqueados hasta los 18 años."))],
             intro=tr("Conservas lo que consigues. Los objetos para adultos se desbloquean al cumplir 18 años, aunque la historia todavía no haya llegado a la salida de prisión. Los cuidados y juegos supervisados se eligen en el menú familiar."))
    if not P.menor(p):
        m.intro = tr("Tus objetos ya están desbloqueados. La escena actual solo permite consultar el inventario; continúa la historia para usarlos.")
    m._pertenencias_jugador = jugador
    p.app.abrir(m)
    return True
