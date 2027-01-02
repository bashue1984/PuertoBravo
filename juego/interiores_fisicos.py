"""Navegación, cuerpos presentes y compra nativa en interiores físicos."""
import math

import pygame

from . import acceso_vehiculo, paseo_recinto, plano_interior, necesidades_npc as N, ciclo_vida as C, encuentros, sanatorios
from . import espiritu_estado, posesion_estado, nucleo_estado as NE, equipo_especial, premisas_identidad as PI, compra_actor as CA
from .personal_interiores import Personal
from .visitas_interiores import Visitas
from .interior_compra import Compras
from .caja_clientes import CajaClientes
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar


def _atajos(s):
    if getattr(s, "acceso_libre", False):
        return tr("L enumera los puntos. Intro junto a la puerta sale al exterior. Escape pausa. Mayúsculas Escape vuelve al menú del lugar.")
    return tr("L enumera los puntos. Intro junto a la puerta sale al exterior.")


def _ayuda_fachada():
    return tr("Las flechas te mueven entre los muebles. Intro identifica el punto cercano. J permite hablar, Q selecciona personas e I abre tus pertenencias.")


@registrar
class InterioresFisicos(Subsistema):
    nombre = "interiores_fisicos"

    def __init__(self, p):
        super().__init__(p)
        self.personal = Personal(self)
        self.compras = Compras(self)
        self.caja = CajaClientes(self)
        self.visitas = Visitas(p)

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self.visitas.calle)
        eventos.escuchar("antes_cambiar_vista_actor", self.visitas.limpiar)
        eventos.escuchar("antes_guardar", self._antes_guardar)
        eventos.escuchar("antes_cambiar_mapa", self._salir_mapa)
        eventos.escuchar("mapa_cargado", self._mapa_cargado)

    def _salir_mapa(self):
        self.visitas.limpiar()
        self.caja.cancelar()
        self.personal.salir_mapa()

    def _antes_guardar(self):
        self.caja.cancelar()
        self.personal.guardar()
        self.compras.pedidos.clear()

    def _mapa_cargado(self):
        self.personal.actores.clear()
        self.compras.pedidos.clear()

    def plano(self, l):
        return plano_interior.cargar(self.p, l)

    def tiene_plano(self, l):
        return self.plano(l) is not None

    def abierto(self, l):
        p = self.p
        origen = PI.origen(p, l)
        if origen is None:
            return False
        veto = p.j.locales_vetados.get(origen.id, {})
        return (not (veto and p.dia <= int(veto.get("hasta", 0)))
                and p.lugar_abierto(origen) and encuentros.local_abierto(p, l)[0])

    def permite_entrada(self, l):
        p = self.p
        if not self.tiene_plano(l):
            return True
        actor = posesion_estado.actor(p) or p.j
        v = getattr(actor, "veh", None)
        x, y = p.pos()
        if (p.lugares.get(l.id) is not l or p.mundo.lugares.get(l.id) is not l or l.mapa != p.mundo.id
                or math.hypot(l.x - x, l.y - y) > (acceso_vehiculo.radio(p, l, 16) if v and actor is p.j else 7) or p.transicion
                or actor.salud <= 0 or getattr(actor, "muerto", False)):
            return False
        if actor is not p.j:
            return True  # El puerto de posesión comprueba el acceso propio del NPC.
        return (espiritu_estado.en_espiritu(p) or self.abierto(l)
                and not p.entrada_vetada(l) and not p.portero_no_deja(l) and not p.hon_negativa(l))

    def _personal(self, s):
        if not s.plano.datos.get("fachada"):
            return self.personal.preparar(s.l, s.plano)

    def iniciar(self, s, guardado=None, *, fachada=False):
        s.plano = plano_interior.cargar(self.p, s.l, con_fachada=fachada)
        if s.plano is None:
            return
        s.mundo.plano = s.plano
        s._rutas_interior, s._salidas_interior = {}, []
        d = guardado if isinstance(guardado, dict) else {}
        s._posiciones_guardadas = d.get("posiciones", {}) if isinstance(d.get("posiciones"), dict) else {}
        s._cuerpos_posiciones = {}
        if not posesion_estado.activa(self.p):
            s.xy = s.plano.entrada
        s._dependiente_fisico = self._personal(s)

    def vigente(self, s):
        p = self.p
        return (not s.terminada and p.app.partida is p and getattr(p, "_combate_interior", None) is s
                and s in p.app.pila and s.control_valido()
                and p.lugares.get(s.l.id) is s.l and p.mapas.get(s.l.mapa) is s.mundo.origen
                and p.mundo in (s.mundo, s.mundo.origen) and not p.transicion)

    def posiciones(self, s):
        if s.plano is None:
            return
        p = self.p
        actor = s.controlador()
        for q in s.gente:
            if q is actor:
                continue
            ident = C.cuerpo(p, q)["id"]
            previo = s._cuerpos_posiciones.get(q)
            if previo != ident:
                xy = s._posiciones_guardadas.get(ident)
                if not (isinstance(xy, (list, tuple)) and len(xy) == 2
                        and all(isinstance(n, (int, float)) and math.isfinite(n) for n in xy)):
                    xy = ((s.plano.datos["personal_x"], s.plano.datos["personal_y"])
                          if q is getattr(s, "_dependiente_fisico", None) else s.plano.entrada)
                s.posiciones[q] = s.plano.punto_libre(*xy)
                s._cuerpos_posiciones[q] = ident
            else:
                s.posiciones[q] = s.plano.punto_libre(*s.posiciones[q])

    def guardar_posiciones(self, s):
        if s.plano is None:
            return {}
        return {"posiciones": {C.cuerpo(self.p, q)["id"]: list(s.posiciones[q])
                               for q in s.gente if q in s.posiciones and q is not s.controlador()}}

    def dependiente(self, s):
        q = getattr(s, "_dependiente_fisico", None)
        return q if (q in s.gente and q.salud > 0 and not q.muerto and not NE.espiritual(self.p, q)
                     and not equipo_especial.incapacitado(self.p, q)) else None

    def antes(self, s):
        if s.plano is None:
            if self.vigente(s):
                self.visitas.preparar(s)
            return True
        if PI.es_alias(s.l):
            self.p.sis.premisas_epocas.reconciliar()
        if not self.vigente(s):
            return False
        s._dependiente_fisico = self._personal(s)
        s.actualizar_actores()
        self.caja.vigilar(s)
        self.visitas.preparar(s)
        return True

    def paso(self, s, dt):
        if getattr(s, "a_bordo", False):
            return s.paso_pasaje(dt)
        self.visitas.paso(s, dt)
        if s.plano is None or dt <= 0:
            return
        p = self.p
        clientes = s.plano.datos["clientes"]
        indice = 0
        for q in list(s.gente):
            if q is s.controlador() or not N.humano(q) or not N._libre(p, q):
                continue
            fase = getattr(q, "necesidades_npc", {}).get("fase")
            destino_caja = self.caja.destino(s, q)
            if fase not in ("cuidado", "salir") and destino_caja is None:
                continue
            puesto = clientes[indice % len(clientes)]
            destino = destino_caja or (s.plano.entrada if fase == "salir" else (puesto["x"], puesto["y"]))
            indice += 1
            if q.dist(*destino) <= .5:
                if fase == "salir" and q not in s._salidas_interior:
                    s._salidas_interior.append(q)
                continue
            clave = C.cuerpo(p, q)["id"], fase, destino
            ruta = s._rutas_interior.get(q)
            if ruta is None or ruta["clave"] != clave:
                ruta = s._rutas_interior[q] = {"clave": clave, "puntos": s.plano.ruta(q.x, q.y, *destino)}
            while ruta["puntos"] and q.dist(*ruta["puntos"][0]) <= .5:
                ruta["puntos"].pop(0)
            if ruta["puntos"]:
                p._andar_hacia(q, *ruta["puntos"][0], p.sis.servicios_mayores.velocidad_npc(q), dt)

    def despues(self, s, dt):
        if dt <= 0 or not self.vigente(s):
            return
        self.visitas.despues(s, dt)
        if s.plano is None:
            return
        p = self.p
        self.caja.cobrar(s)
        for q in s._salidas_interior:
            if q.necesidades_npc.get("fase") == "salir" and q in p.personas:
                N._cuerpo(p, q, 0)
                if q.necesidades_npc.get("fase") == "volver":
                    q.necesidades_npc["interior_origen"] = s.l.id
        s._salidas_interior.clear()
        candidatos = []
        for q in N.actores(p):
            a = getattr(q, "necesidades_npc", {})
            if q not in s.gente and (a.get("fase") == "camino" and a.get("lugar") == s.l.id
                                    or a.get("fase") == "volver" and a.get("interior_origen") == s.l.id):
                candidatos.append(q)
        candidatos.sort(key=lambda q: q.dist(s.l.x, s.l.y))
        for q in candidatos[:s.plano.datos["aproximaciones_max"]]:
            N.persona(p, q, dt)

    def anunciar(self, s):
        if s.plano is None:
            return False
        if not self.vigente(s):
            return True
        # Una Escena se reutiliza al volver al mismo local. La plantilla es
        # solo el recinto: sus empleados vivos se reconcilian en cada entrada.
        s._dependiente_fisico = self._personal(s)
        s.actualizar_actores()
        if s.plano.datos.get("fachada"):
            self.p.decir(tr("{lugar}. Personas presentes: {n}. L enumera los puntos. F1 explica los controles.").format(
                lugar=s.l.nombre, n=sum(not q.muerto for q in s.gente + s.visitantes if q is not s.control.host)), True)
            return True
        if sanatorios.es_centro(s.l):
            self.p.decir(s.l.nombre + ". " + sanatorios.ayuda(), True)
            return True
        self.p.decir(tr("Paseo libre en {lugar}. L enumera la puerta, las estanterías y el mostrador. Intro usa el punto cercano. "
                       "Las personas presentes conservan sus cuerpos y pertenencias. F1 explica los controles.").format(lugar=s.l.nombre), True)
        return True

    @staticmethod
    def pose(s):
        return s.pose_control() if s._contexto is not None else (*s.xy, s.rumbo)

    def _puntos(self, s):
        p = self.p
        x, y, _ = self.pose(s)
        opciones = []

        def marcar(z, texto):
            if not p.app.pila or p.app.pila[-1] is not pantalla or not self.vigente(s):
                return
            if s.control.host is not None:
                return p.decir(texto, True)
            p.app.cerrar(pantalla)
            if paseo_recinto.vigente(s):
                s.elegir_punto(z)
                p.decir(texto + " " + paseo_recinto.ayuda(), True)

        for punto in s.plano.puntos:
            distancia = round(math.hypot(punto["x"] - x, punto["y"] - y), 1)
            rumbo = round(math.degrees(math.atan2(punto["x"] - x, punto["y"] - y))) % 360
            texto = tr("{punto}: {distancia} metros, rumbo {rumbo}.").format(
                punto=tr(punto["nombre"]), distancia=distancia, rumbo=rumbo)
            opciones.append(Opcion(texto, lambda z=punto, t=texto: marcar(z, t),
                                   ayuda=paseo_recinto.ayuda() if s.control.host is None else
                                   tr("Es una referencia física. No teletransporta al jugador ni entrega productos.")))
        punto = s.plano.cerca(x, y, s.plano.datos["radio_interaccion"])
        def usar():
            if p.app.pila and p.app.pila[-1] is pantalla and self.vigente(s):
                p.app.cerrar(pantalla)
                self._usar(s, punto)
        if punto is not None:
            opciones.append(Opcion(tr("Usar el punto cercano"), usar,
                                   ayuda=_ayuda_fachada() if s.plano.datos.get("fachada")
                                   else sanatorios.ayuda() if sanatorios.es_centro(s.l)
                                   else tr("Usa la puerta, el mostrador o la estantería que está a tu alcance.")))
        pantalla = Menu(p.app, tr("Puntos del interior"), opciones, espiritu=True)
        p.app.abrir(pantalla)

    def _salir(self, s):
        p = self.p
        self.compras.cancelar(s)
        p.app.cerrar(s)
        while p.app.pila and p.app.pila[-1] is not p and isinstance(p.app.pila[-1], Menu):
            p.app.cerrar(p.app.pila[-1])
        p.son("puerta", cat="interfaz")

    def _usar(self, s, punto):
        if punto is None or not self.vigente(s):
            return False
        x, y, _ = self.pose(s)
        if math.hypot(punto["x"] - x, punto["y"] - y) > s.plano.datos["radio_interaccion"]:
            return False
        if punto["tipo"] == "salida":
            self._salir(s)
            return True
        if s.plano.datos.get("fachada"):
            return self._usar_fachada(s, punto, x, y)
        poseido = posesion_estado.activa(self.p)
        if poseido and CA.actor(self.p, s) is None:
            return True
        if not poseido and espiritu_estado.observador(self.p):
            self.p.decir(tr(punto["nombre"]), True)
            return True
        if not (CA.abierto(self.p, s) if poseido else self.abierto(s.l)):
            self.p.decir(tr("La tienda está cerrada. La salida sigue disponible."), True)
            return True
        if sanatorios.es_centro(s.l):
            return sanatorios.usar(self, s, punto)
        if punto["tipo"] == "estante":
            return self.compras.estante(s, punto)
        return self.compras.mostrador(s)

    def _usar_fachada(self, s, punto, x, y):
        p = self.p
        if (punto["id"] in {"mostrador", "taquilla", "recepcion", "barra", "control"}
                and s.control.host is None and len(p.app.pila) > 1 and p.app.pila[-1] is s
                and isinstance(p.app.pila[-2], Menu)):
            # Regresa al menú de la propia puerta. No repite su acción ni inventa una caja.
            p.son("menu_ok", cat="interfaz")
            p.app.cerrar(s)
            return True
        nombre = tr(punto["nombre"])
        if s.plano.datos.get("pista") and punto["id"] != "control":
            p.decir(nombre + ". " + tr("Pulsa F1 para consultar el siguiente control de la pista."), True)
            return True
        dx, dy = s.plano.entrada[0] - x, s.plano.entrada[1] - y
        p.decir(tr("{punto}. Salida a {distancia} metros, rumbo {rumbo}.").format(
            punto=nombre, distancia=round(math.hypot(dx, dy), 1), rumbo=round(math.degrees(math.atan2(dx, dy))) % 360), True)
        return True

    def tecla(self, s, ev):
        if s.plano is None or not self.vigente(s):
            return False
        p, k = self.p, ev.key
        if k == pygame.K_l:
            self._puntos(s)
            return True
        if k == pygame.K_F1 and s.plano.datos.get("fachada"):
            guia = s.ensayo.guia() if getattr(s, "acceso_libre", False) and s.plano.datos.get("pista") else ""
            p.decir((_ayuda_fachada() + " " + _atajos(s) + " " + guia).strip(), True)
            return True
        if k == pygame.K_F1 and sanatorios.es_centro(s.l):
            p.decir(sanatorios.ayuda() + " " + _atajos(s), True)
            return True
        if k == pygame.K_F1:
            p.decir(tr("Flechas para caminar. Intro en una estantería prepara un pedido y en el mostrador permite pagarlo. "
                       "Q selecciona personas, I abre tus pertenencias y E conserva las reglas del robo.") + " " + _atajos(s), True)
            return True
        if k not in (pygame.K_RETURN, pygame.K_KP_ENTER):
            return False
        x, y, _ = self.pose(s)
        punto = s.plano.cerca(x, y, s.plano.datos["radio_interaccion"])
        if any(not getattr(o, "recogido", False) and o.dist(x, y) < 3 for o in s.objetos):
            return False
        return self._usar(s, punto)

    def cerrado(self, s):
        self.visitas.cerrar(s)
        self.personal.despedir(s)
        self.caja.cancelar(s)
        self.compras.cancelar(s)
        self.personal.guardar()
