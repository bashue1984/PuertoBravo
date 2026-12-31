"""Formas espirituales del núcleo: una identidad y un actor, sin perfil de jugador."""
import copy
import math
import uuid

from . import nucleo_estado as NE, ciclo_vida as C, ciclo_epocas as CE, discapacidad
from . import necesidades_npc as N, espiritu as E, posesion_estado as PE
from . import sucesion_laboral as SL, familia_origen, karma_vidas
from .i18n import tr
from .menus import Opcion


def _num(v, defecto=0.0):
    return float(v) if isinstance(v, (int, float)) and math.isfinite(v) else defecto


def _actual(r):
    return (isinstance(r, dict) and isinstance(r.get("cuerpo"), str) and bool(r["cuerpo"])
            and isinstance(r.get("vida"), dict) and r["vida"].get("id") == r["cuerpo"])


def _por_cuerpo(p, ident):
    if not N.local(p) or not isinstance(ident, str):
        return None
    return next((r for k, r in NE.miembros(p).items() if _actual(r)
                 and r.get("id") == k and r["cuerpo"] == ident), None)


def canonico(p, cuerpo):
    """Vincula el cuerpo actual durante carga; nunca resuelve un ID archivado."""
    if not isinstance(cuerpo, dict):
        return None
    r = _por_cuerpo(p, cuerpo.get("id"))
    return r["vida"] if r is not None else None


def _recibo_valido(r, fila, ident):
    prueba = fila.get("nucleo_transicion")
    vinculos = r.get("vinculos", [])
    ultimo = vinculos[-1] if isinstance(vinculos, list) and vinculos else None
    fisico = fila["cuerpo"]
    return (isinstance(prueba, dict) and isinstance(ultimo, dict)
            and prueba.get("miembro") == r["id"] and bool(r.get("necesidades_id"))
            and fisico.get("necesidades_id") == r["necesidades_id"]
            and prueba.get("necesidades_id") == r["necesidades_id"]
            and ident in (ultimo.get("anterior"), ultimo.get("nuevo"))
            and all(prueba.get(k) == ultimo.get(k) for k in ("recibo", "anterior", "nuevo"))
            and ultimo.get("nuevo") == r["cuerpo"])


def instantanea(p, fila):
    """Un recibo explícito permite migrar solo la última sustitución corporal."""
    if not isinstance(fila, dict) or not isinstance(fila.get("cuerpo"), dict):
        return True
    fisico = fila["cuerpo"]
    cuerpo = fisico.get("ciclo_vida")
    if not isinstance(cuerpo, dict):
        return True
    actual = _por_cuerpo(p, cuerpo.get("id"))
    if actual is not None:
        identidad = actual.get("necesidades_id")
        if identidad is not None and fisico.get("necesidades_id") != identidad:
            return False
        if "nucleo_transicion" in fila and not _recibo_valido(actual, fila, cuerpo["id"]):
            return False
        fisico["ciclo_vida"] = actual["vida"]
        return True
    historicos = [r for r in NE.miembros(p).values() if _actual(r)
                  and cuerpo.get("id") in r.get("cuerpos", ())]
    if not historicos:
        return "nucleo_transicion" not in fila
    if len(historicos) != 1 or not _recibo_valido(historicos[0], fila, cuerpo["id"]):
        return False
    fisico["ciclo_vida"] = historicos[0]["vida"]
    return True


def registros(p, vistos):
    """También envejece una identidad del núcleo sin avatar ni fila cargada."""
    for r in NE.miembros(p).values():
        if (_actual(r) and r["cuerpo"] not in vistos and not r["vida"].get("desaparecido")
                and CE.vigente(p, cuerpo=r["vida"])):
            vistos.add(r["cuerpo"])
            yield None, r["vida"], None


def _identidad_actor(p, q):
    """Misma prioridad que C.cuerpo, sin crear una vida al examinar a un tercero."""
    propia = NE.identidad(p, q)
    if getattr(q, "tag", None) == SL.TAG:
        r = SL.registro_actor(p, q)
        if r is not None:
            datos = r.get("cuerpo") or {}
            return NE.identidad(p, datos.get("ciclo_vida")) or propia or "laboral:" + r["id"]
    ficha = getattr(q, "ficha", None)
    pid = getattr(q, "_vida_social_id", None) or (ficha.get("contacto_id") if isinstance(ficha, dict) else None)
    if pid and any(f.get("id") == pid for f in p.dato_adulto("personas")):
        clave = "social:" + str(pid)
        vida = getattr(p.j, "ciclo_vida", None) or {}
        r = vida.get("sociales", {}).get(clave)
        return NE.identidad(p, r.get("cuerpo")) if isinstance(r, dict) else propia or clave
    return propia


def _actores(p, ident):
    if not isinstance(ident, str) or not ident:
        return []
    gente = list(N.actores(p))
    contexto = getattr(getattr(p, "_combate_interior", None), "_contexto", None)
    if contexto:
        exterior = contexto[0]
        candidatos = list(exterior.get("personas", [])) + [q for v in exterior.get("vehiculos", [])
                      if not v.muerto for q in getattr(v, "pasajeros", ())]
        gente += [q for q in candidatos if N.humano(q) and q not in gente]
    # Solo la coincidencia se vincula a su registro canónico, incluso al cargar una copia.
    return [q for q in gente if _identidad_actor(p, q) == ident and C.cuerpo(p, q).get("id") == ident]


def _filas(p, r):
    filas = []
    ident = r.get("necesidades_id")
    if not ident:
        return filas
    for mapa, grupo in (getattr(p, "_necesidades_npc", {}) or {}).get("mapas", {}).items():
        for fila in grupo:
            f = fila.get("cuerpo", {}) if isinstance(fila, dict) else {}
            if (isinstance(f, dict) and f.get("necesidades_id") == ident
                    and isinstance(f.get("ciclo_vida"), dict)
                    and f["ciclo_vida"].get("id") == r["cuerpo"]):
                filas.append((mapa, fila))
    bid = str(r.get("banda", ""))
    miembros = (getattr(p, "_necesidades_npc", {}) or {}).get("miembros", {})
    ficha = next((f for f in p.j.banda_gente if isinstance(f, dict) and f.get("id") == int(bid)), None) if bid.isdecimal() else None
    fila = miembros.get(bid) if isinstance(miembros, dict) else None
    if ficha is not None and NE.banda(p, ficha) is r and isinstance(fila, dict):
        f = fila.get("cuerpo", {})
        if (isinstance(f, dict) and f.get("necesidades_id") == ident
                and isinstance(f.get("ciclo_vida"), dict) and f["ciclo_vida"].get("id") == r["cuerpo"]):
            filas.append((fila.get("mapa", p.mundo.id), fila))
    interiores = getattr(p.j.comunidad, "interiores", {})
    personal = interiores.get("personal", {}) if isinstance(interiores, dict) else {}
    for clave, fila in personal.items() if isinstance(personal, dict) else ():
        if not isinstance(fila, dict) or fila.get("rol") != "cajero" or fila.get("origen") != "interior_tienda":
            continue
        mapa, lugar = fila.get("mapa"), fila.get("lugar")
        mundo = p.mapas.get(mapa)
        if mundo is None or lugar not in mundo.lugares or clave != str(mapa) + "::" + str(lugar):
            continue
        f = fila.get("cuerpo", {})
        if (isinstance(f, dict) and f.get("necesidades_id") == ident
                and isinstance(f.get("ciclo_vida"), dict) and f["ciclo_vida"].get("id") == r["cuerpo"]):
            filas.append((mapa, fila))
    rutinas = getattr(p.sis, "rutinas_vehiculos", None)
    if rutinas is not None:
        filas.extend(rutinas.filas_nucleo(r))
    return filas


def _resolver(p, q):
    r = NE.ficha(p, q)
    if (not _actual(r) or r["vida"].get("muerto") or r["vida"].get("desaparecido")
            or not CE.vigente(p, cuerpo=r["vida"])):
        return None
    actores = _actores(p, r["cuerpo"])
    filas = _filas(p, r)
    if len(actores) > 1 or len(filas) > 1:
        return None
    if not isinstance(q, (dict, str)) and (not actores or actores[0] is not q):
        return None
    if actores:
        actor = actores[0]
        N._preparar(p, actor)
        if r.get("necesidades_id") not in (None, actor.necesidades_id):
            return None
        r["necesidades_id"] = actor.necesidades_id
    return r, actores[0] if actores else None, filas


def _cambio(p, r, recibo, forma):
    if r.get("familia") or r["id"] == "locutorio:encarna":
        familia_origen.actualizar_trato(p)
    r["generacion_forma"] = max(0, int(_num(r.get("generacion_forma")))) + 1
    p.eventos.emitir("nucleo_espiritu_cambia", miembro=r["id"], cuerpo=r["cuerpo"],
                     recibo=recibo, forma=forma)


def entrar(p, q, causa="voluntad"):
    datos = _resolver(p, q)
    if datos is None:
        return False
    r, actor, filas = datos
    if NE.espiritual(p, r["vida"]):
        return False
    vida = r["vida"]
    recibo = uuid.uuid4().hex
    # La fase precede cualquier aviso. No hay baja, botín ni premio de herencia.
    r["espiritual"] = {"forma": "espiritu", "cuerpo": r["cuerpo"], "recibo": recibo,
                       "causa": causa}
    vida.pop("agonia", None)
    vida.pop("minutos_rapidos", None)
    vida.pop("edad_rapida_inicial", None)
    vida["enfermedad"] = {}
    discapacidad.entrar(vida)
    if actor is not None:
        _sanar(actor, p)
        NE.necesidades(p, actor)
    for _, fila in filas:
        if actor is not None:
            fila["salud"] = actor.salud
            fila["cuerpo"] = N.guardar_persona(actor)
        else:
            _sanar_fila(fila)
        fila["cuerpo"]["ciclo_vida"] = vida
    _cambio(p, r, recibo, "espiritu")
    p.decir(tr("{nombre} vuelve al espíritu y conserva su identidad y sus pertenencias.").format(nombre=r.get("nombre", "")), True)
    return True


def vejez(p, cuerpo):
    """El núcleo usa el umbral espiritual; el resto conserva su vida nativa."""
    r = NE.ficha(p, cuerpo)
    if not _actual(r):
        return False
    if cuerpo.get("agonia", {}).get("causa") == "vejez":
        cuerpo.pop("agonia", None)
    if (_num(cuerpo.get("edad_dias")) >= E.edad_espiritu() * C.ANIO
            and not NE.espiritual(p, cuerpo)):
        entrar(p, cuerpo, "vejez")
    return True


def limite(p, cuerpo, normal):
    return E.edad_espiritu() * C.ANIO if NE.miembro(p, cuerpo) else normal


def _sanar(actor, p):
    actor.salud = max(_num(actor.salud), N.salud_referencia(p, actor))
    actor.lesion_npc = {}
    actor.__dict__.pop("caida_cotidiana", None)
    actor.__dict__.pop("_trayecto_caida", None)
    actor.t_gas = actor.ko = 0.0
    actor.reducido = False
    for k in N.CAMPOS_NPC:
        setattr(actor, k, 0.)
    actor.__dict__.pop('cafeina', None)
    equipo = getattr(actor, "equipo_especial", None)
    if isinstance(equipo, dict):
        for k in ("aturdido", "dormido"):
            equipo.pop(k, None)
    control = getattr(actor, "control_actor", None)
    if isinstance(control, dict):
        control["aliento"] = 100.0


def _sanar_fila(fila):
    f = fila["cuerpo"]
    equipo = f.get("equipo_especial", {})
    referencia = _num(equipo.get("salud_sin_lesion"), 50.) if isinstance(equipo, dict) else 50.
    fila["salud"] = max(_num(fila.get("salud")), referencia)
    f["lesion_npc"] = {}
    f.pop("caida_cotidiana", None)
    for k in ("t_gas", "ko"):
        f.pop(k, None)
    f.pop("reducido", None)
    f.pop("cafeina", None)
    for k in N.CAMPOS_NPC:
        f[k] = 0.0
    if isinstance(equipo, dict):
        for k in ("aturdido", "dormido"):
            equipo.pop(k, None)
    if isinstance(f.get("control_actor"), dict):
        f["control_actor"]["aliento"] = 100.0


def reencarnar(p, q):
    datos = _resolver(p, q)
    if datos is None:
        return False
    r, actor, filas = datos
    if not NE.espiritual(p, r["vida"]):
        return False
    anterior = r["cuerpo"]
    recibo = uuid.uuid4().hex
    nuevo = C.nuevo_cuerpo(p, E.edad_nueva())
    discapacidad.renovar(r["vida"], nuevo)
    karma_vidas.renovar(r["vida"], nuevo)
    for k in ("reloj_id", "epoca_vida", "marca", "marca_salud"):
        if k in r["vida"]:
            nuevo[k] = r["vida"][k]
    if not p.sis.nucleo.religar(r["id"], anterior, nuevo, recibo):
        return False
    vida = r["vida"]
    r["espiritual"] = {"forma": "fisica", "cuerpo": r["cuerpo"], "recibo": recibo}
    if actor is not None:
        actor.ciclo_vida = vida
        _sanar(actor, p)
    # Actualiza las referencias de familia/contacto que ya pertenecían al miembro.
    e = C.estado(p)
    for grupo, clave in (("familia", r.get("familia")), ("sociales", C._clave_social(r["social"]) if r.get("social") else None)):
        registro = e.get(grupo, {}).get(clave) if clave is not None else None
        if isinstance(registro, dict) and registro.get("cuerpo", {}).get("id") in (anterior, vida["id"]):
            registro["cuerpo"] = vida
    for _, fila in filas:
        if actor is not None:
            for k in N._BASE:
                if hasattr(actor, k):
                    fila[k] = copy.deepcopy(getattr(actor, k))
            fila["cuerpo"] = N.guardar_persona(actor)
        else:
            _sanar_fila(fila)
        fila["nucleo_transicion"] = dict(miembro=r["id"], necesidades_id=r["necesidades_id"],
                                         anterior=anterior, nuevo=vida["id"], recibo=recibo)
        fila["cuerpo"]["ciclo_vida"] = vida
    _cambio(p, r, recibo, "fisica")
    p.decir(tr("{nombre} se reencarna a los {edad} años. Sigue siendo la misma persona del núcleo.").format(
        nombre=r.get("nombre", ""), edad=E.edad_nueva()), True)
    return True


def opciones(p, q, valida=lambda: True):
    """Peticiones con contexto: el miembro conserva su propio actor y sus bienes."""
    r = NE.ficha(p, q)
    if r is None:
        return []
    jugador, mundo, firma = p.j, p.mundo, PE.firma(p)
    cuerpo = r["cuerpo"]
    fase = copy.deepcopy(r.get("espiritual", {}))
    def vigente():
        actual = NE.ficha(p, q)
        return (valida() and NE.local(p) and p.j is jugador and p.mundo is mundo
                and PE.firma(p) == firma and actual is r and r["cuerpo"] == cuerpo
                and r.get("espiritual", {}) == fase)
    def entrar_ahora():
        return entrar(p, q) if vigente() else False
    def reencarnar_ahora():
        return reencarnar(p, q) if vigente() else False
    if NE.espiritual(p, q):
        return [Opcion(tr("Pedir al miembro que se reencarne"), reencarnar_ahora,
                       ayuda=tr("Conserva sus poderes, recuerdos, afecto y matrimonio en el cuerpo nuevo. Sus padres siguen siendo la Diosa Madre y Dios Padre."))]
    return [Opcion(tr("Pedir al miembro que vuelva al espíritu"), entrar_ahora,
                   ayuda=tr("Continúa actuando por sí mismo, con sus pertenencias y sin sufrir una muerte física."))]
