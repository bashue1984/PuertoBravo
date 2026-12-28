"""Plan optativo de la infancia. Los días de curso nunca sustituyen a la edad del cuerpo."""
import copy
import math
import time

from . import ciclo_vida as C, infancia_estudios as estudios
from .infancia_actividades import DIAS_ANIO, anio_calendario

CENTRO = ("preescolar", "colegio", "instituto")
CASA = ("primaria_casa", "secundaria_casa")
FORMAL = CENTRO[1:] + CASA
PRIMARIA = 6 * DIAS_ANIO
FINAL = 2 * PRIMARIA


def estado(s):
    d = s.datos.get("plan_escolar")
    if not isinstance(d, dict) or d.get("persona") != C.cuerpo(s.p).get("id"):
        return {}
    return d


def activo(s):
    return estado(s).get("activo") is True


def cursos(s):
    n = estado(s).get("dias", 0)
    return min(FINAL, max(0, n)) if type(n) is int else 0


def terminado(s):
    return cursos(s) == FINAL


def via(ident):
    return "centro" if ident in CENTRO else "casa" if ident in CASA else ident


def elegible(s, ficha):
    return (ficha.get("tipo") in ("escuela", "juego", "amistad")
            and not ficha.get("prueba") and not ficha.get("cuidado")
            and ficha.get("grupo") != "compras_acompanadas"
            and s.p.sis.infancia_compras.ficha(ficha["id"]) is None)


def seleccion(s):
    ids = estado(s).get("acciones", [])
    return [x for x in ids if isinstance(x, str)] if isinstance(ids, list) else []


def activar(s):
    d = estado(s)
    if not d:
        d = s.datos["plan_escolar"] = {"persona": C.cuerpo(s.p)["id"], "acciones": []}
    d["activo"] = not activo(s)
    return d["activo"]


def elegir(s, ident, incluir):
    d = estado(s)
    if not activo(s):
        return
    acciones = seleccion(s)
    k = via(ident)
    if incluir and k not in acciones:
        acciones.append(k)
    elif not incluir and k in acciones:
        acciones.remove(k)
    d["acciones"] = acciones
    if k in ("casa", "centro") and not incluir:
        d.pop("adelantar", None)


def edad_actividad(s, ident, edad):
    if ident in ("deberes", "nota_clase") and terminado(s):
        return 18
    if ident in FORMAL or ident == "faltar_clase":
        if terminado(s):
            return 18
        if 6 <= edad < 12 and cursos(s) >= PRIMARIA:
            return 12
    return edad


def opciones(s):
    edad = s.edad
    fichas = s.reglas.opciones(edad)
    escolar = edad_actividad(s, "colegio", edad)
    if escolar != edad:
        fichas = [a for a in fichas if a["id"] not in FORMAL and a["id"] != "faltar_clase"]
        fichas.extend(a for a in s.reglas.opciones(escolar) if a["id"] in FORMAL or a["id"] == "faltar_clase")
    if terminado(s):
        fichas = [a for a in fichas if a["id"] not in ("deberes", "nota_clase")]
    return fichas


def registrar(s, ficha):
    if not activo(s) or not elegible(s, ficha):
        return
    ident = ficha["id"]
    elegir(s, ident, True)
    d = estado(s)
    if ident in FORMAL and "dias" not in d:
        # Al activar el plan tarde, se empieza en el curso de la edad actual.
        # No se añaden asistencias ni calificaciones de cursos anteriores.
        d["dias"] = max(0, min(11, int(s.edad) - 6)) * DIAS_ANIO


def asistencia(s):
    if not 6 <= s.edad < 18 or not activo(s) or terminado(s):
        return set()
    vias = {via(k) for k in FORMAL if via(k) in seleccion(s)
            and s.reglas.completada(s.datos, k, s.p.dia)}
    # Si se estrena el año en fin de semana, conserva la matrícula hasta el lunes.
    if not vias and (s.p.dia - 1) % 7 >= 5 and estado(s).get("ultimo_dia") == s.p.dia - 1:
        return set(estado(s).get("matricula", ())).intersection(seleccion(s))
    return vias


def acelerable(s):
    return len(asistencia(s)) == 2 and not estado(s).get("adelantar")


def adelantar(s):
    if not acelerable(s):
        return False
    estado(s)["adelantar"] = True
    return True


def ritmo(s):
    vias = asistencia(s)
    if len(vias) == 2:
        return 4 if estado(s).get("adelantar") else 2
    return len(vias)


def al_dia(s):
    """Liquida el día transcurrido antes de que cambien el año y la edad."""
    n = ritmo(s)
    if not n:
        return
    d = estado(s)
    if d.get("ultimo_dia") == s.p.dia:
        return
    d["matricula"] = sorted(asistencia(s))
    d["ultimo_dia"] = s.p.dia
    d["dias"] = min(FINAL, cursos(s) + n)


def _duracion(s, edad):
    dias = max(1, math.ceil((edad * C.ANIO - C.cuerpo(s.p)["edad_dias"]) / C.velocidad(s.p)))
    return dias * 1440 - s.p.reloj


def programar(s):
    destino = s.reglas.siguiente_edad(s.edad)
    s._programar(_duracion(s, destino), cuidado=True)
    a = s.datos["avance"]
    a.update(plan=estado(s)["persona"], edad_objetivo=destino, velocidad=C.velocidad(s.p),
             curso_objetivo=PRIMARIA if s.edad < 12 and cursos(s) < PRIMARIA else FINAL,
             escuela_terminada=terminado(s), salto_ofrecido=acelerable(s))
    return True


def _llegada(s, a):
    return (s.edad + 1e-9 >= a["edad_objetivo"]
            or not a["escuela_terminada"] and cursos(s) >= a["curso_objetivo"])


def _pendientes(s, a):
    anio = anio_calendario(s.p.dia)
    if a.get("anio_programado") != anio:
        acciones = seleccion(s)
        filas = [f for f in s.opciones() if elegible(s, f) and via(f["id"]) in acciones
                 and not s.reglas.completada(s.datos, f["id"], s.p.dia)]
        a["pendientes"] = [f["id"] for f in sorted(filas, key=lambda f: f["tipo"] != "escuela")]
        a["anio_programado"] = anio
    return a["pendientes"]


def _sesiones(s, a):
    pendientes = _pendientes(s, a)
    if not pendientes:
        return
    p = s.p
    opciones_dia = {f["id"]: f for f in s.opciones()}
    for ident in list(pendientes):
        ficha = opciones_dia.get(ident)
        if (ficha is None or not elegible(s, ficha) or via(ident) not in seleccion(s)
                or s.reglas.completada(s.datos, ident, p.dia)):
            pendientes.remove(ident)
            continue
        if ficha["tipo"] == "escuela" and s.edad >= 6 and (p.dia - 1) % 7 >= 5:
            continue
        if ficha.get("salida") and s.datos.get("sin_salidas_dia") == p.dia:
            continue
        inicio = p.reloj
        if ficha.get("lugar"):
            if ficha["lugar"] not in p.lugares:
                pendientes.remove(ident)
                continue
            consulta = copy.copy(p)
            while inicio + ficha["minutos"] < 1440:
                consulta.reloj = inicio
                if not s.motivo_lugar(ident, partida=consulta):
                    break
                inicio = (int(inicio // 60) + 1) * 60
        if inicio + ficha["minutos"] >= 1440:
            continue
        if inicio > p.reloj:
            s._avanzar_reloj(inicio - p.reloj, cuidado=True, avance=a)
        if s._muerto() or not s._vigente() or s.datos.get("fase") != "infancia":
            return
        resultado = s._realizar(ident, avance=a)
        if resultado["ok"]:
            pendientes.remove(ident)
        elif resultado["motivo"] == "interrumpida":
            a["pausado"] = True
            return


def paso(s, a):
    """Mantiene las pausas y los plazos de salud incluso al envejecer a 0,01."""
    if not activo(s) or a.get("plan") != estado(s).get("persona"):
        s.datos.pop("avance", None)
        return False
    if C.velocidad(s.p) != a["velocidad"]:
        a.update(restante=_duracion(s, a["edad_objetivo"]), velocidad=C.velocidad(s.p))
    limite = time.monotonic() + .012
    while True:
        if not s._vigente() or s._muerto() or a.get("pausado"):
            return False
        if _llegada(s, a) or s.datos.get("fase") != "infancia":
            s.datos.pop("avance", None)
            return True
        _sesiones(s, a)
        if s._muerto() or not s._vigente() or a.get("pausado"):
            return False
        if not a.get("salto_ofrecido") and acelerable(s):
            s.datos.pop("avance", None)
            return True
        if s.p.truco("dia_marmota"):
            a["pausado"] = True
            return False
        if a["escuela_terminada"] and not _llegada(s, a):
            aviso = estudios.sesion(s, a, seleccion(s))
            if aviso or _llegada(s, a) or s.datos.get("fase") != "infancia":
                a["aviso_estudios"] = aviso
                s.datos.pop("avance", None)
                return True
        if not s._avanzar_reloj(1440 - s.p.reloj, cuidado=True, avance=a):
            a["pausado"] = True
            return False
        if s._muerto() or not s._vigente():
            return False
        if _llegada(s, a) or s.datos.get("fase") != "infancia":
            s.datos.pop("avance", None)
            return True
        if time.monotonic() >= limite:
            return True
