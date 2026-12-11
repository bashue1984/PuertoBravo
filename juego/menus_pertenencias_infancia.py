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
    if fila["custodia"]:
        t += ". " + tr("En poder de tu tutor")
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
    def entregar():
        if not _vigente(p, jugador, m) or not P.menor(p):
            return
        n = P.retener(p, fila["categoria"], fila["id"], fila["cantidad"], lugar=fila["lugar"])
        if n:
            p.decir(tr("Tu tutor guarda {cantidad}. Sigue siendo tuyo. Lo recuperarás al cumplir 18 años; si fallece antes, volverá a tu inventario, todavía bloqueado por edad cuando corresponda.").format(cantidad=n), True)
        p.app.cerrar(m)
        if _vigente(p, jugador, anterior):
            anterior.refrescar(False)
    ops = [Opcion(texto(p, fila),
                  ayuda=tr("La cantidad, munición y mejoras pertenecen al inventario real. Consultarlo no consume ni crea objetos."))]
    if P.menor(p) and not fila["custodia"] and not (fila["categoria"] == "armas" and fila["id"] == "punos"):
        ops.append(Opcion(tr("Entregar a tu tutor para que lo guarde"), entregar,
                          ayuda=tr("Pasa a la sección de custodia. No podrás usarlo, venderlo ni trasladarlo mientras lo tenga tu tutor. No es una venta ni una pérdida de propiedad.")))
    m = Menu(p.app, tr("Detalle de la pertenencia"), ops)
    p.app.abrir(m)


def _seccion(p, jugador, custodia, anterior):
    if not _vigente(p, jugador, anterior):
        return
    def opciones():
        if not _vigente(p, jugador):
            return [Opcion(tr("Esta partida ya no está activa"), ayuda=tr("Vuelve atrás. También sirve Escape."))]
        filas = [f for f in P.listado(p) if f["custodia"] == custodia]
        return [Opcion(texto(p, f), lambda f=f: _detalle(p, jugador, f, m),
                       ayuda=tr("Intro muestra los detalles. F1 explica el estado de esta pertenencia."))
                for f in filas] or [Opcion(tr("No hay pertenencias en esta sección"),
                                          ayuda=tr("Todo sigue siendo tuyo. Los objetos restringidos se anuncian como bloqueados hasta los 18 años."))]
    m = Menu(p.app, tr("En poder de tu tutor") if custodia else tr("Tus pertenencias"), opciones)
    p.app.abrir(m)


def abrir(p):
    jugador = p.j
    if not _vigente(p, jugador):
        return False
    if any(getattr(m, "_pertenencias_jugador", None) is jugador for m in p.app.pila):
        return True
    P.actualizar(p)
    m = Menu(p.app, tr("Tus pertenencias durante la infancia"),
             [Opcion(tr("Tus pertenencias"), lambda: _seccion(p, jugador, False, m),
                     ayuda=tr("Todo sigue siendo tuyo. Los objetos restringidos se anuncian como bloqueados hasta los 18 años.")),
              Opcion(tr("En poder de tu tutor"), lambda: _seccion(p, jugador, True, m),
                     ayuda=tr("Objetos que entregaste a tu tutor o que este retuvo expresamente. No aparecen también entre los objetos disponibles."))],
             intro=tr("Conservas lo que consigues. Los objetos para adultos se desbloquean al cumplir 18 años, aunque la historia todavía no haya llegado a la salida de prisión. Los cuidados y juegos supervisados se eligen en el menú familiar."))
    if not P.menor(p):
        m.intro = tr("Tus objetos ya están desbloqueados. La escena actual solo permite consultar el inventario; continúa la historia para usarlos.")
    m._pertenencias_jugador = jugador
    p.app.abrir(m)
    return True
