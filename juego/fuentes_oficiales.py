"""Copia pasiva de las fuentes de la versión instalada, solo de su autor en GitHub.

Nunca importa ni ejecuta lo descargado. data/source y las referencias editadas se
conservan; cada copia nueva se publica entera después de verificar todos sus blobs.
Esta comprobación usa HTTPS y los objetos de Git, no la firma del instalador.
"""
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
import threading
import time
import urllib.parse
import urllib.request
import uuid
import zipfile

from . import VERSION_BASE as VERSION, actualizador as A, registro, rutas
from .i18n import tr

REPOSITORIO = "hxebolax/PuertoBravo"
API = "https://api.github.com/repos/" + REPOSITORIO
MAX_JSON = 24 * 1024 * 1024
MAX_ZIP = 1024 * 1024 * 1024
MAX_ARCHIVO = 128 * 1024 * 1024
MAX_TOTAL = 2 * 1024 * 1024 * 1024
MAX_ARCHIVOS = 40000
RECIBO = "PROVENANCE.json"
OBLIGATORIOS = {"main.py", "setup_cx.py", "juego/app.py", "juego/__init__.py"}
_CERROJO = threading.Lock()


class ErrorFuentes(A.ErrorActualizacion):
    pass


def _cancelar(cancelado):
    if cancelado and cancelado():
        raise A.Cancelado(tr("Cancelado."))


def _sha(valor):
    if not isinstance(valor, str) or re.fullmatch(r"[0-9a-f]{40}", valor) is None:
        raise ErrorFuentes(tr("GitHub no devolvió una referencia de código válida."))
    return valor


def _rel(nombre):
    if not isinstance(nombre, str) or len(nombre) > 500 or "\\" in nombre or "\x00" in nombre:
        raise ErrorFuentes(tr("Las fuentes contienen una ruta no permitida."))
    partes = nombre.split("/")
    for p in partes:
        if (not p or p in (".", "..") or p[-1:] in (" ", ".") or any(c in p for c in ':<>"|?*')
                or p.split(".")[0].upper() in {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}):
            raise ErrorFuentes(tr("Las fuentes contienen una ruta no permitida."))
    return nombre


def _url_oficial(url):
    prefijos = {"api.github.com": "/repos/" + REPOSITORIO + "/git/",
                "github.com": "/" + REPOSITORIO + "/archive/",
                "codeload.github.com": "/" + REPOSITORIO + "/zip/"}
    try:
        parsed = urllib.parse.urlsplit(url)
        valido = (parsed.scheme == "https" and parsed.hostname in prefijos and parsed.username is None
                  and parsed.password is None and parsed.port is None and not parsed.fragment
                  and parsed.path.startswith(prefijos[parsed.hostname]) and "%" not in parsed.path
                  and ".." not in parsed.path.split("/") and "\\" not in parsed.path)
    except ValueError:
        valido = False
    if not valido:
        raise ErrorFuentes(tr("La descarga de fuentes salió del GitHub oficial."))


def _abrir_oficial(url):
    class SoloOficial(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            _url_oficial(newurl)   # se rechaza antes de hacer la petición a otro destino
            return super().redirect_request(req, fp, code, msg, headers, newurl)
    _url_oficial(url)
    peticion = urllib.request.Request(url, headers={"User-Agent": "PuertoBravo-Fuentes", "Accept": "*/*"})
    return urllib.request.build_opener(SoloOficial()).open(peticion, timeout=A.TIEMPO)


def _conexion(abrir, url):
    _url_oficial(url)
    r = abrir(url)
    try:
        _url_oficial(r.geturl() if hasattr(r, "geturl") else url)
    except Exception:
        r.close()
        raise
    return r


def _json(abrir, ruta, cancelado):
    _cancelar(cancelado)
    with _conexion(abrir, API + ruta) as r:
        datos = bytearray()
        while True:
            _cancelar(cancelado)
            bloque = r.read(65536)
            if not bloque:
                break
            datos.extend(bloque)
            if len(datos) > MAX_JSON:
                raise ErrorFuentes(tr("La lista de fuentes supera el límite permitido."))
    d = json.loads(datos)
    if not isinstance(d, dict):
        raise ErrorFuentes(tr("GitHub no devolvió una referencia de código válida."))
    return d


def resolver(abrir, version, cancelado=None):
    """Exactamente vVERSION: nunca latest, main ni un repositorio configurable."""
    tag = "v" + version
    ref = _json(abrir, "/git/ref/tags/" + urllib.parse.quote(tag, safe=""), cancelado)
    if ref.get("ref") != "refs/tags/" + tag:
        raise ErrorFuentes(tr("No está publicada la etiqueta de fuentes de esta versión."))
    obj = ref.get("object") or {}
    for _ in range(8):
        sha = _sha(obj.get("sha"))
        if obj.get("type") == "commit":
            break
        if obj.get("type") != "tag":
            raise ErrorFuentes(tr("GitHub no devolvió una referencia de código válida."))
        obj = _json(abrir, "/git/tags/" + sha, cancelado).get("object") or {}
    else:
        raise ErrorFuentes(tr("GitHub no devolvió una referencia de código válida."))
    commit = _json(abrir, "/git/commits/" + sha, cancelado)
    if commit.get("sha") != sha:
        raise ErrorFuentes(tr("GitHub no devolvió una referencia de código válida."))
    arbol = _sha((commit.get("tree") or {}).get("sha"))
    d = _json(abrir, "/git/trees/" + arbol + "?recursive=1", cancelado)
    if d.get("sha") != arbol or d.get("truncated") or not isinstance(d.get("tree"), list):
        raise ErrorFuentes(tr("GitHub devolvió una lista de fuentes incompleta."))
    archivos, usados, total = {}, set(), 0
    for e in d["tree"]:
        _cancelar(cancelado)
        rel = _rel(e.get("path"))
        if rel.casefold() in usados:
            raise ErrorFuentes(tr("Las fuentes contienen rutas repetidas."))
        usados.add(rel.casefold())
        if e.get("type") == "tree" and e.get("mode") == "040000":
            continue
        if e.get("type") != "blob" or e.get("mode") not in ("100644", "100755"):
            raise ErrorFuentes(tr("Las fuentes contienen enlaces o módulos externos no admitidos."))
        n = e.get("size")
        if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n <= MAX_ARCHIVO:
            raise ErrorFuentes(tr("Las fuentes superan el tamaño permitido."))
        total += n
        archivos[rel] = {"git_blob": _sha(e.get("sha")), "size": n}
        if total > MAX_TOTAL or len(archivos) > MAX_ARCHIVOS:
            raise ErrorFuentes(tr("Las fuentes superan el tamaño permitido."))
    if not OBLIGATORIOS <= set(archivos):
        raise ErrorFuentes(tr("GitHub devolvió una lista de fuentes incompleta."))
    return tag, sha, arbol, archivos


def _sin_enlaces(p):
    # Los junctions de Windows también son redirecciones; no se siguen al leer o escribir.
    return not p.is_symlink() and not (hasattr(p, "is_junction") and p.is_junction())


def _normalizar_crlf(salida, esperado, cancelado):
    """Git archive aplica eol=crlf; solo aceptamos la conversión al blob exacto.

    No se interpreta texto ni se aplica una regla por extensión. Incluso un
    binario debe coincidir byte por byte con el tamaño y objeto de Git remoto.
    """
    git = hashlib.sha1(("blob " + str(esperado["size"]) + "\0").encode("ascii"))
    sha256, n, pendiente = hashlib.sha256(), 0, b""
    with salida.open("rb") as origen, tempfile.TemporaryFile(dir=salida.parent) as canonico:
        while True:
            _cancelar(cancelado)
            bloque = origen.read(1024 * 1024)
            final = not bloque
            bloque = pendiente + bloque
            pendiente = b""
            if not final and bloque.endswith(b"\r"):
                bloque, pendiente = bloque[:-1], b"\r"
            bloque = bloque.replace(b"\r\n", b"\n")
            n += len(bloque)
            if n > esperado["size"]:
                return None
            git.update(bloque)
            sha256.update(bloque)
            canonico.write(bloque)
            if final:
                break
        if n != esperado["size"] or git.hexdigest() != esperado["git_blob"]:
            return None
        # Cerrar la lectura antes de sustituir los bytes en Windows.
        origen.close()
        canonico.seek(0)
        with salida.open("wb") as destino:
            while bloque := canonico.read(1024 * 1024):
                _cancelar(cancelado)
                destino.write(bloque)
    return sha256.hexdigest()


def _archivo_distinto(rel, esperado=None, tamano=None, git_blob=None):
    registro.info("actualizar", "Archivo de fuentes distinto del árbol de Git",
                  archivo=rel, esperado=esperado, tamano=tamano, git_blob=git_blob)
    raise ErrorFuentes(tr("El archivo de fuentes no coincide con el árbol de Git.") + " " + rel)


def _version_literal(carpeta, version):
    p = carpeta / "juego/__init__.py"
    if p.stat().st_size > 1024 * 1024:
        return False
    arbol = ast.parse(p.read_bytes())
    valores = []
    for n in arbol.body:
        if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "VERSION" for t in n.targets):
            valores.append(n.value.value if isinstance(n.value, ast.Constant) else None)
        elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name) and n.target.id == "VERSION":
            valores.append(n.value.value if isinstance(n.value, ast.Constant) else None)
    return valores == [version]


def _copia_intacta(carpeta, version, commit, arbol, remoto, cancelado):
    try:
        if not _sin_enlaces(carpeta) or not _sin_enlaces(carpeta / "source") or not _sin_enlaces(carpeta / RECIBO):
            return None
        if (carpeta / RECIBO).stat().st_size > MAX_JSON:
            return None
        d = json.loads((carpeta / RECIBO).read_text(encoding="utf-8"))
        if d.get("repository") != REPOSITORIO or d.get("version") != version or d.get("commit") != commit:
            return None
        esperado = d.get("files")
        if not isinstance(esperado, dict) or set(esperado) != set(remoto) or d.get("tree") != arbol:
            return None
        if any(esperado[p].get("git_blob") != x["git_blob"] or esperado[p].get("size") != x["size"] for p, x in remoto.items()):
            return None
        reales = set()
        for base, dirs, files in os.walk(carpeta / "source", followlinks=False):
            _cancelar(cancelado)
            if any(not _sin_enlaces(Path(base) / n) for n in dirs + files):
                return None
            for nombre in files:
                p = Path(base) / nombre
                rel = p.relative_to(carpeta / "source").as_posix()
                reales.add(rel)
                if rel not in esperado or p.stat().st_size != esperado[rel]["size"]:
                    return None
                git = hashlib.sha1(("blob " + str(remoto[rel]["size"]) + "\0").encode("ascii"))
                sha256 = hashlib.sha256()
                with p.open("rb") as f:
                    while bloque := f.read(1024 * 1024):
                        _cancelar(cancelado)
                        git.update(bloque)
                        sha256.update(bloque)
                if git.hexdigest() != remoto[rel]["git_blob"] or sha256.hexdigest() != esperado[rel]["sha256"]:
                    return None
        return d if reales == set(esperado) and _version_literal(carpeta / "source", version) else None
    except (OSError, ValueError, KeyError, TypeError, AttributeError, SyntaxError):
        return None


def sincronizar(version=VERSION, abrir=None, cancelado=None, progreso=None):
    """Devuelve ruta y procedencia; solo publica después de validar todos los archivos."""
    from . import edicion_comunidad as E
    if E.activa():
        raise ErrorFuentes(E.fuentes_texto())
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)+(?:[-+][A-Za-z0-9.-]+)?", version):
        raise ErrorFuentes(tr("La versión instalada no tiene una etiqueta de fuentes válida."))
    if not _CERROJO.acquire(blocking=False):
        raise ErrorFuentes(tr("Ya hay una comprobación de fuentes en marcha."))
    temporal = None
    try:
        abrir = abrir or _abrir_oficial
        if progreso:
            progreso(tr("Comprobando la etiqueta oficial de esta versión."))
        tag, commit, arbol, esperados = resolver(abrir, version, cancelado)
        raiz = Path(rutas.data("fuentes_oficiales"))
        if not _sin_enlaces(raiz) or not _sin_enlaces(raiz.parent):
            raise ErrorFuentes(tr("La carpeta de fuentes no puede ser un enlace."))
        raiz.mkdir(parents=True, exist_ok=True)
        for c in sorted(raiz.glob(version + "*")):
            if c.name != version and not c.name.startswith(version + "-recuperada-"):
                continue
            d = _copia_intacta(c, version, commit, arbol, esperados, cancelado)
            if d is not None:
                return {"path": str(c), "commit": commit, "reused": True, "receipt": d}
        temporal = Path(tempfile.mkdtemp(prefix=".fuentes-", dir=raiz))
        archivo = temporal / "source.zip"
        url = "https://codeload.github.com/" + REPOSITORIO + "/zip/" + commit
        acumulado, hash_zip = 0, hashlib.sha256()
        with _conexion(abrir, url) as r, archivo.open("wb") as f:
            while True:
                _cancelar(cancelado)
                bloque = r.read(1024 * 1024)
                if not bloque:
                    break
                acumulado += len(bloque)
                if acumulado > MAX_ZIP:
                    raise ErrorFuentes(tr("Las fuentes superan el tamaño permitido."))
                f.write(bloque)
                hash_zip.update(bloque)
                if progreso:
                    progreso(tr("Descargando fuentes: {n} kilobytes.").format(n=acumulado // 1024))
        destino = temporal / "source"
        destino.mkdir()
        recibidos, prefijo, total = {}, None, 0
        with zipfile.ZipFile(archivo) as z:
            if len(z.infolist()) > MAX_ARCHIVOS * 2:
                raise ErrorFuentes(tr("Las fuentes superan el tamaño permitido."))
            for m in z.infolist():
                _cancelar(cancelado)
                nombre = _rel(m.filename.rstrip("/"))
                primero, sep, rel = nombre.partition("/")
                if prefijo is None:
                    prefijo = primero
                if primero != prefijo or m.flag_bits & 1 or (m.external_attr >> 16) & 0o170000 == 0o120000:
                    raise ErrorFuentes(tr("Las fuentes contienen una ruta no permitida."))
                if m.is_dir():
                    continue
                if not sep or rel not in esperados or rel in recibidos:
                    _archivo_distinto(rel or nombre)
                esperado = esperados[rel]
                # Cada LF del blob puede ocupar CRLF en el archivo de GitHub.
                if not esperado["size"] <= m.file_size <= esperado["size"] * 2:
                    _archivo_distinto(rel, esperado, m.file_size)
                total += m.file_size
                if total > MAX_TOTAL:
                    raise ErrorFuentes(tr("Las fuentes superan el tamaño permitido."))
                salida = destino.joinpath(*rel.split("/"))
                salida.parent.mkdir(parents=True, exist_ok=True)
                git = hashlib.sha1(("blob " + str(m.file_size) + "\0").encode("ascii"))
                sha256, n = hashlib.sha256(), 0
                with z.open(m) as origen, salida.open("xb") as f:
                    while True:
                        _cancelar(cancelado)
                        bloque = origen.read(1024 * 1024)
                        if not bloque:
                            break
                        n += len(bloque)
                        if n > m.file_size:
                            raise ErrorFuentes(tr("Las fuentes superan el tamaño permitido."))
                        git.update(bloque)
                        sha256.update(bloque)
                        f.write(bloque)
                if n != m.file_size:
                    _archivo_distinto(rel, esperado, n, git.hexdigest())
                normalizado = n != esperado["size"] or git.hexdigest() != esperado["git_blob"]
                verificado = _normalizar_crlf(salida, esperado, cancelado) if normalizado else sha256.hexdigest()
                if verificado is None:
                    _archivo_distinto(rel, esperado, n, git.hexdigest())
                recibidos[rel] = dict(esperado, sha256=verificado, archive_crlf_normalized=normalizado)
                if progreso:
                    progreso(tr("Verificando fuentes: {n} de {total} archivos.").format(n=len(recibidos), total=len(esperados)))
        if set(recibidos) != set(esperados):
            _archivo_distinto(", ".join(sorted(set(esperados) - set(recibidos))[:5]))
        if not _version_literal(destino, version):
            raise ErrorFuentes(tr("La versión de las fuentes no coincide con el juego instalado."))
        archivo.unlink()
        recibo = dict(schema=1, repository=REPOSITORIO, version=version, tag=tag, commit=commit, tree=arbol,
                      archive_url=url, archive_sha256=hash_zip.hexdigest(), archive_size=acumulado,
                      verified_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), files=recibidos)
        (temporal / RECIBO).write_text(json.dumps(recibo, ensure_ascii=False, indent=2), encoding="utf-8")
        _cancelar(cancelado)
        final = raiz / version
        if final.exists() or final.is_symlink():
            final = raiz / (version + "-recuperada-" + uuid.uuid4().hex)
        temporal.rename(final)   # mismo volumen, nombre nuevo; las copias previas jamás se sustituyen
        temporal = None
        return {"path": str(final), "commit": commit, "reused": False, "receipt": recibo}
    except (OSError, ValueError, zipfile.BadZipFile, KeyError, TypeError, AttributeError, SyntaxError) as e:
        raise ErrorFuentes(tr("No se pudieron verificar las fuentes oficiales: {motivo}").format(motivo=str(e))) from e
    finally:
        if temporal is not None and temporal.parent == raiz and temporal.name.startswith(".fuentes-") and _sin_enlaces(temporal):
            shutil.rmtree(temporal, ignore_errors=True)
        _CERROJO.release()


def abrir_menu(app):
    from . import edicion_comunidad as E
    if E.activa():
        app.decir(E.fuentes_texto(), True)
        return
    """Comprobación manual o reintento; la misma tarea sirve para el arranque."""
    from .menus_actualizar import Tarea, _abrir
    if getattr(app, "fuentes_tarea", None) is not None:
        app.decir(tr("Ya hay una comprobación de fuentes en marcha."), True)
        return
    app.fuentes_pendientes = False
    def trabajo(tarea):
        try:
            return sincronizar(abrir=_abrir(app), cancelado=lambda: tarea.cancelada,
                               progreso=lambda texto: setattr(tarea, "estado", texto))
        finally:
            app.fuentes_trabajando = False
    def fin(resultado, error):
        # Tarea puede devolver el control mientras una lectura cancelada termina.
        if not getattr(app, "fuentes_trabajando", False):
            app.fuentes_tarea = None
        if error is not None:
            app.fuentes_error = str(error)
            app.son("error")
            app.decir(tr("Fuentes oficiales: {motivo} Puedes reintentarlo en Opciones, Actualizaciones.").format(motivo=str(error)), True)
            registro.info("actualizar", "Fuentes oficiales sin actualizar", motivo=str(error))
            return
        app.fuentes_error = None
        app.cfg["fuentes_version"], app.cfg["fuentes_ruta"] = VERSION, resultado["path"]
        app.cfg.guardar()
        app.decir(tr("Fuentes oficiales verificadas en {ruta}. Tu código de data/source se conserva y no se ejecuta la copia descargada.").format(ruta=resultado["path"]), True)
    tarea = Tarea(app, tr("Comprobar las fuentes oficiales de la versión instalada"), trabajo, fin)
    app.fuentes_tarea, app.fuentes_trabajando = tarea, True
    app.abrir(tarea)


def pendiente(app):
    """Comprobación barata de arranque: los hashes y la red pertenecen a la tarea."""
    from . import edicion_comunidad as E
    if E.activa() or not app.cfg["fuentes_auto"]:
        return False
    if app.cfg["fuentes_version"] != VERSION:
        return True
    p = Path(app.cfg["fuentes_ruta"])
    raiz = Path(rutas.data("fuentes_oficiales"))
    if p.parent != raiz or (p.name != VERSION and not p.name.startswith(VERSION + "-recuperada-")):
        return True
    return not (_sin_enlaces(raiz) and _sin_enlaces(p) and _sin_enlaces(p / "source")
                and (p / RECIBO).is_file() and all((p / "source" / rel).is_file() for rel in OBLIGATORIOS))


def paso(app):
    """Solo después del juego y sus componentes, en el menú principal o una pausa local."""
    from . import edicion_comunidad as E
    if E.activa():
        app.fuentes_pendientes = False
        return
    from .menus import Menu
    from .menus_actualizar import Tarea
    if getattr(app, "fuentes_tarea", None) is not None and not getattr(app, "fuentes_trabajando", False):
        app.fuentes_tarea = None
    if not getattr(app, "fuentes_pendientes", False) or not app.cfg["fuentes_auto"]:
        return
    if (getattr(app, "act_comprobando", False) or getattr(app, "act_aviso", None) is not None
            or getattr(app, "comp_aviso", 0) or getattr(app, "enlace", None) is not None
            or not app.pila or getattr(app, "tareas_fondo", []) or any(isinstance(t, Tarea) for t in app.pila)):
        return
    p = app.partida
    if p is not None and (p.en_servidor or p.online_activo() or not isinstance(app.pila[-1], Menu)):
        return
    if p is None and len(app.pila) != 1:
        return
    abrir_menu(app)
