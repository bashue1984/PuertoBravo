"""Duelos por turnos. Solo los marcadores salen de la arena."""
from . import cuaderno_campo, ciclo_vida, equipo_especial, espiritu_estado, estado_infancia, pacifismo, posesion_estado
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion
from .trucos_ajustes import umbral_espiritu


def _alianza(p):
    n = p.j.comunidad.nucleo
    a = n.get("alianza_alienigena") if isinstance(n, dict) else None
    return a if isinstance(a, dict) and a.get("v") == 1 else None


def _disponible(p):
    return (p.cfg["arena_aurora"] and espiritu_estado.local(p) and espiritu_estado.puede_actuar(p)
            and not estado_infancia.en_curso(p) and ciclo_vida.adulto(p) and p.j.salud > 0
            and not p.transicion and not p.jus_preso() and not equipo_especial.incapacitado(p, p.j)
            and not posesion_estado.activa(p) and not p.sis.posesion.vista_remota())


def _rivales(p):
    resultado = {}
    datos = p.datos.get("arena_aurora")
    if isinstance(datos, list):
        for f in datos:
            if (isinstance(f, dict) and all(isinstance(f.get(k), str) and f[k].strip()
                                           for k in ("id", "nombre", "historia", "secuencia"))
                    and 3 <= len(f["secuencia"]) <= 32 and set(f["secuencia"]) == set("rcb")
                    and all(type(f.get(k)) is int and 1 <= f[k] <= maximo
                            for k, maximo in (("escudo", 300), ("golpe", 100), ("premio", 1000000)))):
                resultado.setdefault(f["id"], f)
    return resultado


def _ganadas(a, ident):
    tabla = a.get("arena")
    n = tabla.get(ident) if isinstance(tabla, dict) else None
    return n if type(n) is int and n > 0 else 0


def _nivel(victorias):
    return min(3, 1 + victorias)


def _premio(f, nivel):
    return f["premio"] * nivel


def _luces(p):
    return (pacifismo.activo(p) or not p.sis.salud_social.puede_combatir()
            or bool(p.mision and p.mision.get("def", {}).get("solo_punos")))


def _guia(luces):
    if luces:
        return tr("Sigue el ritmo sin combatir. Pulsa la tecla de luz del mismo color. F1 repite la señal. Escape deja la partida sin cobrar.")
    return tr("Devuelve el rayo, esquiva la carga y rompe la barrera con un pulso. F1 repite la señal. Escape abandona sin cobrar.")


def _senales(luces):
    if luces:
        return {
            "r": (tr("Luz roja"), tr("Rojo"), tr("Se enciende el arco del norte.")),
            "c": (tr("Luz celeste"), tr("Celeste"), tr("Se enciende el arco del sur.")),
            "b": (tr("Luz blanca"), tr("Blanco"), tr("Se enciende el anillo central.")),
        }
    return {
        "r": (tr("Rayo en camino"), tr("Devolver el rayo"), tr("El rayo rebota en tu brazalete.")),
        "c": (tr("Carga de frente"), tr("Esquivar la carga"), tr("Te apartas y el rival choca con el anillo.")),
        "b": (tr("Barrera alzada"), tr("Lanzar un pulso"), tr("Tu pulso abre una brecha en la barrera.")),
    }


def opciones(p, vigente):
    """El viaje comprueba que la colonia está habitada durante toda la visita."""
    if not _disponible(p) or not _rivales(p):
        return []
    j, cuerpo, mapa = p.j, ciclo_vida.cuerpo(p), p.mundo

    def valido():
        return (_disponible(p) and p.j is j and p.mundo is mapa and ciclo_vida.cuerpo(p) is cuerpo and vigente())

    def entrar():
        if not valido() or not p.app.pila or fila not in getattr(p.app.pila[-1], "opciones", ()):
            return
        a = _alianza(p)
        if a is not None:
            _vestibulo(p, a, valido, p.app.pila[-1])

    fila = Opcion(tr("Arena de Aurora"), entrar, ayuda=tr(
        "Desafía a la Flota Sable, los corsarios y las bestias. Solo cuentan los escudos de la arena. Hay práctica y un circuito pacifista."))
    return [fila]


def _vestibulo(p, a, valido, origen):
    practica = False

    def aqui():
        return (p.app.pila and p.app.pila[-1] is sala and origen in p.app.pila and valido() and _alianza(p) is a)

    def cambiar():
        nonlocal practica
        if aqui():
            practica = not practica
            sala.refrescar()

    def jugar(f, victorias, modo):
        if not aqui() or practica != modo or _ganadas(a, f["id"]) != victorias:
            return
        if _rivales(p).get(f["id"]) != f:
            return
        luces = _luces(p)
        nivel = 1 if modo else _nivel(victorias)

        def continuar():
            return (origen in p.app.pila and sala in p.app.pila and valido() and _alianza(p) is a
                    and _luces(p) == luces and _ganadas(a, f["id"]) == victorias and _rivales(p).get(f["id"]) == f)

        encuentro = Encuentro(p, f, luces, nivel, continuar, modo, a, victorias)
        p.app.abrir(encuentro)
        encuentro.sonar()

    def filas():
        modo = tr("Práctica sin premio") if practica else tr("Competición con premio")
        yield Opcion(modo, cambiar, ayuda=tr(
            "Intro alterna entre competición y práctica. La práctica no cambia el palmarés ni las habilidades."))
        for f in _rivales(p).values():
            n = _ganadas(a, f["id"])
            texto = tr("{nombre}. Victorias, {n}.").format(nombre=tr(f["nombre"]), n=n)
            if not practica:
                nivel = _nivel(n)
                texto += " " + tr("Nivel {nivel}. Premio, {premio}.").format(nivel=nivel, premio=euros(_premio(f, nivel)))
            yield Opcion(texto, lambda f=f, n=n, modo=practica: jugar(f, n, modo), ayuda=tr(f["historia"]) + " " + _guia(_luces(p)))

    titulo = tr("Circuito de luces de Aurora") if _luces(p) else tr("Arena de Aurora")
    sala = Menu(p.app, titulo, filas, intro=tr(
        "Elige un rival. Cada victoria sube su dificultad hasta el tercer nivel. Puedes repetir cualquier prueba."))
    p.app.abrir(sala)


class Encuentro(Menu):
    """Se disputa un punto por turno. Los concursantes no son actores del mapa."""

    def __init__(self, p, ficha, luces, nivel, vigente, practica, alianza, victorias):
        self.p, self.f, self.luces = p, dict(ficha), luces
        self.nivel, self.vigente, self.practica = nivel, vigente, practica
        self.alianza, self.victorias = alianza, victorias
        self.turno, self.fin = 0, ""
        self.senales = _senales(luces)
        self.propio = 100 + 3 * p.nivel("resistencia")
        self.rival = ficha["escudo"] + 20 * (nivel - 1)
        self.racha = 0
        nombre = tr(ficha["nombre"])
        super().__init__(p.app, nombre, self.filas, intro=tr(ficha["historia"]) + " " + _guia(luces))

    def senal(self):
        secuencia = self.f["secuencia"]
        return secuencia[(self.turno + (0 if self.practica else self.victorias)) % len(secuencia)]

    def sonar(self):
        self.app.son({"r": "menu_ajuste", "c": "paso_acera1", "b": "teletransporte"}[self.senal()], vol=.45)

    def resumen(self):
        return tr("Turno {n}. {senal}. Tu escudo, {propio}. Escudo rival, {rival}.").format(
            n=self.turno + 1, senal=self.senales[self.senal()][0], propio=self.propio, rival=self.rival)

    def filas(self):
        if self.fin:
            yield Opcion(self.fin, ayuda=tr("Vuelve a la lista de rivales para jugar otra vez."))
            return
        numero = self.turno
        pista = self.resumen()
        yield Opcion(pista, lambda: self.repetir(numero), ayuda=pista + " " + _guia(self.luces))
        for k, (_, texto, _) in self.senales.items():
            yield Opcion(texto, lambda k=k: self.responder(k, numero), ayuda=pista + " " + _guia(self.luces), callado=True)

    def activo(self, turno):
        return not self.fin and turno == self.turno and self.app.pila and self.app.pila[-1] is self and self.vigente()

    def repetir(self, turno):
        if self.activo(turno):
            self.sonar()
            self.p.decir(self.resumen(), True)

    def responder(self, opcion, turno):
        if not self.activo(turno):
            return
        p, clave = self.p, self.senal()
        self.turno += 1
        acertar = opcion == clave or (not self.luces and clave == "r" and p.truco("devolver_disparos"))
        if acertar:
            self.racha += 1
            impacto = 30 + 2 * p.nivel("punteria") + 5 * min(3, self.racha - 1)
            if not self.luces and p.truco("espiritu_letal") and p.truco_espiritu() >= umbral_espiritu():
                impacto = self.rival
            self.rival = max(0, self.rival - impacto)
            relato = self.senales[clave][2]
        else:
            self.racha = 0
            if p.truco("invencible"):
                relato = tr("Fallo. Tu escudo invencible aguanta.")
            else:
                self.propio = max(0, self.propio - self.f["golpe"] - 5 * (self.nivel - 1))
                relato = tr("Fallo. Pierdes parte de tu escudo.")
        if not self.propio or not self.rival:
            self.terminar()
            self.i = 0
            self.refrescar(False)
            p.decir(relato + " " + self.fin, True)
            return
        self.refrescar(False)
        self.sonar()
        p.decir(relato + " " + self.resumen(), True)

    def terminar(self):
        if not self.activo(self.turno) or self.propio and self.rival:
            return
        if not self.practica:
            cuaderno_campo.encuentro(self.p, self.f["id"], True, "arena")
        if self.propio == 0:
            self.fin = tr("Se agotó tu escudo. Puedes volver a intentarlo sin perder dinero ni salud.")
            self.app.son("menu_borde")
        elif self.practica:
            self.fin = tr("Práctica superada. El marcador oficial no cambia.")
            self.app.son("menu_ok")
        else:
            n = self.victorias + 1
            premio = _premio(self.f, self.nivel)
            self.fin = tr("Victoria. Recibes {premio}. Victorias ante este rival, {n}.").format(premio=euros(premio), n=n)
            if not isinstance(self.alianza.get("arena"), dict):
                self.alianza["arena"] = {}
            self.alianza["arena"][self.f["id"]] = n
            self.p.dar_dinero(premio)
            self.p.ganar_xp("resistencia" if self.luces else "punteria", 5 * self.nivel)
