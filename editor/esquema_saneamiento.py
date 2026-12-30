"""Ajustes de los turnos de limpieza y la red de alcantarillado."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    titulo = tr("Saneamiento y limpieza municipal")
    campos = [dict(k="id", e=tr("Identificador"), t="texto", req=True, defecto="reglas",
                   ayuda=tr("Solo se usa el primer registro de ajustes."))]
    for k, nombre, defecto, maximo in (
        ("capacidad", tr("Capacidad de cada cubo y carga máxima por punto"), 6, 100),
        ("acumulacion", tr("Unidades de residuos acumuladas al día"), 2, 100),
        ("minutos", tr("Minutos por uso de la herramienta en un turno"), 5, 120),
        ("paga", tr("Sueldo base por unidad retirada, en euros"), 15, 10000),
        ("radio", tr("Distancia de trabajo a pie, en metros"), 8, 50),
        ("radio_vehiculo", tr("Distancia de trabajo en vehículo, en metros"), 12, 50),
        ("kg_bolsa", tr("Kilos de materia orgánica por bolsa"), 4, 100),
        ("lote_reciclaje", tr("Unidades por lote de reciclaje, incluido un rechazo"), 4, 100),
        ("dias_aridos", tr("Días para triturar escombros limpios"), 2, 365),
    ):
        campos.append(dict(k=k, e=nombre, t="entero", minimo=1, maximo=maximo, defecto=defecto, ayuda=nombre))
    esquemas["ajuste_saneamiento"] = dict(titulo=titulo, campos=campos)
    secciones.append(("saneamiento", titulo, "ajuste_saneamiento"))
    titulo = tr("Productos de limpieza")
    esquemas["producto_limpieza"] = dict(titulo=titulo, campos=[
        dict(k="id", e=tr("Identificador"), t="texto", req=True, ayuda=tr("Una palabra, sin espacios.")),
        dict(k="nombre", e=tr("Nombre"), t="texto", req=True, ayuda=tr("Se lee en la tienda y al usarlo.")),
        dict(k="precio", e=tr("Precio del envase en euros"), t="entero", minimo=1, maximo=10000, defecto=4, ayuda=tr("Se paga al comprar.")),
        dict(k="dosis", e=tr("Usos por envase"), t="entero", minimo=1, maximo=10000, defecto=6, ayuda=tr("Cada tarea gasta un uso.")),
        dict(k="dano", e=tr("Daño del producto"), t="entero", minimo=1, maximo=10000, defecto=8, ayuda=tr("Daño en combate.")),
        dict(k="alcance", e=tr("Alcance del producto"), t="entero", minimo=1, maximo=100, defecto=5, ayuda=tr("Distancia en metros.")),
        dict(k="cadencia", e=tr("Cadencia del producto"), t="entero", minimo=1, maximo=60, defecto=1, ayuda=tr("Segundos entre usos en combate.")),
        dict(k="tareas", e=tr("Tareas"), t="textos", req=True, ayuda=tr("Una por línea. lavar, cocina, polvo, bano, fregar, arma.")),
        dict(k="desc", e=tr("Descripción"), t="texto", req=True, ayuda=tr("Ayuda de F1 en la tienda.")),
    ])
    secciones.append(("productos_limpieza", titulo, "producto_limpieza"))
    titulo = tr("Hacienda municipal y donativos")
    campos = [dict(k="id", e=tr("Identificador"), t="texto", req=True, defecto="municipio",
                   ayuda=tr("Solo se usa el primer registro de ajustes."))]
    for k, nombre, defecto, maximo in (
        ("fiscal", tr("Ingresos fiscales en porcentaje del presupuesto base"), 60, 100),
        ("donativos", tr("Donativos base en porcentaje del presupuesto"), 18, 100),
        ("honradez", tr("Porcentaje adicional con una gestión honrada"), 12, 100),
        ("paz", tr("Porcentaje adicional con pacifismo y honradez"), 10, 100),
        ("variacion", tr("Cambio diario del índice de precios en puntos"), 2, 50),
        ("limite", tr("Desviación máxima del índice de precios"), 20, 50),
        ("aprobacion", tr("Aprobación por financiar obras o donar"), 4, 100),
        ("prestigio", tr("Prestigio por financiar obras o donar"), 2, 100),
    ):
        campos.append(dict(k=k, e=nombre, t="entero", minimo=1, maximo=maximo, defecto=defecto, ayuda=nombre))
    esquemas["ajuste_hacienda_local"] = dict(titulo=titulo, campos=campos)
    secciones.append(("hacienda_local", titulo, "ajuste_hacienda_local"))
