"""La superficie de Aurora conserva sus cuatro distritos al margen de los convoyes de Meridiano."""
import pygame

from . import festival, menus_fauna, trabajo_campo, arena_aurora, carreras_epocas, nave_alienigena as nave, orbita, senderos
from . import cartelera_artes, cenit
from .i18n import tr
from .menus import Menu, Opcion


DISTRITOS = ("delta", "diques", "jardines", "tres_soles")
TRANSITO = ("paradas", "pos", "patrulla", "hielo", "baja", "eco_aliado", "laboratorio", "reposo", "lote_creado")


def liberada(a):
    return a.get("aurora", {}).get("repatriacion") is True


def planos(p):
    mapas = {}
    for f in p.datos.get("hogar_aurora", ()):
        if (f.get("id") not in DISTRITOS or f["id"] in mapas or not senderos.plano_valido(f.get("filas"), 4)
                or type(f.get("enemigos")) is not int or not 1 <= f["enemigos"] <= 3
                or not isinstance(f.get("paradas"), list) or len(f["paradas"]) != 4
                or not all(isinstance(s, str) and s.strip() for s in (
                    f.get("nombre"), f.get("tripulante"), f.get("vida"), f.get("hecho"), f.get("mision"), *f["paradas"]))):
            return
        mapas[f["id"]] = f
    reglas = next((r for r in p.datos.get("equipo_orbital", ()) if r.get("id") == "expedicion"), {})
    if len(mapas) == len(DISTRITOS) and all(type(reglas.get(k)) is int and 1 <= reglas[k] <= 10000 for k in orbita.REGLAS):
        return mapas, reglas


def _abordo(p, a):
    v = p.j.veh
    return (v and v.propio and not v.muerto and v.modelo.get("familia_local") in (nave.ID, nave.PLATILLO, nave.LANZADERA)
            and nave._tripulacion(p, a))


def _permiso(p, a):
    return (p.cfg["hogar_aurora"] and p.j.comunidad.nucleo.get("alianza_alienigena") is a
            and orbita._adulto(p) and not p.caida and not p.sis.posesion.vista_remota()
            and not p.rendido and not getattr(p, "capturado", False)
            and (a.get("aurora", {}).get("aterrizaje") or a.get("aurora", {}).get("ofrecido") is True
                 or _abordo(p, a)))


def embarcar(p, a):
    if (not p.j.veh or not a or a.get("aurora", {}).get("ofrecido") or not _abordo(p, a)
            or not p.app.pila or p.app.pila[-1] is not p or p.mision or p.trabajo or p.guerra
            or not _permiso(p, a) or not senderos.permiso(p, "hogar_aurora")() or not planos(p)):
        return
    a.setdefault("aurora", {})["ofrecido"] = True
    _abrir(p, a)


def opciones(p, a):
    if not a or not _permiso(p, a) or not senderos.permiso(p, "hogar_aurora")() or not planos(p):
        return []

    def entrar():
        if p.app.pila and fila in getattr(p.app.pila[-1], "opciones", ()) and _permiso(p, a):
            _abrir(p, a)

    nombre = tr("Aurora, mundo natal") if liberada(a) else tr("Recuperar Aurora")
    fila = Opcion(nombre, entrar, ayuda=tr("El viaje conserva el punto de regreso y el avance de la expedición a Meridiano."))
    return [fila]


def _fin(p, a):
    """Solo se retiran señales de rescate. Se conservan los favores y el resto de encargos."""
    d = a["aurora"]
    if liberada(a) or d.get("distritos") != list(DISTRITOS):
        return
    d.update(repatriacion=True, sector=0)
    k = a.pop("baliza", None)
    p._senal_alienigena = None
    p.sis.nucleo._auxilio_visitante = None
    lugar = p.lugares.get(k)
    destinos = {lugar.nombre} if lugar else set()
    for zona in p.sis.socorro.datos().get("mapas", {}).values():
        r = zona.pop("senal", None)
        if r and r.get("gps"):
            destinos.add(r["gps"])
    if not p.mision and p.gps and p.gps.get("nombre") in destinos:
        p.cancelar_gps()
    p.son("notificacion", cat="interfaz")


def _abrir(p, a):
    datos = planos(p)
    if not datos or not _permiso(p, a):
        return
    mapas, reglas = datos
    permiso = senderos.permiso(p, "hogar_aurora")
    if not permiso():
        return
    d = a.setdefault("aurora", {})
    d["ofrecido"] = True
    app = p.app

    def vigente():
        return permiso() and _permiso(p, a) and a.get("aurora") is d and plaza in app.pila

    def juegos():
        return vigente() and liberada(a)

    def ir(distrito=None):
        visita = distrito is not None
        if not vigente() or app.pila[-1] is not plaza or visita != liberada(a):
            return
        if visita:
            sector = DISTRITOS.index(distrito)
            partida = {"sector": sector, "repatriacion": True}
            for campo in ("poderes", "energia"):
                if campo in d:
                    partida[campo] = d[campo]
            plano = {k: dict(f, enemigos=0) for k, f in mapas.items()}
        else:
            d["aterrizaje"] = True
            partida = d
            plano = {k: dict(f, tripulante="") for k, f in mapas.items()}
        def valido():
            return vigente() and visita == liberada(a)
        app.abrir(Superficie(p, partida, plano, reglas, valido, a))

    def filas():
        if d.get("aterrizaje"):
            yield from trabajo_campo.opciones(p, 2186, vigente, aurora=True)
            yield from menus_fauna.opciones(p, 2186, vigente)
        if liberada(a):
            yield Opcion(tr("El pueblo ha vuelto a Aurora. Los rescates han terminado."))
            yield from cenit.opcion(p, contexto=juegos)
            if p.cfg["arena_aurora"]:
                yield from arena_aurora.opciones(p, lambda: juegos() and p.cfg["arena_aurora"])
            yield from festival.opciones(p, 2186, juegos, aurora=True)
            yield from cartelera_artes.opciones(p, 2186, juegos)
            if p.cfg["carreras_epocas"]:
                yield from carreras_epocas.opciones(p, 2186, juegos, hogar=True)
            for k in DISTRITOS:
                yield Opcion(tr("Visitar {nombre}").format(nombre=tr(mapas[k]["nombre"])), lambda k=k: ir(k),
                             ayuda=tr("Recorre el barrio repoblado. J localiza a los habitantes y Escape vuelve a la plaza."))
            return
        if d.get("aterrizaje"):
            yield Opcion(tr("Reanudar la misión en Aurora"), ir,
                         ayuda=tr("Continúa desde el último punto del distrito. Recupera su instalación y despeja la zona antes de salir."))
            n = len(d.get("distritos", []))
            r = sum(mapas[k]["enemigos"].bit_count() for k in DISTRITOS[n+1:])
            patrulla = d.get("patrulla", {})
            r += sum(1 for q in patrulla.values() if q.get("salud", 0) > 0)
            yield Opcion(tr("Distritos recuperados, {n} de cuatro. Quedan {r} enemigos.").format(n=n, r=r))
        else:
            yield Opcion(tr("Viajar a Aurora"), ir, ayuda=tr("Aterriza en el delta. Los encargos se conservan al volver a la nave."))
            yield Opcion(tr("Seguir a bordo") if p.j.veh else tr("Ahora no"), lambda: app.cerrar(plaza),
                         ayuda=tr("La invitación sigue en Misiones disponibles y en Contacto alienígena, incluso si cambias de vehículo o vas a pie."))

    intro = None if d.get("aterrizaje") else tr("Nuestra gente espera en órbita. ¿Nos ayudarás a despejar los cuatro distritos? "
                                               "Quedan corsarios humanos y alienígenas de la Flota Sable.")
    class Invitacion(Menu):
        def tecla(self, ev):
            if (ev.key == pygame.K_d and not getattr(ev, "mod", 0) & (pygame.KMOD_ALT | pygame.KMOD_CTRL | pygame.KMOD_SHIFT)
                    and not d.get("aterrizaje") and app.pila[-2:] == [p, self] and vigente()
                    and _abordo(p, a) and getattr(ev, "nueva_pulsacion", not getattr(ev, "repeat", False))):
                app.cerrar(self)
                if app.pila and app.pila[-1] is p:
                    return p.tecla(ev)
                return
            return super().tecla(ev)

    plaza = Invitacion(app, tr("Aurora, mundo natal"), [], intro=intro)
    plaza._fuente = filas
    app.abrir(plaza)


class Superficie(orbita.Expedicion):
    sectores = DISTRITOS
    sin_prision = True

    def __init__(self, p, d, mapas, reglas, vigente, alianza):
        self.alianza = alianza
        self.visita = liberada(alianza)
        super().__init__(p, d, mapas, reglas, vigente, lambda *args: "")

    def cerrado(self):
        super().cerrado()
        if self.visita and self.vigente() and "poderes" in self.d:
            # Las visitas cambian de barrio sin volver a iniciar la campaña.
            self.alianza["aurora"].update(poderes=self.d["poderes"], energia=self.d["energia"])

    def informe_mision(self):
        if self.visita:
            return tr("Control de Misión. {sector} está en paz. N localiza a los habitantes. Sal por la cuarta parada.").format(sector=self.titulo)
        return super().informe_mision() + " " + tr("La nave se queda atrás. Avanza a pie. "
                                                      "Tu emisor sustituye al arma de la calle. El segundo punto recarga el traje una vez. "
                                                      "El traje de potencia para la calle se desbloquea al liberar Aurora.")

    def guia_orbital(self):
        if self.visita:
            return senderos.ayuda() + " " + tr("Ahora el barrio es seguro. J busca habitantes.")
        return senderos.ayuda() + " " + tr("Activa el primer punto y llega a la salida sin enemigos. "
                                         "Q selecciona, Espacio dispara y T negocia la retirada. I abre los poderes.")

    def tecla(self, ev):
        if not self.app.pila or self.app.pila[-1] is not self or not self.vigente():
            return super().tecla(ev)
        if (ev.key == pygame.K_j and self.visita and self.radar.cerca()
                and not getattr(ev, "mod", 0) & (pygame.KMOD_CTRL | pygame.KMOD_ALT)):
            self.radar.parar()
            return self.anunciar(self.radar.cerca()[0] + ". " + tr(self.mapas[self.clave]["vida"]))
        if ev.key == pygame.K_p:
            return self.anunciar(self.guia_orbital())
        if not self.visita and ev.key in (pygame.K_n, pygame.K_j):
            return self.anunciar(tr("La tripulación espera en órbita hasta que la superficie quede despejada."))
        return super().tecla(ev)

    def visitar(self):
        n = self.mapa[self.pos]
        m = self.mapas[self.clave]
        if self.visita:
            if n == "4":
                return self.app.cerrar(self)
            return self.leer(tr(m["vida"]))
        if n == "1" and 1 not in self.visitados:
            self.app.son("menu_ok")
            self.visitados.add(1)
            self.d["paradas"] = sorted(self.visitados)
            self.destino = 4
            return self.leer(tr(m["hecho"]))
        if n == "2" and 2 not in self.visitados:
            self.d.update(salud=100, energia=100)
            self.visitados.add(2)
            self.d["paradas"] = sorted(self.visitados)
            return self.leer(tr("La estación restaura la energía y el traje."))
        return super().visitar()

    def siguiente(self):
        if not self.vigente() or self.visita or 1 not in self.visitados:
            return
        if self.patrulla:
            return self.leer(tr("Quedan fuerzas hostiles. Pulsa Q para localizarlas o T para negociar su retirada."))
        d = self.d
        n = d["sector"] + 1
        d["distritos"] = list(DISTRITOS[:n])
        for k in TRANSITO:
            d.pop(k, None)
        d.update(salud=100, energia=100)
        if n < len(DISTRITOS):
            self.cargar(n)
            self.al_entrar()
            return
        _fin(self.p, self.alianza)
        self.app.cerrar(self)
        self.anunciar(tr("En Aurora ya no quedan enemigos. Gracias por abrir el camino. Hemos vuelto a casa. "
                         "Las carreras y la arena te esperan en la plaza.") + " " +
                      tr("Control de Misión. Ya puedes llevar el traje de potencia en la calle. "
                         "Pulsa I y entra en Armas, Hechizos, Biónica y traje de potencia."))
