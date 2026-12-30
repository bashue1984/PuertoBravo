"""Avistamientos y cadena de suministro, desde el inventario y desde las excursiones."""
from . import agua_libre, cadena_trofica as red, catalogo_fauna as catalogo, comercio_fauna as ventas
from . import ecologia_local as eco, estudio_natural, fauna_viva as animales, habitats, oficios_fauna as equipos
from . import plagas_interiores, redes_urbanas
from .i18n import tr
from .menus import Menu, Opcion


def vender(p, ident, clase, destino, anio=None):
    if not animales.activo(p) or not animales.cantidad(p, ident, clase):
        return ""
    mensaje = ventas.entregar(p, ident, clase, destino, anio)
    if mensaje:
        animales.gastar(p, ident, clase)
    return mensaje


def convertir(p, f, destino):
    if destino == "pieza" and not f["raciones"] or destino == "mascota" and not f.get("adoptable"):
        return ""
    if destino not in ("pieza", "mascota") or not animales.gastar(p, f["id"], "vivo"):
        return ""
    animales.guardar(p, f["id"], destino)
    p.son(catalogo.sonido(f), cat="interfaz", vol=.45)
    if destino == "mascota":
        return tr("Ahora cuidas de este animal. {nombre}.").format(nombre=f["nombre"])
    return tr("La pieza ya está lista para el despiece.")


def _acciones(p, f, clase, anio):
    k = f["id"]
    if not animales.cantidad(p, k, clase):
        yield Opcion(tr("No quedan ejemplares."))
        return
    ayuda = tr("Con alimentos infinitos conservas las existencias. Las mascotas quedan fuera del comercio.")
    if clase in ("vivo", "mascota") and p.cfg["estudios_campo"]:
        yield animales.accion(p, tr("Estudiar el ejemplar"), tr("Guarda un apunte en el archivo de campo."), lambda: animales.estudiar(p, f, anio))
    if clase == "mascota":
        yield from animales.mascotas(p, f, anio)
        return
    if clase == "vivo":
        if f.get("adoptable"):
            yield animales.accion(p, tr("Adoptar como mascota"), ayuda, lambda: convertir(p, f, "mascota"))
        if f["raciones"]:
            yield animales.accion(p, tr("Sacrificar para consumo"), ayuda, lambda: convertir(p, f, "pieza"))
        elif f["grupo"] == "insecto":
            yield animales.accion(p, tr("Eliminar la plaga"), ayuda, lambda: tr("Retiras la plaga. No se aprovecha para comer.")
                                  if animales.gastar(p, k, "vivo") else "")
        yield animales.accion(p, tr("Entregar al refugio"), tr("Cedes un ejemplar vivo al refugio, sin cobrar."),
                              lambda: tr("El refugio se hace cargo del animal.") if animales.gastar(p, k, "vivo") else "")
    elif clase == "pieza":
        yield animales.accion(p, tr("Despiezar. Raciones, {n}").format(n=f["raciones"]), ayuda, lambda: animales.despiece(p, k))
    elif clase == "carne":
        yield animales.accion(p, tr("Cocinar y comer una ración"), ayuda, lambda: animales.consumir(p, f))
    for destino, texto in ventas.destinos(p, k, clase, anio).items():
        yield animales.accion(p, texto, ayuda, lambda d=destino: vender(p, k, clase, d, anio))


def inventario(p, clase, anio=None):
    def fila(f, n):
        def abrir():
            if animales.cantidad(p, f["id"], clase):
                p.app.abrir(Menu(p.app, f["nombre"], lambda: _acciones(p, f, clase, anio)))
        return animales.accion(p, tr("{nombre}. Cantidad, {n}").format(nombre=f["nombre"], n=n),
                               tr("Intro abre las acciones para esta especie."), abrir)
    return [fila(f, n) for k, n in animales.bolsa(p, clase).items() if n and (f := catalogo.ficha(p, k))]


class Salida:
    def __init__(self, p, anio, vigente):
        self.p, self.anio, self.vigente = p, anio, vigente
        self.e = eco.Paraje(p, anio)
        self.menu = None
        self.menu = Menu(p.app, tr("Fauna y capturas"), self.filas)

    def activa(self):
        p, e = self.p, self.e
        return (animales.activo(p) and self.menu in p.app.pila and p.j is e.j and p.mundo is e.mundo
                and (self.vigente is None or self.vigente()))

    def fuera(self):
        return self.anio is not None or self.p.mundo.tipo not in ("interior", "recinto") and not self.p.jus_preso()

    def cerca(self):
        if not self.fuera():
            return
        p, e, anio = self.p, self.e, self.anio
        lugares = estudio_natural._lugares(p, e)
        debajo = anio is None and agua_libre.profundidad_jugador(p)
        if not debajo:
            yield from red.especies(p, anio)
        for f in catalogo.especies(p):
            zona = e.fichas.get(f["id"])
            if zona and zona["habitat"] in lugares and (not debajo or f["grupo"] == "agua"):
                yield f

    def disponibles(self, f):
        if not self.activa() or not self.fuera():
            return 0
        if f["ambiente"] == "local":
            return self.e.actual(f["id"])
        return red.cantidad(self.p, f, self.anio)

    def protegida(self, f):
        k, e = f["id"], self.e
        if k == "tortuga" or f["grupo"] == "planta":
            return True
        if k in e.fichas:
            zona = e.fichas[k]
            return (habitats.protegida(e, zona["habitat"]) or e.actual(k) * 2 <= zona["cupo"]
                    or equipos.cupo_agotado(e, k) or e.d.get("refugio", {}).get(k) == self.p.dia)
        return any(habitats.protegida(e, h) for h in estudio_natural._lugares(self.p, e)) if self.anio is None else False

    def retirar(self, f):
        k, e = f["id"], self.e
        n = self.disponibles(f)
        if not n or self.protegida(f) or not any(x["id"] == k for x in self.cerca()):
            return False
        if k in e.fichas:
            equipos.marcar_cupo(e, k)
            e.d["poblaciones"][k] = n - 1
        else:
            red.estado(self.p, self.anio)["poblaciones"][k] = n - 1
        return True

    def encuentro(self, f):
        p, k = self.p, f["id"]
        if not self.disponibles(f):
            return
        def filas():
            if not self.disponibles(f):
                return [Opcion(tr("No quedan ejemplares."))]
            lectura = self.detalle(f)
            return [Opcion(lectura, ayuda=lectura)] + animales.opciones_encuentro(
                p, k, lambda: self.disponibles(f), lambda: self.retirar(f), self.anio, detalle=lectura, protegido=self.protegida(f))
        p.son(catalogo.sonido(f), cat="interfaz", vol=.45)
        p.app.abrir(Menu(p.app, tr(f["nombre"]), filas))

    def detalle(self, f):
        if f["id"] not in self.e.fichas:
            return red.detalle(self.p, f, self.anio)
        zona = self.e.fichas[f["id"]]
        return tr("{lugar}. Población local, {n}. Capacidad del hábitat, {c}.").format(
            lugar=eco.SITIOS[zona["habitat"]], n=self.disponibles(f), c=self.e.cabida(zona))

    def lista(self, grupos):
        for f in self.cerca():
            if f["grupo"] in grupos and (n := self.disponibles(f)):
                texto = tr("{nombre}. Ejemplares, {n}").format(nombre=tr(f["nombre"]), n=n)
                yield animales.accion(self.p, texto, self.detalle(f), lambda f=f: self.encuentro(f))

    def abrir(self, nombre, filas):
        if self.activa():
            self.p.app.abrir(Menu(self.p.app, nombre, filas))

    def filas(self):
        p, anio = self.p, self.anio
        if not self.activa():
            return
        if self.fuera():
            grupos = {f["grupo"] for f in self.cerca() if self.disponibles(f)}
            for titulo, tipos in ((tr("Aves y otros voladores"), ("aire",)), (tr("Fauna acuática"), ("agua",)),
                                  (tr("Animales terrestres"), ("tierra", "reptil", "roedor")),
                                  (tr("Insectos y lombrices"), ("insecto", "gusano")), (tr("Plantas"), ("planta",))):
                if grupos.intersection(tipos):
                    yield animales.accion(p, titulo, tr("Observa las poblaciones cercanas. F1 describe cada especie."),
                                          lambda t=titulo, g=tipos: self.abrir(t, lambda: self.lista(g)))
            if anio is None and p.mundo.tipo != "mar":
                yield animales.accion(p, tr("GPS a los hábitats"), tr("Visita el río, la costa o un paraje para encontrar más especies."),
                                      lambda: self.abrir(tr("Hábitats"), self.rutas))
            yield Opcion(red.balance(p, anio), ayuda=tr("Las aves buscan alimento. Las lombrices, los insectos y las plantas afectan a la cosecha."))
        for clase, titulo in (("vivo", tr("Capturas vivas")), ("pieza", tr("Piezas enteras")),
                              ("carne", tr("Raciones de pesca y caza")), ("mascota", tr("Mascotas adoptadas"))):
            if animales.bolsa(p, clase):
                yield animales.accion(p, titulo, tr("Consulta los animales y las raciones que has guardado."),
                                      lambda t=titulo, c=clase: self.abrir(t, lambda: inventario(p, c, anio)))
        yield from equipos.opciones(p, anio)
        if anio is None:
            yield from plagas_interiores.opciones(p)
        else:
            yield from ventas.opciones_epoca(p, anio)

    def rutas(self):
        def marcar(k):
            if self.activa():
                self.p.fijar_gps(*redes_urbanas.punto(self.p, k), eco.SITIOS[k], radio=redes_urbanas.regla(self.p, "radio", 8))
                self.p.repetir_gps_suave()
        for k in self.e.habitats():
            yield animales.accion(self.p, eco.SITIOS[k], tr("Intro marca el punto de observación en el GPS."), lambda k=k: marcar(k))


def opciones(p, anio=None, vigente=None):
    if not animales.activo(p):
        return []

    def abrir():
        if not vigente or vigente():
            p.app.abrir(Salida(p, anio, vigente).menu)
    return [animales.accion(p, tr("Fauna y capturas"), tr("Estudia, captura o adopta animales. También puedes contratar personal y vender las capturas."), abrir)]
