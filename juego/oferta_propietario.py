"""La oferta conserva la identidad del vendedor hasta el último Intro."""
from . import ciclo_vida, recambios_lozano as RL, nombres_titular, locales, negocio_legalidad, propietarios_contratados, recuperar_regalo
from . import titulos_comerciales, necesidades_npc, patrimonio_epocas as PE, identidad_prision as IP
from . import plantas_comerciales as PL, nucleo_estado as NE, contactos_vivos as CV
from .i18n import tr
from .menus import Menu, Opcion


def comercial(p, l):
    return (l.tipo in ("negocio", *negocio_legalidad.TIPOS)
            or l.tipo in titulos_comerciales.TRANSPORTE or l.tipo in titulos_comerciales.COMERCIOS
            or any(l.id in (r.get("origen"), r.get("destino")) for r in p.datos.get("lineas_ferry", ())
                   if isinstance(r, dict)))


def _titular_de_historia(p, l):
    clave = titulos_comerciales.FIJOS[l.id]
    if clave == "prision:chispas":
        registro = IP.expediente(p, "chispas")
        ficha = next((r for r in p.datos.get("presos", ()) if r.get("id") == "chispas"), None)
        nombre = nombres_titular.chispas(ficha) if ficha else ""
    elif clave == RL.VIDA:
        registro = (p.j.ciclo_vida or {}).get("titulares", {}).get(clave)
        ficha = RL.ficha(p)
        nombre = (ficha or {}).get("nombre", "")
    else:
        registro = (p.j.justicia or {}).get("familia_locutorio", {}).get(clave)
        ficha = next((r for r in p.datos.get("familias_carcel", ()) if r.get("id") == "encarna"), None)
        nombre = "Encarna"
    if ficha and nombre and (not registro or CV.disponible(p, registro)):
        return "historia", ficha, clave, nombre
    return None


def expediente_titular(p, clave, ficha=None):
    """El alta se hace al invitar o pagar, nunca al consultar la oferta."""
    if clave == "prision:chispas":
        if not ficha:
            ficha = next(r for r in p.datos["presos"] if r["id"] == "chispas")
        return IP.registro(p, ficha)
    if clave == RL.VIDA:
        return RL.registro(p)
    familia = p.jus().setdefault("familia_locutorio", {})
    if clave not in familia:
        familia[clave] = {"cuerpo": ciclo_vida.nuevo_cuerpo(p, 45, clave), "afecto": 0}
    return familia[clave]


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
    if (l.id in titulos_comerciales.FIJOS and not PE.propio(p, l.id) and not locales.sin_dueno(p, l)
            and not p.sv_dueno(l) and not p.sis.herencias_hogares.ajena(l.id)):
        return _titular_de_historia(p, l)
    if (l.id in titulos_comerciales.SOCIALES and not PE.propio(p, l.id) and not locales.sin_dueno(p, l)
            and not p.sv_dueno(l) and not p.sis.herencias_hogares.ajena(l.id)):
        pid = titulos_comerciales.SOCIALES[l.id]
        ficha = p.persona_social(pid)
        if (ficha and ficha.get("lugar") == l.id and CV.conocido(p, ficha)
                and CV.conocido(p, {"social_id": pid})):
            return "social", ficha, pid, ficha["nombre"]
    if (NE.miembros(p) and NE.local(p) and NE.por_cuerpo(p, "titular:" + str(l.id))
            and comercial(p, l) and l.tipo != "negocio" and l.tipo not in negocio_legalidad.TIPOS
            and not PE.propio(p, l.id) and not locales.sin_dueno(p, l) and not p.sv_dueno(l)
            and not p.sis.herencias_hogares.ajena(l.id)):
        return "local", None, l.id, locales.dueno_de(p, l)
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
    if tipo == "historia":
        cuenta = expediente_titular(p, clave, r)
        campo = "peculio" if clave.startswith("prision:") else "dinero"
        cuenta[campo] = int(cuenta.get(campo, 0)) + coste
    elif tipo == "conocido":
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
    elif tipo == "local":
        PL.cobrar_local(p, clave, coste)
    elif tipo in ("regalo", "social") and clave and coste:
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
    elif tipo in ("regalo", "social", "local", "historia"):
        abonar_cuenta(p, tipo, clave, None, importe)


def sin_suplente(p, l):
    """Una identidad conocida no se sustituye por otra persona con el mismo nombre."""
    if l.id in titulos_comerciales.FIJOS:
        return _titular_de_historia(p, l) is None
    pid = titulos_comerciales.SOCIALES.get(l.id)
    return bool(pid and not CV.social(p, pid))


def cotizar(p, l):
    if (not PE.permitido(p) or not PE.edificio(p, l) or not comercial(p, l) or PE.propio(p, l.id)
            or p.sis.herencias_hogares.ajena(l.id) or p.sv_dueno(l)):
        return None
    vendedor = titular(p, l)
    if vendedor is None:
        if l.tipo == "negocio" or l.tipo in negocio_legalidad.TIPOS or locales.sin_dueno(p, l) or sin_suplente(p, l):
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
        recuperar_regalo._recuperar(p, l, vendedor[1], 0, tramitar=False)
        PL.traspasar(p, l, 0, vendedor)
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
    miembro = PL.miembro_titular(p, vendedor)
    separada = PL.rechaza(p, vendedor)
    pregunta = tr("¿Pagar {euros} euros a {nombre} por {negocio}?").format(
        euros=coste, nombre=nombre, negocio=l.nombre)
    planta = tr("¿Pagar {euros} euros por la planta baja de {negocio}? {nombre} conservará su negocio arriba sin trabajar para ti.").format(
        euros=coste, nombre=nombre, negocio=l.nombre)
    if miembro:
        pregunta += " " + PL.resumen(dict(nombre=miembro["nombre"], decision=PL.preferencia(p, l, vendedor, miembro)))
    elif separada:
        pregunta = planta
    app, j, cuerpo, mundo = p.app, p.j, ciclo_vida.cuerpo(p), p.mundo

    def padre():
        return menu_padre() if remoto else menu_padre

    def vigente():
        if (not app.pila or app.pila[-1] is not padre() or p.j is not j
                or p.mundo is not mundo or ciclo_vida.cuerpo(p) is not cuerpo):
            return False
        actual = cotizar(p, l)
        if (actual != oferta or actual[0][1] is not vendedor[1] or PL.rechaza(p, vendedor) != separada
                or PL.miembro_titular(p, vendedor) is not miembro):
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
    if not separada and not miembro:
        ops.append(Opcion(tr("Comprar solo la planta baja y conservar el negocio de arriba"), lambda: abrir(True), ayuda=planta))
    return ops
