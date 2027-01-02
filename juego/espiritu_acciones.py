"""Viaje incorpóreo y poderes locales sobre los actores canónicos del mundo."""
import math

import pygame

from .ajustes import Ajustes
from .entidades import Persona
from .i18n import tr
from .menus import Menu, Opcion
from .subsistemas import Subsistema, registrar
from . import espiritu_estado as espiritu, espiritu_guardas as G, posesion_estado as PE
from . import ciclo_vida as C, estres_personas as E, necesidades_npc as N, nucleo_estado as NE
from . import iglesias, sucesion_laboral, movimiento_modos as MM, pacifismo, ultratumba, visitantes_cielo
from . import menus_juego as MJ, combate_interiores as CI

AJ = Ajustes("espiritu_acciones", {
    "intervalo": 1, "radio": 30, "por_paso": 12, "velocidad": 8,
    "velocidad_correr": 16, "paso_manual": .85, "giro": 90,
    "terror_segundos": 3, "miedo_segundos": 12, "alivio": 25, "recarga": 60,
}, {
    "roles_ayuda": ["sacerdote", "cura", "pastor", "voluntario", "dependiente", "tendero", "trabajador_social"],
    "lugares_ayuda": ["iglesia", "comedor_social", "supermercado", "tienda"],
})
FLECHAS = frozenset((pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT))


def _numero(clave, minimo=.01, maximo=10000):
    n = AJ(clave)
    return max(minimo, min(maximo, n)) if math.isfinite(n) else AJ._n[clave]


@registrar
class EspirituAcciones(Subsistema):
    nombre = "espiritu_acciones"

    def __init__(self, p):
        super().__init__(p)
        self.t = self.ahora = self.cursor = self.credito = 0
        self.exposicion = {}
        self.recarga = {}
        self.dueno = None

    def conectar(self, eventos):
        eventos.escuchar("espiritu_entrando", self.entrando)
        eventos.escuchar("espiritu_cambia", self.cambia)
        eventos.escuchar("jugador", self.actualizar)
        eventos.escuchar("tiempo", lambda minutos, dt=0.: visitantes_cielo.tiempo(self.p, minutos))

    def entrando(self, motivo):
        p, j = self.p, self.j
        if j.veh is not None:
            v = j.veh
            posicion = v.x, v.y
            pose = {k: getattr(v, k) for k in ("alt", "fase", "volando", "vz") if hasattr(v, k)}
            p.salir_vehiculo(forzado=True)
            for k, valor in pose.items():
                setattr(v, k, valor)
            j.x, j.y = posicion
        if p.forzando and p.forzando.get("canal"):
            p.forzando["canal"].parar()
        p.pesca = p.forzando = p.caida = p.cubierto = None
        p.paseo_auto = False
        p.app.teclas.difference_update(FLECHAS | {pygame.K_SPACE, pygame.K_LCTRL, pygame.K_RCTRL})
        self.credito = 0

    def cambia(self, antes, despues, motivo):
        self.exposicion.clear()
        self.recarga.clear()
        self.dueno = None
        if despues == "espiritu":
            # Cerrar callbacks físicos solo después del cambio: sus guardas
            # ya ven el modo observador y no conceden premios al cerrarse.
            p = self.p
            while p in p.app.pila and p.app.pila[-1] is not p:
                pantalla = p.app.pila[-1]
                for atributo in ('al_cerrar', 'al_terminar', 'al_aceptar'):
                    if hasattr(pantalla, atributo):
                        setattr(pantalla, atributo, None)
                p.app.cerrar(pantalla)

    def tecla(self, ev):
        p = self.p
        if PE.activa(p) or not espiritu.en_espiritu(p):
            return False
        k, mod = ev.key, getattr(ev, "mod", 0)
        if k in FLECHAS and p.j.veh is None:
            if p.cfg["movimiento"] != "brujula" and k in (pygame.K_LEFT, pygame.K_RIGHT):
                p.j.rumbo = (p.j.rumbo + _numero("giro") * (1 if k == pygame.K_RIGHT else -1)) % 360
                p.decir(p.rumbo_txt(), True)
            elif p.truco("pasos_manuales_libres") and getattr(ev, "nueva_pulsacion", not getattr(ev, "repeat", False)):
                velocidad = self.velocidad()
                self._mover({k}, _numero("paso_manual") / velocidad)
                self.credito += _numero("paso_manual") / velocidad
            return True
        if not espiritu.observador(p):
            return False
        if k == pygame.K_ESCAPE:
            G.permitir(p.app, MJ.pausa, p)
        elif k == pygame.K_F1:
            G.permitir(p.app, MJ.ayuda_teclas, p.app, "pie", bool(getattr(ev, "mando", False)))
        elif k == pygame.K_F5:
            G.permitir(p.app, MJ.guardado_rapido, p)
        elif k == pygame.K_l:
            self.menu_viaje() if mod & pygame.KMOD_SHIFT else G.permitir(p.app, MJ.lista_lugares, p)
        elif k in (pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d):
            p.mirar({pygame.K_w: 0, pygame.K_a: 270, pygame.K_s: 180, pygame.K_d: 90}[k])
        elif k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_j):
            self.inspeccionar()
        elif k == pygame.K_q:
            p.fijar(any_=True)
        elif k in (pygame.K_c, pygame.K_v, pygame.K_t, pygame.K_o, pygame.K_n, pygame.K_k,
                   pygame.K_TAB, pygame.K_b, pygame.K_F1, pygame.K_F3, pygame.K_F4,
                   pygame.K_F5, pygame.K_F6, pygame.K_F7, pygame.K_F8, pygame.K_F9,
                   pygame.K_PAGEUP, pygame.K_PAGEDOWN, pygame.K_PERIOD, pygame.K_HOME, pygame.K_g):
            return False
        elif k == pygame.K_m and not mod & (pygame.KMOD_SHIFT | pygame.KMOD_CTRL):
            return False
        elif k in (pygame.K_LSHIFT, pygame.K_RSHIFT):
            return True
        else:
            G.denegar(p.app)
        return True

    def velocidad(self):
        return _numero("velocidad_correr" if pygame.K_LSHIFT in self.p.app.teclas else "velocidad")

    def _mover(self, teclas, dt):
        p, j = self.p, self.j
        teclas = MM.entrada(p, teclas)
        if p.cfg["movimiento"] == "brujula":
            dx = int(pygame.K_RIGHT in teclas) - int(pygame.K_LEFT in teclas)
            dy = int(pygame.K_UP in teclas) - int(pygame.K_DOWN in teclas)
            longitud = math.hypot(dx, dy)
            if not longitud:
                return
            dx, dy = dx / longitud, dy / longitud
            j.rumbo = math.degrees(math.atan2(dx, dy)) % 360
        else:
            avance = int(pygame.K_UP in teclas) - .6 * int(pygame.K_DOWN in teclas)
            rad = math.radians(j.rumbo)
            dx, dy = math.sin(rad) * avance, math.cos(rad) * avance
        j.x = max(0., min(p.mundo.ancho, j.x + dx * self.velocidad() * dt))
        j.y = max(0., min(p.mundo.alto, j.y + dy * self.velocidad() * dt))

    def mover(self, dt):
        if PE.activa(self.p) or not espiritu.en_espiritu(self.p) or self.j.veh is not None:
            self.credito = 0
            return False
        dt = max(0., min(.05, dt))
        usado = min(self.credito, dt)
        self.credito -= usado
        self._mover(self.p.app.teclas, dt - usado)
        return True

    def inspeccionar(self, lugar=None):
        p = self.p
        if not espiritu.observador(p):
            return False
        l = lugar or p.lugar_al_alcance()
        if l is not None:
            opciones = [Opcion(tr("Escuchar la descripción"), lambda: p.decir(l.nombre + ". " + l.desc, True),
                ayuda=tr("Lee el nombre y la descripción de este lugar sin realizar una acción física."))]
            if CI.es_edificio(l):
                opciones.append(Opcion(tr("Observar el interior"), lambda: self.entrar(l),
                    ayuda=tr("Entra en el edificio para observarlo. Sigues sin poder comprar, combatir ni manipular objetos.")))
            p.app.abrir(Menu(p.app, l.nombre, opciones, espiritu=True))
        else:
            p.fijado_decir() if p.objetivo is not None else p.describir_aqui()
        return True

    def entrar(self, lugar):
        p = self.p
        if not espiritu.observador(p) or p.mundo.lugares.get(lugar.id) is not lugar:
            return False
        return G.permitir(p.app, CI.abrir, p, lugar)

    def menu_viaje(self):
        p, cuerpo, origen = self.p, C.cuerpo(self.p)["id"], self.p.mundo
        epoca = getattr(origen, "epoca", None)
        opciones = []
        for mapa in p.mapas.values():
            if mapa is origen or getattr(mapa, "epoca", None) != epoca or not p.mapa_jugable(mapa.id):
                continue
            def viajar(destino=mapa):
                if (not espiritu.en_espiritu(p) or C.cuerpo(p)["id"] != cuerpo or p.mundo is not origen
                        or p.mapas.get(destino.id) is not destino or not p.mapa_jugable(destino.id)):
                    return
                p.app.cerrar(menu)
                x, y = destino.punto_libre(destino.ancho / 2, destino.alto / 2)
                p.cambiar_mapa(destino.id, x, y, p.j.rumbo)
            opciones.append(Opcion(mapa.nombre, viajar,
                ayuda=tr("Viaja al centro de una zona disponible de esta misma época. Conservas tu forma de espíritu.")))
        menu = Menu(p.app, tr("Viajar como espíritu"), opciones, espiritu=True)
        p.app.abrir(menu)

    def _ayuda(self, q):
        ficha = getattr(q, "ficha", {}) or {}
        roles = {str(ficha.get(k, "")) for k in ("oficio", "rol", "profesion")}
        roles.add(str(getattr(q, "puesto", "")))
        roles.add(q.tipo)
        if roles.intersection(AJ.lista("roles_ayuda")):
            return True
        registro = sucesion_laboral.registro_actor(self.p, q)
        if registro is not None:
            lugar = self.p.lug(registro.get("lugar"))
            if lugar is not None and lugar.tipo in AJ.lista("lugares_ayuda"):
                return True
        ident = getattr(q, "necesidades_lugar", None)
        l = self.p.mundo.lugares.get(ident)
        return bool(l and l.tipo in AJ.lista("lugares_ayuda") and ficha.get("trabajador"))

    def _templos(self, ahora):
        p = self.p
        escena = getattr(p, "_combate_interior", None)
        for iglesia in iglesias.IGLESIAS:
            lugar = p.lug(iglesia["lugar"])
            dentro = escena is not None and escena.l is lugar
            if lugar is None or not p.igl_abierta(iglesia):
                continue
            if not dentro and (lugar.mapa != p.mundo.id or math.hypot(lugar.x - p.j.x, lugar.y - p.j.y) > _numero("radio")):
                continue
            clave = "templo:" + iglesia["id"]
            if ahora < self.recarga.get(clave, -1):
                continue
            self.recarga[clave] = ahora + _numero("recarga")
            p.decir(tr("{cura} siente una presencia bondadosa y renueva su esperanza de ayudar a su comunidad.").format(cura=iglesia["cura"]))

    def actualizar(self, dt):
        p = self.p
        if (dt > 0 and p.app.pila and p.app.pila[-1] is p
                and ultratumba.consultar(p).get("retornos")):
            ultratumba.retornos(p)
        if PE.activa(p) or not espiritu.poderes(p):
            self.exposicion.clear()
            self.recarga.clear()
            self.dueno = None
            return
        cuerpo = C.cuerpo(p)["id"]
        if cuerpo != self.dueno:
            self.exposicion.clear()
            self.recarga.clear()
            self.dueno = cuerpo
        paso = max(0., min(.05, dt))
        self.t += paso
        self.ahora += paso
        intervalo = _numero("intervalo")
        if self.t < intervalo:
            return
        self.t = 0.
        self._templos(self.ahora)
        actores = list(N.actores(p))
        limite = min(len(actores), int(_numero("por_paso", 1, 128)))
        if not limite:
            self.exposicion.clear()
            return
        ahora = self.ahora
        pacifico = pacifismo.activo(p)
        if pacifico:
            self.exposicion.clear()
        for i in range(limite):
            q = actores[(self.cursor + i) % len(actores)]
            if not isinstance(q, Persona) or q.muerto or not N.humano(q) or N.oculto(p, q):
                continue
            ident = C.cuerpo(p, q)["id"]
            if q.dist(*p.pos()) > _numero("radio") or C.edad(p, q) < 18:
                self.exposicion.pop(ident, None)
                continue
            if (q.tipo == "policia" or q.hostil) and (pacifico or NE.miembro(p, q)):
                self.exposicion.pop(ident, None)
                continue
            if q.tipo == "policia":
                if p.sis.sobrenatural.reconoce(q):
                    continue
                if ahora >= self.recarga.get(ident, -1):
                    q.estado, q.t_estado = "huye", _numero("miedo_segundos")
                    E.sumar_npc(p, q, _numero("alivio"))
                    self.recarga[ident] = ahora + _numero("recarga")
                    p.decir(tr("{nombre} retrocede aterrorizado ante el espíritu.").format(nombre=q.nombre))
            elif q.hostil and q.tipo not in ("aliado", "perro", "perro_policia", "jugador"):
                desde = self.exposicion.setdefault(ident, ahora)
                if ahora - desde >= _numero("terror_segundos"):
                    p.danar_persona(q, max(1., q.salud))
                    self.exposicion.pop(ident, None)
            elif self._ayuda(q) and ahora >= self.recarga.get(ident, -1):
                estado = E.estado(p, q)
                estado["estres"] = max(0., estado["estres"] - _numero("alivio"))
                if q.estado == "huye":
                    q.estado, q.t_estado = "pasea", 0.
                self.recarga[ident] = ahora + _numero("recarga")
                p.decir(tr("{nombre} recobra la esperanza y continúa ayudando a los demás.").format(nombre=q.nombre))
        self.cursor = (self.cursor + limite) % len(actores)
        # Memoria acotada incluso al viajar entre mapas sin abandonar el espíritu.
        for tabla in (self.exposicion, self.recarga):
            while len(tabla) > 512:
                del tabla[next(iter(tabla))]
