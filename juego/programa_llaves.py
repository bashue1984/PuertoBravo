"""Licencia de juego compartida entre las puertas de la ciudad y las de Meridiano."""
from . import ciclo_vida as C, espiritu, espiritu_estado as E, estado_infancia, posesion_estado
from . import recursos_infinitos as RI, sonidos_orbita
from .i18n import tr
from .menus import Opcion


def reglas(p):
    filas = p.datos.get("laboratorio_orbital")
    if isinstance(filas, list):
        f = next((r for r in filas if isinstance(r, dict) and r.get("id") == "meridiano"), {})
        claves = ("programa", "nova", "sintesis", "cantidad", "reparacion", "cura",
                  "eco", "apoyo", "frio", "hielo", "reposo")
        if all(type(f.get(k)) is int and 1 <= f[k] <= 100 for k in claves):
            return f
    return {}


def disponible(p):
    return (E.local(p) and p.cfg["llaves_electronicas"] and p.j.salud > 0 and not p.transicion
            and not p.jus_preso() and not posesion_estado.activa(p) and not E.en_espiritu(p)
            and not estado_infancia.en_curso(p) and C.adulto(p))


def instalado(p):
    return disponible(p) and E.datos(p).get("programa_llaves") is True


def opcion(p, vigente, actualizar):
    if not disponible(p) or instalado(p) or not (r := reglas(p)):
        return None
    j, mapa = p.j, p.mundo
    coste = 0 if RI.piezas(p) else r["programa"]

    def instalar():
        if (not vigente() or p.j is not j or p.mundo is not mapa or not disponible(p) or instalado(p)
                or not (f := reglas(p)) or coste != (0 if RI.piezas(p) else f["programa"])):
            return
        if not RI.gastar(p, piezas=coste):
            return actualizar(tr("Te faltan piezas para instalar el programa."))
        espiritu.estado(p)["programa_llaves"] = True
        sonidos_orbita.sonar(p.app, "enlace")
        actualizar(tr("Programa instalado. Ya puedes usarlo en la ciudad y en Meridiano."))

    return Opcion(tr("Instalar el programa de llaves. Piezas, {n}.").format(n=coste), instalar,
                  ayuda=tr("Abre las puertas con código sin gastar ganzúas. Se instala una sola vez."))


def recargar(p):
    if not disponible(p) or not p.cfg["epoca_orbita"] or not p.cfg["tecnologia_orbital"]:
        return ""
    d = E.datos(p).get("meridiano")
    if not isinstance(d, dict) or d.get("v") != 1 or d.get("salud") == d.get("energia") == 100:
        return tr("El traje ya está al máximo.")
    d.update(salud=100, energia=100)
    p.son("curar", cat="interfaz")
    return tr("Traje reparado y energía al máximo.")
