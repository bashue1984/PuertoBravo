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
# Se comparte el fondo para que ayudar a cruzar nunca requiera expulsar a otra alma.
MAX_RECUERDOS = 600
MAX_GUIAS_PENDIENTES = 200


def con_trucos(p):
    return E.local(p) and p.trucos_marcada() and not p.trucos_motivo()


def puede(p):
    return (E.local(p) and not PE.activa(p) and not estado_infancia.activa(p)
            and not p.transicion and (E.en_espiritu(p) or con_trucos(p) and C.edad(p) >= 18))


def consultar(p):
    return E.datos(p).get("ultratumba", {})


def estado(p):
    return espiritu.estado(p).setdefault("ultratumba", {"almas": {}, "auxilios": 0})


def capacidad(e):
    """Reserva las visitas iniciales antes de que el jugador abra cada región."""
    return MAX_RECUERDOS - (0 if e.get("abierto") else len(ZONAS)) - (0 if e.get("balizas_aurora") else 2)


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
    # Cuando el daño se limitó a la enseñanza, puede ofrecerse a reparar ese vínculo.
    # No se condena por pertenecer a una comunidad o por no aceptar una oración.
    pacifico = (c.get("transmitio_doctrina") and not c.get("dano_deliberado")
                and c.get("postura_doctrina") in ("pacifista", "defensa"))
    alumno = pacifico and any(a.get("guia_doctrina") == c["id"] and a.get("reino") == "infierno"
                             for a in consultar(p).get("almas", {}).values())
    if pacifico and reino == "libre":
        if not alumno:
            # El maestro puede morir primero. Conservar solo su referencia hasta que exista el vínculo.
            pendientes = estado(p).setdefault("guias_pendientes", {})
            pendientes[c["id"]] = nombre or c.get("nombre") or tr("Un viajero")
            if len(pendientes) > MAX_GUIAS_PENDIENTES:
                del pendientes[next(iter(pendientes))]
            return
        reino = "infierno"
    if reino not in ("cielo", "infierno"):
        return
    e = estado(p)
    clave = "vida:" + str(c["id"])
    if clave in e["almas"]:
        return
    if len(e["almas"]) >= capacidad(e):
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
    if pacifico:
        lista[clave]["guia_pacifico"] = True
        e.get("guias_pendientes", {}).pop(c["id"], None)
    if pacifico and (reino == "infierno" or alumno):
        lista[clave].update(repara_ensenanza=True, rebelde=False, prefiere_paz=True)
    guia, origen = c.get("guia_doctrina"), c.get("origen_doctrina")
    if isinstance(guia, str) and guia and guia != c["id"] and isinstance(origen, str) and origen:
        lista[clave].update(guia_doctrina=guia, origen_doctrina=origen)
        if reino == "infierno":
            _ofrecer_reparacion(e, guia, lista[clave]["zona"])


def _ofrecer_reparacion(e, guia, zona):
    """Nunca retira a alguien del Cielo o de su nueva vida."""
    lista = e["almas"]
    clave = "vida:" + guia
    pendientes = e.get("guias_pendientes", {})
    if clave not in lista and guia in pendientes and len(lista) < capacidad(e):
        lista[clave] = dict(nombre=pendientes.pop(guia), zona=zona, reino="infierno",
                            paso=0, rebelde=False, prefiere_paz=True, guia_pacifico=True)
    a = lista.get(clave, {})
    if a.get("guia_pacifico") and a.get("reino") in ("cielo", "infierno"):
        a["repara_ensenanza"] = True


def _libre_para_auxilio(p, e, clave, a):
    """Las ayudas en curso y los vínculos con mortales tienen prioridad."""
    return (a.get("reino") == "infierno" and not a.get("paso") and not a.get("reformada")
            and not a.get("entregada") and not a.get("enlace") and not a.get("sellada")
            and clave not in (e.get("enlace_activo"), e.get("influencia_origen"))
            and clave not in p.sis.hechiceros_npc.aliados)


def oportunidades(p):
    """Un solo recorrido por ronda o menú. Cada guía atiende primero a su propio grupo."""
    e = consultar(p)
    if not E.local(p) or not e.get("abierto"):
        return {}
    ocupadas = {(getattr(q, "crisis_cotidiana", None) or {}).get("origen")
                for q in p.personas if not q.muerto and getattr(q, "crisis_cotidiana", None)}
    guias, alumnos, primero = [], {}, None
    for k, a in e.get("almas", {}).items():
        if k in ocupadas:
            continue
        if a.get("repara_ensenanza"):
            if a.get("decision") != "volver" and (a.get("reino") == "cielo" or _libre_para_auxilio(p, e, k, a)):
                guias.append(k)
        elif _libre_para_auxilio(p, e, k, a):
            primero = primero or k
            guia = a.get("guia_doctrina")
            if isinstance(guia, str) and guia:
                alumnos.setdefault("vida:" + guia, k)
    return {g: alumnos.get(g, primero) for g in guias} if primero else {}


def siguiente_rescate(p, clave):
    """Confirma de nuevo al actuar, incluso si el menú ha quedado abierto."""
    return oportunidades(p).get(clave, "")


def rescatar_en_cadena(p, clave, objetivo):
    """Actúan las almas, sin conceder karma, permisos de paso ni recompensas al protagonista."""
    if not objetivo or siguiente_rescate(p, clave) != objetivo:
        return ""
    e = consultar(p)
    a, b = e["almas"][clave], e["almas"][objetivo]
    rechazo = b.get("rebelde") or b.get("enemiga")
    b.update(paso=2, rebelde=False, enemiga=False, sellada=True, acepta_pacto=False)
    if rechazo:
        b.update(reino="custodia", entregada=True)
        texto = tr("{b} rechaza la ayuda. {a} confía su cuidado al Poder Soberano Oscuro.")
    else:
        b.update(reino="cielo", reformada=True, repara_ensenanza=True)
        texto = tr("{a} ofrece ayuda a {b}. {b} acepta, cruza al Cielo y podrá ayudar a otras almas.")
    mensaje = texto.format(a=a["nombre"], b=b["nombre"])
    a["karma_rescates"] = a.get("karma_rescates", 0) + 2
    if a["reino"] == "infierno":
        a.update(paso=2, reino="cielo", reformada=True, sellada=True,
                 enemiga=False, rebelde=False, acepta_pacto=False)
        mensaje += " " + tr("{a} gana dos puntos de karma y entra en el Cielo.").format(a=a["nombre"])
    e["auxilios"] = e.get("auxilios", 0) + 1
    noticias = e.setdefault("noticias_rescate", [])
    noticias.append(mensaje)
    del noticias[:-10]
    return mensaje


def _cadena(p, e):
    """Una intervención por avance del calendario. Ceder el turno permite nuevos voluntarios."""
    if (not E.local(p) or not e.get("abierto") or not e.get("almas")
            or e.get("dia_rescate") == p.dia or p.truco("dia_marmota")):
        return
    disponibles = []
    for clave, objetivo in oportunidades(p).items():
        a = e["almas"][clave]
        guia = e["almas"][objetivo].get("guia_doctrina")
        propio = guia and "vida:" + guia == clave
        disponibles.append((not propio, a.get("karma_rescates", 0), clave, objetivo))
    if disponibles:
        _, _, clave, objetivo = min(disponibles)
        if rescatar_en_cadena(p, clave, objetivo):
            e["dia_rescate"] = p.dia


def guia_en_infierno(p, clave):
    """El orden de llegada es libre. Solo cuentan las dos vidas que se conocieron."""
    almas = consultar(p).get("almas", {})
    a = almas.get(clave)
    if (not a or not clave.startswith("vida:") or a.get("reino") != "infierno"
            or a.get("reformada") or not a.get("origen_doctrina")):
        return
    ident = a.get("guia_doctrina")
    if isinstance(ident, str) and ident and clave != "vida:" + ident:
        guia = almas.get("vida:" + ident)
        if guia and guia.get("reino") == "infierno" and not guia.get("reformada"):
            return guia


def entrada(p, reino):
    if not puede(p) or reino not in ("cielo", "infierno"):
        return False
    return (reino == "infierno" or con_trucos(p) or K.destino(p) != "infierno"
            or consultar(p).get("reparacion", False))


def _activos(p):
    return [k for k, a in consultar(p).get("almas", {}).items()
            if a["reino"] == "infierno" and not a.get("sellada") and not a.get("paso")
            and not a.get("repara_ensenanza")]


def origen(p):
    e = consultar(p)
    opciones = [k for k in _activos(p)
                if k != e.get("influencia_origen") and k not in p.sis.hechiceros_npc.aliados]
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
            from . import charla
            charla.ficha(q).update(nombre=a["nombre"], apellido="", edad=18, presentado=True)
            if a.get("zona") == "aurora":
                q.ciclo_vida["especie"] = "aurora"
            p.personas.append(q)
            a.update(reino="mortal", cuerpo=q.ciclo_vida["id"])
            p.decir(tr("{n} ha vuelto a la vida y te saluda.").format(n=q.nombre))


def dia(p, dias):
    """Una sola prueba por avance del calendario, nunca un ataque por día saltado."""
    K.avanzar(p, dias)
    e = consultar(p)
    e.pop("influencia", None)
    e.pop("influencia_origen", None)
    if dias > 0:
        _cadena(p, e)
    if (not E.local(p) or not p.vida_realista() or not p.cfg["influencias_hostiles"]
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
    if clave := origen(p):
        e["influencia_origen"] = clave
    p.mv_estres(6 if clase == "emocional" else 3, fuente="peligro")
    p.decir(aviso(clase) + " " + tr("Puedes resistir desde Espíritu y reencarnación."))


def aviso(clase):
    if clase == "mental":
        return tr("Una voz hostil intenta confundirte.")
    if clase == "emocional":
        return tr("Una sombra intenta avivar tu ira.")
    return tr("Un espíritu intenta doblegar tu voluntad.")


def resistir(p):
    e = consultar(p)
    e.pop("influencia_origen", None)
    clase = e.pop("influencia", None)
    if clase:
        p.mv_estres(-6 if clase == "emocional" else -3, callar=True)
        p.decir(tr("Rezas las oraciones de la Estrella y recuperas la calma."), True)
