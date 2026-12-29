"""Condenas de Monteferro. El veredicto no ejecuta una orden sin confirmación."""
from . import ciclo_vida as C, espiritu_estado as E, pacifismo, posesion_estado, proteccion_jugador as PJ
from .i18n import tr
from .menus import Menu, Opcion


def habilitado(p):
    return (p.cfg["ejecucion_fuga"] and E.local(p) and not pacifismo.activo(p)
            and not E.en_espiritu(p) and C.adulto(p) and not posesion_estado.activa(p)
            and PJ.vigente(p) and p.j.salud > 0)


def recaptura(p, f):
    return (habilitado(p) and isinstance(f, dict) and f.get("condena", True)
            and type(f.get("dias")) is int and f["dias"] > 0)


def fallo():
    return tr("Has vuelto a caer tras fugarte con una condena pendiente. El tribunal dicta la ejecución. Podrás revisar la sentencia antes de que se cumpla.")


def disponible(p, preso):
    return (preso and p.jus_preso() is preso and not preso.get("preventiva")
            and p.jus_salida_dia(preso) > p.dia and habilitado(p))


def opcion(p, preso):
    if not disponible(p, preso):
        return []
    return [Opcion(tr("Revisar la sentencia de ejecución") if preso.get("ejecucion") else tr("Solicitar audiencia de ejecución"),
                   lambda: audiencia(p, preso), ayuda=tr("Puedes cancelar y volver a la prisión. No se ejecuta ninguna sentencia sin tu confirmación."))]


def audiencia(p, preso):
    app, j, padre = p.app, p.j, getattr(p, "_jus_menu", None)
    if not disponible(p, preso) or not app.pila or app.pila[-1] is not padre:
        return
    cuerpo = C.cuerpo(p)
    reflejo, eterno = PJ.sin_dano(p), PJ.inmortal(p)
    if reflejo:
        aviso = tr("La invencibilidad hará que muera solo el verdugo.")
    elif eterno:
        aviso = tr("La inmortalidad te protege y el verdugo sobrevive.")
    else:
        aviso = tr("Sin protección, tu personaje puede morir de forma permanente.")
    if preso.get("ejecucion"):
        aviso = fallo() + " " + aviso

    def confirmar():
        if (app.partida is not p or p.j is not j or app.pila[-2:] != [padre, menu]
                or C.cuerpo(p) is not cuerpo or not disponible(p, preso)
                or (reflejo, eterno) != (PJ.sin_dano(p), PJ.inmortal(p))):
            return
        app.cerrar(menu)
        if not app.pila or app.pila[-1] is not padre or not disponible(p, preso):
            return
        p.jus_liberar()
        if reflejo:
            p.jus()["verdugos_muertos"] = int(p.jus().get("verdugos_muertos", 0)) + 1
            p.decir(tr("Sobrevives y muere el verdugo. La prisión te deja en libertad."), True)
        elif eterno:
            p.decir(aviso, True)
        else:
            p.morir()

    menu = Menu(app, tr("Tribunal de Monteferro"), [
        Opcion(tr("Cancelar y volver a la prisión"), lambda: app.cerrar(menu), ayuda=aviso),
        Opcion(tr("Confirmar la ejecución de mi personaje"), confirmar, ayuda=aviso),
    ], intro=aviso)
    app.abrir(menu)
