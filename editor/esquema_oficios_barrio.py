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

    esquemas["cliente_reparto_leche"] = {
        "titulo": tr("Cliente del reparto de leche"),
        "resumen": lambda d: d.get("lugar", ""),
        "campos": [
            c("lugar", tr("Vivienda de entrega"), "ref", ref="lugar", req=True,
              ayuda=tr("Una vivienda de esta localidad. Cada una aparece una sola vez en la ronda.")),
            c("saldo", tr("Saldo inicial del hogar"), "entero", req=True, minimo=0, maximo=100000000,
              ayuda=tr("El hogar paga de este saldo guardado. Cambiar de día no crea dinero nuevo.")),
            c("cantidad", tr("Unidades del pedido"), "entero", req=True, minimo=1, maximo=100),
        ],
    }
    esquemas["reparto_leche"] = {
        "titulo": tr("Reparto de leche"),
        "resumen": lambda d: d.get("nombre") or d.get("id", ""),
        "campos": [
            c("id", tr("Identificador"), req=True),
            c("nombre", tr("Nombre"), req=True),
            c("ayuda", tr("Ayuda del servicio"), "largo", req=True),
            c("deposito", tr("Mostrador de recogida y cobro"), "ref", ref="lugar", req=True),
            c("producto", tr("Producto del reparto"), "ref", ref="producto", req=True,
              ayuda=tr("Leche del catálogo normal: conserva sus unidades, capacidad y caducidad.")),
            c("existencias", tr("Existencias iniciales del depósito"), "entero", req=True, minimo=0, maximo=1000000,
              ayuda=tr("Se crean una vez. Cada ronda compra y retira su carga real; no se repone al cambiar de fecha.")),
            c("fondos", tr("Fondos iniciales del depósito"), "entero", req=True, minimo=0, maximo=100000000),
            c("salario", tr("Salario por ronda completada"), "entero", req=True, minimo=0, maximo=1000000,
              ayuda=tr("Se reserva al aceptar y se cobra una vez, al regresar con todos los pedidos entregados. Cancelar devuelve la reserva al depósito.")),
            c("clientes", tr("Los cuatro hogares de la ronda"), "lista", sub="cliente_reparto_leche", req=True,
              ayuda=tr("Cuatro viviendas distintas. Cada entrega retira la leche real y cobra al hogar una sola vez.")),
        ],
    }
    if not any(k == "reparto_leche" for k, _, _ in secciones):
        secciones.append(("reparto_leche", tr("Reparto de leche"), "reparto_leche"))
