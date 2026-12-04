"""La ventana para baja visión (1.8.3): letra, colores, tamaño de la ventana y una línea de estado.

Quien juega solo con el lector no nota nada: con todo como viene, la ventana es la de siempre (900 por 420, letra normal,
blanco sobre negro). En Opciones, Pantalla para baja visión:
- Tamaño de la letra: normal, grande, muy grande o enorme (hasta tres veces y media la normal).
- Colores: los de siempre, amarillo sobre negro, blanco sobre azul, negro sobre blanco o blanco sobre negro puro.
- Ventana: normal, grande (se puede agrandar arrastrando o maximizar) o pantalla completa.
- Línea de estado: abajo, siempre a la vista, la salud, el dinero, la búsqueda, la hora y la indicación del GPS.
Lo que se lee es lo último que ha dicho el juego, partido en líneas que caben, como siempre.

Los colores y los tamaños están en data/datos/agenda_ayudas.json (temas_pantalla y la sección ayudas_juego).
"""
from .i18n import tr

TAMANOS = {"normal": 1.0, "grande": 1.6, "muy_grande": 2.4, "enorme": 3.4}
VENTANAS = {"normal": (900, 420), "grande": (1280, 760)}
# los de serie; los datos (temas_pantalla) los cambian
TEMAS = {
    "clasico": {"fondo": (0, 0, 0), "texto": (255, 255, 255), "titulo": (255, 220, 0), "estado": (170, 220, 255), "banda": (25, 25, 25)},
    "amarillo_negro": {"fondo": (0, 0, 0), "texto": (255, 255, 0), "titulo": (255, 255, 0), "estado": (255, 255, 0), "banda": (40, 40, 0)},
    "blanco_azul": {"fondo": (0, 0, 120), "texto": (255, 255, 255), "titulo": (255, 255, 160), "estado": (255, 255, 255), "banda": (0, 0, 70)},
    "negro_blanco": {"fondo": (255, 255, 255), "texto": (0, 0, 0), "titulo": (0, 0, 120), "estado": (0, 0, 0), "banda": (225, 225, 225)},
    "blanco_negro": {"fondo": (0, 0, 0), "texto": (255, 255, 255), "titulo": (255, 255, 255), "estado": (255, 255, 255), "banda": (0, 0, 0)},
}
_SERIE = {k: dict(v) for k, v in TEMAS.items()}


def _color(v, serie):
    try:
        if isinstance(v, str) and v.startswith("#") and len(v) == 7:
            return tuple(int(v[i:i + 2], 16) for i in (1, 3, 5))
        r, g, b = (int(x) for x in v)
        return (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))
    except (TypeError, ValueError):
        return serie


def configurar(datos):
    """Los colores de cada combinación, de los datos. Solo las combinaciones que conoce el juego (las de Opciones)."""
    for k, v in _SERIE.items():
        TEMAS[k] = dict(v)
    for t in datos.get("temas_pantalla", []) or []:
        if isinstance(t, dict) and t.get("id") in TEMAS:
            tema = TEMAS[t["id"]]
            for clave in ("fondo", "texto", "titulo", "estado", "banda"):
                if clave in t:
                    tema[clave] = _color(t[clave], tema[clave])


def en_uso(cfg):
    return (cfg["vista_letra"] != "normal" or cfg["vista_colores"] != "clasico" or cfg["vista_ventana"] != "normal" or bool(cfg["vista_estado"]))


def aplicar_ventana(app):
    """Pone la ventana del tamaño elegido y prepara las letras. Sin pantalla (las pruebas), nada."""
    import pygame
    if not getattr(app, "pantalla", None):
        return
    cfg = app.cfg
    modo = cfg["vista_ventana"]
    try:
        if modo == "completa":
            app.pantalla = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        elif modo == "grande":
            app.pantalla = pygame.display.set_mode(VENTANAS["grande"], pygame.RESIZABLE)
        else:
            app.pantalla = pygame.display.set_mode(VENTANAS["normal"])
    except pygame.error:
        app.pantalla = pygame.display.set_mode(VENTANAS["normal"])
    _fuentes(app)


def _fuentes(app):
    import pygame
    f = TAMANOS.get(app.cfg["vista_letra"], 1.0)
    app._vista_f = f
    app.fuente = pygame.font.SysFont(__import__("juego.i18n", fromlist=["x"]).fuentes_ventana(), int(26 * f))
    app.fuente_g = pygame.font.SysFont(__import__("juego.i18n", fromlist=["x"]).fuentes_ventana(), int(38 * min(f, 2.0)), bold=True)
    app.fuente_e = pygame.font.SysFont(__import__("juego.i18n", fromlist=["x"]).fuentes_ventana(), int(22 * f), bold=True)


def estado_txt(app):
    """La línea de estado: salud, dinero, búsqueda, hora y la indicación del GPS. Vacía fuera de la partida."""
    p = getattr(app, "partida", None)
    if p is None or p not in app.pila:
        return ""
    j = p.j
    partes = [tr("Salud {n}").format(n=int(max(0, j.salud))), tr("{n} euros").format(n=j.dinero)]
    if j.estrellas:
        partes.append(tr("Búsqueda {n}").format(n=j.estrellas))
    partes.append(p.hora_txt())
    if p.gps:
        partes.append(tr("GPS: {n}").format(n=p.gps.get("nombre", "")))
    return "  ·  ".join(partes)


def _lineas(fuente, texto, ancho):
    out, linea = [], ""
    for w in texto.split(" "):
        prueba = (linea + " " + w).strip()
        if fuente.size(prueba)[0] > ancho and linea:
            out.append(linea)
            linea = w
        else:
            linea = prueba
    if linea:
        out.append(linea)
    return out


def dibujar(app, texto, nombre):
    import pygame
    if getattr(app, "fuente_e", None) is None:
        _fuentes(app)
    tema = TEMAS.get(app.cfg["vista_colores"], TEMAS["clasico"])
    pant = app.pantalla
    ancho, alto = pant.get_size()
    pant.fill(tema["fondo"])
    margen = 20
    y = 10
    pant.blit(app.fuente_g.render(nombre, True, tema["titulo"]), (margen, y))
    y += app.fuente_g.get_linesize() + 10
    abajo = alto - 10
    est = estado_txt(app) if app.cfg["vista_estado"] else ""
    if est:
        lin_e = _lineas(app.fuente_e, est, ancho - 2 * margen)
        alto_e = len(lin_e) * app.fuente_e.get_linesize() + 16
        pygame.draw.rect(pant, tema["banda"], (0, alto - alto_e, ancho, alto_e))
        ye = alto - alto_e + 8
        for linea in lin_e:
            pant.blit(app.fuente_e.render(linea, True, tema["estado"]), (margen, ye))
            ye += app.fuente_e.get_linesize()
        abajo = alto - alto_e - 6
    paso = app.fuente.get_linesize()
    for linea in _lineas(app.fuente, texto, ancho - 2 * margen):
        if y + paso > abajo:
            break
        pant.blit(app.fuente.render(linea, True, tema["texto"]), (margen, y))
        y += paso
    try:
        pygame.display.flip()
    except pygame.error:                                         # sin ventana de verdad (las pruebas): solo se pinta
        pass
