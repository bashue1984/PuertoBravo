"""Implantes, técnicas y magia del viajero. Los efectos duran turnos del mapa orbital."""
from . import ciclo_vida as C, equipo_especial, espiritu_estado as E, pacifismo, posesion_estado
from . import espiritu, grimorio_marli, recursos_infinitos as RI, senderos
from .i18n import tr
from .menus import Menu, Opcion


# El identificador fija la mecánica. Un cambio de nombre en el editor no
# convierte un ataque en una técnica permitida durante una partida pacifista.
EFECTOS = {
    "tobillos": ("bionica", "paso"), "coraza": ("bionica", "blindaje"), "brazo": ("bionica", "ataque"),
    "pantalla": ("psionica", "blindaje"), "senda": ("psionica", "evadir"), "pulso": ("psionica", "ataque"),
    "remiendo": ("magia", "salud"), "zancada": ("magia", "paso"), "cometa": ("magia", "ataque"),
}


def _vias():
    return {"bionica": tr("Biónica"), "psionica": tr("Psiónica"), "magia": tr("Magia estelar")}


def _entero(n, minimo=0, maximo=100):
    return type(n) is int and minimo <= n <= maximo


def _presente(p, e):
    return (isinstance(e, dict) and _entero(e.get("salud"), 1) and _entero(e.get("energia"))
            and E.local(p) and p.cfg["epoca_orbita"] and not p.transicion and p.j.salud > 0
            and not E.en_espiritu(p) and not posesion_estado.activa(p)
            and not equipo_especial.incapacitado(p, p.j) and C.adulto(p))


def _ficha(p, ident):
    registros = p.datos.get("poderes_orbita")
    if ident not in EFECTOS or not isinstance(registros, list):
        return None
    via, efecto = EFECTOS[ident]
    if via == "magia" and not p.cfg["epoca_magia"]:
        return None
    if efecto == "ataque" and (pacifismo.activo(p) or p.mision and p.mision.get("def", {}).get("solo_punos")):
        return None
    d = next((r for r in registros if isinstance(r, dict) and r.get("id") == ident), {})
    temporal = via != "bionica" and efecto != "salud"
    if (not isinstance(d.get("nombre"), str) or not d["nombre"].strip()
            or not _entero(d.get("fuerza"), 1) or not _entero(d.get("aprendizaje"), 1)
            or not _entero(d.get("coste"), 0, 0 if via == "bionica" else 100)
            or not _entero(d.get("duracion"), 1 if temporal else 0, 100 if temporal else 0)):
        return None
    return dict(d, nombre=tr(d["nombre"]), via=via, efecto=efecto)


def _equipo(e):
    """Leer no instala nada, ni siquiera al mostrar el equipo en una partida anterior."""
    d = e.get("poderes")
    if not (isinstance(d, dict) and d.get("v") == 1 and d.get("via") in ("bionica", "psionica", "magia")
            and isinstance(d.get("aprendidos"), list) and isinstance(d.get("turnos"), dict)):
        return dict(v=1, via="", aprendidos=[], turnos={})
    equipo = dict(v=1, via=d["via"], aprendidos=[k for k in EFECTOS if k in d["aprendidos"]],
                  turnos={k: d["turnos"][k] for k in EFECTOS if _entero(d["turnos"].get(k), 1)})
    usos = d.get("ensayos")
    if isinstance(usos, dict):
        equipo["ensayos"] = {k: usos[k] for k in equipo["turnos"] if _entero(usos.get(k), 0, 99)}
    return equipo


def tecnicas(p):
    """Lo aprendido acompaña al viajero. Nunca trasladar turnos ni reservas de energía."""
    alma = E.datos(p)
    n = p.j.comunidad.nucleo or {}
    alianza = n.get("alianza_alienigena")
    aurora = alianza.get("aurora") if isinstance(alianza, dict) else None
    claves = alma.get("psionica")
    claves = list(claves) if isinstance(claves, list) else []
    for e in (aurora, alma.get("meridiano")):
        if isinstance(e, dict):
            claves.extend(_equipo(e)["aprendidos"])
    return {k for k, (via, _) in EFECTOS.items() if via == "psionica" and k in claves}


def aprender_tecnica(p, k):
    if k in EFECTOS and EFECTOS[k][0] == "psionica":
        espiritu.estado(p)["psionica"] = sorted(tecnicas(p) | {k})


def dominio(p, k):
    if k in tecnicas(p):
        return 100
    grados = E.datos(p).get("practica_orbital")
    grado = grados.get(k) if isinstance(grados, dict) else None
    return grado if _entero(grado) else 0


def ensayar(p, k):
    grado = min(100, dominio(p, k) + 5)
    alma = espiritu.estado(p)
    if not isinstance(alma.get("practica_orbital"), dict):
        alma["practica_orbital"] = {}
    alma["practica_orbital"][k] = grado
    if grado == 100:
        aprender_tecnica(p, k)
    return tr("Dominio, {n} por ciento.").format(n=grado)


def potencia(a, grado):
    if grado == 100:
        return a
    def escala(n):
        return 1 + (n - 1) * grado // 100 if n else 0
    return dict(a, fuerza=escala(a["fuerza"]), duracion=escala(a["duracion"]))


def _conocido(p, d, a):
    return (a["id"] in d["aprendidos"] or a["via"] == "magia" and p.truco("todos_hechizos")
            or a["via"] != "bionica" and dominio(p, a["id"]) == 100)


def _bonus(p, e, efecto):
    if not _presente(p, e):
        return 0
    d = _equipo(e)
    combinar = p.truco("poderes_compatibles")
    n = 0
    for k, (via, tipo) in EFECTOS.items():
        if tipo != efecto or not combinar and via != d["via"]:
            continue
        a = _ficha(p, k)
        if not a:
            continue
        prueba = d.get("ensayos", {}).get(k) if via != "bionica" else None
        if prueba is not None and dominio(p, k) > prueba:
            a = potencia(a, prueba)
        elif not _conocido(p, d, a):
            continue
        if via == "bionica" or _entero(d["turnos"].get(k), 1, a["duracion"]):
            n += a["fuerza"]
    return n


def paso(p, estado):
    return _bonus(p, estado, "paso")


def blindaje(p, estado):
    return _bonus(p, estado, "blindaje")


def ataque(p, estado):
    return _bonus(p, estado, "ataque")


def evadir(p, estado):
    return bool(_bonus(p, estado, "evadir"))


def gastar_turno(estado):
    """Una vez por turno resuelto. Consultar el mapa o escuchar el equipo no consume turnos."""
    if "poderes" in estado:
        d = _equipo(estado)
        d["turnos"] = {k: n - 1 for k, n in d["turnos"].items() if n > 1}
        estado["poderes"] = d


def _ayuda(a):
    return {
        "paso": tr("Casillas adicionales por movimiento, {n}."),
        "blindaje": tr("Daño que absorbes por golpe, {n}."),
        "ataque": tr("Daño adicional al atacar, {n}."),
        "evadir": tr("Encuentras una ruta para esquivar el peligro sin atacar."),
        "salud": tr("Recuperas hasta {n} puntos de salud en el mapa orbital."),
    }[a["efecto"]].format(n=a["fuerza"]) + (" " + tr("Turnos de efecto, {n}.").format(n=a["duracion"]) if a["duracion"] else "")


def _titulo():
    return tr("Biónica, psiónica y magia estelar")


def _regla():
    return tr("Una especialidad a la vez. Cambiarla termina los efectos temporales y conserva los implantes y lo aprendido.")


def _descripcion(via):
    return {
        "bionica": tr("Instala implantes con piezas de vehículo. Mejoran tus pasos, tu blindaje y tus ataques sin gastar energía."),
        "psionica": tr("Usa energía para aprender y activar escudos, rutas de evasión y pulsos de ataque."),
        "magia": tr("Usa energía para aprender y lanzar hechizos de curación, movimiento y ataque."),
    }[via]


def acceso_aurora(p, en_menu):
    """Preparar los poderes reales de Aurora desde el inventario, sin consumir turnos del mapa."""
    def destino():
        n = p.j.comunidad.nucleo or {}
        d = (n.get("alianza_alienigena") or {}).get("aurora")
        if p.cfg["hogar_aurora"] and _presente(p, d) and d.get("aterrizaje"):
            return d

    if not E.local(p) or not (estado := destino()):
        return []
    contexto = senderos.permiso(p, "epoca_orbita")

    def vigente():
        return contexto() and destino() is estado

    def entrar():
        if en_menu() and vigente():
            abrir(p, estado, vigente, lambda texto: p.decir(texto, True))

    if not vigente():
        return []
    return [Opcion(tr("Aurora, mundo natal"), entrar, ayuda=_titulo() + ". " + _regla())]


def opciones(p, estado, vigente, actualizar):
    if not _presente(p, estado):
        return []
    return [Opcion(_titulo(), lambda: abrir(p, estado, vigente, actualizar), ayuda=_regla())]


def abrir(p, estado, vigente, actualizar):
    if vigente() and _presente(p, estado):
        p.app.abrir(Equipo(p, estado, vigente, actualizar))


class Equipo(Menu):
    def __init__(self, p, estado, vigente, actualizar):
        self.p, self.e = p, estado
        self.vigente, self.anunciar = vigente, actualizar
        self.cuerpo = C.cuerpo(p)
        super().__init__(p.app, _titulo(), self.filas)

    def valida(self, turno):
        return (self.app.pila and self.app.pila[-1] is self and self.turno is turno
                and self.vigente() and _presente(self.p, self.e) and C.cuerpo(self.p) is self.cuerpo)

    def hecho(self, d, texto, sonido):
        self.e["poderes"] = d
        self.refrescar(False)
        self.p.son(sonido, cat="interfaz")
        self.anunciar(texto + " " + self.resumen())

    def resumen(self):
        return tr("Salud {s}. Energía {e}.").format(s=self.e["salud"], e=self.e["energia"])

    def elegir(self, via, turno):
        if not self.valida(turno) or self.p.truco("poderes_compatibles"):
            return
        anterior = _equipo(self.e)["via"]
        if via == anterior:
            return

        def cambiar():
            if (not self.valida(self.turno) or self.p.truco("poderes_compatibles")
                    or via == "magia" and not self.p.cfg["epoca_magia"]):
                return
            d = _equipo(self.e)
            if d["via"] != anterior:
                return
            d.update(via=via, turnos={})
            self.hecho(d, tr("Especialidad activa, {via}.").format(via=_vias()[via]), "menu_ajuste")

        if not anterior:
            return cambiar()

        def confirmar():
            if (self.app.pila and self.app.pila[-1] is pregunta and self.turno is turno
                    and self.vigente() and _presente(self.p, self.e)):
                self.app.cerrar(pregunta)
                cambiar()

        pregunta = Menu(self.app, tr("¿Cambiar a {via}?").format(via=_vias()[via]) + " " + _regla(), [
            Opcion(tr("No, volver"), lambda: self.app.cerrar(pregunta), ayuda=_regla()),
            Opcion(tr("Sí, cambiar"), confirmar, ayuda=_regla())])
        self.app.abrir(pregunta)

    def usar(self, a, aprender, coste, turno, ensayo=None):
        p = self.p
        if not self.valida(turno) or _ficha(p, a["id"]) != a or self.coste(a, aprender) != coste:
            return
        d = _equipo(self.e)
        if ((not p.truco("poderes_compatibles") and d["via"] != a["via"])
                or _conocido(p, d, a) == (aprender or ensayo is not None)):
            return
        if ensayo is not None:
            if aprender or a["via"] == "bionica" or ensayo != dominio(p, a["id"]):
                return
            a = potencia(a, ensayo)
        if not d["via"]:
            d["via"] = a["via"]
        nombre, k = a["nombre"], a["id"]
        if a["via"] == "bionica":
            if not aprender or not RI.gastar(p, piezas=a["aprendizaje"]):
                return self.app.decir(tr("Te faltan piezas de vehículo para instalar este implante."), True)
            d["aprendidos"].append(k)
            return self.hecho(d, tr("Implante instalado, {nombre}.").format(nombre=nombre), "taller_listo")
        if self.e["energia"] < coste:
            return self.app.decir(tr("Necesitas {n} de energía.").format(n=coste), True)
        if aprender:
            d["aprendidos"].append(k)
            if a["via"] == "psionica":
                aprender_tecnica(self.p, k)
            d["turnos"].pop(k, None)
            texto = tr("Has aprendido {nombre}.").format(nombre=nombre)
            sonido = "menu_ajuste"
        elif a["efecto"] == "salud":
            if self.e["salud"] == 100:
                return self.app.decir(tr("Ya tienes toda la salud."), True)
            self.e["salud"] = min(100, self.e["salud"] + a["fuerza"])
            texto, sonido = nombre + ".", "curar"
        else:
            if k in d["turnos"]:
                return
            d["turnos"][k] = a["duracion"]
            texto = tr("{nombre}. Turnos restantes, {n}.").format(nombre=nombre, n=a["duracion"])
            sonido = "trueno" if a["efecto"] == "ataque" else "teletransporte"
        if ensayo is not None:
            if k in d["turnos"]:
                d.setdefault("ensayos", {})[k] = ensayo
            texto += " " + ensayar(p, k)
        else:
            d.get("ensayos", {}).pop(k, None)
        self.e["energia"] -= coste
        self.hecho(d, texto, sonido)

    def coste(self, a, aprender):
        if a["via"] == "bionica":
            return 0 if RI.piezas(self.p) else a["aprendizaje"]
        if self.p.truco("baterias_infinitas"):
            return 0
        if aprender:
            return a["aprendizaje"]
        return 0 if self.p.truco("concentracion_infinita") else a["coste"]

    def filas(self):
        p, d = self.p, _equipo(self.e)
        turno = self.turno = object()
        combinar = p.truco("poderes_compatibles")
        via = _vias().get(d["via"], tr("Sin especialidad"))
        actual = tr("Especialidades combinadas") + ". " + via if combinar else via
        ayuda = tr("Los implantes que instales y los poderes que aprendas funcionan juntos.") if combinar else _regla()
        yield Opcion(actual + ". " + self.resumen(), ayuda=ayuda)
        yield from grimorio_marli.opcion(p, orbital=True, contexto=lambda: self.vigente() and _presente(p, self.e))
        for grupo, nombre in _vias().items():
            if grupo == "magia" and not p.cfg["epoca_magia"]:
                continue
            if not combinar and d["via"] != grupo:
                yield Opcion(tr("Elegir {via}").format(via=nombre), lambda g=grupo: self.elegir(g, turno),
                             ayuda=_descripcion(grupo) + " " + ayuda)
                continue
            for k, (rama, _) in EFECTOS.items():
                if grupo != rama or not (a := _ficha(p, k)):
                    continue
                aprender = not _conocido(p, d, a)
                n = self.coste(a, aprender)
                if aprender and grupo == "bionica":
                    texto = tr("Instalar {nombre}. Piezas, {n}.").format(nombre=a["nombre"], n=n)
                elif aprender:
                    if k not in d["turnos"]:
                        grado = dominio(p, k)
                        uso = self.coste(a, False)
                        prueba = tr("Probar {nombre}. Dominio, {grado}%. Energía, {n}.").format(
                            nombre=a["nombre"], grado=grado, n=uso)
                        yield Opcion(prueba, lambda a=a, g=grado, n=uso: self.usar(a, False, n, turno, g),
                                     ayuda=_ayuda(potencia(a, grado)))
                    texto = tr("Aprender {nombre}. Energía, {n}.").format(nombre=a["nombre"], n=n)
                elif grupo == "bionica":
                    yield Opcion(tr("Implante activo, {nombre}.").format(nombre=a["nombre"]), ayuda=_ayuda(a))
                    continue
                elif k in d["turnos"]:
                    yield Opcion(tr("{nombre}. Turnos restantes, {n}.").format(nombre=a["nombre"], n=d["turnos"][k]), ayuda=_ayuda(a))
                    continue
                else:
                    texto = tr("Activar {nombre}. Energía, {n}.").format(nombre=a["nombre"], n=n)
                yield Opcion(texto, lambda a=a, aprender=aprender, n=n: self.usar(a, aprender, n, turno), ayuda=_ayuda(a))
