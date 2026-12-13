"""Noquear, reducir a quien te ataca y la llamada al 112 que siempre tiene respuesta.

- Noquear: con un arma que «noquea» (su campo en armas.json: los puños, el bate, el puño americano), el golpe que dejaría a
  alguien sin vida le deja KO un rato, en el suelo y sin sentido: no ataca ni persigue, y no cuenta como una muerte (ni
  homicidio, ni baja, ni botín). Al volver en sí se levanta y se va corriendo. Noquear a quien te ha atacado primero es
  defenderte; a quien no te ha hecho nada, una agresión, nunca un homicidio. Nunca a los agentes, ni a los enemigos de una
  misión o de una guerra en curso, que esas cuentan sus bajas.
- Reducir: con Intro, a pie y fuera de servicio, junto a quien te ha atacado y está KO, cegado por el gas o rendido, le
  inmovilizas contra el suelo y llamas al 112. Mientras no te alejes, no se va. La patrulla que llega se lo lleva
  detenido, sin dispararle, y te lo agradece. Con Intro otra vez, le sueltas.
- El 112: llamar cuando hay peligro siempre tiene respuesta. Va la patrulla libre más cercana de todo el mapa o, si no
  hay ninguna, sale una; se dice cuánto tardará, o que no hay policía aquí, o que no hay unidades libres.

Las opciones «noquear», «noqueo_duracion» y «reducir_agresores» (Combate y dificultad). Subsistema p.sis.noqueo. Los
números y las frases están en los datos (vida_cotidiana.json, sección noqueo) y en el editor de mods.
"""
import random

from .ajustes import Ajustes, quien_es
from .i18n import tr
from .subsistemas import Subsistema, registrar
from .trucos_ajustes import AJ as AJ_TRUCOS

AJ = Ajustes("noqueo", {
    # noquear
    "ko_min": 25, "ko_max": 45, "ko_salud": 5, "corto": 0.5, "largo": 2.0, "huye_segundos": 30, "aviso_metros": 40,
    "delito_civil": 2, "delito_otro": 0.6, "rep_banda": 2,
    # reducir
    "reducir_metros": 2.5, "suelta_metros": 8, "detener_metros": 1.8, "prestigio_detener": 1.5,
    # el 112
    "vel_patrulla": 9, "aviso_minimo": 60, "aviso_margen": 40, "intentos_patrulla": 8, "aclarar_estrellas": 1,
}, {
    "frases_ko": [tr("{nombre} cae redondo al suelo y se queda sin sentido. Respira: está KO, no muerto."),
                  tr("Un golpe más y {nombre} se desploma, inconsciente. Tardará un rato en volver en sí.")],
    "frases_ko_defensa": [tr("Te defendías: dejarle KO no es delito.")],
    "frases_ko_reducir": [tr("Acércate y pulsa Intro para reducirle hasta que llegue la policía.")],
    "frases_ko_golpe": [tr("{nombre} está KO: pegarle más no sirve de nada.")],
    "frases_despierta": [tr("{nombre} vuelve en sí, se levanta como puede y se va corriendo."),
                         tr("{nombre} recobra el sentido, se pone en pie tambaleándose y huye.")],
    "frases_despierta_reducido": [tr("{nombre} vuelve en sí, pero lo tienes bien sujeto contra el suelo.")],
    "frases_reduce": [tr("Te echas sobre {nombre} y le inmovilizas contra el suelo, con un brazo a la espalda. No te alejes hasta que llegue la policía."),
                      tr("Le das la vuelta a {nombre} y le sujetas contra el suelo con la rodilla. No te alejes hasta que llegue la policía.")],
    "frases_suelta": [tr("Te has alejado: {nombre} se suelta y huye.")],
    "frases_sueltas": [tr("Sueltas a {nombre}, que se levanta y se va corriendo.")],
    "frases_detienen": [tr("Los agentes esposan a {nombre} y se lo llevan detenido. «Buen trabajo. Gracias por la ayuda.»"),
                        tr("Un agente le pone las esposas a {nombre} y se lo lleva al coche patrulla. «Ha hecho bien en llamarnos. Gracias.»")],
    "frases_112_va": [tr("Llamas al 112. «Emergencias, dígame.» Cuentas lo que pasa y dónde estás. «Una patrulla va para allá: llegará en {tiempo}.»")],
    "frases_112_ya": [tr("Llamas al 112 otra vez. «La patrulla ya va de camino: llegará en {tiempo}.»")],
    "frases_112_sin_unidades": [tr("Llamas al 112. «Ahora mismo no hay ninguna unidad libre. Póngase a salvo y vuelva a llamar en un momento.»")],
    "frases_112_sin_policia": [tr("Llamas al 112, pero aquí no hay policía: no va a venir nadie. Tendrás que arreglártelas sol[o|a].")],
    "frases_112_buscado": [tr("Llamas al 112, pero la policía te está buscando a ti: las patrullas que vengan, vendrán a por ti.")],
    "frases_112_aclaras": [tr("Cuentas que te estabas defendiendo y te creen: ya no te buscan.")],
    "frases_112_servidor": [tr("Llamas al 112 y das el aviso. En este servidor, la policía la llevan los agentes que ven todos los jugadores.")],
    "tiempo_segundos": [tr("unos {n} segundos")],
    "tiempo_minuto": [tr("un minuto")],
    "tiempo_minutos": [tr("unos {n} minutos")],
}, cero=("delito_civil", "delito_otro", "rep_banda", "prestigio_detener", "aviso_margen", "aclarar_estrellas"))

MODOS = ("agresores", "todos", "no")
DURACIONES = ("normal", "corto", "largo")
NO_NOQUEABLES = ("policia", "aliado", "perro", "perro_policia", "jugador")


def ko(q):
    return getattr(q, "ko", 0) > 0 and not q.muerto


def reducido(q):
    return bool(getattr(q, "reducido", False)) and not q.muerto


def fuera_de_combate(q):
    """KO o reducido: ni ataca ni se va."""
    return ko(q) or reducido(q)


def indefenso(q):
    """Quien los agentes detienen en vez de dispararle: KO, reducido, rendido o cegado por el gas."""
    return not q.muerto and (fuera_de_combate(q) or getattr(q, "rendido", False) or getattr(q, "t_gas", 0) > 0)


def noquea(a):
    return bool((a or {}).get("noquea")) and (a or {}).get("tipo") == "cuerpo"


@registrar
class Noqueo(Subsistema):
    nombre = "noqueo"

    def __init__(self, p):
        super().__init__(p)
        self.golpe = None                        # el arma del golpe cuerpo a cuerpo que se está dando (combate.atacar)
        self.reducido = None                     # a quien tienes sujeto contra el suelo

    def modo(self):
        v = self.p.cfg["noquear"]
        return v if v in MODOS else "agresores"

    # ------------------------------------------------------------------ noquear
    def legitimo(self, q):
        """¿Te defendías? De quien te ha atacado primero, o de quien te seguía de noche."""
        if getattr(q, "acoso", False):
            return True
        return self.p.es_agresor(q) and not getattr(q, "provocado", False)

    def puede(self, q):
        """¿Este golpe deja KO en vez de matar?"""
        p = self.p
        if self.modo() == "no" or not noquea(self.golpe) or q.tipo in NO_NOQUEABLES:
            return False
        if getattr(q, "po_id", None) is not None or getattr(q, "pe_id", None) is not None:      # la gente que lleva el servidor
            return False
        if any(getattr(q, k, False) for k in ("inofensivo", "deportivo", "caza", "sospechoso", "intimidar", "rehen")):
            return False
        if q.tag not in (None, "evento") and not (q.tag == "guerra" and not getattr(p, "guerra", None)):
            return False                                         # una misión o una guerra en curso cuentan sus bajas
        return self.modo() == "todos" or self.legitimo(q)

    def al_golpe(self, q, dano, atropello=False):
        """combate.danar_persona, antes de restar la vida. Devuelve True si ya se ha ocupado del golpe."""
        p = self.p
        enemigo = (not getattr(q, "inofensivo", False)
                   and (getattr(q, "deportivo", False) or q.hostil or q.tipo in ("enemigo", "banda")))
        if (getattr(p, "_cm_autor_npc", None) is None and enemigo and q.tipo not in ("aliado", "perro", "civil")
                and p.truco("espiritu_letal") and p.truco_espiritu() >= AJ_TRUCOS("espiritu_max")):
            return False
        if fuera_de_combate(q):
            if q.salud - dano > 0:
                q.salud -= dano
                p.voz_persona(q, "dolor")
                self._en_el_suelo(q)
                return True
            if not atropello and noquea(self.golpe):
                p.voz_persona(q, "dolor")
                if p.t - getattr(self, "_t_ko_golpe", -99.0) > 4.0:
                    self._t_ko_golpe = p.t
                    p.decir(AJ.frase("frases_ko_golpe", nombre=q.nombre))
                return True
            self._en_el_suelo(q)                                 # rematar a quien no puede defenderse no es defensa propia
            return False
        if atropello or q.salud - dano > 0 or not self.puede(q):
            return False
        self.noquear(q)
        return True

    def _en_el_suelo(self, q):
        """Le pegas a quien ya no puede hacerte nada: deja de valer la defensa propia."""
        q.agresor, q.provocado = False, True
        if q.tipo == "civil":
            self.p.delito(AJ("delito_civil"), tr("agresión"))

    def noquear(self, q):
        p, j = self.p, self.j
        legit = self.legitimo(q)
        grado = p.cfg["noqueo_duracion"]
        q.ko = random.uniform(AJ("ko_min"), max(AJ("ko_min"), AJ("ko_max"))) * (AJ(grado) if grado in ("corto", "largo") else 1.0)
        q.salud = max(1.0, AJ("ko_salud"))
        q.hostil, q.estado, q.t_estado = False, "ko", 0.0
        q.t_gas, q.t_arresto, q.amartillado = 0.0, 0.0, False
        p.voz_persona(q, "dolor")
        p.son("noqueado", xy=(q.x, q.y), ref=6, vol=0.7, tono=q.tono)        # el cuerpo que cae y la respiración que sigue
        j.stats["noqueados"] = j.stats.get("noqueados", 0) + 1
        if p.objetivo is q:
            p.objetivo = None
            if p.cfg["punteria"] == "completa":
                p.fijar(callar=True)
        texto = AJ.frase("frases_ko", nombre=q.nombre)
        if legit:
            if "defensa_ko" not in j.recordado:
                j.recordado.append("defensa_ko")
                texto += " " + AJ.frase("frases_ko_defensa")
                if p.cfg["reducir_agresores"] and getattr(q, "agresor", False):
                    texto += " " + AJ.frase("frases_ko_reducir")
        elif q.tipo == "civil":
            q.provocado = True
            p.cm_suceso("agresion", q.x, q.y, victima=q)         # rumores y familia (crimen_memoria.py)
            p.delito(AJ("delito_civil"), tr("agresión"))
        else:
            q.provocado = True
            banda = getattr(q, "banda", None)
            if banda and AJ("rep_banda"):
                p.cambiar_rep_banda(banda, -AJ("rep_banda"))
            if q.tag != "evento":
                p.delito(AJ("delito_otro"), tr("agresión"))
        p.decir(quien_es(texto), True)

    def paso(self, dt):
        """Cada fotograma (defensa.actualizar_defensa): quien está KO vuelve en sí; a quien tienes reducido, no le sueltas."""
        p = self.p
        x, y = p.pos()
        for q in p.personas:
            t = getattr(q, "ko", 0)
            if t <= 0 or q.muerto:
                continue
            q.ko = t - dt
            if q.ko > 0:
                continue
            q.ko = 0.0
            cerca = q.dist(x, y) < AJ("aviso_metros")
            if reducido(q):
                if cerca:
                    p.decir(AJ.frase("frases_despierta_reducido", nombre=q.nombre))
                continue
            self._huye(q)
            if cerca:
                p.voz_persona(q, "dolor")
                p.decir(AJ.frase("frases_despierta", nombre=q.nombre))
        r = self.reducido
        if r is not None:
            if r.muerto or r not in p.personas or not getattr(r, "reducido", False):
                self.reducido = None
            elif r.dist(x, y) > AJ("suelta_metros"):
                self.soltar("frases_suelta")

    def _huye(self, q):
        q.ko = 0.0
        q.reducido = q.rendido = False
        q.hostil, q.estado, q.t_estado, q.bloque = False, "huye", AJ("huye_segundos"), None

    # ------------------------------------------------------------------ reducir
    def a_reducir(self):
        """Quien te ha atacado y está a tu alcance KO, cegado o rendido; o None."""
        p, j = self.p, self.j
        x, y = p.pos()
        cerca = [q for q in p.personas if not q.muerto and q.tipo not in NO_NOQUEABLES and getattr(q, "agresor", False)
                 and getattr(q, "po_id", None) is None and getattr(q, "pe_id", None) is None and not reducido(q)
                 and (ko(q) or getattr(q, "t_gas", 0) > 0 or getattr(q, "rendido", False)) and q.dist(x, y) <= AJ("reducir_metros")]
        return min(cerca, key=lambda q: q.dist(x, y)) if cerca else None

    def intro(self):
        """partida.interactuar (por combate_mas.intro): reducir a quien te ha atacado, o soltarle. True si ha hecho algo."""
        p, j = self.p, self.j
        if j.veh or p.de_servicio():
            return False
        r = self.reducido
        if r is not None and not r.muerto and r in p.personas and r.dist(*p.pos()) <= AJ("reducir_metros") * 1.5:
            self.soltar("frases_sueltas")
            return True
        if not p.cfg["reducir_agresores"]:
            return False
        q = self.a_reducir()
        if q is None:
            return False
        self.reducir(q)
        return True

    def reducir(self, q):
        p, j = self.p, self.j
        if self.reducido is not None and self.reducido is not q:
            self.soltar("frases_suelta")
        self.reducido = q
        q.reducido = True
        q.hostil, q.estado, q.activo, q.t_estado = False, "quieto", True, 0.0
        q.t_gas, q.amartillado = 0.0, False
        if p.objetivo is q:
            p.objetivo = None
        p.son("desarme", xy=(q.x, q.y), vol=0.8)                 # el forcejeo
        j.stats["reducidos"] = j.stats.get("reducidos", 0) + 1
        p.decir(AJ.frase("frases_reduce", nombre=q.nombre) + " " + self.llamar(), True)

    def soltar(self, frase):
        q, self.reducido = self.reducido, None
        if q is None:
            return
        self._huye(q)
        self.p.decir(AJ.frase(frase, nombre=q.nombre), True)

    # ------------------------------------------------------------------ la policía
    def agente_detiene(self, a, q, dt):
        """calle.agente_auxilia: un agente va a por quien está KO, reducido, rendido o cegado y se lo lleva, sin dispararle."""
        p = self.p
        d = q.dist(a.x, a.y)
        if d > AJ("detener_metros"):
            p._andar_hacia(a, q.x, q.y, 3.7, dt)
            a.t_paso -= dt
            px, py = p.pos()
            if a.t_paso <= 0 and a.dist(px, py) < 30:
                a.t_paso = 0.33
                p.son("paso_npc", xy=(a.x, a.y), ref=3, maxd=30, vol=0.9, tono=0.85)
            return True
        self.detener(q)
        return True

    def detener(self, q):
        p, j = self.p, self.j
        p.son("esposas", xy=(q.x, q.y), ref=5, maxd=40, vol=0.7)
        if q in p.personas:
            p.personas.remove(q)
        if self.reducido is q:
            self.reducido = None
        if p.objetivo is q:
            p.objetivo = None
        j.stats["entregados"] = j.stats.get("entregados", 0) + 1
        p.decir(AJ.frase("frases_detienen", nombre=q.nombre), True)
        if AJ("prestigio_detener"):
            p.cambiar_ciudadania(AJ("prestigio_detener"))

    def _tiempo(self, segundos):
        s = max(10, int(round(segundos / 10.0)) * 10)
        if s < 60:
            return AJ.frase("tiempo_segundos", n=s)
        m = int(round(s / 60.0))
        return AJ.frase("tiempo_minuto") if m <= 1 else AJ.frase("tiempo_minutos", n=m)

    def hay_que_llevar(self, x, y, radio=60):
        """¿Hay cerca alguien que te ha atacado y está KO o reducido, esperando a la policía?"""
        return any(fuera_de_combate(q) and getattr(q, "agresor", False) and q.dist(x, y) < radio for q in self.p.personas)

    def llamar(self):
        """La llamada al 112 con peligro, o al reducir a alguien: siempre tiene respuesta. Devuelve lo que se dice."""
        p, j = self.p, self.j
        antes = next((v for v in p.vehiculos if getattr(v, "auxilio", None) and not v.muerto), None)
        r = p.pedir_auxilio(forzado=True)
        previo = ""
        if r == "buscado" and j.estrellas <= AJ("aclarar_estrellas") and (p.en_defensa_propia() or self.hay_que_llevar(*p.pos())):
            p.limpiar_busqueda(hablar=False)                      # te defendías y lo cuentas tú: te creen
            previo = AJ.frase("frases_112_aclaras") + " "
            r = p.pedir_auxilio(forzado=True)
        if r is None or isinstance(r, str):
            clave = {"sin_policia": "frases_112_sin_policia", "buscado": "frases_112_buscado", "servidor": "frases_112_servidor"}.get(r, "frases_112_sin_unidades")
            return quien_es(previo + AJ.frase(clave))
        tiempo = self._tiempo(r.dist(*p.pos()) / max(1.0, AJ("vel_patrulla")))
        return quien_es(previo + AJ.frase("frases_112_ya" if r is antes else "frases_112_va", tiempo=tiempo))

    def plazo_auxilio(self, v):
        """Los segundos que la patrulla sigue acudiendo antes de darlo por perdido: lo que tarda en llegar, con margen."""
        return max(AJ("aviso_minimo"), v.dist(*self.p.pos()) / max(1.0, AJ("vel_patrulla")) + AJ("aviso_margen"))


def opciones(lista_p, si_no, D):
    """Las opciones, en Combate y dificultad (menus_opciones.py)."""
    return [lista_p("noquear", tr("Noquear con los puños"),
                    {"agresores": tr("sí, a quien te ataca"), "todos": tr("sí, a cualquiera"), "no": tr("no, el golpe que tumba mata")},
                    tr("Con los puños, el bate o el puño americano, el golpe que dejaría a alguien sin vida le deja KO un rato, en el suelo y sin sentido: no te ataca, "
                       "no cuenta como una muerte y, al volver en sí, se levanta y se va corriendo. Con «sí, a quien te ataca», que es lo de serie, solo a quien te ha "
                       "atacado primero: defenderte así no es delito. Con «sí, a cualquiera», a todo el mundo, y dejar KO a quien no te ha hecho nada es una agresión, "
                       "nunca un homicidio. Con no, como antes. Nunca a los agentes, ni a los enemigos de una misión o de una guerra en curso. "
                       "Cámbialo con las flechas izquierda y derecha.")),
            lista_p("noqueo_duracion", tr("Cuánto dura el KO"),
                    {"normal": tr("normal, entre medio minuto y un minuto"), "corto": tr("corto, la mitad"), "largo": tr("largo, el doble")},
                    tr("Lo que tarda en volver en sí quien has dejado KO. Con normal, que es lo de serie, entre medio minuto y un minuto; con corto, la mitad; con largo, "
                       "el doble, para dar tiempo a que llegue la policía. Cámbialo con las flechas izquierda y derecha."),
                    depende=D("noquear", cuando=lambda c: c["noquear"] != "no")),
            si_no("reducir_agresores", tr("Reducir a quien te ataca hasta que llegue la policía"),
                  tr("Con sí, que es lo de serie, a pie y junto a quien te ha atacado y está KO, cegado por el gas pimienta o rendido, Intro le inmoviliza contra el suelo "
                     "y llama al 112. Mientras no te alejes, no se va; la patrulla que llega se lo lleva detenido sin dispararle y te lo agradece, y los vecinos te ven con "
                     "mejores ojos. Con Intro otra vez, le sueltas. Estando de servicio como policía, Intro detiene como siempre. Con no, Intro no hace nada nuevo."),
                  depende=D("defensa_propia"))]
