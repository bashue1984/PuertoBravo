"""El ámbito de los datos: de qué localidad, de qué época y de qué perfil es cada entrada (issues 173 y 176).

Cualquier entrada de una sección de los datos o de un mod puede decir dónde vale:

    {"id": "general", "mapas": ["new_calder"], "epocas": [1929], "perfil": "ley_seca", "sueldo": 4}

- «mapas»: las localidades (sus identificadores) donde vale. Sin la lista, o vacía, en todas.
- «epocas»: los años donde vale; «presente» (o 0) es la época de hoy. Sin la lista, en todas.
- «perfil»: un nombre que una localidad declara en su mapa («perfil» del mapa). Sin él, en todas.
- «sustituir»: con sí, las listas de esta entrada ocupan el sitio de las de la entrada general; sin él, se le suman.

Así varios mods de conversión total conviven: cada uno pone sus sueldos, precios, frases y listas para su localidad o su
época y, donde no dice nada, vale lo del juego. Cómo se elige, para cada identificador de una sección:

1. Se toma la entrada sin ámbito (la de siempre). Si no la hay y ninguna con ámbito encaja, el identificador no está aquí.
2. Encima se ponen las que encajan con dónde estás, de la menos concreta a la más concreta: época, perfil, perfil y
   época, localidad, localidad y época. Las listas se suman, con lo de la más concreta delante (o se sustituyen con
   «sustituir»), y los números y textos de la más concreta mandan.
3. Las entradas sin identificador que tienen ámbito valen solo donde encajan; las demás, siempre.

Esto se hace en un solo sitio, sobre los datos ya cargados: mundo.cargar_datos llama a preparar(), que guarda las listas
enteras de las secciones con ámbito y deja en los datos solo lo que vale aquí; y al cambiar de localidad la partida llama
(por epocas.situar) a situar(), que vuelve a elegir y, si algo cambia, reconfigura los módulos. Todo lo que lee los datos
(los Ajustes, cada configurar() y lo que mira p.datos al jugar: jornadas, tarifas, buenas acciones...) ve ya lo de aquí.
Sin entradas con ámbito no se hace nada: el juego de serie va igual y no gasta nada al cambiar de localidad.
"""

CAMPOS = ("mapas", "epocas", "perfil")
SUSTITUIR = "sustituir"
PRESENTE = 0                     # la época de hoy, en la lista «epocas»
# Lo que no es una tabla de ajustes ni una colección de entradas: las localidades, las misiones y lo que se construye con ellas.
FIJAS = frozenset(("mapas", "misiones", "armas", "objetos", "vehiculos", "carreras", "comidas", "personajes", "errores_mods", "capitulos"))
# Las secciones cuyas entradas ya usan «mapas» a su manera, al jugar (un pez de un río, un suceso de un pueblo, la caza de un
# coto, la gente buscada de un tablón, las llamadas de un taller) y la tabla de tipos de lugar, que mira la localidad del
# propio lugar (tipos_lugar.py): no se tocan aquí.
PROPIAS = frozenset(("sucesos", "peces", "presas_caza", "buscados", "llamadas_mecanico", "tipos_lugar"))

_ACTUAL = [None, None, None]     # localidad, época (None, la de hoy) y perfil de donde estás
_REG = {"datos": None, "completas": {}}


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


def clave(x, seccion=None):
    """Lo que distingue dos entradas con el mismo identificador: su ámbito. En las secciones que miran «mapas» a su manera
    y en las fijas (las misiones, las armas, los personajes...), nada: una entrada nueva sustituye a la vieja, como siempre."""
    if seccion in PROPIAS or seccion in FIJAS:
        return ()                                # una misión, un arma o un personaje con el mismo id es el mismo: se sustituye
    m, e, p = de(x)
    return tuple(sorted(m)), tuple(sorted(e)), p


def encaja(x, mapa, epoca, perfil):
    m, e, p = de(x)
    return (not m or mapa in m) and (not e or (epoca or PRESENTE) in e) and (not p or p == perfil)


def peso(x):
    """Lo concreta que es: localidad 4, perfil 2, época 1. La más concreta manda."""
    m, e, p = de(x)
    return 4 * bool(m) + 2 * bool(p) + bool(e)


def _llave(x):
    if isinstance(x, dict):
        return ("id", x["id"]) if x.get("id") else ("nombre", x["nombre"]) if x.get("nombre") else None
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


def preparar(d, propio=True):
    """Deja en los datos recién cargados lo que vale donde estás. Con propio (los datos con los que se juega), guarda las
    listas enteras para volver a elegir al cambiar de localidad; si no (el mundo que se manda a un servidor, que tiene
    todas las localidades), vale lo de todas: las entradas sin ámbito."""
    completas = {k: v for k, v in d.items() if k not in FIJAS and k not in PROPIAS and isinstance(v, list)
                 and any(isinstance(x, dict) and tiene(x) for x in v)}
    sitio = list(_ACTUAL) if propio else [None, None, None]
    for k, v in completas.items():
        d[k] = resolver(v, *sitio)
    if propio:
        _REG["datos"], _REG["completas"] = d, completas
    return completas


def actual():
    return tuple(_ACTUAL)


def completa(d, seccion):
    """La lista entera de una sección, con las entradas de todas las localidades y épocas: preparar() deja en los datos
    solo lo que vale donde estás, y quien mira otra localidad (la lista de lugares de otra) la vuelve a elegir para ella."""
    if d is not None and d is _REG["datos"] and seccion in _REG["completas"]:
        return _REG["completas"][seccion]
    return (d or {}).get(seccion)


def situar(mapa, epoca=None, perfil=None):
    """Estás en otra localidad (o en otra época, o en otro perfil). Si los datos tienen entradas con ámbito y lo que vale
    aquí cambia, se vuelve a elegir y se reconfigura cada parte del juego. Devuelve si se ha reconfigurado."""
    nuevo = [mapa, epoca, perfil or None]
    if nuevo == _ACTUAL:
        return False
    _ACTUAL[:] = nuevo
    d, completas = _REG["datos"], _REG["completas"]
    if d is None or not completas:
        return False
    cambia = False
    for k, v in completas.items():
        r = resolver(v, *nuevo)
        if r != d.get(k):
            d[k] = r
            cambia = True
    if cambia:
        from . import mundo                        # mundo importa este módulo al cargar los datos
        mundo.configurar_modulos(d)
    return cambia


def reiniciar():
    """Vuelve al sitio de partida, sin localidad (las pruebas, al acabar)."""
    _ACTUAL[:] = [None, None, None]
    _REG["datos"], _REG["completas"] = None, {}


def poner(lista, nuevo, seccion=None, choques=None):
    """Pone una entrada de un mod en su sección: sustituye a la que tiene el mismo identificador y el mismo ámbito, o se
    añade. Lo que sustituye lo apunta choques (choques_mods.py), que al acabar dice lo que se ha pisado sin querer."""
    ident = nuevo.get("id")
    c = clave(nuevo, seccion)
    pos = next((k for k, x in enumerate(lista) if ident and isinstance(x, dict) and x.get("id") == ident and clave(x, seccion) == c), None)
    if pos is None:
        lista.append(nuevo)
    else:
        lista[pos] = nuevo
    if choques is not None:
        choques.anotar(seccion, ident, c)


def poner_gente(lista, nuevo, fusion):
    """La gente de la calle de un mod: sin ámbito, se mezcla con la general (gente.fusionar_gente); con ámbito, queda aparte
    y se mezcla al jugar donde encaja."""
    if tiene(nuevo):
        lista.append(dict(nuevo, id=nuevo.get("id") or "general"))
        return
    pos = next((k for k, x in enumerate(lista) if not tiene(x)), None)
    if pos is None:
        lista.insert(0, fusion({}, nuevo))
    else:
        lista[pos] = fusion(lista[pos], nuevo)
