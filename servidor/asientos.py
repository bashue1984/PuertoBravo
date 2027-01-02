"""Los asientos de los vehículos: quién va en cada uno, y que dos personas no ocupen el mismo.

Lo decide el servidor. Un juego que sabe de asientos («asientos» en lo que dice saber) pide uno y espera la respuesta; el de
una versión anterior solo cuenta que sube, como siempre, y el servidor le da el primero que haya libre.

Quien sube a un vehículo que el servidor lleva apuntado va en ese vehículo (Jugador.en_vid), lo conduzca quien lo conduzca:
si se baja quien conducía, sigue sentado, y el volante queda libre. En uno que no está apuntado (el de una misión), va con
quien conduce (Jugador.pasajero_de) y se baja con él. Python 3.8 y solo la biblioteca de serie."""
import json
import math
import time

from . import asientos_plan as AP
from .idioma import es

LEJOS_M = 45                                                     # más lejos del vehículo, ya no va dentro


def _numero(n):
    """Un número de jugador o de vehículo que llega por la red, o None si no lo es."""
    return n if isinstance(n, int) and not isinstance(n, bool) else None


class Asientos:
    """Mixin del servidor."""

    # ------------------------------------------------------------ quién va en qué
    def _va_con(self, o):
        """El jugador en cuyo vehículo va «o» de pasajero, o None. Quien va dentro de un vehículo no anda por la calle:
        ni le atropellan, ni le atracan a pie, y la chapa le cubre como al conductor."""
        if o.veh is not None:
            return None
        if o.en_vid is not None:
            v = self.vehiculos.get(o.en_vid)
            if v is None:                                     # el vehículo ya no existe
                self.asi_quitar(o)
                return None
            c = self.jugadores.get(v["por"]) if v["por"] is not None else None
            o.pasajero_de = c.id if c is not None else None
        else:
            c = self.jugadores.get(o.pasajero_de) if o.pasajero_de is not None else None
        if c is None or not c.dentro or c.veh is None or c.mapa != o.mapa or c.dist(o) > LEJOS_M:
            return None
        return c

    def va_dentro(self, o):
        """¿Va «o» sentado en un vehículo que no conduce, también en uno parado sin nadie al volante?"""
        if self._va_con(o) is not None:
            return True
        v = self.vehiculos.get(o.en_vid) if o.en_vid is not None and o.veh is None else None
        return v is not None and v["por"] is None and v["m"] == o.mapa and math.hypot(v["x"] - o.x, v["y"] - o.y) <= LEJOS_M

    def asi_quitar(self, o):
        o.en_vid = o.pasajero_de = o.asiento = None

    def asi_ocupantes(self, c, v):
        """{asiento: jugador} de quienes van de pasajeros en el vehículo apuntado «v», o con quien conduce, «c»."""
        out = {}
        for o in self.jugadores.values():
            if o.asiento is None or not o.dentro or o.veh is not None:
                continue
            if (v is not None and o.en_vid == v["id"]) or (o.en_vid is None and c is not None and o.pasajero_de == c.id):
                out[o.asiento] = o
        return out

    def asi_lista(self, modelo, pz=None):
        """Los asientos de un modelo, según el mundo del servidor; si sus datos no lo dicen, según el juego de quien sube."""
        m = self.mundo["modelos"].get(modelo) or {}
        pz = AP.plazas_validas(m.get("asientos")) or AP.plazas_validas(pz) or [5, 2, 0]
        return AP.asientos(*pz)

    def _asi_asignar(self, j, pz=None):
        """Quien ha subido con un juego que no sabe de asientos: el primero libre, o ninguno si van todos llenos."""
        c = self.jugadores.get(j.pasajero_de)
        j.asiento = None
        if c is None or c.veh is None:
            return
        ocupados = dict(c.gente_asi)
        ocupados.update(self.asi_ocupantes(c, self.vehiculos.get(c.vid)))
        j.asiento = AP.primero_libre(self.asi_lista(c.veh, pz), ocupados)

    def asi_estado(self, j, pj):
        """Con quién dice ir un juego que no sabe de asientos en cada envío. Con uno que sabe, manda lo que tiene el servidor."""
        if "asientos" in j.sabe:
            return
        pj = pj if _numero(pj) is not None and pj != j.id and pj in self.jugadores else None
        if pj is None:
            self.asi_quitar(j)
        elif pj != j.pasajero_de:
            j.pasajero_de = pj
            self._asi_asignar(j)

    def asi_ficha(self, o, ficha):
        """Lo que se cuenta a los demás: con quién va, en qué vehículo y en qué asiento; y quién más lleva quien conduce."""
        if o.veh is not None:
            if o.gente_asi:
                ficha["ga"] = [[a, n] for a, n in o.gente_asi.items()]
            return
        if o.pasajero_de is None and o.en_vid is None:
            return
        if self._va_con(o) is not None:
            ficha["pj"] = o.pasajero_de
        elif not self.va_dentro(o):
            return
        if o.en_vid is not None:
            ficha["pv"] = o.en_vid
        if o.asiento is not None:
            ficha["as"] = o.asiento

    # ------------------------------------------------------------ mensajes
    def _m_act(self, j, m):
        d = m.get("d")
        if isinstance(d, dict) and len(json.dumps(d)) < 3000:
            # Subir y bajar del vehículo de otro lo cuenta así un juego que no sabe de asientos: de aquí sabe el servidor
            # quién va de pasajero aunque ese juego no lo diga con su posición.
            if d.get("que") == "sube" and _numero(d.get("a")) is not None and d["a"] != j.id and d["a"] in self.jugadores:
                self.asi_quitar(j)
                j.pasajero_de = d["a"]
                self._asi_asignar(j)
                d = dict(d, **{"as": j.asiento})
            elif d.get("que") == "baja":
                self.asi_quitar(j)
            elif d.get("que") in ("asiento", "gente"):           # esto solo lo cuenta el servidor
                return
            self._a_todos({"t": "act", "de": j.id, "nombre": j.nombre, "d": d}, menos=j)

    def _asi_no(self, j, por, de=None):
        self._enviar(j, {"t": "asiento", "ok": False, "por": por, "de": de})

    def _m_asiento_subir(self, j, m):
        """Pide un asiento, para subir o para cambiarse: «vid», el vehículo, o «a», quien conduce; «s», el asiento, o vacío
        para el primero libre."""
        v = self.vehiculos.get(_numero(m.get("vid")))
        c = self.jugadores.get(_numero(m.get("a"))) if v is None else None
        if c is not None and c.vid is not None:
            v = self.vehiculos.get(c.vid)
        if v is not None:
            c = self.jugadores.get(v["por"]) if v["por"] is not None else None
        if c is not None and (not c.dentro or c.veh is None):
            c = None
            if v is None or v["por"] is not None:
                return self._asi_no(j, "no_esta")
        if (c is None and v is None) or c is j:
            return self._asi_no(j, "no_esta")
        if j.veh is not None and j.vid is not None:
            return self._asi_no(j, "conduces")
        mapa, x, y = (c.mapa, c.x, c.y) if c is not None else (v["m"], v["x"], v["y"])
        suyo = j.asiento if (v is not None and j.en_vid == v["id"]) or (j.en_vid is None and c is not None and j.pasajero_de == c.id) else None
        if j.mapa is None or mapa != j.mapa or math.hypot(x - j.x, y - j.y) > AP.METROS:
            return self._asi_no(j, "lejos")
        if c is not None and c.vel >= AP.VEL_PARADO:
            return self._asi_no(j, "marcha")
        pedido = AP.leer(m.get("s"))
        if pedido == AP.CONDUCTOR:
            return self._asi_no(j, "ocupado", c.nombre) if c is not None else self._asi_al_volante(j, v)
        dentro = self.asi_ocupantes(c, v)
        for a, o in list(dentro.items()):                      # quien se quedó atrás, en otra localidad o lejos, ya no guarda el sitio
            if o is not j and not self.va_dentro(o):
                self.asi_quitar(o)
                self._enviar(o, {"t": "asiento", "ok": False, "fuera": True})
                del dentro[a]
        lista = self.asi_lista(v["modelo"] if v is not None else c.veh, m.get("pz"))
        s, por, de = AP.decidir(lista, pedido, suyo, {a: o.nombre for a, o in dentro.items() if o is not j}, c.gente_asi if c is not None else {}, m.get("pref"))
        if s is None:
            return self._asi_no(j, por, de)
        self.asi_quitar(j)
        j.veh = None                                           # quien acaba de dejar el volante: su posición aún no lo ha dicho
        j.asiento, j.en_vid, j.pasajero_de = s, v["id"] if v is not None else None, c.id if c is not None else None
        j.t_actividad = time.monotonic()
        self._enviar(j, {"t": "asiento", "ok": True, "s": s, "a": j.pasajero_de, "vid": j.en_vid, "cambio": suyo is not None,
                         "v": self._veh_publico(v) if v is not None else None})
        aviso = {"t": "act", "de": j.id, "nombre": j.nombre, "d": {"que": "sube" if suyo is None else "asiento", "a": j.pasajero_de, "as": s, "vid": j.en_vid}}
        if suyo is None:
            return self._a_todos(aviso, menos=j)
        for o in list(dentro.values()) + [c]:                  # el cambio de sitio solo lo nota quien va dentro
            if o is not None and o is not j and "asientos" in o.sabe:
                self._enviar(o, aviso)

    def _m_asiento_bajar(self, j, m):
        if j.asiento is None and j.en_vid is None and j.pasajero_de is None:
            return
        a = j.pasajero_de
        if j.en_vid is not None:
            v = self.vehiculos.get(j.en_vid)
            a = v["por"] if v is not None else None
        d = {"que": "baja", "a": a, "as": j.asiento, "vid": j.en_vid}
        self.asi_quitar(j)
        self._a_todos({"t": "act", "de": j.id, "nombre": j.nombre, "d": d}, menos=j)

    def _m_asiento_gente(self, j, m):
        """Los de su propio mundo que lleva quien conduce (su banda, su perro): ocupan sitio, y se dice quiénes son."""
        j.gente_asi = AP.gente(m.get("l"))

    # ------------------------------------------------------------ el volante
    def _asi_al_volante(self, j, v):
        """Ponerse al volante de un vehículo parado en el que no conduce nadie. Si su dueño va sentado dentro, se lo deja:
        sigue siendo suyo. Si no, es llevárselo, con las mismas reglas que al subir desde la calle."""
        dueno = next((o for o in self.asi_ocupantes(None, v).values() if o is not j and o.cuenta == v.get("dueno") and self.va_dentro(o)), None)
        if dueno is None or v.get("dueno") == j.cuenta:
            sentado = (j.en_vid, j.pasajero_de, j.asiento)
            self._asi_antes(j, v, False)
            self._m_veh_subir(j, {"id": v["id"]})
            if j.vid != v["id"]:                               # no se lo puede llevar: sigue en su sitio
                j.en_vid, j.pasajero_de, j.asiento = sentado
                self._enviar(j, {"t": "asiento", "ok": False, "por": "volante", "s": j.asiento, "vid": j.en_vid})
            return
        self._asi_antes(j, v, True)
        v.update(por=j.id, prestado=True, t=self.ahora())
        j.vid = v["id"]
        j.t_vid = time.monotonic()
        self._enviar(j, {"t": "veh_ok", "id": v["id"], "v": self._veh_publico(v), "robado": False})
        self._aviso(dueno, es("%s se pone al volante de tu %s.") % (j.nombre, v["nombre"]))
        self._a_todos({"t": "veh_ocupado", "id": v["id"], "por": j.id, "v": self._veh_publico(v)}, menos=j)

    def _asi_antes(self, j, v, prestado):
        """Su juego tiene que saber que deja el asiento antes de que le llegue el vehículo."""
        self.asi_quitar(j)
        self._enviar(j, {"t": "asiento", "ok": True, "s": AP.CONDUCTOR, "vid": v["id"], "prestado": prestado})

    def asi_suelta(self, v):
        """Un vehículo queda sin nadie al volante: si se lo había dejado su dueño a otro, vuelve a estar a su nombre."""
        if v.pop("prestado", None):
            for o in self.jugadores.values():
                if o.dentro and o.cuenta == v.get("dueno") and "asientos" in o.sabe:
                    self._enviar(o, {"t": "asiento", "devuelto": v["id"]})
