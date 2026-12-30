"""Depósitos de cada época y coste de los turnos."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    titulo = tr("Yacimientos y reservas no renovables")
    campos = [dict(k="id", e=tr("Identificador"), t="texto", req=True, ayuda=tr("Clave del almacén industrial.")),
              dict(k="nombre", e=tr("Nombre"), t="texto", req=True, ayuda=tr("Se anuncia en el menú de recursos.")),
              dict(k="sitio", e=tr("Instalación"), t="opcion", req=True,
                   ops=[("cantera", tr("Cantera")), ("pozo_mina", tr("Mina")), ("plataforma", tr("Plataforma"))],
                   ayuda=tr("Punto de trabajo en el mapa."))]
    for k, nombre, inicial, minimo in (
        ("desde", tr("Primer año de explotación"), 1850, -1000000),
        ("reserva", tr("Unidades disponibles al comenzar"), 1000, 1),
        ("tanda", tr("Unidades por turno"), 10, 1),
        ("precio", tr("Precio de venta por unidad"), 12, 1),
        ("demanda", tr("Consumo diario de la localidad"), 0, 0),
    ):
        campos.append(dict(k=k, e=nombre, t="entero", minimo=minimo, maximo=1000000, defecto=inicial, req=True, ayuda=nombre))
    esquemas["recurso_minero"] = dict(titulo=titulo, campos=campos)
    secciones.append(("recursos_mineros", titulo, "recurso_minero"))
