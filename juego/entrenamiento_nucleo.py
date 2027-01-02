"""Asaltos del núcleo. Solo el marcador es ficticio. El ruido y los daños al entorno cuentan."""
from collections import Counter
from contextlib import nullcontext
from dataclasses import dataclass, field
import math
import random

from . import ciclo_vida as C, conservacion_urbana as CU, estres_personas as EP, justicia_npc as J
from . import pacto_recompensa, bromas_contactos, necesidades_npc as N, nucleo_estado as NE, pacifismo, risa_personaje, telepatia_nucleo
from . import charla, equipo_especial, espiritu_estado, posesion_estado, reto_distancia, trucos_armas
from . import cita_nucleo, contactos_vivos, encuentros, invitaciones_nucleo
from .i18n import tr
from .menus import Menu, Opcion


@dataclass
class Asalto:
    """Cada pareja comparte un marcador transitorio, nunca una ficha de daño o una baja."""
    pareja: tuple
    mundo: object
    cuerpos: tuple
    transcurrido: float = 0.
    puntos: list = field(default_factory=lambda: [100, 100])
    avisos: dict = field(default_factory=dict)


def _participa(p, q):
    if (not J._actual(p, q) or any(getattr(q, k, False) for k in
            ("inconsciente", "dormido", "ko", "t_gas", "rehen", "reducido", "desaparecido"))):
        return False
    if q is p.j:
        return C.adulto(p)
    if not N.humano(q) or not NE.miembro(p, q) or q.hostil or NE.espiritual(p, q):
        return False
    edad = (getattr(q, "ficha", None) or {}).get("edad", 18)
    return isinstance(edad, (float, int)) and edad >= 18 and C.adulto(p, q.ciclo_vida)


def _permitido(p):
    return (NE.local(p) and p.cfg["entrenamiento_nucleo"] and not p.transicion and not pacifismo.activo(p))


def acepta(q):
    """La decisión de entrenar es independiente de las preferencias sentimentales."""
    f = q if isinstance(q, dict) else getattr(q, "ficha", None) or {}
    valor = f.get("confianza", 0)
    return (not f.get("ofendido") and f.get("acepta_entrenar", True) is True
            and isinstance(valor, (int, float)) and valor >= 0)


def _cerca(p, q):
    return (_permitido(p) and q is not p.j and _participa(p, p.j) and not p.j.veh
            and not espiritu_estado.en_espiritu(p) and not posesion_estado.activa(p)
            and N.humano(q) and q.activo and not q.hostil and q.estado not in ("huye", "ataca", "detenido")
            and getattr(q, "mapa", None) in (None, p.mundo.id) and q in p.personas and not N.oculto(p, q)
            and not any(getattr(q, k, False) for k in ("inconsciente", "dormido", "ko", "t_gas", "rehen",
                    "reducido", "desaparecido", "de_mision", "mision", "veh", "crisis_cotidiana"))
            and not equipo_especial.incapacitado(p, q) and not equipo_especial.incapacitado(p, p.j)
            and math.dist(trucos_armas.posicion(p, q), trucos_armas.posicion(p, p.j)) <= 3.5
            and J.linea_visible(p, p.j, q))


def _salud(p, q):
    # Puede inicializar el cuerpo. Se consulta solo después de comprobar la edad.
    return p.sis.salud_social.puede_combatir(q) and p.sis.salud_social.puede_combatir()


def puede_iniciar(p, q):
    """Comprueba el encuentro físico de dos miembros, también al terminar un trayecto."""
    return (_cerca(p, q) and _participa(p, q) and acepta(q) and _salud(p, q)
            and NE.identidad(p, p.j) != NE.identidad(p, q))


def iniciar(p, q):
    return puede_iniciar(p, q) and golpe(p, p.j, q, 25, "punos")


def _mismo(p, r, a, b):
    return (r and r.mundo is p.mundo
            and ((a is r.pareja[0] and b is r.pareja[1]) or (b is r.pareja[0] and a is r.pareja[1]))
            and tuple(NE.identidad(p, q) for q in r.pareja) == r.cuerpos)


def _nombre(p, q):
    return tr("Tú") if q is p.j else q.nombre


def _pos(p, q):
    return p.pos() if q is p.j else (q.x, q.y)


def _impacto(p, victima, fuerte):
    # Una sola instalación cercana. No crear una explosión que pueda herir a los participantes.
    if not CU.activo(p) or not CU.opcion(p, "danos_urbanos") or CU.protegida(p):
        return False
    if p.mundo.tipo == "interior":
        l = getattr(p.mundo, "lugar", None)
        if l is None or getattr(getattr(p, "_combate_interior", None), "a_bordo", False):
            return False
        sitio = CU.edif(l.id)
    else:
        sitio = CU.objetivo(p, *_pos(p, victima))
    return bool(sitio and CU.desgaste(p, sitio, CU.regla(p, "dano_explosion", 35) if fuerte else 2, "persona"))


def _entorno(p, r, autor, victima, arma):
    tipo = arma.get("tipo")
    fuerte = tipo == "explosivo"
    es_tiro = tipo == "fuego"
    silenciada = (es_tiro and autor is p.j and
                  (p.j.armas.get(arma["id"], {}).get("silenciador") or p.sis.heridas.silenciosa(arma)))
    if arma.get("sonido"):
        p.son(arma["sonido"], xy=_pos(p, autor), vol=.25 if silenciada else .65)
    if not (fuerte or es_tiro):
        return ""
    danos = (fuerte or random.random() < .15) and _impacto(p, victima, fuerte)
    aviso = tr(" Ha habido daños materiales.") if danos else ""
    ruido = not silenciada and (fuerte or arma.get("ruido", 1) > 0)
    if not (ruido or danos):
        return aviso
    indice = r.pareja.index(autor)
    clave = (indice, bool(danos))
    if r.avisos.get(clave, -1) > p._t_audio:
        return aviso
    x, y = _pos(p, autor)
    civiles = [q for q in p.personas if q.tipo in ("civil", "policia") and q not in r.pareja
               and not NE.interlocutor(p, q) and J._ve(p, q, autor)]
    visto = (civiles or any(p.es_patrulla(v) and J._ve(p, v, autor) for v in p.vehiculos)
             or autor is p.j and p.vg_te_ve(x, y))
    if visto:
        r.avisos[clave] = p._t_audio + 4
        texto = tr("daños materiales durante un entrenamiento") if danos else tr("disparos en la vía pública")
        puntos = 1.5 if danos else .4
        if autor is p.j:
            p.sis.nucleo.aviso_ensayo = True
            try:
                p.delito(puntos, texto)
            finally:
                p.sis.nucleo.aviso_ensayo = False
        elif (not p.cfg["sin_policia"] and (any(q.tipo == "policia" for q in civiles)
                                           or any(p.es_patrulla(v) and J._ve(p, v, autor) for v in p.vehiculos)
                                           or p.cfg["testigos"] != "no")):
            J.infraccion(p, autor, puntos, texto, f"entreno:{p.dia}:{p.reloj}:{p._t_audio}")
    if ruido:
        if autor is p.j:
            p.sis.alarma_golpes.ruido()
        for q in civiles:
            if q.tipo == "civil" and q.estado in ("pasea", "quieto") and not getattr(q, "acecha", False):
                p.asustar(q, 10)
    return aviso


def _merienda(p, r):
    for q in r.pareja:
        if q is p.j:
            if not risa_personaje.efecto(p, lambda: p.son("risa", vol=.65), escena=getattr(p, "_combate_interior", None)):
                EP.aliviar_actividad(p, EP.preparar_alivio(p))
            p.cambiar_animo(8)
            p.ha_comido(30.)
        else:
            p.son("risa", xy=(q.x, q.y), tono=q.tono, vol=.5)
            EP.aliviar_actividad(p, EP.preparar_alivio(p, q))
            estado = EP.estado(p, q)
            estado["animo"] = min(100, estado.get("animo", 50) + 8)
            if p.vida_realista():
                q.hambre = max(0., getattr(q, "hambre", 0.) - 30.)
                q.sed = max(0., getattr(q, "sed", 0.) - 12.)


def _broma(arma):
    if "cohete" in arma:
        return tr("«¡Te voy a meter un cohete por el culo!» ")
    if "pistola" in arma:
        return tr("«¡Prueba mi pistola!» ")
    return ""


def golpe(p, autor, victima, dano=1, arma=None):
    """El atacante puntúa al actuar. La respuesta depende del reloj del mundo."""
    if (autor is victima or not _permitido(p) or not _participa(p, autor) or not _participa(p, victima)
            or NE.identidad(p, autor) == NE.identidad(p, victima) or not math.isfinite(dano) or dano <= 0):
        return False
    nucleo = p.sis.nucleo
    r = getattr(nucleo, "asalto", None)
    if not _mismo(p, r, autor, victima):
        dupla = (autor, victima)
        r = nucleo.asalto = Asalto(dupla, p.mundo, tuple(NE.identidad(p, q) for q in dupla))
    arma = arma or "punos"
    aviso = _entorno(p, r, autor, victima, p.armas_d.get(arma, {}))
    _puntuar(p, r, victima, dano, arma, aviso)
    return True


def paso(p, dt):
    """Reserva al rival para el asalto. El tiempo ya viene escalado, también en interiores."""
    nucleo = getattr(getattr(p, "sis", None), "nucleo", None)
    if getattr(nucleo, "reto", None):
        nucleo.asalto_pares = None
        rival = reto_distancia.paso(p, dt, iniciar)
        if rival is not None:
            return rival
    r = getattr(nucleo, "asalto", None)
    if not r:
        if nucleo is not None and not getattr(nucleo, "reto", None):
            _por_su_cuenta(p, nucleo, dt)
        return None
    nucleo.asalto_pares = None
    if (p.j not in r.pareja or not _mismo(p, r, *r.pareja) or not _permitido(p)
            or not all(_participa(p, q) for q in r.pareja)):
        nucleo.asalto = None
        return None
    rival = r.pareja[1 - r.pareja.index(p.j)]
    _replicas(p, r, rival, dt)
    return rival


def _libre_para_entrenar(p, q):
    # Ni siquiera una ronda breve debe apropiarse del turno de un servicio o una cita.
    m = NE.ficha(p, q)
    if (not contactos_vivos.disponible_nucleo(p, m) or not invitaciones_nucleo._libre(p, q)
            or not _adulto(q) or not acepta(q) or NE.espiritual(p, q) or NE.herida_grave(q)
            or getattr(q, "servicio", False) or getattr(q, "_tr_conflictos_objetivo", None)
            or equipo_especial.incapacitado(p, q) or not p.sis.salud_social.puede_combatir(q)
            or J.denunciado(p, q)):
        return False
    pid = m.get("social")
    if pid and (cita_nucleo._ocupado(p, pid) or encuentros._trabaja(p, p.persona_social(pid), encuentros.ahora(p))):
        return False
    return not any(cita.get("vida_id") == m["cuerpo"] or pid and cita.get("con") == pid
                   for cita in encuentros.quedadas(p))


def _juntos(p, a, b):
    return (math.dist(trucos_armas.posicion(p, a), trucos_armas.posicion(p, b)) <= 3.5
            and J.linea_visible(p, a, b) and J.linea_visible(p, b, a))


def _pareja(p, nucleo):
    # Un candidato por turno, sin recorrer el producto de todos los pares del mapa.
    miembros = {m.get("cuerpo") for m in NE.miembros(p).values() if isinstance(m, dict)}
    miembros.discard(NE.identidad(p, p.j))
    miembros.discard(None)
    cuerpos = Counter(NE.identidad(p, q) for q in N.actores(p))
    cerca = [q for q in p.personas if (k := NE.identidad(p, q)) in miembros and cuerpos[k] == 1
             and q.dist(*p.pos()) <= 15 and _libre_para_entrenar(p, q)]
    if len(cerca) < 2:
        return
    i = getattr(nucleo, "turno_pares", 0) % len(cerca)
    nucleo.turno_pares = i + 1
    a = cerca[i]
    b = min((q for q in cerca if q is not a and _juntos(p, a, q)),
            key=lambda q: q.dist(a.x, a.y), default=None)
    if b is not None:
        return Asalto((a, b), p.mundo, (NE.identidad(p, a), NE.identidad(p, b)))


def _por_su_cuenta(p, nucleo, dt):
    """Un solo marcador aparte. Nunca retenemos a los participantes ni sus mandos."""
    r = getattr(nucleo, "asalto_pares", None)
    if dt <= 0 or not math.isfinite(dt):
        return
    if not r:
        if len(NE.miembros(p)) < 2:
            return
        nucleo.espera_pares = getattr(nucleo, "espera_pares", 8.) - dt
        if nucleo.espera_pares > 0:
            return
        nucleo.espera_pares = 8.
    else:
        r.transcurrido += dt
        if r.transcurrido < .25:
            return
    s = getattr(p, "_combate_interior", None)
    if (not _permitido(p) or not p.app.pila or p.app.pila[-1] is not (s or p)
            or p.j.salud <= 0 or posesion_estado.activa(p) or p.explosiones
            or any(math.dist(p.pos(), (f["x"], f["y"])) <= 20 for f in p.vc_fuegos)
            or any(q.hostil and not q.muerto and q.dist(*p.pos()) <= 20 for q in p.personas)):
        nucleo.asalto_pares = None
        return
    if not r:
        nucleo.asalto_pares = _pareja(p, nucleo)
        return
    if (not _mismo(p, r, *r.pareja) or not _juntos(p, *r.pareja)
            or any(q not in p.personas or q.dist(*p.pos()) > 15 or not _libre_para_entrenar(p, q)
                   for q in r.pareja)):
        nucleo.asalto_pares = None
        return
    while r.transcurrido >= .25:
        r.transcurrido -= .25
        a, b = r.pareja if r.puntos[0] == r.puntos[1] else reversed(r.pareja)
        _entorno(p, r, a, b, p.armas_d["punos"])
        _puntuar(p, r, b, 25, "punos", "", respuesta=True, espontaneo=True)
        if 0 in r.puntos:
            nucleo.asalto_pares = None
            nucleo.espera_pares = 90.
            return


def _replicas(p, r, rival, dt):
    r.transcurrido += max(0., dt)
    # Tres toques en 240 ms. No crear balas, alarmas, víctimas ni gastar munición.
    while r.transcurrido + 1e-9 >= .08 and 0 not in r.puntos:
        r.transcurrido -= .08
        _entorno(p, r, rival, p.j, p.armas_d["punos"])
        _puntuar(p, r, p.j, 35, "punos", "", respuesta=True)


def _puntuar(p, r, victima, dano, arma, aviso, *, respuesta=False, espontaneo=False):
    i = r.pareja.index(victima)
    r.puntos[i] = max(0, r.puntos[i] - min(45, max(15, round(dano))))
    if 0 in r.puntos:
        if getattr(p.sis.nucleo, "asalto", None) is r:
            p.sis.nucleo.asalto = None
        perdedor = r.pareja[r.puntos.index(0)]
        _merienda(p, r)
        if not espontaneo and p.j in r.pareja and pacto_recompensa.aliado(p, perdedor):
            pacto_recompensa.rendir(p, perdedor)
            return
        if espontaneo:
            texto = tr("Puntos de entrenamiento. {a}, {pa}. {b}, {pb}.").format(
                a=r.pareja[0].nombre, pa=r.puntos[0], b=r.pareja[1].nombre, pb=r.puntos[1])
            texto += tr(" Se ríen y comparten comida y bebida.")
            telepatia_nucleo.recordar(p, texto)
            p.decir(texto, prioridad="secundario")
            return
        final = (tr("Te quedan cero puntos. Finges caer. «¿Estás bien? ¡Dime que respiras!» Saltas y gritas: «¡Bu! ¿Te asusté?»")
                 if perdedor is p.j else
                 tr("{nombre} se queda sin puntos y finge caer. «¿Estás bien? ¡Dime que respiras!» Se levanta de un salto. «¡Bu! ¿Te asusté?»")
                 .format(nombre=perdedor.nombre))
        texto = final + (tr(" Entre risas, compartís comida y bebida.") if p.j in r.pareja else tr(" Se ríen y comparten comida y bebida."))
    elif respuesta:
        return  # Los toques ya suenan. No cortar la voz con un recuento cada 80 ms.
    else:
        texto = tr("Puntos de entrenamiento. {a}, {pa}. {b}, {pb}.").format(
            a=_nombre(p, r.pareja[0]), pa=r.puntos[0], b=_nombre(p, r.pareja[1]), pb=r.puntos[1])
    frase = _broma(arma) + texto + aviso
    telepatia_nucleo.recordar(p, frase)
    p.decir(frase, True)


def invitacion(q, opcion):
    """Marca la invitación nativa. Se siguen aplicando sus comprobaciones de interés y consentimiento."""
    opcion.invitacion_nucleo = q
    return opcion


def _adulto(q):
    """No inventes una edad para iniciar una práctica con un desconocido."""
    vida = getattr(q, "ciclo_vida", None) or {}
    f = getattr(q, "ficha", None) or {}
    edades = [n for n in (f.get("edad"), getattr(q, "edad", None)) if n is not None]
    if "edad_dias" in vida:
        if not isinstance(vida["edad_dias"], (float, int)):
            return False
        edades.append(vida["edad_dias"] / C.ANIO)
    return (q.tipo in ("civil", "banda", "policia", "aliado") and bool(edades)
            and all(isinstance(n, (int, float)) and math.isfinite(n) and n >= 18 for n in edades)
            and not any(vida.get(k) for k in ("muerto", "desaparecido", "pendiente")))


def _voluntario(p, q):
    if not N.humano(q) or not acepta(q) or NE.herida_grave(q) or not _cerca(p, q):
        return False
    # Igual que al saludar por primera vez en la calle. Respeta la edad y el cuerpo de cada personaje existente.
    if (q.tipo == "civil" and not q.tag and NE.anonimo(q.nombre) and not getattr(q, "ficha", None)
            and not getattr(q, "ciclo_vida", None)
            and not any(hasattr(q, k) for k in ("edad", "_familia_id", "_vida_social_id", "prision_id"))):
        charla.ficha(q)
    return (_adulto(q) and acepta(q) and not getattr(q, "provocado", False)
            and not getattr(q, "agresor", False)
            and not NE.espiritual(p, q) and not NE.historica(p, q)
            and (not q.tag or NE.miembro(p, q) or getattr(q, "prision_id", None))
            and not any(q in getattr(v, "pasajeros", ()) for v in p.vehiculos)
            and _salud(p, q))


def _ayuda_ronda():
    return tr("Solo participan adultos cercanos que acepten. Espacio o Intro para marcar un toque sin armas. Escape para terminar.")


class RondaAmistosa(Menu):
    """Asaltos por turnos. El mando de la actividad nunca dispara el arma de la calle."""
    reloj_actividad = True

    def __init__(self, p, rivales, escena):
        self.p, self.escena, self.rivales = p, escena, rivales
        self.turno = 0
        self.asalto = self._asalto()
        super().__init__(p.app, self._titulo_asalto, self._filas, intro=_ayuda_ronda())

    def _asalto(self):
        p, q = self.p, self.rivales[self.turno][0]
        return Asalto((p.j, q), p.mundo, (NE.identidad(p, p.j), NE.identidad(p, q)))

    def _titulo_asalto(self):
        return tr("{nombre} acepta. Asalto {i} de {total}.").format(
            nombre=self.asalto.pareja[1].nombre, i=self.turno + 1, total=len(self.rivales))

    def _filas(self):
        if 0 not in self.asalto.puntos:
            return [Opcion(tr("Marcar un toque"), self._tocar, ayuda=_ayuda_ronda())]
        if self.turno + 1 < len(self.rivales):
            return [Opcion(tr("Siguiente rival"), self._siguiente, ayuda=_ayuda_ronda())]
        return []

    def _vigente(self):
        s = self.escena
        return (self.app.pila and self.app.pila[-1] is self and self.app.partida is self.p
                and self.p.j is self.asalto.pareja[0] and _permitido(self.p)
                and NE.identidad(self.p, self.p.j) == self.asalto.cuerpos[0]
                and getattr(self.p, "_combate_interior", None) is s
                and (s is None or not s.terminada and s in self.app.pila and s.control_valido()))

    def _salir(self):
        if self.app.pila and self.app.pila[-1] is self:
            self.app.cerrar(self)
            self.app.decir(tr("Esa persona no está disponible."), True)

    def _siguiente(self):
        if not self._vigente():
            return self._salir()
        if 0 not in self.asalto.puntos:
            return
        with self.escena.contexto() if self.escena else nullcontext():
            for i in range(self.turno + 1, len(self.rivales)):
                q, ident = self.rivales[i]
                if (self.asalto.mundo is self.p.mundo and NE.identidad(self.p, q) == ident
                        and _voluntario(self.p, q)):
                    self.turno, self.i = i, 0
                    self.asalto = self._asalto()
                    self.al_entrar()
                    return
        self._salir()

    def _tocar(self):
        self._jugar(None)

    def actualizar(self, dt):
        self._jugar(dt)

    def _jugar(self, dt):
        p, r = self.p, self.asalto
        if not self._vigente():
            return self._salir()
        if 0 in r.puntos:
            return
        with self.escena.contexto() if self.escena else nullcontext():
            q = r.pareja[1]
            if _mismo(p, r, p.j, q) and _voluntario(p, q):
                if dt is None:
                    _entorno(p, r, p.j, q, p.armas_d["punos"])
                    _puntuar(p, r, q, 25, "punos", "")
                else:
                    _replicas(p, r, q, dt)
                if 0 in r.puntos:
                    self.refrescar(False)
                return
        self._salir()


def _amistosos(p, q, presente, escena):
    if not _adulto(q):
        return []

    def proponer(grupo):
        if not presente():
            return p.decir(tr("Esa persona no está disponible."), True)
        with escena.contexto() if escena else nullcontext():
            if not _voluntario(p, q):
                return p.decir(tr("{nombre} prefiere no entrenar ahora.").format(nombre=q.nombre), True)
            rivales, vistos = [], {NE.identidad(p, p.j)}
            grupo_local = [q]
            if grupo:
                grupo_local.extend(a for a in p.personas if a is not q and N.humano(a))
            for otro in grupo_local:
                if otro is not q and (otro.dist(*p.pos()) > 3.5 or not _voluntario(p, otro)):
                    continue
                cuerpo = C.cuerpo(p, otro)
                if cuerpo["id"] not in vistos and C.adulto(p, cuerpo):
                    vistos.add(cuerpo["id"])
                    rivales.append((otro, cuerpo["id"]))
            if not rivales:
                return p.decir(tr("Esa persona no está disponible."), True)
            p.app.abrir(RondaAmistosa(p, rivales, escena))

    ops = [] if NE.miembro(p, q) else [
        Opcion(tr("Proponer un combate amistoso a {nombre}").format(nombre=q.nombre),
               lambda: proponer(False), ayuda=_ayuda_ronda())]
    ops.append(Opcion(tr("Entrenar por turnos con todos los presentes"), lambda: proponer(True), ayuda=_ayuda_ronda()))
    return ops


def opciones(p, obtener_menu, q, disponible):
    if q is None or not _permitido(p) or not N.humano(q):
        return []
    escena = getattr(p, "_combate_interior", None)
    cuerpo = NE.identidad(p, q)
    ayuda = tr("Cada uno empieza con 100 puntos. El rival golpea sin parar hasta que alguien llegue a cero. Al detener el tiempo solo tú puedes golpear. Las armas hacen ruido y pueden dañar el entorno.")
    reto = tr("Entrenar o gastar una broma con {nombre}").format(nombre=q.nombre)

    def contexto():
        return escena.contexto() if escena else nullcontext()

    def presente():
        return (p.app.pila and p.app.pila[-1] is obtener_menu() and _permitido(p)
                and NE.identidad(p, q) == cuerpo and disponible())

    amistosos = _amistosos(p, q, presente, escena)
    if not NE.miembro(p, q):
        return amistosos

    def cerca(a, b):
        return (a is not b and _participa(p, a) and _participa(p, b)
                and math.dist(_pos(p, a), _pos(p, b)) <= 3.5 and J.linea_visible(p, a, b))

    def terminar(pantalla, accion, otro=None):
        if not p.app.pila or p.app.pila[-1] is not pantalla:
            return
        p.app.cerrar(pantalla)
        if not presente():
            return p.decir(tr("Esa persona no está disponible."), True)
        with contexto():
            if not cerca(p.j, q) or (otro is not None and not cerca(q, otro)):
                return p.decir(tr("Acércate para entrenar."), True)
            if accion == "pelear":
                if not acepta(q):
                    return p.decir(tr("{nombre} prefiere no entrenar ahora.").format(nombre=q.nombre), True)
                golpe(p, p.j, q, 25, "punos")
            elif accion == "cosquillas":
                return p.sis.cosquillas.proponer_en_menu(q)
            elif accion == "palmada":
                return bromas_contactos.palmada(p, q)
            elif accion == "observar":
                # Una exhibición breve, sin crear un enemigo ni reemplazar una ronda del protagonista.
                anterior = getattr(p.sis.nucleo, "asalto", None)
                p.sis.nucleo.asalto = None
                try:
                    for _ in range(4):
                        if not golpe(p, q, otro, 25, "punos") or p.sis.nucleo.asalto is None:
                            break
                        if not golpe(p, otro, q, 25, "punos") or p.sis.nucleo.asalto is None:
                            break
                finally:
                    p.sis.nucleo.asalto = anterior
        if accion == "cita":
            nativa = next((o for o in obtener_menu().opciones if getattr(o, "invitacion_nucleo", None) is q), None)
            if nativa and nativa.accion:
                nativa.accion()

    def abrir(broma=None):
        if not presente():
            return p.decir(tr("Esa persona no está disponible."), True)
        with contexto():
            if not cerca(p.j, q):
                return p.decir(tr("Acércate para entrenar."), True)
            otros = [a for a in p.personas if NE.miembro(p, a) and cerca(q, a)] if broma == "ver" else []
            ronda = getattr(p.sis.nucleo, "asalto", None)
            sigue = _mismo(p, ronda, p.j, q)

        def cambiar(destino):
            if p.app.pila and p.app.pila[-1] is pantalla:
                p.app.cerrar(pantalla)
                abrir(destino)

        titulo = reto
        filas = [Opcion(tr("Otro asalto") if sigue else tr("Empezar un combate amistoso"),
                        lambda: terminar(pantalla, "pelear"), ayuda=ayuda)]
        if broma == "ver":
            titulo = tr("Elige a otro miembro del núcleo para el combate")
            filas = [Opcion(a.nombre, lambda a=a: terminar(pantalla, "observar", a), ayuda=ayuda) for a in otros]
            if not filas:
                filas.append(Opcion(tr("No hay otro miembro cerca.")))
        elif broma:
            titulo = (tr("«¡Dame tu dinero o te vuelo la cabeza!» «¡Si no te gano antes! Lo mío es mío y lo tuyo también.»")
                      if broma == "amenaza" else tr("«¡Ríndete!» «¡Solo me rindo si invitas a comer!»"))
            cita = any(getattr(o, "invitacion_nucleo", None) is q for o in obtener_menu().opciones)
            if broma == "lios":
                titulo = tr("¿Líos? ¡Te voy a dar más de los que puedes manejar!")
                titulo += " " + (tr("«Me gustas. ¿Quieres que estemos a solas?»") if cita
                                 else tr("«¡Pues a jugar entre amigos!»"))
                with contexto():
                    if p.sis.cosquillas.para_broma(q, solo_propuesta=True):
                        filas.append(Opcion(tr("Proponer cosquillas"), lambda: terminar(pantalla, "cosquillas"),
                                            ayuda=tr("Una sola vez si acepta. Puede decir que no.")))
                    if p.sis.cosquillas.para_broma(q, palmada=True, solo_propuesta=True):
                        filas.append(Opcion(tr("Proponer una palmada de broma"), lambda: terminar(pantalla, "palmada"),
                                            ayuda=tr("Una sola palmada en el trasero, con permiso.")))
            if cita:
                filas.append(Opcion(tr("Proponer un encuentro privado"), lambda: terminar(pantalla, "cita"),
                                    ayuda=tr("Solo si los dos queréis. La broma no supone un sí.")))
        else:
            filas.extend([Opcion(tr("¿Líos? ¡Te voy a dar más de los que puedes manejar!"), lambda: cambiar("lios"),
                                 ayuda=tr("Proponer un juego, entrenar o, si hay interés mutuo, invitar a una cita.")),
                          Opcion(tr("Amenaza de broma"), lambda: cambiar("amenaza"),
                                 ayuda=tr("Fingís un atraco. Nadie pierde dinero ni lealtad.")),
                          Opcion(tr("Reto de rendición"), lambda: cambiar("rendicion"),
                                 ayuda=tr("Pídele que se rinda de broma. Puede retarte a un combate.")),
                          Opcion(tr("Ver un combate entre dos amigos"), lambda: cambiar("ver"), ayuda=ayuda)])
        pantalla = Menu(p.app, titulo, filas)
        p.app.abrir(pantalla)

    return [Opcion(reto, abrir, ayuda=ayuda), *amistosos]
