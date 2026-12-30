"""Ecosistemas, costes y población por especie de las rutas de naturaleza."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    titulo = tr("Naturaleza y poblados")
    sendas = [
        ("montana", tr("Montaña")), ("cueva", tr("Cueva")), ("polar", tr("Región polar")),
        ("lago", tr("Lago")), ("estanque", tr("Estanque")), ("volcan", tr("Volcán"))]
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
            ("selva", tr("Selva")), ("rio", tr("Río")), ("costa", tr("Océano"))] + sendas),
        dict(k="producto", e=tr("Recurso obtenido"), t="opcion", req=True, ops=[
            ("observar", tr("Solo observación"))] + [(k, n) for k, n, _ in productos if k != "madera"]),
        dict(k="cupo", e=tr("Población máxima"), t="entero", minimo=1, maximo=10000, req=True),
        dict(k="desde", e=tr("Primera época"), t="entero", minimo=-250000000, maximo=3000, req=True),
        dict(k="hasta", e=tr("Última época"), t="entero", minimo=-250000000, maximo=3000, req=True),
    ])
    campos = [dict(k="id", e=tr("Identificador"), t="texto", req=True, defecto="reglas",
                   ayuda=tr("La primera ficha rige todos los mapas."))]
    for k, nombre, precio in [
            ("tarifa", tr("Pago al poblado por tala selectiva"), 12),
            ("jornal", tr("Jornal de la cuadrilla forestal"), 18),
            ("reserva_coste", tr("Fundar una reserva natural"), 120),
            ("ayuda_poblado", tr("Paga por trabajo comunitario"), 35), *productos]:
        campos.append(dict(k=k, e=nombre, t="entero", req=True, minimo=1, maximo=10000, defecto=precio,
                           ayuda=tr("Importe en euros por turno o unidad.")))
    for k, e, defecto in (
        ("fauna_dano", tr("Daño por ataque animal"), 12),
        ("fauna_radio", tr("Alcance de la fauna en metros"), 20),
        ("fauna_turnos", tr("Turnos de intervención"), 3),
        ("fauna_alimento", tr("Precio del alimento para animales"), 6),
    ):
        campos.append(dict(k=k, e=e, t="entero", req=True, minimo=1, maximo=10000, defecto=defecto, ayuda=e))
    esquemas["senda_local"] = dict(titulo=tr("Senda del hábitat"), campos=[
        dict(k="id", e=tr("Hábitat"), t="opcion", req=True, ops=sendas),
        dict(k="filas", e=tr("Plano de 0 a 3"), t="textos", req=True),
        dict(k="paradas", e=tr("Tres paradas"), t="textos", req=True),
        dict(k="relatos", e=tr("Tres relatos"), t="textos", req=True),
    ])
    campos.append(dict(k="rutas", e=tr("Sendas del entorno"), t="lista", sub="senda_local"))
    campos.append(dict(k="especies", e=tr("Especies por época"), t="lista", sub="especie_local", req=True))
    esquemas["ajuste_ecologia"] = dict(titulo=titulo, campos=campos)
    secciones.append(("ecologia_local", titulo, "ajuste_ecologia"))
