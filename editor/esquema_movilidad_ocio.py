"""Ayudas, instalaciones y servicios públicos configurables."""
from juego.i18n import tr


def c(k, e, t="texto", **kw):
    return dict(k=k, e=tr(e), t=t, **kw)


def aplicar(esquemas, secciones, tipos):
    esquemas["ayuda_movilidad"] = dict(titulo=tr("Ayuda de movilidad"), resumen=lambda d: d.get("nombre", d.get("id", "")),
        campos=[c("id", "Identificador", req=True), c("nombre", "Nombre", req=True),
                c("tipo", "Tipo", "opcion", req=True, ops=[("baston", tr("Bastón")), ("manual", tr("Silla manual")), ("motor", tr("Silla motorizada"))]),
                c("precio", "Precio", "entero", minimo=0), c("alivio", "Alivio de la limitación", "decimal", minimo=0, maximo=1),
                c("velocidad", "Factor de velocidad", "decimal", minimo=.1, maximo=1.5),
                c("existencias", "Existencias por día", "entero", minimo=0, maximo=10000),
                c("autonomia_minutos", "Autonomía en minutos de marcha", "decimal", minimo=1),
                c("carga_minutos", "Minutos de recarga", "decimal", minimo=1, maximo=1440),
                c("carga_precio", "Precio de recarga", "entero", minimo=0),
                c("esfuerzo", "Esfuerzo por segundo", "decimal", minimo=0),
                c("factor_npc_max", "Movilidad máxima para elegir esta ayuda", "decimal", minimo=.05, maximo=1)])
    esquemas["cafeteria"] = dict(titulo=tr("Cafetería anexa"), resumen=lambda d: d.get("id", ""),
        campos=[c("id", "Identificador", req=True), c("tipos", "Tipos de local", "textos", req=True),
                c("productos", "Productos", "textos", req=True),
                c("existencias", "Existencias iniciales", "entero", minimo=0),
                c("reposicion", "Reposición diaria", "entero", minimo=0)])
    esquemas["instalacion_ocio"] = dict(titulo=tr("Instalación de ocio"), resumen=lambda d: d.get("nombre", d.get("id", "")),
        campos=[c("id", "Identificador", req=True), c("nombre", "Nombre", req=True),
                c("tipos", "Tipos de local", "textos", req=True), c("ayuda", "Ayuda", "largo"),
                c("minutos", "Duración en minutos", "decimal", minimo=1, maximo=180),
                c("precio", "Precio", "entero", minimo=0), c("forma", "Mejora de forma física", "decimal", minimo=0, maximo=10),
                c("animo", "Mejora del ánimo", "decimal", minimo=0, maximo=10), c("piscina", "Actividad de piscina", "si_no")])
    esquemas["servicio_mayores"] = dict(titulo=tr("Servicios para mayores"), resumen=lambda d: d.get("id", ""),
        campos=[c("id", "Identificador", req=True), c("pendientes_max", "Pedidos simultáneos", "entero", minimo=1, maximo=1000),
                c("transporte_metros_minuto", "Metros de transporte por minuto", "decimal", minimo=1),
                c("reparto_metros_minuto", "Metros de reparto por minuto", "decimal", minimo=1),
                c("viaje_base", "Coste básico del viaje", "entero", minimo=0),
                c("comida_reparto", "Coste básico del reparto", "entero", minimo=0),
                c("transporte_minimo_metros", "Trayecto mínimo de transporte", "decimal", minimo=0)])
    esquemas["ajuste_movimiento"] = dict(titulo=tr("Ritmos del movimiento"), resumen=lambda d: d.get("id", ""),
        campos=[c("id", "Identificador", req=True)] + [
            c(k, e, "decimal", minimo=.001, maximo=1000) for k, e in (
                ("nado_aceleracion", "Aceleración al nadar"), ("nado_freno", "Frenada al nadar"),
                ("nado_inercia", "Desaceleración al dejar de nadar"), ("vuelo_aceleracion", "Aceleración del vuelo personal"),
                ("vuelo_freno", "Frenada del vuelo personal"), ("vuelo_inercia", "Desaceleración del vuelo personal"))] +
            [c("pulso_segundos", "Segundos de una pulsación manual", "decimal", minimo=.001, maximo=.1)])
    for clave, titulo, esquema in (
            ("ajuste_movimiento", tr("Ritmos del movimiento"), "ajuste_movimiento"),
            ("ayudas_movilidad", tr("Ayudas de movilidad"), "ayuda_movilidad"),
            ("cafeterias", tr("Cafeterías"), "cafeteria"),
            ("instalaciones_ocio", tr("Piscinas y equipos"), "instalacion_ocio"),
            ("servicios_mayores", tr("Servicios para mayores"), "servicio_mayores")):
        if not any(k == clave for k, _, _ in secciones):
            secciones.append((clave, titulo, esquema))
    if not any(k == "centro_ocio" for k, _ in tipos):
        tipos.append(("centro_ocio", tr("Centro de ocio")))
