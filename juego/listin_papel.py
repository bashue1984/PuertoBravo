"""Agenda de papel sin batería. La formación pertenece al contacto, no a su nombre."""
from . import contactos_vivos as CV, empresa_temporal, redes_urbanas as R
from .i18n import tr
from .menus import Menu, Opcion


def historica(p):
    return R.disponible(p) and R.era(p) < 1990


def anotar(p, k):
    if historica(p):
        k.update(epoca_listin=R.era(p), aprendizaje_equipo=0)
        R.cuenta(p)["guia_papel"] = True
        return tr("{nombre} figura en tu guía. Puedes enviarle un recado desde la posta.").format(nombre=k["nombre"])


def nivel(k):
    return k.get("aprendizaje_equipo", 3)


def misma(p, k):
    return "epoca_listin" not in k or k["epoca_listin"] == R.era(p) or CV.del_nucleo(p, k) is not None


def medio(p, k):
    if not misma(p, k):
        return tr("No puedes llamar a otra época.")
    n = nivel(k)
    if n == 0:
        return tr("Teléfono fijo y recados") if R.era(p) >= 1890 else tr("Recados en papel")
    if n == 1:
        return tr("Teléfono móvil")
    if n == 2:
        return tr("Mensajes")
    return tr("Móvil, ordenador y otros equipos")


def ficha(p, k):
    m = p.mapas.get(k.get("mapa"))
    return tr("{nombre}. {lugar}. {medio}.").format(
        nombre=k["nombre"], lugar=m.nombre if m else tr("por ahí"), medio=medio(p, k).rstrip("."))


def entrada(p):
    def conseguir():
        R.cuenta(p)["guia_papel"] = True
        menu.refrescar(False)
        p.app.decir(tr("Guía telefónica en papel"), True)

    def filas():
        if not R.cuenta(p).get("guia_papel"):
            return [Opcion(tr("Conseguir una guía telefónica en papel gratis"), conseguir)]
        datos = [ficha(p, k) if k else m["nombre"] + ", " + tr("Núcleo leal") for m, k in CV.agenda(p)]
        return [Opcion(texto) for texto in sorted(datos, key=str.casefold)] or [Opcion(tr("Apuntar sus datos y ser amigos"))]

    def abrir():
        nonlocal menu
        menu = Menu(p.app, tr("Guía telefónica en papel"), filas)
        p.app.abrir(menu)

    menu = None
    return Opcion(tr("Guía telefónica en papel"), abrir, ayuda=tr("Consultar la guía sin batería ni cobertura."))


def tecnologia(p):
    if R.cobertura_propia(p):
        return True
    if R.era(p) != 1929:
        return False
    movil = empresa_temporal.consultar(p).get("planos", {}).get("objeto", {}).get("movil", {})
    return movil.get("origen") == "1929" and empresa_temporal.conocido(p, "objeto", "movil", "1929")


def clase(p, k, comprobar, menu):
    paso = nivel(k)
    leal = CV.del_nucleo(p, k)

    def practicar():
        if not comprobar() or not CV.vigente(p, k) or paso != nivel(k) or not misma(p, k):
            return
        if CV.del_nucleo(p, k) is not leal:
            return
        if leal:
            aprender(leal, k)
            menu().refrescar(False)
            return p.app.decir(leccion(k["nombre"]), True)
        if not tecnologia(p):
            return p.app.decir(tr("Instala una red por satélite con energía o una red autónoma en esta localidad."), True)
        k["aprendizaje_equipo"] = paso + 1
        menu().refrescar(False)
        mensaje = (tr("{nombre} aprende a llamar con un móvil."),
                   tr("{nombre} aprende a consultar y enviar mensajes con un ordenador."),
                   tr("{nombre} ya sabe usar los demás equipos conectados y puede organizar planes."))[paso]
        p.app.decir(mensaje.format(nombre=k["nombre"]), True)

    if leal:
        return Opcion(tr("Enseñar a usar tecnología moderna en una lección"), practicar,
                      ayuda=tr("Practica con tu equipo. Un miembro del núcleo aprende las tres habilidades a la vez."))
    return Opcion(tr("Enseñar a usar tecnología moderna, {n} de 3").format(n=paso), practicar,
                  ayuda=tr("Instala una red por satélite con energía o una red autónoma en esta localidad."))


def aprender(m, k):
    m["domina_equipo"] = True
    if k is not None and "epoca_listin" in k:
        k["aprendizaje_equipo"] = 3


def leccion(nombre):
    return tr("{nombre} aprende contigo a usar el móvil, el ordenador y los demás equipos en una sola lección.").format(nombre=nombre)


def impedimento(p, k, via):
    if "epoca_listin" not in k:
        return ""
    if not misma(p, k):
        return tr("No puedes llamar a otra época.")
    if via == "correo" or via == "cabina" and R.era(p) >= 1890:
        return ""
    if nivel(k) == 0 and CV.del_nucleo(p, k) is None:
        return tr("Llamar desde una cabina o enviar un recado desde la posta.")
    if p.sis.movil.sin_bateria():
        return p.sis.movil.sin_bateria_txt()
    if not p.sis.movil.cobertura():
        return tr("Aquí no hay cobertura.")
    return ""
