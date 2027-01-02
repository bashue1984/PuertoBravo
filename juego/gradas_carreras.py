"""Parrilla, vehículos de préstamo y retransmisiones de los circuitos de la localidad."""
import random
from copy import deepcopy

from . import azar_comun, carreras_ilegales, coche_pareja, combate_interiores, contactos_vivos, ocio
from . import nucleo_estado as NE, posesion_estado, vehiculo_nucleo, vehiculos_inventario as VI
from .edificios import es_pista
from .estado_infancia import en_curso as infancia
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


def _local(p):
    return (NE.local(p) and not p.transicion and not p.jus_preso() and p.j.salud > 0
            and not infancia(p) and not posesion_estado.activa(p))


def _vigente(p, l, menu, *hijos):
    pila = p.app.pila
    return (p.app.partida is p and not p.transicion and p.mundo.id == l.mapa and p.mundo.lugares.get(l.id) is l
            and pila[-(2 + len(hijos)):] == [p, menu(), *hijos])


def _circuitos(p):
    return [c for c in p.datos["carreras"] if c.get("mapa", "puerto_bravo") == p.mundo.id and c.get("tipo") != "aire"]


def _admite(p, modelo):
    return (p.mundo.tipo != "mar" or modelo.get("barco") or modelo.get("submarino")
            or p.truco("navegar_con_cualquiera"))


def _disponibles(p):
    """Cada miembro aporta las fichas de su vida actual. Nunca se busca por nombre."""
    flotas = [(None, VI.registros(p))]
    for miembro in NE.vivos(p):
        if contactos_vivos.disponible_nucleo(p, miembro) and not NE.espiritual(p, miembro["vida"]):
            flotas.append((miembro, miembro["vida"].get("vehiculos_inventario")))
    for miembro, flota in flotas:
        if not isinstance(flota, dict):
            continue
        for modelo, f in flota.items():
            if (modelo not in p.modelos or not _admite(p, p.modelos[modelo]) or not isinstance(f, dict)
                    or f.get("modelo") != modelo or not f.get("nombre") or f.get("prestamo")
                    or not isinstance(d := f.get("datos"), dict) or d.get("modelo") != modelo
                    or d.get("motor_roto") or d.get("ardiendo") or d.get("alquilado") or d.get("salud", 0) <= 0):
                continue
            if miembro is None and VI.activo(p, modelo):
                continue
            yield miembro, f


def _prestar(p, miembro, ficha):
    # Un préstamo temporal vuelve al núcleo al bajar, incluso tras guardar y cargar al volante.
    v = p._veh_de_dict(deepcopy(ficha["datos"]), p.j.x, p.j.y)
    if vehiculo_nucleo.prestar(p, v, miembro):
        if p.mundo.tipo == "mar":
            v._agua_libre = True
        p._subir(v, False)
    if p.j.veh is not v:
        p.quitar_vehiculo(v)


def _preparar(p, l, menu):
    if not _vigente(p, l, menu) or not _local(p) or p.j.veh:
        return
    coche_pareja.actualizar_inventario(p)

    def sacar(miembro, ficha):
        if not _vigente(p, l, menu, flota):
            return
        if (not _local(p) or p.j.veh or p.interior or getattr(p, "_combate_interior", None)
                or getattr(p, "pasajero", None) or getattr(p, "_local", None) or p.vuelo_alt() > 0
                or not any(m is miembro and f is ficha for m, f in _disponibles(p))):
            p.app.son("error")
            return p.decir(tr("Ese vehículo ya no está disponible."), True)
        origen = menu()
        p.app.cerrar(flota)
        p.app.cerrar(origen)
        if p.app.pila[-1:] != [p] or not _local(p) or p.j.veh:
            return
        if miembro is None:
            VI._sacar(p, ficha)
        else:
            _prestar(p, miembro, ficha)
        if p.j.veh and p.app.pila[-1:] == [p]:
            origen.i = 0
            origen.antes = tr("Al volante de {nombre}. Elige la carrera o la pista de prácticas.").format(nombre=p.j.veh.nombre)
            p.app.abrir(origen)

    def opciones_flota():
        ops = []
        for miembro, ficha in _disponibles(p):
            texto = (tr("Pedir prestado {vehiculo} a {nombre}").format(vehiculo=ficha["nombre"], nombre=miembro["nombre"])
                     if miembro else ficha["nombre"])
            ops.append(Opcion(texto, lambda m=miembro, f=ficha: sacar(m, f),
                              ayuda=tr("Intro te pone al volante. Al bajar, el vehículo vuelve al inventario de su dueño.")))
        return ops or [Opcion(tr("No hay vehículos disponibles."),
                              ayuda=tr("Ven al volante o guarda un vehículo con F al bajar. También puedes pedir uno del inventario de tu núcleo."))]

    flota = Menu(p.app, tr("Preparar un vehículo"), opciones_flota)
    p.app.abrir(flota)


def _nombre(piloto):
    return " ".join(filter(None, (piloto["nombre"], piloto.get("apodo"))))


class Retransmision(Menu):
    """El orden de paso no cambia al repetir un anuncio o saltar hasta la meta."""
    def __init__(self, p, origen, circuito, pilotos, campo, elegido, apuesta):
        self.p, self.origen, self.jugador = p, origen, p.j
        self.nombres = {k: _nombre(v) for k, v in pilotos.items()}
        self.campo, self.elegido, self.apuesta = campo, elegido, apuesta
        self.circuito = circuito["nombre"]
        self.ordenes, self.meta = azar_comun.caballos_correr(campo, random, max(2, len(circuito["puntos"]) - 1))
        self.intervalo = max(1, ocio.AJ("caballos_duracion")) / len(self.ordenes)
        self.tiempo, self.indice, self.resultado = 0., 0, ""
        self.motor = "motor_lancha" if p.mundo.tipo == "mar" else "motor_deportivo"
        super().__init__(p.app, self.anuncio, self.filas)

    def anuncio(self):
        if self.resultado:
            return self.resultado
        orden = self.ordenes[self.indice]
        parte = tr("Control {i} de {n}. En cabeza, {a}. Detrás, {b}.").format(
            i=self.indice + 1, n=len(self.ordenes), a=self.nombres[orden[0]], b=self.nombres[orden[1]])
        if self.elegido:
            parte += " " + tr("Tu piloto, {nombre}, va en el puesto {puesto}.").format(
                nombre=self.nombres[self.elegido], puesto=orden.index(self.elegido) + 1)
        return self.circuito + ". " + parte

    def filas(self):
        if not self.resultado:
            yield Opcion(tr("Siguiente control"), self.avanzar,
                         ayuda=tr("La carrera avanza sola. Intro adelanta un tramo. Escape anuncia el resultado y liquida la apuesta."))
        yield Opcion(tr("Resultados de la carrera") if self.resultado else tr("Repetir la clasificación"),
                     lambda: self.app.decir(self.anuncio(), True), ayuda=tr("Vuelve a oír el último parte sin adelantar la carrera."))
        for i, k in enumerate(self.ordenes[self.indice], 1):
            yield Opcion(tr("Puesto {puesto}. {nombre}").format(puesto=i, nombre=self.nombres[k]),
                         lambda: self.app.decir(self.anuncio(), True), ayuda=tr("Vuelve a oír el último parte sin adelantar la carrera."))

    def vigente(self):
        return self.p.j is self.jugador and _local(self.p)

    def terminar(self):
        if self.resultado or not self.vigente():
            return
        self.indice = len(self.ordenes) - 1
        self.resultado = tr("Meta. Gana {nombre}.").format(nombre=self.nombres[self.meta[0]])
        self.app.son("aplausos", cat="interfaz", vol=.55)
        if self.elegido:
            premio, puesto = azar_comun.caballos_premio(self.campo, self.elegido, "ganador", self.apuesta, self.meta, ocio.AJ("caballos_colocado"))
            if premio:
                self.resultado += " " + tr("Cobras {importe}, incluida la apuesta.").format(importe=euros(premio))
                self.p.dar_dinero(premio)
            else:
                self.resultado += " " + tr("Tu piloto acaba en el puesto {puesto}. Pierdes {importe}.").format(
                    puesto=puesto, importe=euros(self.apuesta))

    def avanzar(self):
        if self.app.pila[-1:] != [self] or self.resultado or not self.vigente():
            return
        self.tiempo, self.i = 0., 0
        if self.indice + 2 >= len(self.ordenes):
            self.terminar()
        else:
            self.indice += 1
            self.app.son(self.motor, cat="interfaz", vol=.45, pan=.6 if self.indice % 2 else -.6)
        self.al_entrar()

    def actualizar(self, dt):
        super().actualizar(dt)
        if not self.resultado:
            self.tiempo += dt
            if self.tiempo >= self.intervalo:
                self.avanzar()

    def cerrado(self):
        if not self.resultado and self.app.pila[-1:] == [self.origen]:
            self.terminar()
            self.origen.antes = self.resultado


def _gradas(p, l, menu, circuitos):
    if not _vigente(p, l, menu) or not _local(p):
        return
    pilotos = {r["id"]: r for r in carreras_ilegales.PILOTOS}
    if len(pilotos) < 2:
        return p.decir(tr("Hoy no hay carreras"), True)
    campo = azar_comun.caballos_campo(random, list(pilotos.values()), max(2, ocio.AJ.entero("caballos_corredores")), ocio.AJ("caballos_margen"))
    juego = ocio.de(p, "juegos_ocio", "caballos") or {}
    importes = [n for n in juego.get("apuestas", ()) if isinstance(n, int) and n > 0]
    prueba = cantidad = 0

    def cambiar_carrera(d):
        nonlocal prueba
        prueba = (prueba + d) % len(circuitos)

    def cambiar_apuesta(d):
        nonlocal cantidad
        cantidad = (cantidad + d) % len(importes)

    def salir(elegido=None):
        if (not _vigente(p, l, menu, taquilla) or not _local(p)
                or not any(actual is circuitos[prueba] for actual in _circuitos(p))):
            return
        apuesta = importes[cantidad] if elegido else 0
        if apuesta > p.j.dinero:
            p.app.son("error")
            return p.decir(tr("No llevas suficiente dinero para esa apuesta."), True)
        carrera = Retransmision(p, menu(), circuitos[prueba], pilotos, campo, elegido, apuesta)
        if apuesta and not p.pagar(apuesta):
            return
        p.app.cerrar(taquilla)
        p.app.son(carrera.motor, cat="interfaz", vol=.55)
        p.app.abrir(carrera)

    def filas():
        yield Opcion(tr("Ver sin apostar"), salir, ayuda=tr("Escucha la carrera desde las gradas sin gastar dinero."))
        if len(circuitos) > 1:
            yield Opcion(lambda: tr("Circuito. {nombre}").format(nombre=circuitos[prueba]["nombre"]), ajuste=cambiar_carrera,
                         ayuda=tr("Con izquierda y derecha eliges el circuito."))
        if importes:
            yield Opcion(lambda: tr("Cantidad: {v}").format(v=euros(importes[cantidad])), ajuste=cambiar_apuesta,
                         ayuda=tr("Con izquierda y derecha cambias la apuesta. Luego elige un piloto con Intro."))
        for corredor in campo:
            piloto = pilotos[corredor["id"]]
            nombre = _nombre(piloto)
            coche = piloto.get("coche") if p.mundo.tipo != "mar" else None
            ayuda = (coche + ". " if coche else "") + tr("La cuota incluye lo que apuestas. Solo cobras si gana tu piloto.")
            if importes:
                yield Opcion(lambda nombre=nombre, c=corredor: tr("Apostar {importe} por {nombre}. Cuota, {cuota}").format(
                    importe=euros(importes[cantidad]), nombre=nombre, cuota=ocio.cuota_txt(c)),
                    lambda k=corredor["id"]: salir(k), ayuda=ayuda)
            else:
                yield Opcion(nombre, ayuda=coche or nombre)

    taquilla = Menu(p.app, lambda: tr("Gradas. {nombre}. Tienes {saldo}.").format(
        nombre=circuitos[prueba]["nombre"], saldo=euros(p.j.dinero)), filas)
    p.app.abrir(taquilla)


def opciones(p, l, menu):
    """El lugar se obtiene al pulsar Intro, cuando ya se ha construido la primera lista."""
    circuitos = _circuitos(p)
    vehiculo = p.j.veh

    def correr(c):
        if not _vigente(p, l, menu) or p.j.veh is not vehiculo or not any(actual is c for actual in _circuitos(p)):
            return
        if not vehiculo:
            p.app.son("error")
            p.decir(tr("Necesitas un vehículo para correr."), True)
            return
        if (vehiculo not in p.vehiculos or vehiculo.muerto or vehiculo.salud <= 0 or vehiculo.ardiendo >= 0
                or getattr(p, "pasajero", None) or not _admite(p, vehiculo.modelo)):
            return p.decir(tr("Ese vehículo ya no está disponible."), True)
        if abs(vehiculo.vel) > 3:
            return p.decir(tr("Detén el vehículo primero."), True)
        if p.mision:
            return p.decir(tr("No puedes correr durante una misión."), True)
        p.app.cerrar(menu())
        p.empezar_carrera(c)

    def practicar():
        if _vigente(p, l, menu) and _local(p):
            combate_interiores.abrir(p, l)

    ops = []
    if _local(p) and not vehiculo:
        ops.append(Opcion(tr("Preparar un vehículo"), lambda: _preparar(p, l, menu),
                          ayuda=tr("Elige un vehículo de tu inventario o del núcleo. También puedes venir al volante.")))
    for c in circuitos:
        ganada = c["id"] in p.j.stats["carreras"]
        texto = tr("{nombre}: premio de {premio} euros, {tiempo} segundos").format(
            nombre=c["nombre"], premio=c["premio"] // 3 if ganada else c["premio"], tiempo=c["tiempo"])
        if ganada:
            texto += tr(", ya ganada")
        if vehiculo:
            texto += " " + tr("Competir al mando de {nombre}").format(nombre=vehiculo.nombre)
        ops.append(Opcion(texto, lambda c=c: correr(c),
                          ayuda=tr("Empieza al momento: pasa por los puntos de control antes de que se acabe el tiempo. La primera vez que la ganas cobras el premio entero; las siguientes, un tercio.")))
    if not circuitos:
        ops.append(Opcion(tr("Hoy no hay carreras"), ayuda=tr("En esta localidad no se corre ninguna carrera.")))
    elif _local(p):
        ops.append(Opcion(tr("Ver carreras y apostar"), lambda: _gradas(p, l, menu, circuitos),
                          ayuda=tr("Elige el circuito y escucha a los pilotos. Puedes apostar por quien ganará o ver la carrera gratis.")))
    if _local(p) and es_pista(l):
        ops.append(Opcion(tr("Pista de prácticas"), practicar,
                          ayuda=tr("Entra en la pista para practicar con otros pilotos. No hay apuestas ni premios.")))
    return ops
