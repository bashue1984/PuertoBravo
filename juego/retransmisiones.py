"""Radio y televisión portátiles: hechos de la simulación local, sin escenas inventadas.

La pantalla no mueve al jugador ni al oyente. Avanza la Partida exactamente una
vez por fotograma y recibe sonidos emitidos por ataques que realmente ocurrieron.
Los informes guardados se leen aparte; jamás se reproducen como sonido en directo.
"""
import json

import pygame

from . import canales_juegos, emisiones_campo, traje_sigilo_estado as TS
from .i18n import tr
from .menus import Menu, Opcion

TELEVISOR = "televisor_portatil"


def activo(p):
    return (not p.en_servidor and not p.online_activo() and not p.es_anfitrion()
            and getattr(p.app, "enlace", None) is None and p.truco("directos_portatiles"))


def asegurar_televisor(p):
    if activo(p) and not p.j.objetos.get(TELEVISOR, 0):
        p.j.objetos[TELEVISOR] = 1


def _corre(p):
    if not p.truco("velocidad_mundo"):
        return True
    from .trucos import AJ, _num
    return _num(p.tru().get("velocidad"), AJ("velocidad_inicial")) > 0


def actuales(p):
    """Fotografía de lo que está físicamente activo en el mapa cargado."""
    if not activo(p):
        return []
    from . import trucos_conflictos, trucos_policia
    out = [dict(e) for e in trucos_conflictos.activos(p) if e.get("mapa") == p.mundo.id]
    for q in trucos_policia.activos(p):
        out.append(dict(id="policia:" + str(q.id), mapa=p.mundo.id, estado="activo", actor_ids=[q.id],
                        texto=tr("Agente rebelde activo: {nombre}.").format(nombre=q.nombre)))
    if p.j.estrellas:
        out.append(dict(id="busqueda", mapa=p.mundo.id, estado="activo",
                        texto=tr("La policía mantiene una búsqueda de nivel {nivel} en {mapa}.").format(
                            nivel=p.j.estrellas, mapa=p.mundo.nombre)))
    if not _corre(p):
        for e in out:
            e["estado"] = "pausado"
    return out


def informes(p):
    from . import trucos_conflictos, trucos_policia
    from . import desapariciones_noticias
    lista = trucos_conflictos.eventos(p) + trucos_policia.eventos(p) + desapariciones_noticias.eventos(p)
    for i, n in enumerate(p.tru().get("noticias", [])):
        if isinstance(n, dict) and n.get("texto"):
            lista.append(dict(n, id="noticia:" + str(i), estado="terminado"))
    lista = [dict(e) for e in lista if isinstance(e, dict) and e.get("texto")]
    return sorted(lista, key=lambda e: (e.get("dia", 0), e.get("hora", 0)))[-80:]


def _clave(e):
    return json.dumps(e, ensure_ascii=False, sort_keys=True, default=str)


def emitir(p, texto, sonido=None, actores=()):
    """Solo lo llama un suceso real; sin pantalla no añade sonidos ni historias."""
    cima = p.app.pila[-1] if p.app.pila else None
    if isinstance(cima, Directo) and cima.p is p and cima.valido() and _corre(p):
        cima.emitir(texto, sonido, actores)


def fuera_de_vista(p):
    """La calle no puede localizarte por un receptor bajo techo ni atravesar el traje."""
    return TS.activo(p) or bajo_techo(p)


def bajo_techo(p):
    """En la simulación de la calle no se ve a quien usa un receptor dentro.

    En un recorrido, la lista de la sala sí puede ver al jugador. En el menú
    del local cuenta el edificio, aunque no suene su canal de ambiente.
    """
    if not getattr(p, "_directo_portatil", False):
        return False
    escena = getattr(p, "_combate_interior", None)
    if escena is not None and not escena.terminada:
        return p.mundo is not escena.mundo
    lugar = getattr(p, "_local", None)
    if lugar is None or lugar.mapa != p.mundo.id:
        return False
    from . import combate_interiores
    return combate_interiores.es_edificio(lugar)


def avanzar_mundo(p, dt):
    """Un receptor avanza la simulación una vez, sin entregar sus teclas al cuerpo."""
    teclas = p.app.teclas
    p.app.teclas = set()
    anterior = getattr(p, "_directo_portatil", False)
    p._directo_portatil = True
    try:
        p.actualizar(dt)
    finally:
        p._directo_portatil = anterior
        p.app.teclas = teclas


class Directo:
    pausa_mundo = False

    def __init__(self, p, medio):
        self.p, self.app, self.medio = p, p.app, medio
        self.mapa = p.mundo.id
        self.i, self.cerrada, self.canales = 0, False, []
        self.pendientes, self.ultimo = [], ""
        self.espera = 0.0
        self.vistos = {_clave(e) for e in informes(p)}

    def valido(self):
        return (not self.cerrada and self.app.partida is self.p and activo(self.p)
                and self.p.mundo.id == self.mapa and self.p.j.salud > 0 and not self.p.transicion)

    def ayuda(self):
        return tr("Flechas izquierda y derecha eligen un suceso actual; Intro o punto repiten su estado. H lee informes anteriores, identificados como informes. F1 repite estas teclas. Escape apaga y vuelve. El mundo sigue funcionando; con velocidad del mundo a cero queda parado. No te desplaza al lugar de la noticia.")

    def al_entrar(self):
        self.app.decir(tr("{medio}: conexión con {mapa}. {ayuda}").format(
            medio=self.medio, mapa=self.p.mundo.nombre, ayuda=self.ayuda()), True)
        self.leer()

    def texto(self):
        estado = tr("Mundo parado: sin nuevos sucesos en directo.") if not _corre(self.p) else tr("En directo.")
        lista = actuales(self.p)
        if not lista:
            return estado + " " + tr("No hay enfrentamientos registrados activos en este mapa.")
        self.i %= len(lista)
        e = lista[self.i]
        if e.get("estado") == "pausado" and _corre(self.p):
            estado = tr("Suceso en pausa: no se simula ahora.")
        detalle = []
        for q in self.p.personas:
            if q.id in e.get("actor_ids", ()) and not q.muerto:
                detalle.append(tr("{nombre}: salud {salud}, posición {x}, {y}.").format(
                    nombre=q.nombre, salud=int(q.salud), x=int(q.x), y=int(q.y)))
        return (estado + " " + str(e["texto"]) + " " + " ".join(detalle) + " "
                + tr("Suceso {n} de {total}.").format(n=self.i + 1, total=len(lista)))

    def leer(self):
        self.app.decir(self.texto(), True)

    def emitir(self, texto, sonido, actores):
        self.canales = [c for c in self.canales if not c.fin]
        if sonido:
            # La toma pertenece al ataque real. No se desplaza el oyente ni se
            # reproduce un ambiente grabado que finja que sigue el combate.
            while len(self.canales) >= 8:
                self.canales.pop(0).parar()
            self.canales.append(self.app.mez.sonar(sonido, vol=0.38, cat="interfaz"))
        if texto and texto != self.ultimo and texto not in self.pendientes:
            self.pendientes.append(str(texto))
            del self.pendientes[:-8]

    def _parar(self):
        for c in self.canales:
            c.parar()
        self.canales.clear()
        self.pendientes.clear()

    def cerrar(self):
        self._parar()
        self.app.cerrar(self)

    def cerrado(self):
        self.cerrada = True
        self._parar()
        # Son teclas del dispositivo del juego, nunca del teclado de Windows.
        self.app.teclas.clear()

    def tecla(self, ev):
        if not self.valido():
            self.cerrar()
        elif ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            self.cerrar()
        elif ev.key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.i += 1 if ev.key == pygame.K_RIGHT else -1
            self.leer()
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_PERIOD):
            self.leer()
        elif ev.key == pygame.K_F1:
            self.app.decir(self.ayuda(), True)
        elif ev.key == pygame.K_h:
            lista = informes(self.p)
            texto = tr("Informes anteriores, no una transmisión en directo.")
            if lista:
                texto += " " + " ".join(tr("Día {dia}. {texto}").format(dia=e.get("dia", "?"), texto=e["texto"]) for e in lista[-6:])
            else:
                texto += " " + tr("No hay informes guardados.")
            self.app.decir(texto, True)

    def actualizar(self, dt):
        if not self.valido():
            self.cerrar()
            return
        # App.paso solo actualiza la pantalla superior. El mundo avanza aquí
        # una vez; sus propias reglas aplican velocidad cero, red y transiciones.
        avanzar_mundo(self.p, dt)
        if not self.valido() or not self.app.pila or self.app.pila[-1] is not self:
            self._parar()
            self.app.cerrar(self)
            self.app.teclas.clear()
            return
        if not _corre(self.p):
            self._parar()
            return
        for e in informes(self.p):
            clave = _clave(e)
            if clave not in self.vistos:
                self.vistos.add(clave)
                if e.get("mapa", self.mapa) == self.mapa:
                    self.emitir(e["texto"], None, e.get("actores", ()))
        # No retiene todos los informes de una sesión muy larga.
        if len(self.vistos) > 160:
            self.vistos = {_clave(e) for e in informes(self.p)}
        self.espera -= dt
        if self.pendientes and self.espera <= 0:
            self.ultimo = self.pendientes.pop(0)
            self.app.decir(tr("En directo: {texto}").format(texto=self.ultimo))
            self.espera = 2.5


def abrir(p, medio):
    if not activo(p):
        p.app.decir(tr("Los directos portátiles necesitan su truco activado y una partida sin conexión."), True)
        return
    asegurar_televisor(p)
    p.app.abrir(Directo(p, medio))


def menu(p):
    if not activo(p):
        return
    asegurar_televisor(p)
    ayuda = tr("Escucha los sucesos reales del mapa actual mientras el mundo sigue funcionando. No cambia tu posición. Escape apaga; H distingue los informes anteriores del directo.")
    p.app.abrir(Menu(p.app, tr("Televisión y radio en directo"), [
        Opcion(tr("Televisión en directo en el móvil"), lambda: abrir(p, tr("Televisión del móvil")), ayuda=ayuda),
        Opcion(tr("Radio en directo en el móvil"), lambda: abrir(p, tr("Radio del móvil")), ayuda=ayuda)]
        + emisiones_campo.canales(p, vigente=lambda: activo(p))
        + canales_juegos.opciones(p, vigente=lambda: activo(p))
        + p.sis.emisoras_locales.opciones_aurora()))


def opciones_movil(p, Opcion=Opcion):
    if not activo(p):
        return []
    asegurar_televisor(p)
    return [Opcion(tr("Televisión y radio en directo"), lambda: menu(p),
                   ayuda=tr("Abre televisión o radio con sucesos reales del mapa actual. Recibes además un televisor portátil único en Inventario; queda guardado aunque apagues el truco, pero emitir requiere activarlo."))]


def opciones_inventario(p):
    asegurar_televisor(p)
    if not p.j.objetos.get(TELEVISOR, 0):
        return []
    return [Opcion(tr("Televisor portátil"), lambda: abrir(p, tr("Televisor portátil")),
                   ayuda=tr("Equipo único guardado en tu inventario. Intro conecta con sucesos reales del mapa cargado. El mundo sigue funcionando; Escape apaga y vuelve. Necesita Directos portátiles activado y jugar sin conexión."))]
