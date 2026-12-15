"""Ámbitos de tipos y grupos de lugares, sin estado global por localidad.

Adaptación de Puerto Bravo de Héctor J. Benítez Corredera y colaboradores,
hxebolax/PuertoBravo, 2550d60e, CC BY-NC 4.0. Edición comunitaria.
"""
CAMPOS = ("mapas", "epocas", "perfil")
SUSTITUIR = "sustituir"
PRESENTE = 0                     # la época de hoy, en la lista «epocas»


def _textos(v):
    if isinstance(v, str):
        v = [v]
    return frozenset(str(x).strip() for x in v if str(x).strip()) if isinstance(v, (list, tuple)) else frozenset()


def anio(v):
    """Un año de la lista «epocas»: un número mayor que cero, o PRESENTE para «presente», 0 u «hoy». None si no vale."""
    if str(v).strip().lower() in ("presente", "hoy", "0"):
        return PRESENTE
    try:
        n = int(str(v).strip())
    except (TypeError, ValueError):
        return None
    return n if n > 0 else None


def de(x):
    """(localidades, épocas, perfil) de una entrada; vacíos si vale en todas."""
    if not isinstance(x, dict):
        return frozenset(), frozenset(), ""
    ep = x.get("epocas")
    ep = [ep] if isinstance(ep, (int, str)) and not isinstance(ep, bool) else ep
    anios = frozenset(a for a in (anio(e) for e in ep) if a is not None) if isinstance(ep, (list, tuple)) else frozenset()
    return _textos(x.get("mapas")), anios, str(x.get("perfil") or "").strip()


def tiene(x):
    m, e, p = de(x)
    return bool(m or e or p)


def clave(x):
    m, e, p = de(x)
    return tuple(sorted(m)), tuple(sorted(e)), p


def poner(lista, nuevo):
    """Un cambio en una localidad no sustituye a los grupos de las demás."""
    ident, alcance = nuevo.get("id"), clave(nuevo)
    for n, previo in enumerate(lista):
        if ident and isinstance(previo, dict) and previo.get("id") == ident and clave(previo) == alcance:
            lista[n] = nuevo
            return
    lista.append(nuevo)


def encaja(x, mapa, epoca, perfil):
    m, e, p = de(x)
    return (not m or mapa in m) and (not e or (epoca or PRESENTE) in e) and (not p or p == perfil)


def peso(x):
    """Lo concreta que es: localidad 4, perfil 2, época 1. La más concreta manda."""
    m, e, p = de(x)
    return 4 * bool(m) + 2 * bool(p) + bool(e)


def _llave(x):
    if isinstance(x, dict):
        return ("id", str(x["id"])) if x.get("id") else ("nombre", str(x["nombre"])) if x.get("nombre") else None
    return None


def fusionar(base, nuevo):
    """Una entrada con ámbito puesta sobre otra: los números y textos de la nueva mandan; sus listas se suman a las de la
    base, delante (lo que se lee como un solo valor, como el nombre del equipo, es el suyo; las fichas con el mismo id o
    nombre se sustituyen), o la sustituyen si trae «sustituir»."""
    out = dict(base or {})
    sustituir = bool(nuevo.get(SUSTITUIR))
    for k, v in nuevo.items():
        if k in CAMPOS or k == SUSTITUIR:
            continue
        viejo = out.get(k)
        if not isinstance(v, list) or not isinstance(viejo, list) or sustituir:
            out[k] = v
            continue
        llaves = {_llave(x) for x in v} - {None}
        out[k] = list(v) + [y for y in viejo if y not in v and _llave(y) not in llaves]
    return out


def resolver(lista, mapa=None, epoca=None, perfil=None):
    """Las entradas de una sección que valen en ese sitio, cada identificador ya mezclado con su ámbito."""
    if not isinstance(lista, list) or not any(tiene(x) for x in lista):
        return lista
    grupos, orden = {}, []
    for n, x in enumerate(lista):
        k = ("id", x["id"]) if isinstance(x, dict) and x.get("id") else ("pos", n)
        if k not in grupos:
            grupos[k] = []
            orden.append(k)
        grupos[k].append(x)
    out = []
    for k in orden:
        g = grupos[k]
        base = [x for x in g if not tiene(x)]
        aqui = sorted((x for x in g if tiene(x) and encaja(x, mapa, epoca, perfil)), key=peso)
        if not base and not aqui:
            continue
        if not aqui:
            out.append(base[-1])
            continue
        r = dict(base[-1]) if base else {}
        for x in aqui:
            r = fusionar(r, x)
        out.append(r)
    return out


def completa(d, seccion):
    """Los datos conservan los grupos de todas las localidades. Se eligen al abrir la lista."""
    return (d or {}).get(seccion)
