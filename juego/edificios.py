"""La misma distinción entre edificio y lugar al aire libre para los recintos y sus servicios."""


_VIVIENDAS = {"ff_marli", "mansion", "nc_casa_scarano", "nc_casa_ugarte", "nc_mansion_pell",
              "rv_villa", "rv_casa_guarda"}

# «Monumento» incluye tanto edificios como fuentes y plazas. La descripción
# se traduce y puede cambiar con la historia, por lo que no identifica puertas.
_RECINTOS = {
    "iglesia", "ayuntamiento", "torre", "guarida", "faro", "hotel", "fabrica", "ferry",
    "biblioteca", "museo", "estadio", "bomberos", "deposito", "cb_faro", "ff_ermita",
    "ff_embotelladora", "it_cueva", "it_faro", "mf_prision", "mf_mina", "mf_oficinas", "pr_caseta",
    "pl_control", "sl_universidad", "sl_catedral", "sl_museo", "sl_cargas", "vs_iglesia",
    "vs_cooperativa", "vs_molino", "vo_ermita", "oc_garaje", "oc_ayuntamiento", "oc_desaladora",
    "oc_sede", "oc_torre", "cd_faro", "iv_semaforo", "nd_oficina", "nc_san_rocco", "nc_cerveceria",
    "nc_proveedor", "nc_almacen_9", "nc_ayuntamiento", "nc_federales", "nc_centro_espanol",
    "nc_juzgado", "nc_cocheras", "nn_sotano", "pa_bocamina", "rv_fundicion", "rv_casa_pueblo",
    "rv_naviera", "rv_iglesia", "rv_ayuntamiento", "rv_notaria", "rv_polvorin", "sd_terminal_ferry",
    "sd_iglesia", "sd_ayuntamiento", "sd_juzgado", "sd_central_cargas", "sd_cooperativa",
    "tm_ermita", "tm_cooperativa", "tm_cuadra", "tm_granja", "tm_enramada",
}


def es_vivienda(l):
    return l is not None and (l.tipo in {"casa", "casa_pareja"} or l.id in _VIVIENDAS)


def es_pista(l):
    """Los puntos de inscripción en carreras tienen una pista de entrenamiento anexa."""
    return l is not None and l.tipo == "carrera" and es_edificio(l)


def es_edificio(l):
    if l is None:
        return False
    if l.get("edificio") is not None:
        return bool(l.get("edificio"))
    if l.get("interior") is not None:
        return bool(l.get("interior"))
    if l.tipo == "monumento":
        return l.id in _RECINTOS or es_vivienda(l)
    if l.tipo == "feria":
        return l.id in {"mf_recreativos", "sl_recreativos", "rv_recreativos"}
    if l.tipo == "estacion":
        return l.id not in {"cb_estacion", "ff_estacion", "vs_estacion", "cd_estacion", "pa_estacion",
                            "tm_estacion", "vo_estacion"}
    if l.tipo == "tren":
        return l.id != "tierra_mansa_tren"
    return l.tipo not in {"salida", "fuente", "tesoro", "pesca", "tranvia", "taxi", "solar", "bosque",
                          "muelle", "embarcadero", "parque", "plaza", "playa", "campo", "camping",
                          "salto", "rampa", "escondite", "pecio", "banco_parque", "arbol", "helipuerto"}
