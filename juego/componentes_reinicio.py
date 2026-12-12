"""Componentes firmados: preparar, cerrar el motor y aplicar o recuperar sus archivos."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import uuid
import zipfile

from . import rutas
from . import actualizador as A
from . import componentes as C
from . import edicion_comunidad as E, musica_componentes as MC, musica_personal as MP
from . import componentes_comunidad as CC

ARG = "--componentes-preparados"
ARG_REINICIO = "--componentes-reiniciados"
CARPETA = "data/actualizacion/componentes_reinicio"
_BLOQUEADOS = {"esperando", "preparando", "aplicando", "fallo", "no_cierra",
               "restauracion_incompleta", "duplicado", "ocupado"}
_TERMINADOS = {"terminado", "fallo", "no_cierra", "restauracion_incompleta", "cancelado"}
_INTERRUMPIDOS = {"esperando", "preparando", "aplicando"}
_ESTADOS = _BLOQUEADOS | _TERMINADOS | {"preparado"}
_REINICIO = frozenset()
_METADATA = {"data/componentes.json", "data/componentes_de_serie.json",
             "data/componentes_base_comunidad.json", "data/componentes_bases_comunidad.json",
             "data/edicion_comunidad.json"}
_INMUTABLES = _METADATA - {"data/componentes.json", "data/componentes_bases_comunidad.json"}


def _normal(p):
    s = os.fspath(p)
    if os.name == "nt":
        if s.startswith("\\\\?\\UNC\\"):
            s = "\\\\" + s[8:]
        elif s.startswith("\\\\?\\"):
            s = s[4:]
    return Path(os.path.abspath(s))


def _fs(p):
    s = str(_normal(p))
    if os.name == "nt":
        return "\\\\?\\UNC\\" + s[2:] if s.startswith("\\\\") else "\\\\?\\" + s
    return s


def _stat(p):
    try:
        return os.lstat(_fs(p))
    except FileNotFoundError:
        return None


def _segura(p):
    p = _normal(p)
    for q in (p, *p.parents):
        s = _stat(q)
        if s and (stat.S_ISLNK(s.st_mode) or getattr(s, "st_file_attributes", 0) & 0x400):
            raise ValueError("Ruta de componente no válida")
    return p


def _sha(p):
    p = _segura(p)
    s = _stat(p)
    if s is None:
        return None
    if not stat.S_ISREG(s.st_mode):
        raise ValueError("El destino del componente no es un archivo")
    with open(_fs(p), "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _mkdir(p):
    p = _segura(p)
    os.makedirs(_fs(p), exist_ok=True)
    _segura(p)


def _json(p, d):
    p = _segura(p)
    _mkdir(p.parent)
    tmp = _segura(p.parent / ("." + p.name + "." + uuid.uuid4().hex + ".tmp"))
    try:
        with open(_fs(tmp), "x", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        _segura(p)
        os.replace(_fs(tmp), _fs(p))
    finally:
        if _stat(tmp) is not None:
            os.unlink(_fs(_segura(tmp)))


def _leer(p):
    p = _segura(p)
    if not _stat(p) or _stat(p).st_size > 16 * 1024 * 1024:
        raise ValueError("Plan de componentes no válido")
    with open(_fs(p), encoding="utf-8") as f:
        return json.load(f)


def _rel(s):
    if not isinstance(s, str) or not s or "\\" in s or any(c in s for c in ':*?"<>|'):
        raise ValueError("Ruta de componente no válida")
    partes = s.split("/")
    reservados = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
    if (any(p in ("", ".", "..") or p.endswith((" ", ".")) or p.split(".")[0].upper() in reservados for p in partes)
            or any(ord(c) < 32 for c in s)):
        raise ValueError("Ruta de componente no válida")
    return s


def _reemplazar(origen, destino, esperado):
    """Copia verificada y reemplazo atómico; nunca trunca el archivo vivo."""
    origen, destino = _segura(origen), _segura(destino)
    if _sha(origen) != esperado or esperado is None:
        raise ValueError("Los bytes del componente han cambiado")
    _mkdir(destino.parent)
    tmp = _segura(destino.parent / ("." + destino.name + "." + uuid.uuid4().hex + ".nuevo"))
    try:
        with open(_fs(tmp), "xb") as f, open(_fs(origen), "rb") as entrada:
            shutil.copyfileobj(entrada, f, 1024 * 1024)
            f.flush()
            os.fsync(f.fileno())
        if _sha(tmp) != esperado:
            raise ValueError("Los bytes del componente han cambiado")
        _segura(destino)
        os.replace(_fs(tmp), _fs(destino))
        if _sha(destino) != esperado:
            raise ValueError("Los bytes del componente han cambiado")
    finally:
        if _stat(tmp) is not None:
            os.unlink(_fs(_segura(tmp)))


@contextmanager
def _cerrojo(raiz):
    """Un único trabajador del juego. El SO libera el bloqueo incluso al morir."""
    import msvcrt
    p = _segura(raiz / CARPETA / "trabajador.lock")
    _mkdir(p.parent)
    with open(_fs(p), "a+b") as f:
        if os.fstat(f.fileno()).st_size == 0:
            f.write(b"0")
            f.flush()
        f.seek(0)
        try:
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            yield False
            return
        try:
            yield True
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def _kernel():
    import ctypes
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k.OpenProcess.restype = wintypes.HANDLE
    k.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    k.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    return k


def _creacion(k, h):
    import ctypes
    from ctypes import wintypes
    t = [wintypes.FILETIME() for _ in range(4)]
    if not k.GetProcessTimes(h, *(ctypes.byref(x) for x in t)):
        raise OSError(ctypes.get_last_error(), "GetProcessTimes")
    return (t[0].dwHighDateTime << 32) | t[0].dwLowDateTime


def _identidad(pid):
    import ctypes
    k = _kernel()
    h = k.OpenProcess(0x1000, False, pid)
    if not h:
        raise OSError(ctypes.get_last_error(), "OpenProcess")
    try:
        return _creacion(k, h)
    finally:
        k.CloseHandle(h)


def _esperar(pid, identidad, segundos=180):
    import ctypes
    k = _kernel()
    h = k.OpenProcess(0x100000 | 0x1000, False, pid)
    if not h:
        return ctypes.get_last_error() == 87
    try:
        return _creacion(k, h) == identidad and k.WaitForSingleObject(h, int(segundos * 1000)) == 0
    finally:
        k.CloseHandle(h)


def _reconstruir(firma):
    return C._reinicio_componente(firma)


def _ubicacion(p):
    raiz, p = _segura(rutas.base()), _segura(p)
    if p.name != "plan.json" or p.parent.parent != raiz / CARPETA or str(uuid.UUID(p.parent.name)) != p.parent.name:
        raise ValueError("Plan de componentes fuera de su carpeta")
    return raiz, p


def _plan(p):
    raiz, p = _ubicacion(p)
    d = _leer(p)
    if (not isinstance(d, dict) or d.get("formato") != 1 or _normal(d.get("raiz", "")) != raiz
            or not isinstance(d.get("estado"), str) or d["estado"] not in _ESTADOS
            or type(d.get("pid")) is not int or not 0 < d["pid"] < 2**32
            or type(d.get("identidad")) is not int or d["identidad"] <= 0
            or not isinstance(d.get("componentes"), list) or not 0 < len(d["componentes"]) <= 128):
        raise ValueError("Plan de componentes no válido")
    return raiz, p, d


def _filas_plan(d):
    """Autoridad del plan, separada de los bytes descargados que pueden dañarse."""
    filas, ids = [], set()
    for i, row in enumerate(d["componentes"]):
        if not isinstance(row, dict):
            raise ValueError("Fila de componente no válida")
        c = _reconstruir(row["firma"])
        if c.id in ids or row["archivo"] != f"{i}.zip":
            raise ValueError("Componente cambiado")
        ids.add(c.id)
        filas.append((c, row["archivo"]))
    return filas


def _archivos(d, carpeta):
    filas, permitidos, nombres = [], set(), {}
    for c, nombre in _filas_plan(d):
        arc = _segura(carpeta / nombre)
        if _sha(arc) != c.sha256 or _stat(arc).st_size != c.tamano:
            raise ValueError("Componente cambiado")
        with zipfile.ZipFile(_fs(arc)) as z:
            miembros = C._comprobar_zip(z, c.tipo)
            if sum(m.file_size for m in miembros) > C.A.MAX_EXPANDIDO:
                raise ValueError("Componente demasiado grande")
            if z.testzip() is not None:
                raise ValueError("Los bytes del componente están dañados")
            vistos = set()
            for m in miembros:
                rel = _rel(m.filename[:-1] if m.is_dir() else m.filename)
                if rel.casefold() in vistos:
                    raise ValueError("Ruta duplicada del componente")
                vistos.add(rel.casefold())
            for rel in [m.filename for m in miembros if not m.is_dir()] + list(c.borra):
                _rel(rel)
                if MP.es_personal(rel):
                    raise ValueError("El componente intenta tocar música personal")
                if E.activa():
                    CC.ruta_permitida(rel, c.tipo)
                if not any(rel.startswith(prefijo) for prefijo in C.TIPOS[c.tipo]):
                    raise ValueError("Componente fuera de su categoría")
                if rel.casefold() in nombres and nombres[rel.casefold()] != rel:
                    raise ValueError("Alias de rutas entre componentes")
                nombres[rel.casefold()] = rel
                permitidos.add(rel)
        filas.append((c, arc))
    return filas, permitidos


def preparar(cuales, progreso=None, cancelado=None, abrir=None, *, _politicas_musica=None):
    politicas = MC.leer() if _politicas_musica is None else _politicas_musica
    if E.activa():
        cuales = MC.permitidos(cuales, politicas)
        if not cuales:
            return None
    if not 0 < len(cuales) <= 128:
        raise ValueError("Número de componentes no válido")
    raiz = _segura(rutas.base())
    carpeta = _segura(raiz / CARPETA / str(uuid.uuid4()))
    _mkdir(carpeta)
    filas = []
    for c in cuales:
        real = C._reinicio_comprobar(c)
        if "/" in _rel(real.archivo):
            raise ValueError("Nombre del archivo de componente no válido")
        evidencia = json.loads(json.dumps([*real._componente_firmado, real.id]))
        descarga = _segura(carpeta / "descargas" / str(len(filas)))
        _mkdir(descarga)
        archivo = _segura(C._reinicio_descargar(real, carpeta=_fs(descarga), progreso=progreso,
                                              cancelado=cancelado, abrir=abrir))
        if archivo.parent != descarga or _sha(archivo) != real.sha256:
            raise ValueError("Descarga de componente fuera de su carpeta")
        if cancelado and cancelado():
            raise A.Cancelado("Cancelado")
        destino = _segura(carpeta / f"{len(filas)}.zip")
        os.replace(_fs(archivo), _fs(destino))
        filas.append({"firma": evidencia, "archivo": destino.name})
    d = {"formato": 1, "raiz": str(raiz), "pid": os.getpid(), "identidad": _identidad(os.getpid()),
         "estado": "preparado", "componentes": filas, "musica": politicas}
    _archivos(d, carpeta)  # Todo el paquete es válido antes de pedir el cierre del juego.
    _json(carpeta / "plan.json", d)
    return str(carpeta / "plan.json")


def _salidas(raiz, plan, d):
    filas, permitidos = _archivos(d, plan.parent)
    politicas = d.get("musica", {})
    if E.activa():
        elegidas = [(c, arc) for c, arc in filas if MC.politica(c, politicas, str(raiz)) != "conservar"]
        if len(elegidas) != len(filas):
            permitidos = set()
            for c, arc in elegidas:
                with zipfile.ZipFile(_fs(arc)) as z:
                    permitidos.update(m.filename for m in z.infolist() if not m.is_dir())
                permitidos.update(c.borra)
        filas = elegidas
    shadow, backup = _segura(plan.parent / "trabajo"), _segura(plan.parent / "anterior")
    if _stat(shadow) is not None or _stat(backup) is not None:
        raise ValueError("La preparación del componente ya existe")
    _mkdir(shadow / "data")
    _mkdir(backup)
    targets = permitidos | {C._desactivado(r) for r in permitidos} | _METADATA
    originales = {r: _sha(raiz / r) for r in targets}
    for rel in sorted(targets):
        if originales[rel] is not None:
            _reemplazar(raiz / rel, shadow / rel, originales[rel])
    data, base, trabajo = rutas.DATA, rutas.base, A.carpeta_trabajo
    try:
        rutas.DATA, rutas.base = _fs(shadow / "data"), lambda: _fs(shadow)
        A.carpeta_trabajo = lambda: _fs(shadow / "data/actualizacion")
        for c, arc in filas:
            incoming = _segura(plan.parent / ("usar-" + arc.name))
            _reemplazar(arc, incoming, c.sha256)
            C.instalar(c, _archivo=_fs(incoming), _politicas_musica=politicas, _raiz_politicas=str(raiz))
    finally:
        rutas.DATA, rutas.base, A.carpeta_trabajo = data, base, trabajo
    for basepath, dirs, files in os.walk(_fs(shadow), followlinks=False):
        for name in dirs + files:
            p = _segura(Path(basepath) / name)
            if name in dirs:
                continue
            rel = _rel(p.relative_to(shadow).as_posix())
            if rel not in targets:
                if not rel.startswith(("data/actualizacion/componentes_conflictos/", "data/actualizacion/musica_respaldo/")):
                    raise ValueError("Resultado fuera de las rutas del componente")
                targets.add(rel)
                originales[rel] = _sha(raiz / rel)
    salidas = {r: _sha(shadow / r) for r in targets}
    if any(salidas[r] != originales[r] for r in _INMUTABLES):
        raise ValueError("La identidad de la edición ha cambiado")
    cambios = sorted((r for r in targets if salidas[r] != originales[r]), key=lambda r: (r in _METADATA, r.casefold()))
    for rel in cambios:
        if _sha(raiz / rel) != originales[rel]:
            raise ValueError("El archivo local cambió durante la preparación")
        if originales[rel] is not None:
            _reemplazar(raiz / rel, backup / rel, originales[rel])
    return shadow, backup, originales, salidas, cambios


def _restaurar(raiz, backup, intentados, originales, salidas):
    errores = []
    for rel in reversed(intentados):
        try:
            dest = _segura(raiz / rel)
            actual = _sha(dest)
            if actual == originales[rel]:
                continue
            if actual != salidas[rel]:
                raise ValueError("Un archivo cambió después de la copia; no se sobrescribe")
            if originales[rel] is None:
                os.unlink(_fs(dest))
            else:
                _reemplazar(backup / rel, dest, originales[rel])
        except (OSError, ValueError) as error:
            errores.append(f"{rel}: {type(error).__name__}")
    if errores or any(_sha(raiz / r) != originales[r] for r in intentados):
        raise ValueError("Restauración incompleta")


def _recuperar_fallo(raiz, plan, d, intentados, originales, salidas, backup, error, usable):
    """Siempre deja el resultado; los errores inesperados conservan su traza al propagarse."""
    d.update(estado="fallo", error=f"{type(error).__name__}: {error}"[:1000])
    recuperado = not intentados and usable
    try:
        if intentados:
            _restaurar(raiz, backup, intentados, originales, salidas)
            recuperado = True
    except (OSError, ValueError) as recuperacion:
        d["error_recuperacion"] = f"{type(recuperacion).__name__}: {recuperacion}"[:1000]
    finally:
        if intentados and not recuperado:
            d["estado"] = "restauracion_incompleta"
            if "error_recuperacion" not in d:
                recuperacion = sys.exception()
                d["error_recuperacion"] = f"{type(recuperacion).__name__}: {recuperacion}"[:1000]
        d["utilizable"] = recuperado
        _json(plan, d)
    return recuperado


def _transaccion(plan, esperar):
    raiz, plan, d = _plan(plan)
    with _cerrojo(raiz) as adquirido:
        if not adquirido or d.get("estado") != "preparado":
            return False, False
        # Releer bajo el cerrojo evita reutilizar un estado leído por otro trabajador.
        _, _, d = _plan(plan)
        if d.get("estado") != "preparado":
            return False, False
        d["estado"], d["utilizable"] = "esperando", False
        _json(plan, d)
        if not esperar(d["pid"], d["identidad"]):
            d["estado"] = "no_cierra"
            _json(plan, d)
            return False, False
        sesion = _segura(raiz / CARPETA / f'sesion-{d["pid"]}-{d["identidad"]}.json')
        try:
            with open(_fs(sesion), "x", encoding="utf-8") as f:
                json.dump({"plan": plan.parent.name}, f)
        except FileExistsError:
            d["estado"] = "duplicado"
            _json(plan, d)
            return False, False
        intentados, originales, salidas, backup = [], {}, {}, None
        usable, terminado, error = False, False, None
        try:
            _filas_plan(d)
            usable = True  # El plan firmado es válido; preparar solo escribe en su copia privada.
            d["estado"] = "preparando"
            _json(plan, d)
            shadow, backup, originales, salidas, cambios = _salidas(raiz, plan, d)
            d.update(estado="aplicando", originales=originales, resultados=salidas, intentados=[])
            _json(plan, d)
            for rel in cambios:
                if _sha(raiz / rel) != originales[rel]:
                    raise ValueError("El archivo local cambió antes de la copia")
                intentados.append(rel)
                d["intentados"] = list(intentados)
                _json(plan, d)
                usable = False
                if salidas[rel] is None:
                    os.unlink(_fs(_segura(raiz / rel)))
                else:
                    _reemplazar(shadow / rel, raiz / rel, salidas[rel])
            if any(_sha(raiz / r) != salidas[r] for r in cambios):
                raise ValueError("La comprobación de la instalación no coincide")
            d.update(estado="terminado", utilizable=True)
            _json(plan, d)
            terminado = True
            return True, True
        except (A.ErrorActualizacion, OSError, ValueError, TypeError, KeyError, zipfile.BadZipFile) as esperado:
            error = esperado
        finally:
            if not terminado:
                # Incluso un fallo de programación restaura lo intentado antes de propagarse.
                # No se inicia registro aquí: el trabajador aún no pasó por main.registro.iniciar.
                usable = _recuperar_fallo(raiz, plan, d, intentados, originales, salidas, backup,
                                         error if error is not None else sys.exception(), usable)
        return False, usable


def aplicar(plan, esperar=None):
    """Aplica una sola vez. Solo el trabajador puede decidir reabrir el juego."""
    return _transaccion(plan, esperar or _esperar)[0]


def necesita(cuales):
    return A.puede_instalar() and any(c.tipo == "voces" or E.activa() and c.tipo in ("musica", "radio") for c in cuales)


def _comando():
    if getattr(sys, "frozen", False):
        exe = _segura(sys.executable)
        if exe.parent != _segura(rutas.base()) or exe.name.casefold() != A.EJECUTABLE.casefold():
            raise ValueError("El ejecutable no pertenece a esta instalación")
        return [str(exe)]
    return [sys.executable, str(Path(__file__).resolve().parents[1] / "main.py")]


def lanzar(plan):
    raiz, plan, d = _plan(plan)
    if d.get("estado") != "preparado":
        raise ValueError("La instalación de componentes ya se ha iniciado")
    return subprocess.Popen(_comando() + [ARG, str(plan)], cwd=str(raiz), creationflags=0x08000000)


def entrada(plan):
    # Debe entrar antes de importar el motor de voz o el mezclador.
    comprobado = None
    try:
        raiz, plan, d = _plan(plan)
        _filas_plan(d)
        comprobado = plan
        ok, usable = _transaccion(plan, _esperar)
        if usable:
            d = _leer(plan)
            d["reabrir_intentado"] = True
            d["reinicio_token"] = uuid.uuid4().hex + uuid.uuid4().hex
            _json(plan, d)
            try:
                subprocess.Popen(_comando() + [ARG_REINICIO, str(plan), d["reinicio_token"]], cwd=str(raiz))
            except (OSError, ValueError) as e:
                d["error_reabrir"] = type(e).__name__
                _json(plan, d)
                _fallo_visible(plan)
                return 1
            # El hijo registra su identidad al consumir el token. No competir
            # aquí por el cerrojo con su arranque ni pisar su estado consumido.
        elif not ok:
            d = _leer(plan)
            if (d.get("estado") in ("no_cierra", "restauracion_incompleta")
                    or d.get("estado") == "fallo" and d.get("utilizable") is not True):
                _fallo_visible(plan)
        return 0 if ok else 1
    except (A.ErrorActualizacion, OSError, ValueError, TypeError, KeyError, zipfile.BadZipFile) as error:
        if comprobado is not None:
            try:
                _fallo_visible(comprobado, error=error)
            except (OSError, ValueError, TypeError, KeyError):
                pass  # El código 1 sigue rechazando el inicio si tampoco se puede escribir el aviso.
        return 1


def cancelar(plan):
    raiz, plan, d = _plan(plan)
    with _cerrojo(raiz) as adquirido:
        if not adquirido:
            return False
        _, _, d = _plan(plan)
        if d.get("estado") != "preparado":
            return False
        d["estado"] = "cancelado"
        _json(plan, d)
        return True


def registrar_reinicio(plan, token):
    """El token solo evita un bucle de reintento en este arranque; no instala."""
    global _REINICIO
    try:
        raiz, plan, d = _plan(plan)
        if not isinstance(token, str) or len(token) != 64 or any(c not in "0123456789abcdef" for c in token):
            return False
        with _cerrojo(raiz) as adquirido:
            if not adquirido:
                return False
            _, _, d = _plan(plan)
            if (d.get("estado") not in ("terminado", "fallo") or d.get("utilizable") is not True
                    or not d.get("reabrir_intentado") or d.get("reinicio_consumido")
                    or d.get("reinicio_token") != token):
                return False
            pares = frozenset((c.id, c.version) for c in (_reconstruir(r["firma"]) for r in d["componentes"]))
            d["reinicio_consumido"] = True
            d["pid_reabierto"] = os.getpid()
            d["identidad_reabierta"] = _identidad(os.getpid())
            _json(plan, d)
            _REINICIO = pares
            return True
    except (A.ErrorActualizacion, OSError, ValueError, TypeError, KeyError):
        return False


def _planes():
    base = _segura(Path(rutas.base()) / CARPETA)
    if _stat(base) is None:
        return
    for nombre in sorted(os.listdir(_fs(base))):
        try:
            if str(uuid.UUID(nombre)) != nombre:
                continue
            plan = _segura(base / nombre / "plan.json")
            if _stat(plan) is not None:
                yield plan
        except ValueError:
            continue


def bloqueados(cuales):
    malos = set(_REINICIO)
    try:
        planes = list(_planes())
    except (OSError, ValueError):
        return []  # No se inicia una instalación automática con un diario inaccesible.
    for path in planes:
        try:
            _, _, d = _plan(path)
            if d.get("estado") in _BLOQUEADOS:
                recuperable = (d["estado"] in ("no_cierra", "duplicado")
                               or d["estado"] == "fallo" and d.get("utilizable") is True)
                mismo_arranque = d["pid"] == os.getpid() and d["identidad"] == _identidad(os.getpid())
                if recuperable and not mismo_arranque:
                    continue
                for row in d["componentes"]:
                    c = _reconstruir(row["firma"])
                    malos.add((c.id, c.version))
        except (A.ErrorActualizacion, ValueError, KeyError, TypeError, OSError, StopIteration):
            return []
    return [c for c in cuales if (c.id, c.version) not in malos]


def _resultado(d, path):
    from .i18n import tr
    estado = d.get("estado")
    if d.get("error_reabrir"):
        return tr("No se pudo volver a abrir el juego. Consulta el registro de componentes en {ruta}.").format(ruta=str(path.parent))
    if d.get("estado_interrumpido"):
        return tr("La instalación de componentes se interrumpió. No se reintenta automáticamente ni se ha verificado la recuperación. Consulta el registro en {ruta}.").format(ruta=str(path.parent))
    if estado == "terminado":
        return tr("Los componentes preparados se han instalado y verificado después de cerrar el juego.")
    if estado == "cancelado":
        return tr("La instalación de componentes se canceló. No se cambiaron los archivos del juego.")
    if estado == "no_cierra":
        return tr("El juego no se cerró a tiempo. No se instalaron los componentes ni se abrió otra instancia. Se podrá reintentar automáticamente en el próximo inicio independiente del juego.")
    if estado == "fallo" and d.get("utilizable"):
        return tr("No se pudieron instalar los componentes. La versión anterior se ha conservado o recuperado. Se podrá reintentar automáticamente en el próximo inicio independiente del juego.")
    return tr("No se pudo verificar la recuperación de los componentes. El juego no se vuelve a abrir automáticamente. El registro y la copia anterior están en {ruta}.").format(ruta=str(path.parent))


def _fallo_visible(plan, error=None):
    """Aviso accesible independiente; nunca intenta cargar el juego averiado."""
    raiz, plan = _ubicacion(plan)
    with _cerrojo(raiz) as adquirido:
        if not adquirido:
            return
        valido = True
        try:
            _, _, d = _plan(plan)
        except (OSError, ValueError, TypeError, KeyError) as invalido:
            if error is None:
                raise
            d = {"error_diario": type(invalido).__name__}
            valido = False
        marca = _segura(plan.parent / "aviso-fatal.txt")
        if d.get("fallo_mostrado") or _stat(marca) is not None:
            return
        if error is not None:
            d.update(estado="restauracion_incompleta", utilizable=False,
                     error=f"{type(error).__name__}: {error}"[:1000])
        log = _segura(plan.parent / "resultado.txt")
        tmp = _segura(log.parent / ("resultado-" + uuid.uuid4().hex + ".tmp"))
        with open(_fs(tmp), "x", encoding="utf-8") as f:
            f.write(_resultado(d, plan) + "\n\n" + str(plan) + "\n")
            f.write(str(d.get("error", "")) + "\n" + str(d.get("error_recuperacion", "")) + "\n")
            f.flush()
            os.fsync(f.fileno())
        _segura(log)
        os.replace(_fs(tmp), _fs(log))
        # El aviso no depende del diario que acaba de fallar. Esta marca separada
        # evita abrir varias ventanas al repetir el mismo trabajador fallido.
        with open(_fs(marca), "x", encoding="utf-8") as f:
            f.write(str(log) + "\n")
            f.flush()
            os.fsync(f.fileno())
        d["fallo_mostrado"] = True
        if valido:
            try:
                _json(plan, d)
            except (OSError, ValueError):
                pass
        subprocess.Popen([A.de_windows("notepad.exe"), str(log)])


def inicio_seguro():
    """Antes de cargar DLL: no arrancar sobre una transacción interrumpida."""
    raiz = _segura(rutas.base())
    if _stat(raiz / CARPETA) is None:
        return True
    avisos = []
    with _cerrojo(raiz) as adquirido:
        if not adquirido:
            return False
        for path in _planes():
            try:
                _, _, d = _plan(path)
                estado = d.get("estado")
                if estado in _INTERRUMPIDOS:
                    d.update(estado_interrumpido=estado, estado="restauracion_incompleta", utilizable=False)
                    _json(path, d)
                if (d.get("estado") == "restauracion_incompleta"
                        or d.get("estado") in ("terminado", "fallo") and d.get("utilizable") is not True):
                    avisos.append((path, None))
            except (OSError, ValueError, TypeError, KeyError) as error:
                avisos.append((path, error))
    # El notificador toma su propio cerrojo. Nunca cargar el motor para avisar.
    for path, error in avisos:
        _fallo_visible(path, error=error)
    return not avisos


def aviso():
    """Un resultado terminal, una vez, cuando ya existe la voz normal del menú."""
    raiz = _segura(rutas.base())
    if _stat(raiz / CARPETA) is None:
        return None
    with _cerrojo(raiz) as adquirido:
        if not adquirido:
            return None
        for path in _planes():
            try:
                _, _, d = _plan(path)
                estado = d.get("estado")
                if estado in _INTERRUMPIDOS:
                    # El cerrojo prueba que no hay trabajador activo. Un diario
                    # interrumpido no autoriza copiar ni reabrir desde sus datos.
                    d.update(estado_interrumpido=estado, estado="restauracion_incompleta", utilizable=False)
                    estado = d["estado"]
                if estado not in _TERMINADOS or d.get("aviso_consumido"):
                    continue
                texto = _resultado(d, path)
                d["aviso_consumido"] = True
                _json(path, d)
                return texto
            except (ValueError, KeyError, TypeError, OSError):
                continue
    return None
