"""Ecosistemas, costes y población por especie de las rutas de naturaleza."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    titulo = tr("Naturaleza y poblados")
    productos = [
        ("madera", tr("Madera del bosque"), 6),
        ("fibra", tr("Fibra vegetal"), 4),
        ("pescado", tr("Pescado de la zona"), 4),
        ("carne_caza", tr("Carne de caza"), 8),
        ("aceite_ballena", tr("Aceite de ballena"), 14),
    ]
    esquemas["especie_local"] = dict(titulo=tr("Especie del entorno"), campos=[
        dict(k="id", e=tr("Identificador"), t="texto", req=True),
        dict(k="nombre", e=tr("Nombre"), t="texto", req=True),
        dict(k="habitat", e=tr("Hábitat"), t="opcion", req=True, ops=[
            ("selva", tr("Selva")), ("rio", tr("Río")), ("costa", tr("Océano"))]),
        dict(k="producto", e=tr("Recurso obtenido"), t="opcion", req=True, ops=[
            ("observar", tr("Solo observación"))] + [(k, n) for k, n, _ in productos if k != "madera"]),
        dict(k="cupo", e=tr("Población máxima"), t="entero", minimo=1, maximo=10000, req=True),
        dict(k="desde", e=tr("Primera época"), t="entero", minimo=-5000000, maximo=3000, req=True),
        dict(k="hasta", e=tr("Última época"), t="entero", minimo=-5000000, maximo=3000, req=True),
    ])
    campos = [dict(k="id", e=tr("Identificador"), t="texto", req=True, defecto="reglas",
                   ayuda=tr("La primera ficha rige todos los mapas."))]
    for k, nombre, precio in [
            ("tarifa", tr("Pago al poblado por tala selectiva"), 12),
            ("jornal", tr("Jornal de la cuadrilla forestal"), 18), *productos]:
        campos.append(dict(k=k, e=nombre, t="entero", req=True, minimo=1, maximo=10000, defecto=precio,
                           ayuda=tr("Importe en euros por turno o unidad.")))
    campos.append(dict(k="especies", e=tr("Especies por época"), t="lista", sub="especie_local", req=True))
    esquemas["ajuste_ecologia"] = dict(titulo=titulo, campos=campos)
    secciones.append(("ecologia_local", titulo, "ajuste_ecologia"))
