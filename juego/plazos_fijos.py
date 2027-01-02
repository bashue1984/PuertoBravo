"""Los plazos fijos del banco (issue 258): dejar una parte del dinero de la cuenta quieta de uno a cinco años del juego a
cambio de más interés. Opción «plazos_fijos» (Opciones, Vida, reputación y consecuencias, junto a los intereses del
banco): realistas (lo de serie), generosos o no.

Cómo va:

- El año del juego son las cuatro estaciones (28 días de serie, ganaderia.dias_ano): un plazo de tres años son 84 días.
  Un mes del juego es la doceava parte de ese año (unos dos días y medio) y un trimestre, una estación. Los intereses
  se pagan a tu cuenta cada mes, cada trimestre o al cumplir cada año, según lo que elijas al firmarlo; cuanto más a
  menudo, un poco menos de interés, como en los bancos de verdad.
- Un plazo fijo da siempre más que tener ese mismo dinero en la cuenta (banco_intereses.py), ya quitada la retención: un
  tanto por ciento de más, mayor cuanto más largo y algo menor si se cobra a menudo. Se compara cada día con lo que daría
  la cuenta ese día, así que también compensa con mucho prestigio. Además hay un interés mínimo por año del juego, que es
  el que manda con mucho dinero o si la cuenta no da intereses. Al firmar se fija el interés, y de ahí no baja.
- Hay un mínimo por plazo, un tope de dinero entre todos y un tope de plazos a la vez: no es dinero sin fin.
- Los intereses llevan una retención para Hacienda, que el banco descuenta antes de pagarlos.
- Con una probabilidad muy pequeña, el banco puede tener problemas mientras tanto: riesgo_banco.py. Se dice al firmar.
- El dinero sale de la cuenta y vuelve a ella: no se puede meter efectivo, así que no salta el tope diario de ingresos
  (capo.py) ni sirve para blanquear.
- Al vencer, el dinero queda esperando en el banco, sin dar nada, hasta que lo cobras o lo renuevas. Romperlo antes de
  tiempo cuesta una penalización: los intereses de unos meses del juego, que salen del dinero que te devuelven.
- Con «no», el banco no ofrece plazos fijos; los que tuvieras te los devuelve a la cuenta esa medianoche, sin penalización.

En un servidor en línea no hay plazos fijos: el dinero del banco lo lleva el servidor (contenido_en_linea.json,
nunca_en_linea). Lo que se guarda va en j.plazos_fijos (estado_evolucion.EstadoPlazosFijos); los números y las frases,
en los datos (evolucion.json, sección plazos_fijos) y en el editor.
"""
from .i18n import tr
from . import hacienda_local as HL
from . import banco_intereses, riesgo_banco
from .ajustes import Ajustes
from .formato import euros
from .ganaderia import dias_ano
from .menus import Menu, Opcion, pedir_numero
from .subsistemas import Subsistema, registrar

AJ = Ajustes("plazos_fijos", {
    "minimo": 1000, "maximo_total": 200000, "maximo_plazos": 5, "anos_min": 1, "anos_max": 5,
    "tasa_base": 3.0, "tasa_por_ano": 0.5, "ajuste_mensual": 0.2, "ajuste_trimestral": 0.1,
    "prima_base": 15, "prima_por_ano": 7, "prima_mensual": 4, "prima_trimestral": 2,
    "penalizacion_meses": 6, "retencion_pct": 15, "generosos_pct": 150, "generosos_penalizacion_pct": 50,
}, {
    "frases_contratar": [tr("Firmas un plazo fijo de {capital} a {anos} al {tasa} por ciento al año. Los intereses irán a tu cuenta {pago}, hasta el día {vence}.")],
    "frases_intereses": [tr("Tu plazo fijo de {capital} te ha dado {euros} de intereses, ya descontada la retención.")],
    "frases_intereses_varios": [tr("Tus plazos fijos te han dado {euros} de intereses, ya descontada la retención.")],
    "frases_vence": [tr("Ha vencido tu plazo fijo de {capital}. Pasa por el banco a cobrarlo o a renovarlo.")],
    "frases_cobrar": [tr("Cobras tu plazo fijo: vuelven a tu cuenta {capital}.")],
    "frases_renovar": [tr("Renuevas tu plazo fijo de {capital} por {anos} más, al {tasa} por ciento al año.")],
    "frases_cancelar": [tr("Rompes tu plazo fijo antes de tiempo. El banco se queda {penalizacion} de penalización y vuelven a tu cuenta {euros}.")],
    "frases_devueltos": [tr("El banco ya no ofrece plazos fijos: te devuelve a la cuenta {euros}, sin penalización.")],
}, cero=("tasa_por_ano", "ajuste_mensual", "ajuste_trimestral", "prima_base", "prima_por_ano", "prima_mensual", "prima_trimestral", "penalizacion_meses", "retencion_pct", "generosos_penalizacion_pct"))

MODOS = ("realistas", "generosos", "no")
PAGOS = {"mensual": 12, "trimestral": 4, "anual": 1}        # cuántas veces al año del juego se pagan los intereses


def modo(p):
    v = p.cfg["plazos_fijos"]
    return v if v in MODOS else "realistas"


def pago_txt(pago):
    return {"mensual": tr("cada mes"), "trimestral": tr("cada trimestre")}.get(pago, tr("al cumplir cada año"))


def anos_txt(n):
    return tr("un año") if int(n) == 1 else tr("{n} años").format(n=int(n))


def tasa_txt(t):
    return ("%.2f" % t).rstrip("0").rstrip(".").replace(".", ",")


def tasa_minima(p, anos, pago):
    """El interés del que no baja un plazo, en por ciento al año del juego: el de serie, más por cada año de más, menos un
    poco si se cobra a menudo; con generosos, más."""
    t = AJ("tasa_base") + (int(anos) - AJ.entero("anos_min")) * AJ("tasa_por_ano")
    t -= {"mensual": AJ("ajuste_mensual"), "trimestral": AJ("ajuste_trimestral")}.get(pago, 0.0)
    if modo(p) == "generosos":
        t *= AJ("generosos_pct") / 100.0
    return max(0.0, t)


def prima(p, anos, pago):
    """Lo que da de más un plazo que ese mismo dinero en la cuenta, en por ciento: más cuanto más largo."""
    n = AJ("prima_base") + (int(anos) - AJ.entero("anos_min")) * AJ("prima_por_ano")
    n -= {"mensual": AJ("prima_mensual"), "trimestral": AJ("prima_trimestral")}.get(pago, 0.0)
    if modo(p) == "generosos":
        n *= AJ("generosos_pct") / 100.0
    return max(0.0, n)


def en_cuenta(p, capital):
    """Lo que daría hoy ese mismo dinero, él solo, en la cuenta, en euros al día."""
    return banco_intereses.interes(p, int(capital), p.j.ciudadania)


def _neto():
    return max(0.01, 1 - AJ("retencion_pct") / 100.0)


def al_dia(p, capital, anos, pago, fijada=0.0):
    """Lo que da un plazo cada día, ya quitada la retención: el interés mínimo, el que se fijó al firmar o lo de la cuenta
    con su prima, lo que sea más."""
    fijo = capital * max(fijada, tasa_minima(p, anos, pago)) / 100.0 * _neto() / dias_ano()
    return max(fijo, en_cuenta(p, capital) * (1 + prima(p, anos, pago) / 100.0))


def tasa(p, anos, pago, capital):
    """El interés de un plazo de ese dinero firmado hoy, en por ciento al año del juego y antes de la retención."""
    return round(al_dia(p, capital, anos, pago) * dias_ano() * 100.0 / _neto() / max(1, capital), 2)


def vence(pf):
    """El día en que vence un plazo."""
    return int(pf["inicio"]) + int(pf["anos"]) * dias_ano()


def debidos(pf, dia):
    """Los periodos de intereses que ya ha cumplido un plazo ese día."""
    por_ano = PAGOS.get(pf["pago"], 1)
    return max(0, min(int(pf["anos"]) * por_ano, (int(dia) - int(pf["inicio"])) * por_ano // dias_ano()))


def poner_al_dia(p, pf, dia, paga=True):
    """Suma al plazo lo que ha dado cada día desde la última vez, sin pasar del vencimiento (con paga en falso, esos días no
    dan nada: el banco ha quebrado). Un plazo firmado antes de que se llevara la cuenta por días empieza con lo que le
    correspondía con su interés de entonces."""
    hoy = min(int(dia), vence(pf))
    if "al_dia" not in pf:
        pf["al_dia"] = max(int(pf["inicio"]), hoy - 1)
        pf["acumulado"] = max(float(pf.get("cobrado", 0)), pf["capital"] * pf["tasa"] / 100.0 * _neto() * (pf["al_dia"] - int(pf["inicio"])) / dias_ano())
        pf["acumulado"] = max(float(pf.get("cobrado", 0)), pf["acumulado"] - int(pf.pop("suspendido", 0)))
    if paga and HL.intereses(p) and hoy > pf["al_dia"]:
        pf["acumulado"] += al_dia(p, pf["capital"], pf["anos"], pf["pago"], pf["tasa"]) * (hoy - pf["al_dia"])
    pf["al_dia"] = max(pf["al_dia"], hoy)


def penalizacion(p, pf):
    """Lo que cuesta romperlo antes de tiempo: los intereses de unos meses del juego, sin pasar del dinero del plazo. Con la
    opción en no, nada: el banco ha dejado de ofrecerlos y los devuelve enteros."""
    if modo(p) == "no":
        return 0
    pen = pf["capital"] * pf["tasa"] / 100.0 * AJ("penalizacion_meses") / 12.0
    if modo(p) == "generosos":
        pen *= AJ("generosos_penalizacion_pct") / 100.0
    return min(int(pf["capital"]), int(round(pen)))


@registrar
class PlazosFijos(Subsistema):
    nombre = "plazos_fijos"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)

    def lista(self):
        return self.j.plazos_fijos.lista

    def si(self):
        return modo(self.p) != "no" and not self.p.en_servidor

    def en_plazos(self):
        """El dinero que tienes a plazo fijo, vencido o no."""
        return sum(int(pf["capital"]) for pf in self.lista())

    # ------------------------------------------------------------------ a medianoche
    def _al_dia(self, dia):
        p = self.p
        if p.en_servidor or not self.lista():
            return
        if modo(p) == "no":
            total = self.en_plazos()
            self.lista().clear()
            p.j.banco += total
            p.decir(AJ.frase("frases_devueltos", euros=euros(total)))
            return
        pagado, cuantos = 0, 0
        riesgo = p.sis.riesgo_banco
        for pf in self.lista():
            if pf.get("vencido"):
                continue
            pagados = pf.setdefault("pagados", debidos(pf, int(dia) - 1))
            poner_al_dia(p, pf, dia, paga=HL.intereses(p) and not (riesgo.bloqueado(pf) and riesgo.st().fase == riesgo_banco.QUIEBRA))
            if riesgo.bloqueado(pf):                             # congelado: lo que da se guarda para cuando vuelva a pagar
                continue
            n = self.pendiente(pf) if debidos(pf, dia) > pagados else 0
            pf["pagados"] = debidos(pf, dia)
            if n > 0:
                pf["cobrado"] = int(pf.get("cobrado", 0)) + n
                p.j.banco += n
                pagado += n
                cuantos += 1
                ultimo = pf
            if int(dia) >= vence(pf):
                pf["vencido"] = True
                p.son("caja", cat="interfaz", vol=0.5)
                aviso = AJ.frase("frases_vence", capital=euros(pf["capital"]))
                p.sis.movil.notificar(aviso)
                p.decir(aviso)
        HL.interes_pagado(p, pagado)
        if pagado and banco_intereses.avisar(p):
            p.decir(AJ.frase("frases_intereses", capital=euros(ultimo["capital"]), euros=euros(pagado)) if cuantos == 1 else
                    AJ.frase("frases_intereses_varios", euros=euros(pagado)))

    def pendiente(self, pf):
        """Los intereses que ya ha dado un plazo y aún no te han pagado, en euros enteros."""
        return max(0, int(round(float(pf.get("acumulado", 0)), 2)) - int(pf.get("cobrado", 0)))

    # ------------------------------------------------------------------ en el banco
    def por_que_no(self, capital):
        """Por qué no se puede firmar un plazo de ese dinero, o cadena vacía."""
        j = self.j
        if not self.si():
            return tr("Este banco no ofrece plazos fijos. Se cambia en Opciones, Vida, reputación y consecuencias.")
        if not HL.intereses(self.p):
            return tr("Los intereses bancarios están suspendidos en este municipio.")
        if self.p.sis.riesgo_banco.motivo():
            return self.p.sis.riesgo_banco.motivo() + " " + tr("Hasta entonces no firma plazos nuevos.")
        if sum(1 for pf in self.lista() if not pf.get("vencido")) >= AJ.entero("maximo_plazos"):
            return tr("Ya tienes {n} plazos fijos, los que admite el banco a la vez.").format(n=AJ.entero("maximo_plazos"))
        if capital < AJ.entero("minimo"):
            return tr("El banco no firma plazos fijos de menos de {euros}.").format(euros=euros(AJ.entero("minimo")))
        if capital > j.banco:
            return tr("No tienes tanto en la cuenta: hay {euros}. El dinero de un plazo fijo sale de tu cuenta, no del efectivo.").format(euros=euros(j.banco))
        hueco = AJ.entero("maximo_total") - self.en_plazos()
        if capital > hueco:
            return tr("El banco admite como mucho {tope} a plazo fijo entre todos tus plazos; te caben {euros} más.").format(
                tope=euros(AJ.entero("maximo_total")), euros=euros(max(0, hueco)))
        return ""

    def contratar(self, capital, anos, pago):
        """Firma un plazo fijo. Devuelve (hecho, frase)."""
        p = self.p
        capital, anos = int(capital), int(anos)
        motivo = self.por_que_no(capital)
        if not motivo and not AJ.entero("anos_min") <= anos <= AJ.entero("anos_max"):
            motivo = tr("Ese plazo no lo ofrece el banco.")
        if motivo:
            p.app.son("error")
            return False, motivo
        pf = {"capital": capital, "anos": anos, "pago": pago if pago in PAGOS else "anual"}
        self._empezar(pf)
        p.j.banco -= capital
        self.lista().append(pf)
        p.son("caja", cat="interfaz")
        return True, AJ.frase("frases_contratar", capital=euros(capital), anos=anos_txt(anos), tasa=tasa_txt(pf["tasa"]), pago=pago_txt(pf["pago"]), vence=vence(pf))

    def _empezar(self, pf):
        """Un plazo que empieza hoy, nuevo o renovado, con el interés de hoy y con el riesgo que se ha avisado."""
        p = self.p
        pf.update({"tasa": tasa(p, pf["anos"], pf["pago"], pf["capital"]), "inicio": int(p.dia), "cobrado": 0, "vencido": False, "acumulado": 0.0,
                   "al_dia": int(p.dia), "pagados": 0, "riesgo": riesgo_banco.al_dia(p) > 0})

    def cobrar(self, pf):
        """Cobra un plazo vencido: el dinero vuelve a la cuenta."""
        if pf not in self.lista() or not pf.get("vencido") or self.p.sis.riesgo_banco.bloqueado(pf):
            return ""
        self.lista().remove(pf)
        self.j.banco += int(pf["capital"])
        self.p.son("caja", cat="interfaz")
        return AJ.frase("frases_cobrar", capital=euros(pf["capital"]))

    def renovar(self, pf):
        """Un plazo vencido, otra vez por los mismos años, al interés de hoy."""
        if pf not in self.lista() or not pf.get("vencido") or not self.si() or self.p.sis.riesgo_banco.motivo():
            return ""
        if not HL.intereses(self.p):
            return tr("Los intereses bancarios están suspendidos en este municipio.")
        pf.pop("suspendido", None)
        self._empezar(pf)
        self.p.son("caja", cat="interfaz")
        return AJ.frase("frases_renovar", capital=euros(pf["capital"]), anos=anos_txt(pf["anos"]), tasa=tasa_txt(pf["tasa"]))

    def cancelar(self, pf):
        """Romperlo antes de tiempo: vuelve el dinero menos la penalización. Los intereses ya cobrados no se devuelven."""
        if pf not in self.lista() or pf.get("vencido") or self.p.sis.riesgo_banco.bloqueado(pf):
            return ""
        pen = penalizacion(self.p, pf)
        self.lista().remove(pf)
        self.j.banco += int(pf["capital"]) - pen
        self.p.son("caja", cat="interfaz")
        return AJ.frase("frases_cancelar", penalizacion=euros(pen), euros=euros(int(pf["capital"]) - pen))

    # ------------------------------------------------------------------ los textos
    def dara_txt(self, capital, anos, pago):
        """Lo que da al día ese plazo y lo que daría ese mismo dinero en la cuenta."""
        cuenta = en_cuenta(self.p, capital)
        da = tr("Da unos {euros} al día, ya quitada la retención").format(euros=euros(int(round(al_dia(self.p, capital, anos, pago)))))
        if cuenta <= 0:
            return da + tr("; en la cuenta, ese mismo dinero no daría nada.")
        return da + tr("; en la cuenta, ese mismo dinero daría {euros}.").format(euros=euros(cuenta))

    def plazo_txt(self, pf):
        base = tr("{capital} a {anos} al {tasa} por ciento, intereses {pago}").format(
            capital=euros(pf["capital"]), anos=anos_txt(pf["anos"]), tasa=tasa_txt(pf["tasa"]), pago=pago_txt(pf["pago"]))
        if self.p.sis.riesgo_banco.bloqueado(pf):
            return tr("{plazo}: congelado por el banco hasta el día {dia}; te ha dado {euros}").format(
                plazo=base, dia=self.p.sis.riesgo_banco.st().hasta, euros=euros(int(pf.get("cobrado", 0))))
        if pf.get("vencido"):
            return tr("{plazo}: vencido, esperando a que lo cobres o lo renueves").format(plazo=base)
        quedan = vence(pf) - int(self.p.dia)
        return tr("{plazo}: vence dentro de {n} días; te ha dado {euros}").format(plazo=base, n=max(0, quedan), euros=euros(int(pf.get("cobrado", 0))))

    def resumen_txt(self):
        n = len(self.lista())
        if not n:
            return tr("Plazos fijos: ninguno")
        return tr("Plazos fijos: {n}, con {euros}").format(n=n, euros=euros(self.en_plazos()))

    # ------------------------------------------------------------------ los menús
    def opciones_banco(self):
        """La entrada del banco. Nada en un servidor; con la opción en no, solo si aún te queda alguno por devolver."""
        if self.p.en_servidor or ((modo(self.p) == "no" or not HL.intereses(self.p)) and not self.lista()):
            return []
        return [Opcion(lambda: self.resumen_txt(), self.menu, ayuda=tr(
            "Dejas una parte del dinero de tu cuenta quieta de uno a cinco años del juego a cambio de más interés que en la cuenta, que te pagan cada mes, cada trimestre o "
            "al año. El año del juego son las cuatro estaciones; un trimestre, una estación, y un mes, la doceava parte del año. Si lo rompes antes de tiempo, pagas una "
            "penalización. Intro para ver tus plazos y firmar uno."))]

    def menu(self):
        app = self.p.app

        def ops():
            lista = [Opcion((lambda pf=pf: self.plazo_txt(pf)), (lambda pf=pf: self._menu_plazo(pf, m)),
                            ayuda=tr("Intro para cobrarlo o renovarlo si ha vencido, o para romperlo antes de tiempo.")) for pf in self.lista()]
            if self.si() and HL.intereses(self.p):
                lista.append(Opcion(tr("Firmar un plazo fijo"), lambda: self._pedir_capital(m), ayuda=tr(
                    "Eliges cuánto dinero de tu cuenta, de {minimo} en adelante, a cuántos años y cada cuánto te pagan los intereses. El banco admite hasta {tope} entre todos "
                    "tus plazos y {n} plazos a la vez. Da siempre más que ese mismo dinero en la cuenta, ya quitada la retención del {ret} por ciento para Hacienda: del {t1} por "
                    "ciento más a un año al {t2} por ciento más a cinco. Antes de firmar te dice cuánto da al día y qué riesgo tiene. Romperlo antes de tiempo cuesta los "
                    "intereses de {meses} meses del juego.").format(
                    minimo=euros(AJ.entero("minimo")), tope=euros(AJ.entero("maximo_total")), n=AJ.entero("maximo_plazos"),
                    t1=tasa_txt(prima(self.p, AJ.entero("anos_min"), "anual")), t2=tasa_txt(prima(self.p, AJ.entero("anos_max"), "anual")),
                    ret=AJ.entero("retencion_pct"), meses=AJ.entero("penalizacion_meses"))))
            lista += self.p.sis.riesgo_banco.opciones_banco()
            lista.append(Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve atrás. También sirve Escape.")))
            return lista
        m = Menu(app, tr("Plazos fijos"), ops)
        app.abrir(m)
        return m

    def _menu_plazo(self, pf, padre):
        app = self.p.app

        def hacer(f):
            def g():
                frase = f(pf)
                app.cerrar(sub)
                padre.refrescar(False)
                if frase:
                    app.decir(frase, True)
            return g
        if self.p.sis.riesgo_banco.bloqueado(pf):
            ops = [Opcion(self.p.sis.riesgo_banco.motivo(), ayuda=tr("Hasta ese día no se puede cobrar, romper ni renovar. El dinero de tu cuenta está a salvo."))]
        elif pf.get("vencido"):
            ops = [Opcion(tr("Cobrarlo: vuelven a tu cuenta {euros}").format(euros=euros(pf["capital"])), hacer(self.cobrar), callado=True,
                          ayuda=tr("El dinero vuelve a tu cuenta y el plazo se cierra."))]
            if self.si() and HL.intereses(self.p):
                ops.append(Opcion(tr("Renovarlo por {anos} más, al {tasa} por ciento").format(anos=anos_txt(pf["anos"]), tasa=tasa_txt(tasa(self.p, pf["anos"], pf["pago"], pf["capital"]))),
                                  hacer(self.renovar), callado=True, ayuda=" ".join(t for t in (
                                      tr("El mismo dinero, otra vez a plazo fijo por los mismos años, al interés de hoy."),
                                      self.dara_txt(pf["capital"], pf["anos"], pf["pago"]), self.p.sis.riesgo_banco.aviso_txt(pf["anos"] * dias_ano())) if t)))
        else:
            pen = penalizacion(self.p, pf)
            ops = [Opcion(tr("Romperlo antes de tiempo: te cuesta {pen} y vuelven a tu cuenta {euros}").format(pen=euros(pen), euros=euros(int(pf["capital"]) - pen)),
                          lambda: self._confirmar_cancelar(pf, sub, padre), ayuda=tr("Recuperas el dinero ahora, menos la penalización. Los intereses ya cobrados son tuyos."))]
        ops.append(Opcion(tr("Volver"), lambda: app.cerrar(sub), ayuda=tr("Vuelve atrás. También sirve Escape.")))
        sub = Menu(app, self.plazo_txt(pf), ops)
        app.abrir(sub)

    def _confirmar_cancelar(self, pf, sub, padre):
        app = self.p.app

        def si():
            app.cerrar(conf)
            app.cerrar(sub)
            frase = self.cancelar(pf)
            padre.refrescar(False)
            app.decir(frase, True)
        conf = Menu(app, tr("¿Seguro que rompes el plazo fijo? Te cuesta {pen}.").format(pen=euros(penalizacion(self.p, pf))), [
            Opcion(tr("No, lo dejo como está"), lambda: app.cerrar(conf), ayuda=tr("El plazo sigue hasta que venza.")),
            Opcion(tr("Sí, romperlo"), si, callado=True, ayuda=tr("Pagas la penalización y el resto vuelve a tu cuenta."))])
        app.abrir(conf)

    def _pedir_capital(self, padre):
        app = self.p.app

        def hecho(n):
            motivo = self.por_que_no(n)
            if motivo:
                app.son("error")
                app.decir(motivo, True)
                return
            self._elegir_anos(n, padre)
        pedir_numero(app, tr("¿Cuánto dinero de tu cuenta dejas a plazo fijo? En la cuenta hay {euros}. Escribe los euros y pulsa Intro").format(euros=euros(self.j.banco)), hecho)

    def _elegir_anos(self, capital, padre):
        app = self.p.app

        def elegir(anos):
            return lambda: (app.cerrar(m), self._elegir_pago(capital, anos, padre))
        ops = [Opcion(tr("A {anos}: unos {euros} al día, el {tasa} por ciento al año").format(
            anos=anos_txt(a), euros=euros(int(round(al_dia(self.p, capital, a, "anual")))), tasa=tasa_txt(tasa(self.p, a, "anual", capital))), elegir(a),
                      ayuda=tr("{dias} días del juego. Cuanto más largo, más interés, pero más tiempo sin poder tocar ese dinero sin penalización.").format(dias=a * dias_ano()))
               for a in range(AJ.entero("anos_min"), AJ.entero("anos_max") + 1)]
        m = Menu(app, tr("¿A cuántos años? {euros}. En la cuenta, ese dinero te da {cuenta} al día").format(euros=euros(capital), cuenta=euros(en_cuenta(self.p, capital))), ops)
        app.abrir(m)

    def _elegir_pago(self, capital, anos, padre):
        app = self.p.app

        def elegir(pago):
            return lambda: (app.cerrar(m), self._confirmar(capital, anos, pago, padre))
        ops = [Opcion(tr("Intereses {pago}: el {tasa} por ciento al año").format(pago=pago_txt(pg), tasa=tasa_txt(tasa(self.p, anos, pg, capital))), elegir(pg),
                      ayuda=tr("Un mes del juego es la doceava parte del año, unos dos días y medio; un trimestre, una estación. Cuanto más a menudo te pagan, un poco menos de interés."))
               for pg in ("mensual", "trimestral", "anual")]
        m = Menu(app, tr("¿Cada cuánto te pagan los intereses? {euros} a {anos}").format(euros=euros(capital), anos=anos_txt(anos)), ops)
        app.abrir(m)

    def _confirmar(self, capital, anos, pago, padre):
        """Lo último antes de firmar: cuánto da al día frente a la cuenta y qué riesgo tiene."""
        app = self.p.app

        def firmar():
            _, frase = self.contratar(capital, anos, pago)
            app.cerrar(m)
            padre.refrescar(False)
            app.decir(frase, True)
        cuenta = " ".join(t for t in (self.dara_txt(capital, anos, pago), self.p.sis.riesgo_banco.aviso_txt(int(anos) * dias_ano())) if t)
        m = Menu(app, tr("{euros} a {anos}. {cuenta} ¿Firmas?").format(euros=euros(capital), anos=anos_txt(anos), cuenta=cuenta), [
            Opcion(tr("Firmar el plazo fijo"), firmar, callado=True, ayuda=cuenta),
            Opcion(tr("No firmar"), lambda: app.cerrar(m), ayuda=tr("El dinero se queda en tu cuenta."))])
        app.abrir(m)


def opciones(lista_p):
    return [lista_p("plazos_fijos", tr("Plazos fijos del banco"),
                    {"realistas": tr("realistas"), "generosos": tr("generosos"), "no": tr("no")},
                    tr("En el banco, dejar una parte del dinero de tu cuenta quieta de uno a cinco años del juego a cambio de más interés. El año del juego son las cuatro "
                       "estaciones; un trimestre, una estación, y un mes, la doceava parte del año. Los intereses llegan a tu cuenta cada mes, cada trimestre o al año, "
                       "con una retención para Hacienda, y al vencer cobras el dinero o lo renuevas; romperlo antes de tiempo cuesta los intereses de unos meses. Da siempre más "
                       "que ese mismo dinero en la cuenta, ya quitada la retención, y más cuanto más largo: con realistas, que es lo de serie, del {t1} por ciento más a un año al {t2} "
                       "por ciento más a cinco, hasta {tope} entre todos tus plazos. Con generosos, la mitad más de ventaja y la mitad de penalización. Con no, el "
                       "banco no los ofrece y te devuelve los que tuvieras, sin penalización. El dinero sale de tu cuenta y vuelve a ella, así que no cuenta para el "
                       "tope diario de ingresos. En un servidor en línea no hay plazos fijos: el dinero del banco lo lleva el servidor.").format(
                        t1=tasa_txt(AJ("prima_base")), t2=tasa_txt(AJ("prima_base") + (AJ.entero("anos_max") - AJ.entero("anos_min")) * AJ("prima_por_ano")),
                        tope=euros(AJ.entero("maximo_total"))))]
