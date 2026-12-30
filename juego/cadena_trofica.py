"""Poblaciones del cielo y del suelo. Cada mapa y cada capítulo lleva su propio calendario."""
from . import almacen_industrial, catalogo_fauna as catalogo, estado_redes as ER
from .i18n import tr


def activa(p):
    return ER.disponible(p) and getattr(p.cfg, "v", p.cfg).get("fauna_viva", True)


def estado(p, anio=None):
    return almacen_industrial.zona(p, anio).setdefault("cadena", {"poblaciones": {}})


def especies(p, anio=None):
    fecha = ER.era(p) if anio is None else anio
    mar = anio is None and p.mundo.tipo == "mar"
    for f in catalogo.especies(p):
        if f["cupo"] and f["desde"] <= fecha <= f["hasta"]:
            if mar and f["ambiente"] != "mar" and f["id"] != "ave_antigua":
                continue
            if not mar and f["ambiente"] == "mar":
                continue
            yield f


def aves(p, noche):
    sonidos = []
    for f in especies(p):
        if f["grupo"] != "aire" or not cantidad(p, f):
            continue
        if f["id"] == "lechuza" and noche:
            sonidos.append("buho")
        elif f["id"] != "lechuza" and not noche:
            sonidos.append(catalogo.sonido(f))
    return sonidos


def cantidad(p, f, anio=None):
    n = estado(p, anio)["poblaciones"].get(f["id"], f["cupo"])
    return min(f["cupo"], max(0, n)) if type(n) is int else 0


def turno(p, anio=None):
    if not activa(p):
        return
    d = estado(p, anio)
    hoy = p.dia if anio is None else almacen_industrial.zona(p, anio).get("servicios", {}).get("turno", 0)
    if d.get("ultimo", -1) >= hoy:
        return
    fichas = {f["id"]: f for f in especies(p, anio)}
    n = {k: cantidad(p, f, anio) for k, f in fichas.items()}
    # Un salto en el calendario no debe simular miles de jornadas al despertar.
    for dia in range(max(d.get("ultimo", hoy - 1) + 1, hoy - 29), hoy + 1):
        comidas = {}
        for k, f in fichas.items():
            presas = [i for i in f.get("presas", ()) if i in fichas]
            if not presas:
                continue
            aptas = [i for i in presas if n[i] > 1]
            if not n[k]:
                # Puede volver un depredador de otra parcela si encuentra alimento.
                if aptas and dia % 3 == 0:
                    n[k] = 1
                continue
            if not aptas:
                n[k] -= 1
                continue
            presa = aptas[dia % len(aptas)]
            tomas = min(n[presa] - 1, 1 + n[k] // 10)
            n[presa] -= tomas
            comidas[k] = [presa, tomas]
        # El suelo fértil y las flores sostienen a los insectos y viceversa.
        suelo = n.get("lombriz", 0) // 12
        polen = (n.get("abeja", 0) + n.get("mariposa", 0)) // 10
        plaga = sum(n.get(i, 0) for i in ("oruga", "pulgon", "langosta_campo")) // 15
        for k, f in fichas.items():
            if f.get("presas") and k not in comidas and any(i in fichas for i in f["presas"]):
                continue
            cambio = max(1, f["cupo"] // 20)
            if f["grupo"] == "planta":
                # Las flores reciben polen, los helechos se reproducen por esporas y las
                # plantas carnívoras también aprovechan las presas de esta jornada.
                cambio = suelo - plaga + (polen if k == "planta_flor" else 2)
                if k in comidas:
                    cambio += comidas[k][1]
            elif k in ("abeja", "mariposa", "pulgon", "oruga", "langosta_campo"):
                cambio = min(cambio, (n.get("planta_flor", 0) + n.get("helecho_abierto", 0)) // 12 - 1)
                if k in ("pulgon", "oruga", "langosta_campo"):
                    cambio = min(cambio, 13 - plaga)
            # La pequeña fauna vuelve de las parcelas vecinas. No repuebla especies de las reservas.
            n[k] = min(f["cupo"], max(0, n[k] + cambio))
    d.update(ultimo=hoy, poblaciones=n, comidas=comidas, suelo=suelo, polen=polen, plaga=plaga)


def cultivo(p):
    """Modificador de salud de la parcela, dentro del grado de sanidad elegido."""
    if not activa(p):
        return 0
    d = ER.zona(p, crear=False).get("cadena", {})
    saldo = d.get("suelo", 0) + d.get("polen", 0) - d.get("plaga", 0)
    return max(-2, min(2, saldo / 5))


def balance(p, anio=None):
    d = estado(p, anio)
    if "ultimo" not in d:
        return tr("El primer recuento de alimentación se hará al terminar el día o el turno.")
    return tr("Aireación por lombrices, {s}. Polinización, {p}. Presión de las plagas, {n}.").format(
        s=d["suelo"], p=d["polen"], n=d["plaga"])


def detalle(p, f, anio=None):
    n = cantidad(p, f, anio)
    texto = tr("Población local, {n}. Capacidad del hábitat, {c}.").format(n=n, c=f["cupo"])
    comida = estado(p, anio).get("comidas", {}).get(f["id"])
    if comida and (presa := catalogo.ficha(p, comida[0])):
        texto += " " + tr("Última presa, {nombre}. Cantidad consumida, {n}.").format(nombre=presa["nombre"], n=comida[1])
    elif f.get("presas"):
        nombres = [tr(x["nombre"]) for x in especies(p, anio) if x["id"] in f["presas"]]
        if nombres:
            texto += " " + tr("Se alimenta de estas especies. {lista}.").format(lista=", ".join(nombres))
    if f["grupo"] == "planta" or f["id"] in ("abeja", "mariposa", "lombriz"):
        texto += " " + balance(p, anio)
    return texto


def temas(p, anio=None):
    if not activa(p) or (anio is None and p.mundo.tipo in ("interior", "recinto")):
        return
    for f in especies(p, anio):
        if cantidad(p, f, anio):
            yield dict(id="fauna_" + f["id"], nombre=tr(f["nombre"]), detalle=detalle(p, f, anio),
                       tipo="terreno" if f["grupo"] == "planta" else "fauna", sonido=catalogo.sonido(f))
