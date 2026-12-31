"""Cartelera local y concursos de música, bellas artes y jardines."""
import math
import random

from . import alivio_actividades as AA, arte_musica as musica, arte_paisaje as taller
from . import espiritu_estado, estado_infancia, estado_redes as ER, posesion_estado, tribuna_artes
from .i18n import tr
from .menus import Menu, Opcion


def _activo(p):
    return (espiritu_estado.local(p) and espiritu_estado.puede_actuar(p) and not estado_infancia.activa(p)
            and not posesion_estado.activa(p) and not p.transicion and p.j.salud > 0)


def _sedes():
    return {"conservatorio": tr("Escuela de música"), "auditorio": tr("Sala de conciertos"),
            "tribuna_abierta": tr("Foro de conferencias"),
            "pinacoteca": tr("Museo de arte y exposiciones"),
            "jardin_exposicion": tr("Jardín de exposiciones")}


def _categorias():
    return {"musica": tr("Interpretación instrumental"), "dj": tr("Sesión de DJ"),
            "arte": tr("Bellas artes"), "jardineria": tr("Jardinería"),
            "paisaje": tr("Paisajismo"), "talento": tr("Concurso de talentos")}


def _apto(q):
    return (q.tipo in ("civil", "aliado") and not q.muerto and q.salud > 0 and not q.hostil
            and q.estado not in ("huye", "ataca") and not q.tag and not any(
                getattr(q, k, None) for k in ("rehen", "reducido", "dormido", "inconsciente", "ko", "t_gas")))


def _propina(q, n):
    bolsillo = getattr(q, "tr_bolsillo", None)
    if isinstance(bolsillo, dict):
        bolsillo["dinero"] = int(bolsillo.get("dinero", 0)) + n
    q.dinero = int(getattr(q, "dinero", 0) or 0) + n


def _artista(p):
    candidatos = [q for q in p.personas if _apto(q)]
    if candidatos:
        instrumentos = musica.catalogo(p)
        equipados = [q for q in candidatos if (getattr(q, "ficha", None) or {}).get("instrumento")
                     or getattr(q, "objetos", None) and any(k in q.objetos for k in instrumentos)]
        nombre = ER.zona(p, crear=False).get("musico") if ER.disponible(p) else None
        if nombre and ER.zona(p, crear=False).get("dia_musica") == p.dia:
            for q in candidatos:
                if q.nombre == nombre:
                    return q
        grupo = equipados or candidatos
        return grupo[(p.dia - 1) % len(grupo)]


def dia(p):
    """Una actuación de calle por día y plaza. No cambia el estado de movimiento ni crea peatones."""
    if not ER.disponible(p) or p.mundo.tipo in ("mar", "recinto", "interior") or not _activo(p):
        return
    zona = ER.zona(p)
    if zona.get("dia_musica") == p.dia:
        return
    q = _artista(p)
    if q is None:
        return
    zona["dia_musica"] = p.dia
    # Un músico sin instrumento propio puede actuar con un instrumento acústico prestado.
    zona["musico"] = q.nombre
    _propina(q, 2 + p.dia % 7)


def musico(p, q, nombre, vigente):
    if not _activo(p) or not _apto(q):
        return []

    def tocar():
        if not _activo(p) or not vigente() or not _apto(q):
            return p.decir(tr("Esa persona ya no está disponible para hablar."), True)
        p.decir(musica.actuacion_npc(p, nombre, p.dia, q=q), True)

    return [Opcion(tr("Pedirle que toque algo"), tocar)]


class Cartelera:
    def __init__(self, p, anio, vigente):
        self.p, self.j, self.mundo, self.app = p, p.j, p.mundo, p.app
        self.escena = getattr(p, "_combate_interior", None)
        self.anio = ER.era(p) if anio is None else anio
        self.virtual = anio is not None
        self.vigente = vigente

    def valida(self):
        p = self.p
        return (p.j is self.j and p.mundo is self.mundo and _activo(p) and self.vigente()
                and getattr(p, "_combate_interior", None) is self.escena)

    def menu(self, titulo, filas):
        if not self.valida():
            return

        def accionar(fn):
            if self.app.pila and self.app.pila[-1] is m and self.valida():
                fn()
                if self.app.pila and self.app.pila[-1] is m and self.valida():
                    m.refrescar(False)

        def fuente():
            if self.valida():
                for o in filas():
                    if o.accion:
                        o.accion = lambda f=o.accion: accionar(f)
                    yield o

        m = Menu(self.app, titulo, fuente)
        self.app.abrir(m)

    def inicio(self):
        p = self.p
        yield from musica.opciones(p, self.anio)
        yield from taller.opciones(p)
        yield Opcion(tr("Visitar escuelas, salas y exposiciones"), self.lugares)
        yield Opcion(tr("Concursos y premios"), self.concursos)
        yield Opcion(tr("Dar o escuchar una charla"), lambda: self.sede("tribuna_abierta"))
        if not self.virtual:
            q = _artista(p)
            if q is not None:
                yield Opcion(tr("Escuchar a {nombre} en directo").format(nombre=q.nombre),
                             lambda: self.escuchar(q))

    def escuchar(self, q):
        p = self.p

        def propina():
            if q in p.personas and _apto(q) and p.pagar_sin_fiar(3):
                _propina(q, 3)
                p.decir(tr("Dejas tres euros en el estuche."), True)

        def filas():
            if q in p.personas and _apto(q):
                yield Opcion(musica.actuacion_npc(p, q.nombre, p.dia, q=q))
                yield Opcion(tr("Dar tres euros de propina"), propina)

        self.menu(q.nombre, filas)

    def mapa(self):
        return (not self.virtual and self.mundo.tipo not in ("recinto", "interior", "mar")
                and not self.escena and not self.p.jus_preso())

    def lugares(self):
        p = self.p

        def visitar(k, nombre):
            if self.mapa() and math.dist(p.pos(), ER.punto(p, k)) > 8:
                p.fijar_gps(*ER.punto(p, k), nombre, radio=8)
                p.repetir_gps_suave()
                return
            self.sede(k)

        def filas():
            for k, nombre in _sedes().items():
                texto = nombre
                ayuda = tr("Visita el programa de la época desde aquí.")
                if self.mapa():
                    texto = p.situar(*ER.punto(p, k), nombre)
                    ayuda = tr("Pulsa Intro para marcar el destino. A ocho metros o menos, pulsa Intro para entrar.")
                yield Opcion(texto, lambda k=k, n=nombre: visitar(k, n), ayuda=ayuda)

        self.menu(tr("Agenda cultural"), filas)

    def sede(self, k):
        p = self.p

        def filas():
            if k == "conservatorio":
                yield Opcion(tr("Asistir a clase"), lambda: musica.escuela(p, self.anio))
                yield from musica.opciones(p, self.anio)
            elif k == "tribuna_abierta":
                yield from tribuna_artes.opciones(p, self.anio)
            elif k == "auditorio":
                yield from musica.opciones_escenario(p, self.anio)
                for i, nombre in enumerate(("Nora", "Ravi", "Luz")):
                    yield Opcion(tr("Escuchar el concierto de {nombre}").format(nombre=nombre),
                                 lambda i=i, n=nombre: p.decir(musica.actuacion_npc(p, n, p.dia + i, anio=self.anio), True))
            else:
                yield Opcion(tr("Recorrer la exposición"), lambda: taller.museo(p))
                yield from taller.opciones(p)
            yield Opcion(tr("Concursos y premios"), self.concursos)
            yield Opcion(tr("Puesto de comida y bebida"), lambda: self.puesto(k))

        self.menu(_sedes()[k], filas)

    def puesto(self, k):
        p = self.p
        carta = {"tribuna_abierta": tr("Empanada de verduras"),
                 "conservatorio": tr("Té con miel"), "auditorio": tr("Pan con queso"),
                 "pinacoteca": tr("Tarta de manzana"), "jardin_exposicion": tr("Limonada con menta")}
        plato = tr("Fruta y frutos secos") if self.anio < -2000 else carta[k]
        if self.anio >= 2186:
            plato = tr("Perlas de fruta de Aurora")

        def comprar(precio, comida, bebida):
            if p.pagar_sin_fiar(precio):
                if comida:
                    p.ha_comido(comida)
                if bebida:
                    p.ha_bebido(bebida)
                p.son("plato_servido", cat="interfaz")
                p.decir(tr("Pedido servido."), True)

        def filas():
            yield Opcion(tr("Agua, dos euros"), lambda: comprar(2, 0, 45))
            liquido = -2000 <= self.anio < 2186 and k in ("conservatorio", "jardin_exposicion")
            yield Opcion(tr("{plato}, cuatro euros").format(plato=plato),
                         lambda: comprar(4, 0, 65) if liquido else comprar(4, 45, 0))

        self.menu(tr("Puesto de comida y bebida"), filas)

    def _registro(self):
        ciudad = str(self.mundo.id).split("::interior::", 1)[0]
        return self.j.honra.setdefault("certamenes", {}).setdefault(f"{self.anio}/{ciudad}", {})

    def concursos(self):
        p = self.p

        def filas():
            for k, titulo in _categorias().items():
                d = self._registro().get(k, {})
                if d.get("dia") == p.dia:
                    yield Opcion(tr("{titulo}. Hoy, puesto {lugar}. Premio de {euros} euros.").format(
                        titulo=titulo, lugar=d["puesto"], euros=d["premio"]))
                else:
                    ayuda = tr("Una participación diaria por categoría y localidad. Los tres primeros reciben un premio.")
                    yield Opcion(titulo, lambda k=k: self.inscribir(k), ayuda=ayuda)
            yield Opcion(tr("Historial de premios"), self.historial)

        self.menu(tr("Concursos y premios"), filas)

    def historial(self):
        def filas():
            for k, titulo in _categorias().items():
                d = self._registro().get(k, {})
                if d:
                    yield Opcion(tr("{titulo}. Participaciones, {n}. Mejor nota, {nota}. Premios, {euros} euros.").format(
                        titulo=titulo, n=d["veces"], nota=d["mejor"], euros=d["total"]))
            if not self._registro():
                yield Opcion(tr("Aún no has concursado aquí."))

        self.menu(tr("Historial de premios"), filas)

    def inscribir(self, categoria, acto=None):
        p = self.p
        if categoria == "talento" and acto is None:
            def filas():
                for k, titulo in _categorias().items():
                    if k != "talento":
                        yield Opcion(titulo, lambda k=k: self.inscribir("talento", k))

            self.menu(tr("Elige tu actuación para el concurso de talentos"), filas)
            return
        acto = acto or categoria
        menu, dia = self.app.pila[-1], p.dia
        d = self._registro()

        def abierto():
            return (self.valida() and menu in self.app.pila and dia == p.dia
                    and d.get(categoria, {}).get("dia") != dia)

        def fallo(nota, descripcion):
            if not abierto() or self.app.pila[-1] is not menu:
                return
            rng = random.Random(f"{self.anio}/{self.mundo.id}/{dia}/{categoria}")
            rivales = [rng.randint(28, 95) for _ in range(4)]
            puesto = 1 + sum(n > nota for n in rivales)
            premio = (250, 120, 50, 0, 0)[puesto - 1] * (2 if categoria == "talento" else 1)
            previo = d.get(categoria, {})
            alivio = AA.pasar(p, .5)
            if not self.valida() or menu not in self.app.pila:
                return
            d[categoria] = {"dia": dia, "puesto": puesto, "premio": premio,
                            "mejor": max(nota, previo.get("mejor", 0)), "total": previo.get("total", 0) + premio,
                            "veces": previo.get("veces", 0) + 1}
            if premio:
                p.dar_dinero(premio)
            AA.terminar(p, alivio)
            if categoria == "talento":
                self.app.cerrar(menu)
            if self.app.pila and isinstance(self.app.pila[-1], Menu):
                self.app.pila[-1].refrescar(False)
            p.decir(tr("{obra} El jurado te da {nota} de 100. Puesto {puesto} de cinco. Ganas {euros} euros.").format(
                obra=descripcion, nota=nota, puesto=puesto, euros=premio), True)

        if abierto():
            if acto in ("musica", "dj"):
                musica.concurso(p, acto, fallo, self.anio, abierto)
            else:
                nota = taller.nivel(p, acto)
                if nota:
                    fallo(nota, _categorias()[acto])
                else:
                    p.decir(tr("Termina primero un encargo de esta especialidad."), True)


def opciones(p, anio=None, vigente=None, *, sede=None):
    if not _activo(p):
        return []
    j, mundo = p.j, p.mundo
    titulo = _sedes()[sede] if sede else tr("Música, arte y jardines")

    def abrir():
        if not p.app.pila:
            return
        padre = p.app.pila[-1]

        def actual():
            return (padre in p.app.pila and p.j is j and p.mundo is mundo
                    and (vigente is None or vigente()))

        if entrada in getattr(padre, "opciones", ()) and actual():
            programa = Cartelera(p, anio, actual)
            if sede:
                programa.sede(sede)
            else:
                programa.menu(titulo, programa.inicio)

    entrada = Opcion(titulo, abrir, ayuda=tr("Actúa, compra instrumentos, prepara una exposición o inscríbete en un concurso."))
    return [entrada]


def local(p, l, menu):
    if not menu.escapable or getattr(p, "_local", None) is not l:
        return []
    sede = {"museo": "pinacoteca", "teatro": "auditorio", "discoteca": "auditorio", "club_nocturno": "auditorio",
            "parque": "jardin_exposicion", "jardin": "jardin_exposicion", "universidad": "conservatorio"}.get(l.tipo)
    if not sede:
        return []
    return opciones(p, vigente=lambda: menu in p.app.pila and p._local is l, sede=sede)
