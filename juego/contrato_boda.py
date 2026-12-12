"""El contrato prematrimonial y el juicio del divorcio (1.8.6, foro 1112). Dos opciones, en Opciones, Vida, reputación y
consecuencias, que dependen de «Separación y divorcio realistas»:

- «Contrato prematrimonial» (azar, que es lo de serie; siempre; o no). Al prometeros, a veces tu pareja (o su familia)
  quiere firmar un contrato antes de la boda: el régimen económico, una cantidad que le pagarías si os divorciáis, si
  habría pensión y una cláusula por si la separación es por una infidelidad tuya. Lo que pide sale al azar, y cada
  persona es más o menos dura. Puedes firmarlo, negociarlo (con un abogado que lo revise, mejor), o negarte: a veces
  acepta casarse sin contrato, a veces no hay boda sin él, y a veces rompe el compromiso. También puedes proponerlo tú,
  y tu pareja lo acepta, te pide algo a cambio o se lo toma mal y no quiere oír hablar de boda unos días.
  Al divorciaros, lo firmado manda: el reparto sale según el contrato. Pero en un divorcio contencioso tu pareja puede
  impugnarlo, y entonces se decide en un juicio.
- «Juicio en el divorcio contencioso» (sí, de serie). Sin contrato, o impugnado, un divorcio contencioso no se firma sin
  más: hay un juicio en los juzgados en el que te defiendes por partes (tu declaración, las pruebas y la oferta de
  última hora de la otra parte), y lo que salga sube o baja lo que se lleva tu pareja. Si no vas, se dicta sin ti.

Lo de cada pareja va en su relación (r["contrato"], r["sep"]["juicio"]), así que se guarda con la partida; una partida
anterior carga sin nada. Los números y las frases, en mejoras_foro.json (sección contrato_boda) y en el editor.
Para protagonistas de los dos sexos y parejas de cualquier sexo: nada depende de quién es quién.
"""
from .i18n import tr
import random

from . import divorcio
from .ajustes import Ajustes

AJ = Ajustes("contrato_boda", {
    "prob_propone": 45, "prob_familia": 35, "prob_regimen_serie": 30, "prob_suma": 60, "suma_pct_min": 5, "suma_pct_max": 30, "suma_min": 2000,
    "prob_pension": 40, "prob_infiel": 50, "infiel_pct": 20, "afinidad_firma": 5,
    "negociar_prob": 50, "negociar_afinidad": 60, "negociar_intentos": 2, "negociar_enfado": 25, "afinidad_fallo": 5,
    "abogado_revisar": 400, "abogado_bonus": 25,
    "negarse_bloquea": 35, "negarse_rompe": 20, "afinidad_rompe": 20, "convencer_prob": 25,
    "proponer_acepta": 55, "proponer_ofende": 40, "ofendido_dias": 5, "afinidad_ofende": 8,
    "impugnar_prob": 20,
    "juicio_prob": 50, "juicio_paso_pct": 15, "juicio_infiel_pena": 15, "juicio_min_pct": 30, "juicio_max_pct": 200,
}, {
    "frases_propone_pareja": [tr("{n} te coge de la mano y baja la voz: antes de la boda quiere que firméis un contrato prematrimonial. «No es por desconfianza; es por si un día las cosas salen mal.» Está en su ficha.")],
    "frases_propone_familia": [tr("{n} te cuenta, con algo de apuro, que en su familia insisten: sin un contrato prematrimonial firmado no ven bien la boda. Está en su ficha.")],
    "frases_firmado": [tr("Firmáis el contrato ante notario: una firma, la otra, y dos sellos. Ya está hecho.")],
    "frases_negocia_ok": [tr("{n} se lo piensa un momento y asiente: «Vale, eso lo quitamos.»")],
    "frases_negocia_nada": [tr("{n} niega con la cabeza: «Más ya no puedo ceder.»")],
    "frases_negocia_mal": [tr("{n} no se mueve ni un milímetro: «Esto es lo que hay.»")],
    "frases_enfado": [tr("A {n} le sienta fatal tanto regateo: «Si no te fías de mí, no hay boda. O firmas el contrato tal como está, o no nos casamos.»")],
    "frases_revisado": [tr("{abogado} lee el contrato despacio y te marca con lápiz lo que se puede pelear. Ahora negociarás con más argumentos.")],
    "frases_negarse_acepta": [tr("{n} no dice nada durante un rato. Al final suspira: «Está bien. Nos casamos sin contrato.»")],
    "frases_negarse_bloquea": [tr("{n} se cruza de brazos: «Sin contrato no hay boda.» Hasta que firmes, no os casáis.")],
    "frases_negarse_rompe": [tr("{n} se quita el anillo despacio y te lo deja en la mano: «Si no puedes firmar esto, es que no estamos en el mismo sitio.» Seguís juntos, pero ya no estáis prometidos.")],
    "frases_convencer_ok": [tr("Esta vez {n} te escucha hasta el final. «Vale. Sin papeles. Pero que no me arrepienta.» Os casaréis sin contrato.")],
    "frases_convencer_mal": [tr("{n} no cede: «Ya te lo dije. Sin contrato, no.»")],
    "frases_propones_acepta": [tr("{n} lo lee en silencio y luego sonríe: «Me parece justo.» Lo firmáis ante notario.")],
    "frases_propones_contra": [tr("{n} lo lee y te lo devuelve: «Lo firmo, pero con mis condiciones.» Te propone el suyo.")],
    "frases_propones_ofende": [tr("A {n} se le cambia la cara: «¿De verdad piensas ya en divorciarte?» Se va a dar una vuelta sin ti, y durante unos días no quiere oír hablar de boda.")],
    "frases_impugna": [tr("El abogado de {n} ha impugnado vuestro contrato prematrimonial: dice que se firmó con prisas y sin entenderlo. Se decidirá en un juicio, en {juzgado}.")],
    "frases_juicio_listo": [tr("Tu divorcio con {n} va a juicio: os veis en {juzgado} antes de {dias} días. Si no vas a defenderte, se dictará sin ti.")],
    "frases_juicio_acusa": [tr("El abogado de {n} se levanta: dice que durante el matrimonio te quedaste con lo que era de los dos, y pide más de lo que le toca."),
                            tr("El abogado de {n} habla de lo que {n} dejó por ti, de los años y del esfuerzo, y pide una compensación.")],
    "frases_juicio_acusa_infiel": [tr("El abogado de {n} empieza por la infidelidad: dice que la culpa de todo es tuya, y que tiene que pagarse.")],
    "frases_juicio_bien": [tr("La jueza toma nota y asiente: eso ha contado a tu favor."), tr("El juez escucha con atención. Ha salido bien.")],
    "frases_juicio_mal": [tr("La jueza frunce el ceño: eso no te ha ayudado nada."), tr("El juez interrumpe y te corta. Ha salido mal.")],
    "frases_sentencia_buena": [tr("Golpe de mazo. La sentencia te da la razón en buena parte: {n} se llevará menos de lo que pedía.")],
    "frases_sentencia_mala": [tr("Golpe de mazo. La sentencia le da la razón a {n}: se llevará más de lo que te tocaba.")],
    "frases_sentencia_igual": [tr("Golpe de mazo. La sentencia queda en lo justo: ni más ni menos de lo que os tocaba.")],
}, cero=("prob_propone", "prob_familia", "prob_regimen_serie", "prob_suma", "prob_pension", "prob_infiel", "infiel_pct", "afinidad_firma", "negociar_enfado",
         "afinidad_fallo", "abogado_revisar", "abogado_bonus", "negarse_bloquea", "negarse_rompe", "afinidad_rompe", "convencer_prob", "proponer_ofende",
         "afinidad_ofende", "impugnar_prob", "juicio_paso_pct", "juicio_infiel_pena", "suma_pct_min", "suma_min"))

# fases del contrato: nada (nadie lo pide), propuesto (tu pareja lo pide y está por decidir), bloqueo (sin firmarlo no hay
# boda), ofendido (le propusiste uno y se lo tomó mal: unos días sin boda), sin (os casáis sin contrato), firmado
FASES = ("nada", "propuesto", "bloqueo", "ofendido", "sin", "firmado")


def _n(v, serie=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float(serie)


def contrato_activo(p):
    return p.cfg["contrato_boda"] != "no" and divorcio.activo(p)


def juicio_activo(p):
    return bool(p.cfg["juicio_divorcio"]) and divorcio.activo(p)


def _patrimonio(p):
    return max(0, int(p.j.dinero + p.j.banco))


def _redondo(euros):
    euros = int(euros)
    return euros if euros < 1000 else int(round(euros / 100.0)) * 100


def generar(p, quien, rng=random):
    """Lo que pide tu pareja (o su familia), al azar: régimen, cantidad, pensión y cláusula de infidelidad."""
    dureza = rng.random()
    serie = divorcio.regimen_serie()
    otros = [x["id"] for x in divorcio.REGIMENES if x["id"] != serie] or [serie]
    regimen = serie if rng.random() * 100 < AJ("prob_regimen_serie") else rng.choice(otros)
    suma = 0
    if rng.random() * 100 < AJ("prob_suma") * (0.5 + dureza):
        pct = AJ("suma_pct_min") + (AJ("suma_pct_max") - AJ("suma_pct_min")) * dureza
        suma = _redondo(max(AJ("suma_min"), _patrimonio(p) * pct / 100.0))
    return {"fase": "propuesto", "quien": quien, "regimen": regimen, "suma": suma,
            "pension": rng.random() * 100 < AJ("prob_pension") * (0.5 + dureza),
            "infiel": rng.random() * 100 < AJ("prob_infiel"), "dureza": round(dureza, 3), "intentos": 0, "revisado": False}


def contrato(p, pid, rng=random, hablar=True):
    """El contrato de una pareja prometida: si aún no se ha decidido nada en este compromiso, se echa a suertes si tu pareja
    lo pide. Devuelve el diccionario (o None si no hay compromiso o la opción está apagada)."""
    r = p.j.relaciones.get(pid)
    if not contrato_activo(p) or not isinstance(r, dict) or r.get("compromiso") not in ("prometidos", "casados"):
        return None
    c = r.get("contrato")
    if r.get("compromiso") == "casados":
        return c if isinstance(c, dict) else None
    if isinstance(c, dict) and c.get("compromiso_dia") == r.get("compromiso_dia"):
        if c.get("fase") == "ofendido" and p.dia >= int(_n(c.get("hasta"), p.dia)):
            c["fase"] = "nada"
        return c
    pide = p.cfg["contrato_boda"] == "siempre" or rng.random() * 100 < AJ("prob_propone")
    if pide:
        quien = "familia" if rng.random() * 100 < AJ("prob_familia") else "pareja"
        c = generar(p, quien, rng)
    else:
        c = {"fase": "nada", "quien": ""}
    c["compromiso_dia"] = r.get("compromiso_dia")
    r["contrato"] = c
    if pide and hablar:
        pers = p.persona_social(pid) or {"nombre": tr("tu pareja")}
        p.son("notificacion", cat="interfaz")
        p.decir(AJ.frase("frases_propone_familia" if c["quien"] == "familia" else "frases_propone_pareja", n=pers["nombre"]))
    return c


def terminos_txt(c):
    """Lo que dice el contrato, para leerlo."""
    reg = divorcio.regimen(c.get("regimen"))
    partes = [tr("régimen de {regimen}").format(regimen=reg["nombre"])]
    suma = int(_n(c.get("suma"), 0))
    partes.append(tr("si os divorciáis, le pagas {euros} euros").format(euros=suma) if suma else tr("sin ninguna cantidad fija si os divorciáis"))
    partes.append(tr("con pensión, si el régimen la permite") if c.get("pension") else tr("sin pensión"))
    if c.get("infiel"):
        partes.append(tr("y si la separación es por una infidelidad tuya, pagas además un {pct} por ciento de lo que tengas").format(pct=AJ.entero("infiel_pct")))
    return "; ".join(partes)


def motivo_boda(p, pid):
    """Por qué el contrato no deja casaros todavía, o cadena vacía."""
    c = contrato(p, pid)
    if not c:
        return ""
    pers = p.persona_social(pid) or {"nombre": tr("tu pareja")}
    fase = c.get("fase")
    if fase == "propuesto":
        return tr("Antes de la boda, {n} quiere que habléis del contrato prematrimonial: está en su ficha.").format(n=pers["nombre"])
    if fase == "bloqueo":
        return tr("{n} no se casará contigo sin firmar el contrato prematrimonial: está en su ficha.").format(n=pers["nombre"])
    if fase == "ofendido":
        falta = max(1, int(_n(c.get("hasta"), p.dia)) - p.dia)
        return tr("A {n} le sentó mal lo del contrato: no quiere oír hablar de boda hasta dentro de {d}.").format(
            n=pers["nombre"], d=tr("un día") if falta == 1 else tr("{n} días").format(n=falta))
    return ""


def al_casarse(r):
    """Al casarse: con contrato firmado, su régimen; si quedó sin decidir (una partida anterior), sin contrato."""
    c = r.get("contrato")
    if not isinstance(c, dict):
        return
    if c.get("fase") == "firmado":
        r["regimen"] = c.get("regimen") or r.get("regimen")
    else:
        r.pop("contrato", None)


# ====================================================================== lo que haces con el contrato
def _afinidad(r, d):
    r["afinidad"] = max(0, min(100, int(_n(r.get("afinidad"), 0)) + int(d)))


def firmar(p, pid):
    """Firmas el contrato que hay sobre la mesa. Devuelve (hecho, texto)."""
    r = p.j.relaciones.get(pid)
    c = contrato(p, pid, hablar=False)
    if not c or c.get("fase") not in ("propuesto", "bloqueo"):
        return False, tr("No hay ningún contrato que firmar.")
    if not p.pagar_sin_fiar(divorcio.AJ.entero("capitulaciones_coste")):
        return False, ""
    c["fase"] = "firmado"
    c["dia"] = p.dia
    _afinidad(r, AJ("afinidad_firma"))
    p.j.stats["contratos_boda"] = p.j.stats.get("contratos_boda", 0) + 1
    p.son("firma_divorcio", cat="interfaz", vol=0.6)
    return True, AJ.frase("frases_firmado")


def revisar(p, pid):
    """Un abogado revisa el contrato antes de negociar. Devuelve (hecho, texto)."""
    c = contrato(p, pid, hablar=False)
    if not c or c.get("fase") != "propuesto" or c.get("revisado"):
        return False, tr("No hay nada que revisar.")
    if not p.pagar_sin_fiar(AJ.entero("abogado_revisar")):
        return False, ""
    c["revisado"] = True
    ab = divorcio.ABOGADOS[0] if divorcio.ABOGADOS else {"nombre": tr("un abogado")}
    p.son("firma_divorcio", cat="interfaz", vol=0.3)
    return True, AJ.frase("frases_revisado", abogado=ab["nombre"][:1].upper() + ab["nombre"][1:])


def _mejorar(c):
    """Quita lo peor del contrato para ti. True si había algo que quitar."""
    if c.get("infiel"):
        c["infiel"] = False
    elif int(_n(c.get("suma"), 0)) > 0:
        c["suma"] = 0 if c["suma"] < AJ("suma_min") else _redondo(c["suma"] / 2)
    elif c.get("pension"):
        c["pension"] = False
    elif divorcio.regimen(c.get("regimen"))["reparto_pct"] > min((x["reparto_pct"] for x in divorcio.REGIMENES), default=0):
        c["regimen"] = min(divorcio.REGIMENES, key=lambda x: x["reparto_pct"])["id"]
    else:
        return False
    return True


def negociar(p, pid, rng=random):
    """Pides cambiar algo. Devuelve (hecho, texto): True si cede, «mal» si no, False si no se puede."""
    r = p.j.relaciones.get(pid)
    c = contrato(p, pid, hablar=False)
    pers = p.persona_social(pid) or {"nombre": tr("tu pareja")}
    if not c or c.get("fase") != "propuesto":
        return False, tr("No hay nada que negociar.")
    if int(_n(c.get("intentos"), 0)) >= AJ.entero("negociar_intentos"):
        return False, tr("{n} ya no quiere negociar más: o lo firmas, o no.").format(n=pers["nombre"])
    c["intentos"] = int(_n(c.get("intentos"), 0)) + 1
    dureza = _n(c.get("dureza"), 0.5)
    prob = AJ("negociar_prob") * min(1.5, _n(r.get("afinidad"), 0) / max(1.0, AJ("negociar_afinidad"))) * (1.0 - dureza * 0.5)
    if c.get("revisado"):
        prob += AJ("abogado_bonus")
    if rng.random() * 100 < prob:
        if not _mejorar(c):
            return "mal", AJ.frase("frases_negocia_nada", n=pers["nombre"])
        p.son("afinidad_sube", cat="interfaz", vol=0.6)
        return True, AJ.frase("frases_negocia_ok", n=pers["nombre"]) + " " + tr("Ahora dice: {t}.").format(t=terminos_txt(c))
    _afinidad(r, -AJ("afinidad_fallo"))
    p.son("afinidad_baja", cat="interfaz", vol=0.6)
    if rng.random() * 100 < AJ("negociar_enfado") * (0.5 + dureza):
        c["fase"] = "bloqueo"
        return "mal", AJ.frase("frases_enfado", n=pers["nombre"])
    return "mal", AJ.frase("frases_negocia_mal", n=pers["nombre"])


def negarse(p, pid, rng=random):
    """No firmas. Al azar: os casáis sin contrato, no hay boda sin él, o rompe el compromiso. Devuelve (resultado, texto)."""
    r = p.j.relaciones.get(pid)
    c = contrato(p, pid, hablar=False)
    pers = p.persona_social(pid) or {"nombre": tr("tu pareja")}
    if not c or c.get("fase") != "propuesto":
        return "", tr("No hay ningún contrato sobre la mesa.")
    dureza = _n(c.get("dureza"), 0.5)
    tirada = rng.random() * 100
    rompe = AJ("negarse_rompe") * (0.5 + dureza)
    if tirada < rompe:
        r.pop("compromiso", None)
        r.pop("compromiso_dia", None)
        r.pop("contrato", None)
        _afinidad(r, -AJ("afinidad_rompe"))
        p.j.stats["compromisos_rotos"] = p.j.stats.get("compromisos_rotos", 0) + 1
        p.son("separacion_maleta", cat="interfaz", vol=0.7)
        p.cambiar_animo(-10)
        return "rompe", AJ.frase("frases_negarse_rompe", n=pers["nombre"])
    if tirada < rompe + AJ("negarse_bloquea") * (0.5 + dureza):
        c["fase"] = "bloqueo"
        p.son("afinidad_baja", cat="interfaz", vol=0.6)
        return "bloqueo", AJ.frase("frases_negarse_bloquea", n=pers["nombre"])
    c["fase"] = "sin"
    p.son("pareja", cat="interfaz", vol=0.5)
    return "sin", AJ.frase("frases_negarse_acepta", n=pers["nombre"])


def convencer(p, pid, rng=random):
    """Con el «sin contrato no hay boda»: una vez al día, intentar que os caséis sin él. Devuelve (hecho, texto): True si
    cede, «mal» si no, False si no se puede."""
    r = p.j.relaciones.get(pid)
    c = contrato(p, pid, hablar=False)
    pers = p.persona_social(pid) or {"nombre": tr("tu pareja")}
    if not c or c.get("fase") != "bloqueo":
        return False, tr("No hace falta convencer a nadie.")
    if c.get("convencer_dia") == p.dia:
        return False, tr("Hoy ya lo has intentado. Mañana será otro día.")
    c["convencer_dia"] = p.dia
    prob = AJ("convencer_prob") * min(1.5, _n(r.get("afinidad"), 0) / max(1.0, AJ("negociar_afinidad")))
    if rng.random() * 100 < prob:
        c["fase"] = "sin"
        p.son("pareja", cat="interfaz", vol=0.5)
        return True, AJ.frase("frases_convencer_ok", n=pers["nombre"])
    p.son("afinidad_baja", cat="interfaz", vol=0.5)
    return "mal", AJ.frase("frases_convencer_mal", n=pers["nombre"])


def proponer(p, pid, regimen, rng=random):
    """Propones tú un contrato con ese régimen, sin cantidad ni pensión. Al azar: lo acepta, te pide el suyo o se ofende.
    Devuelve (resultado, texto): «firmado», «contra», «ofendido» o «» si no se ha podido."""
    r = p.j.relaciones.get(pid)
    c = contrato(p, pid, hablar=False)
    pers = p.persona_social(pid) or {"nombre": tr("tu pareja")}
    if not c or c.get("fase") not in ("nada", "sin"):
        return "", tr("Ahora no es el momento de proponer un contrato.")
    prob = AJ("proponer_acepta") * min(1.5, _n(r.get("afinidad"), 0) / max(1.0, AJ("negociar_afinidad")))
    if rng.random() * 100 < prob:
        if not p.pagar_sin_fiar(divorcio.AJ.entero("capitulaciones_coste")):
            return "", ""
        c.update({"fase": "firmado", "quien": "tu", "regimen": divorcio.regimen(regimen)["id"], "suma": 0, "pension": False, "infiel": False, "dia": p.dia})
        p.j.stats["contratos_boda"] = p.j.stats.get("contratos_boda", 0) + 1
        p.son("firma_divorcio", cat="interfaz", vol=0.6)
        return "firmado", AJ.frase("frases_propones_acepta", n=pers["nombre"])
    if rng.random() * 100 < AJ("proponer_ofende"):
        c.update({"fase": "ofendido", "hasta": p.dia + AJ.entero("ofendido_dias")})
        _afinidad(r, -AJ("afinidad_ofende"))
        p.son("afinidad_baja", cat="interfaz", vol=0.7)
        return "ofendido", AJ.frase("frases_propones_ofende", n=pers["nombre"])
    nuevo = generar(p, "pareja", rng)
    nuevo["compromiso_dia"] = c.get("compromiso_dia")
    r["contrato"] = nuevo
    p.son("afinidad_baja", cat="interfaz", vol=0.4)
    return "contra", AJ.frase("frases_propones_contra", n=pers["nombre"]) + " " + terminos_txt(nuevo) + "."


# ====================================================================== el divorcio con contrato y el juicio
def firmado(r):
    c = r.get("contrato") if isinstance(r, dict) else None
    return isinstance(c, dict) and c.get("fase") == "firmado"


def necesita_juicio(p, r):
    """¿Va este divorcio a juicio antes de firmarse? Contencioso, sin contrato (o impugnado) y aún sin sentencia."""
    s = r.get("sep") if isinstance(r, dict) else None
    if not juicio_activo(p) or not isinstance(s, dict) or s.get("tipo") != "contencioso" or "juicio" in s:
        return False
    return not firmado(r) or bool(s.get("impugna"))


def al_listo(p, pid, r, rng=random):
    """Cuando el juzgado tiene listo un divorcio contencioso con contrato: a veces tu pareja lo impugna. Texto o «»."""
    s = r.get("sep") or {}
    if s.get("tipo") != "contencioso" or not firmado(r) or not juicio_activo(p) or "impugna" in s:
        return ""
    s["impugna"] = rng.random() * 100 < AJ("impugnar_prob")
    if not s["impugna"]:
        return ""
    pers = p.persona_social(pid) or {"nombre": tr("tu pareja")}
    return AJ.frase("frases_impugna", n=pers["nombre"], juzgado=p.sep_juzgado()[0])


def extra_contrato(p, r, patrimonio):
    """Lo que el contrato añade al reparto: (cantidad fija, por la infidelidad, pensión sí o no o None si no hay contrato)."""
    if not firmado(r) or not contrato_activo(p):
        return 0, 0, None
    c = r["contrato"]
    s = r.get("sep") or {}
    infiel = int(patrimonio * AJ("infiel_pct") / 100.0) if c.get("infiel") and s.get("motivo") == "infidelidad" else 0
    return int(_n(c.get("suma"), 0)), infiel, bool(c.get("pension"))


def juicio_prob(p, r, bonus=0.0):
    s = r.get("sep") or {}
    prob = AJ("juicio_prob") + bonus
    if s.get("motivo") == "infidelidad":
        prob -= AJ("juicio_infiel_pena")
    return max(5.0, min(95.0, prob))


def juicio_mult(m):
    return max(AJ("juicio_min_pct") / 100.0, min(AJ("juicio_max_pct") / 100.0, m))
