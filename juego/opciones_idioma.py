"""El idioma del juego, lo primero de Opciones. Las flechas solo proponen otro: no cambia nada hasta que se pulsa Intro y se
confirma, en el idioma de ahora y en el nuevo, para que nadie acabe con el juego en un idioma que no entiende por haber
tocado una flecha sin querer."""
from . import i18n
from .i18n import es, tr
from .menus import Menu, Opcion

AUTO = "auto"
# Lo que se dice también en el idioma nuevo: se guarda en español y se traduce al decirlo (i18n.en_idioma).
PREGUNTA = es("¿Quieres poner el juego en {idioma}? Se aplica al volver a abrirlo.")
SI = es("Sí, poner el juego en {idioma}")
NO = es("No, dejarlo como está")


def _de(cfg_idioma):
    """El código del idioma en el que acaba el juego con ese valor de la opción."""
    return cfg_idioma if cfg_idioma in i18n.disponibles() else i18n.elegir(cfg_idioma)


def en_los_dos(texto, cod):
    """La frase en el idioma del juego y, detrás, en el nuevo: cada una con el nombre del idioma dicho en ella."""
    aqui = tr(texto).replace("{idioma}", i18n.nombre_en(cod))
    alli = i18n.en_idioma(texto, cod)
    if cod == i18n.actual() or (alli == texto and cod != i18n.ORIGEN):      # aún sin traducir: una sola vez
        return aqui
    return aqui + (" " if aqui.endswith((".", "?", "!")) else ". ") + alli.replace("{idioma}", i18n.nombre_de(cod))


def _nombre(valor):
    if valor == AUTO:                                            # cada idioma, en el tuyo y en el suyo: «vietnamita (Tiếng Việt)»
        return tr("automático, el de tu sistema ({nombre})").format(nombre=i18n.idioma_en(_de(AUTO)))
    return i18n.nombre_en(valor)


def opcion(app):
    """La opción del menú. Lo propuesto con las flechas se olvida al cerrar Opciones."""
    cfg = app.cfg
    propuesto = {"valor": None}

    def texto():
        t = tr("Idioma: {nombre}").format(nombre=_nombre(cfg["idioma"]))
        if _de(cfg["idioma"]) != i18n.actual():
            t += tr(". Se aplica al volver a abrir el juego")
        if propuesto["valor"] is None:
            return t
        return tr("{nombre}: pulsa Intro para cambiarlo. Ahora, {actual}").format(nombre=_nombre(propuesto["valor"]), actual=t)

    def proponer(d):
        ops = [AUTO] + list(i18n.disponibles())
        desde = propuesto["valor"] or cfg["idioma"]
        nuevo = ops[(ops.index(desde if desde in ops else AUTO) + d) % len(ops)]
        propuesto["valor"] = None if nuevo == cfg["idioma"] else nuevo

    def poner(valor):
        cfg["idioma"] = valor
        propuesto["valor"] = None
        cfg.guardar()

    def confirmar():
        valor = propuesto["valor"]
        if valor is None:
            app.decir(tr("Elige otro idioma con las flechas izquierda y derecha y pulsa Intro."), True)
            return
        cod = _de(valor)
        if cod == _de(cfg["idioma"]):                            # de automático al mismo idioma dicho por su nombre: el juego suena igual
            poner(valor)
            app.decir(texto(), True)
            return

        def si():
            poner(valor)
            app.cerrar(m)

        def no():
            propuesto["valor"] = None
            app.cerrar(m)
        m = Menu(app, en_los_dos(PREGUNTA, cod), [
            Opcion(en_los_dos(NO, cod), no, ayuda=tr("El idioma no cambia.")),
            Opcion(en_los_dos(SI, cod), si, ayuda=tr("Cierra el juego y vuelve a abrirlo para oírlo en ese idioma. Para volver atrás, esta misma opción, la primera de Opciones."))])
        app.abrir(m)

    return Opcion(texto, confirmar, ajuste=proponer, ayuda=tr(
        "Elige otro con las flechas izquierda y derecha y pulsa Intro: el juego te pregunta antes de cambiarlo, en el idioma de ahora y en el nuevo. Solo con las flechas no cambia nada. "
        "Automático usa el idioma de tu sistema: si es español, el juego va en español; si no, en ese idioma si está instalado, y si no, en inglés. El cambio se aplica al volver a abrir "
        "el juego. Los idiomas nuevos se instalan desde Opciones, Actualizaciones, Componentes, o copiando su carpeta en data, idiomas."))
