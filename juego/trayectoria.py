"""El trabajo entre ambas páginas del diario. Cada año pertenece a una sola vida."""
import pygame

from . import ciclo_vida as C, diario_guerra, flotilla, menus_partidas, pasaje, prensa_trayectoria as prensa, redes_epocas
from .entidades import Vehiculo
from .i18n import tr
from .menus import Menu, Opcion


def avanzar_edad(p, anios):
    if anios > 0 and not p.truco("inmortal"):
        C.cuerpo(p)["edad_dias"] += anios * C.ANIO
        p.j.mente.update(edad=int(C.edad(p)), edad_dia=p.dia)


def contratos(p):
    filas = next((r.get("trayectos", []) for r in p.datos.get("historica", [])
                  if r.get("id") == "reglas"), [])
    return {r["anio"]: r for r in filas if isinstance(r, dict) and r.get("anio") in range(1913, 1929)
            and r.get("tipo") in ("crucero", "tren", "cochera", "carga", "barco")
            and isinstance(r.get("modelo"), str) and isinstance(r.get("titular"), str)
            and type(r.get("paga")) is int and 0 < r["paga"] <= 1000000
            and isinstance(r.get("pasos"), list) and len(r["pasos"]) == 3
            and all(isinstance(par, list) and len(par) == 2 and all(isinstance(x, str) for x in par)
                    for par in r["pasos"])}


def opcion(p, diario, vigente, empezar):
    if len(contratos(p)) != 16:
        return []

    def iniciar():
        if not vigente() or "trayectoria" in diario:
            return
        diario["trayectoria"] = {"anio": 1913, "paso": 0, "ingresos": 0, "fama": 0, "prensa": []}
        avanzar_edad(p, 1)
        empezar()

    return [Opcion(tr("Vivir los años de 1913 a 1928"), iniciar,
                   ayuda=tr("Trabaja un año por encargo. Conserva tu paga y gana fama en las noticias. También puedes saltar a 1929 sin cobrar los años pendientes."))]


def instrucciones():
    return tr("Usa L para localizar la tarea y pulsa Intro al llegar. F vuelve al diario sin perder lo que has hecho.")


def salir():
    return tr("Terminar aquí el viaje y pasar a 1929. Solo conservas las pagas ya cobradas.")


def balance(t):
    return tr("{n} contratos cumplidos. Ingresos de {paga}. Fama {fama} de 100.").format(
        n=len(t["prensa"]), paga=sum(r["recompensa"] for r in t["prensa"]), fama=t["fama"])


def recortes(p):
    noticias = prensa.titulares(p) or [tr("Aún no se ha publicado tu primera noticia.")]
    p.app.abrir(Menu(p.app, tr("Recortes de prensa"), [Opcion(t, None, ayuda=t) for t in noticias]))


class Anuario(Menu):
    def __init__(self, p, diario, vigente, finalizar):
        self.p, self.vigente = p, vigente
        self.t = diario["trayectoria"]
        self.fichas = contratos(p)
        self.vehiculo = None
        super().__init__(p.app, self.resumen, self.filas, al_cerrar=finalizar, escapable=False)

    def activo(self, anio):
        return self.vigente() and self.t["anio"] == anio and self.app.pila[-1] is self

    def resumen(self):
        f = self.fichas.get(self.t["anio"])
        if f and f["modelo"] in self.p.modelos:
            return tr("{anio}. {vehiculo}. Paga de {paga}. Fama {fama} de 100.").format(
                anio=f["anio"], vehiculo=self.p.modelos[f["modelo"]]["nombre"],
                paga=f["paga"], fama=prensa.fama(self.p))
        return balance(self.t)

    def tecla(self, ev):
        if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            return self.saltar()
        super().tecla(ev)

    def saltar(self):
        anio = self.t["anio"]
        if not self.activo(anio):
            return
        if anio == 1929:
            return self.app.cerrar(self)

        def aceptar():
            if self.app.pila[-1] is pregunta and self.vigente() and self.t["anio"] == anio:
                self.app.cerrar(pregunta)
                if self.activo(anio):
                    self.app.cerrar(self)

        pregunta = Menu(self.app, salir(), [
            Opcion(tr("Repasar el año en curso"), lambda: self.app.cerrar(pregunta), ayuda=instrucciones()),
            Opcion(tr("Ir a 1929 sin cobrar los años pendientes"), aceptar, ayuda=salir())])
        self.app.abrir(pregunta)

    def filas(self):
        anio = self.t["anio"]
        f = self.fichas.get(anio)
        paso = self.t["paso"]
        opciones = []
        if f and f["modelo"] in self.p.modelos:
            if paso >= 2:
                paga = f["paga"] + (f["paga"] // 2 if paso == 3 else 0)
                opciones.append(Opcion(tr("Cobrar {paga} y cerrar el año").format(paga=paga),
                                       lambda: self.cobrar(f, paso, paga),
                                       ayuda=tr("Al cobrar se publica la noticia. No se puede repetir un año ya pagado.")))
            if paso < 3:
                opciones.append(Opcion(tr("Trabajar en el vehículo") + ". " + tr(f["pasos"][paso][1]),
                                       lambda: self.trabajar(f), ayuda=instrucciones()))
        elif anio < 1929:
            opciones.append(Opcion(tr("No hay vehículo disponible para este encargo."), None, ayuda=salir()))
        if anio == 1929:
            opciones.extend(flotilla.opciones(self))
            opciones.append(Opcion(tr("Continuar en 1929"), self.saltar, ayuda=salir()))
        opciones.extend(diario_guerra.opciones(self.p, self, anio))
        if anio < 1929:
            def mismo_anio():
                return self.vigente() and self in self.app.pila and self.t["anio"] == anio
            opciones.extend(redes_epocas.opciones(self.p, anio, mismo_anio))
        opciones.append(Opcion(tr("Recortes de prensa"), self.leer_prensa,
                               ayuda=tr("Repasa tus contratos y su repercusión en las noticias.")))
        opciones.append(Opcion(tr("Guardar partida"), self.guardar,
                               ayuda=tr("Guarda el año y la tarea actual en una ranura de partida.")))
        if anio < 1929:
            opciones.append(Opcion(tr("Continuar en 1929"), self.saltar, ayuda=salir()))
        return opciones

    def guardar(self):
        if self.activo(self.t["anio"]):
            menus_partidas.menu_guardar(self.p)

    def leer_prensa(self):
        if not self.activo(self.t["anio"]):
            return
        recortes(self.p)

    def cobrar(self, f, paso, paga):
        if not self.activo(f["anio"]) or paso != self.t["paso"] or paso not in (2, 3):
            return
        v = self.p.modelos[f["modelo"]]
        titular = tr(f["titular"])
        if not prensa.registrar(self.p, f["anio"], v["nombre"], titular, paga):
            return
        self.p.j.dinero += paga
        self.t.update(anio=f["anio"] + 1, paso=0, ingresos=self.t["ingresos"] + paga)
        avanzar_edad(self.p, 1)
        self.vehiculo = None
        self.i = 0
        self.antes = tr("Has cobrado {paga}. {titular}").format(paga=paga, titular=titular)
        self.al_entrar()

    def trabajar(self, ficha):
        if not self.activo(ficha["anio"]) or self.t["paso"] >= 3:
            return
        if self.vehiculo is None:
            self.vehiculo = Vehiculo(self.p.modelos[ficha["modelo"]], *self.p.pos())
        v = self.vehiculo
        nombre = (tr("Patio de vehículos") + ". " if ficha["tipo"] == "cochera" else "") + v.nombre
        self.p.son(v.modelo["motor"], cat="interfaz", vol=.35)
        s = pasaje.abrir(self.p, ficha["tipo"], nombre, vehiculo=v)
        s.salvamento = None
        s.travesia_vigente = lambda: (self in self.app.pila and self.vigente()
                                     and self.t["anio"] == ficha["anio"] and self.vehiculo is v)
        s.encargo = Encargo(s, self.t, ficha)
        self.app.decir(s.encargo.aviso() + " " + instrucciones())


class Encargo:
    """Cada paso requiere estar en la zona marcada y pulsar Intro dentro de la escena vigente."""

    def __init__(self, sala, estado, ficha):
        self.sala, self.t, self.f = sala, estado, ficha

    def zona(self):
        i = self.t["paso"]
        return self.f["pasos"][i][0] if i < 3 else None

    def aviso(self):
        k = self.zona()
        if k is None:
            return tr("Encargo cumplido. Pulsa F para volver al diario y cobrar.")
        if k not in self.sala.zonas:
            return tr("No hay vehículo disponible para este encargo.")
        i = self.t["paso"]
        frase = tr("Servicio extra. {tarea}. {zona}.") if i == 2 else tr("Encargo. {tarea}. {zona}.")
        return frase.format(tarea=tr(self.f["pasos"][i][1]), zona=self.sala.zonas[k][0])

    def usar(self, k):
        s = self.sala
        if (not k or k != self.zona() or not s.travesia_vigente() or s.app.pila[-1] is not s
                or not s.control_valido() or s.mundo.plano.cerca(*s.xy) != k):
            return False
        self.t["paso"] += 1
        s.p.son("menu_ok", cat="interfaz")
        texto = self.aviso()
        if self.t["paso"] == 2:
            texto = tr("Puedes volver con F y cobrar ahora o hacer un servicio extra por {extra} más.").format(
                extra=self.f["paga"] // 2) + " " + texto
        s.app.decir(texto, True)
        return True
