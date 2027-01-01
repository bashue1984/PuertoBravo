"""Control hablado del mundo: la interfaz del primer ejecutable opcional."""
import math

import pygame

from .i18n import tr
from .menus import Menu, Opcion


def porcentaje(p):
    """Lee el porcentaje guardado sin mutarlo ni aceptar infinitos."""
    from .trucos import AJ
    inicial = AJ("velocidad_inicial")
    valor = p.tru().get("velocidad", inicial)
    try:
        valor = float(valor) if not isinstance(valor, bool) else float(inicial)
        if not math.isfinite(valor):
            valor = float(inicial)
    except (TypeError, ValueError, OverflowError):
        valor = 25.0
    return max(0.0, min(500.0, valor)) if math.isfinite(valor) else 25.0


def paso_actividad(p, dt):
    """Relojes de pruebas y billetes que no pasan por el reloj de la calle."""
    if p is None or not p.truco("velocidad_mundo"):
        return dt
    return dt * (porcentaje(p) / 100.0)


def permitido(p):
    from .trucos import POR_ID
    return (p.app.partida is p and p.j.salud > 0 and
            not p.trucos_motivo(POR_ID["ajustar_velocidad"]))


class VelocidadMundo(Menu):
    def __init__(self, p):
        self.p, self.j = p, p.j
        ayuda = tr("Izquierda y derecha cambian cinco puntos porcentuales. En el control, Inicio pone cero y Fin quinientos. "
                   "Espacio vuelve al cien por ciento, quita el tiempo lento temporal y cierra. Intro confirma y vuelve; Escape conserva el cambio. "
                   "La velocidad se guarda con la partida y solo actúa con Velocidad del mundo activada y sin conexión. No gasta concentración; cero sigue detenido. Tus mandos conservan su velocidad. "
                   "Dormir, estudiar o dar cuidados son saltos de tiempo elegidos: adelantan el reloj y la vida incluso al cero por ciento.")
        ops = [Opcion(self.etiqueta, self._volver, self.ajustar, ayuda=ayuda)]
        for valor, nombre in ((25, tr("Un cuarto de velocidad: 25 por ciento")),
                              (100, tr("Restablecer velocidad normal: 100 por ciento")),
                              (0, tr("Detener el mundo: cero por ciento"))):
            ops.append(Opcion(nombre, lambda valor=valor: self.preajuste(valor), ayuda=ayuda, callado=True))
        from .menus_trucos import opcion_truco
        from .trucos import POR_ID
        if "dia_marmota" in POR_ID:
            ops.append(opcion_truco(p, POR_ID["dia_marmota"]))
        ops.append(Opcion(tr("Volver"), self._volver, ayuda=ayuda))
        super().__init__(p.app, tr("Velocidad del mundo"), ops,
                         intro=tr("Cada cambio se aplica al momento. Las notas del autor suben o bajan con el valor. F1 explica las teclas."))

    def etiqueta(self):
        valor = porcentaje(self.p)
        numero = str(int(valor)) if valor.is_integer() else str(valor)
        return tr("Velocidad del mundo: {n} por ciento; jugador a velocidad normal").format(n=numero)

    def vigente(self):
        return permitido(self.p) and self.p.j is self.j and self.app.pila and self.app.pila[-1] is self

    def poner(self, valor):
        if not self.vigente():
            self.app.son("error")
            return False
        anterior = porcentaje(self.p)
        valor = max(0, min(500, int(valor)))
        self.p.tru()["velocidad"] = valor
        if valor == 100:
            self.p.lento = False
        if valor != anterior:
            # Reutiliza los dos motivos ascendentes/descendentes del autor.
            # tecla() evita añadir también el pitido genérico de Menu.
            self.app.son("truco_activar" if valor > anterior else "truco_desactivar", cat="interfaz")
        return True

    def ajustar(self, delta):
        anterior = porcentaje(self.p)
        valor = max(0, min(100, round(anterior / 5) + (1 if delta > 0 else -1))) * 5
        if self.poner(valor) and valor == anterior:
            self.app.son("menu_borde")

    def preajuste(self, valor):
        if self.poner(valor):
            self.app.cerrar(self)

    def tecla(self, ev):
        if ev.key == pygame.K_SPACE:
            self.preajuste(100)
        elif self.i == 0 and ev.key in (pygame.K_HOME, pygame.K_END):
            if self.poner(0 if ev.key == pygame.K_HOME else 500):
                self.leer()
        elif self.i == 0 and ev.key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.ajustar(1 if ev.key == pygame.K_RIGHT else -1)
            self.leer()
        else:
            super().tecla(ev)


def abrir(p):
    if not permitido(p):
        p.app.son("error")
        return None
    menu = VelocidadMundo(p)
    p.app.abrir(menu)
    return menu
