"""Paseantes locales que cruzan puertas sin duplicar personas ni sustituir al personal."""
import math

from . import combate_interiores as CI, equipo_especial, necesidades_npc as N, policia_personal
from . import nucleo_estado as NE, vigilancia_bugs, justicia_npc, posesion_estado, espiritu_estado
from . import seguimiento_remoto, trucos_robo, traje_sigilo, traje_sigilo_estado
from . import programa_diario as PD, persecucion_puertas as PP, viajeros_peatones, turnos_peatones as T
from .calle_ausencia import TE_BUSCAN
from .entidades import Persona


class Visitas:
    def __init__(self, p):
        self.p = p
        self.rutas = {}
        self.proxima = 0.
        self.indice = 0
        self.entrada = None
        self.turno_puerta = 0

    def salida_permitida(self, l):
        return PP.salida_permitida(self.p, l)

    def salir_mapa(self, l, mapa_id):
        return PP.salir_mapa(self, l, mapa_id)

    def _autonomo(self, q, persecucion=False):
        p = self.p
        return (N.humano(q) and (q.tag is None or persecucion and q.tag in TE_BUSCAN) and q.activo and q.tipo != "aliado"
                and not any(getattr(q, k, None) for k in ("prision_id", "rehen", "acecha", "deportivo",
                            "de_banda", "ko", "reducido", "atrop_suelo", "t_gas", "_cuidados_compartidos",
                            "necesidades_lugar", "_tr_conflicto"))
                and getattr(q, "puesto", None) is None and not q.necesidades_npc.get("fase")
                and not posesion_estado.controlado(p, q) and not justicia_npc.sometido(p, q)
                and not equipo_especial.incapacitado(p, q) and not NE.espiritual(p, q)
                and not N._ocupado(p, q) and not p.sis.rutinas_vehiculos.reserva_trayecto(q)
                and (not (q.hostil or persecucion) or p.sis.salud_social.puede_combatir(q)))

    def _libre(self, q):
        return (self._autonomo(q) and not q.hostil and q.estado in ("pasea", "quieto")
                and N._libre(self.p, q))

    def _persigue(self, q, victima, *, en_camino=False):
        p = self.p
        if (q is victima or q.estado in ("huye", "sigue") or getattr(q, "inofensivo", False)
                or not self._autonomo(q, victima is p.j and PP.activa(p)) or NE.unidos(p, q, victima) or justicia_npc.reformado(p, q)):
            return False
        otro = getattr(q, "_tr_conflictos_objetivo", None)
        if victima is not p.j:
            return (otro is victima and N.humano(victima)
                    and (en_camino or getattr(q, "_tr_conflictos_hasta", 0) >= p.t))
        if otro is not None or espiritu_estado.en_espiritu(p):
            return False
        if q.tipo == "policia":
            # La orden de búsqueda puede llegar justo al abrir la puerta.
            patrulla = (not q.hostil and q.estado in ("quieto", "pasea") and PP.activa(p)
                        and not getattr(getattr(q, "coche", None), "auxilio", None)
                        and not getattr(q, "_tr_rebelde_id", None) and not NE.miembro(p, q))
            return PP.busca(p) and policia_personal.interviene(p, q) and (patrulla or q.hostil and q.estado == "ataca")
        if not q.hostil:
            return False
        if q.tipo == "banda":
            return q.avisado
        return q.estado == "ataca" or getattr(q, "agresor", False)

    def _testigos(self, l, victima):
        # Solo se sigue a una víctima visible. Con seguimiento activo, la ruta
        # puede rodear obstáculos entre el testigo y la puerta.
        p = self.p
        ampliar = victima is p.j and PP.activa(p)
        testigos = []
        for q in p.personas:
            if (q in self.rutas or q.tipo == "banda" and q.hostil and not q.avisado or q.dist(l.x, l.y) > (60 if ampliar else 22) or getattr(q, "mapa", None) not in (None, l.mapa)
                    or not self._persigue(q, victima) or vigilancia_bugs.conservar(p, q)
                    or not justicia_npc.linea_visible(p, q, victima)):
                continue
            n = max(1, math.ceil(q.dist(l.x, l.y) * 2))
            if ampliar or all(p.mundo.transitable(q.x + (l.x-q.x)*i/n, q.y + (l.y-q.y)*i/n) for i in range(n+1)):
                if victima is p.j and q.tipo == "policia" and not q.hostil:
                    q.hostil, q.estado = True, "ataca"
                testigos.append(q)
        return testigos

    def ver_entrada(self, l):
        """Una instantánea al cruzar físicamente. Nunca se vuelve a mirar desde el menú."""
        p = self.p
        self.entrada = None
        if (not N.local(p) or not CI.es_edificio(l) or p.mundo.lugares.get(l.id) is not l
                or p.transicion or getattr(p, "_combate_interior", None) or getattr(p, "_local", None)
                or getattr(p, "_directo_portatil", False) or seguimiento_remoto.oyente(p) is not None
                or p.jus_preso() or posesion_estado.activa(p) or espiritu_estado.en_espiritu(p)
                or not PP.presente(p, l)):
            return
        seguir = PP.activa(p)
        if seguir and p.j.puntos_busqueda and not p.j.estrellas and p.pol_local() and not p.truco_sin_busqueda():
            # Un escape puede abrir la siguiente puerta antes del primer fotograma de calle.
            p.actualizar_policia(0.)
        self.entrada = (l, p.t, p.pos(), self._testigos(l, p.j), PP.coches(p, l) if seguir else [], seguir)
        # Un aliado que te acompaña no abandona la escolta para hacer una visita autónoma.
        if l.tipo == "ropa" and self._abierto(l):
            for q in p.personas:
                if (q.tipo == "aliado" and N.humano(q) and NE.miembro(p, q) and q.dist(l.x, l.y) <= 2.5
                        and not q.hostil and not equipo_especial.incapacitado(p, q)):
                    traje_sigilo.comprar_npc(p, q, l, trucos_robo._bolsillo(p, q))

    def cruzar(self, s):
        p, l = self.p, s.l
        if getattr(p, "_local", None) is None:
            self.ver_entrada(l)  # Entrada directa, también al forzar una cerradura.
        entrada, self.entrada = self.entrada, None
        seguir = bool(entrada and entrada[5] and PP.activa(p))
        if (not entrada or entrada[0] is not l or (not seguir and entrada[1] != p.t) or entrada[2] != p.pos()
                or not PP.presente(p, l) or traje_sigilo_estado.activo(p)
                or p.mundo is not s.mundo.origen or p.jus_preso() or posesion_estado.activa(p)
                or getattr(p, "_directo_portatil", False) or seguimiento_remoto.oyente(p) is not None):
            return
        perseguidores = entrada[3]
        if seguir:
            perseguidores += PP.desplegar(self, entrada[4], PP.busca(p))
            if l.id == "mf_prision" and p.jus().get("fugado") and PP.busca(p):
                s._aviso_fuga = max(1., p.t_policia)
        for q in perseguidores:
            if (q in p.personas and q not in self.rutas and q not in s.gente and self._persigue(q, p.j)
                    and getattr(q, "mapa", None) in (None, l.mapa) and q.dist(l.x, l.y) <= 65):
                self._programar(l, q, p.j)

    def _candidato(self, q):
        p = self.p
        return (q not in self.rutas and getattr(q, "mapa", None) in (None, p.mundo.id)
                and self._libre(q) and N.disponible_para_servicio(p, q)
                and not vigilancia_bugs.conservar(p, q))

    def _abierto(self, l):
        p = self.p
        return (p.mundo.lugares.get(l.id) is l and p.lugares.get(l.id) is l
                and p.mundo.id == l.mapa and CI.es_edificio(l) and N._abierto(p, l)
                and not CI.motivo_puerta(p, l))

    def _peaton(self, l):
        """Al entrar directamente desde otro mapa aún puede faltar la población de calle."""
        p, m = self.p, self.p.mundo
        if m.tipo not in ("ciudad", "pueblo", "interior") or m.peatones <= 0:
            return None
        n = sum(q.tipo in ("civil", "banda") and not q.tag and not q.muerto for q in p.personas)
        if n >= m.peatones:
            return None
        # Como en Partida._pos_perimetro, usar una acera real de la misma manzana.
        q = Persona("civil", l.x, l.y)
        q.bloque, q.u = viajeros_peatones.acera(m, l)
        p._pos_perimetro(q)
        p.personas.append(q)
        return q

    def _invitar(self, l, escena=None, *, acto=False):
        p = self.p
        if not self._abierto(l):
            return
        candidatos = (q for q in p.personas if (escena is None or q not in escena.gente)
                      and q.dist(l.x, l.y) <= (100 if escena else 30 if acto else 5) and self._candidato(q))
        q = min(candidatos, key=lambda a: a.dist(l.x, l.y), default=None)
        if (escena and (q is None or q.dist(l.x, l.y) > 10)
                and not any(r["lugar"] is l and not r["persigue"] and not r.get("oficio") for r in self.rutas.values())):
            q = self._peaton(l) or q
        if q is None:
            return
        self._programar(l, q)

    def _programar(self, l, q, persigue=None):
        puerta = l.x, l.y
        directo = q.dist(*puerta) <= 1
        if persigue and not directo:
            n = math.ceil(q.dist(*puerta)*2)
            directo = all(self.p.mundo.transitable(q.x+(l.x-q.x)*i/n, q.y+(l.y-q.y)*i/n) for i in range(n+1))
        ruta = [] if directo else self.p.mundo.ruta(q.x, q.y, *puerta)
        self.indice += 1
        self.rutas[q] = dict(lugar=l, origen=(q.x, q.y), ruta=ruta or [puerta], persigue=persigue,
                             turno=self.indice, espera=6. + self.indice % 7, tiempo=0.)
        q._visita_local = "camino"

    def en_cita(self, s, q):
        r = self.rutas.get(q)
        return bool(r and r["lugar"] is s.l and r.get("cita"))

    def recibir_cita(self, s, q):
        """Mantener al invitado en la sala hasta salir, con su cuerpo original en la puerta."""
        if not self.en_cita(s, q):
            self._programar(s.l, q)
            self.rutas[q].update(cita=True, ruta=[], regreso=False)
            q._visita_local = "dentro"
        if q not in s.visitantes:
            s.visitantes.append(q)
        s.posiciones[q] = s.xy

    def pasear_tras_cita(self, s, q):
        """El invitado vuelve al paseo normal, incluida la salida por la puerta."""
        if self.en_cita(s, q):
            r = self.rutas[q]
            r.pop("cita")
            fin = self._destino(s, r["turno"])
            r["ruta"] = s.mundo.ruta(*s.posiciones[q], *fin)

    def _andar(self, q, r, dt):
        puntos = r["ruta"]
        while puntos and q.dist(*puntos[0]) <= .55:
            puntos.pop(0)
        if not puntos:
            return True
        p = self.p
        antes = q.x, q.y
        velocidad = (3.7 if q.tipo == "policia" else 3.3) if r["persigue"] else q.vel
        if q.estado == "huye":
            velocidad = 4.6
        p._andar_hacia(q, *puntos[0], velocidad, min(dt, .1))
        if hasattr(q, "_interior_pos_original") and antes != (q.x, q.y):
            q.t_paso -= dt
            if q.t_paso <= 0:
                q.t_paso = .5
                p.son("paso_npc", xy=(q.x, q.y), ref=3, maxd=28, vol=.45, tono=q.tono)
        return False

    def _soltar(self, q):
        self.rutas.pop(q, None)
        q.__dict__.pop("_visita_local", None)

    def _volver(self, q, r):
        q._visita_local = "volver"
        r["tiempo"] = 0.
        r["ruta"] = self.p.mundo.ruta(q.x, q.y, *r["origen"]) if q.dist(*r["origen"]) > 1 else []

    def _exterior(self, dt, s=None):
        p = self.p
        for q, r in list(self.rutas.items()):
            l = r["lugar"]
            if q not in p.personas or l.mapa != p.mundo.id or p.mundo.lugares.get(l.id) is not l:
                self._soltar(q)
                continue
            if s and q in s.visitantes:
                if r.pop("salir", False):
                    self._retirar(s, q)
                    self._volver(q, r)
                continue
            victima = r["persigue"]
            if victima is not None:
                if (s is None or l is not s.l or not self._persigue(q, victima, en_camino=True)
                        or victima is not p.j and victima not in s.visitantes):
                    self._soltar(q)
                    continue
            elif not self._libre(q):
                self._soltar(q)
                continue
            if q._visita_local == "dentro":
                if T.trabajar(self, q, r, dt):
                    continue
                r["espera"] -= dt
                if r["espera"] <= 0:
                    if not s:
                        p.son("puerta_salir", xy=(l.x, l.y), vol=.4, maxd=22)
                    self._volver(q, r)
                continue
            r["tiempo"] += dt
            if r["tiempo"] > 100:
                self._soltar(q)
            elif self._andar(q, r, dt):
                if q._visita_local == "volver":
                    self._soltar(q)
                elif r.get("viaje") is not None:
                    viajeros_peatones.cruzar(self, q, r)
                elif q.dist(l.x, l.y) > 1.5 or (not victima and not self._abierto(l)):
                    self._volver(q, r)
                else:
                    if s and l is s.l:
                        for otro in self._testigos(l, q):
                            self._programar(l, otro, q)
                    q._visita_local = "dentro"
                    T.tomar_turno(self, q, r)
                    if not victima and l.tipo == "ropa" and (r["turno"] % 4 == 1 or NE.miembro(p, q)):
                        traje_sigilo.comprar_npc(p, q, l, trucos_robo._bolsillo(p, q))
                    if p.objetivo is q:
                        p.objetivo = None
                    if not s:
                        p.son("puerta_entrar", xy=(l.x, l.y), vol=.4, maxd=22)

    def calle(self, minutos, dt):
        """También se ven entradas y salidas desde la calle, sin adelantar el reloj."""
        p = self.p
        if (dt <= 0 or getattr(p, "_combate_interior", None) or p.transicion
                or not N.local(p) or not p.app.pila or p.app.pila[-1] is not p
                or p.mundo.tipo not in ("ciudad", "pueblo", "interior")):
            return
        self._exterior(dt)
        self.proxima -= dt
        if self.proxima > 0 or len(self.rutas) >= 3:
            return
        self.proxima = 4.
        # Buscar solo las puertas cercanas; nunca inventar un destino en otra planta.
        puertas = [l for l in p.mundo.lugares.values() if math.dist((l.x, l.y), p.pos()) < 48
                   and CI.es_edificio(l)]
        if p.cfg["vida_comunidades"]:
            for l in puertas:
                if PD.en_curso(p, l) and not any(r["lugar"] is l for r in self.rutas.values()):
                    n = len(self.rutas)
                    self._invitar(l, acto=True)
                    if len(self.rutas) > n:
                        return
        if viajeros_peatones.proponer(self) or T.asignar(self):
            return
        if puertas:
            self._invitar(puertas[self.turno_puerta % len(puertas)])
            self.turno_puerta += 1

    @staticmethod
    def _puerta(s):
        return s.mundo.plano.entrada if s.mundo.plano is not None else (50., 39.)

    @staticmethod
    def _destino(s, turno):
        plano = s.mundo.plano
        visitas = getattr(plano, "por_id", {}).get("visitas")
        if visitas:
            return visitas["x"], visitas["y"]
        clientes = plano.datos.get("clientes") if plano is not None else None
        if clientes:
            puesto = clientes[turno % len(clientes)]
            return puesto["x"], puesto["y"]
        return s.mundo.punto_libre(44 + 6 * (turno % 3), 50 + 3 * (turno % 4))

    def preparar(self, s):
        if self.p.mundo is not s.mundo.origen or not N.local(self.p):
            return
        for q in list(s.visitantes):
            if getattr(q, "_locutorio", None):
                continue
            if q not in self.rutas or q not in self.p.personas or q in s.gente or getattr(q, "desaparecido", False):
                self._retirar(s, q)
                self._soltar(q)
        for q, r in self.rutas.items():
            if (r["lugar"] is not s.l or q._visita_local != "dentro" or q not in self.p.personas
                    or q in s.visitantes or q in s.gente
                    or not (self._persigue(q, r["persigue"], en_camino=True) if r["persigue"] else self._libre(q))):
                continue
            puerta = self._puerta(s)
            s.visitantes.append(q)
            s.posiciones[q] = puerta
            destino = T.puesto(s, r) or self._destino(s, r["turno"])
            r.update(ruta=s.mundo.ruta(*puerta, *destino), entrada=True, regreso=False)

    def rodear(self, q, dt):
        """Si la víctima dobla una esquina, buscar un paso sin disparar a través de la pared."""
        p, r = self.p, self.rutas.get(q)
        if q.tag == "guerra_mundial":
            # La oleada pertenece al recinto y no depende de las visitas de la calle.
            s = getattr(p, "_combate_interior", None)
            if not s or p.mundo is not s.mundo or not s.mundo.plano or q not in s.perseguidores:
                return False
            if justicia_npc.linea_visible(p, q, p.j):
                s.rodeos_perseguidores.pop(q, None)
                return False
            r = s.rodeos_perseguidores.setdefault(q, {"persigue": p.j, "ruta": []})
        elif (not r or r["persigue"] is not p.j or not hasattr(q, "_interior_pos_original")
              or not p.mundo.plano or p.cfg["calle_ausencia"] != "seguir" or p.rendido
              or justicia_npc.linea_visible(p, q, p.j)):
            return False
        if not equipo_especial.vision(p, q, p.j):
            return True
        destino = tuple(round(n) for n in p.pos())
        if r.get("rodeo") != destino or not r["ruta"]:
            r["rodeo"] = destino
            r["ruta"] = p.mundo.ruta(q.x, q.y, *p.pos())
        self._andar(q, r, dt)
        return True

    def paso(self, s, dt):
        """Caminar con las colisiones del recinto; si hay pelea manda el combate."""
        p = self.p
        if dt <= 0 or p.mundo is not s.mundo:
            return
        for q in s.visitantes:
            r = self.rutas.get(q)
            if r is None or q not in p.personas:
                continue
            if r.get("cita"):
                NE.calmar(p, q)
                if q.estado != "huye" or not NE.miembro(p, q) or not NE.herida_grave(q):
                    continue
                r.pop("cita")
            if r.pop("entrada", False):
                p.son("puerta_entrar", xy=self._puerta(s), vol=.4, maxd=32)
            if (not self._autonomo(q) or q.hostil or q.estado == "sigue"
                    or getattr(q, "_tr_conflictos_objetivo", None)):
                r["interrumpida"] = True
                continue
            if r["persigue"] or r.get("interrumpida") or not r["regreso"] and q.estado in ("huye", "ataca"):
                r.update(persigue=None, regreso=True, interrumpida=False, ruta=s.mundo.ruta(q.x, q.y, *self._puerta(s)))
            if not self._andar(q, r, dt):
                continue
            puerta = self._puerta(s)
            if r["regreso"]:
                if q.dist(*puerta) <= 1.5:
                    r["salir"] = True
                    p.son("puerta_salir", xy=puerta, vol=.4, maxd=32)
                continue
            if T.trabajar(self, q, r, dt):
                continue
            r["espera"] -= dt
            if r["espera"] <= 0:
                r.update(regreso=True, ruta=s.mundo.ruta(q.x, q.y, *puerta))

    def despues(self, s, dt):
        if self.p.mundo is not s.mundo.origen or not N.local(self.p):
            return
        PP.refuerzo(self, s, dt)
        self._exterior(dt, s)
        s._proxima_visita = getattr(s, "_proxima_visita", 0.) - dt
        if s._proxima_visita <= 0 and sum(r["lugar"] is s.l and not r["persigue"] for r in self.rutas.values()) < 3:
            s._proxima_visita = 9.
            if not T.asignar(self, s):
                self._invitar(s.l, s)

    @staticmethod
    def _retirar(s, q):
        s.visitantes.remove(q)
        if q not in s.gente:
            s.posiciones.pop(q, None)
        if s.objetivo is q:
            s.objetivo = None

    def cerrar(self, s):
        for q in list(s.visitantes):
            self._retirar(s, q)
            if self.en_cita(s, q) or self.rutas.get(q, {}).get("persigue") or not self._libre(q):
                self._soltar(q)
        for q, r in list(self.rutas.items()):
            if r["lugar"] is s.l and r["persigue"]:
                self._soltar(q)
        s._proxima_visita = 0.

    def limpiar(self, **_):
        self.entrada = None
        for q in list(self.rutas):
            self._soltar(q)
        self.proxima = 0.
