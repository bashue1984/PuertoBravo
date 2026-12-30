"""Ferias con taquillas comunes. La gira cambia de solar sin mover la visita de un jugador."""
import random

from . import conservacion_urbana as CU, estado_redes as ER, estres_personas as EP, redes_urbanas as R, saneamiento
from . import patrocinios
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


GIRA = ("feria_itinerante", "circo_itinerante", "caravanas")
FIJOS = ("parque_tematico", "atracciones", "recinto_ferial", "circo")
DIAS = 3


def solar(dia, k):
    if k not in GIRA:
        return k
    return GIRA[(GIRA.index(k) + (dia - 1) // DIAS) % len(GIRA)]


def _plaza(k):
    return {
        "feria_itinerante": tr("Explanada del puente"),
        "circo_itinerante": tr("Campo del molino"),
        "caravanas": tr("Prado de la ribera"),
    }[k]


def _gira(p, k):
    if k not in GIRA:
        return ""
    quedan = DIAS - (p.dia - 1) % DIAS
    return tr("Hoy en {lugar}. El día {dia} se traslada a {destino}.").format(
        lugar=_plaza(solar(p.dia, k)), dia=p.dia + quedan, destino=_plaza(solar(p.dia + quedan, k)))


def _atraccion(a):
    return (isinstance(a, dict) and a.get("modo") in ("paseo", "equilibrio", "punteria", "memoria")
            and isinstance(a.get("nombre"), str) and a["nombre"]
            and all(isinstance(a.get(c), list) and len(a[c]) == 3 and all(isinstance(v, str) and v for v in a[c])
                    for c in ("escenas", "sonidos")))


def cartelera(p):
    sitios = {}
    for f in p.datos.get("ferias_vivas", ()):
        if (isinstance(f, dict) and f.get("id") in FIJOS + GIRA
                and all(isinstance(f.get(k), str) and f[k] for k in ("nombre", "equipo", "puesto", "oficio", "recuerdo"))
                and all(type(f.get(k)) is int and 0 < f[k] <= 1000 for k in ("precio", "paga", "raciones", "premio"))
                and isinstance(f.get("atracciones"), list)):
            actos = [a for a in f["atracciones"] if _atraccion(a)]
            if actos:
                sitios[f["id"]] = dict(f, atracciones=actos)
    return sitios


def estado(p):
    return ER.zona(p).setdefault("ferias", dict(fichas=0, cupones=0, recuerdos=[], puestos={}, partidas=0))


def infancia(p, k):
    """Excursión escolar. El calendario infantil controla el turno y los requisitos."""
    if not ER.disponible(p) or not p.cfg["ferias_vivas"] or not CU.abierto(p, solar(p.dia, k)):
        return ""
    f = cartelera(p).get(k)
    if not f:
        return ""
    d = estado(p)
    visitas = d.setdefault("excursiones", {})
    n = visitas.get(k, 0)
    acto = f["atracciones"][n % len(f["atracciones"])]
    visitas[k] = n + 1
    d["fichas"] += 1
    d["cupones"] += 2
    p.son(acto["sonidos"][0], cat="interfaz", vol=.45)
    return tr("{recinto}. {acto}. {escena} La visita escolar te da una ficha y dos cupones.").format(
        recinto=tr(f["nombre"]), acto=tr(acto["nombre"]), escena=tr(acto["escenas"][0]))


def _caja(d):
    return tr("Fichas, {f}. Cupones, {c}.").format(f=d["fichas"], c=d["cupones"])


def lados():
    return (tr("Izquierda"), tr("Centro"), tr("Derecha"))


def _ayuda(modo):
    return {
        "paseo": tr("Elige por dónde escuchar cada escena. Cualquier lado vale."),
        "equilibrio": tr("Inclínate al lado contrario del giro. Para el centro, elige centro."),
        "punteria": tr("Elige el lado del blanco que oyes."),
        "memoria": tr("Repite los tres lados en orden. Elige uno por paso."),
    }[modo]


def _entrada():
    return tr("Una ficha al confirmar el primer paso. Sin límite de tiempo. Si sales a mitad, no ganas cupones.")


class Actividad(Menu):
    """El narrador siempre dice la posición, también si se escucha en mono."""
    def __init__(self, visita, acto):
        self.visita, self.acto = visita, acto
        self.modo = acto["modo"]
        self.n = self.aciertos = 0
        self.lado = 1
        p = visita.p
        azar = random.Random(f"{p.mundo.id}/{visita.k}/{p.dia}/{visita.d['partidas']}")
        self.serie = [azar.randrange(3) for _ in range(3)]
        super().__init__(p.app, self.titulo_paso, self.elecciones, intro=_ayuda(self.modo))

    def al_entrar(self):
        if self.n < 3:
            lugar = self.serie[self.n] if self.modo in ("equilibrio", "punteria") else self.lado
            self.app.son(self.acto["sonidos"][self.n], vol=.55, pan=(lugar - 1) * .8)
        super().al_entrar()

    def titulo_paso(self):
        paso = min(self.n, 2)
        frase = tr("{nombre}. Paso {n} de 3. {escena}").format(
            nombre=tr(self.acto["nombre"]), n=paso+1, escena=tr(self.acto["escenas"][paso]))
        dato = lados()[self.serie[paso]]
        if self.modo == "memoria" and not paso:
            frase += " " + ", ".join(lados()[i] for i in self.serie)
        elif self.modo == "punteria":
            frase += " " + tr("Blanco, {lado}.").format(lado=dato)
        elif self.modo == "equilibrio":
            frase += " " + tr("Giro, {lado}.").format(lado=dato)
        return frase

    def elecciones(self):
        ayuda = _ayuda(self.modo) + " " + _entrada()
        for i, lado in enumerate(lados()):
            yield Opcion(lado, lambda i=i, n=self.n: self.elegir(i, n), ayuda=ayuda)
        yield Opcion(tr("Repetir las indicaciones"), self.repetir, ayuda=ayuda)

    def repetir(self):
        if not self.visita.activa(self):
            return
        texto = self.titulo_paso()
        if self.modo == "memoria" and self.n:
            texto += " " + ", ".join(lados()[i] for i in self.serie)
        self.app.decir(_ayuda(self.modo) + " " + texto, True)

    def elegir(self, lado, n):
        v = self.visita
        if n != self.n or n >= 3 or not v.activa(self):
            return
        if not n:
            if v.d["fichas"] < 1:
                return
            v.d["fichas"] -= 1
            v.d["partidas"] += 1
        self.lado = lado
        objetivo = 2 - self.serie[n] if self.modo == "equilibrio" else self.serie[n]
        bien = self.modo == "paseo" or lado == objetivo
        self.aciertos += int(bien)
        self.n += 1
        if self.n < 3:
            if self.modo != "paseo":
                self.antes = tr("Acierto") if bien else tr("Fallo")
            self.al_entrar()
            return
        premio = 1 + self.aciertos
        v.d["cupones"] += premio
        v.p.son("aplausos", cat="interfaz", pan=(lado - 1) * .7)
        self.app.cerrar(self)
        v.descansar()
        texto = tr("Fin de la actividad. Ganas {n} cupones.").format(n=premio)
        if self.modo != "paseo":
            extra = patrocinios.cobrar(v.p, tr(self.acto["nombre"]), "victoria" if self.aciertos >= 2 else "derrota",
                                        deporte=self.modo != "memoria")
            if extra:
                texto += " " + extra
        v.cerrar_turno(texto, .25)


def _vigente(p, j, mundo):
    return (p.app.partida is p and p.j is j and p.mundo is mundo and p in p.app.pila
            and p.cfg["ferias_vivas"] and saneamiento.activo(p) and not p.transicion and not p.jus_preso()
            and not getattr(p, "_combate_interior", None) and mundo.tipo not in ("mar", "recinto"))


def _cerrado():
    return tr("Recinto cerrado. Repara el solar desde el menú de mantenimiento.")


class Visita(Menu):
    def __init__(self, p, ficha, guia):
        self.p, self.j, self.mundo, self.guia = p, p.j, p.mundo, guia
        self.f, self.k, self.d = ficha, ficha["id"], estado(p)
        self.solar = solar(p.dia, self.k)
        self.dia = p.dia
        self.puesto = self.d["puestos"].setdefault(self.k, {})
        if self.puesto.get("dia") != p.dia:
            # La taquilla registra el público de la mañana. Las compras reducen las raciones de hoy.
            visitantes = (sum(map(ord, self.k)) + p.dia) % max(1, ficha["raciones"] // 2)
            self.puesto.update(dia=p.dia, quedan=ficha["raciones"] - visitantes, publico=visitantes, turno=False)
        p.son("multitud", cat="interfaz", vol=.35)
        super().__init__(p.app, tr(ficha["nombre"]), self.filas, intro=tr(ficha["equipo"]))

    def activa(self, pantalla=None):
        p = self.p
        if not (_vigente(p, self.j, self.mundo) and self.guia in p.app.pila and self in p.app.pila
                and p.app.pila[-1] is (pantalla or self)):
            return False
        if p.dia != self.dia or not R.alcance(p, self.solar):
            p.decir(tr("La visita ha terminado. Consulta la cartelera de hoy."), True)
            return False
        if not CU.abierto(p, self.solar):
            p.decir(_cerrado(), True)
            return False
        return True

    def descansar(self):
        p = self.p
        recibo = EP.preparar_alivio(p)
        p.cambiar_animo(3)
        EP.aliviar_actividad(p, recibo)

    def cerrar_turno(self, texto, horas=0):
        p = self.p
        if horas:
            p.pasar_horas(horas)
        if p.app.pila and p.app.pila[-1] is self and p.app.partida is p:
            if p.dia != self.dia:
                p.app.cerrar(self)
            else:
                self.refrescar(False)
            p.decir(texto + " " + _caja(self.d), True)

    def comprar(self, n):
        if self.activa() and self.p.pagar(n * self.f["precio"]):
            self.d["fichas"] += n
            self.p.son("caja", cat="interfaz")
            self.cerrar_turno(tr("Compra realizada."))

    def turno(self):
        if not self.activa() or self.puesto["turno"]:
            return
        self.puesto.update(turno=True, quedan=self.f["raciones"])
        self.p.dar_dinero(self.f["paga"])
        self.p.son("herramienta_banco", cat="interfaz")
        self.cerrar_turno(tr("Turno terminado. Repones la caseta y cobras {paga}.").format(paga=euros(self.f["paga"])), 1.)

    def comer(self):
        if not self.activa() or not self.puesto["quedan"]:
            return
        if self.d["fichas"] < 1:
            return self.sin_ficha()
        self.d["fichas"] -= 1
        self.puesto["quedan"] -= 1
        self.p.ha_comido(40.)
        self.p.ha_bebido(40.)
        self.p.son("plato_servido", cat="interfaz")
        self.descansar()
        self.cerrar_turno(tr(self.f["puesto"]) + ".", .25)

    def canjear(self):
        if not self.activa() or self.k in self.d["recuerdos"] or self.d["cupones"] < self.f["premio"]:
            return
        self.d["cupones"] -= self.f["premio"]
        self.d["recuerdos"].append(self.k)
        self.p.son("bingo_premio", cat="interfaz")
        self.cerrar_turno(tr("Recuerdo para tu colección. {objeto}.").format(objeto=tr(self.f["recuerdo"])))

    def sin_ficha(self):
        self.p.decir(tr("Compra una ficha en la taquilla."), True)

    def jugar(self, a):
        if self.activa():
            if not self.d["fichas"]:
                return self.sin_ficha()
            self.p.app.abrir(Actividad(self, a))

    def filas(self):
        f = self.f
        ayuda = tr("Las fichas y cupones sirven en todos los recintos de esta localidad.")
        yield Opcion(_caja(self.d), lambda: self.repetir(), ayuda=ayuda)
        yield Opcion(tr("Comprar una ficha, {precio}").format(precio=euros(f["precio"])), lambda: self.comprar(1), ayuda=ayuda)
        yield Opcion(tr("Comprar cinco fichas, {precio}").format(precio=euros(5*f["precio"])), lambda: self.comprar(5), ayuda=ayuda)
        for a in f["atracciones"]:
            yield Opcion(tr(a["nombre"]), lambda a=a: self.jugar(a), ayuda=_ayuda(a["modo"]) + " " + _entrada())
        if self.puesto["quedan"]:
            comida = tr("Puesto de comida. {plato}. Quedan {n}.").format(plato=tr(f["puesto"]), n=self.puesto["quedan"])
            yield Opcion(comida, self.comer, ayuda=tr("Una ficha por comida y bebida."))
        if not self.puesto["turno"]:
            yield Opcion(tr(f["oficio"]) + ". " + euros(f["paga"]), self.turno,
                         ayuda=tr("Trabaja una hora una vez al día por recinto. Repón la caseta."))
        if self.k not in self.d["recuerdos"] and self.d["cupones"] >= f["premio"]:
            premio = tr("Canjear {n} cupones por {objeto}").format(n=f["premio"], objeto=tr(f["recuerdo"]))
            yield Opcion(premio, self.canjear, ayuda=tr("Conserva una pieza de cada recinto."))
        visita = tr("Público del puesto esta mañana, {n}.").format(n=self.puesto["publico"])
        yield Opcion(visita, self.repetir, ayuda=tr(f["equipo"]))

    def repetir(self):
        if self.activa():
            self.p.decir(tr(self.f["equipo"]) + " " + _caja(self.d), True)


def opcion(p):
    titulo = tr("Parques, ferias y circos")
    ayuda = tr("Consulta la gira y los recintos fijos. Intro marca el GPS o abre la taquilla al llegar.")
    j, mundo = p.j, p.mundo

    def abrir():
        if not _vigente(p, j, mundo):
            return
        sitios = cartelera(p)

        def visitar(k, dia):
            if not _vigente(p, j, mundo) or p.app.pila[-1] is not guia or dia != p.dia:
                return
            lugar = solar(p.dia, k)
            if not CU.abierto(p, lugar):
                p.decir(_cerrado(), True)
            elif R.alcance(p, lugar):
                p.app.abrir(Visita(p, sitios[k], guia))
            elif saneamiento._calle(p):
                p.fijar_gps(*ER.punto(p, lugar), tr(sitios[k]["nombre"]), radio=R.regla(p, "radio", 8))
                p.repetir_gps_suave()

        def filas():
            for k, f in sitios.items():
                lugar = solar(p.dia, k)
                texto = tr(f["nombre"]) + ". " + _gira(p, k)
                if not R.alcance(p, lugar):
                    texto = p.situar(*ER.punto(p, lugar), texto)
                yield Opcion(texto.strip(), lambda k=k, dia=p.dia: visitar(k, dia), ayuda=ayuda)
            piezas = [tr(sitios[k]["recuerdo"]) for k in estado(p)["recuerdos"] if k in sitios]
            if piezas:
                yield Opcion(tr("Colección de feria") + ". " + ", ".join(piezas), ayuda=ayuda)

        guia = Menu(p.app, titulo, filas, intro=ayuda)
        p.app.abrir(guia)
    return Opcion(titulo, abrir, ayuda=ayuda)
