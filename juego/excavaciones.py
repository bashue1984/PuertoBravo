"""Excavaciones narradas. Las capas ya registradas se comparten entre las distintas visitas."""
from . import cuaderno_campo, estado_redes
from .i18n import tr
from .menus import Menu, Opcion


def _sitios(p, fecha):
    sitios = {}
    vistos = set()
    for f in p.datos.get("excavaciones", ()):
        if (not isinstance(f, dict) or not all(isinstance(f.get(k), str) and f[k].strip()
                                               for k in ("id", "sitio", "nombre", "pista", "rasgo", "detalle", "sonido"))
                or f["id"] in vistos or type(f.get("anio")) is not int or not f["anio"] or f["anio"] >= fecha
                or f.get("sector") not in ("oeste", "centro", "este")
                or not isinstance(f.get("alternativas"), list) or len(f["alternativas"]) != 2
                or not all(isinstance(a, str) and a.strip() for a in f["alternativas"])
                or len({f["nombre"], *f["alternativas"]}) != 3):
            continue
        sitios.setdefault(f["sitio"], []).append(f)
        vistos.add(f["id"])
    for capas in sitios.values():
        capas.sort(key=lambda f: -f["anio"])
    return sitios


def _registro(f):
    anio = f["anio"]
    fecha = (tr("Hacia el año {n} antes de nuestra era.") if anio < 0 else tr("Hacia el año {n}.")).format(n=abs(anio))
    detalle = tr("{sitio}. {fecha} {detalle}").format(sitio=tr(f["sitio"]), fecha=fecha, detalle=tr(f["detalle"]))
    return dict(id="exc_" + f["id"], nombre=tr(f["nombre"]), detalle=detalle, sonido=f["sonido"],
                tipo="arqueologia", origen=anio)


def _etapa(datos, f):
    valor = datos.get(f["id"])
    return valor if type(valor) is int and valor in (1, 2) else 0


def opciones(p, anio, vigente, guardar):
    fecha = estado_redes.era(p) if anio is None else anio

    def habilitada():
        return getattr(p.cfg, "v", p.cfg).get("excavaciones", True) and vigente()

    if fecha < 1929 or not getattr(p.cfg, "v", p.cfg).get("excavaciones", True):
        return []
    sitios = _sitios(p, fecha)
    if not sitios:
        return []
    titulo = tr("Excavaciones arqueológicas")

    def abrir():
        if not habilitada() or not p.app.pila or entrada not in getattr(p.app.pila[-1], "opciones", ()):
            return
        origen = p.app.pila[-1]
        archivo = cuaderno_campo.archivo(p)
        datos = archivo.setdefault("yacimientos", {})
        if not isinstance(datos, dict):
            datos = archivo["yacimientos"] = {}

        def activa():
            return (origen in p.app.pila and habilitada()
                    and cuaderno_campo.archivo(p).get("yacimientos") is datos)

        def visitar(capas):
            if activa() and p.app.pila[-1] is menu:
                p.app.abrir(Yacimiento(p.app, capas, datos, lambda: menu in p.app.pila and activa(), guardar))

        def filas():
            for sitio, capas in sitios.items():
                n = sum(_etapa(datos, f) == 2 for f in capas)
                texto = tr("{sitio}. Hallazgos, {n} de {total}.").format(sitio=tr(sitio), n=n, total=len(capas))
                yield Opcion(texto, lambda capas=capas: visitar(capas),
                             ayuda=tr("Empieza por la capa más reciente. Puedes volver para seguir excavando o escuchar los hallazgos."))

        menu = Menu(p.app, titulo, filas)
        p.app.abrir(menu)

    entrada = Opcion(titulo, abrir, ayuda=tr("Sigue las pistas del plano e identifica cada objeto para anotarlo en el cuaderno."))
    return [entrada]


class Yacimiento(Menu):
    def __init__(self, app, capas, datos, activa, guardar):
        self.capas, self.datos = capas, datos
        self.activa, self.guardar = activa, guardar
        self.sitio = tr(capas[0]["sitio"])
        super().__init__(app, self.titulo_capa, self.filas)

    def pendiente(self):
        return next((f for f in self.capas if _etapa(self.datos, f) != 2), None)

    def titulo_capa(self):
        f = self.pendiente()
        if not f:
            return tr("{sitio}. Excavación completa.").format(sitio=self.sitio)
        pista = f["rasgo"] if _etapa(self.datos, f) else f["pista"]
        return tr("{sitio}. Capa {n}. {pista}").format(sitio=self.sitio, n=self.capas.index(f) + 1, pista=tr(pista))

    def filas(self):
        f = self.pendiente()
        if f:
            paso = _etapa(self.datos, f)
            if paso == 0:
                for sector, nombre in (("oeste", tr("Excavar al oeste")), ("centro", tr("Excavar en el centro")),
                                       ("este", tr("Excavar al este"))):
                    yield Opcion(nombre, lambda sector=sector: self.elegir(f, paso, sector),
                                 ayuda=tr("Elige la zona que indica el plano. Si no hay nada, puedes probar otra vez."))
            else:
                respuestas = sorted([f["nombre"], *f["alternativas"]], key=lambda s: tr(s).casefold())
                for r in respuestas:
                    yield Opcion(tr(r), lambda r=r: self.elegir(f, paso, r),
                                 ayuda=tr("Compara el nombre con la descripción del objeto. Puedes corregir una identificación fallida."))
            yield Opcion(tr("Repetir la pista"), lambda: self.repetir(f, paso),
                         ayuda=tr("Vuelve a escuchar la pista del plano o la descripción del hallazgo."))
        for pieza in self.capas:
            if _etapa(self.datos, pieza) == 2:
                yield Opcion(tr("Oír de nuevo. {nombre}").format(nombre=tr(pieza["nombre"])),
                             lambda pieza=pieza: self.recordar(pieza), callado=True,
                             ayuda=tr("Escucha la reconstrucción sonora y la historia de la pieza."))

    def disponible(self):
        return self.app.pila and self.app.pila[-1] is self and self.activa()

    def actual(self, f, paso):
        return self.disponible() and self.pendiente() is f and paso == _etapa(self.datos, f)

    def repetir(self, f, paso):
        if self.actual(f, paso):
            self.app.decir(self.titulo_capa(), True)

    def recordar(self, f):
        if self.disponible() and _etapa(self.datos, f) == 2:
            self.app.son(f["sonido"], cat="interfaz", vol=.42)
            self.app.decir(_registro(f)["detalle"], True)

    def elegir(self, f, paso, respuesta):
        if not self.actual(f, paso):
            return
        if not paso:
            self.app.son("tierra_pala", cat="interfaz", vol=.45, pan={"oeste": -.7, "centro": 0, "este": .7}[respuesta])
            if respuesta != f["sector"]:
                self.app.decir(tr("Solo hay tierra suelta.") + " " + tr(f["pista"]), True)
                return
            self.datos[f["id"]] = 1
            self.antes = tr("Has descubierto una pieza. ¿Qué es?")
        elif respuesta != f["nombre"]:
            self.app.decir(tr("Esa identificación no encaja.") + " " + tr(f["rasgo"]), True)
            return
        else:
            nota = _registro(f)
            nueva = self.guardar(nota)
            self.datos[f["id"]] = 2
            self.app.son(f["sonido"], cat="interfaz", vol=.42)
            aviso = tr("Hallazgo registrado.") if nueva else tr("Esta pieza ya estaba en el cuaderno.")
            self.antes = aviso + " " + nota["nombre"] + ". " + nota["detalle"]
        self.i = 0
        self.al_entrar()
