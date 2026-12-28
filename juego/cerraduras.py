"""Cerraduras locales. El tiempo y el gasto de una ganzúa son los de un vehículo."""
import math
import pygame
from .i18n import tr
from . import pacifismo, pactos_penal
from .menus import Menu, Opcion


def tiempo(con_ganzua):
    return 1.5 if con_ganzua else 3.5


def gastar(p, con_ganzua):
    if pacifismo.avisar(p):
        return False
    if con_ganzua:
        if p.j.objetos.get("ganzua", 0) <= 0:
            return False
        p.j.objetos["ganzua"] -= 1
    return True


class Intento(Menu):
    """Una cerradura tiene un solo intento activo. Salir nunca consume una ganzúa."""
    def __init__(self, p, nombre, vigente, abrir, recinto=None):
        self.p, self.vigente, self.abrir, self.recinto = p, vigente, abrir, recinto
        self.con = p.j.objetos.get("ganzua", 0) > 0
        self.restante = tiempo(self.con) * (2 if recinto else 1)
        self.canal = None
        self.iniciado = False
        titulo = tr("Fuerzas la cerradura de {nombre}").format(nombre=nombre)
        titulo += tr(" con la ganzúa.") if self.con else tr(". No te muevas.")
        super().__init__(p.app, titulo, [Opcion(tr("Cancelar"), self.cancelar)])

    def al_entrar(self):
        if not self.iniciado:
            self.iniciado = True
            self.canal = self.p.son("ganzua", bucle=True, vol=.7)
        super().al_entrar()

    def cerrado(self):
        if self.canal:
            self.canal.parar()
            self.canal = None
        super().cerrado()

    def cancelar(self):
        self.app.cerrar(self)
        self.p.decir(tr("Dejas de forzar la cerradura."), True)

    def tecla(self, ev):
        if (ev.key == pygame.K_h and getattr(ev, "mod", 0) & pygame.KMOD_SHIFT
                and self.recinto is not None and self.vigente() and self.recinto.rendirse()):
            self.app.cerrar(self)
            return
        if ev.key in (pygame.K_ESCAPE, pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT):
            return self.cancelar()
        super().tecla(ev)

    def actualizar(self, dt):
        p, s = self.p, self.recinto
        if not self.app.pila or self.app.pila[-1] is not self:
            return
        if self.app.partida is not p or p.transicion or p.j.salud <= 0 or not self.vigente():
            return self.cancelar()
        if pacifismo.activo(p):
            self.app.cerrar(self)
            return pacifismo.avisar(p)
        dt = min(.1, max(0., dt))
        if s is not None:
            # El intento no congela a los guardias que ya están luchando.
            if any(q.prision_guardia and q.hostil and not q.muerto for q in s.gente):
                with s.contexto():
                    mundo = p._paso_lento(dt)
                    if mundo > 0:
                        p.t += mundo
                        p.actualizar_personas(mundo, entorno=False)
                if not self.app.pila or self.app.pila[-1] is not self:
                    return
                if p.transicion or p.j.salud <= 0 or not self.vigente():
                    return self.cancelar()
            elif not p.truco("sin_busqueda"):
                with s.contexto():
                    for q in s.gente:
                        if q.prision_guardia and not q.muerto:
                            s.turno_prision(q, dt)
            guardia = None if p.truco("sin_busqueda") else s.testigo_prision()
            if guardia and math.dist(s.posiciones[guardia], s.xy) <= (4 if self.con else 7):
                self.app.cerrar(self)
                if s.vigente_en(s):
                    from . import justicia as J
                    p.jus_fuga_fallida()
                    s.ingreso.pop("puerta_forzada", None)
                    s.xy, s.destino = (50., 40.), None
                    s.guardar_fuera_de_turno()
                    p.son("alarma_fuga", cat="interfaz")
                    p.decir(J.AJ.frase("frases_fuga_fracaso", dias=J.dias_txt(J.AJ.entero("fuga_dias_extra"))), True)
                return
        self.restante -= dt
        if self.restante <= 0:
            self.app.cerrar(self)
            if self.vigente() and gastar(p, self.con):
                self.abrir()


def ofrecer(p, nombre, vigente, abrir, recinto=None, *, fuga=False, grupo=False):
    if not vigente():
        return False
    if pacifismo.avisar(p):
        return True

    def iniciar():
        p.app.cerrar(m)
        if vigente() and not pacifismo.avisar(p):
            apoyo = pactos_penal.acordar(p, grupo=grupo) if fuga else False
            if apoyo is None or not vigente():
                return
            intento = Intento(p, nombre, vigente, abrir, recinto)
            if apoyo:
                intento.restante *= .5
            p.app.abrir(intento)

    ayuda = (tr("Si te ve un guardia, pierdes la conducta y se alarga la condena. Una ganzúa reduce el tiempo y el ruido. Flechas o Escape cancelan.")
             if recinto else tr("La ganzúa acelera la apertura. Sin ella haces más ruido. Flechas o Escape cancelan."))
    m = Menu(p.app, nombre, [Opcion(tr("Forzar la cerradura"), iniciar, ayuda=ayuda),
                             Opcion(tr("Cancelar"), lambda: p.app.cerrar(m))], intro=ayuda)
    p.app.abrir(m)
    return True


def puerta(p, l, motivo):
    from . import combate_interiores as CI, posesion_estado as PE
    def vigente():
        return (not p.jus_preso() and CI.permitido(p, l) and not PE.activa(p) and p.lugar_abierto(l)
                and p.mundo.lugares.get(l.id) is l and not getattr(p, "_combate_interior", None)
                and math.dist(p.pos(), (l.x, l.y)) <= 7)

    def entrar():
        if CI.abrir(p, l, forzada=True):
            p.son("alarma", vol=.5)
            p.delito(1.2, tr("Entrada por la fuerza"))

    return ofrecer(p, l.nombre + ". " + motivo, vigente, entrar)


def prision(s, z):
    from . import justicia as J, combate_interiores as CI
    p, ingreso, clave = s.p, s.ingreso if s.ingreso is not None else s.visita, z["id"]
    caja = z["accion"] == "taquilla"
    if caja and ingreso.get("taquilla_abierta"):
        return p.decir(tr("La taquilla está vacía."), True)
    if clave == "principal" and ingreso.get("puerta_forzada"):
        return p.decir(tr("Cruza al sur para llegar a las dos cancelas exteriores. Al norte vuelves al módulo."), True)
    if z["accion"] == "cancela" and not ingreso.get("puerta_forzada"):
        return p.decir(tr("Primero fuerza la puerta principal, al norte de las cancelas."), True)
    if ingreso.get("aislado", -1) >= p.dia:
        return p.decir(tr("Espera a que termine el aislamiento."), True)

    def vigente():
        return (s.app.pila and s.vigente_en(s.app.pila[-1]) and not s.parte
                and math.dist(s.xy, (z["x"], z["y"])) <= 3)

    def abrir():
        if p.jus_revisar():
            return
        p.son("cancela_prision", cat="interfaz", vol=.5)
        if caja:
            ingreso["taquilla_abierta"] = True
            p.j.objetos["ganzua"] = p.j.objetos.get("ganzua", 0) + 2
            p.decir(tr("Encuentras dos ganzúas en la taquilla."), True)
        elif clave == "principal":
            ingreso["puerta_forzada"] = True
            s.abrir_principal()
        else:
            salen = s.fuga_colectiva()
            p.jus_fuga_hecha()
            CI.antes_transicion(p)
            aviso = J.AJ.frase("frases_fuga_exito")
            if salen:
                aviso += " " + tr("Personas que han escapado contigo: {n}.").format(n=salen)
            p.decir(aviso, True)
            return
        s.guardar_fuera_de_turno()

    ofrecer(p, tr(z["nombre"]), vigente, abrir, s if s.ingreso is not None else None,
            fuga=not caja and s.ingreso is not None, grupo=z["accion"] == "cancela")
