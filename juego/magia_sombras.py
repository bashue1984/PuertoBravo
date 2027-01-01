"""Guardias incorpóreos. Cada baja local sirve una vez y conserva su historia y su botín."""
from weakref import WeakSet

from . import ciclo_vida as C, equipo_especial, justicia_npc, magia, objetivos_area as area
from . import recoleccion_cuerpos, trucos_armas as A
from .i18n import tr
from .subsistemas import Subsistema, registrar


@registrar
class Sombras(Subsistema):
    nombre = "sombras"

    def __init__(self, p):
        super().__init__(p)
        self.guardias = []
        self.invocados = WeakSet()

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self.paso)
        for nombre in ("antes_cambiar_mapa", "antes_cambiar_vista_actor", "espiritu_entrando", "viaje_temporal_preparar"):
            eventos.escuchar(nombre, self.disipar)

    def disipar(self, **datos):
        self.guardias.clear()

    def invocar(self, a, lance):
        p = self.p
        if self.guardias and not self.vigente():
            self.disipar()
        if not area.permitido(p) or magia.GUARDIA not in magia.disponibles(p) or a != magia.ficha(p, magia.GUARDIA):
            return 0
        usados = equipo_especial.estado(p.j).get("sombras_usadas", [])
        if not isinstance(usados, list):
            return 0
        nuevas = 0
        for q in p.personas:
            if len(self.guardias) >= lance.fuerza(a["maximo"]):
                break
            if (not q.muerto or q.salud > 0 or q in self.invocados or not area.enemigo(p, q)
                    or recoleccion_cuerpos.tomado(p, q) or A.distancia(p, q) > a["radio"]
                    or not justicia_npc.linea_visible(p, p.j, q)):
                continue
            # Solo una marca en el registro del jugador. El cuerpo canónico,
            # las ambulancias y la recolección siguen su curso habitual.
            ident = (getattr(q, "ciclo_vida", None) or {}).get("id")
            if isinstance(ident, str) and ident:
                if ident in usados:
                    continue
                usados.append(ident)
                equipo_especial.estado(p.j)["sombras_usadas"] = usados
            self.invocados.add(q)
            self.guardias.append(dict(nombre=q.nombre, vida=a["duracion"], espera=a["intervalo"], lance=lance,
                                      prestado=magia.prestado(p, magia.GUARDIA)))
            nuevas += 1
        if nuevas:
            self.ficha, self.mundo, self.jugador, self.cuerpo = a, p.mundo, p.j, C.cuerpo(p)
        return nuevas

    def vigente(self):
        p = self.p
        return (p.j is self.jugador and p.mundo is self.mundo and area.permitido(p)
                and C.cuerpo(p) is self.cuerpo and magia.GUARDIA in magia.disponibles(p)
                and magia.ficha(p, magia.GUARDIA) == self.ficha and not p.j.veh
                and p.sis.salud_social.puede_combatir())

    def paso(self, minutos, dt=0.):
        if not self.guardias:
            return
        if not self.vigente() or dt == 0 and minutos > 0:
            return self.disipar()
        p, a = self.p, self.ficha
        atacan = []
        for sombra in self.guardias:
            sombra["vida"] -= dt
            sombra["espera"] -= dt
            if sombra["vida"] > 0 and sombra["espera"] <= 0:
                sombra["espera"] += a["intervalo"]
                atacan.append(sombra)
        self.guardias[:] = [s for s in self.guardias if s["vida"] > 0 and (not s["prestado"] or magia.prestado(p, magia.GUARDIA))]
        if not self.guardias:
            p.decir(tr("La guardia de las sombras se disipa."), canal="combate")
        if not atacan:
            return
        cerca = sorted((q for q in p.personas if not q.muerto and q.hostil and A.distancia(p, q) <= a["radio"]),
                       key=lambda q: A.distancia(p, q))
        for sombra in atacan:
            if sombra not in self.guardias:
                continue
            if not self.guardias or not self.vigente():
                return self.disipar()
            blanco = next((q for q in cerca if area.valido(p, q) and A.distancia(p, q) <= a["radio"]), None)
            if blanco is None:
                return
            p.son("trueno", xy=(blanco.x, blanco.y), ref=6, vol=.45)
            p.decir(tr("La sombra de {nombre} ataca a {enemigo}.").format(
                nombre=sombra["nombre"], enemigo=blanco.nombre), canal="combate")
            p._t_ultimo_ataque = p.t
            if sombra["lance"].pleno:
                p.danar_persona(blanco, blanco.salud, contacto_letal=True)
            else:
                p.danar_persona(blanco, sombra["lance"].fuerza(a["fuerza"]))
