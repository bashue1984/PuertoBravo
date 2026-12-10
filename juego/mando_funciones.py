"""Cambiar los botones del mando por funciones (1.8.5): en Opciones, Teclas y mando, Mando.

Además de elegir botón a botón qué hace cada uno, se puede ir por lo que quieres hacer: las mismas categorías de la
ayuda (moverse y vehículos, armas y combate, saber dónde estás, destinos y GPS, gente y menús), cada acción con el botón
que la hace ahora a pie, al volante y en las combinaciones. Intro sobre una acción pregunta dónde (a pie, al volante o
con la combinación) y con qué botón. Si ese botón hacía otra cosa, esa otra cosa pasa al botón que dejas libre, como
con el teclado, para que ninguna acción se pierda; si la acción no tenía botón allí, lo que hacía el botón elegido queda
sin botón y se dice. Se guarda al momento.
"""
from .i18n import tr
from . import mando as mando_
from . import ayuda_teclas
from .menus import Menu, Opcion

CONTEXTOS = (("pie", tr("A pie")), ("coche", tr("Al volante")),
             ("pie_combo", tr("A pie, con la combinación")), ("coche_combo", tr("Al volante, con la combinación")))


def asignar(md, ctx, boton, accion):
    """Pone la acción en ese botón de ese contexto. Lo que hacía el botón pasa al que tenía la acción allí, si lo había.
    Devuelve (acción desplazada o None, botón al que pasa o None)."""
    mapa = md.mapa.setdefault(ctx, {})
    antes = mapa.get(boton, "nada")
    libre = next((b for b, a in mapa.items() if a == accion and b != boton), None)
    mapa[boton] = accion
    if libre is not None:
        mapa[libre] = antes
    md.guardar_mapa()
    if antes in ("nada", accion):
        return None, None
    return antes, libre


def abrir(app):
    md = app.mando

    def elegir_boton(accion, ctx, titulo_ctx):
        def poner(b):
            def f():
                desplazada, libre = asignar(md, ctx, b, accion)
                app.son("guardado")
                txt = tr("Hecho: {que}, {donde}.").format(que=mando_.ACCIONES[accion][0], donde=ayuda_teclas._sitio(md, ctx, b))
                if desplazada and libre:
                    txt += " " + tr("Lo que hacía ese botón, {que}, pasa a {boton}.").format(que=mando_.ACCIONES[desplazada][0], boton=md.nombre_boton(libre))
                elif desplazada:
                    txt += " " + tr("Lo que hacía ese botón, {que}, se queda sin botón aquí.").format(que=mando_.ACCIONES[desplazada][0])
                app.cerrar()
                app.cerrar()
                app.decir(txt, True)
            return f
        botones = [b for b in mando_.ORDEN_BOTONES if not (ctx.endswith("_combo") and b == mando_.COMBINAR)]
        app.abrir(Menu(app, tr("{donde}: con qué botón").format(donde=titulo_ctx), lambda: [
            Opcion(tr("{boton}, ahora {que}").format(boton=md.nombre_boton(b).capitalize(), que=mando_.ACCIONES[md.mapa.get(ctx, {}).get(b, "nada")][0]), poner(b),
                   ayuda=tr("Este botón pasa a hacer la acción elegida. Lo que hacía pasa al botón que la acción deja libre, si lo hay.")) for b in botones],
            intro=tr("Elige el botón con Intro")))

    def elegir_sitio(accion):
        def f():
            app.abrir(Menu(app, tr("Dónde: {que}").format(que=mando_.ACCIONES[accion][0]), [
                Opcion(lambda c=c, t=t: t + ": " + ("; ".join(md.nombre_boton(b) for cc, b in ayuda_teclas.donde_accion(md, accion) if cc == c) or tr("sin botón")),
                       lambda c=c, t=t: elegir_boton(accion, c, t),
                       ayuda=tr("A pie y al volante, el botón solo; con la combinación, manteniendo {mod} y pulsando el botón.").format(mod=md.nombre_boton(mando_.COMBINAR)))
                for c, t in CONTEXTOS], intro=tr("Elige dónde y después el botón")))
        return f

    def bloque(titulo, ids):
        def f():
            app.abrir(Menu(app, titulo, lambda: [Opcion(lambda a=a: ayuda_teclas.linea_accion(md, a), elegir_sitio(a),
                                                        ayuda=mando_.ayuda_accion(a) + " " + tr("Intro para ponerla en otro botón."))
                                                 for a in ids if a != "nada"],
                           intro=tr("Cada acción dice con qué botón va ahora. Intro para cambiarlo; F1 la explica")))
        return f

    ops = [Opcion(tr("{t}: {n} acciones").format(t=t, n=len([a for a in ids if a != "nada"])), bloque(t, ids), ayuda=que)
           for t, que, ids in mando_.por_categorias() if [a for a in ids if a != "nada"]]
    ops.append(Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Sube un nivel. Escape hace lo mismo.")))
    m = Menu(app, tr("Cambiar los botones por funciones"), ops, intro=tr("Las acciones van por categorías: entra en una, elige la acción, dónde y con qué botón"))
    app.abrir(m)
