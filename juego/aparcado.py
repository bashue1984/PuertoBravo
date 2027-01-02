"""Aparcar junto a la acera con Mayúsculas F al volante (partida.py). Opción «aparcar_acera» (Movimiento y conducción).

- Con maniobra, que es lo de serie: el coche pone el intermitente y va hasta el hueco en unos segundos, despacio. Si hay
  alguien en medio, espera; si no se quita, lo deja. Con cualquier flecha o el espacio vuelves a mandar tú.
- Al momento: el coche queda aparcado en cuanto lo pides.
- Con no, Mayúsculas F baja del vehículo, como la F.

Con un destino del GPS cerca, aparca en su acera, también si el GPS ya lo ha quitado al llegar; ese recuerdo caduca al rato
o al alejarte. Si te busca la policía, o si llevas un remolque o un tráiler, no se puede. Ya aparcado, el coche se queda
pegado a la acera hasta que aceleras: antes la conducción asistida lo devolvía sola al carril.

Los números y las frases están con los de los vehículos (evolucion.json, sección vehiculos_mas) y en el editor.
Subsistema p.sis.aparcado.
"""
import math

import pygame

from . import carretera
from . import mundo as M
from .i18n import tr
from .subsistemas import Subsistema, registrar
from .vehiculos_mas import AJ

MANDOS = (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_SPACE)
APARTARSE = (pygame.K_UP, pygame.K_DOWN, pygame.K_a, pygame.K_d)      # lo que saca al coche de su hueco, ya aparcado


@registrar
class Aparcado(Subsistema):
    nombre = "aparcado"

    def __init__(self, p):
        super().__init__(p)
        self.maniobra = None                                     # {"veh", "puntos", "dir", "vel", "lugar", "espera"}
        self._quieto = None                                      # el vehículo que ya está aparcado junto a la acera
        self._destino = None                                     # el último del GPS: ((x, y), nombre, mapa, cuándo)

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self._al_tiempo)

    # ------------------------------------------------------------------ el último destino
    def _al_tiempo(self, minutos, dt=0.0):
        p = self.p
        g = getattr(p, "gps", None)
        if g:
            self._destino = (tuple(g["dest"]), g.get("nombre"), g.get("mapa"), p.t)
        elif self._destino is not None:
            x, y = p.pos()
            (dx, dy), _, mapa, t = self._destino
            if mapa != p.mundo.id or p.t - t > AJ("aparcar_olvida_segundos") or math.hypot(dx - x, dy - y) > AJ("aparcar_olvida_metros"):
                self._destino = None
        if self.maniobra and p.j.veh is not self.maniobra["veh"]:
            self.maniobra = None
        if self._quieto is not None and p.j.veh is not self._quieto:
            self._quieto = None

    # ------------------------------------------------------------------ pedirlo
    def _no(self, frase):
        self.p.app.son("error")
        self.p.decir(AJ.frase(frase), True)
        return True

    def aparcar(self):
        """Mayúsculas F al volante. Devuelve False si la tecla no es suya: con la opción en no, baja del vehículo."""
        p, v, modo = self.p, self.p.j.veh, self.p.cfg["aparcar_acera"]
        if v is None or modo == "no":
            return False
        if self.maniobra:
            return True                                          # ya está en ello
        m = p.mundo
        if v.modelo.get("barco") or v.modelo.get("vuela") or not hasattr(m, "plaza_en") or getattr(m, "tipo", "") == "mar":
            return self._no("frases_aparcar_no")
        if p.j.estrellas > 0:
            return self._no("frases_aparcar_persecucion")
        if getattr(v, "remolque", None) is not None or carretera.es_trailer(v):
            return self._no("frases_aparcar_remolque")
        if abs(v.vel) > AJ("aparcar_vel"):
            return self._no("frases_aparcar_rapido")
        self._al_tiempo(0.0)                                     # el destino recién puesto, o el que ya no vale
        x, y, d, lugar = *m.plaza_en(v.x, v.y), None
        dest = self._destino
        if dest and dest[2] == m.id and math.hypot(dest[0][0] - v.x, dest[0][1] - v.y) <= AJ("aparcar_metros"):
            (x, y, d), lugar = m.plaza_en(*dest[0]), dest[1]
        hueco = self._hueco(x, y, d)
        if hueco is None:
            return self._no("frases_aparcar_lleno")
        p.son("intermitente", vol=0.5)
        v.vel = 0.0
        puntos = self._camino(v, hueco, d)
        metros = sum(math.dist(a, b) for a, b in zip([(v.x, v.y)] + puntos, puntos))
        mn = {"veh": v, "puntos": puntos, "dir": d, "lugar": lugar, "espera": 0.0, "vel": 0.0}
        if modo == "momento" or metros < 0.5:
            self._acabar(mn)
            return True
        mn["vel"] = metros / max(AJ("aparcar_maniobra_min"), min(AJ("aparcar_maniobra_max"), metros / AJ("aparcar_maniobra_vel")))
        self.maniobra = mn
        p.decir(AJ.frase("frases_aparcar_maniobra"), True)
        return True

    def _hueco(self, x, y, d):
        """La plaza (x, y) o, si hay otro vehículo, la siguiente libre a lo largo de la calle, a un lado y a otro."""
        p, v = self.p, self.p.j.veh
        dx, dy = M.DIRS[d % 4]
        paso = AJ("aparcar_hueco")
        for k in (0, 1, -1, 2, -2, 3, -3):
            hx, hy = x + dx * paso * k, y + dy * paso * k
            if not p.mundo.transitable(hx, hy):
                continue
            if all(o is v or o.muerto or o.dist(hx, hy) >= paso * 0.8 for o in p.vehiculos):
                return hx, hy
        return None

    def _camino(self, v, hueco, d):
        """Por dónde va el coche hasta el hueco: por las calles si está a la vuelta de la esquina, y entrando desde atrás."""
        m = self.p.mundo
        dx, dy = M.DIRS[d % 4]
        a_lo_largo = (hueco[0] - v.x) * dx + (hueco[1] - v.y) * dy
        puntos = []
        if m.via_cercana(v.x, v.y)[:2] != m.via_cercana(*hueco)[:2]:
            puntos = m.ruta(v.x, v.y, *hueco)[:-1]
        if puntos or abs(a_lo_largo) > 10.0:
            puntos.append((hueco[0] - dx * 8.0 - dy * 2.5, hueco[1] - dy * 8.0 + dx * 2.5))      # antes del hueco y algo metido en la calzada
        return puntos + [hueco]

    # ------------------------------------------------------------------ la maniobra, en cada fotograma
    def paso(self, v, dt, teclas):
        """conduccion.conducir: mueve el coche mientras aparca. True si este fotograma es de la maniobra."""
        mn = self.maniobra
        if mn is None or mn["veh"] is not v:
            return False
        p = self.p
        if any(k in teclas for k in MANDOS) or v.ardiendo >= 0 or p.j.estrellas > 0:
            return self._dejar("frases_aparcar_dejas")
        x0, y0 = v.x, v.y
        px, py = mn["puntos"][0]
        falta = math.hypot(px - x0, py - y0)
        ux, uy = ((px - x0) / falta, (py - y0) / falta) if falta > 0.01 else (0.0, 0.0)
        if falta > 0.3 and self._estorba(v, ux, uy, falta):
            v.vel = 0.0
            mn["espera"] += dt
            if mn["espera"] > AJ("aparcar_espera"):
                return self._dejar("frases_aparcar_estorbo")
        else:
            mn["espera"], ultimo = 0.0, len(mn["puntos"]) == 1
            v.vel = mn["vel"] * (max(0.35, min(1.0, falta / 4.0)) if ultimo else 1.0)
            av = min(falta, v.vel * dt)
            v.x, v.y = x0 + ux * av, y0 + uy * av
            quiere = mn["dir"] * 90.0 if ultimo else M.rumbo_a(ux, uy)
            v.rumbo = (v.rumbo + max(-120.0 * dt, min(120.0 * dt, M.norm180(quiere - v.rumbo)))) % 360.0
            v.dir = M.dir_de_rumbo(v.rumbo)
            if falta - av < 0.05:
                if ultimo:
                    self._acabar(mn)
                    return True
                mn["puntos"].pop(0)
        if v.canal:
            v.canal.tono(v.modelo["tono"] * (0.7 + v.vel / 25.0))
        if getattr(p, "rodadura", None):
            p.rodadura.volumen(min(0.3, v.vel / 50.0))
        p._sonar(v, dt)
        return True

    def _estorba(self, v, ux, uy, falta):
        """¿Hay alguien o un vehículo justo delante, en los metros que va a recorrer?"""
        p = self.p
        lejos = min(falta + 1.0, 4.5)
        for o in p.vehiculos:
            if o is not v and not o.muerto and abs(o.x - v.x) < 9 and abs(o.y - v.y) < 9 and not getattr(o, "volando", False):
                a, lat = (o.x - v.x) * ux + (o.y - v.y) * uy, abs((o.x - v.x) * uy - (o.y - v.y) * ux)
                if 0 < a < lejos + 1.5 and lat < 1.9:
                    return True
        for q in p.personas:
            if not q.muerto and abs(q.x - v.x) < 6 and abs(q.y - v.y) < 6:
                a, lat = (q.x - v.x) * ux + (q.y - v.y) * uy, abs((q.x - v.x) * uy - (q.y - v.y) * ux)
                if 1.0 < a < lejos and lat < 1.5:
                    return True
        return False

    def _dejar(self, frase):
        self.maniobra["veh"].vel = 0.0
        self.maniobra = None
        self.p.decir(AJ.frase(frase), True)
        return False

    def _acabar(self, mn):
        p, v = self.p, mn["veh"]
        self.maniobra = None
        v.x, v.y = mn["puntos"][-1]
        v.dir, v.rumbo, v.vel = mn["dir"], mn["dir"] * 90.0, 0.0
        self._quieto = v
        if p.gps and p.piloto_puesto():
            p.piloto_en_pausa = True                             # el piloto no lo saca del hueco: la Y sigue el viaje
        p.decir(AJ.frase("frases_aparcas_en", lugar=mn["lugar"]) if mn["lugar"] else AJ.frase("frases_aparcas"), True)

    def quieto(self, v, teclas):
        """¿Sigue aparcado junto a la acera? Entonces la conducción asistida no lo lleva al carril (conduccion.conducir)."""
        if self._quieto is not v:
            return False
        if v.vel or any(k in teclas for k in APARTARSE):
            self._quieto = None
            return False
        return True


def opciones(si_no, lista_p, D):
    """La opción, en Movimiento y conducción (opciones_mas.py)."""
    return [lista_p("aparcar_acera", tr("Aparcar junto a la acera con Mayúsculas F"),
                    {"maniobra": tr("sí, con su maniobra"), "momento": tr("sí, al momento"), "no": tr("no, Mayúsculas F baja del vehículo")},
                    tr("Al volante y con el vehículo parado, Mayúsculas F lo deja pegado a la acera, y sigues dentro. Si el sitio al que te llevaba el GPS está cerca, aparca "
                       "delante de él. Con su maniobra, que es lo de serie, tarda unos segundos: suena el intermitente, va despacio hasta el hueco y espera si hay alguien en medio; "
                       "con cualquier flecha o el espacio lo dejas. Al momento, queda aparcado enseguida. Si te busca la policía, o si llevas un remolque o un tráiler, no se puede."))]
