"""Los encargos de la banda en la que estás (banda_ajena.py): cada uno se juega como una misión de las de siempre, con sus
pasos (robar, sigilo, eliminar, escoltar, ruta, vigilar, distraer). Aquí se eligen los del día, se montan y se cobran.

La misión lleva «banda_ajena» con lo que es ({"que": encargo | prueba | rutina | golpe, ...}): con eso el subsistema sabe,
al acabar, si era suya y si se ha dejado a medias. Fallar no cobra nada hasta que la dejas: mientras puedas reintentarla,
no cuenta."""
import math
import random

from . import desguace, gente as G, venta_lugares
from .banda_ajena_datos import AJ, ENCARGOS, de, num
from .formato import euros
from .i18n import tr

_AZAR = random.Random()
TIPOS = ("robo", "sigilo", "cobro", "reparto", "despiste", "escolta", "vigilancia", "defensa", "ajuste")


def elegir_prueba(s, banda, rng=_AZAR):
    """El id de la prueba de entrada: de lo que valora la banda, si hay alguna."""
    pruebas = [e for e in ENCARGOS if e.get("prueba")] or list(ENCARGOS)
    valora = s.perfil(banda)["valora"]
    return rng.choice([e for e in pruebas if e.get("valora") in valora] or pruebas)["id"]


def motivo_calle(s):
    """Por qué no puedes empezar un encargo ahora mismo, o vacío."""
    p = s.p
    if p.mision or p.trabajo or getattr(p, "guerra", None) or getattr(p, "golpe", None):
        return tr("Termina antes lo que tienes entre manos.")
    if p.j.estrellas and not p.truco("trabajar_buscado"):
        return tr("Con la policía detrás no es momento.")
    if p.mundo.tipo in ("mar", "recinto", "isla") or not p.hay_destinos():
        return tr("Aquí no hay encargos: hace falta estar en un pueblo o en una ciudad.")
    return ""


def motivo_epoca(banda):
    return tr("{banda} es de otra época: tienes que estar en la suya.").format(banda=banda) if G.epoca_banda(banda) != G.EPOCA[0] else ""


def hechos_hoy(s):
    h = s.st.hechos
    return list(h.get("ids") or []) if h.get("dia") == s.p.dia else []


def motivo(s):
    """Por qué hoy no hay encargo para ti, o vacío."""
    if len(hechos_hoy(s)) >= AJ("encargos_dia"):
        return tr("Hoy ya has cumplido. Mañana habrá más encargos.")
    return motivo_epoca(s.st.banda) or motivo_calle(s)


def ofertas(s):
    """Los encargos de hoy: siempre los mismos durante el día, de los que te tocan por tu rango."""
    p, nivel = s.p, s.nivel()
    buenos = [e for e in ENCARGOS if e.get("tipo") in TIPOS and s.nivel_de(e.get("rango")) <= nivel]
    rng = random.Random("{}-ofertas-{}-{}".format(p.j.semilla, s.st.banda, p.dia))
    rng.shuffle(buenos)
    ya = hechos_hoy(s)
    return [e for e in buenos[:max(1, AJ.entero("ofertas_dia"))] if e["id"] not in ya]


def pago(s, e):
    """(lo que da el encargo, la parte de la banda, lo tuyo)."""
    total = int(num(e, "euros"))
    parte = int(total * num(s.rango(), "parte_pct") / 100.0)
    return total, parte, total - parte


# ====================================================================== montar la misión
def base(s, banda):
    """Dónde se acaba el encargo: el cuartel si está en esta localidad y, si no, el bar o el taller más cercano."""
    p = s.p
    c = s.cuartel(banda)
    if c is not None and c.mapa == p.mundo.id:
        return c
    x, y = p.pos()
    tipos = AJ.lista("tipos_cuartel")
    cerca = sorted((l for l in p.mundo.lugares.values() if l.tipo in tipos and "xy" not in l.d), key=lambda l: math.hypot(l.x - x, l.y - y))
    return cerca[0] if cerca else p._destino_azar(100, 600)


def _enemigos(s, banda, n):
    return s.p._pb_enemigos(banda, max(1, int(n)), rng=_AZAR)


def _lugar_del_barrio(s, banda):
    """Un sitio de esta localidad en un barrio de la banda, o uno cualquiera."""
    p = s.p
    ids = {b["id"] for m, b in p.pb_barrios(banda) if m.id == p.mundo.id}
    cands = [l for l in p.mundo.lugares.values() if "xy" not in l.d and l.tipo not in ("salida", "muelle", "embarcadero", "comisaria")
             and p.mundo.barrio(l.x, l.y)["id"] in ids and not venta_lugares.lo_tuyo(p, l)]
    return _AZAR.choice(cands) if cands else p._destino_azar(150, 700)


def _pasos(s, e, banda, l):
    """Los pasos del encargo, según su tipo, y los textos con sus huecos rellenos."""
    p, tipo = s.p, e.get("tipo")
    dest = p._destino_azar(150, 750, l)
    rival = _AZAR.choice(s.perfil(banda)["enemigas"] or [tr("otra banda")])
    n = max(1, int(num(e, "gente", 3)))
    quien = _AZAR.choice(G.nombres(_AZAR.choice(("h", "m"))) or [tr("Paco")])
    kw = {"banda": banda, "jefe": s.jefe(banda), "base": l.nombre, "lugar": dest.nombre, "rival": rival, "n": n, "coche": "", "destino": ""}
    vuelta = {"tipo": "ir", "lugar": l.id, "texto": "vuelta"}
    if tipo == "robo":
        ids = [i for i in e.get("modelos") or desguace.AJ.lista("modelos_encargo") if i in p.modelos] or [i for i in desguace.AJ.lista("modelos_encargo") if i in p.modelos]
        if not ids:
            ids = [i for i, mo in p.modelos.items() if mo.get("clase", "coche") == "coche"] or list(p.modelos)
        mo = p.modelos[_AZAR.choice(ids)]
        kw["coche"] = mo["nombre"]
        pasos = [{"tipo": "robar", "modelo": mo["id"], "lugar": dest.id, "nombre": mo["nombre"], "busqueda": int(num(e, "busqueda", 1)), "texto": "ida"},
                 {"tipo": "entregar", "lugar": l.id, "salud_min": 40, "texto": "vuelta"}]
    elif tipo == "sigilo":
        pasos = [{"tipo": "sigilo", "lugar": dest.id, "guardias": min(8, n), "objeto": str(e.get("objeto") or tr("el paquete")), "texto": "ida"}, vuelta]
    elif tipo == "cobro":
        pasos = [{"tipo": "eliminar", "lugar": dest.id, "texto": "ida", "enemigos": [
            dict(G.grupo("maton", arma="bate", salud=110), tipo=tr("Moroso, {quien}").format(quien=quien), intimidar=True, salud=110, arma="bate")]
            + ([G.grupo("maton", n - 1, tipo=tr("Amigo de {quien}").format(quien=quien), arma="navaja", salud=60)] if n > 1 else [])}, vuelta]
    elif tipo == "reparto":
        paradas, sitio = [], dest
        for _ in range(max(1, int(num(e, "paradas", 3)))):
            if sitio.id not in paradas:
                paradas.append(sitio.id)
            sitio = p._destino_azar(150, 750, sitio)
        paso = {"tipo": "ruta", "puntos": paradas, "texto": "ida"}
        if num(e, "limite") > 0:
            paso["limite"] = int(num(e, "limite"))
        pasos = [paso, vuelta]
    elif tipo == "despiste":
        kw["n"] = quien
        pasos = [{"tipo": "distraer", "lugar": dest.id, "persona": quien, "nivel": max(1, int(num(e, "busqueda", 2))), "segundos": max(15, int(num(e, "segundos", 40))),
                  "radio": 80, "texto": "ida", "resultado": tr("{n} ya está a salvo.").format(n=quien)}, {"tipo": "policia", "nivel": 1, "texto": "vuelta"}, dict(vuelta)]
    elif tipo == "escolta":
        fin = p._destino_azar(200, 800, dest)
        kw["n"], kw["destino"] = quien, fin.nombre
        pasos = [{"tipo": "escoltar", "lugar": dest.id, "destino": fin.id, "persona": quien, "texto": "ida"}, vuelta]
    elif tipo == "vigilancia":
        pasos = [{"tipo": "vigilar", "lugar": dest.id, "segundos": max(15, int(num(e, "segundos", 45))), "radio": 25, "texto": "ida",
                  "resultado": tr("Ya has visto bastante.")}, vuelta]
    elif tipo == "defensa":
        dest = _lugar_del_barrio(s, banda)
        kw["lugar"] = dest.nombre
        pasos = [{"tipo": "ir", "lugar": dest.id, "radio": 20, "texto": "ida"}, {"tipo": "eliminar", "lugar": dest.id, "ya": True, "texto": "vuelta", "enemigos": _enemigos(s, rival, n)}]
    else:                                                        # ajuste
        pasos = [{"tipo": "eliminar", "lugar": dest.id, "texto": "ida", "enemigos": _enemigos(s, rival, n)}, vuelta]
    textos = {"ida": _AZAR.choice(e.get("textos") or [e.get("nombre") or tr("Un encargo de {banda}")]), "vuelta": str(e.get("vuelta") or tr("Vuelve a {base}."))}
    for q in pasos:
        t = textos[q["texto"]]
        for k, v in kw.items():
            t = t.replace("{" + k + "}", str(v))
        q["texto"] = t
    return pasos


def _empezar(s, titulo, l, pasos, marca, hecho, **mas):
    m = dict({"id": "banda_ajena_" + marca["que"], "titulo": titulo, "lugar": l.id, "contador": "banda_ajena_" + marca["que"], "banda": marca["banda"],
              "banda_ajena": marca, "pasos": pasos, "recompensa": {}, "al_completar": hecho}, **mas)
    s.despedir()
    s.p._empezar_repetible(m)
    s.seguir(m)
    return m


def empezar(s, e, companero=None):
    """Empieza un encargo, con un compañero o en solitario. Devuelve la misión, o None si ahora no se puede (y lo dice)."""
    p, banda = s.p, s.st.banda
    por_que = motivo(s)
    if por_que:
        p.app.son("error")
        p.decir(por_que, True)
        return None
    l = base(s, banda)
    marca = {"que": "encargo", "banda": banda, "encargo": e["id"], "companero": companero["id"] if companero else None}
    m = _empezar(s, tr("{banda}: {encargo}").format(banda=banda, encargo=e["nombre"]), l, _pasos(s, e, banda, l), marca, lambda: completar(s, e, marca))
    if companero:
        s.traer([companero])
        p.decir(AJ.frase("frases_con", rng=_AZAR, n=companero["n"]))
    return m


def completar(s, e, marca):
    """El encargo ha salido bien: la parte de la banda, lo tuyo, los méritos y lo que siente quien fue contigo."""
    p, st = s.p, s.st
    s.hecha()
    caidos = s.despedir()
    if st.banda != marca["banda"]:
        return
    total, parte, mio = pago(s, e)
    c = s.companero(marca.get("companero"))
    st.hechos = {"dia": p.dia, "ids": hechos_hoy(s) + [e["id"]]}
    st.ultimo, st.cumplidos = p.dia, int(st.cumplidos) + 1
    p.decir(AJ.frase("frases_cumplido", rng=_AZAR, banda=st.banda, parte=euros(parte), euros=euros(mio)))
    if c is not None and c in caidos:
        p.decir(AJ.frase("frases_cae", rng=_AZAR, n=c["n"]))
    elif c is not None:
        s.lealtad(c, AJ("acompana_lealtad"), "encargo")
        suyo = int(mio * AJ("acompana_reparto_pct") / 100.0)
        if marca.get("repartir", True) and suyo:
            mio -= suyo
            s.lealtad(c, AJ("acompana_lealtad"), "reparto")
            p.decir(AJ.frase("frases_reparto", rng=_AZAR, n=c["n"], euros=euros(suyo)))
    s.cobrar(mio)
    s.sumar(num(e, "puntos", 5), num(e, "respeto", 4))


def empezar_prueba(s):
    """La prueba de entrada, en el cuartel. Devuelve la misión o None (y dice por qué no)."""
    p, pr = s.p, s.st.prueba
    e = de(ENCARGOS, pr["encargo"]) or ENCARGOS[0]
    banda = pr["banda"]
    por_que = s.motivo(banda) or motivo_prueba(s) or motivo_epoca(banda) or motivo_calle(s)
    if por_que:
        p.app.son("error")
        p.decir(por_que, True)
        return None
    l = base(s, banda)

    def hecho():
        s.hecha()
        s.despedir()
        por_que = s.motivo(banda)                                # mientras la hacías puede haber cambiado algo (te has metido a policía...)
        if por_que:
            return p.decir(por_que)
        texto = s.entrar(banda)
        s.p.sis.movil.notificar(texto)
        p.decir(texto)
        s.cobrar(int(num(e, "euros") * AJ("prueba_pct") / 100.0))
    return _empezar(s, tr("La prueba de {banda}").format(banda=banda), l, _pasos(s, e, banda, l), {"que": "prueba", "banda": banda}, hecho)


def motivo_prueba(s):
    pr = s.st.prueba
    if pr and int(pr.get("desde", -1)) > s.p.dia:
        return tr("Podrás repetir la prueba desde el {dia}.").format(dia=s.p.fecha_txt(int(pr["desde"])))
    return ""


def al_fallar(s, m):
    """La misión de la banda se ha dejado sin acabar (con «Dejarlo», no al reintentarla). La del golpe al jefe la
    lleva banda_ajena_golpe.py."""
    p, st, marca = s.p, s.st, m["banda_ajena"]
    que = marca["que"]
    if que == "prueba":
        s.despedir()
        if st.prueba and st.prueba["banda"] == marca["banda"]:
            st.prueba["desde"] = p.dia + AJ.entero("prueba_repite_dias")
            st.prueba["encargo"] = elegir_prueba(s, marca["banda"])
            p.decir(AJ.frase("frases_prueba_mal", rng=_AZAR, dia=p.fecha_txt(int(st.prueba["desde"]))))
        return
    if not st.banda or st.banda != marca["banda"]:
        s.despedir()
        return
    s.despedir()
    st.hechos = {"dia": p.dia, "ids": hechos_hoy(s) + [marca["encargo"]]}
    st.ultimo, st.fallados = p.dia, int(st.fallados) + 1
    p.decir(AJ.frase("frases_fallado", rng=_AZAR, banda=st.banda))
    s.sumar(-AJ("fallo_puntos"), -AJ("fallo_respeto"))


def dificil_txt(s, e):
    """Lo que se sabe de un encargo antes de aceptarlo."""
    total, parte, mio = pago(s, e)
    return tr("{nombre}: {euros} para ti y {parte} para la banda").format(nombre=e["nombre"], euros=euros(mio), parte=euros(parte))
