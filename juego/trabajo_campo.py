"""Investigación en la calle, en el mar y durante los capítulos por turnos."""
import math

from . import cuaderno_campo as C, ecologia_local as EL, emisiones_campo as TV, espiritu_estado as E
from . import estado_infancia, estudio_natural, excavaciones, redes_urbanas as R
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


def _activo(p):
    return (C.disponible(p) and E.local(p) and E.puede_actuar(p) and not estado_infancia.en_curso(p)
            and not p.transicion and p.j.salud > 0 and not p.sis.posesion.vista_remota())


def opciones(p, anio=None, vigente=None, *, aurora=False):
    if not _activo(p):
        return []
    j, mundo, app = p.j, p.mundo, p.app
    titulo = tr("Investigación de campo")

    def abrir():
        if (not app.pila or entrada not in getattr(app.pila[-1], "opciones", ()) or not _activo(p)
                or p.j is not j or p.mundo is not mundo or vigente and not vigente()):
            return
        estudio = Trabajo(p, anio, aurora, vigente)
        estudio.menu = Menu(app, titulo, estudio.filas)
        app.abrir(estudio.menu)

    entrada = Opcion(titulo, abrir, ayuda=tr("Estudia el entorno, filma, reúne muestras y monta un documental. El archivo viaja contigo entre épocas."))
    return [entrada]


def _rivales(p):
    for q in p.personas:
        if not q.hostil or math.dist(p.pos(), (q.x, q.y)) > 20:
            continue
        if q.tag == "guardia_alienigena":
            yield "sable"
        elif q.tipo in ("perro", "animal", "bestia"):
            yield "bestia"
        else:
            yield "humano"


def _aurora(p):
    d = p.j.comunidad.nucleo.get("alianza_alienigena", {}).get("aurora", {})
    for i, f in enumerate(p.datos.get("hogar_aurora", ())):
        if i > d.get("sector", 0) and f["id"] not in d.get("distritos", ()):
            continue
        yield dict(id=f["id"], tipo="agua" if i in (0, 1, 3) else "terreno", nombre=tr(f["nombre"]),
                   detalle=tr(f["vida"]) if d.get("repatriacion") else tr(f["mision"]), sonido="teletransporte")
    if d.get("repatriacion") or "jardines" in d.get("distritos", ()):
        yield dict(id="gato", tipo="fauna", nombre=tr("Felino de seis patas"),
                   detalle=tr("Cruza los jardines de ceniza. Sus seis huellas dejan dos líneas paralelas junto al agua."), sonido="paso_acera1")


class Trabajo:
    def __init__(self, p, anio, aurora, vigente):
        self.p, self.j, self.mundo = p, p.j, p.mundo
        self.app, self.anio, self.aurora = p.app, anio, aurora
        self.origen = C.lugar(p, anio, aurora)
        self.permiso = vigente
        self.d = C.archivo(p)
        self.cuerpo = p.j.comunidad.ciclo_vida.get("jugador")
        self.menu = None

    def activo(self):
        return (_activo(self.p) and self.p.j is self.j and self.p.mundo is self.mundo
                and self.cuerpo is self.j.comunidad.ciclo_vida.get("jugador") and C.archivo(self.p) is self.d
                and self.menu in self.app.pila and (self.permiso is None or self.permiso()))

    def opcion(self, titulo, accion, ayuda):
        def ejecutar():
            if self.activo() and o in getattr(self.app.pila[-1], "opciones", ()):
                accion()
        o = Opcion(titulo, ejecutar, ayuda=ayuda)
        return o

    def decir(self, mensaje):
        if self.activo():
            self.app.pila[-1].refrescar(False)
            self.p.decir(mensaje, True)

    def abrir(self, titulo, filas):
        self.app.abrir(Menu(self.app, titulo, filas))

    def filas(self):
        yield self.opcion(tr("Estudiar el entorno"), lambda: self.tomar("nota"),
                          tr("Guarda mediciones y observaciones del lugar. Puedes repetirlas otro día para comparar."))
        yield self.opcion(tr("Filmar un documental"), lambda: self.tomar("pelicula"),
                          tr("Graba una escena narrada con sonido. Elige después las escenas y su orden en la sala de montaje."))
        if self.anio is None and self.mundo.tipo not in ("interior", "recinto", "mar") and R.disponible(self.p):
            yield self.opcion(tr("GPS a los hábitats"), lambda: self.abrir(tr("Hábitats"), self.habitats),
                              tr("Elige una zona de observación. Al llegar encontrarás las especies y mediciones locales."))
        if self.p.cfg["muestras_epocas"]:
            yield self.opcion(tr("Muestras de ADN y ARN"), lambda: self.abrir(tr("Colección de muestras"), self.muestras),
                              tr("Archiva muestras de fauna, personas voluntarias y rivales encontrados. Conservan su procedencia."))
        if not self.aurora and self.p.cfg["excavaciones"]:
            yield from excavaciones.opciones(self.p, self.anio, self.activo, self.hallazgo)
        yield self.opcion(tr("Archivo de campo. {n} registros").format(n=len(C.registros(self.p))),
                          lambda: self.abrir(tr("Archivo de campo"), self.archivo),
                          tr("Consulta una ficha, publícala, dónala o vende sus derechos. Su precio se calcula aquí y ahora."))
        yield self.opcion(tr("Montar un documental"), self.montaje,
                          tr("Añade al menos una filmación. Puedes intercalar apuntes, muestras y hallazgos."))
        yield from TV.canales(self.p, vigente=self.activo)

    def hallazgo(self, tema):
        return (self.activo() and self.p.cfg["excavaciones"]
                and C.guardar(self.p, self.origen, tema, "arqueologia"))

    def habitats(self):
        def marcar(k):
            self.p.fijar_gps(*R.punto(self.p, k), EL.SITIOS[k], radio=R.regla(self.p, "radio", 8))
            self.p.repetir_gps_suave()
        for k in EL.Paraje(self.p).habitats():
            yield self.opcion(EL.SITIOS[k], lambda k=k: marcar(k), tr("Intro marca el punto de observación en el GPS."))

    def temas(self):
        return list(_aurora(self.p)) if self.aurora else estudio_natural.temas(self.p, self.anio)

    def tomar(self, modo):
        def filas():
            for f in self.temas():
                yield self.opcion(f["nombre"], lambda f=f: self.anotar(f, modo, self.origen), f["detalle"])
        self.abrir(C.clase(modo), filas)

    def anotar(self, f, modo, origen):
        if modo == "muestra" and not self.p.cfg["muestras_epocas"]:
            return
        if not C.guardar(self.p, origen, f, modo):
            return self.decir(tr("Ya consta en el archivo de campo."))
        self.p.son(f["sonido"], vol=.45, cat="interfaz")
        self.decir(tr("{nombre}. {detalle} Registro guardado.").format(nombre=f["nombre"], detalle=f["detalle"]))

    def fuentes(self):
        p = self.p
        for f in self.temas():
            if f["tipo"] == "fauna":
                yield f["id"], f["nombre"], self.origen, f["sonido"]
        if self.aurora:
            if p.j.comunidad.nucleo["alianza_alienigena"]["aurora"].get("repatriacion"):
                yield "aurorense", tr("Persona voluntaria de Aurora"), self.origen, "teletransporte"
        elif self.origen[1] >= -300000 and (self.anio is not None or self.mundo.tipo != "mar"):
            yield "voluntario", tr("Persona voluntaria de la comunidad"), self.origen, "menu_ok"
        if self.anio is None:
            for k in sorted(set(_rivales(p))):
                C.encuentro(p, k)
        for r in self.d.get("encuentros", {}).values():
            rival = {"humano": tr("Rival humano"), "sable": tr("Rival alienígena"), "bestia": tr("Criatura rival")}[r["rival"]]
            origen = r["mapa"], r["anio"], r["zona"]
            zona = tr("{lugar}, {fecha}").format(lugar=r["zona"], fecha=C.fecha(r["anio"]))
            yield r["rival"], tr("{rival} de {zona}").format(rival=rival, zona=zona), origen, "menu_ok"

    def muestras(self):
        vistos = set()
        for k, nombre, origen, sonido in self.fuentes():
            if (origen, k) in vistos:
                continue
            vistos.add((origen, k))
            for clase, texto in (("adn", tr("ADN")), ("arn", tr("ARN"))):
                etiqueta = tr("{tipo} de {fuente}").format(tipo=texto, fuente=nombre)
                detalle = tr("Muestra catalogada en {lugar}, {fecha}. Se conserva en el archivo de todas las épocas.").format(
                    lugar=origen[2], fecha=C.fecha(origen[1]))
                f = dict(id=clase + "_" + k, nombre=etiqueta, detalle=detalle, tipo="muestra", sonido=sonido)
                yield self.opcion(etiqueta, lambda f=f, o=origen: self.anotar(f, "muestra", o), detalle)
        if not vistos:
            yield Opcion(tr("No hay muestras en esta zona. Visita otro hábitat."))

    def archivo(self):
        if not C.registros(self.p):
            yield Opcion(tr("Aún no hay registros. Estudia o filma el entorno."))
        for f in reversed(C.registros(self.p).values()):
            titulo = C.titulo(f)
            yield self.opcion(titulo, lambda f=f: self.abrir(C.titulo(f), lambda: self.ficha(f)), f["detalle"])

    def ficha(self, f):
        yield self.opcion(f["detalle"], lambda: self.p.decir(f["detalle"], True), C.titulo(f))
        if "tomas" in f:
            yield self.opcion(tr("Preestreno con audiodescripción"), lambda: self.app.abrir(TV.Programa(self.p, f, True)),
                              tr("Reproduce el montaje completo antes de difundirlo."))
        if f.get("editor"):
            yield Opcion(tr("Publicado por {editor} el día {dia}").format(editor=f["editor"], dia=f["publicado"]))
        else:
            def publicar():
                if C.publicar(self.p, f, tr("la redacción de campo")):
                    self.decir(tr("Publicación completada. Los documentales publicados se emiten en radio y televisión."))
            yield self.opcion(tr("Publicar por cuenta propia"), publicar,
                              tr("Da a conocer la investigación. Conservas el derecho a venderla o donarla una vez."))
        if "cesion" in f:
            yield Opcion(tr("Cesión a {entidad} en {lugar} por {importe}").format(
                entidad=f["cesion"], lugar=f["destino"], importe=euros(f["importe"])))
        else:
            for gratis, titulo in ((False, tr("Vender los derechos")), (True, tr("Donar para su publicación"))):
                yield self.opcion(titulo, lambda g=gratis, t=titulo: self.abrir(t, lambda: self.ofertas(f, g)),
                                  tr("El destinatario publica el material. Una sola cesión por obra. Tu copia permanece en el archivo."))

    def ofertas(self, f, gratis):
        def aceptar(k, precio):
            entidad = C.ceder(self.p, f, self.origen, k, gratis)
            if entidad:
                self.app.cerrar(self.app.pila[-1])
                mensaje = tr("{entidad} adquiere los derechos por {importe}.").format(entidad=entidad, importe=euros(precio))
                self.decir(entidad if gratis else mensaje)
        if "cesion" in f:
            return
        for k, nombre, precio in C.destinatarios(self.p, f, self.origen):
            texto = nombre if gratis else tr("{nombre}. Oferta de {precio}").format(nombre=nombre, precio=euros(precio))
            yield self.opcion(texto, lambda k=k, precio=precio: aceptar(k, precio),
                              tr("Intro confirma la entrega. Material de otro planeta o de otra época puede valer más."))

    def montaje(self):
        tomas = []
        limite = C.regla(self.p, "escenas")

        def agregar(k):
            if k in tomas:
                tomas.remove(k)
            elif len(tomas) < limite:
                tomas.append(k)
            else:
                return self.decir(tr("Has alcanzado el máximo de escenas."))
            self.decir(tr("Escenas seleccionadas, {n} de {total}.").format(n=len(tomas), total=limite))

        def completar():
            f = C.montar(self.p, self.origen, tomas)
            if not f:
                return self.decir(tr("Incluye una filmación y elige una combinación que aún no hayas estrenado."))
            self.app.cerrar(self.app.pila[-1])
            self.abrir(C.titulo(f), lambda: self.ficha(f))

        def filas():
            yield self.opcion(tr("Terminar el montaje. {n} escenas").format(n=len(tomas)), completar,
                              tr("Las escenas se reproducen en el orden de selección."))
            for k, f in reversed(C.registros(self.p).items()):
                if "tomas" in f:
                    continue
                texto = C.titulo(f)
                if k in tomas:
                    texto = tr("Escena {n}. {titulo}").format(n=tomas.index(k) + 1, titulo=texto)
                yield self.opcion(texto, lambda k=k: agregar(k),
                                  tr("Intro añade esta escena al final o la quita si ya estaba incluida."))
        self.abrir(tr("Montar un documental"), filas)
