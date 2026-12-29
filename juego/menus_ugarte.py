"""Recibo de Remedios. El pago siempre lo confirma el titular del diario."""
from . import espiritu_estado as E, menus_partidas, posesion_estado, ugarte
from .i18n import tr
from .menus import Menu, Opcion


def _titulo(nota):
    return tr("Pagaré de Remedios Ugarte. Confianza {confianza} de 100.").format(confianza=nota["confianza"])


def _motivo(nota):
    return tr("El préstamo sigue pendiente. Puedes pagarlo con el dinero que llevas encima.") if nota["prestamo"] else tr("No recibiste un préstamo en esta vida. El pago es voluntario y sale de tu bolsillo.")


def _puede(p, l, nota):
    return (ugarte.linea(p) is l and l.get("pagare_ugarte") is nota and not nota["pagado"]
            and not p.mision and E.puede_actuar(p) and not posesion_estado.activa(p)
            and not p.sis.historica.completada())


def ofrecer(p, *, ahora=False):
    l = ugarte.linea(p)
    nota = l and l.get("pagare_ugarte")
    if not nota or not _puede(p, l, nota):
        return
    puntos = 50 if ahora else 25
    importe = nota["importe"]
    motivo = _motivo(nota) + " " + tr("Pagar ahora aumenta la confianza de Remedios en {n} puntos.").format(n=puntos)
    texto = tr("Devolver ahora los {n} euros del préstamo") if nota["prestamo"] else tr("Honrar el antiguo pagaré con {n} euros")

    def pagar():
        if not p.app.pila or p.app.pila[-1] is not m or not _puede(p, l, nota):
            return
        if not p.pagar_sin_fiar(importe):
            return
        subida = min(puntos, 100 - nota["confianza"])
        nota.update(pagado=True, inmediato=ahora, confianza=nota["confianza"] + subida)
        p.app.cerrar(m)
        menus_partidas.autoguardar(p)
        p.decir(tr("Remedios firma el recibo. Su confianza en ti sube {n} puntos, hasta {total} de 100.").format(n=subida, total=nota["confianza"]), True)

    m = Menu(p.app, _titulo(nota), [
        Opcion(texto.format(n=importe), pagar, ayuda=motivo),
        Opcion(tr("Dejarlo para más adelante"), lambda: p.app.cerrar(m), ayuda=tr("Puedes volver desde Vida y familia de 1929 en el móvil o en la pensión de Remedios."))],
        intro=motivo)
    p.app.abrir(m)


def opciones(p):
    l = ugarte.linea(p)
    if not l or "nc01" not in p.completadas or "nc01" in p.saltadas:
        return []
    nota = ugarte.recuperar(p, l)
    if not nota:
        return []
    if nota["pagado"]:
        ayuda = tr("El pagaré está saldado. Remedios ha firmado el recibo.")
    elif p.sis.historica.completada():
        ayuda = tr("Remedios te perdonó el préstamo.") if nota["prestamo"] else tr("El pagaré se conserva como recuerdo de otra vida. No debes nada.")
    else:
        ayuda = _motivo(nota) + " " + tr("Puedes volver desde Vida y familia de 1929 en el móvil o en la pensión de Remedios.")
    accion = (lambda: ofrecer(p)) if _puede(p, l, nota) else None
    return [Opcion(_titulo(nota), accion, ayuda=ayuda)]
