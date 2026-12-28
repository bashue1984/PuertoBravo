"""Implementos portátiles del almacén de materiales, solo para partidas locales."""
from . import defensa_propia, espiritu_estado, estado_infancia, pacifismo, posesion_estado
from .formato import euros
from .i18n import tr
from .menus import Opcion


MAPA = {"fl_topadora": "obra_bola", "fl_excavadora": "obra_cazo",
        "fl_grua_obra": "obra_gancho", "fl_cargadora": "obra_horquilla"}


def registrar(p):
    """El inventario y el truco Todas las armas comparten el catálogo de la partida, sin tocar el de red."""
    if not defensa_propia.local(p):
        return
    for f in p.datos.get("implementos_obra", ()):
        if not isinstance(f, dict) or f.get("id") not in MAPA.values() or f["id"] in p.armas_d:
            continue
        if not all(espiritu_estado.finito(f.get(k)) and f[k] > 0 for k in ("precio", "dano", "alcance", "cadencia")):
            continue
        if not all(isinstance(f.get(k), str) and f[k].strip() for k in ("nombre", "desc", "sonido", "sonido_acierto")):
            continue
        controles = tr("Elige el implemento en I, Armas. A pie, Espacio para usarlo y 0 para guardarlo. En un vehículo se monta solo y se usa con Control. Al bajar lo recuperas.")
        a = dict(f, tipo="cuerpo", especial="implemento", donde="materiales", precision=1.0, ruido=0, desc=f["desc"] + " " + controles)
        p.armas_d[a["id"]] = a
        p.orden_armas.append(a["id"])


def _disponible(p):
    return (espiritu_estado.local(p) and espiritu_estado.puede_actuar(p) and p.j.salud > 0
            and not estado_infancia.en_curso(p) and not posesion_estado.activa(p) and not p.jus_preso()
            and not pacifismo.activo(p) and p.cfg["constructor"] != "no")


def opciones(p):
    if not _disponible(p):
        return []
    j, mapa = p.j, p.mundo

    def oferta(a):
        ident, precio = a["id"], a["precio"]

        def comprar():
            menu = p.app.pila[-1] if p.app.pila else None
            if (j is not p.j or mapa is not p.mundo or not _disponible(p) or fila not in getattr(menu, "opciones", ())
                    or p.armas_d.get(ident) is not a or a["precio"] != precio or ident in j.armas or not p.pagar(precio)):
                return
            p.dar_arma(ident)
            p.son("dinero", cat="interfaz")
            menu.refrescar(False)

        fila = Opcion(tr("Comprar {nombre}, {precio}").format(nombre=a["nombre"], precio=euros(precio)),
                      comprar, ayuda=a["desc"], callado=True)
        return fila

    return [oferta(p.armas_d[k]) for k in MAPA.values()
            if k not in j.armas and p.armas_d.get(k, {}).get("especial") == "implemento"]
