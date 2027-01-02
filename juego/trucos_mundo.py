"""Lo que se mueve solo con los trucos puestos (versión 1.8.2): recoger lo suelto, los enemigos que caen al tocarlos, los
vehículos vacíos que embisten, volar con cualquier vehículo, los pilotos del GPS para barcos y aviones, las minas, el
lanzallamas y el extintor, los fuegos que se extienden, los helicópteros de la prensa y médicos, las guerras de bandas
que se reanudan, las noticias de lo que pasa en tu partida, el mercado de segunda mano, los negocios a plazos y que se
gestionan solos, la tienda de campaña y la vida de tus conocidos.

Todo se apoya en lo que ya hay: los fuegos son los de vehiculos_calle.py (con sus bomberos), las explosiones las de
combate.py, las noticias se suman a las de la radio (extras2.py) y del informativo de la tele (vida_protagonista.py), y
la guerra de barrio es la de guerra.py. Los números y las frases están en trucos.json (ajustes_trucos).
"""
from . import compras_flota as CF
from .i18n import tr
from . import negocio_legalidad as NL, mejoras_automaticas
import math
import random

from . import mundo as M
from .trucos_ajustes import AJ, ARMAS, _num
from . import air_services
from . import world_news
from . import trucos_obstaculos
from . import desapariciones_noticias
from . import trucos_supervivencia as S
from . import trucos_robo, retransmisiones, pacifismo
from . import agua_libre, vuelo_libre
from . import trucos_trabajos
from . import guerras_persistentes
from . import epocas, recogida_automatica, recogida_nucleo, recoleccion_cuerpos
from . import espiritu_estado as espiritu
from . import piloto_vehiculos, ruta_mar, vehiculo_ajustado, venta_lugares


# ====================================================================== noticias
def noticia(p, clave, **kw):
    """Apunta lo que ha pasado para los periódicos, la radio y la tele (con el truco de las noticias)."""
    texto = AJ.frase(clave, **kw)
    if not texto:
        return
    lista = p.tru().setdefault("noticias", [])
    if lista and lista[-1].get("texto") == texto:
        return
    lista.append({"dia": p.dia, "texto": texto})
    del lista[:-max(1, AJ.entero("noticias_max"))]


def titulares(p, dias=3):
    """Lo último que ha pasado en tu partida, de lo más nuevo a lo más viejo."""
    d = getattr(p.j, "trucos", None) or {}
    return [n["texto"] for n in reversed(d.get("noticias", [])) if isinstance(n, dict) and p.dia - int(_num(n.get("dia"), 0)) <= dias and n.get("texto")]


def periodico_de_hoy(p):
    """Los titulares del periódico de hoy: lo de los trucos y lo que cuenta el informativo (lo tuyo y la ciudad)."""
    out = desapariciones_noticias.titulares(p, 2) + titulares(p, 2)
    try:
        out += list(p.vp_noticias() or [])
    except Exception:
        pass
    vistos, limpio = set(), []
    for t in out:
        if t and t not in vistos:
            vistos.add(t)
            limpio.append(t)
    return limpio[:8]


def comprar_faro(p):
    """El quiosco nativo y el del truco compran el mismo ejemplar del día."""
    return world_news.buy(p)


def menu_periodico(p, l, de_siempre):
    return world_news.shop(p, l, de_siempre)


# ====================================================================== cada fotograma
def paso(p, dt):
    if espiritu.observador(p):
        return
    trucos_obstaculos.sincronizar(p)
    S.paso(p, dt)
    if p.transicion:
        return
    p.tr_t_recoger -= dt
    if p.tr_t_recoger <= 0:
        p.tr_t_recoger = max(0.1, AJ("recoger_cada"))
        _recoger(p)
        p.truco_crecer_sincronizar()
        _guerra_pendiente(p)
    if p.truco("eliminar_al_contacto"):
        _contacto(p)
    if p.j.veh is not None and p.truco("vehiculo_indestructible"):
        v = p.j.veh
        if v.salud < v.salud_max or v.ardiendo >= 0 or getattr(v, "pinchada", False):
            from .trucos import reparar
            reparar(v)
    volar_sincronizar(p)
    if p.tr_aliados or p.truco("vehiculos_aliados"):
        _aliados(p, dt)
    _minas(p, dt)
    _fuego(p, dt)
    _prensa(p, dt)
    _medico(p, dt)


def paso_jugador_parado(p):
    """Tus trucos pasivos siguen respondiendo sin ejecutar la simulación del mundo."""
    if espiritu.observador(p):
        return
    trucos_obstaculos.sincronizar(p)
    S.necesidades(p)
    S.aire(p)
    if p.transicion:
        return
    S.recoger_pecios(p)
    _recoger(p)
    p.limpieza_recoger_todo()
    if p.truco("eliminar_al_contacto"):
        _contacto(p)


def dia(p):
    _plazos(p)
    mejoras_automaticas.actualizar(p, forzar=True)
    if p.truco("vida_personajes") or p.truco("negocios_personajes"):
        _vida_conocidos(p)
    if p.truco("mercado_vehiculos"):
        _mercado_dia(p)


def _recoger(p):
    jugador, mapa = p.j, p.mundo
    recogida_automatica.recoger(p)
    if p.j is jugador and p.mundo is mapa and p.objetos:
        recogida_nucleo.recoger(p)
    if p.j is jugador and p.mundo is mapa and p.truco("recoleccion_automatica"):
        recoleccion_cuerpos.automatica(p)


def _contacto(p):
    if p.j.veh or retransmisiones.bajo_techo(p) or pacifismo.activo(p):
        return
    x, y = p.pos()
    r = AJ("contacto_metros")
    for q in list(p.personas):
        if (not q.muerto and q.hostil and q.tipo not in ("civil", "aliado", "perro", "policia") and not getattr(q, "inofensivo", False)
                and not getattr(q, "deportivo", False) and q.dist(x, y) <= r):
            trucos_robo.antes_de_contacto(p, q)
            p.danar_persona(q, q.salud + 1, contacto_letal=True)


# ====================================================================== volar con cualquier vehículo
def volar_sincronizar(p):
    v = p.j.veh
    viejo = p.tr_volador
    quiere = p.truco("volar_con_cualquiera")
    if viejo is not None and (viejo is not v or not quiere):
        if viejo is v and float(getattr(v, "alt", 0.0)) > 0:      # conservar la caída o aterrizar antes de quitar la conversión
            if v.fase not in ("aterrizando", "sin_motor", "caida_libre"):
                if p.cfg["vuelo_descenso"] == "caida":
                    vuelo_libre.soltar(p, v)
                    return
                if p.mundo.tipo == "mar" and not viejo._truco_modelo.get("barco"):
                    if not getattr(v, "_truco_aviso_mar", False):
                        v._truco_aviso_mar = True
                        p.decir(tr("El vehículo dejará de volar al llegar a tierra firme."), True)
                    return
                v.x, v.y = p.mundo.punto_libre(v.x, v.y)
                v.fase, v.vel = "aterrizando", 0.0
                p.decir(tr("Sin el truco, el vehículo baja a tierra."), True)
            return
        en_agua = agua_libre.en_agua(p, viejo)
        altura = -agua_libre.profundidad(viejo) if en_agua else 0.0
        viejo.piloto_gps, viejo._truco_pilota = None, False
        viejo.modelo = getattr(viejo, "_truco_modelo", viejo.modelo)
        vehiculo_ajustado.aplicar(viejo, vehiculo_ajustado.ajuste(viejo))      # lo ajustado mientras volaba no se pierde
        viejo.alt, viejo.fase = altura, "tierra"
        p.tr_volador = None
        if viejo is v:
            v.vel = 0.0
            if not en_agua and not vuelo_libre.aterrizado_aqui(p, v):
                v.x, v.y = p.mundo.punto_libre(v.x, v.y)
            p.preparar_conduccion()
        return
    if v is not None and viejo is None and quiere and not v.modelo.get("vuela") and not getattr(v, "volando", False):
        altura = -agua_libre.profundidad(v) if agua_libre.en_agua(p, v) else 0.0
        v.piloto_gps, v._truco_pilota = None, False
        v._truco_modelo = v.modelo
        v.modelo = dict(v.modelo, vuela=True)                    # una copia para este vehículo: el modelo de los demás no cambia
        # La capacidad de vuelo no es un despegue ni una salida del agua. Poner
        # primero una fase válida impide que vuelo_prep reinicie la profundidad.
        v.fase, v.alt = "tierra", altura
        p.vuelo_prep(v)
        p.tr_volador = v
        trucos_trabajos.marcar(p)
        p.preparar_conduccion()
        p.decir(tr("{nombre} vuela mientras vas en él: se maneja como un aparato que vuela.").format(nombre=v.nombre))


# ====================================================================== los vehículos vacíos que embisten
def aliados_parar(p):
    for v in p.vehiculos:
        if v.id in p.tr_aliados:
            v.vel = 0.0
            if v.canal is not None:
                v.canal.parar()
                v.canal = None
    p.tr_aliados.clear()


def _aliados(p, dt):
    activo = p.truco("vehiculos_aliados")
    x, y = p.pos()
    radio = AJ("aliados_metros")
    enemigos = [q for q in p.personas if activo and not q.muerto and q.hostil and q.tipo in ("enemigo", "banda") and q.dist(x, y) < radio] if activo else []
    if not enemigos:
        if p.tr_aliados:
            aliados_parar(p)
        return
    usados = [v for v in p.vehiculos if v.id in p.tr_aliados and not v.muerto and v is not p.j.veh]
    if len(usados) < 3:
        libres = [v for v in p.vehiculos if v.id not in p.tr_aliados and v is not p.j.veh and not v.muerto and v.ardiendo < 0 and not v.tag
                  and not v.ocupado and v.ia in (None, "aparcado") and not getattr(v, "pasajeros", None) and not getattr(v, "volando", False)
                  and not v.modelo.get("barco") and not v.modelo.get("vuela") and not p.es_mio(v)
                  and not getattr(v, "vehiculo_inventario", None) and v.dist(x, y) < radio]
        libres.sort(key=lambda v: v.dist(x, y))
        for v in libres[:3 - len(usados)]:
            p.tr_aliados.add(v.id)
            usados.append(v)
    for v in usados:
        q = min(enemigos, key=lambda e: e.dist(v.x, v.y))
        d = q.dist(v.x, v.y)
        if d > 0.1:
            paso_ = min(d, AJ("aliados_velocidad") * dt)
            nx, ny = v.x + (q.x - v.x) / d * paso_, v.y + (q.y - v.y) / d * paso_
            if p.mundo.transitable(nx, ny):
                v.x, v.y = nx, ny
            v.vel = AJ("aliados_velocidad")
            v.rumbo = math.degrees(math.atan2(q.x - v.x, q.y - v.y)) % 360
        if v.canal is None:
            p._motor(v, False)
        if v.canal is not None:
            v.canal.mover(v.x, v.y)
        if q.dist(v.x, v.y) < 2.5 and not q.muerto:
            p.son("golpe", xy=(q.x, q.y))
            p.danar_persona(q, q.salud + 1, atropello=True)


# ====================================================================== pilotos del GPS para barcos y aviones
DIAGONAL = math.sqrt(2.0)
TIRON = 1.2                          # cuánto más pesa lo que falta que lo andado al buscar una ruta por el agua: más, menos puntos que mirar


def _ruta_agua(mundo, desde, hasta, paso=6.0, tope=4000, margen=0.0):
    """Una ruta por el agua (o por donde se pueda pasar en el mar) de desde a hasta, por una rejilla. [] si no hay. Con
    margen, cada punto deja esos metros de agua a su alrededor (el piloto, para no rozar la costa).

    Es una búsqueda A* que tira hacia el destino (TIRON): en mar abierto mira poco más que los puntos por los que pasa, y
    llega de una punta a otra del mapa sin gastar el tope. La ruta puede salir algo más larga que la mejor; el piloto la
    endereza después (piloto_vehiculos._alisar)."""
    import heapq
    if mundo.tipo == "mar":                                      # en el mar, sin rejilla: no da tirones y llega a cualquier distancia (ruta_mar.py)
        return ruta_mar.buscar(mundo, desde, hasta, margen)

    def agua(x, y):
        return mundo.superficie(x, y) == "agua"
    libres = {}

    def libre(c):
        if c not in libres:
            x, y = c[0] * paso, c[1] * paso
            libres[c] = agua(x, y) and (not margen or all(agua(x + a, y + b) for a, b in ((margen, 0), (-margen, 0), (0, margen), (0, -margen))))
        return libres[c]
    gx, gy = hasta
    ini = (round(desde[0] / paso), round(desde[1] / paso))
    fin = (round(gx / paso), round(gy / paso))

    def falta(c):                                                # lo que queda por la rejilla, también en diagonal
        dx, dy = abs(c[0] - fin[0]), abs(c[1] - fin[1])
        return max(dx, dy) + (DIAGONAL - 1.0) * min(dx, dy)
    abiertos = [(0.0, ini)]
    de = {ini: None}
    coste = {ini: 0.0}
    vistos = set()
    while abiertos and len(vistos) < tope:
        _, c = heapq.heappop(abiertos)
        if c in vistos:
            continue
        vistos.add(c)
        if abs(c[0] - fin[0]) <= 1 and abs(c[1] - fin[1]) <= 1:
            camino = [(gx, gy)]
            while c is not None and c != ini:
                camino.append((c[0] * paso, c[1] * paso))
                c = de[c]
            return list(reversed(camino))
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            s = (c[0] + dx, c[1] + dy)
            n = coste[c] + (DIAGONAL if dx and dy else 1.0)
            if n >= coste.get(s, math.inf) or not libre(s):
                continue
            coste[s] = n
            de[s] = c
            heapq.heappush(abiertos, (n + TIRON * falta(s), s))
    return []


def piloto_tipo(p, v):
    """El GPS normal también lleva lo convertido en aeronave, mientras siga ese truco."""
    # La navegación admite un casco explícito sin asiento y nunca sustituye al vehículo ocupado.
    if v is None or (p.j.veh is not None and v is not p.j.veh):
        return None
    if v.modelo.get("vuela"):
        convertido = (p.tr_volador is v and getattr(v, "_truco_modelo", None) is not None
                      and p.truco("volar_con_cualquiera"))
        return "aire" if convertido or p.truco("piloto_aviones") or piloto_vehiculos.activo(p) else None
    if (v.modelo.get("barco") or p.mundo.tipo == "mar") and (p.truco("piloto_barcos") or piloto_vehiculos.activo(p)):
        return "agua"
    return None


def pilotar(p, v, dt, teclas):
    """El piloto compartido conserva la ruta de cada vehículo, incluso al volver al servidor."""
    if v is None or (p.j.veh is not None and v is not p.j.veh):
        return False
    tipo = piloto_tipo(p, v)
    if (tipo is None or (p.gps and p.gps.get("mapa", p.mundo.id) != p.mundo.id)
            or getattr(v, "muerto", False) or getattr(v, "ardiendo", -1) >= 0
            or getattr(v, "motor_apagado", False)):
        piloto_vehiculos.quitar(p, v, "sin_destino")
        if getattr(v, "_truco_pilota", False):
            v._truco_pilota = False
            v.vel = 0.0
        return False
    convertido = tipo == "aire" and p.tr_volador is v and getattr(v, "_truco_modelo", None) is not None
    conduce = piloto_vehiculos.paso(p, v, dt, teclas, _ruta_agua, convertido=convertido)
    v._truco_pilota = conduce
    if conduce and tipo == "agua":
        v.dir = M.dir_de_rumbo(v.rumbo)
    return conduce


# ====================================================================== las armas de los trucos
def _arma_habilitada(p, tipo):
    truco = {"mina": "minas", "lanzallamas": "armas_incendio", "extintor": "armas_incendio"}.get(tipo)
    return p.truco(truco) or (tipo == "extintor" and p.sis.fuego_vecino.activo())


def usar_arma(p, a):
    j = p.j
    tipo = a.get("truco")
    if tipo in ("mina", "lanzallamas") and pacifismo.avisar(p):
        return True
    if not _arma_habilitada(p, tipo):
        p.app.son("error")
        p.decir(tr("{nombre} solo funciona con su truco puesto.").format(nombre=a["nombre"]), True)
        j.t_ataque = 0.5
        return True
    if j.veh and not p.truco("armas_desde_vehiculo"):
        p.decir(tr("Desde un vehículo, solo con el truco de usar cualquier arma desde un vehículo."), True)
        j.t_ataque = 0.5
        return True
    if tipo == "mina":
        poner_mina(p, a)
    elif tipo == "lanzallamas":
        _llama(p, a)
    else:
        _extintor(p, a)
    return True


def _gastar(p, a, aviso):
    """Gasta una carga del arma. False si no queda (y lo dice)."""
    m = p.j.armas[a["id"]]
    if p.truco_municion(a):
        m["cargador"] = max(1, int(m.get("cargador", 0)))
        return True
    if m["cargador"] <= 0:
        if a.get("tipo") == "explosivo" and m.get("reserva", 0) > 0:
            m["reserva"] -= 1
            m["cargador"] = 1
        else:
            p.son("sin_balas")
            p.decir(aviso, True)
            p.j.t_ataque = 0.4
            return False
    m["cargador"] -= 1
    if a.get("tipo") == "explosivo" and m["cargador"] <= 0 and m.get("reserva", 0) > 0:
        m["reserva"] -= 1
        m["cargador"] = 1
    return True


def _frente(p, metros):
    j = p.j
    x, y = p.pos()
    rad = math.radians(j.veh.rumbo if j.veh else j.rumbo)
    return x + math.sin(rad) * metros, y + math.cos(rad) * metros


def poner_mina(p, a):
    from .minas_persistentes import attack
    return attack(p, a)


def _minas(p, dt):
    from .minas_persistentes import step
    return step(p, dt)


def _estalla(p, m):
    from .riesgos_persistentes import explosion_mina
    return explosion_mina(p, (m["x"], m["y"], m.get("z", 0.)), m.get("blame") is True,
                          m.get("defensa_uso") is True, alcance=m.get("alcance") is True)


def _llama(p, a):
    from .riesgos_persistentes import herramienta
    return herramienta(p, a)


def _extintor(p, a):
    from .riesgos_persistentes import herramienta
    return herramienta(p, a, extintor=True)


def armeria(p, Opcion, comprar, factor, refrescar, caja=None, cotizar=None, municion=False):
    """Lo que se vende en la armería con los trucos de las minas y de las armas de fuego: las armas o, con `municion`, sus cargas.
    El extintor, también con el fuego que se extiende."""
    from .combate import ayuda_arma, ficha_corta
    from .combate import unidad
    j = p.j
    ops = []
    for a in ARMAS:
        a = p.armas_d.get(a["id"], a)
        if not _arma_habilitada(p, a["truco"]):
            continue
        if municion != (a["id"] in j.armas):
            continue
        if a["id"] not in j.armas:
            ops.append(Opcion(tr('{nombre}: {int} euros. {capitalize}').format(nombre=a['nombre'], int=int(a['precio'] * factor), capitalize=ficha_corta(a).capitalize()),
                              comprar(a), ayuda=ayuda_arma(a)))
        elif a["tipo"] == "defensa":
            def nuevo(a=a):
                if _arma_habilitada(p, a["truco"]) and p.pagar(int(a["precio"] * factor)):
                    j.armas[a["id"]]["cargador"] = int(a.get("cargador", 20))
                    p.son("recarga", cat="interfaz")
                    p.decir(tr("{nombre} nuevo, con su carga completa.").format(nombre=a["nombre"]), True)
                    refrescar()
            ops.append(Opcion(tr('{nombre} nuevo: {int} euros. Al tuyo le quedan {n}').format(nombre=a['nombre'], int=int(a['precio'] * factor), n=j.armas[a['id']]['cargador']),
                              nuevo, ayuda=ayuda_arma(a)))
        else:
            ops.append(Opcion(tr('Munición para {nombre}, {balas} {unidad}: {int} euros. Tienes {reserva} de reserva').format(
                nombre=a['nombre'], balas=a['balas'], unidad=unidad(a, a['balas']), int=int(a['precio_balas'] * factor), reserva=j.armas[a['id']]['reserva']),
                comprar(a), ayuda=ayuda_arma(a)))
        if caja:
            ops[-1] = caja.arma(ops[-1], a, factor, cotizar, permiso=lambda tipo=a["truco"]: _arma_habilitada(p, tipo))
    return ops


# ====================================================================== el fuego
def prender(p, x, y, nombre, proteccion=None, *, responsable=True, autor=None):
    """Algo empieza a arder: el fuego de vehiculos_calle.py, con sus bomberos. Sin los bomberos de La calle, arde igual."""
    from . import incendios_persistentes as F, riesgos_persistentes as R
    if F.enabled(p):
        owner = R.fuente(p, "player" if responsable else autor, proteccion)
        F.ignite(p, x, y, owner=owner, culpable=not getattr(p, "_riesgo_sin_testigo", False))
        if sum(bool(f.get("persistente")) for f in getattr(p, "vc_fuegos", [])) >= 32:
            return None
    if getattr(p, "en_servidor", False) or not hasattr(p, "vc_fuegos"):
        return None
    for f in p.vc_fuegos:
        if math.hypot(f["x"] - x, f["y"] - y) < 3:
            return f                                             # ya arde ahí
    f = p.vc_incendio(x, y, nombre, responsable=responsable, autor=autor)
    if f is None:
        from .vehiculos_calle import AJ as VC
        f = {"x": x, "y": y, "nombre": nombre, "t": float(VC("incendio_segundos")), "fuerza": 100.0, "t_quema": 0.0,
             "canal": p.son("restos_ardiendo", bucle=True, xy=(x, y), ref=8, maxd=120, vol=0.8), "d": math.hypot(x - p.pos()[0], y - p.pos()[1])}
        p.vc_fuegos.append(f)
        if responsable and not F.enabled(p):
            F.avisar_recinto(p)
    f["rn_jugador"], f["rn_autor"] = bool(responsable), autor
    f["persistente"] = F.enabled(p)
    if f["persistente"] and f.get("canal") is not None:
        f["canal"].parar()
        f["canal"] = None
    causa = proteccion or getattr(p, "_tr_contacto_explosion", None)
    if causa and causa.get("proteger_jugador"):
        f["tr_contacto_proteccion"] = dict(causa, origen=(x, y, 0.), radio=2.5)
    return f


def explosion(p, x, y):
    """Una explosión: con el truco de los incendios, prende fuego donde estalla; sin él, lo que diga la opción."""
    if p.truco("fuego_propagable"):
        prender(p, x, y, tr("el fuego de una explosión"))
    else:
        p.sis.fuego_vecino.explosion(x, y, responsable=True)      # con la opción «fuego_extiende», a veces (fuego_vecino.py)


def _fuego(p, dt):
    from .incendios_persistentes import step
    return step(p, dt)


# ====================================================================== los helicópteros de la prensa y médicos
def _prensa(p, dt):
    air_services.step(p, dt)


def prensa_fuera(p, callar=False):
    air_services.stop_news(p)


def medico_aviso(p, x, y):
    return air_services.alert_medical(p, x, y)


def _medico(p, dt):
    # Ambos despachos físicos avanzan una sola vez, en _prensa.
    pass


# ====================================================================== la guerra que se reanuda
def _guerra_pendiente(p):
    g = (getattr(p.j, "trucos", None) or {}).get("guerra")
    if not g or getattr(p, "guerra", None) or not p.truco("guerras_persistentes"):
        return
    if guerras_persistentes.cargar(p, reemplazar=False):
        p.decir(tr("La guerra por {barrio} sigue donde la dejaste.").format(barrio=g["nombre"]))


# ====================================================================== los negocios
def opciones_negocio(p, l, Opcion, cerrar):
    """En un negocio en venta, con el truco: comprarlo a plazos y sin entrada."""
    if not p.truco("negocios_a_plazos") or l.id in p.j.propiedades or not venta_lugares.se_vende(l) or (l.tipo in NL.TIPOS and not NL.en_venta(p, l)):
        return []
    precio = int(_num(l.get("precio"), 0))
    total = int(precio * (100 + AJ("plazos_recargo")) / 100.0)

    jugador, mundo = p.j, p.mundo

    def firmar():
        if (p.j is not jugador or p.mundo is not mundo or not p.truco("negocios_a_plazos")
                or l.id in p.j.propiedades or l.id in p.tru().get("deudas", {})
                or (l.tipo in NL.TIPOS and not NL.en_venta(p, l))
                or precio != int(_num(l.get("precio"), 0)) or total <= 0):
            return
        NL.registrar(p, l)
        p.tru().setdefault("deudas", {})[l.id] = total
        cerrar()
        p.truco_hecho(tr("Firmas: {nombre} es tuyo y debes {total} euros. Cada medianoche se paga con lo que ganes.").format(nombre=l.nombre, total=total), "mision_ok")
    return [Opcion(tr("Comprarlo a plazos y sin entrada: {total} euros en total").format(total=total), firmar,
                   ayuda=tr("Truco. No pagas nada ahora. Cada medianoche lo que te dan tus negocios, tu efectivo y tu cuenta van a pagar la deuda hasta saldarla. Lleva un recargo del {r} por ciento.").format(r=AJ.entero("plazos_recargo")))]


def deuda_total(p):
    return mejoras_automaticas.deuda_total(p)


def _plazos(p):
    deudas = (getattr(p.j, "trucos", None) or {}).get("deudas")
    if not deudas:
        return
    j = p.j
    pagado = 0
    for lid in list(deudas):
        falta = int(_num(deudas[lid], 0))
        for clave in ("dinero", "banco"):
            n = min(falta, max(0, int(getattr(j, clave))))
            setattr(j, clave, getattr(j, clave) - n)
            falta -= n
            pagado += n
        if falta <= 0:
            del deudas[lid]
            l = p.lug(lid)
            p.decir(tr("Has terminado de pagar {nombre}.").format(nombre=l.nombre if l else lid))
        else:
            deudas[lid] = falta
    if pagado:
        p.decir(tr("Esta medianoche pagas {n} euros de tus negocios a plazos. Debes {d}.").format(n=pagado, d=deuda_total(p)))


# ====================================================================== el mercado de segunda mano
def _modelos_mercado(p):
    return [m for m in p.datos["vehiculos"] if _num(m.get("precio"), 0) > 0 and not m.get("barco") and not m.get("vuela") and not m.get("sirena") and not m.get("ferroviario")]


def _lote(p, mo, de=""):
    estado = random.randint(int(AJ("mercado_estado_min")), 95)
    return {"modelo": mo["id"], "estado": estado, "de": de,
            "precio": max(100, int(_num(mo.get("precio"), 0) * AJ("mercado_compra_pct") / 100.0 * (0.5 + estado / 200.0)))}


def _mercado(p):
    d = p.tru().setdefault("mercado", {})
    if not isinstance(d.get("lotes"), list):
        d["lotes"] = []
    if d.get("dia") != p.dia and len(d["lotes"]) < AJ.entero("mercado_lotes"):
        _mercado_dia(p)
    return d


def _mercado_dia(p):
    d = p.tru().setdefault("mercado", {})
    lotes = d.setdefault("lotes", []) if isinstance(d.get("lotes"), list) else d.setdefault("lotes", [])
    d["dia"] = p.dia
    if lotes and random.random() < 0.6:                          # la gente también compra
        lote = lotes.pop(random.randrange(len(lotes)))
        mo = p.modelos.get(lote["modelo"])
        if mo is not None:
            noticia(p, "noticias_mercado", modelo=mo["nombre"], sitio=tr("el desguace"))
    mods = _modelos_mercado(p)
    while mods and len(lotes) < AJ.entero("mercado_lotes"):
        lotes.append(_lote(p, random.choice(mods)))


def opciones_mercado(p, l, Opcion, cerrar):
    """En los desguaces y concesionarios, con el truco del mercado: vender tu vehículo entero y comprar de segunda mano."""
    if not p.truco("mercado_vehiculos"):
        return []
    j = p.j
    ops = []
    v = j.veh
    if v is not None and not v.tag and not v.modelo.get("sirena") and not getattr(v, "vehiculo_inventario", None):
        precio = max(50, int(_num(v.modelo.get("precio"), 0) * AJ("mercado_venta_pct") / 100.0 * max(0.2, v.salud / max(1.0, v.salud_max))))

        def vender():
            if (p.j is not j or j.veh is not v or v.muerto or v not in p.vehiculos
                    or not p.truco("mercado_vehiculos") or getattr(v, "_convertido", False) or getattr(v, "vehiculo_inventario", None)):
                return
            nombre = v.nombre
            p.salir_vehiculo(forzado=True)
            v.mio = False
            p.quitar_vehiculo(v)
            j.x, j.y = p.mundo.punto_libre(l.x, l.y)
            _mercado(p)["lotes"].append(dict(_lote(p, v.modelo, de="tu"), estado=int(100 * max(0.2, v.salud / max(1.0, v.salud_max)))))
            j.dinero += precio
            cerrar()
            p.truco_hecho(tr("Vendes {nombre} entero, para revender, por {precio} euros.").format(nombre=nombre, precio=precio), "dinero")
        ops.append(Opcion(tr("Mercado de segunda mano: vender {nombre} entero por {precio} euros").format(nombre=v.nombre, precio=precio), vender,
                          ayuda=tr("Truco. No lo desguazan: vuelve a la venta. Pagan según lo que vale el modelo y cómo está.")))
    for i, lote in enumerate(list(_mercado(p)["lotes"])):
        mo = p.modelos.get(lote["modelo"])
        if mo is None:
            continue

        def comprar(lote=lote, mo=mo):
            if lote not in _mercado(p)["lotes"]:
                return
            if not p.pagar(int(lote["precio"])):
                return
            _mercado(p)["lotes"].remove(lote)
            x, y, dd = p.mundo.plaza_junto_a(l)
            nv = p.crear_vehiculo(mo["id"], x, y, dd, None)
            nv.salud = nv.salud_max * max(0.1, lote["estado"] / 100.0)
            nv.cerrado = False
            if mensaje := CF.guardar(p, nv):
                cerrar()
                p.truco_hecho(mensaje, "mision_ok")
                return
            p.hacer_mio(nv, callar=True)
            cerrar()
            p.truco_hecho(tr("Compras {nombre} de segunda mano. {situar}.").format(nombre=mo["nombre"], situar=p.situar(nv.x, nv.y, tr("Está"))), "mision_ok")
        de = tr(", el que vendiste tú") if lote.get("de") == "tu" else ""
        texto = tr("Segunda mano: {nombre}, al {estado} por ciento{de}, {precio} euros").format(
            nombre=mo["nombre"], estado=lote["estado"], de=de, precio=lote["precio"])
        ayuda = (tr("Truco. Un vehículo usado, con algún golpe. Se guarda en el inventario tal como está.")
                 if CF.disponible(p, mo["id"]) else
                 tr("Truco. Un vehículo usado, con algún golpe: sale a la calle junto al local y es tuyo."))
        ops.append(Opcion(CF.rotular(p, mo, texto), comprar, ayuda=ayuda))
    return ops


# ====================================================================== la comisaría
def opciones_comisaria(p, Opcion, refrescar):
    if not p.truco("antecedentes_comisaria"):
        return []

    def borrar():
        from .trucos import ACCIONES
        if not p.j.antecedentes and not p.j.estrellas:
            p.app.son("error")
            p.decir(tr("Tu ficha ya está limpia."), True)
            return
        p.truco_hecho(ACCIONES["borrar_antecedentes"](p, None))
        refrescar()
    return [Opcion(tr("Pedir que borren tus antecedentes"), borrar,
                   ayuda=tr("Truco. Tu ficha queda limpia y dejan de buscarte. Las estadísticas de toda la partida no se borran."))]


# ====================================================================== la vida de tus conocidos
def conocidos(p):
    return [c for c in getattr(p.j, "conocidos", []) if isinstance(c, dict) and c.get("nombre")][:40]


def estado_conocido(p, c):
    vida = p.tru().setdefault("vida", {})
    return vida.setdefault(c["nombre"], {"dinero": random.randint(50, 600), "estudios": 0, "forma": random.randint(20, 60), "comidas": 0, "negocio": ""})


def _vida_conocidos(p):
    vida_on, neg_on = p.truco("vida_personajes"), p.truco("negocios_personajes")
    ocupados = {st.get("negocio") for st in p.tru().get("vida", {}).values() if isinstance(st, dict)}
    for c in conocidos(p):
        st = estado_conocido(p, c)
        st["dinero"] = int(st["dinero"]) + random.randint(AJ.entero("npc_sueldo_min"), max(AJ.entero("npc_sueldo_min"), AJ.entero("npc_sueldo_max")))
        if st.get("negocio"):
            l = p.lug(st["negocio"])
            if l is None or l.id in p.j.propiedades:
                st["negocio"] = ""                               # se lo has comprado tú, o ya no existe
                st.pop("titular_negocio", None)
            else:
                st["dinero"] += int(_num(l.get("ingresos"), 0))
        if vida_on:
            st["dinero"] -= AJ.entero("npc_comida")
            st["comidas"] = int(st.get("comidas", 0)) + 1
            if st["dinero"] >= AJ("npc_estudio") and random.random() < 0.3:
                st["dinero"] -= AJ.entero("npc_estudio")
                st["estudios"] = int(st["estudios"]) + 1
                if st["estudios"] % 10 == 0:
                    noticia(p, "noticias_estudio", nombre=c["nombre"])
            if st["dinero"] >= AJ("npc_gimnasio") and random.random() < 0.3:
                st["dinero"] -= AJ.entero("npc_gimnasio")
                st["forma"] = min(100, int(st["forma"]) + 1)
            st["dinero"] = max(0, st["dinero"])
        if neg_on and not st.get("negocio"):
            libres = [l for l in p.lugares.values() if l.tipo == "negocio" and l.id not in p.j.propiedades and l.id not in ocupados and epocas.del_presente(p, l)
                      and _num(l.get("precio"), 0) > 0 and st["dinero"] >= _num(l.get("precio"), 0) * AJ("npc_negocio_pct") / 100.0]
            if libres:
                l = min(libres, key=lambda q: _num(q.get("precio"), 0))
                st["dinero"] -= int(_num(l.get("precio"), 0) * AJ("npc_negocio_pct") / 100.0)
                st["negocio"] = l.id
                # El libro se consulta por nombre, pero un homónimo no hereda el título al cambiar la agenda.
                st["titular_negocio"] = {k: c[k] for k in ("vida_id", "social_id", "familia_id", "doble_id", "apuro_id") if c.get(k)}
                ocupados.add(l.id)
                noticia(p, "noticias_negocio", nombre=c["nombre"], negocio=l.nombre)


def vida_txt(p, c):
    st = estado_conocido(p, c)
    l = p.lug(st.get("negocio")) if st.get("negocio") else None
    return tr("{nombre}: {dinero} euros, {estudios} días de estudio, forma {forma} de cien").format(
        nombre=c["nombre"], dinero=int(st["dinero"]), estudios=int(st["estudios"]), forma=int(st["forma"])) + (tr(". Tiene {negocio}").format(negocio=l.nombre) if l else "")


def dueno_conocido(p, l):
    """El conocido que tiene ese negocio, o vacío."""
    for nombre, st in ((getattr(p.j, "trucos", None) or {}).get("vida") or {}).items():
        if isinstance(st, dict) and st.get("negocio") == l.id:
            return nombre
    return ""
