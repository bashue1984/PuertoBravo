"""Fuegos de fiesta y lanzador. Solo el arma empuñada pasa por el combate normal."""
from . import ciclo_vida, espiritu_estado, estado_infancia, posesion_estado
from .i18n import tr
from .menus import Opcion


ID = "lanzador_fiestas"
SONIDO = "fiesta_cohetes"


def registrar(p):
    """Una ficha local para la armería, el inventario, el guardado y Todas las armas."""
    if ID in p.armas_d:
        return
    p.armas_d[ID] = dict(
        id=ID, especial="pirotecnia", tipo="fuego", nombre=tr("Lanzador de fuegos artificiales"),
        sonido=SONIDO, ruido=3, sin_silenciador=True, cargador=4, balas=12, precio=240, precio_balas=36,
        dano=28, alcance=35, cadencia=1.3, precision=.95, unidad=tr("cohete pirotécnico|cohetes pirotécnicos"),
        desc=tr("El lanzador es un arma. Para celebrar sin hacer daño elige la exhibición de fuegos artificiales."))
    p.orden_armas.append(ID)


def _disponible(p):
    return (espiritu_estado.local(p) and espiritu_estado.puede_actuar(p) and not p.transicion
            and p.j.salud > 0 and not estado_infancia.en_curso(p) and not posesion_estado.activa(p)
            and ciclo_vida.adulto(p))


def en_venta(p):
    a = p.armas_d.get(ID)
    return (a,) if a and a.get("especial") == "pirotecnia" and _disponible(p) else ()


def _espectaculo(p):
    # El sonido de Nochevieja no crea un ataque, fuego, proyectiles ni ruido de combate.
    p.son(SONIDO, cat="interfaz", vol=.8)
    return tr("Un silbido sube al cielo. Estallan flores de colores y una lluvia de chispas se apaga con un crepitar.")


def exhibicion(p, vigente):
    if not _disponible(p) or ID not in p.j.armas:
        return []
    a = p.armas_d.get(ID)
    if not a or a.get("especial") != "pirotecnia":
        return []
    municion = p.j.armas[ID]

    def mostrar():
        if (not vigente() or not _disponible(p) or p.armas_d.get(ID) is not a or p.j.armas.get(ID) is not municion
                or fila not in p.app.pila[-1].opciones):
            return
        if not p.truco_municion(a):
            campo = "reserva" if municion.get("reserva", 0) > 0 else "cargador"
            if municion.get(campo, 0) <= 0:
                p.son("sin_balas", cat="interfaz")
                p.app.decir(tr("Sin fuegos artificiales. Puedes comprar más en la armería."), True)
                return
            municion[campo] -= 1
        p.cambiar_animo(3)
        p.app.pila[-1].refrescar(False)
        p.app.decir(_espectaculo(p), True)

    fila = Opcion(tr("Exhibición de fuegos artificiales"), mostrar,
                  ayuda=tr("Gasta un cohete para animarte. No ataca al objetivo ni causa daños o incendios. También funciona en modo pacifista."))
    return [fila]


def fiesta(p, casa, celebrar, precio):
    if not _disponible(p):
        return []
    j, mundo = p.j, p.mundo

    def organizar():
        if (not _disponible(p) or p.j is not j or p.mundo is not mundo or casa.id not in j.propiedades
                or not p.sis.vida_mas.si("tu_casa") or not p.app.pila or fila not in getattr(p.app.pila[-1], "opciones", ())):
            return
        texto = celebrar()
        if texto and p.j is j and p.mundo is mundo and _disponible(p):
            p.app.decir(texto + " " + _espectaculo(p), True)

    fila = Opcion(tr("Fiesta con fuegos artificiales por {precio}").format(precio=precio), organizar,
                  ayuda=tr("La fiesta incluye una exhibición sin daños. No necesitas lanzador ni munición. De noche los vecinos aún pueden quejarse."))
    return [fila]
