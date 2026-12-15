"""Los ajustes del servidor, desde el juego (issue 163). Solo para quien administra un servidor que lo sabe hacer.

En el menú En línea, «Ajustes del servidor» (o escribiendo barra ajustes en el chat, sin nada detrás): un menú por
secciones, con cada opción del servidor, su valor y su ayuda con F1. Intro la cambia (una lista para sí o no y para
elegir, un cuadro de texto para números y textos, que comprueba el mínimo y el máximo); con izquierda y derecha se pasa
por los valores de las de sí o no y de elegir. Lo cambiado se marca, y no llega al servidor hasta Aplicar (al momento,
lo que se puede) o Guardar (además, lo escribe en servidor.conf); Cancelar lo descarta. Antes de lo que puede dejarte
fuera (el puerto, la contraseña, el cifrado, la lista de administradores...) pide confirmación, y dice qué opciones
necesitan reiniciar el servidor.

Nada se escribe a mano por opción: la descripción llega del servidor (servidor/opciones.py), con sus textos en español,
y aquí se dicen en el idioma del jugador. El servidor solo contesta a quien administra.
"""
from .i18n import tr, tr_servidor
from .menus import EntradaTexto, Menu, Opcion

ORDENES = ("ajustes", "settings", "serversettings")
TOPE_ENVIO = 14000                 # lo que cabe en un mensaje al servidor, con margen


def disponible(p):
    return bool(p.en_servidor and p.sv.get("admin") and p.sv_sabe("ajustes"))


def _st(p):
    st = p.sv.get("ajustes_srv")
    if st is None:
        st = p.sv["ajustes_srv"] = {"secciones": None, "cambios": {}, "guardar": False, "sin_guardar": [], "esperando": False}
    return st


def _opciones(st):
    return {o["clave"]: o for s in st["secciones"] or () for o in s["opciones"]}


def del_chat(p, texto):
    """Si quien administra escribe barra ajustes sin nada detrás, abre el panel en vez de mandarlo. Devuelve si lo ha hecho."""
    orden, _, resto = texto[1:].partition(" ")
    if orden.lower() not in ORDENES or resto.strip() or not disponible(p):
        return False
    abrir(p)
    return True


# ---------------------------------------------------------------------- cómo se dice un valor
def _valor_txt(o, v, puesto=None):
    tipo = o["tipo"]
    if tipo == "sino":
        return tr("sí") if str(v) == "si" else tr("no")
    if tipo == "eleccion":
        d = dict((a, b) for a, b in o.get("valores") or ())
        return tr_servidor(d[v]) if v in d else str(v)
    if tipo == "secreto":
        return tr("puesta") if puesto else tr("vacía")
    return str(v) if str(v) != "" else tr("vacío")


def _actual(st, o):
    """El valor que tendría la opción con lo cambiado aquí: (valor, puesto)."""
    if o["clave"] in st["cambios"]:
        v = st["cambios"][o["clave"]]
        return v, v != ""
    if "pendiente" in o:
        return o["pendiente"], None
    if "pendiente_puesto" in o:
        return "", o["pendiente_puesto"]
    return o.get("valor", ""), o.get("puesto")


def _texto_opcion(st, o):
    v, puesto = _actual(st, o)
    t = tr("{etiqueta}: {valor}").format(etiqueta=tr_servidor(o["etiqueta"]), valor=_valor_txt(o, v, puesto))
    if o["clave"] in st["cambios"]:
        t += ". " + tr("Cambiada, sin aplicar")
    elif "pendiente" in o or "pendiente_puesto" in o:
        t += ". " + tr("Espera a que se reinicie el servidor")
    return t


def _ayuda(o):
    partes = [tr_servidor(o["ayuda"])]
    if o["tipo"] == "entero":
        partes.append(tr("Un número entero entre {a} y {b}.").format(a=o.get("min"), b=o.get("max")))
    elif o["tipo"] == "eleccion":
        partes.append(tr("Valores: {lista}.").format(lista="; ".join(tr_servidor(d) for _, d in o.get("valores") or ())))
    elif o["tipo"] in ("texto", "secreto"):
        partes.append(tr("Un texto de hasta {n} letras.").format(n=o.get("largo")))
    partes.append(tr("Necesita reiniciar el servidor.") if o.get("reinicio") else tr("Se aplica sin reiniciar el servidor."))
    if o.get("delicada"):
        partes.append(tr("Cuidado: un error aquí puede dejarte fuera del servidor o dejar fuera a otros; se pide confirmación antes de aplicarla."))
    partes.append(tr("Intro la cambia."))
    return " ".join(partes)


# ---------------------------------------------------------------------- cambiar una opción
def _poner(p, o, valor):
    st = _st(p)
    original = o.get("pendiente", o.get("valor", ""))
    if o["tipo"] == "secreto":
        if valor == "" and not o.get("pendiente_puesto", o.get("puesto")):
            st["cambios"].pop(o["clave"], None)
        else:
            st["cambios"][o["clave"]] = valor
    elif str(valor) == str(original):
        st["cambios"].pop(o["clave"], None)
    else:
        st["cambios"][o["clave"]] = valor
    p.app.son("menu_ajuste")


def _comprobar(o, texto):
    """El valor escrito, ya en su forma, o (None, por qué no vale)."""
    if o["tipo"] == "entero":
        try:
            n = int(texto.strip())
        except ValueError:
            return None, tr("Tiene que ser un número entero entre {a} y {b}.").format(a=o.get("min"), b=o.get("max"))
        if not o.get("min", n) <= n <= o.get("max", n):
            return None, tr("Tiene que estar entre {a} y {b}.").format(a=o.get("min"), b=o.get("max"))
        return n, None
    texto = texto.strip()
    if len(texto) > int(o.get("largo") or 200):
        return None, tr("No puede tener más de {n} letras.").format(n=o.get("largo"))
    return texto, None


def _editar(p, o, refrescar):
    app = p.app
    tipo = o["tipo"]
    if tipo in ("sino", "eleccion"):
        valores = [("si", tr("sí")), ("no", tr("no"))] if tipo == "sino" else [(v, tr_servidor(d)) for v, d in o.get("valores") or ()]
        actual = _actual(_st(p), o)[0]

        def elegir(v):
            def f():
                _poner(p, o, v)
                app.cerrar(m)
                refrescar()
            return f
        m = Menu(app, tr_servidor(o["etiqueta"]), [Opcion(d + (". " + tr("Es el valor que tiene") if str(v) == str(actual) else ""), elegir(v),
                                                          ayuda=_ayuda(o)) for v, d in valores]
                 + [Opcion(tr("Volver"), lambda: app.cerrar(m))])
        m.i = next((k for k, (v, _) in enumerate(valores) if str(v) == str(actual)), 0)
        app.abrir(m)
        return

    def hecho(texto):
        v, error = _comprobar(o, texto)
        if error:
            app.son("error")
            app.decir(error + " " + tr("No se ha cambiado."), True)
            return
        _poner(p, o, v)
        refrescar()
    inicial = "" if tipo == "secreto" else str(_actual(_st(p), o)[0])
    app.abrir(EntradaTexto(app, tr_servidor(o["etiqueta"]), hecho, inicial=inicial, secreto=tipo == "secreto",
                           maximo=9 if tipo == "entero" else int(o.get("largo") or 200), ayuda=_ayuda(o)))


def _girar(p, o):
    """Izquierda y derecha en una de sí o no o de elegir: el valor siguiente o el anterior."""
    valores = ["si", "no"] if o["tipo"] == "sino" else [v for v, _ in o.get("valores") or ()]

    def aj(d):
        actual = _actual(_st(p), o)[0]
        i = valores.index(actual) if actual in valores else 0
        _poner(p, o, valores[(i + d) % len(valores)])
    return aj


# ---------------------------------------------------------------------- los menús
def abrir(p):
    app = p.app
    if not disponible(p):
        app.son("error")
        app.decir(tr("Este servidor no deja cambiar sus ajustes desde el juego, o no lo administras."), True)
        return
    st = _st(p)
    st["esperando"] = True
    p.red.enviar({"t": "ajustes", "que": "pedir"})

    def ops():
        if st["secciones"] is None:
            return [Opcion(tr("Esperando los ajustes del servidor..."), ayuda=tr("Si no llegan, el servidor no contesta o ya no administras."))]
        out = []
        for s in st["secciones"]:
            n = sum(1 for o in s["opciones"] if o["clave"] in st["cambios"])
            out.append(Opcion((lambda s=s, n=n: tr_servidor(s["titulo"]) + (". " + tr("{n} cambiadas").format(n=n) if n else "")),
                              (lambda s=s: _seccion(p, s, m)), ayuda=tr_servidor(s["que"])))
        n = len(st["cambios"])
        out += [Opcion(tr("Aplicar los cambios: {n}").format(n=n), lambda: _aplicar(p, False, m),
                       ayuda=tr("Manda lo cambiado al servidor y aplica al momento lo que se puede; lo que necesita reiniciar se aplica al guardar y reiniciar. "
                                "No escribe el archivo de configuración: si el servidor se para, se pierde.")),
                Opcion(tr("Guardar: aplicar y escribir el archivo del servidor"), lambda: _aplicar(p, True, m),
                       ayuda=tr("Aplica lo cambiado y lo escribe en el archivo de configuración del servidor, con una copia del de antes. Lo que necesita "
                                "reiniciar se aplica en el próximo arranque.")
                       + (" " + tr("Hay {n} ajustes aplicados que aún no están en el archivo.").format(n=len(st["sin_guardar"])) if st["sin_guardar"] else "")),
                Opcion(tr("Cancelar los cambios"), lambda: _cancelar(p, m), ayuda=tr("Descarta lo que has cambiado aquí y no has aplicado."))]
        return out

    def al_cerrar():
        if st["cambios"]:
            app.decir(tr("Tienes {n} cambios sin aplicar: siguen ahí si vuelves a abrir los ajustes.").format(n=len(st["cambios"])))
    m = Menu(app, tr("Ajustes del servidor"), ops, al_cerrar=al_cerrar, intro=tr("F1 explica cada opción"))
    st["menu"] = m
    app.abrir(m)


def _seccion(p, s, principal):
    app = p.app
    st = _st(p)

    def ops():
        sec = next((x for x in st["secciones"] or () if x["id"] == s["id"]), s)
        out = []
        for o in sec["opciones"]:
            giro = _girar(p, o) if o["tipo"] in ("sino", "eleccion") else None
            out.append(Opcion((lambda o=o: _texto_opcion(st, o)), (lambda o=o: _editar(p, o, lambda: m.refrescar(False))), ajuste=giro, ayuda=_ayuda(o)))
        return out
    m = Menu(app, tr_servidor(s["titulo"]), ops, al_cerrar=lambda: principal.refrescar(False))
    st["menu_seccion"] = m
    app.abrir(m)


def _cancelar(p, menu):
    st = _st(p)
    if not st["cambios"]:
        p.app.decir(tr("No hay nada que descartar."), True)
        return
    st["cambios"].clear()
    p.app.son("menu_atras")
    p.app.decir(tr("Cambios descartados."), True)
    menu.refrescar(False)


def _aplicar(p, guardar, menu):
    app = p.app
    st = _st(p)
    if not st["cambios"] and not (guardar and st["sin_guardar"]):
        app.son("error")
        app.decir(tr("No has cambiado nada."), True)
        return
    if guardar and not st["guardar"]:
        app.decir(tr("Este servidor no tiene archivo de configuración: lo cambiado se aplica, pero vale hasta que se pare."))
    todas = _opciones(st)
    nombre = lambda c: tr_servidor(todas[c]["etiqueta"]) if c in todas else c
    delicadas = [c for c in st["cambios"] if todas.get(c, {}).get("delicada")]
    reinicio = [c for c in st["cambios"] if todas.get(c, {}).get("reinicio")]

    def mandar():
        cambios = dict(st["cambios"])
        if len(str(cambios).encode("utf-8")) > TOPE_ENVIO:
            app.son("error")
            app.decir(tr("Son demasiados cambios para mandarlos de una vez: aplica una parte y luego el resto."), True)
            return
        p.red.enviar({"t": "ajustes", "que": "aplicar", "cambios": cambios, "guardar": bool(guardar)})
        app.decir(tr("Mandado al servidor..."), True)
    if not delicadas and not reinicio:
        return mandar()
    partes = []
    if delicadas:
        partes.append(tr("Cuidado: cambias {lista}. Si te equivocas, puedes quedarte fuera del servidor o dejar fuera a otros.").format(
            lista=", ".join(nombre(c) for c in delicadas)))
    if reinicio:
        partes.append(tr("Necesitan reiniciar el servidor: {lista}.").format(lista=", ".join(nombre(c) for c in reinicio))
                      + " " + (tr("Se guardan para el próximo arranque.") if guardar else tr("Solo se aplicarán si guardas y reinicias.")))

    def si():
        app.cerrar(c)
        mandar()
    c = Menu(app, " ".join(partes) + " " + tr("¿Sigues?"), [
        Opcion(tr("Sí, guardar") if guardar else tr("Sí, aplicar"), si, ayuda=tr("Manda los cambios al servidor y te dice qué se ha aplicado.")),
        Opcion(tr("No, volver a los ajustes"), lambda: app.cerrar(c))])
    app.abrir(c)


# ---------------------------------------------------------------------- lo que contesta el servidor
def mensaje(p, m):
    if m.get("que") != "desc" or not isinstance(m.get("secciones"), list):
        return
    st = _st(p)
    st["secciones"] = m["secciones"]
    st["guardar"] = bool(m.get("guardar"))
    st["sin_guardar"] = [str(c) for c in m.get("sin_guardar") or ()]
    hecho = m.get("hecho")
    app = p.app
    if isinstance(hecho, dict):
        todas = _opciones(st)
        nombre = lambda c: tr_servidor(todas[c]["etiqueta"]) if c in todas else str(c)
        errores = hecho.get("errores") or {}
        for c in list(st["cambios"]):
            if c not in errores:
                st["cambios"].pop(c)
        partes = []
        if hecho.get("aplicadas"):
            partes.append(tr("Aplicado: {lista}.").format(lista=", ".join(nombre(c) for c in hecho["aplicadas"])))
        if hecho.get("reinicio"):
            partes.append(tr("Esperan a que se reinicie el servidor: {lista}.").format(lista=", ".join(nombre(c) for c in hecho["reinicio"])))
        if not hecho.get("aplicadas") and not hecho.get("reinicio") and not errores:
            partes.append(tr("No había nada distinto que aplicar."))
        for c, e in errores.items():
            partes.append(tr("{opcion}: no se ha cambiado, {error}.").format(opcion=nombre(c), error=tr_servidor(str(e))))
        partes += [tr_servidor(str(a)) for a in hecho.get("avisos") or ()]
        if hecho.get("guardado"):
            partes.append(tr("Guardado en el archivo del servidor."))
        elif hecho.get("no_guardado"):
            partes.append(tr_servidor(str(hecho["no_guardado"])))
        app.son("error" if errores else "guardado" if hecho.get("guardado") else "menu_ok")
        app.decir(" ".join(partes), True)
    for clave in ("menu", "menu_seccion"):
        menu = st.get(clave)
        if menu is not None and menu in getattr(app, "pila", ()):
            menu.refrescar(False)
    if st.pop("esperando", False) and st.get("menu") is not None and app.pila and app.pila[-1] is st["menu"]:
        st["menu"].leer()
