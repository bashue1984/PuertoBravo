"""Alertas locales. Las expediciones tienen su propio reloj y no consumen días del presente."""
from . import entorno_activo, estado_redes as ER, fauna_poblados, infraestructura_epocas as IE
from . import cadena_trofica, oficios_fauna
from . import conservacion_urbana as CU, riesgo_exterior as RE, siniestros_urbanos as SU, fuego_silvestre as FS
from .i18n import tr
from .menus import Menu, Opcion


METEOROS = ("tormenta", "calor", "huracan", "ventisca", "tornado", "inundacion", "sequia", "forestal", "matorral")
CADENA = {"tormenta": "inundacion", "huracan": "inundacion", "calor": "sequia", "terremoto": "tsunami"}
GLOBALES = ("glaciacion", "supererupcion")


def _activo(e):
    return (e.p.j is e.j and e.p.mundo is e.mundo and entorno_activo.fenomenos(e.p)
            and (IE._local(e) if e.anio is not None else e.fecha == ER.era(e.p)))


def _datos(e):
    return {f["id"]: f for f in e.p.datos.get("fenomenos_locales", ())
            if (f.get("id") not in ("forestal", "matorral") or CU.opcion(e.p, "incendios_campo"))
            and f.get("id") and f.get("nombre") and f.get("corte") in ("luz", "agua", "ambos", "ninguno")
            and type(f.get("duracion")) is int and 1 <= f["duracion"] <= 365
            and all(type(f.get(k)) is int and 0 <= f[k] <= 100 for k in ("cosecha", "perdida"))}


def _estado(e):
    return e.d.setdefault("riesgos", dict(ultimo=e.p.dia if e.anio is None else 0, placas=0, magma=0, alimento=100, ciclo=0))


def _reloj(e):
    return e.p.dia if e.anio is None else _estado(e)["ultimo"]


def _vigente(e):
    r = _estado(e)
    return r["actual"] if r.get("hasta", 0) > _reloj(e) and r.get("actual") in _datos(e) else ""


def _efectos(e, r):
    if e.anio is not None:
        faltan = sum(not IE.disponible(e, k) for k in IE.PUNTOS)
        nota = tr("Puntos inaccesibles en esta época, {n}.").format(n=faltan) if faltan else ""
    else:
        nota = ""
    if e.fecha < -300000:
        return nota
    notas = [nota] if nota else []
    if e.anio is None and not r.get("reparado"):
        if r.get("corte") == "ambos":
            notas.append(tr("Cortes de agua y electricidad."))
        elif r.get("corte") == "agua":
            notas.append(tr("Corte de agua."))
        elif r.get("corte") == "luz":
            notas.append(tr("Corte de electricidad."))
    if r.get("seguimiento") == "inundacion":
        notas.append(tr("Ve al lago para despejar el desagüe."))
    if r.get("seguimiento") == "hambruna":
        notas.append(tr("Para evitarla, dona pescado o carne de caza hasta el 60 %."))
    return " ".join(notas)


def aviso(e):
    if not _activo(e):
        return ""
    r, datos = _estado(e), _datos(e)
    actual = datos.get(_vigente(e))
    if actual:
        texto = tr("{nombre}. Alerta durante {n} días o turnos.").format(
            nombre=tr(actual["nombre"]), n=r["hasta"] - _reloj(e))
        if siguiente := datos.get(r.get("seguimiento")):
            texto += " " + tr("Riesgo posterior. {nombre}.").format(nombre=tr(siguiente["nombre"]))
        return (texto + " " + _efectos(e, r)).strip()
    if previo := datos.get(r.get("previsto")):
        return tr("Aviso para la próxima jornada. {nombre}.").format(nombre=tr(previo["nombre"]))
    return ""


def _dano(e, perdida):
    reservas = e.d.get("reservas", {})
    e._cubierta(-perdida if not reservas.get("selva") else -(perdida // 3))
    for k, f in e.fichas.items():
        if f["habitat"] == "selva" or reservas.get(f["habitat"]):
            continue
        n = e.actual(k)
        if n > 1:
            e.d["poblaciones"][k] = max(1, n - (n * perdida + 99) // 100)


def _avisar(e, texto):
    if e.anio is None and texto:
        e.p.po_noticia(texto)
        e.p.pe_apuntar("asunto_municipal", texto=texto, que="fenomenos")
        e.p.son("evento", cat="interfaz", vol=.4)
    return texto


def _global(e, clave, n):
    # Las demás localidades de la misma era comparten el enfriamiento. Las otras líneas temporales siguen en pausa.
    if e.anio is None:
        ER.cuenta(e.p).setdefault("clima_global", {})[str(e.fecha)] = dict(clave=clave, hasta=e.p.dia + n)
    else:
        _estado(e)["global"] = clave


def evento(e, clave, *, duracion=None, intensidad=1):
    """Aplica un impacto una sola vez. El siguiente eslabón queda anunciado antes de alcanzar al poblado."""
    if not _activo(e) or (clave == "supererupcion" and e.fecha > -300000) or (clave == "glaciacion" and e.fecha > -10000):
        return ""
    ficha = _datos(e).get(clave)
    if not ficha:
        return ""
    r, hoy = _estado(e), _reloj(e)
    if r.get("inicio") == hoy or _vigente(e) == clave:
        return ""
    blindaje = CU.protegida(e.p) if e.anio is None else IE.protegida(e.p, e.anio)
    protegido = not blindaje and fauna_poblados.proteger(e, clave)
    seguro = protegido or r.pop("plan", False)
    r.pop("previsto", None)
    r.pop("plan", None)
    r.update(actual=clave, inicio=hoy, hasta=hoy + (duracion or ficha["duracion"]), corte=ficha["corte"],
             reparado=blindaje, evacuado=False, seguimiento=CADENA.get(clave, ""), danos={})
    if clave in GLOBALES and not duracion:
        _global(e, clave, ficha["duracion"])
    if clave == "terremoto":
        r["placas"] = 0
    if clave in ("erupcion", "supererupcion"):
        r["magma"] = 0
    agua = {"calor": -12, "sequia": -30, "tormenta": 20, "huracan": 28, "inundacion": 40, "tsunami": 18}
    hielo = {"calor": -15, "ventisca": 12, "supererupcion": 25, "glaciacion": 50}
    r["nivel"] = max(0, min(100, r.get("nivel", 50) + agua.get(clave, 0)))
    r["hielo"] = max(0, min(100, r.get("hielo", 50) + hielo.get(clave, 0)))
    if blindaje:
        # Siguen la alerta, el tiempo, el movimiento geológico y el nivel del agua.
        return _avisar(e, aviso(e) + " " + tr("La protección del mapa evita los daños y los cortes."))
    divisor = 2 if seguro else 1
    r["alimento"] = max(0, r["alimento"] - ficha["cosecha"] // divisor)
    if clave == "hambruna":
        r["alimento"] = min(r["alimento"], 25)
    if e.fecha >= -300000 and r["alimento"] < 40 and clave not in (*GLOBALES, "hambruna") and not r["seguimiento"]:
        r["seguimiento"] = "hambruna"
    fauna = fauna_poblados.desplazamiento(e, clave) if e.fecha >= -300000 and clave != "hambruna" else ""
    _dano(e, ficha["perdida"] // divisor)
    if e.anio is not None:
        intensidad = intensidad if type(intensidad) is int and 1 <= intensidad <= 3 else 1
        r["danos"] = IE.desastre(e, clave, ficha["perdida"] * intensidad // divisor)
    elif clave in ("forestal", "matorral"):
        FS.natural(e.p, clave, seguro)
    elif clave not in ("sequia", "hambruna", "calor"):
        r["danos"] = SU.desastre(e.p, clave, ficha["perdida"] // divisor)
        if seguro:
            RE.refugio(e.p, [k for k in r["danos"] if not CU.salud(e.p, k)])
        else:
            RE.aviso(e.p, clave, r["danos"])
    texto = aviso(e)
    if r["danos"]:
        if e.anio is not None and intensidad > 1 and clave in ("forestal", "matorral"):
            texto += " " + tr("Intensidad del incendio, {n} de tres.").format(n=intensidad)
        texto += " " + tr("Daños en {n} puntos. Fuera de servicio, {total}.").format(
            n=len(r["danos"]), total=sum(not CU.salud(e.p, k, e.anio) for k in r["danos"]))
    if protegido:
        texto += " " + tr("Los animales avisaron a tiempo. Daños reducidos.")
    elif seguro:
        texto += " " + tr("El plan de emergencia reduce los daños.")
    _avisar(e, texto)
    return (texto + " " + fauna).strip()


def _avanzar(e, hoy):
    r = _estado(e)
    dias = hoy - r["ultimo"]
    if dias <= 0:
        return ""
    r["ultimo"] = hoy
    r["placas"] = min(100, r["placas"] + 3 * dias)
    r["magma"] = min(100, r["magma"] + 2 * dias)
    r["ciclo"] += dias
    if e.anio is None:
        global_ = ER.cuenta(e.p).get("clima_global", {}).get(str(e.fecha), {})
        if global_.get("hasta", 0) > hoy and r.get("actual") != global_["clave"]:
            return evento(e, global_["clave"], duracion=global_["hasta"] - hoy)
    if _vigente(e):
        return ""
    if (anterior := r.pop("actual", "")) in _datos(e):
        r.pop("global", None)
        siguiente = r.pop("seguimiento", "")
        if siguiente and not (siguiente == "hambruna" and r["alimento"] >= 60):
            return evento(e, siguiente)
        return _avisar(e, tr("Fin de la alerta de {nombre}.").format(
            nombre=tr(_datos(e).get(anterior, {}).get("nombre", anterior))))
    for clave in ("nivel", "hielo"):
        valor = r.get(clave, 50)
        r[clave] = max(50, valor - dias) if valor > 50 else min(50, valor + dias)
    r["alimento"] = min(100, r["alimento"] + 3 * dias)
    if (clave := r.pop("previsto", "")) in _datos(e):
        return evento(e, clave)
    if r["placas"] >= 100:
        r["previsto"] = "terremoto"
    elif r["magma"] >= 100:
        r["previsto"] = "erupcion"
    elif r["ciclo"] >= (10 if CU.opcion(e.p, "incendios_campo") else 12):
        datos = _datos(e)
        rotacion = [k for k in METEOROS if k in datos]
        if not rotacion:
            return ""
        r["ciclo"] = 0
        i = r.get("tiempo", sum(ord(c) for c in str(e.mundo.id)) + e.fecha) % len(rotacion)
        r["previsto"] = rotacion[i]
        r["tiempo"] = i + 1
    return _avisar(e, aviso(e))


def dia(e):
    if _activo(e) and e.anio is None:
        return _avanzar(e, e.p.dia)
    return ""


def paso(e, *, restaurado=None):
    if e.anio is not None and IE._local(e):
        IE.turno(e, restaurado)
        cadena_trofica.turno(e.p, e.anio)
        oficios_fauna.dia(e.p, e.anio)
        if _activo(e):
            return _avanzar(e, _reloj(e) + 1)
    return ""


def refugio(e):
    if not _activo(e):
        return ""
    r = _estado(e)
    if not _vigente(e):
        if r.get("plan"):
            return ""
        r["plan"] = True
        return tr("Plan preparado para la próxima alerta.")
    if r.get("evacuado"):
        return ""
    if e.anio is None:
        RE.refugio(e.p)
    r.update(evacuado=True, plan=True)
    r["alimento"] = min(100, r["alimento"] + 10)
    e._cubierta(4)
    return tr("Refugio abierto. Se recuperan víveres y parte del hábitat.")


def _parte(e):
    r = _estado(e)
    return tr("Tensión entre placas {s} %. Presión volcánica {v} %. Provisiones {a} %.").format(
        s=r["placas"], v=r["magma"], a=r["alimento"])


def _reparar(e):
    r = _estado(e)
    if not _activo(e) or not _vigente(e) or r["reparado"] or (r["corte"] == "ninguno" and not (e.anio is not None and r.get("danos"))):
        return ""
    if e.anio is not None:
        if not IE._local(e):
            return ""
        IE.restablecer(e, r)
    else:
        redes = set(CU.redes(e.p))
        for k in r.get("danos", {}):
            if k in redes and CU._leer(e.p).get("causas", {}).get(k) == "desastre":
                CU.reparar(e.p, k)
    r["reparado"] = True
    return tr("La brigada restablece las redes afectadas por la alerta.")


def _ayuda(e, k):
    r = _estado(e)
    if r["alimento"] == 100 or not e.bienes.get(k):
        return ""
    e.bienes[k] -= 1
    r["alimento"] = min(100, r["alimento"] + 25)
    if r.get("seguimiento") == "hambruna" and r["alimento"] >= 60:
        r["seguimiento"] = ""
    e._apoyo(1)
    return tr("Provisiones del poblado, {n} %.").format(n=r["alimento"])


def _plan(e, crear):
    r = _estado(e)
    if (not _vigente(e) and not r.get("plan")) or (_vigente(e) and not r.get("evacuado")):
        accion = (tr("Abrir un refugio") if _vigente(e)
                  else tr("Preparar el plan de emergencia"))
        yield crear(accion, lambda: refugio(e), tr("Protege ante el próximo impacto. Durante la crisis recupera diez puntos de provisiones."))


def _medir(e, k):
    r = _estado(e)
    if k == "montana":
        medida = tr("Tensión entre placas, {n} %.").format(n=r["placas"])
    elif k == "volcan":
        medida = tr("Presión bajo la caldera, {n} %.").format(n=r["magma"])
    elif k == "lago":
        medida = tr("Nivel del lago, {n} %. Nivel habitual, 50 %.").format(n=r.get("nivel", 50))
    else:
        medida = tr("Hielo en el fiordo, {n} %. Cubierta habitual, 50 %.").format(n=r.get("hielo", 50))
    return (medida + " " + aviso(e)).strip()


def _aliviar(e):
    r = _estado(e)
    if not _vigente(e) or r.get("seguimiento") != "inundacion":
        return ""
    r.update(seguimiento="", nivel=50)
    e._apoyo(1)
    return tr("El agua vuelve a su cauce. Evitas la inundación del poblado.")


def terreno(e, k, opcion_local):
    if not _activo(e) or k not in ("volcan", "lago", "montana", "polar"):
        return
    nombres = {
        "volcan": tr("Examinar la caldera"),
        "montana": tr("Seguir la falla"),
        "lago": tr("Medir el nivel del agua"),
        "polar": tr("Medir la capa de hielo"),
    }
    yield opcion_local(nombres[k], lambda: _medir(e, k),
                       tr("Consulta las tensiones del terreno y la alerta en curso."))
    if k == "lago" and e.fecha >= -300000 and _vigente(e) and _estado(e).get("seguimiento") == "inundacion":
        yield opcion_local(tr("Despejar el desagüe del lago"), lambda: _aliviar(e),
                           tr("Evita que el poblado se inunde cuando pase la tormenta."))
    yield from _plan(e, opcion_local)


def opcion(e, permiso=None):
    titulo = tr("Riesgos naturales y refugios")
    ayuda = tr("Sigue las alertas, prepara refugios, ayuda al poblado y restablece los suministros.")
    app = e.p.app

    def vigente():
        return (_activo(e) and e.valido() and app.pila and app.pila[-1] is menu
                and (permiso is None or permiso()))

    def crear(nombre, accion, texto):
        def ejecutar():
            if not vigente() or entrada not in menu.opciones:
                return
            aviso_local = accion()
            if vigente():
                menu.refrescar(False)
                if aviso_local:
                    e.p.decir(aviso_local, True)
        entrada = Opcion(nombre, ejecutar, ayuda=texto)
        return entrada

    def filas():
        r = _estado(e)
        yield Opcion(aviso(e) or tr("Sin alertas"), ayuda=ayuda)
        yield Opcion(_parte(e), ayuda=tr("Al llegar al cien por cien, la tensión entre placas anticipa un terremoto y la presión volcánica anuncia una erupción."))
        yield from _plan(e, crear)
        if (_vigente(e) and not r["reparado"] and (e.fecha >= -300000 or e.anio is not None)
                and (r["corte"] != "ninguno" or e.anio is not None and r.get("danos"))):
            yield crear(tr("Restablecer servicios"), lambda: _reparar(e),
                        tr("Soluciona cortes de esta alerta. Las averías normales necesitan mantenimiento."))
        if e.fecha >= -300000:
            if r["alimento"] < 100:
                for k, n in (("pescado", tr("Pescado")), ("carne_caza", tr("Carne de caza"))):
                    if e.bienes.get(k):
                        yield crear(tr("Donar una unidad. {nombre}").format(nombre=n),
                                    lambda k=k: _ayuda(e, k), tr("Entrega una unidad del almacén. Al alcanzar el 60 % evitas una hambruna anunciada."))

    def abrir():
        nonlocal menu
        if _activo(e) and e.valido() and (permiso is None or permiso() and app.pila and acceso in getattr(app.pila[-1], "opciones", ())):
            menu = Menu(app, titulo, filas)
            app.abrir(menu)

    menu = None
    acceso = Opcion(titulo, abrir, ayuda=ayuda)
    return acceso


def impacto_anunciado(p, descripcion, tipos):
    """Una alerta de la historia comparte la simulación del mapa sin pisar otra en curso."""
    if (not entorno_activo.fenomenos(p) or p.mundo.tipo in ("interior", "recinto", "mar")
            or descripcion not in tipos[:3]):
        return
    from . import ecologia_local
    e = ecologia_local.Paraje(p)
    if not _vigente(e):
        evento(e, ("tormenta", "inundacion", "forestal")[tipos.index(descripcion)])
