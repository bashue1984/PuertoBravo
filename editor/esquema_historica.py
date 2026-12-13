"""Formulario de las vidas y familias históricas."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    esquemas["historica"] = {
        "titulo": tr("Vidas y familia de 1929"),
        "resumen": lambda d: d.get("id", ""),
        "campos": [
            dict(k="id", e=tr("Identificador"), t="texto", req=True),
            dict(k="edad", e=tr("Edad inicial de la persona histórica"), t="entero", minimo=18, maximo=1000000),
            dict(k="dias_obra", e=tr("Días de construcción"), t="entero", minimo=0, maximo=1000000),
            dict(k="precio_obra", e=tr("Precio de la construcción"), t="entero", minimo=0, maximo=1000000),
            dict(k="dias_gestacion", e=tr("Días de gestación"), t="entero", minimo=0, maximo=1000000),
            dict(k="afinidad_cita", e=tr("Afinidad por paseo"), t="entero", minimo=0, maximo=100),
            dict(k="afinidad_pareja", e=tr("Afinidad para acordar una pareja"), t="entero", minimo=70, maximo=100),
            dict(k="minutos_cita", e=tr("Minutos por paseo"), t="entero", minimo=0, maximo=1000000),
            dict(k="afinidad_inicial", e=tr("Afinidad inicial"), t="entero", minimo=0, maximo=100),
            dict(k="edad_padres_futuro", e=tr("Edad inicial de progenitores sin registro anterior"), t="entero", minimo=18, maximo=1000000),
            dict(k="distancia_lugar", e=tr("Distancia de interacción"), t="entero", minimo=0, maximo=1000000),
            dict(k="nombres_pareja_m", e=tr("Nombres de pareja femenina"), t="textos"),
            dict(k="nombres_pareja_h", e=tr("Nombres de pareja masculina"), t="textos"),
            dict(k="apellidos_pareja", e=tr("Apellidos de la pareja"), t="textos"),
            dict(k="otros_nombres", e=tr("Nombres de los otros progenitores"), t="textos"),
            dict(k="otros_apellidos", e=tr("Apellidos de la otra familia"), t="textos"),
            dict(k="nombres_padres", e=tr("Nombres de progenitores futuros sin registro anterior"), t="textos"),
            dict(k="finales", e=tr("Finales completados que revelan la salida espiritual"), t="textos"),
            dict(k="lugares_hogar", e=tr("Solares familiares históricos"), t="textos"),
            dict(k="lugares_vecinos", e=tr("Casas de la otra familia"), t="textos"),
            dict(k="hospitales", e=tr("Hospitales históricos"), t="textos"),
        ],
    }
    secciones.append(("historica", tr("Vidas y familia de 1929"), "historica"))
