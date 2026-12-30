"""Prisiones de viaje. La condena local no altera la justicia ni los objetivos de la calle."""
from . import ciclo_vida as C, equipo_especial, espiritu_estado as E, pacifismo, proteccion_jugador as PJ
from . import casas_trabajo, senderos, trato_prision, tribunal_penal
from .i18n import tr
from .menus import Menu, Opcion


def titulo():
    return tr("Prisión de época")


def ayuda():
    return tr("Pulsa P para visitar la prisión de este mapa.")


def _ficha(p, clave):
    filas = p.datos.get("prisiones_epocas")
    if not isinstance(filas, list):
        return
    f = next((f for f in filas if isinstance(f, dict) and f.get("id") == clave), None)
    if (f and type(f.get("turnos")) is int and 1 <= f["turnos"] <= 30
            and all(isinstance(f.get(k), str) and f[k].strip() for k in ("nombre", "guardia", "presa"))
            and senderos.plano_valido(f.get("filas"), 4)):
        return f


def acceso(p, clave, menu, vigente):
    libre = senderos.permiso(p, "prisiones_epocas")
    if not libre() or not C.adulto(p) or E.en_espiritu(p) or not _ficha(p, str(clave).replace("-", "ac", 1)):
        return

    def visitar():
        if p.app.pila and p.app.pila[-1] is menu and libre() and vigente():
            abrir(p, clave, vigente)

    return Opcion(titulo(), visitar, ayuda=ayuda())


def opciones(p, clave, menu, vigente):
    fila = acceso(p, clave, menu, vigente)
    return [fila] if fila else []


def abrir(p, clave, vigente):
    libre = senderos.permiso(p, "prisiones_epocas")
    origen = p.app.pila[-1] if p.app.pila else None

    def permiso():
        return (p in p.app.pila and libre() and PJ.vigente(p) and C.adulto(p) and not E.en_espiritu(p)
                and not equipo_especial.incapacitado(p, p.j) and origen in p.app.pila and vigente())

    if not permiso() or isinstance(origen, Prision):
        return
    ident = str(clave).replace("-", "ac", 1)
    f = _ficha(p, ident)
    if f is None:
        return
    sedes = C.cuerpo(p).setdefault("prisiones_epocas", {})
    if not isinstance(sedes, dict):
        return
    d = sedes.setdefault(ident, {"turnos": 0})
    if (not isinstance(d, dict) or type(d.get("turnos")) is not int or not 0 <= d["turnos"] <= 30
            or type(d.get("fuga", 0)) is not int or not 0 <= d.get("fuga", 0) <= 30
            or d.get("fuga") and d["turnos"]):
        return
    p.app.abrir(Prision(p, f, d, lambda: permiso() and sedes.get(ident) is d))


class Prision(senderos.Senda):
    def __init__(self, p, f, d, permiso):
        self.f, self.d = f, d
        paradas = [(tr("Guardia de la prisión") + ", " + f["guardia"], ""),
                   (tr("Persona encarcelada") + ", " + f["presa"], ""),
                   (tr("Pasadizo de fuga"), ""), (tr("Tribunal de la prisión"), "")]
        intro = tr("Habla con el guardia para empezar o cumplir la condena. Escape suspende la visita.")
        ruta = (f["id"], titulo() + ". " + tr(f["nombre"]), intro, f["filas"], paradas)
        super().__init__(p, ruta, permiso)
        pos = d.get("pos")
        if isinstance(pos, list) and len(pos) == 2 and all(type(n) is int for n in pos) and tuple(pos) in self.mapa:
            self.pos = tuple(pos)

    def mover(self, tecla):
        super().mover(tecla)
        self.d["pos"] = list(self.pos)

    def leer(self):
        self.d["pos"] = list(self.pos)
        super().leer()

    def posicion(self):
        estado = (tr("Tras la fuga te quedan {n} turnos.").format(n=self.d["fuga"]) if self.d.get("fuga") else
                  tr("Turnos de condena: {n}.").format(n=self.d["turnos"]))
        return super().posicion() + " " + estado

    def visitar(self):
        if not self.vigente() or not self.app.pila or self.app.pila[-1] is not self:
            return
        parada = self.parada()
        if not parada:
            return
        if parada == 1:
            return self.guardia()
        if parada == 2:
            return self.celda()
        if not self.d["turnos"]:
            return self.app.decir(tr("Estás de visita. El guardia te recibe en la primera parada."), True)
        if parada == 3:
            if not self.d.get("pista"):
                self.destino = 2
                return self.app.decir(tr("Paso cerrado. Habla con la persona encarcelada."), True)
            self.d["fuga"] = self.d["turnos"]
            return self.salir(tr("Escapas por el pasadizo."))
        if not self.hay_verdugo():
            return self.app.decir(tr("No habrá ejecución. Puedes cumplir la condena o escapar."), True)
        self.tribunal(4)

    def vigente_en(self, menu, parada, turnos):
        return (self.app.pila[-2:] == [self, menu] and self.vigente()
                and self.pos == self.puntos[parada] and self.d["turnos"] == turnos)

    def salir(self, texto):
        self.d.update(turnos=0, pista=False, pos=list(self.puntos[0]))
        self.app.cerrar(self)
        self.app.decir(texto, True, entero=texto)

    def celda(self):
        turnos = self.d["turnos"]

        def pista():
            if self.vigente_en(menu, 2, turnos) and turnos:
                self.d["pista"] = True
                self.destino = 3
                self.app.cerrar(menu)
                self.app.decir(tr("{nombre} te muestra cómo abrir el pasadizo.").format(nombre=self.f["presa"]), True)

        filas = [Opcion(tr("Preguntar por el pasadizo"), pista)] if turnos else []
        filas.extend(trato_prision.opciones(self.p, self.f, self.d, lambda: self.vigente() and menu in self.app.pila))
        if not filas:
            return self.app.decir(tr("Estás de visita. El guardia te recibe en la primera parada."), True)
        menu = Menu(self.app, self.nombre(2), filas)
        self.app.abrir(menu)

    def hay_verdugo(self):
        return not (pacifismo.activo(self.p) or self.d.get("verdugo_muerto"))

    def guardia(self):
        turnos, fuga = self.d["turnos"], self.d.get("fuga", 0)

        def actuar():
            if not self.vigente_en(menu, 1, turnos) or self.d.get("fuga", 0) != fuga:
                return
            self.app.cerrar(menu)
            if turnos == 1:
                return self.salir(tr("El guardia te deja en libertad."))
            self.destino = 1
            if turnos:
                self.d["turnos"] = turnos - 1
                return self.leer()
            self.d.pop("deudores", None)
            self.d.update(turnos=fuga or self.f["turnos"], fuga=0)
            self.d.pop("interrogatorio", None)
            aviso = trato_prision.ingreso(self.p, self.d)
            if fuga and self.p.cfg["ejecucion_fuga"] and self.hay_verdugo():
                return self.tribunal(1, tribunal_penal.fallo() + " " + aviso)
            texto = (self.posicion() + " " + aviso).strip()
            self.app.decir(texto, True, entero=texto)

        texto = tr("Esperar un turno") if turnos else tr("Cumplir condena local")
        if fuga:
            texto = tr("Presentarte al guardia tras la fuga. Vuelven a detenerte.")

        def libre():
            return self.vigente() and menu in self.app.pila and self.pos == self.puntos[1] and self.d["turnos"] == turnos

        def dar_alta(mercado):
            if libre() and self.app.pila[-2:] == [menu, mercado] and self.d.pop("deudores", False):
                self.app.cerrar(mercado)
                self.app.cerrar(menu)
                self.salir(tr("El guardia abre la puerta del módulo de deudores."))

        filas = [Opcion(texto, actuar, ayuda=self.introduccion)]
        filas.extend(casas_trabajo.opciones_epoca(self.p, self.f, self.d, libre, dar_alta))
        menu = Menu(self.app, self.nombre(1), filas)
        self.app.abrir(menu)

    def tribunal(self, parada, ingreso=""):
        p, turnos = self.p, self.d["turnos"]
        reflejo, inmortal = PJ.sin_dano(p), PJ.inmortal(p)
        if reflejo:
            defensa = tr("La invencibilidad hará que muera solo el verdugo.")
        elif inmortal:
            defensa = tr("La inmortalidad te protege y el verdugo sobrevive.")
        else:
            defensa = tr("No tienes protección contra la ejecución.")

        def confirmar():
            if (not self.vigente_en(menu, parada, turnos) or not self.hay_verdugo()
                    or (parada == 1 and not p.cfg["ejecucion_fuga"])
                    or (PJ.sin_dano(p), PJ.inmortal(p)) != (reflejo, inmortal)):
                return
            self.app.cerrar(menu)
            if not self.app.pila or self.app.pila[-1] is not self or not self.vigente():
                return
            if reflejo:
                # El verdugo solo existe en este tribunal. Ni el guardia ni otros PNJ son blancos.
                self.d["verdugo_muerto"] = True
                return self.salir(tr("Sobrevives y muere el verdugo. La prisión te deja en libertad."))
            if inmortal:
                return self.salir(defensa)
            # Mismo desenlace que una captura mortal, incluidas las protecciones de última hora.
            self.d.update(turnos=0, pista=False, pos=list(self.puntos[0]))
            originales = self.app.pila[self.app.pila.index(p) + 1:]
            p.morir()
            # Deja intactos el hospital y las decisiones pendientes. Cerrar el anuario
            # obligatorio aquí daría por terminados años de contratos sin pedirlo.
            for pantalla in reversed(originales):
                if (self.app.partida is not p or not getattr(pantalla, "escapable", True)
                        or getattr(pantalla, "al_cerrar", None) is not None):
                    break
                self.app.cerrar(pantalla)

        aviso = (tr("Cancelar. Sin protección, tu personaje puede morir de forma permanente.") + " " + defensa + " " + ingreso).strip()
        menu = Menu(self.app, self.nombre(4), [
            Opcion(aviso, lambda: self.app.cerrar(menu), ayuda=aviso),
            Opcion(tr("Confirmar la ejecución de mi personaje"), confirmar, ayuda=aviso),
        ])
        self.app.abrir(menu)
