"""Los guardias que reaccionan al robo (versión 1.8.2). Opcional: con la opción «Los guardias reaccionan al robo» en no,
que es lo de serie, una misión de sigilo acaba como siempre al coger lo que vigilaban y los vigilantes se quedan dando
vueltas.

Con la opción en sí, en un paso de sigilo con algo que coger (pasos «sigilo» con «objeto» de las misiones), al cogerlo
los vigilantes que quedan se dan cuenta: suena la alarma, dejan su ronda y van a por ti, armados (el tipo de enemigo
«vigilante», o el que diga el paso en «guardias_clase»). El paso no se da por hecho hasta que les das esquinazo (te alejas
de todos los que siguen en pie lo que digan los datos) o no queda ninguno en pie. Mientras tanto, Tabulador dice cuántos
te persiguen y a qué distancia está el más cercano. Un paso con «reaccion»: false no reacciona nunca (para la historia
que lo necesite). Funciona también en un servidor en línea: los vigilantes son de tu misión.

Los números y las frases están en los datos (mejoras_foro.json: robo_guardias).
"""
from . import traje_sigilo_estado as TS
from .i18n import tr
import math

from .ajustes import Ajustes

AJ = Ajustes("robo_guardias", {
    "huida_metros": 45, "salud_pct": 100, "aviso_segundos": 5, "radio_aparecer": 4,
}, {
    "clase": ["vigilante"],
    "frases_alarma": [tr("¡Eh! ¡Que se lleva {objeto}! Suena una alarma y los vigilantes dejan su ronda: vienen a por ti. Aléjate {metros} metros de todos o acaba con ellos.")],
    "frases_cerca": [tr("Te persiguen {n}. El más cercano, a {metros} metros.")],
    "frases_escapas": [tr("Les has dado esquinazo: los vigilantes se quedan atrás, buscándote donde ya no estás.")],
    "frases_ninguno": [tr("No queda ningún vigilante en pie. Nadie te sigue.")],
}, cero=())


def activo(p):
    return bool(p.cfg["guardias_robo"])


class RoboGuardias:
    """Mixin de Partida."""

    def robo_reaccionar(self, ms, p):
        """Al coger el objeto de un paso de sigilo: si toca, los vigilantes pasan a ser enemigos que te persiguen. Devuelve
        True si el paso sigue (hay que huir o pelear)."""
        if TS.activo(self) or not activo(self) or p.get("reaccion") is False or not p.get("objeto") or not ms.get("guardias"):
            return False
        from .entidades import Persona          # noqa: F401  (los crea _crear_enemigo)
        clase = p.get("guardias_clase") or (AJ.lista("clase") or ["vigilante"])[0]
        perseg = []
        for g in ms["guardias"]:
            gx, gy = g["x"], g["y"]
            if not self.mundo.transitable(gx, gy):
                gx, gy = self.mundo.punto_libre(gx, gy)
            e = self._crear_enemigo({"clase": clase}, gx, gy)
            e.salud = e.salud * AJ("salud_pct") / 100.0
            e.salud_entera = e.salud
            e.vigilante_robo = True
            self.personas.append(e)
            ms["enemigos"].append(e)
            perseg.append(e)
        if not perseg:
            return False
        ms["guardias"] = []
        ms["robo"] = {"t_aviso": AJ("aviso_segundos"), "n": len(perseg)}
        self.j.stats["robos_vigilados"] = self.j.stats.get("robos_vigilados", 0) + 1
        x, y = self.pos()
        self.son("alarma_robo", xy=(x, y), vol=0.9)
        self.decir(AJ.frase("frases_alarma", objeto=self.txt(p["objeto"]), metros=AJ.entero("huida_metros")))
        if self.cfg["punteria"] == "completa":
            self.fijar(callar=True)
        return True

    def robo_perseguidores(self, ms):
        return [e for e in ms.get("enemigos", []) if getattr(e, "vigilante_robo", False) and not e.muerto and not getattr(e, "rendido", False)]

    def robo_paso(self, ms, p, x, y, dt):
        """Mientras te persiguen: el paso se da por hecho al darles esquinazo o al no quedar ninguno."""
        vivos = self.robo_perseguidores(ms)
        if not vivos:
            self._robo_fin(ms, AJ.frase("frases_ninguno"))
            return
        cerca = min(math.hypot(e.x - x, e.y - y) for e in vivos)
        if TS.activo(self) or cerca >= AJ("huida_metros"):
            for e in vivos:                                      # te han perdido: se vuelven a su puesto, fuera del juego
                if e in self.personas:
                    self.personas.remove(e)
                if e in ms["enemigos"]:
                    ms["enemigos"].remove(e)
            self._robo_fin(ms, AJ.frase("frases_escapas"))
            return
        r = ms["robo"]
        r["t_aviso"] = r.get("t_aviso", 0.0) - dt
        if len(vivos) != r.get("n"):
            r["n"] = len(vivos)
            r["t_aviso"] = 0.0
        if r["t_aviso"] <= 0:
            r["t_aviso"] = AJ("aviso_segundos")
            self.decir(self.robo_txt(ms))

    def robo_txt(self, ms):
        vivos = self.robo_perseguidores(ms)
        if not vivos:
            return ""
        x, y = self.pos()
        cerca = min(math.hypot(e.x - x, e.y - y) for e in vivos)
        return AJ.frase("frases_cerca", n=len(vivos), metros=int(cerca))

    def _robo_fin(self, ms, texto):
        ms.pop("robo", None)
        if texto:
            self.decir(texto)
        self._paso_hecho()
