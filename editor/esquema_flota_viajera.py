"""Prestaciones y precio de las aeronaves de viaje."""
from juego.i18n import tr
from juego.modelos_viajeros import LIMITES


def agregar(esquemas, secciones):
    titulo = tr("Flota de viaje entre épocas")
    campos = [
        dict(k="id", e=tr("Identificador"), t="texto", req=True,
             ayuda=tr("Conserva el identificador del modelo para que lo reconozcan las partidas guardadas.")),
        dict(k="nombre", e=tr("Nombre"), t="texto", req=True),
        dict(k="desc", e=tr("Descripción"), t="texto", req=True),
    ]
    for k, nombre, minimo, defecto in (
            ("plazas", tr("Plazas a bordo"), 1, 2),
            ("vel_max", tr("Velocidad máxima en metros por segundo"), 1, 50),
            ("acel", tr("Aceleración del aparato"), 1, 10),
            ("freno", tr("Frenada del aparato"), 1, 12),
            ("salud", tr("Resistencia de la aeronave"), 1, 200),
            ("deposito", tr("Capacidad del depósito"), 1, 300),
            ("precio", tr("Precio de compra en euros"), 1, 90000),
            ("valor_real_euros", tr("Valor de conversión en euros"), 1, 190000),
            ("crucero", tr("Crucero en kilómetros por hora"), 40, 180),
            ("alt_crucero", tr("Altitud de crucero en metros, hasta el techo"), 100, 500),
            ("techo", tr("Techo en metros"), 200, 1200),
            ("autonomia", tr("Autonomía del aparato en kilómetros"), 20, 320),
            ("ascenso", tr("Ascenso en metros por segundo"), 2, 10),
            ("tono", tr("Tono del motor en porcentaje"), 40, 100)):
        campos.append(dict(k=k, e=nombre, t="entero", minimo=minimo, maximo=LIMITES[k], req=True, defecto=defecto))
    esquemas["aparato_viajero"] = dict(titulo=titulo, campos=campos)
    secciones.append(("flota_viajera", titulo, "aparato_viajero"))
