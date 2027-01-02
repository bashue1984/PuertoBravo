"""El grimorio es conocimiento de una persona, fuera del comercio y de los lotes de armas."""
import math
import random
from typing import NamedTuple

from . import amistad_maestra, ciclo_vida as C, defensas_psionicas, espiritu_estado as E, pacifismo, reloj_epocas, senderos
from .i18n import tr
from .menus import Menu, Opcion

SUTURA, PASO, RAYO = ("magia_sutura", "magia_paso", "magia_rayo")
CATACLISMO, COSECHA, CIRCULO, GUARDIA = MAYORES = ("magia_cataclismo", "magia_cosecha", "magia_circulo", "magia_guardia")
IDS = (SUTURA, PASO, RAYO, *MAYORES)
# Los rituales se lanzan desde el grimorio sin ocupar la mano ni apuntar con un arma.
INVOCAR = "magia_invocar_espiritus"
VIOLENTOS = (RAYO, CATACLISMO, GUARDIA)
_AZAR = random.Random()


def _practica(cuerpo):
    d = cuerpo.get("magia")
    if (isinstance(d, dict) and d.get("v") == 1 and d.get("oficio") in ("bruja", "mago")
            and isinstance(d.get("hechizos"), list)):
        return d
    return {}


def heredar(origen, destino):
    """El legado completo reúne los aprendizajes sin borrar el oficio que eligió el otro cuerpo."""
    a = _practica(origen.get("ciclo_vida", {}).get("jugador", {}))
    cuerpo = destino.get("ciclo_vida", {}).get("jugador", {})
    if a and cuerpo.get("id"):
        b = _practica(cuerpo)
        conocidos = [i for i in (*IDS, INVOCAR) if i in a["hechizos"] or i in b.get("hechizos", ())]
        cuerpo["magia"] = dict(v=1, oficio=b.get("oficio", a["oficio"]), hechizos=conocidos,
                               dominio={i: max(_nivel(a, i), _nivel(b, i)) for i in conocidos})
        if a.get("libro_marli") or b.get("libro_marli"):
            cuerpo["magia"]["libro_marli"] = True
        modernas = [k for k in conocidos if any(k in d.get("formulas_marli", ()) for d in (a, b))]
        if modernas:
            cuerpo["magia"]["formulas_marli"] = modernas


def _nivel(d, k):
    grados = d.get("dominio")
    n = grados.get(k) if isinstance(grados, dict) and k in d.get("hechizos", ()) else None
    return min(100, max(0, n)) if type(n) is int else 0


def registro(p, cuerpo):
    datos = _practica(cuerpo)
    if not datos:
        oficio = "bruja" if p.cfg["mi_genero"] == "m" else "mago"
        datos = cuerpo["magia"] = dict(v=1, oficio=oficio, hechizos=[], dominio={})
    return datos


def incorporar(d, k, minimo):
    nivel = _nivel(d, k)
    if k not in d["hechizos"]:
        d["hechizos"].append(k)
    if not isinstance(d.get("dominio"), dict):
        d["dominio"] = {}
    d["dominio"][k] = max(minimo, nivel)


def prestado(p, k):
    """El mero acceso a una fórmula al 0% no amplía el alcance del truco."""
    return p.truco("todos_hechizos") and (k == INVOCAR or _pasado(p) or p.truco("legado_epocas")
            or k in _practica(p.j.comunidad.ciclo_vida.get("jugador", {})).get("formulas_marli", ()))


def al_preparar(p, k):
    # Una fórmula prestada que desaparece no se convierte sola en un ensayo.
    if k in IDS:
        p._prestamo_magia = firma(p, k) if prestado(p, k) else None


def dominio(p, k):
    if prestado(p, k):
        return 100
    return _nivel(_practica(p.j.comunidad.ciclo_vida.get("jugador", {})), k)


class Lance(NamedTuple):
    grado: int
    percance: bool

    @property
    def pleno(self):
        return self.grado == 100 and not self.percance

    def fuerza(self, base):
        # Incluso el primer intento deja una señal y cuenta como práctica.
        valor = 1 + (base - 1) * self.grado // 100
        return max(1, valor // 2) if self.percance else valor


def intento(p, k, deliberado=False, *, relato=False):
    grado = 100 if relato and k in IDS and p.truco("todos_hechizos") else dominio(p, k)
    if grado == 100:
        return Lance(grado, deliberado)
    return Lance(grado, grado > 0 and _AZAR.random() < grado / 400)


def anotar(p, k, lance, *, uso_real=False):
    """Un efecto real enseña la fórmula. Ni mirar el menú ni el préstamo dan experiencia."""
    grado = lance.grado
    cuerpo = p.j.comunidad.ciclo_vida.get("jugador", {})
    d = _practica(cuerpo)
    if grado < 100 and (k in d.get("hechizos", ()) or uso_real and (k == INVOCAR or k in disponibles(p))):
        d = registro(p, cuerpo)
        grado = min(100, _nivel(d, k) + 5)
        incorporar(d, k, grado)
    aviso = tr("Dominio, {n} por ciento.").format(n=grado)
    if lance.percance:
        p.son("rechazo", cat="interfaz")
        return tr("¡Percance! El hechizo pierde potencia.") + " " + aviso
    return aviso


def firma(p, ident):
    """La opción de equivocarse se limita al mismo cuerpo y al mapa de la preparación."""
    return id(p.j), id(p.j.comunidad.ciclo_vida.get("jugador")), id(p.mundo), ident


def ficha(p, ident):
    filas = senderos.reglas(p).get("hechizos")
    if ident not in IDS or not isinstance(filas, list) or ident in p.armas_d:
        return None
    f = next((r for r in filas if isinstance(r, dict) and r.get("id") == ident), {})
    claves = ["fuerza", "coste", "cadencia"]
    if ident in (RAYO, CATACLISMO):
        claves.append("alcance")
    if ident in (CATACLISMO, CIRCULO, GUARDIA):
        claves.append("radio")
    if ident in (CATACLISMO, GUARDIA):
        claves.append("maximo")
    if ident == GUARDIA:
        claves.extend(("intervalo", "duracion"))
    if (not isinstance(f.get("nombre"), str) or not f["nombre"].strip()
            or not all(type(f.get(k)) is int and 1 <= f[k] <= 100 for k in claves)):
        return None
    if ident == GUARDIA and f["duracion"] <= f["intervalo"]:
        return None
    return dict(f, tipo="hechizo", nombre=tr(f["nombre"]), desc=_efecto(f), dano=f["fuerza"] if ident in VIOLENTOS else 0,
                alcance=f["alcance"] if ident in (RAYO, CATACLISMO) else 0, precision=1., ruido=0)


def _efecto(f, grado=100):
    ident = f["id"]
    lance = Lance(grado, False)
    n = lance.fuerza(f["fuerza"])
    if ident == PASO:
        if grado < 100:
            return tr("Avanzas hasta {n} metros a pie o {n} pasos hacia la parada del capítulo.").format(n=n)
        texto = tr("Avanza hasta {n} metros a pie. En el mapa de un capítulo salta a la parada elegida.").format(n=n)
    elif ident == RAYO:
        texto = tr("Causa {n} de daño al objetivo a un máximo de {m} metros.").format(n=n, m=f["alcance"])
    elif ident == CATACLISMO:
        texto = tr("Elige un centro a {m} metros o menos. Inflige {n} de daño al objetivo y a enemigos visibles en un radio de {r} metros, hasta {b} en total.").format(
            n=n, m=f["alcance"], b=lance.fuerza(f["maximo"]), r=f["radio"])
    elif ident == COSECHA:
        texto = tr("Crea {n} unidades de agua, materiales y piezas de vehículo para tus reservas.").format(n=n)
    elif ident == CIRCULO:
        texto = tr("Restaura hasta {n} de salud al objetivo y a los aliados en un radio de {r} metros.").format(n=n, r=f["radio"])
    elif ident == GUARDIA:
        texto = tr("Invoca hasta {b} sombras de enemigos caídos a {r} metros. Durante {s} segundos defienden tu posición. Cada una inflige {n} de daño cada {t} segundos.").format(
            b=lance.fuerza(f["maximo"]), r=f["radio"], s=f["duracion"], n=n, t=f["intervalo"])
    else:
        texto = tr("Restaura hasta {n} de salud al objetivo.").format(n=n)
    return texto


def ayuda(a, p=None):
    texto = a["desc"]
    extra = ""
    if p is not None:
        k = a["id"]
        n = dominio(p, k)
        if n == 100:
            if k == SUTURA:
                texto = tr("Restaura toda la salud del objetivo.")
            elif k == CIRCULO:
                texto = tr("El objetivo y los aliados del círculo recuperan toda la salud.")
            elif k == RAYO:
                texto = tr("Derriba al objetivo que elijas a tu alcance.")
            elif k == CATACLISMO:
                texto = tr("Alcanza al objetivo elegido y a todos los combatientes enemigos del mapa actual. Sin selección solo afecta a enemigos.")
            elif k == GUARDIA:
                texto = tr("Las sombras de enemigos caídos protegen la zona y derriban a un enemigo por golpe.")
            extra = tr("Sin percances al usarlo normalmente. En la lista de hechizos, derecha e Intro preparan un fallo deliberado para un solo lanzamiento. Izquierda lo cancela antes de elegir.")
        else:
            extra = tr("Cada uso válido suma cinco puntos. La potencia y el riesgo de percances crecen hasta el dominio total. Un fallo reduce la potencia y duplica la espera en la calle.")
            texto = _efecto(a, n)
        texto = tr("Dominio, {n} por ciento.").format(n=n) + " " + texto
    if a["id"] in (SUTURA, CIRCULO):
        texto += " " + tr("Con Q, Tab o B puedes curar a una persona o reparar un vehículo. Sin selección te curas tú.")
    elif a["id"] in (RAYO, CATACLISMO):
        texto += " " + tr("Elige una persona o un vehículo con Q, Tab o B. Con el núcleo solo entrenas.")
    coste_uso = tr("En la calle cuesta {n} de concentración. Espera {s} segundos entre usos.").format(
        n=a["coste"], s=a["cadencia"])
    return " ".join(filter(None, (texto, coste_uso, extra)))


def coste(p, a):
    n = 0 if p.truco("concentracion_infinita") else a["coste"]
    if p.j.foco >= n:
        return n
    p.decir(tr("Te falta concentración: {int} por ciento. Se recupera sola.").format(int=int(p.j.foco)), True)
    return None


def _libre(p):
    sala = getattr(p, "_combate_interior", None)
    return (senderos.permiso(p, "epoca_magia", libre=False, prision_adulta=True)() and C.adulto(p)
            and (sala is None or defensas_psionicas.sala_vigente(p, sala))
            and not (p.mision and p.mision.get("def", {}).get("solo_punos")))


def _pasado(p):
    return reloj_epocas.epoca(p) == "1929"


def guardado(p, k):
    """Al cargar, app.partida aún señala a la anterior. El préstamo requiere un truco vigente."""
    if k not in IDS or not ficha(p, k):
        return False
    d = _practica(p.j.comunidad.ciclo_vida.get("jugador", {}))
    return k in d.get("hechizos", ()) or (
        p.truco("todos_hechizos") and p.cfg["epoca_magia"] and C.adulto(p)
        and (_pasado(p) or p.truco("legado_epocas")) and (k not in VIOLENTOS or not pacifismo.activo(p)))


def disponibles(p):
    """En el mundo físico también se puede probar una fórmula desconocida al 0%."""
    if not E.local(p) or not _libre(p):
        return []
    return [k for k in IDS if (k not in VIOLENTOS or not pacifismo.activo(p)) and ficha(p, k)]


def aprendidos(p):
    """Estudio, práctica efectiva o préstamo. El menú no desbloquea lecciones por sí solo."""
    d = _practica(p.j.comunidad.ciclo_vida.get("jugador", {}))
    adquiridos = IDS if p.truco("todos_hechizos") else d.get("hechizos", ())
    if not adquiridos:
        return []
    if not _pasado(p) and not p.truco("legado_epocas"):
        adquiridos = [k for k in adquiridos if k in d.get("formulas_marli", ()) or _nivel(d, k) > 0]
    return [k for k in disponibles(p) if k in adquiridos]


def _sitio(p, a):
    lugares = a.get("lugares")
    if isinstance(lugares, list):
        return next((l for k in lugares if isinstance(k, str) and (l := p.lugares.get(k))
                     and l.mapa == p.mundo.id), None)


def _cerca(p, l):
    n = senderos.reglas(p).get("distancia_lugar")
    return type(n) is int and 0 <= n <= 1000000 and math.dist(p.pos(), (l.x, l.y)) <= n


def controles():
    return tr("Elige con I, Armas, o con la coma. Lanza con Espacio a pie. La concentración se recupera sola.")


def guia_paso():
    return tr("Coma prepara o guarda Paso de niebla. Espacio te acerca a la parada según tu dominio. Intro la visita.")


def _instrucciones():
    return tr("Elige una lección para demostrar el hechizo. Solo gastarás concentración. No se aprende de forma permanente.")


def _demostrable(p, a):
    return (p.truco("todos_hechizos") and (a["id"] not in VIOLENTOS or not pacifismo.activo(p))
            and ficha(p, a["id"]) == a)


class Demostracion(Menu):
    """La maestra prepara un blanco de práctica. No se cambia el arma ni el objetivo del mundo."""
    def __init__(self, p, a, vigente):
        self.p, self.a, self.vigente = p, a, vigente
        self.fase = 0
        self.frase = tr("¿Conque ya lo sabes? A ver, enséñame cómo se hace.")
        super().__init__(p.app, lambda: self.frase, self.filas)

    def al_entrar(self):
        self.i = 0
        self.refrescar(False)
        # Con poco detalle también deben oírse la pregunta y el precio de la magia completos.
        voz = self.frase + " " + self.opciones[0].texto
        self.app.decir(voz, True, entero=voz)

    def filas(self):
        if self.fase == 0:
            orden = tr("Pulsa Espacio para lanzar {nombre} en la sala de práctica.").format(nombre=self.a["nombre"])
            yield Opcion(orden, self.lanzar, ayuda=self.frase + " " + ayuda(self.a, self.p), callado=True)
        elif self.fase == 1:
            yield Opcion(tr("Sí, he hecho trampa."), lambda: self.responder(True), ayuda=self.frase)
            yield Opcion(tr("No, no he hecho trampa."), lambda: self.responder(False), ayuda=self.frase)
        else:
            yield Opcion(tr("Escuchar de nuevo a la maestra"), self.repetir, ayuda=self.frase)

    def valida(self, fase):
        return self.fase == fase and self.vigente(self) and _demostrable(self.p, self.a)

    def lanzar(self):
        if not self.valida(0):
            return
        p, a = self.p, self.a
        gasto = coste(p, a)
        if gasto is None:
            return
        self.fase = 1
        p.j.foco -= gasto
        if a["id"] == SUTURA:
            efecto = tr("La grieta del cuenco se cierra.")
            p.son("curar")
        elif a["id"] == PASO:
            efecto = tr("Apareces al otro lado del círculo de tiza.")
            p.son("teletransporte")
        elif a["id"] == CATACLISMO:
            efecto = tr("Los cristales de práctica estallan al unísono.")
            p.son("trueno")
        elif a["id"] == COSECHA:
            efecto = tr("Las cestas vacías se llenan de frutos de luz.")
            p.son("teletransporte")
        elif a["id"] == CIRCULO:
            efecto = tr("Los rosales marchitos vuelven a florecer.")
            p.son("curar")
        elif a["id"] == GUARDIA:
            efecto = tr("Tres sombras de tiza saludan a Mara y desaparecen.")
            p.son("teletransporte")
        else:
            efecto = tr("El rayo enciende las tres lámparas.")
            p.son("trueno")
        self.frase = efecto + " " + tr("¡Impresionante! Ni yo lo habría hecho mejor. Dime, ¿has hecho trampa?")
        self.al_entrar()

    def responder(self, si):
        if not self.valida(1):
            return
        self.fase = 2
        respuesta = tr("Aprecio tu sinceridad.") if si else tr("En ese caso, recuerda esto para otra ocasión.")
        self.frase = respuesta + " " + tr(
            "Hacer trampa está bien, pero recuerda que la magia siempre tiene un precio. "
            "Esta vez no lo pagarás tú. Lo pagará alguien o algo más. El universo no tolera las deudas. "
            "Si exige la vida de un ser inmortal, otra vida mortal ocupará su lugar para saldar la cuenta.")
        self.al_entrar()

    def repetir(self):
        if self.valida(2):
            self.app.decir(self.frase, True, entero=self.frase)


def opciones(p, anio=None, vigente=None, completado=None):
    """Mara enseña las lecciones avanzadas tras Sutura. El paso y el rayo se descubren en las inscripciones."""
    if not p.cfg["epoca_magia"] or anio is None and not _pasado(p) or not _libre(p):
        return []
    permiso = senderos.permiso(p, "epoca_magia")
    cuerpo = C.cuerpo(p)
    titulo = tr("Grimorio")
    intro = tr("Elige tu práctica y estudia con la maestra o descifra inscripciones. Los testigos pueden denunciar tu magia.")

    def valido(clase=None):
        camino = [origen, menu] if clase is None else [origen, menu, clase]
        return (permiso() and _libre(p) and (vigente() if vigente else _pasado(p))
                and app.pila[-len(camino):] == camino and entrada in origen.opciones)

    def opcion(texto, ayuda_fila, accion):
        def elegir():
            if valido() and fila in menu.opciones:
                accion()

        fila = Opcion(texto, elegir, ayuda=ayuda_fila)
        return fila

    def iniciar(oficio):
        if not p.truco("todos_hechizos") and not _practica(cuerpo):
            cuerpo["magia"] = dict(v=1, oficio=oficio, hechizos=[])
            menu.i = 0
            menu.al_entrar()

    def aprender(a, d, l):
        k = a["id"]
        if p.truco("todos_hechizos") or _practica(cuerpo) is not d or k in d["hechizos"] or ficha(p, k) != a:
            return
        if k in VIOLENTOS and pacifismo.activo(p):
            return
        if k in MAYORES:
            if SUTURA not in d["hechizos"]:
                return
        elif k != SUTURA:
            if anio is not None:
                if not completado():
                    return
            elif _sitio(p, a) is not l or not _cerca(p, l):
                return
        d["hechizos"].append(k)
        menu.refrescar(False)
        app.son("menu_ok")
        app.decir(tr("Aprendes {nombre}.").format(nombre=a["nombre"]) + " " + ayuda(a, p) + " " + controles(), True)

    def practicar(a):
        if _demostrable(p, a):
            app.abrir(Demostracion(p, a, valido))

    def filas():
        yield from lecciones()
        yield from amistad_maestra.opciones(p, valido, opcion)

    def lecciones():
        if p.truco("todos_hechizos"):
            for k in IDS:
                a = ficha(p, k)
                if a and _demostrable(p, a):
                    texto = tr("Aprender {nombre} con la maestra").format(nombre=a["nombre"])
                    yield opcion(texto, ayuda(a, p) + " " + controles(), lambda a=a: practicar(a))
            return
        d = _practica(cuerpo)
        if not d:
            yield opcion(tr("Practicar como bruja"), intro, lambda: iniciar("bruja"))
            yield opcion(tr("Practicar como mago"), intro, lambda: iniciar("mago"))
            return
        descubrir = PASO if anio in (-300000, 1250, 1521) or anio and 1914 <= anio <= 1918 else RAYO
        for k in IDS:
            if (k in VIOLENTOS and pacifismo.activo(p)) or not (a := ficha(p, k)):
                continue
            if k in d["hechizos"]:
                extra = " " + guia_paso() if k == PASO else ""
                yield Opcion(tr("Conoces {nombre}.").format(nombre=a["nombre"]), ayuda=ayuda(a, p) + " " + controles() + extra)
                continue
            l = None
            if k == SUTURA:
                texto = tr("Aprender {nombre} con la maestra")
            elif k in MAYORES:
                if SUTURA not in d["hechizos"]:
                    continue
                texto = tr("Estudiar {nombre} con Mara")
            else:
                if anio is not None:
                    if k != descubrir:
                        continue
                    if not completado():
                        pista = tr("Completa el recorrido o el servicio para descubrir {nombre}.").format(nombre=a["nombre"])
                        yield Opcion(pista, ayuda=ayuda(a))
                        continue
                else:
                    l = _sitio(p, a)
                    if l is None:
                        continue
                    if not _cerca(p, l):
                        pista = tr("Busca la inscripción de {nombre} en {lugar}.").format(nombre=a["nombre"], lugar=p.nombre_lugar(l))
                        yield Opcion(pista, ayuda=ayuda(a))
                        continue
                texto = tr("Descifrar la inscripción de {nombre}")
            yield opcion(texto.format(nombre=a["nombre"]), ayuda(a), lambda a=a, l=l: aprender(a, d, l))

    def portada():
        oficio = _practica(cuerpo).get("oficio")
        if not oficio:
            return titulo
        return tr("Grimorio de bruja") if oficio == "bruja" else tr("Grimorio de mago")

    def abrir():
        nonlocal menu, origen
        if (permiso() and _libre(p) and app.pila and isinstance(app.pila[-1], Menu)
                and entrada in app.pila[-1].opciones and (vigente() if vigente else _pasado(p))):
            origen = app.pila[-1]
            menu = Menu(app, portada, filas, intro=_instrucciones() if p.truco("todos_hechizos") else intro)
            app.abrir(menu)

    app, menu, origen = p.app, None, None
    entrada = Opcion(titulo, abrir, ayuda=(_instrucciones() if p.truco("todos_hechizos") else intro) + " " + controles())
    return [entrada]


def paso_en_relato(p):
    return E.local(p) and _libre(p) and ficha(p, PASO)
