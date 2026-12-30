"""Tribuna abierta. Los textos son de la partida local y nunca se envían a un generador de voz."""
from . import alivio_actividades as AA, espiritu_estado, estado_infancia, estado_redes, posesion_estado, registro
from .i18n import tr
from .menus import EntradaTexto, Menu, Opcion


def _programa(anio):
    yield (tr("El sonido de la lluvia"),
           tr("Cerré los ojos en la puerta de casa. Las gotas en las hojas marcaron el camino al jardín y el agua en la piedra me señaló la plaza. Por fin entendí el mapa de mi barrio."),
           tr("¿Y cuando no llueve? Prueba a seguir los ecos de tus pasos. Cambian al llegar a un espacio abierto."))
    yield (tr("Un huerto para compartir"),
           tr("Dejé un puñado de semillas en la puerta. A la semana alguien trajo agua. Ahora la primera cosecha de nuestro huerto es para quien acaba de llegar."),
           tr("¿Quién se encarga del huerto? Cada persona enseña a la siguiente lo que sabe cultivar."))
    yield (tr("La pausa en la música"),
           tr("Dad tres palmadas y esperad la cuarta. ¿La habéis oído por dentro? Acabáis de tocar una nota que nadie más puede oír."),
           tr("¿Y si cada cual lleva otro ritmo? Entonces la pausa nos da tiempo para escucharnos."))
    if anio >= 2186:
        yield (tr("Cartas entre mundos"),
               tr("Envié una pregunta a otra estrella. Mi nieta recibió la respuesta y añadió su propia pregunta. Nuestra conversación ya dura tres vidas."),
               tr("¿Qué pregunté? Qué sonido le recordaba a alguien su hogar."))
    elif anio < 1900:
        yield (tr("Memoria del camino"),
               tr("En el camino aprendí un verso por cada cruce. Hoy puedo guiar a mi familia al valle con una canción."),
               tr("¿Y si cambia el camino? Quien vuelve primero nos canta el verso nuevo."))
    else:
        yield (tr("La última parada"),
               tr("El último autobús siempre salía vacío. Lo retrasamos cinco minutos y se llenó de gente que terminaba su turno."),
               tr("¿Cómo dimos con el horario? Hablamos con la gente que llegaba tarde a la parada."))


def _disponible(q):
    return (q.activo and q.tipo in ("civil", "aliado") and not q.muerto and q.salud > 0
            and not q.hostil and not q.tag and q.estado not in ("huye", "ataca") and not any(
                getattr(q, k, None) for k in ("rehen", "reducido", "dormido", "inconsciente", "ko", "t_gas")))


class Tribuna:
    def __init__(self, p, anio):
        self.p, self.app, self.j, self.mundo = p, p.app, p.j, p.mundo
        self.escena = getattr(p, "_combate_interior", None)
        self.anio = estado_redes.era(p) if anio is None else anio
        self.temas = list(_programa(self.anio))

    def vigente(self, menu=None):
        p = self.p
        return (self.app.partida is p and p.j is self.j and p.mundo is self.mundo and not p.transicion
                and getattr(p, "_combate_interior", None) is self.escena and self.j.salud > 0
                and espiritu_estado.local(p) and espiritu_estado.puede_actuar(p)
                and not posesion_estado.activa(p) and not estado_infancia.activa(p)
                and (menu is None or self.app.pila and self.app.pila[-1] is menu))

    def opcion(self, texto, accion, ayuda=None):
        def elegir():
            if self.vigente() and self.app.pila:
                m = self.app.pila[-1]
                if o in getattr(m, "opciones", ()):
                    accion(m)

        o = Opcion(texto, elegir, ayuda=ayuda)
        return o

    def escribir(self, m, titulo, maximo, propuestas, hecho):
        def aceptar(texto):
            if self.vigente(m):
                limpio = " ".join(texto.split())[:maximo]
                if limpio:
                    hecho(limpio)
                else:
                    self.p.decir(tr("El texto está vacío. No se ha guardado nada."), True)

        cuadro = EntradaTexto(self.app, titulo, aceptar, maximo=maximo, propuestas=propuestas)
        protegido = cuadro.al_aceptar

        def entregar(texto):
            # Consumir también las confirmaciones que el control del personaje rechaza.
            if cuadro.aceptado and cuadro.al_aceptar is None:
                cuadro.aceptado = False
                protegido(texto)

        cuadro.al_aceptar = entregar
        self.app.abrir(cuadro)

    def hablar(self, m):
        def tema_elegido(tema):
            ejemplo = tr("Hoy quiero que cada persona aquí cuente su primer recuerdo sobre {tema}. El mío empieza en casa.").format(tema=tema)
            propuestas = [texto for titulo, texto, _ in self.temas if titulo == tema] + [ejemplo]
            self.escribir(m, tr("Tu charla. Pulsa Intro para darla."), 1200,
                          propuestas, lambda texto: self.presentar(self.j.nombre, tema, texto))

        self.escribir(m, tr("Elige un tema o escribe el tuyo"), 120,
                      [t[0] for t in self.temas], tema_elegido)

    def ponentes(self, _):
        def filas():
            locales = [q for q in self.p.personas if _disponible(q)]
            for i, (titulo, texto, respuesta) in enumerate(self.temas):
                q = locales[(i + self.p.dia - 1) % len(locales)] if i < len(locales) else None
                if q:
                    ficha = getattr(q, "ficha", None) or {}
                    nombre = ficha.get("nombre") or q.nombre
                else:
                    nombre = ("Naira", "Elio", "Sira", "Amaro")[i]
                yield self.opcion(tr("{nombre}. {tema}").format(nombre=nombre, tema=titulo),
                                  lambda _, n=nombre, t=titulo, x=texto, r=respuesta, q=q:
                                  self.invitar(q, n, t, x, r))

        self.app.abrir(Menu(self.app, tr("Ponentes de hoy"), filas))

    def sigue(self, q):
        if q is None or q in self.p.personas and _disponible(q):
            return True
        self.p.decir(tr("La persona que iba a hablar ya no está disponible."), True)
        return False

    def invitar(self, q, nombre, titulo, texto, respuesta):
        def dar(tema, cuerpo, replica):
            if self.sigue(q):
                self.presentar(nombre, tema, cuerpo, replica, q)

        def improvisar(tema):
            cuerpo = tr("Me habéis propuesto hablar de {tema}. Me gustaría oír a dos personas que no estén de acuerdo. Al terminar, cada una defenderá la idea de la otra.").format(tema=tema)
            dar(tema, cuerpo, tr("¿Cómo sabrán que se han entendido? Cada persona puede corregir la versión que ha dado la otra."))

        self.app.abrir(Menu(self.app, nombre, [
            self.opcion(tr("Escuchar la charla"), lambda _: dar(titulo, texto, respuesta)),
            self.opcion(tr("Proponer otro tema"),
                        lambda menu: self.escribir(menu, tr("Tema para el ponente"), 120, [], improvisar))]))

    def presentar(self, nombre, tema, texto, respuesta=None, q=None):
        propia = respuesta is None
        entrada = dict(dia=self.p.dia, anio=self.anio, ponente=nombre, tema=tema, texto=texto, propia=propia)
        historial = self.j.honra.setdefault("tribuna_artes", [])
        historial.insert(0, entrada)
        del historial[20:]
        clave = "charlas_dadas" if propia else "charlas_escuchadas"
        self.j.stats[clave] = self.j.stats.get(clave, 0) + 1
        AA.terminar(self.p, AA.preparar(self.p))
        reaccion = tr("El público aplaude. Una mano se alza entre las primeras filas.")

        def turno(m):
            def anotar(replica):
                entrada["respuesta"] = replica
                m.refrescar(False)
                with registro.privado():
                    self.p.decir(tr("{respuesta} La sala se llena de aplausos.").format(respuesta=replica), True)

            if propia:
                self.escribir(m, tr("¿Cómo podemos ponerlo en práctica?"), 600,
                              [tr("Probadlo en pareja y contadnos qué cambiaríais.")], anotar)
            elif self.sigue(q):
                anotar(respuesta)

        def filas():
            yield self.opcion(tr("Repetir la charla"), lambda _: self.leer(entrada))
            if "respuesta" not in entrada:
                yield self.opcion(tr("Responder al público") if propia else tr("Abrir el turno de preguntas"), turno)

        self.app.abrir(Menu(self.app, tr("Después de la charla"), filas))
        self.leer(entrada, reaccion)

    def leer(self, entrada, final=""):
        with registro.privado():
            inicio = tr("{nombre}. {tema}").format(nombre=entrada["ponente"], tema=entrada["tema"])
            self.p.decir(" ".join(v for v in (inicio + ".", entrada["texto"], entrada.get("respuesta"), final) if v), True)

    def historial(self, _):
        filas = []
        for h in self.j.honra.get("tribuna_artes", []):
            titulo = tr("{nombre}, día {dia}, año {anio}").format(
                nombre=h["ponente"], dia=h["dia"], anio=h["anio"])
            filas.append(self.opcion(titulo, lambda _, h=h: self.leer(h)))
        self.app.abrir(Menu(self.app, tr("Últimas veinte charlas"),
                            filas or [Opcion(tr("Aún no hay charlas."))]))


def opciones(p, anio=None):
    sala = Tribuna(p, anio)
    if not sala.vigente():
        return []
    return [sala.opcion(tr("Dar una charla"), sala.hablar,
                        tr("Escribe el tema y la charla o elige propuestas. El historial se guarda en tu partida.")),
            sala.opcion(tr("Escuchar a los ponentes"), sala.ponentes),
            sala.opcion(tr("Historial de charlas"), sala.historial)]
