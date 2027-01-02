"""Plan de nacimiento a prisión con el mismo calendario y expedientes que la infancia jugada."""
import copy
import time

from . import ciclo_vida as C, credito_estudios, infancia_estudios, infancia_rutina as R
from . import notas_infancia, prision_prologo, visitas_amistad
from .infancia_actividades import anio_calendario

VISITAS = ("invitar_amigo", "visitar_amigo")


def canjear(s):
    vales = max(0, int(s.datos.get("vales", 0)))
    if vales:
        s.datos["vales"] = 0
        s.datos["vales_canjeados"] = s.datos.get("vales_canjeados", 0) + vales
        s.j.dinero += vales
        credito_estudios.amortizar(s.p, vales)
    return vales


def programar(s):
    if not R.estado(s) or not s.datos.get("inicio_prision"):
        return False
    dias = 18 * C.ANIO - C.cuerpo(s.p)["edad_dias"]
    if dias <= 0:
        return False
    s._programar(max(1, round(dias)) * 1440 - s.p.reloj, cuidado=True)
    s.datos["avance"]["hasta_prision"] = R.estado(s)["persona"]
    return True


def asistencia(s):
    if not 6 <= s.edad < 18:
        return False
    acciones = R.seleccion(s)
    return "centro" in acciones or "casa" in acciones or any(k in acciones for k in (("colegio", "primaria_casa") if s.edad < 12
                                        else ("instituto", "secundaria_casa")))


def _completa(s, ident):
    compras = s.p.sis.infancia_compras
    if compras.tienda(ident):
        return compras.agotada(ident)
    return s.reglas.completada(s.datos, ident, s.p.dia)


def _preparar(s, a, acciones):
    anio = anio_calendario(s.p.dia)
    if a.get("anio_programado") == anio and "visitas" in a:
        return
    a["anio_programado"] = anio
    # Asistir tiene prioridad frente a faltar, nunca se crea una ausencia contradictoria.
    opciones = s.opciones()
    if "plan" in a:
        acciones.update(f["id"] for f in opciones if R.via(f["id"]) in acciones)
    fichas = [f for f in opciones if f["id"] in acciones and not f.get("cuidado")
              and not (f["id"] == "faltar_clase" and (asistencia(s) or s.reglas.asistencia_cubierta(s.datos, s.p.dia)))
              and not _completa(s, f["id"])]
    a["pendientes"] = [f["id"] for f in sorted(fichas, key=lambda f: f["tipo"] != "escuela")]
    a["visitas"] = [v for v in VISITAS if v in acciones and s.edad >= 6
                    and s.datos.get("visitas_plan", {}).get(v) != anio]


def actividades(s, a, acciones):
    """Ambos recorridos usan los mismos horarios, compras, visitas y premios."""
    if acciones.intersection(VISITAS) and not s.datos.get("amistad_persona"):
        acciones.add("amistad")
    _actividades(s, a, acciones)


def _actividades(s, a, acciones):
    _preparar(s, a, acciones)
    p = s.p
    if a["pendientes"]:
        opciones = {f["id"]: f for f in s.opciones()}
        for ident in list(a["pendientes"]):
            f = opciones.get(ident)
            if (not f or ident not in acciones and R.via(ident) not in acciones
                    or _completa(s, ident)):
                a["pendientes"].remove(ident)
                continue
            if f["tipo"] in ("escuela", "ausencia", "nota") and s.edad >= 6 and (p.dia - 1) % 7 >= 5:
                continue
            if f.get("salida") and s.datos.get("sin_salidas_dia") == p.dia:
                continue
            inicio = p.reloj
            if f.get("lugar"):
                if f["lugar"] not in p.lugares:
                    a["pendientes"].remove(ident)
                    continue
                consulta = copy.copy(p)
                while inicio + f["minutos"] < 1440:
                    consulta.reloj = inicio
                    if not s.motivo_lugar(ident, partida=consulta) and p.sis.infancia_compras.abierta(ident, consulta):
                        break
                    inicio = (int(inicio // 60) + 1) * 60
            if inicio + f["minutos"] >= 1440:
                continue
            if inicio > p.reloj:
                s._avanzar_reloj(inicio - p.reloj, cuidado=True, avance=a)
            if not _vigente(s, a):
                return
            if p.sis.infancia_compras.ficha(ident) is not None:
                r = p.sis.infancia_compras.automatica(ident, a)
            else:
                r = s._realizar(ident, avance=a)
            if not _vigente(s, a):
                return
            if r["ok"]:
                a["pendientes"].remove(ident)
    if "deberes" in acciones:
        notas_infancia.corregir_plan(s)
    if "vales" in acciones and s.datos.get("vales"):
        canjear(s)
    for visita in list(a["visitas"]):
        if not s.datos.get("amistad_persona") and not a["pendientes"]:
            a["visitas"].remove(visita)
        elif visitas_amistad.visita_plan(p, a, visita == "invitar_amigo"):
            s.datos.setdefault("visitas_plan", {})[visita] = a["anio_programado"]
            a["visitas"].remove(visita)


def _vigente(s, a):
    return (s._vigente() and not s._muerto() and not a.get("pausado")
            and s.datos.get("fase") == "infancia" and s.datos.get("avance") is a
            and a.get("hasta_prision", a.get("plan")) == R.estado(s).get("persona"))


def paso(s, a):
    """Cada fotograma hace días completos, con opción de pausar y guardar entre ellos."""
    if not _vigente(s, a):
        a["pausado"] = True
        return False
    limite = time.monotonic() + .015
    acciones = set(R.seleccion(s))
    while _vigente(s, a):
        actividades(s, a, acciones)
        if not _vigente(s, a):
            return False
        infancia_estudios.sesion_prision(s, a, acciones)
        if not _vigente(s, a):
            return False
        if not s._avanzar_reloj(1440 - s.p.reloj, cuidado=True, avance=a):
            a["pausado"] = True
            return False
        if s.datos.get("fase") == "transicion":
            s.datos.pop("avance", None)
            return prision_prologo.ingresar(s)
        if time.monotonic() >= limite:
            return True
    return False
