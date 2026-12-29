"""La misma distinción entre edificio y lugar al aire libre para los recintos y sus servicios."""


def es_edificio(l):
    if l is None:
        return False
    if l.get("edificio") is not None:
        return bool(l.get("edificio"))
    if l.get("interior") is not None:
        return bool(l.get("interior"))
    if l.tipo == "monumento":
        # Los datos usan «monumento» tanto para edificios como para fuentes.
        # No se decide por la descripción traducida ni por tener un menú.
        return l.id in {"iglesia", "ayuntamiento", "torre", "guarida", "faro", "hotel", "fabrica", "ferry",
                        "mansion", "biblioteca", "museo", "estadio", "bomberos", "deposito", "cb_faro",
                        "ff_ermita", "it_cueva", "it_faro", "mf_prision", "mf_mina", "mf_oficinas",
                        "pl_control", "sl_universidad", "sl_catedral", "sl_museo", "vs_iglesia",
                        "vs_cooperativa", "vs_molino", "vo_ermita", "nc_san_rocco"}
    return l.tipo not in {"salida", "fuente", "feria", "tesoro", "pesca", "tranvia", "tren", "taxi",
                          "muelle", "embarcadero", "carrera", "parque", "plaza", "playa", "campo", "camping",
                          "salto", "rampa", "escondite", "pecio", "banco_parque", "arbol", "monumento"}
