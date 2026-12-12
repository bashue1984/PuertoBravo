"""Consulta de propiedad nativa y límites de edad sin confiscar pertenencias."""
import math

from .i18n import tr
from .estado_infancia import activa


def _datos(p):
    return getattr(getattr(p.j, "infancia", None), "datos", {})


def menor(p):
    """La edad biológica, no la salida de prisión, decide el desbloqueo."""
    if not _datos(p):
        return False
    from .ciclo_vida import edad
    return edad(p) < 18


def _cantidad(n):
    try:
        n = float(n)
        return max(0, int(n)) if math.isfinite(n) else 0
    except (TypeError, ValueError, OverflowError):
        return 0



def lote_id(lote):
    return str(lote.get("id") or (lote.get("nombre") or "plato" if lote.get("plato") else ""))


def _agrupa(lista, cantidad=False):
    cuenta = {}
    for x in lista if isinstance(lista, list) else []:
        if not isinstance(x, dict):
            continue
        ident = lote_id(x) if cantidad else str(x.get("id") or "")
        if ident:
            cuenta[ident] = cuenta.get(ident, 0) + (_cantidad(x.get("n", 0)) if cantidad else 1)
    return cuenta


def existencias(p):
    """Lee los depósitos reales; nunca sanea, consume ni cambia sus cargas."""
    filas = []
    def agregar(categoria, objetos, lugar=""):
        if not isinstance(objetos, dict):
            return
        for ident, valor in objetos.items():
            n = 1 if categoria == "armas" and isinstance(valor, dict) else _cantidad(valor)
            if n:
                f = dict(categoria=categoria, id=str(ident), lugar=str(lugar), cantidad=n)
                if categoria == "armas":
                    f["cargador"] = _cantidad(valor.get("cargador"))
                    f["reserva"] = _cantidad(valor.get("reserva"))
                filas.append(f)
    j = p.j
    for categoria in ("armas", "objetos", "sustancias", "intimos"):
        agregar(categoria, getattr(j, categoria, {}))
    agregar("mochila", _agrupa(getattr(j, "mochila", [])))
    agregar("comida", _agrupa(getattr(j, "encima", []), True))
    agregar("equipo", {"paracaidas": getattr(j, "paracaidas", 0),
                      "equipo_buceo": bool(getattr(j, "equipo_buceo", False))})
    for casa, a in (getattr(j, "almacen", {}) or {}).items():
        if isinstance(a, dict):
            agregar("mochila", _agrupa(a.get("objetos", [])), casa)
            agregar("sustancias", a.get("sust", {}), casa)
            agregar("armas", a.get("armas", {}), casa)
    for casa, lotes in (getattr(j, "despensa", {}) or {}).items():
        agregar("comida", _agrupa(lotes, True), casa)
    return filas


def restringido(p, categoria, ident):
    # El límite de dieciocho años es una regla del juego. Los mods pueden añadir
    # objetos restringidos, pero no convertir armas o sustancias en juguetes.
    if categoria in ("sustancias", "intimos"):
        return True
    if categoria == "armas":
        return ident != "punos"
    return any(r.get("categoria") == categoria and r.get("objeto") == ident
               for r in p.datos.get("infancia_pertenencias", []) if isinstance(r, dict))


def actualizar(p):
    """Retira referencias de custodia antiguas sin mover objetos ni duplicarlos."""
    datos = _datos(p)
    if menor(p) and getattr(p.j, "arma", "punos") != "punos":
        p.j.arma = "punos"
    custodia = datos.pop("custodia", None)
    return len(custodia) if isinstance(custodia, list) else 0


def retenidas(p, categoria, ident, lugar=""):
    """Una consulta compatible no retiene pertenencias en el prólogo."""
    actualizar(p)
    return 0


def retener(p, categoria, ident, cantidad=None, *, lugar=""):
    """Una llamada guardada no puede crear custodia en el prólogo."""
    actualizar(p)
    return 0


def permitido(p, categoria, ident, cantidad=1, *, lugar=""):
    """Usar, equipar, consumir, trasladar y vender conserva el límite de edad."""
    actualizar(p)
    return not menor(p) or not restringido(p, categoria, ident)


def bloquear(p, categoria=None, ident=None, cantidad=1, *, lugar=""):
    """Sin categoría bloquea una acción de inventario fuera de la infancia guiada."""
    if (categoria is None and not activa(p) and not menor(p)) or (categoria is not None
            and permitido(p, categoria, ident, cantidad, lugar=lugar)):
        return False
    if categoria is None:
        texto = (tr("Durante la infancia consulta tus pertenencias con I. Los cuidados y juegos se eligen con tu familia.") if menor(p)
                 else tr("Tus objetos ya están desbloqueados. La escena actual solo permite consultar el inventario; continúa la historia para usarlos."))
    else:
        texto = tr("Bloqueado hasta los 18 años. Sigue siendo tuyo.")
    p.decir(texto, True)
    return True


def bloquear_lote(p, lotes, lote):
    lugar = next((str(casa) for casa, lista in (getattr(p.j, "despensa", {}) or {}).items()
                  if lista is lotes), "")
    return bloquear(p, "comida", lote_id(lote), lugar=lugar)


def listado(p):
    """Cada pertenencia aparece una sola vez con su cantidad y límite de edad."""
    actualizar(p)
    menor_edad = menor(p)
    return [dict(f, custodia=False, bloqueado=menor_edad and restringido(p, f["categoria"], f["id"]))
            for f in existencias(p)]
