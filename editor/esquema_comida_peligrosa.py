"""Parámetros de comida arrojadiza y efectos ficticios."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    esquemas["comida_peligrosa"] = {
        "titulo": tr("Comida arrojadiza y envenenamiento ficticio"),
        "resumen": lambda d: d.get("id", ""),
        "campos": [
            dict(k="id", e=tr("Identificador"), t="texto", req=True),
            dict(k="precio_alterar", e=tr("Precio por ración envenenada"), t="entero", minimo=0, maximo=100000),
            dict(k="alcance", e=tr("Alcance del lanzamiento"), t="decimal", minimo=.01, maximo=100000),
            dict(k="velocidad", e=tr("Velocidad de la ración"), t="decimal", minimo=.01, maximo=100000),
            dict(k="cadencia", e=tr("Pausa entre lanzamientos"), t="decimal", minimo=.01, maximo=100000),
            dict(k="radio_impacto", e=tr("Radio del impacto"), t="decimal", minimo=.01, maximo=100000),
            dict(k="precision", e=tr("Probabilidad de acertar"), t="decimal", minimo=0, maximo=1),
            dict(k="aceptacion", e=tr("Probabilidad de aceptar comida sin sospechas"), t="decimal", minimo=0, maximo=1),
            dict(k="minutos_comer", e=tr("Minutos hasta consumir la ración"), t="decimal", minimo=.01, maximo=100000),
            dict(k="minutos_efecto", e=tr("Minutos antes del efecto al comer"), t="decimal", minimo=.01, maximo=100000),
            dict(k="minutos_enjambre", e=tr("Minutos antes del enjambre"), t="decimal", minimo=.01, maximo=100000),
            dict(k="duracion", e=tr("Duración máxima del efecto"), t="decimal", minimo=.01, maximo=100000),
            dict(k="dano_minuto", e=tr("Daño por minuto"), t="decimal", minimo=.01, maximo=100000),
            dict(k="radio_testigos", e=tr("Distancia para aprender de lo observado"), t="decimal", minimo=.01, maximo=100000),
        ],
    }
    secciones.append(("comida_peligrosa", tr("Comida arrojadiza y envenenamiento ficticio"), "comida_peligrosa"))
