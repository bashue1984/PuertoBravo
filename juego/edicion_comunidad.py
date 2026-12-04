"""Identidad y canal cerrado de la edición separada; la edición oficial no cambia."""
import json
import os
import sys
import urllib.parse

from . import VERSION, VERSION_BASE, rutas
from .i18n import tr

ID = "bashue1984-puertobravo-cheats"
REPOSITORIO = "bashue1984/PuertoBravo"
CANAL = "cheats-stable"
MARCADOR = "edicion_comunidad.json"
CLAVES_PUBLICAS = ("086cfad2531e88de6b9e190750359f381dc1a98ee597970c8f0eff13f180110b",)
BASE_URL = f"https://github.com/{REPOSITORIO}/releases/download/{CANAL}/"
PAGINA = f"https://github.com/{REPOSITORIO}/releases"


def activa():
    # Un marcador roto sigue siendo esta edición. El ejecutable separado tampoco
    # se convierte en la edición oficial si alguien elimina el marcador.
    return os.path.lexists(rutas.data(MARCADOR)) or bool(getattr(sys, "frozen", False)
            and __file__.lower().endswith(".pyc") and VERSION != VERSION_BASE)


def validar(raiz=None, instalada=True):
    from .actualizador import ErrorFirma, clave_version
    ruta = os.path.join(raiz, "data", MARCADOR) if raiz is not None else rutas.data(MARCADOR)
    try:
        with open(ruta, encoding="utf-8") as f:
            d = json.load(f)
        valido = (isinstance(d, dict) and d.get("formato") == 1 and d.get("edicion") == ID
                  and d.get("repositorio") == REPOSITORIO and d.get("canal") == CANAL
                  and (not instalada or (d.get("version") == VERSION and d.get("version_base") == VERSION_BASE)))
        if valido:
            valido = all(isinstance(d.get(k), str) and bool(clave_version(d[k])) for k in ("version", "version_base"))
    except (OSError, ValueError):
        valido = False
    if not valido:
        raise ErrorFirma(tr("Falta o está dañado el identificador de PuertoBravo cheats. No se consultan otros canales ni se instala nada."))
    return d


def manifiesto(d):
    if d.get("edicion") != ID:
        from .actualizador import ErrorFirma
        raise ErrorFirma(tr("La actualización no pertenece a PuertoBravo cheats. No se instala."))


def url(url, redireccion=False):
    from .actualizador import ErrorFirma
    p = urllib.parse.urlsplit(str(url))
    ruta = urllib.parse.unquote(p.path)
    github = (p.hostname == "github.com" and ruta.startswith("/" + REPOSITORIO + "/releases/download/")
              and ".." not in ruta.split("/"))
    cdn = redireccion and p.hostname in ("release-assets.githubusercontent.com", "objects.githubusercontent.com")
    if p.scheme != "https" or p.port not in (None, 443) or p.username or p.password or not (github or cdn):
        raise ErrorFirma(tr("PuertoBravo cheats solo descarga versiones y componentes de su propio GitHub."))


def migrar_config(cfg):
    if not activa():
        return
    if cfg["edicion_actualizaciones"] != ID:
        # Cambiar de canal no cambia las preferencias de búsqueda e instalación:
        # se conservan las cuatro elecciones cargadas; los nuevos perfiles usan Config.POR_DEFECTO.
        cfg["edicion_actualizaciones"] = ID
        cfg["act_fuente"], cfg["act_url"], cfg["fuentes_auto"] = "github", "", False
        cfg.guardar()


def sin_enlaces(raiz):
    """El actualizador de esta edición nunca escribe a través de enlaces a la instalación oficial."""
    from pathlib import Path
    root = Path(raiz).absolute()
    for p in (root, *root.parents):
        if p.is_symlink() or p.is_junction():
            from .actualizador import ErrorActualizacion
            raise ErrorActualizacion(tr("La edición separada contiene enlaces a otras carpetas. Usa una copia completa antes de actualizar; la instalación oficial se conserva."))
    for base, dirs, nombres in os.walk(root, followlinks=False):
        for name in [base] + [str(Path(base) / n) for n in dirs + nombres]:
            p = Path(name)
            if p.is_symlink() or p.is_junction():
                from .actualizador import ErrorActualizacion
                raise ErrorActualizacion(tr("La edición separada contiene enlaces a otras carpetas. Usa una copia completa antes de actualizar; la instalación oficial se conserva."))
    return True


def fuentes_texto():
    return tr("Las fuentes de PuertoBravo cheats se incluyen en cada actualización verificada, en data/source. Esta edición no descarga fuentes del autor automáticamente.")
