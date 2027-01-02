"""Los asientos de los vehículos en la partida que abre un jugador a sus amigos: los reparte el juego de quien la abre.

Es la parte de red.Servidor que sabe quién va en el vehículo de quién. En este modo cada uno tiene su propio mundo: el
vehículo existe solo en el juego de quien lo conduce, así que cada asiento va con el conductor (no con el vehículo) y nadie
más puede ponerse al volante. Los mensajes son los mismos que con un servidor dedicado (servidor/asientos.py)."""
import math

from . import asientos_plan as AP


def _num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else 0.0


class AsientosAmigos:
    """Mixin de red.Servidor. En cada jugador: «pas», [con quién va, asiento]; y «gente», los de su mundo que lleva."""

    def _asi_dentro(self, conductor):
        """{asiento: id} de quienes van con ese conductor. Con el cerrojo cogido."""
        return {j["pas"][1]: i for i, j in self.jugadores.items() if j.get("pas") and j["pas"][0] == conductor and j["pas"][1]}

    def _asi_pedir(self, ident, m):
        """La respuesta a quien pide un asiento, y el aviso para los demás (o None). Con el cerrojo cogido: dos que piden el
        mismo a la vez no se lo llevan los dos."""
        j, a = self.jugadores.get(ident), m.get("a")
        c = self.jugadores.get(a) if isinstance(a, int) and not isinstance(a, bool) and a != ident else None
        no = {"t": "asiento", "ok": False}
        if j is None or c is None or not isinstance(c["estado"], dict) or not c["estado"].get("v"):
            return dict(no, por="no_esta"), None
        suyo, de_c = j["estado"] or {}, c["estado"]
        if suyo.get("m") != de_c.get("m") or math.hypot(_num(suyo.get("x")) - _num(de_c.get("x")), _num(suyo.get("y")) - _num(de_c.get("y"))) > AP.METROS:
            return dict(no, por="lejos"), None
        if _num(de_c.get("s")) >= AP.VEL_PARADO:
            return dict(no, por="marcha"), None
        pedido = AP.leer(m.get("s"))
        if pedido == AP.CONDUCTOR:
            return dict(no, por="ocupado", de=c["nombre"]), None
        pas = j.get("pas")
        mio = pas[1] if pas and pas[0] == a else None
        otros = {s: self.jugadores[i]["nombre"] for s, i in self._asi_dentro(a).items() if i != ident}
        s, por, de = AP.decidir(AP.asientos(*(AP.plazas_validas(m.get("pz")) or [5, 2, 0])), pedido, mio, otros, c.get("gente") or {}, m.get("pref"))
        if s is None:
            return dict(no, por=por, de=de), None
        j["pas"] = [a, s]
        return ({"t": "asiento", "ok": True, "s": s, "a": a, "vid": None, "cambio": bool(mio)}, {"que": "asiento" if mio else "sube", "a": a, "as": s})

    def asi_mensaje(self, ident, m):
        """Atiende lo de los asientos. Devuelve (respuesta, lo que se cuenta a los demás), o None si el mensaje no va de esto."""
        t = m.get("t")
        d = m.get("d") if t == "act" and isinstance(m.get("d"), dict) else {}
        with self._lock:
            j = self.jugadores.get(ident)
            if j is None:
                return None
            if t == "asiento_subir":
                return self._asi_pedir(ident, m)
            if t == "asiento_bajar":
                pas, j["pas"] = j.get("pas"), None
                return None, {"que": "baja", "a": pas[0], "as": pas[1]} if pas else None
            if t == "asiento_gente":
                j["gente"] = AP.gente(m.get("l"))
                return None, {"que": "gente", "l": [[a, n] for a, n in j["gente"].items()]}
            # un juego que no sabe de asientos sube y baja contándolo sin más: el primero que haya libre
            if d.get("que") == "sube" and isinstance(d.get("a"), int) and not isinstance(d["a"], bool) and d["a"] != ident and d["a"] in self.jugadores:
                ocupados = dict(self.jugadores[d["a"]].get("gente") or {})
                ocupados.update(self._asi_dentro(d["a"]))
                j["pas"] = None
                j["pas"] = [d["a"], AP.primero_libre(AP.asientos(*(AP.plazas_validas(d.get("pz")) or [5, 2, 0])), ocupados)]
                return None, dict(d, **{"as": j["pas"][1]})
            if d.get("que") == "baja":
                j["pas"] = None
        return None

    def asi_estado(self, ident, e):
        """Con el cerrojo cogido: si quien conducía deja el vehículo, nadie va ya con él."""
        if not e.get("v"):
            for j in self.jugadores.values():
                if j.get("pas") and j["pas"][0] == ident:
                    j["pas"] = None

    def asi_de(self, j):
        """Lo de un jugador que le hace falta saber a quien entra."""
        out = {"pj": j["pas"][0], "as": j["pas"][1]} if j.get("pas") else {}
        if j.get("gente"):
            out["ga"] = [[a, n] for a, n in j["gente"].items()]
        return out
