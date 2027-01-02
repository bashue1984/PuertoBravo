"""Alianzas de combate. La sombra no necesita un segundo cuerpo mortal."""
import math
import random

from . import ciclo_vida as C, crisis_cotidianas as crisis, equipo_especial, hechiceros_npc as H, justicia_npc as J, magia
from . import necesidades_npc as N, nucleo_estado as NE, objetivos_area as area
from . import retransmisiones, trucos_armas as A, ultratumba as U
from .i18n import tr
from .subsistemas import Subsistema, registrar

AZAR = random.Random()


def _contacto(p):
    """Se puede conocer a un espíritu antes de la primera visita al Infierno."""
    e = U.estado(p)
    almas = e["almas"]
    opciones = [k for k, a in almas.items() if a.get("reino") == "infierno" and a.get("rebelde") is True
                and k != e.get("influencia_origen")
                and a.get("paso") == 0 and a.get("prefiere_paz") is False and not a.get("sellada")
                and not a.get("reformada") and a.get("acepta_pacto", True) is True]
    if opciones:
        clave = AZAR.choice(opciones)
        almas[clave]["acepta_pacto"] = True
        return clave
    # No sustituir a quien se ha negado, se ha reconciliado o ya ha cruzado al Cielo.
    if e.get("abierto") or "pacto:nebral" in almas or len(almas) >= U.capacidad(e):
        return None
    almas["pacto:nebral"] = dict(nombre="Nébral", zona="aurora", reino="infierno", paso=0,
                                  rebelde=True, prefiere_paz=False, acepta_pacto=True)
    return "pacto:nebral"


def _calle(p):
    return (N.activo(p) and p.cfg["influencias_hostiles"] and not p.interior and not p.j.veh
            and not getattr(p, "_combate_interior", None) and not p.mision and not p.jus_preso()
            and area.permitido(p) and not retransmisiones.fuera_de_vista(p)
            and p.sis.salud_social.puede_combatir())


def _agresor(p, q):
    return (q in p.personas and q.activo and not getattr(q, "provocado", False)
            and not getattr(q, "plaga_criminal", None) and not getattr(q, "veh", None)
            and not getattr(q, "crisis_cotidiana", None) and q.estado != "huye"
            and not J.reformado(p, q) and area.valido(p, q) and p.sis.salud_social.puede_combatir(q))


def _alcance(p, q, blanco, radio):
    return (math.dist(A.posicion(p, q), A.posicion(p, blanco)) <= radio
            and J.linea_visible(p, q, blanco))


def _vecino(p, q):
    """Solo adultos de la calle, fuera de misiones, relaciones y cuidados."""
    if (q.tipo != "civil" or q.tag or q.hostil or not N.humano(q) or N.oculto(p, q) or not q.activo
            or getattr(q, "mapa", p.mundo.id) != p.mundo.id or NE.estate(p, q) or not NE.anonimo(q.nombre)
            or p._va_contigo(q) or NE.pareja_penal(p, q)
            or any(getattr(q, k, None) for k in ("veh", "de_mision", "rehen", "protegido", "invencible",
                                                "inmortal", "_familia_id", "_vida_social_id", "conocido",
                                                "crisis_cotidiana", "inconsciente", "dormido", "reducido", "ko",
                                                "puesto", "inofensivo", "deportivo", "caida_cotidiana", "prision_id"))
            or J.sometido(p, q) or equipo_especial.incapacitado(p, q)):
        return False
    ficha = getattr(q, "ficha", None) or {}
    c = getattr(q, "ciclo_vida", None) or {}
    return (not ficha.get("contacto_id") and not c.get("muerto") and not c.get("desaparecido")
            and all(type(n) in (int, float) and math.isfinite(n) and n >= limite
                    for n, limite in ((getattr(q, "edad", 18), 18), (ficha.get("edad", 18), 18),
                                      (c.get("edad_dias", 18 * C.ANIO), 18 * C.ANIO))))


def detener_enlace(p):
    """Al cambiar de escena sigue siendo posible hablar con el alma o despedirla."""
    e = U.consultar(p)
    clave = e.get("enlace_activo")
    a = e.get("almas", {}).get(clave)
    if not a or a["reino"] != "enlace":
        return
    if a["enlace"] == "posesion":
        crisis.liberar_enlace(p, clave)
    a["enlace"] = "vinculo"
    a.pop("duracion_enlace", None)
    a.pop("espera_enlace", None)


def _paso_enlace(p, minutos, dt):
    e = U.consultar(p)
    a = e.get("almas", {}).get(e["enlace_activo"])
    if not a or a.get("reino") != "enlace":
        e.pop("enlace_activo")
        return
    if a.get("enlace") == "vinculo":
        return
    if not _calle(p) or dt <= 0 and minutos > 0:
        return detener_enlace(p)
    if dt <= 0 or a["enlace"] != "ataque":
        return
    ficha = magia.ficha(p, magia.GUARDIA)
    a["duracion_enlace"] -= dt
    if not ficha or a["duracion_enlace"] <= 0:
        return detener_enlace(p)
    a["espera_enlace"] -= dt
    if a["espera_enlace"] <= 0:
        a["espera_enlace"] = ficha["intervalo"]
        p.son("trueno", xy=p.pos(), ref=6, vol=.45)
        p.decir(a["nombre"] + ". " + U.aviso("espiritual"), canal="combate")
        # Es una influencia sin impacto físico. No sortear hemorragias ni heridas de extremidades.
        p.danar_jugador(ficha["fuerza"], None)


@registrar
class Pactos(Subsistema):
    nombre = "hechiceros_npc"

    def __init__(self, p):
        super().__init__(p)
        self.aliados = {}

    def conectar(self, eventos):
        eventos.escuchar("tiempo", self.paso)
        for nombre in ("antes_cambiar_mapa", "antes_cambiar_vista_actor", "espiritu_entrando", "viaje_temporal_preparar"):
            eventos.escuchar(nombre, self.disipar)

    def disipar(self, **datos):
        self.aliados.clear()
        detener_enlace(self.p)

    def elegir(self, q, hechicero=None):
        p = self.p
        if not _calle(p) or not _agresor(p, q):
            return False
        c = C.cuerpo(p, q)
        if "maldad_voluntaria" in c:
            return H.maldad_voluntaria(p, q)
        d = c["maldad_voluntaria"] = dict(v=1, cuerpo=c["id"], intencion="causar_dano")
        if (AZAR.randrange(4) == 0 if hechicero is None else hechicero) and magia.ficha(p, magia.GUARDIA):
            clave = _contacto(p)
            if clave:
                d.update(contacto=clave, hechizo=magia.GUARDIA)
        return True

    def considerar(self, q, dt):
        """Solo después de que la IA decida atacar y compruebe la visibilidad."""
        p = self.p
        if dt <= 0 or q.tipo not in ("banda", "enemigo") or q.tag:
            return
        d = H.decision(p, q)
        if not d:
            if not self.elegir(q):
                return
            d = H.decision(p, q)
        if not H.es_hechicero(p, q) or not _calle(p):
            return
        if d.get("espera", 0.) > 0:
            d["espera"] = max(0., d["espera"] - dt)
            return
        clave = d["contacto"]
        a = magia.ficha(p, magia.GUARDIA)
        if (not a or clave in self.aliados or clave == U.consultar(p).get("influencia_origen")
                or len(self.aliados) >= a["maximo"] or not _agresor(p, q)
                or not _alcance(p, q, p.j, a["radio"])):
            return
        alma = U.consultar(p)["almas"][clave]
        d["espera"] = a["duracion"] + a["cadencia"]
        self.aliados[clave] = dict(autor=q, alma=alma, vida=a["duracion"], espera=a["intervalo"], jugador=False)
        p.son("trueno", xy=(q.x, q.y), ref=8, vol=.6)
        p.decir(tr("{mago} invoca a {alma} del Infierno. Han pactado atacar juntos.").format(
            mago=q.nombre, alma=alma["nombre"]), canal="combate")

    def _golpe(self, s, a):
        p, q = self.p, s["autor"]
        blanco = p.j
        if not s["jugador"]:
            candidatos = (o for o in p.personas if o is not q and o.dist(q.x, q.y) <= a["radio"]
                          and _vecino(p, o) and _alcance(p, q, o, a["radio"]))
            blanco = min(candidatos, key=lambda o: o.dist(q.x, q.y), default=p.j)
        if not _alcance(p, q, blanco, a["radio"]):
            return
        s["jugador"] = blanco is not p.j
        nombre = s["alma"]["nombre"]
        p.son("trueno", xy=A.posicion(p, blanco)[:2], ref=6, vol=.45)
        if blanco is p.j:
            p.decir(tr("{alma} te ataca por orden de {mago}.").format(alma=nombre, mago=q.nombre), canal="combate")
            p.danar_jugador(a["fuerza"], (q.x, q.y), atacante=q)
        else:
            p.decir(tr("{alma} ataca a {victima} por orden de {mago}.").format(
                alma=nombre, victima=blanco.nombre, mago=q.nombre), canal="combate")
            p.herir_por_otro(blanco, a["fuerza"], q)

    def paso(self, minutos, dt=0.):
        if U.consultar(self.p).get("enlace_activo"):
            _paso_enlace(self.p, minutos, dt)
        if not self.aliados:
            return
        p = self.p
        if not _calle(p) or dt <= 0 and minutos > 0:
            return self.disipar()
        if dt <= 0:
            return
        a = magia.ficha(p, magia.GUARDIA)
        for clave, s in tuple(self.aliados.items()):
            if clave not in self.aliados or not _calle(p):
                return self.disipar()
            q = s["autor"]
            s["vida"] -= dt
            if (not a or s["vida"] <= 0 or not _agresor(p, q) or not H.es_hechicero(p, q)
                    or H.decision(p, q)["contacto"] != clave or U.consultar(p)["almas"][clave] is not s["alma"]):
                del self.aliados[clave]
                p.decir(tr("{alma} se retira al romperse la invocación.").format(alma=s["alma"]["nombre"]), canal="combate")
                continue
            s["espera"] -= dt
            if s["espera"] <= 0:
                s["espera"] = a["intervalo"]
                self._golpe(s, a)
