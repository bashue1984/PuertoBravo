"""Una broma aceptada refuerza la amistad. Confesarse no inicia una relación."""
from . import contactos_vivos, familia_cuidados, identidad_prision, nucleo_estado, risa_personaje, tiempo_juntos, trato_privado
from .i18n import tr


def _contacto(p, q, datos):
    if datos is not None:
        return datos
    vida = q.ciclo_vida.get("id")
    if vida:
        return next((k for k in p.j.conocidos if k.get("vida_id") == vida and contactos_vivos.conocido(p, k)), None)


def _amistad(p, q, f, pid, familia, datos):
    """Conservar el vínculo por identidad, nunca por el nombre oído en la calle."""
    k = _contacto(p, q, datos)
    if (not pid and k is None and familia is None and not q.tag and q.tipo == "civil"
            and not getattr(q, "prision_id", None) and not getattr(q, "_familia_id", None)
            and f.get("confianza", 0) >= 30 and f.get("caracter") and f.get("nombre")):
        p.responder(q, "amistad")
        k = _contacto(p, q, None)
    r = p.j.relaciones.get(pid) if pid else None
    if r is not None and "afinidad" in r:
        tiempo_juntos._afinidad(p, pid)
    if getattr(q, "prision_id", None):
        p.jus_sumar_confianza(q.prision_id, 10)
    vistos = set()
    for registro in (f, q.ciclo_vida, k, r, familia):
        if registro is not None and id(registro) not in vistos:
            vistos.add(id(registro))
            for campo in ("amistad", "confianza", "afecto"):
                tiempo_juntos._subir(registro, campo)
    return r if r is not None else k if k is not None else q.ciclo_vida


def _confesion(p, q, f, pid, vinculo):
    modo = p.cfg["cosquillas_amor"]
    if (modo == "amistad" or not p.vida_sentimental() or vinculo.get("confesion_cosquillas")
            or not familia_cuidados.romance_permitido(p, q) or p.nivel_deterioro() >= 3
            or (nucleo_estado.ficha(p, q) or {}).get("familia")
            or f.get("calabazas") or f.get("ofendido") or f.get("solo_amigos")
            or vinculo.get("solo_amigos") or not trato_privado.contacto_disponible(p, q, f)):
        return False
    if pid and (p.sis.amistades.solo_amigos(pid) or p.sis.agresion_social.le_teme(pid)):
        return False
    genero = p.cfg["mi_genero"]
    if genero == "x":
        genero = p.j.genero
    otro = f.get("genero") or getattr(q, "genero", None)
    return (otro in ("h", "m") and p.me_atrae(otro)
            and (modo == "atraccion" or genero != otro))


def responder(p, q):
    """El subsistema ya ha vuelto a validar el lugar, la edad y la invitación."""
    f = getattr(q, "ficha", None) or {}
    conocido = getattr(q, "conocido", None) or {}
    social = conocido.get("tipo") == "social"
    datos = conocido.get("datos", {})
    pid = getattr(q, "_vida_social_id", None) or f.get("contacto_id") or (
        datos.get("id") if social else datos.get("social_id"))
    if not pid and getattr(q, "prision_id", None):
        pid = identidad_prision.clave(q.prision_id)
    familia = getattr(p, "_familia_actores", {}).get(q)
    if familia is None:
        familia = p.j.ciclo_vida.get("familia", {}).get(getattr(q, "_familia_id", None))
    vinculo = _amistad(p, q, f, pid, familia, None if social else datos or None)
    risa_personaje.efecto(p, lambda: p.son("risa", vol=.65), escena=getattr(p, "_combate_interior", None))
    if (familia is None and not datos.get("familia_id") and not vinculo.get("familia_id")
            and _confesion(p, q, f, pid, vinculo)):
        vinculo["confesion_cosquillas"] = True
        texto = tr("Te ríes hasta que se te saltan las lágrimas de alegría. «{n}, de verdad me he enamorado de ti».")
        if (pid and pid == p.j.pareja) or (trato_privado._perfil(f) and p._interes_mutuo(f)):
            texto += " " + tr("«Yo también siento lo mismo».")
        else:
            texto += " " + tr("«Me alegra que me lo cuentes. ¿Seguimos cultivando nuestra amistad primero?»")
        texto += " " + tr("Vuestra confianza y vuestro afecto se afianzan.")
    else:
        q._turno_cosquillas = p.j
        texto = tr("Te ríes con {n} y se afianza vuestra amistad. ¡Te toca! Pulsa punto y coma en doce segundos para devolverle las cosquillas.")
    p.decir(texto.format(n=q.nombre), True)
