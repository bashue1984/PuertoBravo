"""Con qué localidades conecta cada una y por qué medios, y a cuáles no se puede llegar nunca.

Una localidad de un mod puede decir en sus datos:

- «oculta_hasta»: la misión que hay que acabar para que exista (localidades_mods.py la esconde hasta entonces);
- «conexiones_modo»: «todas», que es lo de siempre, también si falta; «mod», solo con las otras localidades del mismo mod;
  «solo», con ninguna más que las de la lista;
- «conexiones»: la lista de las localidades con las que conecta y por qué medios ([{"mapa", "medios"}]). Una localidad de la
  lista vale en cualquier modo, y solo por sus medios; sin medios, por todos.

Una conexión hace falta que la permitan las dos puntas. El mar no es una localidad con la que se conecte: es el camino de los
barcos, así que «barco» se mira entre la costa de la que se zarpa y aquella en la que se atraca.

Aquí solo hay cuentas sobre los mapas ya construidos (mundo.crear_mapas): las usan el juego y el comprobador del editor.
"""
MEDIOS = ("carretera", "a_pie", "autobus", "tren", "avion", "helicoptero", "barco")
MODOS = ("todas", "mod", "solo")
SIN_COSTA = ("mar", "recinto")          # los mapas que no son localidades


class Reglas:
    """Lo que una localidad dice de sus conexiones, ya leído. Lo que venga mal vale como si no estuviera."""

    def __init__(self, c):
        modo = str(c.get("conexiones_modo") or "todas").strip().lower()
        self.modo = modo if modo in MODOS else "todas"
        self.lista = {}
        for x in c.get("conexiones") if isinstance(c.get("conexiones"), list) else []:
            if not isinstance(x, dict) or not x.get("mapa"):
                continue
            medios = x.get("medios") if isinstance(x.get("medios"), list) else []
            buenos = {str(m) for m in medios if str(m) in MEDIOS}
            if medios and not buenos:
                continue                                         # solo medios que no existen: no dice nada de esa localidad
            self.lista[str(x["mapa"])] = self.lista.get(str(x["mapa"]), set()) | (buenos or set(MEDIOS))
        self.oculta_hasta = str(c.get("oculta_hasta") or "").strip()
        self.frase_descubrir = str(c.get("frase_descubrir") or "").strip()

    def limita(self):
        return self.modo != "todas" or bool(self.lista)

    def permite(self, mio, otro, medio):
        """¿Deja esta localidad (del mod `mio`) ir y venir de `otro` (un mapa) por ese medio?"""
        if otro.id in self.lista:
            return medio in self.lista[otro.id]
        if self.modo == "todas":
            return True
        return self.modo == "mod" and bool(mio) and getattr(otro, "de_mod", None) == mio


SIN_REGLAS = Reglas({})


def reglas(m):
    return getattr(m, "reglas", None) or SIN_REGLAS


def conecta(a, b, medio):
    """¿Dejan las dos localidades ir de una a otra por ese medio?"""
    return reglas(a).permite(getattr(a, "de_mod", None), b, medio) and reglas(b).permite(getattr(b, "de_mod", None), a, medio)


def medio_salida(l):
    return "a_pie" if l.get("a_pie") else "carretera"


def _todos(m):
    return (getattr(m, "lugares_todos", None) or m.lugares).values()


def destino(l, por_id):
    """El mapa al que lleva un lugar (salida, embarcadero o muelle): el del sitio donde apareces, o el que dice."""
    llega = por_id.get(l.get("a_lugar"))
    return llega.mapa if llega is not None else l.get("a_mapa")


def saltos_por_via(mapas, origen, destino_id):
    """Cuántas localidades hay que cruzar en tren para ir de una a otra: por donde van las carreteras, aunque el mod no deje
    usarlas en coche; y una, si alguna de las dos dice que se llega en tren y no hay carretera. None si no hay vía."""
    def vecinos(mid):
        return {l.get("a_mapa") for l in _todos(mapas[mid]) if l.tipo == "salida" and not l.get("a_pie")
                and l.get("a_mapa") in mapas and mapas[l.get("a_mapa")].tipo != "mar"}
    vistos, nivel, n = {origen}, {origen}, 0
    while nivel:
        n += 1
        nivel = {v for mid in nivel for v in vecinos(mid)} - vistos
        if destino_id in nivel:
            return n
        vistos |= nivel
    a, b = mapas[origen], mapas[destino_id]
    dicho = "tren" in reglas(a).lista.get(destino_id, ()) or "tren" in reglas(b).lista.get(origen, ())
    return 1 if dicho else None


def enlaces(mapas, ferris=(), con_reglas=True):
    """{localidad: {(otra, medio)}}: adónde se puede ir directamente desde cada una, con las paradas que hay de verdad.
    `ferris`, las líneas de ferry de los datos, con sus lugares de origen y de destino."""
    por_id = {l.id: l for m in mapas.values() for l in _todos(m)}
    tipos = {mid: {l.tipo for l in _todos(m)} for mid, m in mapas.items()}
    aerodromos = {mid for mid, m in mapas.items() if any(l.tipo == "aeropuerto" and l.get("aerodromo") for l in _todos(m))}
    out = {mid: set() for mid, m in mapas.items() if m.tipo not in SIN_COSTA}

    def poner(a, b, medio):
        if a != b and a in out and b in out and (not con_reglas or conecta(mapas[a], mapas[b], medio)):
            out[a].add((b, medio))
    costas = {}                                                  # {mar: las localidades a las que llevan sus muelles}
    for mid, m in mapas.items():
        if m.tipo == "mar":
            costas[mid] = {destino(l, por_id) for l in _todos(m) if por_id.get(l.get("a_lugar")) is not None}
    for a in out:
        for l in _todos(mapas[a]):
            hasta = destino(l, por_id)
            if l.tipo == "salida" and por_id.get(l.get("a_lugar")) is not None:
                poner(a, hasta, medio_salida(l))
            elif l.tipo == "embarcadero":
                for b in costas.get(hasta, ()):
                    poner(a, b, "barco")
        for b in out:
            if b == a or getattr(mapas[a], "epoca", None) != getattr(mapas[b], "epoca", None):
                continue
            if "estacion" in tipos[a] and "estacion" in tipos[b]:
                poner(a, b, "autobus")
            if "aeropuerto" in tipos[a] and "aeropuerto" in tipos[b]:
                poner(a, b, "avion")
            if tipos[a] & {"aeropuerto", "helipuerto"} and "helipuerto" in tipos[b] or "helipuerto" in tipos[a] and b in aerodromos:
                poner(a, b, "helicoptero")
            if "tren" in tipos[a] and "tren" in tipos[b] and saltos_por_via(mapas, a, b):
                poner(a, b, "tren")
    for x in ferris:
        a, b = (por_id.get(x.get(k)) for k in ("origen", "destino")) if isinstance(x, dict) else (None, None)
        if a is not None and b is not None:
            poner(a.mapa, b.mapa, "barco")
            poner(b.mapa, a.mapa, "barco")
    return out


def alcance(grafo, desde, sin=()):
    """Las localidades a las que se llega desde esas, en uno o más viajes, sin pasar por las de `sin`."""
    vistas = {m for m in desde if m in grafo and m not in sin}
    cola = list(vistas)
    while cola:
        for b, _ in grafo[cola.pop()]:
            if b not in vistas and b not in sin:
                vistas.add(b)
                cola.append(b)
    return vistas


# ====================================================================== lo que nunca se puede alcanzar (el comprobador)
def _mapa_del_lugar(mapas):
    return {l.id: mid for mid, m in mapas.items() for l in _todos(m)}


def _pide_hecha(m, hechas):
    alguna = m.get("requiere_alguna") or []
    grupos = [g.split() for g in alguna.split(";")] if isinstance(alguna, str) else [g if isinstance(g, list) else [g] for g in alguna]
    return all(r in hechas for r in m.get("requiere") or []) and all(any(r in hechas for r in g) for g in grupos if g)


def nunca(mapas, misiones, inicio, ferris=()):
    """{localidad: por qué} de aquellas a las que no se llega por mucho que se juegue, empezando en las de `inicio`. El porqué
    es «mision», si la misión que la descubre no se puede hacer antes de llegar a ella, o «camino», si no hay por dónde ir."""
    grafo = enlaces(mapas, ferris)
    donde = _mapa_del_lugar(mapas)
    por_id = {m["id"]: m for m in misiones if isinstance(m, dict) and m.get("id")}
    hechas = set()
    while True:
        ocultas = {mid for mid in grafo if reglas(mapas[mid]).oculta_hasta in por_id and reglas(mapas[mid]).oculta_hasta not in hechas}
        ocultas -= set(inicio)
        llega = alcance(grafo, inicio, ocultas)
        nuevas = set()
        for m in por_id.values():
            sitio = donde.get(m.get("lugar"))
            if m["id"] not in hechas and _pide_hecha(m, hechas) and (sitio in llega or sitio not in grafo):
                nuevas.add(m["id"])                              # en el mar o en un recinto se entra sin viajar a una localidad
        if not nuevas:
            return {mid: "mision" if mid in ocultas else "camino" for mid in grafo if mid not in llega}
        hechas |= nuevas
