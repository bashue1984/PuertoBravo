"""Avance único del reloj y sus eventos nativos, independiente de los mandos."""
import random

from .i18n import tr
from . import espiritu_estado as espiritu


def avanzar(self, dt):
    minuto_antes = int(self.reloj)
    antes = int(self.reloj // 60)
    minutos = dt * self.ritmo_reloj()
    self.reloj += minutos
    if not espiritu.en_espiritu(self):
        self.pasar_necesidades(minutos)
    self.pasar_perro(minutos)
    from . import necesidades_npc
    necesidades_npc.avanzar(self, minutos)
    from . import justicia_npc
    justicia_npc.avanzar(self, minutos)
    from . import ciclo_vida, familia_cuidados
    ciclo_vida.paso(self, minutos)
    familia_cuidados.avanzar(self, minutos)
    self.eventos.emitir("tiempo", minutos=minutos, dt=dt)    # la lotería, las ventanillas y lo que escuche (eventos.py)
    if self.en_servidor:
        self.reloj = min(self.reloj, 1439.9)                 # en un servidor, el día lo cambia el servidor para todos a la vez
    elif self.reloj >= 1440:
        self.reloj -= 1440
        self._avanzar_dia()
    if self.j.relaciones and int(self.reloj) != minuto_antes and not self.en_servidor:
        from . import encuentros                             # una invitación a salir: el móvil suena si no molesta (1.7.7)
        encuentros.avisar_llamada(self)
    hora = int(self.reloj // 60)
    if hora != antes:
        r = 1.0 if self.en_servidor or self.cl_activo() else random.random()     # y también si llueve (con el tiempo variado, lo decide clima.py)
        if self.cl_activo():
            self.cl_hora()
        if self.lluvia and r < 0.4:
            self.lluvia = False
            self.son("pajaro", cat="ambiente")
            self.decir(tr("Deja de llover."), prioridad="secundario")
        elif not self.lluvia and r < 0.08 and not self.sis.fases.seco():
            self.lluvia = True
            self.son("trueno", cat="ambiente")
            self.sis.avisos_voz.corto(tr("Empieza a llover. El asfalto mojado alarga las frenadas."), prioridad="secundario")
        # las horas del día también se oyen
        h = hora % 24
        if h == 7:
            self.son("gallo" if self.mundo.tipo != "mar" else "gaviota", cat="ambiente", vol=0.6)
            self.decir(tr("Amanece."), prioridad="secundario")
        elif h == 21:
            self.son("buho" if self.mundo.tipo != "mar" else "sirena_barco", cat="ambiente", vol=0.5)
            self.decir(tr("Anochece."), prioridad="secundario")
        elif h == 0 and self.mundo.tipo != "mar":
            self.son("campanadas", cat="ambiente", vol=0.5)

