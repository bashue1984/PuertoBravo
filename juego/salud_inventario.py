"""El botiquín usa las reglas nativas y respeta la custodia familiar."""
from .i18n import tr
from . import consumibles, contenido, infancia_pertenencias as IP
from .biblioteca import extra_botiquin


def usar_botiquin(self):
    if IP.bloquear(self, "objetos", "botiquin"):
        return
    j = self.j
    lleno = j.salud > j.salud_max - 1                              # a menos de un punto se dice «100»: no se gasta para nada
    herido = self.aliado_herido_cerca() if lleno else None
    if j.objetos.get("botiquin", 0) <= 0:
        self.app.son("error")
        self.decir(tr("No te quedan botiquines."), True)
    elif herido is not None:
        consumibles.usar(self, "botiquin")
        herido.salud = min(self.salud_max_aliado(herido), herido.salud + 50 + extra_botiquin(self))
        self.son("curar", cat="interfaz")
        self.decir(tr('Curas a {nombre} con un botiquín. {salud} Te quedan {botiquin}.').format(nombre=herido.nombre, salud=self.salud_aliado_txt(herido), botiquin=j.objetos['botiquin']), True)
    elif lleno:
        self.app.son("error")
        self.decir(tr("Tu salud ya está al máximo: guardas el botiquín."), True)
    else:
        antes = j.objetos["botiquin"]
        consumibles.usar(self, "botiquin")
        if j.objetos["botiquin"] == antes and contenido.permite(self, "heridas"):
            self.sis.heridas.curar()  # Heridas detecta el uso normal por el descenso de existencias.
        j.salud = min(j.salud_max, j.salud + 50 + extra_botiquin(self))
        self.son("curar", cat="interfaz")
        self.decir(tr('Usas un botiquín. Salud {int}. Te quedan {botiquin}.').format(int=(int(j.salud)), botiquin=(j.objetos['botiquin'])) + self.vc_botiquin(), True)
