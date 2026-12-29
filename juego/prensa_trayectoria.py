"""Recortes de la vida histórica. El presente conserva su propio periódico."""
import random

from . import espiritu_estado as E, posesion_estado, traje_sigilo_estado, vidas_epocas as V
from .i18n import tr


def _trayectoria(p):
    if not getattr(p.j, "comunidad", None) or V.consultar(p).get("actual", {}).get("epoca") != V.PASADO:
        return None
    linea = V.actual(p)
    diario = linea.get("titanic") if linea else None
    if not isinstance(diario, dict) or not E.local(p):
        return None
    cuerpo = p.j.comunidad.ciclo_vida.get("jugador", {}).get("id")
    carrera = diario.get("trayectoria")
    if cuerpo and diario.get("cuerpo") == cuerpo and isinstance(carrera, dict):
        return carrera
    return None


def registrar(p, anio, vehiculo, titular, recompensa):
    """Reserva el cobro con una sola noticia por año y cuerpo, incluso al reanudar."""
    carrera = _trayectoria(p)
    if carrera is None or anio not in range(1913, 1929):
        return False
    recortes = carrera.setdefault("prensa", [])
    if any(r["anio"] == anio for r in recortes):
        return False
    nombre = (p.j.nombre + " " + p.j.apellido).strip()
    recortes.append({"anio": anio, "vehiculo": vehiculo, "titular": titular, "recompensa": recompensa,
                     "nombre": nombre, "dia": p.dia})
    carrera["fama"] = min(100, 100 * len(recortes) // 16)
    return True


def fama(p):
    return (_trayectoria(p) or {}).get("fama", 0)


def _texto(r):
    return tr("{anio}. {nombre}, {vehiculo}. {titular}").format(**r)


def titulares(p):
    """Archivo completo, incluso después de que dejen de emitir la retrospectiva."""
    return [_texto(r) for r in reversed((_trayectoria(p) or {}).get("prensa", []))]


def retrospectiva(p):
    """La llegada a New Calder da pie a tres días de reportajes sobre los años anteriores."""
    carrera = _trayectoria(p)
    recortes = carrera.get("prensa") if carrera else None
    if recortes and 0 <= p.dia - recortes[-1]["dia"] < 3:
        return carrera
    return None


def en_antena(p):
    carrera = retrospectiva(p)
    if not carrera:
        return ""
    recortes = carrera["prensa"]
    dia = int(p.dia - recortes[-1]["dia"])
    return _texto(recortes[-1 - dia % len(recortes)])


def emitir(carrera):
    """Los boletines recorren el archivo. Consultar el periódico no cambia el turno de la radio."""
    recortes = carrera["prensa"]
    turno = carrera.get("turno_radio", 0) % len(recortes)
    carrera["turno_radio"] = (turno + 1) % len(recortes)
    return _texto(recortes[-1 - turno])


def portada(p, ejemplar, limite):
    """El ejemplar base es compartido por las épocas. Nunca le añadimos datos de un cuerpo."""
    noticia = en_antena(p)
    if not noticia:
        return ejemplar
    secciones = ejemplar["secciones"]
    lista = [noticia] + [t for t in secciones["portada"] if t != noticia]
    return dict(ejemplar, secciones=dict(secciones, portada=lista[:max(1, limite)]))


def reconoce(p, ficha):
    """La difusión crece, pero hay quien nunca sigue la prensa. No se vuelve a tirar al pulsar J."""
    alcance = fama(p)
    if not alcance or E.en_espiritu(p) or posesion_estado.activa(p) or traje_sigilo_estado.activo(p):
        return False
    oyente = (p.j.semilla, ficha.get("nombre"), ficha.get("apellido"))
    return random.Random(str(oyente)).randrange(108) < alcance


def saludo(p, ficha):
    if not reconoce(p, ficha):
        return ""
    cuerpo = p.j.comunidad.ciclo_vida["jugador"]["id"]
    if ficha.get("saludo_prensa") == cuerpo:
        return ""
    ficha["saludo_prensa"] = cuerpo
    recortes = _trayectoria(p)["prensa"]
    r = random.Random(str((ficha.get("nombre"), ficha.get("apellido")))).choice(recortes)
    return tr("¡{nombre}! Te reconozco por las noticias. Recuerdo lo del {anio}.").format(**r) + " " + r["titular"]
