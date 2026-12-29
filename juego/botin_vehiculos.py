"""El coche real del conductor pasa una sola vez a quien lo derrota."""
from . import ciclo_vida, justicia_npc, necesidades_npc, nucleo_estado, posesion_estado
from . import vehiculos_inventario as VI, vehicle_conversion as conversion, inventario_npc
from .entidades import Persona
from .i18n import tr


def _presente(p, q, muerto=False):
    return (isinstance(q, Persona) and justicia_npc._actual(p, q, muerto=muerto)
            and getattr(q, "mapa", p.mundo.id) == p.mundo.id
            and not getattr(q, "desaparecido", False) and not necesidades_npc.oculto(p, q))


def _enemigo(p, q, rival=None):
    datos = getattr(q, "ficha", None)
    contacto = getattr(q, "_vida_social_id", None) or (datos.get("contacto_id") if isinstance(datos, dict) else None)
    conflicto = isinstance(rival, Persona) and getattr(q, "_tr_conflictos_objetivo", None) is rival
    return ((q.hostil or conflicto) and q.tipo not in ("aliado", "familiar", "perro", "perro_policia")
            and not (contacto and contacto == p.j.pareja)
            and not getattr(q, "inofensivo", False) and not getattr(q, "deportivo", False)
            and not nucleo_estado.estate(p, q) and not nucleo_estado.pareja_penal(p, q)
            and not posesion_estado.controlado(p, q))


def _recibir(p, q, ficha):
    cuerpo = ciclo_vida.cuerpo(p, q)
    if cuerpo.get("muerto") or cuerpo.get("desaparecido"):
        return False
    flota = cuerpo.setdefault("vehiculos_inventario", {})
    if not isinstance(flota, dict):
        return False
    modelo = ficha["modelo"]
    if modelo in flota:
        bolsillo = inventario_npc.preparar(p, q)
        q.dinero = bolsillo["dinero"] = q.dinero + VI.valor(p, ficha)
    else:
        flota[modelo] = ficha
    return True


def al_bajar(p, v, conductor):
    """Solo al terminar la conducción autónoma, nunca al expulsar a la tripulación."""
    if (not conversion.local(p) or not _presente(p, conductor) or not _enemigo(p, conductor)
            or v in (p.mision or {}).get("veh_enemigos", ())  # el guion conserva esos vehículos en la calle
            or v not in p.vehiculos or v.muerto or v.ardiendo >= 0 or v.salud <= 0 or v.ocupado
            or v.pasajeros or v is p.j.veh or p.es_mio(v) or getattr(v, "propio", False)
            or any(getattr(v, k, None) is not None for k in ("sv_id", "po_id", "id_red", "vehiculo_inventario"))
            or getattr(v, "_convirtiendo", False) or getattr(v, "_player_mine_carrier", None)
            or getattr(v, "prestado", False) or getattr(v, "remolcado_por", None) or getattr(v, "red_dueno", None)
            or p.sis.rutinas_vehiculos.protegido(v)):
        return
    ficha = VI.ficha(p, v)
    # El nombre de la llegada indica cuántos enemigos viajaban en él.
    ficha["nombre"] = ficha["datos"]["nombre"] = v.modelo["nombre"]
    if not _recibir(p, conductor, ficha):
        return
    p.quitar_vehiculo(v)
    p.gps = conversion._gps_sin(p.gps, v)
    p.gps_cancelado = conversion._gps_sin(getattr(p, "gps_cancelado", None), v)
    p.radar_lista, p.radar_idx = [], -1
    p.decir(tr("{conductor} guarda {modelo} en su inventario.").format(conductor=conductor.nombre, modelo=ficha["nombre"]),
            canal="combate", prioridad="secundario")


def baja(p, q, causa_jugador, autor):
    """El autor del golpe letal puede ser un aliado que cumplía una orden."""
    cuerpo = getattr(q, "ciclo_vida", None)
    if (not isinstance(cuerpo, dict) or not cuerpo.get("vehiculos_inventario")
            or not conversion.local(p) or not q.muerto or not _presente(p, q, muerto=True)):
        return
    receptor = autor
    if receptor is None and causa_jugador:
        receptor = getattr(p, "_cm_autor_npc", None) or p.j
    if not _enemigo(p, q, receptor):
        return
    if receptor is not p.j and (not _presente(p, receptor) or nucleo_estado.unidos(p, receptor, q)):
        return
    cuerpo = ciclo_vida.cuerpo(p, q)
    if cuerpo.get("muerto") or cuerpo.get("desaparecido") or cuerpo["id"] == nucleo_estado.identidad(p, receptor):
        return
    flota = cuerpo.get("vehiculos_inventario", {})
    if not isinstance(flota, dict):
        return
    for modelo, ficha in list(flota.items()):
        if (modelo not in p.modelos or not isinstance(ficha, dict) or ficha.get("modelo") != modelo
                or not isinstance(ficha.get("datos"), dict) or ficha["datos"].get("modelo") != modelo
                or not isinstance(ficha.get("nombre"), str) or not ficha.get("nombre") or ficha.get("prestamo")):
            continue
        del flota[modelo]
        entregado = VI.recibir(p, ficha) if receptor is p.j else _recibir(p, receptor, ficha)
        if not entregado:
            flota[modelo] = ficha
