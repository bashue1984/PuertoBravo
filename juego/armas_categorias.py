"""La armería y el armero de tu banda, por categorías: armas, munición, protecciones y accesorios. Opción «armas_categorias»
(Opciones, Combate y dificultad): «si», cada una en su menú, o «no», todo seguido en una lista.

Quien llama da sus bloques con una función que los hace de nuevo cada vez: [(título, ayuda, [Opcion...])]. Grupos.opciones()
los convierte en las entradas del menú, y Grupos.refrescar() pone al día los menús que estén abiertos tras comprar algo."""
from . import epocas
from .i18n import tr
from .menus import Menu, Opcion

ARMAS, MUNICION, PROTECCIONES, ACCESORIOS = tr("Armas"), tr("Munición"), tr("Protecciones"), tr("Accesorios")


def activo(p):
    return p.cfg["armas_categorias"] is not False


class Grupos:
    def __init__(self, p, bloques, *, con_menu=False):
        self.p, self.bloques = p, bloques
        self.con_menu = con_menu
        self.menus = []                                          # el principal, que lo apunta quien llama, y el de la categoría abierta

    def refrescar(self):
        for m in self.menus:
            m.refrescar(False)

    def opciones(self):
        """Las entradas de las categorías, o todo seguido."""
        bloques = self.bloques()
        if not activo(self.p):
            return [o for _t, _a, ops in bloques for o in ops]
        return [Opcion(tr("{categoria}: {n}").format(categoria=t, n=len(ops)) if ops else tr("{categoria}: nada").format(categoria=t),
                       lambda k=k: self._abrir(k), ayuda=a) for k, (t, a, ops) in enumerate(bloques)]

    def _abrir(self, k):
        app = self.p.app

        def ops():
            # La cesta de esta categoría caduca al cerrarla, aunque siga abierta la armería.
            bloques = self.bloques(lambda: m) if self.con_menu else self.bloques()
            return list(bloques[k][2]) + [Opcion(tr("Volver"), lambda: app.cerrar(m), ayuda=tr("Vuelve a las categorías. También sirve Escape."))]

        def cerrado():
            self.menus.remove(m)
            for otro in self.menus:
                otro.refrescar(False)
        titulo = self.bloques()[k][0]
        m = Menu(app, lambda: tr("{categoria}. Tienes {dinero} euros").format(categoria=titulo, dinero=self.p.j.dinero), ops, al_cerrar=cerrado)
        self.menus.append(m)
        app.abrir(m)


def en_venta(p, a, tipo="armeria"):
    """¿Se vende esa arma ahora en las armerías? Con su precio, su local, su opción y su época."""
    from .menus_lugar import se_vende_en
    return a.get("precio", 0) > 0 and se_vende_en(a, tipo) and not (a.get("opcion") and p.cfg.v.get(a["opcion"], True) in (False, "no")) and epocas.se_vende_aqui(p, a, "arma")


def opciones(si_no, lista_p, D):
    return [si_no("armas_categorias", tr("La armería y el armero de tu banda, por categorías"),
                  tr("Con sí, que es lo de serie, al entrar en una armería o abrir el armero de tu banda eliges primero armas, munición, protecciones o accesorios, y dentro está lo que hay y lo que se "
                     "compra de esa clase. Con no, todo va seguido en una sola lista. Se vende lo mismo de las dos formas."))]
