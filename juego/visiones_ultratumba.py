"""Encuentros originales del juego. La biblioteca opcional conserva los archivos del autor."""
from . import karma_vidas as K, pacifismo, testamento, ultratumba as U
from .i18n import tr
from .menus import Menu, Opcion


def _luz(p, v, hacer):
    def rostro(madre):
        v["madre" if madre else "padre"] = True
        if madre:
            return tr("La Diosa Madre vuelve su rostro hacia ti. Sientes su alegría al reconocerte. Te invita a contarle por quién has venido.")
        return tr("Dios Padre se inclina para escucharte. Al recordar tus vidas, te detienes en la primera vez que elegiste no devolver un golpe.")

    def abrazar():
        if not v.get("abrazo"):
            v["abrazo"] = True
            e = U.estado(p)
            e["amparo"] = min(5, e.get("amparo", 0) + 1)
        return tr("Abrazas a Madre y Padre Dios. Ambos rostros se acercan. Sus brazos te rodean y por un momento todas tus vidas se sienten en casa.")

    def contar():
        e = U.consultar(p)
        if e["auxilios"]:
            return tr("Juntos recordáis a los espíritus que ayudaste a cruzar. Hasta ahora han sido {n}.").format(n=e["auxilios"])
        return tr("Les cuentas que quieres acompañar a quien sufre. En el Infierno, la casa de auxilio puede guiarte hasta el primer encuentro.")

    ops = [
        Opcion(tr("Dos rostros luminosos giran uno hacia el otro. Entre ellos, un resplandor dorado llena el cielo.")),
        Opcion(tr("Hablar con la Diosa Madre"), hacer(lambda: rostro(True))),
        Opcion(tr("Hablar con Dios Padre"), hacer(lambda: rostro(False))),
        Opcion(tr("Abrazar a Madre y Padre Dios"), hacer(abrazar))]
    if v.get("madre") and v.get("padre"):
        ops.append(Opcion(tr("Hablar con ambos de tu viaje"), hacer(contar)))
    return ops


def _trono(p, v, hacer):
    def reconocer():
        v["serpiente"] = True
        return tr("La serpiente se enrosca en el trono. La misma voz que te habló desde lo alto te susurra ahora al oído. Es el mismo ser.")

    def soltar():
        v["paz"] = True
        return tr("Te niegas a devolver el daño. Al callarse la voz, oyes a los espíritus que siguen pidiendo ayuda.")

    def tentar():
        a = next((a for a in U.consultar(p)["almas"].values() if a["reino"] == "infierno"
                  and not a["paso"] and not a.get("enemiga")), None)
        if not a:
            return tr("El trono está en silencio. Nadie acepta la orden.")
        a.update(enemiga=True, sellada=False)
        K.registrar(p, acto="agresion")
        return tr("Aceptas la invitación a vengarte. {n} se vuelve hostil. Aún puedes renunciar a la pelea.").format(n=a["nombre"])

    ops = [Opcion(tr("El Poder Soberano Oscuro te ofrece devolver cada agravio que recuerdas.")),
           Opcion(tr("Escuchar a la serpiente"), hacer(reconocer))]
    if v.get("serpiente"):
        ops.append(Opcion(tr("Renunciar a la venganza"), hacer(soltar)))
        if not pacifismo.activo(p):
            ops.append(Opcion(tr("Aceptar la oferta de venganza"), hacer(tentar)))
    return ops


def _cuspide(p, s, v, hacer, valida):
    otro = "infierno" if s.reino == "cielo" else "cielo"

    def puente():
        v["puente"] = True
        return tr("Subes con una compañía invisible por un puente de piedra blanca. La curva se eleva entre las estrellas y una pared oscura ocupa el horizonte.")

    def estrella():
        v["estrella"] = True
        return tr("Una estrella promete darte poder sobre otros. La otra ilumina el camino de regreso para dos. Eliges la segunda y ofreces tu mano.")

    def umbral():
        if v.get("umbral"):
            return ""
        v["umbral"] = True
        e = U.estado(p)
        e["amparo"] = min(5, e.get("amparo", 0) + 1)
        return tr("Pisas el umbral dorado. La puerta se abre y las seis puntas de la estrella forman un escudo de luz a tu alrededor.")

    def cruzar():
        if not valida():
            return
        if U.entrada(p, otro):
            s.cambiar(otro, 8)
        else:
            p.decir(tr("Antes de cruzar, acompaña a un espíritu hasta el Cielo."), True)

    ops = [Opcion(tr("En la cúspide se encuentran las energías de luz y oscuridad. Puedes percibir ambas sin moverte.")),
           Opcion(tr("Recorrer el puente entre las estrellas"), hacer(puente))]
    if v.get("puente"):
        ops.append(Opcion(tr("Distinguir la estrella verdadera de la falsa"), hacer(estrella)))
    if v.get("estrella") and not v.get("umbral"):
        ops.append(Opcion(tr("Pisar el umbral dorado y recibir el escudo de la estrella"), hacer(umbral)))
    ops.append(Opcion(tr("Cruzar la cúspide hacia el Cielo") if otro == "cielo"
                      else tr("Cruzar la cúspide hacia el Infierno"), cruzar))
    return ops


def abrir(s, zona):
    p, reino, pos = s.p, s.reino, s.pos
    e = U.estado(p)
    v = e.setdefault("visiones", {})

    def valida():
        return (s.vigente() and p.app.pila[-1] is menu and s.reino == reino and s.pos == pos
                and e is U.consultar(p))

    def hacer(accion):
        def aplicar():
            if valida():
                frase = accion()
                if frase:
                    menu.refrescar(False)
                    p.son("campanilla", cat="interfaz", vol=.35)
                    p.decir(frase, True)
        return aplicar

    def preguntar():
        # Las dos caras y la serpiente son presencias del lugar, nunca combatientes.
        if reino == "cielo":
            return tr("Ambos rostros responden con una sola voz. «Nada puede herirnos, ni en la luz ni en la oscuridad. El fuego puede doler, pero se apaga para ti en cuanto quedas libre».")
        return tr("La serpiente habla desde el trono. «Ninguna fuerza puede destruirme. Hasta el hielo y el fuego tienen un fin para ti. Cuando se rompa el último lazo, yo mismo te sacaré de aquí».")

    def yermos():
        if valida() and U.entrada(p, "infierno"):
            s.cambiar("infierno", 9)

    def rezar():
        if not v.get("oracion"):
            v["oracion"] = True
            e["amparo"] = min(5, e.get("amparo", 0) + 1)
        return tr("Rezas las oraciones de la Estrella por los vivos y por los espíritus que aún sufren.")

    def lista():
        if zona == "cuspide":
            ops = _cuspide(p, s, v, hacer, valida)
        elif reino == "cielo":
            ops = _luz(p, v, hacer)
        else:
            ops = _trono(p, v, hacer)
        if zona == "testamento":
            ops.extend([Opcion(tr("Preguntar por el propósito del Fuego de la Creación"), hacer(preguntar)),
                        Opcion(tr("Pedir que te lleven al borde de los Yermos helados"), yermos,
                               ayuda=tr("Llegarás al borde del hielo en el Infierno. Allí podrás decidir si entras."))])
        ops.extend([Opcion(tr("Rezar las oraciones de la Estrella"), hacer(rezar)),
                    Opcion(testamento.titulo(p), lambda: valida() and testamento.menu_testamento(p),
                           ayuda=tr("Consulta la biblioteca local opcional. Estos encuentros son escenas originales del juego."))])
        return ops
    menu = Menu(s.app, s.nombre(8 if zona == "cuspide" else 7), lista, espiritu=True)
    s.app.abrir(menu)
