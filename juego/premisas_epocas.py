"""Una segunda puerta física, con el título y la caja de la empresa original."""
from . import acceso_vehiculo
import copy
import math

from . import empresa_temporal as ET, viajes_temporales as VT, vidas_epocas as V
from . import patrimonio_epocas as P, premisas_identidad as I, premisas_reservas as R
from . import ciclo_vida as C, espiritu_estado as E, posesion_estado as PE, combate_interiores as CI
from . import personal_interiores
from .mundo import Lugar
from .menus import Menu, Opcion
from .i18n import tr
from .subsistemas import Subsistema, registrar


def libro(p):
    return ET.estado(p).setdefault("premisas", {"v": 1, "lineas": {}})


def identificador(linea, pareja):
    return I.PREFIJO + linea + "_" + pareja


@registrar
class PremisasEpocas(Subsistema):
    nombre = "premisas_epocas"

    def __init__(self, p):
        super().__init__(p)
        self.instaladas = {}

    def conectar(self, eventos):
        eventos.escuchar("viaje_temporal_completado", self.llegada)
        eventos.escuchar("antes_guardar", self.reconciliar)
        eventos.escuchar("mapa_cargado", self.reconciliar)
        eventos.escuchar("jugador", self.paso)

    def definiciones(self):
        datos = self.p.datos.get("premisas_epocas", [])
        if not isinstance(datos, list):
            return []
        return [d for d in datos if isinstance(d, dict) and isinstance(d.get("id"), str)
                and sum(isinstance(otro, dict) and otro.get("id") == d["id"] for otro in datos) == 1
                and d.get("origen") in self.p.lugares and d.get("mapa") in self.p.mapas
                and isinstance(d.get("reservas"), list) and d["reservas"]
                and isinstance(d.get("nombre"), str) and isinstance(d.get("descripcion"), str) and isinstance(d.get("personal"), str)
                and self.p.lugares[d["origen"]].mapa != d["mapa"]
                and self.p.lugares[d["origen"]].tipo == "tienda"
                and not I.es_alias(self.p.lugares[d["origen"]])]

    def filas(self):
        linea = V.actual(self.p)
        if linea is None:
            return {}
        return libro(self.p)["lineas"].setdefault(linea["id"], {})

    def _coincide(self, r, d):
        linea = V.actual(self.p)
        v = r.get("viaje") if isinstance(r, dict) else None
        return (linea is not None and isinstance(v, dict) and bool(v.get("id"))
                and v.get("linea") == linea["id"] and v.get("cuerpo_id") != v.get("cuerpo_destino")
                and isinstance(v.get("numero"), int) and v["numero"] > 0
                and v.get("destino") == ("1929" if getattr(self.p.mapas[d["mapa"]], "epoca", None) == 1929 else "presente")
                and r.get("id") == identificador(linea["id"], d["id"])
                and r.get("origen") == d["origen"] and r.get("mapa") == d["mapa"])

    def llegada(self, viaje):
        p = self.p
        if not VT.vigente(p, viaje):
            return False
        filas = self.filas()
        for d in self.definiciones():
            destino = "1929" if getattr(p.mapas[d["mapa"]], "epoca", None) == 1929 else "presente"
            if destino != viaje["destino"] or not P.propio(p, d["origen"]):
                continue
            r = filas.get(d["id"])
            if isinstance(r, dict) and r.get("estado") == "activa" and self._coincide(r, d):
                continue
            if isinstance(r, dict) and r.get("viaje", {}).get("numero", 0) >= viaje["numero"]:
                continue
            filas[d["id"]] = {"id": identificador(viaje["linea"], d["id"]),
                              "origen": d["origen"], "mapa": d["mapa"],
                              "viaje": copy.deepcopy(viaje), "estado": "pendiente"}
            self._colocar(d, filas[d["id"]])
        self.reconciliar()
        return True

    def _datos_lugar(self, d, r, reserva):
        return {"id": r["id"], "nombre": d["nombre"], "tipo": "tienda",
                "desc": d["descripcion"], "bloque": list(reserva["bloque"]),
                "lado": reserva["lado"], "pos": reserva["pos"], "sin_conexion": True}

    def _colocar(self, d, r, restaurar=False):
        p, m = self.p, self.p.mapas[d["mapa"]]
        if not self._coincide(r, d):
            return False
        # Hace falta ser dueño para fundarla. Al restaurar una ya construida se
        # exige su reserva original, incluso si una partida anterior la retiró.
        if restaurar and r.get("estado") not in ("activa", "retirada"):
            return False
        if not restaurar and not P.propio(p, d["origen"]):
            return False
        existente = m.lugares.get(r["id"])
        if existente is not None:
            return self.instaladas.get(r["id"]) is existente
        reservas = [r.get("reserva")] if restaurar else d["reservas"]
        for reserva in reservas:
            if reserva not in d["reservas"]:
                continue
            l = Lugar(self._datos_lugar(d, r, reserva), m)
            if not R.validar(m, l, reserva):
                continue
            if r.get("estado") == "retirada":
                self._archivar_cesion(l, r)
                r["cedida"] = not P.propio(p, d["origen"])
            r.update(estado="activa", reserva=copy.deepcopy(reserva))
            m.lugares[l.id] = m.lugares_todos[l.id] = l
            self.instaladas[l.id] = l
            p.reconstruir_lugares()
            return True
        return False

    def origen(self, l):
        p = self.p
        if (l is None or self.instaladas.get(l.id) is not l or p.lugares.get(l.id) is not l
                or p.mapas.get(l.mapa) is None or p.mapas[l.mapa].lugares.get(l.id) is not l):
            return None
        for d in self.definiciones():
            r = self.filas().get(d["id"])
            if self._coincide(r, d) and r.get("estado") == "activa" and r["id"] == l.id:
                return p.lugares[d["origen"]]
        return None

    def propia(self, l):
        origen = self.origen(l)
        return origen is not None and P.propio(self.p, origen.id)

    def definicion(self, l):
        origen = self.origen(l)
        return next((d for d in self.definiciones() if origen is not None
                     and d["origen"] == origen.id and d["mapa"] == l.mapa), None)

    def permite_puerta(self, l):
        p = self.p
        q = PE.actor(p) or p.j
        return (self.origen(l) is not None and p.mundo is p.mapas.get(l.mapa)
                and not p.transicion and not E.observador(p) and PE.actor(p) is None
                and q.salud > 0 and not getattr(q, "muerto", False)
                and math.dist(p.pos(), (l.x, l.y)) <= (acceso_vehiculo.radio(p, l, 16) if q.veh else 7))

    def permite_compra(self, l):
        p = self.p
        s = getattr(p, "_combate_interior", None)
        if self.origen(l) is None or s is None or s.l is not l or s.plano is None:
            return False
        sistema = p.sis.interiores_fisicos
        x, y, _ = sistema.pose(s)
        punto = s.plano.mostrador
        return (sistema.vigente(s) and not E.observador(p) and not PE.activa(p)
                and p.j.salud > 0 and sistema.abierto(l) and sistema.dependiente(s) is not None
                and math.hypot(x - punto["x"], y - punto["y"]) <= s.plano.datos["radio_interaccion"])

    def menu(self, l):
        p = self.p
        if not self.permite_puerta(l):
            return False
        cuerpo, jugador, mapa, generacion = C.cuerpo(p)["id"], p.j, p.mundo, PE.firma(p)
        def vigente():
            return (self.permite_puerta(l) and p.j is jugador and p.mundo is mapa
                    and C.cuerpo(p)["id"] == cuerpo and PE.firma(p) == generacion
                    and p.app.pila and p.app.pila[-1] is pantalla)
        def entrar():
            if vigente():
                CI.abrir(p, l)
        def gestionar():
            if vigente() and self.propia(l):
                P.menu_inmueble(p, self.origen(l))
        def opciones():
            filas = [Opcion(tr("Recorrer la tienda entre épocas"), entrar,
                     ayuda=tr("Entra por esta puerta real. Las estanterías y la caja pertenecen a la misma empresa que en la otra época."))]
            if self.propia(l):
                filas.append(Opcion(tr("Gestionar la empresa original"), gestionar,
                             ayuda=tr("Administra el título original sin duplicar ingresos, sueldos ni existencias.")))
            return filas
        pantalla = Menu(p.app, l.nombre, opciones, intro=l.desc)
        p.entrar_bajo_techo(l)
        p.app.abrir(pantalla)
        return True

    def _archivar_cesion(self, l, r):
        """El recibo del antiguo cajero no ocupa el puesto del siguiente."""
        datos = self.p.sis.interiores_fisicos.personal.datos
        k = personal_interiores.clave(l)
        ficha = datos.get(k)
        if (isinstance(ficha, dict) and ficha.get("rol") == "cedido" and ficha.get("recibo")
                and ficha.get("lugar") == l.id and ficha.get("mapa") == l.mapa):
            r["ultima_cesion"] = datos.pop(k)

    def _cambiar_titular(self, l, r):
        if P.propio(self.p, r["origen"]):
            r.pop("cedida", None)
            return
        # Dejamos terminar la visita y la compra antes del relevo de personal.
        s = getattr(self.p, "_combate_interior", None)
        if r.get("cedida") or (s is not None and s.l is l):
            return
        if self.p.sis.interiores_fisicos.personal.retirar(l):
            self._archivar_cesion(l, r)
            CI._cache(self.p).pop(CI._clave(l), None)
            r["cedida"] = True

    def _quitar(self, l):
        p = self.p
        s = getattr(p, "_combate_interior", None)
        if s is not None and s.l is l:
            p.sis.interiores_fisicos._salir(s)
        CI._cache(p).pop(CI._clave(l), None)
        m = p.mapas[l.mapa]
        if m.lugares.get(l.id) is l:
            m.lugares.pop(l.id)
        if m.lugares_todos.get(l.id) is l:
            m.lugares_todos.pop(l.id)
        self.instaladas.pop(l.id, None)
        p.reconstruir_lugares()
        return True

    def reconciliar(self):
        p = self.p
        if not E.local(p) or p.sis.historica.cambiando:
            return
        filas = self.filas()
        conservar = set()
        for d in self.definiciones():
            r = filas.get(d["id"])
            if not self._coincide(r, d) or r.get("estado") not in ("activa", "retirada"):
                continue
            l = self.instaladas.get(r["id"])
            conservar.add(r["id"])
            if l is None:
                self._colocar(d, r, restaurar=True)
                l = self.instaladas.get(r["id"])
            if l is not None and r.get("estado") == "activa":
                self._cambiar_titular(l, r)
        for ident, l in list(self.instaladas.items()):
            if ident not in conservar:
                self._quitar(l)

    def restaurar(self):
        self.instaladas.clear()
        I.limpiar_mapas(self.p.mapas)
        self.p.reconstruir_lugares()
        self.p.sis.interiores_fisicos.personal.actores.clear()
        # La población aún no se ha cargado: aquí solo se reponen puertas.
        # Las cesiones esperan al primer paso con la custodia nativa disponible.
        for d in self.definiciones():
            r = self.filas().get(d["id"])
            if self._coincide(r, d) and r.get("estado") in ("activa", "retirada"):
                self._colocar(d, r, restaurar=True)

    def paso(self, dt):
        self.reconciliar()
