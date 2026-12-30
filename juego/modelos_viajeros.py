"""Prestaciones del catálogo aéreo por partida."""
from .i18n import tr


AERONAVES = ("pod_carrera", "lanzadera_personal", "lanzadera_empresa", "dirigible",
             "aerobus", "globo_flexible", "zepelin")
LIMITES = {"plazas": 500, "vel_max": 300, "acel": 90, "freno": 90, "salud": 5000, "deposito": 20000,
           "precio": 1000000000, "valor_real_euros": 1000000000, "crucero": 1200, "alt_crucero": 8000,
           "techo": 8000, "autonomia": 20000, "ascenso": 100, "tono": 200}


def modelos(fichas):
    """Perfiles privados por partida. Se conservan aunque se oculte la tienda."""
    naves = {}
    for f in fichas or ():
        if not isinstance(f, dict) or f.get("id") not in AERONAVES or f["id"] in naves:
            continue
        if (not all(isinstance(f.get(k), str) and f[k].strip() for k in ("nombre", "desc"))
                or not all(type(f.get(k)) is int and 0 < f[k] <= tope for k, tope in LIMITES.items())
                or not 100 <= f["alt_crucero"] <= f["techo"] or f["techo"] < 200
                or f["crucero"] < 40 or f["autonomia"] < 20 or f["ascenso"] < 2 or f["tono"] < 40):
            continue
        k = f["id"]
        pista = k == "aerobus"
        perfil = {campo: f[campo] for campo in ("id", "crucero", "alt_crucero", "techo", "autonomia", "ascenso")}
        perfil["pista"] = pista
        naves[k] = dict(id=k, familia_local=k, solo_sin_conexion=True, vuela=True, vuelo_viajero=perfil,
                        nombre=tr(f["nombre"]), desc=tr(f["desc"]), plazas=f["plazas"],
                        motor="motor_avioneta" if pista or k in ("zepelin", "dirigible") else "motor_helicoptero",
                        tono=f["tono"] / 100, vel_max=f["vel_max"], acel=f["acel"], freno=f["freno"],
                        salud=f["salud"], deposito=f["deposito"], precio=f["precio"], valor=0,
                        valor_real_euros=f["valor_real_euros"])
    return naves
