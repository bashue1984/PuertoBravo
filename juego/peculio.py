"""Peculio de Monteferro. El destinatario es la persona del expediente, no la plaza."""
import math

from . import identidad_prision as IP, nucleo_estado as NE, espiritu_estado, posesion_estado
from . import inventario_npc, necesidades_npc
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion, pedir_numero


RETIRO = 1_000_000


def _guardia(p, ident):
    return any(x.get("guardia") and x["id"] == ident for x in p.datos.get("prision_prologo", ()))


def _saldo(cuenta):
    return max(0, int(cuenta.get("peculio", 0)))


def _alegria(p, r, ident, importe):
    cuerpo = r["cuerpo"]
    estado = cuerpo.setdefault("estres_social", {})
    antes = int(r.get("regalos_efectivo", 0))
    total = r["regalos_efectivo"] = antes + importe
    n = min(100, 1 + importe.bit_length() * 2)
    if total >= RETIRO:
        r["retiro_cubierto"] = True
        n = 100
    estado["animo"] = min(100, estado.get("animo", 50) + n)
    estado["estres"] = max(0., estado.get("estres", 0.) - n)
    p.jus_sumar_confianza(ident, n)
    return antes < RETIRO <= total


def _operacion(p, menu, vigente, cuenta, *, ident=None, q=None):
    j, app = p.j, p.app
    nombre = cuenta["nombre"] if ident else ""
    cuerpo = cuenta.get("cuerpo")
    es_regalo = q is not None
    if es_regalo:
        titulo = tr("Dar dinero en mano a {n}").format(n=nombre)
        ayuda = tr("Sale de tu bolsillo. Con {cantidad} en regalos podrá jubilarse si quiere.").format(cantidad=euros(RETIRO))
    else:
        titulo = (tr("Ingresar en el peculio de {n}").format(n=nombre) if ident else tr("Ingresar en tu peculio"))
        ayuda = tr("Elige efectivo o banco e indica el importe. El dinero queda en la cuenta de la prisión.")

    def valido():
        if (not app.pila or app.pila[-1] is not menu() or j is not p.j or j.salud <= 0 or not NE.local(p)
                or p.transicion or espiritu_estado.observador(p) or posesion_estado.activa(p) or not vigente()):
            return False
        if not ident:
            return IP.actividad(p) is cuenta
        if (IP.expediente(p, ident) is not cuenta or cuenta.get("cuerpo") is not cuerpo or cuenta.get("muerto")
                or cuenta.get("desaparecido") or cuenta.get("fuga_ayudada") or cuerpo.get("muerto") or cuerpo.get("desaparecido")):
            return False
        if es_regalo:
            return (q.ciclo_vida is cuerpo and necesidades_npc.humano(q) and not q.hostil
                    and not any(getattr(q, k, False) for k in ("reducido", "inconsciente", "dormido", "t_gas")))
        return IP.disponible(p, ident) and not _guardia(p, ident)

    def disponible(campo, n):
        v = getattr(j, campo)
        return (campo == "dinero" or (campo == "banco" and not es_regalo)) and math.isfinite(v) and 0 < n <= v

    def confirmar(campo, n):
        if not valido() or not disponible(campo, n):
            return app.decir(tr("Revisa el saldo y el destinatario. No se ha transferido dinero."), True)

        def pagar():
            if not app.pila or app.pila[-1] is not aviso:
                return
            app.cerrar(aviso)
            if not valido() or not disponible(campo, n):
                return app.decir(tr("Revisa el saldo y el destinatario. No se ha transferido dinero."), True)
            # Sin fiado, descuentos ni comisiones. No es un soborno ni un favor que redime condena.
            if es_regalo:
                bolsillo = inventario_npc.preparar(p, q)
                q.dinero = bolsillo["dinero"] = bolsillo["dinero"] + n
            else:
                cuenta["peculio"] = _saldo(cuenta) + n
            setattr(j, campo, getattr(j, campo) - n)
            nuevo = ident and _alegria(p, cuenta, ident, n)
            if ident:
                texto = tr("{n} recibe {importe} y te lo agradece. Confianza, {puntos} de 100.").format(
                    n=nombre, importe=euros(n), puntos=p.jus_confianza(ident))
                if nuevo:
                    texto += tr(" Ya tiene suficiente para jubilarse cómodamente.")
            else:
                texto = tr("Has ingresado {importe}.").format(importe=euros(n))
            if not es_regalo:
                texto += tr(" Peculio disponible, {saldo}.").format(saldo=euros(_saldo(cuenta)))
            p.son("caja", cat="interfaz", vol=.6)
            menu().refrescar(False)
            app.decir(texto, True)

        aviso = Menu(app, tr("{accion}. ¿Confirmas la entrega de {importe}?").format(accion=titulo, importe=euros(n)), [
            Opcion(tr("Cancelar"), lambda: app.cerrar(aviso)),
            Opcion(tr("Confirmar la entrega"), pagar, ayuda=ayuda)])
        app.abrir(aviso)

    def abrir():
        if not valido():
            return app.decir(tr("Esa persona no está disponible."), True)

        def elegir(campo):
            if not app.pila or app.pila[-1] is not fuente:
                return
            app.cerrar(fuente)
            if valido():
                pedir_numero(app, tr("Importe en euros"), lambda n: confirmar(campo, n), tope=None)

        ops = [Opcion(tr("Efectivo disponible, {saldo}").format(saldo=euros(j.dinero)), lambda: elegir("dinero"), ayuda=ayuda)]
        if not es_regalo:
            ops.append(Opcion(tr("Banco, {saldo}").format(saldo=euros(j.banco)), lambda: elegir("banco"), ayuda=ayuda))
        detalle = (tr("Regalos recibidos, {saldo}.").format(saldo=euros(cuenta.get("regalos_efectivo", 0))) if es_regalo
                   else tr(" Peculio disponible, {saldo}.").format(saldo=euros(_saldo(cuenta))))
        fuente = Menu(app, titulo, ops, intro=detalle)
        app.abrir(fuente)

    return Opcion(titulo, abrir, ayuda=ayuda)


def propio(p, cuenta, menu):
    return _operacion(p, menu, lambda: True, cuenta)


def interno(p, ident, menu, vigente, ficha=None):
    if not ident or not NE.local(p) or _guardia(p, ident) or not IP.disponible(p, ident):
        return []
    r = IP.expediente(p, ident)
    if not r and ficha:
        r = IP.registro(p, ficha)
    if not r or r.get("fuga_ayudada"):
        return []
    return [_operacion(p, menu, vigente, r, ident=ident)]


def guardia(p, q, menu, vigente):
    if q is None or not NE.local(p):
        return []
    ident = getattr(q, "prision_id", None) or (NE.ficha(p, q) or {}).get("prision_id")
    if not ident or not _guardia(p, ident):
        return []
    r = IP.expediente(p, ident)
    if not r or r.get("cuerpo") is not q.ciclo_vida:
        return []
    return [_operacion(p, menu, vigente, r, ident=ident, q=q)]
