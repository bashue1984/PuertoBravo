"""Los vencidos del Infierno regresan en la misma acción, sin bajas en el mundo físico."""
from . import karma_vidas as K, ultratumba as U, pacifismo
from .i18n import tr


def _nombre(p, clave, a):
    return a["nombre"] if clave else p.j.nombre


def _golpe(p, e, atacante, blanco, dano):
    a = e["almas"][atacante] if atacante else e.setdefault("visitante", {})
    b = e["almas"][blanco] if blanco else e.setdefault("visitante", {})
    quien, rival = _nombre(p, atacante, a), _nombre(p, blanco, b)
    if not blanco and U.con_trucos(p):
        return tr("El golpe de {n} se disipa sin hacerte daño.").format(n=quien)
    vida = max(0, b.get("fuerza", 100) - dano)
    b["fuerza"] = vida or 100
    if not atacante:
        K.registrar(p, acto="agresion" if vida else "muerte")
    if vida:
        p.son("golpe", cat="interfaz", vol=.45)
        return tr("{a} golpea a {b}. Fuerza espiritual restante: {n}.").format(a=quien, b=rival, n=vida)
    a["victorias"] = a.get("victorias", 0) + 1
    b["caidas"] = b.get("caidas", 0) + 1
    e["bajas"] = e.get("bajas", 0) + 1
    e["ultima"] = [quien, rival]
    if not atacante or not blanco:
        marca = "derrotas_infierno" if not blanco else "bajas_infierno"
        p.j.stats[marca] = p.j.stats.get(marca, 0) + 1
    p.son("muerte_npc", cat="interfaz", vol=.55)
    return tr("{a} vence a {b}. La caída queda registrada. {b} se levanta de inmediato con toda su fuerza.").format(a=quien, b=rival)


def atacar(p, clave):
    if not U.puede(p) or pacifismo.activo(p):
        return ""
    e = U.consultar(p)
    a = e.get("almas", {}).get(clave)
    if not a or a["reino"] != "infierno":
        return ""
    a.update(enemiga=True, paso=0, sellada=False)
    dano = 100 if p.truco("espiritu_letal") and p.truco_espiritu() >= 100 else 50
    vence = a.get("fuerza", 100) <= dano
    texto = _golpe(p, e, None, clave, dano)
    if not vence:
        texto += " " + _golpe(p, e, clave, None, 50)
    return texto


def rivales(p):
    return [k for k, a in U.consultar(p).get("almas", {}).items()
            if a["reino"] == "infierno" and not a["paso"] and (a.get("enemiga") or a.get("rebelde"))]


def duelo(p):
    if not U.puede(p) or pacifismo.activo(p):
        return ""
    e = U.consultar(p)
    candidatos = rivales(p)
    if len(candidatos) < 2:
        return ""
    a, b = U.AZAR.sample(candidatos, 2)
    return _golpe(p, e, a, b, 100)


def resumen(p):
    e = U.consultar(p)
    jugador = e.get("visitante", {})
    texto = tr("Infierno. Caídas: {n}. Tus victorias: {v}. Tus derrotas: {d}. Fuerza espiritual: {f} de 100.").format(
        n=e.get("bajas", 0), v=jugador.get("victorias", 0), d=jugador.get("caidas", 0), f=jugador.get("fuerza", 100))
    if e.get("ultima"):
        texto += " " + tr("Último duelo. {a} venció a {b}.").format(a=e["ultima"][0], b=e["ultima"][1])
    return texto
