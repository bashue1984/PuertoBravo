"""Decisiones de la calle ante otras señales. Las de la tripulación son del jugador."""
import math

from . import asamblea_aurora, ciclo_vida as C, delitos_peatones, estres_personas, flota_visitantes, necesidades_npc as N
from . import nucleo_estado as NE, posesion_estado, retransmisiones, socorro_vial
from .i18n import tr
from . import karma_vidas


def bando(p):
    """La última acción cuenta. Sin orden en una partida antigua, un empate queda sin decidir."""
    a = asamblea_aurora._alianza(p)
    ultimo = a.get("bando")
    if ultimo in ("ayuda", "captura"):
        return ultimo
    saldo = len(a.get("rescatados", ())) - len(a.get("entregados", ()))
    return "ayuda" if saldo > 0 else "captura" if saldo < 0 else ""


def decidir(p, a, lado):
    cambio = bando(p) != lado
    a["bando"] = lado
    if cambio:
        p.sis.nucleo.coincidencia_alienigena()


def _libre(p, q):
    # Evita también al civil que ya está buscando una señal por encargo del jugador.
    if (q not in p.personas or q.tipo != "civil" or q.estado not in ("pasea", "quieto")
            or q.dist(*p.pos()) > 42 or not math.isfinite(q.x) or not math.isfinite(q.y)
            or not p.mundo.transitable(q.x, q.y) or p.mundo.superficie(q.x, q.y) == "agua"
            or posesion_estado.controlado(p, q) or not socorro_vial.disponible(p, q)
            or not N.disponible_para_servicio(p, q) or not delitos_peatones._libre(p, q)
            or getattr(q, "_aliado_alienigena", None) or getattr(q, "mision", None)
            or any(getattr(v, "conductor", None) is q for v in p.vehiculos)):
        return False
    ficha = getattr(q, "ficha", None) or {}
    for edad in (ficha.get("edad", 18), getattr(q, "edad", 18)):
        if not isinstance(edad, (float, int)) or not math.isfinite(edad) or edad < 18:
            return False
    origen = (getattr(q, "equipo_especial", None) or {}).get("id_fuente")
    socorro = p.sis.socorro.estado()
    if origen and any((socorro.get(i) or {}).get("civil") == origen for i in ("senal", "encargo")):
        return False
    c = C.cuerpo(p, q)
    return (not c.get("bando_alienigena") and C.adulto(p, c) and not NE.estate(p, c)
            and c["id"] != C.cuerpo(p)["id"])


def _resolver(p, q):
    # Los captores reciben la ubicación solo de quien ya disfruta con los delitos.
    lado = "captura" if estres_personas.actitud(p, q) == "disfruta" else "ayuda"
    C.cuerpo(p, q)["bando_alienigena"] = lado
    karma_vidas.registrar(p, q, "rescate" if lado == "ayuda" else "agresion")
    mensaje = (tr("{n} entrega a los captores humanos la posición del visitante de la Aurora.")
               if lado == "captura" else tr("{n} abre la cápsula y pone a salvo al visitante de la Aurora."))
    texto = mensaje.format(n=q.nombre)
    p.sis.socorro.avisar(texto, xy=(q.x, q.y))
    retransmisiones.emitir(p, texto, actores=(q,))
    p.sis.nucleo.coincidencia_alienigena(q)
    if lado == "ayuda":
        flota_visitantes.entregar(p, q)


def paso(p, dt):
    """Un aviso local con desenlace aplazado. No crea ni consume balizas, favores ni escoltas."""
    s = p.sis.nucleo
    if (p.j.comunidad.nucleo.get("alianza_alienigena", {}).get("aurora", {}).get("repatriacion")
            or not p.cfg["sucesos"] or p.mundo.tipo != "ciudad" or not p.sis.socorro.calle()
            or p.mision or p.trabajo or p.guerra or p.vuelo_alt() or p.caida):
        s._auxilio_visitante = None
        return
    if dt <= 0:
        return
    aviso = getattr(s, "_auxilio_visitante", None)
    if not aviso or aviso["mapa"] is not p.mundo:
        aviso = s._auxilio_visitante = dict(mapa=p.mundo, espera=60.)
    aviso["espera"] -= dt
    if aviso["espera"] > 0:
        return
    if "testigo" in aviso:
        q = aviso["testigo"]
        s._auxilio_visitante = None
        if _libre(p, q) and C.cuerpo(p, q) is aviso["cuerpo"] and q.dist(*aviso["xy"]) <= 10:
            _resolver(p, q)
        return
    q = next((a for a in sorted(p.personas, key=lambda a: a.dist(*p.pos())) if _libre(p, a)), None)
    if q is None:
        aviso["espera"] = 10.
        return
    aviso.update(testigo=q, cuerpo=C.cuerpo(p, q), xy=(q.x, q.y), espera=4.)
    p.sis.socorro.avisar(tr("Una cápsula de la Aurora pide auxilio cerca de {n}.").format(n=q.nombre),
                        xy=aviso["xy"])
