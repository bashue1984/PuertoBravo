"""Defunciones verificadas: el patrimonio del núcleo nunca se vuelve botín."""
import copy
import uuid

from . import nucleo_estado as NE, nucleo_banda as NB


def _sin_puesto(p, r, actor):
    """Un guardaespaldas sin empleo conserva su cuerpo, sin inventar una ficha."""
    if (actor is None or getattr(actor, "de_banda", False) or actor.muerto
            or getattr(actor, "necesidades_id", None) != r.get("necesidades_id")
            or not r.get("necesidades_id") or getattr(actor, "ciclo_vida", None) is not r["vida"]):
        return None
    d = NB._dependencias()
    if NB._actores_preparar(p, r["cuerpo"], caidos=True) != [actor]:
        return None
    fila = NB._fila(p, actor)
    if len(d.NS._filas(p, r)) > 1 or not d.NS.instantanea(p, fila):
        return None
    return {"miembro": r, "actor": actor, "fila": fila}


def preparar(p, f, actor=None):
    """Comprueba la propiedad completa antes de cualquier consecuencia."""
    r = NE.banda(p, f) if f is not None else NE.ficha(p, actor)
    if (r is None or not isinstance(r.get("vida"), dict) or r["vida"].get("muerto")
            or r["vida"].get("desaparecido") or NE.espiritual(p, r["vida"])
            or NE.compartido(p, r["vida"], "invencible")
            or NE.compartido(p, r["vida"], "inmortal")):
        return None
    plan = NB._preparar_salida(p, f, defuncion=True) if f is not None else _sin_puesto(p, r, actor)
    return plan if plan is not None and (actor is None or plan["actor"] is actor) else None


def morir(p, f, causa, actor=None):
    """Liquida una muerte real una sola vez, sin retirar viva a la persona."""
    plan = preparar(p, f, actor)
    if plan is None:
        return False
    d = NB._dependencias()
    r, q, fila = plan["miembro"], plan["actor"], plan["fila"]
    c = r["vida"]
    bienes = copy.deepcopy(fila["cuerpo"])
    bienes["arma"] = fila.get("arma")
    prueba = {"recibo": uuid.uuid4().hex, "cuerpo": r["cuerpo"],
              "necesidades_id": r["necesidades_id"], "puesto": f["id"] if f else None, "causa": causa}
    if not p.sis.nucleo.conservar_bienes(c, bienes):
        return False
    d.C.cerrar_cuerpo(p, c, causa=causa)
    c["botin_solto"] = True
    r["baja_banda"] = prueba
    if q is not None:
        q.ciclo_vida = c
        q.muerto, q.salud, q.noqueado, q.t_estado = True, 0., 0., p.t
        q.de_banda, q.bid = False, None
        q.puesto = q.espera = None
    NB._quitar_filas(p, r)
    if f is not None:
        d.N._estado(p)["miembros"].pop(str(f["id"]), None)
        # La ficha sigue vinculada durante el aviso: no se confunde con otro bid.
        p.fun_caido(f, avisar=False)
        p.j.banda = max(0, p.j.banda - 1)
        p.banda_quitar_ficha(f["id"])
    return True
