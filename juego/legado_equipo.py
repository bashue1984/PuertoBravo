"""Equipo del legado completo. Opera en las dos copias provisionales antes del inventario de mano."""
from . import progreso_protegido as PP
from .estado_proteccion import EstadoProteccion


def _armas(a, b):
    # compartir trasladará la ficha única y la selección. No se rellena el cargador al viajar.
    for ident, arma in a["armas"].items():
        if ident in ("punos", "pies"):
            continue
        otra = b["armas"].pop(ident, None)
        if otra:
            if ident in ("esparcidor_estiercol", "pulverizador_orina"):
                # Estos dos depósitos no usan la reserva.
                arma["cargador"] = arma.get("cargador", 0) + otra.get("cargador", 0)
            else:
                arma["reserva"] = arma.get("reserva", 0) + otra.get("reserva", 0) + otra.get("cargador", 0)
            for mejora in ("silenciador", "ampliado"):
                if otra.get(mejora):
                    arma[mejora] = True
            for k, v in otra.items():
                arma.setdefault(k, v)
        estado = a.get("dg_armas", {}).pop(ident, None)
        if estado is not None:
            b.setdefault("dg_armas", {})[ident] = estado
        elif not otra:
            b.get("dg_armas", {}).pop(ident, None)
    if a.get("dg_avisar") in a["armas"]:
        b["dg_avisar"], a["dg_avisar"] = a["dg_avisar"], ""


def _armadura(a, b):
    # Un perfil recién creado puede traer un total heredado, pero ninguna prenda.
    # Solo las partidas antiguas sin campos de piezas necesitan reconstruirlas.
    for d in (a, b):
        if "proteccion_puesta" not in d and "proteccion_encima" not in d:
            equipo = EstadoProteccion()
            equipo.de_dict(d)
            d.update(equipo.a_dict())
    puestas = b.setdefault("proteccion_puesta", {})
    sueltas = b.setdefault("proteccion_encima", [])
    sueltas.extend(a.pop("proteccion_encima", []))
    for zona, pieza in a.pop("proteccion_puesta", {}).items():
        if zona in puestas:
            sueltas.append(puestas[zona])
        puestas[zona] = pieza
    a.update(proteccion_puesta={}, proteccion_encima=[], blindaje=0.)
    b["blindaje"] = sum(x["estado"] for x in puestas.values())


def _fusion(a, b):
    """Conserva cada aportación una vez y vincula la nueva ficha a su propio cuerpo."""
    destino = b.get("ciclo_vida", {}).get("jugador", {})
    if not destino.get("id"):
        return
    prendas, base, total = {}, 0., 0.
    for d in (a, b):
        cuerpo = d.get("ciclo_vida", {}).get("jugador", {})
        r = cuerpo.get(PP.FUSION)
        if (not isinstance(r, dict) or r.get("v") != 1 or not cuerpo.get("id")
                or r.get("persona") != cuerpo["id"] or not PP.numero(r.get("blindaje"))
                or r["blindaje"] <= 0 or not isinstance(r.get("prendas"), dict)):
            continue
        aportado = 0.
        for k, valor in r["prendas"].items():
            if PP.numero(valor) and valor > 0:
                prendas[k] = max(prendas.get(k, 0.), valor)
                aportado += valor
        base = max(base, r["blindaje"] - aportado)
        total = max(total, r["blindaje"])
    valor = max(total, base + sum(prendas.values()))
    if PP.numero(valor) and valor > 0:
        destino[PP.FUSION] = dict(v=1, persona=destino["id"], blindaje=valor, prendas=prendas,
                                  infinito=valor >= PP.TOPE_BLINDAJE)


def _ropa(a, b):
    # El vestuario es un catálogo de modelos desbloqueados. No se pierden los del otro cuerpo.
    v = b.setdefault("vestuario", {})
    for d in (b, a):
        for grupo, puesta in (("prendas", [d.get("ropa")]), ("calzado", [d.get("calzado")]),
                              ("complementos", list(d.get("accesorios", {}).values()))):
            lista = v.setdefault(grupo, [])
            for nombre in list(d.get("vestuario", {}).get(grupo, ())) + puesta:
                if nombre and nombre not in lista:
                    lista.append(nombre)
    for k in ("ropa", "calzado"):
        if a.get(k):
            b[k] = a[k]
    b.setdefault("accesorios", {}).update(a.get("accesorios", {}))
    b.setdefault("calzado_gasto", {}).update(a.get("calzado_gasto", {}))
    mascaras = b.setdefault("mascaras_tienes", {})
    for k, usos in a.get("mascaras_tienes", {}).items():
        mascaras[k] = mascaras.get(k, 0.) + usos
    a["mascaras_tienes"] = {}
    if a.get("mascaras_puesta"):
        b["mascaras_puesta"], a["mascaras_puesta"] = a["mascaras_puesta"], ""
    origen, destino = a.get("equipo_especial", {}), b.setdefault("equipo_especial", {})
    for k in ("mascara_gas", "tapones_oidos"):
        if origen.pop(k, False):
            destino[k] = True
    # Un solo traje por cuerpo. Si los dos lo tienen, intercambiarlos conserva ambas baterías.
    if "traje_sigilo" in origen:
        traje = origen.pop("traje_sigilo")
        if "traje_sigilo" in destino:
            origen["traje_sigilo"] = destino["traje_sigilo"]
        destino["traje_sigilo"] = traje


def _joyas(a, b):
    # El contador de piezas es por persona. Resolver choques sin volver a regalar lo ya entregado.
    ja, jb = a.get("joyeria", {}), b.setdefault("joyeria", {})
    for k, gramos in ja.pop("metales", {}).items():
        metales = jb.setdefault("metales", {})
        metales[k] = metales.get(k, 0) + gramos
    clases = ("piezas", "piedras")
    ocupados = {x["uid"] for k in clases for x in jb.get(k, [])}
    # Una pieza robada podría recuperarse. Un regalo ya no pertenece al viajero.
    for d in (a, b):
        ocupados.update(x.get("uid") for lote in d.get("jp_regaladas", {}).values() for x in lote)
        ocupados.update(x["pieza"].get("uid") for x in d.get("jp_robadas", []))
    ids = ocupados | {x["uid"] for k in clases for x in ja.get(k, [])}
    n = max(ja.get("n", 0), jb.get("n", 0), max((i for i in ids if type(i) is int), default=0))
    nuevos = {}
    for k in clases:
        for x in ja.pop(k, []):
            uid = x["uid"]
            if uid in ocupados:
                n += 1
                x["uid"] = n
            ocupados.add(x["uid"])
            if k == "piezas":
                nuevos[uid] = x["uid"]
            jb.setdefault(k, []).append(x)
    jb["n"] = n
    for sitio, uid in a.get("jp_puestas", {}).items():
        if uid in nuevos:
            b.setdefault("jp_puestas", {})[sitio] = nuevos[uid]
    a["jp_puestas"] = {}


def mover(origen, destino):
    if origen is destino:
        return
    _armas(origen, destino)
    _armadura(origen, destino)
    _fusion(origen, destino)
    _ropa(origen, destino)
    _joyas(origen, destino)
