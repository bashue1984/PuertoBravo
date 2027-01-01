"""La oferta conserva la identidad del vendedor hasta el último Intro."""
from . import ciclo_vida, locales, negocio_legalidad, propietarios_contratados, recuperar_regalo
from . import titulos_comerciales, necesidades_npc, patrimonio_epocas as PE
from . import plantas_comerciales as PL
from .i18n import tr
from .menus import Menu, Opcion


def comercial(p, l):
    return (l.tipo in ("negocio", *negocio_legalidad.TIPOS)
            or l.tipo in titulos_comerciales.TRANSPORTE or l.tipo in titulos_comerciales.COMERCIOS
            or any(l.id in (r.get("origen"), r.get("destino")) for r in p.datos.get("lineas_ferry", ())
                   if isinstance(r, dict)))


def titular(p, l):
    """Solo inscripciones de propiedad. Un dependiente o un empleado no puede vender el local."""
    cesion = p.j.cesiones.get("cedidos", {}).get(l.id, {})
    if cesion.get("tipo") == "sueno":
        return "regalo", cesion, cesion.get("pid"), cesion.get("a")
    for nombre, r in (p.j.trucos.get("vida") or {}).items():
        if isinstance(r, dict) and r.get("negocio") == l.id:
            return "conocido", r, (nombre, tuple(sorted(r.get("titular_negocio", {}).items()))), nombre
    for grupo in ("familia", "sociales", "residentes"):
        for r in p.j.ciclo_vida.get(grupo, {}).values():
            if isinstance(r, dict) and isinstance(r.get("propiedades"), list) and l.id in r["propiedades"]:
                return "residente", r, r.get("cuerpo", {}).get("id"), r.get("nombre")
    _, jefe = propietarios_contratados.origen(p, l)
    if jefe and not jefe.get("resuelto") and not jefe.get("empleo_temporal") and not jefe.get("planta_independiente"):
        return "jefe", jefe, jefe.get("id"), jefe.get("nombre")
    return None


def pagar_vendedor(p, l, vendedor, coste):
    tipo, r, clave, _ = vendedor
    if tipo == "conocido":
        r["negocio"] = ""
        r.pop("titular_negocio", None)
    elif tipo == "residente":
        r["propiedades"].remove(l.id)
    abonar_cuenta(p, tipo, clave, r, coste)


def abonar_cuenta(p, tipo, clave, r, coste):
    if tipo == "conocido":
        r["dinero"] = int(r.get("dinero", 0)) + coste
    elif tipo == "residente":
        fisico = r.setdefault("fisico", {})
        q = next((q for q in necesidades_npc.actores(p) if clave
                  and (getattr(q, "ciclo_vida", None) or {}).get("id") == clave), None)
        bolsillo = getattr(q, "tr_bolsillo", None)
        if not isinstance(bolsillo, dict):
            bolsillo = fisico.get("tr_bolsillo")
        if not isinstance(bolsillo, dict):
            bolsillo = {"dinero": getattr(q, "dinero", fisico.get("dinero", 0)), "objetos": [], "municion": 0}
        bolsillo["dinero"] = int(bolsillo.get("dinero", 0)) + coste
        fisico.update(dinero=bolsillo["dinero"], tr_bolsillo=bolsillo)
        if q is not None:
            q.dinero, q.tr_bolsillo = bolsillo["dinero"], bolsillo
    elif tipo == "regalo" and clave and coste:
        cuenta = p.sn(clave)
        cuenta["ahorro"] += coste


def abonar_sueldo(p, puesto, importe):
    tipo = puesto.get("tipo_titular")
    clave = puesto.get("clave_titular")
    if not importe or not clave:
        return
    if tipo == "conocido":
        r = (p.j.trucos.get("vida") or {}).get(clave[0])
        if isinstance(r, dict):
            abonar_cuenta(p, tipo, clave, r, importe)
    elif tipo == "residente":
        for grupo in ("familia", "sociales", "residentes"):
            for r in p.j.ciclo_vida.get(grupo, {}).values():
                if r.get("cuerpo", {}).get("id") == clave:
                    abonar_cuenta(p, tipo, clave, r, importe)
                    return
    elif tipo == "regalo":
        abonar_cuenta(p, tipo, clave, None, importe)


def cotizar(p, l):
    if (not PE.permitido(p) or not PE.edificio(p, l) or not comercial(p, l) or PE.propio(p, l.id)
            or p.sis.herencias_hogares.ajena(l.id) or p.sv_dueno(l)):
        return None
    vendedor = titular(p, l)
    if vendedor is None:
        if l.tipo == "negocio" or l.tipo in negocio_legalidad.TIPOS or locales.sin_dueno(p, l):
            return None
        vendedor = "local", None, l.id, locales.dueno_de(p, l)
    coste = recuperar_regalo.precio(p, l) if vendedor[0] == "regalo" else PE.precio(p, l)
    return vendedor, coste


def ceder(p, l, vendedor):
    """Solo después de que el titular haya ofrecido el regalo y el jugador haya aceptado."""
    actual = cotizar(p, l)
    if (not actual or not vendedor or actual[0] != vendedor or actual[0][1] is not vendedor[1]
            or vendedor[0] == "local"):
        return False
    if vendedor[0] == "regalo":
        recuperar_regalo._recuperar(p, l, vendedor[1], 0)
        propietarios_contratados.contratar(p, l, 0, vendedor)
        PE.recordar(p, l.id)
    else:
        PE.inscribir(p, l, 0, vendedor)
    return True


def opciones(p, l, menu_padre, *, remoto=False):
    oferta = cotizar(p, l)
    if not oferta:
        return []
    vendedor, coste = oferta
    nombre = vendedor[3] or tr("Titular de {negocio}").format(negocio=l.nombre)
    separada = PL.rechaza(p, vendedor)
    pregunta = tr("¿Pagar {euros} euros a {nombre} por {negocio}?").format(
        euros=coste, nombre=nombre, negocio=l.nombre)
    planta = tr("¿Pagar {euros} euros por la planta baja de {negocio}? {nombre} conservará su negocio arriba sin trabajar para ti.").format(
        euros=coste, nombre=nombre, negocio=l.nombre)
    if separada:
        pregunta = planta
    app, j, cuerpo, mundo = p.app, p.j, ciclo_vida.cuerpo(p), p.mundo

    def padre():
        return menu_padre() if remoto else menu_padre

    def vigente():
        if (not app.pila or app.pila[-1] is not padre() or p.j is not j
                or p.mundo is not mundo or ciclo_vida.cuerpo(p) is not cuerpo):
            return False
        actual = cotizar(p, l)
        if actual != oferta or actual[0][1] is not vendedor[1] or PL.rechaza(p, vendedor) != separada:
            padre().refrescar(False)
            p.decir(tr("La oferta ha cambiado. Vuelve a consultar el precio y el titular."), True)
            return False
        return True

    def abrir(separar=separada):
        if not vigente():
            return
        texto = planta if separar else pregunta

        def responder(si):
            if not app.pila or app.pila[-1] is not menu:
                return
            app.cerrar(menu)
            if not si or not vigente():
                return
            if not PE.comprar(p, l, presencial=not remoto, separar=separar):
                return
            if remoto:
                padre().refrescar(False)
            elif app.pila and app.pila[-1] is padre():
                app.cerrar(padre())

        menu = Menu(app, texto, [Opcion(tr("No"), lambda: responder(False), ayuda=tr("Volver")),
                                 Opcion(tr("Sí"), lambda: responder(True), ayuda=texto)])
        app.abrir(menu)

    ops = [Opcion(tr("Ofrecer comprar el negocio a su titular"), abrir, ayuda=pregunta)]
    if not separada:
        ops.append(Opcion(tr("Comprar solo la planta baja y conservar el negocio de arriba"), lambda: abrir(True), ayuda=planta))
    return ops
