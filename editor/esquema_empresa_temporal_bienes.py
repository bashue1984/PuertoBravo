"""Valoración de inmuebles y recursos finitos de fabricación."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    grupos = (
        ("patrimonio_epocas", tr("Patrimonio entre épocas"), (
            ("anio_pasado", tr("Año del pasado"), 1, 9999),
            ("anio_presente", tr("Año del presente"), 1, 9999),
            ("precio_edificio", tr("Precio de edificios sin valoración nativa"), 1, 1000000000),
            ("precio_monumento", tr("Precio de monumentos sin valoración nativa"), 1, 1000000000),
            ("historial_recibos", tr("Recibos recientes conservados"), 1, 1000),
        )),
        ("fabricacion_vehiculos", tr("Fabricación de vehículos"), (
            ("componentes_por_cien_kg", tr("Componentes por cien kilos"), 1, 1000000),
            ("coste_pct", tr("Porcentaje del valor para fabricar"), 1, 10000),
            ("horas", tr("Horas por vehículo"), 1, 10000),
            ("masa_minima", tr("Masa de modelos sin dato"), 1, 1000000),
            ("precio_minimo", tr("Valor de modelos sin precio"), 1, 1000000000),
        )),
    )
    for clave, titulo, numeros in grupos:
        campos = [dict(k="id", e=tr("Identificador"), t="texto", req=True)]
        campos += [dict(k=k, e=nombre, t="entero", minimo=minimo, maximo=maximo, req=True)
                   for k, nombre, minimo, maximo in numeros]
        if clave == "patrimonio_epocas":
            campos.append(dict(k="tipos_excluidos", e=tr("Tipos que no son inmuebles"), t="textos"))
        esquemas[clave] = {"titulo": titulo, "resumen": lambda d: d.get("id", ""), "campos": campos}
        secciones.append((clave, titulo, clave))
