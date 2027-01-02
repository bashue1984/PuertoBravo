"""El riesgo del banco: una posibilidad muy pequeña de que el banco tenga problemas mientras tienes dinero a plazo fijo.
Opción «riesgo_banco» (Opciones, Vida, reputación y consecuencias, junto a los plazos fijos): raro (lo de serie), a_veces o no.

Cómo va:

- Solo afecta al dinero a plazo fijo (plazos_fijos.py) y solo a los plazos que se firmaron con el aviso: el banco lo dice
  al contratar, con las probabilidades de ese plazo. Los de antes de que hubiera riesgo no se tocan hasta que se renuevan. La
  cuenta corriente está siempre cubierta.
- Nunca pasa de golpe. Primero hay unos días de rumores en las noticias y en el móvil: se puede romper el plazo con su
  penalización, o esperar. La mitad de las veces se queda en un susto.
- Si no, o bien el banco retiene los plazos unos días (no se cobran, ni se rompen, ni pagan; luego paga lo atrasado), o
  bien quiebra: otro banco se queda con las oficinas, el fondo de garantía devuelve entero lo que tuvieras a plazo hasta
  una cantidad, y de lo que pase de ahí se pierde una parte.
- Con «no», nunca pasa nada, y si había algo en marcha se acaba esa medianoche.

En un servidor en línea no hay plazos fijos, así que tampoco esto. El estado va en j.riesgo_banco
(estado_evolucion.EstadoRiesgoBanco); los números y las frases, en los datos (evolucion.json, sección riesgo_banco).
"""
import random

from .ajustes import Ajustes
from .formato import euros
from .i18n import tr
from .menus import Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("riesgo_banco", {
    "raro_dia": 0.05, "a_veces_dia": 0.25, "rumores_min": 3, "rumores_max": 6, "susto_pct": 50, "quiebra_pct": 15,
    "retencion_min": 5, "retencion_max": 12, "fondo_min": 4, "fondo_max": 9, "garantia": 50000, "quita_min": 10, "quita_max": 30, "descanso": 56,
}, {
    "frases_rumor": [tr("Corren rumores sobre la salud del banco de la comarca. La dirección dice que todo está en orden."),
                     tr("Varios clientes sacan sus ahorros del banco tras un informe que pone en duda sus cuentas."),
                     tr("El banco de la comarca aplaza la presentación de sus cuentas. Los clientes preguntan y nadie contesta.")],
    "frases_rumor_sigue": [tr("Sigue habiendo cola en la puerta del banco. Mañana se reúne el consejo."),
                           tr("El banco pide calma a sus clientes por segunda vez esta semana."),
                           tr("Un antiguo director dice que el banco prestó más de lo que debía.")],
    "frases_susto": [tr("El banco publica sus cuentas y están sanas: los rumores eran eso, rumores.")],
    "frases_retencion": [tr("El banco congela los plazos fijos mientras ordena sus cuentas: no se pueden cobrar ni romper hasta el día {dia}. Las cuentas corrientes funcionan.")],
    "frases_fin_retencion": [tr("El banco descongela los plazos fijos: vuelven a pagar, con los intereses atrasados.")],
    "frases_quiebra": [tr("El banco ha quebrado. Otro banco se queda con sus oficinas y con las cuentas corrientes, que están a salvo. "
                          "El fondo de garantía devolverá los plazos fijos el día {dia}.")],
    "frases_devuelto": [tr("El fondo de garantía te devuelve a la cuenta tus plazos fijos enteros: {euros}.")],
    "frases_quita": [tr("El fondo de garantía cubre {garantia} de tus plazos fijos; de lo demás pierdes {perdido}. Vuelven a tu cuenta {euros}.")],
}, cero=("raro_dia", "a_veces_dia", "susto_pct", "quiebra_pct", "garantia", "quita_min", "quita_max", "descanso"))

MODOS = ("raro", "a_veces", "no")
RUMORES, RETENIDO, QUIEBRA = "rumores", "retenido", "quiebra"


def modo(p):
    v = p.cfg["riesgo_banco"]
    return v if v in MODOS else "raro"


def al_dia(p):
    """La probabilidad de que una medianoche empiecen los rumores, en por ciento."""
    return {"raro": AJ("raro_dia"), "a_veces": AJ("a_veces_dia")}.get(modo(p), 0.0)


def probabilidades(p, dias):
    """(algún problema, quiebra) a lo largo de un plazo de esos días, en por ciento. Un susto no cuenta como problema."""
    grave = max(0.0, 1 - AJ("susto_pct") / 100.0)
    quiebra = min(grave, AJ("quiebra_pct") / 100.0)
    d = min(1.0, al_dia(p) / 100.0)
    return (100 * (1 - (1 - d * grave) ** dias), 100 * (1 - (1 - d * quiebra) ** dias))


def pct_txt(n):
    """Un tanto por ciento pequeño, dicho: «menos del 1 por ciento» o «el 3 por ciento»."""
    return tr("menos del 1 por ciento") if n < 1 else tr("el {n} por ciento").format(n=int(round(n)))


@registrar
class RiesgoBanco(Subsistema):
    nombre = "riesgo_banco"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)

    def st(self):
        return self.j.riesgo_banco

    def expuestos(self):
        """Los plazos que se firmaron sabiendo que había riesgo."""
        return [pf for pf in self.j.plazos_fijos.lista if pf.get("riesgo")]

    def bloqueado(self, pf):
        """¿Está ese plazo parado por el banco? Ni paga, ni se cobra, ni se rompe."""
        return bool(pf.get("riesgo")) and self.st().fase in (RETENIDO, QUIEBRA)

    def motivo(self):
        """Por qué el banco no firma ni devuelve plazos ahora, o cadena vacía."""
        if self.st().fase == RETENIDO:
            return tr("El banco tiene congelados los plazos fijos hasta el día {dia}.").format(dia=self.st().hasta)
        if self.st().fase == QUIEBRA:
            return tr("El banco ha quebrado: el fondo de garantía devuelve los plazos fijos el día {dia}.").format(dia=self.st().hasta)
        return ""

    def aviso_txt(self, dias):
        """Lo que dice el banco del riesgo antes de firmar, o cadena vacía con la opción en no."""
        if al_dia(self.p) <= 0:
            return ""
        alguno, quiebra = probabilidades(self.p, dias)
        return tr("Riesgo: {alguno} de que en ese tiempo el banco tenga problemas y congele los plazos unos días, y {quiebra} de que quiebre. Si quiebra, el fondo de garantía "
                  "devuelve enteros hasta {garantia} entre todos tus plazos, y de lo que pase de ahí se pierde del {q1} al {q2} por ciento. Antes habría rumores en las noticias.").format(
            alguno=pct_txt(alguno), quiebra=pct_txt(quiebra), garantia=euros(AJ.entero("garantia")), q1=AJ.entero("quita_min"), q2=AJ.entero("quita_max"))

    # ------------------------------------------------------------------ las noticias
    def titulares(self):
        """Lo que cuenta El Faro Noticias mientras dura (extras2.noticia): el doble, para que se oiga a tiempo."""
        st = self.st()
        return [st.titular] * 2 if st.titular and st.fase and not self.p.en_servidor else []

    def _noticia(self, texto):
        """Un titular: al móvil, a la voz y a la radio de noticias."""
        p = self.p
        self.st().titular = texto
        aviso = tr("El Faro Noticias. ") + texto
        p.son("movil", cat="interfaz", vol=0.5)
        p.sis.movil.notificar(aviso)
        p.decir(aviso)

    # ------------------------------------------------------------------ a medianoche
    def _hasta(self, dia, minimo, maximo):
        a, b = sorted((AJ.entero(minimo), AJ.entero(maximo)))
        self.st().hasta = int(dia) + random.randint(max(1, a), max(1, b))

    def _terminar(self, dia):
        st = self.st()
        st.fase, st.titular = "", ""
        st.descanso = int(dia) + AJ.entero("descanso")

    def _al_dia(self, dia):
        p, st, dia = self.p, self.st(), int(dia)
        if p.en_servidor:
            return
        if modo(p) == "no" or not self.expuestos():              # sin riesgo, o sin nada a plazo: se acaba sin consecuencias
            if st.fase:
                self._terminar(dia)
            return
        if not st.fase:
            if dia >= st.descanso and random.random() * 100 < al_dia(p):
                st.fase = RUMORES
                self._hasta(dia, "rumores_min", "rumores_max")
                self._noticia(AJ.frase("frases_rumor") + " " + tr("Tienes {euros} a plazo fijo.").format(euros=euros(self._total())))
        elif dia < st.hasta:
            if st.fase == RUMORES:
                self._noticia(AJ.frase("frases_rumor_sigue"))
        elif st.fase == RUMORES:
            self._desenlace(dia)
        elif st.fase == RETENIDO:
            self._terminar(dia)
            self._noticia(AJ.frase("frases_fin_retencion"))
        else:
            self._fondo(dia)

    def _total(self):
        return sum(int(pf["capital"]) for pf in self.expuestos())

    def _desenlace(self, dia):
        n = random.random() * 100
        if n < AJ("susto_pct"):
            self._terminar(dia)
            self._noticia(AJ.frase("frases_susto"))
        elif n < AJ("susto_pct") + AJ("quiebra_pct"):
            self.st().fase = QUIEBRA
            self._hasta(dia, "fondo_min", "fondo_max")
            self._noticia(AJ.frase("frases_quiebra", dia=self.st().hasta))
        else:
            self.st().fase = RETENIDO
            self._hasta(dia, "retencion_min", "retencion_max")
            self._noticia(AJ.frase("frases_retencion", dia=self.st().hasta))

    def _fondo(self, dia):
        """El fondo de garantía devuelve los plazos: enteros hasta la garantía y, de lo que pase, menos la quita. Los
        intereses que el banco debía van con ellos."""
        p, j = self.p, self.j
        total = self._total()
        debidos = sum(p.sis.plazos_fijos.pendiente(pf) for pf in self.expuestos())
        a, b = sorted((AJ("quita_min"), AJ("quita_max")))
        cubierto = min(total, AJ.entero("garantia"))
        perdido = int(round((total - cubierto) * min(100.0, random.uniform(a, b)) / 100.0))
        j.plazos_fijos.lista[:] = [pf for pf in j.plazos_fijos.lista if not pf.get("riesgo")]
        vuelve = total - perdido + debidos
        j.banco += vuelve
        self._terminar(dia)
        p.son("caja", cat="interfaz")
        frase = (AJ.frase("frases_quita", garantia=euros(cubierto), perdido=euros(perdido), euros=euros(vuelve)) if perdido
                 else AJ.frase("frases_devuelto", euros=euros(vuelve)))
        p.sis.movil.notificar(frase)
        p.decir(frase)

    # ------------------------------------------------------------------ en el banco
    def opciones_banco(self):
        """Cómo está el banco, en el menú de los plazos fijos."""
        if al_dia(self.p) <= 0 and not self.st().fase:
            return []

        def texto():
            st = self.st()
            if st.fase == RUMORES:
                return tr("Cómo está el banco: hay rumores de que tiene problemas")
            return tr("Cómo está el banco: {motivo}").format(motivo=self.motivo()) if st.fase else tr("Cómo está el banco: tranquilo")
        return [Opcion(texto, ayuda=tr(
            "Es muy raro, pero un banco puede tener problemas. Antes lo cuentan las noticias durante unos días, y puedes romper tus plazos fijos pagando la penalización, o esperar: "
            "la mitad de las veces se queda en rumores. Si no, congela los plazos unos días y luego paga lo atrasado o, más raro todavía, quiebra: el fondo de garantía te devuelve "
            "enteros hasta {garantia}, y de lo que pase de ahí pierdes una parte. El dinero de tu cuenta está siempre a salvo.").format(garantia=euros(AJ.entero("garantia"))))]


def opciones(lista_p, Depende):
    return [lista_p("riesgo_banco", tr("Que el banco pueda tener problemas"),
                    {"raro": tr("muy rara vez"), "a_veces": tr("de vez en cuando"), "no": tr("nunca")},
                    tr("Solo cuenta para el dinero que tengas a plazo fijo; el de la cuenta está siempre a salvo. El banco te dice la probabilidad antes de firmar. Primero hay unos días de "
                       "rumores en las noticias y en el móvil, y puedes romper el plazo a tiempo; la mitad de las veces no pasa nada más. Si pasa, congela los plazos unos días y luego paga lo "
                       "atrasado o, más raro, quiebra: el fondo de garantía devuelve enteros hasta {garantia} entre todos tus plazos, y de lo demás se pierde del {q1} al {q2} por ciento. Con muy "
                       "rara vez, que es lo de serie, empiezan los rumores {d1} de cada diez mil días. Con de vez en cuando, {d2}. Con nunca, los plazos fijos no tienen ningún riesgo. Los plazos "
                       "que ya tenías firmados sin este aviso no corren riesgo hasta que los renueves.").format(
                        garantia=euros(AJ.entero("garantia")), q1=AJ.entero("quita_min"), q2=AJ.entero("quita_max"), d1=int(round(AJ("raro_dia") * 100)), d2=int(round(AJ("a_veces_dia") * 100))),
                    depende=Depende("plazos_fijos", cuando=lambda c: c["plazos_fijos"] != "no"))]
