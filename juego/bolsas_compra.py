"""Cuánta compra puedes llevar encima: la opción «compra_espacio» (Opciones, Vida, reputación y consecuencias), las bolsas de
tela que se compran en las tiendas de comida y lo que ayuda la mochila grande.

Lo de serie son las cosas que dicen los datos (vida.json, cocina, «capacidad_encima»). La opción las multiplica; cada bolsa,
hasta un tope, y la mochila grande añaden las suyas. Las bolsas se quedan contigo: no se gastan. Los números, en los datos
(evolucion.json, sección bolsas_compra) y en el editor. Subsistema p.sis.bolsas_compra; lo que se guarda, en j.bolsas_compra
(estado_evolucion.py)."""
from .ajustes import Ajustes
from .i18n import tr
from .menus import Opcion
from .subsistemas import Subsistema, registrar

AJ = Ajustes("bolsas_compra", {"poco_pct": 50, "mucho_pct": 200, "muchisimo_pct": 500, "bolsa_cabe": 8, "bolsas_max": 2, "bolsa_precio": 3, "mochila_grande_mas": 10},
             cero=("bolsa_cabe", "bolsas_max", "mochila_grande_mas", "bolsa_precio"))
MODOS = ("poco", "normal", "mucho", "muchisimo")


def _de_serie():
    from .compra import AJ as COCINA
    return COCINA.entero("capacidad_encima")


def base(modo):
    """Las cosas que caben sin bolsas ni mochila grande, con ese valor de la opción."""
    pct = AJ(modo + "_pct") if modo in MODOS and modo != "normal" else 100
    return max(1, int(round(_de_serie() * pct / 100.0)))


@registrar
class BolsasCompra(Subsistema):
    nombre = "bolsas_compra"

    def conectar(self, eventos):
        pass

    def cuantas(self):
        """Las bolsas que tienes y cuentan: si los datos bajan el tope, las de más no suman."""
        return max(0, min(int(self.j.bolsas_compra.bolsas or 0), AJ.entero("bolsas_max")))

    def capacidad(self):
        """Las cosas de comida y de compra que puedes llevar encima en total."""
        return base(self.p.cfg["compra_espacio"]) + self.cuantas() * AJ.entero("bolsa_cabe") + (AJ.entero("mochila_grande_mas") if self.j.mochila_grande else 0)

    def _comprar(self):
        p = self.p
        if self.cuantas() >= AJ.entero("bolsas_max"):            # el menú sigue abierto: otra pulsación no vuelve a cobrar
            return p.app.decir(tr("Ya llevas las bolsas que puedes cargar: {n}.").format(n=self.cuantas()), True)
        if p.pagar(AJ.entero("bolsa_precio")):
            self.j.bolsas_compra.bolsas = self.cuantas() + 1
            p.son("dinero", cat="interfaz")
            p.app.decir(tr("Compras una bolsa de tela. Ahora te caben {n} cosas de la compra.").format(n=self.capacidad()), True)

    def _texto(self):
        if self.cuantas() >= AJ.entero("bolsas_max"):
            return tr("Bolsas de tela para la compra: ya llevas {n}, las que puedes cargar").format(n=self.cuantas())
        return tr("Comprar una bolsa de tela para la compra: {e} euros. Llevas {n} de {max}").format(e=AJ.entero("bolsa_precio"), n=self.cuantas(), max=AJ.entero("bolsas_max"))

    def opcion_tienda(self):
        """En las tiendas donde se hace la compra."""
        if AJ.entero("bolsas_max") <= 0 or AJ.entero("bolsa_cabe") <= 0:
            return []
        return [Opcion(self._texto, self._comprar, callado=True,
                       ayuda=tr("En cada bolsa caben {c} cosas más de la compra. Es tuya para siempre y no se gasta. Ahora te caben {n} en total. La mochila grande, que se vende en las tiendas de ropa, "
                                "da sitio para {m} más.").format(c=AJ.entero("bolsa_cabe"), n=self.capacidad(), m=AJ.entero("mochila_grande_mas")))]


def opciones(si_no, lista_p, D):
    return [lista_p("compra_espacio", tr("Cuánta compra puedes llevar encima"),
                    {"poco": tr("poca, {n} cosas").format(n=base("poco")), "normal": tr("lo normal, {n} cosas").format(n=base("normal")), "mucho": tr("mucha, {n} cosas").format(n=base("mucho")),
                     "muchisimo": tr("muchísima, {n} cosas").format(n=base("muchisimo"))},
                    tr("La comida y la compra que te caben encima hasta que las guardas en la cocina de una casa tuya. Además, cada bolsa de tela, que se compra en las tiendas de comida, da sitio para {b} "
                       "cosas más, hasta {max} bolsas, y la mochila grande, para {m}. Si bajas esta opción con la compra encima, no pierdes nada: solo no puedes coger más hasta que gastes o guardes. "
                       "No cambia lo que cabe en la mochila de los objetos.").format(b=AJ.entero("bolsa_cabe"), max=AJ.entero("bolsas_max"), m=AJ.entero("mochila_grande_mas")))]
