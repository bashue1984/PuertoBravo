"""Los traslados de tu grupo (grupo_golpes.py): encargos cortos que salen de vez en cuando. Se recoge una carga en un sitio y se
lleva a otro; por el camino puede haber una emboscada, un control de la policía o nada. Se cobra al entregar y se reparte como
los golpes. Qué se traslada, lo que paga y lo que puede pasar, en los datos (grupo_golpes.json, traslados_grupo)."""
import random

from . import gente as G, sistemas
from .banda_ajena_datos import y_lista
from .golpes import AJ as GOLPES
from .grupo_datos import AJ, TRASLADOS
from .i18n import tr

_AZAR = random.Random()                                         # sus tiradas no tocan el azar del resto del juego


def _n(d, k, serie=0):
    try:
        return max(0, int(float(d.get(k, serie))))
    except (TypeError, ValueError):
        return serie


def ofertas(s):
    """Los traslados que hay ahora: [(el traslado, lo que paga)]. Ninguno hasta que toque otro."""
    p, st = s.p, s.st
    if s._op("grupo_traslados", ("avisan", "callados", "no")) == "no" or p.dia < int(st.traslado_dia):
        return []
    rng = random.Random(f"traslados:{s.j.semilla}:{p.dia}")
    cuales = rng.sample(TRASLADOS, min(len(TRASLADOS), max(1, AJ.entero("traslados_ofrecen"))))
    return [(x, rng.randint(*sorted((_n(x, "paga_min", 800), _n(x, "paga_max", 1500))))) for x in cuales]


def motivo(s):
    p = s.p
    if not s.es():
        return tr("Los traslados son para un grupo, y ahora no tienes.")
    if p.mision or p.trabajo or p.guerra or getattr(p, "golpe", None):
        return tr("Termina antes lo que tienes entre manos.")
    if p.de_servicio():
        return tr("Estás de servicio. Estos encargos no son para quien lleva placa.")
    if p.mundo.tipo in ("mar", "recinto"):
        return tr("Aquí no hay traslados: vuelve a una localidad.")
    if not [f for f in p.banda_fichas() if f.get("baja", 0) < p.dia]:
        return tr("Nadie de tu grupo puede ir ahora.")
    return ""


def partes(s, fichas):
    """Por ciento de cada uno de los que han ido."""
    return s.partes([AJ("traslado_parte")] * len(fichas), GOLPES("reparto_tope"))


def empezar(s, x, paga, azar=_AZAR):
    """Empieza el traslado. Devuelve la misión, o None si ahora no se puede (y lo dice)."""
    p = s.p
    por_que = motivo(s)
    if por_que:
        p.app.son("error")
        p.app.decir(por_que, True)
        return None
    a = p._destino_azar(AJ.entero("traslado_min"), AJ.entero("traslado_max"))
    b = p._destino_azar(AJ.entero("traslado_min"), AJ.entero("traslado_max"), a)
    kw = {"lugar": a.nombre, "destino": b.nombre, "objeto": str(x.get("objeto") or x["nombre"])}

    def rellenar(t):
        for k, v in kw.items():
            t = t.replace("{" + k + "}", v)
        return t
    pasos = [{"tipo": "recoger", "lugar": a.id, "objeto": kw["objeto"][:1].upper() + kw["objeto"][1:], "texto": rellenar(str(x.get("texto") or tr("Recoge {objeto} en {lugar}.")))}]
    que = azar.random() * 100
    n = max(1, _n(x, "gente", 2))
    if que < _n(x, "emboscada"):
        pasos.append({"tipo": "eliminar", "lugar": a.id, "ya": True, "texto": AJ.frase("frases_emboscada", rng=azar, n=n, objeto=kw["objeto"]),
                      "enemigos": [G.grupo("maton", tipo=tr("Asaltante"), arma=azar.choice(["pistola", "bate", "navaja"]), salud=65) for _ in range(n)]})
    elif que < _n(x, "emboscada") + _n(x, "control"):
        pasos.append({"tipo": "policia", "nivel": max(1, min(5, _n(x, "nivel", 1))), "texto": AJ.frase("frases_control", rng=azar)})
    pasos.append({"tipo": "ir", "lugar": b.id, "texto": rellenar(str(x.get("entrega") or tr("Lleva {objeto} a {destino}.")))})
    m = {"id": "traslado_grupo", "titulo": tr("Traslado: {que}").format(que=x["nombre"]), "lugar": a.id, "contador": "traslados_grupo", "grupo_traslado": x["id"],
         "pasos": pasos, "recompensa": {}}
    m["al_completar"] = lambda: completar(s, m, paga)
    s.st.traslado_dia = p.dia + max(1, AJ.entero("traslado_cada"))
    llegan, frase = sistemas.llamar(p)
    m["van"] = [f["id"] for _, f in p.banda_ligar()]
    p._empezar_repetible(m)
    if llegan:
        p.decir(frase)
    return m


def completar(s, m, paga):
    """Entregado: se cobra, se reparte y cuenta para el grupo."""
    p = s.p
    m["hecho"] = True
    fichas = [f for f in p.banda_fichas() if f["id"] in m.get("van", ()) and f.get("baja", 0) < p.dia] if s.es() else []
    euros = [int(paga * x / 100.0) for x in partes(s, fichas)]
    mio = max(0, paga - sum(euros))
    m["recompensa"] = {"dinero": mio}
    p.hon_negro(mio)
    if fichas:
        for f in fichas:
            f["exp"] = int(f.get("exp", 0)) + 1
        p.decir(AJ.frase("frases_traslado_bien", rng=_AZAR, total=paga, mio=mio, partes=y_lista(tr("{n}, {e}").format(n=f["n"], e=e) for f, e in zip(fichas, euros))))
    else:
        p.decir(AJ.frase("frases_traslado_bien_solo", rng=_AZAR, total=paga))
    if s.es():
        s.tras_trabajo(True, fichas)


def al_fallar(s, m):
    """Se ha dejado sin acabar: a los que iban no les gusta."""
    if not s.es():
        return
    s.tras_trabajo(False, [f for f in s.p.banda_fichas() if f["id"] in m.get("van", ())])
    s.p.decir(AJ.frase("frases_traslado_mal", rng=_AZAR))
