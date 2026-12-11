"""Carpetas de preparación propias; los componentes conservan sus diarios y copias."""
import hashlib
import json
import os
import shutil
import stat
import uuid

NOMBRE = "juego"
MARCADOR = ".preparacion_puertobravo.json"
COMPONENTES = frozenset(("componentes", "componentes_conflictos", "musica_respaldo", "componentes_reinicio"))


def _normal(ruta):
    return os.path.normcase(os.path.abspath(ruta))


def carpeta(raiz):
    return os.path.join(raiz, NOMBRE)


def _ordinaria(ruta, directorio=None):
    s = os.lstat(ruta)
    if stat.S_ISLNK(s.st_mode) or getattr(s, "st_file_attributes", 0) & 1024:
        raise ValueError("Ruta enlazada en la preparación")
    if directorio is True and not stat.S_ISDIR(s.st_mode):
        raise ValueError("La preparación no es una carpeta")
    if directorio is False and not stat.S_ISREG(s.st_mode):
        raise ValueError("La preparación no es un archivo")


def comprobar(raiz):
    """Una carpeta de componentes no ocupa el espacio reservado al instalador."""
    if os.path.lexists(raiz):
        _ordinaria(raiz, True)
        for nombre in os.listdir(raiz):
            ruta = os.path.join(raiz, nombre)
            if nombre in COMPONENTES:
                _ordinaria(ruta, True)
            elif nombre != NOMBRE:
                raise ValueError("Hay una preparación anterior o ajena")
    propia = carpeta(raiz)
    if os.path.lexists(propia):
        _ordinaria(propia, True)
        if os.listdir(propia):
            raise ValueError("Hay una preparación anterior o ajena")


def preparar(raiz, programa):
    comprobar(raiz)
    propia = carpeta(raiz)
    os.makedirs(propia, exist_ok=True)
    with open(os.path.join(propia, MARCADOR), "x", encoding="utf-8") as f:
        json.dump({"formato": 1, "programa": _normal(programa),
                   "carpeta": _normal(propia), "pid": os.getpid()}, f)
    return propia


def _propia(raiz, programa):
    propia = carpeta(raiz)
    _ordinaria(raiz, True)
    _ordinaria(propia, True)
    marca = os.path.join(propia, MARCADOR)
    _ordinaria(marca, False)
    with open(marca, encoding="utf-8") as f:
        d = json.load(f)
    return (isinstance(d, dict) and d.get("formato") == 1
            and d.get("programa") == _normal(programa) and d.get("carpeta") == _normal(propia))


def limpiar(raiz, programa):
    """Solo la preparación marcada de esta instalación; nunca sus hermanos."""
    try:
        if not _propia(raiz, programa):
            return False
        propia = carpeta(raiz)
        for base, dirs, files in os.walk(propia, followlinks=False):
            for n in dirs:
                _ordinaria(os.path.join(base, n), True)
            for n in files:
                _ordinaria(os.path.join(base, n), False)
        shutil.rmtree(propia)
        return True
    except (OSError, ValueError, TypeError):
        return False


def _sha(ruta):
    _ordinaria(ruta, False)
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for bloque in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloque)
    return h.hexdigest()


def archivar_legado(raiz, programa, marca_instalada, registro_mods):
    """Conserva metadatos reconocidos del instalador antiguo tras su éxito.

    No adopta lotes de otra sesión, no toca una extracción pendiente ni borra
    nombres desconocidos. Las huellas son las ya emitidas por el verificador.
    """
    plan = os.path.join(raiz, "comunidad-instalar.json")
    try:
        _ordinaria(raiz, True)
        if os.path.lexists(os.path.join(raiz, "nueva")):
            return False
        _ordinaria(plan, False)
        with open(plan, encoding="utf-8") as f:
            d = json.load(f)
        if (not isinstance(d, dict) or _normal(d.get("programa", "")) != _normal(programa)
                or _normal(d.get("nueva", "")) != _normal(os.path.join(raiz, "nueva"))
                or d.get("marca_nueva") != marca_instalada):
            return False
        esperados = {
            "comunidad-instalar.exe": d.get("guardia_sha256"),
            "comunidad-instalar.exe.config": d.get("guardia_config_sha256"),
            "comunidad-instalar.json": _sha(plan),
        }
        for nombre, huella in esperados.items():
            if not isinstance(huella, str) or len(huella) != 64 or _sha(os.path.join(raiz, nombre)) != huella:
                return False
        mods = os.path.join(raiz, registro_mods)
        if os.path.lexists(mods):
            huella = _sha(mods)
            if huella != _sha(os.path.join(programa, "data", registro_mods)):
                return False
            esperados[registro_mods] = huella
        recuperacion = os.path.join(programa, "data", "recuperacion_actualizaciones")
        if os.path.lexists(recuperacion):
            _ordinaria(recuperacion, True)
        destino = os.path.join(recuperacion, "legado-" + uuid.uuid4().hex)
        os.makedirs(destino)
        for nombre, huella in esperados.items():
            shutil.copy2(os.path.join(raiz, nombre), os.path.join(destino, nombre))
            if _sha(os.path.join(destino, nombre)) != huella:
                raise ValueError("La copia del registro anterior no coincide")
        # Volver a comprobar todo antes de retirar un solo original.
        if any(_sha(os.path.join(raiz, n)) != h for n, h in esperados.items()):
            return False
        for nombre in esperados:
            os.remove(os.path.join(raiz, nombre))
        return True
    except (OSError, ValueError, TypeError):
        return False
