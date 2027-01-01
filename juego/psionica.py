"""Las técnicas siguen al viajero. En la calle se usa concentración, nunca turnos orbitales."""
from contextlib import nullcontext

from . import blancos_magia as B, ciclo_vida as C, defensas_psionicas as DP, equipo_especial
from . import espiritu_estado as E, magia, poderes_orbita as PO, seleccion_robo, senderos
from .i18n import tr
from .menus import Menu, Opcion


def _ayuda(a):
    if a["id"] == "pulso":
        return tr("Pulso contra la persona o el vehículo seleccionado con Q, Tab o B. Daño: {n}.").format(n=a["fuerza"])
    texto = (tr("Absorbe hasta {n} de daño por impacto.").format(n=a["fuerza"]) if a["id"] == "pantalla"
             else tr("Esquiva el impacto sin contraatacar."))
    return texto + " " + tr("Impactos: {n}. Protege tu selección o, sin ella, tu vehículo o a ti.").format(n=a["duracion"])


def _activar(p, a):
    k = a["id"]
    ataque = k == "pulso"
    elegido, _ = seleccion_robo.estado(p)
    q = B.objetivo(p, 30., ofensivo=ataque)
    if not ataque and not elegido:
        q = p.j.veh or p.j
    if q is None:
        return False
    if ataque:
        return p.sis.salud_social.puede_combatir() and B.golpear(p, q, a["fuerza"])
    return DP.aplicar(p, q, k, a["fuerza"], a["duracion"])


def opcion(p, *, contexto=None, estudio=False):
    if not E.local(p) or not p.cfg["epoca_orbita"]:
        return []
    permiso = senderos.permiso(p, "epoca_orbita", libre=False, prision_adulta=not estudio)
    sala = getattr(p, "_combate_interior", None)
    app, actor = p.app, p.j

    def vigente():
        return (permiso() and C.adulto(p) and not E.en_espiritu(p) and not p.rendido
                and not equipo_especial.incapacitado(p, p.j)
                and sala is getattr(p, "_combate_interior", None)
                and (sala is None or DP.sala_vigente(p, sala))
                and (contexto is None or contexto()))

    if not vigente():
        return []

    def coste(a, aprender):
        return 0 if p.truco("concentracion_infinita") else a["aprendizaje" if aprender else "coste"]

    def entrada(a, aprender, ensayo=None):
        n = coste(a, aprender)
        k = a["id"]

        def ejecutar():
            if (not en_menu() or fila not in menu.opciones or PO._ficha(p, k) != a
                    or (aprender or ensayo is not None) == (k in PO.tecnicas(p)) or n != coste(a, aprender)
                    or ensayo is not None and ensayo != PO.dominio(p, k)
                    or magia.coste(p, dict(a, coste=n)) is None):
                return
            if aprender:
                PO.aprender_tecnica(p, k)
                texto = tr("Has aprendido {nombre}.").format(nombre=a["nombre"])
            elif estudio and ensayo is not None:
                texto = tr("Practicas {nombre} con una figura de luz.").format(nombre=a["nombre"]) + " " + PO.ensayar(p, k)
            else:
                with sala.contexto() if sala else nullcontext():
                    if not _activar(p, PO.potencia(a, ensayo) if ensayo is not None else a):
                        return p.decir(tr("Elige un objetivo válido o espera a que termine su protección."), True)
                texto = a["nombre"] + "."
                if ensayo is not None:
                    texto += " " + PO.ensayar(p, k)
            actor.foco = max(0., actor.foco - n)
            if en_menu():
                menu.refrescar(False)
                p.son("menu_ajuste" if aprender else "trueno" if k == "pulso" else "teletransporte")
                p.decir(texto, True)

        if estudio and not aprender and ensayo is None:
            return Opcion(a["nombre"], ayuda=tr("Ya la conoces. Actívala en un mapa con objetivos físicos."))
        if ensayo is not None:
            texto = tr("Probar {nombre}. Dominio, {grado}%. Concentración, {n}.")
            pista = tr("Gastas concentración y practicas sin herir a nadie.") if estudio else _ayuda(PO.potencia(a, ensayo))
            fila = Opcion(texto.format(nombre=a["nombre"], grado=ensayo, n=n), ejecutar, ayuda=pista)
            return fila
        etiqueta = (tr("Aprender {nombre}. Concentración, {n}.") if aprender
                    else tr("Activar {nombre}. Concentración, {n}."))
        fila = Opcion(etiqueta.format(nombre=a["nombre"], n=n), ejecutar, ayuda=_ayuda(a))
        return fila

    def en_menu():
        return app.pila[-2:] == [origen, menu] and vigente()

    def filas():
        if not vigente():
            return
        aprendidas = PO.tecnicas(p)
        for k, (via, _) in PO.EFECTOS.items():
            if via == "psionica" and (a := PO._ficha(p, k)):
                if k not in aprendidas:
                    yield entrada(a, False, PO.dominio(p, k))
                yield entrada(a, k not in aprendidas)
        if not estudio:
            yield from PO.acceso_aurora(p, en_menu)

    def abrir():
        nonlocal origen, menu
        if vigente() and app.pila and fila in getattr(app.pila[-1], "opciones", ()):
            origen = app.pila[-1]
            menu = Menu(app, tr("Psiónica"), filas)
            app.abrir(menu)

    origen = menu = None
    fila = Opcion(tr("Psiónica"), abrir, ayuda=tr("Aprende técnicas con concentración. Lo aprendido se conserva entre épocas."))
    return [fila]
