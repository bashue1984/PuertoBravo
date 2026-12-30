"""La lonja abastece comedores de la partida local. El refugio marino lleva otra cuenta."""
from . import cuaderno_campo, espiritu_estado
from .formato import euros
from .i18n import tr
from .menus import Opcion


MARISCO = {"cangrejo", "pulpo", "calamar", "ostra", "mejillon", "vieira", "langosta", "gamba", "almeja", "sepia"}


def local(p):
    return espiritu_estado.local(p) and p.sis.acuicultura.si()


def _lonja(p):
    d = cuaderno_campo.archivo(p)
    if not isinstance(d.get("lonja"), dict):
        d["lonja"] = {}
    return d["lonja"]


def _cantidad(tabla, ident):
    n = tabla.get(ident)
    return n if type(n) is int and n > 0 else 0


def ofertas(p):
    """Identificador, especie, existencias y precio de la ración. El restaurante gestiona el cobro."""
    if not local(p):
        return
    stock = _lonja(p)
    vistos = {"tortuga"}
    for sp in p.sis.acuicultura.especies():
        ident = sp["id"]
        if ident in vistos:
            continue
        vistos.add(ident)
        n = _cantidad(stock, ident)
        if n:
            yield ident, tr(sp["nombre"]), n, max(1, round(sp["precio_kg"] * sp["peso_racion"] * 2))


def consumir(p, ident):
    if not local(p) or ident == "tortuga" or not p.sis.acuicultura.especie(ident):
        return False
    stock = _lonja(p)
    n = _cantidad(stock, ident)
    if n < 1:
        return False
    if n == 1:
        del stock[ident]
    else:
        stock[ident] = n - 1
    return True


def raciones(sp, kg):
    return max(0, int(round(kg / sp["peso_racion"])))


def entregar(p, sp, kg):
    """Solo la cosecha que ya se descontó del estanque se incorpora a la cocina."""
    stock = _lonja(p)
    n = raciones(sp, kg)
    stock[sp["id"]] = _cantidad(stock, sp["id"]) + n
    return tr("Los restaurantes reciben {n} raciones de {especie}.").format(n=n, especie=tr(sp["nombre"]))


def refugio(ac, accion):
    """Los patrocinios del refugio no ocupan el estanque ni producen capturas."""
    p = ac.p
    sp = ac.especie("tortuga")
    if not sp or not local(p):
        return []
    st = ac.st()
    dia = st.stats.get("tortuga_suelta")
    coste = round(sp["precio_alevin"])

    def atender():
        if not local(p) or st is not ac.st() or dia != st.stats.get("tortuga_suelta"):
            return ""
        if type(dia) is not int:
            if coste > 0 and not p.pagar(coste):
                return ""
            st.stats["tortuga_suelta"] = p.dia + sp["dias_engorde"]
            p.son("trato", cat="interfaz")
            return tr("El refugio acoge a la tortuga. Vuelve dentro de {n} días para liberarla.").format(n=sp["dias_engorde"])
        if p.dia < dia:
            return tr("Faltan {n} días para la suelta.").format(n=dia - p.dia)
        del st.stats["tortuga_suelta"]
        st.stats["tortugas_liberadas"] = _cantidad(st.stats, "tortugas_liberadas") + 1
        p.son("salpicadura", vol=.6)
        return tr("La tortuga regresa al mar. Tortugas liberadas, {n}.").format(n=st.stats["tortugas_liberadas"])

    if type(dia) is not int:
        titulo = tr("Apadrinar una tortuga marina por {coste}").format(coste=euros(coste))
    elif p.dia < dia:
        titulo = tr("Refugio de tortugas. Faltan {n} días para la suelta.").format(n=dia - p.dia)
    else:
        titulo = tr("Liberar la tortuga en el mar")
    return [Opcion(titulo, accion(atender),
                   ayuda=tr("El refugio es independiente del estanque. La tortuga vuelve al mar y nunca se vende."))]
