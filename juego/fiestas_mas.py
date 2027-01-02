"""Lo que se vive en las fiestas que faltaban (1.8.6, issue 141). Las fiestas en sí (su día, su sitio, su ambiente y sus
frases) están en los datos, en fiestas_calendario de mundo_cuenta.json, como todas (fiestas.py). Aquí, lo que haces en
ellas, en el móvil, en «Lo de hoy, que es fiesta», solo el día que toca:

- Navidad: la cena de Nochebuena con los tuyos (tu pareja, tus hijos y la tía Encarna); los regalos; y el sorteo de
  Navidad, con sus décimos, que se compran los días de antes y se sortean al mediodía de Navidad.
- El día de los enamorados: una cena con tu pareja; si tienes pareja y lo dejas pasar, se nota.
- El día del padre y el de la madre: si tienes hijos, te despiertan con un regalo hecho por ellos.
- La Semana Santa: la procesión de San Telmo (su ambiente y su gente, en los datos).
- La Noche de las Calabazas: los niños disfrazados llaman a tu puerta pidiendo caramelos, si estás en casa.
- Todos los Santos: llevar flores a la tumba de tu padre, en el cementerio.

Opción «Lo que se vive en las fiestas» (Opciones, El tiempo, las noticias y las fiestas): sí o no; necesita las fiestas
del calendario. Subsistema p.sis.fiestas_mas; el estado en j.fiestas_mas (estado_evolucion.py).
"""
import random

from . import contenido, familia_origen as FO, padre_vivo
from .i18n import tr
from .ajustes import Ajustes
from .subsistemas import Subsistema, registrar
from .menus import Menu, Opcion
from .formato import euros
from . import fiestas

AJ = Ajustes("fiestas_mas", {
    "cena_animo": 15, "cena_afinidad": 6, "cena_carino": 8, "regalo_precio": 60, "regalo_afinidad": 5, "regalo_carino": 6,
    "decimo": 20, "decimos_max": 10, "premio_gordo": 400000, "premio_segundo": 125000, "premio_pequeno": 200, "gordo_pct": 0.5,
    "segundo_pct": 1.5, "pequeno_pct": 12, "reintegro_pct": 10, "venta_dias": 6,
    "enamorados_precio": 90, "enamorados_afinidad": 10, "olvido_afinidad": 6, "dia_hijos_animo": 10,
    "flores_precio": 15, "flores_animo": 8, "caramelos_precio": 10, "caramelos_prestigio": 1, "broma_animo": 3,
}, {
    "frases_cena": [tr("Cenáis juntos en Nochebuena: {quien}. Risas, la tele de fondo y algún recuerdo que emociona.")],
    "frases_cena_solo": [tr("Cenas solo en Nochebuena. Se hace largo.")],
    "frases_regalos": [tr("Repartes los regalos: {quien}. Las caras lo dicen todo.")],
    "frases_decimo": [tr("Compras un décimo para el sorteo de Navidad: el {numero}. Ya tienes {n}.")],
    "frases_sorteo_gordo": [tr("¡El {numero}! ¡Te ha tocado el premio gordo del sorteo de Navidad: {euros}!")],
    "frases_sorteo_premio": [tr("En el sorteo de Navidad, tu {numero} tiene premio: {euros}.")],
    "frases_sorteo_nada": [tr("Ha sido el sorteo de Navidad. Ninguno de tus décimos ha tenido suerte; lo importante es la salud.")],
    "frases_enamorados": [tr("Una cena a la luz de las velas con {n}. Brindáis por lo vuestro.")],
    "frases_olvido": [tr("Ha pasado el día de los enamorados y no has tenido ni un detalle con {n}. Se ha dado cuenta.")],
    "frases_dia_hijos": [tr("{n} te despierta con un dibujo hecho a mano: «Para el mejor del mundo». Se te hace un nudo en la garganta."),
                         tr("{n} te despierta con un dibujo hecho a mano: «Para la mejor del mundo». Se te hace un nudo en la garganta.")],
    "frases_flores": [tr("Dejas unas flores en la tumba de tu padre y te quedas un rato. Le cuentas cómo te va.")],
    "frases_caramelos_piden": [tr("Llaman a la puerta: tres niños disfrazados gritan «¡Caramelo o broma!».")],
    "frases_caramelos_das": [tr("Les das un puñado de caramelos y se van dando saltos. El barrio lo nota.")],
    "frases_caramelos_no": [tr("Les dices que no tienes. Al rato oyes un huevo estrellarse contra tu puerta.")],
}, cero=("gordo_pct", "segundo_pct", "pequeno_pct", "reintegro_pct", "caramelos_prestigio", "broma_animo", "olvido_afinidad"))

_AZAR = random.Random()                                         # sus tiradas no tocan el azar del resto del juego


def _cfg(p, k, serie):
    try:
        return p.cfg[k]
    except (KeyError, TypeError, AttributeError):
        return serie


@registrar
class FiestasMas(Subsistema):
    nombre = "fiestas_mas"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._al_dia)
        eventos.escuchar("tiempo", self._al_tiempo)

    def activo(self):
        p = self.p
        try:
            return _cfg(p, "fiestas_mas", True) is not False and p.fi_activo()
        except (AttributeError, TypeError):
            return False

    def st(self):
        return self.j.fiestas_mas

    def fiesta(self, ident):
        return next((f for f in fiestas.FIESTAS if f["id"] == ident), None)

    def es_hoy(self, ident, dia=None):
        f = self.fiesta(ident)
        return f is not None and self.p.fi_es_dia(f, self.p.dia if dia is None else dia)

    def dias_hasta(self, ident, horizonte=10):
        f = self.fiesta(ident)
        d = self.p.fi_proximo(f, horizonte) if f is not None else None
        return None if d is None else d - self.p.dia

    def hecho(self, que):
        return self.st().hecho.get(que) == self.p.dia

    def marcar(self, que):
        self.st().hecho[que] = self.p.dia

    # ------------------------------------------------------------------ los tuyos
    def _pareja(self):
        p = self.p
        pid = p.j.pareja
        pers = p.persona_social(pid) if pid and hasattr(p, "persona_social") else None
        return pid, pers

    def _hijos(self):
        fam = self.p.j.familia if isinstance(getattr(self.p.j, "familia", None), dict) else {}
        return [h for h in (fam.get("hijos") or []) if isinstance(h, dict) and h.get("nombre")]

    def _carino(self, h, n):
        h["carino"] = max(0.0, min(100.0, float(h.get("carino", 50)) + n))

    # ------------------------------------------------------------------ la Navidad
    def cena(self):
        p = self.p
        if self.hecho("cena"):
            return tr("Esta Nochebuena ya habéis cenado.")
        self.marcar("cena")
        quien = []
        pid, pers = self._pareja()
        if pers:
            quien.append(pers["nombre"])
            p.sumar_afinidad(pid, AJ.entero("cena_afinidad"))
        for h in self._hijos():
            quien.append(h["nombre"])
            self._carino(h, AJ.entero("cena_carino"))
        quien.append("Encarna" if FO.sin_titulo_encarna(p) else tr("la tía Encarna"))
        quien += p.sis.familia_prota.para_la_cena()              # y la tuya, si estáis bien (familia_prota.py)
        p.pasar_horas(3)
        p.son("comer", cat="interfaz")
        p.cambiar_animo(AJ.entero("cena_animo") if len(quien) > 1 else AJ.entero("cena_animo") // 2)
        return AJ.frase("frases_cena", quien=", ".join(quien))

    def regalos(self):
        p = self.p
        if self.hecho("regalos"):
            return tr("Los regalos de Navidad ya están dados.")
        pid, pers = self._pareja()
        hijos = self._hijos()
        n = (1 if pers else 0) + len(hijos)
        if not n:
            return tr("No tienes a quién hacer regalos este año.")
        if not p.pagar(AJ.entero("regalo_precio") * n):
            return ""
        self.marcar("regalos")
        quien = []
        if pers:
            p.sumar_afinidad(pid, AJ.entero("regalo_afinidad"))
            quien.append(pers["nombre"])
        for h in hijos:
            self._carino(h, AJ.entero("regalo_carino"))
            quien.append(h["nombre"])
        p.son("cumple_fiesta", cat="interfaz")
        return AJ.frase("frases_regalos", quien=", ".join(quien))

    def comprar_decimo(self):
        p, st = self.p, self.st()
        if len(st.decimos) >= AJ.entero("decimos_max"):
            return tr("Ya tienes {n} décimos: suficientes para este año.").format(n=len(st.decimos))
        if not p.pagar(AJ.entero("decimo")):
            return ""
        numero = "{:05d}".format(_AZAR.randrange(100000))
        st.decimos.append(numero)
        p.son("caja", cat="interfaz")
        return AJ.frase("frases_decimo", numero=numero, n=len(st.decimos))

    def sorteo(self, azar=_AZAR):
        """El mediodía de Navidad: el sorteo de tus décimos."""
        p, st = self.p, self.st()
        if not st.decimos:
            return ""
        total, frases = 0, []
        for numero in st.decimos:
            t = azar.random() * 100
            if t < AJ("gordo_pct"):
                n, clave = AJ.entero("premio_gordo"), "frases_sorteo_gordo"
            elif t < AJ("gordo_pct") + AJ("segundo_pct"):
                n, clave = AJ.entero("premio_segundo"), "frases_sorteo_premio"
            elif t < AJ("gordo_pct") + AJ("segundo_pct") + AJ("pequeno_pct"):
                n, clave = AJ.entero("premio_pequeno"), "frases_sorteo_premio"
            elif t < AJ("gordo_pct") + AJ("segundo_pct") + AJ("pequeno_pct") + AJ("reintegro_pct"):
                n, clave = AJ.entero("decimo"), "frases_sorteo_premio"
            else:
                continue
            total += n
            frases.append(AJ.frase(clave, numero=numero, euros=euros(n)))
        st.decimos = []
        if not total:
            return AJ.frase("frases_sorteo_nada")
        contenido.ingreso(p, "fiestas", total)      # en un servidor que lo tiene en privado, se justifica (contenido.py)
        p.j.banco += total
        p.j.stats["loteria_navidad"] = p.j.stats.get("loteria_navidad", 0) + total
        p.son("dinero", cat="interfaz")
        return " ".join(frases)

    # ------------------------------------------------------------------ los demás días
    def enamorados(self):
        p = self.p
        pid, pers = self._pareja()
        if not pers:
            return tr("No tienes pareja con quien celebrarlo.")
        if self.hecho("enamorados"):
            return tr("Hoy ya habéis tenido vuestra cena.")
        if not p.pagar(AJ.entero("enamorados_precio")):
            return ""
        self.marcar("enamorados")
        p.sumar_afinidad(pid, AJ.entero("enamorados_afinidad"))
        p.pasar_horas(2)
        p.son("tomar_copa", cat="interfaz")
        return AJ.frase("frases_enamorados", n=pers["nombre"])

    def flores(self):
        p = self.p
        if self.hecho("flores"):
            return tr("Hoy ya has llevado flores.")
        if not p.pagar(AJ.entero("flores_precio")):
            return ""
        self.marcar("flores")
        p.cambiar_animo(AJ.entero("flores_animo"))
        p.pasar_horas(1)
        return padre_vivo.frase(p.j, AJ, "frases_flores")

    def _en_cementerio(self):
        l = self.p.lugar_cercano(25) if hasattr(self.p, "lugar_cercano") else None
        return l is not None and l.id == "cementerio"

    def _en_casa(self):
        l = getattr(self.p, "_local", None) or (self.p.lugar_cercano(10) if hasattr(self.p, "lugar_cercano") else None)
        return l is not None and l.id in self.p.j.propiedades and getattr(l, "tipo", "") == "casa"

    def opciones_movil(self, Opcion_, refrescar):
        if not self.activo():
            return []
        p = self.p
        ops = []

        def hacer(fn):
            def g():
                t = fn()
                if t:
                    p.app.decir(t, True)
                refrescar()
            return g
        hora = int(p.reloj // 60) % 24
        if self.es_hoy("navidad") and hora >= 18:
            ayuda = (tr("Cenas con Encarna y las personas cercanas. Pasan tres horas.") if FO.sin_titulo_encarna(p)
                     else tr("Tu pareja, tus hijos y la tía Encarna. Sube el ánimo y os acerca. Pasan tres horas."))
            ops.append(Opcion_(tr("Nochebuena: cenar con los tuyos"), hacer(self.cena), ayuda=ayuda))
            ops.append(Opcion_(tr("Nochebuena: dar los regalos, {e} por persona").format(e=euros(AJ.entero("regalo_precio"))), hacer(self.regalos),
                               ayuda=tr("Personas cercanas") if FO.sin_parentesco(p) else tr("A tu pareja y a tus hijos. Os acerca.")))
        d = self.dias_hasta("navidad", AJ.entero("venta_dias"))
        if d is not None and 0 <= d <= AJ.entero("venta_dias") and not (d == 0 and hora >= 12):
            ops.append(Opcion_(lambda: tr("Comprar un décimo del sorteo de Navidad: {e}. Tienes {n}").format(e=euros(AJ.entero("decimo")), n=len(self.st().decimos)),
                               hacer(self.comprar_decimo), ayuda=tr("Se sortea el mediodía de Navidad. El premio gordo es muy raro, pero alguno toca.")))
        if self.es_hoy("san_valentin") and self._pareja()[1]:
            ops.append(Opcion_(tr("El día de los enamorados: una cena con {n}, {e}").format(n=self._pareja()[1]["nombre"], e=euros(AJ.entero("enamorados_precio"))),
                               hacer(self.enamorados), ayuda=tr("Os acerca mucho. Si lo dejas pasar, se nota.")))
        if self.es_hoy("todos_santos") and self._en_cementerio() and not FO.sin_parentesco(p):
            ops.append(Opcion_((tr("Llevar flores a la tumba de tu abuelo: {e}") if padre_vivo.vivo(p.j) else tr("Llevar flores a la tumba de tu padre: {e}")).format(e=euros(AJ.entero("flores_precio"))), hacer(self.flores),
                               ayuda=tr("Un rato con él. Te hace bien.")))
        return ops

    # ------------------------------------------------------------------ lo que pasa solo
    def _al_tiempo(self, minutos, dt=0.0):
        if not minutos or not self.activo():
            return
        p, st = self.p, self.st()
        hora = int(p.reloj // 60) % 24
        if self.es_hoy("navidad") and hora >= 12 and st.decimos and st.sorteado != p.dia:
            st.sorteado = p.dia
            t = self.sorteo()
            if t:
                p.decir(t)
        if self.es_hoy("calabazas") and 19 <= hora < 22 and not self.hecho("calabazas") and self._en_casa() and len(p.app.pila) <= 2:
            self.marcar("calabazas")
            self._caramelos()

    def _caramelos(self):
        p = self.p
        p.son("timbre", cat="interfaz")

        def dar():
            p.app.cerrar(m)
            if not p.pagar(AJ.entero("caramelos_precio")):
                return
            p.cambiar_ciudadania(AJ("caramelos_prestigio"))
            p.app.decir(AJ.frase("frases_caramelos_das"), True)

        def no():
            p.app.cerrar(m)
            p.cambiar_animo(-AJ.entero("broma_animo"))
            p.app.decir(AJ.frase("frases_caramelos_no"), True)
        m = Menu(p.app, AJ.frase("frases_caramelos_piden"), [
            Opcion(tr("Darles caramelos: {e}").format(e=euros(AJ.entero("caramelos_precio"))), dar, ayuda=tr("Se van contentos, y al barrio le gusta.")),
            Opcion(tr("Decirles que no tienes"), no, ayuda=tr("Ellos sabrán lo que hacen."))])
        p.app.abrir(m)

    def _al_dia(self, dia):
        """La mañana del día del padre o de la madre, tus hijos; y si olvidaste el día de los enamorados, tu pareja."""
        if not self.activo():
            return
        p, st = self.p, self.st()
        madre = p.j.genero == "m"
        if self.es_hoy("dia_madre" if madre else "dia_padre", dia):
            hijos = [h for h in self._hijos() if h.get("etapa") != "bebe" and not FO.sin_parentesco(p, h)]
            if hijos:
                h = _AZAR.choice(hijos)
                self._carino(h, 2)
                p.cambiar_animo(AJ.entero("dia_hijos_animo"))
                lista = AJ.lista("frases_dia_hijos")
                p.decir((lista[1] if madre and len(lista) > 1 else lista[0]).format(n=h["nombre"]) if lista else "")
        if self.es_hoy("san_valentin", dia - 1) and st.hecho.get("enamorados") != dia - 1:
            pid, pers = self._pareja()
            if pers:
                p.sumar_afinidad(pid, -AJ.entero("olvido_afinidad"))
                p.decir(AJ.frase("frases_olvido", n=pers["nombre"]))


def opciones(si_no):
    return [si_no("fiestas_mas", tr("Lo que se vive en las fiestas"),
                  tr("Con sí, que es lo de serie, en Navidad cenas con los tuyos, das regalos y juegas al sorteo; el día de los enamorados, una cena con tu pareja, que "
                     "nota si lo olvidas; el día del padre o de la madre, tus hijos te sorprenden; en la Noche de las Calabazas, los niños llaman a tu puerta; y en "
                     "Todos los Santos llevas flores a la tumba de tu padre. Lo de cada día, en el móvil, en Fiestas de hoy. Necesita las fiestas del calendario. Con no, solo "
                     "el ambiente de las fiestas."))]
