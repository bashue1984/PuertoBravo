"""El GPS cuando el destino está en otra localidad: por dónde se empieza el viaje y cómo se va. Opción «viaje_gps».

- Con preguntar, que es lo de serie: a pie, si hay más de una manera de llegar, se abre un menú corto con el autobús, el tren
  y la carretera, con los kilómetros y las localidades por las que se pasa. Lo que elijas vale hasta llegar.
- Siempre por carretera o siempre en transporte público: lo mismo, sin preguntar.
- Como antes: a pie, el autobús; al volante, la carretera.

Por carretera, el GPS encadena las localidades: en cada una marca la salida hacia la siguiente, hasta llegar. Si vas a pie y
tienes un vehículo en la localidad, antes te lleva hasta él. Volando o en barco se va directo, sin preguntar.

Subsistema p.sis.viaje_gps. Aquí está también conexion, el lugar de este mapa por el que se empieza el viaje
(Partida.conexion_hacia), y marcar, lo que hace Partida.gps_a_lugar con un sitio de otra localidad. La pregunta se abre cuando
la partida está delante, nunca encima de un menú, de un diálogo o de una pelea.
"""
import heapq

from . import navegacion_partida, rutas_localidades
from .i18n import tr
from .menus import Menu, Opcion
from .mundo import metros
from .subsistemas import Subsistema, registrar

COMO = ("carretera", "transporte", "tren")


def final_de(g):
    """El destino del GPS que está en otra localidad: el suyo o el del que espera debajo (con su marca y si es del juego)."""
    while g:
        if g.get("final"):
            return g["final"], g.get("final_marca"), g.get("auto")
        g = g.get("anterior")
    return None, None, False


@registrar
class ViajeGps(Subsistema):
    nombre = "viaje_gps"

    def __init__(self, p):
        super().__init__(p)
        self.eleccion = None                                     # (localidad, cómo): lo que has elegido para este viaje
        self.pendiente = None                                    # el destino por el que aún no se ha preguntado: (localidad, sitio)

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)

    # ------------------------------------------------------------------ por dónde se va
    def camino(self, destino):
        """Por carretera, la ruta más corta en kilómetros: ([(salida, localidad a la que lleva)...], kilómetros), o ([], 0)."""
        p, origen = self.p, self.p.mundo.id
        mejor, de, cola = {origen: 0.0}, {}, [(0.0, origen)]
        while cola:
            d, mid = heapq.heappop(cola)
            if mid == destino:
                break
            if d > mejor[mid]:
                continue
            for l in p.mapas[mid].lugares.values():
                otro = l.get("a_mapa") if l.tipo == "salida" and not l.get("a_pie") else None
                if otro not in p.mapas or p.mapas[otro].tipo == "mar" or (otro != destino and p.sis.mundo_abierto.cerrada(otro)):
                    continue
                try:
                    km = max(0.1, float(l.get("km", 20)))
                except (TypeError, ValueError):
                    km = 20.0
                if d + km < mejor.get(otro, float("inf")):
                    mejor[otro], de[otro] = d + km, (mid, l)
                    heapq.heappush(cola, (d + km, otro))
        if destino not in de:
            return [], 0
        pasos, mid = [], destino
        while mid != origen:
            antes, l = de[mid]
            pasos.append((l, mid))
            mid = antes
        return pasos[::-1], int(round(mejor[destino]))

    def _tren(self, destino):
        """La estación de tren de aquí, si desde ella se llega a esa localidad."""
        p = self.p
        if not any(l.tipo == "tren" for l in p.mapas[destino].lugares.values()) or not rutas_localidades.saltos_en_tren(p, p.mundo.id, destino):
            return None
        return next((l for l in p.mundo.lugares.values() if l.tipo == "tren"), None)

    def _de_siempre(self, destino, sin_carretera=False):
        """El primer sitio del camino con menos transbordos, sin las localidades ocultas ni las conexiones que corta un mod."""
        return rutas_localidades.primer_paso(self.p, destino, sin_carretera)

    def directo(self):
        """Volando o en el mar: se va derecho, sin elegir."""
        v = self.p.j.veh
        return self.p.mundo.tipo == "mar" or (v is not None and bool(v.modelo.get("vuela") or v.modelo.get("barco")))

    def como(self, destino):
        """Cómo se va a esa localidad: lo elegido para este viaje o lo fijado en Opciones; vacío, como siempre."""
        if self.directo():
            return ""
        if self.eleccion and self.eleccion[0] == destino:
            return self.eleccion[1]
        modo = self.p.cfg["viaje_gps"]
        return modo if modo in COMO else ""

    def conexion(self, destino):
        """El lugar de este mapa por el que se empieza el viaje hacia esa localidad (Partida.conexion_hacia)."""
        p = self.p
        if destino == p.mundo.id or destino not in p.mapas:
            return None
        como = self.como(destino)
        if not como and not self.directo():
            salida = navegacion_partida.salida_teletransporte(p, destino)
            if salida:
                return salida
        if como == "tren":
            con = self._tren(destino)
        elif como == "transporte":
            con = self._de_siempre(destino, sin_carretera=True)
        elif como == "carretera" or (p.j.veh is not None and not self.directo()):
            # al volante, por carretera siempre que se pueda llegar así, aunque haya que cruzar más localidades: el autobús
            # obliga a dejar el vehículo, y con el camión del trabajo, a perder la carga
            pasos = self.camino(destino)[0]
            con = pasos[0][0] if pasos else None
        else:
            con = None
        return con or self._de_siempre(destino)

    # ------------------------------------------------------------------ marcarlo
    def _pregunta(self, destino):
        """¿Hay que preguntar? A pie, con la opción puesta, sin haber elegido ya y si se puede ir de más de una manera."""
        p = self.p
        return (p.cfg["viaje_gps"] == "preguntar" and p.j.veh is None and not self.directo() and not self.como(destino)
                and bool(self.camino(destino)[0]) and self._transporte(destino) is not None)

    def _transporte(self, destino):
        con = self._de_siempre(destino, sin_carretera=True)
        return con if con is not None and con.tipo == "estacion" else self._tren(destino)

    def marcar(self, lugar, auto=False, callar=False, desvio=False):
        """Partida.gps_a_lugar con un sitio de otra localidad: marca por dónde se empieza y dice cómo se va."""
        p, mapa = self.p, self.p.mapas[lugar.mapa]
        if self.eleccion and self.eleccion[0] != lugar.mapa:
            self.eleccion = None                                 # otro viaje: lo que elegiste era para el de antes
        con = self.conexion(lugar.mapa)
        if con is None:
            p.decir(tr('{nombre} está en {destino}, pero no encuentro cómo llegar desde aquí.').format(nombre=(lugar.nombre), destino=(mapa.nombre)))
            return
        g = p.fijar_gps(con.x, con.y, con.nombre, auto=auto, callar=True, radio=6 if con.tipo != "salida" else None, desvio=desvio)
        g["final"] = lugar.id
        if not callar:
            p.app.son("notificacion")
        a_pie = p.j.veh is None and not p.en_servidor and p.truco("teletransporte_u")
        if not a_pie and self._pregunta(lugar.mapa):
            self.pendiente = (lugar.mapa, lugar.id)
            p.decir(tr("{nombre} está en {destino}.").format(nombre=lugar.nombre, destino=mapa.nombre))
            return g
        como = {"salida": tr("Coge la carretera en un vehículo"), "estacion": tr("Toma el autobús"), "tren": tr("Viaja por raíl"), "embarcadero": tr("Zarpa en barco"),
                "muelle": tr("Atraca"), "helipuerto": tr("Vuela")}.get(con.tipo, tr("Ve"))
        if a_pie and con.tipo == "salida":
            como = tr("Ve") if con.get("a_pie") else tr("Toma la carretera a pie")
        p.decir(tr('{nombre} está en {destino}. {como}: te guío hasta {nombre2}.').format(nombre=(lugar.nombre), destino=(mapa.nombre), como=(como), nombre2=(con.nombre)))
        if not a_pie and con.tipo == "salida" and not con.get("a_pie"):
            self._al_vehiculo(g)
        return g

    def _al_vehiculo(self, g):
        """A pie y por carretera, primero hay que llegar a tu vehículo: se marca encima, y al subir el GPS sigue hacia la salida."""
        p = self.p
        if p.j.veh is not None or p.gps is not g:
            return
        v, d = p.vehiculo_tuyo_cerca()
        if v is None:
            p.decir(tr("Te hace falta un vehículo para salir a la carretera."))
            return
        w = p.fijar_gps(v.x, v.y, v.nombre, desvio=True, cosa=v, callar=True)
        w["encadena"] = True                                     # no es un recado tuyo: al subir, sigue solo (gps_desvios.py)
        p.decir(tr("Primero, tu vehículo: {v}, a {d}.").format(v=v.nombre, d=metros(d)))

    # ------------------------------------------------------------------ la pregunta
    def _al_tiempo(self, minutos=0.0, dt=0.0):
        p = self.p
        if self.eleccion is not None and (self.eleccion[0] == p.mundo.id or p.gps is None):
            self.eleccion = None                                 # has llegado, o ya no vas
        if self.pendiente is None:
            return
        destino, lid = self.pendiente
        if final_de(p.gps)[0] != lid or p.j.veh is not None or not self._pregunta(destino):
            self.pendiente = None                                # ya no viene a cuento
            return
        if p.gps.get("final") == lid and p.app.pila and p.app.pila[-1] is p and not p.transicion and not p.j.estrellas and not any(
                q.hostil and not q.muerto and q.activo and q.dist(*p.pos()) < 40 for q in p.personas):
            self.pendiente = None
            self.preguntar(destino, lid)

    def _por_donde(self, destino):
        pasos, km = self.camino(destino)
        medias = [self.p.mapas[m].nombre for _, m in pasos[:-1]]
        if not medias:
            return tr("{km} kilómetros").format(km=km)
        return tr("{km} kilómetros, pasando por {m}").format(km=km, m=medias[0] if len(medias) == 1 else ", ".join(medias[:-1]) + tr(" y ") + medias[-1])

    def preguntar(self, destino, lid):
        p, app = self.p, self.p.app
        nombre = p.mapas[destino].nombre

        def elegir(como, siempre=False):
            def f():
                if siempre:
                    p.cfg["viaje_gps"] = como
                    p.cfg.guardar()
                else:
                    self.eleccion = (destino, como)
                app.cerrar(m)                                    # después de apuntarlo: al cerrar sin elegir, se queda el transporte
                l, g = p.lug(lid), p.gps
                if l is not None and g and g.get("final") == lid:
                    p.gps = g.get("anterior")                    # el mismo destino por otro camino: no es un desvío de sí mismo
                    nuevo = self.marcar(l, auto=g["auto"], desvio=p.gps is not None)
                    if nuevo and g.get("consulta_lugar"):
                        nuevo["consulta_lugar"] = g["consulta_lugar"]
                    if nuevo and g.get("final_marca"):
                        nuevo["final_marca"] = g["final_marca"]
            return f
        bus, tren = self._de_siempre(destino, sin_carretera=True), self._tren(destino)
        ops = []
        if bus is not None and bus.tipo == "estacion":
            ops.append(Opcion(tr("En autobús, desde {n}, a {d}").format(n=bus.nombre, d=metros(self._a(bus))), elegir("transporte"),
                              ayuda=tr("El GPS te lleva a la estación de autobuses. Allí, Intro para viajar.")))
        if tren is not None:
            ops.append(Opcion((tr("En tranvía, desde {n}, a {d}") if p.medio_por_rail(p.mundo.id, destino) == "tranvia" else tr("En tren, desde {n}, a {d}")).format(
                n=tren.nombre, d=metros(self._a(tren))), elegir("tren"),
                              ayuda=tr("El GPS te lleva a la estación de tren.")))
        v, d = p.vehiculo_tuyo_cerca()
        con_que = tr("con {v}, a {d}").format(v=v.nombre, d=metros(d)) if v is not None else tr("te hace falta un vehículo")
        ops.append(Opcion(tr("Por carretera, {r}. {v}").format(r=self._por_donde(destino), v=con_que[:1].upper() + con_que[1:]), elegir("carretera"),
                          ayuda=tr("El GPS te lleva a tu vehículo, si tienes uno aquí, y luego de localidad en localidad hasta llegar.")))
        if bus is not None and bus.tipo == "estacion":
            ops.append(Opcion(tr("Siempre en transporte público"), elegir("transporte", True), ayuda=tr("No se vuelve a preguntar. Se cambia en Opciones, Movimiento y conducción.")))
        ops.append(Opcion(tr("Siempre por carretera"), elegir("carretera", True), ayuda=tr("No se vuelve a preguntar. Se cambia en Opciones, Movimiento y conducción.")))

        def como_sea():
            if self.eleccion is None and p.cfg["viaje_gps"] == "preguntar" and final_de(p.gps)[0] == lid:      # sin elegir: por donde ha quedado marcado
                self.eleccion = (destino, "transporte" if bus is not None and bus.tipo == "estacion" else "tren")
        m = Menu(app, tr("¿Cómo quieres ir a {n}?").format(n=nombre), ops, al_cerrar=como_sea)
        app.abrir(m)
        return m

    def _a(self, l):
        x, y = self.p.pos()
        return ((l.x - x) ** 2 + (l.y - y) ** 2) ** 0.5


def opciones(si_no, lista_p, D):
    """La opción, en Movimiento y conducción (opciones_mas.py)."""
    return [lista_p("viaje_gps", tr("Cómo te lleva el GPS a otra localidad"),
                    {"preguntar": tr("pregunta cada vez"), "carretera": tr("siempre por carretera"), "transporte": tr("siempre en transporte público"),
                     "como_antes": tr("como antes, a pie en autobús y al volante por carretera")},
                    tr("Cuando el sitio que marcas, o el de una misión, está en otra localidad. Con pregunta cada vez, que es lo de serie, si vas a pie y se puede ir de varias "
                       "maneras, eliges entre el autobús, el tren y la carretera, con los kilómetros, y lo elegido vale hasta llegar; al volante se va por carretera. "
                       "Por carretera, el GPS te lleva primero a tu vehículo y luego de localidad en localidad. Volando o en barco vas directo, sin preguntas."))]
