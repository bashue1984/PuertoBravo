"""Perfiles de creación locales: separados de personajes de serie y partidas."""
import os
import re
import uuid
import zlib

from . import cifrado, genero, rutas, vida
from .i18n import tr


VERSION = 1
MAX_PERFILES = 100
MAX_ARCHIVO = 262144
_ID = re.compile(r"[0-9a-f]{32}\Z")
_VOCES = ("dani", "alex", "sam", "cris")
_CAMPOS = {"nombre", "apellido", "genero", "voz", "dicho", "ventaja", "niveles"}


class Error(Exception):
    """No se pudo leer, validar o guardar la biblioteca; nunca equivale a vacía."""


class Conflicto(Error):
    """El perfil o la biblioteca cambió desde que se abrió la acción."""


def _ruta():
    # Un solo archivo en fuente y compilado: la protección la decide cifrado,
    # no el nombre. Nunca rescatar una copia antigua tras borrar un perfil.
    return os.path.splitext(rutas.archivo_config("personajes_propios"))[0] + rutas.EXT_CONFIG


def _ident(ident):
    if not isinstance(ident, str) or not _ID.fullmatch(ident):
        raise Error(tr("El identificador del personaje propio no es válido."))
    return ident


def _creacion(datos):
    if not isinstance(datos, dict) or set(datos) != _CAMPOS:
        raise Error(tr("El perfil no contiene solamente los datos de creación."))
    for campo in ("nombre", "apellido", "dicho"):
        valor = datos[campo]
        if (not isinstance(valor, str) or len(valor) > vida.MAX_NOMBRE
                or valor != vida.limpiar_nombre(valor) or campo == "nombre" and not valor):
            raise Error(tr("El nombre o su pronunciación no es válido."))
    if (any(not isinstance(datos[k], str) for k in ("genero", "voz", "ventaja"))
            or datos["genero"] not in genero.GENEROS or datos["voz"] not in _VOCES
            or datos["ventaja"] not in {v[0] for v in vida.VENTAJAS}):
        raise Error(tr("El género, la voz o la ventaja del perfil no es válido."))
    niveles = datos["niveles"]
    if (not isinstance(niveles, dict) or set(niveles) != set(vida.HAB_NOMBRE)
            or any(type(n) is not int or not 0 <= n <= vida.MAX_NIVEL for n in niveles.values())
            or sum(niveles.values()) > vida.PUNTOS):
        raise Error(tr("Las habilidades del perfil no respetan los puntos de creación."))
    return {**{k: datos[k] for k in _CAMPOS if k != "niveles"}, "niveles": dict(niveles)}


def _nativo(creacion):
    return vida.personaje_propio(creacion["nombre"], creacion["apellido"], creacion["genero"],
                                creacion["niveles"], creacion["ventaja"], creacion["voz"], creacion["dicho"])


def _entrada(pj):
    """Acepta la salida nativa del creador, nunca una ficha de partida avanzada."""
    if not isinstance(pj, dict) or pj.get("id") != vida.PROPIO:
        raise Error(tr("Solo se pueden guardar personajes creados por el jugador."))
    obligatorios = {"id", "nombre", "apellido", "genero", "voz", "dicho", "ventaja"}
    if not obligatorios <= set(pj):
        raise Error(tr("Faltan datos de creación del personaje propio."))
    c = _creacion({**{k: pj[k] for k in _CAMPOS if k != "niveles"},
                   "niveles": {k: pj.get(k, 0) for k in vida.HAB_NOMBRE}})
    esperado = _nativo(c)
    # Los ceros opcionales no cambian el perfil. Dinero, armas, salud y otros
    # regalos deben ser exactamente los derivados de la ventaja, nunca progreso.
    if set(pj) - (set(esperado) | set(vida.HAB_NOMBRE)):
        raise Error(tr("El perfil contiene progreso o campos ajenos al creador."))
    for k, valor in esperado.items():
        if k not in pj or type(pj[k]) is not type(valor) or pj[k] != valor:
            raise Error(tr("Los recursos del perfil no coinciden con su ventaja inicial."))
    return c


def _registro(registro):
    if not isinstance(registro, dict) or set(registro) != {"id", "creacion"}:
        raise Error(tr("El registro de personaje propio no es válido."))
    return {"id": _ident(registro["id"]), "creacion": _creacion(registro["creacion"])}


def _documento(datos):
    if (not isinstance(datos, dict) or set(datos) != {"version", "personajes"}
            or type(datos["version"]) is not int or datos["version"] != VERSION
            or not isinstance(datos["personajes"], list) or len(datos["personajes"]) > MAX_PERFILES):
        raise Error(tr("La biblioteca de personajes propios tiene un formato no válido."))
    registros = [_registro(r) for r in datos["personajes"]]
    if len({r["id"] for r in registros}) != len(registros):
        raise Error(tr("La biblioteca contiene identificadores de personaje repetidos."))
    return {"version": VERSION, "personajes": registros}


def _leer(ruta):
    if os.path.getsize(ruta) > MAX_ARCHIVO:
        raise Error(tr("La biblioteca de personajes propios es demasiado grande."))
    return _documento(cifrado.leer_json(ruta))


def _cargar(ruta):
    try:
        return _leer(ruta)
    except FileNotFoundError:
        return {"version": VERSION, "personajes": []}
    except (OSError, ValueError, zlib.error) as error:
        raise Error(tr("No se pudo leer la biblioteca de personajes propios.")) from error


def _guardar(ruta, anterior, datos):
    ruta = os.fspath(ruta)
    datos = _documento(datos)
    temporal = ruta + "." + uuid.uuid4().hex + ".pendiente"
    try:
        # El escritor nativo ya usa su propio .tmp. Verificar ANTES de publicar
        # evita devolver un error de lectura después de una creación consumada.
        cifrado.escribir_json(temporal, datos, sangria=2)
        if _leer(temporal) != datos:
            raise Error(tr("No se pudo verificar la biblioteca de personajes propios."))
        if _cargar(ruta) != anterior:
            raise Conflicto(tr("La biblioteca ha cambiado. Ábrela de nuevo antes de guardar."))
        os.replace(temporal, ruta)
    except (Error, OSError, ValueError, zlib.error) as error:
        restos = []
        for nombre in (temporal, temporal + ".tmp"):
            try:
                os.remove(nombre)
            except FileNotFoundError:
                pass
            except OSError:
                restos.append(nombre)
        if restos:
            raise Error(tr("No se pudo guardar la biblioteca. Quedan archivos temporales: ") + ", ".join(restos)) from error
        if isinstance(error, Error):
            raise
        raise Error(tr("No se pudo guardar la biblioteca de personajes propios.")) from error


def listar():
    """Copias independientes de los perfiles locales, en su orden de creación."""
    return _cargar(_ruta())["personajes"]


def personaje(registro):
    """Una nueva ficha nativa: las ventajas se calculan de nuevo, no se almacenan."""
    return _nativo(_registro(registro)["creacion"])


def crear(pj):
    creacion = _entrada(pj)
    ruta = _ruta()
    anterior = _cargar(ruta)
    if len(anterior["personajes"]) >= MAX_PERFILES:
        raise Error(tr("La biblioteca de personajes propios está llena."))
    existentes = {r["id"] for r in anterior["personajes"]}
    ident = uuid.uuid4().hex
    while ident in existentes:
        ident = uuid.uuid4().hex
    registro = {"id": ident, "creacion": creacion}
    _guardar(ruta, anterior, {"version": VERSION, "personajes": anterior["personajes"] + [registro]})
    return _registro(registro)


def _actual(anterior, ident, expected_record):
    actual = next((r for r in anterior["personajes"] if r["id"] == ident), None)
    if expected_record is not None and (actual is None or _registro(expected_record) != actual):
        raise Conflicto(tr("Este perfil ha cambiado o se ha borrado. Ábrelo de nuevo."))
    return actual


def editar(ident, pj, expected_record=None):
    ident, creacion = _ident(ident), _entrada(pj)
    ruta = _ruta()
    anterior = _cargar(ruta)
    if _actual(anterior, ident, expected_record) is None:
        raise Conflicto(tr("El personaje propio ya no está en la biblioteca."))
    nuevo = {"id": ident, "creacion": creacion}
    registros = [nuevo if r["id"] == ident else r for r in anterior["personajes"]]
    _guardar(ruta, anterior, {"version": VERSION, "personajes": registros})
    return _registro(nuevo)


def borrar(ident, expected_record=None):
    ident = _ident(ident)
    ruta = _ruta()
    anterior = _cargar(ruta)
    if _actual(anterior, ident, expected_record) is None:
        return False
    registros = [r for r in anterior["personajes"] if r["id"] != ident]
    _guardar(ruta, anterior, {"version": VERSION, "personajes": registros})
    return True
