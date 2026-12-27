"""Centros de asistencia locales. Sus puertas no sustituyen al hospital de urgencias."""


CENTROS = {
    "puerto_bravo": ("sanatorio_bahia", "Sanatorio de la Bahía",
                     "El vestíbulo da a un patio soleado. Una trabajadora social busca alojamiento para pacientes sin hogar.", (5, 4)),
    "new_calder": ("sanatorio_bahia_1929", "Sanatorio del Calder",
                   "Tras las puertas de roble se oyen las ruedas de un carrito. Una enfermera pide la revisión de los ingresos forzosos.", (5, 4)),
    "puerto_bravo_1929": ("sanatorio_olivar_1929", "Sanatorio del Olivar",
                          "Junto al hospital, un patio con bancos de piedra. Desde la sala llega el murmullo de las visitas.", (0, 1)),
}


def es_centro(l):
    centro = CENTROS.get(getattr(l, "mapa", None))
    return bool(centro and getattr(l, "id", None) == centro[0] and getattr(l, "d", {}).get("sanatorio"))


def instalar(d):
    mapas = [m for m in d.get("mapas", ()) if isinstance(m, dict)]
    usados = {l.get("id") for m in mapas for l in m.get("lugares", ()) if isinstance(l, dict)}
    for m in mapas:
        if m.get("id") not in CENTROS or m.get("tipo") != "ciudad":
            continue
        ident, nombre, desc, (x, y) = CENTROS[m["id"]]
        if (ident in usados or len(m.get("avenidas", ())) < x + 2 or len(m.get("calles", ())) < y + 2
                or m.get("bloques", {}).get(f"{x},{y}", "pared") != "pared"):
            continue
        usados.add(ident)
        m.setdefault("lugares", []).append({
            "id": ident, "nombre": nombre, "desc": desc, "tipo": "monumento", "edificio": True,
            "sanatorio": True, "categoria": "salud", "sonido": "lugar_hospital", "sin_conexion": True,
            "bloque": [x, y], "lado": "E", "pos": 24})


def plano(l):
    """El pasillo central comunica recepción, las dos salas y la puerta en ambas épocas."""
    return {
        "lugar": l.id, "mapa": l.mapa, "nombre": l.nombre, "celda": 1,
        "x_min": 0, "x_max": 16, "y_min": 0, "y_max": 13, "radio_interaccion": 1.6,
        "personal": dict(puerto_bravo="Enfermera Inés", new_calder="Enfermero Tomás", puerto_bravo_1929="Enfermera Rocío")[l.mapa],
        "personal_x": 8, "personal_y": 6, "clientes": [{"x": 3, "y": 6}, {"x": 13, "y": 6}],
        "aproximaciones_max": 4,
        "obstaculos": [
            {"x_min": 7, "x_max": 9, "y_min": 4, "y_max": 5},
            {"x_min": 0, "x_max": 5, "y_min": 7, "y_max": 8},
            {"x_min": 11, "x_max": 16, "y_min": 7, "y_max": 8}],
        "puntos": [
            {"id": "puerta", "nombre": "Puerta de la calle", "tipo": "salida", "x": 8, "y": 0},
            {"id": "recepcion", "nombre": "Recepción del sanatorio", "tipo": "mostrador", "x": 8, "y": 3},
            {"id": "sala", "nombre": "Sala de pacientes", "tipo": "estante", "x": 3, "y": 10},
            {"id": "consulta", "nombre": "Consulta de terapia", "tipo": "estante", "x": 13, "y": 10}]}
