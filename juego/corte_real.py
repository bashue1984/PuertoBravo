"""Salón de la campaña alternativa. Los encuentros solo se guardan en su relato."""
from . import ciclo_vida as C, equipo_especial, espiritu_estado as E, estado_infancia, noches, posesion_estado
from .i18n import tr
from .menus import Menu, Opcion


def _libre(p):
    return (E.local(p) and not E.en_espiritu(p) and not posesion_estado.activa(p)
            and not p.transicion and p.j.salud > 0 and p.modo_adulto() and p.vida_sentimental()
            and noches.activo(p) and not estado_infancia.en_curso(p) and C.adulto(p)
            and not C.cuerpo(p).get("pendiente") and not equipo_especial.incapacitado(p, p.j)
            and p.nivel_deterioro() < 3)


def _personas(rol):
    if rol == "confidente":
        yield "victoria", tr("Reina Victoria de esta historia alternativa"), "m", 32
    yield "mira", tr("Reina Mira de Solana"), "m", 39
    yield "elias", tr("Rey Elías de Nerio"), "h", 36
    yield "nilo", tr("Rey Nilo de los Juncos"), "h", 47


def opciones(p, reino, vigente):
    rol = reino.get("rol")
    if rol not in ("victoria", "confidente") or not _libre(p):
        return []
    titulo = tr("Té en la corte")
    ayuda = tr("Personajes adultos de ficción. Las visitas son voluntarias y no influyen en el gobierno.")
    app, j, cuerpo = p.app, p.j, C.cuerpo(p)
    firma = posesion_estado.firma(p)

    def actual():
        return (app.partida is p and p.j is j and vigente() and reino.get("rol") == rol
                and _libre(p) and C.cuerpo(p) is cuerpo and posesion_estado.firma(p) == firma)

    def abrir():
        if not actual():
            return

        def visitar(persona):
            if actual() and app.pila[-1] is sala:
                _visita(p, reino, rol, persona, lambda: actual() and sala in app.pila)

        lista = [Opcion(tr("{nombre}, {edad} años.").format(nombre=f[1], edad=f[3]),
                        lambda f=f: visitar(f), ayuda=ayuda) for f in _personas(rol)]
        sala = Menu(app, titulo, lista, intro=ayuda)
        app.abrir(sala)

    return [Opcion(titulo, abrir, ayuda=ayuda)]


def _visita(p, reino, rol, persona, vigente):
    ident, nombre, genero, edad = persona
    perfil = dict(edad=edad, genero=genero, disponible=True, le_atraen="hm", interes=ident != "nilo")
    app = p.app

    def estado():
        return reino.get("corte", {}).get(rol, {}).get(ident, "inicio")

    def valida(anterior):
        return (vigente() and app.pila and app.pila[-1] is visita and estado() == anterior
                and edad >= 18 and ident != rol)

    def cambiar(anterior, nuevo):
        if not valida(anterior):
            return
        if nuevo == "cita" and not p._interes_mutuo(perfil):
            nuevo = "amistad"
        reino.setdefault("corte", {}).setdefault(rol, {})[ident] = nuevo
        visita.i = 0
        visita.al_entrar()

    def proponer():
        if not valida("cita") or not p._interes_mutuo(perfil):
            return

        def aceptar():
            if not vigente() or app.pila[-2:] != [visita, pregunta] or not p._interes_mutuo(perfil):
                return
            app.cerrar(pregunta)
            cambiar("cita", "privado")

        ayuda = tr("Puedes declinar la invitación en cualquier momento.")
        opciones = [Opcion(tr("Volver al salón"), lambda: app.cerrar(pregunta), ayuda=ayuda),
                    Opcion(tr("Aceptar la invitación"), aceptar, ayuda=ayuda)]
        pregunta = Menu(app, tr("¿Nos quedamos un rato a solas? Solo si tú también quieres."), opciones)
        app.abrir(pregunta)

    def filas():
        fase = estado()
        if fase == "inicio":
            yield Opcion(tr("Compartir el té"), lambda: cambiar("inicio", "te"), ayuda=tr("Personajes adultos de ficción. Las visitas son voluntarias y no influyen en el gobierno."))
        elif fase == "te":
            texto = tr("Mientras se enfría el té, intercambiáis historias de viajes.")
            yield Opcion(texto, ayuda=texto)
            yield Opcion(tr("Proponer una cita en el jardín"), lambda: cambiar("te", "cita"), ayuda=tr("Solo habrá cita si las dos personas quieren."))
            yield Opcion(tr("Seguir como amigos"), lambda: cambiar("te", "amistad"), ayuda=tr("Personajes adultos de ficción. Las visitas son voluntarias y no influyen en el gobierno."))
        elif fase == "cita":
            texto = tr("Aceptáis una cita en el jardín. Entre los rosales, os quedáis hablando hasta que se encienden las farolas.")
            yield Opcion(texto, ayuda=texto)
            yield Opcion(tr("Seguir como amigos"), lambda: cambiar("cita", "amistad"), ayuda=tr("Puedes declinar la invitación en cualquier momento."))
            if p._interes_mutuo(perfil):
                yield Opcion(tr("Proponer un momento en privado"), proponer, ayuda=tr("Puedes declinar la invitación en cualquier momento."))
        else:
            texto = (tr("Los dos habéis dicho que sí. Se cierra la puerta. Más tarde, volvéis al salón con una sonrisa.") if fase == "privado"
                     else tr("La invitación queda en amistad. Respetas la decisión."))
            yield Opcion(texto, ayuda=texto)

    visita = Menu(app, nombre, filas)
    app.abrir(visita)
