"""Ejemplares pagados e inmutables; las noticias en directo siguen su curso."""
import copy
import uuid

from .i18n import tr


def local(p):
    return not p.en_servidor and not p.online_activo() and not p.es_anfitrion() and getattr(p.app, "enlace", None) is None


def _limite():
    from .trucos import AJ
    return max(1, min(100, AJ.entero("periodicos_max")))


def archive(p):
    d = p.tru()
    rows = d.get("periodicos", [])
    valid = []
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, dict) or not isinstance(row.get("titulares"), list):
            continue
        if not isinstance(row.get("dia"), int) or isinstance(row["dia"], bool):
            continue
        if not all(isinstance(t, str) for t in row["titulares"]):
            continue
        # Las copias nativas anteriores solo se añadían después de pagar.
        saved = copy.deepcopy(row)
        saved["pagado"] = True
        valid.append(saved)
    d["periodicos"] = valid[-_limite():]
    return d["periodicos"]


def _generation(p):
    d = p.tru()
    value = d.get("periodico_mundo")
    try:
        value = str(uuid.UUID(str(value)))
    except (ValueError, TypeError, AttributeError):
        value = str(uuid.uuid4())
    d["periodico_mundo"] = value
    return value


def edition(p):
    return _generation(p) + ":" + str(p.dia)


def purchased(p):
    ident = edition(p)
    rows = archive(p)
    existing = next((r for r in rows if r.get("id") == ident and not r.get("historico")), None)
    if existing is None:
        # Evita cobrar otra vez una copia del día comprada antes de esta actualización.
        existing = next((r for r in reversed(rows) if not r.get("id") and not r.get("historico") and r["dia"] == p.dia), None)
        if existing is not None:
            existing["id"] = ident
    return existing


def read(p, row):
    if not local(p) or p.app.partida is not p:
        return False
    titulo = tr("El Faro del {fecha}").format(fecha=row.get("fecha") or p.fecha_txt(row["dia"]))
    if row.get("historico"):
        titulo += tr(". Ejemplar de una partida anterior")
    p.app.decir(titulo + ". " + (" ".join(row["titulares"]) or tr("Sin noticias.")), True)
    return True


def buy(p):
    if not local(p) or p.app.partida is not p or not p.truco("noticias_mundo"):
        return False
    row = purchased(p)
    if row is None:
        from . import trucos_mundo as TM
        from .trucos import AJ
        price = max(0, AJ.entero("periodico_precio"))
        if not p.pagar(price):
            return False
        row = {"id": edition(p), "dia": p.dia, "fecha": p.fecha_txt(), "pagado": True,
               "titulares": copy.deepcopy(TM.periodico_de_hoy(p))}
        p.tru()["periodicos"] = (archive(p) + [row])[-_limite():]
        p.son("pasar_pagina", cat="interfaz")
    return read(p, row)


def carry_over(p, old):
    """Solo desde la opción nativa de conservar: no copia titulares del mundo anterior."""
    data = old.get("trucos", {}) if isinstance(old, dict) else {}
    rows = data.get("periodicos", []) if isinstance(data, dict) else []
    p.tru()["periodicos"] = copy.deepcopy(rows) if isinstance(rows, list) else []
    for row in archive(p):
        row["historico"] = True
    p.tru().pop("periodico_mundo", None)


def shop(p, l, native):
    from .menus import Menu, Opcion
    from .trucos import AJ
    def name():
        return (tr("Leer El Faro de hoy, ya comprado") if purchased(p) else
                tr("Comprar El Faro de hoy: {precio} euros").format(precio=AJ.entero("periodico_precio")))
    menu = Menu(p.app, l.nombre, [
        Opcion(name, lambda: buy(p), ayuda=tr("Pagas una sola vez por la edición de cada fecha. El ejemplar conserva las noticias de la primera compra; releerlo es gratis aunque después cambien las noticias en directo.")),
        Opcion(tr("Mirar la portada"), lambda: native(p, l), ayuda=tr("El titular grande del día, como siempre.")),
        Opcion(tr("Volver"), lambda: p.app.cerrar(menu), ayuda=tr("Sales del quiosco."))])
    p.app.abrir(menu)


def archive_options(p, Opcion):
    result = []
    for row in reversed(archive(p)):
        name = tr("El Faro del {fecha}").format(fecha=row.get("fecha") or p.fecha_txt(row["dia"]))
        if row.get("historico"):
            name += tr(". Ejemplar de una partida anterior")
        result.append(Opcion(name, lambda r=copy.deepcopy(row): read(p, r),
                             ayuda=tr("Relee gratis este ejemplar comprado. Conserva sus titulares originales.")))
    return result
