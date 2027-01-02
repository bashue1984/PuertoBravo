"""Invitaciones a la plantilla y a los titulares que permanecen tras una compra."""
from . import ciclo_vida as C, nucleo_estado as NE, oferta_propietario as OP
from . import titulos_comerciales as TC


def _empleado(p, mesa, l, f):
    """El nombre no es una clave. Dos trabajadores homónimos conservan sus fichas."""
    if not isinstance(f, dict) or not f.get("n") or f.get("muerto") or f.get("desaparecido"):
        return
    ident = f.get("vida_id")
    if ident:
        c = (NE.ficha(p, ident) or {}).get("vida")
        if not c:
            return  # No recrear un cuerpo perdido, fallecido o reencarnado.
    else:
        c = C.nuevo_cuerpo(p)
    mesa.invitar(c, f, f["n"], l.mapa, genero=f.get("g"))
    if NE.miembro(p, c):
        f["vida_id"] = c["id"]


def _titular(p, mesa, l, puesto):
    if (not isinstance(puesto, dict) or not puesto.get("nombre") or puesto.get("muerto")
            or puesto.get("desaparecido") or puesto.get("miembro") in NE.miembros(p)):
        return
    tipo, clave = puesto.get("tipo_titular"), puesto.get("clave_titular")
    k = puesto.get("identidad") or {}
    if tipo == "conocido" and isinstance(clave, (list, tuple)) and len(clave) == 2:
        k = k or dict(clave[1])
    pid = k.get("social_id") or (clave if tipo in ("social", "regalo") else None)
    if pid:
        mesa.social(pid)
        return
    ident = k.get("vida_id")
    if not ident:
        if tipo in ("residente", "historia"):
            ident = clave
        elif tipo == "local" or not tipo and not puesto.get("id"):
            ident = TC.FIJOS.get(l.id, "titular:" + l.id)
    if not isinstance(ident, str) or not ident or ident in mesa.vistos:
        return
    if ident.startswith("prision:"):
        if ident == "prision:chispas":
            OP.expediente_titular(p, ident)
        mesa.titular_en_prision(ident)
    elif ident in TC.FIJOS.values():
        r = OP.expediente_titular(p, ident)
        mesa.invitar(r["cuerpo"], r, puesto["nombre"], l.mapa, genero=r.get("genero") or ("m" if ident == "locutorio:encarna" else "h"))
    elif ident.startswith("titular:") or NE.miembro(p, ident):
        mesa.por_vida(ident, puesto, puesto["nombre"], l.mapa)


def invitar(p, mesa):
    """Incluir los turnos de cada sede propia, sin contratar ni desplazar a nadie."""
    j = p.j
    sedes = set(j.propiedades)
    sedes.update(k for k, r in j.locales.items() if r.get("modo") == "propio")
    for lid in sorted(sedes):
        l = p.lugares.get(lid)
        if not l:
            continue
        empresa, local = j.empresa.get(lid, {}), j.locales.get(lid, {})
        e = local if local.get("modo") == "propio" else empresa
        for puesto in empresa.get("plantas", {}).get("altas", ()):
            _titular(p, mesa, l, puesto)
        anterior = e.get("antiguo_propietario") or empresa.get("antiguo_propietario")
        if anterior:
            _titular(p, mesa, l, anterior)
        elif e.get("encargado") and not e.get("dueno_encargado"):
            _empleado(p, mesa, l, j.llamar_encargado.nombres.get(lid))
        n = max(0, int(e.get("emp", 0)))
        for f in j.negocios_vida.plantilla.get(lid, ())[:n]:
            _empleado(p, mesa, l, f)
