"""Una sucursal real, un jefe real y una sucesión registrada una sola vez.

Los contratos antiguos no inventan un lugar al cargarse. El empleado escoge
explícitamente un centro compatible; solo la muerte del actor ligado a ese
centro abre la herencia o la apropiación. Los servicios originales del lugar
permanecen: locales.py lleva su gestión y su único cobro de cada noche.
"""
import copy
import math
import uuid

from .entidades import Persona
from .i18n import tr
from .menus import Menu, Opcion
from . import locales
from . import museos, trabajos_mundo


CLAVE = "sucesion_laboral"
TAG = "sucesion_laboral"
CUERPO = ("salud", "arma", "estado", "hostil", "activo", "agresor", "provocado", "tr_bolsillo",
          "tr_robo_tomado", "tr_atacante", "dinero", "atracado", "_atraco_pagado", "_atraco_rechazado")


def local(p):
    return not (getattr(p, "en_servidor", False) or getattr(p.app, "enlace", None)
                or p.online_activo() or p.es_anfitrion())


def _numero(v, defecto=0):
    try:
        n = float(v)
        return n if math.isfinite(n) else defecto
    except (TypeError, ValueError, OverflowError):
        return defecto


def estados(p):
    """Leer no inicializa los trucos ni modifica una partida antigua."""
    e = p.j.honra.get(CLAVE, {})
    return e if isinstance(e, dict) else {}


def jefe_propio(p, q):
    """Identidad exacta para los cuidados normales, sin adoptar un homónimo."""
    e = getattr(p, "_sucesion_actores", {}).get(q)
    if local(p) and isinstance(e, dict) and estados(p).get(e.get("lugar")) is e:
        return getattr(q, "_sucesion_jefe", None) == e.get("id") and not e.get("muerto")
    f = getattr(p, "_sucesion_empleados", {}).get(q)
    e = estados(p).get(f.get("lugar")) if isinstance(f, dict) else None
    return bool(local(p) and isinstance(e, dict) and any(x is f for x in e.get("empleados", []))
                and getattr(q, "_sucesion_empleado", None) == f.get("id") and not f.get("muerto"))


def centro_de(p, q):
    if not jefe_propio(p, q):
        return None
    f = getattr(p, "_sucesion_actores", {}).get(q) or getattr(p, "_sucesion_empleados", {}).get(q)
    return p.lugares.get(f["lugar"])


def situar_en_centro(p, q, l):
    """Un centro al aire libre no es una habitación invisible."""
    from . import combate_interiores
    if combate_interiores.es_edificio(l):
        q.necesidades_lugar, q.necesidades_mapa = l.id, l.mapa
    else:
        q.necesidades_lugar = q.necesidades_mapa = None


def _clase_nativa(p, l):
    for c in locales.clases(p):
        if l.id not in (c.get("excepto") or []) and l.id in (c.get("lugares") or []):
            return c
    return next((c for c in locales.clases(p) if l.id not in (c.get("excepto") or [])
                 and l.tipo in (c.get("tipos_lugar") or [])), None)


def candidatos(p, c=None):
    """Centros de las diez carreras; los mods pueden dar IDs explícitos."""
    if not local(p):
        return []
    c = c or p.hon_empleo()
    if not c:
        return []
    empleo = c.get("id")
    explicitos = c.get("lugares_sucesion", [])
    if isinstance(explicitos, str):
        explicitos = [explicitos]
    ids = set(explicitos if isinstance(explicitos, (list, tuple)) else [])
    if empleo == "mineria":
        ids.update(x.get("lugar") for x in trabajos_mundo.MINAS)
    elif empleo == "campo":
        ids.update(x.get("lugar") for x in trabajos_mundo.CAMPOS)
    elif empleo == "naviera":
        ids.update(x.get(k) for x in trabajos_mundo.FERRIS for k in ("origen", "destino"))
    elif empleo == "museos":
        ids.update(x.get("lugar") for x in museos.MUSEOS)
    modelos = {v["id"]: v.get("trabajo") for v in p.datos.get("vehiculos", [])}
    out = []
    for l in p.lugares.values():
        metadato = l.get("empleo_sucesion", [])
        if isinstance(metadato, str):
            metadato = [metadato]
        clase = (_clase_nativa(p, l) or {}).get("id")
        oficio = modelos.get(l.get("vehiculo"))
        coincide = (l.id in ids or empleo in (metadato if isinstance(metadato, (list, tuple)) else [])
                    or empleo == "hosteleria" and (clase in ("bar", "club") or l.tipo == "hotel")
                    or empleo == "comercio" and clase in ("tienda", "ropa", "concesionario")
                    or empleo == "industria" and (clase == "taller" or l.id in ("fabrica", "astillero"))
                    or empleo == "talleres" and clase == "taller"
                    or empleo == "transporte" and oficio in ("taxi", "autobus", "camion", "paqueteria", "grua")
                    or empleo == "emergencias" and (l.tipo in ("hospital", "comisaria") or oficio in ("ambulancia", "bomberos")))
        if coincide:
            out.append(l)
    return sorted(out, key=lambda l: (l.nombre, l.id))


def clase_generica(p, l):
    """Solo un centro ya adquirido aporta una clase de gestión adicional."""
    if not local(p) or l is None:
        return None
    propio = p.j.locales.get(l.id, {})
    c = propio.get("sucesion_clase")
    if not propio.get("sucesion") or propio.get("modo") != "propio" or not isinstance(c, dict):
        return None
    # La clase es parte del bien: un heredero puede recibir el negocio sin
    # recibir el contrato, la jubilación ni el historial personal del difunto.
    return {"id": "centro_laboral", "nombre": l.nombre,
            "ingresos": max(1, int(_numero(c.get("ingresos"), 200))),
            "precio": max(1, int(_numero(c.get("precio"), 10000)))}


def asignar(p, l, contrato=None):
    """El callback conserva el contrato exacto que abrió la elección."""
    ct = p.j.contrato
    if (not local(p) or not ct or contrato is not None and ct is not contrato
            or l not in candidatos(p) or ct.get("sucesion_lugar")
            or l.id in p.j.propiedades or l.id in p.j.locales):
        return False
    e = estados(p).get(l.id)
    if e is not None and (not isinstance(e, dict) or e.get("muerto") or e.get("resuelto") or e.get("desaparecido")):
        return False
    if e is None:
        from .honrado import AJ
        c = p.hon_empleo()
        # Los centros sin clase usan la misma escala de salario/periodo de su
        # carrera. Un mod puede fijar ingresos/valor de esta sucursal concreta.
        diario = max(1, int(_numero(c["puestos"][0].get("sueldo"), 1000) / max(1, AJ("periodo_dias")) * 3))
        nativa = _clase_nativa(p, l) or {}
        base = l.get("ingresos") or nativa.get("ingresos") or diario
        ingresos = max(1, int(_numero(l.get("sucesion_ingresos", c.get("sucesion_ingresos", base)), base)))
        e = {"id": uuid.uuid4().hex, "lugar": l.id, "mapa": l.mapa, "empleo": c["id"],
             "nombre": ct["jefe"], "caracter": ct.get("caracter", ""), "x": l.x, "y": l.y,
             "salud": 80.0, "muerto": False, "resuelto": False, "ingresos": ingresos,
             "valor": max(1, int(_numero(l.get("sucesion_valor", l.get("precio") or nativa.get("precio") or ingresos * 50), ingresos * 50))),
             "saldo": float(ingresos * 3), "reputacion": 55.0, "ultimo_dia": p.dia,
             "ventas": 0.0, "costes": 0.0, "pendientes": [], "ultimo_turno": None,
             "empleados": [{"id": uuid.uuid4().hex, "lugar": l.id, "nombre": tr("Trabajador {n} de {local}").format(n=n, local=l.nombre),
                            "x": l.x + n * 1.5, "y": l.y, "salud": 60.0, "muerto": False, "calidad": 55.0}
                           for n in (1, 2)]}
        p.j.honra.setdefault(CLAVE, {})[l.id] = e
    ct.update(sucesion_lugar=l.id, sucesion_jefe=e["id"], sucesion_contrato=uuid.uuid4().hex,
              jefe=e["nombre"], caracter=e.get("caracter", ct.get("caracter", "")))
    entrando_mapa(p)
    return True


def _desligar(p):
    for q in list(getattr(p, "_sucesion_actores", {})) + list(getattr(p, "_sucesion_empleados", {})):
        if q in p.personas:
            p.personas.remove(q)
        if getattr(p, "objetivo", None) is q:
            p.objetivo = None
    p._sucesion_actores = {}
    p._sucesion_empleados = {}


def guardar(p):
    if not local(p):
        return
    from . import necesidades_npc, ciclo_vida
    cerrar_turnos(p, p.j.contrato)
    for q, e in list(getattr(p, "_sucesion_actores", {}).items()):
        if estados(p).get(e["lugar"]) is not e:
            continue
        if ciclo_vida.activo(p) and not q.muerto:
            ciclo_vida.cuerpo(p, q)
        x, y = necesidades_npc.posicion_guardada(p, q)
        e.update(x=x, y=y, cuerpo=necesidades_npc.guardar_persona(q))
        for k in CUERPO:
            if hasattr(q, k):
                e[k] = copy.deepcopy(getattr(q, k))
        if q.muerto and not e.get("muerto"):
            # Una muerte sin notificación causal nunca se convierte en una
            # herencia limpia al guardar. Tampoco se resucita al cargar.
            e.update(muerto=True, salud=0.0, causa_jugador=None)
    for q, f in getattr(p, "_sucesion_empleados", {}).items():
        e = estados(p).get(f.get("lugar"), {})
        if any(x is f for x in e.get("empleados", [])):
            if ciclo_vida.activo(p) and not q.muerto:
                ciclo_vida.cuerpo(p, q)
            x, y = necesidades_npc.posicion_guardada(p, q)
            f.update(x=x, y=y, muerto=bool(q.muerto), cuerpo=necesidades_npc.guardar_persona(q))
            for k in CUERPO:
                if hasattr(q, k):
                    f[k] = copy.deepcopy(getattr(q, k))


def cambiar_mapa(p):
    guardar(p)
    _desligar(p)


def cargar(p):
    _desligar(p)                  # nunca guardar actores de la partida anterior
    # Partida restaura primero sus NPC nativos y necesidades; después llama
    # entrando_mapa. Cargar aquí también duplicaría actores en ese intervalo.


def entrando_mapa(p):
    if not local(p):
        _desligar(p)
        return
    from . import necesidades_npc
    runtime = getattr(p, "_sucesion_actores", {})
    validos = estados(p)
    for q, e in list(runtime.items()):
        if validos.get(e["lugar"]) is not e or e.get("mapa") != p.mundo.id or e.get("desaparecido"):
            if q in p.personas:
                p.personas.remove(q)
            runtime.pop(q)
        elif q not in p.personas and not q.muerto:
            # Una retirada ajena no autoriza a duplicar un actor vivo.
            p.personas.append(q)
    for lid, e in validos.items():
        l = p.lugares.get(lid)
        if (not isinstance(e, dict) or l is None or e.get("lugar") != lid or e.get("mapa") != l.mapa
                or l.mapa != p.mundo.id or e.get("muerto") or e.get("resuelto") or e.get("desaparecido")
                or not e.get("id") or any(f is e for f in runtime.values())):
            continue
        q = Persona("civil", _numero(e.get("x"), l.x), _numero(e.get("y"), l.y), e["nombre"])
        q.estado = "quieto"
        situar_en_centro(p, q, l)
        necesidades_npc.cargar_persona(q, e.get("cuerpo"))
        if necesidades_npc.dentro(p, q) is l:
            situar_en_centro(p, q, l)  # corrige centros exteriores de guardados anteriores, no un cuidado en otro local
        for k in CUERPO:
            if k in e:
                setattr(q, k, copy.deepcopy(e[k]))
        q.tag, q._sucesion_jefe = TAG, e["id"]
        q.empleo_temporal = copy.deepcopy(e.get("empleo_temporal", {}))
        if q.empleo_temporal:
            q.ficha = dict(getattr(q, "ficha", None) or {}, empleo=l.id)
        q.salud = max(0.0, _numero(q.salud))
        if q.salud <= 0:
            e.update(muerto=True, causa_jugador=e.get("causa_jugador"))
            continue
        p.personas.append(q)
        runtime[q] = e
    p._sucesion_actores = runtime
    empleados = getattr(p, "_sucesion_empleados", {})
    for q, f in list(empleados.items()):
        e = validos.get(f.get("lugar"), {})
        if e.get("mapa") != p.mundo.id or f.get("desaparecido") or not any(x is f for x in e.get("empleados", [])):
            if q in p.personas:
                p.personas.remove(q)
            empleados.pop(q)
    for e in validos.values():
        if not isinstance(e, dict) or e.get("mapa") != p.mundo.id or e.get("lugar") not in p.lugares:
            continue
        for f in e.get("empleados", []):
            if f.get("muerto") or f.get("desaparecido") or any(x is f for x in empleados.values()):
                continue
            q = Persona("civil", f["x"], f["y"], f["nombre"])
            q.estado = "quieto"
            l = p.lugares[e["lugar"]]
            situar_en_centro(p, q, l)
            necesidades_npc.cargar_persona(q, f.get("cuerpo"))
            if necesidades_npc.dentro(p, q) is l:
                situar_en_centro(p, q, l)
            for k in CUERPO:
                if k in f:
                    setattr(q, k, copy.deepcopy(f[k]))
            q.tag, q._sucesion_empleado = TAG, f["id"]
            if q.salud <= 0:
                f["muerto"] = True
                continue
            p.personas.append(q)
            empleados[q] = f
    p._sucesion_empleados = empleados


def turno(p, c, ct):
    """Anota solo un turno realmente completado; tres servicios siguen siendo uno."""
    if not local(p) or ct is not p.j.contrato or not ct.get("calidad"):
        return
    e = estados(p).get(ct.get("sucesion_lugar"))
    if not e or e.get("muerto") or e.get("resuelto") or e.get("desaparecido") or ct.get("sucesion_jefe") != e["id"]:
        return
    indice = len(ct["calidad"]) - 1
    clave = [ct["sucesion_contrato"], ct.get("fin"), indice]
    if e.get("ultimo_turno") == clave:
        return
    e["ultimo_turno"] = clave
    e.setdefault("pendientes", []).append({"clave": clave, "calidad": ct["calidad"][indice]})


def cerrar_turnos(p, ct):
    """Lee la nota definitiva, incluida la puesta por la jornada jugada."""
    if not local(p):
        return
    for e in estados(p).values():
        for turno_pendiente in e.pop("pendientes", []):
            contrato, fin, indice = turno_pendiente["clave"]
            calidad = turno_pendiente["calidad"]
            if (ct.get("sucesion_contrato") == contrato and ct.get("fin") == fin
                    and indice < len(ct.get("calidad", []))):
                calidad = ct["calidad"][indice]
            calidad = min(100., max(0., _numero(calidad, 55)))
            e["reputacion"] = .75 * _numero(e.get("reputacion"), 55) + .25 * calidad
            for f in e.get("empleados", []):
                if not f.get("muerto") and not f.get("desaparecido"):
                    f["calidad"] = .85 * _numero(f.get("calidad"), 55) + .15 * calidad
            e["turnos_buenos"] = int(e.get("turnos_buenos", 0)) + int(calidad >= 75)
        e["pendientes"] = []


def dia(p):
    """Contabilidad de días nuevos, nunca del tiempo real ni del reloj rebobinado."""
    if not local(p):
        return
    cerrar_turnos(p, p.j.contrato)
    for q, f in getattr(p, "_sucesion_empleados", {}).items():
        f["muerto"], f["salud"] = bool(q.muerto), max(0., q.salud)
    for e in estados(p).values():
        if e.get("muerto") or e.get("resuelto") or e.get("desaparecido") or e.get("empleo_temporal"):
            continue
        dias = max(0, int(p.dia) - int(e.get("ultimo_dia", p.dia)))
        if not dias:
            continue
        e["ultimo_dia"] = int(p.dia)
        vivos = [f for f in e.get("empleados", []) if not f.get("muerto") and not f.get("desaparecido") and _numero(f.get("salud"), 60) > 0]
        calidad = sum(_numero(f.get("calidad"), 55) for f in vivos) / max(1, len(vivos))
        servicio = (calidad + _numero(e.get("reputacion"), 55)) / 2.
        ventas = int(e["ingresos"] * (.25 + .75 * servicio / 100.) * len(vivos) / 2.) * dias
        costes = int(e["ingresos"] * (.4 + .1 * len(vivos))) * dias
        e["saldo"] = _numero(e.get("saldo")) + ventas - costes
        e["ventas"] = _numero(e.get("ventas")) + ventas
        e["costes"] = _numero(e.get("costes")) + costes
        if e["saldo"] < 0 and not e.get("oferta"):
            e["oferta"] = {"id": uuid.uuid4().hex, "precio": max(1, int(e["valor"] * .6)), "dia": p.dia}


def _puede_comprar(p, l, oferta=None):
    e = estados(p).get(l.id) if l is not None else None
    return bool(local(p) and p.lugares.get(l.id) is l and e and not e.get("muerto") and not e.get("resuelto") and not e.get("desaparecido")
                and e.get("oferta") and (oferta is None or e["oferta"].get("id") == oferta)
                and l.id not in p.j.propiedades and l.id not in p.j.locales)


def comprar(p, l, oferta):
    if not _puede_comprar(p, l, oferta):
        return False
    e = estados(p)[l.id]
    vendedor = p.sis.patrimonio_epocas.titular_nucleo(l)
    precio = e["oferta"]["precio"]
    if not p.pagar(precio):
        return False
    nuevo = locales._estado_nuevo(p, l, "sin_dueno")
    nuevo.update(modo="propio", como="compraventa", dueno=e["nombre"], sucesion=e["id"], rencor=0., barrio_tuyo=False,
                 sucesion_clase={"ingresos": e["ingresos"], "precio": e["valor"]})
    p.j.locales[l.id] = nuevo
    if vendedor and vendedor[1] is e:
        p.sis.patrimonio_epocas.venta_nucleo(l, vendedor, precio)
    else:
        e.update(resuelto="compra", saldo=_numero(e.get("saldo")) + precio, precio_pagado=precio)
    if p.j.contrato.get("sucesion_jefe") == e["id"]:
        cerrar_turnos(p, p.j.contrato)
        p.j.contrato = {}
    p.j.stats["centros_comprados"] = p.j.stats.get("centros_comprados", 0) + 1
    p.son("llaves_local", cat="interfaz")
    return True


def _confirmar_compra(p, l):
    e = estados(p).get(l.id, {})
    if not _puede_comprar(p, l):
        return
    oferta, precio = e["oferta"]["id"], e["oferta"]["precio"]
    def aceptar():
        p.app.cerrar(m)
        if comprar(p, l, oferta):
            locales.menu_local(p, l)
    m = Menu(p.app, tr("{jefe} ofrece vender {local} por {euros} euros. ¿Lo compras?").format(jefe=e["nombre"], local=l.nombre, euros=precio), [
        Opcion(tr("Sí, comprar y dirigir este centro"), aceptar, callado=True,
               ayuda=tr("Pagas el precio una sola vez con tu dinero. El jefe vende porque las pérdidas reales han agotado la caja. No es una herencia ni una toma por la fuerza.")),
        Opcion(tr("No, decidir más tarde"), lambda: p.app.cerrar(m), ayuda=tr("Conservas tu dinero y la oferta queda pendiente mientras el jefe siga vivo."))])
    p.app.abrir(m)


def baja(p, q, causa_jugador, autor=None):
    """Recibe causalidad del combate; no la deduce de culpa legal o cercanía."""
    if not local(p) or not q.muerto:
        return False
    e = getattr(p, "_sucesion_actores", {}).get(q)
    if (not e or estados(p).get(e["lugar"]) is not e or e.get("muerto")
            or getattr(q, "_sucesion_jefe", None) != e["id"]):
        return False
    return _registrar_baja(p, e, causa_jugador, getattr(autor, "nombre", None))


def _registrar_baja(p, e, causa_jugador, autor=None):
    ct = p.j.contrato
    titular = bool(ct.get("sucesion_lugar") == e["lugar"] and ct.get("sucesion_jefe") == e["id"])
    e.update(muerto=True, salud=0.0, causa_jugador=causa_jugador if type(causa_jugador) is bool else None,
             dia_muerte=p.dia, beneficiario=ct.get("sucesion_contrato") if titular else None,
             autor=autor)
    return True


def registro_actor(p, q):
    """Solo el actor que pertenece al registro; nunca un homónimo."""
    e = getattr(p, "_sucesion_actores", {}).get(q)
    if e and estados(p).get(e.get("lugar")) is e and getattr(q, "_sucesion_jefe", None) == e.get("id"):
        return e
    f = getattr(p, "_sucesion_empleados", {}).get(q)
    e = estados(p).get(f.get("lugar"), {}) if f else {}
    if f and any(x is f for x in e.get("empleados", [])) and getattr(q, "_sucesion_empleado", None) == f.get("id"):
        return f
    return None


def cuerpos_guardados(p, crear=False):
    """Los mismos cuerpos de la sucursal también existen fuera del mapa."""
    if not local(p):
        return
    from . import ciclo_vida
    for lid, e in estados(p).items():
        l = p.lugares.get(lid)
        if l is None or e.get("lugar") != lid or e.get("mapa") != l.mapa:
            continue
        for r in [e] + list(e.get("empleados", [])):
            if not isinstance(r, dict) or not r.get("id") or r.get("lugar") != lid:
                continue
            datos = r.get("cuerpo", {})
            if not isinstance(datos, dict):
                datos = {}
            c = datos.get("ciclo_vida")
            if crear and not r.get("muerto") and not r.get("desaparecido") and (not isinstance(c, dict) or not c.get("id")):
                r["cuerpo"] = datos
                c = datos["ciclo_vida"] = ciclo_vida.nuevo_cuerpo(p, 45 if r is e else 30, "laboral:" + r["id"])
            if isinstance(c, dict) and c.get("id"):
                yield r, c


def baja_guardada(p, r, c, causa_jugador, autor=None):
    """La vida notifica el cuerpo exacto fallecido, sin fabricar una Persona."""
    if not local(p) or not c.get("muerto") or r.get("muerto"):
        return False
    e = estados(p).get(r.get("lugar"))
    if e is r and e.get("cuerpo", {}).get("ciclo_vida") is c:
        return _registrar_baja(p, e, causa_jugador, autor)
    if e and any(f is r for f in e.get("empleados", [])) and r.get("cuerpo", {}).get("ciclo_vida") is c:
        r.update(muerto=True, salud=0., causa_jugador=bool(causa_jugador), dia_muerte=p.dia)
        return True
    return False


def _puede(p, l, robar):
    e = estados(p).get(l.id) if l is not None else None
    return bool(local(p) and p.lugares.get(l.id) is l and isinstance(e, dict) and e.get("muerto")
                and not e.get("resuelto") and e.get("beneficiario")
                and e.get("causa_jugador") is robar and l.id not in p.j.propiedades and l.id not in p.j.locales)


def adquirir(p, l, robar=False):
    """Una decisión explícita: nunca entrega dinero ni crea otro cobrador."""
    if not _puede(p, l, robar):
        return False
    e = estados(p)[l.id]
    nuevo = locales._estado_nuevo(p, l, "sin_dueno")
    nuevo.update(modo="propio", como="sucesion_robo" if robar else "herencia", dueno=e["nombre"],
                 sucesion=e["id"], rencor=0.0, barrio_tuyo=False,
                 sucesion_clase={"ingresos": e["ingresos"], "precio": e["valor"]})
    e["resuelto"] = "robo" if robar else "herencia"   # consumir antes de sonido/menús/callbacks
    p.j.locales[l.id] = nuevo
    ct = p.j.contrato
    if ct.get("sucesion_jefe") == e["id"] and ct.get("sucesion_contrato") == e["beneficiario"]:
        cerrar_turnos(p, ct)
        p.j.contrato = {}
    clave = "centros_apropiados" if robar else "centros_heredados"
    p.j.stats[clave] = p.j.stats.get(clave, 0) + 1
    if robar:
        p.cambiar_ciudadania(-locales.AJ("prestigio_fuerza"))
        p.hon_sospechar(locales.AJ("sospecha_fuerza"))
        p.delito(locales.AJ("delito_amenaza"), tr("apropiarte de un centro de trabajo"))
    p.son("llaves_local", cat="interfaz")
    return True


def _confirmar(p, l, robar):
    app = p.app
    def aceptar():
        app.cerrar(m)
        if adquirir(p, l, robar):
            locales.menu_local(p, l)
    m = Menu(app, tr("¿Robar y dirigir {local}?").format(local=l.nombre) if robar else tr("¿Aceptar la herencia de {local}?").format(local=l.nombre), [
        Opcion(tr("Sí, dirigir este centro"), aceptar, callado=True,
               ayuda=tr("Solo adquieres este centro. Sus servicios y misiones siguen funcionando. Lo gestionas con personal, encargado, precios, horario y mejoras; sus ingresos normales llegan cada noche.")),
        Opcion(tr("No, decidir más tarde"), lambda: app.cerrar(m), ayuda=tr("No cambia la propiedad ni se cobra nada."))])
    app.abrir(m)


def opciones_lugar(p, l):
    if not local(p):
        return []
    if _puede_comprar(p, l):
        e = estados(p)[l.id]
        return [Opcion(tr("Comprar este centro en pérdidas: {euros} euros").format(euros=e["oferta"]["precio"]), lambda: _confirmar_compra(p, l),
                       ayuda=tr("La misma oferta de tu jefe está disponible aquí y en el menú de tu contrato del móvil. La caja, las ventas y los costes son persistentes; no se paga hasta confirmar."))]
    if _puede(p, l, False):
        return [Opcion(tr("Heredar y dirigir este centro de trabajo"), lambda: _confirmar(p, l, False),
                       ayuda=tr("Tu jefe murió sin que tú causaras su muerte. Puedes aceptar este centro sin exigir un ascenso ni pagar su compra. Te pregunta antes; no concede una pensión automáticamente."))]
    if _puede(p, l, True):
        return [Opcion(tr("Robar y dirigir este centro de trabajo"), lambda: _confirmar(p, l, True),
                       ayuda=tr("Causaste la muerte de tu jefe: no puedes heredar legítimamente. Puedes apropiarte del centro, con pérdida de prestigio, sospecha y las consecuencias normales de un delito presenciado. Te pregunta antes."))]
    return []


def _elegir_centro(p):
    ct = p.j.contrato
    def elegir(l):
        if asignar(p, l, ct):
            p.app.cerrar(m)
            p.decir(tr("Tu centro de trabajo es {local}. Tu jefe, {jefe}, tiene allí su puesto.").format(local=l.nombre, jefe=ct["jefe"]), True)
    opciones = [Opcion(l.nombre, lambda l=l: elegir(l), ayuda=tr("Vincula este único centro al contrato y sitúa allí a tu jefe real. No cambia la propiedad, no termina misiones ni añade salarios."))
                for l in candidatos(p) if l.id not in p.j.propiedades and l.id not in p.j.locales
                and not estados(p).get(l.id, {}).get("muerto") and not estados(p).get(l.id, {}).get("desaparecido")]
    m = Menu(p.app, tr("Elegir tu centro de trabajo"), opciones or [Opcion(tr("No hay un centro compatible disponible"),
             ayuda=tr("Un empleo de un mod puede indicar sus centros mediante lugares_sucesion o empleo_sucesion. No se inventa una propiedad ni un jefe para un lugar inexistente."))])
    p.app.abrir(m)


def opciones_contrato(p):
    if not local(p) or not p.j.contrato:
        return []
    lid = p.j.contrato.get("sucesion_lugar")
    l = p.lugares.get(lid)
    if l is None:
        return [Opcion(tr("Elegir el centro donde trabaja tu jefe"), lambda: _elegir_centro(p),
                       ayuda=tr("Elige una sucursal real compatible con tu empleo. Ese jefe conserva su identidad, salud y pertenencias al guardar o cambiar de mapa. Solo su muerte real permite heredar o apropiarte de ese centro."))]
    e = estados(p).get(l.id, {})
    return [Opcion(tr("Centro de trabajo: {local}").format(local=l.nombre), lambda: p.gps_a_lugar(l),
                   ayuda=tr("Marca en el GPS tu centro exacto. Su jefe es una persona del mundo: su muerte y su causa se guardan, sin sustituirla por otra persona que tenga el mismo nombre.")),
            Opcion(tr("Caja del centro: {saldo} euros; ventas acumuladas: {ventas}; costes acumulados: {costes}").format(
                saldo=int(_numero(e.get("saldo"))), ventas=int(_numero(e.get("ventas"))), costes=int(_numero(e.get("costes")))),
                   ayuda=tr("Tus turnos buenos mejoran la reputación del centro y el trabajo de sus empleados reales. Las ventas y los costes de cada día cambian la caja del jefe. Solo unas pérdidas que agoten esa caja originan una oferta de venta."))] + opciones_lugar(p, l)


def renunciar(p, l):
    """El jefe muerto no vuelve ni ofrece tributo al abandonar la gestión."""
    if local(p) and p.j.locales.get(l.id, {}).get("sucesion"):
        p.j.locales.pop(l.id)
