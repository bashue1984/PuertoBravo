"""Represalias de una banda en solitario, al margen de las conquistas del barrio."""
import copy

from . import gente, guerras_persistentes as GP, nucleo_estado, pacifismo, partida_local, trucos_conflictos
from . import necesidades_npc
from .guerra import aj
from .entidades import Persona
from .estado_infancia import activa as infancia
from .i18n import tr
from .subsistemas import registrar, Subsistema


@registrar
class GuerraMundial(Subsistema):
    nombre = "guerra_mundial"

    def __init__(self, p):
        super().__init__(p)
        self.golpes = {}
        self.frentes = {}
        self.jugador = self.escena = None
        self.reagrupar = 0.

    def activa(self):
        p = self.p
        return (p.cfg["guerra_mundial"] and partida_local.local(p) and not pacifismo.activo(p)
                and not infancia(p))

    def _propia(self, banda):
        return banda == self.j.banda_nombre or self.p.sis.banda_ajena.es_mia(banda)

    @staticmethod
    def _acelerar(tandas):
        # Adelantar un combatiente de la última tanda sin aumentar el censo.
        if len(tandas) > 1 and tandas[0] < 60:
            tandas[0] += 1
            tandas[-1] -= 1
            if not tandas[-1]:
                tandas.pop()

    def golpe(self, q, *, recoleccion=False):
        """El fuego cruzado no inicia guerras. Recolectar cuenta como dos provocaciones."""
        p = self.p
        refuerzo = getattr(q, "tag", None) == "guerra_mundial"
        if (not self.activa() or (refuerzo and not recoleccion)
                or getattr(p, "_cm_autor_npc", None) is not None or getattr(p, "_riesgo_sin_testigo", False)
                or getattr(q, "inofensivo", False) or getattr(q, "deportivo", False)
                or getattr(q, "id_red", None) is not None or nucleo_estado.miembro(p, q)):
            return
        banda = trucos_conflictos._banda(p, q)
        if not banda or self._propia(banda):
            return
        if self.jugador is not self.j:
            self.terminar()
            self.jugador = self.j
        if banda in self.frentes:
            if recoleccion:
                self._acelerar(self.frentes[banda]["tandas"])
            return
        if refuerzo:
            return  # Un caído de una guerra terminada no crea otra reserva.
        golpes = [t for t in self.golpes.get(banda, ()) if 0 <= p.t - t < aj("ventana_bajas")]
        golpes.extend([p.t] * (2 if recoleccion else 1))
        if len(golpes) < max(2, int(aj("bajas_para_empezar"))):
            self.golpes[banda] = golpes
            return
        self.golpes.pop(banda, None)
        # No hay censo finito de peatones. Se moviliza una sola reserva por banda
        # y se descuenta cada tanda al salir, aunque luego el jugador cambie de mapa.
        base = max(1, min(40, int(aj("oleada_base"))))
        tandas = [base + i for i in range(max(1, min(20, int(aj("oleadas")))))]
        if recoleccion:
            self._acelerar(tandas)
        self.frentes[banda] = dict(tandas=tandas, vivos=[], oleada=0)
        p.son("evento", cat="interfaz")
        p.decir(tr("Guerra mundial. {banda} irá a por ti hasta que caigas o no le quede nadie.").format(banda=banda))

    def _reforzar(self, banda, frente):
        p = self.p
        n = frente["tandas"].pop(0)
        frente["oleada"] += 1
        tipos, _ = gente.tipos_de_banda(banda)
        for i in range(n):
            clase = tipos[-1 if i == 0 else 0] if tipos else ""
            grupo = p._grupo_guerra(clase, banda, frente["oleada"])
            q = p._crear_enemigo(grupo, *p.pos())
            q.tag, q.banda, q.activo = "guerra_mundial", banda, True
            frente["vivos"].append(q)
        p.son("evento", cat="interfaz")
        p.decir(tr("{banda} envía refuerzos. Quedan {n} combatientes.").format(
            banda=banda, n=n + sum(frente["tandas"])), canal="combate")

    def _retirar(self, frente):
        p = self.p
        for q in frente["vivos"]:
            if q.muerto or nucleo_estado.miembro(p, q):
                continue
            if q in p.personas:
                p.personas.remove(q)
            if p.objetivo is q:
                p.objetivo = None
            if getattr(q, "canal", None) is not None:
                q.canal.parar()

    def terminar(self):
        for frente in self.frentes.values():
            self._retirar(frente)
        self.frentes.clear()
        self.golpes.clear()
        self.jugador = self.escena = None
        self.reagrupar = 0.

    def perseguidores(self, escena=None):
        """Devuelve los mismos combatientes en la calle y dentro del recinto."""
        p = self.p
        if not self.frentes and not self.golpes:
            return []
        if self.jugador is not self.j or not self.activa():
            self.terminar()
            return []
        if not self.frentes or p.transicion or self.j.salud <= 0:
            return []
        mapa = escena.mundo if escena else p.mundo
        x, y = escena.xy if escena else p.pos()
        traslado = self.escena is not mapa
        self.escena = mapa
        activos = []
        for banda, frente in list(self.frentes.items()):
            if self._propia(banda):
                self._retirar(self.frentes.pop(banda))
                continue
            frente["vivos"] = [q for q in frente["vivos"] if not q.muerto and q.salud > 0
                               and not getattr(q, "desaparecido", False) and not nucleo_estado.miembro(p, q)]
            nueva = not frente["vivos"]
            if nueva:
                if not frente["tandas"]:
                    del self.frentes[banda]
                    p.son("notificacion", cat="interfaz")
                    p.decir(tr("Guerra mundial. A {banda} no le quedan combatientes.").format(banda=banda))
                    continue
                self._reforzar(banda, frente)
            for q in frente["vivos"]:
                if traslado or nueva or (not escena and (q not in p.personas or
                        (self.reagrupar <= 0 and q.dist(x, y) > 110))):
                    signo = 1 if len(activos) % 2 else -1
                    dx = 8 if escena else 26
                    dy = (5 if escena else 10) - 3 * ((len(activos) // 2) % 5)
                    q.x, q.y = mapa.punto_libre(x + signo * dx, y + dy)
                    q.t_disparo = max(.6, q.t_disparo)
                    q.mapa = mapa.id
                activos.append(q)
        return activos

    def paso(self, dt):
        if dt <= 0 or not (self.frentes or self.golpes):
            return
        self.reagrupar -= dt
        for q in self.perseguidores():
            if q not in self.p.personas:
                self.p.personas.append(q)
        if self.reagrupar <= 0:
            self.reagrupar = 1.

    def guardar(self):
        datos = {}
        if self.jugador is self.j and self.activa():
            for banda, frente in self.frentes.items():
                vivos = []
                for q in frente["vivos"]:
                    if q.muerto or q.salud <= 0 or nucleo_estado.miembro(self.p, q) or getattr(q, "desaparecido", False):
                        continue
                    ficha = {k: copy.deepcopy(getattr(q, k)) for k in GP._PERSONA if hasattr(q, k)}
                    ficha["cuerpo"] = necesidades_npc.guardar_persona(q)
                    vivos.append(ficha)
                datos[banda] = dict(tandas=list(frente["tandas"]), vivos=vivos, oleada=frente["oleada"])
        return datos

    def cargar(self, datos):
        self.terminar()
        if not isinstance(datos, dict) or not datos or not self.activa():
            return
        self.jugador = self.j
        for banda, frente in datos.items():
            if not isinstance(banda, str) or not banda.strip() or not isinstance(frente, dict) or self._propia(banda):
                continue
            tandas, filas, k = frente.get("tandas"), frente.get("vivos"), frente.get("oleada")
            if (not isinstance(tandas, list) or type(k) is not int or k < 0 or k + len(tandas) > 20
                    or not all(type(n) is int and 1 <= n <= 60 for n in tandas)
                    or not isinstance(filas, list) or len(filas) > 60):
                continue
            vivos = []
            for fila in filas:
                if (not isinstance(fila, dict) or not isinstance(fila.get("nombre"), str)
                        or not isinstance(fila.get("cuerpo"), dict) or fila.get("banda") != banda
                        or fila.get("tipo") != "enemigo" or not isinstance(fila.get("arma"), str)
                        or fila["arma"] not in self.p.armas_d or not GP._simple(fila)
                        or not all(GP._numero(fila.get(a)) for a in ("salud", "t_disparo")) or fila["salud"] <= 0):
                    break
                q = Persona("enemigo", 0., 0., fila["nombre"])
                for campo in GP._PERSONA:
                    if campo in fila:
                        setattr(q, campo, copy.deepcopy(fila[campo]))
                necesidades_npc.cargar_persona(q, fila["cuerpo"])
                q.tag = "guerra_mundial"
                vivos.append(q)
            else:
                self.frentes[banda] = dict(tandas=list(tandas), vivos=vivos, oleada=k)
