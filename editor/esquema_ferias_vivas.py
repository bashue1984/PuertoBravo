"""Recintos, compañías de gira, encuentros y pruebas de tres pasos."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    titulo = tr("Parques, ferias y circos")
    nombre = dict(k="nombre", e=tr("Nombre"), t="texto", req=True)
    esquemas["atraccion_ferial"] = dict(titulo=tr("Atracción o taller"), campos=[
        nombre.copy(),
        dict(k="modo", e=tr("Tipo de prueba"), t="opcion", req=True, ops=[
            ("paseo", tr("Paseo libre")),
            ("punteria", tr("Apuntar al blanco")),
            ("equilibrio", tr("Compensar el giro")),
            ("memoria", tr("Recordar la serie"))]),
        dict(k="escenas", e=tr("Tres escenas"), t="textos", req=True),
        dict(k="sonidos", e=tr("Un sonido por escena"), t="textos", req=True),
    ])
    campos = [
        dict(k="id", e=tr("Identificador"), t="texto", req=True,
             ayuda=tr("Usa la clave de un recinto existente.")),
        nombre,
        dict(k="equipo", e=tr("Presentación del personal"), t="texto", req=True),
        dict(k="puesto", e=tr("Comida de la caseta"), t="texto", req=True),
        dict(k="oficio", e=tr("Turno de apoyo"), t="texto", req=True),
        dict(k="recuerdo", e=tr("Recuerdo de la visita"), t="texto", req=True),
        dict(k="atracciones", e=tr("Atracciones y talleres"), t="lista", sub="atraccion_ferial", req=True),
    ]
    for k, etiqueta, v in [
        ("precio", tr("Precio por ficha"), 3),
        ("paga", tr("Sueldo del turno"), 20),
        ("raciones", tr("Existencias diarias del puesto"), 10),
        ("premio", tr("Cupones por recuerdo"), 4),
    ]:
        campos.append(dict(k=k, e=etiqueta, t="entero", req=True, minimo=1, maximo=1000, defecto=v))
    esquemas["recinto_ferial"] = dict(titulo=titulo, campos=campos)
    secciones.append(("ferias_vivas", titulo, "recinto_ferial"))
