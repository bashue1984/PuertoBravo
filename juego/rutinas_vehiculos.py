"""Un propietario real, un coche y una compra nativa sin duplicar custodia."""
import copy
import math
import uuid
from collections import Counter

from . import necesidades_npc as N, ciclo_vida as C, nucleo_estado as NE
from . import posesion_estado as PE, vehiculo_actor as VA, vista_posesion as VP
from . import realismo_vehiculos as RV, inventario_npc as I, mundo as M
from . import control_actor as A, rutinas_vehiculos_archivo as archivo
from .entidades import Persona
from .subsistemas import Subsistema, registrar
from .i18n import tr


@registrar
class RutinasVehiculos(Subsistema):
    nombre = "rutinas_vehiculos"

    def __init__(self, p):
        super().__init__(p)
        self.actores, self.coches = {}, {}
        self.mapa = None

    @property
    def datos(self):
        d = self.p.j.comunidad.rutinas_vehiculos
        if not isinstance(d, dict):
            return {}
        d.setdefault("version", 1)
        d.setdefault("parejas", {})
        return d["parejas"] if isinstance(d["parejas"], dict) else {}

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self.tiempo)
        eventos.escuchar("antes_guardar", self.guardar)
        eventos.escuchar("antes_cambiar_mapa", self.guardar)
        eventos.escuchar("mapa_cargado", self.cambio_mapa)
        eventos.escuchar("nucleo_espiritu_cambia", self.cambio_cuerpo)
        eventos.escuchar("antes_cambiar_vista_actor", self._vista_antes)
        eventos.escuchar("vista_actor_cargada", self._vista_despues)

    def definiciones(self, mapa=None):
        p = self.p
        filas = [d for d in p.datos.get("rutinas_vehiculos", []) if isinstance(d, dict)
                 and isinstance(d.get("id"), str) and d["id"]]
        # El recibo del dueño se guarda por ID en toda la partida. En cambio,
        # las cuatro plazas de población se reparten en cada mapa por separado.
        ids = Counter(d["id"] for d in filas)
        cupos, resultado = Counter(), []
        for d in filas:
            if mapa is not None and d.get("mapa") != mapa:
                continue
            if (d.get("activo") is not True or ids[d["id"]] != 1
                    or not all(isinstance(d.get(k), str) and d[k] for k in ("mapa", "lugar", "modelo", "nombre"))
                    or d["mapa"] not in p.mapas or cupos[d["mapa"]] >= 4):
                continue
            l, modelo = p.lugares.get(d["lugar"]), p.modelos.get(d["modelo"])
            if (l is None or l.mapa != d["mapa"] or l.tipo != "tienda" or modelo is None
                    or any(modelo.get(k) for k in ("barco", "vuela", "ferroviario", "moto", "bici", "bicicleta"))
                    or not all(isinstance(d.get(k), (int, float)) and not isinstance(d[k], bool)
                               and math.isfinite(d[k]) and d[k] >= 0
                               for k in ("radio_aparicion", "distancia_origen", "dinero_inicial", "hambre_inicial", "pausa_minutos"))):
                continue
            cupos[d["mapa"]] += 1
            resultado.append(d)
        return resultado

    def definicion(self, r):
        return next((d for d in self.definiciones(r.get("mapa")) if d["id"] == r.get("id")), None)

    def _registro_actor(self, q):
        if q is None:
            return None
        cuerpo = getattr(q, "ciclo_vida", {})
        for r in self.datos.values():
            if (archivo.valido(r) and self.actores.get(r["id"]) is q
                    and isinstance(cuerpo, dict) and cuerpo.get("id") == r["cuerpo"]
                    and getattr(q, "necesidades_id", None) == r["necesidades_id"]):
                return r
        return None

    def _registro_coche(self, v):
        if v is None:
            return None
        return next((r for r in self.datos.values() if archivo.valido(r)
                     and self.coches.get(r["id"]) is v and getattr(v, "_rv_id", None) == r["vehiculo"]), None)

    def conserva(self, q):
        return bool(N.humano(q) and self._registro_actor(q) is not None)

    def conserva_coche(self, v):
        return bool(v is not None and not v.muerto and self._registro_coche(v) is not None)

    def guarda_actor(self, q):
        r = self._registro_actor(q)
        return bool(r and q.tipo == "civil" and VA.vehiculo(self.p, q) is None and not getattr(q, "de_banda", False) and q.tag is None
                    and not (PE.dirigido(self.p, q) and VP.valida(self.p, self.p.j.posesion.datos)))

    def guarda_coche(self, v):
        return bool(self._registro_coche(v) and not archivo.coche_externo(self.p, v))

    def propietario(self, v):
        """Prueba del dueño, independiente del conductor y de sus pasajeros."""
        r = self._registro_coche(v)
        return r if r is not None and archivo.titulo(r) and archivo.propia(r, r.get("coche")) else None

    def protegido(self, v):
        if getattr(v, "_prestamo_nucleo", None):
            return True
        r = self.propietario(v)
        return bool(r and NE.estate(self.p, {"id": r["cuerpo"]}))

    def desembarcar(self, v):
        r = self._registro_coche(v)
        q = self.actores.get(r["id"]) if r else None
        if q is None or q not in getattr(v, "pasajeros", ()):
            return False
        self._bajar(q, v)
        if not NE.mantiene_calma(self.p, q):
            q.estado, q.t_estado = "huye", 12.
        r["fase"] = "interrumpida"
        return True

    def rechazar(self, v, *, tomar_mandos=False):
        if self.protegido(v):
            self.p.decir(tr("Ese vehículo pertenece a alguien de tu núcleo. No puedes tomar sus pertenencias."), True)
            return True
        if tomar_mandos and self.no_danar(v, self.p.j) and not self.p._vehiculo_autorizado(v):
            self.p.decir(tr("No puedes actuar contra alguien de tu núcleo leal."), True)
            return True
        return False

    def no_danar(self, v, autor):
        """Protege a quien va dentro sin atribuirle la propiedad del vehículo."""
        p = self.p
        if autor is not p.j and not NE.miembro(p, autor):
            return False
        if self.protegido(v):
            return True
        ocupantes = (*getattr(v, "pasajeros", ()), getattr(v, "conductor", None))
        return any(isinstance(q, Persona) and not q.muerto and
                   (NE.interlocutor(p, q) or autor is p.j and NE.pareja_penal(p, q)) for q in ocupantes)

    def _ocupada(self, plaza, v=None):
        return any(o is not v and not o.muerto and math.dist((o.x, o.y), (plaza["x"], plaza["y"])) < 7
                   for o in self.p.vehiculos)

    @staticmethod
    def _paso_puerta(s, x, y):
        """Al acercarse a la acera, el coche no debe barrer el acceso a la tienda.
        En los últimos 40 metros ya se arrima al bordillo. Reserva también
        los tres metros que necesita para ceder el paso a quien sale."""
        dx, dy = M.DIRS[s["dir"]]
        a, b = x - s["x"], y - s["y"]
        return abs(a * dy - b * dx) < 2.5 and -40 <= a * dx + b * dy < 4

    def _plaza(self, x, y, v=None, minimo=0, tienda=False):
        p = self.p
        candidatas = [s for s in p.mundo.aparcados if 0 <= s["x"] <= p.mundo.ancho and 0 <= s["y"] <= p.mundo.alto
                      and minimo <= math.dist((s["x"], s["y"]), (x, y)) <= max(100, minimo + 100)
                      and (s["id"] not in p.plazas_activas or p.plazas_activas[s["id"]] is v)
                      and (not tienda or not self._paso_puerta(s, x, y))
                      and not self._ocupada(s, v)]
        return copy.deepcopy(min(candidatas, key=lambda s: (math.dist((s["x"], s["y"]), (x, y)), s["id"]))) if candidatas else None

    def poblar(self):
        p = self.p
        if (not N.activo(p) or p.mundo.tipo in ("mar", "recinto") or p.transicion
                or getattr(p, "_combate_interior", None) is not None or PE.activa(p)):
            return
        self.restaurar()
        for d in self.definiciones(p.mundo.id):
            if d["id"] in self.datos:
                continue
            l = p.lugares[d["lugar"]]
            if math.dist(p.pos(), (l.x, l.y)) > d["radio_aparicion"]:
                continue
            plaza = self._plaza(l.x, l.y, minimo=d["distancia_origen"])
            if plaza is None:
                continue
            v = p.crear_vehiculo(d["modelo"], plaza["x"], plaza["y"], plaza["dir"], "aparcado")
            v._rv_id, v.plaza = uuid.uuid4().hex, plaza["id"]
            v.ocupado, v.motor_apagado = False, True
            p.plazas_activas[v.plaza] = v
            # El dueño y el coche se crean juntos; no se adjudica un coche ajeno.
            x, y = p.mundo.punto_libre(v.x + (5 if v.dir == 0 else -5 if v.dir == 2 else 0),
                                      v.y + (5 if v.dir == 3 else -5 if v.dir == 1 else 0))
            q = Persona("civil", x, y, tr(d["nombre"]))
            q.estado, q.arma, q.dinero = "quieto", None, d["dinero_inicial"]
            N._preparar(p, q)
            cuerpo = C.cuerpo(p, q)
            cuerpo["edad_dias"] = 30 * C.ANIO
            I.preparar(p, q)
            q.tr_bolsillo["dinero"] = q.dinero
            q.hambre = d["hambre_inicial"]
            p.personas.append(q)
            token = uuid.uuid4().hex
            r = {"id": d["id"], "recibo": token, "mapa": p.mundo.id,
                 "cuerpo": cuerpo["id"], "cuerpo_inicial": cuerpo["id"], "necesidades_id": q.necesidades_id,
                 "vehiculo": v._rv_id, "fase": "reposo", "espera": 0., "vueltas": 0,
                 "casa": [x, y], "plaza_casa": plaza, "plaza": plaza}
            self.datos[d["id"]] = r
            self.actores[d["id"]], self.coches[d["id"]] = q, v
            archivo.guardar(self, r)
        self.mapa = p.mundo

    def invalidar(self):
        self.actores.clear()
        self.coches.clear()
        self.mapa = None

    def cambio_mapa(self):
        self.invalidar()
        self.restaurar()

    def _vista_antes(self, actor, origen, destino, recibo):
        self.guardar()
        r = self._registro_actor(actor)
        if r is not None:
            r["persona"] = {"mapa": destino, "externo": True, "cuerpo_id": r["cuerpo"],
                            "rutina_propietario": archivo.prueba(r)}

    def _vista_despues(self, actor, origen, destino, recibo):
        self.cambio_mapa()

    def restaurar(self):
        if not N.local(self.p) or getattr(getattr(self.p, "_combate_interior", None), "_contexto", None) is not None:
            return
        if self.mapa is not self.p.mundo:
            self.actores.clear()
            self.coches.clear()
            self.mapa = self.p.mundo
        archivo.restaurar(self)

    def guardar(self):
        if not N.local(self.p):
            return
        for r in list(self.datos.values()):
            if archivo.valido(r):
                archivo.guardar(self, r)

    def filas_nucleo(self, miembro):
        return archivo.filas_nucleo(self, miembro)

    def cambio_cuerpo(self, miembro, cuerpo, recibo, forma):
        for r in self.datos.values():
            if not archivo.valido(r):
                continue
            if archivo.cambio_externo(self, r, miembro, cuerpo, recibo, forma):
                continue
            f = r.get("persona", {})
            c = f.get("cuerpo", {}).get("ciclo_vida", {})
            if (archivo.valido(r) and isinstance(c, dict) and c.get("id") == cuerpo
                    and f.get("cuerpo", {}).get("necesidades_id") == r["necesidades_id"]
                    and (f.get("nucleo_transicion", {}) or {}).get("recibo") == recibo):
                r["cuerpo"] = cuerpo

    def _disponible(self, q):
        return (N.humano(q) and q.tipo == "civil" and not PE.dirigido(self.p, q) and not A.inmovil(self.p, q)
                and q.tag is None and not getattr(q, "de_banda", False) and not q.hostil
                and q.estado not in ("huye", "sigue", "ataca")
                and not any(getattr(q, k, None) for k in ("puesto", "rehen", "acecha", "_cuidados_compartidos"))
                and not NE.espiritual(self.p, q))

    def reserva_trayecto(self, q):
        """Ni el paro ni otro servicio puede desviar un recorrido, incluso durante una pausa física."""
        r = self._registro_actor(q)
        return bool(r and r["fase"] in ("al_coche", "conducir", "reclamar", "volver_coche"))

    def maneja(self, q):
        r = self._registro_actor(q)
        return bool(r and r["fase"] not in ("compra", "sin_coche", "interrumpida", "muerto")
                    and self._disponible(q))

    def _caminar(self, q, ruta, dt):
        p = self.p
        if not ruta:
            return True
        tx, ty = ruta[0]
        if q.dist(tx, ty) <= 1.0:
            ruta.pop(0)
            return not ruta
        velocidad = p.sis.servicios_mayores.velocidad_npc(q)
        p._andar_hacia(q, tx, ty, velocidad, min(dt, q.dist(tx, ty) / max(.1, velocidad * N.paso_total(p, q))))
        return False

    def _ruta(self, q, x, y):
        return [list(t) for t in self.p.mundo.ruta(q.x, q.y, x, y)] or [[x, y]]

    def _libre_coche(self, v, q):
        al_volante = (getattr(v, "ia", None) == "rutina" and getattr(v, "conductor", None) is q
                      and q in getattr(v, "pasajeros", ()))
        return (v is not None and v in self.p.vehiculos and not v.muerto and v is not self.p.j.veh
                and not VA.controlado(self.p, v) and not getattr(v, "id_red", None)
                and not getattr(v, "propio", False) and not getattr(v, "mio", False)
                and getattr(v, "conductor", None) in (None, q)
                and all(a is q for a in getattr(v, "pasajeros", ()))
                and (not v.ocupado or q in getattr(v, "pasajeros", ()))
                and v.ardiendo < 0 and not RV.danado(self.p, v, en_asistencia=al_volante)
                and not (self.p.gasta(v) and self.p.litros(v) <= 0))

    def _subir(self, r, q, v):
        if not self._libre_coche(v, q) or q not in self.p.personas or q.dist(v.x, v.y) > 3:
            return False
        self.p.personas.remove(q)
        v.conductor, v.pasajeros, q.veh = q, [q], v
        v._parquimetro = None
        v.ocupado, v.motor_apagado, v.ia = True, False, "rutina"
        q.x, q.y = v.x, v.y
        self.p.son("puerta_coche", xy=(v.x, v.y))
        if self.p.plazas_activas.get(v.plaza) is v:
            self.p.plazas_activas.pop(v.plaza)
        v.plaza = None
        return True

    def _bajar(self, q, v):
        if v is None or q not in getattr(v, "pasajeros", ()):
            return
        v.pasajeros.remove(q)
        if getattr(v, "conductor", None) is q:
            v.conductor = None
        if getattr(q, "veh", None) is v:
            q.veh = None
        if v is not self.p.j.veh and not VA.controlado(self.p, v):
            v.ocupado = bool(v.pasajeros)
            v.ia, v.vel, v.vel_obj, v.motor_apagado = ("aparcado" if v.plaza is not None else None), 0., 0., True
            if v.canal:
                v.canal.parar()
                v.canal = None
        q.x, q.y = self.p.mundo.punto_libre(v.x + (5 if v.dir == 0 else -5 if v.dir == 2 else 0),
                                            v.y + (5 if v.dir == 3 else -5 if v.dir == 1 else 0))
        if q not in self.p.personas:
            self.p.personas.append(q)

    def _sin_coche(self, r, q, v):
        plaza = r.get("plaza", {}).get("id")
        # Al volver al mapa puede reaparecer el dueño sin coche ni reserva.
        if v is not None and self.p.plazas_activas.get(plaza) is v and getattr(v, "plaza", None) != plaza:
            self.p.plazas_activas.pop(plaza)
        self._bajar(q, v)
        if r.get("encargo") and self._disponible(q):
            q.necesidades_npc = r.pop("encargo")
            l = self.p.lugares.get(q.necesidades_npc.get("lugar"))
            if l is not None and l.mapa == self.p.mundo.id:
                q.necesidades_npc["ruta"] = self._ruta(q, l.x, l.y)
                q.necesidades_npc["retorno"]["xy"] = list(r["casa"])
            else:
                N.interrumpir(self.p, q)
        r["fase"] = "sin_coche"

    def _empezar(self, r, q, v, d):
        if not self._libre_coche(v, q):
            r["fase"] = "sin_coche"
            return
        if not N._planear(self.p, q, destino=d["lugar"]):
            r["espera"] = 5.
            return
        r["encargo"] = copy.deepcopy(q.necesidades_npc)
        q.necesidades_npc = {}
        r["ruta"] = self._ruta(q, v.x, v.y)
        r["fase"] = "al_coche"

    def tiempo(self, minutos, dt):
        if getattr(self.p, "_combate_interior", None) is None:
            self.paso(minutos, dt)

    def exterior(self, dt):
        """Solo tras restaurar el mundo exterior de la escena física."""
        p = self.p
        s = getattr(p, "_combate_interior", None)
        if s is None or s._contexto is not None or p.mundo is not s.mundo.origen or dt <= 0:
            return
        self.paso(dt * p.ritmo_reloj(), dt)
        coches = [v for v in self.coches.values() if self.conserva_coche(v) and v.ia == "rutina"]
        antes = [(v, v.x, v.y) for v in coches]
        if coches:
            p.actualizar_vehiculos(dt, vehiculos=coches)
        if RV.activo(p):
            for v, x, y in antes:
                metros = math.hypot(v.x - x, v.y - y)
                if (self.conserva_coche(v) and not getattr(v, "_rv_servicio", None)
                        and metros <= max(100., v.modelo["vel_max"] * dt * 4)):
                    RV._anotar(p, v, metros, dt)

    def paso(self, minutos, dt):
        p = self.p
        if not N.local(p) or p.mundo.tipo == "recinto":
            return
        self.restaurar()
        if not N.activo(p) or dt <= 0 or p.transicion:
            return
        for r in list(self.datos.values()):
            if not archivo.valido(r) or r["mapa"] != p.mundo.id:
                continue
            q, v = self.actores.get(r["id"]), self.coches.get(r["id"])
            d = self.definicion(r)
            if q is None or getattr(v, "_prestamo_nucleo", None):
                continue
            if not any(a is q for a in archivo.actores(p)):
                continue
            if not N.humano(q):
                self._bajar(q, v)
                r["fase"] = "muerto"
                archivo.guardar(self, r)
                continue
            if PE.dirigido(p, q):
                # El controlador nativo conserva el cuerpo y sus recursos.
                if r["fase"] not in ("reposo", "interrumpida"):
                    r["fase"] = "interrumpida"
                continue
            if A.inmovil(p, q) or getattr(q, "rehen", False) or getattr(q, "acecha", False):
                # Conserva el asiento y el trayecto; la física nativa frena el coche.
                if getattr(v, "conductor", None) is q:
                    v.vel_obj = 0.
                continue
            if d is None:
                self._sin_coche(r, q, v)
                continue
            if not self._disponible(q):
                if q in getattr(v, "pasajeros", ()):
                    self._bajar(q, v)
                r["fase"] = "interrumpida"
                continue
            if r["fase"] == "interrumpida":
                if getattr(q, "veh", None) is not None or N._ocupado(p, q):
                    continue
                r.pop("encargo", None)
                N.interrumpir(p, q)
                r["fase"], r["espera"] = "reposo", 5.
            if r["fase"] == "sin_coche":
                if not q.necesidades_npc.get("fase") and self._libre_coche(v, q):
                    r["fase"], r["espera"] = "reposo", 5.
                continue
            r["espera"] = max(0., r.get("espera", 0.) - max(0., minutos))
            if r["fase"] == "reposo":
                if not r["espera"] and not q.necesidades_npc.get("fase"):
                    self._empezar(r, q, v, d)
            elif r["fase"] in ("al_coche", "reclamar"):
                if not self._libre_coche(v, q):
                    self._sin_coche(r, q, v)
                elif self._caminar(q, r["ruta"], dt) and self._subir(r, q, v):
                    if r["fase"] == "al_coche":
                        l = p.lugares[d["lugar"]]
                        plaza = self._plaza(l.x, l.y, v, tienda=True)
                    else:
                        plaza = self._plaza(*r["casa"], v)
                    if plaza is None:
                        self._sin_coche(r, q, v)
                        continue
                    r["plaza"], r["fase"] = plaza, "conducir" if r["fase"] == "al_coche" else "volver_coche"
                    p.plazas_activas[plaza["id"]] = v
            elif r["fase"] in ("conducir", "volver_coche"):
                if not self._libre_coche(v, q):
                    self._sin_coche(r, q, v)
                elif q not in getattr(v, "pasajeros", ()) or getattr(v, "conductor", None) is not q:
                    r["fase"] = "interrumpida"
            elif r["fase"] == "compra" and not q.necesidades_npc.get("fase"):
                if v is None:
                    r["fase"] = "sin_coche"
                else:
                    r["ruta"], r["fase"] = self._ruta(q, v.x, v.y), "reclamar"

    def _decidir(self, v, i, j):
        r = self._registro_coche(v)
        if r is None:
            return self.p._decidir_trafico(v, i, j)
        s = r["plaza"]
        x, y, d = s["x"], s["y"], s["dir"]
        a = (round(x / M.B), math.floor(y / M.B) if d == 0 else math.ceil(y / M.B)) if d in (0, 2) else (
            math.floor(x / M.B) if d == 1 else math.ceil(x / M.B), round(y / M.B))
        if (i, j) == a and self.p.mundo.dir_valida(i, j, d):
            return d
        opciones = [k for k in self.p._validas(v, i, j, atras=True) if self.p.mundo.dir_valida(i, j, k)]
        if not opciones:
            return v.dir
        return min(opciones, key=lambda k: (abs(i + M.DIRS[k][0] - a[0]) + abs(j + M.DIRS[k][1] - a[1]),
                                            k == (v.dir + 2) % 4, k))

    def ia(self, v, dt):
        r = self._registro_coche(v)
        if r is None or v.ia != "rutina":
            return None
        q = self.actores.get(r["id"])
        d = self.definicion(r)
        if d is None:
            if (q is not None and self._disponible(q)
                    and getattr(v, "conductor", None) is q and q in getattr(v, "pasajeros", ())):
                self._sin_coche(r, q, v)
            return 0., self._decidir
        if (r["fase"] not in ("conducir", "volver_coche") or not self._disponible(q)
                or not self._libre_coche(v, q) or getattr(v, "conductor", None) is not q):
            return 0., self._decidir
        s = r["plaza"]
        if self._ocupada(s, v):
            l = self.p.lugares[d["lugar"]]
            xy = r["casa"] if r["fase"] == "volver_coche" else (l.x, l.y)
            otra = self._plaza(*xy, v, tienda=r["fase"] == "conducir")
            if otra is None:
                return 0., self._decidir
            if self.p.plazas_activas.get(s["id"]) is v:
                self.p.plazas_activas.pop(s["id"])
            r["plaza"] = s = otra
            self.p.plazas_activas[s["id"]] = v
        dx, dy = M.DIRS[v.dir]
        delante = (s["x"] - v.x) * dx + (s["y"] - v.y) * dy
        lateral = abs((s["x"] - v.x) * dy - (s["y"] - v.y) * dx)
        llegada = v.dir == s["dir"] and lateral < 8 and -.6 <= delante < 40
        v.lat_obj = M.APARCA - M.CARRIL if llegada else 0.
        if llegada and delante < .7 and lateral < .4 and abs(v.vel) < .5:
            v.plaza = s["id"]
            regreso = r["fase"] == "volver_coche"
            self._bajar(q, v)
            if regreso:
                r["fase"], r["espera"] = "reposo", d["pausa_minutos"]
                r["vueltas"] += 1
                q.estado = "quieto"
            else:
                a = r.pop("encargo")
                l = self.p.lugares[a["lugar"]]
                a["ruta"] = self._ruta(q, l.x, l.y)
                a["retorno"]["xy"] = [q.x, q.y]
                q.necesidades_npc, r["fase"] = a, "compra"
            return 0., self._decidir
        velocidad = min(8., v.modelo["vel_max"] * .5)
        if llegada:
            velocidad = min(velocidad, math.sqrt(max(0., delante - .3) * max(1., v.modelo["freno"])))
        if self.p._obstaculo(v) or self.p._semaforo_rojo(v):
            velocidad = 0.
        persona = self.p._piloto_gente(v)
        if persona is not None:
            velocidad = min(velocidad, math.sqrt(2 * max(1., v.modelo["freno"]) * persona))
        return velocidad, self._decidir

    def movido(self, v):
        r = self._registro_coche(v)
        q = getattr(v, "_conductor_robo", None) or (self.actores.get(r["id"]) if r else None)
        if q is not None and getattr(v, "conductor", None) is q and q in getattr(v, "pasajeros", ()):
            q.x, q.y = v.x, v.y
