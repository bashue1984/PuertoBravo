"""Pasar género del mostrador de tu taller a la estantería de las piezas, y al revés.

Son dos almacenes distintos: del mostrador se vende a quien entra a comprar un recambio, y de la estantería salen las piezas
que montas tú o montan tus mecánicos. Lo que sobra en uno puede servir en el otro. El cambio va por lo que cuesta cada
cosa, sin ganar dinero con ello: una unidad de género cara da varias piezas baratas, y para una pieza cara hacen falta
varias unidades. Opción «Pasar género a piezas en tu taller» (genero_piezas). Se abre desde «Llevar el negocio» del taller.
"""
import math

from . import almacenes_locales, locales
from . import talleres as T
from .i18n import tr
from .menus import Menu, Opcion


def activo(p):
    return not p.en_servidor and bool(p.cfg["genero_piezas"])


def secciones(p, l):
    """[(identificador, nombre, lo que cuesta una unidad)] del mostrador de este taller."""
    e = locales.estado(p, l) or {}
    return [(s["id"], s["nombre"], max(0.01, locales.coste_unidad(arts, locales.pct_genero(p, l, s)))) for s, arts in locales.secciones_genero(p, l, e)]


def genero(p, l):
    return locales.estado_comprado(p, l)["genero"] if l.id in p.j.propiedades else (locales.estado(p, l) or {}).setdefault("genero", {})


def cambio(coste_genero, coste_pieza):
    """(unidades de género, piezas) de un cambio justo: nunca sale más valor del que entra."""
    if coste_genero >= coste_pieza:
        return 1, max(1, int(coste_genero // coste_pieza))
    return max(1, math.ceil(coste_pieza / coste_genero)), 1


def cambio_inverso(coste_genero, coste_pieza):
    """(piezas, unidades de género): al revés, con la misma regla."""
    if coste_pieza >= coste_genero:
        return 1, max(1, int(coste_pieza // coste_genero))
    return max(1, math.ceil(coste_genero / coste_pieza)), 1


def a_piezas(p, l, sid, pid):
    """Un cambio del mostrador a la estantería. Devuelve la frase, o vacío si no se ha podido (ya dicho)."""
    _, nombre, cu = next(x for x in secciones(p, l) if x[0] == sid)
    pz, g, piezas = T.pieza(pid), genero(p, l), p.tal_mio(l)["piezas"]
    dan, reciben = cambio(cu, pz["coste"])
    if int(g.get(sid, 0)) < dan:
        return _no(p, tr("No te llega el género de {sec}: hacen falta {n}.").format(sec=str(nombre).lower(), n=dan))
    if int(piezas.get(pid, 0)) + reciben > T.AJ.entero("piezas_tope"):
        return _no(p, tr("En la estantería no cabe más de eso."))
    g[sid] = int(g[sid]) - dan
    piezas[pid] = int(piezas.get(pid, 0)) + reciben
    p.son("carga_cajas", cat="interfaz", vol=0.4)
    return tr("Pasas {a} de {sec} a la estantería: {b} de {pieza}. Ahora tienes {n}.").format(a=dan, sec=str(nombre).lower(), b=reciben, pieza=pz["nombre"].lower(), n=piezas[pid])


def a_genero(p, l, pid, sid):
    """Un cambio de la estantería al mostrador."""
    _, nombre, cu = next(x for x in secciones(p, l) if x[0] == sid)
    pz, g, piezas = T.pieza(pid), genero(p, l), p.tal_mio(l)["piezas"]
    dan, reciben = cambio_inverso(cu, pz["coste"])
    if int(piezas.get(pid, 0)) < dan:
        return _no(p, tr("No te llegan las piezas: hacen falta {n}.").format(n=dan))
    if int(g.get(sid, 0)) + reciben > almacenes_locales.tope_seccion():
        return _no(p, tr("En el mostrador no cabe más de eso."))
    piezas[pid] = int(piezas[pid]) - dan
    g[sid] = int(g.get(sid, 0)) + reciben
    p.son("carga_cajas", cat="interfaz", vol=0.4)
    return tr("Pasas {a} de {pieza} al mostrador: {b} de {sec}. Ahora tienes {n}.").format(a=dan, sec=str(nombre).lower(), b=reciben, pieza=pz["nombre"].lower(), n=g[sid])


def _no(p, texto):
    p.app.son("error")
    p.app.decir(texto, True)
    return ""


def opciones_taller(p, l):
    """La entrada en «Llevar el negocio» de tu taller, si tiene mostrador."""
    if not activo(p) or not secciones(p, l):
        return []
    return [Opcion(tr("Pasar género del mostrador a piezas, o al revés"), lambda: menu(p, l),
                   ayuda=tr("Hay dos almacenes: del mostrador se vende a los clientes, y de la estantería salen las piezas de las reparaciones. Por eso van aparte. "
                            "Aquí pasas lo que te sobre de uno al otro, por lo que cuesta cada cosa."))]


def menu(p, l):
    app = p.app

    def lleva(titulo, ops):
        m2 = Menu(app, titulo, ops)
        app.abrir(m2)
        return m2

    def dice(f, *a):
        def g():
            t = f(p, l, *a)
            if t:
                app.decir(t, True)
                app.pila[-1].refrescar(False)
        return g

    def elegir_pieza(s):
        sid, nombre, cu = s

        def ops():
            out = []
            for pz in T.PIEZAS:
                if pz["coste"] > 0:
                    a, b = cambio(cu, pz["coste"])
                    out.append(Opcion(tr("{a} de {sec} por {b} de {pieza}. Tienes {n}").format(a=a, sec=str(nombre).lower(), b=b, pieza=pz["nombre"].lower(), n=int(p.tal_mio(l)["piezas"].get(pz["id"], 0))),
                                      dice(a_piezas, sid, pz["id"]), callado=True, ayuda=tr("Intro hace el cambio. Otra vez Intro, otro igual.")))
            return out
        lleva(lambda: tr("De {sec}, quedan {n}. ¿Qué piezas quieres?").format(sec=str(nombre).lower(), n=int(genero(p, l).get(sid, 0))), ops)

    def elegir_seccion(pz):
        def ops():
            out = []
            for sid, nombre, cu in secciones(p, l):
                a, b = cambio_inverso(cu, pz["coste"])
                out.append(Opcion(tr("{a} de {pieza} por {b} de {sec}. En el mostrador hay {n}").format(a=a, sec=str(nombre).lower(), b=b, pieza=pz["nombre"].lower(), n=int(genero(p, l).get(sid, 0))),
                                  dice(a_genero, pz["id"], sid), callado=True, ayuda=tr("Intro hace el cambio. Otra vez Intro, otro igual.")))
            return out
        lleva(lambda: tr("De {pieza}, quedan {n}. ¿A qué sección del mostrador?").format(pieza=pz["nombre"].lower(), n=int(p.tal_mio(l)["piezas"].get(pz["id"], 0))), ops)

    def raiz():
        out = [Opcion(tr("Del mostrador a la estantería: {sec}, quedan {n}").format(sec=str(s[1]).lower(), n=int(genero(p, l).get(s[0], 0))), lambda s=s: elegir_pieza(s),
                      ayuda=tr("Eliges qué piezas sacas de ese género.")) for s in secciones(p, l)]
        out += [Opcion(tr("De la estantería al mostrador: {pieza}, quedan {n}").format(pieza=pz["nombre"].lower(), n=int(p.tal_mio(l)["piezas"].get(pz["id"], 0))), lambda pz=pz: elegir_seccion(pz),
                       ayuda=tr("Eliges en qué sección del mostrador la pones a la venta.")) for pz in T.PIEZAS if pz["coste"] > 0 and int(p.tal_mio(l)["piezas"].get(pz["id"], 0)) > 0]
        return out
    return lleva(tr("Del mostrador a las piezas, o al revés"), raiz)


def opciones(si_no, lista_p, D):
    return [si_no("genero_piezas", tr("Pasar género a piezas en tu taller"),
                  tr("En Llevar el negocio de tu taller, una opción para pasar lo que sobra del mostrador a la estantería de las piezas, y al revés. "
                     "Con no, los dos almacenes van cada uno por su lado, como antes."), depende="vida_talleres")]
