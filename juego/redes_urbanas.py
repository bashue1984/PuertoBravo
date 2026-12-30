"""Producción, averías y acometidas locales, sin tocar el calendario ni el azar de la partida."""
import math

from .estado_redes import disponible, era, zona, punto, cuenta, respaldo
from .i18n import tr
from . import reservas_locales as RL, alerta_entorno, conservacion_urbana as CU


# Cada central aporta capacidad a la red pública. Las tomas privadas no se venden a la ciudad.
CENTRALES = {
    "carbon": (1880, 50, 3000, tr("Central de carbón")),
    "hidraulica": (1880, 40, 3700, tr("Central hidroeléctrica")),
    "diesel": (1895, 20, 1350, tr("Central diésel")),
    "geotermica": (1910, 30, 4100, tr("Central geotérmica")),
    "gas": (1940, 35, 3000, tr("Central de gas")),
    "nuclear": (1955, 95, 12000, tr("Central nuclear")),
    "mareas": (1965, 25, 4500, tr("Central mareomotriz")),
    "biomasa": (1970, 20, 2000, tr("Central de biomasa")),
    "eolica": (1980, 35, 3200, tr("Parque eólico")),
    "solar": (1980, 35, 2800, tr("Huerto solar")),
}
OBRAS = {
    "rio": (-1000000, tr("Río, embarcadero de aguas arriba")),
    "orilla": (-1000000, tr("Río, embarcadero de aguas abajo")),
    "presa": (-1000000, tr("Presa, embalse y esclusa")),
    "correo": (-1000000, tr("Posta de mensajeros")),
    "linea": (1880, tr("Tendido eléctrico y subestación")),
    "centralita": (1840, tr("Central de comunicaciones")),
    "cobre": (1875, tr("Línea telefónica de cobre")),
    "cabina": (1890, tr("Teléfono público")),
    "fibra": (1990, tr("Fibra óptica")),
    "repetidor": (1990, tr("Antena de telefonía móvil")),
    "nudo": (1880, tr("Nudo de distribución eléctrica")),
}
PROPIOS = {
    "pozo": (0, 230, tr("Pozo y cisterna")),
    "grupo": (1895, 650, tr("Grupo electrógeno de combustible")),
    "miniturbina": (1880, 1100, tr("Turbina en el río")),
    "panel": (1980, 1500, tr("Tejado solar con baterías")),
    "molino": (1980, 1300, tr("Aerogenerador con baterías")),
    "satelite": (1990, 1250, tr("Internet por satélite")),
    "isla": (2100, 8500, tr("Microrred autónoma de fusión y datos")),
}
SERVICIOS = {"luz": tr("Electricidad"), "agua": tr("Agua corriente"),
             "telefono": tr("Teléfono"), "internet": tr("Internet")}


def regla(p, clave, valor):
    for f in getattr(p, "datos", {}).get("redes_urbanas", ()):
        if f.get("id") == "reglas":
            v = f.get(clave, valor)
            return v if type(v) is int and 0 < v <= 10000 else valor
    return valor


def construir_gratis(p):
    return disponible(p) and p.truco_fuente("construccion_instantanea")


def red(p):
    return zona(p).setdefault("red", {})


def fecha(p):
    return int(getattr(p, "dia", 1))


def sitios(p):
    return {k: f[-1] for k, f in {**OBRAS, **CENTRALES}.items() if era(p) >= f[0]}


def averias(p):
    """La cuadrilla municipal repara al día siguiente. El jugador puede adelantarse."""
    r, dia = red(p), fecha(p)
    if r.get("fecha") != dia:
        inicio = r.setdefault("inicio", dia)
        r["fecha"], r["reparados"] = dia, []
        dias = dia - inicio
        turno = regla(p, "entre_cortes", 7)
        fallos = [k for k in sitios(p) if k not in ("rio", "orilla", "correo", "cabina")]
        r["averias"] = [fallos[(dias // turno - 1) % len(fallos)]] if dias > 0 and dias % turno == 0 and fallos else []
    return [] if CU.protegida(p) else r["averias"]


def averiada(p, clave):
    """Distingue los cortes de turno del deterioro que exige una obra física."""
    return clave in averias(p) or not CU.abierto(p, clave)


def potencia(p):
    r, fallos = red(p), averias(p)
    reserva = CU.renovable(p)
    total = 0
    limpia = False
    for k, (anio, produccion, _, _) in CENTRALES.items():
        if era(p) < anio or k in fallos or not CU.abierto(p, k):
            continue
        if k in ("gas", "carbon", "diesel") and not RL.publico(p, "crudo" if k == "diesel" else k):
            continue
        if k == "hidraulica" and (averiada(p, "presa") or r.get("compuertas")):
            continue
        if not reserva and k == "solar" and not 360 <= getattr(p, "reloj", 720) < 1080:
            continue
        if not reserva and k == "eolica" and fecha(p) % 3 == 0:
            continue
        if k in ("hidraulica", "geotermica", "mareas", "biomasa", "solar", "eolica"):
            limpia = True
        total += produccion * (2 if k in r.get("ampliadas", ()) else 1)
    return max(total, regla(p, "demanda", 45)) if reserva and limpia else total


def red_publica(p, servicio):
    if not disponible(p):
        return True
    if alerta_entorno.corte(p, servicio):
        return False
    if servicio == "agua":
        return not averiada(p, "presa")
    if servicio == "luz":
        return not averiada(p, "linea") and not averiada(p, "nudo") and potencia(p) >= regla(p, "demanda", 45)
    central = era(p) >= 1875 and not averiada(p, "centralita")
    if servicio == "telefono":
        return central and (not averiada(p, "cobre") or movil(p))
    return servicio == "internet" and era(p) >= 1990 and central and red_publica(p, "luz") and (
        not averiada(p, "fibra") or not averiada(p, "cobre"))


def movil(p):
    return era(p) >= 1990 and not averiada(p, "repetidor") and not averiada(p, "centralita") and red_publica(p, "luz")


def cobertura_propia(p):
    equipo = red(p).get("equipo", ())
    return "isla" in equipo or "satelite" in equipo and suministro(p, "luz")


def suministro(p, servicio, *, publico=False):
    if not disponible(p):
        return True
    if publico:
        return red_publica(p, servicio)
    if servicio == "agua" and p.truco_fuente("agua_infinita"):
        return True
    if servicio == "luz" and p.truco_fuente("electricidad_infinita"):
        return True
    if servicio in ("internet", "telefono") and p.truco_fuente("internet_infinito"):
        return True
    if red_publica(p, servicio) or respaldo(p, servicio):
        return True
    r = red(p)
    equipo = r.get("equipo", ())
    if servicio == "agua":
        return "pozo" in equipo
    if "isla" in equipo:
        return True
    if servicio == "luz":
        return ("panel" in equipo or "molino" in equipo or "grupo" in equipo and (r.get("hasta", 0) > fecha(p) or RL.infinito(p))
                or "miniturbina" in equipo and not averiada(p, "presa"))
    return "satelite" in equipo and suministro(p, "luz")


def alcance(p, clave):
    return math.dist(p.pos(), punto(p, clave)) <= regla(p, "radio", 8)


def plan(p, clave):
    return era(p) >= PROPIOS[clave][0] or clave in cuenta(p).get("planos_red", ()) or construir_gratis(p)


def instalar(p, clave):
    equipo = red(p).setdefault("equipo", [])
    if clave in equipo:
        return tr("Ya está instalado.")
    gratis = construir_gratis(p)
    if not plan(p, clave):
        precio = regla(p, "investigar", 300)
        if not p.pagar(precio):
            return tr("No has podido pagar los planos.")
        cuenta(p).setdefault("planos_red", []).append(clave)
        p.pasar_horas(2)
        return tr("Has aprendido el diseño. Elige instalar para construirlo.")
    if clave == "grupo" and not (RL.propio(p) or RL.publico(p, "crudo")):
        return tr("No hay combustible a la venta. Usa una reserva propia de la refinería.")
    if not gratis and not p.pagar(PROPIOS[clave][1]):
        return tr("No has podido pagar la instalación.")
    equipo.append(clave)
    if clave == "grupo" and RL.repostar(p, 0):
        red(p)["hasta"] = fecha(p) + 7
    if not gratis:
        p.pasar_horas(1)
    return tr("Instalación terminada. Da servicio en esta localidad.")


def mantener(p, clave):
    if clave not in sitios(p) or not alcance(p, clave):
        return tr("Acércate al punto indicado.")
    r = red(p)
    fallos = averias(p)
    if clave in r["reparados"]:
        return tr("Ya hiciste esta revisión hoy.")
    averia = clave in fallos or not CU.abierto(p, clave)
    if clave in fallos:
        fallos.remove(clave)
    CU.reparar(p, clave)
    r["reparados"].append(clave)
    paga = regla(p, "paga", 35) * (3 if averia else 1)
    p.j.dinero += paga
    p.pasar_horas(.5)
    return (tr("Avería reparada. Cobras {paga} euros.") if averia else
            tr("Revisión terminada. Cobras {paga} euros.")).format(paga=paga)
