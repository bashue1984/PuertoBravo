"""Una patrulla que presencia un hechizo puede pedir explicaciones por la vía del cabildo."""
from . import cabildos, pacifismo, reloj_epocas, rondas_cabildo as RC
from .i18n import tr


def avisar(p):
    d = p.sis.cabildos.rondas.caso or cabildos.consultar(p)
    if not p.cfg["epoca_magia"] or not RC._disponible(p, d) or d.get("tregua"):
        return []
    rondas = p.sis.cabildos.rondas
    era = reloj_epocas.epoca(p)
    avisos = []
    for tipo, grupo in rondas.equipos.items():
        r = d["rondas"][tipo]
        if r["final"] or r["busca"] or (pacifismo.activo(p) and r.get("magia")):
            continue
        if not any(RC._libre(p, q) and RC._visible(p, q) for q in grupo):
            continue
        r["magia"] = True
        if not pacifismo.activo(p):
            r["busca"] = 30.
        d["revision"] += 1
        avisos.append(tipo)
    if avisos:
        texto = tr("{grupo} se opone al uso de magia. Acércate y pulsa J para hablar.").format(
            grupo=", ".join(RC.titulo(tipo, era) for tipo in avisos))
        if not d.get("predicacion"):
            cabildos._noticia(p, d, texto)
        p.decir(texto, True)
    return avisos
