"""La calle con vida propia (1.7.1): defensa propia, gente que reacciona y que habla entre sí, munición y armas de los
caídos, patrullas que circulan sin buscarte, ambulancias que acuden, rendirse y el helicóptero de la policía.

Casi todo se enciende y se apaga en Opciones, La calle. Los números y las frases salen de los datos del juego
(data/datos/vida.json, sección calle), que un mod puede cambiar. En un servidor con policía común, la policía la lleva
el servidor: aquí no se ponen patrullas, ni helicóptero, ni rendición.
"""
from . import placas_recuperadas, hacienda_local as HL, cupo_vecinos
from .i18n import tr
from . import inventario_npc as IN
import math
import random

from . import gente as G
from . import mundo as M
from . import noqueo, retransmisiones
from . import servicios_calle
from . import policia_mapa as PM, policia_personal
from .entidades import Objeto, Persona, Vehiculo
from . import air_services, botin_caidos, nucleo_estado as NE, nucleo_combate as NC, defensas_psionicas as DP

_AJUSTES = {
    "reaccion_cada": 8, "grito_prob": 50, "panico_personas": 3, "panico_segundos": 3, "panico_cada": 20,
    "charla_poco": 150, "charla_normal": 70, "charla_mucho": 30, "parejas": 20,
    "municion_prob": 70, "municion_min": 40, "municion_max": 120, "arma_prob": 35,
    "patrullas": 2, "patrullas_noche": 1, "auxilio_prob": 60,
    "ambulancia_prob": 80, "ambulancia_espera_min": 12, "ambulancia_espera_max": 30, "ambulancia_atiende": 14,
    "rendicion_multa": 300, "rendicion_dinero": 5, "rendicion_horas": 8, "rendicion_nivel_armas": 5,
    "helicoptero_nivel": 5, "helicoptero_llega": 20, "helicoptero_salud": 260, "helicoptero_altura": 40, "helicoptero_radio": 45,
    "helicoptero_pierde": 8, "helicoptero_busca": 35, "helicoptero_reconoce": 4, "helicoptero_vuelve": 90,
    "helicoptero_dano_minimo": 40, "helicoptero_multa": 2000,
    "disparos_cada": 5, "disparos_nivel_max": 2, "ventaja_mision": 20,
}
# Los que pueden valer cero: una probabilidad a cero apaga esa parte, y cero patrullas es ninguna.
_CERO = ("grito_prob", "parejas", "municion_prob", "arma_prob", "patrullas", "patrullas_noche", "auxilio_prob", "ambulancia_prob",
         "rendicion_dinero", "helicoptero_multa", "helicoptero_dano_minimo", "disparos_cada", "ventaja_mision")
_LISTAS = {
    "frases_huye": [tr("{quien} sale corriendo."), tr("{quien} grita y echa a correr."), tr("{quien} huye calle abajo."), tr("{quien} se asusta y corre.")],
    "frases_huyen": [tr("{n} personas salen corriendo."), tr("La gente huye: {n} personas echan a correr."), tr("{n} personas gritan y se dispersan.")],
    "frases_aparta": [tr("{quien} se aparta de un salto."), tr("{quien} se quita de en medio."), tr("{quien} se echa a un lado.")],
    "frases_charla": [tr("{quien}, al pasar:"), tr("Oyes a {quien_min}, que pasa hablando:"), tr("{quien} le dice a quien va a su lado:")],
    "charla_temas": ["tiempo", "futbol", "trabajo_duro", "dinero", "comida", "barrio_vida", "ciudad_cambio", "policia", "delincuencia", "transporte",
                     "salud", "cansancio", "fiestas", "politica", "animales", "ninos_colegio", "deporte", "cine_tele", "juego_suerte", "noticias",
                     "movil", "compras_ropa", "casa_alquiler", "agua_sequia", "ricos_jefes", "familia", "hijos", "coches", "musica", "mar_playa", "puerto"],
    "frases_auxilio": [tr("¡Policía! ¡Suelta el arma!"), tr("¡Alto, policía!"), tr("¡Quieto ahí! ¡Policía!")],
    "frases_rendicion": [tr("¡Las manos donde yo las vea! ¡No te muevas!"), tr("¡Quiet[o|a]! ¡Al suelo, despacio!"), tr("¡No hagas ninguna tontería! ¡Las manos arriba!")],
    "frases_ventaja_mision": [tr("Tienes unos {segundos} segundos de ventaja antes de que la policía vuelva a buscarte: aprovéchalos para alejarte.")],
    "megafono": [tr("Le tenemos localizado. Deténgase y salga con las manos en alto."), tr("Aquí la policía. No tiene escapatoria: ríndase."),
                 tr("Le habla la policía. Tire el arma y quédese donde está."), tr("Le vemos desde el aire. No empeore las cosas: entréguese.")],
    "helicoptero_sin_techo": ["monumento", "salida", "pesca", "muelle", "embarcadero", "carrera", "helipuerto", "tesoro", "tranvia", "taxi", "feria"],
}
AJUSTES = dict(_AJUSTES)
LISTAS = {k: list(v) for k, v in _LISTAS.items()}
CHARLA = {"nada": None, "pocas": "charla_poco", "algunas": "charla_normal", "muchas": "charla_mucho"}


def configurar(datos):
    """Lee la sección calle de los datos. Lo que falte o venga mal vale lo de serie."""
    c = next((x for x in datos.get("calle", []) if isinstance(x, dict)), {})
    for k, serie in _AJUSTES.items():
        try:
            n = float(c.get(k, serie))
            AJUSTES[k] = n if n > 0 or (n == 0 and k in _CERO) else serie
        except (TypeError, ValueError):
            AJUSTES[k] = serie
    for k, serie in _LISTAS.items():
        v = c.get(k)
        LISTAS[k] = [str(x) for x in v if str(x).strip()] if isinstance(v, list) and any(str(x).strip() for x in v) else list(serie)


def aj(k):
    return AJUSTES[k]


def genero_de(p):
    """«h» o «m»: el de su ficha si ya tiene nombre; si no, el de su voz (las agudas, de mujer; las graves, de hombre)."""
    f = getattr(p, "ficha", None)
    if f:
        return "m" if f.get("genero") == "m" else "h"
    return "m" if getattr(p, "tono", 1.0) > 1.1 else "h"


def voz_tono(p):
    """El tono con el que suena la voz grabada de esa persona: cerca del natural, un poco distinto en cada una."""
    t = getattr(p, "tono", 1.0)
    return max(0.86, min(1.14, 0.94 + (t - 1.22) * 0.7 if t > 1.1 else 0.92 + (t - 0.80) * 0.9))


def quien(p, minuscula=False):
    f = getattr(p, "ficha", None)
    if f and (f.get("presentado") or getattr(p, "nombre_tuyo", False)) and f.get("nombre"):
        return f["nombre"]
    t = tr("Una mujer") if genero_de(p) == "m" else tr("Un hombre")
    return t.lower() if minuscula else t


class Calle:
    """Mixin de Partida."""

    def calle_iniciar(self):
        self._reacciones = []            # quién acaba de asustarse en este fotograma, para decirlo de una vez
        self.t_reaccion = -99.0
        self.t_charla = random.uniform(15, 40)
        self.t_patrullas = 4.0
        self.t_auxilio = -99.0
        self.t_aviso_auxilio = -99.0
        self.ambulancia = None           # la ambulancia que viene, atiende o se va: una cada vez
        self.t_ambulancia = 0.0
        self.rendido = None              # con las manos arriba: {"x", "y", "t", "arresto"}
        self.t_rendicion_rota = -99.0
        self.heli = None                 # el helicóptero de la policía: {"estado", "veh", ...}
        self.t_heli = None
        self.t_heli_aviso = -99.0
        self.t_represalia = -99.0

    def calle_cambio_mapa(self):
        """Al cambiar de localidad no queda nada de lo de la calle anterior."""
        self.ambulancia = None
        self.rendido = None
        self.heli = None
        self.t_heli = None
        self._reacciones = []
        self.pol_limpiar()               # ni controles, ni pinchos, ni el perro policía (persecucion.py)

    def actualizar_calle(self, dt):
        self._decir_reacciones()
        self._charla_peatones(dt)
        self.t_patrullas -= dt
        if self.t_patrullas <= 0:
            self.t_patrullas = 3.0
            self._poner_patrullas()
        self._ambulancia(dt)
        self._rendicion(dt)
        self._helicoptero(dt)

    # ------------------------------------------------------------------ 1. defensa propia
    def es_agresor(self, p):
        return defensa_propia.legitima(self, p)

    def en_defensa_propia(self):
        """¿Hay cerca alguien que te ha atacado primero y sigue en pie? Entonces disparar para defenderte no es delito."""
        if not self.cfg["defensa_propia"]:
            return False
        x, y = self.pos()
        return any(getattr(p, "agresor", False) and not p.muerto and not noqueo.fuera_de_combate(p) and p.dist(x, y) < 80 for p in self.personas)

    def marcar_agresor(self, p):
        """Alguien te ataca sin que tú le hayas tocado antes: desde ahora, defenderte de él no cuenta como delito.
        No vale para los enemigos de una misión ni de una guerra de barrio que has empezado tú, que ahí el que va a buscarlos
        eres tú; sí para los de una banda que te atacan fuera de ella."""
        if not self.cfg["defensa_propia"] or p.tipo in ("policia", "aliado", "perro", "civil"):
            return
        g = getattr(self, "guerra", None)
        if p.tag not in (None, "evento") and not (p.tag == "guerra" and not (g and g.get("tipo") in ("conquista", "pelea"))):
            return
        if getattr(p, "provocado", False) or getattr(p, "deportivo", False) or getattr(p, "inofensivo", False):
            return
        if not getattr(p, "agresor", False):
            p.agresor = True
            if "defensa_propia" not in self.j.recordado:
                self.j.recordado.append("defensa_propia")
                self.son("notificacion", cat="interfaz")
                self.decir(tr("Te han atacado primero: defenderte de quien te ataca no cuenta como delito.")
                           + ("" if self.sv_policia_comun() else tr(" Si llegan agentes, irán también a por él.")))
        self.pedir_auxilio()

    def auxilio_destino(self, v):
        """A dónde acude una patrulla: al sitio del que avisaste al 112 (aviso_112.py) o, lo normal, a donde estás tú."""
        return getattr(v, "auxilio_xy", None) or self.pos()

    def pedir_auxilio(self, forzado=False, donde=None):
        """Alguien avisa a la policía de la pelea: acude la patrulla que ande cerca o, a veces, sale una.
        Con forzado (tu llamada al 112, o al reducir a alguien), sin esperas ni sorteo: la patrulla libre más cercana de todo
        el mapa o, si no hay, una nueva (noqueo.py dice lo que contestan). Con donde, va a ese punto y no a ti. Devuelve la patrulla que va, o por qué no va
        ninguna: "sin_policia", "servidor", "buscado" o "sin_unidades"; None si nadie ha avisado."""
        j = self.j
        if self.cfg["sin_policia"] or not self.mundo.policia or self.mundo.tipo == "mar":
            return "sin_policia"
        if self.sv_policia_comun():
            return "servidor"
        if j.estrellas:
            return "buscado"
        if self.mision and self.mision["def"].get("tutorial"):
            return "sin_unidades"
        if not forzado and self.t - self.t_auxilio < 45:
            return None
        ya = next((v for v in self.vehiculos if getattr(v, "auxilio", None) and not v.muerto), None)
        if ya is not None:                                       # ya hay una en camino, o con los agentes fuera
            if forzado:
                if not ya.desplegado:
                    ya.auxilio_xy = donde                        # la última llamada manda: a ti, si ahora te atacan a ti
                ya.auxilio = max(ya.auxilio, self.t + self.sis.noqueo.plazo_auxilio(ya, donde))
            return ya
        x, y = donde or self.pos()
        libres = [v for v in self.vehiculos if v.ia == "policia" and not v.muerto and not v.desplegado and (forzado or v.dist(x, y) < 220)]
        if libres:
            v = min(libres, key=lambda v: v.dist(x, y))
        elif forzado or random.random() < aj("auxilio_prob") * (2 if self.hon_buena_gente() else 1) / 100.0:      # a la buena gente se le ayuda antes
            v = None
            for _ in range(noqueo.AJ.entero("intentos_patrulla") if forzado else 1):
                v = self._crear_patrulla(x, y)
                if v is not None:
                    break
            if v is None:
                return "sin_unidades" if forzado else None
        else:
            return None
        self.t_auxilio = self.t
        v.auxilio = self.t + (self.sis.noqueo.plazo_auxilio(v, donde) if forzado else 60.0)
        v.auxilio_xy = donde
        v.t_calma = 0.0
        if not forzado:
            self.decir(tr("Alguien ha avisado a la policía: una patrulla viene hacia la pelea."))
        return v

    def _crear_patrulla(self, x, y, ronda=False):
        pos = self._punto_llegada(x, y)
        if pos is None or any(o.dist(pos[0], pos[1]) < 25 for o in self.vehiculos):
            return None
        e = G.agentes_nivel(1, perfil=PM.en_la_calle(self))      # en lo que salga la policía de esta localidad (policia_mapa.py)
        v = Vehiculo(self.modelos.get(e["vehiculo"]) or self.modelos["patrulla"], pos[0], pos[1], pos[2], "policia")
        v.agentes = e
        v.ocupado = True
        v.ronda = ronda
        if ronda:
            policia_personal.asignar(self, v)
        v.vel = v.vel_obj = random.uniform(8.0, 11.0)
        self.vehiculos.append(v)
        return v

    def _agresores(self, x, y, radio):
        a_bordo = {id(q) for v in self.vehiculos if not v.muerto for q in getattr(v, "pasajeros", ())}
        return [e for e in self.personas if (justicia_npc.denunciado(self, e)
                or e.tipo not in ("policia", "aliado", "perro") and ((self.cfg["defensa_propia"] and getattr(e, "agresor", False))
                or necesidades_npc.local(self) and getattr(e, "plaga_denunciada", False)))
                and not e.muerto and id(e) not in a_bordo and not necesidades_npc.oculto(self, e)
                and not justicia_npc.sometido(self, e)
                and e.dist(x, y) < radio]

    def agente_auxilia(self, p, dt):
        """Un agente con un agresor a la vista va a por él. Si además te buscan a ti, va a por quien tenga más cerca.
        Devuelve True si en este fotograma se ha ocupado del agresor."""
        if getattr(p, "po_id", None) is not None or getattr(self, "rendido", None):
            return False
        if policia_personal.leal(self, p):
            return False
        if justicia_npc.agente_rendicion(self, p, dt):
            return True
        if denuncias_npc.agente(self, p, dt):
            return True
        if vehiculos_delincuentes_policia.agente(self, p, dt):
            return True
        cand = [q for q in self._agresores(p.x, p.y, float("inf") if NC.mapa(self, p) else 45) if not NE.unidos(self, p, q)]
        if not cand:
            return placas_recuperadas.agente(self, p, dt)
        e = min(cand, key=lambda q: q.dist(p.x, p.y))
        de = e.dist(p.x, p.y)
        px, py = self.pos()
        if (self.j.estrellas > 0 and p.dist(px, py) < de and not NE.miembro(self, p)
                and not retransmisiones.fuera_de_vista(self)):
            return False
        if equipo_especial.incapacitado(self,p) or not equipo_especial.vision(self,p,e) or equipo_especial.turno_npc(self,p,dt,e):
            return True
        if noqueo.indefenso(e):                                  # KO, reducido, rendido o cegado: se lo llevan, sin dispararle
            return self.sis.noqueo.agente_detiene(p, e, dt)
        a = IN.arma(self, p)
        cuerpo = a["tipo"] == "cuerpo"
        alcance = 1.8 if cuerpo else min(a["alcance"], 28.0)
        mapa = NC.mapa(self, p)
        if not mapa and de > alcance * 0.6:
            self._andar_hacia(p, e.x, e.y, 3.7, dt)
            p.t_paso -= dt
            if p.t_paso <= 0 and p.dist(px, py) < 30:
                p.t_paso = 0.33
                self.son("paso_npc", xy=(p.x, p.y), ref=3, maxd=30, vol=0.9, tono=0.85)
        if not getattr(p, "ha_dado_alto", False):
            p.ha_dado_alto = True
            if self.t - self.t_aviso_auxilio > 12:
                self.t_aviso_auxilio = self.t
                self.decir(f"{p.nombre}: {random.choice(LISTAS['frases_auxilio'])}")
        p.t_disparo -= dt
        if (not mapa and de > alcance) or p.t_disparo > 0:
            return True
        p.t_disparo = random.uniform(0.9, 1.6)
        if not IN.gastar(self, p, a):
            return True
        justicia_npc.registrar(self, p, e, tipo="ataque")
        desgaste = self.sis.desgaste.disparo(a.get("id"), p)
        self.son(a["sonido"], xy=(p.x, p.y), ref=4 if cuerpo else 12, maxd=200, vol=0.8)
        if NC.ataque(self, p, e, a):
            return True
        if random.random() < NE.punteria(self, p, getattr(p, "punteria", G.PUNTERIA)) * (1.0 if mapa else 1.0 - 0.5 * de / alcance) * necesidades_npc.punteria_total(self, p) + desgaste:
            self.herir_por_otro(e, a["dano"] * 0.6, p)
        return True

    def herir_por_otro(self, e, dano, autor):
        """Daño ajeno sin crédito del jugador; el robo de sus agresores sigue siendo independiente."""
        dano = NE.limitar_dano(self, e, NC.golpe(self, autor, e, dano), autor)
        if e.muerto or dano <= 0 or (necesidades_npc.oculto(self, e) and getattr(self, "_rn_lesion_en_curso", None) is not e):
            return
        if (dano := DP.absorber(self, e, dano)) <= 0:
            return
        necesidades_npc.salud_referencia(self, e)
        legal = justicia_npc.legal(self, autor, e)
        visto = justicia_npc.testigo_actual(self)
        if visto is None:
            visto = justicia_npc.observado(self, autor, e)
        if dano >= e.salud and NC.ultima_decision(self, e):
            return
        NC.antes_dano(self, autor, e)
        if not NE.miembro(self, autor) and trucos_robo.activo(self, "robar_agresores") and trucos_robo.atacante(self, e):
            trucos_robo.antes_de_dano(self, e, dano)
        e.salud -= dano
        if getattr(e, "postura_ronda", None):
            posturas_calle.herida(self, e, autor)
        if not legal:
            justicia_npc.registrar(self, autor, e, puntos=3 if e.salud <= 0 else 1,
                                  tipo="agresion", testigo=visto, justificable=False)
        if e.salud > 0:
            if getattr(self, "_ee_sin_dolor", None) is not e:
                self.voz_persona(e, "dolor")
            return
        e.muerto = True
        causas_combate.baja(self, e, getattr(self, "_ciclo_causa_jugador", None) is e, autor)
        botin_caidos.ajeno(self, e, autor)
        e.t_estado = self.t
        trucos_policia.baja(self, e, autor)
        trucos_conflictos.baja(self, e, autor)
        self.son("muerte_npc", xy=(e.x, e.y), ref=6, tono=e.tono)
        if autor is None:
            self.decir(tr('{nombre} cae al suelo.').format(nombre=e.nombre), canal="combate", prioridad="secundario")
        else:
            self.decir(tr('{nombre} abate a {nombre2}.').format(nombre=autor.nombre, nombre2=e.nombre), canal="combate", prioridad="secundario")
        if self.objetivo is e:
            self.objetivo = None
            if self.cfg["punteria"] == "completa" and not trucos_armas.activo(self, "alcance_mapa"):
                self.fijar(callar=True)
        self.aviso_ambulancia(e.x, e.y)

    def patrulla_sin_busqueda(self, v, d, dt):
        """Lo que hace un coche patrulla cuando no te buscan: nada, hacer su ronda, o acudir a una pelea en la que te han atacado."""
        mando = vehiculos_delincuentes_policia.patrulla(self, v, dt)
        if mando is not None:
            return mando
        aux = getattr(v, "auxilio", None)
        if not aux:
            if v.sirena:
                v.sirena.parar()
                v.sirena = None
            if v.desplegado:
                return 0.0, self._decidir_trafico
            if getattr(v, "ronda", False):
                if self._obstaculo(v) or self._semaforo_rojo(v):
                    return 0.0, self._decidir_trafico
                return v.vel_obj, self._decidir_trafico
            if self._obstaculo(v) or self._semaforo_rojo(v):     # sin ronda ni aviso, también para en rojo y tras el de delante:
                return 0.0, self._decidir_trafico               # antes cruzaba en rojo y se llevaba al piloto del GPS por delante
            return 11.0, self._decidir_trafico
        px, py = self.auxilio_destino(v)
        d = v.dist(px, py)
        hay = bool(self._agresores(v.x, v.y, 70) or self._agresores(px, py, 60))
        if v.desplegado:
            v.t_calma = 0.0 if hay else getattr(v, "t_calma", 0.0) + dt
            if v.t_calma > 6.0:
                self._recoger_agentes(v)
            return 0.0, self._decidir_policia
        if self.t > aux or (not hay and d < 70):                 # ya no hay pelea a la que ir
            v.auxilio = v.auxilio_xy = None
            v.ronda = True
            return v.vel_obj, self._decidir_trafico
        if v.sirena is None:
            v.sirena = self.son("sirena", bucle=True, xy=(v.x, v.y), ref=14, maxd=260, vol=0.7)
        if d < 16 or self.no_se_acerca(v, d, 60):
            if v.vel < 1.0:
                self._desplegar_auxilio(v)
            return 0.0, self._decidir_policia
        dx, dy = M.DIRS[v.dir]
        a = (px - v.x) * dx + (py - v.y) * dy
        lat = abs((px - v.x) * dy - (py - v.y) * dx)
        if a < -15 and lat < 20 and self.t > v.t_giro:
            v.t_giro = self.t + 3
            v.dir = (v.dir + 2) % 4
        if self._obstaculo(v, 9):                                # acude deprisa, pero no se lleva a nadie por delante
            return 0.0, self._decidir_policia
        return (min(v.modelo["vel_max"] * 0.6, 9.0) if d < 35 else v.modelo["vel_max"] * 0.6), self._decidir_policia

    def no_se_acerca(self, v, d, cerca):
        """¿Lleva un rato sin poder acercarse más a donde va? Pasa cuando el sitio está dentro de una manzana (una plaza,
        un parque, la playa), lejos de toda calzada: rodearla no acerca. Entonces, si ya está cerca, se para y se sigue a pie."""
        mejor = getattr(v, "d_mejor", None)
        if mejor is None or d < mejor - 1.0:
            v.d_mejor, v.t_mejor = d, self.t
            return False
        return d < cerca and self.t - v.t_mejor > 5.0

    def _desplegar_auxilio(self, v, vehiculo_denunciado=False):
        if v.desplegado:
            return
        v.desplegado = True
        v.ocupado = False
        v.t_calma = 0.0
        e = getattr(v, "agentes", None) or G.agentes_nivel(1)
        e, vuelven = policia_personal.dotacion(self, v, e)
        for k in range(e["ocupantes"]):
            x, y = self.mundo.punto_libre(v.x + random.uniform(-3, 3), v.y + random.uniform(-3, 3))
            p = policia_personal.agente(e, vuelven, k, x, y)
            p.hostil = False
            p.estado = "quieto"
            p.coche = v
            if policia_personal.pacifico(self, v):
                policia_personal.marcar(self, p)
            p.t_disparo = random.uniform(0.4, 1.0)
            self.personas.append(p)
        self.son("puerta_coche", xy=(v.x, v.y))
        if vehiculo_denunciado:
            self.decir(tr("Los agentes bajan de la patrulla para detener el vehículo denunciado."))
        else:
            self.decir(tr('Llega una patrulla y se bajan {ocupantes} agentes. {situar}. Van a por quien te ha atacado, no a por ti.').format(ocupantes=(e['ocupantes']), situar=(self.situar(v.x, v.y, tr('Está')))))

    def _recoger_agentes(self, v):
        grupo = [p for p in self.personas if p.tipo == "policia" and getattr(p, "coche", None) is v]
        for p in grupo:
            if policia_personal.leal(self, p):
                policia_personal.desligar(self, p)
                continue
            self.personas.remove(p)
            if self.objetivo is p:
                self.objetivo = None
        if v.ia != "policia":
            return
        policia_personal.reembarcar(self, v, grupo)
        v.desplegado = False
        v.ocupado = True
        v.auxilio = None
        v.ronda = True
        v.d_mejor = None
        v.vel_obj =max(getattr(v, "vel_obj", 0) or 0, 9.0)
        px, py = self.pos()
        dx, dy = M.DIRS[v.dir]
        if 0 < (px - v.x) * dx + (py - v.y) * dy < 25 and abs((px - v.x) * dy - (py - v.y) * dx) < 4:
            v.dir = (v.dir + 2) % 4                              # le cortas el paso: da media vuelta y se va, no se queda esperando a tu lado
            v.t_giro = self.t + 3
        if v.sirena:
            v.sirena.parar()
            v.sirena = None
        self.son("puerta_coche", xy=(v.x, v.y))
        if v.dist(*self.pos()) < 60:
            self.decir(tr("Los agentes vuelven al coche patrulla y siguen su ronda."), prioridad="secundario")

    # ------------------------------------------------------------------ 2. la gente reacciona
    def voz_persona(self, p, cual, vol=0.6):
        """El grito o la queja de una persona, con voz de hombre o de mujer."""
        mujer = genero_de(p) == "m"
        if cual == "grito":
            if mujer:
                return self.son("grito_mujer", xy=(p.x, p.y), ref=6, maxd=80, vol=vol, tono=voz_tono(p))
            return self.son("grito_hombre", xy=(p.x, p.y), ref=6, maxd=80, vol=vol, tono=voz_tono(p))
        if mujer:
            return self.son("dolor_mujer", xy=(p.x, p.y), ref=6, vol=vol + 0.2, tono=voz_tono(p))
        return self.son("dolor_npc", xy=(p.x, p.y), ref=6, tono=p.tono)

    def asustar(self, p, segundos, que="huye", grito=None, callar=False):
        """Un peatón se asusta y huye (o se aparta): se le oye gritar, y el lector lo dice, sin saturar.
        Con «callar», solo se le oye: quien llama ya cuenta lo que pasa."""
        if p.muerto or p.tipo != "civil" or NE.mantiene_calma(self, p):
            return
        ya = p.estado == "huye"
        p.t_estado = max(p.t_estado, segundos) if ya else segundos
        p.estado = "huye"
        if ya:
            return
        if random.random() < (aj("grito_prob") / 100.0 if grito is None else grito):
            self.voz_persona(p, "grito")
        self._panico(p)
        if not callar:
            self._reacciones.append((p, que))

    def _panico(self, p):
        """Cuando mucha gente se asusta a la vez cerca de ti, se oye el pánico: gritos y carreras de varios a la vez."""
        ahora = self.t
        sustos = [(t, x, y) for t, x, y in getattr(self, "_sustos", []) if ahora - t < aj("panico_segundos")]
        sustos.append((ahora, p.x, p.y))
        self._sustos = sustos
        if len(sustos) >= aj("panico_personas") and ahora - getattr(self, "t_panico", -999) > aj("panico_cada"):
            self.t_panico = ahora
            cx = sum(s[1] for s in sustos) / len(sustos)
            cy = sum(s[2] for s in sustos) / len(sustos)
            self.son("panico", xy=(cx, cy), ref=10, maxd=120, vol=0.8)
            self._sustos = []

    def _decir_reacciones(self):
        r, self._reacciones = self._reacciones, []
        if not r or not self.cfg["frases_reacciones"] or self.t - self.t_reaccion < aj("reaccion_cada"):
            return
        x, y = self.pos()
        cerca = [(p, que) for p, que in r if p.dist(x, y) < 30]
        if not cerca:
            return
        self.t_reaccion = self.t
        p, que = min(cerca, key=lambda e: e[0].dist(x, y))
        if len(cerca) == 1:
            frase = random.choice(LISTAS["frases_aparta" if que == "aparta" else "frases_huye"]).format(quien=quien(p))
        else:
            frase = random.choice(LISTAS["frases_huyen"]).format(n=len(cerca))
        self.decir(f"{frase.rstrip('.')}, {self.direccion_txt(p.x, p.y)}.", prioridad="secundario")

    # ------------------------------------------------------------------ 3. peatones que hablan entre ellos
    def pareja_de_paseo(self, p):
        """A veces la gente pasea de dos en dos: quien acaba de salir a la calle lleva a alguien al lado."""
        if self.sis.gente_conocida.al_salir(p):                  # es alguien que conoces (gente_conocida.py): va a lo suyo
            return None
        if not cupo_vecinos.disponibles(self, "peatones"):
            self.personas.remove(p)
            return None
        self.sis.nombres_gente.al_salir(p)                       # o lleva uno de los nombres de tu lista (nombres_gente.py)
        cupo_vecinos.registrar(self, p, "peatones")
        # Cada caminante llega de otro lugar. Una pareja puede venir de la misma parada.
        if not hasattr(p, "ganas_bano") and servicios_calle.activo_npc(self, p):
            p.ganas_bano = random.Random(f"bano-{self.j.semilla}-{self.dia}-{p.bloque}-{p.u}").uniform(5, 69)
        if random.random() >= aj("parejas") / 100.0 or not cupo_vecinos.disponibles(self, "peatones"):
            return None
        q = Persona("civil", 0, 0)
        q.bloque, q.sentido, q.vel = p.bloque, p.sentido, p.vel
        q.u = p.u - 1.4 * p.sentido
        self._pos_perimetro(q)
        self.personas.append(q)
        self.sis.nombres_gente.al_salir(q)
        cupo_vecinos.registrar(self, q, "peatones")
        if hasattr(p, "ganas_bano") and servicios_calle.activo_npc(self, q):
            q.ganas_bano = min(69., max(0., p.ganas_bano + q.tono * 8 - 8))
        return q

    def _charla_peatones(self, dt):
        cada = CHARLA.get(self.cfg["charla_peatones"])
        if cada is None:
            return
        self.t_charla -= dt
        if self.t_charla > 0:
            return
        self.t_charla = 2.0                                      # si ahora no puede ser, vuelve a mirar enseguida
        j = self.j
        if j.estrellas or self.transicion or self.mision_en_escena() or (j.veh and abs(j.veh.vel) > 4) or getattr(self, "guerra", None):
            return
        x, y = self.pos()
        if any(p.hostil and not p.muerto and p.dist(x, y) < 45 for p in self.personas):
            return
        cerca = [p for p in self.personas if p.tipo == "civil" and not p.muerto and p.estado == "pasea" and not p.tag and p.dist(x, y) < 11]
        pares = [(a, b) for a in cerca for b in cerca if a.id < b.id and a.dist(b.x, b.y) < 6 and self.t - getattr(a, "t_charla", -999.0) > 120]
        if not pares:
            return
        a, b = random.choice(pares)
        if random.random() < 0.5:
            a, b = b, a
        a.t_charla = b.t_charla = self.t
        self.t_charla = aj(cada) * random.uniform(0.7, 1.4)
        self.decir(self.frase_de_paso(a, b), prioridad="secundario")

    def frase_de_paso(self, a, b):
        """Lo que se oye al pasar junto a dos personas que hablan: una frase de la base de conversación, y a veces la respuesta."""
        rumor = self.ru_de_paso()                                # a veces lo que se oye es lo que se dice de ti (rumores.py)
        if rumor:
            self.son("murmullo", xy=(a.x, a.y), ref=4, maxd=30, vol=0.8, tono=voz_tono(a))
            return rumor
        fa, fb = charla.ficha(a), charla.ficha(b)
        bx = self.mundo.barrio(a.x, a.y)
        ctx = {"barrio": bx["nombre"], "ciudad": self.mundo.nombre, "hora": self.hora_txt(), "tu": ""}
        frase = respuestas.suelta(fa, ctx, LISTAS["charla_temas"])
        self.son("murmullo", xy=(a.x, a.y), ref=4, maxd=30, vol=0.8, tono=voz_tono(a))
        t = random.choice(LISTAS["frases_charla"]).format(quien=quien(a), quien_min=quien(a, True)) + " " + frase
        if random.random() < 0.5:
            t += tr(' {quien} contesta: {comentario}').format(quien=(quien(b)), comentario=(respuestas.comentario(fb)))
        return t

    # ------------------------------------------------------------------ 4. munición y armas de los caídos
    def soltar_botin(self, p):
        """Un enemigo caído suelta munición de su arma, si tú llevas una igual; con la opción de dificultad, a veces el arma entera."""
        if self.sis.nucleo.conservar_bienes(p) or trucos_robo.tomado(p):
            return None
        a = self.armas_d.get(p.arma or "")
        if not a or a["id"] == "punos" or p.tipo in ("civil", "aliado", "perro"):
            return None
        tengo = a["id"] in self.j.armas
        de_fuego = a["tipo"] in ("fuego", "explosivo")
        if self.cfg["soltar_armas"] and not self.en_servidor and not tengo and random.random() < aj("arma_prob") / 100.0:
            tipo = "arma"
        elif self.cfg["soltar_municion"] and de_fuego and tengo and random.random() < aj("municion_prob") / 100.0:
            tipo = "municion"
        else:
            return None
        balas = max(1, int(float(a.get("cargador", 1) or 1) * random.uniform(aj("municion_min"), max(aj("municion_min"), aj("municion_max"))) / 100.0)) if de_fuego else 0
        x, y = self.mundo.punto_libre(p.x + random.uniform(-1.5, 1.5), p.y + random.uniform(-1.5, 1.5))
        o = Objeto(tipo, tr('{nombre} en el suelo').format(nombre=(a['nombre'])) if tipo == "arma" else tr('Munición de {nombre}').format(nombre=(a['nombre'])), x, y)
        o.arma = a["id"]
        o.valor = balas
        o.tag = "botin"                                          # lo que suelta un caído: se recoge solo tras caer tú (despejar_escena)
        self.objetos.append(o)
        return o

    def recoger_botin(self, o):
        j = self.j
        if self.sis.policia_pruebas.recoger(o):                  # de agente, el arma de un caído es una prueba (policia_pruebas.py)
            return
        a = self.armas_d.get(getattr(o, "arma", ""))
        if not a:
            return
        self.son("recoger_municion", cat="interfaz")
        n = int(o.valor)
        if a["id"] not in j.armas:
            if o.tipo != "arma":
                self.decir(tr('Munición de {nombre}: ya no llevas esa arma, así que no te sirve.').format(nombre=(a['nombre'])))
                return
            cap = int(a.get("cargador", 0) or 0)
            j.armas[a["id"]] = {"cargador": min(cap, n), "reserva": max(0, n - cap)}
            num = self.sis.numeros_armas.numero(a["id"])
            self.decir(tr('Recoges del suelo: {nombre}').format(nombre=(a['nombre'])) + (tr(", con una bala") if n == 1 else tr(', con {n} balas').format(n=(n)) if n else "") + "."
                       + (tr(' Es el arma número {num}.').format(num=(num)) if num else tr(" Elígela con la coma o con la tecla I.")))
        elif n and self.truco_botin(a, n):                       # con la munición infinita, se cobra en dinero (trucos.py)
            return
        elif n:
            m = j.armas[a["id"]]
            m["reserva"] += n
            self.decir(tr('Recoges {n} {v} de {nombre}. Llevas {v2}.').format(n=(n), v=(_naboje_pl(n) if _pl() else (tr('bala') if n == 1 else tr('balas'))), nombre=(a['nombre']), v2=(m['cargador'] + m['reserva'])))
        else:
            self.decir(tr('{nombre}: ya llevas una igual.').format(nombre=(a['nombre'])))

    # ------------------------------------------------------------------ 5. patrullas que circulan
    def patrullas_activas(self):
        return bool(self.cfg["patrullas_calle"]) and not self.cfg["sin_policia"] and self.mundo.policia and self.mundo.tipo != "mar" \
            and not self.sv_policia_comun() and not (self.mision and self.mision["def"].get("tutorial"))

    def _poner_patrullas(self):
        if not self.patrullas_activas() or self.j.estrellas or self.transicion:
            return
        quiero = int(aj("patrullas_noche" if self.es_noche() else "patrullas")) + self.mc_patrullas()      # el verano, las fiestas y las noticias (mundo_cuenta.py)
        quiero = PM.con_densidad(self.mundo, max(0, quiero + self.po_patrullas() + self.sis.estilos.patrullas_aqui()))      # y los barrios que refuerzas de comisario (estilos.py)      # lo que ha decidido el ayuntamiento (politica.py) y la policía de aquí
        if sum(1 for v in self.vehiculos if getattr(v, "ronda", False) and not v.muerto) >= quiero:
            return
        self._crear_patrulla(*self.pos(), ronda=True)

    # ------------------------------------------------------------------ 6. ambulancias
    def aviso_ambulancia(self, x, y):
        """Ha caído alguien: al rato acude una ambulancia, atiende y se va. Solo ambiente; una cada vez."""
        if __import__("juego.trucos_mundo", fromlist=["x"]).medico_aviso(self, x, y):
            return  # Un único despacho reclama este incidente.
        if not self.cfg["ambulancias"] or self.en_servidor or self.ambulancia or self.t < self.t_ambulancia or self.mundo.tipo == "mar":
            return
        if "ambulancia" not in self.modelos or (self.mision and self.mision["def"].get("tutorial")) or random.random() >= aj("ambulancia_prob") / 100.0:
            return
        self.ambulancia = {"estado": "espera", "t": random.uniform(aj("ambulancia_espera_min"), max(aj("ambulancia_espera_min"), aj("ambulancia_espera_max"))),
                           "x": x, "y": y, "limite": 150.0, "veh": None}
        air_services.revisar_ambulancia(self)

    def _ambulancia(self, dt):
        air_services.revisar_ambulancia(self)
        a = self.ambulancia
        if not a:
            return
        v = a["veh"]
        if v is not None and v.muerto:                           # la han reventado, o has cambiado de localidad
            self.ambulancia = None
            self.t_ambulancia = self.t + 60
            return
        if a["estado"] == "espera":
            a["limite"] -= dt
            if a["limite"] <= 0:
                self.ambulancia = None
                return
            sigue = any(p.hostil and not p.muerto and p.activo and not getattr(p, "inofensivo", False) and p.dist(a["x"], a["y"]) < 50 for p in self.personas)
            if sigue or self.j.estrellas >= 3:                    # mientras dure el tiroteo, no entran
                return
            a["t"] -= dt
            if a["t"] > 0:
                return
            pos = self._punto_llegada(a["x"], a["y"])
            if pos is None:
                self.ambulancia = None
                return
            v = Vehiculo(self.modelos["ambulancia"], pos[0], pos[1], pos[2], "ambulancia")
            v.ocupado = True
            v.tag = "ambulancia"
            v.vel = 10.0
            v.destino = (a["x"], a["y"])
            v.sirena = self.son("sirena_ambulancia", bucle=True, xy=(v.x, v.y), ref=12, maxd=240, vol=0.6)
            self.vehiculos.append(v)
            a.update(estado="viene", veh=v, limite=55.0)
            self.sis.avisos_voz.entorno(tr("Se oye una ambulancia: viene a atender a los heridos."), a["x"], a["y"], breve=tr("Viene una ambulancia."))
        elif a["estado"] == "atiende":
            a["t"] -= dt
            if a["t"] <= 0:
                air_services.recoger_paciente(self, a)
                self.son("curar", xy=(v.x, v.y), ref=8, maxd=60)
                vigilancia_bugs.servicio_completado(self, v, 'medico', str(a['x']) + ':' + str(a['y']) + ':' + str(self.dia))
                self.son("puerta_coche", xy=(v.x, v.y), tono=0.82)
                v.lat_obj = 0.0
                a.update(estado="se_va", limite=45.0)
                if v.dist(*self.pos()) < 70:
                    self.sis.avisos_voz.entorno(tr("Los sanitarios terminan y la ambulancia se va."), v.x, v.y, breve=tr("La ambulancia se va."))
        elif a["estado"] == "se_va":
            a["limite"] -= dt
            if a["limite"] <= 0 or v.dist(*self.pos()) > 220:
                self.quitar_vehiculo(v)
                self.ambulancia = None
                self.t_ambulancia = self.t + 40

    def auxilios_pasar_horas(self):
        """Han pasado horas sin ti (el calabozo, dormir, un turno): la ambulancia y los bomberos que iban a venir ya vinieron
        y se fueron, sin decir nada, con los caídos y los fuegos. Antes la cuenta se quedaba parada, y la ambulancia del
        atracador que mataste aparecía horas después de salir de comisaría (calle_ausencia.py)."""
        a, self.ambulancia = self.ambulancia, None
        if a:
            self.personas = [q for q in self.personas if not (q.muerto and not q.tag and q.dist(a["x"], a["y"]) < 30)]
            self.t_ambulancia = self.t + 60
            if a["veh"] is not None and a["veh"] is not self.j.veh:
                self.quitar_vehiculo(a["veh"])
        b, self.vc_bomberos = self.vc_bomberos, None
        for f in [f for f in self.vc_fuegos if not f.get("tuyo")]:      # a estas horas ya no arde nada: sin el siseo de apagarlo
            if f.get("canal") is not None:
                f["canal"].parar()
            self.vc_fuegos.remove(f)
        if b:
            if b.get("canal") is not None:
                b["canal"].parar()
            if b["veh"] is not None and b["veh"] is not self.j.veh:
                self.quitar_vehiculo(b["veh"])

    def _decidir_destino(self, v, i, j):
        tx, ty = v.destino
        ops = self._validas(v, i, j)
        return min(ops, key=lambda d: abs((i + M.DIRS[d][0]) * M.B - tx) + abs((j + M.DIRS[d][1]) * M.B - ty) + random.uniform(0, 10))

    def _ia_ambulancia(self, v, d, dt):
        """La ambulancia: va al sitio con la sirena, sin llevarse a nadie por delante; se arrima a la acera, atiende y se va como un coche más."""
        air_services.revisar_ambulancia(self)
        a = self.ambulancia
        if not a or a.get("veh") is not v:
            return 0.0, self._decidir_trafico
        if a["estado"] == "viene":
            tx, ty = v.destino
            dd = math.hypot(tx - v.x, ty - v.y)
            a["limite"] -= dt
            if dd < 40:
                v.lat_obj = 2.2                                  # se arrima a la acera para no cortar la calle
            lejos = dd >= 20 and self.no_se_acerca(v, dd, 70)    # los heridos están dentro de una manzana: se para y van a pie
            if dd < 20 or lejos or a["limite"] <= 0:
                if v.vel < 1.0:
                    if v.sirena:
                        v.sirena.parar()
                        v.sirena = None
                    a.update(estado="atiende", t=aj("ambulancia_atiende") + (8.0 if dd >= 20 else 0.0))      # los heridos siguen donde cayeron
                    self.son("puerta_coche", xy=(v.x, v.y), tono=0.82)
                    if d < 120:
                        self.sis.avisos_voz.entorno((tr('Llega la ambulancia y los sanitarios atienden a los heridos. {situar}.') if dd < 20 else
                                    tr('La ambulancia no puede acercarse más: los sanitarios bajan y van a pie hasta los heridos. {situar}.')).format(situar=(self.situar(v.x, v.y, tr('Está')))),
                                                    v.x, v.y, breve=tr("Llega la ambulancia."))
                return 0.0, self._decidir_destino
            if self._obstaculo(v, 11):
                return 0.0, self._decidir_destino
            dx, dy = M.DIRS[v.dir]
            if (tx - v.x) * dx + (ty - v.y) * dy < -15 and abs((tx - v.x) * dy - (ty - v.y) * dx) < 20 and self.t > v.t_giro:
                v.t_giro = self.t + 3
                v.dir = (v.dir + 2) % 4
            return (7.0 if dd < 40 else min(v.modelo["vel_max"] * 0.6, 16.0)), self._decidir_destino
        if a["estado"] == "atiende":
            return 0.0, self._decidir_trafico
        if self._obstaculo(v) or self._semaforo_rojo(v):
            return 0.0, self._decidir_trafico
        return 10.0, self._decidir_trafico

    # ------------------------------------------------------------------ 7. rendirse
    def rendicion_txt(self, nivel=None):
        """Lo que te cuesta rendirte con ese nivel de búsqueda, en una frase."""
        j = self.j
        n = j.estrellas if nivel is None else nivel
        if n <= 2:
            return tr("Con tan poca búsqueda es una detención corriente: puedes arreglarlo con una multa, si la opción está activada.")
        multa, horas, todas = self._pena_rendicion(n)
        return (tr('Con nivel {n}: {multa} euros de multa, {horas} horas de calabozo y te quedas sin tus armas de fuego').format(n=(n), multa=(multa), horas=(horas))
                + (tr(" y sin las demás armas ni el chaleco.") if todas else "."))

    def _pena_rendicion(self, n):
        j = self.j
        multa = min(j.dinero, int(aj("rendicion_multa") * n + j.dinero * aj("rendicion_dinero") * n / 100.0))
        return HL.multa(self, multa), int(8 + aj("rendicion_horas") * (n - 2)), n >= aj("rendicion_nivel_armas")

    def _agentes_cerca(self, radio=70):
        x, y = self.pos()
        return any(policia_personal.en_servicio(self, p) and p.dist(x, y) < radio for p in self.personas) or \
            any(v.ia == "policia" and not v.muerto and v.dist(x, y) < radio for v in self.vehiculos)

    def rendirse(self):
        """Mayúsculas H: levantas las manos. Los agentes dejan de disparar y vienen a detenerte."""
        j = self.j
        if self.transicion:
            return False
        if self.rendido:
            self._romper_rendicion(tr("Bajas las manos."))
            return False
        if self.sv_policia_comun():
            self.decir(tr("En este servidor la policía la lleva el servidor, y con ella no hay rendición con las manos arriba."), True)
            return False
        if j.estrellas == 0:
            self.decir(tr("Nadie te busca: no hay ante quién rendirse."), True)
            return False
        if self.t < self.t_rendicion_rota:
            self.app.son("error")
            self.decir(tr("Acabas de romper una rendición: los agentes no se fían. Espera un poco."), True)
            return False
        if j.veh and abs(j.veh.vel) > 2:
            self.decir(tr("Detén el vehículo antes de rendirte."), True)
            return False
        if not self._agentes_cerca():
            self.decir(tr("No hay ningún agente cerca ante quien rendirte. Espera a que lleguen."), True)
            return False
        x, y = self.pos()
        self.rendido = {"x": x, "y": y, "t": 0.0, "arresto": 0.0, "dicho": False}
        self.son("levantarse")
        self.sv_ruido("grito")
        self.decir(tr("Levantas las manos y gritas que te rindes. Los agentes dejan de disparar y vienen a por ti: no te muevas ni ataques. ")
                   + self.rendicion_txt() + tr(" Con Mayúsculas H otra vez, bajas las manos."), True)
        return True

    def _romper_rendicion(self, texto):
        if not self.rendido:
            return
        self.rendido = None
        self.t_rendicion_rota = self.t + 25.0
        self.decir(texto + tr(" Los agentes vuelven a disparar."), True)

    def _rendicion(self, dt):
        r = self.rendido
        if not r:
            return
        j = self.j
        if j.estrellas == 0 or self.transicion:
            self.rendido = None
            return
        x, y = self.pos()
        if math.hypot(x - r["x"], y - r["y"]) > 1.5:
            self._romper_rendicion(tr("Te has movido: se acabó la rendición."))
            return
        r["t"] += dt
        if self.sis.policia_equipo.rendicion(r):                 # el agente no llega hasta ti: al rato, otro te esposa
            return
        if r["t"] > 50 and not self._agentes_cerca(90):
            self.rendido = None
            self.decir(tr("Nadie viene a detenerte. Bajas las manos."))

    def agente_detiene(self, p, d, dt):
        """Con las manos arriba, el agente no dispara: se acerca y te esposa. Devuelve True si te ha detenido."""
        if policia_personal.leal(self, p):
            return False
        r = self.rendido
        if r.get("rehabilitacion"):
            if not justicia_entrega.agente(self, p):
                r["arresto"] = 0.0
                return False
            d = math.dist(trucos_armas.posicion(self, p), trucos_armas.posicion(self))
        if not r["dicho"] and d < 25:
            r["dicho"] = True
            self.decir(f"{p.nombre}: {random.choice(LISTAS['frases_rendicion'])}")
        if d > 1.8:
            self._andar_hacia(p, *self.pos(), 3.7, dt)
            p.t_paso -= dt
            if p.t_paso <= 0 and d < 30:
                p.t_paso = 0.33
                self.son("paso_npc", xy=(p.x, p.y), ref=3, maxd=30, vol=0.9, tono=0.85)
        if d < 3.0:
            r["arresto"] += dt
            if r["arresto"] > 1.2:
                self.detener(rendicion=True, sin_trato=bool(r.get("rehabilitacion")), voluntaria=bool(r.get("rehabilitacion")))
                return True
        return False

    # ------------------------------------------------------------------ 8. helicóptero de la policía
    def heli_activo(self):
        return (bool(self.cfg["helicoptero_policia"]) or trucos_policia.habilitado(self, trucos_policia.HELICOPTEROS)) and not self.cfg["sin_policia"] and (PM.actua_en(self.mundo, "helicoptero") or self.sis.huida_agua.heli()) \
            and not self.sv_policia_comun() and "helicoptero" in self.modelos

    def heli_te_tiene(self):
        """El helicóptero te tiene localizado: mientras sea así, no hay manera de despistar a la policía."""
        h = self.heli
        return bool(h and h["estado"] == "vigila" and not equipo_especial.electronica(self,h.get("veh"))
                    and equipo_especial.vision(self,h["veh"],self.j))

    def _aspecto(self):
        v = self.j.veh
        return ("veh", v.id) if v else ("pie",)

    def oculto_del_cielo(self):
        """A pie y pegado a una fachada, bajo el alero, o a cubierto tras una pared: desde arriba no se te ve."""
        j = self.j
        if retransmisiones.fuera_de_vista(self):
            return True
        if j.veh:
            return False
        if self.nadando:
            return self.buceando                                 # en el agua, sumergirse
        return any(self.mundo.superficie(j.x + dx, j.y + dy) == "pared" for dx, dy in ((1.2, 0), (-1.2, 0), (0, 1.2), (0, -1.2)))

    def entrar_bajo_techo(self, l):
        """Entras en un edificio (un local, tu casa, un garaje, un taller): el helicóptero deja de verte en el acto."""
        h = self.heli
        if h and h["estado"] == "vigila" and l.tipo not in LISTAS["helicoptero_sin_techo"]:
            self._heli_pierde(tr("Al entrar bajo techo, el helicóptero te pierde de vista."))
        if l.tipo not in LISTAS["helicoptero_sin_techo"]:
            self.pol_bajo_techo()                                # y el perro policía se queda en la puerta (persecucion.py)

    def _heli_voz(self, texto):
        h = self.heli
        v = h["veh"]
        c = self.son("megafono", xy=(v.x, v.y), ref=40, maxd=450, vol=0.9)
        c.alto = aj("helicoptero_altura")
        self.decir(texto)

    def _heli_llega(self):
        x, y = self.pos()
        ang = random.uniform(0, 2 * math.pi)
        v = Vehiculo(self.modelos["helicoptero"], x + math.sin(ang) * 320, y + math.cos(ang) * 320, 0, "heli_policia")
        v.nombre = tr("Helicóptero de la policía")
        v.salud = v.salud_max = float(aj("helicoptero_salud"))
        v.hostil = v.ocupado = v.volando = True
        v.tag = "helicoptero"
        v.canal = self.son("helicoptero_policia", bucle=True, xy=(v.x, v.y), ref=35, maxd=460, vol=0.9)
        v.canal.alto = aj("helicoptero_altura")
        self.vehiculos.append(v)
        self.heli = {"estado": "llega", "veh": v, "ang": ang, "sentido": random.choice([-1, 1]), "t_oculto": 0.0, "t_visto": 0.0, "t_busca": 0.0,
                     "t_megafono": 0.0, "centro": (x, y), "vistos": set(), "pista": False}
        self.son("notificacion", cat="interfaz")
        self.pol_radio("radio_helicoptero", prioridad=True, calle=self._pol_calle_de(x, y))
        self.sis.avisos_voz.corto(tr('Se oye un helicóptero: la policía te busca también desde el aire. {situar}. Mientras te tenga localizado no podrás despistar a nadie: pégate a una fachada, entra en un edificio o cambia de vehículo sin que te vea.').format(situar=(self.situar(v.x, v.y, tr('Viene')))))

    def _heli_fuera(self, texto=None, volver=None):
        h = self.heli
        self.heli = None
        self.t_heli = self.t + (aj("helicoptero_vuelve") if volver is None else volver)
        if h and not h["veh"].muerto:
            self.quitar_vehiculo(h["veh"])
        if texto:
            self.decir(texto)

    def _heli_pierde(self, texto):
        h = self.heli
        x, y = self.pos()
        h.update(estado="busca", centro=(x, y), t_busca=float(aj("helicoptero_busca")), t_visto=0.0, t_oculto=0.0)
        self.son("policia_perdida", cat="interfaz", vol=0.5)
        self.sis.avisos_voz.corto(texto + tr(" Da vueltas buscándote: ya puedes despistar a la policía. Si sales al descubierto tal como te vio, te encuentra; con otro vehículo no te reconoce."), texto)

    def _helicoptero(self, dt):
        j = self.j
        h = self.heli
        nivel = 1 if self.sis.huida_agua.heli() else aj("helicoptero_nivel")      # huyendo a nado, antes (huida_agua.py)
        if h is None:
            if not self.heli_activo() or j.estrellas < nivel or self.transicion:
                self.t_heli = None
                return
            if self.t_heli is None:
                self.t_heli = self.t + aj("helicoptero_llega")
            if self.t >= self.t_heli:
                self._heli_llega()
            return
        v = h["veh"]
        if h["estado"] == "cae":
            h["t"] -= dt
            if h["t"] <= 0:
                self._heli_se_estrella(h)
            return
        if v.muerto:
            self.heli = None
            return
        if v is j.veh or realismo_vehiculos.npc_motor(self, v, dt):
            return
        if j.estrellas < nivel or not self.heli_activo():
            self._heli_fuera(None if self.transicion or j.estrellas == 0 else tr("El helicóptero de la policía se retira."))
            return
        if equipo_especial.electronica(self,v):
            return  # conserva vuelo/motor; sin seguimiento electrónico no persigue ni dispara
        x, y = self.pos()
        radio = aj("helicoptero_radio")
        oculto = self.oculto_del_cielo() or not equipo_especial.vision(self,v,j)
        if h["estado"] == "llega":
            tx, ty, vel = x, y, 42.0
            if v.dist(x, y) < radio + 12:
                h["ang"] = math.atan2(v.x - x, v.y - y)
                if oculto:
                    h.update(estado="busca", centro=(x, y), t_busca=float(aj("helicoptero_busca")))
                    self.decir(tr("El helicóptero llega y da vueltas sobre la zona: todavía no te ha visto."))
                else:
                    h["estado"] = "vigila"
                    h["vistos"].add(self._aspecto())
                    self._heli_voz(tr("El helicóptero te enfoca. Por el altavoz: ") + random.choice(LISTAS["megafono"]))
                    h["t_megafono"] = random.uniform(22, 38)
        else:
            cx, cy = (x, y) if h["estado"] == "vigila" else h["centro"]
            r = radio if h["estado"] == "vigila" else radio * 1.3
            h["ang"] += h["sentido"] * (26.0 / r) * dt
            tx, ty, vel = cx + math.sin(h["ang"]) * r, cy + math.cos(h["ang"]) * r, 34.0
        ddx, ddy = tx - v.x, ty - v.y
        dist = math.hypot(ddx, ddy)
        if dist > 0.1:
            paso = min(dist, vel * dt)
            v.x, v.y = v.x + ddx / dist * paso, v.y + ddy / dist * paso
            v.rumbo = M.rumbo_a(ddx, ddy)
        if v.canal:
            v.canal.mover(v.x, v.y)
        if h["estado"] == "vigila":
            h["vistos"].add(self._aspecto())
            if oculto:
                h["t_oculto"] += dt
                h["t_tic"] = h.get("t_tic", 0.0) - dt
                if h["t_tic"] <= 0:                              # mientras no te ve, el latido de «te buscan y no te ven», más agudo
                    h["t_tic"] = 1.0
                    self.son("buscando", vol=0.5, cat="interfaz", tono=1.3)
                if not h["pista"] and h["t_oculto"] > 1.0 and not self.nadando:      # se explica una vez por helicóptero
                    h["pista"] = True
                    self.decir(tr("Pegad[o|a] a la fachada, el helicóptero no te ve. Aguanta así unos segundos."))
                if h["t_oculto"] >= aj("helicoptero_pierde"):
                    self._heli_pierde(tr("El helicóptero te ha perdido de vista."))
            else:
                h["t_oculto"] = 0.0
                h["t_megafono"] -= dt
                if h["t_megafono"] <= 0:
                    h["t_megafono"] = random.uniform(22, 38)
                    self._heli_voz(tr("Helicóptero de la policía: ") + random.choice(LISTAS["megafono"]))
            self.sis.helicoptero_ataque.actualizar(h, dt)        # y con la búsqueda al máximo, dispara (helicoptero_ataque.py)
        elif h["estado"] == "busca":
            h["t_busca"] -= dt
            a_la_vista = not oculto and math.hypot(x - h["centro"][0], y - h["centro"][1]) < radio * 2
            # te reconoce si vas como te vio, o si un agente de tierra te tiene delante y le canta dónde estás
            if a_la_vista and (self._aspecto() in h["vistos"] or self._agentes_cerca(40)):
                h["t_visto"] += dt
                if h["t_visto"] >= aj("helicoptero_reconoce"):
                    h.update(estado="vigila", t_visto=0.0, t_oculto=0.0)
                    h["t_megafono"] = random.uniform(22, 38)
                    self.son("estrella_sube", cat="interfaz", vol=0.6)
                    self._heli_voz(tr("¡El helicóptero te ha vuelto a localizar! Por el altavoz: ") + random.choice(LISTAS["megafono"]))
            else:
                h["t_visto"] = 0.0
            if h["estado"] == "busca" and h["t_busca"] <= 0:
                self._heli_fuera(tr("El helicóptero no te encuentra y se retira."))
        trucos_policia.helicoptero(self, h, dt)

    def heli_danado(self, v, dano, *, letal=False):
        """Le das al helicóptero. Las armas ligeras no le hacen nada: hace falta un rifle, una carabina o un explosivo."""
        h = self.heli
        if not h or h["veh"] is not v or h["estado"] == "cae":
            return
        if not letal and dano < aj("helicoptero_dano_minimo") * 0.55:
            if self.t - self.t_heli_aviso > 8:
                self.t_heli_aviso = self.t
                self.decir(tr("Las balas rebotan en el helicóptero: hace falta un arma pesada, un rifle o un explosivo."))
            return
        if (dano := DP.absorber(self, v, dano)) <= 0:
            return
        antes = v.salud / v.salud_max
        v.salud -= dano
        self.son("bala_impacto", xy=(v.x, v.y), ref=30, maxd=300)
        if antes > 0.5 >= v.salud / v.salud_max > 0:
            self.decir(tr("El helicóptero echa humo."), prioridad="secundario")
        if v.salud > 0:
            return
        j = self.j
        v.salud = 0.0
        c = self.son("explosion", xy=(v.x, v.y), ref=40, maxd=500)
        c.alto = aj("helicoptero_altura")
        x, y = v.x, v.y
        self.quitar_vehiculo(v)
        self.heli = {"estado": "cae", "veh": v, "t": 2.2, "x": x, "y": y}
        j.stats["helicopteros"] = j.stats.get("helicopteros", 0) + 1
        if defensa_propia.local(self) and defensa_propia.legitima(self, v):
            self.app.vibrar(1.0, 1.0, 500)
            self.decir(tr("Has derribado al helicóptero que te atacaba. Cae en llamas: apártate. La defensa propia no borra otros cargos ni búsquedas pendientes."), True)
            return
        if getattr(self, "_riesgo_sin_testigo", False):
            return
        j.cargos_helicoptero = int(getattr(j, "cargos_helicoptero", 0)) + 1
        self.cambiar_ciudadania(-8.0)
        self.cambiar_reputacion(4)
        self.t_represalia = self.t + 120.0
        self.t_evasion = 0.0
        self.app.vibrar(1.0, 1.0, 500)
        self.decir(tr('¡Has derribado el helicóptero de la policía! Cae envuelto en llamas, {metros}, {direccion_txt}: apártate. Toda la policía de la comarca se vuelca en buscarte: durante dos minutos tardarás el doble en despistarla, y si te cogen pagarás {int} euros más por el helicóptero.').format(metros=(M.metros(math.hypot(x - self.pos()[0], y - self.pos()[1]))), direccion_txt=(self.direccion_txt(x, y)), int=(int(aj('helicoptero_multa')))), True)

    def _heli_se_estrella(self, h):
        v = h.get("veh")  # También llegan restos sin vehículo asociado, solo con coordenadas.
        if v is not None and getattr(self, "_tr_area_vehiculo", None) is not v:
            return A.con_vehiculo(self, v, self._heli_se_estrella, h)
        if getattr(v, "_world_fire_blame", True) is False and not getattr(self, "_riesgo_sin_testigo", False):
            from .riesgos_persistentes import con_causa
            return con_causa(self, False, self._heli_se_estrella, h)
        x, y = h["x"], h["y"]
        jugador, alcance = A.area_vehiculo(self, v)
        autor = A.autor_vehiculo(self, v) if v is not None and not jugador else None
        if v is not None:
            owner = getattr(v, "_world_fire_owner", "player" if jugador else autor)
            F.vehicle_explosion(self, v, x, y, owner=owner,
                                culpable=getattr(v, "_world_fire_blame", True))
        self.heli = None
        self.t_heli = self.t + aj("helicoptero_vuelve")
        self.son("explosion", xy=(x, y), ref=30, maxd=400)
        self.son("cristal", xy=(x, y), ref=20, maxd=200)
        if v is None or not F.enabled(self):
            self.sis.fuego_vecino.prender(x, y, tr("los restos del helicóptero"), responsable=jugador, autor=autor)
        self.app.vibrar(1.0, 1.0, 600)
        j = self.j
        px, py = self.pos()
        riesgo = A.local(self) or getattr(v, "_world_fire_owner", None) is not None
        d = A.distancia_area(self, (x, y, 0.), A.posicion(self), jugador=jugador, alcance=alcance) if riesgo else math.hypot(px - x, py - y)
        for o in list(self.vehiculos):
            distancia = A.distancia_area(self, (x, y, 0.), A.posicion(self, o), jugador=jugador, alcance=alcance) if riesgo else o.dist(x, y)
            if not o.muerto and (not getattr(o, "volando", False) or A.altura_libre(self, jugador=jugador, alcance=alcance)) and distancia < 10:
                self.danar_vehiculo(o, 90 * (1 - distancia / 10.0), responsable=jugador, autor=autor)
        if d < 10 and not j.veh:
            self.danar_jugador(15 + 50 * (1 - d / 10.0), (x, y), causa=getattr(v, "_gp_causa", None))
        for p in self.personas:
            if p.tipo == "civil" and not p.muerto and p.dist(x, y) < 50:
                self.asustar(p, 14)


from .i18n import polaco as _pl  # noqa: E402  una sola copia para todo el juego (issue 121, B8e3)
from . import justicia_npc
from . import equipo_especial
from . import defensa_propia
from . import vehiculos_delincuentes_policia
from . import necesidades_npc
from . import trucos_robo
from . import trucos_armas
from . import trucos_policia
from . import trucos_armas as A
from . import denuncias_npc
from . import causas_combate
from . import trucos_conflictos, posturas_calle
from . import charla, respuestas
from . import vigilancia_bugs
from . import justicia_entrega
from . import realismo_vehiculos
from . import incendios_persistentes as F


def _naboje_pl(n):
    if n == 1:
        return "nabój"
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return "naboje"
    return "nabojów"
