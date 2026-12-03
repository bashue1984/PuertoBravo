"""Una carpeta data para cada proceso de pruebas, cuando van varios a la vez (herramientas/probar_rapido.py).

Las pruebas escriben en data: partidas, opciones, mods que se crean y se borran, mods que se desactivan y se vuelven a
activar, sonidos que se quitan para ver que el juego los rehace, informes de fallo... En serie da igual, pero con varios
procesos a la vez uno vería lo que el otro está tocando a medias. Por eso, con PUERTOBRAVO_PRUEBAS_ID puesta, cada proceso
monta su propia data en la carpeta temporal y el juego la usa en lugar de la de verdad:

- lo pequeño que las pruebas escriben se copia entero (mods, config, partidas, mis_opciones...): cada uno, lo suyo;
- sonidos y voces son carpetas propias con una unión de directorio a cada pack o cada historia de la data de verdad,
  salvo los sonidos de serie, que se copian (hay pruebas que borran uno para ver que el juego lo rehace);
- lo demás (datos, docs, idiomas, música, radio, el modelo de IA...) es una unión de directorio a la data de verdad:
  solo se lee, y copiarlo serían gigas.

Lo que se monta es igual que la data de verdad, así que las pruebas ven exactamente lo mismo que en serie.
Sin la variable no se hace nada: pytest en serie sigue usando data como siempre.
"""
import atexit
import os
import shutil
import tempfile

VAR_ID = "PUERTOBRAVO_PRUEBAS_ID"
VAR_DATA = "PUERTOBRAVO_PRUEBAS_DATA"          # la data ya montada: un pytest lanzado desde una prueba usa la del padre
RAIZ_TEMPORAL = os.path.join(tempfile.gettempdir(), "puertobravo_pruebas")
COPIAR = {"mods", "config", "partidas", "mis_opciones", "informes_fallo", "logs", "voces_generadas", "actualizacion"}
POR_DENTRO = {"sonidos": {"por_defecto"}, "voces": set()}       # carpeta propia; dentro se copia lo indicado y lo demás se une
NO_LLEVAR = ("partidas_pruebas",)


def _unir(origen, destino):
    """Unión de directorio (no hace falta ser administrador). Fuera de Windows, un enlace simbólico."""
    if os.name == "nt":
        import _winapi
        _winapi.CreateJunction(origen, destino)
    else:
        os.symlink(origen, destino, target_is_directory=True)


def _es_enlace(entrada):
    return entrada.is_symlink() or (hasattr(entrada, "is_junction") and entrada.is_junction())


def borrar(ruta):
    """Borra una data montada sin entrar nunca en las uniones: se quita la unión, no lo que hay al otro lado."""
    try:
        entradas = list(os.scandir(ruta))
    except OSError:
        return
    for e in entradas:
        try:
            if _es_enlace(e):
                if e.is_dir():
                    os.rmdir(e.path)
                else:
                    os.unlink(e.path)
            elif e.is_dir(follow_symlinks=False):
                borrar(e.path)
            else:
                try:
                    os.remove(e.path)
                except PermissionError:
                    os.chmod(e.path, 0o666)
                    os.remove(e.path)
        except OSError:
            pass
    try:
        os.rmdir(ruta)
    except OSError:
        pass


def _montar(origen, destino, copiar, por_dentro):
    os.makedirs(destino)
    for e in os.scandir(origen):
        d = os.path.join(destino, e.name)
        if e.name.startswith(NO_LLEVAR):
            continue
        if e.is_dir():
            if e.name in copiar:
                shutil.copytree(e.path, d, symlinks=True)
            elif e.name in por_dentro:
                _montar(e.path, d, por_dentro[e.name], {})
            else:
                _unir(e.path, d)
        else:
            shutil.copy2(e.path, d)


def montar(data_real):
    """Devuelve la carpeta data de este proceso, o None si no van varios a la vez (o no se ha podido montar)."""
    ident = os.environ.get(VAR_ID, "")
    if not ident:
        return None
    ya = os.environ.get(VAR_DATA, "")
    if ya and os.path.isdir(ya):
        return ya
    carpeta = os.path.join(RAIZ_TEMPORAL, f"{ident}_{os.getpid()}")
    destino = os.path.join(carpeta, "data")
    borrar(carpeta)
    try:
        _montar(data_real, destino, COPIAR, POR_DENTRO)
    except OSError:
        borrar(carpeta)
        raise
    os.environ[VAR_DATA] = destino
    atexit.register(borrar, carpeta)
    return destino


def usar(rutas, nueva):
    """Apunta el juego a la data montada: DATA y todas las rutas de rutas.py que salen de ella."""
    vieja = rutas.DATA
    for nombre, valor in list(vars(rutas).items()):
        if isinstance(valor, str) and (valor == vieja or valor.startswith(vieja + os.sep)):
            setattr(rutas, nombre, nueva + valor[len(vieja):])
