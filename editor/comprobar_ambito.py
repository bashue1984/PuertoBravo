"""Lo que el comprobador del editor mira del ámbito de las entradas, los tipos de lugar y los campos que nadie lee
(issues 173, 174 y 176). Lo llama modelo.comprobar."""
import os

from juego import ambito, choques_mods, cifrado, ficha_mod, rutas, tipos_lugar
from juego.i18n import tr

from .esquema_ambito import secciones_con_ambito


def repetido(d, clave, vistos):
    """¿Ya hay en el mod una entrada con este identificador y este mismo ámbito? Dos con el mismo id y distinta localidad o
    época no se repiten: cada una vale en su sitio."""
    k = (d.get("id"), ambito.clave(d, clave))
    if k in vistos:
        return True
    vistos.add(k)
    return False


def _extra(d, donde, out):
    """Los campos que el editor no conoce (desempaquetar los guarda en «_extra»): el juego tampoco los lee."""
    if isinstance(d, dict):
        out.extend(f"{donde}.{k}" for k in d.get("_extra", {}))
        for k, v in d.items():
            if k != "_extra":
                _extra(v, f"{donde}.{k}", out)
    elif isinstance(d, list):
        for x in d:
            _extra(x, donde, out)
    return out


def campos_sin_uso(mod, secciones, avisos):
    for clave, titulo, _ in secciones:
        for d in mod.secciones.get(clave, []):
            ident = d.get("id") or d.get("tipo") or d.get("clave") or d.get("nombre") or tr("sin nombre")
            sobran = sorted({x.split(".", 1)[1] for x in _extra(d, "", [])})
            if sobran:
                avisos.append(tr("{titulo}, «{ident}»: el juego no usa {campos}. Lo que pongas ahí no hará nada; si es un error al escribirlo, corrígelo.").format(
                    titulo=titulo, ident=ident, campos=", ".join(sobran)))


def otros_mods(ruta_propia=None):
    """Los otros mods de la carpeta de mods, leídos: [(nombre, datos)]."""
    out = []
    try:
        nombres = sorted(os.listdir(rutas.MODS))
    except OSError:
        return out
    propio = os.path.splitext(os.path.basename(ruta_propia))[0].lower() if ruta_propia else None
    for n in nombres:
        ruta = os.path.join(rutas.MODS, n)
        if not n.lower().endswith((".json", rutas.EXT_MOD)) or os.path.splitext(n)[0].lower() == propio:
            continue                                             # el mismo mod (o su gemelo .json o .pbm) no choca consigo
        try:
            datos = cifrado.leer_json(ruta)
        except (OSError, ValueError):
            continue
        if isinstance(datos, dict):
            out.append((n, datos))
    return out


def choques(mod, secciones, avisos, ruta_propia=None):
    """Entradas sin ámbito con el mismo identificador que otro mod de la carpeta: al cargar los dos, solo vale una."""
    con_ambito = secciones_con_ambito()
    sin_ambito = {}
    for clave, titulo, _ in secciones:
        if clave not in con_ambito:                              # las localidades, las misiones, las carreras... son de cada mod
            continue
        for d in mod.secciones.get(clave, []):
            if d.get("id") and not ambito.tiene(d):
                sin_ambito[(clave, d["id"])] = titulo
    if not sin_ambito:
        return
    for nombre, datos in otros_mods(ruta_propia):
        for (clave, ident), titulo in sin_ambito.items():
            if any(isinstance(x, dict) and x.get("id") == ident and not ambito.tiene(x) for x in datos.get(clave) or []):
                avisos.append(tr("{titulo}, «{ident}»: el mod {otro} también lo cambia para todo el juego, y con los dos activos solo vale el que se carga el último. "
                                 "Si cada uno es de su localidad o su época, ponlo en la pestaña Dónde vale.").format(titulo=titulo, ident=ident, otro=nombre))


def _ids_contenido(secciones, adultos, mapas, capitulos):
    """{(sección, id)} de las cosas que un mod sustituye enteras con el mismo identificador (choques_mods.CONTENIDO)."""
    out = set()
    for clave in choques_mods.CONTENIDO - {"capitulos", "lugares"}:
        fuente = adultos if clave in choques_mods.ADULTOS else secciones
        out |= {(clave, str(x["id"])) for x in fuente.get(clave) or [] if isinstance(x, dict) and x.get("id")}
    out |= {("lugares", str(x["id"])) for x in secciones.get("lugares") or [] if isinstance(x, dict) and x.get("id")}
    out |= {("lugares", str(l["id"])) for m in mapas or [] if isinstance(m, dict) for l in m.get("lugares") or [] if isinstance(l, dict) and l.get("id")}
    out |= {("capitulos", str(k)) for k in capitulos if str(k) not in ("", "None")}
    return out


def _lista(cosas):
    dichas = [tr("{seccion} «{ident}»").format(seccion=s, ident=i) for s, i in sorted(cosas)]
    texto = ", ".join(dichas[:choques_mods.MAX_DICHAS])
    if len(dichas) > choques_mods.MAX_DICHAS:
        texto = tr("{lista} y {n} más").format(lista=texto, n=len(dichas) - choques_mods.MAX_DICHAS)
    return texto


def pisadas(mod, cat, avisos, ruta_propia=None):
    """Las misiones, armas, vehículos, lugares, personajes y capítulos del mod con el identificador de una cosa del juego o de
    otro mod de la carpeta: al cargarlos, uno sustituye al otro (issues 180 y 182). Lo del juego no se dice si el mod lo
    declara a propósito; lo de un mod que este necesita, tampoco (es un parche suyo)."""
    sec = mod.secciones
    propios = _ids_contenido(sec, sec, sec.get("mapas"), [x.get("clave") for x in sec.get("capitulos") or [] if x.get("clave") not in (None, "")])
    if not propios:
        return
    info = mod.info or {}
    necesita = {str(r).strip().lower() for r in info.get("requiere") or []}
    if not info.get("sustituye_a_proposito"):
        b = cat.base
        del_juego = propios & _ids_contenido(b, b.get("adultos") or {}, b.get("mapas"), b.get("capitulos") or {})
        if del_juego:
            avisos.append(tr("Tu mod sustituye cosas del juego con el mismo identificador: {lista}. Al cargarlo vale lo tuyo y el juego lo avisa. "
                             "Si es a propósito, marca Cambia a propósito cosas del juego en los datos del mod; si no, cambia esos identificadores.").format(lista=_lista(del_juego)))
    for nombre, datos in otros_mods(ruta_propia):
        info_otro = datos.get("info") if isinstance(datos.get("info"), dict) else {}
        if {ficha_mod.archivo(nombre), ficha_mod.ident(datos, nombre)} & necesita:
            continue
        comunes = propios & _ids_contenido(datos, datos, datos.get("mapas"), datos.get("capitulos") if isinstance(datos.get("capitulos"), dict) else {})
        if comunes:
            avisos.append(tr("El mod {otro} pone también {lista}: con los dos activos, solo vale el que se carga el último, por orden del nombre del archivo. "
                             "Cambia esos identificadores (mejor con el prefijo de tu mod) o, si tu mod completa al otro, ponlo en Mods que necesita.").format(
                otro=info_otro.get("nombre") or nombre, lista=_lista(comunes)))


def tipos(mod, cat, empaquetar, avisos):
    """Los tipos de lugar del mod: lugares a los que les falta un campo que pide su tipo, o cuyo tipo no vale en su localidad."""
    tabla = [empaquetar("tipo_lugar_mod", e) for e in mod.secciones.get("tipos_lugar", [])]
    tabla += [e for e in cat.base.get("tipos_lugar") or [] if isinstance(e, dict)]
    if not tabla:
        return
    conocidos = tipos_lugar.TIPOS_DE_SERIE | {str(e.get("tipo")) for e in tabla}
    mapas = {}
    for m in list(cat.base.get("mapas") or []) + list(mod.secciones.get("mapas", [])):
        if isinstance(m, dict) and m.get("id"):
            mapas[m["id"]] = {"id": m["id"], "epoca": m.get("epoca"), "perfil": m.get("perfil"), "lugares": []}
    for l in mod.secciones.get("lugares", []):
        lc = empaquetar("lugar", l)
        destino = mapas.get(lc.get("mapa") or "puerto_bravo")
        if destino is not None and lc.get("tipo") in conocidos:
            destino["lugares"].append(lc)
    for m in mod.secciones.get("mapas", []):
        for lc in m.get("lugares", []) or []:
            if isinstance(lc, dict) and lc.get("tipo") in conocidos and m.get("id") in mapas:
                mapas[m["id"]]["lugares"].append(lc)
    avisos.extend(a for a in tipos_lugar.revisar({"tipos_lugar": tabla, "mapas": [m for m in mapas.values() if m["lugares"]]}) if a not in avisos)
