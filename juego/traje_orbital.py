"""El traje recuperado en Aurora y sus implantes físicos pertenecen al cuerpo que los equipa."""
from . import ciclo_vida as C, equipo_especial, espiritu_estado as E, estado_infancia
from . import poderes_orbita as PO, posesion_estado, recursos_infinitos as RI
from .i18n import tr
from .menus import Menu, Opcion


BLINDAJE = 3
IMPLANTES = tuple(k for k, (via, _) in PO.EFECTOS.items() if via == "bionica")


def _aurora(p):
    """La repatriación es el hito de hogar_aurora.liberada. Aterrizar no lo concede."""
    n = getattr(getattr(p.j, "comunidad", None), "nucleo", None)
    a = n.get("alianza_alienigena") if isinstance(n, dict) else None
    d = a.get("aurora") if isinstance(a, dict) else None
    if not isinstance(d, dict) or d.get("repatriacion") is not True:
        return None
    if (p.cfg["hogar_aurora"] and p.cfg["epoca_orbita"] and E.local(p) and not p.transicion
            and not estado_infancia.en_curso(p) and not E.en_espiritu(p) and not posesion_estado.activa(p)
            and p.j.salud > 0 and C.adulto(p) and not C.cuerpo(p).get("pendiente")
            and not (p.mision and p.mision.get("def", {}).get("solo_punos"))):
        return d


def _registro(cuerpo):
    """Las consultas no añaden campos a partidas anteriores ni tocan el equipo de la expedición."""
    r = cuerpo.get("traje_orbital")
    if not isinstance(r, dict) or r.get("v") != 1:
        r = {}
    def lista(k):
        return [i for i in IMPLANTES if i in r[k]] if isinstance(r.get(k), list) else []
    return dict(v=1, puesto=r.get("puesto") is True, instalados=lista("instalados"), apagados=lista("apagados"))


def _instalados(p, d, r):
    propios = set(r["instalados"])
    for viaje in (d, E.datos(p).get("meridiano")):
        if isinstance(viaje, dict):
            propios.update(PO._equipo(viaje)["aprendidos"])
    return propios.intersection(IMPLANTES)


def _bono(p, k, base=0):
    d = _aurora(p)
    if d is None:
        return 0
    r = _registro(C.cuerpo(p))
    if not r["puesto"]:
        return 0
    if k in r["apagados"] or k not in _instalados(p, d, r):
        return base
    a = PO._ficha(p, k)
    return base + (a["fuerza"] if a else 0)


def absorber(p, dano):
    """La coraza y el traje detienen impactos antes de gastar las cargas psiónicas."""
    return max(0, dano - _bono(p, "coraza", BLINDAJE))


def _porcentaje(fuerza):
    return min(100, 20 * fuerza)


def paso(p):
    j = p.j
    if j.veh or j.agachado or j.tumbado or p.nadando:
        return 1.
    return 1. + _porcentaje(_bono(p, "tobillos")) / 100.


def punos(p, base):
    fuerza = _bono(p, "brazo")
    return dict(base, dano=base["dano"] + fuerza) if fuerza else base


def _ayuda():
    return tr("El traje absorbe {n} de daño por golpe. Los implantes solo funcionan con el traje puesto.").format(n=BLINDAJE)


def _efecto(a):
    if a["id"] == "tobillos":
        return tr("Andas y corres un {n}% más rápido.").format(n=_porcentaje(a["fuerza"]))
    if a["id"] == "brazo":
        return tr("Daño adicional con los puños, {n}.").format(n=a["fuerza"])
    return PO._ayuda(a)


def opcion(p, *, contexto=None):
    d = _aurora(p)
    if d is None:
        return []
    app, actor, cuerpo = p.app, p.j, C.cuerpo(p)
    sala = getattr(p, "_combate_interior", None)
    origen = menu = None
    titulo = tr("Biónica y traje de potencia")

    def vigente():
        return (p.j is actor and _aurora(p) is d and C.cuerpo(p) is cuerpo
                and not p.rendido and not equipo_especial.incapacitado(p, actor)
                and getattr(p, "_combate_interior", None) is sala and (contexto is None or contexto()))

    def guardar(r, texto, sonido="menu_ajuste"):
        cuerpo["traje_orbital"] = r
        menu.refrescar(False)
        p.son(sonido, cat="interfaz")
        app.decir(texto, True)

    def valida(fila, r):
        return (app.pila[-2:] == [origen, menu] and fila in menu.opciones and entrada in origen.opciones
                and vigente() and _registro(cuerpo) == r)

    def traje(r):
        def cambiar():
            if valida(fila, r):
                r["puesto"] = not r["puesto"]
                if r["puesto"]:
                    texto = tr("Control de Misión. Traje de potencia equipado. El traje absorbe {n} de daño por golpe. "
                               "Conservas tus armas. Aquí puedes activar los implantes o quitarte el traje.").format(n=BLINDAJE)
                    for k in IMPLANTES:
                        if k in _instalados(p, d, r) and k not in r["apagados"] and (a := PO._ficha(p, k)):
                            texto += " " + _efecto(a)
                else:
                    texto = tr("Control de Misión. Traje retirado e implantes en espera. Al equiparlo recuperarás la misma configuración.")
                guardar(r, texto)
        nombre = tr("Quitarte el traje de potencia") if r["puesto"] else tr("Ponerte el traje de potencia")
        fila = Opcion(nombre, cambiar, ayuda=_ayuda())
        return fila

    def implante(r, a, propio):
        k, nombre = a["id"], a["nombre"]
        apagado = k in r["apagados"]
        coste = 0 if RI.piezas(p) else a["aprendizaje"]

        def cambiar():
            if (not valida(fila, r) or PO._ficha(p, k) != a or propio != (k in _instalados(p, d, r))):
                return
            if not propio:
                if coste != (0 if RI.piezas(p) else a["aprendizaje"]):
                    return
                if not RI.gastar(p, piezas=a["aprendizaje"]):
                    return app.decir(tr("Te faltan piezas de vehículo para instalar este implante."), True)
                r["instalados"].append(k)
                if apagado:
                    r["apagados"].remove(k)
                return guardar(r, tr("Implante instalado, {nombre}.").format(nombre=nombre), "taller_listo")
            if apagado:
                r["apagados"].remove(k)
            else:
                r["apagados"].append(k)
            texto = tr("Implante activo, {nombre}.") if apagado else tr("Implante desactivado, {nombre}.")
            guardar(r, texto.format(nombre=nombre))

        if not propio:
            texto = tr("Instalar {nombre}. Piezas, {n}.").format(nombre=nombre, n=coste)
        else:
            texto = (tr("Activar implante, {nombre}") if apagado else tr("Desactivar implante, {nombre}")).format(nombre=nombre)
        fila = Opcion(texto, cambiar, ayuda=_efecto(a) + " " + _ayuda())
        return fila

    def filas():
        if vigente():
            r = _registro(cuerpo)
            yield traje(r)
            instalados = _instalados(p, d, r)
            for k in IMPLANTES:
                if a := PO._ficha(p, k):
                    yield implante(r, a, k in instalados)

    def abrir():
        nonlocal origen, menu
        if vigente() and app.pila and entrada in getattr(app.pila[-1], "opciones", ()):
            origen = app.pila[-1]
            menu = Menu(app, titulo, filas, intro=_ayuda())
            app.abrir(menu)

    entrada = Opcion(titulo, abrir, ayuda=_ayuda())
    return [entrada] if vigente() else []
