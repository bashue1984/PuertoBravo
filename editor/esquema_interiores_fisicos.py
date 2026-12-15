"""Planos físicos de locales: límites, muebles y puntos de interacción."""
from juego.i18n import tr


def aplicar(esquemas, c, secciones):
    def posicion():
        return [c("x", tr("Coordenada X"), "decimal", minimo=0, maximo=100, req=True),
                c("y", tr("Coordenada Y"), "decimal", minimo=0, maximo=100, req=True)]

    def limites():
        return [c(k, tr(e), "decimal", minimo=0, maximo=100, req=True) for k, e in (
            ("x_min", "Límite oeste"), ("x_max", "Límite este"),
            ("y_min", "Límite sur"), ("y_max", "Límite norte"))]

    esquemas["posicion_cliente_interior"] = {"titulo": tr("Posición de cliente"),
                                           "resumen": lambda d: str(d.get("x", "")) + ", " + str(d.get("y", "")),
                                           "campos": posicion()}
    esquemas["mueble_interior"] = {
        "titulo": tr("Obstáculo del interior"), "resumen": lambda d: d.get("nombre", d.get("id", "")),
        "campos": [c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True)] + limites(),
    }
    esquemas["punto_interior_fisico"] = {
        "titulo": tr("Punto del interior"), "resumen": lambda d: d.get("nombre", d.get("id", "")),
        "campos": [c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True),
                   c("tipo", tr("Clase de punto"), "opcion", req=True, ops=[
                       ("salida", tr("Puerta de salida")), ("mostrador", tr("Mostrador")), ("estante", tr("Estantería"))]),
                   c("pasillos", tr("Pasillos nativos que muestra"), "textos")] + posicion(),
    }
    esquemas["interior_fisico"] = {
        "titulo": tr("Plano físico del local"), "resumen": lambda d: d.get("nombre", d.get("id", "")),
        "campos": [c("id", tr("Identificador"), req=True), c("nombre", tr("Nombre"), req=True),
                   c("lugar", tr("Lugar exterior"), "ref", ref="lugar", req=True),
                   c("mapa", tr("Mapa exterior"), "ref", ref="mapa", req=True)] + limites() + [
            c("celda", tr("Separación de rutas interiores"), "decimal", minimo=.5, maximo=2, req=True),
            c("radio_interaccion", tr("Alcance de estanterías y mostrador"), "decimal", minimo=.5, maximo=3, req=True),
            c("personal", tr("Nombre del dependiente"), req=True),
            c("personal_x", tr("Posición X del dependiente"), "decimal", minimo=0, maximo=100, req=True),
            c("personal_y", tr("Posición Y del dependiente"), "decimal", minimo=0, maximo=100, req=True),
            c("aproximaciones_max", tr("Rutas exteriores atendidas por paso"), "entero", minimo=1, maximo=32, req=True),
            c("clientes", tr("Posiciones de clientes"), "lista", sub="posicion_cliente_interior", req=True),
            c("obstaculos", tr("Muebles sólidos"), "lista", sub="mueble_interior", req=True),
            c("puntos", tr("Puerta, caja y estanterías"), "lista", sub="punto_interior_fisico", req=True),
        ],
    }
    if not any(k == "interiores_fisicos" for k, _, _ in secciones):
        secciones.append(("interiores_fisicos", tr("Interiores físicos"), "interior_fisico"))
