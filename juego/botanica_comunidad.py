"""Diario de la granja. Los hallazgos son hitos del juego, sin extraer ni fabricar objetos."""
from .i18n import tr
from .menus import Menu, Opcion
from . import comida_lotes as L


def disponible(p):
    return (p.sis.comida_peligrosa.permitido()
            and (p.cfg["granja"] and p.j.mundo_vida.granja
                 or p.sis.sanidad_cultivos.si() and p.parcela_tiene()))


def diario(p):
    libro = p.j.comunidad.comida
    if not isinstance(libro, dict) or libro.get("v") != 1 or not isinstance(libro.get("diario"), dict):
        return {}
    return libro["diario"]


def desbloqueada(p):
    return any(k in diario(p) for k in ("ganado", "cultivo"))


def _anotar(p, clave):
    if not disponible(p) or clave in diario(p):
        return ""
    primero = not desbloqueada(p)
    notas = dict(diario(p))
    notas[clave] = int(p.dia)
    p.sis.comida_peligrosa.libro()["diario"] = notas
    p.son("notificacion", cat="interfaz")
    if primero:
        return " " + tr("Nuevo apunte en tu diario. Has desbloqueado la maldición brava en las acciones de la comida.")
    return " " + tr("Nuevo apunte en el diario de la granja.")


def ver_ganado(p, especies):
    g = p.sis.ganaderia
    if not g.activa():
        return ""
    st = g.st()
    for especie in especies:
        ident = especie["id"]
        grupo = st.rebano.get(ident)
        if (isinstance(grupo, dict) and (int(grupo.get("adultos") or 0) > 0 or grupo.get("crias"))
                and (int(grupo.get("enfermo") or 0) > 0 or ident in (st.brotes or {}))):
            return _anotar(p, "ganado")
    return ""


def ver_cultivo(p):
    s = p.sis.sanidad_cultivos
    if (s.si() and s.st.plaga_vista and s.plaga() > 0 and p.parcela_tiene()
            and p.parcela_cultivo() is not None):
        return _anotar(p, "cultivo")
    return ""


def resumen(p):
    d = diario(p)
    entradas = []
    if "ganado" in d:
        entradas.append(tr("Día {dia}. Viste un animal enfermo.").format(dia=d["ganado"]))
    if "cultivo" in d:
        entradas.append(tr("Día {dia}. Viste daños en el cultivo.").format(dia=d["cultivo"]))
    if not entradas:
        return tr("Diario de la granja sin apuntes. Consulta el estado del ganado o inspecciona tu cultivo.")
    return " ".join(entradas + [tr("Maldición brava desbloqueada.")])


def opciones(p):
    if not disponible(p):
        return []
    return [Opcion(tr("Botánica y diario de la granja"), lambda: menu(p),
                   ayuda=tr("Consulta el ganado y la parcela. Elige una ración de tu bolsa, incluida la carne, para abrir sus acciones."))]


def menu(p):
    if not disponible(p):
        return
    app, j, mapa = p.app, p.j, p.mundo

    def vigente():
        return app.partida is p and p.j is j and p.mundo is mapa and app.pila and app.pila[-1] is m and disponible(p)

    def leer(accion):
        def hacer():
            if vigente():
                accion()
                if vigente():
                    m.refrescar(False)
        return hacer

    def volver():
        if app.pila and app.pila[-1] is m:
            app.cerrar(m)

    def filas():
        salida = Opcion(tr("Volver"), volver, ayuda=tr("Vuelve al menú anterior. También sirve Escape."))
        if app.partida is not p or p.j is not j or p.mundo is not mapa or not disponible(p):
            return [salida]
        g, s, comida = p.sis.ganaderia, p.sis.sanidad_cultivos, p.sis.comida_peligrosa
        lista = [Opcion(resumen(p), ayuda=tr("El primer animal enfermo o daño en el cultivo que observes desbloquea una maldición ficticia."))]
        if g.activa():
            lista.append(Opcion(tr("Consultar el estado del ganado"), leer(g.ver_estado), callado=True,
                                ayuda=tr("Lee el informe de todos los animales de la granja, incluidos los conejos.")))
        if s.si() and p.parcela_tiene() and p.parcela_cultivo() is not None:
            lista.append(Opcion(tr("Consultar el estado del cultivo"), leer(s.ver_estado), callado=True,
                                ayuda=tr("Consulta el suelo y los daños ya detectados. Para descubrir daños ocultos, inspecciona la parcela.")))
        lotes = [x for x in p.j.encima if L.alimento(p, x) and int(x.get("n", 0)) > 0]
        for i, lote in enumerate(lotes, 1):
            titulo = tr("Lote {i} de comida podrida. {nombre}") if L.caducado(p, lote) else tr("Lote {i}. {nombre}")
            lista.append(Opcion(titulo.format(i=i, nombre=p.lote_txt(lote)),
                                leer(lambda lote=lote: comida.menu(lote, campo=True)),
                                ayuda=tr("Abre las acciones de este lote de tu bolsa. Puedes echar a perder una ración, incluso de carne, o usar las acciones de comida.")))
        if not lotes:
            lista.append(Opcion(tr("No llevas comida en la bolsa."),
                                ayuda=tr("Recoge alimentos en la cesta de tu granja o compra comida en una tienda.")))
        return lista + [salida]
    m = Menu(app, tr("Botánica y diario de la granja"), filas)
    app.abrir(m)
    return m
