"""Transporte y comida públicos: rutas, existencias y presupuesto finitos."""
import math
import uuid

from . import ciclo_vida as C, espiritu_estado as E, familia_cuidados as F
from . import necesidades_npc as N, movilidad_personal, equipo_especial
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar
from .apoyos_movilidad import numero


@registrar
class ServiciosMayores(Subsistema):
    nombre = "servicios_mayores"

    def __init__(self, p):
        super().__init__(p)
        self.demora = 0.
        self.cursor = 0

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self.pasar)

    def local(self):
        return F.local(self.p) and getattr(self.p.app, "partida", None) is self.p

    def ajuste(self, clave, defecto):
        a = next((a for a in self.p.datos.get("servicios_mayores", ()) if a.get("id") == "general"), {})
        return numero(a.get(clave), defecto)

    @property
    def pendientes(self):
        return self.j.comunidad.movilidad.get("servicios", [])

    def elegible(self, q=None):
        c = C.cuerpo(self.p, q)
        return (self.local() and C.edad(self.p, q) >= 65 and not c.get("muerto") and not c.get("desaparecido")
                and (q is not None and q is not self.j or not E.observador(self.p) and self.j.salud > 0))

    def _registros(self):
        return {c["id"]: (q, c, r) for q, c, r in C._registros(self.p)
                if c.get("id")}

    def _posicion(self, q, r=None):
        if (q is None and r is None) or q is self.j:
            return self.p.mundo, self.p.pos()
        if N.humano(q) and q in list(N.actores(self.p)):
            return self.p.mundo, (q.x, q.y)
        l = self.p.lugares.get(r.get("lugar")) if r else None
        return (self.p.mapas.get(l.mapa), (l.x, l.y)) if l else (None, None)

    def _ruta(self, mapa, inicio, destino):
        if mapa is None or inicio is None or destino is None:
            return None
        ruta = mapa.ruta(*inicio, *destino)
        if not ruta:
            return None
        ruta = [[float(x), float(y)] for x, y in ruta]
        if math.dist(ruta[-1], destino) > .1:
            ruta.append(list(destino))
        metros, xy = 0., inicio
        for punto in ruta:
            metros += math.dist(xy, punto)
            xy = punto
        return ruta, metros

    def _puede(self, q=None):
        if not self.p.cfg.v.get("servicios_mayores", True) or not self.elegible(q) or len(self.pendientes) >= int(self.ajuste("pendientes_max", 32)):
            return False
        ident = C.cuerpo(self.p, q)["id"]
        return not any(t.get("cuerpo") == ident for t in self.pendientes)

    def _fisico_jugador(self):
        p = self.p
        return (self.elegible() and (not p.j.veh or p.truco_en_vehiculo_al_sitio()) and not p.caida and not p.transicion
                and not movilidad_personal.activo(p) and not equipo_especial.incapacitado(p, p.j))

    def viajar(self, destino):
        p = self.p
        if (not self._puede() or not self._fisico_jugador() or p.ritmo_reloj() <= 0
                or destino is None or p.mundo.lugares.get(destino.id) is not destino):
            return False
        recorrido = self._ruta(p.mundo, p.pos(), (destino.x, destino.y))
        if recorrido is None or recorrido[1] < 10:
            return False
        ruta, metros = recorrido
        minutos = max(1., metros / max(1., self.ajuste("transporte_metros_minuto", 250)))
        cuerpo, jugador, mapa, vehiculo = C.cuerpo(p), p.j, p.mundo, p.j.veh
        if not p.sis.bienestar.financiar("transporte_mayor",
                math.ceil(self.ajuste("viaje_base", 5) + metros / 1000), cuerpo):
            return False
        espera = {"minutos": 0., "valida": True}
        def vigente():
            return p.j is jugador and jugador.veh is vehiculo and p.mundo is mapa and C.cuerpo(p) is cuerpo and self._fisico_jugador()
        def avanzar(minutos, dt=0.):
            espera["valida"] = espera["valida"] and vigente()
            if espera["valida"]:
                espera["minutos"] += max(0., numero(minutos))
        p.eventos.escuchar("tiempo", avanzar)
        try:
            p.pasar_horas(minutos / 60)
        finally:
            p.eventos.dejar("tiempo", avanzar)
        if not espera["valida"] or not vigente() or espera["minutos"] < minutos - 1e-7:
            return False
        if vehiculo is None:
            p.j.x, p.j.y = ruta[-1]
            p.j.vel = 0.
        else:
            from . import acceso_vehiculo
            acceso_vehiculo.llegar(p, *ruta[-1])
            for pantalla in reversed(tuple(p.app.pila)):
                if pantalla is p or not p.app.pila or p.app.pila[-1] is not pantalla or not isinstance(pantalla, Menu):
                    break
                p.app.cerrar(pantalla)
        p.decir(tr("El transporte para mayores te deja en {lugar}.").format(lugar=destino.nombre), True)
        return True

    def pedir_comida(self, q=None, registro=None):
        p = self.p
        if not self._puede(q) or q is None and not self._fisico_jugador():
            return False
        mapa, xy = self._posicion(q, registro)
        if mapa is None:
            return False
        comercio = p.sis.comercio_local
        proveedores = sorted(mapa.lugares.values(), key=lambda l: math.dist(xy, (l.x, l.y)))
        for l in proveedores:
            if not comercio._abierto(l):
                continue
            for servicio in comercio.servicios(l):
                ofertas = comercio.ofertas(l, servicio["id"], "llevar")
                oferta = next((o for o in ofertas if o["disponibles"] > 0
                               and numero(o["info"].get("hambre")) >= 10
                               and o["info"].get("comestible") and not o["info"].get("aseo")), None)
                if oferta is None:
                    continue
                recorrido = self._ruta(mapa, (l.x, l.y), xy)
                if recorrido is None:
                    continue
                ruta, metros = recorrido
                cuerpo = C.cuerpo(p, q)
                ident = "comida_mayor:" + uuid.uuid4().hex
                datos, _ = comercio._anotar(ident, [cuerpo["id"], p.dia, oferta["id"]],
                                            servicio, oferta["id"], 1, oferta["precio"])
                coste = oferta["precio"] + math.ceil(self.ajuste("comida_reparto", 2) + metros / 1000)
                if not p.sis.bienestar.financiar("comida_mayor", coste, cuerpo):
                    return False
                p.j.comercio_local.datos = datos
                self.j.comunidad.movilidad.setdefault("servicios", []).append(dict(id=ident, cuerpo=cuerpo["id"], mapa=mapa.id, x=l.x, y=l.y,
                    destino=list(xy), ruta=ruta, hambre=numero(oferta["info"].get("hambre")),
                    sed=numero(oferta["info"].get("sed")), nombre=oferta["nombre"], fecha=p.dia,
                    tipo="comida", estado="en_camino"))
                return True
        return False

    def velocidad_npc(self, q):
        """Los pasajeros conservan su ruta nativa y pagan una única plaza pública."""
        a = getattr(q, "necesidades_npc", {})
        if (not self.elegible(q) or not N._libre(self.p, q)
                or a.get("fase") not in ("camino", "volver") or not a.get("ruta")
                or a.get("mapa") != self.p.mundo.id):
            return q.vel
        cuerpo = C.cuerpo(self.p, q)["id"]
        billete = a.get("transporte_mayor")
        if not billete and self.p.cfg.v.get("servicios_mayores", True) and a.get("transporte_intento") != self.p.dia:
            a["transporte_intento"] = self.p.dia
            recorrido = self._ruta(self.p.mundo, (q.x, q.y), a["ruta"][-1])
            if recorrido and recorrido[1] >= self.ajuste("transporte_minimo_metros", 100):
                precio = math.ceil(self.ajuste("viaje_base", 5) + recorrido[1] / 1000)
                if self.p.sis.bienestar.financiar("transporte_mayor", precio, q):
                    billete = a["transporte_mayor"] = dict(cuerpo=cuerpo, mapa=self.p.mundo.id, dia=self.p.dia)
        if not billete or billete.get("cuerpo") != cuerpo or billete.get("mapa") != self.p.mundo.id:
            return q.vel
        return self.ajuste("transporte_metros_minuto", 250) / 60 / max(.05, N.paso_total(self.p, q))

    def _entregar(self, t, registros):
        entrada = registros.get(t["cuerpo"])
        if entrada is None:
            return
        q, c, r = entrada
        jugador = C.cuerpo(self.p)["id"] == c["id"]
        if jugador and E.observador(self.p):
            return
        obj = self.j if jugador else q
        if obj is not None:
            # Una entrega llega a la dirección solicitada, no teletransporta comida.
            mapa, xy = self._posicion(obj)
            if mapa is None or mapa.id != t["mapa"] or math.dist(xy, t["destino"]) > 30:
                return
            obj.hambre = max(0., numero(obj.hambre) - t["hambre"])
            obj.sed = max(0., numero(obj.sed) - t["sed"])
        elif r is not None:
            l = self.p.lugares.get(r.get("lugar"))
            if l is None or l.mapa != t["mapa"] or math.dist((l.x, l.y), t["destino"]) > 30:
                return
        else:
            return
        if r is not None:
            if isinstance(r.get("fisico"), dict):
                fisico = r["fisico"]
            elif isinstance(r.get("cuerpo"), dict) and "ciclo_vida" in r["cuerpo"]:
                fisico = r["cuerpo"]
            else:
                fisico = r.setdefault("fisico", {})
            for k in ("hambre", "sed"):
                fisico[k] = numero(getattr(obj, k, 0)) if obj is not None else max(0., numero(fisico.get(k)) - t[k])
        c.setdefault("servicios_mayores", {})["ultima_comida"] = dict(fecha=self.p.dia, recibo=t["id"])
        if jugador:
            self.p.decir(tr("Ha llegado tu comida a domicilio: {nombre}.").format(nombre=t["nombre"]), True)

    def pasar(self, minutos, dt=0.):
        if not self.local() or minutos <= 0:
            return
        self.demora += minutos
        if not self.pendientes and self.demora < 30:
            return
        registros = self._registros()
        for t in list(self.pendientes):
            if t.get("estado") != "en_camino":
                self.pendientes.remove(t)
                continue
            entrada = registros.get(t.get("cuerpo"))
            if entrada is None:
                continue
            if entrada[1].get("muerto") or entrada[1].get("desaparecido"):
                self.pendientes.remove(t)
                continue
            distancia = max(0., numero(minutos)) * max(1., self.ajuste("reparto_metros_minuto", 150))
            while t["ruta"] and distancia > 0:
                punto = t["ruta"][0]
                metros = math.dist((t["x"], t["y"]), punto)
                if metros <= distancia:
                    t["x"], t["y"] = punto
                    t["ruta"].pop(0)
                    distancia -= metros
                else:
                    t["x"] += (punto[0] - t["x"]) * distancia / metros
                    t["y"] += (punto[1] - t["y"]) * distancia / metros
                    distancia = 0
            if not t["ruta"]:
                self._entregar(t, registros)
                self.pendientes.remove(t)
        if self.demora < 30:
            return
        self.demora = 0.
        candidatos = [(q, c, r) for q, c, r in registros.values() if q is not None and N.humano(q)
                      and C.edad(self.p, c) >= 65 and numero(getattr(q, "hambre", 0)) >= 40]
        if candidatos:
            for n in range(min(2, len(candidatos))):
                q, c, r = candidatos[(self.cursor + n) % len(candidatos)]
                if N._libre(self.p, q):
                    self.pedir_comida(q, r)
            self.cursor = (self.cursor + 2) % len(candidatos)

    def menu(self):
        p = self.p
        if not self.elegible():
            return
        jugador, cuerpo = p.j, C.cuerpo(p)["id"]
        def vigente():
            return p.j is jugador and C.cuerpo(p)["id"] == cuerpo and self.elegible()
        def pedir():
            if vigente():
                p.decir(tr("Comida encargada; espera en esta dirección.") if self.pedir_comida()
                        else tr("No hay servicio disponible. Comprueba el presupuesto, las existencias y el cupo diario."), True)
        def destinos():
            if not vigente():
                return
            ops = [Opcion(l.nombre, lambda l=l: self.viajar(l) if vigente() else None, ayuda=tr("Viaja por la ruta disponible; el viaje consume una plaza del cupo diario."))
                   for l in p.mundo.lugares.values() if l.tipo != "salida"]
            p.app.abrir(Menu(p.app, tr("Destino del transporte para mayores"), ops))
        p.app.abrir(Menu(p.app, tr("Servicios para mayores"),
                        [Opcion(tr("Transporte gratuito para mayores"), destinos, ayuda=tr("Elige un destino de esta localidad. Se calcula una ruta y pasa el tiempo real del viaje; el fondo público paga.")),
                         Opcion(tr("Pedir comida a domicilio gratuita"), pedir, ayuda=tr("Pide una ración de existencias reales. Espera en la dirección de entrega; el servicio avanza con el reloj del mundo."))]))

    def opciones_lugar(self, l):
        return [Opcion(tr("Servicios para mayores"), self.menu, ayuda=tr("Desde los 65 años: dos viajes diarios y una comida, si hay presupuesto y existencias."))] if self.elegible() and F._aqui(self.p, l) else []

    def opciones_movil(self):
        return [Opcion(tr("Servicios para mayores"), self.menu, ayuda=tr("Desde los 65 años: dos viajes diarios y una comida, si hay presupuesto y existencias."))] if self.elegible() else []
