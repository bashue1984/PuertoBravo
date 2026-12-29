"""Denuncias de malos tratos. Cada caso se resuelve una sola vez en su propio recinto."""
from . import ciclo_vida as C, espiritu_estado as E, identidad_prision as IP, nucleo_estado as NE
from . import pacifismo, posesion_estado, proteccion_jugador as PJ
from .i18n import tr
from .menus import Menu, Opcion


def ingreso(p, d):
    """Un intento por ingreso. El interrogador de turno es ajeno al módulo y al núcleo."""
    if (not p.cfg["maltrato_prision"] or not E.local(p) or not C.adulto(p) or not PJ.vigente(p)
            or p.j.salud <= 0 or E.en_espiritu(p) or posesion_estado.activa(p) or d.get("interrogatorio")):
        return ""
    rebote = not p.trucos_motivo() or PJ.sin_dano(p)
    if rebote and not p.trucos_motivo():
        p.trucos_usar()
    d["interrogatorio"] = {"apartado": True, "herido": rebote and not pacifismo.activo(p)}
    if rebote and not pacifismo.activo(p):
        return tr("Intentan torturarte. El daño se vuelve contra el interrogador, que queda herido y apartado del servicio. Estás a salvo.")
    if rebote or pacifismo.activo(p):
        return tr("La inspección frena el abuso y aparta al interrogador. Nadie resulta herido.")
    if not p.truco("concentracion_infinita"):
        p.j.foco = max(0, p.j.foco - 10)
    return tr("Sufres malos tratos y pierdes concentración. La inspección aparta al interrogador.")


def del_nucleo(p, f):
    ident = f.get("interno")
    if ident is not None:
        return IP.del_nucleo(p, ident) or NE.miembro(p, IP.clave(ident))
    return NE.miembro(p, "prision_epoca:" + str(f.get("id")))


def opciones(p, f, d, vigente):
    if not p.cfg["maltrato_prision"] or not E.local(p) or not C.adulto(p):
        return []
    j, cuerpo, app = p.j, C.cuerpo(p), p.app
    nombre, interno = f["presa"], f.get("interno")
    texto = tr("Un interrogador amenaza con torturar a {nombre}. Puedes pedir protección.").format(nombre=nombre)

    def valido():
        return (app.partida is p and p.j is j and C.cuerpo(p) is cuerpo and p.cfg["maltrato_prision"]
                and E.local(p) and C.adulto(p) and j.salud > 0 and vigente()
                and (interno is None or IP.disponible(p, interno)))

    def resultado():
        if d.get("agresor_muerto"):
            return tr("El agresor muere al intentar atacar a {nombre}. Tu núcleo leal permanece ileso.").format(nombre=nombre)
        return tr("{nombre} está a salvo y recibe atención médica.").format(nombre=nombre)

    def proteger():
        # La lealtad puede cambiar incluso después de abrir la pantalla.
        if d.get("amparo"):
            return True
        if not del_nucleo(p, f):
            return False
        d.update(amparo=True, agresor_muerto=True)
        p.son("trueno", vol=.35)
        return True

    def abrir():
        if not valido() or not app.pila or entrada not in getattr(app.pila[-1], "opciones", ()):
            return
        if proteger():
            return app.decir(resultado(), True)
        padre = app.pila[-1]

        def intervenir():
            if not valido() or d.get("amparo") or app.pila[-2:] != [padre, menu]:
                return
            app.cerrar(menu)
            if proteger():
                return app.decir(resultado(), True)
            d["amparo"] = True
            if interno is not None:
                p.jus_sumar_confianza(interno, 10)
                p.jus_conducta(5)
            else:
                d["pista"] = True
            p.son("curar", cat="interfaz")
            app.decir(tr("La inspección detiene el interrogatorio. {nombre} pasa a la enfermería bajo protección.").format(nombre=nombre), True)

        menu = Menu(app, tr("Denuncia de malos tratos"), [
            Opcion(tr("Avisar a la inspección y pedir atención médica"), intervenir, ayuda=texto)
        ], intro=texto)
        app.abrir(menu)

    entrada = Opcion(tr("Protección de {nombre}").format(nombre=nombre), abrir,
                     ayuda=resultado() if d.get("amparo") else texto)
    return [entrada]


def monteferro(p, preso, vigente):
    if not p.cfg["maltrato_prision"] or not E.local(p):
        return []
    filas = []
    for x in p.jus_presos_modulo():
        f = {"presa": x["nombre"], "interno": x["id"]}
        d = preso.setdefault("amparos", {}).setdefault(x["id"], {})
        filas.extend(opciones(p, f, d, vigente))
    if not filas:
        return []

    def abrir():
        if vigente() and p.app.pila and entrada in getattr(p.app.pila[-1], "opciones", ()):
            p.app.abrir(Menu(p.app, tr("Protección de los presos"), filas))

    entrada = Opcion(tr("Protección de los presos"), abrir,
                     ayuda=tr("Escucha el testimonio de un preso e intervén para protegerlo."))
    return [entrada]
