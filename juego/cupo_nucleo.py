"""Una plaza por identidad, en el mapa donde se aceptó la invitación."""
from . import nucleo_estado as NE
from . import estado_infancia, identidad_prision as IP, titulos_comerciales as TC

POR_MAPA = 16
MUNDIAL = 200
EXTRA = 32
LIMITES = (0, 1, 2, 4, 8, 12, 16, 24, 32, 48, 64, 96, 128, 200)


def limite(p):
    n = p.j.comunidad.nucleo.get("cupo_mapa")
    return n if type(n) is int and n in LIMITES else POR_MAPA


def mapa(p):
    escena = getattr(p, "_combate_interior", None)
    for k in (getattr(p, "_necesidades_mapa_exterior", None),
              getattr(getattr(escena, "l", None), "mapa", None), p.mundo.id):
        if isinstance(k, str) and k:
            return k.split("::interior::", 1)[0]
    return p.mundo.id


def _origen(p, m, vistas):
    """Una partida anterior solo conoce la última ubicación comprobable, no la del alta."""
    ident = m.get("cuerpo", m.get("id"))
    vida = getattr(p.j, "ciclo_vida", None) or {}
    if m.get("prision_id") and "mf_prision" in p.lugares:
        return p.lugares["mf_prision"].mapa
    for grupo, clave in (("familia", m.get("familia")), ("sociales", "social:" + str(m.get("social")))):
        r = vida.get(grupo, {}).get(clave) or {}
        if r.get("mapa") in p.mapas:
            return r["mapa"]
        l = p.lugares.get(r.get("lugar"))
        if l:
            return l.mapa
    if ident in vistas:
        return vistas[ident]
    # Si no quedan rastros, sí cuenta en el total mundial sin inventar una localidad.
    return "anterior"


def migrar(p):
    miembros = []
    for m in NE.miembros(p).values():
        if not isinstance(m, dict):
            continue
        if not m.get("mapa_alta"):
            miembros.append(m)
        if not m.get("plaza_mesa") and not m.get("plaza_fija") and plaza_fija(
                p, m.get("id"), m.get("familia"), m.get("social")):
            m["plaza_fija"] = True
            m.pop("plaza_infancia", None)
    if not miembros:
        return
    vistas = {}
    for mid, grupo in (getattr(p, "_necesidades_npc", None) or {}).get("mapas", {}).items():
        for r in grupo:
            cuerpo = r.get("cuerpo") if isinstance(r, dict) else None
            if isinstance(cuerpo, dict) and isinstance(cuerpo.get("ciclo_vida"), dict):
                ident = cuerpo["ciclo_vida"].get("id")
                if isinstance(ident, str):
                    vistas[ident] = mid.split("::interior::", 1)[0]
    for q in list(p.personas) + [a for v in p.vehiculos for a in (getattr(v, "pasajeros", None) or ())]:
        ident = NE.identidad(p, q)
        if ident:
            vistas[ident] = mapa(p)
    for m in miembros:
        m["mapa_alta"] = _origen(p, m, vistas)


def totales(p, lugar=None):
    aqui, total, extra = 0, 0, 0
    lugar = lugar or mapa(p)
    for m in NE.miembros(p).values():
        if not isinstance(m, dict) or m.get("plaza_mesa") or m.get("plaza_fija"):
            continue
        if m.get("plaza_infancia"):
            extra += 1
        else:
            total += 1
            aqui += m.get("mapa_alta") == lugar
    return aqui, total, extra


def _titular(p, ident, familiar, social):
    """Comprueba el título por ID. Un trabajo en la misma tienda no acredita al dueño."""
    if not ident and not familiar and not social:
        return False
    if social in TC.SOCIALES.values() or (isinstance(ident, str) and ident.startswith("social:")
                                         and ident[7:] in TC.SOCIALES.values()):
        return True
    if ident in TC.FIJOS.values():
        return True
    if isinstance(ident, str) and ident.startswith("titular:"):
        l = p.lugares.get(ident.removeprefix("titular:"))
        return bool(l and l.id not in TC.FIJOS and l.id not in TC.SOCIALES
                    and p.sis.patrimonio_epocas.comercial(l))
    for r in (p.j.trucos.get("vida") or {}).values():
        if not isinstance(r, dict) or r.get("negocio") not in p.lugares:
            continue
        k = r.get("titular_negocio") or {}
        if (ident and k.get("vida_id") == ident or familiar and k.get("familia_id") == familiar
                or social and k.get("social_id") == social):
            return True
    if not ident:
        return False
    for grupo in ("familia", "sociales", "residentes"):
        for f in (p.j.ciclo_vida or {}).get(grupo, {}).values():
            if ((f.get("cuerpo") or {}).get("id") == ident and any(
                    lid in p.lugares and p.sis.patrimonio_epocas.comercial(p.lugares[lid])
                    for lid in f.get("propiedades") or ())):
                return True
    for jefe in (p.j.honra or {}).get("sucesion_laboral", {}).values():
        if (isinstance(jefe, dict) and jefe.get("lugar") in p.lugares and not any(jefe.get(k)
                for k in ("resuelto", "muerto", "desaparecido", "empleo_temporal", "planta_independiente"))):
            vida = ((jefe.get("cuerpo") or {}).get("ciclo_vida") or {}).get("id")
            if ident in (jefe.get("vida_id"), vida, "laboral:" + str(jefe.get("id"))):
                return True
    return False


def plaza_fija(p, ident, familiar=None, social=None):
    """Los titulares y el reparto fijo de la prisión no restan plazas a los vecinos."""
    if isinstance(ident, str) and ident.startswith("prision:"):
        puesto = ident[8:]
        expediente = IP.expediente(p, puesto)
        fijo = IP.turno_guardia(p, puesto) is not None or any(
            r.get("id") == puesto for r in p.datos.get("presos", ()))
        if (fijo and not expediente.get("ingreso_modulo")
                and expediente.get("cuerpo", {}).get("id") == ident):
            return True
    return _titular(p, ident, familiar, social)


def historia(p, q=None, *, social=None, familiar=None, cuerpo=None):
    """El nombre mostrado, haber hablado o estar en una misión no prueban la identidad."""
    c = cuerpo or getattr(q, "ciclo_vida", None) or {}
    ident = c.get("id") if isinstance(c, dict) else None
    if ident in ("visita:marli", "locutorio:encarna") or getattr(q, "_tripulante_historia", False):
        return True
    if getattr(q, "tag", None) == "protagonista" and p.vp_otro_de(q):
        return True
    familiar = familiar or getattr(q, "_familia_id", None)
    for k in (ident, familiar):
        if isinstance(k, str) and k.startswith("infancia:") and k.rsplit(":", 1)[-1] in ("madre", "padre", "tutora"):
            return True
    conocido = getattr(q, "conocido", None) or {}
    if isinstance(conocido, dict) and conocido.get("tipo") == "social":
        social = (conocido.get("datos") or {}).get("id")
    ficha = getattr(q, "ficha", None)
    social = social or getattr(q, "_vida_social_id", None) or (ficha.get("contacto_id") if isinstance(ficha, dict) else None)
    if not social and isinstance(ident, str) and ident.startswith("social:"):
        social = ident[7:]
    if plaza_fija(p, ident, familiar, social):
        return True
    if not isinstance(social, str) or not social:
        return False
    return (social == "contacto_marli" or social.startswith("amistad_infancia:")
            or any(r.get("id") == social for r in p.datos.get("adultos", {}).get("personas", ())))


def plaza(p, q=None, *, social=None, familiar=None, cuerpo=None, mapa_mesa=None):
    """Nunca reserva al abrir el menú. La última comprobación se hace en el alta."""
    aqui, total, extra = totales(p, mapa_mesa)
    if aqui < limite(p) and total < MUNDIAL:
        return "ordinaria"
    if mapa_mesa is not None:
        return "mesa"
    if historia(p, q, social=social, familiar=familiar, cuerpo=cuerpo):
        return "historia"
    jugador = (getattr(p.j, "ciclo_vida", None) or {}).get("jugador", {})
    if (extra < EXTRA and estado_infancia.activa(p) and
            0 <= jugador.get("edad_dias", 18 * 365) < 18 * 365):
        return "infancia"
    return ""


def puede_socializar(p, q=None, *, social=None, familiar=None, preso=None, cuerpo=None):
    if not NE.local(p):
        return True
    if preso and cuerpo is None:
        cuerpo = IP.expediente(p, preso).get("cuerpo")
    if plaza(p, q, social=social, familiar=familiar, cuerpo=cuerpo):
        return True
    if NE.interlocutor(p, q) or (cuerpo and NE.miembro(p, cuerpo)) or (social and NE.contacto(p, social)):
        return True
    if familiar or preso:
        return any(isinstance(m, dict) and ((familiar and m.get("familia") == familiar)
                   or (preso and m.get("prision_id") == preso)) for m in NE.miembros(p).values())
    return False
