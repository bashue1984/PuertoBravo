"""Embarcaciones que intentan circular desde el puerto por los carriles reales."""
import math

from . import agua_libre, nucleo_estado, vehiculos_delincuentes
from .entidades import Persona
from .i18n import tr


def llegada(p, dt):
    """Un solo intento cerca del jugador; no ocupa un barco de su inventario."""
    m = p.mundo
    if (dt <= 0 or m.tipo not in ("ciudad", "pueblo") or not m.trafico or not p.cfg["sucesos"]
            or p.transicion or not nucleo_estado.local(p) or p.jus_preso() or p.interior
            or getattr(p, "_combate_interior", None) or p.mision or p.guerra or "lancha" not in p.modelos):
        return
    p._espera_lancha = getattr(p, "_espera_lancha", 12.) - dt
    if p._espera_lancha > 0:
        return
    p._espera_lancha = 6.
    x, y = p.pos()
    l = next((l for l in m.lugares.values() if l.tipo == "embarcadero" and math.hypot(x - l.x, y - l.y) < 55
              and agua_libre._destino(p, l, True) is not None), None)
    if l is None or any(v is not p.j.veh and v.ia == "trafico" and v.modelo.get("barco") for v in p.vehiculos):
        return
    eje, i, _ = m.via_cercana(l.x, l.y)
    horizontal = eje == "H"
    origen, limite = (l.x, m.ancho) if horizontal else (l.y, m.alto)
    # Incorporarse en el sentido que se aleja del jugador, sin aparecer sobre nadie.
    for sentido in (1, -1):
        d = (1 if horizontal else 0) + (2 if sentido < 0 else 0)
        lateral = m.carril(eje, i, d)
        for tramo in (15, 23, 32):
            a = origen + sentido * tramo
            if not 5 < a < limite - 15:
                continue
            xy = (a, lateral) if horizontal else (lateral, a)
            if (m.cruce(*xy, 10) or not m.transitable(*xy) or math.dist((x, y), xy) < 10
                    or any(v.dist(*xy) < 12 for v in p.vehiculos) or any(q.dist(*xy) < 4 for q in p.personas)):
                continue
            v = p.crear_vehiculo("lancha", *xy, d, "trafico")
            q = Persona("civil", *xy, tr("Piloto de lancha"))
            v.ocupado, v.conductor, v.pasajeros, q.veh = True, q, [q], v
            v.vel_obj = min(10., v.modelo["vel_max"])
            p._espera_lancha = 120.
            p.son("lugar_embarcadero", xy=xy, vol=.5)
            p.decir(tr("Una lancha sale del embarcadero. El casco roza el asfalto."))
            return


def limitar(p, v):
    """Sólo el piloto recibe los permisos compartidos, nunca un pasajero."""
    if not v.modelo.get("barco") or not agua_libre.en_seco(p, v):
        return False
    piloto = vehiculos_delincuentes.conductor(p, v)
    if piloto and nucleo_estado.compartido(p, piloto, "barcos_en_tierra"):
        return False
    agua_libre.limitar_en_seco(v)
    return not (piloto and nucleo_estado.compartido(p, piloto, "vehiculo_indestructible"))
