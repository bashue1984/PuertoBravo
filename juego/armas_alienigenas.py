"""Arsenal de la tripulación. Las fichas viven en cada partida local."""
from . import defensa_propia, espiritu_estado, estado_infancia, nucleo_estado, pacifismo, posesion_estado
from .i18n import tr
from .menus import Menu, Opcion


LANZA = "alien_lanza_alba"
REPETIDOR = "alien_repetidor_nebula"


def registrar(p):
    """El inventario, el combate y el truco de armas consultan el mismo catálogo."""
    if not defensa_propia.local(p):
        return
    for ficha in (
        dict(id=LANZA, nombre=tr("Lanza del Alba"), dano=85, alcance=120, precision=.98, cadencia=1.1,
             sonido="pd_taser", ruido=0, cargador=6, balas=18, precio=24000, precio_balas=360,
             desc=tr("Concentra la luz de una estrella en un pulso silencioso. Un disparo preciso y potente cada vez, hasta 120 metros.")),
        dict(id=REPETIDOR, nombre=tr("Repetidor de Nébula"), dano=19, alcance=36, precision=.81, cadencia=.09,
             sonido="disparo_subfusil", ruido=2, cargador=40, balas=80, precio=18000, precio_balas=400, automatica=True,
             desc=tr("Mantén pulsado el disparo para lanzar pulsos de plasma hasta 36 metros. Se oyen a menos que instales un silenciador.")),
    ):
        ident = ficha["id"]
        if ident not in p.armas_d:
            # El combate comprueba «especial» al disparar, incluso si se abre una sesión en red después.
            ficha.update(tipo="fuego", especial="alienigena", unidad=tr("pulso|pulsos"))
            p.armas_d[ident] = ficha
            p.orden_armas.append(ident)


def _disponible(p):
    if (not nucleo_estado.local(p) or not espiritu_estado.puede_actuar(p)
            or estado_infancia.en_curso(p) or posesion_estado.activa(p) or p.j.salud <= 0
            or pacifismo.activo(p) or p.jus_preso()):
        return False
    d = p.j.comunidad.nucleo
    a = d.get("alianza_alienigena") if isinstance(d, dict) else None
    if not isinstance(a, dict) or a.get("v") != 1:
        return False
    confianza, rescates = a.get("confianza"), a.get("rescatados")
    return (espiritu_estado.finito(confianza) and confianza >= 100 and isinstance(rescates, list)
            and any(isinstance(k, str) and k for k in rescates))


def opciones(p, vigente=None):
    """La segunda compra es munición. Una opción caducada jamás cambia de precio."""
    if not _disponible(p):
        return []
    j, mapa = p.j, p.mundo

    def opcion(a):
        ident, nombre, n = a["id"], a["nombre"], a["balas"]
        mia = j.armas.get(ident)
        precio = a["precio_balas"] if mia is not None else a["precio"]

        def comprar():
            pantalla = p.app.pila[-1] if p.app.pila else None
            if (not _disponible(p) or p.j is not j or p.mundo is not mapa or (vigente and not vigente())
                    or p.armas_d.get(ident) is not a or j.armas.get(ident) is not mia
                    or not isinstance(pantalla, Menu) or fila not in pantalla.opciones or not p.pagar(precio)):
                return
            p.dar_arma(ident, n)
            if mia is not None:
                p.son("recarga", cat="interfaz")
                p.decir(tr("Pulsos en reserva para {nombre}: {n}.").format(nombre=nombre, n=mia["reserva"]), True)
            pantalla.refrescar(hablar=False)

        if mia is None:
            texto = tr("Comprar {nombre} con {n} pulsos de reserva por {precio} euros").format(
                nombre=nombre, n=n, precio=precio)
        else:
            texto = tr("Comprar {n} pulsos para {nombre} por {precio} euros. Reserva actual: {reserva}").format(
                nombre=nombre, n=n, precio=precio, reserva=mia["reserva"])
        fila = Opcion(texto, comprar, ayuda=a["desc"])
        return fila

    return [opcion(p.armas_d[k]) for k in (LANZA, REPETIDOR) if p.armas_d.get(k, {}).get("especial") == "alienigena"]
