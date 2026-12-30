"""Volúmenes virtuales. Los archivos y los contratos solo existen en el guardado."""
from . import conservacion_urbana as CU, proveedores as red, redes_urbanas as R
from .formato import euros
from .i18n import tr


PERIODO = 30
CENTRO = "centro"
INTERNO = "interno:"


def activo(p):
    return R.disponible(p) and CU.opcion(p, "almacenamiento")


def precio_plan(p, f):
    return 0 if p.truco("servicios_personales_gratis") else f["precio"]


def catalogo(p):
    def valida(f):
        return (isinstance(f, dict) and isinstance(f.get("id"), str) and f["id"] and ":" not in f["id"]
                and isinstance(f.get("nombre"), str) and f["nombre"]
                and f.get("tipo") in ("unidad", "accesorio", "obra", "alquiler", "nube")
                and all(type(f.get(k)) is int and 0 <= f[k] <= 10**14 for k in ("precio", "kb", "kbps"))
                and f["precio"] > 0 and (f["tipo"] not in ("unidad", "nube") or f["kbps"])
                and (f["tipo"] in ("nube", "obra") or f["kb"]))
    return {f["id"]: f for f in p.datos.get("almacenamiento", ()) if valida(f)}


def tamano(kb):
    if kb is None:
        return tr("sin límite")
    for unidad, escala in (("TB", 10**9), ("GB", 10**6), ("MB", 1000)):
        if kb >= escala and not kb % escala:
            return f"{kb // escala} {unidad}"
    return f"{kb} KB"


def cuenta(p):
    return R.cuenta(p).setdefault("discos", {})


def centro(p):
    return R.zona(p).setdefault("centro_datos", {})


def volumen(p, clave):
    if clave == CENTRO:
        return centro(p)
    return cuenta(p).setdefault("volumenes", {}).setdefault(clave, {})


def ficheros(p, clave):
    return volumen(p, clave).setdefault("archivos", {})


def comprar(p, k):
    cuenta(p).setdefault("accesorios", []).append(k)


def comprado(p, k):
    return k in cuenta(p).get("accesorios", ())


def nube(f):
    return "nube:" + f["id"].split("_", 1)[0]


def capacidad(p):
    if centro(p).get("bastidor") and p.truco("almacenamiento_infinito"):
        return None
    return centro(p).get("bastidor", 0) * catalogo(p).get("bastidor", {}).get("kb", 0)


def fallo(p):
    c = centro(p)
    if not c.get("toma"):
        return tr("Falta la toma de agua de mar.")
    if not c.get("bastidor"):
        return tr("Faltan servidores.")
    if not p.truco("refrigeracion_infinita") and c.get("intercambiador", 0) * 2 < c["bastidor"]:
        return tr("Parada térmica. Instala más intercambiadores.")
    if not R.suministro(p, "luz"):
        return tr("Sin electricidad. Bombas y servidores parados.")
    if red.kbps(p) == 0:
        return tr("Sin conexión a Internet.")
    return ""


def construir(p, k):
    f = catalogo(p).get(k)
    if not activo(p) or not f or f["tipo"] != "obra" or not R.alcance(p, "costa"):
        return tr("Ve a la costa para construir.")
    c = centro(p)
    if k == "toma" and c.get("toma"):
        return tr("Ya está instalado.")
    if k != "toma" and not c.get("toma"):
        return tr("Falta la toma de agua de mar.")
    gratis = R.construir_gratis(p)
    if not gratis and not p.pagar(f["precio"]):
        return tr("No has podido pagar la instalación.")
    c[k] = c.get(k, 0) + 1
    if not gratis:
        p.pasar_horas(2)
    return tr("Instalación terminada. {nombre}.").format(nombre=tr(f["nombre"]))


def activos(p):
    hoy = R.fecha(p)
    return [x for x in centro(p).get("reservas", {}).values() if x["hasta"] > hoy]


def ocupado(p, clave):
    usado = sum(f["kb"] for f in ficheros(p, clave).values())
    if clave == CENTRO:
        usado += sum(x["kb"] for x in activos(p))
    return usado


def unidades(p, aparato):
    """El disco de cada equipo es independiente. Los periféricos viajan con la persona."""
    d = {INTERNO + aparato: (tr("Disco interno"), 512000000, 8000000)}
    fichas = catalogo(p)
    for k in cuenta(p).get("accesorios", ()):
        f = fichas.get(k)
        if f and f["tipo"] == "unidad":
            d["ext:" + k] = (tr(f["nombre"]), f["kb"], f["kbps"])
    for k, v in cuenta(p).get("volumenes", {}).items():
        if k.startswith("nube:") and "plan" in v:
            f = v["plan"]
            d[k] = (tr(f["nombre"]), f["kb"] or None, f["kbps"])
    if centro(p).get("bastidor"):
        d[CENTRO] = (tr("Tu centro de datos"), capacidad(p), fichas.get("bastidor", {}).get("kbps", 0))
    if p.truco("almacenamiento_infinito"):
        return {k: (n, None, v) for k, (n, _, v) in d.items()}
    return d


def acceso(p, clave, escribir=False):
    if not activo(p):
        return tr("Servicio no disponible.")
    if clave == CENTRO:
        return fallo(p)
    if clave.startswith("nube:"):
        if red.kbps(p) == 0:
            return tr("Sin conexión a Internet.")
        if escribir and volumen(p, clave).get("hasta", 0) <= R.fecha(p):
            return tr("Plan vencido. Puedes descargar tus archivos o renovar.")
    return ""


def contratar(p, k):
    f = catalogo(p).get(k)
    if not f or f["tipo"] != "nube" or not activo(p):
        return tr("Servicio no disponible.")
    clave = nube(f)
    motivo = acceso(p, clave)
    if motivo:
        return motivo
    v = volumen(p, clave)
    if v.get("hasta", 0) > R.fecha(p):
        return tr("Ya tienes un plan de esta empresa. Para cambiarlo, cancela la renovación y espera al vencimiento.")
    if f["kb"] and not p.truco("almacenamiento_infinito") and ocupado(p, clave) > f["kb"]:
        return tr("No queda espacio suficiente.")
    if precio_plan(p, f) and not p.pagar(f["precio"]):
        return tr("No se ha contratado el plan.")
    v.update(plan=dict(f), hasta=R.fecha(p) + PERIODO, renovar=True)
    return tr("Suscripción activa hasta el día {dia}. Renovación automática.").format(dia=v["hasta"])


def guardar(p, aparato, archivo):
    clave = INTERNO + aparato
    limite = unidades(p, aparato)[clave][1]
    if acceso(p, clave) or (limite is not None and ocupado(p, clave) + archivo["kb"] > limite):
        return tr("No queda espacio suficiente.")
    datos = cuenta(p)
    datos["numero"] = datos.get("numero", 0) + 1
    ficheros(p, clave)[str(datos["numero"])] = archivo
    return tr("Guardado en el disco interno. {nombre}.").format(nombre=archivo["nombre"])


def cotizar(p, aparato, origen, numero, destino):
    discos = unidades(p, aparato)
    if origen == destino or origen not in discos or destino not in discos or numero not in ficheros(p, origen):
        return tr("Archivo o unidad no disponible."), 0
    error = acceso(p, origen) or acceso(p, destino, True)
    if error:
        return error, 0
    if numero in ficheros(p, destino):
        return tr("Ya hay una copia en esa unidad."), 0
    kb = ficheros(p, origen)[numero]["kb"]
    limite = discos[destino][1]
    if limite is not None and ocupado(p, destino) + kb > limite:
        return tr("No queda espacio suficiente."), 0
    velocidades = [discos[c][2] for c in (origen, destino)]
    if any(c == CENTRO or c.startswith("nube:") for c in (origen, destino)):
        internet = red.kbps(p)
        if internet is not None:
            velocidades.append(internet)
    velocidad = min(velocidades)
    if velocidad <= 0:
        return tr("Servicio no disponible."), 0
    segundos = (kb * 8 + velocidad - 1) // velocidad
    return "", segundos


def copiar(p, aparato, origen, numero, destino, vigente):
    """La conexión, el espacio o la suscripción pueden cambiar al pasar la medianoche."""
    if not vigente():
        return ""
    args = (p, aparato, origen, numero, destino)
    error, segundos = cotizar(*args)
    if error:
        return error
    if segundos > 86400:
        return tr("La copia tardaría más de un día. Usa una conexión más rápida.")
    p.pasar_horas(segundos / 3600)
    if not vigente():
        return ""
    error, _ = cotizar(*args)
    if error:
        return error
    ficheros(p, destino)[numero] = dict(ficheros(p, origen)[numero])
    if segundos == 1:
        return tr("Copia completa en un segundo.")
    return tr("Copia completa en {segundos} segundos.").format(segundos=segundos)


def _renovar(p):
    for v in cuenta(p).get("volumenes", {}).values():
        if not v.get("renovar") or v["hasta"] > R.fecha(p):
            continue
        f = v["plan"]
        cuota = precio_plan(p, f)
        if p.j.dinero >= cuota:
            p.j.dinero -= cuota
            v["hasta"] = R.fecha(p) + PERIODO
            p.decir(tr("{nombre} renovado por {precio}.").format(nombre=tr(f["nombre"]), precio=euros(cuota)))
        else:
            v["renovar"] = False
            p.decir(tr("{nombre} vencido por falta de efectivo. Se conservan los archivos.").format(nombre=tr(f["nombre"])))


def _empresas(p, c, local, libre):
    """Las empresas externas reservan diez cuentas cada una al mismo precio unitario."""
    if not local or red.kbps(p, entidad=True) == 0:
        return 0
    ingreso, kb = 0, 10 * local["kb"]
    for l in CU.inmuebles(p):
        if libre < kb:
            break
        k = "empresa:" + l.id
        if (k in c["reservas"] or l.tipo not in ("tienda", "hotel", "farmacia", "banco", "taller")
                or l.id in p.j.propiedades or p.sis.comercio_local.es_dueno(l) or not CU.abierto(p, CU.edif(l.id))):
            continue
        c["reservas"][k] = dict(plan=local["id"], hasta=R.fecha(p) + PERIODO, kb=kb)
        libre -= kb
        ingreso += 10 * local["precio"]
    return ingreso


def dia(p):
    """Las copias de los vecinos reservan espacio real. Una cuota por persona y período."""
    if not activo(p) or not p.datos.get("almacenamiento"):
        return
    hoy, datos = R.fecha(p), cuenta(p)
    if datos.get("dia", -1) >= hoy:
        return
    datos["dia"] = hoy
    _renovar(p)
    if not CU.opcion(p, "clientes_nube"):
        return
    c = centro(p)
    if c.get("revision", -PERIODO) + PERIODO > hoy or red.kbps(p, entidad=True) == 0:
        return
    c["revision"] = hoy
    fichas = catalogo(p)
    planes = [f for f in fichas.values() if f["tipo"] == "nube"]
    c["reservas"] = {k: x for k, x in c.get("reservas", {}).items() if x["hasta"] > hoy}
    local = fichas.get("alojar") if c.get("alquilar") and not fallo(p) else None
    limite = capacidad(p)
    libre = (float("inf") if limite is None else limite - ocupado(p, CENTRO)) if local else 0
    clientes = datos["clientes"] = {k: x for k, x in datos.get("clientes", {}).items() if x["hasta"] > hoy}
    ingreso = 0
    for ident, q in red.clientes(p):
        if ident in clientes:
            continue
        efectivo = red.efectivo(p, q)
        presupuesto = min(efectivo // 10, efectivo - 50)
        opciones = [f for f in planes if f["precio"] <= presupuesto]
        if local and local["precio"] <= presupuesto and libre >= local["kb"]:
            opciones.append(local)
        if not opciones:
            continue
        velocidad = red.kbps(p, q)
        if velocidad == 0:
            continue
        # Los grandes patrimonios prefieren un plan sin límite. El resto compara por presupuesto.
        grandes = [f for f in opciones if not f["kb"]]
        opciones = grandes or opciones
        f = opciones[sum(map(ord, ident)) % len(opciones)]
        if not red.cobrar(p, q, f["precio"]):
            continue
        # Una hora de copia de seguridad, sujeta al plan y a la línea de la persona.
        tasa = f["kbps"] or fichas["bastidor"]["kbps"]
        copia = min(tasa, velocidad if velocidad is not None else tasa) * 3600 // 8
        clientes[ident] = dict(plan=f["id"], hasta=hoy + PERIODO, kb=f["kb"] or None,
                               usado=min(f["kb"], copia) if f["kb"] else copia)
        if f is local:
            c["reservas"][ident] = dict(clientes[ident])
            libre -= f["kb"]
            ingreso += f["precio"]
    ingreso += _empresas(p, c, local, libre)
    if ingreso:
        c["ingresos"] = c.get("ingresos", 0) + ingreso
        p.dar_dinero(ingreso, tr("Alojamiento de datos"))
