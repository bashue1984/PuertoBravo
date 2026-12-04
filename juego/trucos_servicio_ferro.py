"""Continuación local de la misma cabina, sus pasajeros y su carga fuera de la vía."""
import math
import random

from . import mundo as M, ferrocarril as F
from .i18n import tr

MODELOS = {"tren": "ferro_regional", "tranvia": "ferro_tranvia", "mercancias": "ferro_mercancias"}
CAMPOS = ("s", "v", "mando", "emergencia", "seguridad", "t", "k", "en_anden", "puertas", "t_embarque", "t_silbato",
          "anunciada", "sin_anuncio_dicho", "amarillo_hasta", "averiada_hasta", "a_bordo", "quejas", "suavidad", "multas",
          "faltas", "puntuales", "llegadas", "brusco", "exceso", "t_alarma", "t_rojo_parado", "ultimo", "terminando",
          "s_previa", "v_previa", "dichos", "_parado", "_lim_antes", "_en_curva", "_frenado", "_tr_t_acreditado")
MOVIMIENTO = ("x", "y", "rumbo", "dir", "vel", "salud", "salud_max", "fase", "alt", "queroseno", "litros", "robado")


def local(p):
    return (not p.en_servidor and not p.online_activo() and not p.es_anfitrion() and getattr(p.app, "enlace", None) is None)


def marca(v, d):
    token = getattr(v, "tr_ferro_token", None)
    if type(token) is int and token > 0:
        d["tr_ferro_token"] = token
    return d


def restaurar_marca(v, d):
    token = d.get("tr_ferro_token")
    if type(token) is int and token > 0:
        v.tr_ferro_token = token


def _token(c):
    token = getattr(c, "_tr_token", None)
    if type(token) is not int or token <= 0:
        token = int(c.p.tru().get("ferro_secuencia", 0)) + 1
        c.p.tru()["ferro_secuencia"] = token
        c._tr_token = token
    return token


def _cerrar_menus(p, c=None):
    while p.app.pila and p.app.pila[-1] not in (p, c):
        p.app.cerrar(p.app.pila[-1])


def _tiempo(c):
    falta = max(0., c.t - getattr(c, "_tr_t_acreditado", 0.))
    if falta:
        c.p.pasar_horas(falta * F.AJ("reloj") / 3600.)
    c._tr_t_acreditado = c.t


def sacar(c):
    from .trucos_ferrocarril import permitido
    p = c.p
    if not permitido(c):
        return False
    st = c._anden_aqui()
    if not c.puede_bajar() or not c.en_anden or st is None or st.get("lugar") is None:
        p.decir(tr("Para por completo en un andén antes de pasar al modo de vuelo."), True)
        return False
    modelo = MODELOS.get(c.mod.get("tipo"))
    if modelo not in p.modelos:
        p.decir(tr("Falta el modelo de este vehículo ferroviario en los datos del juego."), True)
        return False
    _cerrar_menus(p, c)
    _tiempo(c)
    c._tr_suspendida = True
    c._callar()
    c.motor = c.rodar = c.freno_c = None
    p.app.cerrar(c)
    l = st["lugar"]
    if l.mapa != p.mundo.id:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    t = c.sv.pop("tranvia_mundo", None)
    if t is not None:
        if t.get("canal"):
            t["canal"].parar()
        if t in p.tranvias:
            p.tranvias.remove(t)
    v = getattr(c, "_tr_reutilizar", None)
    if v is None or v.muerto:
        v = p.crear_vehiculo(modelo, l.x, l.y, 0, None, c.mod["nombre"])
    v.x, v.y, v.cerrado = l.x, l.y, False
    v.tr_ferro_token = _token(c)
    from . import realismo_vehiculos
    realismo_vehiculos.cabina_a_vehiculo(c,v)
    if v not in p.vehiculos:
        p.vehiculos.append(v)
    p._subir(v, False, callar=True)
    v.robado = c.modo == "robo"
    from . import trucos_mundo
    trucos_mundo.volar_sincronizar(p)
    c._tr_vehiculo_vuelo, c._tr_libre = v, True
    p._tr_ferro_cabina = c
    guardar(p)
    p.truco_hecho(tr("El servicio continúa en {nombre}, con su carga y viajeros. J abre los mandos del servicio. Atiende cada parada real en orden; volar no completa paradas lejanas.").format(nombre=v.nombre))
    return True


def empaquetar(v, memo=None):
    """Grafo JSON explícito: los sucesos conservan su parada/señal, sin pickle ni código."""
    memo = {} if memo is None else memo
    if v is None or isinstance(v, (bool, int, str)):
        return v
    if isinstance(v, float):
        if not math.isfinite(v):
            raise ValueError("nonfinite rail state")
        return v
    if isinstance(v, M.Lugar):
        return {"@": "lugar", "mapa": v.mapa, "id": v.id}
    if isinstance(v, random.Random):
        return {"@": "azar", "estado": empaquetar(v.getstate(), memo)}
    if not isinstance(v, (dict, list, tuple, set)):
        raise TypeError(type(v).__name__)
    if id(v) in memo:
        return {"@": "ref", "id": memo[id(v)]}
    token = memo[id(v)] = len(memo)
    tipo = "dict" if isinstance(v, dict) else "set" if isinstance(v, set) else "tuple" if isinstance(v, tuple) else "list"
    contenido = [[k, empaquetar(x, memo)] for k, x in v.items()] if tipo == "dict" else [empaquetar(x, memo) for x in v]
    return {"@": tipo, "id": token, "v": contenido}


def desempaquetar(p, v, memo=None):
    memo = {} if memo is None else memo
    if not isinstance(v, dict):
        return v
    tipo = v.get("@")
    if tipo == "lugar":
        return p.mapas[v["mapa"]].lugares_todos[v["id"]]
    if tipo == "azar":
        rng = random.Random()
        rng.setstate(desempaquetar(p, v["estado"], memo))
        return rng
    if tipo == "ref":
        return memo[v["id"]]
    out = {} if tipo == "dict" else []
    memo[v["id"]] = out
    if tipo == "dict":
        out.update((k, desempaquetar(p, x, memo)) for k, x in v["v"])
    else:
        out.extend(desempaquetar(p, x, memo) for x in v["v"])
        if tipo in ("tuple", "set"):
            out = tuple(out) if tipo == "tuple" else set(out)
            memo[v["id"]] = out
    return out


def guardar(p, cambio=False):
    c = getattr(p, "_tr_ferro_cabina", None)
    if c is None or c.hecho or not local(p):
        return
    v = getattr(c, "_tr_vehiculo_vuelo", None)
    ficha = p.tru().get("ferro_servicio", {}).get("vehiculo")
    if v is not None and v.muerto:
        c.hecho = True
        p.tru().pop("ferro_servicio", None)
        p._tr_ferro_cabina = None
        return
    if not getattr(c, "_tr_libre", False):
        ficha = None
    if v is not None and not v.muerto and v in p.vehiculos:
        ficha = {"modelo": v.modelo["id"], "nombre": v.nombre, "mapa": p.mundo.id, "a_bordo": p.j.veh is v, "token": _token(c),
                 "movimiento": {k: getattr(v, k) for k in MOVIMIENTO if hasattr(v, k)}}
        from . import realismo_vehiculos
        realismo_vehiculos.guardar_vehiculo(v,ficha)
    sv = {k: x for k, x in c.sv.items() if k != "tranvia_mundo"}
    sv["rng"] = c.rng
    p.tru()["ferro_servicio"] = {"version": 1, "token": _token(c), "libre": bool(getattr(c, "_tr_libre", False)), "vehiculo": ficha,
        "datos": empaquetar({"servicio": sv, "campos": {k: getattr(c, k) for k in CAMPOS if hasattr(c, k)}, "anden": c.anden})}
    if cambio and v is not p.j.veh:
        c._tr_vehiculo_vuelo = None              # descarga de mapa, no destrucción del vehículo estacionado


def cargar(p):
    if not local(p):
        return None
    c = getattr(p, "_tr_ferro_cabina", None)
    trucos = getattr(p.j, "trucos", None)
    d = trucos.get("ferro_servicio") if isinstance(trucos, dict) else None
    if c is None and isinstance(d, dict) and d.get("version") == 1:
        datos = desempaquetar(p, d["datos"])
        sv = datos["servicio"]
        estado = sv["rng"].getstate()
        policia = [st.get("policia", False) for st in sv["R"]["paradas"]]
        c = F.Cabina(p, sv)
        c.rng.setstate(estado)
        for st, q in zip(c.R["paradas"], policia):
            st["policia"] = q
        for k, q in datos["campos"].items():
            if k in CAMPOS:
                setattr(c, k, q)
        c.anden = datos["anden"]
        c._tr_libre = c._tr_suspendida = bool(d.get("libre", True))
        c._tr_cabina_pendiente = not c._tr_libre
        c._tr_reanudada = True
        c._tr_token = d.get("token")
        _token(c)
        p._tr_ferro_cabina = c
    if c is None or c.hecho:
        return None
    v = getattr(c, "_tr_vehiculo_vuelo", None)
    ficha = (d or {}).get("vehiculo")
    # Un objeto destruido conocido nunca se vuelve a crear. Un cambio de mapa
    # a pie conserva la ficha del vehículo estacionado en su mapa original.
    if v is not None and v.muerto:
        return c
    if (v is None or v not in p.vehiculos) and ficha and ficha["mapa"] == p.mundo.id:
        mo = ficha["movimiento"]
        candidato = next((q for q in p.vehiculos if not q.muerto and q.modelo["id"] == ficha["modelo"]
                          and getattr(q, "tr_ferro_token", None) == _token(c)), None)
        if candidato is None:
            candidato = p.crear_vehiculo(ficha["modelo"], mo["x"], mo["y"], 0, None, ficha["nombre"])
            candidato.tr_ferro_token = _token(c)
            if ficha.get("a_bordo") and p.j.veh is None:
                p._subir(candidato, False, callar=True)
            elif getattr(p, "ultimo_veh", None) is None:
                p.ultimo_veh = candidato
        if candidato is not None:
            from . import trucos_mundo
            if p.j.veh is candidato:
                trucos_mundo.volar_sincronizar(p)
                if float(mo.get("alt", 0)) > 0 and not candidato.modelo.get("vuela"):
                    candidato._truco_modelo = candidato.modelo
                    candidato.modelo = dict(candidato.modelo, vuela=True)
                    p.vuelo_prep(candidato)
                    p.tr_volador = candidato       # al quitar el truco se conserva el descenso normal, no un aterrizaje ficticio
            for k, q in mo.items():
                if k in MOVIMIENTO:
                    setattr(candidato, k, q)
            from . import realismo_vehiculos
            realismo_vehiculos.cargar_vehiculo(candidato,ficha)
            c._tr_vehiculo_vuelo = candidato
    return c


def aqui(c, st):
    p, v = c.p, getattr(c, "_tr_vehiculo_vuelo", None)
    l = st.get("lugar") if st else None
    if not local(p) or v is None or v.muerto or p.j.veh is not v or l is None or l.mapa != p.mundo.id or abs(v.vel) >= .05:
        return False
    from .trucos_contacto import altura
    z = 0. if p.truco("edificios_desde_vehiculo") else altura(p, v)
    return math.dist((v.x, v.y, z), (l.x, l.y, 0.)) <= min(18., c.maxi)


def atender(c):
    if c.hecho or not getattr(c, "_tr_libre", False):
        return False
    st = c.anden if c.en_anden else (c.proxima_para() or c.proxima())
    if not aqui(c, st):
        c.decir(tr("Detén este vehículo en la parada requerida. Una parada lejana o de otro mapa no cuenta."), True)
        return False
    if not c.en_anden:
        c.k = c.R["paradas"].index(st)             # los puntos de paso sin parada obligatoria no inventan una entrega
        c.s, c.v = st["s"], 0.
        c._estaciones(0.)                         # llegada, puntualidad e índice nativos tras validar el lugar real
    if c.viajeros and not c.puertas:
        c._puertas()
    guardar(c.p)
    return True


def paso(p, dt):
    c = cargar(p)
    if c is not None and getattr(c, "_tr_cabina_pendiente", False) and p.app.partida is p and p.app.pila[-1] is p:
        c._tr_cabina_pendiente = False
        p.app.abrir(c)
        return
    if c is None or not getattr(c, "_tr_libre", False):
        return
    v = getattr(c, "_tr_vehiculo_vuelo", None)
    if v is not None and v.muerto:
        finalizar(c, "perdido")
        return
    if v is None or v is not p.j.veh or p.transicion or p.j.salud <= 0:
        return
    c.t += max(0., dt)
    c._tr_t_acreditado = c.t                       # Partida ya ha avanzado su reloj: no se suma otra vez al acabar
    if c.en_anden and not aqui(c, c.anden):
        if c.puertas:
            c._puertas()                         # conserva quejas por cerrar antes del embarque
        c._dejar_anden()
    if c.en_anden and aqui(c, c.anden):
        c.t_embarque = max(0., c.t_embarque - dt)
        if c.terminando is not None:
            c.terminando -= dt
            if c.terminando <= 0:
                finalizar(c, "fin")
        else:
            c._estaciones(dt)


def volver(c):
    if c.hecho or not getattr(c, "_tr_libre", False) or (not c.en_anden and not atender(c)) or not aqui(c, c.anden):
        return False
    p, v = c.p, c._tr_vehiculo_vuelo
    from . import realismo_vehiculos
    realismo_vehiculos.vehiculo_a_cabina(c,v)
    _cerrar_menus(p)
    p.j.veh = None
    p.quitar_vehiculo(v)
    if p.tr_volador is v:
        p.tr_volador = None
    c._tr_vehiculo_vuelo = c._tr_reutilizar = None
    c._tr_libre = c._tr_suspendida = False
    c._tr_reanudada = True
    c.motor = c.rodar = c.freno_c = None
    c.v, c.mando, c.emergencia, c.seguridad = 0., 0, False, False
    p.app.abrir(c)
    guardar(p)
    return True


def finalizar(c, motivo):
    if c.hecho or not getattr(c, "_tr_libre", False):
        return False
    p = c.p
    if motivo == "fin" and (not c.en_anden or c.anden is not c.R["paradas"][-1] or not aqui(c, c.anden)
                            or c.viajeros and (not c.puertas or not c.anden.get("abierta") or c.t_embarque > 0)):
        return False
    c.hecho = True                               # antes de paga y continuación: una sola liquidación
    c._callar()
    _cerrar_menus(p)
    p.j.stats["ferro_km"] = p.j.stats.get("ferro_km", 0) + int(c.s // 1000)
    contexto = {"linea": c.linea["id"], "modelo": MODELOS[c.mod["tipo"]], "veh": getattr(c, "_tr_vehiculo_vuelo", None)}
    texto = c._cobrar() if motivo == "fin" and c.modo == "trabajo" else tr("Dejas el servicio a medias: no cobras.") if c.modo == "trabajo" else ""
    if c.modo == "robo":
        p.j.stats["trenes_robados"] = p.j.stats.get("trenes_robados", 0) + 1
    p.tru().pop("ferro_servicio", None)
    p._tr_ferro_cabina = None
    if texto:
        p.decir(texto)
    if motivo == "fin" and c.modo == "trabajo":
        from . import trucos_trabajos
        trucos_trabajos.completado(p, "ferroviario", contexto)
    return True


def cabina_terminada(c, motivo):
    if getattr(c.p, "_tr_ferro_cabina", None) is c:
        c.p.tru().pop("ferro_servicio", None)
        c.p._tr_ferro_cabina = None
    if motivo == "fin" and c.modo == "trabajo":
        from . import trucos_trabajos
        trucos_trabajos.completado(c.p, "ferroviario", {"linea": c.linea["id"], "modelo": MODELOS[c.mod["tipo"]], "veh": None})


def _destino(c):
    st = c.proxima_para() or c.proxima()
    if st and st.get("lugar"):
        c.p.gps_a_lugar(st["lugar"], auto=True)


def _confirmar_fin(c):
    from .menus import Menu, Opcion
    from . import trucos_trabajos
    p = c.p
    def si():
        trucos_trabajos.cancelar(p)
        finalizar(c, "bajar")
    p.app.abrir(Menu(p.app, tr("¿Dejar el servicio ferroviario sin cobrar?"), [
        Opcion(tr("No, seguir con el servicio"), lambda: p.app.cerrar()),
        Opcion(tr("Sí, terminar el servicio"), si, ayuda=tr("Dejas este servicio sin cobrar lo pendiente. No se acepta otro automáticamente."))]))


def _lugar(p, v):
    l = F.estacion(p, p.mundo.id)
    lugares = p.mundo.linea_tranvia() if v.modelo["id"] == MODELOS["tranvia"] else [l] if l else []
    from .trucos_contacto import altura
    z = 0. if p.truco("edificios_desde_vehiculo") else altura(p, v)
    return next((l for l in lugares if abs(v.vel) < .05 and math.dist((v.x, v.y, z), (l.x, l.y, 0.)) <= 12), None)


def _empezar(p, v, oferta, l):
    if not local(p) or p.j.veh is not v or _lugar(p, v) is not l or cargar(p) is not None:
        return False
    _cerrar_menus(p)
    p.j.veh = None
    F.empezar_oferta(p, oferta, l)                 # licencias, policía, espera y oferta normales
    c = p.app.pila[-1]
    if not isinstance(c, F.Cabina):
        p.j.veh = v
        return False
    c._tr_reutilizar = v
    from . import realismo_vehiculos
    realismo_vehiculos.vehiculo_a_cabina(c,v)
    if p.truco("volar_con_cualquiera"):
        return sacar(c)
    p.quitar_vehiculo(v)
    return True


def siguiente(p, contexto):
    v = p.j.veh
    if not local(p) or not p.truco("misiones_continuas") or v is not contexto.get("veh") or cargar(p) is not None:
        return False
    modelo = v.modelo["id"] if v else contexto.get("modelo")
    if modelo not in MODELOS.values():
        return False
    if v:
        l = _lugar(p, v)
    else:
        lugares = p.mundo.linea_tranvia() if modelo == MODELOS["tranvia"] else [F.estacion(p, p.mundo.id)]
        l = next((l for l in lugares if l and math.dist(p.pos(), (l.x, l.y)) <= 12), None)
    if l is None:
        return False
    tipo = "tranvia" if modelo == MODELOS["tranvia"] else "mercancias" if modelo == MODELOS["mercancias"] else "pasajeros"
    ofertas = F.ofertas(p, tipo)
    o = next((o for o in ofertas if o["linea"]["id"] == contexto.get("linea")), ofertas[0] if ofertas else None)
    if o is None:
        return False
    if v:
        return _empezar(p, v, o, l)
    F.empezar_oferta(p, o, l)
    return isinstance(p.app.pila[-1], F.Cabina)


def menu_j(p):
    from .menus import Menu, Opcion
    if not local(p):
        return False
    c, v = cargar(p), p.j.veh
    if c is not None:
        ops = [Opcion(tr("Continuar el servicio"), lambda: p.app.cerrar()),
               Opcion(lambda: c.estado_txt(), ayuda=tr("Solo informa del servicio, sus viajeros y su próxima parada. No mueve el vehículo ni entrega la carga.")),
               Opcion(tr("Marcar la próxima parada en el GPS"), lambda: _destino(c),
                      ayuda=tr("Marca la siguiente parada obligatoria de esta ruta. Todavía debes llegar con este vehículo y detenerte para atenderla.")),
               Opcion(tr("Atender esta parada"), lambda: atender(c),
                      ayuda=tr("Registra la llegada y atiende a los viajeros solo en la parada real que toca, con el vehículo detenido. Volar no entrega una parada lejana.")),
               Opcion(tr("Abrir o cerrar las puertas"), lambda: c._puertas() if aqui(c, c.anden) else atender(c),
                      ayuda=tr("Abre o cierra las puertas en el andén actual. Conserva el tiempo normal de embarque y las quejas por cerrar antes de tiempo.")),
               Opcion(tr("Volver a la vía en este andén"), lambda: volver(c),
                      ayuda=tr("Vuelve a la cabina ferroviaria en este andén real, sin reiniciar el servicio, los viajeros, la carga ni el horario.")),
               Opcion(tr("Terminar el servicio"), lambda: _confirmar_fin(c),
                      ayuda=tr("Pide confirmación para abandonar este servicio sin cobrar lo pendiente. No empieza otro servicio."))]
        p.app.abrir(Menu(p.app, tr("Servicio ferroviario en curso"), ops))
        return True
    if v is None or not v.modelo.get("ferroviario"):
        return False
    l = _lugar(p, v)
    if l is None:
        p.decir(tr("Detén este vehículo en una estación o parada de su línea para aceptar otro servicio."), True)
        return True
    tipo = "tranvia" if v.modelo["id"] == MODELOS["tranvia"] else "mercancias" if v.modelo["id"] == MODELOS["mercancias"] else "pasajeros"
    ops = [Opcion(F.oferta_txt(p, o), lambda o=o: _empezar(p, v, o, l),
                  ayuda=tr("Acepta esta salida desde la estación actual. Se mantienen la licencia, la espera, la ruta y la paga normales; el servicio usa este mismo vehículo.")) for o in F.ofertas(p, tipo)]
    ops.append(Opcion(tr("Volver"), lambda: p.app.cerrar()))
    p.app.abrir(Menu(p.app, tr("Servicios ferroviarios disponibles"), ops))
    return True
