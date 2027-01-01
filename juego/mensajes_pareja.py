"""El aviso de las noticias sigue a su remitente, incluso fuera del móvil."""
from . import amistades, identidad_prision as IP, nucleo_estado as NE
from .i18n import tr
from .menus import Menu, Opcion


def nombre(p, pid, base=""):
    """Etiqueta por identidad. Una amistad del núcleo no implica ser pareja."""
    r = p.j.relaciones.get(pid) or {}
    if not _pareja(p, pid, r):
        return base or p.nombre_social(pid)
    pers = p.persona_social(pid) or r.get("contacto") or {}
    n = pers.get("nombre") or base or p.nombre_social(pid)
    if p.sis.amistades.es_conyuge(pid):
        g = pers.get("genero")
        if g == "m":
            return tr("{n}, tu esposa").format(n=n)
        if g == "h":
            return tr("{n}, tu esposo").format(n=n)
        return tr("{n}, tu cónyuge").format(n=n)
    return tr("{n}, tu pareja").format(n=n)


def _pareja(p, pid, r):
    return (isinstance(r, dict) and not r.get("sep") and r.get("estado") != "ex"
            and not r.get("parentesco") and amistades.es_pareja(p, pid))


def _vigente(p, pid):
    return (_pareja(p, pid, p.j.relaciones.get(pid)) and p.vida_sentimental()
            and p.persona_social(pid) is not None)


def _remitente(p):
    """Una sola alerta por subida, por turnos si hay varias parejas."""
    ids = [p.j.pareja] + sorted(k for k, r in p.j.relaciones.items() if k != p.j.pareja and _pareja(p, k, r))
    candidatos = [pid for pid in ids if _vigente(p, pid)]
    if candidatos:
        turno = p.j.reglas_mundo.veces.get("busqueda_y_pareja", 1) - 1
        return candidatos[turno % len(candidatos)]


def avisar(p, texto):
    pid = _remitente(p)
    if not pid:
        return
    movil = p.sis.movil
    r = p.j.relaciones[pid]
    if r.get("aviso_noticias"):
        movil.resuelta("reglas", r["aviso_noticias"], tr("Hay un mensaje más reciente."))
    ref = f"noticias:{p.j.reglas_mundo.veces.get('busqueda_y_pareja', 1)}:{pid}"
    r["aviso_noticias"] = ref
    r["dia_aviso_noticias"] = p.dia
    mensaje = texto.replace("{remitente}", nombre(p, pid))
    p.sis.avisador.avisar(mensaje, "contestar")
    if movil.activo():
        movil.peticion(mensaje, "reglas", ref)


def recuperar(p):
    """Un aviso antiguo solo se atribuye a una pareja que ya lo era en esa fecha."""
    dia = p.j.reglas_mundo.ultima.get("busqueda_y_pareja")
    pid = p.j.pareja
    r = p.j.relaciones.get(pid) if pid else None
    if (not isinstance(dia, int) or not r or r.get("aviso_noticias")
            or any(isinstance(f, dict) and f.get("dia_aviso_noticias") == dia for f in p.j.relaciones.values())):
        return
    desde = r.get("pareja_dia", r.get("boda_dia"))
    if not isinstance(desde, (int, float)) or desde > dia or not _vigente(p, pid):
        return
    original = tr("Un mensaje de tu pareja: «Dime que no eres tú lo de las noticias. Me estás asustando».")
    ref = f"noticias:anterior:{dia}:{pid}"
    for aviso in reversed(p.j.movil_vivo.notifs):
        if aviso.get("dia") != dia or not aviso.get("t", "").startswith(original):
            continue
        if aviso.get("accion") or aviso.get("hecha"):
            return
        plantilla = tr("Un mensaje de {remitente}: «Dime que no eres tú lo de las noticias. Me estás asustando».")
        r.update(aviso_noticias=ref, dia_aviso_noticias=dia)
        aviso.update(t=plantilla.format(remitente=nombre(p, pid)) + aviso["t"][len(original):],
                     accion=dict(sis="reglas", ref=ref), nivel="contestar", tipo="peticion")
        return
    # El aviso hablado puede no tener ficha en el móvil. La regla conserva el
    # día y el contador. No atribuirlo a ciegas si hay más de una pareja.
    if (p.j.reglas_mundo.veces.get("busqueda_y_pareja", 0) > 0
            and not any(k != pid and _pareja(p, k, f) for k, f in p.j.relaciones.items())):
        r.update(aviso_noticias=ref, dia_aviso_noticias=dia)


def _pendiente(p, pid):
    ref = (p.j.relaciones.get(pid) or {}).get("aviso_noticias")
    return ref if ref and _vigente(p, pid) else None


def responder(p, pid):
    ref = _pendiente(p, pid)
    if not ref:
        return ""
    p.j.relaciones[pid].pop("aviso_noticias")
    p.sis.movil.resuelta("reglas", ref, tr("Habéis hablado de las noticias."))
    return tr("Le cuentas a {n} lo que pasó. «Me preocupé al ver las noticias. Me alegra saber que estás a salvo».").format(n=nombre(p, pid))


def _ayuda():
    return tr("Hablad de lo que salió en las noticias. El aviso quedará contestado.")


def abrir(p, ref, al_resolver):
    pid = next((k for k, r in p.j.relaciones.items() if isinstance(r, dict) and r.get("aviso_noticias") == ref), None)
    if not pid or not ref or _pendiente(p, pid) != ref:
        return False

    def contestar():
        if p.app.pila and p.app.pila[-1] is m:
            p.app.cerrar(m)
            respuesta = responder(p, pid) if _pendiente(p, pid) == ref else ""
            if al_resolver:
                al_resolver()
            p.decir(respuesta or tr("Eso ya no espera respuesta."), True)

    m = Menu(p.app, nombre(p, pid), [
        Opcion(tr("Decir que estás a salvo"), contestar, ayuda=_ayuda()),
        Opcion(tr("Volver"), lambda: p.app.cerrar(m), ayuda=tr("Sin contestar: sigue en Por contestar."))])
    p.app.abrir(m)
    return True


def identidad(p, q):
    if q is None:
        return None
    conocido = getattr(q, "conocido", None) or {}
    datos = conocido.get("datos") or {}
    if getattr(q, "prision_id", None):
        return IP.clave(q.prision_id)
    return (getattr(q, "_vida_social_id", None) or (getattr(q, "ficha", None) or {}).get("contacto_id")
            or (datos.get("id") if conocido.get("tipo") == "social" else datos.get("social_id"))
            or (NE.ficha(p, q) or {}).get("social"))


def opciones(p, q, vigente, obtener_menu):
    pid = identidad(p, q)
    ref = _pendiente(p, pid)
    if not ref:
        return []

    def contestar():
        menu = obtener_menu()
        if not p.app.pila or p.app.pila[-1] is not menu or not vigente() or _pendiente(p, pid) != ref:
            return p.decir(tr("Eso ya no espera respuesta."), True)
        respuesta = responder(p, pid)
        menu.refrescar(False)
        p.decir(respuesta, True)

    return [Opcion(tr("Hablar de tu mensaje sobre las noticias"), contestar, ayuda=_ayuda())]
