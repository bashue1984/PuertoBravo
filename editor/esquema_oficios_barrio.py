"""Comercio de objetos recuperados y componentes reales."""
from juego.i18n import tr


def c(k, e, t="texto", **kw):
    return dict(k=k, e=e, t=t, **kw)


def aplicar(esquemas, secciones, tipos):
    if not any(k == "trapero" for k, _ in tipos):
        tipos.append(("trapero", tr("Trapero: objetos usados y componentes")))
    esquemas["existencia_trapero"] = {
        "titulo": tr("Existencia inicial del trapero"),
        "resumen": lambda d: d.get("objeto", ""),
        "campos": [
            c("objeto", tr("Objeto de valor"), "ref", ref="objeto_valor", req=True),
            c("cantidad", tr("Cantidad"), "entero", req=True, minimo=1, maximo=10000),
        ],
    }
    esquemas["trapero"] = {
        "titulo": tr("Trapero"),
        "resumen": lambda d: d.get("nombre") or d.get("id", ""),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("lugar", tr("Lugar del servicio"), "ref", ref="lugar", req=True),
            c("nombre", tr("Nombre"), req=True),
            c("ayuda", tr("Ayuda del servicio"), "largo", req=True),
            c("efectivo", tr("Efectivo inicial de la caja"), "entero", req=True, minimo=0, maximo=100000000,
              ayuda=tr("Se crea una sola vez. Las compras y ventas cambian esta caja; cambiar de día no la repone.")),
            c("capacidad", tr("Capacidad total de existencias"), "entero", req=True, minimo=1, maximo=10000,
              ayuda=tr("Límite conjunto para objetos portátiles y componentes, en unidades.")),
            c("componentes", tr("Componentes iniciales del vehículo"), "entero", req=True, minimo=0, maximo=10000),
            c("compra_componentes", tr("Pago por componente vendido al trapero"), "entero", req=True, minimo=1, maximo=1000000),
            c("venta_componentes", tr("Precio por componente comprado al trapero"), "entero", req=True, minimo=1, maximo=1000000,
              ayuda=tr("Debe superar el pago de compra. Son componentes del inventario que sirven para reparar vehículos.")),
            c("margen_pct", tr("Margen de reventa, por ciento"), "entero", req=True, minimo=1, maximo=1000,
              ayuda=tr("La reventa cubre el coste y la valoración actual. Comprar y revender al instante no genera ganancias.")),
            c("valores", tr("Objetos portátiles aceptados"), "refs", ref="objeto_valor", req=True,
              ayuda=tr("Solo estos objetos de la mochila. No recoge muebles instalados, armas ni comida.")),
            c("iniciales", tr("Objetos iniciales del puesto"), "lista", sub="existencia_trapero", req=True,
              ayuda=tr("Las existencias iniciales se crean una vez. Los objetos comprados conservan su procedencia.")),
        ],
    }
    if not any(k == "traperos" for k, _, _ in secciones):
        secciones.append(("traperos", tr("Traperos"), "trapero"))
