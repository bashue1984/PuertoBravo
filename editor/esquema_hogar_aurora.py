"""Rutas de regreso de la flota y turnos de alumbrado."""
from juego.i18n import tr


def agregar(esquemas, secciones):
    for clave, titulo in (("hogar_aurora", tr("Distritos de Aurora")), ("alumbrado", tr("Alumbrado de las calles"))):
        campos = [dict(k="id", e=tr("Identificador"), t="texto", req=True),
                  dict(k="nombre", e=tr("Nombre"), t="texto", req=True)]
        if clave == "hogar_aurora":
            for k, texto in (("mision", tr("Objetivo de la misión")), ("hecho", tr("Al completar el objetivo")),
                             ("vida", tr("Después del regreso")), ("tripulante", tr("Residente de la zona"))):
                campos.append(dict(k=k, e=texto, t="texto", req=True))
            campos.extend([
                dict(k="filas", e=tr("Calles del distrito"), t="textos", req=True,
                     ayuda=tr("Una línea por fila. Sitúa la entrada 0 y los puntos del 1 al 4. Punto para el suelo y almohadilla para las paredes.")),
                dict(k="paradas", e=tr("Cuatro paradas"), t="textos", req=True,
                     ayuda=tr("En orden, objetivo, recarga, taller y salida. Todas deben ser accesibles.")),
                dict(k="enemigos", e=tr("Patrulla"), t="entero", minimo=1, maximo=3, defecto=3, req=True,
                     ayuda=tr("Uno para humanos, dos para la Flota Sable y tres para ambos."))
            ])
        else:
            for k, texto, minimo, maximo, valor in (
                    ("desde", tr("Primer año"), -300000, 9999, 1880), ("amanecer", tr("Hora de apagado"), 0, 11, 6),
                    ("anochecer", tr("Hora de encendido"), 12, 23, 18), ("paga", tr("Paga por punto"), 0, 500, 8)):
                campos.append(dict(k=k, e=texto, t="entero", minimo=minimo, maximo=maximo, defecto=valor, req=True))
        esquemas[clave] = dict(titulo=titulo, campos=campos)
        secciones.append((clave, titulo, clave))
