"""Qué arma va en cada número del 1 al 9. De serie, las nueve primeras de los datos, en su orden, como siempre; en la lista de
armas (tecla I, también en el menú de acciones del mando) se cambia, y se vuelve a lo de serie.

Cada número tiene un arma y cada arma, un número como mucho: al poner en un número un arma que ya tenía otro, las dos se
cambian el sitio. Subsistema p.sis.numeros_armas; lo elegido se guarda en j.numeros_armas.orden (estado_evolucion.py), con
los nueve identificadores, o vacío si es lo de serie. Un arma que ya no existe (de un mod quitado) deja su número libre."""
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar

CUANTOS = 9


@registrar
class NumerosArmas(Subsistema):
    nombre = "numeros_armas"

    def conectar(self, eventos):
        pass

    def orden(self):
        """Las nueve armas, por su número; None en un número sin arma."""
        mio = self.j.numeros_armas.orden
        lista = [i if i in self.p.armas_d else None for i in mio[:CUANTOS]] if mio else self.p.orden_armas[:CUANTOS]
        return lista + [None] * (CUANTOS - len(lista))

    def arma_de(self, idx):
        """El arma del número idx + 1, o None."""
        return self.orden()[idx] if 0 <= idx < CUANTOS else None

    def numero(self, ident):
        """El número de un arma, del 1 al 9, o 0 si no tiene."""
        orden = self.orden()
        return orden.index(ident) + 1 if ident in orden else 0

    def txt(self, ident):
        """«, número 4», o nada: detrás del nombre de un arma en las listas."""
        n = self.numero(ident)
        return tr(", número {n}").format(n=n) if n else ""

    def poner(self, idx, ident):
        orden = self.orden()
        if ident in orden:
            orden[orden.index(ident)] = orden[idx]               # se cambian el sitio
        orden[idx] = ident
        self.j.numeros_armas.orden = [] if orden[:len(self.p.orden_armas)] == self.p.orden_armas[:CUANTOS] else [i or "" for i in orden]

    # ------------------------------------------------------------------ los menús
    def opcion(self):
        return Opcion(tr("Elegir qué arma va en cada número"), self.menu,
                      ayuda=tr("Con los números del 1 al 9 empuñas un arma de una pulsación. Aquí eliges cuál va en cada uno. Con mando, puedes poner cada número en un botón, en Opciones, Teclas y mando."))

    def _nombre(self, ident):
        return self.p.armas_d[ident]["nombre"] if ident else tr("sin arma")

    def menu(self):
        app = self.p.app

        def serie():
            self.j.numeros_armas.orden = []
            m.refrescar(False)
            app.decir(tr("Los números vuelven a como venían de serie."), True)

        def texto(n):
            ident = self.arma_de(n)
            return tr("{n}: {arma}").format(n=n + 1, arma=self._nombre(ident)) + ("" if ident is None or ident in self.j.armas else tr(", no la tienes"))

        def ops():
            return [Opcion(lambda n=n: texto(n), lambda n=n: self._elegir(n, m), ayuda=tr("Intro elige otra arma para este número. Si ya estaba en otro, se cambian el sitio.")) for n in range(CUANTOS)] + [
                Opcion(tr("Dejarlos como venían de serie"), serie, ayuda=tr("Cada número vuelve a tener su arma de siempre: los puños en el 1, y las demás detrás.")),
                Opcion(tr("Volver"), lambda: app.cerrar(m))]
        m = Menu(app, tr("Qué arma va en cada número"), ops, intro=tr("Intro cambia el arma de un número"))
        app.abrir(m)

    def _elegir(self, n, padre):
        p, app = self.p, self.p.app

        def poner(ident):
            def f():
                self.poner(n, ident)
                app.cerrar(m)
                padre.refrescar(False)
                app.decir(tr("El {n} es ahora {arma}.").format(n=n + 1, arma=self._nombre(ident)), True)
            return f
        ids = sorted(p.orden_armas, key=lambda i: i not in self.j.armas)      # primero las tuyas
        ops = [Opcion(p.armas_d[i]["nombre"] + self.txt(i) + ("" if i in self.j.armas else tr(", no la tienes")), poner(i),
                      ayuda=p.armas_d[i].get("desc") or None) for i in ids]
        m = Menu(app, tr("Qué arma va en el {n}").format(n=n + 1), ops, intro=tr("Las que tienes, primero"))
        m.i = next((k for k, i in enumerate(ids) if i == self.arma_de(n)), 0)
        app.abrir(m)
