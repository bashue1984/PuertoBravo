"""El identificador de cada mod y los mods con que se juega una partida (issues 181 y 182).

- La ficha de un mod («info») puede llevar un identificador fijo, «id» (por ejemplo, «autor.pueblo»). Si lo lleva, es el
  que valen «requiere» e «incompatible» de los demás mods, además del nombre del archivo; así renombrar el archivo no rompe
  nada. Sin él, el mod se conoce por el nombre de su archivo, como siempre.
- Al cargar los datos del juego se apunta qué mods se han cargado (su identificador, su nombre y su versión). Cada partida
  guardada lo lleva («mods»), y al cargarla, si falta alguno de los que usaba o está desactivado, se dice una vez, en voz
  alta y en el registro, y la partida se carga igual. Una partida de antes, sin la lista, no dice nada.
"""
import re

from .i18n import tr
from . import registro

_VALE = re.compile(r"[a-z0-9_.\-]+\Z")
_ACTIVOS = []                    # [{"id", "archivo", "nombre", "version"}]: los mods de los datos con los que se juega


def ident(mod, nombre):
    """El identificador de un mod: el de su ficha si lo trae y vale, o el nombre del archivo sin extensión, en minúsculas."""
    info = mod.get("info") if isinstance(mod, dict) and isinstance(mod.get("info"), dict) else {}
    propio = str(info.get("id") or "").strip().lower()
    return propio if propio and _VALE.match(propio) else archivo(nombre)


def archivo(nombre):
    return str(nombre).rsplit(".", 1)[0].lower()


def problema_id(mod, nombre):
    """Por qué no vale el identificador de la ficha de un mod, en una frase; o vacío. El mod se carga igual, por su archivo."""
    info = mod.get("info") if isinstance(mod, dict) and isinstance(mod.get("info"), dict) else {}
    propio = str(info.get("id") or "").strip()
    if not propio or _VALE.match(propio.lower()):
        return ""
    return tr("{nombre}: el identificador de su ficha, «{id}», solo puede llevar letras sin acentos, números, puntos, guiones y guiones bajos; "
              "se usa el nombre del archivo.").format(nombre=nombre, id=propio)


def ficha(mod, nombre):
    info = mod.get("info") if isinstance(mod, dict) and isinstance(mod.get("info"), dict) else {}
    out = {"id": ident(mod, nombre), "archivo": archivo(nombre)}
    for k in ("nombre", "version"):
        if isinstance(info.get(k), (str, int, float)) and str(info[k]).strip():
            out[k] = str(info[k]).strip()
    return out


def apuntar(fichas):
    """Los mods con que se juega desde ahora (mundo.cargar_datos, con los datos del juego)."""
    _ACTIVOS[:] = [dict(f) for f in fichas]


def activos():
    return [dict(f) for f in _ACTIVOS]


def para_guardar():
    """Lo que lleva una partida guardada: la lista de los mods con que se juega."""
    return activos()


def faltan(guardados, ahora=None):
    """Los mods de una partida guardada que ahora no se cargan: [ficha guardada]. Se reconocen por su identificador o por su archivo."""
    ahora = activos() if ahora is None else ahora
    ids = {f.get("id") for f in ahora} | {f.get("archivo") for f in ahora}
    out = []
    for g in guardados if isinstance(guardados, list) else []:
        if isinstance(g, dict) and g.get("id") and g.get("id") not in ids and g.get("archivo") not in ids:
            out.append(g)
    return out


def al_cargar(p, d):
    """Tras cargar una partida: si usaba mods que ahora no están, se dice una vez y se apunta en el registro. No para nada."""
    guardados = d.get("mods") if isinstance(d, dict) else None
    if not isinstance(guardados, list):
        return []
    falta = faltan(guardados)
    por_id = {f.get("id"): f for f in activos()}
    for g in guardados:
        if isinstance(g, dict) and g.get("id") in por_id and g.get("version") and por_id[g["id"]].get("version") not in (None, g["version"]):
            registro.info("mods", "La partida se guardó con otra versión de un mod", mod=g["id"], antes=g["version"], ahora=por_id[g["id"]].get("version"))
    if not falta:
        return []
    nombres = [str(g.get("nombre") or g.get("id")) for g in falta]
    registro.aviso("mods", "La partida usaba mods que ahora no se cargan", mods=", ".join(str(g.get("id")) for g in falta))
    texto = (tr("Esta partida se jugó con el mod {lista}, que ahora no está o está desactivado. Lo que venía de él no estará: sus localidades, "
                "sus misiones o sus cosas. La partida se carga igual; para tenerlo, actívalo en Opciones, Mods: activar o desactivar, vuelve a abrir el juego y cárgala otra vez.")
             if len(falta) == 1 else
             tr("Esta partida se jugó con estos mods, que ahora no están o están desactivados: {lista}. Lo que venía de ellos no estará: sus "
                "localidades, sus misiones o sus cosas. La partida se carga igual; para tenerlos, actívalos en Opciones, Mods: activar o desactivar, vuelve a abrir el juego y cárgala otra vez."))
    p.app.son("notificacion")
    p.decir(texto.format(lista=", ".join(nombres)))
    return falta
