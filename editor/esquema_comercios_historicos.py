"""Servicios de comida y compras de las recreaciones históricas."""
from juego.i18n import tr


def c(k, e, t="texto", **kw):
    return dict(k=k, e=e, t=t, **kw)


def aplicar(esquemas, secciones):
    esquemas["comercio_historico"] = {
        "titulo": tr("Servicio de un comercio histórico"),
        "resumen": lambda d: d.get("nombre") or d.get("id", ""),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("lugar", tr("Lugar del servicio"), "ref", ref="lugar", req=True,
              ayuda=tr("El mostrador o comedor donde debes estar para comprar.")),
            c("negocio", tr("Negocio al que pertenece"), "ref", ref="lugar", req=True,
              ayuda=tr("El edificio que recibe las ventas. Varios mostradores pueden compartir el mismo negocio.")),
            c("nombre", tr("Nombre"), req=True),
            c("ayuda", tr("Ayuda del servicio"), "largo", req=True,
              ayuda=tr("Explica qué sirve este mostrador y si se consume aquí o se lleva.")),
            c("modos", tr("Formas de servir"), "textos", req=True,
              ayuda=tr("Una por línea: comer, para consumir una unidad tras el servicio; llevar, para guardar la compra en el inventario.")),
            c("estilo", tr("Estilo de servicio"), "opcion", ops=[
                ("mostrador", tr("Mostrador inmediato")), ("mesa", tr("Servicio de mesa")),
                ("automat", tr("Automat: compartimento de una ración"))],
              ayuda=tr("Sin indicar: mostrador inmediato. La mesa espera los minutos indicados antes de cobrar y servir; para llevar sigue siendo inmediato.")),
            c("minutos", tr("Minutos del servicio de mesa"), "entero", minimo=0, maximo=60,
              ayuda=tr("Mesa: de 1 a 60 minutos reales del reloj del mundo. Mostrador: cero o sin indicar. Un pedido interrumpido no cobra ni reserva existencias.")),
            c("productos", tr("Productos que vende"), "refs", ref="producto", req=True,
              ayuda=tr("Productos del catálogo normal. Conservan sus precios, efectos y caducidad.")),
            c("existencias", tr("Unidades iniciales de cada producto"), "entero",
              req=True, minimo=0, maximo=100000,
              ayuda=tr("Cantidad disponible al abrir el comercio. Jugadores y habitantes compran de las mismas existencias.")),
            c("reposicion", tr("Unidades de cada producto tras reponer"), "entero",
              req=True, minimo=0, maximo=100000,
              ayuda=tr("Objetivo de existencias al llegar un día posterior. El día de la marmota y repetir una fecha no vuelven a reponer.")),
        ],
    }
    if not any(k == "comercios_historicos" for k, _, _ in secciones):
        secciones.append(("comercios_historicos", tr("Comercios históricos"), "comercio_historico"))
