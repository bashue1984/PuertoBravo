"""Patrullas humanas de dos facciones ficticias. La creencia y el diagnóstico no eligen bando."""
from . import cabildos as C, choques_cabildo, epocas, predicacion, posturas_calle, seguimiento_remoto, tiempo_juntos
from . import ciclo_vida, discernimiento, necesidades_npc, nucleo_estado
from . import conflictos_barrios as CB, espiritu_estado, equipo_especial, pacifismo, traje_sigilo_estado
from .charla import AL_LADO_HABLAR
from .entidades import Persona
from .i18n import tr
from .menus import Menu, Opcion

TIPOS = ("inquisicion", "psiquiatria")
TAG = "ronda_cabildo"


def titulo(tipo, era):
    if tipo == "inquisicion":
        return tr("Ronda inquisitorial del Sello") if era == "1929" else tr("Ronda inquisitorial del Registro")
    return tr("Brigada psiquiátrica del Patronato") if era == "1929" else tr("Brigada psiquiátrica del Umbral")


def _mensaje(tipo, era, caso):
    if tipo == "psiquiatria":
        if caso == 0:
            return tr("La brigada coteja la lista de ingresos del sanatorio. Las familias reclaman una revisión independiente.")
        return tr("La brigada quiere clasificar a los testigos antes de oírlos. Una médica pide que nadie decida en su nombre.")
    if era == "1929":
        return (
            tr("El Sello investiga quién ordenó los ingresos en el sanatorio y quién ocultó las solicitudes de alta."),
            tr("El Sello investiga la acusación contra la curandera. Dos declaraciones ya no coinciden."),
            tr("El Sello custodia copias de los archivos de la Inquisición. Dos familias reclaman el derecho a verlas."),
        )[caso]
    return tr("El Registro interroga a los portavoces de la asamblea. Las familias piden examinar sus declaraciones.")


def _zona(p, era, d):
    """Ruta corta sobre la acera de una puerta existente, sin inventar edificios."""
    if d["caso"] == 0:
        l = p.mundo.lugares.get("sanatorio_bahia_1929" if era == "1929" else "sanatorio_bahia")
        if era == "1929" and not l:
            l = p.mundo.lugares.get("sanatorio_olivar_1929")
        if l and not epocas.motivo_destino(p, l):
            return l
    sede = next((l for _, _, l, _ in CB.puestos(p, d)), None)
    if sede:
        return sede
    return next((l for l in p.mundo.lugares.values() if not l.get("puerta_interior")
                 and not l.get("adultos") and not epocas.motivo_destino(p, l)), None)


def _visible(p, q):
    """Observación cercana en la calle, sin atravesar paredes ni descubrir al jugador oculto."""
    if p.j.veh or traje_sigilo_estado.activo(p):
        return False
    x, y = p.pos()
    if q.dist(x, y) > 25:
        return False
    pasos = int(q.dist(x, y)) + 1
    return all(p.mundo.transitable(q.x + (x - q.x) * i / pasos, q.y + (y - q.y) * i / pasos)
               for i in range(1, pasos))


def _activo(p, q):
    return (q in p.personas and q.tipo == "civil" and q.tag == TAG and not q.muerto
            and q.salud > 0 and q.activo and not getattr(q, "veh", None)
            and not getattr(q, "rehen", False) and not equipo_especial.incapacitado(p, q))


def _libre(p, q):
    return _activo(p, q) and not q.hostil and q.estado == "quieto"


def _disponible(p, d):
    if d.get("predicacion"):
        return (d["mapa"] == p.mundo.id and predicacion.permitida(p)
                and not C.consultar(p).get("activa"))
    return (d.get("activa") and CB.permitido(p) and not espiritu_estado.en_espiritu(p)
            and not p.interior and not getattr(p, "_combate_interior", None)
            and p.mundo.id == d["mapa"] and getattr(p.mundo, "tipo", None) not in ("mar", "aire"))


def _registro(d, tipo):
    return d.setdefault("rondas", {}).setdefault(tipo, {"vista": False, "final": "", "bajas": [], "busca": 0.})


def _vida_calle(p, q, era):
    """Las rondas tienen etiqueta propia y no se guardan entre los peatones autónomos."""
    clave = f"{era}/{p.mundo.id}/{q.ronda_cabildo}/{q.ronda_numero}"
    vidas = p.j.comunidad.nucleo.setdefault("vidas_ronda", {})
    c = vidas.get(clave)
    if (not isinstance(c, dict) or not c.get("id") or c.get("muerto") or c.get("desaparecido")
            or nucleo_estado.estate(p, c)
            or any(nucleo_estado.identidad(p, a) == c["id"] for a in necesidades_npc.actores(p))):
        c = vidas[clave] = ciclo_vida.nuevo_cuerpo(p, q.ficha["edad"])
        c.update(nombre=q.nombre_ronda, faccion_ronda=q.ronda_cabildo, postura_doctrina=q.postura_ronda)
    if c.get("camino_estrella"):
        c.pop("faccion_ronda", None)
        c["postura_doctrina"] = "pacifista"
    q.postura_ronda = discernimiento.postura(c)
    q.ciclo_vida, q.plaza_ronda = c, clave


def _guardar_plaza(p, q, baja):
    clave = getattr(q, "plaza_ronda", None)
    if not clave:
        return
    c = getattr(q, "ciclo_vida", None)
    if not isinstance(c, dict) or not c.get("id"):
        # Una carga sobre la misma partida puede haber desligado el cuerpo
        # anterior. Su plaza puede pertenecer ya a la nueva ronda.
        q.plaza_ronda = None
        return
    if baja or getattr(q, "de_banda", False) or c["id"] in nucleo_estado.miembros(p):
        # Cede el turno sin quitar su cuerpo al recluta ni al registro de fallecidos.
        vidas = p.j.comunidad.nucleo.get("vidas_ronda", {})
        if vidas.get(clave) is c:
            del vidas[clave]
        q.plaza_ronda = None
    else:
        c["postura_doctrina"] = "pacifista" if c.get("camino_estrella") else q.postura_ronda


def _fuente(p):
    archivo = p.j.comunidad.bienestar.get("refugios", {}).get("1929", {})
    if any(archivo.get(k + "_copia") and archivo.get(k + "_alta") for k in ("sala", "celda")):
        return True
    return any(isinstance(d, dict) and d.get("archivo_abierto")
               for k, d in p.j.comunidad.cabildos.items() if k.startswith("1929/"))


class Rondas:
    def __init__(self, p):
        self.p = p
        self.caso = None
        self.equipos = {}
        self.ruta = ()
        self.avisos = set()
        self.predica = predicacion.Predica()
        self.calle = None

    def retirar(self, tipo=None):
        p = self.p
        if self.caso is not None:
            choques_cabildo._terminar(p)
        for k in ([tipo] if tipo else list(self.equipos)):
            for q in self.equipos.pop(k, ()):
                # Una víctima, un recluta o una persona bajo custodia ya no hacen guardia.
                baja = q.muerto or q.salud <= 0 or q.tipo != "civil" or q.tag != TAG or getattr(q, "rehen", False)
                _guardar_plaza(p, q, baja)
                if baja:
                    continue
                if self.calle is not None and q in self.calle:
                    self.calle.remove(q)
                if q in p.personas:
                    p.personas.remove(q)
                if p.objetivo is q:
                    p.objetivo = None
                if p.gps and (p.gps.get("sigue") is q or p.gps.get("cosa") is q):
                    p._gps_cosa_acabada(p.gps)
            self.avisos.discard(k)
        if tipo is None:
            self.caso = None
            self.avisos.clear()
            self.predica = predicacion.Predica()
            self.calle = None
            self.ruta = ()

    def _poblar(self, era, d):
        if self.caso is not d:
            self.retirar()
            m = self.p.mundo
            if d.get("predicacion"):
                x, y = self.p.pos()
                offsets = ((-18, 0), (-15, -3), (18, 0), (15, 3), (0, -12), (0, 12))
            else:
                l = _zona(self.p, era, d)
                if not l:
                    return
                x, y = l.x, l.y
                offsets = ((-8, 0), (-5, -2), (8, 0), (5, 2), (0, -8), (0, 8))
            puntos = [m.punto_libre(x + dx, y + dy) for dx, dy in offsets]
            self.ruta = tuple(dict.fromkeys((x, y) for x, y in puntos if m.transitable(x, y)))
            if not self.ruta:
                return
            self.caso = d
            self.calle = self.p.personas
        for i, tipo in enumerate(TIPOS):
            r = _registro(d, tipo)
            if r["final"] or tipo in self.equipos:
                continue
            equipo = self.equipos[tipo] = []
            nombres = (("Iria Sol", "Iván Roble"), ("Nora Lerma", "Félix Mora")) if era == "1929" else (
                ("Pilar Mena", "Luis Leal"), ("Inés Vela", "Toni Gil"))
            for n, nombre in enumerate(nombres[i]):
                if n in r["bajas"]:
                    continue
                indice = (i * 2 + n) % len(self.ruta)
                x, y = self.ruta[indice]
                q = Persona("civil", x, y, nombre + ", " + titulo(tipo, era))
                q.tag, q.ronda_cabildo, q.ronda_numero = TAG, tipo, n
                q.estado, q.ronda_punto = "quieto", indice
                q.tono = 1.16 if n == 0 else .93
                q.t_paso = .1 * (n + 2 * i)
                q.ficha = {"nombre": nombre.split()[0], "apellido": nombre.split()[1], "genero": "m" if not n else "h",
                           "edad": 41 + 5 * n, "oficio": titulo(tipo, era), "caracter": "amable", "confianza": 0,
                           "frases": 0, "disponible": False, "le_atraen": "", "invitado": False,
                           "limosna": False, "presentado": False, "ofendido": False}
                if d.get("predicacion"):
                    posturas_calle.preparar(q)
                    _vida_calle(self.p, q, era)
                equipo.append(q)
                self.p.personas.append(q)

    def _bajas(self):
        for tipo, equipo in self.equipos.items():
            r = _registro(self.caso, tipo)
            for q in equipo:
                baja = q.muerto or q.salud <= 0 or q.tipo != "civil" or q.tag != TAG
                _guardar_plaza(self.p, q, baja)
                if baja and q.ronda_numero not in r["bajas"]:
                    r["bajas"].append(q.ronda_numero)
                    self.caso["revision"] += 1
            if len(r["bajas"]) == 2:
                r["final"] = "ausente"

    def salir(self, **contexto):
        self._bajas()
        self.retirar()

    def exterior(self, d):
        """El turno de calle no crea expedientes, plazos, guerras ni noticias municipales."""
        if d.get("activa") or not predicacion.permitida(self.p):
            return d
        if (self.caso or {}).get("predicacion") and self.caso["mapa"] == self.p.mundo.id:
            return self.caso
        return dict(predicacion=True, mapa=self.p.mundo.id, revision=0, tregua=False, rondas={})

    def paso(self, d, era, dt):
        p = self.p
        if not _disponible(p, d):
            if self.caso:
                self.salir()
            return
        self._poblar(era, d)
        if not self.caso or dt <= 0:
            return
        self._bajas()
        libres = tuple(q for grupo in self.equipos.values() for q in grupo if _activo(p, q))
        tregua = d["tregua"] or pacifismo.activo(p)
        ocupados = choques_cabildo.paso(p, d, libres, dt)
        self.predica.paso(p, self.equipos, dt, {q for q in libres if q not in ocupados and _libre(p, q)})
        for tipo, grupo in self.equipos.items():
            r = _registro(d, tipo)
            antes = r["busca"]
            r["busca"] = 0. if tregua else max(0., antes - dt)
            if antes and not r["busca"] and not r["final"]:
                p.decir(tr("{grupo} deja de seguirte y vuelve a su ronda.").format(grupo=titulo(tipo, era)))
            for q in grupo:
                if q not in libres or q in ocupados or not _libre(p, q):
                    continue
                cerca = q.dist(*p.pos())
                visible = cerca <= 25. and _visible(p, q)
                invita = tipo not in self.avisos and not (getattr(q, "ciclo_vida", None) or {}).get("camino_estrella")
                if visible and cerca < AL_LADO_HABLAR:
                    if invita:
                        self.avisos.add(tipo)
                        grupo = titulo(tipo, era)
                        if predicacion.activa(p) and predicacion.afiliacion(p, p.j) != tipo:
                            p.decir(predicacion.invitacion(grupo, tipo))
                        else:
                            p.decir(tr("{grupo} pide hablar. Pulsa J para responder.").format(grupo=grupo))
                    # Pueden saludar desde el paso de peatones, pero deben acabar de cruzar.
                    if p.mundo.superficie(q.x, q.y) != "calzada" or p.mundo.superficie(*p.pos()) == "calzada":
                        continue
                invitar = d.get("predicacion") and not q.ronda_numero and invita
                if visible and (cerca < AL_LADO_HABLAR or r["busca"] > 0 or invitar):
                    destino, vel = p.pos(), 3.8 if r["busca"] > 0 else 1.6
                else:
                    if q.dist(*self.ruta[q.ronda_punto]) < 1.5:
                        q.ronda_punto = (q.ronda_punto + 1) % len(self.ruta)
                    destino, vel = self.ruta[q.ronda_punto], 1.4
                origen = q.x, q.y
                p._andar_hacia(q, *destino, vel, min(dt, .4))
                if (q.x, q.y) != origen:
                    q.t_paso -= dt
                    if q.t_paso <= 0:
                        q.t_paso = (.33 if vel > 2 else .55) + .02 * q.ronda_numero
                        if seguimiento_remoto.distancia_audio(p, q.x, q.y) < 28:
                            p.son("paso_npc", xy=(q.x, q.y), ref=3, maxd=28, vol=.65, tono=q.tono)
        self._bajas()

    def agente(self, d, tipo):
        if d is self.caso and _disponible(self.p, d):
            return next((q for q in self.equipos.get(tipo, ()) if _libre(self.p, q)), None)

    def cerca(self, d, q):
        return (self.caso is d and _disponible(self.p, d) and q in self.equipos.get(q.ronda_cabildo, ())
                and _libre(self.p, q) and q.dist(*self.p.pos()) < AL_LADO_HABLAR and _visible(self.p, q))

    def rutas(self, d, era, fila):
        if not _disponible(self.p, d):
            return []
        ops = []
        for tipo in TIPOS:
            r = d.get("rondas", {}).get(tipo, {})
            grupo = titulo(tipo, era)
            if r.get("final"):
                ops.append(Opcion(tr("{grupo}. Investigación terminada.").format(grupo=grupo)))
            else:
                ops.append(fila(tr("Localizar a la patrulla. {grupo}").format(grupo=grupo), ("ronda", tipo),
                                tr("Marca en el GPS a un integrante de la patrulla. A pie, pulsa J a menos de cinco metros.")))
        return ops

    def marcar(self, d, era, tipo):
        if tipo not in TIPOS or not _disponible(self.p, d):
            return ""
        self.paso(d, era, 0.)
        q = self.agente(d, tipo)
        if not q:
            return tr("La patrulla no está disponible.")
        self.p.fijar_gps(q.x, q.y, q.nombre, sigue=q, cosa=q, desvio=True, callar=True)
        return tr("Patrulla localizada. {persona}. Acércate a pie y pulsa J.").format(persona=q.nombre)

    def hablar(self, q):
        p = self.p
        d = self.exterior(C.consultar(p))
        if not self.cerca(d, q):
            return p.decir(tr("La patrulla no está disponible."), True)
        tipo = q.ronda_cabildo
        era = C.localizacion(p)[0]
        r = d["rondas"][tipo]
        grupo = titulo(tipo, era)
        def opciones():
            sello = C.ficha(p)
            def accion(texto, clave, ayuda):
                def ejecutar():
                    if not p.app.pila or p.app.pila[-1] is not m:
                        return
                    C.actualizar(p)
                    if sello != C.ficha(p) or not self.cerca(d, q):
                        p.app.cerrar(m)
                        return p.decir(tr("La situación ha cambiado. Vuelve a consultar la asamblea."), True)
                    mensaje = self._resolver(d, era, tipo, clave)
                    if clave == "leer" and mensaje:
                        m.refrescar(False)
                    else:
                        p.app.cerrar(m)
                    p.app.decir(mensaje or tr("La patrulla no está disponible."), True)
                return Opcion(texto, ejecutar, ayuda=ayuda)

            def vigente():
                return sello == C.ficha(p) and self.cerca(d, q)
            invitacion = predicacion.opciones(p, q, grupo, vigente)
            if d.get("predicacion"):
                return invitacion + tiempo_juntos.con_persona(p, lambda: m, q, vigente=vigente)
            filas = [accion(tr("Examinar la orden de investigación"), "leer",
                            tr("Escucha el motivo de la visita antes de responder."))]
            if r["vista"]:
                if d["ayuda"] or len(d["escuchados"]) == 2:
                    filas.append(accion(tr("Impugnar la orden con testimonios"), "impugnar",
                                        tr("La mediación de las familias o las dos declaraciones permiten exigir una revisión.")))
                if era == "presente" and _fuente(p):
                    filas.append(accion(tr("Presentar los documentos de 1929"), "archivo",
                                        tr("Las copias del archivo permiten detener la investigación actual.")))
                filas.append(accion(tr("Acompañar a las familias a una mediación"), "mediar",
                                    tr("La patrulla deja el caso en manos de un mediador independiente. La asamblea continúa.")))
                if not d["tregua"] and not pacifismo.activo(p):
                    filas.append(accion(tr("Rechazar la citación y marcharte"), "rechazar",
                                        tr("Intentarán seguirte durante un rato mientras estés a la vista.")))
            return filas + invitacion + tiempo_juntos.con_persona(p, lambda: m, q, vigente=vigente)

        if d.get("predicacion"):
            posturas_calle.responder(p, q)
        m = Menu(p.app, grupo, opciones)
        p.app.abrir(m)

    def _resolver(self, d, era, tipo, accion):
        p = self.p
        r = d["rondas"][tipo]
        if r["final"]:
            return ""
        if accion == "leer":
            if not r["vista"]:
                r["vista"] = True
                d["revision"] += 1
            return C.causas(era)[d["caso"]][0] + ". " + _mensaje(tipo, era, d["caso"])
        if not r["vista"]:
            return ""
        if accion == "rechazar":
            if d["tregua"] or pacifismo.activo(p):
                return ""
            r["busca"] = 30.
            d["revision"] += 1
            return tr("La patrulla te sigue durante treinta segundos si te ve. Puedes volver a hablar con J.")
        if accion == "impugnar":
            if not d["ayuda"] and len(d["escuchados"]) < 2:
                return ""
            mensaje = tr("Los testimonios dejan la orden sin efecto. La patrulla se retira.")
        elif accion == "archivo" and era == "presente" and _fuente(p):
            mensaje = tr("El precedente de 1929 obliga a retirar la orden.")
        elif accion == "mediar":
            d["ayuda"] = True
            mensaje = tr("Las familias consiguen una revisión independiente. La patrulla deja de intervenir.")
        else:
            return ""
        if tipo == "inquisicion" and era == "1929" and d["caso"] == 2:
            d["archivo_abierto"] = True
            mensaje += " " + tr("Las familias guardan copias de 1929 para impugnar órdenes en el presente.")
        r.update(final=accion, busca=0.)
        d["revision"] += 1
        self.retirar(tipo)
        return C._noticia(p, d, titulo(tipo, era) + ". " + mensaje)
