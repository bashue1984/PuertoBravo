"""Traslados de acompañantes y pasos de misión que requieren escolta."""
import math

from .i18n import tr


def _escolta(p):
    """Solo la persona que ya se unió al jugador en el paso actual, nunca un objetivo de seguimiento."""
    ms = p.mision
    if not ms or ms.get("pendiente") or not (ms.get("escolta") or {}).get("contigo"):
        return None
    pasos, i = ms["def"]["pasos"], ms["paso"]
    if 0 <= i < len(pasos) and pasos[i]["tipo"] == "escoltar":
        return ms["escolta"]
    return None


def al_cambiar_asiento(p):
    """No hay que esperar un fotograma para que quien ya te sigue suba o baje."""
    x, y = p.pos()
    e = _escolta(p)
    if e:
        e.update(x=x, y=y)
    if p.acompanante:
        p.acompanante.update(x=x, y=y, px=x, py=y)


def cambiar_mapa(p):
    """Conserva la escolta y su destino en lugar de crear otra en el punto de recogida."""
    e = _escolta(p)
    if not e or not p.truco("teletransporte_acompanantes"):
        return False
    e["x"], e["y"] = p.pos()
    p.gps_mision(hablar=False)
    return True


def reunir(p):
    """Tras un traslado logrado. No se completan pasos aquí ni se añade distancia al paseo."""
    if not p.truco("teletransporte_acompanantes"):
        return ""
    x, y = p.pos()
    a = p.acompanante
    if a:
        a.update(x=x, y=y, px=x, py=y)
        if a.get("amistad_recibo"):
            p.sis.amistad_infancia.paseo.paso(a)
    for q in p.personas:
        if (q.tipo in ("aliado", "perro") and not q.muerto and getattr(q, "puesto", None) is None
                and getattr(q, "espera", None) is None):
            q.x, q.y = x, y
    e = _escolta(p)
    if not e:
        return ""
    e["x"], e["y"] = x, y
    n = e["nombre"]
    return " " + tr("{nombre} se teletransporta contigo.").format(nombre=n[:1].upper() + n[1:])


def paso_escoltar(self, ms, p, x, y, dt):
    """Llevar a alguien hasta un sitio: te sigue a pie y sube contigo si coges un vehículo."""
    e = ms.get("escolta")
    if e is None:
        return
    j = self.j
    d = math.hypot(e["x"] - x, e["y"] - y)
    dest = self.lugares.get(p.get("destino", ""))
    if not e["contigo"]:
        if d < 6:
            e["contigo"] = True
            self.app.son("llegada")
            self.decir(tr('{capitalize} va contigo. Te sigue a pie y sube al vehículo que cojas.').format(capitalize=(e['nombre'].capitalize())) +
                       (tr(' Llévale a {nombre_lugar}.').format(nombre_lugar=(self.nombre_lugar(dest))) if dest else ""))
            if dest:
                self.gps_a_lugar(dest, auto=True, callar=True)
        return
    if j.veh:
        e["x"], e["y"] = x, y                             # va de pasajero
    elif d > 3.0:
        paso = min(d - 2.5, (6.5 if d > 12 else 4.0) * dt)
        e["x"] += (x - e["x"]) / d * paso
        e["y"] += (y - e["y"]) / d * paso
        e["t_paso"] -= dt
        if e["t_paso"] <= 0:
            e["t_paso"] = 0.45
            self.son("paso_npc", xy=(e["x"], e["y"]), ref=4, maxd=40, vol=0.8)
    if dest and dest.mapa == self.mundo.id and self._cerca_lugar(dest, x, y, 17 if j.veh else p.get("radio", 9)) \
            and (not j.veh or abs(j.veh.vel) < 3) and math.hypot(e["x"] - x, e["y"] - y) < 15:
        self._paso_hecho()
