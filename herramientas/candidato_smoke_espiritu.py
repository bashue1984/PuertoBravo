"""Sondas del alma y de los recursos sobre los módulos reales de la distribución."""
import copy
import json
import math

COMPROBACIONES = (
    "historical_native_distinct_bodies",
    "historical_native_return_and_world_accounts",
    "historical_native_completed_ending_unlock",
    "spirit_native_observer_attack_guard",
    "spirit_native_reincarnation_body_health_and_world",
    "spirit_native_saved_soul",
    "spirit_native_tenth_unlimited_progress",
    "hospital_native_body_and_finances",
    "spirit_native_new_game_reset",
    "milk_npc_native_route_and_saved_actor",
    "milk_npc_native_finite_wage",
    "electric_native_payment_and_charge",
    "bottle_native_backed_refund_once",
    "furniture_native_condition_repair",
)


def _adulto(app, pygame, nativas):
    p = nativas["_adulto"](app, pygame)
    for k, v in dict(vida_realista=False, ciclo_vida=False, muerte_permanente=False,
                    impuestos_facturas=False, mundo_se_abre=False, varios_protagonistas=True,
                    brotes_ficticios=False, brotes_delictivos=False).items():
        p.cfg[k] = v
    p.j.hambre = p.j.sed = p.j.sueno = 0.
    p.j.salud = p.j.salud_max
    p.sis.produccion_sustancias.estado()
    # La primera captura compara libros ya inicializados, igual que el guardado
    # nativo que precede al cambio de cuerpo y a la salida de un mapa.
    p.sis.herencias_hogares.estado()
    p.sis.rutinas_vehiculos.guardar()
    from juego import reloj_epocas as RE
    RE.guardar(p)
    return p


def _ir(p, ident, pygame, nativas):
    nativas["_al_juego"](p.app, pygame)
    l = p.lugares[ident]
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
        nativas["_al_juego"](p.app, pygame)
    p.j.x, p.j.y = l.x, l.y
    return l


def _diferencias_mundo(actual, esperado, ruta="", salida=None):
    """Diagnóstico acotado de la sesión sintética, sin volcar el mundo entero."""
    salida = [] if salida is None else salida
    if len(salida) >= 20 or actual == esperado:
        return salida
    if isinstance(actual, dict) and isinstance(esperado, dict):
        for clave in sorted(set(actual) | set(esperado)):
            _diferencias_mundo(actual.get(clave, "<ausente>"), esperado.get(clave, "<ausente>"),
                               ruta + "." + str(clave), salida)
    else:
        salida.append({"ruta": ruta, "actual": repr(actual)[:200], "esperado": repr(esperado)[:200]})
    return salida


def _mundo_igual(p, esperado):
    from juego import mundo_compartido as MC
    actual = MC.capturar(p.j)
    if actual != esperado:
        print("DIFERENCIAS MUNDO:", json.dumps(_diferencias_mundo(actual, esperado), ensure_ascii=False), flush=True)
    return actual == esperado


def _mundo_transcurrido(p, antes, minutos):
    esperado = copy.deepcopy(antes)
    e = esperado["empresa_temporal"]["relojes"]
    f = e["epocas"][e["actual"]]
    dias, hora = divmod(f["reloj"] + minutos, 1440)
    f.update(dia=f["dia"] + int(dias), reloj=hora, minutos=f["minutos"] + minutos)
    e["total"] += minutos
    return _mundo_igual(p, esperado)


def _salida_propiedades(p):
    """Captura bienes del dueño saliente antes del cruce, nunca del resultado."""
    from juego import ciclo_vida as C, empresa_temporal as ET, vidas_epocas as V
    from juego import reloj_epocas as RE

    empresa = ET.consultar(p)
    pausa = empresa.get("propiedades_pausa", {})
    cuerpo, era = C.cuerpo(p)["id"], RE.epoca(p)
    linea = V.actual(p)
    titulos = (empresa.get("patrimonio", {}).get("lineas", {}).get(linea["id"], {}).get("titulos", {})
               if linea is not None else {})
    propios = set(p.j.propiedades) | {k for k, e in p.j.locales.items() if e.get("modo") == "propio"}
    activo = RE.transcurrido(p, era)
    cursor = pausa.get("dias", {}).get(cuerpo + ":" + era, activo)
    if era == "1929":
        cursor += max(0, math.floor((activo - cursor) / 1440)) * 1440
    return {"cuerpo": cuerpo, "epoca": era, "minutos": RE.transcurrido(p),
        "resto": pausa.get("salidas", {}).get(cuerpo, {}).get("resto", 0.),
        "bienes": sorted(propios - set(titulos)), "activo_resto": max(0., activo - cursor),
        "proyectos": list(p.j.constructor.get("proyectos", {})),
        "talleres": [l.id for l in p.imp_tuyos("taller_armas")]}


def _propiedades_viaje(empresa, salida, cuerpo_destino, destino):
    """Predice los recibos de ausencia sin alterar ni excluir una caja o un plano."""
    relojes = empresa["relojes"]
    e = empresa.setdefault("propiedades_pausa", {"salidas": {}, "dias": {}, "politica": 0})
    origen = salida["epoca"]
    activo = relojes["epocas"][origen]["minutos"]
    if origen == "1929":
        e["dias"][salida["cuerpo"] + ":" + origen] = activo - salida["activo_resto"]
    e["salidas"][salida["cuerpo"]] = copy.deepcopy(salida)
    retorno = e["salidas"].get(cuerpo_destino)
    resto_activo = retorno.get("activo_resto", 0.) if retorno else 0.
    e["dias"][cuerpo_destino + ":" + destino] = relojes["epocas"][destino]["minutos"] - resto_activo
    e["fecha_rentas"] = relojes["epocas"][destino]["dia"]
    if retorno and retorno["epoca"] == destino and retorno["minutos"] is not None:
        minutos = max(0., relojes["total"] - retorno["minutos"]) + retorno.get("resto", 0.)
        # Estas sondas cruzan sin esperar días: no hay ingresos que normalizar.
        if minutos >= 1440:
            raise RuntimeError("La sonda de cruce no admite una liquidación diaria implícita")
        retorno["minutos"], retorno["resto"] = None, minutos


def _mundo_viaje(p, antes, numero, origen, destino, cuerpo_origen, cuerpo_destino, salida_propiedades):
    """Solo permite el recibo del cruce real; todas las cajas y los planos siguen íntegros."""
    from juego import mundo_compartido as MC, empresa_temporal as ET
    from juego import viajes_temporales as VT, vidas_epocas as V, patrimonio_epocas as P

    actual = MC.capturar(p.j)
    esperado = copy.deepcopy(antes)
    empresa = esperado["empresa_temporal"]
    anterior = empresa.get("viajes", {})
    viaje = ET.consultar(p).get("viajes", {}).get("ultimo")
    linea = V.actual(p)
    if not isinstance(viaje, dict) or linea is None:
        return {"recibo": False, "mundo": False}
    ident = viaje.get("id")
    relojes = empresa["relojes"]
    salida = relojes["epocas"][origen]
    llegada = relojes["epocas"].setdefault(destino, dict(dia=salida["dia"], reloj=salida["reloj"], minutos=0.))
    relojes["actual"] = destino
    datos = {"numero": numero, "origen": origen, "destino": destino, "linea": linea["id"],
             "cuerpo_id": cuerpo_origen, "cuerpo_destino": cuerpo_destino, "dia": salida["dia"]}
    valido = (isinstance(ident, str) and len(ident) == 32
        and all(c in "0123456789abcdef" for c in ident)
        and set(viaje) == set(datos) | {"id"}
        and all(viaje.get(k) == v for k, v in datos.items())
        and numero == anterior.get("contador", 0) + 1
        and ident not in empresa["patrimonio"]["llegadas"]
        and VT.vigente(p, viaje, completado=True)
        and (p.dia, p.reloj) == (llegada["dia"], llegada["reloj"]))
    valido = valido and salida_propiedades["cuerpo"] == cuerpo_origen and salida_propiedades["epoca"] == origen
    if numero == 1:
        # La vivienda inicial entra en los títulos compartidos antes de calcular
        # la ausencia del dueño. No tiene hipoteca, alquiler ni actividad comercial.
        valido = valido and origen == "presente" and salida_propiedades["bienes"] == ["casa_abuela"]
        salida_propiedades = dict(salida_propiedades, bienes=[])
        empresa["premisas"] = {"v": 1, "lineas": {linea["id"]: {}}}
    _propiedades_viaje(empresa, salida_propiedades, cuerpo_destino, destino)
    empresa["viajes"] = {"contador": numero, "pendiente": None, "ultimo": dict(datos, id=ident)}
    patrimonio = empresa["patrimonio"]
    cartera = patrimonio["lineas"].setdefault(linea["id"], {"titulos": {}, "retirados": []})
    cartera["ultima_llegada"] = numero
    if numero == 1:
        cartera["titulos"]["casa_abuela"] = {"id": "casa_abuela", "imperio": False}
    valido = valido and p.j.propiedades.count("casa_abuela") == 1
    if origen == "1929" and "pb1929_casa_familiar" in cartera["titulos"]:
        puesto = cartera["titulos"]["pb1929_casa_familiar"]["empresa"]["antiguo_propietario"]
        puesto["recibos"].append("viaje:" + ident)
    patrimonio["llegadas"][ident] = {"linea": linea["id"], "numero": numero,
        "cuerpo": cuerpo_destino, "dias": P.dias_acumulados() if origen == "1929" else 0,
        "negocios": 0, "rentas": 0}
    # No se transportó equipo ni se fabricó nada: el resto del libro, incluidos sus planos, debe ser idéntico.
    if actual != esperado:
        print("DIFERENCIAS MUNDO:", json.dumps(_diferencias_mundo(actual, esperado), ensure_ascii=False), flush=True)
    return {"recibo": valido, "mundo": actual == esperado}


def _espiritu(app, pygame, recibo, comprobar, elegir, nativas):
    from juego import ciclo_vida as C, espiritu_estado as E, menus_espiritu as UI
    from juego import mundo_compartido as MC, patrimonio_epocas as P, vehiculos_epocas as VE
    from juego.entidades import Persona

    p = _adulto(app, pygame, nativas)
    p.j.dinero, p.j.hab["punteria"], p.j.objetos["linterna"] = 4321, 1234, 3
    C.cuerpo(p)["edad_dias"] = 33 * C.ANIO
    presente = C.cuerpo(p)["id"]
    p.sis.bienestar.estado()
    p.sis.bienestar.recibir_impuestos(17)
    p.sis.reparto_leche.resumen()
    P.libro(p)
    VE.estado(p)
    salida = _salida_propiedades(p)
    mundo = MC.capturar(p.j)
    _ir(p, "pb1929_casa_familiar", pygame, nativas)
    pasado = C.cuerpo(p)["id"]
    cuentas = _mundo_viaje(p, mundo, 1, "presente", "1929", presente, pasado, salida)
    comprobar(recibo, COMPROBACIONES[0],
        pasado != presente and C.edad(p) == 18 and p.j.hab["punteria"] == 1234
        and p.j.dinero != 4321 and p.j.objetos.get("linterna") != 3
        and all(cuentas.values()) and not E.datos(p).get("revelada")
        and not p.sis.espiritu.entrar(), world_criteria=cuentas)
    casa = p.lugares["pb1929_casa_familiar"]
    p.j.dinero = P.precio(p, casa) + 123
    comprado = P.comprar(p, casa)
    salida = _salida_propiedades(p)
    mundo = MC.capturar(p.j)
    p.j.objetos["linterna"] = 1
    _ir(p, "casa_abuela", pygame, nativas)
    cuentas = _mundo_viaje(p, mundo, 2, "1929", "presente", pasado, presente, salida)
    regreso = (comprado and casa.id in p.j.propiedades and all(cuentas.values())
        and C.cuerpo(p)["id"] == presente and C.edad(p) == 33
        and p.j.dinero == 4321 and p.j.objetos["linterna"] == 3)
    salida = _salida_propiedades(p)
    mundo = MC.capturar(p.j)
    _ir(p, "pb1929_casa_familiar", pygame, nativas)
    cuentas_vuelta = _mundo_viaje(p, mundo, 3, "presente", "1929", presente, pasado, salida)
    comprobar(recibo, COMPROBACIONES[1],
        regreso and C.cuerpo(p)["id"] == pasado and p.j.dinero == 123
        and p.j.objetos["linterna"] == 1 and casa.id in p.j.propiedades
        and all(cuentas_vuelta.values()), return_world_criteria=cuentas, next_world_criteria=cuentas_vuelta)
    m = copy.deepcopy(next(m for m in p.datos["misiones"] if m["id"] == "ncf1"))
    p.iniciar_mision(m)
    if not p.mision or p.mision["def"]["id"] != "ncf1":
        comprobar(recibo, COMPROBACIONES[2], False, mission_start=False)
    p._completar_mision()
    nativas["_al_juego"](app, pygame)
    comprobar(recibo, COMPROBACIONES[2], "ncf1" in p.completadas and E.datos(p).get("fin_1929"))
    p.j.hab["punteria"], p.j.salud_max, p.j.salud = 1234, 125, 125
    p.j.heridas.zonas, p.j.heridas.sangra, p.j.heridas.shock = {"pierna": 1}, 30, True
    p.j.salud_vida.enferma = {"id": "gripe", "hasta": p.dia + 10}
    p.j.salud_vida.muletas, p.j.salud_vida.seguro = p.dia + 5, True
    p.j.salud_vida.cicatrices = ["en el brazo"]
    p.j.vida_mas.cronica, p.j.vida_mas.diagnosticada = "asma", True
    mundo = MC.capturar(p.j)
    dinero, objetos, lugar = p.j.dinero, copy.deepcopy(p.j.objetos), (p.dia, p.reloj, p.mundo.id, p.pos())
    UI.abrir(p)
    elegir(app, pygame, "Volver a ser espíritu")
    nativas["_al_juego"](app, pygame)
    enemigo = Persona("enemigo", p.j.x + 1, p.j.y, "Adversario de la sonda")
    enemigo.salud = 100
    p.personas.append(enemigo)
    p.objetivo, p.j.arma = enemigo, "punos"
    antes = enemigo.salud, p.j.dinero, p.j.stats.get("golpes", 0)
    p.atacar()
    comprobar(recibo, COMPROBACIONES[3],
        E.observador(p) and not E.puede_actuar(p) and E.datos(p).get("revelada")
        and (enemigo.salud, p.j.dinero, p.j.stats.get("golpes", 0)) == antes)
    UI.abrir(p)
    elegir(app, pygame, "Reencarnar")
    elegir(app, pygame, "Sí, reencarnar")
    criterios = {"partida": app.partida is p, "identidad": C.cuerpo(p)["id"] != pasado,
        "edad": C.edad(p) == 18, "cuerpo": not E.en_espiritu(p),
        "habilidad": p.j.hab["punteria"] == 2468, "salud_max": p.j.salud_max == 250,
        "heridas": not p.j.heridas.zonas and not p.j.heridas.sangra and not p.j.heridas.shock,
        "enfermedad": not p.j.salud_vida.enferma and not p.j.salud_vida.muletas,
        "cronica": not p.j.vida_mas.cronica and not p.j.vida_mas.diagnosticada,
        "seguro": bool(p.j.salud_vida.seguro), "cicatrices": p.j.salud_vida.cicatrices == ["en el brazo"],
        "dinero": p.j.dinero == dinero, "objetos": p.j.objetos == objetos,
        "mundo": _mundo_igual(p, mundo), "lugar": (p.dia, p.reloj, p.mundo.id, p.pos()) == lugar}
    comprobar(recibo, COMPROBACIONES[4], all(criterios.values()), criteria=criterios)
    ident = C.cuerpo(p)["id"]
    app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    p = app.partida
    nativas["_al_juego"](app, pygame)
    criterios = {"identidad": C.cuerpo(p)["id"] == ident, "revelada": bool(E.datos(p).get("revelada")),
                 "reencarnaciones": E.datos(p).get("reencarnaciones") == 1, "mundo": _mundo_igual(p, mundo)}
    comprobar(recibo, COMPROBACIONES[5], all(criterios.values()), criteria=criterios)
    for _ in range(9):
        if not p.sis.espiritu.entrar() or not p.sis.espiritu.reencarnar():
            comprobar(recibo, COMPROBACIONES[6], False, transition=False)
    foco, xp = p.j.foco, p.j.hab["punteria"]
    p.j.foco, p.j.hab["punteria"] = 0, 0
    json.dumps(p.a_dict(), allow_nan=False)
    criterios = {"reencarnaciones": E.datos(p)["reencarnaciones"] == 10,
        "ilimitados": bool(E.forma(p)["ilimitados"]), "foco": p.j.foco == foco,
        "habilidad": p.j.hab["punteria"] == xp, "finitos": math.isfinite(foco) and math.isfinite(xp)}
    comprobar(recibo, COMPROBACIONES[6], all(criterios.values()), criteria=criterios)

    p = _adulto(app, pygame, nativas)
    ident, dinero = C.cuerpo(p)["id"], p.j.dinero
    antes = p.dia * 1440 + p.reloj
    coste = min(dinero, p.precio("hospital_urgencias", 150))
    p.sis.bienestar.estado()
    p.sis.bienestar.recibir_impuestos(13)
    mundo = MC.capturar(p.j)
    p.j.heridas.sangra = 30
    p.j.salud = 0
    p.morir()
    nativas["_al_juego"](app, pygame)
    criterios = {"partida": app.partida is p, "identidad": C.cuerpo(p)["id"] != ident,
        "edad": C.edad(p) == 18, "dinero": p.j.dinero == dinero - coste,
        "tiempo": p.dia * 1440 + p.reloj == antes + 360, "sangrado": not p.j.heridas.sangra,
        "salud": p.j.salud == p.j.salud_max, "mundo": _mundo_transcurrido(p, mundo, 360)}
    comprobar(recibo, COMPROBACIONES[7], all(criterios.values()), criteria=criterios)
    p = _adulto(app, pygame, nativas)
    comprobar(recibo, COMPROBACIONES[8], not E.datos(p) and not E.en_espiritu(p))


def _recursos(app, pygame, recibo, comprobar, elegir, nativas):
    from juego import reparto_npc as RN, energia_vehiculos as EV, envases_leche as EL
    from juego import menus_reparto_leche as MR, muebles_portatiles as MP
    from juego.recursos_oficios import AJ

    p = _adulto(app, pygame, nativas)
    p.cfg["vida_realista"] = p.cfg["combustible"] = True
    l = _ir(p, "mercado_pb", pygame, nativas)
    p.eventos.emitir("tiempo", minutos=.5 / p.segundos_por_minuto(), dt=.5)
    s = p.sis.reparto_leche
    r = RN.ronda(s)
    if r is None:
        comprobar(recibo, COMPROBACIONES[9], False, route_started=False)
    ident, xy = r["id"], (r["x"], r["y"])
    movio = 0 < math.dist(xy, (l.x, l.y)) <= AJ("velocidad_reparto") * .5 + .01 and not r["entregados"]
    app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    p = app.partida
    nativas["_al_juego"](app, pygame)
    s, r = p.sis.reparto_leche, RN.ronda(p.sis.reparto_leche)
    restaurado = r is not None and r["id"] == ident and (r["x"], r["y"]) == xy and r["carga"] == 4
    # La primera vuelta nativa restaura los actores guardados y continúa su ruta.
    p.eventos.emitir("tiempo", minutos=.05 / p.segundos_por_minuto(), dt=.05)
    r = RN.ronda(s)
    criterios = dict(movimiento=movio, registro=r is not None, registro_restaurado=restaurado,
        identidad=r is not None and r["id"] == ident,
        posicion=r is not None and 0 < math.dist((r["x"], r["y"]), xy) <= AJ("velocidad_reparto") * .05 + .01,
        carga=r is not None and r["carga"] == 4,
        persona=sum(q.tag == "reparto_leche" for q in p.personas) == 1,
        vehiculo=sum(v.modelo["id"] == "flotador_leche" for v in p.vehiculos) == 1)
    comprobar(recibo, COMPROBACIONES[9], all(criterios.values()), criteria=criterios,
        position_before=xy, position_after=(r["x"], r["y"]) if r else None,
        people=sum(q.tag == "reparto_leche" for q in p.personas),
        vehicles=sum(v.modelo["id"] == "flotador_leche" for v in p.vehiculos))
    b = s._libro()
    def efectivo():
        actual = b["reparto_npc"]
        trabajador = actual["ronda"]
        return (b["caja"] + sum(b["clientes"].values()) + b.get("envases", {}).get("caja", 0)
                + trabajador["reserva"] + trabajador["bolsillo"]["dinero"] + actual.get("electricidad", 0))
    fondos, dinero = efectivo(), p.j.dinero
    for _ in range(100):
        p.eventos.emitir("tiempo", minutos=30 / p.segundos_por_minuto(), dt=30)
        if r["estado"] != "activo":
            break
    criterios = {"estado": r["estado"] == "cobrado", "entregados": len(r["entregados"]) == 4,
        "carga": r["carga"] == 0, "stock": b["stock"] == 60, "salarios": b["reparto_npc"]["salarios"] == 8,
        "fondos": efectivo() == fondos, "dinero_jugador": p.j.dinero == dinero,
        "dinero_trabajador": r["bolsillo"]["dinero"] == 8}
    comprobar(recibo, COMPROBACIONES[10], all(criterios.values()), criteria=criterios)
    p.cfg["vida_realista"] = False
    v = s._npc_vehiculo
    l = _ir(p, "mercado_pb", pygame, nativas)
    v.bateria = 6
    dinero, caja, fecha = p.j.dinero, b["caja"], p.dia * 1440 + p.reloj
    carga = EV.cargar(p, v, l)
    criterios = {"carga": bool(carga), "bateria": math.isclose(v.bateria, 20),
        "credito": hasattr(v, "bateria_credito") and math.isclose(v.bateria_credito, 0), "dinero": p.j.dinero == dinero - 7,
        "caja": b["caja"] == caja, "tiempo": math.isclose(p.dia * 1440 + p.reloj - fecha, 120)}
    if all(criterios.values()):
        criterios["no_repetida"] = not EV.cargar(p, v, l)
    comprobar(recibo, COMPROBACIONES[11], all(criterios.values()), criteria=criterios)
    p.j.mochila = []
    p.pasar_horas(24)
    EL.consumir(s)
    hogar = _ir(p, "piso_centro", pygame, nativas)
    MR.menu(p, hogar)
    elegir(app, pygame, "Recoger las botellas vacías")
    botella = next(x for x in p.j.mochila if x["id"] == EL.OBJETO)
    p.j.mochila.append(copy.deepcopy(botella))
    l = _ir(p, "mercado_pb", pygame, nativas)
    MR.menu(p, l)
    dinero, fianzas = p.j.dinero, s._libro()["envases"]["caja"]
    elegir(app, pygame, "Devolver botellas")
    primero = p.j.dinero
    elegir(app, pygame, "Devolver botellas")
    criterios = {"devolucion": primero == dinero + 1, "no_repetida": p.j.dinero == primero,
        "fianza": s._libro()["envases"]["caja"] == fianzas - 1,
        "envases": sum(x.get("id") == EL.OBJETO for x in p.j.mochila) == 1}
    comprobar(recibo, COMPROBACIONES[12], all(criterios.values()), criteria=criterios)
    l = _ir(p, "trapero_hierro", pygame, nativas)
    s = p.sis.trapero
    compra = next(o for o in s.ofertas(l, "comprar") if o["id"] == "mueble_silla")
    permiso = lambda: app.partida is p and app.pila[-1] is p
    resultado = s.transferir(l, s.solicitud(l, compra, 1, permiso))
    x = next((x for x in p.j.mochila if x["id"] == "mueble_silla"), None)
    if not resultado["ok"] or x is None:
        comprobar(recibo, COMPROBACIONES[13], False, furniture_purchase=False)
    materiales = next(o for o in s.ofertas(l, "comprar") if o["tipo"] == "componentes")
    if not s.transferir(l, s.solicitud(l, materiales, 8, permiso))["ok"]:
        comprobar(recibo, COMPROBACIONES[13], False, component_purchase=False)
    oferta = next(o for o in s.ofertas(l, "vender") if o.get("objeto") is x)
    coste = s.reparacion(l, oferta)
    dinero, piezas, fecha, estado = p.j.dinero, p.j.objetos["componentes_vehiculo"], p.reloj, MP.condicion(x)
    solicitud = s.solicitud(l, oferta, 1, permiso)
    resultado = s.reparar(l, solicitud)
    criterios = {"reparada": bool(resultado["ok"]), "estado_previo": estado == 40,
        "estado_final": MP.condicion(x) == 100, "dinero": p.j.dinero == dinero - coste["precio"],
        "componentes": p.j.objetos["componentes_vehiculo"] == piezas - coste["componentes"],
        "tiempo": p.reloj > fecha}
    if all(criterios.values()):
        criterios["no_repetida"] = not s.reparar(l, solicitud)["ok"]
    comprobar(recibo, COMPROBACIONES[13], all(criterios.values()), criteria=criterios)


def ejecutar(app, pygame, recibo, comprobar, elegir, nativas):
    previo = copy.deepcopy(recibo["checks"])
    _espiritu(app, pygame, recibo, comprobar, elegir, nativas)
    _recursos(app, pygame, recibo, comprobar, elegir, nativas)
    if recibo["checks"][:len(previo)] != previo:
        raise RuntimeError("Se alteraron comprobaciones anteriores")
