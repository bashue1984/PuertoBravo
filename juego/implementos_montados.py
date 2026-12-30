"""Implementos del conductor. El montaje depende del vehículo y del arma activa, sin copias ni cambios de dueño."""
from . import caos, espiritu_estado, implementos_obra, infancia_pertenencias, nucleo_estado, puesto_fijo, trucos_armas
from . import maquinas_limpieza, nucleo_combate
from .entidades import Persona, Vehiculo
from .i18n import tr


def _serie(p):
    v = p.j.veh
    ident = implementos_obra.MAPA.get(v.modelo.get("familia_local")) if v else None
    a = p.armas_d.get(ident)
    return a if a and a.get("especial") == "implemento" else None


def portatil(p):
    ident = p.j.arma
    if ident in p.j.armas and ident in implementos_obra.MAPA.values():
        a = p.armas_d.get(ident)
        if a and a.get("especial") == "implemento":
            return a
    return None


def _al_volante(p):
    return p.j.veh is not None and espiritu_estado.local(p) and not p.chofer_conduce() and getattr(p, "pasajero", None) is None


def enganchado(p):
    return portatil(p) is not None and _al_volante(p)


def anunciar(p):
    if not _al_volante(p):
        return ""
    if portatil(p) is not None:
        if puesto_fijo.techo(p):
            return tr(" Implemento enganchado. Retira el puesto del techo con 0 para usarlo con Control.")
        return tr(" Implemento enganchado. Control para golpear. Al bajar lo recuperas.")
    if _serie(p):
        return tr(" Con los puños seleccionados, Control acciona el implemento de serie.")
    if maquinas_limpieza.vehiculo(p):
        return " " + maquinas_limpieza.mandos()
    return ""


def resolver(p, arma):
    """Los puños dejan libres los mandos de la máquina. Cualquier otra arma conserva su uso."""
    j, v = p.j, p.j.veh
    if v and arma["id"] == "punos" and j.arma == "punos":
        a = _serie(p)
        if not a:
            return arma
    elif arma.get("especial") == "implemento":
        a = portatil(p)
        if a is not arma:
            return None
    else:
        return arma
    if (not espiritu_estado.local(p) or j.salud <= 0 or infancia_pertenencias.menor(p)
            or getattr(p, "_cm_autor_npc", None) is not None or getattr(p, "_dano_aliado", None) is not None
            or (p.mision and p.mision["def"].get("solo_punos") and not p.truco_gimnasio())):
        return None
    if v and (not puesto_fijo.conductor(p) or p.chofer_conduce() or v.salud <= 0 or v.ardiendo >= 0
              or v not in p.vehiculos or getattr(v, "mapa", p.mundo.id) != p.mundo.id):
        return None
    return a


def blanco(p, a, mapa, *, elegido=None):
    """Un brazo que no llega a su blanco no se desvía hacia un transeúnte ni hacia su propio vehículo."""
    v = p.j.veh
    x, y = p.pos()

    def vale(q):
        if not trucos_armas.valido(p, q) or q.salud <= 0 or nucleo_combate.blanco_protegido(p, q):
            return False
        if not mapa and p.dist_tiro(q, x, y) > a["alcance"]:
            return False
        if isinstance(q, Persona):
            if v and (getattr(q, "veh", None) is v or q in getattr(v, "pasajeros", ()) or p._va_contigo(q)):
                return False
            return (q.tipo != "jugador" and not caos.excluir_peaton(p, q)
                    and not nucleo_estado.espiritual(p, q)
                    and (q.tipo not in ("aliado", "perro") or p.cfg["fuego_amigo"]))
        return isinstance(q, Vehiculo) and (q.hostil or q.tag == "objetivo" or caos.vehiculos_ok(p))

    objetivo = p.objetivo if elegido is None else elegido
    if objetivo is not None:
        return objetivo if vale(objetivo) else None
    if not mapa:
        return next((q for q in p.sis.fijar_filtro.sola() if q.hostil and vale(q)), None)
    return None
