"""Un solo mando para un cuerpo NPC; el alma conserva su identidad separada."""
import uuid

import pygame

from . import vuelo_actor_estado as VE, equipo_aereo_actor as EA
from . import ciclo_vida as C, espiritu_estado as E, posesion_estado as PE
from . import necesidades_npc as N, inventario_npc as I, control_actor as A
from . import justicia_npc as J, seleccion_robo, movimiento_modos as MM, nucleo_estado as NE
from . import combate_interiores as CI, control_recinto as CR, vehiculo_actor as VA, moto_actor as MA
from . import agua_actor as AA, vista_posesion as VP, compra_actor as CA, trayecto_actor as TA
from . import servicio_conductor as SC
from .estado_infancia import activa as infancia_activa
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar


@registrar
class Posesion(Subsistema):
    nombre = "posesion"

    def __init__(self, p):
        super().__init__(p)
        self._actor = self._jugador = self._mundo = None
        self._cuerpo = None
        self.generacion = uuid.uuid4().hex
        self._retorno_forzoso = False
        self._pendiente = False
        self._supervision = False

    def conectar(self, eventos):
        eventos.escuchar("antes_guardar", self.antes_guardar)
        eventos.escuchar("antes_cambiar_mapa", self.antes_cambiar_mapa)
        eventos.escuchar("jugador", self._paso)

    def activa(self):
        return (self._actor is not None and self._jugador is self.p.j
                and getattr(self.p.app, "partida", None) is self.p)

    def actor(self):
        return self._actor if self.activa() else None

    def supervisando(self):
        return self.activa() and self._supervision

    def vehiculo_dirigido(self):
        """El asiento válido del cuerpo, sin contar pasajeros ni visitas de supervisión."""
        q = self.actor()
        if not PE.dirigido(self.p, q) or q.muerto or q.salud <= 0 or NE.miembro(self.p, q):
            return None
        v = VA.vehiculo(self.p, q)
        if (v is not None and VE.pertenece(self.p, v, q) and v.salud > 0
                and VA.restaurable(self.p, q, self.p.j.posesion.datos)):
            return v
        return None

    def autorizada(self):
        p = self.p
        return E.poderes(p) and not infancia_activa(p) and C.edad(p) >= 18

    def motivo(self, q, *, restaurando=False):
        p = self.p
        if not self.autorizada():
            return tr("La posesión requiere ser un espíritu adulto con los poderes del espíritu activados.")
        if self.activa():
            return tr("Libera el cuerpo actual antes de poseer a otra persona.")
        if (q not in list(N.actores(p)) or getattr(q, "muerto", True) or q.salud <= 0
                or getattr(q, "desaparecido", False) or not N.humano(q)):
            return tr("La persona seleccionada ya no está disponible.")
        nucleo = NE.miembro(p, q)
        if not nucleo and (q.tipo not in ("civil", "banda", "enemigo", "policia") or C.edad(p, q) < 18):
            return tr("Solo se pueden poseer personas adultas elegibles.")
        if any(getattr(q, k, None) is not None for k in ("po_id", "pe_id", "id_red")):
            return tr("Esta persona tiene otro controlador. La posesión de ese papel todavía no está disponible.")
        if not nucleo and (getattr(q, "tag", None) is not None or getattr(q, "de_banda", False)
                or any(getattr(q, k, None) is not None for k in ("puesto", "espera"))
                or getattr(q, "inofensivo", False) or getattr(q, "deportivo", False)
                or q.estado == "sigue" or getattr(q, "rehen", False)
                or J.sometido(p, q) or getattr(q, "_cuidados_compartidos", False)
                or getattr(q, "_tr_conflictos_objetivo", None) is not None):
            return tr("Esta persona tiene otro controlador. La posesión de ese papel todavía no está disponible.")
        if (p.mision or p.trabajo or p.j.veh is not None or getattr(p, "_combate_interior", None) is not None
                or N.oculto(p, q) or getattr(q, "necesidades_npc", {}).get("fase")
                or (any(q in getattr(v, "pasajeros", ()) for v in p.vehiculos)
                    and not (restaurando and VA.restaurable(p, q, p.j.posesion.datos)))
                or p.mundo.tipo == "recinto" or p.transicion):
            return tr("Para iniciar una posesión, tú y la persona debéis estar disponibles a pie, fuera de un recinto y sin viaje, misión o tarea activa.")
        if getattr(q, "mapa", p.mundo.id) != p.mundo.id:
            return tr("La persona seleccionada ya no está disponible.")
        return ""

    def _limpiar_mandos(self):
        p = self.p
        MM.limpiar(p.app)
        p.objetivo = None
        seleccion_robo.invalidar(p)
        p.paseo_auto = False

    def cambiar_contexto(self):
        self.generacion = uuid.uuid4().hex
        self._limpiar_mandos()

    def _cerrar_menus(self):
        p = self.p
        while p in p.app.pila and p.app.pila[-1] is not p:
            pantalla = p.app.pila[-1]
            for nombre in ("al_cerrar", "al_terminar", "al_aceptar"):
                if hasattr(pantalla, nombre):
                    setattr(pantalla, nombre, None)
            p.app.cerrar(pantalla)

    def entrar(self, q, *, restaurando=False):
        motivo = self.motivo(q, restaurando=restaurando)
        if motivo:
            self.p.decir(motivo, True)
            return False
        p = self.p
        if not restaurando and p.sis.sobrenatural.objecion(q):
            return False
        N._preparar(p, q)
        c = C.cuerpo(p, q)
        I.preparar(p, q)
        A.estado(q)
        self._actor, self._jugador, self._mundo = q, p.j, p.mundo
        self._cuerpo, self._pendiente = C.cuerpo(p)["id"], False
        self._retorno_forzoso = False
        self._supervision = NE.miembro(p, q)
        self.generacion = uuid.uuid4().hex
        ancla_aerea = VE.ancla_valida(p, p.j.posesion.datos) if restaurando else None
        vista = p.j.posesion.datos.get("vista") if restaurando and VP.valida(p, p.j.posesion.datos) else None
        p.j.posesion.datos = {"v": 1, "fase": "activa", "alma_cuerpo": self._cuerpo,
                             "modo": "supervision" if self._supervision else "control",
                             "cuerpo": c["id"], "necesidades_id": q.necesidades_id,
                             "mapa": p.mundo.id, "x": q.x, "y": q.y}
        if vista is not None:
            p.j.posesion.datos["vista"] = vista
        if ancla_aerea is not None:
            p.j.posesion.datos["ancla_aerea"] = ancla_aerea
        self._limpiar_mandos()
        self._cerrar_menus()
        self.antes_guardar()
        if self.supervisando():
            if not restaurando:
                p.sis.nucleo.bendecir(q)
            p.decir(tr("Acompañas a {nombre} desde el espíritu. Conserva su voluntad, sus pertenencias y su bendición. M permite retirarte.").format(nombre=q.nombre), True)
            return True
        p.decir(tr("Controlas el cuerpo de {nombre}. Sus límites y pertenencias son los suyos. M permite liberarlo.").format(nombre=q.nombre), True)
        return True

    def liberar(self, motivo="voluntario"):
        if not self.activa():
            return False
        p, q = self.p, self._actor
        ancla_aerea = VE.ancla_valida(p, p.j.posesion.datos)
        if ancla_aerea is not None and not p.sis.viaje_poseido.puede_volver_ancla(ancla_aerea, q):
            if not getattr(self, "_aviso_ancla", False):
                p.decir(tr("El regreso al ancla espera a que termine el servicio local que conserva personas, vehículos o carga. Nada se descarta; el piloto muerto no recibe órdenes."), True)
            if motivo == "contexto" and not self._retorno_forzoso:
                self._retorno_forzoso = True
                self.cambiar_contexto()
                self._cerrar_menus()
            self._aviso_ancla = True
            return False
        self._aviso_ancla = False
        CR.cerrar(p, q)
        if not p.sis.vuelos_npc.soltar_control(q):
            VA.salir(p, q, forzado=True)
        nucleo = self.supervisando()
        if (C.cuerpo(p)["id"] == self._cuerpo
                and C.cuerpo(p, q)["id"] == p.j.posesion.datos.get("cuerpo")):
            I.transferir(p, q)
        if ancla_aerea is None and p.mundo is self._mundo:
            p.j.mapa = p.mundo.id
            p.j.x, p.j.y = q.x, q.y
            p.j.rumbo = A.numero(A.estado(q).get("rumbo"))
        self._actor = self._jugador = self._mundo = None
        self._cuerpo = None
        self._pendiente = False
        self._supervision = False
        self.generacion = uuid.uuid4().hex
        p.j.posesion.datos = {}
        self._limpiar_mandos()
        self._cerrar_menus()
        if ancla_aerea is not None:
            p.sis.viaje_poseido.volver_ancla(ancla_aerea)
        if not E.en_espiritu(p) and not nucleo:
            p.decir(tr("La posesión termina. Vuelves a tu propio cuerpo."), True)
            return True
        p.decir(tr("El cuerpo ha muerto. Vuelves al espíritu sin perder tu vida.") if motivo == "muerte"
                else tr("Te retiras del miembro del núcleo. Conserva sus pertenencias, su voluntad y su bendición.") if nucleo
                else tr("Liberas el cuerpo y vuelves al espíritu. Sus consecuencias permanecen."), True)
        return True

    def al_baja(self, q):
        if self.actor() is q:
            if (C.cuerpo(self.p)["id"] == self._cuerpo
                    and C.cuerpo(self.p, q)["id"] == self.p.j.posesion.datos.get("cuerpo")):
                I.transferir(self.p, q)
            self._pendiente = True

    def vigilar(self):
        if not self.activa():
            self.restaurar()
            return
        p, q = self.p, self._actor
        if q.salud <= 0 and not q.muerto:
            p.herir_por_otro(q, 1., None)
        if self._pendiente or q.muerto:
            self.liberar("muerte")
        elif (self._retorno_forzoso or not self.autorizada() or C.cuerpo(p)["id"] != self._cuerpo
              or q not in list(N.actores(p)) or (p.mundo is not self._mundo and not CR.pertenece(p, q))
              or self._supervision != NE.miembro(p, q)
              or C.cuerpo(p, q)["id"] != p.j.posesion.datos.get("cuerpo")
              or (q.tag is not None and not self._supervision)
              or any(getattr(q, k, None) is not None for k in ("po_id", "pe_id", "id_red"))
              or N.oculto(p, q) or (any(q in getattr(v, "pasajeros", ()) for v in p.vehiculos)
                                      and VA.vehiculo(p, q) is None)):
            self.liberar("contexto")
        else:
            self.antes_guardar()

    def _paso(self, dt):
        self.vigilar()

    def posicion(self):
        q = self.actor()
        return (q.x, q.y) if q is not None else None

    def rumbo(self):
        q = self.actor()
        return A.numero(A.estado(q).get("rumbo")) if q is not None else None

    def mover(self, dt):
        q = self.actor()
        if q is None:
            return False
        if self._retorno_forzoso or not self.autorizada():
            v = VA.vehiculo(self.p, q)
            if v is not None:
                VA.conducir(self.p, q, v, dt, teclas=set())
            return True
        if self.supervisando():
            return True
        if VA.mover(self.p, q, dt) or AA.mover(self.p, q, dt):
            return True
        A.mover(self.p, q, dt)
        if pygame.K_SPACE in MM.entrada(self.p, self.p.app.teclas):
            A.atacar(self.p, q, automatico=True)
        return True

    def recibir(self, dano, atacante=None):
        q = self.actor()
        if q is None:
            return False
        if dano > 0 and not q.muerto:
            self.p.herir_por_otro(q, dano, atacante)
        return True

    def controlar_persona(self, q, dt):
        host = self.actor()
        if host is None or self.supervisando():
            return False
        if q is host:
            if J.sometido(self.p, q):
                J.persona(self.p, q, dt)
            return True
        if q.tag is not None or A.inmovil(self.p, q) or q.tipo not in ("enemigo", "banda", "policia"):
            return False
        busca = J.nivel(self.p, host) > 0 if q.tipo == "policia" else q.hostil
        if not busca or (q.tipo == "banda" and getattr(q, "banda", None)
                         and q.banda == getattr(host, "banda", None)):
            return False
        a = I.arma(self.p, q)
        e = A.estado(q)
        e["ataque"] = max(0., A.numero(e.get("ataque")) - dt)
        distancia = q.dist(host.x, host.y)
        alcance = max(1., min(30., A.numero(a.get("alcance"), 1)))
        if distancia > alcance * .6:
            self.p._andar_hacia(q, host.x, host.y, max(1., q.vel), dt)
        A.atacar(self.p, q, host, automatico=True)
        return True

    def antes_guardar(self):
        q = self.actor()
        if q is not None:
            d = self.p.j.posesion.datos
            x, y = N.posicion_guardada(self.p, q)
            d.update(x=x, y=y, mapa=self._mundo.id)
            v = VA.vehiculo(self.p, q)
            if v is not None:
                d.update(vehiculo=v._rv_id, viaje=v.conductor_npc["recibo"])
            else:
                d.pop("vehiculo", None)
                d.pop("viaje", None)
            s = getattr(self.p, "_combate_interior", None)
            if CR.pertenece(self.p, q, s):
                d["interior"] = s.control.guardar()
            else:
                d.pop("interior", None)

    def antes_cambiar_mapa(self):
        if self.activa():
            self.p.decir(tr("Este viaje requiere liberar el cuerpo primero."), True)
            self.liberar("viaje")

    def mapa_carga(self, guardado):
        return VP.mapa_carga(self.p, guardado)

    def guardar_vista(self, jugador):
        return VP.guardar(self.p, jugador)

    def vista_remota(self):
        d = self.p.j.posesion.datos
        return VP.valida(self.p, d) and self.p.j.mapa != self.p.mundo.id

    def invalidar_carga(self):
        self.p.j.posesion.datos = {}
        MM.limpiar(self.p.app)
        self._actor = self._jugador = self._mundo = None
        self._cuerpo = None
        self._pendiente = False
        self._supervision = False
        self.generacion = uuid.uuid4().hex

    def restaurar(self):
        if self.activa() or getattr(self.p.app, "partida", None) is not self.p:
            return False
        self.p.sis.viaje_poseido.restaurar_objetos()
        d = self.p.j.posesion.datos
        if not isinstance(d, dict) or d.get("v") != 1 or d.get("fase") != "activa":
            return False
        candidatos = [q for q in N.actores(self.p) if getattr(q, "ciclo_vida", {}).get("id") == d.get("cuerpo")
                      and getattr(q, "necesidades_id", None) == d.get("necesidades_id")]
        if (len(candidatos) != 1 or d.get("alma_cuerpo") != C.cuerpo(self.p)["id"]
                or d.get("mapa") != self.p.mundo.id
                or (d.get("modo", "control") == "supervision") != NE.miembro(self.p, candidatos[0])
                or self.motivo(candidatos[0], restaurando=True)):
            self.p.j.posesion.datos = {}
            self.p.decir(tr("El cuerpo guardado ya no está disponible. Continúas como espíritu.") if E.en_espiritu(self.p)
                         else tr("La posesión termina. Vuelves a tu propio cuerpo."), True)
            return False
        interior = d.get("interior")
        if not self.entrar(candidatos[0], restaurando=True):
            return False
        if interior is not None:
            lugar = CR.valida_guardado(self.p, candidatos[0], interior)
            if lugar is not None and CI.es_edificio(lugar):
                CI.abrir(self.p, lugar, continuacion=interior)
        return True

    def opcion_entrada(self, valida):
        p, generacion = self.p, self.generacion
        q = seleccion_robo.obtener_seleccion(p) or p.objetivo
        cuerpo = C.cuerpo(p, q)["id"] if q in p.personas else None
        def entrar():
            if valida() and self.generacion == generacion and q in p.personas and C.cuerpo(p, q)["id"] == cuerpo:
                self.entrar(q)
        if q is not None and NE.miembro(p, q):
            return Opcion(tr("Acompañar al miembro del núcleo seleccionado"), entrar,
                          ayuda=tr("Comparte tu presencia espiritual y su bendición sin quitarle el control ni sus pertenencias."))
        return Opcion(tr("Poseer a la persona seleccionada"), entrar,
                      ayuda=tr("Requiere poderes del espíritu y una persona adulta libre de otro controlador. El cuerpo conserva sus límites normales."))

    def menu(self):
        p, generacion, q = self.p, self.generacion, self.actor()
        if q is None or q.muerto or q.salud <= 0 or self._retorno_forzoso:
            return
        def valido():
            return (self.activa() and self.generacion == generacion and self.actor() is q
                    and bool(p.app.pila) and p.app.pila[-1] is menu)
        def liberar():
            if valido():
                self.liberar()
        def apagar():
            if valido():
                p.truco_alternar("espiritu_poderes")
                self.vigilar()
        def tratar():
            if valido() and not self.supervisando():
                p.sis.salud_social.tratar(q=q)
        def hiperimpulsor():
            if valido() and not self.supervisando():
                EA.comprar(p, q)
        def queroseno():
            if valido() and not self.supervisando():
                avion = VA.vehiculo(p, q)
                if avion is not None:
                    EA.repostar(p, q, avion)
        def compra():
            if valido() and not self.supervisando():
                CA.menu_lotes(p, q)
        def casco():
            if valido() and not self.supervisando():
                MA.comprar_casco(p, q)
        def rendirse():
            if valido() and not self.supervisando():
                J.confesar(p, q)
        def arma():
            if valido() and not self.supervisando():
                b = I.preparar(p, q)
                b["enfundada"] = not b.get("enfundada", False)
                p.decir(I.arma(p, q)["nombre"], True)
        def resumen():
            b = I.preparar(p, q)
            return tr("{nombre}: salud {salud}, dinero {dinero}, munición {municion}, aliento {aliento}.").format(
                nombre=q.nombre, salud=int(q.salud), dinero=b["dinero"], municion=b["municion"],
                aliento=int(A.estado(q)["aliento"]))
        def entrar_edificio():
            if valido() and not self.supervisando():
                CI.entrar_poseido(p)
        opciones = [
            Opcion(resumen, ayuda=tr("Son los recursos del NPC, separados de tus pertenencias espirituales.")),
            Opcion(tr("Liberar el cuerpo"), liberar, ayuda=tr("Termina la posesión y recupera el control de tu propio cuerpo.") if not E.en_espiritu(p)
                   else tr("Deja a la persona con su estado real y toma sus pertenencias. A pie vuelves al espíritu en su posición; tras pilotar una aeronave vuelves a tu ancla y el aparato sigue físicamente, sin mandos prestados.")),
            Opcion(tr("Desactivar poderes y liberar"), apagar, ayuda=tr("Conserva los demás ajustes de trucos y termina la posesión.")),
            Opcion(tr("Alternar puños y arma del cuerpo"), arma, ayuda=tr("Solo utiliza el arma y la munición reales de esta persona.")),
            Opcion(tr("Compra que lleva este cuerpo"), compra, ayuda=tr("Consulta caducidades. Pulsa Intro sobre un alimento o bebida aptos para tomar una unidad con este cuerpo.")),
            Opcion(tr("Solicitar atención médica"), tratar, ayuda=tr("Requiere llegar a un centro abierto y sigue las reglas normales de atención a los NPC.")),
            Opcion(lambda: tr("Comprar casco para este cuerpo: {precio} euros").format(precio=MA.precio_casco(p)), casco,
                ayuda=tr("Debes estar a pie, fuera de un interior físico y junto a un concesionario de motos abierto. El cuerpo paga el casco con su propio dinero y lo usa al montar; el casco del espíritu no lo protege.")),
            Opcion(lambda: tr("Comprar hiperimpulsor para este cuerpo: {precio} euros").format(precio=EA.precio()), hiperimpulsor,
                ayuda=tr("A pie junto a un campo aéreo abierto, paga el precio normal con el dinero del cuerpo. El equipo del espíritu no sirve. El hiperimpulsor conserva las restricciones de pista y suelo.")),
            Opcion(tr("Entregarse y confesar"), rendirse, ayuda=tr("Las consecuencias judiciales pertenecen al cuerpo y continúan después de liberarlo.")),
        ]
        v = VA.vehiculo(p, q)
        def motor():
            if valido() and VA.vehiculo(p, q) is v:
                VA.motor(p, q)
        def coche():
            if valido() and not self.supervisando():
                self._cerrar_menus()
                if v is not None and VA.vehiculo(p, q) is v:
                    VA.salir(p, q)
                elif v is None:
                    VA.cercano(p, q)
        if not self.supervisando() and getattr(p, "_combate_interior", None) is None:
            opciones.append(Opcion(tr("Salir del vehículo del cuerpo") if v is not None else tr("Entrar en un vehículo cercano con este cuerpo"),
                coche, ayuda=tr("Usa un coche, una moto, una bicicleta, un barco o una aeronave en tierra, abierta y libre. Sus averías y consecuencias pertenecen al conductor real. Las bicicletas no necesitan motor ni combustible. Las caídas de moto o bicicleta afectan a ese cuerpo y a su propio casco. Detén el vehículo antes de salir. En el aire, F solicita el descenso elegido; M permite liberar el cuerpo y dejar el aparato siguiendo su física.")))
            if v is not None and not VA.bicicleta(v):
                opciones.append(Opcion(tr("Alternar motor del vehículo del cuerpo"), motor,
                    ayuda=tr("Enciende o apaga su motor. No repone combustible ni repara averías.")))
            if v is not None and self.vehiculo_dirigido() is v:
                opciones.extend(SC.opciones(p, q, v, valido))
        def trayecto():
            if valido() and not self.supervisando() and VA.vehiculo(p, q) is v:
                TA.menu(p, q, v)
        def navegar():
            if valido() and not self.supervisando():
                if not AA.viajar(p, q, v):
                    p.decir(tr("Acerca el cuerpo a un muelle enlazado y detén el barco antes de viajar."), True)
        if not self.supervisando() and getattr(p, "_combate_interior", None) is None:
            opciones.append(Opcion(tr("Zarpar, atracar o salir nadando por el muelle"), navegar,
                ayuda=tr("Viaja con el mismo cuerpo y barco. El alma conserva su mapa y sus bienes hasta que liberes el cuerpo.")))
        if not self.supervisando() and v is None and getattr(p, "_combate_interior", None) is None:
            opciones.append(Opcion(tr("Entrar en el edificio cercano con este cuerpo"), entrar_edificio,
                ayuda=tr("Acércate a una puerta abierta. El cuerpo camina dentro con sus recursos y límites; Escape lo devuelve a la puerta. No usa las pertenencias ni los permisos del espíritu.")))
            opciones.append(Opcion(tr("Viajar en tren con este cuerpo"), trayecto,
                ayuda=tr("Junto a la estación, el cuerpo paga su billete y viaja como pasajero con sus pertenencias.")))
        elif not self.supervisando() and v is not None and v.modelo.get("vuela"):
            opciones.append(Opcion(tr("Repostar la aeronave del cuerpo"), queroseno,
                ayuda=tr("En tierra y detenido junto a un campo abierto. Cobra el queroseno al cuerpo una sola vez y no usa dinero del espíritu.")))
            opciones.append(Opcion(tr("Volar a otra localidad con este cuerpo"), trayecto,
                ayuda=tr("En tierra, detén la aeronave junto a un campo y deja el motor en marcha. El vuelo directo consume tiempo y el queroseno del aparato.")))
        if self.supervisando():
            opciones = [Opcion(resumen, ayuda=tr("El miembro del núcleo decide y actúa por sí mismo. No cede sus pertenencias ni su voluntad.")),
                        Opcion(tr("Retirarse del miembro del núcleo"), liberar, ayuda=tr("La persona conserva sus bienes y su bendición. Volver a acompañarla refuerza sus capacidades beneficiosas.")),
                        opciones[2]]
        if E.forma(p).get("poderes"):
            opciones = [o for o in opciones if o.accion is not apagar]
        menu = Menu(p.app, tr("Cuerpo poseído"), opciones, espiritu=True)
        p.app.abrir(menu)

    def tecla(self, ev):
        q = self.actor()
        if q is None:
            return False
        self.vigilar()
        if self.actor() is not q or q.muerto or q.salud <= 0 or self._retorno_forzoso:
            return True
        p, k = self.p, ev.key
        if self.supervisando():
            if k in (pygame.K_m, pygame.K_i, pygame.K_ESCAPE):
                self.menu()
            elif k == pygame.K_q:
                A.seleccionar(p, q)
            elif k in (pygame.K_v, pygame.K_c):
                p.decir(tr("{nombre}: salud {salud}.").format(nombre=q.nombre, salud=int(q.salud)), True)
            elif k == pygame.K_F1 or (k not in (pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_LCTRL, pygame.K_RCTRL)
                                      and getattr(ev, "nueva_pulsacion", True)):
                p.decir(tr("Acompañas al miembro del núcleo sin dirigirlo. Q observa objetivos; M, I o Escape permiten retirarte. Conserva sus pertenencias y sigue tomando sus propias decisiones."), True)
            return True
        if VA.vehiculo(p, q) is not None:
            if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                AA.viajar(p, q, VA.vehiculo(p, q))
            elif k == pygame.K_d and getattr(ev, "nueva_pulsacion", True):
                v = VA.vehiculo(p, q)
                if v.modelo.get("vuela") and p.truco_tiempo(1.) > 0:
                    p.sis.vuelos_npc.despegar(q, v)
            elif k == pygame.K_f:
                VA.salir(p, q)
            elif k in (pygame.K_LCTRL, pygame.K_RCTRL):
                A.atacar(p, q)
            elif k == pygame.K_e:
                VA.motor(p, q)
            elif k == pygame.K_q:
                A.seleccionar(p, q)
            elif k in (pygame.K_w, pygame.K_c, pygame.K_v, pygame.K_k):
                v = self.vehiculo_dirigido()
                if v is not None:
                    p.decir(SC.informar(p, q, v, k), True)
            elif k in (pygame.K_m, pygame.K_i, pygame.K_ESCAPE):
                self.menu()
            elif k == pygame.K_F1 and p.app.mando.habla_botones():
                v = self.vehiculo_dirigido()
                if v is not None:
                    p.app.decir(p.app.mando.ayuda_conductor(p, v), True)
            elif k == pygame.K_F1:
                p.decir(tr("Cuerpo conductor: flechas conducen, Espacio frena, Control dispara y E alterna el motor. Las bicicletas usan pedales sin combustible ni gasto de aliento. En una aeronave, D despega y sube, A baja y F solicita el descenso seguro, libre o con su hiperimpulsor. W dice altura y queroseno. En tierra, F sale detenido. Enter zarpa o atraca en barco. M abre sus recursos y los vuelos directos desde un campo. Al liberar un piloto en vuelo, el aparato continúa con mandos neutros y el espíritu vuelve a su ancla.")
                        + " " + tr("C anuncia tu posición, K el rumbo y W el estado del vehículo. M permite repostar con el dinero del cuerpo."), True)
            return True
        if k == pygame.K_f:
            VA.cercano(p, q)
        elif k == pygame.K_x and AA.en_agua(p, q):
            AA.bucear(p, q)
        elif k in A.FLECHAS:
            if p.truco_tiempo(1.) > 0 and MM.preferencia(p, "agua" if AA.en_agua(p, q) else "pie") != "brujula" and k in (pygame.K_LEFT, pygame.K_RIGHT):
                e = A.estado(q)
                e["rumbo"] = (A.numero(e.get("rumbo")) + A.AJ("giro") * (1 if k == pygame.K_RIGHT else -1)) % 360
        elif k == pygame.K_q:
            A.seleccionar(p, q)
        elif k == pygame.K_SPACE:
            A.atacar(p, q)
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if not (p.mundo.tipo == "mar" and AA.viajar(p, q)):
                A.recoger(p, q)
        elif k in (pygame.K_m, pygame.K_i, pygame.K_ESCAPE):
            self.menu()
        elif k == pygame.K_F1:
            p.decir(tr("Posesión: flechas para moverte, Mayúsculas para correr con aliento limitado, Q para seleccionar, Espacio para atacar y Enter para recoger dinero, munición o un arma. M, I o Escape abren el cuerpo y permiten liberarlo. M permite entrar a pie en un edificio cercano abierto. F entra en un vehículo abierto, libre y detenido, incluidas aeronaves posadas. Desde M puedes zarpar o salir a nadar en un muelle. En el agua, X alterna buceo y Enter permite salir por un muelle. Desde M puedes tomar un tren en la estación, volar desde un campo con una aeronave o consumir alimentos de este cuerpo."), True)
        elif k in (pygame.K_v, pygame.K_c):
            p.decir(tr("{nombre}: salud {salud}.").format(nombre=q.nombre, salud=int(q.salud)), True)
        elif k not in (pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_LCTRL, pygame.K_RCTRL):
            p.decir(tr("Esta acción todavía requiere liberar el cuerpo. M abre la posesión."), True)
        return True
