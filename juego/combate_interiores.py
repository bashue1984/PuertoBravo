"""Combate local en un recinto: actores reales, listas físicas aisladas.

La calle se conserva entre cada tecla/fotograma. Nunca se ejecuta el bucle de
misiones, tráfico o población con coordenadas temporales de una habitación.
"""
import copy
import math
from contextlib import contextmanager

import pygame

from . import impactos_urbanos as IU, ensayo_recinto as ER
from . import emergencias_edificios as EE
from . import vehiculos_calle as VC
from .edificios import es_edificio
from .entidades import Objeto, Persona
from .i18n import tr
from .iglesias import hora_dicha
from .menus import Menu, Opcion, ampliar_menu
from . import necesidades_npc as N
from . import movilidad_personal, epocas, identidad_prision
from . import ciclo_vida, espiritu_estado as espiritu
from . import iglesias, biblioteca, universidad, museos
from . import riesgos_persistentes
from . import trucos_mundo as TM, realismo_npc
from . import equipo_especial
from . import denuncias_npc
from . import vigilancia_bugs
from . import misiones_seguimiento
from . import justicia_npc, posesion_estado as PE, control_recinto as CR, control_actor as CA
from . import movimiento_modos as MM, acceso_vehiculo as AV, paseo_recinto as PR, radar_recinto as RR

_AUSENTE = object()
_OBJETO = ("tipo", "nombre", "x", "y", "sonido", "tag", "valor", "arma", "item", "alt", "_tr_arrojada")
_FUEGO = ("x", "y", "nombre", "t", "fuerza", "t_quema", "d", "rn_jugador", "rn_quema", "vida", "t_propaga", "t_arde", "persistente")
_EXPLOSION = ("t", "x", "y", "z", "radio", "dano", "arma", "tr_alcance", "jugador", "defensa_uso", "autor_id", "cm_autor_npc")
_POSE = ("x", "y", "rumbo", "vel", "alt", "vz", "fase", "volando", "mapa", "vel_obj", "profundidad", "dir")


def local(p):
    return N.local(p)


def permitido(p, l):
    s = getattr(p, "_combate_interior", None)
    if getattr(s, "a_bordo", False) and s.l is l:
        return local(p) and not p.transicion and s.control_valido()
    return (local(p) and not p.transicion and es_edificio(l)
            and (espiritu.en_espiritu(p) or not movilidad_personal.activo(p))
            and (p.j.veh is None or not p.j.veh.muerto and p.j.veh.salud > 0 and ER.admite(p, l)))


def motivo_puerta(p, l):
    """Horarios y precintos nativos que se comprueban dentro de sus propios menús."""
    from .encuentros import dia_semana
    if iglesias.es_suyo(p, l):
        ig, cg = iglesias.templo(l), iglesias.congregacion(l)
        if ig is not None and not p.igl_abierta(ig):
            return iglesias.AJ.frase("frases_cerrada", iglesia=l.nombre, abre=hora_dicha(ig["abre"] * 60))
        if cg is not None and int(p.igl()["cerradas"].get(cg["id"], 0)) > p.dia:
            return tr("{nombre}. Está precintado.").format(nombre=l.nombre)
    if biblioteca.es_biblioteca(p, l) and not p.bib_abierta():
        return biblioteca.AJ.frase("frases_cerrada", abre=f"{biblioteca.AJ.entero('abre')}:00", cierra=f"{biblioteca.AJ.entero('cierra')}:00")
    if universidad.es_universidad(p, l):
        fiesta = dia_semana(p) == universidad.AJ.entero("fiesta_dia") and p.reloj >= universidad.AJ("fiesta_hora") * 60
        if not p.uni_abierta() and not fiesta:
            return universidad.AJ.frase("frases_cerrada", abre=f"{universidad.AJ.entero('abre')}:00")
    if museos.es_museo(p, l):
        m = museos.museo(l)
        if not p.mus_abierto(m) and not (not PE.activa(p) and p.mus_puesto() >= 0 and p.mus_de_noche()):
            if m["descanso"] and museos.DIAS[dia_semana(p)] == m["descanso"]:
                return museos.AJ.frase("frases_descanso", dia=tr(m["descanso"]), museo=m["nombre"])
            return museos.AJ.frase("frases_cerrado", museo=m["nombre"], abre=hora_dicha(m["abre"] * 60))
    return ""


def entrada_cercana(p):
    """Elección expresa, junto a una puerta real; nunca teletransporta ni inicia misiones."""
    if not espiritu.en_espiritu(p) and movilidad_personal.requiere_aterrizar(p):
        return False
    if not local(p) or p.transicion or getattr(p, "_combate_interior", None) is not None:
        return False
    if p not in p.app.pila or getattr(p.app, "partida", p) is not p:
        return False
    if any(not isinstance(s, Menu) for s in p.app.pila[p.app.pila.index(p) + 1:]):
        p.decir(tr("Vuelve a la calle antes de entrar en otro edificio."), True)
        return False
    radio = 26 if p.mundo.tipo == "mar" else 16 if p.j.veh else 7
    x, y = p.pos()
    cerca = [l for l in p.mundo.lugares.values() if es_edificio(l) and math.hypot(l.x - x, l.y - y) <= radio]
    puerta = AV.puerta_gps(p)
    if puerta is not None and es_edificio(puerta):
        cerca = [puerta]
    if not cerca:
        p.decir(tr("No estás junto a la puerta de un edificio. Acércate y vuelve a elegir esta opción."), True)
        return False
    l = min(cerca, key=lambda l: math.hypot(l.x - x, l.y - y))
    if not permitido(p, l):
        p.decir(tr("Para entrar con un vehículo, activa el truco de edificios desde el vehículo; si no, baja primero."), True)
        return False
    while p.app.pila and p.app.pila[-1] is not p:
        p.app.cerrar(p.app.pila[-1])
    from . import menus_juego
    menus_juego.lugar(p, l, ampliar_sin_menu=True)
    return bool(p.app.pila and p.app.pila[-1] is not p)


def opciones_movil(p):
    if not local(p):
        return []
    return [Opcion(tr("Entrar en un edificio cercano"), lambda: entrada_cercana(p),
        ayuda=tr("Junto a una puerta, abre su menú y la opción de caminar y combatir dentro, aunque su actividad esté desactivada. Respeta los horarios, precintos y demás requisitos de entrada. No inicia misiones. Con un vehículo necesitas el truco de edificios desde el vehículo."))]


def _cache(p):
    if not isinstance(getattr(p, "_combates_interiores", None), dict):
        p._combates_interiores = {}
    return p._combates_interiores


def _clave(l):
    return str(l.mapa) + "::interior::" + str(l.id)


def _plano(d, campos):
    return {k: copy.deepcopy(d[k]) for k in campos if k in d
            and (d[k] is None or isinstance(d[k], (str, bool, int, float)))}


def _objeto(d):
    """Solo la placa necesita conservar un diccionario de procedencia."""
    f = _plano(d, _OBJETO)
    if f.get("tipo") == "placa_policia" and isinstance(d.get("tag"), dict):
        f["tag"] = _plano(d["tag"], ("agente", "g", "culpa"))
    return f


def guardar(p):
    """Solo objetos ya existentes y sus efectos; nunca guarda una segunda persona."""
    if not local(p) or not getattr(p, "_combates_interiores", None):
        return None
    salida = {}
    for clave, estado in _cache(p).items():
        if isinstance(estado, Escena):
            salida[clave] = estado.a_dict()
        elif isinstance(estado, dict):
            salida[clave] = copy.deepcopy(estado)
    return salida


def cargar(p, d):
    p._combates_interiores = {}
    if not local(p) or not isinstance(d, dict):
        return
    permitidas = {_clave(l) for l in p.lugares.values()}
    p._combates_interiores = {k: copy.deepcopy(v) for k, v in d.items()
                             if k in permitidas and isinstance(v, dict)}


def antes_transicion(p):
    s = getattr(p, "_combate_interior", None)
    if s is None:
        return
    s.restaurar()
    s.terminada = True
    p._combate_interior = None
    # Hospital, arresto o viaje no deben devolver al menú antiguo del local.
    while p.app.pila and p.app.pila[-1] is not p:
        p.app.cerrar(p.app.pila[-1])


def abrir(p, l, *, continuacion=None, forzada=False):
    if not espiritu.en_espiritu(p) and movilidad_personal.requiere_aterrizar(p):
        return False
    if not permitido(p, l):
        p.decir(tr("Para combatir dentro, entra a pie o activa el truco de edificios desde el vehículo. Solo en una partida local."), True)
        return False
    if continuacion is None and not epocas.comprobar_destino(p, l, entrada=True):
        return False
    if continuacion is None and (aviso := IU.cierre(p, l)):
        p.decir(aviso, True)
        return False
    if continuacion is None and not forzada and not p.sis.interiores_fisicos.permite_entrada(l):
        return False
    host = PE.actor(p)
    if host is not None and (CR.sin_paso(p, host) or host.dist(l.x, l.y) > 7):
        return False
    if host is not None and not CR.publico(l):
        p.decir(tr("Este cuerpo solo puede entrar en establecimientos públicos sin permisos especiales."), True)
        return False
    motivo = "" if (espiritu.en_espiritu(p) and host is None) or continuacion is not None else motivo_puerta(p, l)
    if host is not None and continuacion is None and not N._abierto(p, l):
        motivo = tr("La puerta está cerrada para este cuerpo.")
    if motivo and not forzada:
        from . import cerraduras
        if cerraduras.puerta(p, l, motivo):
            return True
        p.decir(motivo, True)
        return False
    anterior = getattr(p, "_combate_interior", None)
    if anterior is not None:
        return False
    clave = _clave(l)
    estado = _cache(p).get(clave)
    visita_prision = (l.id == "mf_prision" and host is None
                      and (p.j.veh is None or identidad_prision.regreso(p)))
    if visita_prision:
        from .prision_prologo import Visita
        radio = 16 if p.j.veh is not None else 7
        if (p.jus_preso() or p.mundo.lugares.get(l.id) is not l
                or math.dist(p.pos(), (l.x, l.y)) > radio and AV.puerta_gps(p) is not l):
            p.decir(tr("No estás junto a la puerta de un edificio. Acércate y vuelve a elegir esta opción."), True)
            return False
        # El mismo plano y los mismos expedientes, sin crear otra condena ni reabrir la anterior.
        estado = estado.a_dict() if isinstance(estado, Escena) else estado
        s = Visita(p, l, estado)
    elif l.id == "mf_prision":
        s = Escena(p, l, estado.a_dict() if isinstance(estado, Escena) else estado)
    else:
        s = estado if isinstance(estado, Escena) else Escena(p, l, estado)
    s.terminada = False
    s.control = CR.Control(s)
    s.vehiculo_visita = s.control.vehiculo()
    s._pulso_interior = s._tope_interior = None
    if host is not None:
        if continuacion is not None and CR.valida_guardado(p, host, continuacion, s.mundo) is not l:
            return False
        s.xy = (continuacion["x"], continuacion["y"]) if continuacion else (50., 44.)
        s.rumbo = continuacion["rumbo"] % 360 if continuacion else CA.numero(CA.estado(host).get("rumbo"))
        MM.limpiar(p.app)
    s.acceso_libre = type(s) is Escena and host is None and l.id != "mf_prision" and not forzada
    s.ensayo = ER.Ensayo(s)
    if not visita_prision:
        if s.acceso_libre:
            p.sis.interiores_fisicos.personal.habitar(s)
        s.actualizar_actores()
    p.sis.interiores_fisicos.visitas.cruzar(s)
    _cache(p)[clave] = s
    p._combate_interior = s
    p.app.abrir(s)
    s._alarma_urbana = EE.alarma(s)
    if s._alarma_urbana:
        EE.avisar(s)
    return True


def entrar_poseido(p):
    q = PE.actor(p)
    if CR.sin_paso(p, q) or getattr(p, "_combate_interior", None) is not None:
        return False
    lugares = [l for l in p.mundo.lugares.values() if es_edificio(l) and q.dist(l.x, l.y) <= 7]
    if not lugares:
        p.decir(tr("El cuerpo debe acercarse a una puerta abierta para entrar."), True)
        return False
    l = min(lugares, key=lambda l: q.dist(l.x, l.y))
    p.sis.posesion._cerrar_menus()
    return abrir(p, l)


def con_menu(p, l, menu):
    """Sirve para cualquier menú de edificio, incluidos los de mods sin salas."""
    if not local(p) or not es_edificio(l) or getattr(menu, "_combate_interior_anadido", False):
        return
    menu._combate_interior_anadido = True
    def opciones():
        if p.sis.interiores_fisicos.tiene_plano(l):
            return [Opcion(tr("Paseo libre dentro del edificio"), lambda: abrir(p, l),
                ayuda=tr("L enumera los puntos del sanatorio. Pulsa Intro junto a cada punto y para salir por la puerta.") if l.get("sanatorio")
                else tr("Entra por la puerta real. Camina entre estanterías, prepara un pedido y págalo en el mostrador. L describe los puntos; Intro usa el cercano. El personal y los clientes conservan su identidad. La salida física vuelve a la calle; los delitos conservan sus consecuencias."))]
        return [Opcion(tr("Combatir dentro del edificio"), lambda: abrir(p, l),
            ayuda=tr("Flechas para moverte. Q apunta, J conversa, Espacio ataca a pie y Control desde un vehículo. Los daños son reales.") + " " + ER.ayuda())]
    ampliar_menu(menu, "combate_interior", opciones)


class Recinto:
    def __init__(self, origen, lugar):
        self.origen, self.lugar = origen, lugar
        self.id, self.nombre, self.tipo = _clave(lugar), lugar.nombre, "interior"
        self.ancho = self.alto = 100.0
        self.lugares = self.lugares_todos = {}
        self.peatones = self.trafico = 0
        self.casetes = self.aparcados = []
        self.barrios = [origen.barrio(lugar.x, lugar.y)]
        self.plano = None

    def __getattr__(self, nombre):
        return getattr(self.origen, nombre)

    def superficie(self, x, y):
        if self.plano is not None:
            return "acera" if self.plano.transitable(x, y) else "pared"
        return "acera" if 38 <= x <= 62 and 38 <= y <= 62 else "pared"

    def transitable(self, x, y):
        return self.superficie(x, y) != "pared"

    def punto_libre(self, x, y):
        if self.plano is not None:
            return self.plano.punto_libre(x, y)
        return max(38., min(62., x)), max(38., min(62., y))

    def ruta(self, x0, y0, x1, y1):
        if self.plano is not None:
            return self.plano.ruta(x0, y0, x1, y1)
        return [self.punto_libre(x1, y1)]

    def barrio(self, x, y):
        return self.barrios[0]

    def describir(self, x, y):
        return self.plano.describir(x, y) if self.plano is not None else self.nombre

    def cruce(self, x, y, margen=0):
        return None

    def sobre_vias(self, x, y):
        return False

    def ancla(self, x, y):
        return self.punto_libre(x, y), []


class Escena:
    pausa_mundo = False
    _recinto_control = True

    def __init__(self, p, lugar, guardado=None, *, plano=None):
        self.p, self.app, self.l = p, p.app, lugar
        self.mundo = Recinto(p.mundo, lugar)
        self.posiciones = {}
        self.gente = []
        self.visitantes = []  # Separados del personal, los presos y los guardias.
        self.perseguidores = []  # La banda conserva a los supervivientes, no la plantilla del local.
        self.rodeos_perseguidores = {}
        self.objetos, self.explosiones, self.fuegos = [], [], []
        self.objetivo = self.destino = None
        self._eleccion, self._radar, self._indice = None, [], -1
        self.paseo = PR.Paseo(self)
        self.proyectiles = {}
        self.reflejos = []
        self.xy = (50., 44.)
        self.rumbo = 0.
        self._contexto = None
        self.terminada = False
        self.control = CR.Control(self)
        p.sis.interiores_fisicos.iniciar(self, guardado, fachada=type(self) is Escena and plano is None)
        if plano is not None:
            # No recortar las coordenadas del módulo al rectángulo de una sala genérica.
            self.mundo.plano = plano
        d = guardado if isinstance(guardado, dict) else {}
        for fila in d.get("objetos", []) if isinstance(d.get("objetos", []), list) else []:
            if not isinstance(fila, dict) or fila.get("tipo") not in ("dinero", "municion", "arma", "valor", "placa_policia"):
                continue
            f = _objeto(fila)
            if not all(isinstance(f.get(k), (int, float)) and math.isfinite(f[k]) for k in ("x", "y")):
                continue
            o = Objeto(f["tipo"], str(f.get("nombre", "")), f["x"], f["y"])
            o.__dict__.update(f)
            o.x, o.y = self.mundo.punto_libre(o.x, o.y)
            self.objetos.append(o)
        explosiones = d.get("explosiones", []) if isinstance(d.get("explosiones", []), list) else []
        fuegos = d.get("fuegos", []) if isinstance(d.get("fuegos", []), list) else []
        self.explosiones = [_plano(f, _EXPLOSION) for f in explosiones if isinstance(f, dict)
                            and all(isinstance(f.get(k), (int, float)) and math.isfinite(f[k]) for k in ("t", "x", "y", "radio", "dano"))]
        self.fuegos = [dict(_plano(f, _FUEGO), canal=None) for f in fuegos if isinstance(f, dict)
                       and all(isinstance(f.get(k), (int, float)) and math.isfinite(f[k]) for k in ("x", "y", "t", "fuerza", "t_quema"))]

    def actualizar_actores(self):
        actuales = list(N.actores(self.p))
        # Un cadáver que sigue físicamente en esta escena continúa disponible
        # al salir y entrar. No se reconstruye ninguno al cargar una partida.
        presentes = list(self.p.personas) + [q for v in self.p.vehiculos for q in getattr(v, "pasajeros", ())]
        for q in presentes:
            if (isinstance(q, Persona) and q.muerto and q not in actuales
                    and q.tipo not in ("perro", "perro_policia", "jugador")
                    and all(getattr(q, k, None) is None for k in ("po_id", "pe_id", "id_red"))):
                actuales.append(q)
        self.gente = [q for q in actuales if getattr(q, "necesidades_lugar", None) == self.l.id
                      and getattr(q, "necesidades_mapa", None) == self.l.mapa]
        host = self.control.host
        if host is not None and host not in self.gente:
            self.gente.append(host)
        for i, q in enumerate(self.gente):
            self.posiciones.setdefault(q, (44. + (i % 5) * 3, 50. + ((i // 5) % 4) * 3))
        self.p.sis.interiores_fisicos.posiciones(self)

    def _situar_perseguidores(self, presentes):
        """Un mismo actor no puede combatir aquí y seguir simulándose en la calle."""
        if self.perseguidores == presentes:
            return
        actores = set(presentes)
        for q in self.perseguidores:
            if q.muerto or q not in actores:
                self.rodeos_perseguidores.pop(q, None)
            if q not in actores:
                self.posiciones.pop(q, None)
                if self.objetivo is q:
                    self.objetivo = None
        self.perseguidores = presentes
        if not presentes:
            return
        for q in presentes:
            self.posiciones.setdefault(q, (q.x, q.y))
        self.p.personas[:] = [q for q in self.p.personas if q not in actores]

    def controlador(self):
        return self.control.actor()

    def pose_control(self):
        return self.control.pose()

    def poner_pose_control(self, x, y, rumbo):
        self.control.poner(x, y, rumbo)

    def control_valido(self):
        v = getattr(self, "vehiculo_visita", None)
        return (self.control.vigente() and (v is None or
                v is self.control.vehiculo() and not v.muerto and v.salud > 0
                and ER.admite(self.p, self.l)))

    def al_entrar(self):
        self.app.mez.entorno = "interior"
        if self.p.sis.interiores_fisicos.anunciar(self):
            if ER.visita(self):
                self.p.decir(ER.ayuda() + " " + self.ensayo.guia())
            elif self.control.vehiculo() is not None:
                self.p.decir(tr("Desde el vehículo, Escape vuelve al menú del edificio."))
            return
        if espiritu.observador(self.p) and not PE.activa(self.p):
            self.app.decir(tr("Observas el interior de {lugar}. Las flechas permiten viajar; Q selecciona y Escape vuelve afuera.").format(lugar=self.l.nombre), True)
            return
        self.app.decir(tr("Combate en {lugar}. {n} personas presentes. Q apunta; Espacio ataca a pie y Control desde el vehículo. I abre el inventario. Escape vuelve al menú del edificio.").format(lugar=self.l.nombre, n=sum(not q.muerto for q in self.gente + self.visitantes)), True)

    def a_dict(self):
        return {"objetos": [_objeto(o.__dict__) for o in self.objetos if not getattr(o, "recogido", False)],
                "explosiones": [_plano(e, _EXPLOSION) for e in self.explosiones],
                "fuegos": [_plano(f, _FUEGO) for f in self.fuegos],
                **self.p.sis.interiores_fisicos.guardar_posiciones(self)}

    def ejecutar(self, funcion):
        """Los callbacks pendientes no pueden reabrir una escena caducada."""
        if self.terminada or not self.control_valido() or getattr(self.p, "_combate_interior", None) is not self:
            return False
        with self.contexto():
            funcion()
        return True

    @contextmanager
    def contexto(self):
        if self.terminada or not self.control_valido() or getattr(self.p, "_combate_interior", None) is not self:
            raise RuntimeError("El recinto ya no pertenece a este controlador")
        if self._contexto is not None:
            yield
            return
        self.activar()
        try:
            yield
        finally:
            self.restaurar()

    def activar(self):
        if self.terminada or not self.control_valido() or getattr(self.p, "_combate_interior", None) is not self:
            return False
        p, j = self.p, self.p.j
        campos = ("mundo", "personas", "vehiculos", "oy_rumbo", "objetos", "explosiones", "vc_fuegos", "vc_bomberos",
                  "objetivo", "cubierto", "gps", "paseo_auto", "forzando", "reflejos", "_tr_arrojados_objetivos", "_necesidades_mapa_exterior",
                  "_seleccion_explicita", "radar_lista", "radar_idx", "gps_cancelado")
        anterior = {k: getattr(p, k, _AUSENTE) for k in campos}
        presentes = self.gente + [q for q in self.visitantes if q not in self.gente]
        presentes.extend(q for q in self.perseguidores if not getattr(q, "desaparecido", False))
        cuerpos = {q: {k: getattr(q, k, _AUSENTE) for k in ("x", "y", "bloque", "mapa", "_interior_pos_original")}
                   for q in presentes}
        v = self.control.vehiculo()
        self._contexto = (anterior, cuerpos, self.pose_control(), v,
                          {k: getattr(v, k, _AUSENTE) for k in _POSE} if v else {})
        p.mundo, p.personas, p.vehiculos = self.mundo, presentes, [v] if v else []
        p.objetos, p.explosiones, p.vc_fuegos = self.objetos, self.explosiones, self.fuegos
        p.objetivo, p.vc_bomberos, p.cubierto = self.objetivo, None, None
        p.gps, p.paseo_auto, p.forzando, p.gps_cancelado = None, False, None, None
        p._seleccion_explicita, p.radar_lista, p.radar_idx = self._eleccion, self._radar, self._indice
        p._tr_arrojados_objetivos = self.proyectiles
        p.reflejos = self.reflejos
        p._necesidades_mapa_exterior = self.l.mapa
        self.poner_pose_control(*self.xy, self.rumbo)
        if v is not None:
            v.x, v.y, v.rumbo, v.vel, v.alt, v.vz, v.fase, v.volando = *self.xy, self.rumbo, 0., 0., 0., "tierra", False
            v.vel_obj, v.profundidad = 0., 0.
            p.oy_rumbo = 0. if MM.cardinal(p) else self.rumbo
        for q, antes in cuerpos.items():
            q._interior_pos_original = (antes["x"], antes["y"])
            q.x, q.y = self.xy if q is self.control.host else self.posiciones[q]
            q.bloque, q.mapa = None, self.mundo.id
        ciclo_vida.soltar_pendientes(p, self.l)
        return True

    def guardado(self, funcion):
        """Una llamada nativa a guardar durante un golpe conserva la escena exterior."""
        if self.terminada or not self.control_valido() or getattr(self.p, "_combate_interior", None) is not self:
            return None
        dentro = self._contexto is not None
        if dentro:
            self.restaurar()
        try:
            return funcion()
        finally:
            if dentro and not self.terminada:
                self.activar()

    def restaurar(self):
        if self._contexto is None:
            return
        placa = RR.placa(getattr(self.p, "_seleccion_explicita", None))
        if placa is not None:
            RR.comprobar_placa(self, placa)
        anterior, cuerpos, pose, v, vp = self._contexto
        self._contexto = None
        p, j = self.p, self.p.j
        self.xy, self.rumbo = self.pose_control()[:2], v.rumbo if v else self.pose_control()[2]
        self.objetos, self.explosiones, self.fuegos = p.objetos, p.explosiones, p.vc_fuegos
        self.objetivo, self.proyectiles = p.objetivo, p._tr_arrojados_objetivos
        self.reflejos = p.reflejos
        self._eleccion = getattr(p, "_seleccion_explicita", None)
        self._radar, self._indice = p.radar_lista, p.radar_idx
        for q, campos in cuerpos.items():
            self.posiciones[q] = q.x, q.y
            for k, valor in campos.items():
                if valor is _AUSENTE:
                    q.__dict__.pop(k, None)
                else:
                    setattr(q, k, valor)
        for k, valor in anterior.items():
            if valor is _AUSENTE:
                p.__dict__.pop(k, None)
            else:
                setattr(p, k, valor)
        if self.control.host is None:
            self.poner_pose_control(*pose)
        if v is not None:
            for k, valor in vp.items():
                if valor is _AUSENTE:
                    v.__dict__.pop(k, None)
                else:
                    setattr(v, k, valor)
        self.app.mez.situar_oyente(*self.xy, self.rumbo)
        self.app.mez.mapa_acustico = self.mundo

    def cerrado(self):
        from .incendios_persistentes import stop_audio
        self.paseo.detener()
        if self.plano is not None:
            self.destino = None
        stop_audio(self.p)
        self.restaurar()
        self._eleccion, self._radar, self._indice = None, [], -1
        self.p.sis.interiores_fisicos.cerrado(self)
        # La escena puede reutilizarse. Los caídos no viajan con la siguiente oleada.
        self._situar_perseguidores([])
        self.terminada = True
        if self.control.host is not None:
            self.p.j.posesion.datos.pop("interior", None)
            MM.limpiar(self.app)
        if getattr(self.p, "_combate_interior", None) is self:
            self.p._combate_interior = None
        self.app.mez.situar_oyente(*self.p.pos(), self.p.frente())
        self.app.mez.mapa_acustico = self.p.mundo
        for f in self.fuegos:
            if f.get("canal"):
                f["canal"].parar()
                f["canal"] = None

    def guia(self):
        if self.plano is not None:
            self.p.sis.interiores_fisicos._puntos(self)
        else:
            self.p.decir(tr("Primero elige algo con el radar, pulsando Tabulador."), True)

    def paso_permitido(self, y):
        return True

    def objetivo_radar(self):
        return RR.objetivo(self)

    def elegir_punto(self, z):
        """Una elección en la guía tiene prioridad sobre el cursor del radar."""
        self.cancelar_destino()
        self.destino = z
        self._radar, self._indice = [], -1
        if self._eleccion:
            self._eleccion = self.objetivo = None

    def cancelar_destino(self):
        self.paseo.baliza = None
        self.paseo.detener()
        self.destino = None

    def llegar(self, salto=False):
        PR.llegada(self, self.destino)
        self.cancelar_destino()

    def atajo_objetivo(self, ev):
        if self.objetivo is None:
            return self.guia()
        with self.contexto():
            q = self.objetivo
            if (q not in self.p.personas or CA.inmovil(self.p, q) or getattr(q, "desaparecido", False)
                    or not self.mundo.transitable(q.x, q.y)):
                return self.p.decir(tr("No tienes un objetivo real disponible fijado con la Q."), True)
            self.poner_pose_control(q.x, q.y, self.rumbo)
            if self.p.j.veh is not None:
                self.p.j.veh.x, self.p.j.veh.y = q.x, q.y
            self.cancelar_destino()
            self.p.trucos_usar()
            self.p.son("teletransporte", cat="interfaz")
            self.p.decir(tr("Apareces en {nombre}.").format(nombre=q.nombre), True)

    def tecla(self, ev):
        p, k = self.p, ev.key
        if self.terminada or not self.control_valido() or not permitido(p, self.l):
            if getattr(p, "_combate_interior", None) is self:
                antes_transicion(p)
            return
        if k in (pygame.K_ESCAPE, pygame.K_F1) and EE.alarma(self):
            if k == pygame.K_ESCAPE:
                p.sis.interiores_fisicos._salir(self)
            else:
                EE.avisar(self)
            return
        if k in (pygame.K_ESCAPE, pygame.K_f) and ER.tecla(self, ev):
            return
        if k == pygame.K_F6:
            return RR.categoria(self, -1 if getattr(ev, "mod", 0) & pygame.KMOD_SHIFT else 1)
        if k == pygame.K_TAB:
            with self.contexto():
                return RR.recorrer(self, -1 if getattr(ev, "mod", 0) & pygame.KMOD_SHIFT else 1)
        if PR.tecla(self, ev):
            return
        if self.control.vehiculo() is not None:
            if k == pygame.K_ESCAPE:
                self.app.cerrar(self)
                return
            if k in MM.FLECHAS:
                if getattr(ev, "nueva_pulsacion", True):
                    AV.mover(self, .05, k)
                return
            if k == pygame.K_F1 and self.plano is not None:
                if ER.visita(self):
                    p.decir(ER.ayuda() + " " + self.ensayo.guia(), True)
                else:
                    AV.ayuda(self)
                self.app.decir(RR.ayuda() + " " + PR.ayuda())
                return
            if k in (pygame.K_a, pygame.K_d, pygame.K_x, pygame.K_s):
                return  # La visita nunca pone en marcha el motor ni cambia el modo de vuelo.
        if k in (pygame.K_RETURN, pygame.K_KP_ENTER) and PR.recoger_placa(self):
            return
        if p.sis.interiores_fisicos.tecla(self, ev):
            if k == pygame.K_F1:
                self.app.decir(RR.ayuda() + (" " + PR.ayuda() if PR.vigente(self) else ""))
            return
        if k == pygame.K_ESCAPE:
            self.app.cerrar(self)
            return
        if k == pygame.K_F1:
            self.app.decir(tr("Las flechas mueven a pie dentro de las paredes. Q fija un objetivo; Mayúsculas Q abre las categorías con su truco local activo y, si no, incluye civiles. Espacio ataca a pie y Control desde el vehículo. I abre todas tus pertenencias; M abre el móvil y los micrófonos de esta escena; J permite conversar con las personas presentes; E conserva las reglas normales del atraco. Intro recoge un objeto cercano. El tiempo del mundo afecta a los NPC; tus armas mantienen su tiempo. Escape vuelve al edificio. La calle y sus proyectiles esperan fuera."), True)
            self.app.decir(RR.ayuda() + (" " + PR.ayuda() if PR.vigente(self) else ""))
            self.app.decir(tr("Punto y coma o eñe para proponer o aceptar cosquillas a pie."))
            self.app.decir(tr("Apóstrofo para proponer una palmada de broma a pie."))
            self.app.decir(tr("H ríe y P grita a pie. Mayúsculas H conserva la rendición. En un vehículo, usa las acciones de voz de Mis vehículos."))
            return
        permitidas = {pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_LSHIFT,
                      pygame.K_RSHIFT, pygame.K_SPACE, pygame.K_LCTRL, pygame.K_RCTRL, pygame.K_q,
                      pygame.K_e, pygame.K_i, pygame.K_j, pygame.K_m, pygame.K_r, pygame.K_v, pygame.K_t, pygame.K_c,
                      pygame.K_o, pygame.K_x, pygame.K_z, pygame.K_h, pygame.K_p, pygame.K_BACKSPACE,
                      pygame.K_COMMA, pygame.K_SEMICOLON, pygame.K_QUOTE, ord("ñ"), pygame.K_HOME, pygame.K_F3, pygame.K_F7, pygame.K_F8,
                      pygame.K_PAGEUP, pygame.K_PAGEDOWN, pygame.K_PERIOD,
                      pygame.K_w, pygame.K_a, pygame.K_s, pygame.K_d, pygame.K_RETURN, pygame.K_KP_ENTER}
        if pygame.K_0 <= k <= pygame.K_9:
            permitidas.add(k)  # enfundar, volver a sacar y elegir un arma, igual que en la calle
        if k == pygame.K_BACKQUOTE and ev.mod & pygame.KMOD_SHIFT and p.j.veh is None:
            permitidas.add(k)  # solo la conversión del objetivo de esta sala
        if k not in permitidas:
            return
        with self.contexto():
            if k == pygame.K_j and not ev.mod & pygame.KMOD_SHIFT and not p.j.veh:
                elegido, q = self.objetivo_radar()
                if elegido and q is None:
                    return p.decir(tr("Para hablar, elige una persona con Tabulador."), True)
                if elegido and p.persona_para_hablar() is not q:
                    return p.decir(tr("Acércate a la persona elegida para hablar."), True)
            if k in (pygame.K_RETURN, pygame.K_KP_ENTER) and PE.activa(p):
                p.sis.posesion.tecla(ev)
            elif k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                cerca = [o for o in p.objetos if o.dist(*p.pos()) < 3]
                if cerca:
                    p.recoger(min(cerca, key=lambda o: o.dist(*p.pos())))
                else:
                    p.decir(tr("No hay objetos a tu alcance."), True)
            elif k == pygame.K_SPACE and p.j.veh is not None:
                return  # no vender ni abandonar el vehículo aparcado fuera
            else:
                eleccion = getattr(p, "_seleccion_explicita", None)
                p.tecla(ev)
                nueva = getattr(p, "_seleccion_explicita", None)
                if k == pygame.K_q and nueva is not eleccion and (nueva or self.paseo.activo or self.paseo.baliza):
                    self.cancelar_destino()

    def actualizar(self, dt):
        p = self.p
        p.sis.posesion.vigilar()
        if self.terminada or not self.control_valido() or not permitido(p, self.l):
            if getattr(p, "_combate_interior", None) is self:
                antes_transicion(p)
            return
        if not p.sis.interiores_fisicos.antes(self):
            return
        vivos = p.sis.guerra_mundial.perseguidores(self)
        self._situar_perseguidores(vivos + [q for q in self.perseguidores if q.muerto])
        hacia = self.paseo.siguiente() if self.paseo.activo else None
        if self.control.vehiculo() is not None:
            AV.mover(self, max(0., min(float(dt), .05)), hacia=hacia)
        if ER.visita(self) and self.ensayo.puntos:
            self.ensayo.paso(max(0., min(float(dt), .05)))
        tripulantes = set(getattr(p.j.veh, "pasajeros", ())) if p.j.veh else set()
        exteriores = [q for q in N.actores(p) if q not in self.gente and q not in self.visitantes and q not in tripulantes]
        with self.contexto():
            dt = max(0., min(float(dt), .05))
            riesgos_persistentes.antes(p)
            propio = dt
            mundo = p._paso_lento(dt)
            if not p.truco("velocidad_mundo"):
                propio = mundo
            p.t += mundo
            p._t_audio += propio
            for reflejo in list(p.reflejos):
                cuando, sonido, pos, ganancia, maxd, ref, toma = reflejo
                if p._t_audio >= cuando:
                    p.reflejos.remove(reflejo)
                    c = p.mez.sonar(sonido, xy=pos, vol=ganancia, maxd=maxd, ref=ref, tono=.94, toma=toma, reflejo=True)
                    c.velo = .55
            p.mayus_soltada()
            if PE.activa(p):
                p.sis.posesion.mover(mundo)
            elif p.j.veh is None and not getattr(self, "sentado", False):
                if not p.sis.espiritu_acciones.mover(propio):
                    p.caminar(propio, hacia=hacia)
            p.actualizar_combate(mundo if PE.activa(p) else propio)
            p.sis.espiritu_acciones.actualizar(propio)
            if self.terminada or p.transicion:
                return
            if mundo > 0:
                equipo_especial.paso(p, mundo)
                p._tiempo(mundo)
                if self.terminada or p.transicion:
                    return
                denuncias_npc.paso(p, mundo)
                vigilancia_bugs.paso(p, mundo)
                p.actualizar_personas(mundo, entorno=False)
                p.sis.interiores_fisicos.paso(self, mundo)
                if ER.visita(self) and self.ensayo.puntos:
                    self.ensayo.exhibicion(mundo)
                if self.terminada or p.transicion:
                    return
                p.actualizar_defensa(mundo)
                realismo_npc.paso(p, mundo)
                p._vc_fuegos_paso(mundo)
                if self.terminada or p.transicion:
                    return
                TM._minas(p, mundo)
                TM._fuego(p, mundo)
            TM._recoger(p)
            if self.objetos and self.l.id == "mf_prision" and not self.terminada:
                from . import placas_recuperadas
                placas_recuperadas.recoger_en_modulo(p, self)
            p.sis.posesion.vigilar()
            if self.terminada:
                return
            p.mez.situar_oyente(*p.pos(), p.frente())
            self.paseo.sonar(dt)
        if hacia is not None:
            self.paseo.comprobar(dt)
        if mundo > 0 and not self.terminada:
            misiones_seguimiento.desde_interior(p, mundo)
            N.avanzar_fisiologia(p, mundo * p.ritmo_reloj(), exteriores)
            justicia_npc.avanzar(p, mundo * p.ritmo_reloj(), actores=exteriores)
            realismo_npc.paso(p, mundo, personas=exteriores)
            p.sis.rutinas_vehiculos.exterior(mundo)
            p.sis.socorro.exterior(mundo)
            p.sis.interiores_fisicos.despues(self, mundo)
            if not self.terminada and not getattr(self, "a_bordo", False):
                EE.paso(p, mundo, VC.AJ("restos_radio"), escena=self)
        if getattr(p.j, "ciclo_vida", {}).get("muerte_pendiente"):
            antes_transicion(p)
            ciclo_vida.procesar_muerte(p)
