"""Vida tras la muerte. Las dos regiones son compartidas y ficticias."""
import random

from . import ciclo_vida as C, espiritu, espiritu_estado as E, nucleo_estado as NE
from . import karma_vidas as K, pacifismo, posesion_estado as PE, estado_infancia
from .entidades import Persona
from .i18n import tr

AZAR = random.Random()
ZONAS = ("cristiana", "musulmana", "judia", "hindu", "budista")
# La tradición de un lugar no es la religión de sus visitantes.
NOMBRES = ("Alba", "Joel", "Ana", "Iris", "Mario")
MAX_RECUERDOS = 60


def con_trucos(p):
    return E.local(p) and p.trucos_marcada() and not p.trucos_motivo()


def puede(p):
    return (E.local(p) and not PE.activa(p) and not estado_infancia.activa(p)
            and not p.transicion and (E.en_espiritu(p) or con_trucos(p) and C.edad(p) >= 18))


def consultar(p):
    return E.datos(p).get("ultratumba", {})


def estado(p):
    return espiritu.estado(p).setdefault("ultratumba", {"almas": {}, "auxilios": 0})


def inicializar(p):
    """Solo al entrar. Consultar el móvil nunca crea una vida ni revela un recuerdo."""
    e = estado(p)
    if not e.get("abierto"):
        rebeldes = AZAR.sample(range(len(ZONAS)), 2)
        for i, zona in enumerate(ZONAS):
            e["almas"]["eco:" + zona] = {"nombre": NOMBRES[i], "zona": zona, "reino": "infierno",
                                         "paso": 0, "rebelde": i in rebeldes, "prefiere_paz": AZAR.random() < .4}
        e["abierto"] = True
    return e


def aurora(p):
    """Una primera visita despierta ambas balizas, también en partidas anteriores."""
    e = consultar(p)
    if not puede(p) or not e.get("abierto") or e.get("balizas_aurora"):
        return
    for clave, nombre, reino in (("navegante", "Naira", "cielo"), ("guardia", "Orun", "infierno")):
        e["almas"]["aurora:" + clave] = dict(nombre=nombre, zona="aurora", reino=reino,
            paso=0, rebelde=False, prefiere_paz=reino == "cielo")
    e["balizas_aurora"] = True


def despedir(p, c, nombre=None):
    """Una copia mínima del difunto, sin devolverlo a sus antiguos contactos."""
    if (not E.local(p) or not c.get("muerto") or not c.get("id") or c.get("despedida")
            or NE.miembro(p, c) or c is (p.j.ciclo_vida or {}).get("jugador")):
        return
    reino = K.destino(p, c)
    if reino not in ("cielo", "infierno"):
        return
    e = estado(p)
    clave = "vida:" + str(c["id"])
    if clave in e["almas"]:
        return
    if len(e["almas"]) >= MAX_RECUERDOS:
        # Se retiran primero los recuerdos de quienes ya volvieron a nacer.
        anterior = next((k for k, v in e["almas"].items() if v["reino"] == "mortal"), None)
        if not anterior:
            return
        del e["almas"][anterior]
    c["despedida"] = True
    lista = e["almas"]
    lista[clave] = {"nombre": nombre or c.get("nombre") or tr("Un viajero"),
                    "zona": "aurora" if c.get("especie") == "aurora" else ZONAS[len(lista) % len(ZONAS)], "reino": reino,
                    "paso": 0, "rebelde": reino == "infierno" and K.riesgo(p, c) >= .5,
                    "prefiere_paz": AZAR.random() < .4}


def entrada(p, reino):
    if not puede(p) or reino not in ("cielo", "infierno"):
        return False
    return (reino == "infierno" or con_trucos(p) or K.destino(p) != "infierno"
            or consultar(p).get("reparacion", False))


def _activos(p):
    return [k for k, a in consultar(p).get("almas", {}).items()
            if a["reino"] == "infierno" and not a.get("sellada") and not a.get("paso")]


def origen(p):
    opciones = _activos(p)
    return AZAR.choice(opciones) if opciones else None


def influye(p, clave):
    return clave in _activos(p) if clave else presion(p) > 0


def presion(p):
    """Las influencias ambientales disminuyen de forma permanente con cada rescate."""
    e = consultar(p)
    if not e.get("abierto"):
        return 1.
    return min(1., len(_activos(p)) / len(ZONAS))


def auxilio(p, clave, accion):
    """Cada paso debe corresponder a la misma petición aún sin resolver."""
    if not puede(p):
        return ""
    e = consultar(p)
    a = e.get("almas", {}).get(clave)
    if not a or a["reino"] != "infierno":
        return ""
    if accion == "proteger" and a.get("enemiga"):
        a.update(enemiga=False, rebelde=False, sellada=True)
        return tr("Rompes el vínculo de la sombra con los mortales. El espíritu deja de atacarte y escucha.")
    if accion == "perdonar" and a.get("enemiga"):
        a.update(enemiga=False, rebelde=False)
        return tr("No devuelves el golpe. El espíritu baja la guardia y acepta hablar.")
    if a.get("enemiga"):
        return ""
    if a["paso"] == 0 and accion == "escuchar":
        if a["rebelde"] and not pacifismo.activo(p):
            a["enemiga"] = True
            if not con_trucos(p):
                e["amparo"] = max(0, e.get("amparo", 0) - 1)
            return tr("{n} te ataca y se vuelve hostil. Puedes protegerte o responder sin violencia.").format(n=a["nombre"])
        a["paso"] = 1
        return tr("Compartes el peso del castigo. {n} deja de enviar órdenes a los vivos.").format(n=a["nombre"])
    if a["paso"] == 1 and accion == "guiar":
        a.update(paso=2, reino="cielo", reformada=True)
        e["auxilios"] += 1
        if K.destino(p) == "infierno":
            e["reparacion"] = True
        K.registrar(p, acto="rescate")
        return tr("{n} decide reparar el daño y cruza al Cielo. Tu karma mejora. Podéis encontraros allí.").format(n=a["nombre"])
    return ""


def ofrecer_vida(p, clave):
    if not puede(p):
        return ""
    a = consultar(p).get("almas", {}).get(clave)
    if not a or a["reino"] != "cielo" or a.get("decision"):
        return ""
    if a.get("prefiere_paz"):
        a["decision"] = "quedarse"
        return tr("{n} prefiere quedarse en el Cielo para recibir a quienes llegan.").format(n=a["nombre"])
    a.update(reino="espera", decision="volver")
    consultar(p)["retornos"] = True
    return tr("{n} elige otra vida y volverá como adulto en la próxima calle segura.").format(n=a["nombre"])


def retornos(p):
    if (not E.local(p) or p.interior or p.j.veh or p.transicion or getattr(p, "_combate_interior", None)
            or PE.activa(p) or estado_infancia.en_curso(p) or p.jus_preso()
            or getattr(p.mundo, "tipo", "") in ("mar", "aire") or not p.mundo.transitable(*p.pos())):
        return
    consultar(p).pop("retornos", None)
    for a in consultar(p).get("almas", {}).values():
        if a["reino"] == "espera":
            q = Persona("civil", *p.pos(), a["nombre"])
            q.ciclo_vida = C.nuevo_cuerpo(p, 18)
            if a.get("zona") == "aurora":
                q.ciclo_vida["especie"] = "aurora"
            p.personas.append(q)
            a.update(reino="mortal", cuerpo=q.ciclo_vida["id"])
            p.decir(tr("{n} ha vuelto a la vida y te saluda.").format(n=q.nombre))


def dia(p, dias):
    """Una sola prueba por avance del calendario, nunca un ataque por día saltado."""
    K.avanzar(p, dias)
    e = consultar(p)
    if e.get("influencia"):
        e.pop("influencia")
    if (not p.vida_realista() or not p.cfg["influencias_hostiles"] or con_trucos(p)
            or E.en_espiritu(p) or PE.activa(p) or estado_infancia.activa(p) or pacifismo.activo(p)):
        return
    riesgo = K.riesgo(p) * presion(p)
    if not riesgo or AZAR.random() >= .25 * riesgo:
        return
    e = estado(p)
    if e.get("amparo", 0) > 0:
        e["amparo"] -= 1
        p.decir(tr("Tu recuerdo del Cielo disipa una influencia hostil."))
        return
    clase = AZAR.choice(("mental", "emocional", "espiritual"))
    e["influencia"] = clase
    p.mv_estres(6 if clase == "emocional" else 3, fuente="peligro")
    p.decir(aviso(clase) + " " + tr("Puedes resistir desde Espíritu y reencarnación."))


def aviso(clase):
    if clase == "mental":
        return tr("Una voz hostil intenta confundirte.")
    if clase == "emocional":
        return tr("Una sombra intenta avivar tu ira.")
    return tr("Un espíritu intenta doblegar tu voluntad.")


def resistir(p):
    clase = consultar(p).pop("influencia", None)
    if clase:
        p.mv_estres(-6 if clase == "emocional" else -3, callar=True)
        p.decir(tr("Rezas las oraciones de la Estrella y recuperas la calma."), True)
