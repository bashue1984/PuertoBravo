"""Patrocinios locales. Solo el cierre de una competición mueve dinero, nunca una consulta."""
from . import espiritu_estado as E, estado_redes as R
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


def opcion(lista_p):
    return lista_p("patrocinios_juegos", tr("Patrocinios de juegos"),
                   {"no": tr("Sin patrocinio"), "festival": tr("Solo festival"),
                    "todos": tr("Festival y otras competiciones")},
                   tr("Al terminar, cobran los participantes, el personal, la comunidad y los canales de noticias y de deportes o juegos de radio y televisión. También puedes incluir las competiciones locales. Las prácticas y los abandonos no cobran."))


def _modo(p):
    cfg = getattr(p, "cfg", {})
    return getattr(cfg, "v", cfg).get("patrocinios_juegos", "festival")


def _archivo(p, crear=False):
    cuenta = R.cuenta(p)
    if crear and not isinstance(cuenta.get("patrocinios"), dict):
        cuenta["patrocinios"] = {}
    datos = cuenta.get("patrocinios")
    return datos if isinstance(datos, dict) else {}


def _suma(d, campo, n):
    actual = d.get(campo)
    d[campo] = (actual if type(actual) is int else 0) + n


def _sede(p, anio, aurora, municipio):
    if aurora:
        return "aurora", tr("Aurora"), None
    if anio is not None:
        return str(anio), tr("Año {n}").format(n=anio), None
    mundo = p.mapas[municipio] if municipio else R.localidad(p)
    return str(mundo.id), mundo.nombre, mundo.id


def _comunidad(p, mid, cantidad):
    # Reservar el presupuesto inicial de la alcaldía cuando aún no se ha celebrado la elección.
    if not mid:
        return
    from . import alcaldia
    localidad = alcaldia.loc_def(p, mid)
    if localidad:
        cargo = p.alc_l(mid)
        if cargo["arcas"] is None:
            cargo["arcas"] = int(localidad["presupuesto"] * alcaldia.AJ("arcas_dias"))
        cargo["arcas"] += cantidad


def _participante(p, rival, n):
    """Las amistades cobran en su propia ficha. Un homónimo no comparte los ingresos."""
    if not isinstance(rival, dict):
        return rival or tr("Participantes locales")
    ficha = rival.get("ficha")
    pid = rival.get("pid")
    if pid and pid in p.j.relaciones:
        _suma(p.j.relaciones[pid], "ingresos_juegos", n)
    elif ficha is not None and any(k is ficha for k in p.j.conocidos):
        _suma(ficha, "ingresos_juegos", n)
    return rival.get("nombre") or tr("Participantes locales")


def _reparto(resultado, canal, unidad, espectador):
    # Veinte partes exactas. Al invertir el resultado se invierte solo la prima de los dos lados.
    cuota = {"victoria": 5, "empate": 4, "derrota": 3}[resultado]
    return {"jugador": 0 if espectador else cuota * unidad, "local": cuota * unidad if espectador else 0,
            "rival": (8 - cuota) * unidad, "personal": 2 * unidad, "comunidad": 4 * unidad,
            "radio_noticias": unidad, "tv_noticias": unidad, "radio_" + canal: 2 * unidad, "tv_" + canal: 2 * unidad}


def liquidar(p, nombre, resultado, *, deporte=True, rival=None, anio=None, aurora=False, festival=False,
             local=None, municipio=None):
    """Una llamada por final válido, desde la misma ruta que cierra la partida."""
    modo = _modo(p)
    if (modo != "todos" and not (festival and modo == "festival")
            or resultado not in ("victoria", "empate", "derrota") or not E.local(p)
            or not hasattr(p.j, "redes") or (not local and not E.puede_actuar(p))):
        return ""
    canal = "deportes" if deporte else "juegos"
    sede, donde, mid = _sede(p, anio, aurora, municipio)
    archivo = _archivo(p, True)
    cuenta = archivo.setdefault("sedes", {}).setdefault(sede, {})
    # La audiencia de la sede crece con sus diez primeras competiciones.
    unidad = (5 if deporte else 4) + min(5, cuenta.get("eventos", 0) // 2)
    pagos = _reparto(resultado, canal, unidad, bool(local))
    _comunidad(p, mid, pagos["comunidad"])
    if pagos["jugador"]:
        p.dar_dinero(pagos["jugador"])
    nombre_rival = _participante(p, rival, pagos["rival"])
    # Onda Brava recibe los derechos de radio de su ciudad si el estudio pertenece al protagonista.
    if mid in p.mapas and "pb_emisora" in p.mapas[mid].lugares and "pb_emisora" in p.j.propiedades:
        _suma(p.j.cajas, "pb_emisora", pagos["radio_noticias"] + pagos["radio_" + canal])
    for resumen in (cuenta, archivo.setdefault("totales", {})):
        _suma(resumen, "eventos", 1)
        for k, n in pagos.items():
            _suma(resumen, k, n)
    if local:
        equipos = archivo.setdefault("equipos", {})
        _suma(equipos, local, pagos["local"])
        _suma(equipos, nombre_rival, pagos["rival"])
    registro = dict(nombre=nombre, lugar=donde, resultado=resultado, local=local, rival=nombre_rival,
                    canal=canal, pagos=pagos, dia=p.dia, numero=archivo["totales"]["eventos"])
    for clave in ("noticias", canal):
        lista = archivo.setdefault(clave, [])
        lista.insert(0, registro)
        del lista[12:]
    if local:
        return ""
    return tr("Patrocinio. Cobras {p}. La comunidad recibe {c}.").format(
        p=euros(pagos["jugador"]), c=euros(pagos["comunidad"]))


def _titular(r):
    pagos = r["pagos"]
    if r["local"]:
        texto = tr("{nombre}. {a} cobra {p} y {b} cobra {q}.").format(
            nombre=r["nombre"], a=r["local"], b=r["rival"], p=euros(pagos["local"]), q=euros(pagos["rival"]))
    else:
        fin = {"victoria": tr("Victoria."), "derrota": tr("Derrota."), "empate": tr("Empate.")}
        texto = tr("{nombre}. {fin} Tu parte, {p}. {b}, {q}.").format(
            nombre=tr(r["nombre"]), fin=fin[r["resultado"]], b=r["rival"],
            p=euros(pagos["jugador"]), q=euros(pagos["rival"]))
    return tr("Día {dia}. {lugar}. {texto} Personal, {s}. Comunidad, {c}.").format(
        dia=r["dia"], lugar=r["lugar"], texto=texto, s=euros(pagos["personal"]), c=euros(pagos["comunidad"]))


def boletines(p, canal):
    """Noticias cubre ambos géneros. Los otros dos canales solo ven su propia especialidad."""
    if canal not in ("noticias", "deportes", "juegos") or _modo(p) == "no" or not E.local(p):
        return []
    return [_titular(r) + " " + tr("Derechos de este canal. Radio, {r}. Televisión, {t}.").format(
        r=euros(r["pagos"]["radio_" + canal]), t=euros(r["pagos"]["tv_" + canal])) for r in _archivo(p).get(canal, ())]

def _desglose(d):
    yield Opcion(tr("Total distribuido, {total}.").format(
        total=euros(sum(n for k, n in d.items() if k != "eventos"))))
    for k, nombre in (("jugador", tr("Tu parte")), ("local", tr("Equipos locales")),
                      ("rival", tr("Otros participantes")), ("personal", tr("Personal del evento")),
                      ("comunidad", tr("Comunidad anfitriona")),
                      ("radio_noticias", tr("Noticias de radio")), ("tv_noticias", tr("Noticias de televisión")),
                      ("radio_deportes", tr("Deportes en la radio")), ("tv_deportes", tr("Deportes en televisión")),
                      ("radio_juegos", tr("Juegos en la radio")), ("tv_juegos", tr("Juegos en televisión"))):
        if d.get(k):
            yield Opcion(nombre + ". " + euros(d[k]))


def ingresos(p, menu, anio, aurora):
    if _modo(p) == "no":
        return []

    def filas():
        archivo = _archivo(p)
        noticias = archivo.get("noticias")
        if not noticias:
            yield Opcion(tr("Termina una competición patrocinada para ver el reparto."))
            return
        r = noticias[0]
        yield Opcion(_titular(r))
        yield Opcion(tr("Último reparto"), lambda: mostrar(r["pagos"]))
        codigo, nombre, _ = _sede(p, anio, aurora, None)
        sede = archivo["sedes"].get(codigo)
        if sede:
            yield Opcion(tr("Ingresos en {lugar}, {n} eventos").format(
                lugar=nombre, n=sede["eventos"]), lambda: mostrar(sede))
        total = archivo["totales"]
        yield Opcion(tr("Todas las sedes, {n} eventos").format(n=total["eventos"]),
                     lambda: mostrar(total))
        if archivo.get("equipos"):
            yield Opcion(tr("Ingresos por equipo"), equipos)

    def equipos():
        p.app.abrir(Menu(p.app, tr("Ingresos por equipo"), lambda: [
            Opcion(n + ". " + euros(v)) for n, v in sorted(_archivo(p)["equipos"].items())]))

    def mostrar(d):
        p.app.abrir(Menu(p.app, tr("Ingresos"), lambda: _desglose(d)))

    def abrir():
        if menu.activa(menu):
            p.app.abrir(Menu(p.app, tr("Ingresos"), filas))

    return [Opcion(tr("Ingresos"), abrir,
                   ayuda=tr("Consulta el último reparto y los ingresos acumulados por sede y por canal. Escuchar un resultado no vuelve a pagarlo."))]
