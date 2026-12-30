"""Carreras por tramos. Los circuitos prestan equipo y el cronómetro avanza solo al elegir."""
import random

from . import estado_redes as ER, espiritu_estado as E, estres_personas as EP, posesion_estado
from . import flota_viajera, patrocinios
from .estado_infancia import en_curso as infancia
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


def _pistas(p):
    vistas = set()
    for f in p.datos.get("carreras_epocas", ()):
        if (isinstance(f, dict) and all(isinstance(f.get(k), str) and f[k].strip() for k in ("id", "nombre", "pista", "sonido"))
                and f["id"] not in vistas and f.get("grupo") in ("tierra", "orbita", "aire")
                and type(f.get("ritmo")) is int and 30 <= f["ritmo"] <= 3000
                and type(f.get("reserva")) is int and 2 <= f["reserva"] <= 6
                and type(f.get("premio")) is int and 1 <= f["premio"] <= 1000000
                and isinstance(f.get("tramos"), list) and len(f["tramos"]) == 3
                and all(isinstance(t, str) and t.strip() for t in f["tramos"])):
            vistas.add(f["id"])
            yield f


def _permiso(p):
    return (getattr(p.cfg, "v", p.cfg).get("carreras_epocas", True) and E.local(p) and E.puede_actuar(p)
            and not posesion_estado.activa(p) and not infancia(p) and not p.jus_preso() and not p.transicion and p.j.salud > 0)


def _historial(p, anio, hogar):
    if hogar:
        d = ER.cuenta(p).setdefault("deporte_aurora", {})
    elif anio is None:
        d = ER.zona(p)
    else:
        d = ER.cuenta(p).setdefault("historicas", {}).setdefault(str(anio), {})
    tabla = d.setdefault("circuitos", {})
    if not isinstance(tabla, dict):
        tabla = d["circuitos"] = {}
    for k, ficha in tuple(tabla.items()):
        if not (isinstance(ficha, dict) and all(type(ficha.get(c)) is int for c in ("total", "ganadas", "marca"))
                and 0 <= ficha["ganadas"] <= ficha["total"] and ficha["marca"] > 0):
            tabla.pop(k)
    return tabla


def _tiempo(t):
    if t < 10:
        return tr("{d} décimas de segundo").format(d=t)
    if t < 20:
        return tr("Un segundo y {d} décimas").format(d=t % 10)
    return tr("{s} segundos y {d} décimas").format(s=t // 10, d=t % 10)


def _ayuda():
    return tr("Elige el lado de la puerta y luego el ritmo. Reserva en curvas, mantén el ritmo en pasos estrechos y acelera en rectas.")


def _lados():
    return tr("Izquierda"), tr("Centro"), tr("Derecha")


def _ritmos():
    return tr("Reservar fuerzas"), tr("Mantener el ritmo"), tr("Acelerar a fondo")


def _resumen(datos):
    if not datos:
        return tr("Sin marca todavía.")
    return tr("Mejor tiempo, {tiempo}. Victorias, {n} de {total}.").format(
        tiempo=_tiempo(datos["marca"]), n=datos["ganadas"], total=datos["total"])


def opciones(p, anio, vigente, *, hogar=False):
    """La misma parrilla admite los mapas físicos, los capítulos del tomo y la visita al planeta."""
    if not _permiso(p):
        return []
    pistas = list(_pistas(p))
    if not pistas:
        return []
    titulo = tr("Carreras de Aurora") if hogar else tr("Carreras de la época")
    mundo, j, cuerpo = p.mundo, p.j, p.j.comunidad.ciclo_vida.get("jugador")

    def permitido():
        return (p.mundo is mundo and p.j is j and j.comunidad.ciclo_vida.get("jugador") is cuerpo
                and _permiso(p) and vigente())

    def abrir():
        if not permitido() or not p.app.pila:
            return
        origen = p.app.pila[-1]
        if entrada not in getattr(origen, "opciones", ()):
            return
        p.app.abrir(Campeonato(p, titulo, pistas, anio, hogar, lambda: origen in p.app.pila and permitido()))

    entrada = Opcion(titulo, abrir,
                     ayuda=tr("Abre los circuitos de tierra, aire y órbita. Compite sin pagar entrada ni apostar. El equipo está incluido."))
    return [entrada]


class Campeonato(Menu):
    def __init__(self, p, titulo, pistas, anio, hogar, permitido):
        self.p, self.permitido, self.pistas = p, permitido, pistas
        self.hogar = hogar
        self.datos = _historial(p, anio, hogar)
        self.fecha = ER.era(p) if anio is None else anio
        self.grupo = "orbita" if hogar or self.fecha >= 2100 else "tierra" if self.fecha < 1900 else "aire"
        self.en_calle = anio is None and not hogar
        super().__init__(p.app, titulo, self.filas,
                         intro=tr("Cada categoría tiene su premio y su récord local. Gana en todas las de un grupo para llevarte la copa."))

    def activa(self, pantalla):
        return self in self.p.app.pila and self.p.app.pila[-1] is pantalla and self.permitido()

    def vehiculo(self):
        v = self.p.j.veh if self.en_calle else None
        if v and not getattr(self.p, "pasajero", None) and not v.muerto and v.salud > 0 and getattr(v, "ardiendo", -1) < 0:
            return v

    def equipo(self, f):
        v = self.vehiculo()
        if v and v.modelo.get("id") == f["id"]:
            return tr("En competición con {nombre}.").format(nombre=v.nombre)
        flota = self.p.j.flota_portatil.unidades
        ficha = flota.get(f["id"]) if isinstance(flota, dict) else None
        if isinstance(ficha, dict) and not ficha.get("prestamo") and (self.en_calle or self.p.truco("inventario_epocas")):
            return tr("Corres con el modelo guardado en tu inventario. Al terminar seguirá allí.")
        if self.en_calle and not ficha and flota_viajera.adquirida(self.p, f["id"]):
            return tr("Tu flota aporta el vehículo. La organización lo devuelve al lugar de origen.")
        return tr("El circuito te presta el equipo solo para esta carrera.")

    def abrir(self, f):
        if self.activa(self):
            self.app.abrir(Carrera(self, f))

    def filas(self):
        grupos = {"tierra": tr("Monturas y carros"), "aire": tr("Copa aérea"), "orbita": tr("Copa orbital")}
        for grupo in sorted(grupos, key=lambda g: g != self.grupo):
            pruebas = [f for f in self.pistas if f["grupo"] == grupo]
            if not pruebas:
                continue
            ganadas = sum(bool(self.datos.get(f["id"], {}).get("ganadas")) for f in pruebas)
            estado = (tr("Copa conseguida") if ganadas == len(pruebas)
                      else tr("Categorías ganadas, {ganadas} de {total}").format(ganadas=ganadas, total=len(pruebas)))
            yield Opcion(grupos[grupo] + ". " + estado, lambda pruebas=pruebas, grupo=grupo: self.parrilla(grupos[grupo], pruebas),
                         ayuda=tr("Elige una carrera de la copa. Puedes repetir cualquier prueba y mejorar tus marcas."))
        v = self.vehiculo()
        if v:
            f = next((f for f in self.pistas if f["id"] == v.modelo.get("id")), None)
            if f is None:
                # La modalidad libre se corre contra rivales del mismo modelo y no regala otro vehículo.
                f = dict(self.pistas[0], id="libre", nombre=v.nombre, pista=tr("Circuito abierto"),
                         tramos=[tr("Giro de salida"), tr("Puerta de control"), tr("Recta de meta")],
                         sonido=v.modelo.get("motor") or "menu_ok", ritmo=100)
            fila = Opcion(tr("Competir al mando de {nombre}").format(nombre=v.nombre),
                          lambda: self.abrir(f) if self.vehiculo() is v and fila in self.opciones else None,
                          ayuda=tr("Los rivales usan tu modelo. El vehículo, sus ocupantes y la misión siguen donde estaban."))
            yield fila

    def parrilla(self, titulo, pruebas):
        if not self.activa(self):
            return

        def iniciar(f):
            if self.activa(menu):
                self.app.abrir(Carrera(self, f))

        def filas():
            for f in pruebas:
                datos = self.datos.get(f["id"])
                estado = _resumen(datos)
                if not datos or not datos["ganadas"]:
                    estado += " " + tr("Primer triunfo, {premio}.").format(premio=euros(f["premio"]))
                yield Opcion(tr(f["nombre"]) + ". " + tr(f["pista"]) + ". " + estado, lambda f=f: iniciar(f),
                             ayuda=self.equipo(f) + " " + _ayuda())

        menu = Menu(self.app, titulo, filas)
        self.app.abrir(menu)


class Carrera(Menu):
    """Cada tramo permite comprobar la dirección en mono y volver a elegir antes de pasar la puerta."""
    def __init__(self, copa, ficha):
        self.copa, self.f = copa, ficha
        self.energia, self.lado, self.n = ficha["reserva"], None, 0
        self.relojes = [0, 0, 0]
        self.limpios = 0
        self.ultimo = ""
        self.final = ""
        self.veh = copa.vehiculo()
        anteriores = copa.datos.get(ficha["id"], {}).get("total", 0)
        azar = random.Random(f"{copa.fecha}/{ficha['id']}/{anteriores}")
        # Dos pasadas de cada obstáculo. Hay reserva para las dos rectas incluso si salen seguidas.
        formas = [0, 1, 2] * 2
        azar.shuffle(formas)
        self.puertas = [(forma, azar.randrange(3), azar.randint(0, 4), azar.randint(3, 8)) for forma in formas]
        super().__init__(copa.app, self.indicaciones, self.filas, intro=_ayuda())

    def activa(self, n):
        return self.n == n and self.copa.activa(self) and self.veh is self.copa.vehiculo()

    def al_entrar(self):
        if not self.final and self.lado is None:
            self.senal()
        super().al_entrar()

    def senal(self):
        forma, objetivo, _, _ = self.puertas[self.n]
        self.app.son(self.f["sonido"], cat="interfaz", vol=.38, pan=(objetivo - 1) * .8, tono=.8 + .2 * forma)

    def puesto(self):
        return 1 + sum(v < self.relojes[0] for v in self.relojes[1:])

    def indicaciones(self):
        if self.final:
            return self.final
        forma, objetivo, _, _ = self.puertas[self.n]
        tipo = (tr("Curva"), tr("Paso estrecho"), tr("Recta"))[forma]
        texto = tr("Tramo {n} de {total}. {lugar}. {tipo}. Puerta, {lado}. Reserva, {energia}.").format(
            n=self.n + 1, total=len(self.puertas), lugar=tr(self.f["tramos"][forma]), tipo=tipo,
            lado=_lados()[objetivo], energia=self.energia)
        if self.lado is not None:
            return texto + " " + tr("Has elegido {lado}. Elige el ritmo.").format(lado=_lados()[self.lado])
        return (self.ultimo + " " + texto).strip()

    def filas(self):
        n = self.n
        if self.final:
            yield Opcion(tr("Repetir la carrera"), lambda: self.repetir(n), ayuda=tr("Nueva salida en la misma pista con otras puertas."))
            yield Opcion(tr("Resultados de la carrera"), lambda: self.app.decir(self.final, True),
                         ayuda=tr("Escucha otra vez el puesto, el tiempo y el premio."))
            return
        if self.lado is None:
            for i, nombre in enumerate(_lados()):
                yield Opcion(nombre, lambda i=i: self.elegir(n, i), ayuda=tr("Elige por dónde pasar. Podrás corregirlo antes de elegir el ritmo."))
        else:
            for i, nombre in enumerate(_ritmos()):
                ayuda = (tr("Recupera una unidad de reserva. Es el mejor ritmo en curva."),
                         tr("Cruza un paso estrecho sin perder tiempo ni gastar reserva."),
                         tr("Gasta una unidad de reserva. Es el ritmo más rápido en recta."))[i]
                if i != 2 or self.energia:
                    yield Opcion(nombre, lambda i=i, lado=self.lado: self.avanzar(n, lado, i), ayuda=ayuda)
            yield Opcion(tr("Cambiar de lado"), lambda: self.elegir(n, None),
                         ayuda=tr("Vuelve a elegir por dónde pasar sin perder tiempo."))
        yield Opcion(tr("Repetir la puerta"), lambda: self.recordar(n),
                     ayuda=tr("Repite el sonido y la dirección de la puerta. No avanza el cronómetro."))

    def recordar(self, n):
        if self.activa(n) and not self.final:
            self.senal()
            self.app.decir(self.indicaciones(), True)

    def elegir(self, n, lado):
        if self.activa(n) and (self.lado is None) != (lado is None):
            self.lado, self.i = lado, 0
            self.al_entrar()

    def avanzar(self, n, lado, ritmo):
        if (not self.activa(n) or lado != self.lado or self.lado is None or self.final
                or (ritmo == 2 and not self.energia)):
            return
        forma, objetivo, rival, segundo = self.puertas[n]
        falta = abs(lado - objetivo) * 12 + abs(ritmo - forma) * 6
        self.limpios = self.limpios + 1 if not falta else 0
        base = self.f["ritmo"] + (1 - forma) * 12
        self.relojes[0] += base + falta - min(2, self.limpios // 2)
        self.relojes[1] += base + rival
        self.relojes[2] += base + segundo
        self.energia = min(self.f["reserva"], self.energia + 1 - ritmo)
        self.n, self.lado, self.i = n + 1, None, 0
        puesto = self.puesto()
        if self.n == len(self.puertas):
            self.meta(puesto)
        else:
            comentario = (tr("Paso limpio.") if not falta else
                          tr("Pierdes {tiempo}.").format(tiempo=_tiempo(falta)))
            self.ultimo = comentario + " " + tr("Puesto {puesto} de tres.").format(puesto=puesto)
        self.al_entrar()

    def meta(self, puesto):
        if self.final or self.n != len(self.puertas):
            return
        tiempo = self.relojes[0]
        d = self.copa.datos.setdefault(self.f["id"], dict(total=0, ganadas=0, marca=tiempo))
        premio = self.f["premio"] if puesto == 1 and not d["ganadas"] else 0
        d.update(total=d["total"] + 1, ganadas=d["ganadas"] + int(puesto == 1), marca=min(tiempo, d["marca"]))
        self.final = tr("Meta en {pista}. Puesto {puesto} de tres. Tiempo, {tiempo}.").format(
            pista=tr(self.f["pista"]), puesto=puesto, tiempo=_tiempo(tiempo))
        self.final += " " + _resumen(d)
        p = self.copa.p
        if puesto == 1:
            self.app.son("aplausos", cat="interfaz", vol=.55)
        if premio:
            self.final += " " + tr("Primer triunfo, {premio}.").format(premio=euros(premio))
            p.dar_dinero(premio)
        extra = patrocinios.cobrar(p, tr(self.f["nombre"]), "victoria" if puesto == 1 else "derrota",
                                     anio=None if self.copa.en_calle else self.copa.fecha, aurora=self.copa.hogar)
        if extra:
            self.final += " " + extra
        recibo = EP.preparar_alivio(p)
        p.cambiar_animo(3)
        EP.aliviar_actividad(p, recibo)

    def repetir(self, n):
        if self.activa(n) and self.final:
            self.app.cerrar(self)
            self.app.abrir(Carrera(self.copa, self.f))
