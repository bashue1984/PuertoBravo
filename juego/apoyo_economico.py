"""Apoyo mutuo en efectivo. No crea carteras ni cuenta dos veces un cuerpo."""
from . import nucleo_estado as NE, espiritu_estado, posesion_estado, necesidades, realismo
from . import contactos_vivos, afecto_cotidiano, karma_vidas, auxilio_nucleo
from .i18n import tr
from .formato import euros


def _dinero(n):
    return type(n) is int and n >= 0


def _activo(p):
    return bool(getattr(p.j, "comunidad", None) and NE.local(p) and p.j.salud > 0
                and not p.transicion and espiritu_estado.puede_actuar(p) and not posesion_estado.activa(p)
                and p.sis.nucleo.estado().get("compartir_fondos", True) and _dinero(p.j.dinero))


def _familia(p):
    """El tutor y los familiares de esta infancia, solo antes de los 18."""
    datos = getattr(getattr(p.j, "infancia", None), "datos", {}) or {}
    if datos.get("fase") != "infancia" or not 0 <= p.sis.infancia.edad < 18:
        return {}
    familia = p.j.ciclo_vida.get("familia", {})
    personas = afecto_cotidiano.familia_infancia(p)
    tutor = familia.get(datos.get("guardian_id"))
    if tutor:
        personas.append(tutor)
    return {f["cuerpo"]["id"]: f for f in personas if familia.get(f.get("id")) is f and not f.get("jugador")
            and contactos_vivos.disponible(p, f) and not f.get("muerto") and not f["cuerpo"].get("agonia")
            and f.get("salud", 100) > 0 and f["cuerpo"]["id"] != NE.identidad(p, p.j)}


def _cartera(fisico):
    if not isinstance(fisico, dict):
        return None
    bolsa = fisico.get("tr_bolsillo")
    if bolsa is None:
        bolsa = fisico
    if not isinstance(bolsa, dict) or not _dinero(bolsa.get("dinero")):
        return None
    if fisico.get("dinero", bolsa["dinero"]) != bolsa["dinero"]:
        return None
    return bolsa


def _debitar(fisico, bolsa, n):
    bolsa["dinero"] -= n
    if "dinero" in fisico:
        fisico["dinero"] = bolsa["dinero"]


def _del_nucleo(p, m):
    if not contactos_vivos.disponible_nucleo(p, m):
        return
    destino = auxilio_nucleo._destino(p, m)
    if destino is None:
        return
    q, fila = destino
    if q is not None:
        return vars(q) if q.salud > 0 else None
    if fila:
        # En Monteferro «cuerpo» es la identidad. Los bienes siguen en el registro físico, no en el peculio.
        if m.get("prision_id") and fila.get("cuerpo") is m["vida"]:
            return fila.get("fisico")
        return fila.get("cuerpo")
    f = p.j.ciclo_vida.get("familia", {}).get(m.get("familia"))
    if f and f.get("cuerpo") is m["vida"] and contactos_vivos.disponible(p, f):
        return f.get("fisico")


def _donantes(p, elegido=None):
    if not _activo(p):
        return
    familia = _familia(p)
    if elegido is None:
        for f in familia.values():
            fisico = f.get("fisico")
            bolsa = _cartera(fisico)
            if bolsa and bolsa["dinero"]:
                yield fisico, bolsa, f["cuerpo"], f
    for m in (elegido,) if elegido is not None else NE.miembros(p).values():
        if not isinstance(m, dict) or m.get("cuerpo") in familia:
            continue
        fisico = _del_nucleo(p, m)
        bolsa = _cartera(fisico)
        if bolsa and bolsa["dinero"]:
            yield fisico, bolsa, m["vida"], None


def disponible(p, m):
    if not isinstance(m, dict):
        return 0
    return sum(b["dinero"] for _, b, _, _ in _donantes(p, m))


def _premiar(p, donante, familiar):
    # La memoria moral ya limita las ayudas ordinarias a una por jornada y donante.
    if karma_vidas.registrar(p, donante):
        if donante is None:
            p.cambiar_ciudadania(1)
        else:
            donante["moralidad"] = min(100, donante.get("moralidad", 0) + 1)
    if familiar:
        for k in ("afecto", "confianza"):
            if familiar.get(k, 0) < 100:
                familiar[k] = familiar.get(k, 0) + 1
        afecto_cotidiano.incorporar(p, [familiar])


def _plan(p, precio, elegido):
    if not _dinero(precio) or not _dinero(p.j.dinero) or p.j.dinero >= precio:
        return None
    falta = precio - p.j.dinero
    if p.j.banco >= falta:  # El titular puede retirar lo suyo. Nunca tocamos el banco.
        return None
    # Un solo donante por gasto. Nunca se vacían varias carteras para una compra.
    for fisico, bolsa, vida, familiar in _donantes(p, elegido):
        if bolsa["dinero"] >= falta:
            return fisico, bolsa, vida, familiar, falta
    return None


def alcanza(p, precio):
    return p.j.dinero >= precio or bool(_plan(p, precio, None))


def completar(p, precio, elegido=None):
    """Solo en el punto de cobro, después de validar todo el pedido. Todo o nada."""
    plan = _plan(p, precio, elegido)
    if not plan:
        return False
    fisico, bolsa, vida, familiar, falta = plan
    _debitar(fisico, bolsa, falta)
    p.j.dinero += falta
    _premiar(p, vida, familiar)
    return True


def ayuda_jugador(p, m, precio):
    antes = p.j.dinero
    if isinstance(m, dict) and completar(p, precio, m):
        return tr("{nombre} te ayuda con {importe}.").format(nombre=m["nombre"], importe=euros(precio - antes))
    if _dinero(precio) and antes + p.j.banco >= precio:
        return tr("Ya tienes suficiente dinero entre el efectivo y el banco.")
    return tr("Revisa el saldo y el destinatario. No se ha transferido dinero.")


def _beneficiario(p, q):
    if not _activo(p):
        return False
    m = NE.ficha(p, q)
    return bool(m and contactos_vivos.disponible_nucleo(p, m) and m["vida"] is q.ciclo_vida
                and m.get("necesidades_id") in (None, getattr(q, "necesidades_id", None))
                and not q.muerto and q.salud > 0 and not getattr(q, "desaparecido", False))


def respaldo(p, q):
    """Solo previsión para buscar tienda. La caja comprueba la cartera al llegar."""
    return p.j.dinero if NE.miembros(p) and NE.identidad(p, q) and _beneficiario(p, q) else 0


def cobrar_npc(p, q, bolsa, precio):
    """La persona usa su propio dinero primero. Jamás se financia una compra con crédito."""
    if not _dinero(precio) or not _dinero(bolsa.get("dinero")):
        return False
    falta = max(0, precio - bolsa["dinero"])
    if falta:
        if falta > p.j.dinero or _cartera(vars(q)) is not bolsa or not _beneficiario(p, q):
            return False
        destino = auxilio_nucleo._destino(p, NE.ficha(p, q))
        if destino is None or destino[0] is not q:
            return False
        p.j.dinero -= falta
    _debitar(vars(q), bolsa, precio - falta)
    if falta:
        _premiar(p, None, None)
    return True


def necesidades_diarias(p, familia):
    """En el prólogo no hay peatones en la casa. La rutina diaria ya evita contabilizar dos veces el mismo día."""
    if not _activo(p):
        return
    minutos = 1440 * p.ritmo_cuerpo()
    for f in familia:
        fisico = f.get("fisico")
        if not isinstance(fisico, dict):
            continue
        if NE.compartido(p, f, "sin_necesidades"):
            fisico["hambre"] = fisico["sed"] = 0.
        else:
            fisico["hambre"] = min(100., fisico.get("hambre", 0) + minutos * necesidades.HAMBRE_POR_MINUTO)
            fisico["sed"] = min(100., fisico.get("sed", 0) + minutos * 100 / (realismo.aj("sed_horas") * 60) * p.cl_sed())


def comida_familiar(p, f):
    """Si tras compartir la despensa aún falta comida o agua, se compra una ración del catálogo local."""
    fisico = f.get("fisico", {})
    if (not isinstance(fisico, dict) or fisico.get("comida_pagada") == p.dia or f.get("traslado") or f.get("cuidado")
            or max(fisico.get("hambre", 0), fisico.get("sed", 0)) < 60
            or not _activo(p) or _familia(p).get(NE.identidad(p, f)) is not f):
        return False
    bolsa = _cartera(fisico)
    if not bolsa:
        return False
    compra = []
    for necesidad, producto in (("hambre", "empanada"), ("sed", "agua_botella")):
        if fisico.get(necesidad, 0) >= 60:
            c = p.producto(producto)
            if (c and _dinero(c.get("precio")) and c["precio"] and c.get(necesidad, 0) > 0
                    and not any(c.get(k) for k in ("adulto", "alcohol", "tabaco", "droga", "sustancia", "cafeina"))):
                compra.append((necesidad, c))
    precio = sum(c["precio"] for _, c in compra)
    falta = max(0, precio - bolsa["dinero"])
    if not precio or falta > p.j.dinero:
        return False
    _debitar(fisico, bolsa, precio - falta)
    fisico["comida_pagada"] = p.dia
    for necesidad, c in compra:
        fisico[necesidad] = max(0, fisico[necesidad] - c[necesidad])
    if falta:
        p.j.dinero -= falta
        _premiar(p, None, f)
    return True
