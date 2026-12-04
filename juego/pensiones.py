"""Jubilación voluntaria por trabajo real y pensiones locales persistentes.

El libro de pensiones es independiente del contrato. Cada carrera solo puede
crear una pensión, y el calendario normal arbitra sus pagos diarios.
"""
import math

from .i18n import tr
from .menus import Menu, Opcion


def local(p):
    return not (getattr(p, "en_servidor", False) or getattr(p.app, "enlace", None)
                or p.online_activo() or p.es_anfitrion())


def _entero(v, defecto=0):
    if isinstance(v, bool):
        return defecto
    try:
        n = float(v)
        return max(0, int(n)) if math.isfinite(n) else defecto
    except (TypeError, ValueError, OverflowError):
        return defecto


def _libro(p, crear=False):
    h = p.j.honra
    d = h.get("pensiones")
    if not isinstance(d, dict):
        d = {}
        if crear:
            h["pensiones"] = d
    return d


def _clave(c):
    return "contrato:" + str(c["id"])


def _requisito_anterior(p, c, k):
    from .honrado import AJ
    from . import universidad
    periodos = max(1, math.ceil(AJ("meritos_ascenso") - universidad.atajo_ascenso(p, c)))
    anterior = c["puestos"][max(0, min(len(c["puestos"]) - 1, k - 1))]
    return periodos * max(1, _entero(anterior.get("cupo", 3), 3))


def _progreso(p, c, ct):
    k = max(0, min(len(c["puestos"]) - 1, _entero(ct.get("puesto"))))
    d = ct.get("pension_carrera")
    if not isinstance(d, dict) or d.get("puesto") != k or d.get("v") != 1:
        # Un guardado anterior no prueba cuánto se trabajó en el rango actual.
        d = dict(v=1, puesto=k, turnos=0, parcial=True,
                 requisito=_requisito_anterior(p, c, k))
        ct["pension_carrera"] = d
    d["turnos"] = _entero(d.get("turnos"))
    d["requisito"] = max(1, _entero(d.get("requisito"), _requisito_anterior(p, c, k)))
    d["parcial"] = d.get("parcial") is not False
    return d


def firmado(p, c, ct):
    if not local(p):
        return
    k = _entero(ct.get("puesto"))
    ct["pension_carrera"] = dict(v=1, puesto=k, turnos=0, parcial=False,
                                requisito=_requisito_anterior(p, c, k))


def turno(p, c, ct):
    """Solo se llama después de que el juego anote un turno entero válido."""
    if local(p) and p.j.contrato is ct:
        d = _progreso(p, c, ct)
        d["turnos"] += 1


def ascenso(p, c, ct):
    """Antes del ascenso: conserva los turnos reales que costó ese escalón."""
    if not local(p) or p.j.contrato is not ct:
        return
    anterior = _progreso(p, c, ct)
    nuevo = _entero(ct.get("puesto")) + 1
    requerido = max(1, anterior["turnos"])
    if anterior["parcial"]:
        requerido = max(requerido, _requisito_anterior(p, c, nuevo))
    ct["pension_carrera"] = dict(v=1, puesto=nuevo, turnos=0, parcial=False,
                                requisito=requerido)


def situacion(p):
    if not local(p) or not p.j.contrato:
        return None
    c = p.hon_empleo()
    if not c or not c.get("puestos"):
        return None
    ct = p.j.contrato
    d = _progreso(p, c, ct)
    return dict(contrato=ct, empleo=c, progreso=d,
                maximo=d["puesto"] == len(c["puestos"]) - 1,
                cobrada=_clave(c) in _libro(p),
                lista=d["puesto"] == len(c["puestos"]) - 1 and d["turnos"] >= d["requisito"])


def _sueldo_final(p, c):
    from . import universidad
    # La mejora permanente de la empresa y el título forman parte de la
    # nómina nativa. Las primas de evaluación y pagos por servicios, no.
    return max(0, int(p.hon_sueldo_puesto(c, c["puestos"][-1]) *
                      (1 + universidad.plus_nomina(p, c) / 100.0)))


def _carreras(p, crear=False):
    d = p.j.honra.get("carreras_pension")
    if not isinstance(d, dict):
        d = {}
        if crear:
            p.j.honra["carreras_pension"] = d
    return d


def servicio(p, tipo, nombre, base, antes, despues, cada=8, maximo=4):
    """Una entrega/turno nativo completado; nunca se llama por esperar o cobrar una prima."""
    if not local(p) or not isinstance(tipo, str) or not tipo:
        return
    cada, maximo = max(1, _entero(cada, 8)), _entero(maximo, 4)
    antes, despues = min(maximo, _entero(antes)), min(maximo, _entero(despues))
    libro = _carreras(p, True)
    d = libro.get(tipo)
    if not isinstance(d, dict) or d.get("v") != 1 or d.get("puesto") != antes:
        # No se transforma el contador histórico en trabajo probado en el rango máximo.
        fresco = antes == 0 and _entero(p.j.stats.get("serv_" + tipo)) == 1
        d = dict(v=1, puesto=antes, turnos=0, requisito=cada, parcial=not fresco,
                 base=0, muestras=0, dias=[], nombre=str(nombre))
        libro[tipo] = d
    d["turnos"] = _entero(d.get("turnos")) + 1
    d["requisito"] = max(1, _entero(d.get("requisito"), cada))
    d["maximo"], d["nombre"] = maximo, str(nombre)
    if antes == maximo and _entero(d.get("muestras")) < d["requisito"]:
        if isinstance(base, (int, float)) and not isinstance(base, bool) and math.isfinite(base) and base >= 0:
            d["base"] = _entero(d.get("base")) + int(base)
            d["muestras"] = _entero(d.get("muestras")) + 1
            guardados = d.get("dias")
            dias = sorted({_entero(n) for n in (guardados if isinstance(guardados, list) else [])
                           if isinstance(n, int) and not isinstance(n, bool)})
            if _entero(p.dia) not in dias:
                dias.append(_entero(p.dia))
            d["dias"] = dias
    ajustar_servicio(p, tipo, despues, cada=cada, maximo=maximo)


def ajustar_servicio(p, tipo, despues, cada=8, maximo=4):
    """Un bono nativo puede ascender, pero no equivale a otro turno trabajado."""
    if not local(p):
        return
    libro = _carreras(p)
    d = libro.get(tipo)
    if not isinstance(d, dict) or d.get("v") != 1:
        return
    despues = min(_entero(maximo, 4), _entero(despues))
    if despues <= _entero(d.get("puesto")):
        return
    requerido = max(1, _entero(d.get("turnos")))
    if d.get("parcial") is not False:
        requerido = max(requerido, max(1, _entero(cada, 8)))
    libro[tipo] = dict(v=1, puesto=despues, maximo=_entero(maximo, 4), turnos=0,
                      requisito=requerido, parcial=False, base=0, muestras=0, dias=[],
                      nombre=str(d.get("nombre", tipo)))


def situacion_servicio(p, tipo):
    if not local(p):
        return None
    d = _carreras(p).get(tipo)
    if not isinstance(d, dict) or d.get("v") != 1:
        return None
    if tipo == "policia":
        from .agente import AJ
        maximo = len(AJ.lista("rangos")) - 1
    else:
        from .vida import RANGOS
        maximo = len(RANGOS) - 1
    # Un cambio externo de rango no concede jubilación por un contador antiguo.
    rango = p.rango_policia() if tipo == "policia" else p.rango(tipo)
    necesario = max(1, _entero(d.get("requisito"), 8))
    dias = d.get("dias")
    base_valida = (isinstance(dias, list) and bool(dias)
                   and all(isinstance(n, int) and not isinstance(n, bool) and n >= 0 for n in dias)
                   and len(dias) == len(set(dias)))
    return dict(progreso=d, maximo=d.get("puesto") == maximo and rango == maximo,
                cobrada="oficio:" + tipo in _libro(p),
                lista=d.get("puesto") == maximo and rango == maximo
                and _entero(d.get("turnos")) >= necesario
                and _entero(d.get("muestras")) >= necesario and base_valida)


def _terminar_matching(p, tipos):
    """No concede entregas, ni afecta al trabajo de otra carrera."""
    tipos = set(tipos)
    t = getattr(p, "trabajo", None)
    if t and t.get("tipo") in tipos:
        p.terminar_trabajo(None)
    if "policia" in tipos and p.j.policia:
        p.dejar_policia()
    from .ferrocarril import Cabina
    cabinas = [getattr(p, "_tr_ferro_cabina", None)] + list(p.app.pila)
    vistas = set()
    for c in cabinas:
        if isinstance(c, Cabina) and c.p is p and id(c) not in vistas:
            vistas.add(id(c))
            tipo = "tranviario" if c.tranvia else "mercancias" if c.mercancias else "maquinista"
            if not c.hecho and c.modo == "trabajo" and tipo in tipos:
                c._terminar("jubilacion")
    pendiente = getattr(p, "_tr_siguiente_trabajo", None)
    siguiente = pendiente.get("tipo") if pendiente else None
    if siguiente == "ferroviario":
        siguiente = {"ferro_regional": "maquinista", "ferro_tranvia": "tranviario", "ferro_mercancias": "mercancias"}.get(
            pendiente.get("contexto", {}).get("modelo"))
    if siguiente in tipos:
        from . import trucos_trabajos
        trucos_trabajos.cancelar(p)


def jubilar_servicio(p, tipo, progreso):
    s = situacion_servicio(p, tipo)
    if not s or s["progreso"] is not progreso or not s["lista"] or s["cobrada"]:
        return False
    d = s["progreso"]
    _libro(p, True)["oficio:" + tipo] = dict(v=1, tipo="oficio", empleo=tipo,
        empresa=d["nombre"], puesto=d["puesto"], sueldo=_entero(d.get("base")),
        periodo=len(d["dias"]), ultimo_dia=_entero(p.dia), resto=0, cobrado=0)
    _terminar_matching(p, {tipo})
    p.j.stats["jubilaciones"] = _entero(p.j.stats.get("jubilaciones")) + 1
    p.decir(tr("Te jubilas del oficio de {nombre}. Tu pensión diaria conserva el promedio completo de los ingresos base de los días trabajados al máximo rango; no incluye propinas ni primas variables. Puedes aceptar otro trabajo.").format(nombre=d["nombre"]), True)
    return True


def jubilar(p, contrato):
    """La confirmación pertenece al contrato exacto que se mostró al usuario."""
    s = situacion(p)
    if not s or s["contrato"] is not contrato or not s["lista"] or s["cobrada"]:
        return False
    from .honrado import AJ
    c = s["empleo"]
    sueldo, dias = _sueldo_final(p, c), max(1, AJ.entero("periodo_dias"))
    clave = _clave(c)
    _libro(p, True)[clave] = dict(v=1, empleo=c["id"], empresa=c["empresa"],
                                 puesto=c["puestos"][-1]["nombre"], sueldo=sueldo, periodo=dias,
                                 ultimo_dia=_entero(p.dia), resto=0, cobrado=0)
    tipos = {str(clave).split(":", 1)[1] for clave in c.get("cuenta", []) if str(clave).startswith("oficio:")}
    t = getattr(p, "trabajo", None)
    if t and p.hon_cuenta_turno("oficio:" + str(t.get("tipo"))):
        tipos.add(t["tipo"])
    from . import sucesion_laboral
    sucesion_laboral.cerrar_turnos(p, contrato)
    p.j.contrato = {}
    _terminar_matching(p, tipos)
    p.j.stats["jubilaciones"] = _entero(p.j.stats.get("jubilaciones")) + 1
    p.decir(tr("Te jubilas de {empresa}. Conservas una pensión de {sueldo} euros por cada {dias} días, repartida en pagos diarios. Puedes trabajar en otra empresa y sumar nuevas pensiones.").format(
        empresa=c["empresa"], sueldo=sueldo, dias=dias), True)
    return True


def dia(p):
    """Una vez por fecha real: no paga por abrir menús ni repetir el día."""
    if not local(p) or p.truco("dia_marmota"):
        return 0
    total = 0
    hoy = _entero(p.dia)
    for clave, d in _libro(p).items():
        if not isinstance(clave, str) or not isinstance(d, dict) or d.get("v") != 1:
            continue
        # Un registro inválido no inventa atrasos ni dinero al cargarlo.
        if not all(isinstance(d.get(k), int) and not isinstance(d[k], bool) and d[k] >= 0
                   for k in ("sueldo", "ultimo_dia", "resto")):
            continue
        periodo = d.get("periodo")
        if not isinstance(periodo, int) or isinstance(periodo, bool) or periodo < 1 or d["resto"] >= periodo:
            continue
        dias = hoy - d["ultimo_dia"]
        if dias <= 0:
            continue
        pago, resto = divmod(d["sueldo"] * dias + d["resto"], periodo)
        # Se consume el periodo antes del ingreso para impedir doble callback.
        d["ultimo_dia"], d["resto"] = hoy, resto
        d["cobrado"] = _entero(d.get("cobrado")) + pago
        total += pago
    if total:
        p.hon_ingresar(total, tr("Tus pensiones ingresan {euros} euros en el banco.").format(euros=total))
    return total


def opciones(p, refrescar):
    if not local(p):
        return []
    ops = []
    for clave, d in _libro(p).items():
        if not isinstance(d, dict) or d.get("v") != 1:
            continue
        ops.append(Opcion(tr("Pensión de {empresa}: {sueldo} euros por cada {dias} días, en pagos diarios").format(
            empresa=str(d.get("empresa", clave)), sueldo=_entero(d.get("sueldo")), dias=max(1, _entero(d.get("periodo"), 1))),
            ayuda=(tr("Es el promedio completo de ingresos base por día trabajado durante los servicios exigidos al máximo rango, sin propinas ni primas variables. Se cobra cada día del calendario; las fracciones se conservan.") if d.get("tipo") == "oficio" else tr("Es el sueldo fijo final completo, sin primas variables. La pensión sigue sin contrato y se suma a las de otras carreras. El banco conserva las fracciones para no perder dinero. Con Día de la marmota no se repiten cobros."))))
    for tipo in _carreras(p):
        s = situacion_servicio(p, tipo)
        if not s or s["cobrada"] or not s["maximo"]:
            continue
        d = s["progreso"]
        def confirmar_servicio(tipo=tipo, d=d):
            actual = situacion_servicio(p, tipo)
            if not actual or actual["progreso"] is not d or not actual["lista"] or actual["cobrada"]:
                p.decir(tr("Todavía no puedes jubilarte de este oficio: completa los servicios exigidos con ingresos base registrados en el rango máximo."), True)
                return
            def si():
                p.app.cerrar(menu)
                if jubilar_servicio(p, tipo, d):
                    refrescar()
            menu = Menu(p.app, tr("¿Quieres jubilarte de este oficio?"), [
                Opcion(tr("No, seguir trabajando"), lambda: p.app.cerrar(menu), ayuda=tr("Conserva tu trabajo. La jubilación es voluntaria.")),
                Opcion(tr("Sí, jubilarme y conservar la pensión"), si, ayuda=tr("Termina el servicio actual de este oficio sin inventar entregas ni premios. Conserva la pensión; aceptar otro servicio después es volver a trabajar y no concede una segunda pensión de la misma carrera."))])
            p.app.abrir(menu)
        ops.append(Opcion(tr("Jubilación de {nombre}: {hechos} de {necesarios} servicios al rango máximo").format(
            nombre=d["nombre"], hechos=_entero(d.get("turnos")), necesarios=d["requisito"]), confirmar_servicio,
            ayuda=tr("Debes trabajar al rango máximo tanto como costó el último ascenso. La pensión será el promedio diario completo de la paga base de esos servicios, sin extras variables. Intro pregunta antes de jubilarte.")))
    s = situacion(p)
    if not s or s["cobrada"] or not s["maximo"]:
        return ops
    d, ct = s["progreso"], s["contrato"]

    def confirmar():
        actual = situacion(p)
        if not actual or actual["contrato"] is not ct or not actual["lista"] or actual["cobrada"]:
            p.decir(tr("Todavía no puedes jubilarte de este contrato: completa el trabajo exigido en el puesto máximo."), True)
            return
        def si():
            p.app.cerrar(menu)
            if jubilar(p, ct):
                refrescar()
        menu = Menu(p.app, tr("¿Quieres jubilarte de este empleo?"), [
            Opcion(tr("No, seguir trabajando"), lambda: p.app.cerrar(menu), ayuda=tr("Conserva el contrato y sigue trabajando. La jubilación es voluntaria.")),
            Opcion(tr("Sí, jubilarme y conservar la pensión"), si, ayuda=tr("Termina este contrato y conserva su sueldo fijo final completo como pensión diaria. No vuelve a conceder otra pensión por la misma carrera."))])
        p.app.abrir(menu)

    ops.append(Opcion(tr("Jubilación voluntaria: {hechos} de {necesarios} turnos en el puesto máximo").format(
        hechos=d["turnos"], necesarios=d["requisito"]), confirmar,
        ayuda=tr("Debes completar en el puesto máximo tantos turnos reales como costó el último ascenso. Esperar no cuenta. En guardados anteriores se usa el requisito actual de ascenso. Intro pregunta antes de jubilarte; puedes seguir trabajando.")))
    return ops
