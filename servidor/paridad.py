"""La tabla de lo que se juega en línea, sistema a sistema, para la guía del servidor (issue 171).

Sale de la misma lista que usa el juego para dejar jugar cada cosa en un servidor (data/datos/contenido_en_linea.json):
cada sistema con su estado, la versión en que llegó y en la que cambió, el perfil más sencillo en que se juega, dónde se
entra y, si no es entero, por qué. La pone en la guía herramientas/preparar_carpeta_servidor.py --guia; así no se queda
atrás. Los nombres y los motivos van en el idioma de la guía, con el catálogo del juego.

Solo la biblioteca de serie. La copia del servidor para Linux, Mac y NAS no lleva la lista: ahí no hay tabla.
"""
import html
import json
import os

from .idioma import tr

AQUI = os.path.dirname(os.path.abspath(__file__))
ESTADOS = ("online", "private", "partial", "offline_by_design", "not_applicable")


def ruta_lista():
    """Dónde está la lista del juego, o None."""
    for base in (os.path.dirname(AQUI), os.path.dirname(os.path.dirname(AQUI))):
        ruta = os.path.join(base, "data", "datos", "contenido_en_linea.json")
        if os.path.isfile(ruta):
            return ruta
    return None


def fichas(datos):
    """Los sistemas que se juegan en línea y, detrás, los que no (con estado solo sin conexión si no dicen otro)."""
    out = [e for e in datos.get("contenido_en_linea") or () if isinstance(e, dict)]
    for e in datos.get("nunca_en_linea") or ():
        if isinstance(e, dict) and not any(x.get("id") == e.get("id") for x in out):
            out.append(dict(e, estado=e.get("estado") or "offline_by_design", perfil_min=e.get("perfil_min") or "ninguno"))
    return out


def nombre_estado(estado):
    return {"online": tr("se juega en línea"), "private": tr("en línea, en una escena privada"), "partial": tr("en línea, en parte"),
            "offline_by_design": tr("solo sin conexión"), "not_applicable": tr("no aplica en línea")}.get(estado, estado)


def nombre_perfil(perfil):
    return {"basico": tr("básico"), "rol_completo": tr("rol completo"), "pve_realista": tr("realismo sin combate entre jugadores"),
            "amigos": tr("entre amigos"), "ninguno": tr("ninguno")}.get(perfil, perfil)


def html_paridad(nivel=3, datos=None):
    """La lista de la guía, sistema a sistema: una línea por sistema, sin tablas, para que se lea bien con un lector de
    pantalla. El título y la explicación los pone la guía, alrededor de sus marcas. Cadena vacía si no hay lista."""
    if datos is None:
        ruta = ruta_lista()
        if ruta is None:
            return ""
        with open(ruta, encoding="utf-8") as f:
            datos = json.load(f)
    e = html.escape
    out = ['<ul id="paridad">']
    for f in fichas(datos):
        est = f.get("estado") if f.get("estado") in ESTADOS else "online"
        version = str(f.get("version", ""))
        if f.get("version_cambio"):
            version = tr("%s, cambió en la %s") % (version, f["version_cambio"])
        motivo = f.get("motivo", "") if est in ("partial", "offline_by_design", "not_applicable") else ""
        partes = [nombre_estado(est)]
        for etiqueta, valor in ((tr("Versión"), version), (tr("Perfil mínimo"), nombre_perfil(f.get("perfil_min", ""))),
                                (tr("Dónde se entra"), tr(f.get("entrada", ""))), (tr("Por qué"), tr(motivo))):
            if valor:
                partes.append("%s: %s" % (etiqueta, valor))
        out.append("<li><strong>%s</strong>: %s.</li>" % (e(tr(f.get("nombre", f.get("id", "")))), e(". ".join(p.rstrip(".") for p in partes))))
    out.append("</ul>")
    return "\n".join(out)
