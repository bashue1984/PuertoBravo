"""Efectos personales. Solo al volver tras fugarte recuperas también las armas incautadas."""
from copy import deepcopy

from .estado_proteccion import ZONAS, leer


def retirar(p, quitadas, *, juicio, proteccion):
    """Separa el depósito de las armas sin licencia que sí forman parte de la causa."""
    j = p.j
    pruebas, armas, incautadas = [], {}, {}
    for ident in quitadas:
        arma = j.armas.pop(ident)
        if (juicio and p.armas_d[ident]["tipo"] != "explosivo"
                and p.sis.carnes.con_licencia(ident, p.armas_d) and isinstance(arma, dict)):
            armas[ident] = arma
        else:
            pruebas.append(ident)
            if juicio and isinstance(arma, dict):
                incautadas[ident] = arma
    deposito = {}
    if incautadas:
        deposito["incautadas"] = incautadas
    if armas:
        deposito["armas"] = armas
    if proteccion:
        st = j.proteccion
        if juicio and (st.puesta or st.encima):
            deposito.update(puesta=st.puesta, encima=st.encima)
        p.sis.proteccion.perder()
    if deposito:
        # Puede haber otra detención antes de recuperar los efectos del primer ingreso.
        p.jus().setdefault("custodia_personal", []).append(deposito)
    return pruebas


def devolver(p, *, salida=False):
    """Una sola entrega al salir por la puerta o al regresar físicamente tras fugarte."""
    d = p.jus()
    if d.get("preso") or (not salida and not d.get("fugado")):
        return False  # Una visita durante otra causa en libertad provisional no abre el depósito.
    depositos = d.pop("custodia_personal", [])
    if not depositos:
        return False
    j, st = p.j, p.j.proteccion
    for deposito in depositos:
        armas = deposito.get("armas", {})
        if not salida:
            armas = {**armas, **deposito.get("incautadas", {})}
        for ident, arma in armas.items():
            if ident not in p.armas_d:
                continue
            if ident not in j.armas:
                j.armas[ident] = arma
            else:
                # Solo cabe un arma de cada modelo. Conserva la actual y recupera las balas de la otra.
                actual = j.armas[ident]
                actual["reserva"] = actual.get("reserva", 0) + arma.get("cargador", 0) + arma.get("reserva", 0)
        for zona, x in deposito.get("puesta", {}).items():
            prenda = leer(x)
            if zona not in ZONAS or not prenda:
                continue
            if zona not in st.puesta:
                st.puesta[zona] = prenda
            elif prenda["id"] != "refuerzos":
                st.encima.append(prenda)
        st.encima.extend(x for x in map(leer, deposito.get("encima", [])) if x)
    return True


def rebobinar(p, copia):
    """El equipo vuelve al punto de control. Su depósito debe volver al mismo instante."""
    d = p.j.justicia
    antes = (copia.get("justicia") or {}).get("custodia_personal")
    if not antes:
        d.pop("custodia_personal", None)
    else:
        pendiente = bool(d.get("custodia_personal"))
        d["custodia_personal"] = deepcopy(antes)
        if not pendiente:
            devolver(p, salida=not d.get("fugado"))
