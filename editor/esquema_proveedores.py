"""El coste de contratar y de adquirir cada servicio se configura por separado."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    titulo = tr("Compañías y tarifas locales")
    campos = [dict(k="id", e=tr("Identificador"), t="texto", req=True),
              dict(k="nombre", e=tr("Nombre"), t="texto", req=True)]
    for k, nombre, minimo, defecto in (("desde", tr("Primer año del servicio"), -1000000, 1990),
                                       ("cuota", tr("Cuota básica por treinta días"), 1, 3),
                                       ("compra", tr("Precio de la compañía local"), 1, 10000)):
        campos.append(dict(k=k, e=nombre, t="entero", minimo=minimo, maximo=1000000000, req=True, defecto=defecto))
    esquemas["empresa_servicio"] = dict(titulo=titulo, campos=campos)
    secciones.append(("proveedores", titulo, "empresa_servicio"))
