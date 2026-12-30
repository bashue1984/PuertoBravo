"""Paseos locales en tres etapas. El censo comparte las reglas del menú del paraje."""
from . import habitats, senderos, viajeros_epocas
from .i18n import tr


GUIAS = {
    "montana": tr("La guía del paso"),
    "cueva": tr("El cuidador de la cisterna"),
    "polar": tr("La pescadora del fiordo"),
    "estanque": tr("El tejedor del juncal"),
    "lago": tr("La barquera de las islas"),
    "volcan": tr("El vigía del valle"),
}


class Recorrido(senderos.Senda):
    def __init__(self, e, k, plano, vigente):
        self.paraje, self.sitio = e, k
        self.completo = False
        paradas = [(tr(n), tr(s)) for n, s in zip(plano["paradas"], plano["relatos"])]
        ruta = ("habitat_" + k, habitats.SITIOS[k], ayuda(), plano["filas"], paradas)
        suelo = "arena" if k in ("volcan", "lago", "polar") else "acera" if k == "cueva" else "hierba"
        super().__init__(e.p, ruta, vigente, suelo)
        if e.fecha >= -300000:
            nombre = GUIAS[k] if e.fecha >= -5000 else tr("La exploradora del campamento")
            guia = dict(id=self.clave, nombre=nombre, lugar="aire", espera=6, parada=3)
            grupo = f"{self.clave}_{e.fecha}_{e.mundo.id}"
            self.viajeros = viajeros_epocas.Ronda(e.p, grupo, self.clave, [guia], [ruta])

    def visitar(self):
        if not self.vigente():
            return
        n = self.parada()
        if n is None:
            return
        e, k = self.paraje, self.sitio
        texto = self.paradas[n - 1][1]
        if len(self.visitados) == len(self.paradas) and not self.completo:
            self.completo = True
            texto += " " + e.censar(k)
            if not self.permiso(self):
                return
            texto += " " + tr("Recorrido completo. Puedes seguir paseando o pulsar Escape para volver.")
        else:
            especies = [i for i, f in e.fichas.items() if f["habitat"] == k and e.actual(i)]
            if especies:
                texto += " " + e.etiqueta(especies[(n - 1) % len(especies)]) + "."
            if e.p.cfg["naturaleza_sonidos"] != "no":
                e.p.son(habitats.SONIDOS[k], cat="ambiente", vol=.35)
            if self.destino is not None:
                texto += " " + self.indicacion(self.destino)
        self.app.decir(texto, True)


def ayuda():
    return tr("Visita las tres paradas en un paseo para completar el censo de este lugar.")


def plano(e, k):
    rutas = e.reglas.get("rutas")
    if k not in habitats.SITIOS or not isinstance(rutas, list):
        return
    for f in rutas:
        if not isinstance(f, dict) or f.get("id") != k:
            continue
        if (all(isinstance(f.get(c), list) and len(f[c]) == 3 and all(isinstance(s, str) and s.strip() for s in f[c])
                for c in ("paradas", "relatos")) and senderos.plano_valido(f.get("filas"), 3)):
            return f


def opciones(e, k, opcion, guia):
    ruta = plano(e, k)
    if ruta:
        app = e.p.app

        def empezar():
            menu = app.pila[-1]

            def vigente():
                return guia in app.pila and menu in app.pila and e.cerca(k)

            if vigente():
                app.abrir(Recorrido(e, k, ruta, vigente))
        yield opcion(tr("Recorrer la senda"), empezar, ayuda())
