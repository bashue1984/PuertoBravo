"""El grimorio es conocimiento de una persona, fuera del comercio y de los lotes de armas."""
import math

from . import ciclo_vida as C, espiritu_estado as E, pacifismo, reloj_epocas, senderos
from .i18n import tr
from .menus import Menu, Opcion

SUTURA, PASO, RAYO = IDS = ("magia_sutura", "magia_paso", "magia_rayo")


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
        cuerpo["magia"] = dict(v=1, oficio=b.get("oficio", a["oficio"]),
                               hechizos=[i for i in IDS if i in a["hechizos"] or i in b.get("hechizos", ())])


def ficha(p, ident):
    filas = senderos.reglas(p).get("hechizos")
    if ident not in IDS or not isinstance(filas, list) or ident in p.armas_d:
        return None
    f = next((r for r in filas if isinstance(r, dict) and r.get("id") == ident), {})
    claves = ["fuerza", "coste", "cadencia"] + (["alcance"] if ident == RAYO else [])
    if (not isinstance(f.get("nombre"), str) or not f["nombre"].strip()
            or not all(type(f.get(k)) is int and 1 <= f[k] <= 100 for k in claves)):
        return None
    n = f["fuerza"]
    if ident == PASO:
        texto = tr("Avanza hasta {n} metros a pie. En el mapa de un capítulo salta a la parada elegida.").format(n=n)
    elif ident == RAYO:
        texto = tr("Fija a un enemigo con Q. Causa {n} de daño a {m} metros.").format(n=n, m=f["alcance"])
    else:
        texto = tr("Recupera hasta {n} de salud.").format(n=n)
    return dict(f, tipo="hechizo", nombre=tr(f["nombre"]), desc=texto, dano=n if ident == RAYO else 0,
                alcance=f["alcance"] if ident == RAYO else 0, precision=1., ruido=0)


def ayuda(a):
    return a["desc"] + " " + tr("En la calle cuesta {n} de concentración. Espera {s} segundos entre usos.").format(
        n=a["coste"], s=a["cadencia"])


def _libre(p):
    return senderos.permiso(p, "epoca_magia")() and C.adulto(p) and not (
        p.mision and p.mision.get("def", {}).get("solo_punos"))


def _pasado(p):
    return reloj_epocas.epoca(p) == "1929"


def guardado(p, k):
    """Al leer la partida, app.partida aún señala a la anterior. Solo se valida el conocimiento."""
    if k not in IDS:
        return False
    d = _practica(p.j.comunidad.ciclo_vida.get("jugador", {}))
    return k in d.get("hechizos", ()) and ficha(p, k) is not None


def aprendidos(p):
    """El selector usa ranuras virtuales. Ninguna entrega de objetos puede crear una fórmula."""
    d = _practica(p.j.comunidad.ciclo_vida.get("jugador", {}))
    if not d or not E.local(p) or not _libre(p) or not (_pasado(p) or p.truco("legado_epocas")):
        return []
    return [k for k in IDS if (k != RAYO or not pacifismo.activo(p)) and guardado(p, k)]


def _sitio(p, a):
    lugares = a.get("lugares")
    if isinstance(lugares, list):
        return next((l for k in lugares if isinstance(k, str) and (l := p.lugares.get(k))
                     and l.mapa == p.mundo.id), None)


def _cerca(p, l):
    n = senderos.reglas(p).get("distancia_lugar")
    return type(n) is int and 0 <= n <= 1000000 and math.dist(p.pos(), (l.x, l.y)) <= n


def controles():
    return tr("Elige con I, Armas, o con la coma. Lanza con Espacio a pie en 1929. La concentración se recupera sola.")


def guia_paso():
    return tr("Coma prepara o guarda Paso de niebla. Espacio salta a la parada, Intro la visita.")


def opciones(p, anio=None, vigente=None, completado=None):
    """Una lección con la maestra. Los otros conjuros se investigan en el lugar o al concluir la página."""
    if not p.cfg["epoca_magia"] or anio is None and not _pasado(p) or not _libre(p):
        return []
    permiso = senderos.permiso(p, "epoca_magia")
    cuerpo = C.cuerpo(p)
    titulo = tr("Grimorio")
    intro = tr("Elige tu práctica y estudia con la maestra o descifra inscripciones. Los testigos pueden denunciar tu magia.")

    def valido():
        return (permiso() and _libre(p) and (vigente() if vigente else _pasado(p))
                and app.pila[-2:] == [origen, menu] and entrada in origen.opciones)

    def opcion(texto, ayuda_fila, accion):
        def elegir():
            if valido() and fila in menu.opciones:
                accion()

        fila = Opcion(texto, elegir, ayuda=ayuda_fila)
        return fila

    def iniciar(oficio):
        if not _practica(cuerpo):
            cuerpo["magia"] = dict(v=1, oficio=oficio, hechizos=[])
            menu.i = 0
            menu.al_entrar()

    def aprender(a, d, l):
        k = a["id"]
        if _practica(cuerpo) is not d or k in d["hechizos"] or ficha(p, k) != a:
            return
        if k == RAYO and pacifismo.activo(p):
            return
        if k != SUTURA:
            if anio is not None:
                if not completado():
                    return
            elif _sitio(p, a) is not l or not _cerca(p, l):
                return
        d["hechizos"].append(k)
        menu.refrescar(False)
        app.son("menu_ok")
        app.decir(tr("Aprendes {nombre}.").format(nombre=a["nombre"]) + " " + ayuda(a) + " " + controles(), True)

    def filas():
        d = _practica(cuerpo)
        if not d:
            yield opcion(tr("Practicar como bruja"), intro, lambda: iniciar("bruja"))
            yield opcion(tr("Practicar como mago"), intro, lambda: iniciar("mago"))
            return
        descubrir = PASO if anio in (-300000, 1250, 1521) or anio and 1914 <= anio <= 1918 else RAYO
        for k in IDS:
            if (k == RAYO and pacifismo.activo(p)) or not (a := ficha(p, k)):
                continue
            if k in d["hechizos"]:
                extra = " " + guia_paso() if k == PASO else ""
                yield Opcion(tr("Conoces {nombre}.").format(nombre=a["nombre"]), ayuda=ayuda(a) + " " + controles() + extra)
                continue
            l = None
            if k == SUTURA:
                texto = tr("Aprender {nombre} con la maestra")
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
            menu = Menu(app, portada, filas, intro=intro)
            app.abrir(menu)

    app, menu, origen = p.app, None, None
    entrada = Opcion(titulo, abrir, ayuda=intro + " " + controles())
    return [entrada]


def paso_en_relato(p):
    return (PASO in _practica(C.cuerpo(p)).get("hechizos", ()) and _libre(p) and ficha(p, PASO))
