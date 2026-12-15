"""Las clasificaciones y el Salón de la Fama (issue 165): las tablas, las cuentas y lo que se dice.

- La clasificación local reúne las partidas guardadas de esta instalación (una por partida, la más reciente de sus
  ranuras) y, si estás jugando sin conexión, la partida de ahora. Va marcada como «Local, sin verificar» y nunca se sube a
  ningún sitio. Una partida con trucos, o con alguna de las opciones que la apartan (reglas_aparte), sale aparte.
- La de un servidor la calcula él (servidor/clasificaciones.py): aquí solo se le pide y se lee lo que contesta, con la
  misma forma que la local, para que los menús sean los mismos (menus_clasificaciones.py).
- El Salón de la Fama es una acción más de un sitio de plaza que ya existe (salones_fama): los tres primeros de las tablas
  principales, el récord de la semana, que va rotando, y qué mide cada tabla. Lo de dentro de la partida (el Salón, lo
  que se habla con el servidor y preguntar si quieres aparecer) es el subsistema p.sis.clasif, en clasif_partida.py.

Las tablas, sus nombres, lo que mide cada una y sus desempates están en clasificaciones.json; aquí, cómo se cuenta cada
medida. Solo honor: títulos e insignias, nunca dinero ni ventajas. Opciones clasificaciones y clasif_permiso, en Jugar en línea.
"""
import random
import time

from . import menus_partidas
from .ajustes import Ajustes
from .i18n import tr, tr_servidor

AJ = Ajustes("ajuste_clasificaciones", {"filas": 25, "alrededor": 3, "podio": 3},
             {"reglas_aparte": ["invulnerable", "sin_policia"],
              "frases_salon": [tr("Te acercas al Salón de la Fama. Hay gente leyendo los nombres en voz baja.")],
              "frases_semana": [tr("El récord de la semana: {tabla}. {nombre}, con {valor}.")]})
MEDIDAS_LOCALES = ("historia", "exploracion", "coleccion", "fortuna", "propiedades", "carreras", "trabajos", "policia", "combate")
PERMISOS = ("nombre", "anonimo", "no")
ESPERA_SERVIDOR = 8.0                     # segundos que se espera la respuesta de un servidor, dentro del juego


# ====================================================================== las tablas de los datos
def tablas(datos, ambito=None):
    """Las tablas de los datos, en su orden; con ámbito «local» o «servidor», solo las de ese ámbito."""
    out = []
    for t in datos.get("tablas_clasificacion") or []:
        if not isinstance(t, dict) or not t.get("id"):
            continue
        if ambito == "local" and (not t.get("local", True) or t["id"] not in MEDIDAS_LOCALES):
            continue
        if ambito == "servidor" and not t.get("servidor"):
            continue
        out.append(t)
    return out


def tabla(datos, ident):
    """La tabla con ese identificador, o una que se dice con su identificador (un servidor más nuevo puede tener otras)."""
    return next((t for t in tablas(datos) if t["id"] == ident), {"id": ident, "nombre": str(ident), "mide": "", "descripcion": "", "desempate": ""})


def salones(datos):
    return [s for s in datos.get("salones_fama") or [] if isinstance(s, dict) and s.get("mapa") and s.get("lugar")]


def valor_txt(t, n):
    """Una cifra de una tabla con su unidad: «una misión», «12 misiones»."""
    if n == 1 and t.get("una"):
        return str(t["una"])
    return str(t.get("varias") or "{n}").replace("{n}", str(n))


def fecha_txt(ts):
    try:
        return time.strftime("%d/%m/%Y", time.localtime(float(ts))) if ts else ""
    except (TypeError, ValueError, OverflowError, OSError):
        return ""


def nombre_fila(r):
    """El nombre de una fila: el del jugador, «Anónimo», o como lo diga el servidor en el idioma del juego."""
    return tr("Anónimo") if r.get("a") else tr_servidor(str(r.get("n") or ""))


def fila_txt(t, r):
    """Puesto, nombre, puntuación y fecha, en ese orden, para el lector de pantalla."""
    partes = [tr("{p}. {nombre}, {valor}").format(p=r.get("p", "?"), nombre=nombre_fila(r), valor=valor_txt(t, int(r.get("v", 0))))]
    if fecha_txt(r.get("f")):
        partes.append(tr("el {fecha}").format(fecha=fecha_txt(r.get("f"))))
    return ", ".join(partes)


MOTIVOS = {"trucos": tr("con trucos"), "reglas": tr("con reglas a medida"), "modificado": tr("con un juego modificado"),
           "descalificada": tr("descalificada por quien administra")}


def motivo_txt(m):
    return MOTIVOS.get(str(m), str(m))


# ====================================================================== la clasificación local
def leer_partidas():
    """Las partidas guardadas de esta instalación: [(ranura, partida)], una por partida (id_partida), la más reciente."""
    vistas = {}
    for r in menus_partidas.RANURAS:
        estado, d = menus_partidas.estado_ranura(r)
        if estado != menus_partidas.BUENA or not isinstance(d.get("jugador"), dict):
            continue
        clave = d.get("id_partida") or ("ranura:" + r)
        if clave not in vistas or float(d.get("momento") or 0) > float(vistas[clave][1].get("momento") or 0):
            vistas[clave] = (r, d)
    return list(vistas.values())


def _entero(v):
    try:
        return max(0, int(v))
    except (TypeError, ValueError, OverflowError):
        return 0


def _vehiculos(d):
    """Las fichas de los vehículos y barcos de una partida guardada: los de los garajes, el que llevabas y el que dejaste fuera."""
    j = d["jugador"]
    fichas = [f for g in (j.get("garajes") or {}).values() if isinstance(g, list) for f in g if isinstance(f, dict)]
    fichas += [f for f in (j.get("barcos") or []) if isinstance(f, dict)]
    fichas += [f for f in (d.get("veh"), d.get("veh_fuera")) if isinstance(f, dict)]
    return fichas


def medir_local(datos, d):
    """Lo de una partida guardada en cada tabla local: {tabla: {"*": total, mapa: lo de esa ciudad, "d": desempate}}."""
    j = d["jugador"]
    st = j.get("stats") if isinstance(j.get("stats"), dict) else {}
    mapas = [m for m in datos.get("mapas") or [] if isinstance(m, dict)]
    barrio_mapa = {b.get("id"): m.get("id") for m in mapas for b in m.get("barrios") or [] if isinstance(b, dict)}
    lugar = {l.get("id"): (m.get("id"), _entero(l.get("precio"))) for m in mapas for l in m.get("lugares") or [] if isinstance(l, dict)}
    misiones = {m.get("id") for m in datos.get("misiones") or [] if isinstance(m, dict)}
    out = {"historia": {"*": len({m for m in d.get("completadas") or [] if m in misiones})}}
    por = {}
    for b in set(x for x in j.get("barrios_vistos") or [] if isinstance(x, str)):
        if b in barrio_mapa:
            por[barrio_mapa[b]] = por.get(barrio_mapa[b], 0) + 1
    out["exploracion"] = dict(por, **{"*": sum(por.values())})
    out["coleccion"] = {"*": len(set(str(x) for x in j.get("casetes") or []))}
    deuda = sum(_entero(c.get("cuota")) * _entero(c.get("quedan")) for c in j.get("creditos") or [] if isinstance(c, dict))
    out["fortuna"] = {"*": max(0, _entero(j.get("dinero")) + _entero(j.get("banco")) - deuda)}
    por = {}
    for l in set(x for x in j.get("propiedades") or [] if isinstance(x, str)):
        mid, precio = lugar.get(l, (None, 0))
        if mid and precio > 0:                           # el piso de la abuela, que tiene todo el mundo, no cuenta
            por[mid] = por.get(mid, 0) + 1
    out["propiedades"] = dict(por, **{"*": sum(por.values())})
    ganadas, distintas = 0, set(str(x) for x in st.get("carreras") or [])
    for f in _vehiculos(d):
        pal = f.get("palmares") if isinstance(f.get("palmares"), dict) else {}
        for tipo in ("legales", "ilegales"):
            for k, n in (pal.get(tipo) or {}).items():
                ganadas += _entero(n)
                distintas.add(str(k) if tipo == "legales" else "pique:" + str(k))
    out["carreras"] = {"*": max(ganadas, len(set(str(x) for x in st.get("carreras") or []))), "d": len(distintas)}
    out["trabajos"] = {"*": _entero(st.get("servicios"))}
    out["policia"] = {"*": _entero(st.get("detenidos"))}
    out["combate"] = {"*": _entero(st.get("enemigos")), "d": _entero(st.get("muertes"))}
    return out


def _nombre_local(r, d):
    nombre = str(d["jugador"].get("nombre") or tr("Sin nombre"))
    if r in menus_partidas.NUMERADAS:
        return tr("{nombre}, partida {r}").format(nombre=nombre, r=r)
    return tr("{nombre}, {ranura}").format(nombre=nombre, ranura=menus_partidas.NOMBRE_RANURA.get(r, r))


def aparte_local(d):
    """Por qué una partida no puntúa: con trucos, o con reglas a medida que la ponen fácil. Vacío si puntúa."""
    tr_ = d["jugador"].get("trucos")
    if isinstance(tr_, dict) and tr_.get("marcada"):
        return "trucos"
    ops = d.get("opciones_juego") if isinstance(d.get("opciones_juego"), dict) else {}
    if any(ops.get(k) is True for k in AJ.lista("reglas_aparte")):
        return "reglas"
    return ""


def ordenar(ident, filas):
    """Ordena las filas de una tabla con su desempate y les pone el puesto."""
    def clave(r):
        des = -r.get("d", 0) if ident == "carreras" else r.get("d", 0) if ident in ("combate", "duelos") else 0
        return (-r["v"], des, r.get("f", 0), str(r.get("n", "")).lower())
    filas.sort(key=clave)
    for k, r in enumerate(filas, 1):
        r["p"] = k
    return filas


def local(datos, actual=None, ciudad=None, yo=None):
    """La clasificación de esta instalación, con la misma forma que la de un servidor. `actual` es la partida de ahora,
    ya en forma de partida guardada, si se juega sin conexión; `yo`, el id de la partida que es la tuya."""
    partidas = leer_partidas()
    if actual is not None:
        partidas = [x for x in partidas if x[1].get("id_partida") != actual.get("id_partida")] + [("actual", actual)]
    if yo is None and partidas:
        yo = max(partidas, key=lambda x: float(x[1].get("momento") or 0))[1].get("id_partida")
    ts = tablas(datos, "local")
    alr = AJ.entero("alrededor")
    out = {"activa": True, "local": True, "nombre": tr("Local, sin verificar"), "tablas": [t["id"] for t in ts],
           "por_ciudad": [t["id"] for t in ts if t.get("por_ciudad")], "temporadas": {"si": False}, "campeones": [],
           "ciudades": [{"id": m.get("id"), "nombre": m.get("nombre", m.get("id"))} for m in datos.get("mapas") or []
                        if isinstance(m, dict) and m.get("tipo") in ("ciudad", "pueblo", "isla")],
           "salones": [s["mapa"] for s in salones(datos)], "filtro": {"temporada": "siempre", "ciudad": ciudad}, "datos": {}}
    medidas = [(r, d, medir_local(datos, d), aparte_local(d)) for r, d in partidas]
    for t in ts:
        clave = ciudad if ciudad and t.get("por_ciudad") else "*"
        filas, aparte = [], []
        for r, d, med, motivo in medidas:
            m = med.get(t["id"]) or {}
            v = _entero(m.get(clave))
            if v <= 0:
                continue
            fila = {"n": _nombre_local(r, d) if r != "actual" else tr("{nombre}, la partida de ahora").format(nombre=d["jugador"].get("nombre", "")),
                    "a": 0, "v": v, "f": float(d.get("momento") or time.time()), "d": _entero(m.get("d")), "id": d.get("id_partida")}
            if motivo:
                fila["m"] = motivo
                aparte.append(fila)
            else:
                filas.append(fila)
        ordenar(t["id"], filas)
        dt = {"filas": filas[:AJ.entero("filas")], "aparte": aparte}
        k = next((i for i, x in enumerate(filas) if yo and x.get("id") == yo), None)
        if k is not None:
            dt["yo"] = filas[k]
            dt["alrededor"] = filas[max(0, k - alr):k + alr + 1]
        out["datos"][t["id"]] = dt
    return out


# ====================================================================== lo que se dice
def record_semana(resp, semana=None):
    """(id de la tabla, fila) del récord de la semana: cada semana, otra tabla de las que tienen a alguien. None si no hay."""
    con = [t for t in resp.get("tablas") or [] if ((resp.get("datos") or {}).get(t) or {}).get("filas")]
    if not con:
        return None
    if semana is None:
        semana = int(time.strftime("%G%V"))
    t = con[semana % len(con)]
    return t, resp["datos"][t]["filas"][0]


def record_semana_txt(datos, resp, semana=None):
    r = record_semana(resp, semana)
    if r is None:
        return tr("Todavía no hay récord de la semana: nadie aparece en las tablas.")
    t = tabla(datos, r[0])
    return AJ.frase("frases_semana", rng=random.Random(r[0]), tabla=t["nombre"], nombre=nombre_fila(r[1]), valor=valor_txt(t, int(r[1].get("v", 0))))


def podio_txt(datos, resp, ident):
    """Los primeros de una tabla, en una frase."""
    t = tabla(datos, ident)
    filas = ((resp.get("datos") or {}).get(ident) or {}).get("filas") or []
    if not filas:
        return tr("{tabla}: todavía no aparece nadie.").format(tabla=t["nombre"])
    trozos = [tr("{p}, {nombre} con {valor}").format(p=r.get("p"), nombre=nombre_fila(r), valor=valor_txt(t, int(r.get("v", 0))))
              for r in filas[:AJ.entero("podio")]]
    return tr("{tabla}: {lista}.").format(tabla=t["nombre"], lista="; ".join(trozos))


def ficha(datos, resp, r):
    """La ficha de quien sale en una fila: sus puestos, sus títulos e insignias y las temporadas que ha ganado. De un anónimo,
    solo lo de esa fila."""
    if r.get("a"):
        return [tr("Anónimo. Ha preferido no dar su nombre: solo se sabe lo de esta fila.")]
    nombre = r.get("n")
    lineas, titulos, insignias = [tr("{nombre}.").format(nombre=nombre_fila(r))], [], []
    for ident in resp.get("tablas") or []:
        t = tabla(datos, ident)
        x = next((f for f in ((resp.get("datos") or {}).get(ident) or {}).get("filas") or [] if not f.get("a") and f.get("n") == nombre), None)
        if x is None:
            continue
        lineas.append(tr("{tabla}: puesto {p}, con {valor}.").format(tabla=t["nombre"], p=x.get("p"), valor=valor_txt(t, int(x.get("v", 0)))))
        if x.get("p") == 1 and t.get("titulo"):
            titulos.append(tr("{titulo}, por ir primero en {tabla}").format(titulo=t["titulo"], tabla=t["nombre"]))
        elif x.get("p") in (2, 3):
            insignias.append((tr("plata en {tabla}") if x["p"] == 2 else tr("bronce en {tabla}")).format(tabla=t["nombre"]))
    for c in resp.get("campeones") or []:
        if not c.get("a") and c.get("n") == nombre:
            titulos.append(tr("ganó la temporada {n} en {tabla}").format(n=c.get("temporada"), tabla=tabla(datos, c.get("tabla"))["nombre"]))
    if titulos:
        lineas.insert(1, tr("Títulos: {lista}.").format(lista="; ".join(titulos)))
    if insignias:
        lineas.insert(1 + bool(titulos), tr("Insignias: {lista}.").format(lista="; ".join(insignias)))
    return lineas


# ====================================================================== las opciones
def opciones(si_no, lista_p):
    return [si_no("clasificaciones", tr("Clasificación local y Salón de la Fama sin conexión"),
                  tr("Con sí, que es lo de serie, en el menú principal, en Clasificaciones, y en el móvil están las clasificaciones de las partidas guardadas "
                     "en este ordenador: historia, exploración, colección, fortuna, propiedades, carreras, trabajos, policía y combate, cada una con lo que mide "
                     "y su desempate. Van marcadas como «Local, sin verificar» y nunca se suben a ningún sitio; una partida con trucos, o con la invulnerabilidad "
                     "o sin policía, sale aparte. En la plaza central de Puerto Bravo, San Lucero y Monteferro, el Salón de la Fama dice los tres primeros, el "
                     "récord de la semana y qué mide cada tabla. Son solo honor: no dan dinero ni ventajas. Con no, no hay clasificación local ni Salón sin "
                     "conexión; las de los servidores se siguen viendo.")),
            lista_p("clasif_permiso", tr("En un servidor con clasificaciones, cómo apareces"),
                    {"preguntar": tr("preguntarme en cada servidor"), "nombre": tr("con mi nombre"), "anonimo": tr("como anónimo"), "no": tr("no aparecer")},
                    tr("Un servidor puede llevar clasificaciones de sus jugadores, y solo apareces si lo autorizas. Con preguntarme, que es lo de serie, la primera "
                       "vez que entras en un servidor con clasificaciones te pregunta si quieres aparecer con tu nombre, como anónimo o no aparecer; mientras no "
                       "contestes, no apareces. Con las otras, se contesta sola en cada servidor nuevo. En cada servidor lo cambias cuando quieras, y pides que se "
                       "borre tu historial, desde el móvil, en Clasificaciones. El servidor nunca enseña tu dirección ni nada de tu cuenta."))]
