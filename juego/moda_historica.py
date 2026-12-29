"""Prendas del vestuario común y cosméticos del cuerpo que los lleva."""
from . import ciclo_vida as C, espiritu_estado as E, posesion_estado as PE, proteccion_jugador as PJ, vestuario
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


def _disponible(p):
    return (E.local(p) and p.cfg["epoca_moda"] and not p.transicion and p.j.salud > 0
            and not PE.activa(p) and not E.en_espiritu(p) and C.adulto(p))


def _tocador(p):
    """Las consultas frecuentes no crean una vida ni añaden datos a la partida."""
    ciclo = getattr(p.j, "ciclo_vida", None)
    cuerpo = ciclo.get("jugador") if isinstance(ciclo, dict) else None
    ficha = cuerpo.get("tocador") if isinstance(cuerpo, dict) else None
    return ficha if isinstance(ficha, dict) else {}


def _susceptible(p):
    return _disponible(p) and p.sis.salud.activo() and not p.sis.salud.inmune() and not PJ.sin_dano(p)


def _efecto(p):
    nivel = _tocador(p).get("plomo")
    return nivel if nivel in (1, 2) and _susceptible(p) else 0


def punteria(p):
    return -min(25, vestuario.AJ("plomo_punteria")) / 100.0 if _efecto(p) else 0.


def paso(p):
    if _efecto(p) == 2 and not p.truco("reservas_fisicas"):
        return 1. - min(25, vestuario.AJ("plomo_cansancio")) / 100.
    return 1.


def estado(p):
    nivel = _efecto(p)
    if nivel == 2:
        return tr("El plomo te causa dolor de cabeza y cansancio. Ve al hospital.")
    if nivel == 1:
        return tr("Sientes dolor de cabeza por el plomo. Ve al hospital.")
    return ""


def aspecto(p):
    producto = _tocador(p).get("producto")
    if producto and _disponible(p):
        return tr("con albayalde histórico") if producto == "albayalde" else tr("con polvos sin plomo")
    return ""


def al_dia(p, dia):
    t = _tocador(p)
    marca = t.get("dia")
    if t.get("producto") != "albayalde" or not _susceptible(p) or E.finito(marca) and dia <= marca:
        return
    antes = _efecto(p)
    if antes < 2:
        t.update(plomo=antes + 1, dia=dia)
        p.son("animo_baja", cat="interfaz")
        p.decir(estado(p))


def opciones_hospital(p):
    t = _tocador(p)
    if not t.get("plomo") or not _disponible(p):
        return []

    def atender():
        if _tocador(p) is not t or not _disponible(p) or not t.get("plomo"):
            return
        if t.get("producto") == "albayalde":
            t.pop("producto")
        t.pop("plomo")
        t.pop("dia", None)
        p.son("curar", cat="interfaz")
        p.app.decir(tr("Termina el tratamiento. Desaparecen los efectos del albayalde."), True)

    return [Opcion(tr("Revisar la exposición al plomo"), atender,
                   ayuda=tr("El hospital retira el albayalde y trata sus efectos sin coste. No altera otras dolencias."))]


def _preferida(anio):
    if anio < -3000:
        return "moda_piel"
    if anio < -700:
        return "moda_bronce"
    if anio < 500:
        return "moda_romana"
    if anio < 1500:
        return "moda_medieval"
    if anio < 1800:
        return "moda_xvi"
    if anio < 1914:
        return "moda_viaje"
    if anio <= 1918:
        return "moda_trinchera"
    if anio < 1939:
        return "moda_campana"
    if anio <= 1945:
        return "moda_lana"
    return "moda_actual"


def opciones(p, anio=None):
    if not _disponible(p):
        return []
    j, cuerpo = p.j, C.cuerpo(p)

    def abrir():
        if _disponible(p) and p.j is j and C.cuerpo(p) is cuerpo:
            p.app.abrir(Tocador(p, anio or getattr(p.mundo, "epoca", None) or 2026))

    return [Opcion(tr("Vestuario de época"), abrir,
                   ayuda=tr("Elige ropa de cualquier época y prueba el maquillaje. Las prendas compradas quedan en tu armario."))]


class Tocador(Menu):
    def __init__(self, p, anio):
        self.p, self.j, self.cuerpo = p, p.j, C.cuerpo(p)
        self.preferida = _preferida(anio)
        super().__init__(p.app, tr("Vestuario de época"), self.filas)

    def vigente(self, pantalla):
        return (self.app.pila and self.app.pila[-1] is pantalla and self in self.app.pila
                and _disponible(self.p) and self.p.j is self.j and C.cuerpo(self.p) is self.cuerpo)

    def vestir(self, pr, mia):
        p = self.p
        if not self.vigente(self) or vestuario.es_tuyo(p, "prenda", pr["nombre"]) != mia:
            return
        if mia:
            aviso = p.sis.ropa_usada.no_se_pone("prendas", pr["nombre"])
            if aviso:
                return self.app.decir(aviso, True)
        elif not p.pagar(pr["precio"]):
            return
        self.antes = vestuario.poner_prenda(p, pr)
        self.al_entrar()

    def maquillar(self, producto):
        if not self.vigente(self):
            return
        t = _tocador(self.p)
        self.cuerpo["tocador"] = t
        if producto:
            t["producto"] = producto
        else:
            t.pop("producto", None)
        if producto == "albayalde" and _susceptible(self.p) and not t.get("plomo"):
            t.update(plomo=1, dia=self.p.dia)
        mensaje = (tr("Tu aspecto cambia. Vas {aspecto}.").format(aspecto=aspecto(self.p)) if producto
                   else tr("Te retiras el maquillaje."))
        self.refrescar(False)
        self.app.decir((mensaje + " " + estado(self.p)).strip(), True)

    def confirmar(self):
        if not self.vigente(self):
            return

        def aceptar():
            if self.vigente(aviso):
                self.app.cerrar(aviso)
                self.maquillar("albayalde")

        aviso = Menu(self.app, riesgo(), [
            Opcion(tr("Cancelar"), lambda: self.app.cerrar(aviso), ayuda=tr("Conservas tu aspecto actual.")),
            Opcion(tr("Usar el albayalde"), aceptar, ayuda=riesgo()),
        ])
        self.app.abrir(aviso)

    def filas(self):
        prendas = [pr for pr in self.p.datos.get("prendas", []) if str(pr.get("id", "")).startswith("moda_")
                   and pr.get("nombre") and type(pr.get("precio")) is int and pr["precio"] >= 0]
        for pr in sorted(prendas, key=lambda x: x["id"] != self.preferida):
            mia = vestuario.es_tuyo(self.p, "prenda", pr["nombre"])
            estado_prenda = tr("En tu armario") if mia else euros(pr["precio"])
            if self.j.ropa == pr["nombre"].lower():
                estado_prenda = tr("Llevas esta prenda")
            yield Opcion(pr["nombre"] + ". " + estado_prenda, lambda f=pr, m=mia: self.vestir(f, m), ayuda=pr.get("desc"))
        t = _tocador(self.p)
        if t.get("producto") != "moderno":
            yield Opcion(tr("Polvos modernos sin plomo"), lambda: self.maquillar("moderno"),
                         ayuda=tr("Una muestra gratuita. Cambia tu aspecto sin aumentar la exposición al plomo."))
        if t.get("producto") != "albayalde":
            yield Opcion(tr("Albayalde histórico con plomo. Riesgo de intoxicación."), self.confirmar, ayuda=riesgo())
        if t.get("producto"):
            yield Opcion(tr("Retirar el maquillaje"), lambda: self.maquillar(None),
                         ayuda=tr("Detiene la exposición. Si hay síntomas, pide una revisión en el hospital."))
        texto = estado(self.p)
        if texto:
            yield Opcion(texto, ayuda=riesgo())


def riesgo():
    return tr("El albayalde contiene plomo. Puede afectar a la puntería y, si lo sigues usando, hacer que andes más despacio. El hospital ofrece tratamiento.")
