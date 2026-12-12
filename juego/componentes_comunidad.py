"""Componentes firmados de dos editores; el programa conserva su canal propio.

La decisión de instalación es por archivo: base publicada, copia local y nueva
versión. Los conflictos conservan la copia local y guardan la propuesta aparte.
"""
import base64
import copy
import hashlib
import json
import os
import re
import shutil
import tempfile
import urllib.parse
import urllib.request
import uuid
import zipfile

from . import actualizador as A, edicion_comunidad as E, rutas, musica_componentes as MC, musica_personal as MP
from .i18n import tr

BASE = "componentes_base_comunidad.json"
ESTADO = "componentes_bases_comunidad.json"
MAX_JSON = 1024 * 1024
MAX_CATALOGO_JSON = 16 * 1024 * 1024
_AUSENTE = object()


def fuentes():
    from . import componentes as C
    E.validar()
    return [("github", E.BASE_URL + C.ARCHIVO, "comunidad"),
            ("github", C.URL_GITHUB, "autor"), ("servidor", C.URL_SERVIDOR, "autor")]


def validar_url(url, origen, redireccion=False):
    if origen == "comunidad":
        return E.url(url, redireccion=redireccion)
    A.comprobar_url(url)
    p = urllib.parse.urlsplit(str(url))
    ruta = urllib.parse.unquote(p.path)
    github = p.hostname == "github.com" and ruta.startswith("/" + A.REPOSITORIO_GITHUB + "/releases/download/")
    servidor = urllib.parse.urlsplit(A.URL_SERVIDOR)
    prefijo = servidor.path.rsplit("/", 1)[0] + "/componentes/"
    propio = p.hostname == servidor.hostname and ruta.startswith(prefijo)
    cdn = redireccion and p.hostname in ("release-assets.githubusercontent.com", "objects.githubusercontent.com")
    if (origen != "autor" or p.port not in (None, 443) or ".." in ruta.split("/")
            or "\\" in ruta or not (github or propio or cdn)):
        raise A.ErrorFirma(tr("El componente no procede de un canal firmado permitido. No se instala."))


def _abridor(origen):
    class Redirigir(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            validar_url(newurl, origen, redireccion=True)
            return super().redirect_request(req, fp, code, msg, headers, newurl)
    def abrir(url, tiempo=A.TIEMPO, desde=0):
        validar_url(url, origen)
        headers = {"User-Agent": "PuertoBravo-Actualizador", "Accept": "*/*"}
        if desde:
            headers["Range"] = f"bytes={int(desde)}-"
        return urllib.request.build_opener(Redirigir).open(urllib.request.Request(url, headers=headers), timeout=tiempo)
    return abrir


def _firma(m, origen):
    E.validar()
    if origen == "comunidad":
        return A.verificar_firma(m)
    try:
        firma = base64.b64decode(m[A.CAMPO_FIRMA], validate=True)
        mensaje = A.serializar_canonico(m)
        valido = origen == "autor" and not m.get("edicion") and any(
            A.ed25519.verificar(bytes.fromhex(k), mensaje, firma) for k in A.CLAVES_PUBLICAS)
    except (KeyError, TypeError, ValueError):
        valido = False
    if not valido:
        raise A.ErrorFirma(tr("La firma de la versión no es válida. No se actualiza."))


def consultar(abrir=None):
    from . import componentes as C
    todos, errores, correctos = {}, [], 0
    for nombre, url, origen in fuentes():
        try:
            validar_url(url, origen)
            m = A._leer_manifiesto(url, A.NOMBRE_FUENTE[nombre], abrir or _abridor(origen))
            _firma(m, origen)
            correctos += 1
            for d in m.get("componentes") or []:
                try:
                    c = C.Componente(d, url, nombre, origen=origen)
                    MC.validar_origen(c.tipo, origen)
                    c._componente_firmado = (copy.deepcopy(m), url, nombre, origen)
                    if c.id not in todos or c.version > todos[c.id].version:
                        todos[c.id] = c
                except (KeyError, TypeError, ValueError, A.ErrorActualizacion):
                    continue
        except (A.ErrorActualizacion, ValueError) as e:
            errores.append(e)
    if not correctos and errores:
        raise errores[0]
    return todos


def _comprobar(c):
    from . import componentes as C
    try:
        m, url, fuente, origen = c._componente_firmado
        validar_url(url, origen)
        _firma(m, origen)
        filas = [d for d in m["componentes"] if d.get("id") == c.id]
        if len(filas) != 1:
            raise ValueError()
        otro = C.Componente(filas[0], url, fuente, origen=origen)
        MC.validar_origen(otro.tipo, origen)
        if any(getattr(c, k) != getattr(otro, k) for k in ("id", "tipo", "version", "archivo", "sha256", "tamano", "urls", "borra", "requiere")):
            raise ValueError()
        return origen
    except (AttributeError, KeyError, TypeError, ValueError):
        raise A.ErrorFirma(tr("El componente no procede de un canal firmado permitido. No se instala.")) from None


def ruta_permitida(nombre, tipo, directorio=False):
    from . import componentes as C
    rel = nombre.replace("\\", "/")
    partes = rel.rstrip("/").split("/")
    reservados = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
    if (MP.es_personal(rel) or not partes or any(not s or s in (".", "..") or s.rstrip(" .") != s
                         or ":" in s or any(ord(c) < 32 for c in s)
                         or s.split(".")[0].upper() in reservados for s in partes)
            or any(s.casefold() in {x.casefold() for x in A.INTOCABLES} for s in partes)
            or partes[-1].casefold() in (E.MARCADOR, BASE, ESTADO)):
        raise A.ErrorFirma(tr("El componente contiene rutas no permitidas. No se instala."))
    permitidas = C.TIPOS[tipo]
    if not any(rel.startswith(p) or directorio and (p.startswith(rel.rstrip("/") + "/")) for p in permitidas):
        raise A.ErrorFirma(tr("El componente intenta escribir fuera de su sitio. No se instala."))
    return "/".join(partes)


def _leer(nombre):
    try:
        with open(_ruta_fs(rutas.data(nombre)), encoding="utf-8") as f:
            d = json.load(f)
        return d.get("archivos", {}) if isinstance(d, dict) and isinstance(d.get("archivos"), dict) else {}
    except (OSError, ValueError):
        return {}


def _sha(datos):
    return hashlib.sha256(datos).hexdigest()


def _limite_json(rel=""):
    # Los catálogos reales ya superan 1 MiB. Solo esta ruta de idioma obtiene
    # el límite mayor; manifiestos, mods y otros JSON conservan sus límites.
    return MAX_CATALOGO_JSON if _es_catalogo(rel) else MAX_JSON


def _fila(datos, rel=""):
    d = {"sha256": _sha(datos)}
    if len(datos) <= _limite_json(rel):
        try:
            obj = json.loads(datos)
            if isinstance(obj, dict):
                d["json"] = obj
        except (ValueError, UnicodeError):
            pass
    return d


def _fila_archivo(ruta, rel=""):
    ruta = _ruta_fs(ruta)
    d = {"sha256": A.sha256_de(ruta)}
    if os.path.getsize(ruta) <= _limite_json(rel):
        with open(ruta, "rb") as f:
            d = _fila(f.read(), rel)
    return d


def _mezclar(base, local, nuevo):
    if local == base:
        return nuevo, False
    if nuevo == base or local == nuevo:
        return local, False
    if all(isinstance(x, dict) for x in (base, local, nuevo)):
        r, conflicto = {}, False
        for k in dict.fromkeys([*base, *local, *nuevo]):
            v, choque = _mezclar(base.get(k, _AUSENTE), local.get(k, _AUSENTE), nuevo.get(k, _AUSENTE))
            if v is not _AUSENTE:
                r[k] = v
            conflicto |= choque
        return r, conflicto
    return local, True


def _es_catalogo(rel):
    return re.fullmatch(r"data/idiomas/[a-z]{2,3}(?:[-_][A-Za-z0-9]{2,8})?/textos\.json", rel.casefold()) is not None


def _fusionar_catalogo(rel, previo, nuevo, ruta):
    """Conserva frases que sigue usando esta edicion aunque el autor las retire."""
    if (not _es_catalogo(rel) or not isinstance(nuevo.get("json"), dict)
            or not isinstance(previo.get("json"), dict)):
        return None
    if os.path.getsize(ruta) > _limite_json(rel):
        return None
    try:
        with open(ruta, encoding="utf-8") as f:
            local = json.load(f)
    except (ValueError, UnicodeError):
        return None
    def normalizar(obj):
        if not isinstance(obj, dict):
            return None
        if "textos" in obj:
            return copy.deepcopy(obj) if isinstance(obj["textos"], dict) else None
        if all(isinstance(k, str) and isinstance(v, str) for k, v in obj.items()):
            return {"textos": copy.deepcopy(obj)}
        return None
    local = normalizar(local)
    entrante = normalizar(nuevo["json"])
    if local is None or entrante is None:
        return None
    for texto, traduccion in local["textos"].items():
        entrante["textos"].setdefault(texto, traduccion)
    base = normalizar(previo["json"])
    if base is None:
        return None
    return _mezclar(base, local, entrante)


def _ruta_fs(ruta):
    """Ruta absoluta normalizada para E/S, sin resolver ni ocultar enlaces."""
    ruta = os.fspath(ruta)
    if os.name != "nt":
        return os.path.abspath(ruta)
    if ruta.startswith("\\\\?\\UNC\\"):
        ruta = "\\\\" + ruta[8:]
    elif ruta.startswith("\\\\?\\"):
        ruta = ruta[4:]
        if len(ruta) < 3 or not ruta[0].isalpha() or ruta[1:3] != ":\\":
            raise A.ErrorFirma(tr("El componente contiene rutas no permitidas. No se instala."))
    if ruta.startswith("\\\\.\\"):
        raise A.ErrorFirma(tr("El componente contiene rutas no permitidas. No se instala."))
    ruta = os.path.abspath(ruta)
    unidad, _ = os.path.splitdrive(ruta)
    if ruta.startswith("\\\\"):
        return "\\\\?\\UNC\\" + ruta[2:]
    if len(unidad) != 2 or unidad[1] != ":":
        raise A.ErrorFirma(tr("El componente contiene rutas no permitidas. No se instala."))
    return "\\\\?\\" + ruta


def _poner(destino, datos):
    destino = _ruta_fs(destino)
    E.sin_enlaces(destino)
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    E.sin_enlaces(destino)
    temporal = destino + ".nuevo-" + uuid.uuid4().hex
    try:
        with open(temporal, "xb") as f:
            f.write(datos)
        os.replace(temporal, destino)
    finally:
        if os.path.isfile(temporal):
            os.remove(temporal)


def _copiar(destino, origen):
    destino, origen = _ruta_fs(destino), _ruta_fs(origen)
    E.sin_enlaces(destino)
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    E.sin_enlaces(destino)
    temporal = destino + ".nuevo-" + uuid.uuid4().hex
    try:
        with open(origen, "rb") as entrada, open(temporal, "xb") as salida:
            shutil.copyfileobj(entrada, salida, 1024 * 1024)
        os.replace(temporal, destino)
    finally:
        if os.path.isfile(temporal):
            os.remove(temporal)


def instalar(c, progreso=None, cancelado=None, abrir=None, _archivo=None, *, _politicas_musica=None, _raiz_politicas=None):
    from . import componentes as C
    origen = _comprobar(c)
    politica = MC.politica(c, _politicas_musica, _raiz_politicas)
    if politica == "conservar":
        return MC.aviso(c)
    elegidas = MC.leer(raiz=_raiz_politicas) if _politicas_musica is None else _politicas_musica
    if _archivo is not None:
        C._reinicio_archivo(c, _archivo)
    if cancelado and cancelado():
        raise A.Cancelado(tr("Descarga cancelada."))
    E.sin_enlaces(_ruta_fs(rutas.base()))
    reparar = C.instalados(comprobar=False).get(c.id) == c.version
    archivo = _archivo or A._descargar_paquete(c, _ruta_fs(os.path.join(A.carpeta_trabajo(), "componentes")),
                                  progreso, cancelado, abrir or _abridor(origen))
    E.sin_enlaces(_ruta_fs(rutas.base()))
    base, cambios = _leer(BASE), _leer(ESTADO)
    for rel, fila in cambios.items():
        previa = base.get(rel)
        # Un recibo anterior puede guardar solo la huella de un catálogo grande.
        # Recupera su JSON de serie únicamente si describe exactamente esos bytes.
        if (isinstance(fila, dict) and "json" not in fila and isinstance(previa, dict)
                and previa.get("sha256") and fila.get("sha256") == previa["sha256"]
                and isinstance(previa.get("json"), dict)):
            fila = dict(fila, json=previa["json"])
        base[rel] = fila
    raiz = os.path.realpath(rutas.base())
    conflictos, recibo, temporales = [], [], []
    carpeta_conflictos = os.path.join(A.carpeta_trabajo(), "componentes_conflictos", hashlib.sha256(c.id.encode()).hexdigest(), str(c.version))
    carpeta_respaldo = os.path.join(A.carpeta_trabajo(), "musica_respaldo", hashlib.sha256(c.id.encode()).hexdigest(), str(uuid.uuid4()))
    respaldos = []
    def respaldar(rel, r):
        _copiar(os.path.join(carpeta_respaldo, *rel.split("/")), r)
        respaldos.append(rel)
    def destino(rel):
        r = _ruta_fs(os.path.join(raiz, *rel.split("/")))
        return C._desactivado(r) if os.path.isfile(C._desactivado(r)) and not os.path.exists(r) else r
    def conflicto(rel, propuesta=None):
        conflictos.append(rel)
        if propuesta is not None:
            _copiar(os.path.join(carpeta_conflictos, *rel.split("/")), propuesta)
    try:
        if MC.politica(c, elegidas, _raiz_politicas) != politica:
            return MC.aviso(c)
        with zipfile.ZipFile(archivo) as z:
            miembros = C._comprobar_zip(z, c.tipo)
            if sum(m.file_size for m in miembros) > A.MAX_EXPANDIDO:
                raise A.ErrorFirma(tr("El componente es demasiado grande."))
            vistos, archivos = set(), []
            for m in miembros:
                rel = ruta_permitida(m.filename, c.tipo, m.is_dir())
                if rel.casefold() in vistos:
                    raise A.ErrorFirma(tr("El componente contiene rutas no permitidas. No se instala."))
                vistos.add(rel.casefold())
                if not m.is_dir():
                    archivos.append((m, rel))
            borrar = [ruta_permitida(b, c.tipo) for b in c.borra]
            if any(os.path.isdir(destino(rel)) for _, rel in archivos):
                raise A.ErrorFirma(tr("El componente contiene rutas no permitidas. No se instala."))
            for m, rel in archivos:
                if cancelado and cancelado():
                    raise A.Cancelado(tr("Descarga cancelada."))
                if MC.politica(c, elegidas, _raiz_politicas) != politica:
                    raise A.Cancelado(tr("La política de música ha cambiado; se detiene este componente."))
                r = destino(rel)
                recibo.append(rel)
                previo = base.get(rel, {})
                previo = previo if isinstance(previo, dict) else {}
                with tempfile.NamedTemporaryFile(dir=os.path.dirname(archivo), delete=False) as salida:
                    propuesta = salida.name
                    temporales.append(propuesta)
                    with z.open(m) as entrada:
                        shutil.copyfileobj(entrada, salida, 1024 * 1024)
                try:
                    nueva = _fila_archivo(propuesta, rel)
                    if politica and (previo.get("privado") or os.path.exists(r) and not previo.get("sha256")):
                        nueva["privado"] = True
                    if not os.path.exists(r):
                        _copiar(r, propuesta)
                    else:
                        actual = A.sha256_de(r)
                        if actual != nueva["sha256"]:
                            catalogo = _fusionar_catalogo(rel, previo, nueva, r) if origen == "autor" and not reparar else None
                            if catalogo is not None:
                                fusion, choque = catalogo
                                _poner(r, (json.dumps(fusion, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
                                if choque:
                                    conflicto(rel, propuesta)
                            elif nueva.get("privado"):
                                conflicto(rel, propuesta)
                            elif politica == "reemplazar" and previo.get("sha256"):
                                respaldar(rel, r)
                                _copiar(r, propuesta)
                            elif reparar:
                                conflicto(rel, propuesta)
                            elif actual == previo.get("sha256"):
                                _copiar(r, propuesta)
                            elif nueva["sha256"] != previo.get("sha256"):
                                fusion = None
                                if (isinstance(previo.get("json"), dict) and isinstance(nueva.get("json"), dict)
                                        and os.path.getsize(r) <= _limite_json(rel)):
                                    try:
                                        with open(r, encoding="utf-8") as f:
                                            fusion, choque = _mezclar(previo["json"], json.load(f), nueva["json"])
                                    except (ValueError, UnicodeError):
                                        fusion = None
                                if isinstance(fusion, dict):
                                    _poner(r, (json.dumps(fusion, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
                                    if choque:
                                        conflicto(rel, propuesta)
                                else:
                                    conflicto(rel, propuesta)
                    cambios[rel] = nueva
                finally:
                    A._quitar(propuesta)
            for rel in (() if reparar and politica != "reemplazar" else borrar):
                if MC.politica(c, elegidas, _raiz_politicas) != politica:
                    raise A.Cancelado(tr("La política de música ha cambiado; se detiene este componente."))
                r, previo = destino(rel), base.get(rel, {})
                E.sin_enlaces(r)
                if os.path.isfile(r):
                    if origen == "autor" and _es_catalogo(rel):
                        conflicto(rel)
                    elif politica and isinstance(previo, dict) and previo.get("privado"):
                        conflicto(rel)
                    elif isinstance(previo, dict) and previo.get("sha256") and politica == "reemplazar":
                        respaldar(rel, r)
                        os.remove(r)
                    elif isinstance(previo, dict) and A.sha256_de(r) == previo.get("sha256"):
                        os.remove(r)
                    else:
                        conflicto(rel)
                cambios.pop(rel, None)
        _poner(rutas.data(ESTADO), (json.dumps({"formato": 1, "archivos": cambios}, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
        C._apuntar(c.id, c.version, recibo)
        if conflictos:
            _poner(os.path.join(carpeta_conflictos, "conflictos.json"), json.dumps({"componente": c.id, "version": c.version, "archivos": conflictos}, ensure_ascii=False, indent=1).encode("utf-8"))
    except zipfile.BadZipFile:
        raise A.ErrorFirma(tr("El componente está dañado.")) from None
    except OSError as e:
        raise A.error_de_disco(e, tr("instalar el componente")) from e
    finally:
        A._quitar(archivo)
        for propuesta in temporales:
            A._quitar(propuesta)
    mensaje = tr("{nombre} instalado, versión {version}.").format(nombre=c.nombre, version=c.version)
    if conflictos:
        mensaje += " " + tr("Se han conservado {n} archivos con cambios locales. Las propuestas y el informe están en data/actualizacion/componentes_conflictos.").format(n=len(conflictos))
    if respaldos:
        mensaje += " " + tr("Las copias anteriores de {n} archivos están en data/actualizacion/musica_respaldo.").format(n=len(respaldos))
    return mensaje
