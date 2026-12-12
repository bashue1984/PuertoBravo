"""Los menús del contrato prematrimonial (en la ficha de tu pareja, mientras estáis prometidos o casados) y la escena del
juicio del divorcio contencioso, en los juzgados (1.8.6, foro 1112). La lógica, en contrato_boda.py."""
from .i18n import tr
import random

from . import contrato_boda as CB, divorcio, menus_mejoras
from .menus import Menu, Opcion
from .menus_iglesia import Ceremonia


def _accion(p, fn, refrescar, menu_ref=None):
    """Hace algo del contrato y lo dice: (resultado, texto); un resultado False o vacío con texto es un «no se puede»."""
    def f():
        ok, texto = fn()
        if menu_ref and menu_ref[0] is not None and menu_ref[0] in p.app.pila:
            p.app.cerrar(menu_ref[0])
        if ok in (False, "") and texto:
            p.app.son("error")
        if texto:
            p.app.decir(texto, True)
        refrescar()
    return f


def opciones_prometidos(p, pers, refrescar):
    """En la ficha de tu pareja prometida: el contrato que pide, el «sin contrato no hay boda» o proponer uno tú."""
    pid = pers["id"]
    c = CB.contrato(p, pid)
    if not c:
        return []
    fase = c.get("fase")
    nombre = pers["nombre"]
    if fase == "propuesto":
        quien = tr("su familia lo pide") if c.get("quien") == "familia" else tr("lo pide {n}").format(n=nombre)
        return [Opcion(lambda: tr("Contrato prematrimonial, {quien}: {t}").format(quien=quien, t=CB.terminos_txt(CB.contrato(p, pid) or c)),
                       lambda: menu_propuesto(p, pers, refrescar), callado=True,
                       ayuda=tr("Antes de la boda hay que decidirlo. Intro abre lo que puedes hacer: firmarlo tal cual, negociarlo, que lo revise un abogado o negarte. "
                                "Si te niegas, al azar: a veces acepta casarse sin contrato, a veces no hay boda sin él, y a veces rompe el compromiso."))]
    if fase == "bloqueo":
        return [Opcion(tr("Contrato prematrimonial: sin firmarlo, {n} no se casa").format(n=nombre), lambda: menu_bloqueo(p, pers, refrescar), callado=True,
                       ayuda=tr("Puedes firmarlo tal como está, o intentar una vez al día que acepte casarse sin él. También puedes romper la relación.") + " " + CB.terminos_txt(c) + ".")]
    if fase == "firmado":
        return [Opcion(tr("Contrato prematrimonial firmado: {t}").format(t=CB.terminos_txt(c)),
                       ayuda=tr("Si un día os divorciáis, el reparto saldrá según lo firmado. En un divorcio contencioso, tu pareja puede impugnarlo, y se decidirá en un juicio."))]
    if fase == "ofendido":
        return [Opcion(CB.motivo_boda(p, pid), ayuda=tr("Le propusiste un contrato y se lo tomó mal. Pasados esos días podréis casaros, o volver a proponérselo."))]
    return [Opcion(tr("Proponerle un contrato prematrimonial"), lambda: menu_proponer(p, pers, refrescar), callado=True,
                   ayuda=tr("Eliges el régimen económico y se lo propones, sin cantidades ni pensión. Al azar y según lo unidos que estéis: "
                            "lo acepta y lo firmáis ante notario, te pide el suyo a cambio, o se lo toma mal y no quiere oír hablar de boda unos días."))]


def opcion_casados(p, pers):
    """En la ficha de tu pareja casada: el contrato que firmasteis, si lo hay."""
    r = p.j.relaciones.get(pers["id"]) or {}
    if not CB.firmado(r) or not CB.contrato_activo(p):
        return []
    return [Opcion(tr("Contrato prematrimonial: {t}").format(t=CB.terminos_txt(r["contrato"])),
                   ayuda=tr("Lo que firmasteis antes de la boda. Si os divorciáis, el reparto sale según esto; en un divorcio contencioso, tu pareja puede impugnarlo y habrá juicio."))]


def menu_propuesto(p, pers, refrescar):
    pid = pers["id"]
    ref = [None]
    c = CB.contrato(p, pid, hablar=False)
    quedan = max(0, CB.AJ.entero("negociar_intentos") - int(c.get("intentos", 0)))
    ops = [Opcion(tr("Firmarlo tal como está, ante notario: {euros} euros").format(euros=divorcio.AJ.entero("capitulaciones_coste")),
                  _accion(p, lambda: CB.firmar(p, pid), refrescar, ref), callado=True,
                  ayuda=tr("Queda firmado y ya os podéis casar. Tu pareja lo agradece.")),
           Opcion(tr("Negociarlo: te quedan {n} intentos").format(n=quedan) if quedan else tr("Negociarlo: ya no quiere negociar más"),
                  _accion(p, lambda: CB.negociar(p, pid), refrescar, ref), callado=True,
                  ayuda=tr("Pides que quite lo que peor te viene: primero la cláusula de la infidelidad, luego la cantidad, la pensión y el régimen. "
                           "Sale mejor cuanto más unidos estéis y si un abogado lo ha revisado. Si sale mal, a veces se enfada y ya no hay boda sin firmarlo tal cual."))]
    if not c.get("revisado"):
        ops.append(Opcion(tr("Que lo revise un abogado antes: {euros} euros").format(euros=CB.AJ.entero("abogado_revisar")),
                          _accion(p, lambda: CB.revisar(p, pid), refrescar, ref), callado=True,
                          ayuda=tr("Con el contrato revisado, negociar sale bastante mejor.")))
    ops.append(Opcion(tr("Negarte a firmarlo"), _accion(p, lambda: CB.negarse(p, pid), refrescar, ref), callado=True,
                      ayuda=tr("Al azar, y peor cuanto más dura sea tu pareja: acepta casarse sin contrato, no hay boda sin él, o rompe el compromiso (seguís juntos, pero sin boda).")))
    m = Menu(p.app, tr("El contrato prematrimonial: {t}").format(t=CB.terminos_txt(c)), ops, intro=tr("F1 explica cada opción"))
    ref[0] = m
    p.app.abrir(m)


def menu_bloqueo(p, pers, refrescar):
    pid = pers["id"]
    ref = [None]
    m = Menu(p.app, tr("Sin contrato, {n} no se casa").format(n=pers["nombre"]), [
        Opcion(tr("Firmarlo tal como está, ante notario: {euros} euros").format(euros=divorcio.AJ.entero("capitulaciones_coste")),
               _accion(p, lambda: CB.firmar(p, pid), refrescar, ref), callado=True, ayuda=tr("Queda firmado y ya os podéis casar.")),
        Opcion(tr("Intentar que os caséis sin contrato"), _accion(p, lambda: CB.convencer(p, pid), refrescar, ref), callado=True,
               ayuda=tr("Una vez al día. Sale mejor cuanto más unidos estéis."))])
    ref[0] = m
    p.app.abrir(m)


def menu_proponer(p, pers, refrescar):
    pid = pers["id"]
    ref = [None]
    ops = [Opcion(tr("Con {regimen}. {desc}").format(regimen=reg["nombre"], desc=reg["desc"]).strip(),
                  _accion(p, lambda reg=reg: CB.proponer(p, pid, reg["id"]), refrescar, ref), callado=True,
                  ayuda=tr("Si lo acepta, lo firmáis ante notario por {euros} euros.").format(euros=divorcio.AJ.entero("capitulaciones_coste")))
           for reg in divorcio.REGIMENES]
    m = Menu(p.app, tr("Proponerle un contrato prematrimonial: elige el régimen"), ops)
    ref[0] = m
    p.app.abrir(m)


# ====================================================================== el juicio
def juicio(p, pid, pers, rng=random):
    """El juicio del divorcio contencioso, por partes: la acusación, tu declaración, las pruebas, la oferta de última hora
    y la sentencia. Lo que salga se guarda en r["sep"]["juicio"] (lo que multiplica lo que se lleva tu pareja)."""
    r = p.relacion(pid)
    if not CB.necesita_juicio(p, r):
        p.app.decir(tr("No hay ningún juicio pendiente."), True)
        return
    s = r["sep"]
    ab = divorcio.abogado(s.get("abogado"))
    nombre_z, _ = p.sep_juzgado()
    paso = CB.AJ("juicio_paso_pct") / 100.0
    estado = {"m": 1.0, "hecho": False}
    nombre = pers["nombre"]
    e = Ceremonia(p, tr("El juicio de tu divorcio con {n}, en {juzgado}").format(n=nombre, juzgado=nombre_z),
                  al_acabar=lambda: menus_mejoras.firma(p, pid, pers) if estado["hecho"] else None,      # con sentencia, se firma ahí mismo
                  final=lambda: "" if estado["hecho"] else tr("Te vas sin terminar el juicio. Puedes volver mientras dure el plazo; si no, se dictará sin ti."))

    def intento(bonus, pasos):
        """Una jugada: sale bien o mal al azar, y sube o baja lo que se lleva tu pareja."""
        def f():
            bien = rng.random() * 100 < CB.juicio_prob(p, r, bonus)
            estado["m"] = CB.juicio_mult(estado["m"] + (-paso if bien else paso) * pasos)
            e.son("afinidad_sube" if bien else "afinidad_baja", vol=0.6)
            e.decir(CB.AJ.frase("frases_juicio_bien" if bien else "frases_juicio_mal", rng))
        return f

    def nada():
        e.decir(tr("No dices nada. El juez pasa a lo siguiente."))
    e.paso(0.4, tr("la sala"), lambda: (e.son("puerta_entrar", vol=0.6), e.decir(tr("Una sala con bancos de madera y una tarima. {n} ya está en su sitio, con su abogado; a tu lado, {abogado}.").format(
        n=nombre, abogado=ab["nombre"]))))
    e.paso(3.0, tr("la acusación"), lambda: e.decir(CB.AJ.frase("frases_juicio_acusa_infiel" if s.get("motivo") == "infidelidad" else "frases_juicio_acusa", rng, n=nombre)))
    abogado_bonus = -float(ab.get("reparto_pct", 0))                  # un abogado que baja el reparto, defiende mejor
    e.paso(3.5, tr("tu declaración"), lambda: e.elegir(tr("Te toca declarar. ¿Cómo te defiendes?"), [
        (tr("Contar tu versión con calma"), tr("Lo más seguro: si sale bien o mal, cambia poco."), intento(10, 1)),
        (tr("Atacar a {n} y a su abogado").format(n=nombre), tr("Arriesgado: si sale bien, ganas mucho; si sale mal, pierdes mucho."), intento(-15, 2)),
        (tr("Dejar que hable tu abogado"), tr("Depende de lo bueno que sea tu abogado."), intento(abogado_bonus, 1)),
        (tr("Quedarte en silencio"), tr("No cambia nada."), nada)]))

    def pruebas():
        ops = [(tr("Presentar lo que ganabas antes de la boda"), tr("Si se apuntó al casaros, es una prueba fuerte; si no, floja."),
                intento(20 if "ganado_boda" in r else -20, 1)),
               (tr("Llamar a un testigo que os conoce"), tr("Puede ayudar mucho o volverse en tu contra."), intento(0, 2))]
        if CB.firmado(r):
            ops.append((tr("Presentar el contrato prematrimonial firmado"), tr("Muy fuerte, y más si un abogado lo revisó antes de firmarlo."),
                        intento(25 + (15 if r["contrato"].get("revisado") else 0), 2)))
        ops.append((tr("No presentar nada"), tr("No cambia nada."), nada))
        e.elegir(tr("Las pruebas. ¿Qué presentas?"), ops)
    e.paso(3.0, tr("las pruebas"), pruebas)

    def oferta():
        acuerdo = CB.juicio_mult((estado["m"] + 1.0) / 2.0)
        s["juicio"] = acuerdo
        euros = sum(p.sep_reparto(r)[:2])
        s.pop("juicio")

        def aceptar():
            estado["m"] = acuerdo
            e.decir(tr("Aceptas. Los abogados se dan la mano y el juez lo aprueba."))

        def seguir():
            intento(0, 1)()
        e.elegir(tr("Antes de la sentencia, el abogado de {n} te ofrece un acuerdo: le tocarían {euros} euros. ¿Lo aceptas?").format(n=nombre, euros=euros), [
            (tr("Aceptar el acuerdo"), tr("Lo seguro: queda a medio camino entre lo de ahora y lo justo."), aceptar),
            (tr("Seguir hasta la sentencia"), tr("El juez decide: puede salir mejor o peor."), seguir)])
    e.paso(3.0, tr("la oferta"), oferta)

    def sentencia():
        m = CB.juicio_mult(estado["m"])
        s["juicio"] = m
        estado["hecho"] = True
        p.j.stats["juicios_divorcio"] = p.j.stats.get("juicios_divorcio", 0) + 1
        e.son("mazo_juez", vol=0.8)
        clave = "frases_sentencia_buena" if m < 0.999 else "frases_sentencia_mala" if m > 1.001 else "frases_sentencia_igual"
        parte, comp, pension, semanas = p.sep_reparto(r)
        e.decir(CB.AJ.frase(clave, rng, n=nombre) + " " + (tr("A {n} le tocan {euros} euros").format(n=nombre, euros=parte + comp) if parte + comp else tr("No hay nada que repartir"))
                + (tr(", y una pensión de {euros} euros, {k} veces").format(euros=pension, k=semanas) if pension else "") + ".")
    e.paso(3.0, tr("la sentencia"), sentencia)
    p.app.abrir(e)
