"""Alquiler local de las viviendas libres del protagonista actual."""
from . import constructor, espiritu_estado as E, oferta_propietario, patrimonio_epocas, posesion_estado
from . import tienda_portatil
from .historia_ajustes import AJ


def _reservadas(p):
    """Las viviendas de la historia siguen disponibles aunque hayan cambiado de titular."""
    ids = {tienda_portatil.STORAGE, "tienda_campana", "casa_abuela", "casa_padres", "casa_tutora_familia",
           "nc_cuarto_ugarte", "pb1929_casa_familiar", "pb1929_casa_soler"}
    ids.update(AJ.lista("lugares_hogar"))
    ids.update(AJ.lista("lugares_vecinos"))
    ids.update(f.get("hogar_adulto") for f in p.datos.get("infancia_familia", ()) if isinstance(f, dict))
    ids.update(p.sis.casa_hijos.ocupadas())
    ids.update(p.j.cesiones.get("cedidos", {}))
    return ids


def _disponible(p, l):
    if l.tipo != "casa" or l.get("requiere") or not patrimonio_epocas.edificio(p, l):
        return False
    if constructor.es_edificio(l):
        proyecto = constructor.proyecto(p, l.get("constructor"))
        if not proyecto or not proyecto.get("hecho") or proyecto.get("obra") or proyecto.get("precinto"):
            return False
    return (not p.alquiler_motivo(l) and not p.vp_dueno_casa(l) and not p.sis.herencias_hogares.ajena(l.id)
            and not oferta_propietario.titular(p, l))


def alquilar(p):
    """Firma cada contrato una vez y cuenta solo los nuevos, sin adelantar rentas."""
    if (p is None or not E.local(p) or not E.puede_actuar(p) or posesion_estado.activa(p)
            or p.transicion or p.sis.historica.cambiando or p.j.salud <= 0 or not p.truco("alquiler_automatico")):
        return 0
    # Las dos épocas comparten el interruptor pero cada vida guarda su propia tienda.
    p.tru()["tienda"] = True
    excluidas = _reservadas(p)
    nuevas = 0
    for lid in tuple(p.j.propiedades):
        if not isinstance(lid, str) or lid in excluidas or p.alquilada(lid):
            continue
        l = p.lugares.get(lid)
        if l is None or l.id != lid or not _disponible(p, l):
            continue
        p.alquilar_casa(l)
        if p.alquilada(lid):
            nuevas += 1
            if lid in patrimonio_epocas.cartera(p, crear=False).get("titulos", {}):
                patrimonio_epocas.recordar(p, lid)
    if nuevas:
        p.sis.mascotas.revisar(decir=False)
    return nuevas
