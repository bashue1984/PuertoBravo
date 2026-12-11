"""Propiedad nativa y custodia familiar: las referencias nunca duplican objetos."""
import math

from .i18n import tr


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


def _clave(categoria, ident, lugar=""):
    return (str(categoria), str(ident), str(lugar))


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
    """Libera referencias al cumplir 18 o fallecer el tutor; no entrega botín."""
    datos = _datos(p)
    if menor(p) and getattr(p.j, "arma", "punos") != "punos":
        p.j.arma = "punos"
    custodia = datos.get("custodia")
    if not isinstance(custodia, list):
        return 0
    if not menor(p):
        datos.pop("custodia", None)
        return len(custodia)
    familia = (getattr(p.j, "ciclo_vida", {}) or {}).get("familia", {})
    presentes = {_clave(f["categoria"], f["id"], f["lugar"]): f["cantidad"] for f in existencias(p)}
    vigentes = []
    for r in custodia:
        if not isinstance(r, dict):
            continue
        guardian = r.get("guardian_id", "")
        familiar = familia.get(guardian) if guardian else None
        if guardian and (not isinstance(familiar, dict) or familiar.get("muerto") or familiar.get("desaparecido")
                         or familiar.get("cuerpo", {}).get("muerto") or familiar.get("cuerpo", {}).get("desaparecido")):
            continue
        clave = _clave(r.get("categoria", ""), r.get("id", ""), r.get("lugar", ""))
        n = min(_cantidad(r.get("cantidad")), presentes.get(clave, 0))
        if n:
            # Solo sanea los metadatos: el objeto, su munición y sus mejoras siguen intactos.
            r["cantidad"] = n
            presentes[clave] -= n
            vigentes.append(r)
    liberadas = len(custodia) - len(vigentes)
    if vigentes:
        datos["custodia"] = vigentes
    else:
        datos.pop("custodia", None)
    return liberadas


def retenidas(p, categoria, ident, lugar=""):
    actualizar(p)
    clave = _clave(categoria, ident, lugar)
    return sum(_cantidad(r.get("cantidad")) for r in _datos(p).get("custodia", [])
               if _clave(r.get("categoria", ""), r.get("id", ""), r.get("lugar", "")) == clave)


def retener(p, categoria, ident, cantidad=None, *, lugar=""):
    """Acción explícita del tutor. Las nuevas adquisiciones no quedan retenidas."""
    if not menor(p) or (categoria == "armas" and ident == "punos"):
        return 0
    actualizar(p)
    clave = _clave(categoria, ident, lugar)
    total = next((f["cantidad"] for f in existencias(p)
                  if _clave(f["categoria"], f["id"], f["lugar"]) == clave), 0)
    disponible = max(0, total - retenidas(p, categoria, ident, lugar))
    n = disponible if cantidad is None else min(disponible, _cantidad(cantidad))
    if not n:
        return 0
    datos = _datos(p)
    guardian = datos.get("guardian_id", "")
    r = next((r for r in datos.get("custodia", [])
              if _clave(r["categoria"], r["id"], r["lugar"]) == clave
              and r.get("guardian_id", "") == guardian), None)
    if r is None:
        r = dict(categoria=clave[0], id=clave[1], lugar=clave[2], cantidad=0,
                 guardian_id=guardian, guardian=datos.get("guardian", ""))
        datos.setdefault("custodia", []).append(r)
    r["cantidad"] += n
    if categoria == "armas" and not lugar and getattr(p.j, "arma", None) == ident:
        p.j.arma = "punos"
    if categoria == "objetos" and not lugar and ident in ("mascara_gas", "tapones_oidos"):
        equipo = getattr(p.j, "equipo_especial", {})
        if isinstance(equipo, dict):
            equipo[ident] = False
    return n


def permitido(p, categoria, ident, cantidad=1, *, lugar=""):
    """Guardia común para usar, equipar, consumir, trasladar o vender."""
    actualizar(p)
    if not menor(p):
        return True
    if restringido(p, categoria, ident):
        return False
    retenido = retenidas(p, categoria, ident, lugar)
    if not retenido:
        return True
    total = next((f["cantidad"] for f in existencias(p)
                  if _clave(f["categoria"], f["id"], f["lugar"]) == _clave(categoria, ident, lugar)), 0)
    return _cantidad(cantidad) <= max(0, total - retenido)


def bloquear(p, categoria=None, ident=None, cantidad=1, *, lugar=""):
    """Sin categoría bloquea una acción de inventario fuera de la infancia guiada."""
    from .estado_infancia import activa
    if (categoria is None and not activa(p) and not menor(p)) or (categoria is not None
            and permitido(p, categoria, ident, cantidad, lugar=lugar)):
        return False
    if categoria is None:
        texto = (tr("Durante la infancia consulta tus pertenencias con I. Los cuidados y juegos se eligen con tu familia.") if menor(p)
                 else tr("Tus objetos ya están desbloqueados. La escena actual solo permite consultar el inventario; continúa la historia para usarlos."))
    elif restringido(p, categoria, ident):
        texto = tr("Bloqueado hasta los 18 años. Sigue siendo tuyo.")
    else:
        texto = tr("Lo tiene tu tutor. Sigue siendo tuyo y se devolverá al cumplir 18 años.")
    p.decir(texto, True)
    return True


def bloquear_lote(p, lotes, lote):
    lugar = next((str(casa) for casa, lista in (getattr(p.j, "despensa", {}) or {}).items()
                  if lista is lotes), "")
    return bloquear(p, "comida", lote_id(lote), lugar=lugar)


def listado(p):
    """Dos secciones disjuntas: inventario propio y objetos en custodia."""
    actualizar(p)
    menor_edad = menor(p)
    resultado = []
    for f in existencias(p):
        n = retenidas(p, f["categoria"], f["id"], f["lugar"])
        n = min(n, f["cantidad"])
        for cantidad, custodia in ((f["cantidad"] - n, False), (n, True)):
            if cantidad:
                resultado.append(dict(f, cantidad=cantidad, custodia=custodia,
                                      bloqueado=menor_edad and restringido(p, f["categoria"], f["id"])))
    return resultado
