"""El expediente de Monteferro sigue a cada persona aunque cambie de apodo o de banda."""
from . import nucleo_estado as NE


def clave(ident):
    return "prision:" + str(ident)


def expediente(p, ident):
    vida = getattr(p.j, "ciclo_vida", None) or {}
    return vida.get("sociales", {}).get(clave(ident), {})


def registro(p, ficha):
    from . import ciclo_vida as C
    k = clave(ficha["id"])
    registros = C.estado(p)["sociales"]
    if k not in registros:
        reglas = next((x for x in p.datos.get("prision_prologo", ()) if x.get("id") == "condena"), {})
        registros[k] = dict(id=k, nombre=ficha["nombre"], genero=ficha["genero"],
                            cuerpo=C.nuevo_cuerpo(p, edad=float(reglas.get("edad_presos", 30)), ident=k), muerto=False)
    r = registros[k]
    miembro = NE.miembros(p).get(k)
    if (miembro and NE.local(p) and miembro.get("id") == k
            and miembro.get("cuerpo") == miembro.get("vida", {}).get("id")
            and r["cuerpo"]["id"] in (miembro.get("cuerpo"), *miembro.get("cuerpos", ()))):
        r["cuerpo"] = miembro["vida"]
    return r


def del_nucleo(p, ident):
    r = expediente(p, ident)
    return bool(r and NE.miembro(p, r))


def disponible(p, ident):
    r = expediente(p, ident)
    c = r.get("cuerpo", {})
    if any(f.get("muerto") or f.get("desaparecido") for f in (r, c)):
        return False
    # El contacto que ya se incorporó a la plantilla de fuera no ocupa otra celda.
    if any(f.get("preso_id") == ident for f in (p.j.banda_gente or ()) if isinstance(f, dict)):
        return False
    escena = getattr(p, "_combate_interior", None)
    return not any(getattr(q, "prision_id", None) == ident and
                   (q.muerto or getattr(q, "desaparecido", False) or q.salud <= 0)
                   for q in getattr(escena, "gente", ()))


def ficha(p, x):
    """Las definiciones globales se comparten entre partidas y nunca se modifican."""
    if x is None or not disponible(p, x["id"]):
        return None
    if del_nucleo(p, x["id"]):
        return dict(x, banda="", oficio="" if x["oficio"] == "banda" else x["oficio"])
    return x


def baja(p, registro, cuerpo, fuera_de_escena=False):
    """Cierra las otras vistas de la misma persona sin repetir muerte, botín ni delitos."""
    if not str(registro.get("id", "")).startswith("prision:"):
        return
    ident = registro["id"].removeprefix("prision:")
    d = getattr(p.j, "justicia", None) or {}
    if ident in d.get("contactos", ()):
        d["contactos"] = [i for i in d["contactos"] if i != ident]
    preso = d.get("preso")
    if preso and preso.get("celda") == ident:
        preso["celda"] = ""
    cc = (getattr(p.j, "social_foro", None) or {}).get("carcel") or {}
    for campo in ("favor", "quedada", "soplo"):
        if (cc.get(campo) or {}).get("id") == ident:
            cc[campo] = None
    escena = getattr(p, "_combate_interior", None)
    contexto = getattr(escena, "_contexto", None)
    exterior = contexto[0] if contexto else {}
    gente = list(getattr(escena, "gente", ())) + list(p.personas) + list(exterior.get("personas", ()))
    for v in list(p.vehiculos) + list(exterior.get("vehiculos", ())):
        gente.extend(getattr(v, "pasajeros", ()))
    for q in gente:
        if NE.identidad(p, q) == cuerpo["id"] or getattr(q, "prision_id", None) == ident:
            q.ciclo_vida = cuerpo
            q.muerto, q.salud = True, 0.
    if fuera_de_escena:
        puesto = next((f for f in p.j.banda_gente if f.get("preso_id") == ident), None)
        if puesto is not None and not NE.banda(p, puesto):
            p.fun_caido(puesto, avisar=False)
            p.j.banda = max(0, p.j.banda - 1)
            p.banda_quitar_ficha(puesto["id"])


def alta_banda(p, x, puesto):
    """El puesto ordinario recupera la vida de la cárcel, sin darle protección del núcleo."""
    if puesto is None or not NE.local(p):
        return
    from . import necesidades_npc as N
    r = registro(p, x)
    puesto["preso_id"] = x["id"]
    cuerpo = dict(r.pop("fisico", {}), ciclo_vida=r["cuerpo"])
    for campo in ("necesidades_mapa", "necesidades_lugar", "necesidades_npc"):
        cuerpo.pop(campo, None)
    N._estado(p)["miembros"][str(puesto["id"])] = {
        "cuerpo": cuerpo, "salud": r.get("salud", 50.), "arma": r.get("arma")}
