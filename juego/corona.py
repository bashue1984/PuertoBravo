"""Campaña ficticia de la unión. Cada consejo conserva su hacienda, su lengua y su voto."""
from . import ciclo_vida as C, corte_real, fondo_corona, pacifismo, senderos
from .i18n import tr
from .menus import Menu, Opcion


def _inicio():
    paises = {}
    for ident, nombre, fondos, ingresos in (
            ("britania", "Gran Bretaña", 60000000, 1200000),
            ("india", "India", 0, 0),
            ("francia", "Francia", 4000000, 350000),
            ("estados", "Estados Unidos", 25000000, 750000)):
        paises[ident] = dict(nombre=nombre, fondos=fondos, ingresos=ingresos, escudo={},
                             estado="unido" if ident == "britania" else "libre",
                             servicios=True, refugio="tierra", escuchado=ident == "britania")
    return dict(paises=paises, paz=0, union=False, victoria=False)


def opciones(p, dentro):
    libre = senderos.permiso(p, "epoca_cronicas")

    def abrir():
        if libre() and dentro() and C.adulto(p):
            estado = p.sis.bienestar.estado()
            if "corona" not in estado:
                estado["corona"] = _inicio()
            p.app.abrir(Consejo(p, estado["corona"], libre))

    return [Opcion(tr("Victoria y la unión"), abrir, ayuda=tr(
        "Historia alternativa. Gobierna junto a los consejos locales y afronta dos crisis sin represalias."))]


def estado_pais(pais):
    return {"libre": tr("Fuera de la unión"), "unido": tr("En la unión"),
            "independiente": tr("Independiente con pacto de no agresión"),
            "ocupado": tr("Bajo ocupación")}[pais["estado"]]


def resultado(reino):
    if reino["victoria"]:
        return tr("La unión superó ambas crisis sin represalias. Cada pueblo sigue siendo libre de marcharse.")
    if any(f["estado"] == "ocupado" for f in reino["paises"].values()):
        return tr("La ocupación impide una victoria pacífica. Devuelve el poder al consejo local.")
    if not reino["union"]:
        return tr("Reúne a los cuatro consejos por voluntad propia. Las fronteras interiores se abrirán para todos.")
    if reino["paz"] == 0:
        return tr("Un distrito pide separarse. Sus vecinos temen perder sus hogares y sus negocios.")
    return tr("Una flota extranjera amenaza el puerto. El escudo cubre a los civiles de ambos bandos.")


class Consejo(Menu):
    def __init__(self, p, reino, libre):
        self.p, self.reino, self.libre = p, reino, libre
        super().__init__(p.app, tr("Victoria y la unión"), self.filas)

    def vigente(self):
        return (self in self.app.pila and self.libre() and C.adulto(self.p)
                and self.p.j.comunidad.bienestar.get("corona") is self.reino)

    def elegir(self, rol):
        if self.vigente() and self.app.pila[-1] is self and not self.reino.get("rol"):
            self.reino["rol"] = rol
            self.i = 0
            self.al_entrar()

    def consejo(self, pais):
        if self.vigente() and self.app.pila[-1] is self:
            self.app.abrir(Embajada(self, pais))

    def crisis(self):
        r = self.reino
        return r["union"] and not r["victoria"] and all(f["estado"] != "ocupado" for f in r["paises"].values())

    def proteger(self, turno):
        r = self.reino
        if self.vigente() and self.app.pila[-1] is self and self.crisis() and r["paz"] == turno:
            r["paz"] += 1
            r["victoria"] = r["paz"] == 2
            self.i = 0
            self.al_entrar()

    def filas(self):
        r = self.reino
        if not r.get("rol"):
            yield Opcion(tr("Gobernar como Victoria"), lambda: self.elegir("victoria"))
            yield Opcion(tr("Representar a la Corona"), lambda: self.elegir("confidente"))
            return
        yield Opcion(resultado(r))
        if self.crisis():
            ayuda = (tr("Reconoce el referéndum y garantiza los títulos de propiedad a quienes se queden.")
                     if not r["paz"] else tr("Abre el refugio, rescata a las dos tripulaciones y ofrece una tregua."))
            yield Opcion(tr("Proteger sin represalias"), lambda t=r["paz"]: self.proteger(t), ayuda=ayuda)
        for f in r["paises"].values():
            yield Opcion(tr(f["nombre"]) + ". " + estado_pais(f), lambda f=f: self.consejo(f))
        yield from corte_real.opciones(self.p, r, self.vigente)


class Embajada(Menu):
    def __init__(self, padre, pais):
        self.padre, self.pais, self.turno = padre, pais, 0
        super().__init__(padre.app, tr(pais["nombre"]), self.filas)

    def vigente(self):
        return self in self.app.pila and self.padre.vigente()

    def opcion(self, texto, accion, ayuda=""):
        turno = self.turno

        def firmar():
            if not self.vigente() or self.app.pila[-1] is not self or self.turno != turno:
                return
            if accion == "ocupado" and pacifismo.activo(self.padre.p):
                return
            f = self.pais
            if accion == "escuchar":
                f["escuchado"] = True
            elif accion == "servicios":
                f["servicios"] = not f["servicios"]
            elif accion in ("tierra", "mar", "cielo"):
                f["refugio"] = accion
            else:
                f["estado"] = accion
                f["escuchado"] = accion in ("unido", "independiente")
                r = self.padre.reino
                if all(d["estado"] == "unido" for d in r["paises"].values()):
                    r["union"] = True
            self.turno += 1
            self.i = 0
            self.al_entrar()

        return Opcion(texto, firmar, ayuda=ayuda)

    def filas(self):
        f, p = self.pais, self.padre.p
        yield Opcion(estado_pais(f))
        if f["estado"] == "ocupado":
            yield self.opcion(tr("Restituir la autonomía del consejo"), "libre")
        elif f["estado"] == "unido":
            yield self.opcion(tr("Firmar la independencia"), "independiente", tr(
                "El tratado de no agresión protege a los residentes y sus bienes. Podéis mantener los servicios comunes."))
        elif f["escuchado"]:
            yield self.opcion(tr("Firmar la unión sin fronteras"), "unido",
                              tr("El consejo conserva la lengua, las escuelas y el gobierno local. Se abre el comercio."))
        else:
            yield self.opcion(tr("Escuchar al consejo"), "escuchar",
                              tr("Los delegados piden autonomía, escuelas en su lengua y libre circulación."))
        if f["estado"] != "ocupado" and not pacifismo.activo(p):
            yield self.opcion(tr("Imponer el mando militar"), "ocupado")
        yield self.opcion(tr("Servicios compartidos") + ". " + (tr("Sí") if f["servicios"] else tr("No")), "servicios")
        for sitio, texto in (("mar", tr("Ofrecer hogares en el mar")), ("cielo", tr("Ofrecer hogares en el cielo")),
                             ("tierra", tr("Ofrecer hogares en tierra"))):
            if f["refugio"] != sitio:
                yield self.opcion(texto, sitio, tr("El traslado es voluntario. Nadie pierde su casa ni su negocio."))
            else:
                yield Opcion(texto + ". " + tr("Oferta vigente"))
        yield from fondo_corona.opciones(p, f, self.vigente)
