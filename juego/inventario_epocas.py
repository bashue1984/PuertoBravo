"""Un inventario de mano para las dos vidas de una misma línea temporal."""
import copy

from . import carga_epocas, ciclo_vida as C, doble_recompensa as R, legado_equipo, magia


def compartir(p, origen, destino, dia):
    """Opera en la copia provisional de ambas fichas, antes de activar la nueva.

    Las piezas empaquetadas ya no están aquí. El manifiesto, las cajas de las
    casas y los saldos personales siguen sus propias reglas. El motor guarda
    el combustible del propulsor en Partida, compartida por ambas vidas.
    """
    for clave in ("objetos", "sustancias"):
        bolsa = destino.setdefault(clave, {})
        for ident, n in list(origen.get(clave, {}).items()):
            if n <= 0 or (ident == "jetpack" and bolsa.get(ident)):
                continue
            bolsa[ident] = bolsa.get(ident, 0) + n
            del origen[clave][ident]
    for pieza in origen.get("encima", []):
        carga_epocas._caducidad(p, {"tipo": "producto", "datos": pieza}, {"dia": dia})
    for clave in ("mochila", "encima", "pescado"):
        destino.setdefault(clave, []).extend(origen.pop(clave, []))
        origen[clave] = []
    for clave in ("material", "paracaidas"):
        destino[clave] = destino.get(clave, 0) + origen.get(clave, 0)
        origen[clave] = 0
    for clave in ("mochila_grande", "equipo_buceo"):
        if origen.get(clave) and not destino.get(clave):
            destino[clave], origen[clave] = True, False
    # El inventario admite una ficha por modelo. Con dos ejemplares, cada
    # vida conserva el suyo con sus propios datos en vez de sobrescribirlo.
    equipo = destino["armas"]
    for ident, datos in list(origen["armas"].items()):
        if ident in ("punos", "pies") or ident in equipo:
            continue
        equipo[ident] = datos
        del origen["armas"][ident]
        for clave, vacio in (("arma", "punos"), ("arma_guardada", "")):
            if origen.get(clave) == ident:
                destino[clave], origen[clave] = ident, vacio


def _mejor(a, b, claves):
    for k in claves:
        n = R.numero(a.get(k), no_negativo=True)
        actual = R.numero(b.get(k, 0), no_negativo=True)
        if n is not None and actual is not None and n > actual:
            b[k] = a[k]


def _sumar(a, b):
    for k, n in list(a.items()):
        if isinstance(n, (float, int)) and not isinstance(n, bool) and n:
            b[k] = b.get(k, 0) + n
            del a[k]


def _armarios(p, a, b, dia):
    # Los armarios viajan con la casa. Dos armas del mismo modelo conservan toda la munición.
    for casa, armario in a.get("almacen", {}).items():
        otro = b.setdefault("almacen", {}).setdefault(casa, {})
        for k in ("objetos", "protecciones"):
            otro.setdefault(k, []).extend(armario.get(k, []))
        otro["dinero"] = otro.get("dinero", 0) + armario.get("dinero", 0)
        _sumar(armario.get("sust", {}), otro.setdefault("sust", {}))
        armas = otro.setdefault("armas", {})
        for ident, arma in armario.get("armas", {}).items():
            if ident in armas:
                equipo = armas[ident]
                equipo["reserva"] = equipo.get("reserva", 0) + arma.get("cargador", 0) + arma.get("reserva", 0)
            else:
                armas[ident] = arma
    a["almacen"] = {}
    for casa, alimentos in a.get("despensa", {}).items():
        for pieza in alimentos:
            carga_epocas._caducidad(p, {"tipo": "producto", "datos": pieza}, {"dia": dia})
        b.setdefault("despensa", {}).setdefault(casa, []).extend(alimentos)
    a["despensa"] = {}
    b.setdefault("dp_cuadra", {}).update(a.pop("dp_cuadra", {}))
    a["dp_cuadra"] = {}


def _bienes(a, b):
    # Los títulos y las rentas de los inmuebles ya viajan con patrimonio_epocas.
    for k in ("dinero", "banco"):
        n = max(0, a.get(k, 0))
        b[k] = b.get(k, 0) + n
        a[k] = a.get(k, 0) - n
    for k in ("acciones", "coste_acciones", "cajas"):
        _sumar(a.setdefault(k, {}), b.setdefault(k, {}))
    for casa, coches in a.get("garajes", {}).items():
        b.setdefault("garajes", {}).setdefault(casa, []).extend(coches)
    a["garajes"] = {}
    for lugar, hangar in a.get("hangares", {}).items():
        existente = b.setdefault("hangares", {}).get(lugar)
        if existente is None:
            b["hangares"][lugar] = hangar
        else:
            existente.setdefault("naves", []).extend(hangar.get("naves", []))
            existente["propia"] = existente.get("propia", False) or hangar.get("propia", False)
            existente["debe"] = existente.get("debe", 0) + hangar.get("debe", 0)
    a["hangares"] = {}
    b.setdefault("barcos", []).extend(a.pop("barcos", []))
    a["barcos"] = []


def _estudios(a, b):
    # No repetir el acto de graduación ni sus premios. Una carrera terminada prima sobre otra en curso.
    titulos = b.setdefault("titulos", {})
    for k, titulo in a.get("titulos", {}).items():
        antes = titulos.get(k, {})
        if not antes.get("ok") and (titulo.get("ok") or titulo.get("s", 0) > antes.get("s", 0)):
            titulos[k] = copy.deepcopy(titulo)
    origen, destino = a.get("universidad", {}), b.setdefault("universidad", {})
    graduados = destino.setdefault("graduados", [])
    for k in origen.get("graduados", []):
        if k not in graduados:
            graduados.append(k)
    progreso = destino.setdefault("progreso", {})
    for k, pr in origen.get("progreso", {}).items():
        if k not in progreso or (pr.get("asig", 0), pr.get("prep", 0)) > (
                progreso[k].get("asig", 0), progreso[k].get("prep", 0)):
            progreso[k] = copy.deepcopy(pr)
    actual = origen.get("carrera") or destino.get("carrera", "")
    destino["carrera"] = "" if actual in graduados else actual


def legado(p, origen, destino, dia, nuevo=False):
    """Opera solo sobre las copias de la transición. La historia y el parentesco pertenecen al cuerpo."""
    if nuevo:
        # La ficha recién creada trae dinero y un botiquín de cortesía.
        destino.update(dinero=0, banco=0, objetos={})
    magia.heredar(origen, destino)
    legado_equipo.mover(origen, destino)
    compartir(p, origen, destino, dia)
    _bienes(origen, destino)
    _armarios(p, origen, destino, dia)
    _estudios(origen, destino)
    _mejor(origen, destino, (k for k in R.ATRIBUTOS if k != "blindaje"))
    for k, claves in R.MAPAS.items():
        _mejor(origen.get(k, {}), destino.setdefault(k, {}), claves)
    _mejor(origen.get("hab", {}), destino.setdefault("hab", {}), origen.get("hab", {}))
    for clave in ("logros", "visitados", "barrios_vistos"):
        lista = destino.setdefault(clave, [])
        if isinstance(lista, list):
            lista.extend(x for x in origen.get(clave, []) if x not in lista)
    for pid, r in origen.get("relaciones", {}).items():
        otra = destino.get("relaciones", {}).get(pid)
        if (otra and (r.get("contacto") or {}).get("id") == pid and (otra.get("contacto") or {}).get("id") == pid
                and r["contacto"].get("nombre") == otra["contacto"].get("nombre")):
            _mejor(r, otra, ("amistad", "confianza", "afecto", "afinidad"))


def relevo(p, origen, destino):
    """El protagonista de relevo conserva sus misiones y su nombre. Sus posesiones se unen al legado."""
    vida = destino.setdefault("ciclo_vida", {})
    if not vida.get("v"):
        edad = destino.get("mente", {}).get("edad", 30)
        cuerpo = C.nuevo_cuerpo(p, edad)
        cuerpo.update(reloj_id=cuerpo["id"], marca=0., marca_salud=0.)
        vida.update(v=1, dia=p.dia, tiempo_edad=0., tiempo_salud=0., familia={}, sociales={},
                    nacimientos=[], jugador=cuerpo)
    for k in ("activos", "marcada", "avisado", "usos"):
        if k in origen["trucos"]:
            destino.setdefault("trucos", {})[k] = origen["trucos"][k]
    origen["trucos"]["activos"] = [i for i in origen["trucos"].get("activos", []) if i != "legado_epocas"]
    legado(p, origen, destino, p.dia)
    # Cada inmueble solo puede tener un protagonista propietario.
    for lid in origen.get("propiedades", []):
        if lid not in destino.setdefault("propiedades", []):
            destino["propiedades"].append(lid)
        for clave in ("muebles", "empresa", "alquiladas", "rehabilitaciones", "locales"):
            if lid in origen.get(clave, {}):
                destino.setdefault(clave, {})[lid] = origen[clave].pop(lid)
    origen["propiedades"] = []
