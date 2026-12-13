"""Formularios de reparto eléctrico, envases y muebles portátiles."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    esquemas["oficios_recursos"] = {
        "titulo": tr("Recursos del reparto y la recuperación"),
        "resumen": lambda d: d.get("id", ""),
        "campos": [
            dict(k="id", e=tr("Identificador"), t="texto", req=True),
            dict(k="bateria_kwh", e=tr("Capacidad de batería en kWh"), t="decimal", minimo=0, maximo=1000000),
            dict(k="autonomia_m", e=tr("Autonomía eléctrica en metros"), t="decimal", minimo=0, maximo=1000000),
            dict(k="carga_kw", e=tr("Potencia de recarga en kW"), t="decimal", minimo=0, maximo=1000000),
            dict(k="precio_kwh", e=tr("Precio por kWh"), t="decimal", minimo=0, maximo=1000000),
            dict(k="radio_carga", e=tr("Radio de recarga"), t="decimal", minimo=0, maximo=1000000),
            dict(k="velocidad_reparto", e=tr("Velocidad del reparto"), t="decimal", minimo=0, maximo=1000000),
            dict(k="fianza_envase", e=tr("Fianza por botella"), t="decimal", minimo=0, maximo=1000000),
            dict(k="hora_salida", e=tr("Minuto de salida del reparto"), t="decimal", minimo=0, maximo=1000000),
            dict(k="edad_repartidor", e=tr("Edad inicial del personal de reparto"), t="decimal", minimo=18, maximo=1000000),
            dict(k="reparacion_pct", e=tr("Precio de reparación como porcentaje"), t="decimal", minimo=0, maximo=1000000),
            dict(k="componentes_reparacion", e=tr("Puntos de condición por componente"), t="decimal", minimo=0, maximo=1000000),
            dict(k="minutos_reparacion", e=tr("Minutos por reparación"), t="decimal", minimo=0, maximo=1000000),
            dict(k="modelos_electricos", e=tr("Modelos con batería"), t="textos"),
            dict(k="nombres_reparto", e=tr("Nombres del personal de reparto"), t="textos"),
            dict(k="generos_reparto", e=tr("Géneros del personal de reparto"), t="textos"),
            dict(k="muebles", e=tr("Objetos que son muebles portátiles"), t="textos"),
        ],
    }
    secciones.append(("oficios_recursos", tr("Recursos del reparto y la recuperación"), "oficios_recursos"))
    esquemas["existencia_trapero"]["campos"].append(dict(k="condicion", e=tr("Condición inicial, por ciento"), t="entero", minimo=0, maximo=100))
    if not any(c["k"] == "electrico" for c in esquemas["vehiculo"]["campos"]):
        esquemas["vehiculo"]["campos"].append(dict(k="electrico", e=tr("Motor eléctrico"), t="si_no"))
