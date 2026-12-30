"""Cobros de facturas, impuestos y deudas de la vida honrada."""
from .i18n import tr
from . import hacienda_local as HL


def hon_cobro_detalle(self):
    """Lo que toca pagar en el próximo cobro: [(concepto, euros)]."""
    from .honrado import AJ
    j, h = self.j, self.hon()
    if not self.hon_impuestos():
        return []
    f = max(0.6, self.hon_f()) if self.hon_nivel() else 0.6
    f *= self.po_factor("impuestos")                         # lo que ha decidido el ayuntamiento (politica.py)
    casas = [l for l in (self.lugares.get(pid) for pid in j.propiedades) if l is not None and l.tipo == "casa"]
    partes = []
    luz = [l for l in casas if not self.alquilada(l.id)]    # la luz y el agua de una casa alquilada las paga quien vive en ella (issue 114)
    partes += [(tr('luz y agua de {len} {v}').format(len=len(luz), v=tr('vivienda') if len(luz) == 1 else tr('viviendas')), int(len(luz) * AJ("factura_casa") * f))] if luz else []
    ibi = int(sum(int(l.get("precio", 0)) for l in casas if not HL.exento(self, l)) * AJ("impuesto_casa") / 10000.0 * f)
    if ibi:
        partes.append((tr("contribución de tus viviendas"), ibi))
    neg = int(h.get("caja", 0) * AJ("impuesto_negocio") / 100.0 * f)
    if neg:
        partes.append((tr("impuesto de tus negocios"), neg))
    if h["deuda"]:
        partes.append((tr("deuda atrasada, con su recargo"), int(h["deuda"])))
    if h["fiado"] and self.dia - h.get("fiado_dia", self.dia) >= AJ("fiado_dias"):
        partes.append((tr("lo que debes de fiado en las tiendas"), int(h["fiado"])))
    return [x for x in partes if x[1] > 0]


def hon_cobro_txt(self):
    if not self.hon_impuestos():
        return tr("Los impuestos y las facturas están desactivados.") if not self.en_servidor else tr("En un servidor en línea no hay impuestos ni facturas.")
    h = self.hon()
    partes = self.hon_cobro_detalle()
    total = sum(n for _, n in partes)
    quedan = max(0, h["cobro"] - self.dia)
    if not total:
        return tr('Próximo cobro de facturas e impuestos, dentro de {quedan} días: de momento, nada.').format(quedan=(quedan))
    return tr('Próximo cobro, dentro de {quedan} {v}: unos {total} euros. ').format(quedan=(quedan), v=(tr('día') if quedan == 1 else tr('días')), total=(total)) + "; ".join(f"{c}, {n}" for c, n in partes).capitalize()


def hon_cobrar_de_cuentas(self, n):
    """Cobra primero del banco y luego del bolsillo. Devuelve lo que no se ha podido cobrar."""
    j = self.j
    del_banco = min(j.banco, n)
    j.banco -= del_banco
    del_bolsillo = min(j.dinero, n - del_banco)
    j.dinero -= del_bolsillo
    return n - del_banco - del_bolsillo


def _hon_dia_cobro(self):
    from .honrado import AJ
    j, h = self.j, self.hon()
    if not self.hon_impuestos():
        return
    quedan = h["cobro"] - self.dia
    if quedan == AJ.entero("aviso_dias"):
        total = sum(n for _, n in self.hon_cobro_detalle())
        if total:
            self.hon_decir(AJ.frase("frases_cobro_aviso", dias=quedan, euros=total), "notificacion")
    if quedan > 0:
        return
    partes = self.hon_cobro_detalle()
    total = sum(n for _, n in partes)
    h["cobro"] = self.dia + AJ.entero("cobro_dias")
    h["caja"] = 0
    if not total:
        return
    fiado_cobrado = any(c.startswith(tr("lo que debes de fiado")) for c, _ in partes)
    falta = self.hon_cobrar_de_cuentas(total)
    j.stats["impuestos_pagados"] = j.stats.get("impuestos_pagados", 0) + total - falta
    impuestos = sum(n for concepto, n in partes if concepto in (
        tr("contribución de tus viviendas"), tr("impuesto de tus negocios")))
    self.sis.bienestar.recibir_impuestos(int(impuestos * (total - falta) / total))
    detalle = "; ".join(f"{c}, {n}" for c, n in partes)
    if fiado_cobrado:
        h["fiado"] = 0
    if not falta:
        h["deuda"], h["impagos"] = 0, 0
        return self.hon_decir(AJ.frase("frases_cobro", euros=total, detalle=detalle.capitalize()), "factura")
    h["impagos"] += 1
    h["deuda"] = int(falta * (1.0 + AJ("recargo") / 100.0))
    self.hon_decir(AJ.frase("frases_impago", falta=falta), "factura")
    self.cambiar_ciudadania(-2.0 * self.hon_f())
    if h["impagos"] >= AJ("impagos_embargo"):
        self.hon_embargo(h["deuda"])
        h["deuda"], h["impagos"] = 0, 0


def hon_embargo(self, euros):
    from .honrado import AJ
    h = self.hon()
    h["embargo"] += int(euros)
    self.j.stats["embargos"] = self.j.stats.get("embargos", 0) + 1
    self.hon_decir(AJ.frase("frases_embargo", euros=int(h["embargo"])), "factura")
    self.cambiar_ciudadania(-8.0 * max(0.5, self.hon_f()))
