"""Recreaciones históricas y sus actividades con tiempo y precio explícitos."""
from juego.i18n import tr


def c(k, e, t="texto", **kw):
    return dict(k=k, e=e, t=t, **kw)


def aplicar(esquemas, secciones, tipos):
    if not any(k == "patrimonio" for k, _ in tipos):
        tipos.append(("patrimonio", tr("Patrimonio histórico recreado")))
    esquemas["patrimonio_lugar"] = {
        "titulo": tr("Lugar de patrimonio recreado"),
        "resumen": lambda d: d.get("lugar", ""),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("lugar", tr("Lugar"), "ref", ref="lugar", req=True),
            c("historia", tr("Historia y alcance de la recreación"), "largo", req=True),
        ],
    }
    esquemas["patrimonio_actividad"] = {
        "titulo": tr("Actividad de patrimonio"),
        "resumen": lambda d: d.get("nombre", ""),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("lugar", tr("Lugar"), "ref", ref="lugar", req=True),
            c("nombre", tr("Nombre"), req=True),
            c("ayuda", tr("Ayuda"), "largo", req=True),
            c("texto", tr("Relato al completar"), "largo", req=True),
            c("precio", tr("Precio en euros del juego"), "entero", minimo=0, maximo=1000000, req=True),
            c("minutos", tr("Minutos del mundo"), "entero", minimo=1, maximo=720, req=True),
            c("animo", tr("Ánimo una vez al día"), "entero", minimo=0, maximo=100, req=True),
            c("hora_inicio", tr("Hora de apertura"), "entero", minimo=0, maximo=23, req=True),
            c("hora_fin", tr("Hora de cierre"), "entero", minimo=1, maximo=24, req=True),
        ],
    }
    secciones.extend([
        ("patrimonio_lugares", tr("Lugares de patrimonio"), "patrimonio_lugar"),
        ("patrimonio_actividades", tr("Actividades de patrimonio"), "patrimonio_actividad"),
    ])
