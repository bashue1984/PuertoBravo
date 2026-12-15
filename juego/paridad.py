"""Lo que se juega en línea, sistema a sistema, dicho para el jugador (issue 171): el contrato de paridad.

La lista es la de data/datos/contenido_en_linea.json (los sistemas, con su capacidad) y nunca_en_linea (lo que no se juega
en un servidor). Cada sistema dice su estado (ESTADOS), la versión en que llegó y la última en que cambió, el perfil de
servidor más sencillo en que se juega, dónde se entra, el motivo si es en parte o solo sin conexión, y la prueba que lo
cubre (pruebas/test_212_issue171_paridad.py comprueba que no falte nada).

Lo que se juega en un servidor concreto sale de lo mismo que usa el juego para dejarlo jugar (contenido.permite), con el
perfil que manda ese servidor: en el móvil, el del servidor en el que estás; en la lista de servidores, el que contesta
uno sin entrar. Módulo hoja: solo i18n y contenido.
"""
from . import contenido
from .i18n import tr

ESTADOS = ("online", "private", "partial", "offline_by_design", "not_applicable")
FUERA = ("offline_by_design", "not_applicable")
PERFILES = ("basico", "rol_completo", "pve_realista", "amigos")      # de más sencillo a más completo


def nombre_estado(estado):
    return {"online": tr("se juega en línea"), "private": tr("en línea, en una escena privada"), "partial": tr("en línea, en parte"),
            "offline_by_design": tr("solo sin conexión"), "not_applicable": tr("no aplica en línea")}.get(estado, estado)


def nombre_perfil(perfil):
    return {"basico": tr("básico"), "rol_completo": tr("rol completo"), "pve_realista": tr("realismo sin combate entre jugadores"),
            "amigos": tr("entre amigos"), "ninguno": tr("ninguno")}.get(perfil, perfil)


def fichas(datos):
    """Todos los sistemas del contrato, en orden: los que se juegan en línea y, detrás, los que no."""
    out = [e for e in (datos or {}).get("contenido_en_linea") or () if isinstance(e, dict)]
    for e in (datos or {}).get("nunca_en_linea") or ():
        if isinstance(e, dict) and not any(x.get("id") == e.get("id") for x in out):
            out.append(dict(e, estado=e.get("estado") or "offline_by_design"))
    return out


def estado(e):
    return e.get("estado") if e.get("estado") in ESTADOS else ("offline_by_design" if e.get("clase") == "F" else "online")


class Vista:
    """Lo justo de una partida para preguntar a contenido.py por un servidor que no es en el que estás: su perfil, tu techo
    (Opciones, Jugar en línea) y la lista."""

    def __init__(self, perfil, cfg, datos):
        self.en_servidor = True
        self.cfg = cfg
        self.datos = datos
        self.sv = {"info": {"contenido": perfil if isinstance(perfil, dict) else None}, "funciones": ["contenido"] if isinstance(perfil, dict) else []}


def aqui(p, e):
    """Cómo está un sistema en el servidor de p: «si», «parte», «no» o «nunca»."""
    est = estado(e)
    if est in FUERA:
        return "nunca"
    if not e.get("ya") and not (contenido.permite(p, e["id"]) and all(contenido.permite(p, s) for s in e.get("sistemas") or ())):
        return "no"
    return "parte" if est == "partial" else "si"


def cuentas(p, datos):
    """{si, parte, no, nunca}: cuántos sistemas hay de cada cosa en ese servidor."""
    n = {"si": 0, "parte": 0, "no": 0, "nunca": 0}
    for e in fichas(datos):
        n[aqui(p, e)] += 1
    return n


def resumen(p, datos):
    """En una frase: cuántos se juegan aquí, cuántos en parte, cuántos están apagados y cuántos son solo sin conexión."""
    n = cuentas(p, datos)
    total = sum(n.values())
    return tr("Se juegan aquí {si} de {total} sistemas, {parte} de ellos en parte; {no} los tiene apagados este servidor y {nunca} son solo sin conexión").format(
        si=n["si"] + n["parte"], total=total, parte=n["parte"], no=n["no"], nunca=n["nunca"])


def linea(p, e):
    """La opción de un sistema en la lista: su nombre y cómo está aquí."""
    que = aqui(p, e)
    return "{nombre}: {aqui}".format(nombre=e.get("nombre", e.get("id", "")), aqui={
        "si": nombre_estado(estado(e)), "parte": tr("en parte"), "no": tr("apagado en este servidor"), "nunca": nombre_estado(estado(e))}[que])


def ayuda(p, e):
    """Todo lo del contrato de un sistema, para F1: desde cuándo, dónde se entra, el perfil mínimo y, si no es entero, por qué."""
    partes = [tr("Desde la versión {v}.").format(v=e.get("version", "?"))]
    if e.get("version_cambio"):
        partes.append(tr("Cambió en la {v}.").format(v=e["version_cambio"]))
    if e.get("entrada"):
        partes.append(tr("Dónde: {d}.").format(d=str(e["entrada"]).rstrip(".")))
    if e.get("perfil_min") and e.get("perfil_min") != "ninguno":
        partes.append(tr("Perfil de servidor más sencillo en que se juega: {p}.").format(p=nombre_perfil(e["perfil_min"])))
    que = aqui(p, e)
    if que in ("parte", "nunca") and e.get("motivo"):
        partes.append(tr("Por qué: {m}").format(m=e["motivo"]))
    elif que == "no":
        partes.append(contenido.motivo(p, e["id"]) or contenido.fuera(p, e["id"]))
    return " ".join(x for x in partes if x)
