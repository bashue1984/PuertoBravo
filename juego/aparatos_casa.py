"""Enseres de cada época. El conocimiento viaja contigo y cada instalación se queda en su casa."""
from .estado_redes import cuenta, disponible
from .formato import euros
from .i18n import tr
from . import reservas_locales as RL
from .menus import Menu, Opcion
from .redes_urbanas import construir_gratis, era, suministro

USOS = (("ropa", tr("Colada")), ("cocina", tr("Cocina")), ("salon", tr("Salón")), ("bano", tr("Baño")),
        ("secado", tr("Secado de la ropa")), ("plancha", tr("Planchado")), ("fregadero", tr("Fregadero")), ("congelador", tr("Congelación")), ("hervidor", tr("Hervidor")),
        ("batidora", tr("Batidora")), ("exprimidor", tr("Exprimidor")), ("batidos", tr("Batidos")), ("horno", tr("Horno")), ("menaje", tr("Menaje")))


def _modelos(p, uso):
    return sorted((a for a in p.datos.get("aparatos_casa", ()) if a.get("uso") == uso and a.get("id")), key=lambda a: a["desde"])


def _serie(p, modelos):
    return next((a for a in reversed(modelos) if a["desde"] <= era(p)), None)


def _casa(p, l):
    return cuenta(p).get("hogares", {}).get(str(l.id), {})


def al_dejar(p, lid):
    """Una venta, cesión o demolición no deja un contrato facturable ni una instalación reutilizable."""
    cuenta(p).get("hogares", {}).pop(str(lid), None)
    p.j.seguridad.contratos.pop(str(lid), None)


def equipo(p, l, uso):
    if not disponible(p) or l is None:
        return None
    modelos = _modelos(p, uso)
    elegido = _casa(p, l).get(uso)
    return next((a for a in modelos if a["id"] == elegido), None) or _serie(p, modelos)


def funciona(p, a):
    if a:
        if a["id"] in ("fogones_gas", "horno_gas") and not RL.gas(p):
            fallo = tr("No queda gas natural. Prueba el modelo de leña.")
        elif a.get("luz") and not suministro(p, "luz"):
            fallo = tr("No hay electricidad.")
        elif a.get("agua") and not suministro(p, "agua"):
            fallo = tr("No hay agua corriente.")
        else:
            return True
        p.app.son("error")
        p.app.decir(tr("{a}. {fallo} En Aparatos de la casa puedes elegir un modelo manual.").format(a=a["nombre"], fallo=fallo), True)
        return False
    return True


def _accion(p, l, a, modelos):
    """Los modelos de serie y los que ya has montado se pueden alternar sin pagar dos veces."""
    cid = a["id"]
    hogar = _casa(p, l)
    planos = cuenta(p).get("planos_casa", [])
    if equipo(p, l, a["uso"]) == a:
        if a.get("estudio") and cid not in planos and not construir_gratis(p):
            return "aprender", 0, a["estudio"]
        return "activo", 0, 0
    if a == _serie(p, modelos) or cid in hogar.get("montados", []) or a["desde"] == 1:
        return "elegir", 0, 0
    if construir_gratis(p):
        return "montar", 0, 0
    if cid not in planos:
        previo = next((x for x in modelos if 1 < x["desde"] < a["desde"] and x["id"] not in planos), None)
        if previo:
            return "previo", previo["nombre"], 0
        return "estudiar", 0, a["estudio"]
    return "montar", a["precio"], a["obra"]


def _texto(operacion):
    que, coste, horas = operacion
    if que == "previo":
        return tr("Estudia primero el diseño de {nombre}").format(nombre=coste)
    if que == "activo":
        return tr("En uso")
    if que == "aprender":
        return tr("En uso. Aprender su diseño en {h} horas").format(h=horas)
    if que == "elegir":
        return tr("Usar sin coste")
    if que == "estudiar":
        return tr("Estudiar el diseño en {h} horas").format(h=horas)
    if not coste and not horas:
        return tr("Construir e instalar al instante, gratis")
    return tr("Construir e instalar por {e}. Horas de trabajo, {h}").format(e=euros(coste), h=horas)


def _ayuda(a):
    requisitos = tr("Necesita agua y electricidad.") if a.get("agua") and a.get("luz") else (
        tr("Necesita agua corriente.") if a.get("agua") else tr("Necesita electricidad.") if a.get("luz") else tr("Funciona sin agua corriente ni electricidad."))
    if a["id"] in ("fogones_gas", "horno_gas"):
        requisitos = tr("Necesita una unidad de gas por receta. Usa primero tu almacén y luego la red.")
    tiempo = tr("Minutos de uso, {n}.")
    if a["uso"] in ("cocina", "horno"):
        tiempo = tr("Usa el {n} por ciento del tiempo de cocción.")
    elif a["uso"] == "congelador":
        tiempo = tr("Prolonga la conservación {n} días por lote. Se usa desde la nevera.")
    return " ".join((requisitos, tiempo.format(n=a["tiempo"]), a.get("frase", "")))


def _menu_modelos(p, l, uso, titulo):
    app, j = p.app, p.j
    modelos = _modelos(p, uso)

    def hacer(a, operacion):
        if app.partida is not p or p.j is not j or not disponible(p) or l.id not in j.propiedades or not app.pila or app.pila[-1] is not m:
            return
        if operacion != _accion(p, l, a, modelos):
            return m.refrescar()
        que, coste, horas = operacion
        if que in ("activo", "previo"):
            return app.decir(_texto(operacion) + ". " + _ayuda(a), True)
        if que in ("estudiar", "aprender"):
            cuenta(p).setdefault("planos_casa", []).append(a["id"])
            p.son("pasar_pagina", cat="interfaz")
            frase = tr("Ya sabes construir este modelo en cualquier época. {nombre}.").format(nombre=a["nombre"])
        else:
            if que == "montar" and not p.pagar(coste):
                return
            casa = cuenta(p).setdefault("hogares", {}).setdefault(str(l.id), {})
            if que == "montar":
                casa.setdefault("montados", []).append(a["id"])
            casa[uso] = a["id"]
            p.son("taller_golpe", cat="interfaz")
            frase = tr("En uso en {casa}. {nombre}.").format(casa=l.nombre, nombre=a["nombre"])
        if horas:
            p.pasar_horas(horas)
        if app.pila and app.pila[-1] is m:
            m.refrescar(False)
            app.decir(frase, True)

    def opciones():
        ops = []
        for a in modelos:
            op = _accion(p, l, a, modelos)
            texto = tr("{nombre}. {accion}").format(nombre=a["nombre"], accion=_texto(op))
            ops.append(Opcion(texto, lambda a=a, op=op: hacer(a, op), ayuda=_ayuda(a)))
        return ops

    m = Menu(app, titulo, opciones, intro=tr("Estudia los diseños en orden. Luego puedes construirlos en cualquier época. Los aparatos ya instalados se pueden volver a elegir gratis."))
    app.abrir(m)


def opciones_casa(p, l):
    if not disponible(p) or l.id not in p.j.propiedades or not p.datos.get("aparatos_casa"):
        return []
    titulo = tr("Aparatos de la casa")

    def opciones():
        ops = []
        for uso, nombre in USOS:
            actual = equipo(p, l, uso)
            if actual:
                ops.append(Opcion(tr("{uso}. {nombre}").format(uso=nombre, nombre=actual["nombre"]),
                                  lambda uso=uso, nombre=nombre: _menu_modelos(p, l, uso, nombre), ayuda=_ayuda(actual)))
        return ops
    return [Opcion(titulo, lambda: p.app.abrir(Menu(p.app, titulo, opciones)),
                   ayuda=tr("Elige un aparato para cada tarea. Aprende diseños modernos o del futuro y móntalos en esta casa. F1 indica el tiempo y los suministros necesarios."))]


def lavado(p, l, productos):
    def lavar(detergente=None):
        a = equipo(p, l, "ropa")
        if a is None or not funciona(p, a) or detergente and not productos.gastar(p, detergente, "lavar"):
            return
        frase = p.vs_lavar(aparato=a, detergente=bool(detergente))[1]
        cuenta(p)["colada"] = "seca" if a["id"] == "ultrasonidos" else "humeda"
        if cuenta(p)["colada"] == "humeda":
            frase += " " + tr("La ropa está húmeda. Puedes secarla y plancharla en casa.")
        p.app.decir(frase, True)

    def elegir():
        opciones = productos.disponibles(p, "lavar")
        if not opciones or equipo(p, l, "ropa")["id"] == "ultrasonidos":
            return lavar()

        def usar(ident):
            p.app.cerrar(m)
            lavar(ident)
        ops = [Opcion(tr("{nombre}. Quedan {n} usos").format(nombre=d["nombre"], n=d["usos"]), lambda d=d: usar(d["id"]),
                      ayuda=tr("Gastas una dosis. El lavado desgasta la ropa la mitad.")) for d in opciones]
        ops.append(Opcion(tr("Lavar sin detergente"), lambda: usar(None), ayuda=tr("Lava con el desgaste habitual.")))
        m = Menu(p.app, tr("Producto para la colada"), ops)
        p.app.abrir(m)
    return Opcion(lambda: equipo(p, l, "ropa")["accion"], elegir, ayuda=lambda: _ayuda(equipo(p, l, "ropa")), callado=True)


def acabar_colada(p, l, uso):
    secar = uso == "secado"

    def hacer():
        a = equipo(p, l, uso)
        if cuenta(p).get("colada") != ("humeda" if secar else "seca"):
            p.app.son("error")
            return p.app.decir(tr("No queda ropa húmeda.") if secar else tr("Primero lava y seca la ropa."), True)
        if not funciona(p, a):
            return
        cuenta(p)["colada"] = "seca" if secar else "planchada"
        p.son(a["sonido"], cat="interfaz")
        p.pasar_horas(a["tiempo"] / 60)
        if not secar:
            p.cambiar_animo(2)
        p.app.decir(a["frase"], True)
    return Opcion(lambda: equipo(p, l, uso)["accion"], hacer, ayuda=lambda: _ayuda(equipo(p, l, uso)), callado=True)


def congelar(p, l, lote, salir):
    """Prolonga una sola vez la vida útil del lote, conservando su identidad y procedencia."""
    a = equipo(p, l, "congelador")
    if not a or not lote.get("cad") or lote.get("congelado") or lote.get("cad") < p.dia:
        return []

    def guardar():
        if not any(x is lote for x in p.despensa(l)) or lote.get("congelado") or lote["cad"] < p.dia or not funciona(p, a):
            return
        lote["cad"] += a["tiempo"]
        lote["congelado"] = True
        p.son(a["sonido"], cat="interfaz")
        salir()
        p.app.decir(a["frase"] + " " + p.lote_txt(lote), True)
    return [Opcion(tr("Congelar el lote. {nombre}").format(nombre=a["nombre"]), guardar, ayuda=_ayuda(a))]


def _utensilios(p, l, receta):
    usos = receta.get("aparatos") or ([] if receta.get("fuego") == "no" else ["cocina"])
    return [a for uso in usos if (a := equipo(p, l, uso))]


def minutos_receta(p, l, receta, base):
    if l is None or not disponible(p):
        return base
    equipos = _utensilios(p, l, receta)
    calor = [a["tiempo"] for a in equipos if a["uso"] in ("cocina", "horno")]
    preparacion = sum(a["tiempo"] for a in equipos if a["uso"] not in ("cocina", "horno"))
    return preparacion + (max(1, round(base * sum(calor) / (100 * len(calor)))) if calor and base else base)


def cocina_lista(p, l, receta):
    return all(funciona(p, a) for a in _utensilios(p, l, receta))


def gastar_gas(p, l, receta):
    if any(a["id"] in ("fogones_gas", "horno_gas") for a in _utensilios(p, l, receta)):
        RL.cocinar(p)


def pasos_receta(p, l, receta):
    return _utensilios(p, l, receta) if receta.get("aparatos") else []


def sala(p, interior):
    """El televisor conserva sus canales. Los otros aparatos tienen su propia sesión."""
    a = equipo(p, interior.l, "salon")
    if not funciona(p, a):
        return True
    if not a or a["id"] == "tele":
        return False
    p.son(a["sonido"], cat="interfaz")
    p.pasar_horas(a["tiempo"] / 60)
    p.cambiar_animo(8 if "sofa" in interior.muebles else 4)
    p.app.decir(a["frase"], True)
    return True


def habitaciones(p, l, lista):
    """Describe el aparato que se va a usar, también cuando el plano lo decidió el jugador."""
    if not disponible(p):
        return lista
    colada = equipo(p, l, "ropa")
    resultado = []
    for nombre, desc, uso in lista:
        if uso in ("cocina", "salon", "bano"):
            a = equipo(p, l, uso)
            if a and a["id"] not in ("vitro", "tele", "ducha"):
                desc = a["nombre"] + "."
            if uso == "bano" and colada:
                desc += " " + colada["nombre"] + "."
        resultado.append((nombre, desc, uso))
    return resultado
