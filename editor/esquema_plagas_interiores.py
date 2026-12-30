"""Las plagas usan las especies del catálogo de fauna."""
from juego.i18n import tr


def agregar(esquemas, secciones):
    titulo = tr("Fauna del edificio y de la parcela")
    campos = [dict(k="id", e=tr("Identificador"), t="texto", req=True), dict(k="nombre", e=tr("Nombre"), t="texto", req=True)]
    for clave, etiqueta, defecto, maximo in (
            ("suciedad", tr("Porcentaje de suciedad para que haya plagas"), 60, 100),
            ("dias_polvo", tr("Días sin limpiar hasta que aparezcan plagas en otros edificios"), 4, 365),
            ("dias_servicio", tr("Días entre limpiezas en otros edificios"), 9, 365),
            ("minutos", tr("Minutos para limpiar otros edificios"), 30, 240),
            ("dias_reptil", tr("Días entre visitas de reptiles"), 12, 365),
            ("dias_visita", tr("Días hasta que alguien se ocupe del reptil"), 2, 365),
            ("por_captura", tr("Puntos de plaga que se restan por captura en la parcela"), 10, 100)):
        campos.append(dict(k=clave, e=etiqueta, t="entero", minimo=1, maximo=maximo, defecto=defecto, req=True))
    for clave, etiqueta in (("plagas", tr("Plagas del edificio")), ("camas", tr("Plagas de las camas")),
                            ("reptiles", tr("Reptiles de visita")), ("cultivo", tr("Plagas del cultivo"))):
        campos.append(dict(k=clave, e=etiqueta, t="textos", req=True, ayuda=tr("Un identificador de especie por línea.")))
    esquemas["plagas_interiores"] = dict(titulo=titulo, campos=campos)
    secciones.append(("plagas_interiores", titulo, "plagas_interiores"))
