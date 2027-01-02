"""La planta baja comparte ingresos. Cada planta alta pertenece a una persona concreta."""
from random import Random

from . import apoyo_economico as AE, ciclo_vida as C, contactos_vivos as CV, nucleo_estado as NE
from . import negocio_legalidad as NL, oferta_propietario as OP, patrimonio_epocas as PE, premisas_identidad as PI
from . import propietarios_contratados as PC, sucesion_laboral as SL
from .ajustes import Ajustes
from .i18n import tr
from .menus import Menu, Opcion

AJ = Ajustes("plantas_comerciales", {"obra_pct": 20},
             {"mostrador": ["pan", "manzanas", "agua_botella", "leche", "tomates"]})


def _datos(p, lid):
    return getattr(p.j, "empresa", {}).get(lid, {}).get("plantas", {})


def _crear(p, l):
    return p.hon_emp(l).setdefault("plantas", {"socios": {}, "altas": []})


def _identidad(vendedor):
    tipo, r, clave, _ = vendedor
    if tipo in ("regalo", "social"):
        return {"social_id": clave}
    if tipo in ("residente", "historia"):
        return {"vida_id": clave}
    if tipo == "conocido":
        return dict(clave[1])
    if tipo == "local":
        return {"vida_id": "titular:" + str(clave)}
    cuerpo = (r.get("cuerpo") or {}).get("ciclo_vida") or {}
    lid = r.get("lugar")
    return {"vida_id": r.get("vida_id") or cuerpo.get("id") or ("titular:" + str(lid) if lid else None)}


def miembro_titular(p, vendedor):
    return CV.del_nucleo(p, _identidad(vendedor)) if vendedor else None


def titular_nucleo(p, l):
    """Exige un título real antes de comprobar quién lo tiene. No busca por nombre."""
    if not NE.miembros(p) or not NE.local(p) or not OP.comercial(p, l) or PE.propio(p, l.id):
        return None
    vendedor = OP.titular(p, l)
    return vendedor if miembro_titular(p, vendedor) else None


def preferencia(p, l, vendedor, m):
    """Una misma persona mantiene su preferencia si se vuelve a consultar la oferta."""
    if (vendedor[1] or {}).get("rechaza_venta"):
        # Quería seguir dirigiendo el negocio antes de unirse al núcleo.
        return "encargado"
    return Random(f"{p.j.semilla}-traspaso-{l.id}-{m['id']}").choice(("encargado", "planta", "salir"))


def resumen(d):
    if d["decision"] == "encargado":
        texto = tr("{nombre} decidió quedarse al frente del negocio.")
    elif d["decision"] == "planta":
        texto = tr("{nombre} decidió abrir su propio negocio en una planta superior.")
    else:
        texto = tr("{nombre} decidió marcharse y sigue en tu núcleo.")
    return texto.format(nombre=d["nombre"])


def traspasar(p, l, coste, vendedor, *, separar=False):
    """El precio ya se cobró. Se abona una vez, con o sin empleo."""
    m = miembro_titular(p, vendedor)
    if m:
        decision = preferencia(p, l, vendedor, m)
        p.hon_emp(l)["decision_titular"] = dict(miembro=m["id"], nombre=m["nombre"], decision=decision)
        if decision == "salir":
            if vendedor[0] == "jefe":
                vendedor[1]["resuelto"] = "compra"
                _pagar_jefe(p, vendedor[1], vendedor[2], coste)
            else:
                OP.pagar_vendedor(p, l, vendedor, coste)
            return
        separar = decision == "planta"
    if separar:
        trasladar(p, l, coste, vendedor)
    else:
        PC.contratar(p, l, coste, vendedor)


def _pagar_jefe(p, r, clave, coste):
    r["dinero"] = r.get("dinero", 0) + coste
    r["precio_pagado"] = r.get("precio_pagado", 0) + coste
    r.pop("oferta", None)
    if p.j.contrato.get("sucesion_jefe") == clave:
        SL.cerrar_turnos(p, p.j.contrato)
        p.j.contrato = {}
    for q, registro in getattr(p, "_sucesion_actores", {}).items():
        if registro is r and getattr(q, "_sucesion_jefe", None) == clave:
            q.dinero = getattr(q, "dinero", 0) + coste


def rechaza(p, vendedor):
    """Una negativa anterior o una mala relación deja al titular su propio local."""
    tipo, r, _, _ = vendedor
    identidad = _identidad(vendedor)
    if not r or CV.del_nucleo(p, identidad):
        return False
    relacion = p.j.relaciones.get(identidad.get("social_id")) or {}
    return (bool(r.get("rechaza_venta") or r.get("hostil") or r.get("enemigo") or relacion.get("ofendido"))
            or r.get("quiere_vender") is False or (tipo == "regalo" and int(r.get("espera", 0) or 0) > p.dia)
            or (r.get("afinidad", 0) or 0) < 0 or (relacion.get("afinidad", 0) or 0) < 0)


def trasladar(p, l, coste, vendedor):
    """La compraventa ya se cobró. El título superior no es un contrato de trabajo."""
    tipo, r, clave, nombre = vendedor
    identidad = _identidad(vendedor)
    altas = _crear(p, l)["altas"]
    puesto = dict(tipo_titular=tipo, clave_titular=clave, nombre=nombre or l.nombre,
                  identidad=identidad, ventas=0, ingresos=0, precio_venta=coste)
    m = CV.del_nucleo(p, identidad)
    if m:
        puesto["miembro"] = m["id"]
    if tipo == "jefe":
        r["planta_independiente"] = len(altas) + 1
        _pagar_jefe(p, r, clave, coste)
    else:
        OP.pagar_vendedor(p, l, vendedor, coste)
        if tipo == "local" and not m:
            puesto["saldo"] = coste
    altas.append(puesto)


def _miembro(p, puesto):
    return NE.miembros(p).get(puesto.get("miembro")) or CV.del_nucleo(p, puesto.get("identidad", {}))


def _nombre(p, puesto):
    return (_miembro(p, puesto) or {}).get("nombre") or puesto["nombre"]


def _pertenece(p, puesto, q):
    m = _miembro(p, puesto)
    if m:
        return NE.ficha(p, q) is m
    identidad = puesto.get("identidad", {})
    if identidad.get("vida_id"):
        return NE.identidad(p, q) == identidad["vida_id"]
    pid = getattr(q, "_vida_social_id", None) or (getattr(q, "ficha", None) or {}).get("contacto_id")
    return bool(pid and identidad.get("social_id") == pid)


def titular(p, lid, q):
    datos = _datos(p, lid)
    return any(_pertenece(p, x, q) for grupo in (datos.get("socios", {}).values(), datos.get("altas", ())) for x in grupo)


def cobrar_local(p, clave, n):
    """El comerciante sin actor conserva su saldo en su propia ficha hasta el próximo cobro."""
    m = NE.miembros(p).get("titular:" + str(clave))
    if m and n:
        fisico = AE._del_nucleo(p, m)
        bolsa = AE._cartera(fisico)
        if bolsa is None:
            m["saldo_comercial"] = m.get("saldo_comercial", 0) + n
        else:
            bolsa["dinero"] += n + m.pop("saldo_comercial", 0)
            if "dinero" in fisico:
                fisico["dinero"] = bolsa["dinero"]


def _abonar(p, lid, puesto, n):
    puesto["ingresos"] += n
    m = _miembro(p, puesto)
    if m:
        fisico = AE._del_nucleo(p, m)
        bolsa = AE._cartera(fisico)
        if bolsa is not None:
            bolsa["dinero"] += n + puesto.pop("saldo", 0)
            if "dinero" in fisico:
                fisico["dinero"] = bolsa["dinero"]
            return
    elif puesto.get("tipo_titular") == "jefe":
        _, jefe = PC.origen(p, p.lugares[lid])
        if jefe and jefe.get("id") == puesto["clave_titular"]:
            jefe["dinero"] = jefe.get("dinero", 0) + n
            return
    elif puesto.get("tipo_titular") in ("conocido", "residente", "regalo", "social", "historia"):
        OP.abonar_sueldo(p, puesto, n)
        return
    # Una persona de viaje o sin cuerpo conserva su caja hasta el siguiente cobro.
    puesto["saldo"] = puesto.get("saldo", 0) + n


def repartir(p, lid, n):
    """Parte del jugador. Se llama al cobrar, nunca al consultar el rendimiento."""
    socios = _datos(p, lid).get("socios")
    if not socios or n <= 0 or not NE.local(p) or not PE.propio(p, lid):
        return n
    parte = int(n) // (len(socios) + 1)
    if parte:
        for socio in socios.values():
            _abonar(p, lid, socio, parte)
    return n - parte * len(socios)


def elegir_npc(p, l, q):
    """El comprador conserva su preferencia durante el día y evita su propio puesto."""
    sede = NL.origen(p, l)
    if sede is None:
        return 0
    lid = sede.id
    altas = _datos(p, lid).get("altas")
    if not altas or not PE.propio(p, lid) or not NE.local(p):
        return 0
    candidatas = [i for i, x in enumerate(altas, 1) if not _pertenece(p, x, q)]
    if not candidatas or NE.miembro(p, q):
        return 0
    ficha = getattr(q, "ficha", None) or {}
    if not (q.hostil or getattr(q, "agresor", False) or ficha.get("ofendido")
            or (ficha.get("afinidad", 0) or 0) < 0 or (ficha.get("confianza", 1) or 0) <= 0):
        candidatas.append(0)
    ident = NE.identidad(p, q) or getattr(q, "necesidades_id", None) or q.nombre
    return Random(f"{p.j.semilla}-{p.dia}-{lid}-{ident}").choice(candidatas)


def venta(p, l, numero, importe):
    lid = NL.origen(p, l).id
    puesto = _datos(p, lid)["altas"][numero - 1]
    puesto["ventas"] += 1
    _abonar(p, lid, puesto, importe)
    return tr("{negocio}, planta {numero} de {nombre}").format(negocio=l.nombre, numero=numero, nombre=_nombre(p, puesto))


def _libre(p, l, m):
    d = _datos(p, l.id)
    return (CV.disponible_nucleo(p, m) and m["id"] not in d.get("socios", {})
            and not any(_miembro(p, a) is m for a in d.get("altas", ())))


def _activo(p, l):
    return (PE.permitido(p) and PE.edificio(p, l) and OP.comercial(p, l) and PE.propio(p, l.id))


def obra(p, l):
    return max(1, PE.precio(p, l) * AJ.entero("obra_pct") // 100)


def incorporar(p, l, m, coste=None):
    if not _activo(p, l) or not _libre(p, l, m):
        return False
    if coste is not None and (coste != obra(p, l) or not p.pagar_sin_fiar(coste)):
        return False
    puesto = dict(miembro=m["id"], nombre=m["nombre"], ingresos=0, ventas=0)
    datos = _crear(p, l)
    if coste is None:
        datos["socios"][m["id"]] = puesto
    else:
        datos["altas"].append(puesto)
    PE.recordar(p, l.id)
    return True


def _surtido(p, l):
    """Tienda de alimentación independiente o pequeño mostrador en las demás sedes."""
    surtido = [x for _, lista in p.surtido(l) for x in lista] or [p.producto(k) for k in AJ.lista("mostrador")]
    return [x for x in surtido if x and not p.agotado(l, x)]


def opciones(p, l, padre, *, remoto=False, puerta=None):
    if not _activo(p, l):
        return []
    app, jugador, mundo, cuerpo = p.app, p.j, p.mundo, C.cuerpo(p)

    def vigente(menu):
        return (app.pila and app.pila[-1] is menu and p.j is jugador and p.mundo is mundo
                and C.cuerpo(p) is cuerpo and _activo(p, l))

    def abrir():
        if not vigente(padre()):
            return

        def incorporar_a(m, coste):
            if vigente(menu) and incorporar(p, l, m, coste):
                menu.refrescar(False)
                p.decir(tr("{nombre} ya tiene su negocio en {lugar}.").format(nombre=m["nombre"], lugar=l.nombre), True)

        def comprar(numero, puesto, titulo):
            if not vigente(menu) or remoto:
                return

            def pagar(prod, precio):
                altas = _datos(p, l.id).get("altas", ())
                if (not vigente(mostrador) or numero > len(altas) or altas[numero - 1] is not puesto
                        or not PI.permite_compra(p, puerta) or NL.origen(p, puerta) is not l
                        or prod not in _surtido(p, l) or precio != p.precio_producto(l, prod)):
                    return
                if not p.encima_cabe():
                    p.decir(tr("No tienes espacio para llevar la compra."), True)
                    return
                if not p.pagar_sin_fiar(precio):
                    return
                p._meter(jugador.encima, p._lote_de(prod))
                jugador.stats["compras"] = jugador.stats.get("compras", 0) + 1
                jugador.stats["gastado_comida"] = jugador.stats.get("gastado_comida", 0) + precio
                venta(p, l, numero, precio)
                p.son("caja")
                mostrador.refrescar(False)
                p.decir(tr("Compras {producto} a {nombre} por {precio} euros.").format(
                    producto=prod["nombre"], nombre=_nombre(p, puesto), precio=precio), True)

            def productos():
                ops = []
                for prod in _surtido(p, l):
                    precio = p.precio_producto(l, prod)
                    ops.append(Opcion(tr("{producto}, {precio} euros").format(producto=prod["nombre"], precio=precio),
                                      lambda x=prod, n=precio: pagar(x, n), ayuda=p.producto_ayuda(prod)))
                return ops + [Opcion(tr("Volver"), lambda: app.cerrar(mostrador), ayuda=tr("Volver"))]

            mostrador = Menu(app, titulo, productos)
            app.abrir(mostrador)

        def filas():
            datos = _datos(p, l.id)
            nombres = [_nombre(p, s) for s in datos.get("socios", {}).values()]
            baja = tr("Planta baja, tu negocio") if not nombres else tr("Planta baja, en copropiedad con {nombres}").format(
                nombres=", ".join(nombres))
            ops = [Opcion(baja, lambda: app.cerrar(menu), ayuda=tr("Volver al menú principal de este negocio."))]
            decision = jugador.empresa.get(l.id, {}).get("decision_titular")
            if decision:
                ops.append(Opcion(resumen(decision), ayuda=tr("Plantas y copropiedad")))
            for i, puesto in enumerate(datos.get("altas", ()), 1):
                titulo = tr("Planta {numero}, {nombre}. Ventas: {ventas}. Ingresos: {euros} euros.").format(
                    numero=i, nombre=_nombre(p, puesto), ventas=puesto["ventas"], euros=puesto["ingresos"])
                accion = None if remoto else lambda n=i, x=puesto, t=titulo: comprar(n, x, t)
                ops.append(Opcion(titulo, accion, ayuda=tr("El titular recibe las ventas. Visita el edificio para comprar en esta planta.")))
            coste = obra(p, l)
            for m in NE.miembros(p).values():
                if _libre(p, l, m):
                    ops.append(Opcion(tr("Compartir la planta baja con {nombre}").format(nombre=m["nombre"]),
                        lambda x=m: incorporar_a(x, None),
                        ayuda=tr("El núcleo comparte contigo los ingresos de la planta baja a partes iguales.")))
                    ops.append(Opcion(tr("Construir una planta para {nombre} por {euros} euros").format(nombre=m["nombre"], euros=coste),
                        lambda x=m, n=coste: incorporar_a(x, n),
                        ayuda=tr("Paga una sola obra. Esta persona tendrá su propia tienda y conservará todas sus ventas.")))
            return ops + [Opcion(tr("Volver"), lambda: app.cerrar(menu), ayuda=tr("Volver"))]

        menu = Menu(app, tr("Plantas y copropiedad"), filas)
        app.abrir(menu)

    return [Opcion(tr("Plantas y copropiedad"), abrir,
        ayuda=tr("Elige dónde comprar, comparte tu negocio con el núcleo o construye plantas independientes."))]
