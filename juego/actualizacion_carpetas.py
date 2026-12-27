"""Preparaciones aisladas; cada intento conserva su propiedad hasta el reinicio."""
import hashlib
import json
import os
import shutil
import stat
import tempfile
import threading
import uuid

NOMBRE = "juego"
MARCADOR = ".preparacion_puertobravo.json"
ARG_PREPARACION = "--preparacion-actualizacion"
COMPONENTES = frozenset(("componentes", "componentes_conflictos", "musica_respaldo", "componentes_reinicio"))
_reservas = {}
_cerrojo = threading.RLock()


def _normal(ruta):
    return os.path.normcase(os.path.abspath(ruta))


def _token_valido(valor):
    return isinstance(valor, str) and len(valor) == 32 and all(c in "0123456789abcdef" for c in valor)


def _intento(raiz, valor):
    if not _token_valido(valor):
        raise ValueError("Identidad de preparación no válida")
    return os.path.join(raiz, NOMBRE + "-" + valor)


def carpeta(raiz):
    with _cerrojo:
        reserva = _reservas.get(_normal(raiz))
        return _intento(raiz, reserva["token"]) if reserva else os.path.join(raiz, NOMBRE)


def _ordinaria(ruta, directorio=None):
    s = os.lstat(ruta)
    if stat.S_ISLNK(s.st_mode) or getattr(s, "st_file_attributes", 0) & 1024:
        raise ValueError("Ruta enlazada en la preparación")
    if directorio is True and not stat.S_ISDIR(s.st_mode):
        raise ValueError("La preparación no es una carpeta")
    if directorio is False and not stat.S_ISREG(s.st_mode):
        raise ValueError("La preparación no es un archivo")


def _raiz(ruta):
    """Ningún antecesor puede redirigir una carpeta que vamos a administrar."""
    actual = _normal(ruta)
    while True:
        if os.path.lexists(actual):
            _ordinaria(actual, True)
        padre = os.path.dirname(actual)
        if padre == actual:
            return
        actual = padre


def comprobar(raiz):
    """Los restos de otros intentos no se leen, ejecutan ni sobrescriben."""
    _raiz(raiz)
    if os.path.lexists(raiz):
        _ordinaria(raiz, True)
        for nombre in COMPONENTES:
            ruta = os.path.join(raiz, nombre)
            if os.path.lexists(ruta):
                _ordinaria(ruta, True)


def preparar(raiz, programa):
    with _cerrojo:
        comprobar(raiz)
        clave = _normal(raiz)
        if clave in _reservas:
            raise ValueError("Ya hay una preparación activa")
        os.makedirs(raiz, exist_ok=True)
        _ordinaria(raiz, True)
        for _ in range(16):
            valor = uuid.uuid4().hex
            propia = _intento(raiz, valor)
            try:
                os.mkdir(propia)
            except FileExistsError:
                continue
            break
        else:
            raise ValueError("No se pudo reservar una preparación")
        _ordinaria(propia, True)
        with open(os.path.join(propia, MARCADOR), "x", encoding="utf-8") as f:
            json.dump({"formato": 2, "programa": _normal(programa), "token": valor,
                       "carpeta": _normal(propia), "pid": os.getpid()}, f)
        _reservas[clave] = {"programa": _normal(programa), "token": valor}
        return propia


def _propia(raiz, programa, valor=None, legado=False):
    propia = os.path.join(raiz, NOMBRE) if legado else _intento(raiz, valor)
    _raiz(raiz)
    _ordinaria(raiz, True)
    _ordinaria(propia, True)
    marca = os.path.join(propia, MARCADOR)
    _ordinaria(marca, False)
    with open(marca, encoding="utf-8") as f:
        d = json.load(f)
    return (isinstance(d, dict) and d.get("formato") == (1 if legado else 2)
            and d.get("programa") == _normal(programa) and d.get("carpeta") == _normal(propia)
            and (legado or d.get("token") == valor))


def token(raiz, programa, trabajo):
    """Solo la reserva de esta sesión puede generar un instalador nuevo."""
    with _cerrojo:
        reserva = _reservas.get(_normal(raiz))
        if not reserva or reserva["programa"] != _normal(programa):
            return None
        valor = reserva["token"]
        if _normal(trabajo) != _normal(_intento(raiz, valor)):
            return None
        try:
            return valor if _propia(raiz, programa, valor) else None
        except (OSError, ValueError, TypeError):
            return None


def argumentos_reinicio(raiz, programa, trabajo):
    valor = token(raiz, programa, trabajo)
    return " " + ARG_PREPARACION + " " + valor if valor else ""


def token_argumentos(argumentos):
    if ARG_PREPARACION not in argumentos:
        return None
    if argumentos.count(ARG_PREPARACION) != 1:
        return ""
    i = argumentos.index(ARG_PREPARACION) + 1
    return argumentos[i] if i < len(argumentos) and _token_valido(argumentos[i]) else ""


def limpiar(raiz, programa, token=None, legado=False):
    """Retira únicamente el intento acreditado; sus hermanos se conservan."""
    with _cerrojo:
        clave = _normal(raiz)
        reserva = _reservas.get(clave)
        valor = token
        if valor is None and reserva and reserva["programa"] == _normal(programa):
            valor = reserva["token"]
        antiguo = valor is None and legado
        if valor is None and not antiguo:
            return False
        try:
            if not _propia(raiz, programa, valor, antiguo):
                return False
            propia = os.path.join(raiz, NOMBRE) if antiguo else _intento(raiz, valor)
            def fallo(error):
                raise error
            for base, dirs, files in os.walk(propia, followlinks=False, onerror=fallo):
                _ordinaria(base, True)
                for n in dirs:
                    _ordinaria(os.path.join(base, n), True)
                for n in files:
                    _ordinaria(os.path.join(base, n), False)
            shutil.rmtree(propia)
            return True
        except (OSError, ValueError, TypeError):
            return False
        finally:
            if reserva and reserva["token"] == valor and reserva["programa"] == _normal(programa):
                _reservas.pop(clave, None)


def vincular_instalador(raiz, programa, trabajo, copia, version, plan=None):
    """Vincula los destinos al intento antes de que se cierre el juego."""
    with _cerrojo:
        valor = token(raiz, programa, trabajo)
        if valor is None:
            return False
        ruta = os.path.join(trabajo, MARCADOR)
        with open(ruta, encoding="utf-8") as f:
            datos = json.load(f)
        datos["instalador"] = {"copia": _normal(copia), "version": version,
                              "plan": _sha(plan) if plan else None}
        # El temporal no debe superar la longitud del marcador, sobre todo con MAX_PATH.
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=trabajo, prefix=".pb-", delete=False) as f:
            temporal = f.name
            json.dump(datos, f, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        _ordinaria(ruta, False)
        os.replace(temporal, ruta)
        return True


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
