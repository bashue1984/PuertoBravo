"""Entrega voluntaria del jugador: custodia real y rehabilitación, sin amnistía."""
import math

from .i18n import tr


def vigente(p):
    from . import justicia_npc as J
    return J.local(p) and not p.transicion and p in p.app.pila


def agente(p, q):
    from . import equipo_especial as E, trucos_armas as A, trucos_policia as TP, justicia_npc as J
    from .trucos_robo import portador
    return (q in p.personas and q.tipo == "policia" and not q.muerto
            and getattr(q, "po_id", None) is None and not TP.rebelde(p, q)
            and J._despierto(p, q) and not J.denunciado(p, q) and not J.sometido(p, q)
            and not E.incapacitado(p, q) and portador(p, q) is None
            and math.dist(A.posicion(p, q), A.posicion(p)) < 70
            and J.linea_visible(p, q, p.j))


def solicitar(p, cerrar=None, detenido=False):
    if not vigente(p):
        return False
    if p.j.estrellas <= 0:
        p.decir(tr("No tienes una búsqueda pendiente que confesar. Las acusaciones sin probar se responden durante la investigación."), True)
        return False
    if p.rendido or p.jus_preso():
        return False
    if not detenido and not any(agente(p, q) for q in p.personas):
        p.decir(tr("Solicitas entregarte, pero todavía no hay un agente disponible a tu alcance. Mantén el vehículo parado y vuelve a llamar cuando llegue la policía."), True)
        return False
    if cerrar:
        cerrar()
    if detenido:
        p.detener(sin_trato=True, rendicion=True, voluntaria=True)
        return True
    if p.rendirse():
        p.rendido["rehabilitacion"] = True
        p.decir(tr("Pides confesar y rehabilitarte. Espera sin moverte ni atacar: la entrega se completa cuando un agente te esposa."), True)
        return True
    return False


def opcion(p, cerrar=None, detenido=False, vigencia=None):
    from .menus import Opcion
    usado = False
    jugador, mundo = p.j, p.mundo
    def ejecutar():
        nonlocal usado
        if usado or p.j is not jugador or p.mundo is not mundo or (vigencia and not vigencia()):
            return False
        usado = bool(solicitar(p, cerrar, detenido))
        return usado
    return Opcion(tr("Confesar y solicitar rehabilitación"),
                  ejecutar,
                  ayuda=tr("Aceptas la detención voluntaria y sus consecuencias, incluso con el truco contra detenciones. La multa y la custodia siguen vigentes. En un juicio puedes mantener o retirar tu confesión; la conformidad usa la rebaja normal. Sin juicio, completas cuatro horas de rehabilitación después del calabozo, sin paga ni premios."))


def menu(p, cerrar_origen=None):
    from .menus import Menu
    from . import denuncias_npc as D
    if not vigente(p):
        return
    pantalla = None
    jugador, mundo = p.j, p.mundo
    def cerrar():
        p.app.cerrar(pantalla)
        if cerrar_origen:
            cerrar_origen()
    def ops():
        if not vigente(p) or p.j is not jugador or p.mundo is not mundo:
            return []
        return [opcion(p, cerrar, vigencia=lambda: bool(p.app.pila) and p.app.pila[-1] is pantalla)] + D.opciones(p, cerrar=cerrar)
    pantalla = Menu(p.app, tr("Policía: denuncias y entrega voluntaria"), ops)
    p.app.abrir(pantalla)


def registrar(p, con_juicio):
    """Solo después de la detención consumada y su calabozo nativo."""
    p.j.stats["entregas_voluntarias"] = int(p.j.stats.get("entregas_voluntarias", 0)) + 1
    if con_juicio:
        c = p.jus_causa()
        if c:
            c["entrega_voluntaria"] = True
        return True
    p.pasar_horas(4)
    if getattr(p.j, 'ciclo_vida', {}).get('muerte_pendiente'):
        return False
    p.j.stats["rehabilitaciones_voluntarias"] = int(p.j.stats.get("rehabilitaciones_voluntarias", 0)) + 1
    return True


def texto():
    return tr(" Después del calabozo completas cuatro horas de rehabilitación. No recibes dinero ni premios, y tus antecedentes no desaparecen.")


def retener_por_denuncia(p, oficial, ident):
    """Interrogatorio indebido: traslado real, sin convertir sospecha en condena."""
    from . import denuncias_npc as D, trucos_armas as A
    from .menus import Dialogo
    c = D.caso(p, ident)
    if (not vigente(p) or p.app.pila[-1] is not p or c is None or c.get("estado") != "investigando"
            or c.get("acusado") != "jugador" or c.get("detencion") or p.jus_preso()
            or not agente(p, oficial) or math.dist(A.posicion(p, oficial), A.posicion(p)) >= 3
            or p.truco("no_detienen")):
        return False
    if not D.registrar_detencion(p, ident, oficial, p.j):
        return False
    registro = c["detencion"]
    registro.update(fase="custodia", multa=0, armas_requisadas=[], inicio=D._ahora(p))
    p.transicion = True
    p.rendido = None
    p.son("esposas", cat="interfaz")
    p.j.stats["detenciones"] += 1
    p.j.stats["retenciones_por_denuncia"] = int(p.j.stats.get("retenciones_por_denuncia", 0)) + 1
    if p.j.veh:
        p.salir_vehiculo(forzado=True)
    lugar = p._reaparecer("comisaria")
    p.cancelar_gps()
    p.son("celda", cat="interfaz")
    p.pasar_horas(8)
    if getattr(p.j, 'ciclo_vida', {}).get('muerte_pendiente'):
        registro.update(fase="interrumpida", fin=D._ahora(p), horas_cumplidas=None)
        p.transicion = False
        return True
    registro.update(fase="libre", fin=D._ahora(p), horas_cumplidas=8)
    jugador = p.j
    def fin():
        if p.j is jugador:
            p.transicion = False
    p.app.abrir(Dialogo(p.app, [(tr("Narrador"),
        tr("{agente} te detiene por una acusación todavía sin probar y te lleva a {lugar}. Tras ocho horas de interrogatorio quedas en libertad, sin multa ni condena por esa sospecha. El expediente conserva quién ordenó la detención para su revisión; cualquier búsqueda ajena al caso sigue vigente.").format(agente=oficial.nombre, lugar=lugar.nombre))], fin))
    return True
