"""Aceras comerciales de las ciudades en partidas locales."""
import math

from . import constructor, distritos, entradas_justicia, mundo as M


# El inicio de la historia, las casas familiares y las direcciones asignadas
# expresamente a la manzana del desguace no se trasladan.
_FIJOS = frozenset("casa_abuela bar_gaviota tienda_paco casa_padres casa_tutora_familia "
                   "taller_chispas pb_recambios_lozano desguace hospital pb_marina sd_marina".split())
_TIPOS_FIJOS = frozenset("sede_banda base_rival escondite solar obra_ajena edificio_ajeno "
                         "casa_pareja carrera nautica helipuerto tranvia salida taxi embarcadero".split())


def _grupo(l):
    if (l.id in _FIJOS or l.id.startswith(("sd_centro_comercial", "cons_"))
            or l.tipo in _TIPOS_FIJOS or not l.get("bloque")
            or any(k in l.d for k in ("xy", "a_lugar", "a_mapa", "puerta_interior",
                                       "edificio_id", "embarcadero", "puerta_fija"))):
        return None
    clave = distritos.grupo(l)
    return None if clave in ("justicia", "viajes") else clave


def _huecos(l, n, fija):
    """Primero conservar una puerta exacta. Si no cabe, usar la misma manzana."""
    i, j = l.get("bloque")
    lado = l.get("lado", "S")
    pos = (l.x - i * M.B if lado in ("N", "S") else l.y - j * M.B) - M.ACERA
    largo = M.B - 2 * M.ACERA
    paso = 18
    for k in range(n):
        primero = pos - paso * k
        if 1 <= primero and primero + paso * (n - 1) <= largo - 1:
            yield lado, primero, paso
    if fija:
        return
    for otro in "SNOE":
        yield otro, (largo - paso * (n - 1)) / 2, paso


def _fila(m, grupo, fijas, reservados, guardadas):
    """Hasta cuatro portales por fachada, dejando libre el paso por los cruces."""
    for ancla in (fijas + grupo if len(grupo) < 4 else grupo):
        fija = ancla in fijas
        if not fija and len(grupo) == 1:
            continue
        barrio = m.barrio(ancla.x, ancla.y)["id"]
        bloque = ancla.get("bloque")
        n = len(grupo) + int(fija)
        for lado, inicio, paso in _huecos(ancla, n, fija):
            fila = []
            for i in range(n):
                # Usar la geometría nativa sin tocar las puertas durante el sondeo.
                d = dict(ancla.d, bloque=bloque, lado=lado, pos=inicio + i * paso)
                puerta = M.Lugar(d, m)
                xy = puerta.x, puerta.y
                if fija and xy == (ancla.x, ancla.y):
                    continue
                if (m.superficie(*xy) != "acera" or not m.transitable(*xy)
                        or m.barrio(*xy)["id"] != barrio
                        or any(math.dist(xy, otro) < 6 for otro in guardadas)
                        or any(math.dist(xy, otro) < 13 for otro in reservados)):
                    break
                fila.append((d["pos"], xy))
            else:
                if len(fila) == len(grupo):
                    return bloque, lado, fila
    return None


def _alinear(m, lugares, fijas, deposito, guardadas):
    # Formar tramos de 2 a 4. Un último tramo de cinco se reparte en 3 y 2.
    minimo = 1 if fijas else 2
    while len(lugares) >= minimo:
        n = 3 if len(lugares) == 5 else min(4, len(lugares))
        for cantidad in range(n, minimo - 1, -1):
            grupo = lugares[:cantidad]
            reservados = [(l.x, l.y) for l in m.lugares_todos.values() if l not in grupo]
            if deposito:
                reservados.append(deposito)
            resultado = _fila(m, grupo, fijas, reservados, guardadas)
            if resultado:
                bloque, lado, fila = resultado
                # Si una entrada sigue en su sitio, que conserve su dueño.
                exactas = {xy for _, xy in fila}
                for l in sorted(grupo, key=lambda l: (l.x, l.y) not in exactas):
                    pos, xy = min(fila, key=lambda h: math.dist(h[1], (l.x, l.y)))
                    fila.remove((pos, xy))
                    m._calles_distrito.append((l, l.d, l.x, l.y))
                    l.d = dict(l.d, bloque=list(bloque), lado=lado, pos=pos)
                    l.x, l.y = xy
                del lugares[:cantidad]
                break
        else:
            lugares.pop(0)


def _puertas_guardadas(guardado):
    """Parcelas, bases y casas de pareja que recuperan su dirección al cargar."""
    resultado = {}

    def reservar(mapa, xy):
        if (isinstance(mapa, str) and isinstance(xy, (list, tuple)) and len(xy) == 2
                and all(type(n) in (int, float) for n in xy)):
            resultado.setdefault(mapa, []).append(tuple(xy))

    def campo(d, k):
        return d[k] if isinstance(d, dict) and isinstance(d.get(k), dict) else {}

    j = campo(guardado, "jugador")
    for d in campo(campo(j, "mudanza"), "puertas").values():
        if isinstance(d, dict):
            reservar(d.get("mapa"), d.get("xy"))
    xy = campo(campo(j, "constructor"), "xy")
    for l in constructor.LUGARES:
        reservar(l.get("mapa"), xy.get(l["id"]))
    for par in constructor.PARCELAS:
        reservar(par.get("mapa"), xy.get(constructor.lid_de(par["id"])))
    lista = j.get("sb_lista")
    por_id = {"sede_banda_" + str(d.get("uid")): d.get("mapa")
              for d in (lista if isinstance(lista, list) else ()) if isinstance(d, dict)}
    for clave, sitio in campo(j, "sb_xy").items():
        if clave in por_id:
            reservar(por_id[clave], sitio)
        else:
            # En Puerto Bravo el id no lleva prefijo de mapa (sedes_banda._clave).
            reservar(str(clave).rpartition(":")[0] or "puerto_bravo", sitio)
    for d in campo(campo(j, "banda_propia"), "bases_por_tomar").values():
        if isinstance(d, dict):
            reservar(d.get("mapa"), d.get("xy"))
    return resultado


def preparar(p, guardado=None):
    """Agrupar solo dentro de cada barrio. Los mapas se comparten entre partidas."""
    en_red = getattr(p, "en_servidor", False) or getattr(p.app, "enlace", None) is not None
    guardadas = _puertas_guardadas(guardado)
    for m in p.mapas.values():
        for l, d, x, y in getattr(m, "_calles_distrito", ()):
            l.d, l.x, l.y = d, x, y
        if hasattr(m, "_calles_distrito"):
            del m._calles_distrito
    # Dar prioridad a la cárcel en la geometría de origen, sin ocupar una dirección guardada.
    entradas_justicia.preparar(p, guardadas)
    for m in p.mapas.values():
        if en_red or m.tipo != "ciudad":
            continue
        m._calles_distrito = []
        justicia = entradas_justicia.puertas(m)
        grupos, fijas = {}, {}
        # Incluir los portales ocultos por las opciones para fijar las mismas
        # direcciones al cambiar de partida, idioma, horario o contenido adulto.
        for l in m.lugares_todos.values():
            clave = _grupo(l)
            if clave:
                grupos.setdefault((clave, m.barrio(l.x, l.y)["id"]), []).append(l)
            elif l.get("bloque") and not l.get("xy") and m.superficie(l.x, l.y) == "acera":
                fijas.setdefault((distritos.grupo(l), m.barrio(l.x, l.y)["id"]), []).append(l)
        for clave in sorted(grupos, key=lambda g: (g[0] != "bajos_fondos", -len(grupos[g]), g)):
            _alinear(m, grupos[clave], fijas.get(clave, []), justicia[2] if justicia else None,
                     guardadas.get(m.id, ()))
