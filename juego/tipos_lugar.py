"""Los tipos de lugar que declaran los datos y los mods (issue 174): qué menú abre un tipo nuevo y qué servicio es.

Un mod que trae una biblioteca de 1937 no tiene que hacerla pasar por un tipo del juego ni apuntar su identificador en
una lista global: declara su tipo en la sección «tipos_lugar» (vida.json, o su mod) y el juego lo trata como el del menú:

    {"tipo": "biblioteca_1937", "menu": "biblioteca", "servicio": "biblioteca", "prioridad": 10, "mapas": ["villa"], "epocas": [1937]}

- «menu»: el menú que abre. Un tipo del juego (tienda, bar, armeria, gimnasio...: TIPOS_DE_SERIE) o un servicio
  (biblioteca, universidad, estadio). Un lugar de ese tipo se comporta en todo como uno de ese tipo del juego: su menú, lo
  que vende, su sonido, sus atracos, lo que le llega al servidor.
- «servicio»: lo que es para el estadio, la universidad y la biblioteca (ciudad_viva.py). Sin él, el del menú si es un
  servicio. Un lugar cuyo tipo es tal cual «biblioteca», «universidad» o «estadio» es ese servicio sin declarar nada.
- «prioridad»: si varias entradas declaran el mismo tipo y encajan, manda la de más prioridad; a igualdad, la de ámbito
  más concreto (ambito.py), y a igualdad, la última que se carga.
- «mapas», «epocas» y «perfil»: como en cualquier entrada con ámbito, pero se miran la localidad del propio lugar, su
  época y su perfil (no donde estás): el tipo de un lugar no cambia mientras juegas.
- «surtido» y «carta»: lo que lleva un lugar de ese tipo si no dice el suyo (la clase de tienda de comida, la carta).
- «campos_requeridos»: los campos que tiene que tener cada lugar de ese tipo; si falta alguno, se avisa al cargar.
- «categoria»: el grupo de la lista de lugares donde salen (categorias_lugar.py). Sin él, el del tipo de su menú.

Al construir los mapas (mundo.crear_mapas) aplicar() pone a cada lugar su tipo del juego, y guarda el suyo en tipo_mod.
revisar() dice lo que no funcionaría (un menú que no existe, un lugar de un tipo que nadie conoce, un campo que falta), en
el informe de los mods: así el autor lo sabe en vez de encontrarse una descripción donde esperaba un menú.
Sin la tabla, se conservan los servicios de serie.

Adaptación de Puerto Bravo de Héctor J. Benítez Corredera y colaboradores,
hxebolax/PuertoBravo, 2550d60e, CC BY-NC 4.0. Edición comunitaria.
"""
from . import ambito
from .i18n import tr

SERVICIOS = ("biblioteca", "universidad", "estadio")
# Los tipos de lugar que el juego conoce: los del editor de mods y los que solo están en los datos del juego.
TIPOS_DE_SERIE = frozenset((
    "monumento", "casa", "negocio", "armeria", "tienda", "farmacia", "comida", "pizzeria", "hospital", "comisaria", "taller", "desguace",
    "casino", "bar", "taberna", "taxi", "carrera", "periodico", "banco", "loteria", "empenos", "pescaderia", "gimnasio", "ropa", "cine",
    "hotel", "concesionario", "nautica", "estacion", "salida", "embarcadero", "muelle", "helipuerto", "tranvia", "tren", "aeropuerto",
    "pesca", "protectora", "feria", "tesoro", "empleo", "academia", "ong", "club", "proveedor", "exportacion", "contrabando",
    "taller_armas", "escondite", "bolera", "club_deportivo", "apuestas", "coto", "joyeria", "ring", "galeria", "casa_pareja",
    "sede_banda", "base_rival", "centro_ocio", "trapero")) | frozenset(SERVICIOS)
DE_LUGAR = ("surtido", "carta")      # lo que un tipo pone a sus lugares si ellos no dicen otra cosa


def _num(v, serie=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return serie


def entradas(datos):
    return [x for x in (datos or {}).get("tipos_lugar") or [] if isinstance(x, dict) and str(x.get("tipo") or "").strip()]


def menu_de(e):
    """El menú de una entrada: el suyo, o el de su servicio."""
    return str(e.get("menu") or e.get("servicio") or "").strip()


def servicio_de(e):
    s = str(e.get("servicio") or "").strip()
    return s or (menu_de(e) if menu_de(e) in SERVICIOS else "")


def elegir(tabla, tipo, mapa, epoca=None, perfil=None):
    """La entrada que manda para un tipo en esa localidad, o None."""
    validas = [(n, e) for n, e in enumerate(tabla) if str(e.get("tipo")).strip() == tipo and ambito.encaja(e, mapa, epoca, perfil)]
    if not validas:
        return None
    return max(validas, key=lambda ne: (_num(ne[1].get("prioridad")), ambito.peso(ne[1]), ne[0]))[1]


def aplicar(mapas, datos):
    """Pone a los lugares de un tipo declarado su tipo del juego (el de su menú) y su servicio. Lo llama crear_mapas."""
    tabla = entradas(datos)
    servicios = {}
    for servicio in SERVICIOS:
        for tabla_vida in (datos or {}).get("vida_" + servicio, ()):
            if isinstance(tabla_vida, dict) and isinstance(tabla_vida.get("lugares"), list):
                for ident in tabla_vida["lugares"]:
                    servicios[str(ident)] = servicio
    for m in mapas.values():
        for l in (getattr(m, "lugares_todos", None) or m.lugares).values():
            if getattr(l, "tipo_mod", None) is not None:
                continue
            if l.id in servicios:
                l.servicio = servicios[l.id]
            if not tabla:
                continue
            e = elegir(tabla, l.tipo, m.id, getattr(m, "epoca", None), getattr(m, "perfil", None))
            if e is None:
                continue
            menu = menu_de(e)
            l.tipo_mod = l.tipo
            l.servicio = servicio_de(e) or servicios.get(l.id)
            l.categoria_mod = str(e.get("categoria") or "").strip() or None      # su grupo en la lista de lugares (categorias_lugar.py)
            if menu in TIPOS_DE_SERIE and menu not in SERVICIOS:
                l.tipo = menu
            elif menu in SERVICIOS:
                l.tipo = "monumento"                      # como el estadio, la universidad y la biblioteca de serie
            extra = {k: e[k] for k in DE_LUGAR if e.get(k) and not l.d.get(k)}
            if extra:
                l.d = dict(l.d, **extra)
            if not l.d.get("sonido"):
                l.sonido = sonido_de_tipo(l.tipo)


SONIDOS_TIPO = {
    "casa": "lugar_casa", "bar": "lugar_bar", "tienda": "lugar_tienda", "farmacia": "lugar_hospital",
    "comisaria": "lugar_comisaria", "hospital": "lugar_hospital", "armeria": "lugar_armeria",
    "periodico": "lugar_periodico", "pizzeria": "lugar_comida", "comida": "lugar_comida",
    "taxi": "lugar_taxi", "casino": "lugar_casino", "taller": "lugar_taller",
    "desguace": "lugar_taller", "negocio": "lugar_bar", "carrera": "lugar_taxi",
    "banco": "lugar_banco", "gimnasio": "lugar_gimnasio", "ropa": "lugar_tienda", "cine": "lugar_cine",
    "hotel": "lugar_casa", "concesionario": "lugar_taller", "nautica": "lugar_embarcadero",
    "estacion": "lugar_estacion", "embarcadero": "lugar_embarcadero", "muelle": "lugar_boya",
    "salida": "lugar_salida", "loteria": "lugar_tienda", "empenos": "lugar_banco", "pescaderia": "lugar_comida",
    "taberna": "lugar_bar", "pesca": "lugar_boya", "helipuerto": "lugar_helipuerto",
    "protectora": "lugar_protectora", "feria": "lugar_casino", "tesoro": "lugar_boya", "club": "lugar_club", "proveedor": "lugar_proveedor",
    "empleo": "lugar_empleo", "academia": "lugar_academia", "ong": "lugar_ong",
    "tranvia": "lugar_tranvia", "tren": "lugar_tren", "aeropuerto": "lugar_aeropuerto",
    "exportacion": "lugar_taller", "taller_armas": "lugar_taller",
}


def sonido_de_tipo(tipo):
    return SONIDOS_TIPO.get(tipo, "lugar_generico")


def servicio(l):
    """El servicio de un lugar (biblioteca, universidad o estadio) por su tipo declarado o su tipo tal cual; o None."""
    s = getattr(l, "servicio", None)
    if s:
        return s
    t = getattr(l, "tipo", None)
    return t if t in SERVICIOS else None


def revisar(datos):
    """Lo que no funcionaría de los tipos de lugar: frases para el informe de los mods."""
    avisos = []
    tabla = entradas(datos)
    for e in (datos or {}).get("tipos_lugar") or []:
        if isinstance(e, dict) and not str(e.get("tipo") or "").strip():
            avisos.append(tr("Tipos de lugar: hay una entrada sin tipo, y no vale para ningún lugar."))
    for e in tabla:
        menu, serv = menu_de(e), str(e.get("servicio") or "").strip()
        if menu not in TIPOS_DE_SERIE:
            avisos.append(tr("Tipos de lugar, «{tipo}»: el menú «{menu}» no existe en el juego, así que sus lugares solo dirían su descripción. "
                             "Elige un tipo del juego o un servicio (biblioteca, universidad o estadio).").format(tipo=e["tipo"], menu=menu or tr("sin menú")))
        if serv and serv not in SERVICIOS:
            avisos.append(tr("Tipos de lugar, «{tipo}»: el servicio «{servicio}» no existe; los que hay son biblioteca, universidad y estadio.").format(
                tipo=e["tipo"], servicio=serv))
    declarados = {str(e["tipo"]).strip() for e in tabla}
    epocas = {}
    for c in (datos or {}).get("mapas") or []:
        if not isinstance(c, dict):
            continue
        try:
            epocas[c.get("id")] = int(c.get("epoca") or 0) or None
        except (TypeError, ValueError):
            epocas[c.get("id")] = None
        for l in c.get("lugares") or []:
            if not isinstance(l, dict) or not l.get("tipo"):
                continue
            tipo = str(l["tipo"])
            if tipo not in TIPOS_DE_SERIE and tipo not in declarados:
                avisos.append(tr("El lugar «{lugar}» es de tipo «{tipo}», que el juego no conoce y ningún mod declara en Tipos de lugar: "
                                 "solo dirá su descripción.").format(lugar=l.get("nombre") or l.get("id"), tipo=tipo))
                continue
            e = elegir(tabla, tipo, c.get("id"), epocas[c.get("id")], str(c.get("perfil") or "").strip() or None) if tipo in declarados else None
            if e is None and tipo not in TIPOS_DE_SERIE:
                avisos.append(tr("El lugar «{lugar}» es de tipo «{tipo}», pero ninguna entrada de Tipos de lugar vale en su localidad o su época: "
                                 "solo dirá su descripción.").format(lugar=l.get("nombre") or l.get("id"), tipo=tipo))
            campos = (e or {}).get("campos_requeridos")
            falta = [str(k) for k in campos if l.get(str(k)) in (None, "", [], {})] if isinstance(campos, list) else []
            if falta:
                avisos.append(tr("El lugar «{lugar}», de tipo «{tipo}», no tiene {campos}, que su tipo pide.").format(
                    lugar=l.get("nombre") or l.get("id"), tipo=tipo, campos=", ".join(falta)))
    return avisos
