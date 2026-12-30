"""Conversión del objetivo real seleccionado: desaparición, nunca una muerte."""
import copy
import math
import uuid

from .entidades import Objeto, Persona, Vehiculo
from .i18n import tr
from . import vehicle_conversion as VC, necesidades_npc as N
from . import misiones_seguimiento as S
from . import ciclo_vida as C, equipo_especial as E
from . import desapariciones_noticias as D, nucleo_estado as NE, seleccion_robo


def _personas(p):
    return list(p.personas) + [q for v in p.vehiculos if not v.muerto
                               for q in getattr(v, "pasajeros", ())]


def valido(p, o):
    if (o is None or NE.estate(p, o) or NE.pareja_penal(p, o) or getattr(o, "desaparecido", False) or getattr(o, "_convertido", False)
            or getattr(o, "_convirtiendo", False)
            or any(getattr(o, k, None) is not None for k in ("po_id", "pe_id", "id_red"))):
        return False
    if isinstance(o, Persona):
        return o in _personas(p) and o.tipo != "jugador" and not o.muerto and o.salud > 0 and not N.oculto(p, o)
    if isinstance(o, Vehiculo):
        return (o in p.vehiculos and not o.muerto and o.salud > 0 and o is not p.j.veh
                and not getattr(o, "vehiculo_inventario", None) and not p.sis.rutinas_vehiculos.no_danar(o, p.j))
    if isinstance(o, Objeto):
        return o in p.objetos and not getattr(o, "recogido", False)
    return S.valido(p, o)


def solicitado(p):
    """La elección expresa vigente; un GPS automático no elige por el jugador."""
    return seleccion_robo.obtener_seleccion(p)


def seleccionado(p):
    # La elección expresa sigue siendo una referencia real, nunca un nombre o coordenadas.
    o = solicitado(p)
    return o if valido(p, o) else None


def cantidad_segura(valor):
    try:
        n = float(valor)
        return max(0, int(n)) if math.isfinite(n) else 0
    except (TypeError, ValueError, OverflowError):
        return 0


def valor(p, o):
    if isinstance(o, Vehiculo):
        return VC.quote(p, o)
    if isinstance(o, Persona) or not isinstance(o, Objeto):
        from .trucos import AJ
        return cantidad_segura(AJ("conversion_persona_euros"))
    if o.tipo == "valor":
        from .mochila import CATALOGO
        return cantidad_segura(CATALOGO.get(getattr(o, "item", None), {}).get("valor", o.valor))
    if o.tipo in ("arma", "municion"):
        a = p.armas_d.get(getattr(o, "arma", None), {})
        if o.tipo == "arma":
            return cantidad_segura(a.get("precio", 0))
        return cantidad_segura(cantidad_segura(o.valor) * cantidad_segura(a.get("precio_balas", 0)) / max(1, cantidad_segura(a.get("balas", 1))))
    if o.tipo == "casete":
        return cantidad_segura(p.precio("casete_premio", 250))
    return cantidad_segura(o.valor)


def _registro(p):
    t = p.tru()
    if not isinstance(t.get("conversiones_objetivo"), dict):
        t["conversiones_objetivo"] = {"v": 1, "recibos": {}, "casetes": []}
    return t["conversiones_objetivo"]


def casete_convertido(p, clave):
    e = (getattr(p.j, "trucos", None) or {}).get("conversiones_objetivo", {})
    return isinstance(e, dict) and clave in e.get("casetes", [])


def _tarea(t, o):
    if not isinstance(t, dict):
        return False
    if any(t.get(k) is o for k in ("veh", "veh_objetivo", "objeto", "objetivo", "persona")):
        return True
    return any(any(q is o for q in t.get(k, ())) for k in ("enemigos", "veh_enemigos", "personas", "sospechosos")
               if isinstance(t.get(k, ()), (list, tuple)))


def _desvincular_tareas(p, o):
    tripulacion = ((p.mision or {}).get("captura") or {}).get("tripulacion", ())
    if _tarea(p.mision, o) or o in tripulacion or S.valido(p, o):
        p.abandonar_mision()  # no baja, explosión, premio ni paso completado
    if _tarea(p.trabajo, o):
        p.terminar_trabajo(tr("El objetivo ha desaparecido; el servicio termina sin premio."))
    if o in (getattr(p, "guerra", None) or {}).get("vivos", ()):
        p.guerra_retirada(callar=True, definitiva=True)


def _marcar_persona(p, q):
    fuente = E.fuente_id(q)
    c = C.cuerpo(p, q)
    c["desaparecido"] = True
    q.desaparecido = True
    # Los registros propios conservan identidad y salud: no se llama a baja().
    for nombre in ("_familia_actores", "_sucesion_actores", "_sucesion_empleados"):
        runtime = getattr(p, nombre, {})
        r = runtime.pop(q, None)
        if r is not None:
            r["desaparecido"] = True
            if nombre.startswith("_sucesion"):
                r["cuerpo"] = N.guardar_persona(q)
    for grupo in ("familia", "sociales", "personal_cuidados", "residentes"):
        for r in (getattr(p.j, "ciclo_vida", {}) or {}).get(grupo, {}).values():
            if r.get("cuerpo", {}).get("id") == c.get("id"):
                r["desaparecido"] = True
    if getattr(q, "de_banda", False) and getattr(q, "bid", None) is not None:
        bid = getattr(q, "bid", None)
        antes = len(p.j.banda_gente)
        p.j.banda_gente[:] = [f for f in p.j.banda_gente if f.get("id") != bid]
        p.j.banda = max(0, p.j.banda - (antes - len(p.j.banda_gente)))
        getattr(p, "_necesidades_npc", {}).get("miembros", {}).pop(str(bid), None)
    if q.tipo == "perro" and p.perro() is q:
        p.j.perro, p.j.perro_en_casa = None, False
    return fuente, copy.deepcopy(c)


def _retirar(p, o):
    listas = [p.personas, p.objetos]
    escena = getattr(p, "_combate_interior", None)
    if escena is not None:
        listas += [escena.gente, escena.objetos]
        contexto = getattr(escena, "_contexto", None)
        if contexto:
            listas += [contexto[0].get("personas", []), contexto[0].get("objetos", [])]
            if contexto[0].get("objetivo") is o:
                contexto[0]["objetivo"] = None
    for lista in listas:
        lista[:] = [q for q in lista if q is not o]
    for v in p.vehiculos:
        if o in getattr(v, "pasajeros", ()):
            era_conductor = getattr(v, "conductor", None) is o or v.pasajeros[0] is o
            v.pasajeros[:] = [q for q in v.pasajeros if q is not o]
            if getattr(v, "conductor", None) is o:
                v.conductor = None
            if era_conductor:
                v.vel = v.vel_obj = 0.
                v.ia = "aparcado"
            v.ocupado = bool(v.pasajeros)
            v.hostil = any(q.hostil and not q.muerto for q in v.pasajeros)
            if not v.pasajeros:
                v.desplegado = True
                v.tag = None
    for k in ("canal", "ch_pasos"):
        canal = getattr(o, k, None)
        if canal is not None:
            canal.parar()
    if p.objetivo is o:
        p.objetivo = None
    for k in ("_q_objeto_mision", "_q_referencia_mision"):
        if getattr(p, k, None) is o:
            p.__dict__.pop(k, None)
    p.gps = VC._gps_sin(p.gps, o)
    p.gps_cancelado = VC._gps_sin(getattr(p, "gps_cancelado", None), o)
    p.radar_lista, p.radar_idx = [], -1


def _retirar_objeto_guardado(p, o):
    """Retirar también la ficha que materializa el mismo objeto, sin recogerlo."""
    t = p.tru()
    token = getattr(o, "_tr_arrojada", None)
    if token is not None:
        filas = t.get("arrojadas", [])
        filas[:] = [f for f in filas if not (f.get("id") == token and f.get("mapa") == p.mundo.id)]
    token = getattr(o, "tr_obstaculo", None)
    if token is not None:
        filas = t.get("obstaculos", {}).get("mapas", {}).get(p.mundo.id, [])
        filas[:] = [f for f in filas if f.get("id") != token]


def convertir(p):
    if not VC.enabled(p) or p.transicion:
        return False, tr("Activa la conversión de vehículos en tu partida local.")
    o = solicitado(p)
    if getattr(o, "vehiculo_inventario", None):
        return False, p.motivo_ajeno(o)
    if not valido(p, o):
        return False, tr("No tienes un objetivo real disponible elegido con Q, Tabulador o B.")
    if isinstance(o, Vehiculo):
        return VC.convert_target(p, o)
    evidencia = D.capturar(p, o)
    euros, nombre, recibo = valor(p, o), o.nombre, uuid.uuid4().hex
    o._convirtiendo = True
    try:
        fuente, cuerpo = (None, None)
        if isinstance(o, Persona):
            fuente, cuerpo = _marcar_persona(p, o)
        elif isinstance(o, Objeto):
            _retirar_objeto_guardado(p, o)
        _desvincular_tareas(p, o)
        _retirar(p, o)
        o.desaparecido = o._convertido = True
        e = _registro(p)
        if isinstance(o, Objeto) and o.tipo == "casete" and o.tag not in e["casetes"]:
            e["casetes"].append(o.tag)
        e["recibos"][recibo] = {"id": recibo, "fuente": fuente, "nombre": nombre, "tipo": o.tipo,
                                "mapa": p.mundo.id, "euros": euros, "cuerpo": cuerpo}
        p.j.dinero += euros
        p.j.stats["dinero_ganado"] = p.j.stats.get("dinero_ganado", 0) + euros
        p.j.stats["objetivos_convertidos"] = p.j.stats.get("objetivos_convertidos", 0) + 1
        p.trucos_usar()
        p.son("dinero", cat="interfaz")
        if evidencia is not None:
            D.registrar(p, o, evidencia=evidencia, recibo=recibo)
        return True, tr("{nombre} desaparece. Recibes {euros} euros de la conversión.").format(nombre=nombre, euros=euros)
    finally:
        o._convirtiendo = False
