"""Asistencia elegida y expedientes de las facciones ficticias del puerto."""
from . import archivo_epocas, choques_cabildo, estres_personas as EP, pacifismo, reloj_epocas as RE, senderos
from .i18n import tr
from .menus import Menu, Opcion


def _datos(p, anio):
    return p.sis.bienestar.estado().setdefault("refugios", {}).setdefault(str(anio), {})


def _ficha(p, anio):
    inicio = 1914 if anio <= 1918 else 1939 if anio >= 1939 else 1929
    return next((d for d in senderos.reglas(p).get("cuidados", ()) if isinstance(d, dict) and d.get("anio") == inicio
                 and all(isinstance(d.get(k), str) and d[k] for k in ("acto", "culto", "visita", "sala", "paciente", "testigo"))), None)


def _incidente(clave, nivel):
    textos = {
        "sala": (tr("La brigada psiquiátrica impide el alta sin citar un motivo clínico."),
                 tr("La brigada suspende las visitas y retira las cartas."),
                 tr("La brigada ordena el aislamiento. Una enfermera esconde el registro de visitas.")),
        "celda": (tr("La ronda inquisitorial retiene a un testigo bajo el templo."),
                  tr("La ronda exige una profesión de fe para abrir la celda."),
                  tr("La ronda prepara el traslado de quien se negó a firmar.")),
        "escuela": (tr("El cartel dice «Reeducación». Es un campo de adoctrinamiento."),
                    tr("Los vigilantes imponen consignas y confiscan los cuadernos."),
                    tr("La dirección exige denunciar a los compañeros para poder salir.")),
        "campo": (tr("Personas recluidas sin juicio esperan noticias de sus familias."),
                  tr("La administración separa a las familias para asignar trabajos forzados."),
                  tr("Los guardias preparan otro transporte. Una prisionera recuerda los nombres que faltan.")),
    }
    return textos[clave][nivel]


def presionar(d, clave):
    k = clave + "_presion"
    if not d.get(clave + "_alta") and d.get(k, 0) < 2:
        d[k] = d.get(k, 0) + 1
        return _incidente(clave, d[k])
    return ""


def ronda(p, caso, hora, noticia):
    """Un relevo por hora en la ciudad activa. Cambiar de pantalla no genera un turno."""
    if (not caso.get("activa") or caso.get("tregua") or not p.cfg["epoca_refugios"]
            or p.cfg["politica_municipal"] != "efectos" or RE.epoca(p) != "1929"
            or not choques_cabildo.activo(p) or pacifismo.activo(p) or p.transicion):
        return
    for clave, tipo in (("celda", "inquisicion"), ("sala", "psiquiatria")):
        r = caso.get("rondas", {}).get(tipo)
        if not r or r["final"] or r.get("relevo") == [p.dia, hora]:
            continue
        r["relevo"] = [p.dia, hora]
        mensaje = presionar(_datos(p, 1929), clave)
        if mensaje:
            noticia(p, caso, mensaje)


def servicio(p, anio):
    """En el diario solo avanza el año en el que se ha cumplido el turno."""
    if p.cfg["epoca_refugios"] and not pacifismo.activo(p):
        d = _datos(p, anio)
        for clave in (("celda", "sala", "escuela", "campo") if anio >= 1939 else ("celda", "sala")):
            presionar(d, clave)


def _alivio(p):
    EP.aliviar_actividad(p, EP.preparar_alivio(p))
    p.cambiar_animo(2)
    p.son("estres_alivio", cat="interfaz", vol=.5)


def _ayuda(p, d, vigente, f, clave):
    def elegir(decision):
        if not vigente() or p.app.pila[-1] is not visita or clave in d:
            return
        d[clave] = decision
        _alivio(p)
        p.app.cerrar(visita)
        p.decir(tr("Gracias por respetar mi decisión. Ahora puedo contar lo que pasó."), True)

    opciones = ([(tr("Rezar con quienes lo piden"), "rezar"), (tr("Acompañar en silencio"), "silencio")]
                if clave == "culto" else [(tr("Escuchar en privado"), "escuchar"), (tr("Preparar un lugar para descansar"), "descanso")])
    filas = [Opcion(t, None if clave in d else lambda k=k: elegir(k), ayuda=tr(f[clave]))
             for t, k in opciones if clave not in d or d[clave] == k]
    visita = Menu(p.app, tr(f[clave]), filas)
    p.app.abrir(visita)


def _lugares(f):
    lugares = [("sala", tr("Sala cerrada del sanatorio"), f["paciente"]),
               ("celda", tr("Celda bajo el templo"), f["testigo"])]
    if f["anio"] == 1939:
        lugares.extend([("escuela", tr("Campo de adoctrinamiento"), "Mara"),
                        ("campo", tr("Campo de concentración"), "Lea")])
    return lugares


class Pasajes(senderos.Senda):
    def __init__(self, p, f, d, anio, vigente):
        self.d, self.anio, self.lugares = d, anio, _lugares(f)
        plano = ["1..#..2", ".#...#.", "...0...", ".##.##.", "3.....4"] if len(self.lugares) == 4 else [
            "1..#..2", ".#...#.", "...0..."]
        ruta = ("refugio", tr("Pasadizos y refugios"), tr("Escenario de ficción. Las facciones actúan contra la voluntad de los residentes."),
                plano, [(nombre, persona) for _, nombre, persona in self.lugares])
        super().__init__(p, ruta, vigente)

    def visitar(self):
        n = self.parada()
        if not n:
            return
        clave, nombre, persona = self.lugares[n - 1]
        d, p = self.d, self.p
        alta, voz, copia, presion = (clave + sufijo for sufijo in ("_alta", "_voz", "_copia", "_presion"))

        def hacer(accion, estado):
            if not self.vigente() or self.app.pila[-2:] != [self, m] or d.get(alta) or estado != sello():
                return
            if accion == "voz":
                d[voz] = True
            elif accion == "copia" and d.get(voz):
                d[copia] = True
            elif accion == "esperar":
                presionar(d, clave)
            elif accion == "salir" and d.get(voz):
                d[alta] = True
                if self.anio == 1929:
                    tipo = "inquisicion" if clave == "celda" else "psiquiatria"
                    p.sis.cabildos.amparar(tipo, d.get(copia, False))
                _alivio(p)
            m.i = 0
            m.al_entrar()

        def sello():
            return d.get(presion, 0), d.get(voz), d.get(copia), d.get(alta)

        def filas():
            s = sello()
            if d.get(alta):
                t = tr("{nombre} está a salvo con su familia.").format(nombre=persona)
                yield Opcion(t, ayuda=t)
                if d.get(copia):
                    yield Opcion(tr("Testimonio conservado"), ayuda=_incidente(clave, s[0]))
                return
            if not d.get(voz):
                yield Opcion(tr("Escuchar a {nombre}").format(nombre=persona), lambda: hacer("voz", s), ayuda=_incidente(clave, s[0]))
            else:
                if not d.get(copia):
                    yield Opcion(tr("Guardar una copia del testimonio"), lambda: hacer("copia", s),
                                 ayuda=tr("Con permiso de la persona. En 1929 sirve para impugnar una orden en el presente."))
                texto = tr("Las familias y el personal del refugio esperan al otro lado del pasadizo.")
                yield Opcion(tr("Acompañar a {nombre} al refugio").format(nombre=persona), lambda: hacer("salir", s), ayuda=texto)
            if s[0] < 2:
                yield Opcion(tr("Esperar al siguiente relevo"), lambda: hacer("esperar", s),
                             ayuda=tr("Aumentará la presión sobre la persona retenida. Todavía podrás ayudarla."))

        def titulo():
            if d.get(alta):
                return nombre
            texto = nombre + ". " + _incidente(clave, d.get(presion, 0))
            if d.get(voz):
                texto += " " + tr("Quiero salir. Puedes guardar mi relato, sin dar mi nombre.")
            if d.get(copia):
                texto += " " + tr("Testimonio conservado")
            return texto

        m = Menu(self.app, titulo, filas)
        self.app.abrir(m)


def opciones(p, anio=1929, permiso=None):
    libre = senderos.permiso(p, "epoca_refugios", libre=False)
    if not libre() or RE.epoca(p) != "1929":
        return []
    ficha = _ficha(p, anio)
    if not ficha:
        return []

    def vigente():
        return libre() and RE.epoca(p) == "1929" and (permiso is None or permiso())

    def abrir():
        if not vigente():
            return
        d = _datos(p, anio)

        def entrar(clave):
            if not vigente() or p.app.pila[-1] is not m:
                return
            if clave == "mapa":
                p.app.abrir(Pasajes(p, ficha, d, anio, lambda: vigente() and m in p.app.pila))
            else:
                _ayuda(p, d, vigente, ficha, clave)

        filas = [Opcion(tr(ficha["acto"]), lambda: entrar("culto"), ayuda=tr(ficha["culto"])),
                 Opcion(tr(ficha["visita"]), lambda: entrar("sala"), ayuda=tr(ficha["sala"])),
                 Opcion(tr("Recorrer los pasadizos"), lambda: entrar("mapa"), ayuda=senderos.ayuda())]
        filas.extend(archivo_epocas.opciones(p))
        m = Menu(p.app, str(anio) + ". " + tr("Cuidados y refugios"), filas)
        p.app.abrir(m)

    return [Opcion(tr("Cuidados y refugios"), abrir,
                   ayuda=tr("Acompañamiento voluntario, testimonios y rescate de personas retenidas. Las patrullas son ficticias."))]
