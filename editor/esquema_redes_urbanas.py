"""Valores de las redes y los recorridos de mantenimiento."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    titulo = tr("Redes de agua, energía y comunicaciones")
    campos = [dict(k="id", e=tr("Identificador"), t="texto", req=True, defecto="reglas",
                   ayuda=tr("Usa reglas como identificador."))]
    for k, nombre, valor in (
        ("demanda", tr("Demanda de la red eléctrica"), 45),
        ("entre_cortes", tr("Días entre averías"), 7),
        ("investigar", tr("Coste de los planos de suministro propio"), 300),
        ("radio", tr("Distancia de servicio en metros"), 8),
        ("paga", tr("Paga por revisión"), 35),
    ):
        campos.append(dict(k=k, e=nombre, t="entero", minimo=1, maximo=10000, defecto=valor, ayuda=nombre))
    esquemas["ajuste_redes"] = dict(titulo=titulo, campos=campos)
    secciones.append(("redes_urbanas", titulo, "ajuste_redes"))
