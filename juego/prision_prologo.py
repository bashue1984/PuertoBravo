"""Prólogo adulto: juicio amañado y prisión física con los sistemas nativos."""
import copy
import math

import pygame

from . import ciclo_vida as C, combate_interiores as CI, edad_velocidad as EV
from . import justicia as J, menus_justicia as MJ, menus_juego, economato, casas_trabajo
from . import infancia_familia as F, plano_prision, pacifismo
from . import control_actor as A, justicia_npc as JN, necesidades_npc as N
from . import posesion_estado as PE, nucleo_estado as NE
from . import identidad_prision as IP, espiritu_estado, custodia_prision, guardias_prision
from . import seleccion_robo, vehicle_conversion, pactos_penal as pactos, ronda_social
from . import menus_infancia_diario as expediente
from . import espera_prision, paseo_recinto as PR, locutorio
from .entidades import Persona
from .charla import AL_LADO_HABLAR
from .estado_infancia import prision
from . import estres_personas as EP
from . import peculio
from .i18n import tr
from .menus import Menu, Opcion


def datos(p):
    return p.j.infancia.datos


def reglas(p):
    return next((r for r in p.datos.get("prision_prologo", []) if r.get("id") == "condena"), {})


def zonas(p):
    return [r for r in p.datos.get("prision_prologo", []) if r.get("accion")]


def vigente(p):
    return C.local(p) and p.app.partida is p and not C.cuerpo(p).get("muerto")


def juicio(s):
    """El amaño pertenece solo a esta historia; no cambia los juicios ordinarios."""
    p = s.p
    if not vigente(p) or datos(p).get("fase") != "transicion" or C.edad(p) < 18:
        return False
    if any(getattr(m, "_juicio_prologo", False) for m in p.app.pila):
        return True
    datos(p).pop("avance", None)  # un guardado anterior no reanuda años de condena a escondidas
    r = reglas(p)
    def responder():
        if not vigente(p) or datos(p).get("fase") != "transicion" or p.app.pila[-1] is not m:
            return
        p.app.cerrar(m)
        veredicto = Menu(p.app, tr(r.get("veredicto", "")), [
            Opcion(tr("Entrar en prisión y jugar la condena"), lambda: ingresar(s),
                   ayuda=tr("Comienza la condena en el recinto de la prisión. Puedes caminar y usar sus servicios; los años no se adelantan automáticamente."))], escapable=False)
        p.app.abrir(veredicto)
    m = Menu(p.app, tr(r.get("juicio", "")), [
        Opcion(tr("Declararte inocente"), responder,
               ayuda=tr("Alegas tu inocencia ante el tribunal. El juicio del prólogo está amañado y aun así dicta la condena prevista por la historia.")),
        Opcion(tr("Explicar lo que ocurrió"), responder,
               ayuda=tr("Das tu versión de lo ocurrido al tribunal. En este juicio amañado del prólogo, tu explicación no cambia la condena.")),
        Opcion(tr("Guardar silencio"), responder,
               ayuda=tr("Eliges no declarar ante el tribunal. El juicio amañado del prólogo continúa y dicta la misma condena."))], escapable=False)
    m._juicio_prologo = True
    p.app.abrir(m)
    return True


def ingresar(s):
    p = s.p
    if not vigente(p) or datos(p).get("fase") != "transicion" or C.edad(p) < 18:
        return False
    if p.lugares.get(J.PRISION) is None:
        p.decir(tr("No está disponible la prisión de Monteferro. La condena no ha comenzado."), True)
        return False
    if p.datos.get("infancia_amistad"):
        p.sis.amistad_infancia.preparar()
    d = datos(p)
    d.pop("avance", None)
    d.update(fase="prision", prision_desde=p.dia, prision_rapida=False)
    F.actualizar(s)
    p.intro_pendiente = False
    p._prision_ingresando = True
    try:
        MJ._limpiar_pila(p)
        p.jus_ingresar(int(reglas(p).get("dias", 3 * C.ANIO)))
    finally:
        p._prision_ingresando = False
    if d.get("inicio_prision"):
        return bloquear(s)
    return True


def finalizar(s):
    p, d = s.p, s.datos
    if not vigente(p) or not prision(p) or p.jus_preso():
        return False
    bar = p.lugares.get("bar_gaviota")
    if bar is None:
        return False
    F.terminar(s)
    d.update(fase="adulta", historia_iniciada=True, dia_salida=p.dia,
             dias_condena=p.dia - int(d.get("prision_desde", p.dia)), prision_rapida=False)
    d.pop("avance", None)
    s._sincronizar()
    if not p.jus().get("fugado"):
        s._situar(bar, -25)
    if p.datos.get("infancia_amistad"):
        p.sis.amistad_infancia.liberar()
    p.intro_pendiente = not bool(p.jus().get("fugado"))
    p.al_entrar()
    return True


def bloquear(s):
    """Entrar/cargar abre el recinto; sus teclas siguen la ruta adulta normal."""
    p = s.p
    if not prision(p) or not vigente(p):
        return False
    if getattr(p, "_prision_ingresando", False):
        return True
    if p.app.pila and p.app.pila[-1] is p:
        if not p.jus_preso():
            return finalizar(s)
        if p.jus_revisar():
            return True
        abrir(p)
        return True
    return False


def restantes(p):
    dia = p.jus_salida_dia()
    return max(0., (dia - p.dia) * 1440 + J.AJ("salida_hora") * 60 - p.reloj) if dia is not None else 0.


def edad_salida(p):
    dias = max(0, (p.jus_salida_dia() or p.dia) - p.dia)
    return C.edad(p) if p.truco("inmortal") else C.edad(p) + dias * C.velocidad(p) / C.ANIO


def pedir_rapido(p):
    if not prision(p) or not vigente(p) or not p.jus_preso():
        return False
    if p.truco("dia_marmota"):
        p.decir(tr("El día de la marmota mantiene la fecha. Desactívalo para cumplir la condena más deprisa."), True)
        return False
    aviso = tr("Quedan {dias} días de calendario. Con velocidad de envejecimiento {velocidad}, tu edad prevista al salir es {edad}. "
               "Los demás habitantes también envejecerán. Puedes pausar el avance; no concede trabajo ni premios sin hacerlos.").format(
                   dias=round(restantes(p) / 1440, 2), velocidad=C.velocidad(p), edad=round(edad_salida(p), 2))
    def confirmar():
        if vigente(p) and prision(p) and p.jus_preso() and not p.truco("dia_marmota"):
            datos(p)["prision_rapida"] = True
            while p.app.pila and p.app.pila[-1] is not getattr(p, "_combate_interior", None):
                p.app.cerrar(p.app.pila[-1])
            if espera_prision.disponible(p):
                d = datos(p)

                def avanzar():
                    return paso_rapido(p) and d.get("prision_rapida")

                p.app.abrir(espera_prision.Espera(p, avanzar, al_cerrar=lambda: d.update(prision_rapida=False),
                                                  con_comidas=True))
    m = MJ.MenuPrision(p, aviso, [
        Opcion(tr("Seguir jugando sin adelantar el tiempo"), lambda: p.app.cerrar(m)),
        Opcion(tr("Cumplir la condena más deprisa"), confirmar,
               ayuda=tr("Confirma el avance automático del calendario hasta cumplir la condena. Respeta la velocidad de envejecimiento y la inmortalidad elegidas; puedes pausarlo desde el menú de prisión."))])
    p.app.abrir(m)
    return True


def paso_rapido(p):
    """Un tramo acotado por medianoche/salida; el reloj nativo envejece una vez."""
    d = datos(p)
    if not prision(p) or not vigente(p) or not p.jus_preso() or not d.get("prision_rapida"):
        return False
    if p.truco("dia_marmota"):
        d["prision_rapida"] = False
        return False
    falta = restantes(p)
    if falta <= 0:
        d["prision_rapida"] = False
        p.jus_revisar()
        return False
    minutos = min(falta, max(0., 1440 - p.reloj), 1440.)
    alivio = EP.preparar_alivio(p)
    p.ha_comido(100.)
    p.ha_bebido(100.)
    EP.aliviar_actividad(p, alivio)
    p.pasar_horas(minutos / 60., dormir=True)
    F.actualizar(p.sis.infancia)
    if not vigente(p):
        d["prision_rapida"] = False
        C.procesar_muerte(p)
        return False
    if restantes(p) <= 0:
        d["prision_rapida"] = False
        p.jus_revisar()
    return True


def registro(p, ficha):
    return IP.registro(p, ficha)


def opciones_pausa(p, menu):
    """El mismo menú de actividades desde la pausa general y la ficha de la primera condena."""
    app, jugador = p.app, p.j
    ingreso = p.jus_preso() if jugador.justicia else None
    if not ingreso or p._jus_menu is not None or not app.pila:
        return []
    origen = tuple(app.pila)
    sala = getattr(p, "_combate_interior", None) if prision(p) else None
    if prision(p):
        if not isinstance(sala, Escena) or not sala.vigente_en(origen[-1]):
            return []
        # Al pausar desde la ficha de la condena, la ficha queda debajo de Pausa.
        if origen[-1] is not sala and not (isinstance(origen[-1], MJ.MenuPrision) and origen[-2] is sala):
            return []
    elif origen[-1] is not p:
        return []

    def actividades():
        actual = menu()
        if (app.partida is not p or p.j is not jugador or jugador.salud <= 0 or p.transicion
                or p.jus_preso() is not ingreso or tuple(app.pila) != origen + (actual,)):
            return
        if sala is not None:
            if not sala.vigente_en(actual):
                return
            datos(p)["prision_rapida"] = False
            sala.guardar_fuera_de_turno()
            if origen[-1] is not sala:
                app.cerrar(origen[-1])
        app.cerrar(actual)
        if app.partida is not p or p.j is not jugador or p.jus_preso() is not ingreso:
            return
        if sala is None:
            p.jus_actualizar(0.)
        elif sala.vigente_en(sala) and not p.jus_revisar():
            MJ.menu_prision(p, recinto=sala)

    return [Opcion(tr("Menú de prisión"), actividades,
                   ayuda=tr("Abre el patio, el comedor, el taller y las demás actividades de la prisión. Puedes volver a caminar sin perder tu posición."))]


def abrir(p, menu_adulto=None):
    adulto = menu_adulto is not None
    if adulto and (menu_adulto is not p._jus_menu or not p.app.pila or p.app.pila[-1] is not menu_adulto):
        return False
    lugar = p.lugares.get(J.PRISION)
    if (adulto == prision(p) or not p.jus_preso() or not vigente(p) or lugar is None
            or (adulto and (not CI.permitido(p, lugar) or PE.activa(p)))):
        if adulto:
            p.decir(tr("Ahora no puedes recorrer el módulo. Sigues en el menú de prisión."), True)
        return False
    if adulto:
        if p.jus_revisar():
            return True
        p._jus_cerrar_menu()
        if not p.app.pila or p.app.pila[-1] is not p:
            return False
    anterior = getattr(p, "_combate_interior", None)
    if anterior is not None:
        if anterior in p.app.pila:
            return True
        if (isinstance(anterior, Escena) and anterior.p is p and anterior.l is lugar
                and anterior.ingreso is p.jus_preso() and not anterior.terminada and anterior.control_valido()):
            anterior.restaurar()
            if not adulto:
                datos(p)["prision_rapida"] = False
            p.app.abrir(anterior)
            return True
        if not isinstance(anterior, CI.Escena) or anterior.p is not p:
            return False
        anterior.cerrado()
    # Cargar requiere una elección nueva: nunca reanuda la aceleración por sí solo.
    estado = p.jus_preso() if adulto else datos(p)
    if not adulto:
        estado["prision_rapida"] = False
    s = Escena(p, lugar, estado.get("recinto_prision"))
    p._combate_interior = s
    CI._cache(p)[CI._clave(lugar)] = s
    p.app.abrir(s)
    return True


CAMPOS_ACTOR = ("salud", "muerto", "hostil", "estado", "activo", "tono", "t_paso", "t_estado", "t_disparo",
                "ko", "reducido", "t_gas", "prision_ruta", "prision_aislamiento")


class Parte(Menu):
    def tecla(self, ev):
        if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            return self.opciones[0].accion()
        return super().tecla(ev)


class Escena(CI.Escena):
    def __init__(self, p, lugar, guardado=None):
        super().__init__(p, lugar, guardado, plano=plano_prision.Monteferro(zonas(p)))
        self.prologo = prision(p)
        self.plano = None  # el recinto usa el reloj judicial, no la actividad de una tienda
        d = guardado if isinstance(guardado, dict) else {}
        self.destino = self.mundo.plano.por_id.get(str(d.get("destino", "")))
        self._tramo = None
        self._dia_circuito = (p.dia if d.get("dia_circuito") == p.dia
                              and d.get("destino") in ("valla_oeste", "valla_este", "patio") else None)
        xy = d.get("xy", (50., 44.))
        if isinstance(xy, (list, tuple)) and len(xy) == 2:
            try:
                if all(math.isfinite(float(v)) for v in xy):
                    self.xy = self.mundo.punto_libre(*map(float, xy))
            except (ValueError, TypeError):
                pass
        self._zona = None
        self.ingreso = p.jus_preso()
        self.visita = None
        self.ruta = self.mundo.plano.rondas(False)
        self.ruta_guardias = self.mundo.plano.rondas(True)
        self.ronda = d.get("ronda", True)
        self.parte = d.get("parte") if isinstance(d.get("parte"), dict) else None
        self.actualizar_actores(d.get("presos", {}))
        self.guardar_fuera_de_turno()

    def actualizar_actores(self, guardados=None, *, reincorporar=None):
        guardados = guardados if isinstance(guardados, dict) else {}
        if not reincorporar:
            self.gente = []
        presos = self.p.jus_presos_modulo(admitir=not reincorporar and (self.ingreso is not None or IP.regreso(self.p)))
        guardias = [dict(z, genero=z["guardia"]) for z in self.p.datos.get("prision_prologo", ())
                    if z.get("guardia") in ("m", "h") and z.get("nombre") and not z.get("accion")]
        for i, f in enumerate(presos + guardias):
            if reincorporar and (f["id"] != reincorporar or any(q.prision_id == reincorporar for q in self.gente)):
                continue
            r = registro(self.p, f)
            if not IP.disponible(self.p, f["id"]):
                continue
            q = Persona("civil", self.l.x, self.l.y, f["nombre"])
            q.prision_id, q.genero = f["id"], f["genero"]
            q.prision_guardia = i >= len(presos)
            q.prision_ruta, q.prision_aislamiento = i, False
            q.tag, q.estado = "prision_modulo", "quieto"
            q.mapa = self.l.mapa
            q.necesidades_lugar, q.necesidades_mapa = self.l.id, self.l.mapa
            anterior = guardados.get(f["id"], r.get("fisico", {}))
            if not isinstance(anterior, dict):
                anterior = {}
            N.cargar_persona(q, anterior)
            q.ficha = copy.deepcopy(f)
            q.ciclo_vida = r["cuerpo"]
            q.salud = r.get("salud", q.salud)
            q.arma = r.get("arma", q.arma)
            for campo in CAMPOS_ACTOR:
                if campo in anterior:
                    setattr(q, campo, anterior[campo])
            if q.prision_guardia:
                q.ficha.update(copy.deepcopy(r.get("perfil_guardia", {})))
                guardias_prision.equipar(self.p, q, r)
                self.respetar_lealtad(q)
                if q.hostil:
                    q.tipo, q.estado = "enemigo", "ataca"
                    q.provocado = q.activo = True
            if not isinstance(q.prision_ruta, int):
                q.prision_ruta = i
            q.muerto = bool(q.muerto or r.get("muerto") or r["cuerpo"].get("muerto"))
            if q.muerto:
                q.salud = 0
                if not q.ciclo_vida.get("muerto"):
                    C.cerrar_cuerpo(self.p, q.ciclo_vida)
                continue
            self.gente.append(q)
            self.posiciones[q] = (44. + (i % 5) * 3, 52. + ((i // 5) % 3) * 3)
            inicio = (f.get("x", 50.), f.get("y", 50.)) if q.prision_guardia else None
            pos = anterior.get("xy", inicio)
            if isinstance(pos, (list, tuple)) and len(pos) == 2:
                try:
                    if all(math.isfinite(float(v)) for v in pos):
                        self.posiciones[q] = self.mundo.punto_libre(*map(float, pos))
                except (ValueError, TypeError):
                    pass

    def a_dict(self):
        d = super().a_dict()
        presos = {}
        for q in self.gente:
            r = IP.expediente(self.p, q.prision_id)
            if q.prision_guardia and r.get("decision_guardia") == "fuera":
                continue
            fila = N.guardar_persona(q, actualizar_alias=False)
            fila.pop("ciclo_vida", None)  # Solo el registro social envejece.
            fila.pop("ficha", None)
            if r and not q.muerto and q.ciclo_vida.get("id") == r["cuerpo"].get("id"):
                r.update(salud=q.salud, arma=q.arma, fisico=dict(fila))
                if q.prision_guardia:
                    r["perfil_guardia"] = IP.perfil_guardia(q.ficha)
            fila.update({k: getattr(q, k) for k in CAMPOS_ACTOR if hasattr(q, k)})
            fila["xy"] = list(self.posiciones[q])
            presos[q.prision_id] = fila
        d.update(xy=list(self.xy), presos=presos, ronda=self.ronda, parte=copy.deepcopy(self.parte),
                 destino=self.destino.get("id") if self.destino else None, dia_circuito=self._dia_circuito)
        return d

    def restaurar(self):
        super().restaurar()
        for q in self.gente:
            r = registro(self.p, q.ficha)
            q.ciclo_vida = r["cuerpo"]
            if r.get("muerto") or r["cuerpo"].get("muerto"):
                q.muerto, q.salud = True, 0.
            if q.muerto and not r.get("muerto"):
                C.cerrar_cuerpo(self.p, q.ciclo_vida)
            if q.prision_guardia:
                self.respetar_lealtad(q)
            elif NE.miembro(self.p, q):
                q.ficha["banda"] = ""
        self.guardar_fuera_de_turno()

    def vigente_en(self, pantalla):
        p = self.p
        return (not self.terminada and getattr(p, "_combate_interior", None) is self
                and self in self.app.pila and self.app.pila[-1] is pantalla
                and prision(p) == self.prologo and vigente(p) and self.control_valido()
                and p.jus_preso() is self.ingreso
                and (self.ingreso is not None or (self.visita is not None and not p.jus().get("preso")
                     and p.jus().get("visita_monteferro") is self.visita and not espiritu_estado.observador(p)))
                and p.j.salud > 0 and not p.transicion and not PE.activa(p))

    def disponible(self, q):
        # Se comprueba en el plano interior, donde los cuerpos están presentes.
        return (q in self.gente and q in self.p.personas and not A.inmovil(self.p, q)
                and not any(getattr(q, k, False) for k in ("rehen", "dormido", "inconsciente", "desaparecido"))
                and not q.ciclo_vida.get("desaparecido") and not q.ciclo_vida.get("muerto"))

    def respetar_lealtad(self, q):
        """Un parte antiguo no prevalece sobre la decisión de este guardia."""
        if not NE.miembro(self.p, q):
            return
        if self.parte and self.parte.get("guardia") == q.prision_id:
            self.parte = None
        if (q.hostil or q.tipo == "enemigo" or q.estado == "ataca" or q.prision_aislamiento
                or getattr(q, "agresor", False) or getattr(q, "provocado", False)):
            guardias_prision.calmar(q)

    def turno_prision(self, q, dt):
        """Los pasos comparten el reloj, obstáculos y limitaciones de los demás peatones."""
        p = self.p
        if p.mundo is not self.mundo or q not in self.gente:
            return False
        if q.prision_guardia and (q.hostil or q.tipo == "enemigo" or q.estado == "ataca"):
            self.respetar_lealtad(q)
            if q.hostil:
                return guardias_prision.perseguir(self, q, dt)
        if q.hostil or q.estado in ("huye", "sigue"):
            return False
        ruta = self.ruta_guardias if q.prision_guardia else self.ruta
        if not self.ronda or not ruta or not self.disponible(q) or q is self.control.host:
            return True
        ronda_social.paso(self, q, dt)
        z = ruta[q.prision_ruta % len(ruta)]
        if q.dist(z["x"], z["y"]) < 1.:
            q.prision_ruta = (q.prision_ruta + (1 if q.prision_guardia else -1)) % len(ruta)
            if q.prision_guardia and z["accion"] == "cancela":
                p.son("cancela_prision", xy=(q.x, q.y), ref=3, maxd=24, vol=.3)
            return True
        antes = q.x, q.y
        tx, ty = self.mundo.plano.destino(antes, z)
        p._andar_hacia(q, tx, ty, q.vel, dt)
        if antes != (q.x, q.y):
            q.t_paso -= dt
            if q.t_paso <= 0:
                q.t_paso = .55
                p.son("paso_npc", xy=(q.x, q.y), ref=3, maxd=24, vol=.45, tono=q.tono)
        return True

    def testigo_prision(self):
        p = self.p
        if not self.app.pila or not self.vigente_en(self.app.pila[-1]):
            return None
        with self.contexto():
            candidatos = (q for q in self.gente if q.prision_guardia and not q.hostil
                          and self.disponible(q) and not NE.miembro(p, q) and not pactos.amor(p, q.prision_id)
                          and p.sis.salud_social.puede_combatir(q) and JN._ve(p, q, p.j))
            return min(candidatos, key=lambda q: q.dist(*p.pos()), default=None)

    def internos_moviles(self):
        # Se consulta dentro de contexto para no confundir a los visitantes con presos.
        return [q for q in self.gente if not q.prision_guardia and self.disponible(q)
                and IP.disponible(self.p, q.prision_id)
                and not IP.expediente(self.p, q.prision_id).get("fuga_ayudada")]

    def ganar_confianza(self, internos, motivo):
        """Cada persona recuerda la señal, incluso después de guardar o volver de visita."""
        nuevos = []
        for q in internos:
            r = IP.expediente(self.p, q.prision_id)
            if q.hostil or not r or r.get(motivo):
                continue
            r[motivo] = True
            self.p.jus_sumar_confianza(q.prision_id, J.AJ.entero("charla_confianza"))
            nuevos.append(q)
        return nuevos

    def incendio_propio(self):
        p = self.p
        if p.mundo is not self.mundo or self.terminada or not NE.local(p):
            return
        protegidos = [q for q in self.internos_moviles()
                      if NE.protegido_en_prision(p, q) or NE.compartido(p, q, "invencible")]
        nuevos = self.ganar_confianza(protegidos, "confianza_incendio")
        if nuevos:
            p.decir(tr("{nombre} grita: «¡Qué locura! ¡Pero sabemos que nos proteges del fuego!»").format(
                nombre=nuevos[0].nombre), canal="combate")

    def alertar_guardias(self, primero, aislamiento=False, resistencia=False):
        """Avisa a todo el turno, sin levantar a los caídos ni cambiar de controlador."""
        p = self.p
        with self.contexto():
            activos = [q for q in self.gente if q.prision_guardia and self.disponible(q)
                       and not NE.miembro(p, q) and not pactos.amor(p, q.prision_id) and p.sis.salud_social.puede_combatir(q)]
            alarma = not any(q.hostil for q in activos)
            for q in activos:
                q.tipo, q.estado = "enemigo", "ataca"
                q.hostil = q.activo = q.provocado = True
                q.prision_aislamiento = q.prision_aislamiento or aislamiento
                q._tr_conflictos_objetivo = None
            if activos and alarma:
                p.objetivo, p.t_objetivo = primero if primero in activos else activos[0], 0.
                p.son("alarma_fuga", cat="interfaz")
            if resistencia:
                self.ganar_confianza(self.internos_moviles(), "confianza_fuga")
            if self.prologo:
                datos(p)["prision_rapida"] = False
            return bool(activos and alarma)

    def infraccion_prision(self, victima):
        p = self.p
        if (p.mundo is not self.mundo or victima not in self.gente or self.terminada
                or not NE.local(p) or NE.miembro(p, victima)):
            return
        if victima.prision_guardia:
            # Incluso si el primer golpe la deja fuera de combate, el resto del turno responde.
            parte, self.parte = self.parte or {}, None
            if self.alertar_guardias(victima, parte.get("aislamiento", False), resistencia=True):
                if self.ingreso is not None and not parte:
                    p.jus_conducta(-J.AJ("pelea_conducta"))
                    self.ingreso["incidente"] = p.dia
                p.decir(tr("Los guardias van a por ti. Mayúsculas H pone fin al enfrentamiento."), True)
            return
        if (self.ingreso is None or self.parte
                or any(q.prision_guardia and q.hostil and not q.muerto for q in self.gente)):
            return
        guardia = self.testigo_prision()
        if guardia is not None:
            self.anotar_parte(guardia)
            p.jus_conducta(-J.AJ("pelea_conducta"))
            self.ingreso["incidente"] = p.dia

    def anotar_parte(self, guardia, aislamiento=False):
        if NE.miembro(self.p, guardia):
            return
        if self.visita is not None:
            self.alertar_guardias(guardia)
            return
        if not self.parte:
            self.parte = {"guardia": guardia.prision_id, "aislamiento": aislamiento}
            if self.prologo:
                datos(self.p)["prision_rapida"] = False
            self.guardar_fuera_de_turno()

    def guardar_fuera_de_turno(self):
        if self._contexto is None and self.ingreso is not None and self.ingreso is self.p.jus_preso():
            estado = datos(self.p) if self.prologo else self.ingreso
            estado["recinto_prision"] = self.a_dict()

    def mostrar_parte(self, desde_favor=False):
        p, parte = self.p, self.parte
        if not parte or self not in self.app.pila:
            return False
        if desde_favor and self.vigente_en(self.app.pila[-1]):
            # Solo al salir de una conversación. Una transición tiene prioridad.
            encima = self.app.pila[self.app.pila.index(self) + 1:]
            if all(isinstance(m, Menu) for m in encima):
                for m in reversed(encima):
                    if self.app.pila[-1] is m:
                        self.app.cerrar(m)
        if not self.vigente_en(self):
            return False
        q = next((q for q in self.gente if q.prision_guardia and q.prision_id == parte.get("guardia")), None)
        with self.contexto():
            if not self.disponible(q) or NE.miembro(p, q):
                self.parte = None
                return False

        def responder(plantar):
            if not self.vigente_en(m) or self.parte is not parte:
                return
            self.app.cerrar(m)
            if not self.vigente_en(self):
                return
            with self.contexto():
                self.parte = None
                if not self.disponible(q) or NE.miembro(p, q):
                    return
                if plantar:
                    self.alertar_guardias(q, parte.get("aislamiento", False), resistencia=True)
                    p.decir(tr("Los guardias van a por ti. Mayúsculas H pone fin al enfrentamiento."), True)
                else:
                    self.acatar(parte.get("aislamiento"))

        p.son("timbre_carcel", cat="interfaz", vol=.6)
        m = Parte(self.app, tr("{nombre} te ha visto. ¿Qué haces?").format(nombre=q.nombre), [
            Opcion(tr("Acatar la orden"), lambda: responder(False),
                   ayuda=tr("Pones fin al incidente y aceptas la medida disciplinaria. No se vuelve a descontar conducta. También sirve Escape.")),
            Opcion(tr("Plantar cara en el recinto"), lambda: responder(True),
                   ayuda=tr("Te enfrentas a los guardias del módulo. J sirve para hablar. Mayúsculas H pone fin al enfrentamiento."))],
                 escapable=False)
        m.margen_espacio = .5
        self.app.abrir(m)
        return True

    def acatar(self, aislamiento=False):
        p = self.p
        for q in self.gente:
            if not q.prision_guardia or not q.hostil or q.muerto:
                continue
            aislamiento = aislamiento or q.prision_aislamiento
            guardias_prision.calmar(q)
            if p.objetivo is q:
                p.objetivo = None
        if self.ingreso is None:
            p.decir(tr("El incidente ha terminado."), True)
        elif aislamiento:
            dias = J.AJ.entero("aislamiento_dias")
            self.ingreso["aislado"] = p.dia + dias
            p.decir(J.AJ.frase("frases_aislamiento", dias=MJ.dias_txt(dias)), True)
        else:
            p.decir(tr("El incidente ha terminado.") + " " + MJ._estado_preso_txt(p), True)

    def rendirse(self):
        if not any(q.prision_guardia and q.hostil and not q.muerto for q in self.gente):
            return False
        with self.contexto():
            self.acatar()
        return True

    def conversar(self, q):
        p = self.p
        if not self.vigente_en(self):
            return
        with self.contexto():
            if not self.disponible(q):
                p.decir(tr("Esa persona no está disponible."), True)
                return
            if q.prision_guardia:
                if not q.hostil and self.guardado(lambda: pactos.conversar(self, q)):
                    return
                if self.visita is not None and not q.hostil:
                    return self.menu_estado(p)
                if q.hostil:
                    p.decir(tr("{nombre} te ordena que levantes las manos. Pulsa Mayúsculas H para rendirte.").format(nombre=q.nombre), True)
                else:
                    p.decir(q.nombre + ". " + MJ._estado_preso_txt(p) + " " + MJ.condena_txt(p), True)
                return
        self.guardado(lambda: MJ.hablar_preso(p, q.ficha))

    def preso_para_fuga(self, ident, pantalla):
        p = self.p
        if (not self.vigente_en(pantalla) or not NE.local(p)
                or not (p.truco("proteger_presos") or pactos.amor(p, ident))
                or self.parte or IP.expediente(p, ident).get("fuga_ayudada")):
            return None
        return next((q for q in self.gente if q.prision_id == ident and not q.prision_guardia
                     and not q.hostil and not q.muerto and q.salud > 0), None)

    def abrir_principal(self):
        with self.contexto():
            internos = self.internos_moviles()
            self.ganar_confianza(internos, "confianza_fuga")
        aviso = tr("Cruza al sur para llegar a las dos cancelas exteriores. Al norte vuelves al módulo.")
        if internos:
            aviso = tr("{nombre} grita: «¡Ahora la cancela!»").format(nombre=internos[0].nombre) + " " + aviso
        self.p.decir(aviso, True)

    def salir_del_modulo(self, q, actividad):
        # La misma salida en una conversación y al abrir la cancela, sin muerte ni botín.
        p, ident = self.p, q.prision_id
        r = IP.expediente(p, ident)
        if not r or r.get("fuga_ayudada") or q not in self.gente:
            return
        r.update(fuga_ayudada=True, dia_rescate=p.dia)
        if actividad.get("celda") == ident:
            actividad["celda"] = ""
        p.jus_sumar_confianza(ident, J.AJ.entero("favor_confianza"))
        p.jus_contacto_salida(q.ficha)
        self.gente.remove(q)
        self.posiciones.pop(q, None)
        if self.objetivo is q:
            self.objetivo = None

    def fuga_colectiva(self):
        if self.ingreso is None or not self.vigente_en(self) or not self.ingreso.get("puerta_forzada"):
            return 0
        with self.contexto():
            salen = self.internos_moviles()
        for q in salen:
            self.salir_del_modulo(q, self.ingreso)
        return len(salen)

    def ayudar_fuga(self, ident, menu):
        p = self.p
        q = self.preso_para_fuga(ident, menu)
        if q is None:
            return p.decir(tr("Esa persona no está disponible."), True)
        if pacifismo.avisar(p):
            return
        if self.ingreso is not None and not self.ingreso.get("puerta_forzada"):
            return p.decir(tr("Primero fuerza la puerta principal, al norte de las cancelas."), True)
        with self.contexto():
            if not self.disponible(q):
                return p.decir(tr("Esa persona no está disponible."), True)
            guardia = self.testigo_prision()
        if pactos.acordar(p, internos=(ident,)) is None:
            return
        self.salir_del_modulo(q, IP.actividad(p))
        texto = tr("{nombre} ha escapado. Sigues en el módulo.").format(nombre=q.nombre)
        if guardia is not None:
            self.alertar_guardias(guardia)
            texto += " " + tr("{nombre} te ha visto. Los guardias van a por ti. Pulsa Mayúsculas H para rendirte.").format(nombre=guardia.nombre)
        self.guardar_fuera_de_turno()
        self.app.cerrar(menu)
        p.decir(texto, True)

    def lista_modulo(self):
        if not self.vigente_en(self):
            return

        def elegir(q):
            if self.vigente_en(m):
                self.app.cerrar(m)
                self.conversar(q)

        opciones = []
        with self.contexto():
            for q in sorted(self.gente, key=lambda q: q.dist(*self.p.pos())):
                if not self.disponible(q):
                    continue
                if q.prision_guardia:
                    rol = tr("Guardia del módulo")
                    ayuda = (tr("Para hablar elige al guardia y pulsa J. Consulta los servicios del módulo. Para rendirte usa Mayúsculas H.")
                             if self.visita is not None else tr("Pulsa J para hablar con un guardia. Consulta la condena y la conducta. Para rendirte usa Mayúsculas H."))
                else:
                    rol = tr("Persona presa")
                    ayuda = tr("Habla con esta persona y consulta los favores disponibles.")
                texto = self.p.situar(q.x, q.y, tr("{rol}, {nombre}").format(rol=rol, nombre=q.nombre))
                opciones.append(Opcion(texto, lambda q=q: elegir(q), ayuda=ayuda))
        if opciones:
            m = Menu(self.app, tr("Personas del módulo, por distancia"), opciones)
            self.app.abrir(m)
        else:
            self.p.decir(tr("No hay nadie disponible en el módulo."), True)

    def cambiar_ronda(self, menu):
        if self.vigente_en(menu):
            self.ronda = not self.ronda
            self.guardar_fuera_de_turno()
            self.app.cerrar(menu)
            self.p.decir(tr("Rondas del módulo activadas.") if self.ronda else tr("Rondas del módulo desactivadas."), True)

    def al_entrar(self):
        self.app.mez.entorno = "interior"
        vivos = [q for q in self.gente if not q.muerto and not getattr(q, "desaparecido", False)]
        guardias = sum(q.prision_guardia for q in vivos)
        ayuda = tr("En el módulo hay {presos} personas presas y {guardias} de vigilancia. L las enumera por distancia y permite hablar. J habla con una persona. Mayúsculas H pone fin al enfrentamiento con los guardias.").format(
            presos=len(vivos) - guardias, guardias=guardias)
        texto = (tr(reglas(self.p).get("ayuda", "")) if self.prologo else
                 tr("Monteferro. Muévete con las flechas. C anuncia dónde estás. Intro usa la zona. Escape vuelve al menú de prisión."))
        self.app.decir(texto + " " + CI.RR.ayuda() + " " + ayuda + " " + tr("G guía a cada zona. Al norte está el patio. La puerta principal da al recinto de las cancelas, al sur.") + " " + MJ.ayuda_personal(self.p), True)

    def zona(self):
        return min(self.mundo.plano.puntos, key=lambda z: math.dist(self.xy, (z["x"], z["y"])), default=None)

    def situacion(self):
        z = self.zona()
        if z is not None:
            texto = tr("{zona}. Posición {x}, {y}.").format(zona=tr(z["nombre"]), x=round(self.xy[0], 1), y=round(self.xy[1], 1))
            if self.destino:
                texto += " " + self.mundo.plano.indicacion(self.xy, self.destino)
            self.p.decir(texto, True)

    def puede_guiar(self, pantalla):
        if self.ingreso is not None or self.visita is not None:
            return self.vigente_en(pantalla)
        # Las visitas ordinarias solo reciben indicaciones, nunca acceso a gestiones de una condena.
        return (self.p.jus_preso() is None and self.p.sis.interiores_fisicos.vigente(self)
                and self.app.pila[-1] is pantalla and vigente(self.p))

    def guia(self):
        if not self.puede_guiar(self):
            return
        plano = self.mundo.plano

        def elegir(z, vuelta=False):
            if not self.puede_guiar(m):
                return
            self.app.cerrar(m)
            if not self.puede_guiar(self):
                return
            if vuelta and not self._puede_correr():
                return
            self.elegir_punto(z)
            self._dia_circuito = self.p.dia if vuelta else None
            self._tramo = None
            self.guardar_fuera_de_turno()
            self.situacion()

        ops = [Opcion(tr("{nombre}, a {metros} metros").format(nombre=tr(z["nombre"]), metros=round(math.dist(self.xy, (z["x"], z["y"])))),
                      lambda z=z: elegir(z), ayuda=tr("Intro te indica por dónde caminar. En cada giro oirás el tramo siguiente. C repite la indicación.")
                      + " " + PR.ayuda())
               for z in plano.puntos]
        if self.vigente_en(self) and math.dist(self.xy, (50, 60)) <= 3 and "patio" in plano.por_id:
            ops.append(Opcion(tr("Hacer el circuito del patio a pie"), lambda: elegir(plano.por_id["valla_oeste"], True),
                              ayuda=tr("Con el patio abierto, llega a la valla oeste, después a la este y vuelve al centro. Cuenta como el ejercicio diario.")))
        ops.append(Opcion(tr("Dejar de seguir las indicaciones"), lambda: elegir(None), ayuda=tr("Vuelves a caminar sin seguir una ruta.")))
        m = Menu(self.app, tr("Zonas de la prisión"), ops)
        self.app.abrir(m)

    def _puede_correr(self):
        if self.p.jus_aislado() or self.p.jus_abierto("patio") is not None:
            self.p.decir(tr("Solo puedes hacer el circuito cuando tengas permiso para usar el patio y esté abierto."), True)
            return False
        if IP.actividad(self.p)["hoy"].get("ejercicio") == self.p.dia:
            self.p.decir(tr("Hoy ya has hecho ejercicio."), True)
            return False
        return True

    def orientar(self):
        plano, z = self.mundo.plano, self.destino
        if self._dia_circuito is not None and (self.xy[1] < 57 or self._dia_circuito != self.p.dia):
            self._dia_circuito = self.destino = None
            self.guardar_fuera_de_turno()
            return
        if math.dist(self.xy, (z["x"], z["y"])) <= (.005 if self.paseo.activo else 1.5):
            self.destino = None
            self._tramo = None
            if self._dia_circuito is not None:
                if not self._puede_correr():
                    self._dia_circuito = None
                elif z["id"] == "patio":
                    self._dia_circuito = None
                    MJ._ejercicio(self.p, vuelta=True)
                else:
                    self.destino = plano.por_id["valla_este" if z["id"] == "valla_oeste" else "patio"]
                    self.p.decir(plano.indicacion(self.xy, self.destino), True)
            else:
                self.p.decir(plano.indicacion(self.xy, z), True)
            self.guardar_fuera_de_turno()
            return
        tramo = plano.destino(self.xy, z)
        if tramo != self._tramo:
            if self._tramo is not None:
                self.p.decir(plano.indicacion(self.xy, z), True)
            self._tramo = tramo

    def interactuar(self):
        z = self.zona()
        if z is None or math.hypot(self.xy[0] - z["x"], self.xy[1] - z["y"]) > 3:
            self.p.decir(tr("Acércate a una zona de la prisión y pulsa Intro. C anuncia la más cercana."), True)
            return
        if not self.vigente_en(self) or self.p.jus_revisar():
            return
        if self.visita is not None and z["id"] == "principal":
            return self.menu_estado(self.p)
        if z["accion"] in ("taquilla", "cancela") or z["id"] == "principal":
            from . import cerraduras
            return cerraduras.prision(self, z)
        if z["accion"] == "puerta":
            self.p.son("cancela_prision", cat="interfaz", vol=.5)
            return self.p.decir(tr("Cruza al norte para entrar al patio. Al sur vuelves al módulo."), True)
        if z["accion"] == "valla":
            return self.p.decir(tr("La valla cierra el patio. Vuelve al centro para hacer ejercicio o hablar con los demás."), True)
        self.usar_zona(z)

    def usar_zona(self, z):
        acciones = {"celda": MJ.dormir, "patio": MJ.patio, "comedor": MJ.comedor,
                    "taller": MJ.taller, "visitas": MJ.visitas, "oficina": self.menu_estado}
        funcion = acciones.get(z["accion"])
        if funcion is not None:
            self.guardado(lambda: funcion(self.p))

    def menu_estado(self, p):
        if not self.prologo:
            if self.vigente_en(self):
                self.guardar_fuera_de_turno()
                self.app.cerrar(self)
                if self.app.pila and self.app.pila[-1] is p:
                    p.jus_actualizar(0.)
            return
        preso = p.jus_preso()
        m = MJ.MenuPrision(p, lambda: tr("Tu condena. Edad actual: {edad}. Edad prevista al salir: {salida}.").format(
            edad=round(C.edad(p), 2), salida=round(edad_salida(p), 2)), [
            *opciones_pausa(p, lambda: m),
            Opcion(tr("Consultar la condena y la conducta"), lambda: p.decir(MJ._estado_preso_txt(p) + " " + MJ.condena_txt(p), True),
                   ayuda=tr("Lee el tiempo de condena pendiente, tu conducta y tu situación en prisión. Esta consulta no adelanta el calendario.")),
            EV.opcion(p, lambda: m, lambda: p.jus_preso() is preso and not self.terminada and self.control_valido()),
            Opcion(tr("Cumplir la condena más deprisa"), lambda: pedir_rapido(p),
                   ayuda=tr("Abre la confirmación con el tiempo pendiente y tu edad prevista al salir. El avance solo empieza si confirmas; el día de la marmota debe estar desactivado.")),
            Opcion(tr("Pausar el avance de la condena"), lambda: datos(p).update(prision_rapida=False),
                   ayuda=tr("Detiene el avance automático de la condena. Cuando vuelvas a caminar, el tiempo continúa al ritmo normal de tus ajustes.")),
            Opcion(tr("Desactivar las rondas del módulo") if self.ronda else tr("Activar las rondas del módulo"),
                   lambda: self.cambiar_ronda(m),
                   ayuda=tr("Activa o detiene los paseos y las rondas en esta prisión. La vigilancia y los enfrentamientos siguen funcionando.")),
            expediente.opcion(p, lambda: m),
            *MJ.opciones_personales(p, lambda: m),
            Opcion(tr("Guardar partida"), lambda: menus_juego.menu_guardar(p),
                   ayuda=tr("Abre el menú de guardado para conservar tu personaje, posición en la prisión y condena pendiente. Cargar la partida deja pausado el avance rápido.")),
            Opcion(tr("Opciones"), lambda: menus_juego.opciones(self.app),
                   ayuda=tr("Abre las opciones generales. Cierra los ajustes para volver al menú de prisión sin elegir un avance rápido.")),
            Opcion(tr("Salir al menú de pausa: guardar, opciones o salir del juego"), lambda: menus_juego.pausa(p)),
            Opcion(tr("Volver a caminar por la prisión"), lambda: self.app.cerrar(m))])
        self.app.abrir(m)

    def paso_permitido(self, y):
        if self.ingreso and not self.ingreso.get("puerta_forzada") and y < 35.5:
            self.p.decir(tr("Primero fuerza la puerta principal, al norte de las cancelas."), True)
            return False
        return True

    def cancelar_destino(self):
        super().cancelar_destino()
        self._tramo = self._dia_circuito = None

    def llegar(self, salto=False):
        if salto:
            self._dia_circuito = None  # Un salto no cuenta como una vuelta a pie.
        self._zona = self.destino["id"]
        self.orientar()

    def atajo_objetivo(self, ev):
        """El recinto tiene su propio plano. No se mueve el GPS ni el vehículo de la calle."""
        p = self.p
        if (not self.vigente_en(self) or not CI.permitido(p, self.l) or not vehicle_conversion.local(p)
                or ev.mod & (pygame.KMOD_CTRL | pygame.KMOD_ALT)
                or not getattr(ev, "nueva_pulsacion", not getattr(ev, "repeat", False))):
            return
        with self.contexto():
            if ev.key == pygame.K_BACKQUOTE and ev.mod & pygame.KMOD_SHIFT:
                # Sin una elección expresa, el atajo de la calle vendería el vehículo ocupado.
                if p.j.veh is not None and seleccion_robo.obtener_seleccion(p) not in self.gente + self.perseguidores:
                    if vehicle_conversion.enabled(p):
                        p.decir(tr("No tienes un objetivo real disponible fijado con la Q."), True)
                    return
                return vehicle_conversion.tecla(p, ev)
            if not p.truco("teletransporte_u"):
                return
            q = seleccion_robo.obtener_seleccion(p) or self.objetivo
            perseguidor = q in self.perseguidores and seleccion_robo.registrada(p, q) and not A.inmovil(p, q)
            if not (perseguidor or self.disponible(q)) or not self.mundo.transitable(q.x, q.y):
                p.app.son("error")
                p.decir(tr("No tienes un objetivo real disponible fijado con la Q."), True)
                return
            if not self.paso_permitido(q.y):
                return
            self.poner_pose_control(q.x, q.y, self.rumbo)
            if p.j.veh is not None:
                p.j.veh.x, p.j.veh.y = q.x, q.y
            self.cancelar_destino()
            p.trucos_usar()
            p.son("teletransporte", cat="interfaz")
            p.decir(tr("Apareces en {nombre}.").format(nombre=q.nombre), True)

    def tecla(self, ev):
        if self.ingreso is not self.p.jus_preso() or self.prologo != prision(self.p) or not vigente(self.p):
            return
        if ev.key == pygame.K_BACKQUOTE and ev.mod & pygame.KMOD_SHIFT:
            return self.atajo_objetivo(ev)
        if ev.key == pygame.K_F5 or (ev.key == pygame.K_F1 and getattr(ev, "mod", 0) & (pygame.KMOD_CTRL | pygame.KMOD_SHIFT)):
            return self.guardado(lambda: self.p.tecla(ev))
        if ev.key == pygame.K_F1:
            self.al_entrar()
            return self.app.decir(PR.ayuda())
        if ev.key == pygame.K_c:
            return self.situacion()
        if ev.key == pygame.K_g:
            return self.guia()
        if ev.key == pygame.K_ESCAPE:
            if self.prologo:
                datos(self.p)["prision_rapida"] = False
            return self.menu_estado(self.p)
        if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if PR.recoger_placa(self):
                return
            with self.contexto():
                cerca = [o for o in self.p.objetos if o.dist(*self.p.pos()) < 3]
                if cerca:
                    self.p.recoger(min(cerca, key=lambda o: o.dist(*self.p.pos())))
                    return
            return self.interactuar()
        if ev.key == pygame.K_l:
            return self.lista_modulo()
        if ev.key == pygame.K_h and getattr(ev, "mod", 0) & pygame.KMOD_SHIFT and self.rendirse():
            return
        if ev.key == pygame.K_j and self.vigente_en(self):
            with self.contexto():
                elegido, objetivo = self.objetivo_radar()
                if elegido and objetivo is None:
                    return self.p.decir(tr("Para hablar, elige una persona con Tabulador."), True)
                if not elegido:
                    objetivo = self.objetivo
                if objetivo is None:
                    visita = self.p.persona_para_hablar()
                    cerca = [q for q in self.gente if self.disponible(q) and q.dist(*self.p.pos()) < AL_LADO_HABLAR]
                    if visita is not None:
                        cerca.insert(0, visita)
                    objetivo = min(cerca, key=lambda q: q.dist(*self.p.pos()), default=None)
                if getattr(objetivo, "_locutorio", None):
                    if objetivo.dist(*self.p.pos()) >= AL_LADO_HABLAR:
                        return self.p.decir(tr("Acércate al locutorio para hablar con tu visita."), True)
                    if not locutorio.abrir(self.p, objetivo._locutorio):
                        self.p.decir(tr("Ha terminado el horario de tu visita."), True)
                    return
                if objetivo in self.gente:
                    return self.conversar(objetivo)
                if objetivo is None:
                    return self.p.decir(tr("Para hablar, elige una persona con Tabulador."), True)
        super().tecla(ev)

    def cerrado(self):
        super().cerrado()
        if self.p.j is self.control.j and not self.p.jus_preso():
            # Al regresar se crea otra Visita. Si se vuelve a serializar la
            # antigua, sus guardias sobrescriben el dinero ganado fuera.
            cache = CI._cache(self.p)
            clave = CI._clave(self.l)
            if cache.get(clave) is self:
                cache[clave] = self.a_dict()
            elif any(q.prision_guardia and NE.miembro(self.p, q) for q in self.gente):
                self.a_dict()
            IP.acompanar_salida(self.p)

    def actualizar(self, dt):
        if self.terminada:
            return
        if self.ingreso is not self.p.jus_preso() or self.prologo != prision(self.p):
            CI.antes_transicion(self.p)
            return
        if self.prologo and datos(self.p).get("prision_rapida"):
            if self.app.pila and self.app.pila[-1] is self:
                self.guardado(lambda: paso_rapido(self.p))
            return
        locutorio.situar(self)
        antes_y = self.xy[1]
        super().actualizar(dt)
        if (not self.terminada and self.ingreso and not self.ingreso.get("puerta_forzada")
                and self.xy[1] < 35.5 <= antes_y):
            self.xy = (self.xy[0], 36.)
            self.p.decir(tr("Primero fuerza la puerta principal, al norte de las cancelas."), True)
        if not self.terminada and vigente(self.p) and self.app.pila and self.app.pila[-1] is self:
            if self.p.jus_revisar() or self.mostrar_parte():
                return
            z = self.zona()
            clave = z.get("id") if z else None
            if self.destino:
                self._zona = clave
                self.orientar()
            elif clave != self._zona:
                self._zona = clave
                self.situacion()


class Visita(Escena):
    """Una visita a pie usa las mismas personas sin dar acceso a la gestión de una condena."""
    def __init__(self, p, lugar, guardado=None):
        # Solo los objetos y los efectos son propios de la sala, no una ficha antigua de la celda.
        compartido = {k: v for k, v in (guardado or {}).items() if k in ("objetos", "explosiones", "fuegos")}
        super().__init__(p, lugar, compartido)
        self.xy = self.mundo.plano.entrada
        if IP.regreso(p) and not espiritu_estado.observador(p):
            self.visita = p.jus().get("visita_monteferro") or IP.recordar_modulo(p, {})

    def al_entrar(self):
        self.app.mez.entorno = "interior"
        if self.visita is not None and self.vigente_en(self):
            texto = tr("De vuelta en Monteferro, sin reanudar la condena. L enumera a los presos y J habla con el elegido o el más cercano. G guía a las zonas. Intro en la entrada abre los servicios. Mayúsculas H pone fin al enfrentamiento con los guardias. Escape sale.")
            if custodia_prision.devolver(self.p):
                texto += " " + tr("El personal te devuelve tus pertenencias.")
            self.p.decir(texto + " " + CI.RR.ayuda(), True)
            return
        self.p.decir(tr("Visita a Monteferro. C anuncia tu posición. Escape o Intro junto a una cancela te devuelve a la calle.") + " " + CI.RR.ayuda(), True)

    def tecla(self, ev):
        if ev.key == pygame.K_c:
            return self.situacion()
        if ev.key == pygame.K_F1 and self.visita is None:
            self.al_entrar()
            return self.app.decir(PR.ayuda())
        if ev.key == pygame.K_g:
            return self.guia()
        if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            z = self.zona()
            if z and z["accion"] == "cancela" and math.dist(self.xy, (z["x"], z["y"])) <= 3:
                if PR.recoger_placa(self, puerta=True):
                    return
                self.app.cerrar(self)
                return
        if self.visita is not None and ev.key != pygame.K_ESCAPE and self.vigente_en(self):
            return super().tecla(ev)
        if ev.key == pygame.K_h and getattr(ev, "mod", 0) & pygame.KMOD_SHIFT and self.rendirse():
            return
        CI.Escena.tecla(self, ev)

    def menu_estado(self, p):
        """La puerta y la oficina dan acceso también desde un vehículo detenido."""
        def elegir(z=None):
            if self.vigente_en(m):
                self.app.cerrar(m)
                if self.vigente_en(self):
                    if z is None:
                        return self.lista_modulo()
                    self.usar_zona(z)

        ops = [Opcion(tr(z["nombre"]), lambda z=z: elegir(z),
                      ayuda=tr("Usa este servicio sin reanudar la condena. Se respetan los horarios del módulo."))
               for z in zonas(p) if z["accion"] in ("taller", "comedor", "visitas", "patio", "celda")]
        if self.visita is not None:
            def presente():
                return m in self.app.pila and self.vigente_en(self.app.pila[-1])

            ops.append(peculio.propio(p, self.visita, lambda: m))
            ops.append(economato.opcion(p, self.visita, presente))
            ops.extend(casas_trabajo.opciones_modulo(p, self.visita, presente))
        ops.extend([Opcion(tr("Tus compañeros del módulo"), elegir,
                           ayuda=tr("Habla con esta persona y consulta los favores disponibles.")),
                    Opcion(tr("Volver"), lambda: self.app.cerrar(m))])
        m = Menu(self.app, tr("Prisión de Monteferro"), ops)
        self.app.abrir(m)

    def cerrado(self):
        super().cerrado()
        if self.visita is not None and self.p.j is self.control.j:
            # El ingreso anterior ya se liquidó. Solo hay que pagar el trabajo y las visitas nuevos.
            self.p.j.dinero += self.visita.pop("peculio", 0)
            if self.visita.get("taller_dias", 0) >= J.AJ.entero("taller_certificado"):
                self.p.jus()["certificado"] = True

    def actualizar(self, dt):
        if self.p.jus_preso():
            return CI.antes_transicion(self.p)
        if self.visita is not None:
            return super().actualizar(dt)
        CI.Escena.actualizar(self, dt)
        if self.destino and self.puede_guiar(self):
            self.orientar()
