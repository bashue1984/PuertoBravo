"""Museos y recintos de conservación del municipio."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    titulo = tr("Museos y parques de fauna")
    esquemas["muestra_visitable"] = dict(titulo=tr("Parada de la colección"), campos=[
        dict(k="id", e=tr("Identificador"), t="texto", req=True,
             ayuda=tr("Código del vehículo, especie o pieza. Usa un código distinto para cada parada.")),
        dict(k="nombre", e=tr("Nombre"), t="texto", req=True),
        dict(k="sonido", e=tr("Sonido de la muestra"), t="texto", req=True),
        dict(k="texto", e=tr("Texto de la audioguía"), t="texto", req=True),
        dict(k="pista", e=tr("Pista del concurso"), t="texto", req=True),
    ])
    esquemas["coleccion_local"] = dict(titulo=titulo, campos=[
        dict(k="id", e=tr("Identificador"), t="texto", req=True,
             ayuda=tr("Mantén el código del centro para conservar su posición en el mapa.")),
        dict(k="nombre", e=tr("Nombre"), t="texto", req=True),
        dict(k="guia", e=tr("Guía del centro"), t="texto", req=True),
        dict(k="filas", e=tr("Plano de 0 a 4"), t="textos", req=True),
        dict(k="paga", e=tr("Pago por turno o concurso"), t="entero", req=True, minimo=1, maximo=10000),
        dict(k="muestras", e=tr("Cuatro paradas"), t="lista", sub="muestra_visitable", req=True),
    ])
    secciones.append(("colecciones_vivas", titulo, "coleccion_local"))
