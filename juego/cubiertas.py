"""Interiores móviles aislados de la calle, con actores reales y servicios a pie."""
import math
import weakref

import pygame

from . import alivio_actividades as AA, combate_interiores as CI, control_recinto as CR, paseo_recinto as PR
from . import movimiento_modos as MM, charla, encuentros_viaje, salvamento, trucos_tiempo, relevo_pasaje, embarque_pasaje
from .entidades import Persona
from .i18n import tr
from .menus import Menu, Opcion
from .mundo import Lugar
from .pasaje import ocupantes


def estancias(tipo):
    if tipo == "asiento":
        return {"asientos": (tr("Asiento del pasajero"), 50, 44)}
    zonas = {"asientos": (tr("Asientos"), 50, 44), "aseos": (tr("Aseos"), 42, 41)}
    if tipo == "cochera":
        zonas.update(mando=(tr("Oficina de la cooperativa"), 50, 60), camas=(tr("Almacén"), 58, 41))
        return zonas
    if tipo in ("puerto", "aeropuerto"):
        zonas["mando"] = (tr("Información de salidas"), 50, 60)
    elif tipo in ("avion", "carga"):
        zonas["mando"] = (tr("Cabina de vuelo"), 50, 60)
    elif tipo in ("crucero", "barco", "ferry"):
        zonas["mando"] = (tr("Puente de mando"), 50, 60)
    else:
        zonas["mando"] = (tr("Puesto de conducción"), 50, 60)
    if tipo not in ("autobus", "tranvia"):
        zonas["camas"] = (tr("Camarotes") if tipo in ("crucero", "barco", "ferry") else tr("Sala de descanso"), 58, 41)
    if tipo in ("avion", "tren", "crucero", "ferry", "aeropuerto", "puerto"):
        zonas.update(comer=(tr("Restaurante"), 42, 49), tienda=(tr("Tienda"), 58, 49),
                     ocio=(tr("Sala de juegos"), 58, 55))
    if tipo in ("crucero", "aeropuerto", "puerto"):
        zonas["piscina"] = (tr("Piscina"), 42, 55)
    return zonas


class Plano:
    """Un pasillo central da acceso a las salas laterales."""

    def __init__(self, zonas):
        self.zonas = zonas
        self.puntos = [dict(id=k, nombre=n, x=x, y=y) for k, (n, x, y) in zonas.items()]
        self.limite = 12 if len(zonas) > 4 else 9

    def transitable(self, x, y):
        if not (abs(x - 50) <= self.limite and 38 <= y <= 62):
            return False
        return abs(x - 50) <= 2 or all(abs(y - t) >= .5 for t in (45, 52, 58))

    def punto_libre(self, x, y):
        x, y = max(50 - self.limite, min(50 + self.limite, x)), max(38., min(62., y))
        return (x, y) if self.transitable(x, y) else (50., y)

    def ruta(self, x0, y0, x1, y1):
        destino = self.punto_libre(x1, y1)
        if any(min(y0, y1) < t < max(y0, y1) for t in (45, 52, 58)):
            return [(50., y0), (50., y1), destino]
        return [destino]

    def cerca(self, x, y):
        return next((k for k, (_, a, b) in self.zonas.items() if math.hypot(x - a, y - b) < 2.2), None)

    def describir(self, x, y):
        k = self.cerca(x, y)
        return self.zonas[k][0] if k else tr("Pasillo central")


def _estado(p, objeto, tren, *, crear=True):
    if tren is not None:
        # Dos tranvías pueden tener datos idénticos. Conservar la tripulación por
        # identidad, fuera del tráfico serializado, solo mientras sigan en servicio.
        activos = {id(t): t for t in getattr(p, "tranvias", ())}
        regional = getattr(p, "tren", None)
        if regional is not None:
            activos[id(regional)] = regional
        cache = getattr(p, "_cabinas_ferro", None)
        if cache is None:
            if not crear:
                return {}
            cache = p._cabinas_ferro = {}
        for k, (vehiculo, _) in tuple(cache.items()):
            if activos.get(k) is not vehiculo:
                del cache[k]
        clave = id(tren)
        if activos.get(clave) is not tren:
            return {}
        if clave not in cache:
            if not crear:
                return {}
            cache[clave] = (tren, {})
        return cache[clave][1]
    if not hasattr(p, "_salas_transporte"):
        p._salas_transporte = weakref.WeakKeyDictionary()
    return p._salas_transporte.setdefault(objeto, {})


class APlanta(CR.Control):
    def vehiculo(self):
        return None


class Cubierta(CI.Escena):
    a_bordo = True

    def __init__(self, p, tipo, nombre, *, vehiculo=None, viaje=None, lugar=None, tren=None, mando=False):
        self.tipo, self.vehiculo, self.viaje, self.mando = tipo, vehiculo, viaje, mando
        self.terminal = lugar is not None
        self.litera_disponible = True
        self.travesia_vigente = None
        self.encargo = None
        self.zonas = estancias(tipo)
        self.sentado = tipo == "asiento"
        self.exterior, self._apartado = p.j.veh, False
        l = Lugar({"id": "pasaje_" + tipo, "nombre": nombre, "xy": p.pos(),
                   "tipo": "pasaje", "edificio": True}, p.mundo)
        super().__init__(p, l)
        self.control = APlanta(self)
        self.mundo.plano = Plano(self.zonas)
        self.estado = _estado(p, vehiculo or viaje or lugar, tren)
        if viaje is not None:
            viaje._titular_pasaje = p.j
        self.objetos = self.estado.setdefault("objetos", [])
        self.fuegos = self.estado.setdefault("fuegos", [])
        self.explosiones = self.estado.setdefault("explosiones", [])
        self.posiciones = self.estado.setdefault("sitios", {})
        self.rondas = {}
        self.conductor = None
        self._poblar()
        self.salvamento = None
        if vehiculo and vehiculo.modelo.get("familia_local") in salvamento.HISTORICOS:
            self.salvamento = self.estado.setdefault("salvamento", salvamento.Salvamento())
        self._zona, self.aviso = "asientos", True
        self.tiempo = self._dt_calle = 0.
        self._en_trafico = bool(vehiculo and vehiculo.ia == "trafico" and not mando and
                                not vehiculo.modelo.get("barco") and not vehiculo.modelo.get("vuela"))

    @staticmethod
    def identificar(q, nombre, genero, edad, oficio):
        # Solo se llama para el reparto de las misiones históricas, no para el pasaje.
        q._tripulante_historia = True
        # Una sola ficha por tripulante. Volver a cubierta conserva su confianza y sus decisiones.
        if not getattr(q, "ficha", None):
            q.nombre = nombre
            if (q.tono > 1.1) != (genero == "m"):
                q.tono = 1.28 if genero == "m" else .94
            charla.ficha(q).update(nombre=nombre, apellido="", genero=genero, edad=edad, oficio=oficio)

    def _poblar(self):
        tipo = self.tipo
        reales = ocupantes(self.vehiculo)
        self.gente = reales + self.estado.get("invitados", [])
        for i, q in enumerate(reales):
            self.posiciones.setdefault(q, (49. + i % 3, 44. - i // 3 % 5))
        equipo = self.estado.setdefault("equipo", {})

        def puesto(clave, nombre, sala, *otras, dx=0.):
            _, x, y = self.zonas[sala]
            if clave not in equipo:
                q = equipo[clave] = Persona("civil", x + dx, y, nombre=nombre)
                q.estado = "quieto"
                self.posiciones[q] = q.x, q.y
            q = equipo[clave]
            if not getattr(q, "desaparecido", False):
                self.gente.append(q)
                if otras:
                    self.rondas[q] = [self.zonas[z][1:] for z in (*otras, sala)]
            return q

        aire = tipo in ("avion", "carga")
        agua = tipo in ("crucero", "barco", "ferry")
        if not self.mando and not self.terminal:
            self.conductor = next((q for q in reales if q not in getattr(self.vehiculo, "_pasaje_invitados", ())), None)
            if (self.conductor is None and "guia" not in self.estado.get("bajados", ())
                    and (tipo != "asiento" or getattr(self.vehiculo, "ia", None) == "trafico")):
                self.conductor = puesto("guia", tr("Piloto") if aire else tr("Capitán") if agua else tr("Conductor"),
                                        "mando" if tipo != "asiento" else "asientos", dx=-1.)
        if tipo == "asiento":
            return
        if aire or agua or self.terminal:
            relevo = puesto("relevo", tr("Copiloto de vuelo") if aire else tr("Segundo de a bordo") if agua else tr("Agente de información"),
                            "mando", dx=1.)
            if self.mando:
                self.conductor = relevo
        if "comer" in self.zonas:
            puesto("mesa", tr("Camarero"), "comer", "asientos")
            puesto("tienda", tr("Dependienta"), "tienda")
            puesto("sala", tr("Auxiliar de sala") if self.terminal else tr("Auxiliar de a bordo"),
                   "asientos", "ocio", "comer", dx=-1.)
            puesto("servicio", tr("Camarera"), "ocio", "comer")
        if self.vehiculo and self.vehiculo.modelo.get("familia_local") in salvamento.HISTORICOS:
            tecnica = puesto("tecnica", "Lidia", "tienda", "mando", dx=-1.)
            musico = puesto("musico", "Bruno", "ocio", "asientos", dx=1.)
            oficial = puesto("oficial", "Inés", "mando", "comer", dx=2.)
            self.identificar(tecnica, "Lidia", "m", 31, tr("mecánica"))
            self.identificar(musico, "Bruno", "h", 36, tr("músico"))
            self.identificar(oficial, "Inés", "m", 38, tr("primera oficial"))
        if tipo != "caravana":
            if "pasaje" not in self.estado.get("bajados", ()):
                puesto("pasaje", tr("Viajera"), "asientos", "camas" if "camas" in self.zonas else "mando", dx=1.)
            if "viajero" not in self.estado.get("bajados", ()):
                puesto("viajero", tr("Viajero"), "asientos", "tienda" if "tienda" in self.zonas else "aseos", dx=2.)

    def control_valido(self):
        v = self.vehiculo
        return (super().control_valido() and not self.terminada and
                self.p.j.veh is (None if self._apartado else self.exterior)
                and (v is None or not v.muerto and v.salud > 0))

    def activar(self):
        if not self.control_valido():
            return False
        self._apartado = True
        self.p.j.veh = None
        try:
            return super().activar()
        finally:
            if self._contexto is None:
                self._reponer()

    def _reponer(self):
        if self._apartado and self.control.vigente() and self.p.j.veh is None:
            self.p.j.veh = self.exterior
        self._apartado = False

    def restaurar(self):
        try:
            super().restaurar()
        finally:
            self._reponer()

    def cerrado(self):
        super().cerrado()
        if self._en_trafico and not self.vehiculo.muerto and self.vehiculo in self.p.vehiculos:
            self.vehiculo.vel = 0.
            self.vehiculo.t_choque = max(self.vehiculo.t_choque, self.p.t + 2.)
        self.estado.update(objetos=self.objetos, fuegos=self.fuegos, explosiones=self.explosiones)
        if self.vehiculo is not None and not self.mando:
            if self.vehiculo in self.p.vehiculos and self.control.vigente() and self.p.mundo is self.control.mundo:
                embarque_pasaje.desembarcar(self.p, self.vehiculo)
            self.p.pas_puertas(self.vehiculo, asientos=["delante_der"])

    def paso_pasaje(self, dt):
        self._dt_calle = dt
        self.tiempo += dt
        for q, ronda in self.rondas.items():
            if q.muerto or q.hostil or q.estado != "quieto" or q.salud <= 0 or q is self.control.host:
                continue
            x, y = ronda[0]
            if q.dist(x, y) < .3:
                if int(self.tiempo + q.id) % 6 == 0:
                    ronda.append(ronda.pop(0))
                continue
            ruta = self.mundo.ruta(q.x, q.y, x, y)
            proximo = next((a for a in ruta if q.dist(*a) > .2), (x, y))
            self.p._andar_hacia(q, *proximo, 1.3, dt)

    def ayuda(self):
        if self.tipo == "asiento":
            return tr("Asiento del pasajero. J para conversar, L para ver las opciones y F para bajar.")
        return tr("Flechas para caminar. L lista las zonas. Intro usa el servicio o el asiento. J conversa, Q apunta y Espacio ataca. F vuelve.")

    def al_entrar(self):
        if self.aviso:
            self.aviso = False
            self.app.decir(self.l.nombre + ". " + self.ayuda(), True)

    def tecla(self, ev):
        k = ev.key
        if not self.control_valido() or self.p.transicion:
            return super().tecla(ev)
        if k in (pygame.K_ESCAPE, pygame.K_f):
            if getattr(ev, "nueva_pulsacion", True):
                self.app.cerrar(self)
            return
        if k == pygame.K_F1:
            paseo = " " + PR.ayuda() if PR.vigente(self) else ""
            return self.app.decir(self.ayuda() + " " + CI.RR.ayuda() + paseo, True)
        if k == pygame.K_l:
            return self.lista()
        mod = getattr(ev, "mod", 0)
        navegar = (not mod & (pygame.KMOD_CTRL | pygame.KMOD_ALT)
                   and (k == pygame.K_u or k in (pygame.K_b, pygame.K_BACKQUOTE) and not mod & pygame.KMOD_SHIFT))
        if self.sentado and (k in MM.FLECHAS or navegar):
            if getattr(ev, "nueva_pulsacion", not getattr(ev, "repeat", False)):
                self.app.decir(self.ayuda() if self.tipo == "asiento" else tr("Pulsa Intro para levantarte."), True)
            return
        if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if not getattr(ev, "nueva_pulsacion", True):
                return
            zona = self.mundo.plano.cerca(*self.xy)
            if self.sentado or (zona and not any(o.dist(*self.xy) < 3 for o in self.objetos)):
                return self.usar(zona)
        return super().tecla(ev)

    def guia(self):
        """U sin destino permite marcar una zona. L conserva su acceso directo."""
        if PR.vigente(self):
            self.lista(marcar=True)

    def lista(self, *, marcar=False):
        def ir(clave):
            if not self.app.pila or self.app.pila[-1] is not menu:
                return
            self.app.cerrar(menu)
            if not self.control_valido() or not self.app.pila or self.app.pila[-1] is not self:
                return
            nombre, x, y = self.zonas[clave]
            if marcar:
                if PR.vigente(self):
                    self.elegir_punto(next(z for z in self.mundo.plano.puntos if z["id"] == clave))
                    self.app.decir(nombre + ". " + PR.ayuda(), True)
                return
            self.sentado = self.tipo == "asiento"
            self.elegir_punto(None)
            self.xy, self._zona = (x, y), clave
            self.app.decir(nombre + ". " + self.descripcion(clave), True)

        ops = [Opcion(tr("{zona}, a {m} metros").format(zona=z[0], m=round(math.dist(self.xy, z[1:]))),
                      lambda k=k: ir(k), ayuda=PR.ayuda() if marcar else self.descripcion(k)) for k, z in self.zonas.items()]
        if marcar:
            menu = Menu(self.app, tr("Puntos del interior"), ops)
            return self.app.abrir(menu)
        elegida = next((op for z, op in zip(self.mundo.plano.puntos, ops) if z is self.destino), None)
        if self.encargo and (k := self.encargo.zona()) in self.zonas:
            ops.insert(0, Opcion(self.encargo.aviso(), lambda: ir(k), ayuda=self.descripcion(k)))
        if not self.terminal:
            ops += relevo_pasaje.opciones(self, lambda: menu)
            ops += embarque_pasaje.opciones(self.p, self.vehiculo, lambda: menu, self)
            ops += encuentros_viaje.opciones(self.p, self.gente, self.vehiculo, conduciendo=self.mando)
        if self.salvamento:
            ops += self.salvamento.opciones(self, lambda: menu)
        menu = Menu(self.app, self.l.nombre, ops)
        if elegida is not None:
            menu.i = ops.index(elegida)
        self.app.abrir(menu)

    def descripcion(self, k):
        if self.encargo and k == self.encargo.zona():
            return self.encargo.aviso() + " " + tr("Pulsa Intro para usar este servicio.")
        if self.tipo == "cochera" and k == "camas":
            return tr("Almacén")
        if k == "camas" and not self.litera_disponible:
            return tr("Aún no tienes litera. Pulsa F para volver al diario y elige Trabajar en cubierta.")
        if k == "asientos":
            return self.ayuda() if self.tipo == "asiento" else tr("Intro para sentarte o levantarte.")
        if k == "tienda":
            return tr("Intro para comprar un botiquín por 20 euros.")
        if k == "comer":
            return tr("Intro para comer y beber por 8 euros.")
        if k == "mando":
            return tr("Intro identifica al personal de servicio.")
        return tr("Pulsa Intro para usar este servicio.")

    def usar(self, k):
        p, j = self.p, self.p.j
        if self.tipo == "asiento":
            return self.lista()
        if self.encargo and not self.sentado and self.encargo.usar(k):
            return
        if self.tipo == "cochera" and k == "camas":
            return self.app.decir(tr("Almacén"), True)
        if self.sentado or k == "asientos":
            self.paseo.detener()
            self.sentado = not self.sentado
            return self.app.decir(tr("Te sientas.") if self.sentado else tr("Te levantas."), True)
        if k == "mando":
            personal = [q.nombre for q in self.gente if not q.muerto and math.dist(self.posiciones[q], self.xy) <= 3]
            return self.app.decir(", ".join(personal) or tr("No queda nadie de servicio."), True)
        if k == "aseos":
            return p.decir(p.sis.bano.ir(), True)
        if k == "tienda":
            if p.pagar(20):
                j.objetos["botiquin"] = j.objetos.get("botiquin", 0) + 1
                p.decir(tr("Guardas el botiquín."), True)
            return
        if k == "camas" and not self.litera_disponible:
            return self.app.decir(self.descripcion(k), True)
        recibo = AA.preparar(p)
        if k == "comer":
            if not p.pagar(8):
                return
            j.hambre, j.sed = max(0., j.hambre - 45), max(0., j.sed - 40)
            texto = tr("Terminas el plato y la bebida.")
        elif k == "camas":
            j.sueno = max(0., j.sueno - 25)
            texto = tr("Descansas un rato.")
        elif k == "piscina":
            p.vp_ganar_forma(1)
            p.son("agua_limpia")
            texto = tr("Nadas un largo en la piscina.")
        elif k == "ocio":
            p.cambiar_animo(3)
            texto = tr("Juegas una partida en la sala de juegos.")
        else:
            return
        AA.terminar(p, recibo)
        self.app.decir(texto, True)

    def actualizar(self, dt):
        self._dt_calle = 0.
        super().actualizar(dt)
        if self.terminada or not self.control_valido() or self.app.pila[-1] is not self:
            return
        k = self.mundo.plano.cerca(*self.xy)
        if k != self._zona:
            self._zona = k
            if k:
                self.app.decir(self.zonas[k][0] + ". " + self.descripcion(k))
        if self._en_trafico and self._dt_calle and self.vehiculo in self.p.vehiculos:
            v, p = self.vehiculo, self.p
            if self.conductor is None or self.conductor.muerto or self.conductor.salud <= 0:
                v.vel = 0.
            elif v.ia == "trafico":
                # Ya fuera del contexto de la sala. No simular el atropello del propio pasajero.
                p.actualizar_vehiculos(self._dt_calle, vehiculos=[v])
                if not v.muerto:
                    p.j.x, p.j.y = v.x, v.y
        if self.viaje is not None and hasattr(self.viaje, "salir_teletransporte"):
            # La llegada pertenece al billete. Nunca se cierra un menú por debajo de la cubierta.
            dt = trucos_tiempo.paso_actividad(self.p, dt)
            if dt <= 0:
                return
            tranvia = hasattr(self.viaje, "paradas")
            final = not tranvia or self.viaje.bajar or self.viaje.i == len(self.viaje.paradas) - 1
            if final and self.viaje.t + dt >= (self.viaje.tramo if tranvia else self.viaje.total):
                self.app.cerrar(self)
            self.viaje.actualizar(dt)
