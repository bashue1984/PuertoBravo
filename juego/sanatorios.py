"""Sanatorios locales, atención voluntaria y revisión de las retenciones por el cabildo."""
import math

from . import cabildos, ciclo_vida as C, epocas, espiritu_estado as E, estres_personas as EP
from . import posesion_estado, refugios_epocas, sanatorios_datos as SD
from .i18n import tr
from .menus import Menu, Opcion
from .sanatorios_datos import es_centro


def rutas(p, abrir_si):
    """El móvil ofrece la sede de la ciudad, o la más próxima de su época."""
    if not E.local(p):
        return []
    for mapa in dict.fromkeys((p.mundo.id, "puerto_bravo", "new_calder")):
        if mapa not in SD.CENTROS:
            continue
        l = p.lugares.get(SD.CENTROS[mapa][0])
        if l is None or not es_centro(l) or not epocas.de_aqui(p, l):
            continue

        def marcar(p):
            if p.lugares.get(l.id) is l and epocas.de_aqui(p, l):
                p.gps_a_lugar(l, elegido=True)

        return [Opcion(tr("Marcar {nombre} en el GPS").format(nombre=l.nombre), abrir_si(marcar),
                       ayuda=tr("{ciudad}. Pulsa Intro en la puerta para pedir terapia, visitar la sala o ayudar a una persona retenida.").format(
                           ciudad=p.mapas[l.mapa].nombre))]
    return []


def ayuda():
    return tr("Flechas para caminar. L indica distancia y rumbo. Pulsa Intro junto a recepción, la sala de pacientes, la consulta de terapia o la puerta de salida.")


def _permiso(p, l, escena=None, punto=None):
    j, cuerpo = p.j, C.cuerpo(p)

    def vigente():
        if (not E.local(p) or not E.puede_actuar(p) or p.j is not j or j.salud <= 0 or p.transicion
                or posesion_estado.activa(p) or C.cuerpo(p) is not cuerpo or cuerpo.get("muerto") or cuerpo.get("pendiente")
                or p.lugares.get(l.id) is not l or not epocas.de_aqui(p, l) or not es_centro(l)):
            return False
        sistema = p.sis.interiores_fisicos
        if escena is None:
            return getattr(p, "_combate_interior", None) is None and sistema.permite_entrada(l)
        if not sistema.vigente(escena) or not sistema.abierto(l):
            return False
        x, y, _ = sistema.pose(escena)
        return math.hypot(x - punto["x"], y - punto["y"]) <= escena.plano.datos["radio_interaccion"]
    return vigente


def _fase(p, l):
    return p.j.comunidad.bienestar.get("sanatorios", {}).get(l.id, 0)


def _apoyo(p):
    d = cabildos.consultar(p)
    return p.cfg["politica_municipal"] == "efectos" and d.get("activa") and d["caso"] == 0 and not d["ayuda"]


def _ayudar(p):
    return cabildos.resolver(p, cabildos.ficha(p), "ayuda") if _apoyo(p) else ""


def _testimonio(l):
    if l.mapa == "new_calder":
        return tr("Nora te pide que llames a su hermano. La ingresaron por sus creencias y nadie le ha explicado cómo recurrir la orden.")
    if l.mapa == "puerto_bravo_1929":
        return tr("Elías quiere volver a su casa. Le han denegado el alta por negarse a firmar una declaración de fe.")
    return tr("Clara quiere irse, pero el refugio solo acepta a miembros de un partido. Te pide que hables con la trabajadora social.")


def _sala(p, l, permiso):
    def vigente():
        return permiso() and p.app.pila and p.app.pila[-1] is m

    def avanzar(fase):
        if not vigente() or _fase(p, l) != fase:
            return
        recibo = EP.preparar_alivio(p)
        if fase == 0:
            texto = _testimonio(l)
        elif fase == 1:
            texto = (tr("Una jueza anula la orden de ingreso. La familia espera en la puerta y la persona a tu cargo pide que la acompañes.")
                     if l.mapa != "puerto_bravo" else tr("El refugio acepta a Clara sin exigirle un carné. Ella quiere que la acompañes."))
        else:
            texto = (tr("Acompañas a la persona hasta su familia. Podrá volver a consulta por voluntad propia.")
                     if l.mapa != "puerto_bravo" else tr("Acompañas a Clara al refugio. Tiene cama y una cita de seguimiento."))
        p.sis.bienestar.estado().setdefault("sanatorios", {})[l.id] = fase + 1
        if fase == 2:
            texto = (texto + " " + _ayudar(p)).strip()
            EP.aliviar_actividad(p, recibo)
            p.cambiar_animo(3)
            p.son("estres_alivio", cat="interfaz", vol=.6)
        m.refrescar(False)
        p.decir(texto, True)

    def apoyar(sello):
        if vigente() and _fase(p, l) == 3 and sello == cabildos.ficha(p):
            texto = _ayudar(p)
            m.refrescar(False)
            if texto:
                p.decir(texto, True)

    def opciones():
        fase = _fase(p, l)
        if fase == 0:
            return [Opcion(tr("Hablar con la persona ingresada"), lambda: avanzar(0),
                           ayuda=tr("Escucha en privado qué necesita y a quién quiere avisar."))]
        if fase == 1:
            return [Opcion(tr("Solicitar una revisión independiente"), lambda: avanzar(1), ayuda=_testimonio(l))]
        if fase == 2:
            return [Opcion(tr("Acompañar a la persona a un lugar seguro"), lambda: avanzar(2),
                           ayuda=tr("La persona ha pedido salir. Acompañarla cuenta como ayuda a las familias en la petición local sobre el sanatorio o el refugio."))]
        filas = [Opcion(tr("Alta voluntaria completada. La persona está a salvo."),
                        ayuda=tr("La consulta de terapia sigue disponible. Puedes ayudar a otras familias en la asamblea."))]
        if _apoyo(p):
            sello = cabildos.ficha(p)
            filas.append(Opcion(tr("Acompañar a las familias de la asamblea"), lambda: apoyar(sello),
                                ayuda=tr("Atiende a las familias de la petición actual sin tomar partido.")))
        return filas

    m = Menu(p.app, tr("Cuidados y derechos de los pacientes"), opciones)
    p.app.abrir(m)


def recepcion(p, l, abrir, permiso=None):
    permiso = permiso or _permiso(p, l)

    def acceder(f):
        def hacer():
            if permiso() and p.app.pila and p.app.pila[-1] is m:
                f()
        return hacer

    filas = [Opcion(tr("Cuidados y derechos de los pacientes"), acceder(lambda: _sala(p, l, permiso)),
                    ayuda=tr("Visita la sala, escucha una petición de ayuda y solicita una revisión independiente."))]
    if p.cfg["politica_municipal"] != "no":
        filas.append(Opcion(tr("Asamblea y crónica local"), acceder(lambda: cabildos.menu(p)),
                            ayuda=tr("Consulta las peticiones de esta localidad. La primera trata del sanatorio en 1929 y del refugio en el presente.")))
    filas.extend(refugios_epocas.opciones(p, permiso=permiso))
    m = abrir(p, l, filas, intro=l.desc)


def usar(sistema, escena, punto):
    p, l = sistema.p, escena.l
    permiso = _permiso(p, l, escena, punto)
    if not permiso():
        p.decir(tr(punto["nombre"]), True)
        return True
    if punto["id"] == "sala":
        _sala(p, l, permiso)
    elif punto["id"] == "consulta":
        filas = []
        m = Menu(p.app, tr("Consulta de terapia"), filas)
        opcion = p.sis.terapia.opcion_lugar(l, m, presente=permiso)
        if opcion:
            filas.append(opcion)
        p.app.abrir(m)
    else:
        recepcion(p, l, _abrir, permiso)
    return True


def _abrir(p, l, opciones, intro):
    m = Menu(p.app, l.nombre, opciones, intro=intro)
    p.app.abrir(m)
    return m
