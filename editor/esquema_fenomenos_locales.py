"""Duración y consecuencias de cada alerta."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    titulo = tr("Riesgos naturales")
    campos = [
        dict(k="id", e=tr("Fenómeno"), t="texto", req=True,
             ayuda=tr("Usa la clave de un fenómeno existente.")),
        dict(k="nombre", e=tr("Nombre"), t="texto", req=True,
             ayuda=tr("Nombre del aviso hablado.")),
        dict(k="corte", e=tr("Servicio interrumpido"), t="opcion", req=True, ops=[
            ("ninguno", tr("Ninguno")), ("agua", tr("Agua")), ("luz", tr("Electricidad")),
            ("ambos", tr("Agua y electricidad"))],
             ayuda=tr("La red privada sigue disponible.")),
    ]
    for k, texto, minimo, maximo, inicial in (
        ("duracion", tr("Días o turnos de alerta"), 1, 365, 3),
        ("perdida", tr("Pérdida de hábitat en puntos"), 0, 100, 8),
        ("cosecha", tr("Pérdida de provisiones en puntos"), 0, 100, 20),
    ):
        campos.append(dict(k=k, e=texto, t="entero", req=True, minimo=minimo, maximo=maximo, defecto=inicial, ayuda=texto))
    esquemas["riesgo_natural"] = dict(titulo=titulo, campos=campos)
    secciones.append(("fenomenos_locales", titulo, "riesgo_natural"))
