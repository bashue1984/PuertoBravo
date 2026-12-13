"""Prólogo adulto: juicio amañado y prisión física con los sistemas nativos."""
import copy
import math

import pygame

from . import ciclo_vida as C, combate_interiores as CI, edad_velocidad as EV
from . import justicia as J, menus_justicia as MJ, menus_juego
from . import infancia_familia as F
from . import menus_infancia_diario as expediente
from .entidades import Persona
from .estado_infancia import prision
from . import estres_personas as EP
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
    s._situar(bar, -25)
    if p.datos.get("infancia_amistad"):
        p.sis.amistad_infancia.liberar()
    p.intro_pendiente = True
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
    m = Menu(p.app, aviso, [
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
    clave = "prision:" + ficha["id"]
    registros = C.estado(p)["sociales"]
    if clave not in registros:
        registros[clave] = dict(id=clave, nombre=ficha["nombre"], genero=ficha["genero"],
                               cuerpo=C.nuevo_cuerpo(p, edad=float(reglas(p).get("edad_presos", 30)), ident=clave), muerto=False)
    return registros[clave]


def abrir(p):
    if not prision(p) or not p.jus_preso() or not vigente(p):
        return False
    lugar = p.lugares.get(J.PRISION)
    if lugar is None:
        return False
    anterior = getattr(p, "_combate_interior", None)
    if anterior is not None:
        if anterior in p.app.pila:
            return True
        if (isinstance(anterior, Escena) and anterior.p is p and anterior.l is lugar
                and not anterior.terminada and anterior.control_valido()):
            anterior.restaurar()
            datos(p)["prision_rapida"] = False
            p.app.abrir(anterior)
            return True
        if not isinstance(anterior, CI.Escena) or anterior.p is not p:
            return False
        anterior.cerrado()
    # Cargar requiere una elección nueva: nunca reanuda la aceleración por sí solo.
    datos(p)["prision_rapida"] = False
    s = Escena(p, lugar, datos(p).get("recinto_prision"))
    p._combate_interior = s
    CI._cache(p)[CI._clave(lugar)] = s
    p.app.abrir(s)
    return True


class Escena(CI.Escena):
    def __init__(self, p, lugar, guardado=None):
        super().__init__(p, lugar, guardado)
        d = guardado if isinstance(guardado, dict) else {}
        xy = d.get("xy", (50., 44.))
        if isinstance(xy, (list, tuple)) and len(xy) == 2:
            try:
                if all(math.isfinite(float(v)) for v in xy):
                    self.xy = self.mundo.punto_libre(*map(float, xy))
            except (ValueError, TypeError):
                pass
        self._zona = None
        self.actualizar_actores(d.get("presos", {}))

    def actualizar_actores(self, guardados=None):
        guardados = guardados if isinstance(guardados, dict) else {}
        self.gente = []
        for i, f in enumerate(self.p.jus_presos_modulo()):
            r = registro(self.p, f)
            if r.get("desaparecido") or r["cuerpo"].get("desaparecido"):
                continue
            q = Persona("civil", self.l.x, self.l.y, f["nombre"])
            q.prision_id, q.genero = f["id"], f["genero"]
            q.ficha = copy.deepcopy(f)
            q.ciclo_vida = r["cuerpo"]
            q.estado = "quieto"
            q.mapa = self.l.mapa
            q.necesidades_lugar, q.necesidades_mapa = self.l.id, self.l.mapa
            anterior = guardados.get(f["id"], {})
            for campo in ("salud", "muerto", "hambre", "sed", "sueno", "suciedad", "hostil"):
                if campo in anterior:
                    setattr(q, campo, anterior[campo])
            q.muerto = bool(q.muerto or r.get("muerto") or r["cuerpo"].get("muerto"))
            if q.muerto:
                q.salud = 0
            self.gente.append(q)
            self.posiciones[q] = (44. + (i % 5) * 3, 52. + ((i // 5) % 3) * 3)
            pos = anterior.get("xy")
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
            fila = {k: getattr(q, k) for k in ("salud", "muerto", "hambre", "sed", "sueno", "suciedad", "hostil")}
            fila["xy"] = list(self.posiciones[q])
            presos[q.prision_id] = fila
        d.update(xy=list(self.xy), presos=presos)
        return d

    def restaurar(self):
        super().restaurar()
        for q in self.gente:
            r = registro(self.p, q.ficha)
            if r.get("muerto") or r["cuerpo"].get("muerto"):
                q.muerto, q.salud = True, 0.
            if q.muerto:
                r["muerto"] = r["cuerpo"]["muerto"] = True
        datos(self.p)["recinto_prision"] = self.a_dict()

    def al_entrar(self):
        self.app.mez.entorno = "interior"
        self.app.decir(tr(reglas(self.p).get("ayuda", "")), True)

    def zona(self):
        return min(zonas(self.p), key=lambda z: math.hypot(self.xy[0] - z["x"], self.xy[1] - z["y"]), default=None)

    def situacion(self):
        z = self.zona()
        if z is not None:
            self.p.decir(tr("{zona}. Posición {x}, {y}.").format(zona=tr(z["nombre"]), x=round(self.xy[0], 1), y=round(self.xy[1], 1)), True)

    def interactuar(self):
        z = self.zona()
        if z is None or math.hypot(self.xy[0] - z["x"], self.xy[1] - z["y"]) > 3:
            self.p.decir(tr("Acércate a una zona de la prisión y pulsa Intro. Tabulador anuncia la más cercana."), True)
            return
        acciones = {"celda": MJ.dormir, "patio": MJ.patio, "comedor": MJ.comedor,
                    "taller": MJ.taller, "visitas": MJ.visitas, "oficina": self.menu_estado}
        funcion = acciones.get(z["accion"])
        if funcion is not None:
            self.guardado(lambda: funcion(self.p))

    def menu_estado(self, p):
        preso = p.jus_preso()
        m = Menu(self.app, lambda: tr("Tu condena. Edad actual: {edad}. Edad prevista al salir: {salida}.").format(
            edad=round(C.edad(p), 2), salida=round(edad_salida(p), 2)), [
            Opcion(tr("Consultar la condena y la conducta"), lambda: p.decir(MJ._estado_preso_txt(p) + " " + MJ.condena_txt(p), True),
                   ayuda=tr("Lee el tiempo de condena pendiente, tu conducta y tu situación en prisión. Esta consulta no adelanta el calendario.")),
            EV.opcion(p, lambda: m, lambda: p.jus_preso() is preso and not self.terminada and self.control_valido()),
            Opcion(tr("Cumplir la condena más deprisa"), lambda: pedir_rapido(p),
                   ayuda=tr("Abre la confirmación con el tiempo pendiente y tu edad prevista al salir. El avance solo empieza si confirmas; el día de la marmota debe estar desactivado.")),
            Opcion(tr("Pausar el avance de la condena"), lambda: datos(p).update(prision_rapida=False),
                   ayuda=tr("Detiene el avance automático de la condena. Cuando vuelvas a caminar, el tiempo continúa al ritmo normal de tus ajustes.")),
            expediente.opcion(p, lambda: m),
            Opcion(tr("Guardar partida"), lambda: menus_juego.menu_guardar(p),
                   ayuda=tr("Abre el menú de guardado para conservar tu personaje, posición en la prisión y condena pendiente. Cargar la partida deja pausado el avance rápido.")),
            Opcion(tr("Opciones"), lambda: menus_juego.opciones(self.app),
                   ayuda=tr("Abre las opciones generales. Cierra los ajustes para volver al menú de prisión sin elegir un avance rápido.")),
            Opcion(tr("Salir al menú principal"), lambda: menus_juego.pausa(p)),
            Opcion(tr("Volver a caminar por la prisión"), lambda: self.app.cerrar(m))])
        self.app.abrir(m)

    def tecla(self, ev):
        if not prision(self.p) or not vigente(self.p) or not self.p.jus_preso():
            return
        if ev.key == pygame.K_F1:
            return self.al_entrar()
        if ev.key in (pygame.K_TAB, pygame.K_c):
            return self.situacion()
        if ev.key == pygame.K_ESCAPE:
            datos(self.p)["prision_rapida"] = False
            return self.menu_estado(self.p)
        if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            with self.contexto():
                cerca = [o for o in self.p.objetos if o.dist(*self.p.pos()) < 3]
                if cerca:
                    self.p.recoger(min(cerca, key=lambda o: o.dist(*self.p.pos())))
                    return
            return self.interactuar()
        if ev.key == pygame.K_j:
            objetivo = self.objetivo
            if objetivo not in self.gente or objetivo.muerto:
                cerca = [q for q in self.gente if not q.muerto and math.dist(self.xy, self.posiciones[q]) <= 3]
                objetivo = min(cerca, key=lambda q: math.dist(self.xy, self.posiciones[q]), default=None)
            ficha = getattr(objetivo, "ficha", None)
            if ficha:
                return self.guardado(lambda: MJ.hablar_preso(self.p, ficha))
        super().tecla(ev)

    def actualizar(self, dt):
        if self.terminada:
            return
        if not self.p.jus_preso():
            CI.antes_transicion(self.p)
            return
        if datos(self.p).get("prision_rapida"):
            self.guardado(lambda: paso_rapido(self.p))
            return
        super().actualizar(dt)
        if not self.terminada and vigente(self.p) and self.app.pila and self.app.pila[-1] is self:
            if self.p.jus_revisar():
                return
            z = self.zona()
            clave = z.get("id") if z else None
            if clave != self._zona:
                self._zona = clave
                self.situacion()
