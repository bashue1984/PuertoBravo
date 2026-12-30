"""Catálogo de unidades, accesorios, tarifas y obras del centro de datos."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    titulo = tr("Almacenamiento y centros de datos")
    esquemas["equipo_datos"] = dict(titulo=titulo, campos=[
        dict(k="id", e=tr("Identificador"), t="texto", req=True,
             ayuda=tr("Conserva los identificadores de serie. En la nube, el prefijo antes del guion bajo identifica a la empresa.")),
        dict(k="tipo", e=tr("Tipo"), t="opcion", req=True, ops=[
            ("unidad", tr("Unidad externa")), ("accesorio", tr("Accesorio")), ("nube", tr("Plan de almacenamiento")),
            ("obra", tr("Obra del centro de datos")), ("alquiler", tr("Alojamiento para vecinos"))]),
        dict(k="nombre", e=tr("Nombre"), t="texto", req=True),
        dict(k="precio", e=tr("Precio"), t="entero", minimo=1, maximo=10000000, req=True,
             ayuda=tr("Coste de compra o cuota de treinta días.")),
        dict(k="kb", e=tr("Capacidad en KB"), t="entero", minimo=0, maximo=10**14, req=True,
             ayuda=tr("En la nube, cero da espacio ilimitado. En accesorios, tamaño del archivo creado.")),
        dict(k="kbps", e=tr("Velocidad en kilobits por segundo"), t="entero", minimo=0, maximo=10**9, req=True,
             ayuda=tr("Usa una velocidad positiva en unidades, planes y bastidores.")),
    ])
    secciones.append(("almacenamiento", titulo, "equipo_datos"))
