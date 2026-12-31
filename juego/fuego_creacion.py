"""Paso voluntario por los yermos. El hielo solo toca la fuerza de un espíritu."""
from . import karma_vidas as K, mapas_ultratumba as mapas, ultratumba as U
from .i18n import tr
from .menus import Dialogo, Menu, Opcion


def _prueba(alma, protegida):
    # La fuerza no llega a cero. El viaje no es un duelo ni una baja.
    inicio = max(1, min(100, alma.get("fuerza", 100)))
    hielo = inicio if protegida else max(1, inicio - 25)
    fuego = hielo if protegida else max(1, hielo - 50)
    alma["creacion"] = {"inicio": inicio, "hielo": hielo, "fuego": fuego, "protegida": protegida}
    alma["fuerza"] = 100


def atravesar(p, clave=None):
    """Una sola transición. Saltar o repetir el relato no altera sus efectos."""
    e = U.consultar(p)
    if not U.puede(p) or not e.get("abierto"):
        return False
    if clave is None:
        a = e.setdefault("visitante", {})
        _prueba(a, p.cfg["invulnerable"] or p.truco("invencible"))
        a["creacion"]["deuda"] = K.saldar(p)
        e.pop("influencia", None)
        mente = p.mv()
        mente["estres"] = 0.
        for efecto in ("temblor", "insomnio"):
            mente["secuelas"].pop(efecto, None)
        return True
    a = e["almas"].get(clave)
    if not a or a["reino"] != "infierno":
        return False
    # Solo el acompañamiento de alguien a quien ya escuchaste cuenta como rescate.
    if a["paso"] == 1 and not U.auxilio(p, clave, "guiar"):
        return False
    _prueba(a, False)
    a.update(paso=2, reino="cielo", reformada=True, sellada=True, enemiga=False, rebelde=False)
    return True


def _relato(a, propio):
    r = a["creacion"]
    nombre = a.get("nombre")
    frases = [
        tr("Das un paso. El frío te cierra los labios. Luego se hiela el último pensamiento. Bajo el hielo, una chispa de luz te reconoce.")
        if propio else tr("{n} entra en los yermos por voluntad propia. El hielo lo cubre todo. En los ojos inmóviles aún brilla una chispa.").format(n=nombre),
        tr("La chispa da una vuelta, y otra. El hielo se abre desde dentro. En el Fuego de la Creación, Madre y Padre Dios permiten que cada daño se sienta desde el otro lado."),
        tr("La invulnerabilidad te protege del hielo y del fuego. Puedes sentir el peso de tus actos sin perder fuerza.")
        if r["protegida"] else tr("Fuerza espiritual tras el hielo, {h}. Tras el fuego, {f}.").format(h=r["hielo"], f=r["fuego"]),
        tr("Ceden las ataduras del sufrimiento mental, emocional y espiritual. La deuda queda saldada. La luz devuelve toda la fuerza."),
    ]
    if propio:
        frases.append(tr("El Poder Soberano Oscuro se despide. «Ya no me debes nada. ¡Fuera de aquí!» De una patada te lanza tan alto que entras por la puerta trasera del Cielo."))
    else:
        frases.append(tr("«¡Fuera de aquí!» El Poder Soberano Oscuro le da tal patada a {n} que la puerta trasera del Cielo se abre de par en par. Tú sigues junto al hielo.").format(n=nombre))
    return [(tr("Narrador"), frase) for frase in frases]


def abrir(s):
    p, reino, e = s.p, s.reino, U.consultar(s.p)

    def valida():
        return (s.vigente() and s.app.pila[-1] is menu and s.pos == s.puntos[9]
                and s.reino == reino and U.consultar(p) is e)

    def pasar(clave=None):
        if not valida() or reino != "infierno" or not atravesar(p, clave):
            return
        if clave is None:
            if not s.cambiar("cielo", 9):
                return
            a = e["visitante"]
        else:
            a = e["almas"][clave]
            s.app.cerrar(menu)
        s.app.abrir(Dialogo(s.app, _relato(a, clave is None), escena=True))

    def recordar():
        if valida():
            s.app.abrir(Dialogo(s.app, _relato(e["visitante"], True), escena=True))

    def buscar(clave):
        if not valida():
            return
        a = e["almas"].get(clave)
        if a and a["reino"] == "cielo":
            s.destino, s.guia = mapas.ZONAS.index(a["zona"]), True
            s.app.cerrar(menu)

    def opciones():
        if reino == "infierno":
            yield Opcion(tr("Al borde de los yermos puedes volver atrás. Una vez que te congeles, el fuego te llevará hasta la luz."))
            yield Opcion(tr("Entrar en los Yermos helados"), pasar,
                         ayuda=tr("Atravesarás el Fuego de la Creación y llegarás al Cielo en tu forma actual. Tu cuerpo no sufrirá daño."))
            for k, a in e["almas"].items():
                if a["reino"] == "infierno":
                    texto = (tr("Acompañar a {n} hasta el hielo") if a["paso"] else
                             tr("Presenciar la entrada voluntaria de {n} en los yermos"))
                    yield Opcion(texto.format(n=a["nombre"]), lambda k=k: pasar(k),
                                 ayuda=tr("El espíritu cruzará al Cielo. Tú te quedarás en el Infierno."))
        else:
            yield Opcion(tr("Por esta puerta solo se entra. Una corriente de aire tibio trae el olor de la hierba."))
            if e.get("visitante", {}).get("creacion"):
                yield Opcion(tr("Recordar el paso por el Fuego de la Creación"), recordar)
            for k, a in e["almas"].items():
                if a["reino"] == "cielo" and a.get("creacion"):
                    yield Opcion(tr("Seguir las huellas de {n} hasta {lugar}").format(
                        n=a["nombre"], lugar=s.nombres[mapas.ZONAS.index(a["zona"])]), lambda k=k: buscar(k))
        yield Opcion(tr("Volver"), lambda: valida() and s.app.cerrar(menu))

    menu = Menu(s.app, s.nombre(9), opciones, espiritu=True)
    s.app.abrir(menu)
