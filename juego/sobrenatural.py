"""Crónicas opcionales de la ciudad. El calendario de cada época avanza por separado."""
import random

from . import ciclo_vida as C, espiritu_estado as E, necesidades_npc as N
from . import nucleo_estado as NE, posesion_estado as PE, reloj_epocas as RE
from . import estres_personas as EP, retransmisiones, seleccion_robo
from .estado_infancia import activa as infancia_activa
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar


# Cada señal tiene un desenlace distinto y una intervención especialmente eficaz.
SENALES = ("zombis", "gules", "vampiros", "licantropos", "brujas", "magos", "nigromantes")
OFICIOS = ("nigromancia", "brujeria", "magia", "mediacion")


def episodio(clave):
    return {
        "zombis": (tr("La última ronda de los zombis"),
                   tr("Una procesión de zombis busca un tranvía olvidado. Un antiguo revisor recuerda la ruta."),
                   "nigromancia", tr("El último tranvía se lleva a todos. Solo quedan los billetes.")),
        "gules": (tr("Los gules del mercado"),
                  tr("Los gules devoran los recuerdos del mercado. Una bruja conserva los olores en frascos de colores."),
                  "brujeria", tr("El olor a pan recién hecho devuelve los nombres a los puestos.")),
        "vampiros": (tr("La noche de los vampiros"),
                     tr("Una corte de vampiros retiene el alba. Quiere un turno en el teatro y alguien dispuesto a escuchar."),
                     "mediacion", tr("La compañía acepta actuar a medianoche y deja salir el sol.")),
        "licantropos": (tr("Dos lunas para los hombres lobo"),
                        tr("Dos lunas llaman a los hombres lobo desde calles opuestas. Un mago descubre una puerta en el cielo."),
                        "magia", tr("La luna de más regresa a su cielo. La manada reconoce el camino de casa.")),
        "brujas": (tr("El coro de las brujas"),
                   tr("Las brujas han hecho cantar a las farolas. Cada calle ensaya una canción distinta y necesita dirección."),
                   "brujeria", tr("El coro canta a una sola voz y se apaga con las luces.")),
        "magos": (tr("Los magos de los espejos"),
                  tr("Los magos abrieron una plaza detrás de cada espejo. Los reflejos buscan un portal de vuelta."),
                  "magia", tr("Los reflejos vuelven a los espejos y saludan por última vez.")),
        "nigromantes": (tr("La biblioteca de los nigromantes"),
                        tr("Los nigromantes oyen voces en los libros en blanco. Solo un eco de la primera bibliotecaria conoce el índice."),
                        "nigromancia", tr("Los libros recuperan sus historias y la bibliotecaria se despide.")),
    }[clave]


def oficios():
    return {
        "nigromancia": (tr("Nigromancia"), tr("Invocas un eco del pasado que recuerda una pista. Nadie vuelve a la vida.")),
        "brujeria": (tr("Brujería"), tr("El círculo de brujas te ayuda a tejer un amuleto que recoge los sonidos perdidos.")),
        "magia": (tr("Magia"), tr("Abres un portal con los magos y las sombras encuentran el camino de vuelta.")),
        "mediacion": (tr("Mediación"), tr("La asamblea escucha a los dos bandos y acuerda una tregua hasta mañana.")),
    }


def _era(p):
    return tr("Año 1929") if RE.epoca(p) == "1929" else tr("Actualidad")


@registrar
class Sobrenatural(Subsistema):
    nombre = "sobrenatural"

    def conectar(self, eventos):
        eventos.escuchar("dia_nuevo", self._dia)

    def datos(self, era=None):
        cronicas = self.j.comunidad.sobrenatural
        if not cronicas or not isinstance(cronicas, dict):
            return {}
        e = cronicas.get(era or RE.epoca(self.p))
        return e if isinstance(e, dict) and e.get("v") == 1 else {}

    def puede(self):
        p = self.p
        return (E.local(p) and E.puede_actuar(p) and not PE.activa(p)
                and not infancia_activa(p) and C.edad(p) >= 18)

    def alternar(self):
        if not self.puede():
            return False
        e = self.datos()
        if not e:
            if not isinstance(self.j.comunidad.sobrenatural, dict):
                self.j.comunidad.sobrenatural = {}
            e = self.j.comunidad.sobrenatural[RE.epoca(self.p)] = {
                "v": 1, "activa": False, "dia": self.p.dia, "turno": 0, "capitulo": 0, "caso": {},
                "resueltos": [], "archivo": [], "pacto": None, "denuncias": 0, "ultima": None}
        e["activa"] = not e["activa"]
        if e["activa"] and not e["capitulo"]:
            self._abrir(e)
        return True

    def _publicar(self, e, texto):
        p = self.p
        noticia = tr("Crónicas sobrenaturales. {era}. {texto}").format(era=_era(p), texto=texto)
        fila = {"dia": p.dia, "hora": p.reloj, "texto": noticia}
        e["archivo"].append(fila)
        del e["archivo"][:-14]
        noticias = p.tru().setdefault("noticias", [])
        noticias.append(dict(fila))
        del noticias[:-30]
        retransmisiones.emitir(p, noticia)

    def _abrir(self, e):
        clave = SENALES[e["capitulo"] % len(SENALES)]
        e["capitulo"] += 1
        legado = self._legado(clave)
        e["caso"] = {"clave": clave, "noche": 1, "fuerza": 4 - int(legado), "legado": legado}
        titulo, relato, _, _ = episodio(clave)
        self._publicar(e, titulo + ". " + relato)

    def _legado(self, clave):
        return RE.epoca(self.p) == "presente" and clave in self.datos("1929").get("resueltos", ())

    def _cerrar(self, e, exito):
        clave = e["caso"]["clave"]
        titulo, _, _, final = episodio(clave)
        if exito:
            if clave not in e["resueltos"]:
                e["resueltos"].append(clave)
        else:
            final = tr("La señal se desvanece al amanecer. El misterio sigue sin resolver.")
        e["caso"] = {}
        self._publicar(e, titulo + ". " + final)
        return final

    def _dia(self, dia):
        e = self.datos()
        if not e.get("activa") or not E.local(self.p) or dia == e["dia"]:
            return
        e["dia"] = dia
        e["turno"] += 1
        caso = e["caso"]
        if not caso:
            self._abrir(e)
        elif caso["noche"] >= 4:
            self._cerrar(e, False)
        else:
            caso["noche"] += 1
            if e["ultima"] != e["turno"] - 1:
                caso["fuerza"] = min(6, caso["fuerza"] + 1)

    def _cerca(self, q, centro):
        p = self.p
        if (not N.humano(q) or q.dist(*centro) > 12 or getattr(q, "mapa", p.mundo.id) != p.mundo.id
                or q not in p.personas or N.oculto(p, q) or getattr(q, "deportivo", False)
                or getattr(q, "inofensivo", False) or getattr(q, "tag", None) or PE.controlado(p, q)):
            return False
        ficha = getattr(q, "ficha", None)
        edad = getattr(q, "edad", ficha.get("edad") if isinstance(ficha, dict) else None)
        if E.finito(edad) and edad < 18:
            return False
        c = C.cuerpo(p, q)
        return (C.edad(p, q) >= 18 and not any(c.get(k) for k in ("muerto", "desaparecido", "pendiente"))
                and c["id"] != C.cuerpo(p)["id"] and NE.historica(p, q) is None)

    def perfil(self, q):
        """Una decisión personal estable, ajena a cualquier afiliación o profesión civil."""
        c = C.cuerpo(self.p, q)
        if not isinstance(c.get("vigilia"), dict):
            # "cree" indica si reconoce la aparición que presencia, no una religión.
            azar = random.Random(str(self.j.semilla) + ":vigilia:" + str(c["id"]))
            c["vigilia"] = {"cree": azar.choice((True, False)),
                            "respuesta": azar.choice(("acoge", "observa", "objeta")),
                            "oficio": azar.choice((*OFICIOS, None, None, None))}
        return c["vigilia"]

    def reconoce(self, q):
        """Quien quiere acoger u objetar no sale huyendo antes de poder hablar."""
        if not self.datos().get("activa") or not self._cerca(q, self.p.pos()):
            return False
        f = self.perfil(q)
        return f["cree"] and f["respuesta"] in ("acoge", "objeta")

    def _testigo(self, e, destino=None):
        if e["pacto"] == e["turno"]:
            return None
        centro = (destino.x, destino.y) if destino is not None else self.p.pos()
        for q in self.p.personas:
            if q is destino or not self._cerca(q, centro) or NE.miembro(self.p, q):
                continue
            f = self.perfil(q)
            if (f["cree"] and f["respuesta"] == "objeta" and
                    (q.tipo == "policia" or f["oficio"] in ("nigromancia", "magia", "brujeria"))):
                return q
        return None

    def objecion(self, destino=None):
        """Un testigo real intenta cerrar el paso antes de que cambie el control."""
        e = self.datos()
        if (not e.get("activa") or not self.puede() or destino is not None
                and (not (E.en_espiritu(self.p) or E.poderes(self.p)) or NE.miembro(self.p, destino))):
            return False
        q = self._testigo(e, destino)
        if q is None:
            return False
        if e.get("denuncia") != e["turno"]:
            e["denuncias"] += 1
            e["denuncia"] = e["turno"]
            asunto = tr("posesión") if destino is not None else tr("nigromancia")
            self._publicar(e, tr("El consejo de la vigilia recibe una denuncia por {asunto}. Se ofrece mediación.").format(asunto=asunto))
        texto = (tr("{nombre} intenta un exorcismo. La posesión se interrumpe.") if destino is not None
                 else tr("{nombre} se opone a la nigromancia e interrumpe la invocación."))
        self.p.decir(texto.format(nombre=q.nombre) + " " + tr("Puedes pedir una tregua en las crónicas sobrenaturales."), True)
        return True

    def mediar(self):
        e = self.datos()
        if (not e.get("activa") or not self.puede() or e.get("denuncia") != e["turno"]
                or e["pacto"] == e["turno"]):
            return False
        e["pacto"] = e["turno"]
        self.p.decir(oficios()["mediacion"][1], True)
        return True

    def saludar(self, q):
        p = self.p
        if (not self.datos().get("activa") or not self.puede() or not (E.en_espiritu(p) or E.poderes(p))
                or not self._cerca(q, p.pos()) or NE.miembro(p, q)):
            return False
        f = self.perfil(q)
        if f["respuesta"] != "acoge" or not f["cree"] or q.hostil:
            if f["cree"] and f["respuesta"] == "objeta":
                texto = tr("{nombre} pide que respetes su espacio y se despide.")
            else:
                texto = tr("{nombre} prefiere observar sin comprometerse.")
            p.decir(texto.format(nombre=q.nombre), True)
            return False
        # El consentimiento nace de la acogida. La inscripción conserva todas las comprobaciones del núcleo.
        tenia_ficha = hasattr(q, "ficha")
        anterior = getattr(q, "ficha", None)
        if anterior is None:
            q.ficha = {}
        elif not isinstance(anterior, dict):
            return False
        faltaba = "confianza" not in q.ficha
        confianza = q.ficha.get("confianza")
        q.ficha["confianza"] = max(100, confianza) if E.finito(confianza) else 100
        if not p.sis.nucleo.agregar(q):
            if not tenia_ficha:
                del q.ficha
            elif anterior is None:
                q.ficha = None
            elif faltaba:
                q.ficha.pop("confianza", None)
            else:
                q.ficha["confianza"] = confianza
            return False
        # Una bienvenida no consume la primera visita ni adelanta las capacidades ilimitadas.
        NE.ficha(p, q)["bendicion"] = True
        EP.sumar_npc(p, q, -25)
        if q.estado == "huye":
            q.estado, q.t_estado = "quieto", 0.
        p.decir(tr("{nombre} te da la bienvenida y se une a tu núcleo. Compartís una bendición.").format(nombre=q.nombre), True)
        return True

    def aliar(self, oficio):
        e = self.datos()
        if (not e.get("activa") or not self.puede() or oficio not in OFICIOS
                or not e["caso"] or e["caso"].get("alianza") or e["ultima"] == e["turno"]):
            return False
        e["caso"]["alianza"] = oficio
        self.p.decir(tr("Alianza de este misterio: {grupo}. El grupo ayudará una vez.").format(grupo=oficios()[oficio][0]), True)
        return True

    def intervenir(self, oficio):
        p, e = self.p, self.datos()
        if (not e.get("activa") or not self.puede() or oficio not in OFICIOS or not e["caso"]
                or e["ultima"] == e["turno"] or oficio == "nigromancia" and self.objecion()):
            return False
        caso = e["caso"]
        e["ultima"] = e["turno"]
        if oficio == "mediacion":
            e["pacto"] = e["turno"]
        texto = oficios()[oficio][1]
        puntos = 2 if oficio == episodio(caso["clave"])[2] else 1
        if caso.get("alianza") == oficio and not caso.get("apoyo"):
            caso["apoyo"] = True
            puntos += 1
            texto += " " + tr("Tu alianza reduce la intensidad un punto más.")
        for q in p.personas:
            if not self._cerca(q, p.pos()) or q.hostil:
                continue
            f = self.perfil(q)
            if f["oficio"] == oficio and (NE.miembro(p, q) or f["respuesta"] == "acoge"):
                puntos += 1
                texto += " " + tr("{nombre} colabora contigo y reduce la intensidad un punto más.").format(nombre=q.nombre)
                EP.sumar_npc(p, q, -10)
                break
        caso["fuerza"] = max(0, caso["fuerza"] - puntos)
        if not caso["fuerza"]:
            texto += " " + self._cerrar(e, True)
        else:
            texto += " " + tr("Intensidad restante: {n}. Puedes continuar mañana.").format(n=caso["fuerza"])
        p.decir(texto, True)
        return True

    def resumen(self):
        e = self.datos()
        if not e.get("activa"):
            return tr("Las crónicas están en pausa en esta época.")
        caso = e["caso"]
        if not caso:
            return tr("Esta noche hay calma. Mañana aparecerá otra señal.")
        titulo, historia, _, _ = episodio(caso["clave"])
        texto = tr("{titulo}. Noche {n} de cuatro. Intensidad: {fuerza}. {historia}").format(
            titulo=titulo, n=caso["noche"], fuerza=caso["fuerza"], historia=historia)
        if caso["legado"]:
            texto += " " + tr("Una pista de 1929 redujo la intensidad inicial.")
        if caso.get("alianza"):
            grupo = oficios()[caso["alianza"]][0]
            texto += " " + (tr("Alianza: {grupo}. Ya te han ayudado.") if caso.get("apoyo")
                            else tr("Alianza: {grupo}. Tienes su apoyo disponible.")).format(grupo=grupo)
        if e["ultima"] == e["turno"]:
            texto += " " + tr("Ya has intervenido hoy.")
        return texto


def _seleccion(p):
    elegida, q = seleccion_robo.estado(p)
    return q if elegida else p.objetivo


def menu_sobrenatural(p):
    """Un solo nivel. No se retiene una acción de otro día, cuerpo, personaje o mapa."""
    if not E.local(p):
        return
    s, mapa, era = p.sis.sobrenatural, p.mundo, RE.epoca(p)
    cuerpo = C.cuerpo(p)["id"]

    def vigente():
        return (E.local(p) and p.app.pila and p.app.pila[-1] is menu and p.mundo is mapa
                and RE.epoca(p) == era and cuerpo == C.cuerpo(p)["id"])

    def opciones():
        e = s.datos()
        marca = (e.get("activa"), e.get("turno"), e.get("capitulo"), e.get("ultima"))

        def actuar(funcion, *args):
            actual = s.datos()
            if not vigente() or marca != (actual.get("activa"), actual.get("turno"), actual.get("capitulo"), actual.get("ultima")):
                return
            funcion(*args)
            if vigente():
                menu.refrescar(False)
                if funcion == s.alternar:
                    p.decir(s.resumen(), True)

        def consultar():
            if vigente():
                p.decir(s.resumen(), True)

        def relatar(fila):
            if vigente():
                p.decir(fila["texto"], True)

        salida = [Opcion(tr("Consultar la crónica de esta noche"), consultar,
                         ayuda=tr("Cada misterio dura cuatro noches. El relato da una pista sobre la mejor intervención."))]
        if s.puede():
            etiqueta = tr("Pausar las crónicas de esta época") if e.get("activa") else tr("Activar las crónicas de esta época")
            salida.append(Opcion(etiqueta, lambda: actuar(s.alternar),
                ayuda=tr("Las dos épocas tienen brotes sobrenaturales independientes. Resolver un misterio en 1929 ayuda cuando reaparece en el presente.")))
            if e.get("activa"):
                if e.get("denuncia") == e["turno"] and e["pacto"] != e["turno"]:
                    salida.append(Opcion(tr("Pedir una tregua"), lambda: actuar(s.mediar),
                        ayuda=tr("Resuelve la objeción de los testigos hasta mañana sin gastar tu intervención.")))
                if e["caso"] and e["ultima"] != e["turno"]:
                    for oficio, (nombre, ayuda) in oficios().items():
                        salida.append(Opcion(nombre, lambda k=oficio: actuar(s.intervenir, k),
                            ayuda=ayuda + " " + tr("Una intervención al día. Reduce la intensidad a cero para resolver el misterio.")))
                    if not e["caso"].get("alianza"):
                        for oficio, (nombre, _) in oficios().items():
                            salida.append(Opcion(tr("Elegir alianza: {grupo}").format(grupo=nombre),
                                lambda k=oficio: actuar(s.aliar, k),
                                ayuda=tr("La primera vez que uses su especialidad te darán un punto de apoyo. Elige un solo grupo por misterio.")))
                if E.en_espiritu(p) or E.poderes(p):
                    q = _seleccion(p)
                    if s._cerca(q, p.pos()) and not NE.miembro(p, q):
                        ident = NE.identidad(p, q)

                        def saludar():
                            if _seleccion(p) is q and NE.identidad(p, q) == ident:
                                actuar(s.saludar, q)

                        salida.append(Opcion(tr("Saludar a {nombre} como espíritu").format(nombre=q.nombre), saludar,
                            ayuda=tr("La persona decide si te acoge y se une al núcleo, observa o se aleja. Cada cual decide por su cuenta.")))
                    else:
                        salida.append(Opcion(tr("Cómo saludar como espíritu"),
                            lambda: p.decir(tr("Selecciona con Q, Tabulador o B a una persona adulta ajena al núcleo a doce metros o menos."), True),
                            ayuda=tr("Las personas del núcleo ya cuentan con tu protección.")))
        for i, fila in enumerate(reversed(e.get("archivo", ())), 1):
            salida.append(Opcion(tr("Crónica {i}. Día {dia}. {texto}").format(i=i, dia=fila["dia"], texto=fila["texto"]),
                                 lambda f=fila: relatar(f), ayuda=tr("Vuelve a escuchar la noticia.")))
        return salida

    menu = Menu(p.app, tr("Crónicas sobrenaturales. {era}").format(era=_era(p)), opciones, espiritu=True)
    p.app.abrir(menu)
