"""El golpe al jefe de la banda en la que estás (banda_ajena.py): con quienes te son leales, quedártela.

Se prepara con lo que diga banda_ajena_preparativos: cada cosa sube las posibilidades y también la sospecha del jefe, que
avisa antes de descubrirte y se enfría con los días. Las posibilidades se oyen siempre antes de decidir. Hay dos maneras:

- A las bravas: una pelea que se juega en su cuartel, con los tuyos a tu lado; cuantas más posibilidades, menos gente tiene.
- Contar las manos: una votación, que sale o no sale con esas mismas posibilidades.

Si sale, la banda y sus barrios son tuyos. La regla, que se dice en voz alta antes y después: si no tienes banda propia, pasa
a serlo con su nombre; si ya tienes una, se une a la tuya, que conserva nombre, sede y caja. Si no sale, estás fuera, te
buscan unos días y la vida sigue: nunca se bloquea nada."""
from . import pacifismo
import math
import random

from . import banda_ajena_encargos as encargos, gente as G, sistemas
from .banda_ajena_datos import AJ, PREPARATIVOS, de, num, y_lista
from .i18n import tr
from . import modo_banda

_AZAR = random.Random()


def estado(s):
    if not s.st.golpe:
        s.st.golpe = {"hechos": [], "sospecha": 0.0, "avisado": False}
    return s.st.golpe


def motivo(s):
    """Por qué todavía no puedes pensar en el golpe, o vacío."""
    if s.nivel() < AJ("golpe_rango"):
        return tr("Hace falta más rango: nadie sigue a quien acaba de llegar.")
    k = len(s.leales())
    if k < AJ("golpe_leales"):
        return tr("Te hacen falta {n} compañeros leales y tienes {k}. Habla con ellos, llévatelos a los encargos y ayúdales.").format(n=AJ.entero("golpe_leales"), k=k)
    return ""


def motivo_ahora(s):
    return motivo(s) or encargos.motivo_epoca(s.st.banda) or encargos.motivo_calle(s) or (
        "" if s.en_cuartel(s.st.banda) else tr("Eso se hace en su cuartel. Ve allí primero."))


def probabilidad(s):
    """Las posibilidades del golpe, por ciento: lo que se dice antes y lo que cuenta de verdad."""
    hechos = estado(s)["hechos"] if s.st.golpe else []
    n = AJ("golpe_base") + s.st.respeto * AJ("golpe_por_respeto")
    n += sum(AJ("golpe_por_leal") * num(s.caracter(c), "golpe", 1.0) for c in s.leales())
    n += sum(num(x, "suma") for x in PREPARATIVOS if x["id"] in hechos)
    n = max(AJ("golpe_min"), min(AJ("golpe_max"), n))
    return math.floor(round(n, 6) + 0.5)         # las mitades, siempre hacia arriba: una preparación de 25 sube 25 también desde 59,5 (round() da el par)


def palabras(pct):
    return tr("casi ninguna") if pct < 25 else tr("pocas") if pct < 45 else tr("la mitad de las veces sale") if pct < 60 else tr("buenas") if pct < 80 else tr("muy buenas")


def guardias(s):
    """Cuántos defienden al jefe a las bravas: menos cuanto mejor preparado está."""
    a, b = AJ("guardias_min"), max(AJ("guardias_min"), AJ("guardias_max"))
    return max(1, int(round(b - (b - a) * probabilidad(s) / 100.0)))


def sospecha(s, n):
    """Sube la sospecha del jefe. Avisa antes de que te descubra. True si te ha descubierto."""
    g, banda = estado(s), s.st.banda
    g["sospecha"] = min(100.0, g["sospecha"] + n * s.ritmo()[1])
    if g["sospecha"] >= 100 and g["avisado"]:
        texto = AJ.frase("frases_descubierto", rng=_AZAR, jefe=s.jefe(banda), banda=banda)
        s._fuera("descubierto", AJ("fuga_rep"), True, AJ.entero("fuga_gente"))
        s._avisar(texto, "go_descubierto")
        return True
    if g["sospecha"] >= AJ("sospecha_aviso") and not g["avisado"]:
        g["avisado"], g["sospecha"] = True, min(99.0, g["sospecha"])
        s._avisar(AJ.frase("frases_sospecha", rng=_AZAR, jefe=s.jefe(banda)), "conspiracion_pista")
    return False


def _hecho(s, x):
    estado(s)["hechos"].append(x["id"])
    if not sospecha(s, num(x, "sospecha")):
        s.p.decir(AJ.frase("frases_preparativo", rng=_AZAR, que=x["nombre"], pct=probabilidad(s)))


def preparar(s, x):
    """Hace un preparativo: pagando y dejando pasar las horas o, si se juega, empezando la misión."""
    p = s.p
    if motivo(s) or x["id"] in estado(s)["hechos"]:
        return
    if x.get("tipo") == "vigilar":
        por_que = encargos.motivo_epoca(s.st.banda) or encargos.motivo_calle(s)
        if por_que:
            p.app.son("error")
            return p.decir(por_que, True)
        l = encargos.base(s, s.st.banda)
        jefe = s.jefe(s.st.banda)

        def hecho():
            s.hecha()
            _hecho(s, x)
        pasos = [{"tipo": "vigilar", "lugar": l.id, "segundos": max(15, int(num(x, "segundos", 45))), "radio": 25,
                  "texto": tr("{jefe} pasa por {lugar} todas las tardes. Quédate cerca y que nadie se fije en ti.").format(jefe=jefe, lugar=l.nombre),
                  "resultado": tr("Ya sabes a qué hora está solo {jefe}.").format(jefe=jefe)}]
        encargos._empezar(s, tr("La rutina de {jefe}").format(jefe=jefe), l, pasos, {"que": "rutina", "banda": s.st.banda, "preparativo": x["id"]}, hecho)
        return
    n = int(num(x, "euros"))
    if n and not p.pagar(n):
        return
    if num(x, "horas"):
        p.pasar_horas(num(x, "horas"))
    p.son("susurro", cat="interfaz", vol=0.7)
    _hecho(s, x)


def rutina_mal(s, ident):
    """Te han visto vigilando al jefe: más sospecha, y se puede repetir."""
    s.p.decir(tr("Has dejado de vigilar a {jefe} antes de tiempo, y alguien te ha visto rondar.").format(jefe=s.jefe(s.st.banda)))
    sospecha(s, num(de(PREPARATIVOS, ident) or {}, "sospecha", 5))


def al_fallar(s, marca):
    """La pelea o la vigilancia se ha dejado sin acabar."""
    s.despedir()
    if marca["que"] == "golpe":
        perder(s)
    else:
        rutina_mal(s, marca["preparativo"])


# ====================================================================== el golpe
def votar(s, azar=_AZAR):
    """Contar las manos: sale o no sale con las posibilidades que has oído."""
    por_que = motivo_ahora(s)
    p = s.p
    if por_que:
        p.app.son("error")
        return p.decir(por_que, True)
    banda = s.st.banda
    if azar.random() * 100 < probabilidad(s):
        p.decir(AJ.frase("frases_voto_bien", rng=_AZAR, jefe=s.jefe(banda)))
        return ganar(s)
    perder(s, AJ.frase("frases_voto_mal", rng=_AZAR, jefe=s.jefe(banda), banda=banda))


def pelear(s):
    """A las bravas: la pelea del cuartel, con los tuyos."""
    if pacifismo.avisar(s.p):
        return
    por_que = motivo_ahora(s)
    p = s.p
    if por_que:
        p.app.son("error")
        return p.decir(por_que, True)
    banda = s.st.banda
    l, k, leales = s.cuartel(banda), guardias(s), s.leales()
    jefe = s.jefe(banda)
    texto = AJ.frase("frases_golpe_empieza", rng=_AZAR, banda=banda, jefe=jefe, cuantos=k, gente=y_lista(c["n"] for c in leales))

    def hecho():
        s.hecha()
        ganar(s)
    pasos = [{"tipo": "eliminar", "lugar": l.id, "ya": True, "texto": texto, "enemigos": p._pb_enemigos(banda, k, jefe=jefe, rng=_AZAR)}]
    encargos._empezar(s, tr("El golpe a {jefe}").format(jefe=jefe), l, pasos, {"que": "golpe", "banda": banda}, hecho)
    s.traer(leales[:4])


def perder(s, texto=""):
    banda = s.st.banda
    texto = texto or AJ.frase("frases_golpe_mal", rng=_AZAR, jefe=s.jefe(banda), banda=banda)
    s.j.stats["golpes_jefe_mal"] = s.j.stats.get("golpes_jefe_mal", 0) + 1
    s._fuera("golpe_mal", AJ("fuga_rep"), True, AJ.entero("fuga_gente"))
    s._avisar(texto, "go_descubierto")


def regla_txt(s):
    """Lo que pasará si ganas, dicho antes: la regla de las dos bandas."""
    j, banda = s.j, s.st.banda
    if j.banda_nombre and j.territorios:
        return tr("Si sale, {banda} se une a tu banda, {mia}, que conserva su nombre, su sede y su caja. Entran los que te son leales, hasta donde quepan, y sus barrios pasan a ser tuyos, "
                  "hasta {n}.").format(banda=banda, mia=j.banda_nombre, n=AJ.entero("barrios_max"))
    return tr("Si sale, {banda} pasa a ser tu banda propia, con su nombre, sus barrios, hasta {n}, y los que te son leales.").format(banda=banda, n=AJ.entero("barrios_max"))


def ganar(s):
    """La banda es tuya: sus barrios, los leales y lo que hubiera en la caja, unidos a tu banda propia."""
    p, j, st = s.p, s.j, s.st
    banda, jefe, leales = st.banda, s.jefe(st.banda), s.leales()
    unida = bool(j.banda_nombre and j.territorios)
    todos = p.pb_barrios(banda)
    if not todos:                                                # se quedó sin barrio mientras estabas dentro: uno sin dueño, para que haya banda
        b = s._barrio_libre(banda)
        todos = [(next(m for m in p.mapas.values() if any(x is b for x in m.barrios)), b)] if b is not None else []
    casa = s.cuartel(banda)
    todos.sort(key=lambda mb: 0 if casa is not None and mb[0].id == casa.mapa and mb[0].barrio(casa.x, casa.y)["id"] == mb[1]["id"] else 1)      # el del cuartel, el primero
    suyos, resto = todos[:AJ.entero("barrios_max")], todos[AJ.entero("barrios_max"):]
    otras = [n for n in s.vecinas(banda) if n not in (banda, j.banda_nombre)]
    for _m, b in suyos:
        j.barrios_banda.pop(b["id"], None)
        j.territorios.append(b["id"])
    for _m, b in resto:
        if otras:
            j.barrios_banda[b["id"]] = _AZAR.choice(otras)
    st.historial = (st.historial + [{"banda": banda, "desde": st.desde, "hasta": p.dia, "rango": st.rango, "como": "golpe"}])[-20:]
    st.banda, st.rango, st.golpe, st.gente, st.deuda, st.deuda_dia, st.aviso, st.negro = "", "", None, [], 0, -1, -1, None
    st.puntos = st.respeto = 0.0
    s.despedir()
    if banda not in st.tomadas:
        st.tomadas = st.tomadas + [banda]
    G.FUERA.update(st.tomadas)
    _limpiar(p, j, banda)
    bp = p.bp()
    if not j.banda_nombre:
        j.banda_nombre = banda
    if not unida:
        bp["refundar"], bp["calma"], bp["desde"] = 0, None, bp.get("desde") or p.dia
    bp["caja"] = int(bp.get("caja", 0) or 0) + AJ.entero("caja_tomada")
    entran = []
    for c in sorted(leales, key=lambda c: -c["lealtad"]):
        if modo_banda.nucleo(p) or j.banda >= sistemas.cupo(j):
            break
        j.banda += 1
        p.banda_alta(c["n"], c["g"], lealtad=c["lealtad"])
        entran.append(c["n"])
    p.bp_al_crecer()
    j.stats["bandas_tomadas"] = j.stats.get("bandas_tomadas", 0) + 1
    p.cambiar_reputacion(AJ("fama_golpe"))
    barrios = y_lista(b["nombre"] for _m, b in suyos) or tr("sin barrio propio")
    partes = [AJ.frase("frases_golpe_bien", rng=_AZAR, banda=banda, jefe=jefe),
              AJ.frase("frases_tomada_unida" if unida else "frases_tomada_sola", rng=_AZAR, banda=banda, mia=j.banda_nombre, barrios=barrios, gente=y_lista(entran) or tr("nadie más"))]
    if leales and modo_banda.nucleo(p):
        partes.append(modo_banda.motivo(p))
    elif len(entran) < len(leales):
        partes.append(AJ.frase("frases_no_caben", rng=_AZAR, n=len(leales) - len(entran)))
    if resto and otras:
        partes.append(AJ.frase("frases_resto_barrios", rng=_AZAR, banda=banda))
    s._avisar(" ".join(partes), "territorio")


def _limpiar(p, j, banda):
    """Lo que esa banda tuviera pendiente contigo ya no tiene sentido: tributos, amenazas, asaltos y represalias."""
    if isinstance(j.tributos, dict):
        j.tributos.pop(banda, None)
    if isinstance(j.amenaza, dict) and j.amenaza.get("banda") == banda:
        j.amenaza = None
    j.represalias = [r for r in j.represalias if r.get("lugar") != banda]
    r = p.rec()
    r["bandas"].pop(banda, None)
    a = r.get("asalto")
    if isinstance(a, dict) and banda in (a.get("bandas") or []):
        r["asalto"] = None
