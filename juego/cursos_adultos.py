"""Tu propio instituto: los cursos para adultos de las academias, hasta sacarte el título.

Se empieza por el primero (o por el segundo, si ya tienes algún título de academia). Cada curso se paga, tiene unas clases y acaba en un
examen con preguntas de cada asignatura. Una clase al día: suena, explican y eliges qué haces; lo que atiendes prepara la
asignatura que toca, y a veces te sacan a la pizarra. También se repasa por tu cuenta desde el móvil (Tus estudios) o en la academia.

La nota de cada asignatura sale de lo que aciertas y de lo preparado que vas. Lo aprobado se guarda; lo suspenso va a la
recuperación, unos días después. Si vuelve a quedar demasiado, se repite el curso, con parte de lo estudiado. Con la opción
«cursos_propios» en «ano», el examen no llega hasta que pasa un año del juego: este año un curso y el que viene, el siguiente.

Para qué sirve el título, en cursos.py. El estado, en j.cursos. En un servidor en línea no está, y se dice. Subsistema
p.sis.cursos_adultos."""
import random

from . import cursos as C
from .ciudad_viva import Escena
from .cursos import AJ
from .formato import euros
from .ganaderia import dias_ano
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar


@registrar
class CursosAdultos(Subsistema):
    nombre = "cursos_adultos"

    def __init__(self, p):
        super().__init__(p)
        self.azar = random.Random()

    # ------------------------------------------------------------------ cuándo vale
    @property
    def st(self):
        return self.j.cursos

    def modo(self):
        return self.p.cfg["cursos_propios"]

    def activo(self):
        return self.modo() != "no" and bool(C.ADULTOS) and not self.p.en_servidor

    def curso(self):
        """El curso en el que estás matriculado, o None."""
        return next((c for c in C.ADULTOS if c["n"] == int(self.st.n)), None) if self.st.n else None

    def siguiente(self):
        """El curso que te toca: el primero, o el que sigue al último que aprobaste. None, si los tienes todos."""
        pasados = [int(x["n"]) for x in self.st.historial if not x.get("repe")]
        if not pasados and len(C.ADULTOS) > 1 and [t for t in self.p.hon_titulos() if t != C.TITULO]:
            return C.ADULTOS[1]                                  # con un título de academia ya te dan por hecho el primero
        ultimo = max(pasados) if pasados else 0
        return next((c for c in C.ADULTOS if c["n"] > ultimo), None)

    def asignatura(self):
        """La de la próxima clase: van por turno, y primero lo que te quedó suspenso."""
        lista = self.st.suspensas or self.curso()["asignaturas"]
        return lista[int(self.st.clases) % len(lista)]

    def clases(self):
        return max(1, AJ.entero("propio_clases"))

    def _dias_txt(self, n):
        return tr("1 día") if n == 1 else tr("{n} días").format(n=n)

    # ------------------------------------------------------------------ matricularse, clase, repaso y examen
    def matricular(self):
        c = self.siguiente()
        if c is None or self.curso() is not None or not self.p.pagar(AJ.entero("propio_precio")):
            return ""
        st = self.st
        st.n, st.clases, st.notas, st.suspensas, st.intentos = c["n"], 0, {}, [], 0
        st.examen = self.p.dia + dias_ano() if self.modo() == "ano" else -1
        self.p.son("sello_biblioteca", cat="interfaz", vol=0.6)
        t = tr("Te matriculas en {curso}: {asigs}. Son {n} clases, una al día, y después el examen.").format(curso=c["nombre"], asigs=C.lista_txt(c["asignaturas"]), n=self.clases())
        return t + (" " + tr("El examen es {dia}.").format(dia=self.p.fecha_txt(st.examen)) if st.examen > 0 else "")

    def motivo(self, que):
        """Por qué ahora no puedes ir a clase, repasar o examinarte; o vacío."""
        p, st = self.p, self.st
        if p.j.estrellas:
            return tr("con la policía buscándote, no")
        if st.hoy.get(que) == p.dia:
            return tr("hoy ya has ido") if que == "clase" else tr("hoy ya has repasado") if que == "repaso" else tr("hoy ya te has examinado")
        if que == "examen":
            if not st.intentos and st.clases < self.clases():
                return tr("antes hay que ir a clase: llevas {a} de {b}").format(a=int(st.clases), b=self.clases())
            if st.examen > p.dia:
                return tr("es dentro de {dias}").format(dias=self._dias_txt(int(st.examen) - p.dia))
        return ""

    def _sumar(self, asignatura, n):
        self.st.notas[asignatura] = max(0.0, min(10.0, C._n(self.st.notas.get(asignatura)) + n))

    def _escena(self, titulo, al_acabar, al_salir):
        e = Escena(self.p, titulo, al_acabar=al_acabar, al_salir=al_salir)
        e.bucle("aula_clase", 0.2)
        return e

    def clase(self, al_acabar=None):
        p, st, a = self.p, self.st, self.asignatura()
        profesor = self.azar.choice(AJ.lista("nombres_profesores"))
        st.hoy["clase"] = p.dia
        gana = {"n": 0.0}

        def fin():
            p.pasar_horas(AJ("clase_horas"))
            if p.vida_realista():
                p.j.sueno = min(100.0, p.j.sueno + AJ("propio_sueno"))
            self._sumar(a, gana["n"])
            st.clases = int(st.clases) + 1
            e.final = AJ.frase("frases_clase_fin", rng=self.azar) + " " + tr("Clases: {a} de {b}. {asig}: {prep} de preparación.").format(
                a=min(int(st.clases), self.clases()), b=self.clases(), asig=a[:1].upper() + a[1:], prep=C.nota_txt(st.notas[a]))
            if al_acabar:
                al_acabar()
        e = self._escena(tr("Clase de {asignatura}").format(asignatura=a), fin,
                         lambda: (p.pasar_horas(AJ("clase_horas") * max(0.1, e.hechos / max(1, e.total))), setattr(e, "final", tr("Te vas antes de que acabe. Esta clase no cuenta."))))
        e.paso(0.5, tr("la entrada"), lambda: (e.son("timbre_clase", vol=0.7), e.decir(AJ.frase("frases_clase_entra", rng=self.azar, profesor=profesor, asignatura=a))))

        def atender():
            def toma(clave, puntos):
                def f():
                    gana["n"] += AJ(puntos)
                    e.son("tiza_pizarra", vol=0.4)
                    e.decir(AJ.frase(clave, rng=self.azar, profesor=profesor))
                return f
            e.elegir(tr("¿Qué haces?"), [(tr("Tomar apuntes"), tr("Prepara bien."), toma("frases_apuntes", "prep_apuntes")), (tr("Preguntar"), tr("Lo que más prepara."), toma("frases_preguntar", "prep_preguntar")),
                                         (tr("Charlar con quien tienes al lado"), tr("Entretiene, pero prepara poco."), toma("frases_charlar", "prep_charlar")),
                                         (tr("Dar una cabezada"), tr("No aprendes nada."), toma("frases_dormir", "prep_dormir"))])
        e.paso(3, tr("la explicación"), atender)
        qs = p.sis.cursos.preguntas(a, self.curso()["nivel"], 1)
        if qs and self.azar.random() * 100 < AJ("pizarra_pct"):
            def pizarra():
                def responder(bien, buena):
                    gana["n"] += AJ("prep_pizarra") if bien else 0
                    e.decir(AJ.frase("frases_pizarra_bien" if bien else "frases_pizarra_mal", rng=self.azar, profesor=profesor, buena=buena))
                p.sis.cursos.preguntar(e, qs[0], AJ.frase("frases_pizarra", rng=self.azar, profesor=profesor), responder)
            e.paso(3, tr("la pizarra"), pizarra)
        p.app.abrir(e)
        return e

    def repasar(self, al_acabar=None):
        """Una hora con los apuntes: unas preguntas de lo que llevas peor."""
        p, st = self.p, self.st
        a = min(st.suspensas or self.curso()["asignaturas"], key=lambda x: C._n(st.notas.get(x)))
        st.hoy["repaso"] = p.dia
        bien_n = [0]

        def fin():
            p.pasar_horas(1)
            self._sumar(a, AJ("prep_repaso") * (0.5 + 0.5 * bien_n[0]))
            e.final = tr("Cierras los apuntes. {asig}: {prep} de preparación.").format(asig=a[:1].upper() + a[1:], prep=C.nota_txt(st.notas[a]))
            if al_acabar:
                al_acabar()
        e = self._escena(tr("Repasar {asignatura}").format(asignatura=a), fin, lambda: setattr(e, "final", tr("Lo dejas para otro rato.")))
        e.paso(0.5, tr("los apuntes"), lambda: (e.son("pasar_pagina", vol=0.6), e.decir(tr("Abres los apuntes de {asignatura} y te preguntas a ti.").format(asignatura=a))))
        for q in p.sis.cursos.preguntas(a, self.curso()["nivel"], 2):
            def una(q=q):
                def responder(bien, buena):
                    bien_n[0] += bool(bien)
                    e.decir(tr("Correcto.") if bien else tr("Era {buena}.").format(buena=buena))
                p.sis.cursos.preguntar(e, q, "", responder)
            e.paso(2, tr("una pregunta"), una)
        p.app.abrir(e)
        return e

    def examen(self, al_acabar=None):
        p, st, c = self.p, self.st, self.curso()
        asigs = list(st.suspensas or c["asignaturas"])
        profesor = self.azar.choice(AJ.lista("nombres_profesores"))
        aciertos, hechas = {}, {}
        st.hoy["examen"] = p.dia

        def fin():
            p.pasar_horas(AJ("examen_horas"))
            e.final = self.corregir({a: (aciertos.get(a, 0) / hechas[a] if hechas.get(a) else None) for a in asigs})
            if al_acabar:
                al_acabar()
        e = self._escena(tr("Recuperación") if st.intentos else tr("Examen de {curso}").format(curso=c["nombre"]), fin,
                         lambda: setattr(e, "final", tr("Entregas en blanco y sales. No cuenta, pero hoy ya no puedes volver a presentarte.")))
        e.paso(0.5, tr("el reparto"), lambda: (e.son("pasar_pagina", vol=0.7), e.decir(AJ.frase("frases_propio_examen", rng=self.azar, profesor=profesor))))
        k = 0
        for a in asigs:
            for q in p.sis.cursos.preguntas(a, self.curso()["nivel"], AJ.entero("examen_preguntas")):
                k += 1

                def una(a=a, q=q):
                    def responder(bien, buena):
                        hechas[a] = hechas.get(a, 0) + 1
                        aciertos[a] = aciertos.get(a, 0) + bool(bien)
                        e.son("tiza_pizarra", vol=0.3)
                    p.sis.cursos.preguntar(e, q, a[:1].upper() + a[1:] + ".", responder)
                e.paso(1.5, tr("la pregunta {n}").format(n=k), una)
        p.app.abrir(e)
        return e

    def corregir(self, aciertos):
        """Pone las notas: {asignatura: de 0 a 1, o None si no había preguntas}. Devuelve lo que se dice."""
        p, st, c = self.p, self.st, self.curso()
        peso = AJ("examen_propio_pct") / 100.0
        notas = dict(st.hoy.get("notas") or {})
        for a, n in aciertos.items():
            prep = C._n(st.notas.get(a))
            notas[a] = round(prep if n is None else 10.0 * n * peso + prep * (1.0 - peso), 1)
        mal = [a for a in aciertos if notas[a] < AJ("nota_aprobado")]
        dicho = "; ".join(tr("{a}, {n}").format(a=a, n=C.nota_txt(notas[a])) for a in aciertos)
        dicho = tr("Notas: {lista}.").format(lista=dicho)
        st.intentos = int(st.intentos) + 1
        if mal and st.intentos == 1:
            st.suspensas, st.examen = mal, p.dia + AJ.entero("recuperar_dias")
            st.hoy["notas"] = notas
            p.son("examen_suspenso", cat="interfaz", vol=0.7)
            return dicho + " " + AJ.frase("frases_propio_suspende", rng=self.azar, asigs=C.lista_txt(mal), dias=AJ.entero("recuperar_dias"))
        media = round(C.media(notas), 1)
        st.hoy.pop("notas", None)
        if len(mal) > AJ.entero("pendientes_max"):
            st.historial = st.historial + [{"n": c["n"], "media": media, "repe": True}]
            st.repes = int(st.repes) + 1
            st.notas = {a: C._n(v) * AJ("prep_repite_pct") / 100.0 for a, v in st.notas.items()}
            st.clases, st.suspensas, st.intentos = 0, [], 0
            if self.modo() == "ano":
                        st.examen = p.dia + dias_ano()
            else:
                st.examen = -1
            p.cambiar_animo(-AJ("repetir_animo"))
            p.son("examen_suspenso", cat="interfaz", vol=0.7)
            return dicho + " " + AJ.frase("frases_propio_repite", rng=self.azar, curso=c["nombre"])
        st.historial = st.historial + [{"n": c["n"], "media": media, "repe": False}]
        st.n, st.clases, st.notas, st.suspensas, st.intentos, st.examen = 0, 0, {}, [], 0, -1
        p.j.stats["cursos_aprobados"] = p.j.stats.get("cursos_aprobados", 0) + 1
        if c["n"] >= C.ADULTOS[-1]["n"]:
            p.sis.cursos.dar_titulo()
            p.cambiar_animo(AJ("propio_animo"))
            p.cambiar_ciudadania(AJ("propio_prestigio"))
            p.son("graduacion", cat="interfaz", vol=0.8)
            return dicho + " " + AJ.frase("frases_propio_titulo", rng=self.azar, profesor=self.azar.choice(AJ.lista("nombres_profesores"))) + " " + self.ventajas()
        p.son("examen_aprobado", cat="interfaz", vol=0.7)
        if mal:
            return dicho + " " + AJ.frase("frases_propio_pendiente", rng=self.azar, asigs=C.lista_txt(mal), media=C.nota_txt(media))
        return dicho + " " + AJ.frase("frases_propio_pasa", rng=self.azar, curso=c["nombre"], media=C.nota_txt(media))

    # ------------------------------------------------------------------ cómo se dice
    def ventajas(self):
        return tr("Con él, la matrícula de la universidad es más barata, los títulos de las academias llevan una sesión menos, y en un contrato fijo empiezas con un mérito y cobras algo más.")

    def resumen(self):
        p, st, c = self.p, self.st, self.curso()
        if p.sis.cursos.tengo_titulo():
            return tr("Ya tienes el título.")
        if c is None:
            s = self.siguiente()
            return tr("Te toca {curso}.").format(curso=s["nombre"]) if s else ""
        if st.suspensas:
            return tr("{curso}, te queda recuperar {asigs}.").format(curso=c["nombre"][:1].upper() + c["nombre"][1:], asigs=C.lista_txt(st.suspensas))
        return tr("{curso}, {a} de {b} clases.").format(curso=c["nombre"][:1].upper() + c["nombre"][1:], a=min(int(st.clases), self.clases()), b=self.clases())

    def opciones_academia(self, l):
        """En el menú de una academia (menus_vida.academia)."""
        if self.p.en_servidor and self.modo() != "no":
            t = tr("En un servidor en línea no hay instituto para adultos: es de tu partida sin conexión.")
            return [Opcion(tr("Instituto para adultos: no disponible en un servidor"), lambda: self.p.app.decir(t, True), ayuda=t)]
        if not self.activo():
            return []
        return [Opcion(lambda: tr("Instituto para adultos. ") + self.resumen(), lambda: self.menu(l),
                       ayuda=tr("Por cursos, con sus clases, su examen y su recuperación, hasta el título de instituto.") + " " + self.ventajas())]

    def opciones_estudios(self):
        """En «Tus estudios», desde el móvil (menus_honrado.menu_estudios)."""
        if not self.activo() or self.curso() is None and not self.st.historial:
            return []
        return [Opcion(lambda: tr("Instituto para adultos. ") + self.resumen(), lambda: self.menu(None), ayuda=tr("Cómo llevas cada asignatura, y repasar por tu cuenta. Las clases y el examen son en una academia."))]

    def menu(self, l):
        p = self.p

        def refrescar():
            m.refrescar(False)

        def con_motivo(texto, que, hacer, ayuda):
            motivo = self.motivo(que)
            return Opcion(texto + (": " + motivo if motivo else ""), (lambda: p.app.decir(motivo[:1].upper() + motivo[1:] + ".", True)) if motivo else (lambda: hacer(refrescar)), callado=not motivo, ayuda=ayuda)

        def ops():
            st, c, lista = self.st, self.curso(), []
            if c is None:
                s = None if p.sis.cursos.tengo_titulo() else self.siguiente()
                if s is None:
                    lista.append(Opcion(tr("Ya tienes el título de instituto"), ayuda=self.ventajas()))
                elif l is not None:
                    lista.append(Opcion(tr("Matricularte en {curso}: {e}").format(curso=s["nombre"], e=euros(AJ.entero("propio_precio"))), lambda: (p.app.decir(self.matricular(), True), refrescar()),
                                        ayuda=tr("Asignaturas: {asigs}.").format(asigs=C.lista_txt(s["asignaturas"]))))
            else:
                lista.append(Opcion(self.resumen(), ayuda=tr("La nota de cada asignatura sale del examen y, en parte, de lo preparado que vas.")))
                if l is not None:
                    lista.append(con_motivo(tr("Ir a clase de {asignatura}").format(asignatura=self.asignatura()), "clase", self.clase, tr("Un par de horas. Una al día. Lo que atiendas prepara el examen.")))
                    lista.append(con_motivo(tr("Presentarte a la recuperación") if st.intentos else tr("Presentarte al examen"), "examen", self.examen,
                                            tr("Preguntas de cada asignatura. Lo aprobado se guarda.")))
                lista.append(con_motivo(tr("Repasar por tu cuenta"), "repaso", self.repasar, tr("Una hora con lo que llevas peor. Una vez al día, estés donde estés.")))
                for a in c["asignaturas"]:
                    estado = tr("aprobada") if st.intentos and a not in st.suspensas else tr("preparación {n} de 10").format(n=C.nota_txt(C._n(st.notas.get(a))))
                    lista.append(Opcion(tr("{a}: {estado}").format(a=a[:1].upper() + a[1:], estado=estado), ayuda=tr("Sube con las clases y los repasos.")))
            for x in reversed(st.historial[-6:]):
                d = next((y for y in C.ADULTOS if y["n"] == x.get("n")), None)
                if d:
                    lista.append(Opcion(tr("{curso}: {media}").format(curso=d["nombre"][:1].upper() + d["nombre"][1:], media=C.nota_txt(x.get("media", 0))) + (tr(", a repetir") if x.get("repe") else ""),
                                        ayuda=tr("La nota media de ese curso.")))
            return lista + [Opcion(tr("Volver"), lambda: p.app.cerrar(m))]
        m = Menu(p.app, tr("Instituto para adultos"), ops)
        p.app.abrir(m)

    def agenda(self, entrada):
        """El examen o la recuperación, en la agenda del móvil."""
        st = self.st
        if self.activo() and self.curso() is not None and st.examen >= self.p.dia:
            entrada(f"curso:{st.n}:{st.examen}", int(st.examen), tr("Recuperación en el instituto para adultos") if st.intentos else tr("Examen en el instituto para adultos"))
