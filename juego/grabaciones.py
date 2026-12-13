"""Investigar una grabación por capas, y el oficio de detective privado (1.8.3). Opción «Oficio de detective privado»
(Opciones, Golpes, oficios y encargos), sí de serie; la investigación de la policía va con el oficio de policía.

La pantalla de escucha: suena una escena grabada por capas (las voces, el motor, los pasos y el fondo de la calle). Con
las flechas izquierda y derecha se rebobina y se adelanta; con arriba y abajo se aísla una capa (todas, solo las voces,
solo el motor, solo los pasos o solo el fondo); Espacio para o sigue. Lo que se dice en voz baja solo se entiende con las
voces aisladas, y un sonido se oye mejor solo. Al oír algo que sirve (la matrícula dicha entre dientes, la bocina del ferry
que dice el sitio, el nombre de un bar), Intro lo anota como pista. Al salir, con Escape, dices qué sacas en claro: si
aciertas, el caso se resuelve, y cuantas más pistas, mejor se paga.

- El detective privado: con la licencia (en el móvil, Encargos y oficios), cada día hay un encargo: una infidelidad, un
  desaparecido, un fraude. Primero un testigo que sabe algo (el GPS te lleva a donde suele estar; Intro a su lado), luego,
  si el caso lo pide, seguir a alguien sin que te vea (suena su rastro: ni muy cerca ni muy lejos) y por último la grabación.
- La policía: con el oficio de policía, en una comisaría, revisar la grabación de un caso abierto (una al día).

Igual para protagonistas hombres y mujeres, y la gente de los casos es de los dos sexos. En un servidor en línea no hay
casos (la policía tampoco se juega allí).

Los números y las frases (sección investigacion_grabaciones), las grabaciones con sus capas y sus pistas
(grabaciones_capas) y los casos del detective (casos_detective) están en data/datos/golpes_oficios.json.
"""
import math
import random

import pygame

from . import contenido
from .i18n import tr
from .ajustes import Ajustes, quien_es
from . import golpes_comun as C

AJ = Ajustes("investigacion_grabaciones", {
    "paso_seg": 3.0, "marca_seg": 3.0, "baja_vol": 0.25, "licencia": 1200, "pago_policia": 220, "pago_pistas_pct": 60, "prestigio": 1,
    "testigo_metros": 25, "seguir_seg": 45, "seguir_cerca": 7, "seguir_lejos": 40, "seguir_vel": 1.3, "perder_seg": 12, "horas_caso": 30,
}, {
    "capas": ["todas=todas las capas", "voces=solo las voces", "motor=solo el motor", "pasos=solo los pasos", "fondo=solo el fondo de la calle"],
    "frases_pista": [tr("Anotas: {pista}.")],
    "frases_sin_pista": [tr("Ahí no has oído nada que sirva. Rebobina y escucha otra vez.")],
    "frases_fin_cinta": [tr("Fin de la grabación. Flecha izquierda para rebobinar; Escape cuando lo tengas.")],
    "frases_licencia": [tr("Cuelgas la placa de tu agencia en el portal: detective privad[o|a]. Los encargos llegarán al móvil.")],
    "frases_encargo": [tr("{cliente} te escribe: {encargo}")],
    "frases_testigo_ir": [tr("Quien sabe algo suele estar por {lugar}. Escucha su voz y habla con {el} con Intro.")],
    "frases_seguir": [tr("Ahí sale. Síguel{o} sin que te vea: suena su rastro. Ni muy cerca, ni muy lejos.")],
    "frases_seguir_cerca": [tr("¡Demasiado cerca! Se ha dado la vuelta y te ha visto. Hoy ya no vas a sacar nada más.")],
    "frases_seguir_lejos": [tr("L{o} has perdido de vista. Hoy ya no vas a sacar nada más.")],
    "frases_seguir_bien": [tr("Has visto adónde iba. Lo que pasó allí está grabado: ahora toca escucharlo.")],
    "frases_acierto": [tr("Lo tienes. Cierras el caso y cobras {euros} euros.")],
    "frases_fallo": [tr("No cuadra. {cliente} no se lo cree y te paga solo los gastos: {euros} euros.")],
    "frases_policia_acierto": [tr("El comisario asiente: con eso se puede pedir una orden. Te pagan {euros} euros.")],
    "frases_policia_fallo": [tr("El comisario niega con la cabeza: «Eso no hay quien lo sostenga en un juzgado».")],
    "frases_caduca": [tr("{cliente} ha buscado a otro detective. El encargo se cierra.")],
}, cero=("pago_pistas_pct", "prestigio", "licencia", "pago_policia"))

CAPAS = ("voces", "motor", "pasos", "fondo")
# Una grabación: {"id", "titulo", "oficios" (policia, detective), "duracion" (segundos), "fondo" (sonido en bucle), "eventos":
# [{"t", "capa", "sonido", "frase", "baja" (en voz baja), "pan", "pista"}], "pregunta", "respuestas", "correcta" (1, 2...)}
GRABACIONES_SERIE = [
    {"id": "quiosco", "titulo": tr("El atraco al quiosco del puerto"), "oficios": ["policia", "detective"], "duracion": 24, "fondo": "amb_puerto",
     "eventos": [{"t": 2, "capa": "motor", "sonido": "motor_furgoneta"},
                 {"t": 5, "capa": "voces", "sonido": "murmullo", "frase": tr("¡La caja, rápido!")},
                 {"t": 9, "capa": "voces", "sonido": "susurro", "frase": tr("Cuatro, siete, dos, ka, ele... la de mi cuñado."), "baja": True, "pista": tr("la matrícula: cuatro, siete, dos, ka, ele")},
                 {"t": 14, "capa": "fondo", "sonido": "ferry_bocina", "pista": tr("la bocina del ferry: fue junto a la terminal")}],
     "pregunta": tr("¿Qué le cuentas?"), "respuestas": [tr("Junto a la terminal del ferry, en una furgoneta con matrícula cuatro siete dos ka ele"),
                                                        tr("En la Plaza Mayor, en una moto sin matrícula")], "correcta": 1},
]
GRABACIONES = [dict(x) for x in GRABACIONES_SERIE]
# Un caso del detective: {"id", "tipo", "titulo", "cliente", "genero" (de quien se sigue), "encargo", "testigo_tipos",
# "testigo" (lo que cuenta), "seguir" (sí o no), "grabacion" (id), "pago"}
CASOS_SERIE = [
    {"id": "infiel_marido", "tipo": "infidelidad", "titulo": tr("Un marido que llega tarde"), "cliente": "Marisa", "genero": "h",
     "encargo": tr("Mi marido dice que hace horas extra, pero el taller cierra a las siete. Quiero saber la verdad."),
     "testigo_tipos": ["taberna", "bar", "comida"], "testigo": [tr("«Ese viene por aquí todas las tardes. Siempre pide dos cafés y mira el móvil.»")],
     "seguir": True, "grabacion": "quiosco", "pago": 500},
]
CASOS = [dict(x) for x in CASOS_SERIE]


def configurar(d):
    v = [x for x in d.get("grabaciones_capas", []) if isinstance(x, dict) and x.get("id") and isinstance(x.get("eventos"), list) and x.get("respuestas")]
    GRABACIONES[:] = v or [dict(x) for x in GRABACIONES_SERIE]
    v = [x for x in d.get("casos_detective", []) if isinstance(x, dict) and x.get("id") and x.get("encargo")]
    CASOS[:] = v or [dict(x) for x in CASOS_SERIE]


def activo(p):
    return bool(p.cfg["oficio_detective"]) and contenido.permite(p, "grabaciones")


def nombre_capa(clave):
    for linea in AJ.lista("capas"):
        k, _, v = str(linea).partition("=")
        if k.strip() == clave:
            return v.strip() or clave
    return clave


def grabacion(ident):
    return C.por_id(GRABACIONES, ident)


def pistas_de(g):
    return [e.get("pista") for e in g.get("eventos", []) if e.get("pista")]


# ====================================================================== la pantalla de escucha
class PantallaGrabacion:
    """Escuchar una grabación por capas: rebobinar, adelantar, aislar una capa y anotar lo que sirve."""
    pausa_mundo = True

    def __init__(self, p, g, al_acabar):
        from . import accesibilidad
        self.p, self.app, self.g = p, p.app, g
        self.al_acabar = al_acabar
        self.f = max(0.4, accesibilidad.factor_mundo(p))         # con la velocidad del juego, más despacio
        self.eventos = sorted([e for e in g.get("eventos", []) if isinstance(e, dict)], key=lambda e: C.num(e.get("t")))
        self.dur = max(C.num(g.get("duracion"), 20), max([C.num(e.get("t")) for e in self.eventos] or [0]) + 2)
        self.t = 0.0
        self.sig = 0
        self.capa = 0                            # 0, todas; 1 a 4, la capa de CAPAS aislada
        self.marcha = True
        self.oido = None                         # (evento, en qué segundo de la cinta) lo último que sirve y se ha oído bien
        self.pistas = []
        self.fondo = None
        self.acabado = False
        self.entrado = False

    def _capa_txt(self):
        return nombre_capa("todas" if self.capa == 0 else CAPAS[self.capa - 1])

    def _poner_fondo(self):
        if self.fondo is not None:
            self.fondo.parar()
            self.fondo = None
        son = self.g.get("fondo")
        if son and self.marcha and self.capa in (0, 4) and son in self.p.mez.sonidos:
            self.fondo = self.app.son(son, bucle=True, vol=0.35 if self.capa == 0 else 0.6)

    def al_entrar(self):
        if self.entrado:
            return
        self.entrado = True
        self.app.decir(tr("{t}. La grabación empieza. Flechas izquierda y derecha, rebobinar y adelantar; arriba y abajo, aislar una capa; Intro, anotar lo que acabas de oír; "
                          "Espacio, parar o seguir; Escape cuando lo tengas. F1 repite las teclas.").format(t=self.g.get("titulo", "")), True)
        self._poner_fondo()

    def _saltar(self, seg):
        self.t = max(0.0, min(self.dur, self.t + seg))
        self.sig = next((k for k, e in enumerate(self.eventos) if C.num(e.get("t")) >= self.t), len(self.eventos))
        self.app.son("go_rebobinar", vol=0.5, tono=1.2 if seg > 0 else 0.85)
        self.app.decir(tr("Segundo {s} de {d}.").format(s=int(self.t), d=int(self.dur)), True)

    def actualizar(self, dt):
        if self.acabado or not self.marcha:
            return
        antes = self.t
        self.t += dt * self.f
        while self.sig < len(self.eventos) and C.num(self.eventos[self.sig].get("t")) <= self.t:
            self._sonar(self.eventos[self.sig])
            self.sig += 1
        if antes < self.dur <= self.t:
            self.marcha = False
            self._poner_fondo()
            self.app.decir(AJ.frase("frases_fin_cinta"))

    def _sonar(self, e):
        capa = e.get("capa") if e.get("capa") in CAPAS else "fondo"
        aislada = self.capa != 0 and CAPAS[self.capa - 1] == capa
        if self.capa != 0 and not aislada:
            return                               # otra capa: no se oye
        baja = bool(e.get("baja"))
        vol = 0.9 if aislada else (AJ("baja_vol") if baja else 0.7)
        son = e.get("sonido")
        if son and son in self.p.mez.sonidos:
            self.app.son(son, vol=vol, pan=max(-1.0, min(1.0, C.num(e.get("pan")))))
        bien = aislada or not baja               # lo dicho en voz baja solo se entiende con las voces aisladas
        if e.get("frase") and bien:
            self.app.decir(quien_es(e["frase"]))
        if e.get("pista") and bien:
            self.oido = (e, self.t)

    def tecla(self, ev):
        k = ev.key
        if self.acabado:
            return
        if k == pygame.K_ESCAPE:
            return self.terminar()
        if k == pygame.K_F1:
            from . import ayuda as AY
            return self.app.decir(". ".join(f"{a}: {b}" for a, b in AY.TECLAS_OCIO.get("grabacion", [])) + ".", True)
        if k == pygame.K_TAB:
            return self.app.decir(tr("Segundo {s} de {d}, {c}. Llevas {n} pistas.").format(s=int(self.t), d=int(self.dur), c=self._capa_txt(), n=len(self.pistas)), True)
        if k == pygame.K_n:
            return self.app.decir(tr("Tus pistas: {l}.").format(l=C.lista_txt(self.pistas)) if self.pistas else tr("Aún no has anotado ninguna pista."), True)
        if k == pygame.K_LEFT:
            return self._saltar(-AJ("paso_seg"))
        if k == pygame.K_RIGHT:
            return self._saltar(AJ("paso_seg"))
        if k in (pygame.K_UP, pygame.K_DOWN):
            self.capa = (self.capa + (1 if k == pygame.K_DOWN else -1)) % (len(CAPAS) + 1)
            self.app.son("menu_ajuste", vol=0.5)
            self.app.decir(self._capa_txt().capitalize() + ".", True)
            return self._poner_fondo()
        if k in (pygame.K_SPACE, pygame.K_HOME):                  # Espacio, o Inicio (el botón LB del mando)
            if self.t >= self.dur:
                self.t, self.sig = 0.0, 0
            self.marcha = not self.marcha
            self.app.son("menu_ok", vol=0.4)
            self.app.decir(tr("Sigue.") if self.marcha else tr("Parada en el segundo {s}.").format(s=int(self.t)), True)
            return self._poner_fondo()
        if k in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if self.oido and abs(self.t - self.oido[1]) <= AJ("marca_seg") * max(1.0, 1.0 / self.f):
                pista = self.oido[0]["pista"]
                if pista not in self.pistas:
                    self.pistas.append(pista)
                self.oido = None
                self.app.son("go_pista", vol=0.7)
                return self.app.decir(AJ.frase("frases_pista", pista=pista), True)
            self.app.son("error")
            self.app.decir(AJ.frase("frases_sin_pista"), True)

    def terminar(self):
        if self.acabado:
            return
        self.acabado = True
        if self.fondo is not None:
            self.fondo.parar()
        self.app.cerrar(self)
        self.al_acabar(list(self.pistas))

    def cerrado(self):
        if self.fondo is not None:
            self.fondo.parar()


def investigar(p, g, al_resolver):
    """La grabación y luego la pregunta. al_resolver(acierto, pistas, total)."""
    from .menus import Menu, Opcion
    app = p.app

    def tras(pistas):
        total = max(1, len(pistas_de(g)))

        def elegir(k):
            def f():
                app.cerrar(m)
                al_resolver(k == int(C.num(g.get("correcta"), 1)), len(pistas), total)
            return f
        titulo = quien_es(g.get("pregunta") or tr("¿Qué sacas en claro?")) + " " + (tr("Tienes {n} de {t} pistas.").format(n=len(pistas), t=total) if pistas
                                                                                     else tr("No has anotado ninguna pista: puedes arriesgarte."))
        ops = [Opcion(quien_es(r), elegir(k + 1), ayuda=tr("Intro para elegir esta respuesta como tu conclusión del caso.")) for k, r in enumerate(C.textos(g.get("respuestas")))]
        ops.append(Opcion(tr("Volver a escuchar la grabación"), lambda: (app.cerrar(m), investigar(p, g, al_resolver))))
        m = Menu(app, titulo, ops, escapable=False)
        app.abrir(m)
    app.abrir(PantallaGrabacion(p, g, tras))


# ====================================================================== el detective privado
class Investigacion:
    """Mixin de Partida."""

    def inv(self):
        return C.estado(self, "detective", licencia=False, caso=None, ofrecido=None, resueltos=0, hecho_hoy=-1, policia_hoy=-1)

    def inv_ofrecido(self):
        """El encargo de hoy, si aún no lo has aceptado: el mismo todo el día."""
        d = self.inv()
        if not activo(self) or not d["licencia"] or d["caso"] or d["hecho_hoy"] == self.dia or not CASOS:
            return None
        rng = random.Random(f"detective:{self.dia}:{d['resueltos']}")
        return rng.choice(CASOS)

    def inv_aceptar(self, caso):
        d = self.inv()
        tipos = C.textos(caso.get("testigo_tipos")) or ["taberna", "bar", "comida"]
        lugares = C.lugares_de(self, tipos) or [l for l in self.lugares.values() if l.mapa == self.mundo.id and l.tipo not in ("salida",)]
        if not lugares:
            return
        l = random.choice(lugares)
        d["caso"] = {"id": caso["id"], "fase": "testigo", "lugar": l.id, "hasta": C.ahora(self) + AJ("horas_caso") * 60, "pos": None, "seg": 0.0, "lejos": 0.0, "pistas": []}
        self.gps_a_lugar(l, auto=True, callar=True)
        self.son("red_notificacion", cat="interfaz", vol=0.6)
        quien = {"genero": caso.get("genero_testigo") or random.choice("hm")}
        d["caso"]["g_testigo"] = quien["genero"]
        self.decir(AJ.frase("frases_encargo", cliente=caso.get("cliente", ""), encargo=quien_es(caso.get("encargo", ""))) + " " +
                   C.huecos(AJ.frase("frases_testigo_ir", lugar=l.nombre), quien), True)

    def inv_caso_def(self):
        c = self.inv()["caso"]
        return C.por_id(CASOS, c["id"]) if c else None

    def inv_dejar(self):
        d = self.inv()
        d["caso"] = None
        C.quitar(self, "testigo")
        C.quitar(self, "seguido")
        self.cancelar_gps()

    def actualizar_investigacion(self, dt):
        d = self.inv()
        c = d.get("caso")
        if not c:
            return
        caso = self.inv_caso_def()
        if caso is None or not activo(self):
            d["caso"] = None
            return
        if C.ahora(self) > c.get("hasta", 0):
            self.decir(AJ.frase("frases_caduca", cliente=caso.get("cliente", "")))
            self.inv_dejar()
            return
        l = self.lug(c.get("lugar"))
        if l is None or l.mapa != self.mundo.id:
            return
        x, y = self.pos()
        if c["fase"] == "testigo":
            if not C.objetos(self, "testigo") and math.hypot(l.x - x, l.y - y) <= AJ("testigo_metros") * 3:
                if not c.get("pos"):
                    c["pos"] = list(C.punto_cerca(self, l.x, l.y, 3, AJ("testigo_metros") * 0.5))
                C.poner(self, "testigo", tr("Quien sabe algo"), c["pos"][0], c["pos"][1], "charla")
        elif c["fase"] == "seguir":
            self._inv_seguir(c, caso, dt, x, y)

    def inv_testigo(self, o):
        """Intro junto al testigo: te cuenta lo que sabe y el caso sigue."""
        d = self.inv()
        c, caso = d.get("caso"), self.inv_caso_def()
        C.quitar(self, "testigo")
        if not c or caso is None:
            return
        self.son("murmullo", xy=(o.x, o.y))
        t = C.huecos(random.choice(C.textos(caso.get("testigo")) or [tr("«No sé nada, de verdad.»")]), {"genero": c.get("g_testigo", "h")})
        c["pistas"].append(t)
        if caso.get("seguir"):
            c["fase"] = "seguir"
            dest = random.choice([l for l in self.lugares.values() if l.mapa == self.mundo.id and l.tipo not in ("salida",)] or [self.lug(c["lugar"])])
            c["destino"] = dest.id
            x, y = self.pos()
            c["pos"] = list(C.punto_cerca(self, x, y, AJ("seguir_cerca") + 6, AJ("seguir_cerca") + 12))
            c["seg"], c["lejos"] = 0.0, 0.0
            self.decir(t + " " + C.huecos(AJ.frase("frases_seguir"), {"genero": caso.get("genero", "h")}), True)
        else:
            c["fase"] = "grabacion"
            self.decir(t + " " + tr("Ya puedes escuchar la grabación del caso: en el móvil, Encargos y oficios, Detective."), True)

    def _inv_seguir(self, c, caso, dt, x, y):
        dest = self.lug(c.get("destino"))
        sx, sy = c["pos"]
        if dest is not None:
            dx, dy = dest.x - sx, dest.y - sy
            dd = math.hypot(dx, dy)
            if dd > 2:
                paso = AJ("seguir_vel") * dt
                sx, sy = sx + dx / dd * paso, sy + dy / dd * paso
                c["pos"] = [sx, sy]
        o = next(iter(C.objetos(self, "seguido")), None)
        if o is None:
            o = C.poner(self, "seguido", tr("La persona a la que sigues"), sx, sy, "rastro_objetivo")
        o.x, o.y = sx, sy
        if o.canal is not None:
            o.canal.mover(sx, sy)
        dist = math.hypot(sx - x, sy - y)
        if dist < AJ("seguir_cerca"):
            self._inv_seguir_mal(caso, "frases_seguir_cerca")
            return
        if dist > AJ("seguir_lejos"):
            c["lejos"] += dt
            if c["lejos"] > AJ("perder_seg"):
                self._inv_seguir_mal(caso, "frases_seguir_lejos")
            return
        c["lejos"] = 0.0
        c["seg"] += dt
        if c["seg"] >= AJ("seguir_seg"):
            C.quitar(self, "seguido")
            c["fase"] = "grabacion"
            self.son("go_grabado", cat="interfaz")
            self.decir(AJ.frase("frases_seguir_bien") + " " + tr("En el móvil, Encargos y oficios, Detective."), True)

    def _inv_seguir_mal(self, caso, clave):
        C.quitar(self, "seguido")
        d = self.inv()
        d["hecho_hoy"] = self.dia
        self.son("error")
        self.decir(C.huecos(AJ.frase(clave), {"genero": caso.get("genero", "h")}), True)
        d["caso"] = None

    def inv_escuchar(self):
        """La grabación del caso, y el informe al cliente."""
        d = self.inv()
        c, caso = d.get("caso"), self.inv_caso_def()
        if not c or caso is None or c["fase"] != "grabacion":
            return
        g = grabacion(caso.get("grabacion")) or (GRABACIONES[0] if GRABACIONES else None)
        if g is None:
            return

        def resolver(acierto, n, total):
            pago = C.num(caso.get("pago"), 400)
            d["caso"], d["hecho_hoy"] = None, self.dia
            if acierto:
                euros = int(pago * (1 - AJ("pago_pistas_pct") / 100.0 + AJ("pago_pistas_pct") / 100.0 * n / total))
                d["resueltos"] += 1
                self.j.stats["casos_detective"] = self.j.stats.get("casos_detective", 0) + 1
                contenido.ingreso(self, "oficios", euros)      # en un servidor que lo tiene en privado, se justifica (contenido.py)
                self.dar_dinero(euros)
                if AJ("prestigio"):
                    self.cambiar_ciudadania(AJ("prestigio"))
                self.son("mision_ok", cat="interfaz")
                self.decir(AJ.frase("frases_acierto", euros=euros), True)
            else:
                euros = int(pago * 0.15)
                contenido.ingreso(self, "oficios", euros)      # en un servidor que lo tiene en privado, se justifica (contenido.py)
                self.dar_dinero(euros)
                self.decir(AJ.frase("frases_fallo", cliente=caso.get("cliente", ""), euros=euros), True)
        investigar(self, g, resolver)


def comprar_licencia(p):
    d = p.inv()
    if p.pagar(AJ.entero("licencia")):
        d["licencia"] = True
        p.son("diploma", cat="interfaz")
        p.decir(quien_es(AJ.frase("frases_licencia")), True)


def menu_detective(p):
    from .menus import Menu, Opcion
    app = p.app
    d = p.inv()

    def ops():
        if not d["licencia"]:
            return [Opcion(tr("Abrir tu agencia de detective: licencia de {e}").format(e=C.euros(AJ.entero("licencia"))), lambda: (comprar_licencia(p), m.refrescar(False)),
                           ayuda=tr("Con la licencia te llegan encargos al móvil: infidelidades, desaparecidos y fraudes. Uno al día."))]
        lista = [Opcion(tr("Casos resueltos: {n}").format(n=d["resueltos"]), ayuda=tr("Los casos de detective que llevas resueltos."))]
        caso = p.inv_caso_def()
        if caso is not None:
            c = d["caso"]
            fase = {"testigo": tr("hablar con quien sabe algo"), "seguir": tr("seguir a alguien sin que te vea"), "grabacion": tr("escuchar la grabación")}.get(c["fase"], "")
            lista.append(Opcion(tr("Caso en curso: {t}. Ahora toca {f}").format(t=quien_es(caso.get("titulo", "")), f=fase), ayuda=quien_es(caso.get("encargo", ""))))
            if c["fase"] == "grabacion":
                lista.append(Opcion(tr("Escuchar la grabación del caso"), lambda: (app.cerrar(m), p.inv_escuchar()), callado=True,
                                    ayuda=tr("Escuchas la grabación y luego decides qué sacas en claro.")))
            elif c["fase"] == "testigo" and p.lug(c.get("lugar")) is not None:
                lista.append(Opcion(tr("Llevarme a donde está quien sabe algo"), lambda: p.gps_a_lugar(p.lug(c["lugar"])),
                                    ayuda=tr("Marca en el GPS el sitio donde está quien sabe algo del caso.")))
            lista.append(Opcion(tr("Dejar el caso"), lambda: (p.inv_dejar(), m.refrescar(False)),
                                ayuda=tr("Abandonas el caso que llevas entre manos.")))
        else:
            of = p.inv_ofrecido()
            if of is not None:
                lista.append(Opcion(tr("Encargo de hoy: {t}. Aceptarlo").format(t=quien_es(of.get("titulo", ""))), lambda: (app.cerrar(m), p.inv_aceptar(of)),
                                    ayuda=quien_es(of.get("encargo", "")) + " " + tr("Paga unos {e}.").format(e=C.euros(C.num(of.get("pago"), 400)))))
            else:
                lista.append(Opcion(tr("Hoy no hay más encargos"), ayuda=tr("Mañana llegará otro.")))
        return lista
    m = Menu(app, tr("Tu agencia de detective"), ops)
    app.abrir(m)


def opciones_comisaria(p, l, Opcion):
    """Con el oficio de policía: revisar la grabación de un caso abierto, una al día."""
    if p.en_servidor or not hasattr(p, "es_agente") or not p.es_agente():
        return []
    d = p.inv()
    lista = [g for g in GRABACIONES if "policia" in (g.get("oficios") or [])]
    if not lista or d["policia_hoy"] == p.dia:
        return []
    g = random.Random(f"policia:{p.dia}").choice(lista)

    def revisar():
        while p.app.pila and p.app.pila[-1] is not p:
            p.app.cerrar(p.app.pila[-1])

        def resolver(acierto, n, total):
            d["policia_hoy"] = p.dia
            if acierto:
                euros = int(AJ("pago_policia") * (1 - AJ("pago_pistas_pct") / 100.0 + AJ("pago_pistas_pct") / 100.0 * n / total))
                contenido.ingreso(p, "oficios", euros)      # en un servidor que lo tiene en privado, se justifica (contenido.py)
                p.dar_dinero(euros)
                p.j.stats["grabaciones_policia"] = p.j.stats.get("grabaciones_policia", 0) + 1
                p.son("mision_ok", cat="interfaz")
                p.decir(AJ.frase("frases_policia_acierto", euros=euros), True)
            else:
                p.decir(AJ.frase("frases_policia_fallo"), True)
        investigar(p, g, resolver)
    return [Opcion(tr("Revisar la grabación de un caso abierto: {t}").format(t=quien_es(g.get("titulo", ""))), revisar, callado=True,
                   ayuda=tr("La escuchas por capas, anotas las pistas y le dices al comisario qué sacas en claro. Una al día; se paga si aciertas."))]
