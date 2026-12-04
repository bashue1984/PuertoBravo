"""Lo que se mueve solo con los trucos puestos (versión 1.8.2): recoger lo suelto, los enemigos que caen al tocarlos, los
vehículos vacíos que embisten, volar con cualquier vehículo, los pilotos del GPS para barcos y aviones, las minas, el
lanzallamas y el extintor, los fuegos que se extienden, los helicópteros de la prensa y médicos, las guerras de bandas
que se reanudan, las noticias de lo que pasa en tu partida, el mercado de segunda mano, los negocios a plazos y que se
gestionan solos, la tienda de campaña y la vida de tus conocidos.

Todo se apoya en lo que ya hay: los fuegos son los de vehiculos_calle.py (con sus bomberos), las explosiones las de
combate.py, las noticias se suman a las de la radio (extras2.py) y del informativo de la tele (vida_protagonista.py), y
la guerra de barrio es la de guerra.py. Los números y las frases están en trucos.json (ajustes_trucos).
"""
from .i18n import tr
import math
import random

from .trucos import AJ, ARMAS, _num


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
    out = titulares(p, 2)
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
    """Compras El Faro de hoy, el de los trucos, y se lee entero (también desde el quiosco del Diario, periodico.py)."""
    precio = AJ.entero("periodico_precio")
    if not p.pagar(precio):
        return
    tit = periodico_de_hoy(p)
    lista = p.tru().setdefault("periodicos", [])
    lista.append({"dia": p.dia, "titulares": tit})
    del lista[:-max(1, AJ.entero("periodicos_max"))]
    p.son("pasar_pagina", cat="interfaz")
    p.app.decir(tr("El Faro del {fecha}. ").format(fecha=p.fecha_txt()) + " ".join(tit), True)


def menu_periodico(p, l, de_siempre):
    """El quiosco con el truco de las noticias: comprar el periódico de hoy o leer la portada, como siempre."""
    from .menus import Menu, Opcion
    app = p.app

    def comprar():
        comprar_faro(p)

    app.abrir(Menu(app, l.nombre, [
        Opcion(tr("Comprar El Faro de hoy: {precio} euros").format(precio=AJ.entero("periodico_precio")), comprar,
               ayuda=tr("Lo que ha pasado de verdad en tu partida. Se queda en el móvil, en Trucos, Una ciudad más viva, para releerlo.")),
        Opcion(tr("Mirar la portada"), lambda: de_siempre(p, l), ayuda=tr("El titular grande del día, como siempre.")),
        Opcion(tr("Volver"), lambda: app.cerrar(), ayuda=tr("Sales del quiosco."))]))


# ====================================================================== cada fotograma
def paso(p, dt):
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
    if p.truco("fuego_propagable"):
        _fuego(p, dt)
    _prensa(p, dt)
    _medico(p, dt)


def dia(p):
    _plazos(p)
    if p.truco("mejoras_automaticas"):
        _mejoras(p)
    if p.truco("personal_automatico"):
        _personal(p)
    if p.truco("vida_personajes") or p.truco("negocios_personajes"):
        _vida_conocidos(p)
    if p.truco("mercado_vehiculos"):
        _mercado_dia(p)


def _recoger(p):
    if not p.truco("recoger_todo"):
        return
    from .mochila import CATALOGO
    for o in list(p.objetos):
        if o not in p.objetos or getattr(o, "recogido", False) or o.tipo not in ("dinero", "municion", "arma", "valor", "casete", "mision"):
            continue
        if o.tipo == "mision" and (p.mision or {}).get("abriendo"):
            continue
        if o.tipo == "valor" and not p.truco("mochila_ilimitada"):
            it = CATALOGO.get(getattr(o, "item", ""))
            if it and p.moc_libre() < it["peso"]:
                continue                                         # con la mochila llena, se queda en el suelo, sin repetir el aviso
        p.recoger(o)


def _contacto(p):
    if p.j.veh:
        return
    x, y = p.pos()
    r = AJ("contacto_metros")
    for q in list(p.personas):
        if (not q.muerto and q.hostil and q.tipo not in ("civil", "aliado", "perro", "policia") and not getattr(q, "inofensivo", False)
                and not getattr(q, "deportivo", False) and q.dist(x, y) <= r):
            p.danar_persona(q, q.salud + 1)


# ====================================================================== volar con cualquier vehículo
def volar_sincronizar(p):
    v = p.j.veh
    viejo = p.tr_volador
    quiere = p.truco("volar_con_cualquiera")
    if viejo is not None and (viejo is not v or not quiere):
        if viejo is v and p.vuelo_real() and float(getattr(v, "alt", 0.0)) > 0:      # quitado en el aire: primero aterriza
            if v.fase not in ("aterrizando", "sin_motor"):
                if p.mundo.tipo == "mar" and not viejo._truco_modelo.get("barco"):
                    if not getattr(v, "_truco_aviso_mar", False):
                        v._truco_aviso_mar = True
                        p.decir(tr("El vehículo dejará de volar al llegar a tierra firme."), True)
                    return
                v.x, v.y = p.mundo.punto_libre(v.x, v.y)
                v.fase, v.vel = "aterrizando", 0.0
                p.decir(tr("Sin el truco, el vehículo baja a tierra."), True)
            return
        viejo.modelo = getattr(viejo, "_truco_modelo", viejo.modelo)
        viejo.alt, viejo.fase = 0.0, "tierra"
        p.tr_volador = None
        if viejo is v:
            v.vel = 0.0
            v.x, v.y = p.mundo.punto_libre(v.x, v.y)
            p.preparar_conduccion()
        return
    if v is not None and viejo is None and quiere and not v.modelo.get("vuela") and not getattr(v, "volando", False):
        v._truco_modelo = v.modelo
        v.modelo = dict(v.modelo, vuela=True)                    # una copia para este vehículo: el modelo de los demás no cambia
        v.fase, v.alt = "tierra", 0.0
        p.vuelo_prep(v)
        p.tr_volador = v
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
                  and not v.modelo.get("barco") and not v.modelo.get("vuela") and not p.es_mio(v) and v.dist(x, y) < radio]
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
def _ruta_agua(mundo, desde, hasta, paso=6.0, tope=4000):
    """Una ruta por el agua (o por donde se pueda pasar en el mar) de desde a hasta, por una rejilla. [] si no hay."""
    import heapq

    def libre(x, y):
        if mundo.tipo == "mar":
            return mundo.transitable(x, y)
        return mundo.superficie(x, y) == "agua"
    sx, sy = desde
    gx, gy = hasta
    ini = (round(sx / paso), round(sy / paso))
    fin = (round(gx / paso), round(gy / paso))
    abiertos = [(0.0, ini)]
    de = {ini: None}
    coste = {ini: 0.0}
    n = 0
    while abiertos and n < tope:
        n += 1
        _, c = heapq.heappop(abiertos)
        if abs(c[0] - fin[0]) <= 1 and abs(c[1] - fin[1]) <= 1:
            camino = [(gx, gy)]
            while c is not None and c != ini:
                camino.append((c[0] * paso, c[1] * paso))
                c = de[c]
            return list(reversed(camino))
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            s = (c[0] + dx, c[1] + dy)
            if s in coste or not libre(s[0] * paso, s[1] * paso):
                continue
            coste[s] = coste[c] + math.hypot(dx, dy)
            de[s] = c
            heapq.heappush(abiertos, (coste[s] + math.hypot(s[0] - fin[0], s[1] - fin[1]), s))
    return []


def pilotar(p, v, dt, teclas):
    """El piloto del GPS para barcos y aviones (truco). True si este fotograma conduce él."""
    import pygame
    aire = bool(v.modelo.get("vuela"))
    agua = not aire and (v.modelo.get("barco") or p.mundo.tipo == "mar")
    truco = "piloto_aviones" if aire else "piloto_barcos" if agua else None
    if truco is None or not p.truco(truco) or not p.piloto_puesto() or not p.gps:
        if getattr(v, "_truco_pilota", False):
            v._truco_pilota = False
            v.vel = 0.0
        return False
    if any(k in teclas for k in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_SPACE)):
        return False                                             # tus manos mandan
    if aire and p.vuelo_real() and getattr(v, "fase", "vuelo") != "vuelo":
        return False                                             # despegar y aterrizar, a mano
    g = p.gps
    sigue = g.get("sigue") or g.get("cosa")
    meta = (sigue.x, sigue.y) if sigue is not None and hasattr(sigue, "x") else tuple(g["dest"])
    clave = (p.mundo.id, round(meta[0]), round(meta[1]), aire)
    if getattr(v, "_truco_ruta_clave", None) != clave:
        v._truco_ruta = [meta] if aire else _ruta_agua(p.mundo, (v.x, v.y), meta)
        v._truco_ruta_clave = clave
        v._truco_llegado = False
        if not v._truco_ruta:
            p.decir(tr("El piloto no encuentra un camino por el agua hasta ese destino."), True)
    ruta = v._truco_ruta
    v._truco_pilota = True
    if not ruta or v._truco_llegado:
        v.vel = 0.0
        return True
    while len(ruta) > 1 and math.hypot(ruta[0][0] - v.x, ruta[0][1] - v.y) < 3.0:
        ruta.pop(0)
    tx, ty = ruta[0]
    d = math.hypot(tx - v.x, ty - v.y)
    if len(ruta) == 1 and d <= float(g.get("radio") or 12.0):
        v.vel = 0.0
        v._truco_llegado = True
        p.app.son("llegada")
        p.decir(tr("El piloto se detiene en {nombre}.").format(nombre=g.get("nombre", "")) + (tr(" Para aterrizar, la F.") if aire else ""), True)
        return True
    if not aire and not p.gastar_combustible(v, dt):
        v.vel = 0.0
        return True
    vel = min(float(v.modelo["vel_max"]) * 0.7, max(3.0, d))
    v.vel = min(vel, abs(v.vel) + float(v.modelo["acel"]) * dt)
    paso_ = min(d, v.vel * dt)
    nx, ny = v.x + (tx - v.x) / d * paso_, v.y + (ty - v.y) / d * paso_
    v.rumbo = math.degrees(math.atan2(tx - v.x, ty - v.y)) % 360
    if aire or p.mundo.transitable(nx, ny):
        v.x, v.y = nx, ny
    else:
        v._truco_ruta_clave = None                               # algo en medio: se vuelve a calcular la ruta
    p.j.stats["metros_coche"] += paso_
    if v.canal:
        v.canal.tono(v.modelo["tono"] * (0.6 + 1.3 * abs(v.vel) / max(1, v.modelo["vel_max"])))
    return True


# ====================================================================== las armas de los trucos
def usar_arma(p, a):
    j = p.j
    tipo = a.get("truco")
    truco = {"mina": "minas", "lanzallamas": "armas_incendio", "extintor": "armas_incendio"}.get(tipo)
    if not p.truco(truco):
        p.app.son("error")
        p.decir(tr("{nombre} solo funciona con su truco puesto.").format(nombre=a["nombre"]), True)
        j.t_ataque = 0.5
        return True
    if j.veh and tipo != "mina" and not p.truco("armas_desde_vehiculo"):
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
    j = p.j
    x, y = p.pos()
    if j.veh:                                                    # desde un vehículo, cae detrás
        rad = math.radians(j.veh.rumbo)
        x, y = x - math.sin(rad) * 4, y - math.cos(rad) * 4
    if p.mundo.tipo == "mar" and not j.veh:
        p.decir(tr("En el agua no se puede dejar una mina."), True)
        return
    pegada = None
    if p.truco("minas_vehiculos"):
        cand = [v for v in p.vehiculos if v is not j.veh and not v.muerto and not getattr(v, "volando", False)
                and math.hypot(v.x - x, v.y - y) <= AJ("mina_metros_vehiculo")]
        if not cand:
            p.app.son("error")
            p.decir(tr("No hay ningún vehículo a {n} metros al que pegarla. No la gastas.").format(n=AJ.entero("mina_metros_vehiculo")), True)
            return
        pegada = min(cand, key=lambda v: math.hypot(v.x - x, v.y - y))
    if not _gastar(p, a, tr("No te quedan minas.")):
        return
    j.t_ataque = a.get("cadencia", 1.2)
    mina = {"mapa": p.mundo.id, "x": pegada.x if pegada else x, "y": pegada.y if pegada else y, "espera": AJ("mina_armado"), "veh": pegada.id if pegada else None}
    p.tru().setdefault("minas", []).append(mina)
    p.son("mina_colocar", xy=(mina["x"], mina["y"]), ref=4, maxd=40)
    m = j.armas[a["id"]]
    quedan = int(m.get("cargador", 0)) + int(m.get("reserva", 0))
    p.decir((tr("Pegas una mina a {nombre}.").format(nombre=pegada.nombre) if pegada else tr("Dejas una mina a tus pies.")) + " " +
            tr("Se arma en un segundo. Te quedan {n}.").format(n=quedan))
    p.delito(3, tr("poner una mina"))                            # solo si alguien te ve ponerla


def _minas(p, dt):
    d = getattr(p.j, "trucos", None)
    lista = [m for m in (d or {}).get("minas", []) if isinstance(m, dict) and m.get("mapa") == p.mundo.id]
    if not lista or not p.truco("minas"):
        return                                                   # sin el truco, las minas puestas esperan quietas
    x0, y0 = p.pos()
    for m in lista:
        if m["espera"] > 0:
            m["espera"] -= dt
            if m["espera"] <= 0:
                p.son("mina_armada", xy=(m["x"], m["y"]), ref=4, maxd=40)
            continue
        portador = None
        if m.get("veh") is not None:
            portador = next((v for v in p.vehiculos if v.id == m["veh"]), None)
            if portador is None or portador.muerto:
                continue                                         # su vehículo no está en la calle: la mina espera
            m["x"], m["y"] = portador.x, portador.y
            if portador is not p.j.veh and abs(portador.vel) > 2:
                _estalla(p, m)
                continue
        if p.truco("minas_teletransporte"):
            enemigos = [q for q in p.personas if not q.muerto and q.hostil and q.tipo in ("enemigo", "banda")]
            if enemigos:
                q = min(enemigos, key=lambda e: math.hypot(e.x - m["x"], e.y - m["y"]))
                m["x"], m["y"] = q.x, q.y
                _estalla(p, m)
                continue
        r = AJ("mina_radio")
        pisa = any(not q.muerto and q.tipo not in ("aliado", "perro") and not getattr(q, "inofensivo", False) and math.hypot(q.x - m["x"], q.y - m["y"]) < r
                   for q in p.personas)
        pisa = pisa or any(v is not p.j.veh and v is not portador and not v.muerto and not getattr(v, "volando", False) and (v.ocupado or abs(v.vel) > 0.5)
                           and math.hypot(v.x - m["x"], v.y - m["y"]) < r + 1.5 for v in p.vehiculos)
        if pisa:
            _estalla(p, m)


def _estalla(p, m):
    lista = p.tru().get("minas", [])
    if m in lista:
        lista.remove(m)
    x, y = m["x"], m["y"]
    p.explosiones.append({"t": 0.0, "x": x, "y": y, "radio": AJ("mina_explosion"), "dano": AJ("mina_dano"), "arma": "mina_incendiaria", "sigue": None})
    prender(p, x, y, tr("el fuego de una mina"))
    noticia(p, "noticias_mina", barrio=p.mundo.barrio(x, y)["nombre"])


def _llama(p, a):
    j = p.j
    if not _gastar(p, a, tr("El lanzallamas está vacío. Pulsa R para recargar.")):
        return
    j.t_ataque = a.get("cadencia", 0.6)
    p.son("lanzallamas", vol=0.8)
    p._ruido_disparo(*p.pos())
    alcance = AJ("llama_metros")
    x, y = p.pos()
    o = p.objetivo
    if o is None or getattr(o, "muerto", False) or o.dist(x, y) > alcance:
        cand = [e for e in p._objetivos(False) if e.dist(x, y) <= alcance]
        o = cand[0] if cand else None
    tx, ty = (o.x, o.y) if o is not None else _frente(p, alcance * 0.7)
    dio = False
    for q in list(p.personas):
        if not q.muerto and q.tipo not in ("aliado", "perro") and math.hypot(q.x - tx, q.y - ty) < 2.5:
            p.danar_persona(q, AJ("llama_dano"))
            dio = True
    for v in list(p.vehiculos):
        if v is not j.veh and not v.muerto and not getattr(v, "volando", False) and math.hypot(v.x - tx, v.y - ty) < 3.0:
            p.danar_vehiculo(v, AJ("llama_dano") * 2)
            dio = True
    if random.random() * 100 < AJ("llama_fuego_pct") or p.truco("fuego_propagable"):
        prender(p, tx, ty, tr("las llamas del lanzallamas"))
    if not dio:
        p.decir(tr("Las llamas no alcanzan a nadie."))


def _extintor(p, a):
    j = p.j
    m = j.armas[a["id"]]
    if m["cargador"] <= 0:
        p.son("sin_balas")
        p.decir(tr("El extintor está vacío. En una armería venden otro."), True)
        j.t_ataque = 0.4
        return
    m["cargador"] -= 1
    j.t_ataque = a.get("cadencia", 0.6)
    p.son("extintor", vol=0.8)
    x, y = p.pos()
    r = AJ("extintor_metros")
    apagados = 0
    for f in list(getattr(p, "vc_fuegos", [])):
        if math.hypot(f["x"] - x, f["y"] - y) < r:
            f["fuerza"] = float(f.get("fuerza", 100.0)) - AJ("extintor_fuerza")
            if f["fuerza"] <= 0:
                p.vc_apagar(f, por_ti=True)
                apagados += 1
    for v in p.vehiculos:
        if not v.muerto and v.ardiendo >= 0 and v.dist(x, y) < r:
            v.ardiendo = -1.0
            if getattr(v, "fuego", None) is not None:
                v.fuego.parar()
                v.fuego = None
            v.salud = max(v.salud, 1.0)
            apagados += 1
            p.decir(tr("Apagas el fuego de {nombre}.").format(nombre=v.nombre))
    cerca = any(math.hypot(f["x"] - x, f["y"] - y) < r for f in getattr(p, "vc_fuegos", []))
    if not apagados and not cerca:
        p.decir(tr("No hay nada ardiendo a tu alcance."))
    elif cerca and not apagados:
        p.decir(tr("El fuego pierde fuerza. Sigue."))


def armeria(p, Opcion, comprar, factor, refrescar):
    """Lo que se vende en la armería con los trucos de las minas y de las armas de fuego."""
    from .combate import ayuda_arma, ficha_corta
    from .combate import unidad
    j = p.j
    ops = []
    for a in ARMAS:
        a = p.armas_d.get(a["id"], a)
        truco = "minas" if a["truco"] == "mina" else "armas_incendio"
        if not p.truco(truco):
            continue
        if a["id"] not in j.armas:
            ops.append(Opcion(tr('{nombre}: {int} euros. {capitalize}').format(nombre=a['nombre'], int=int(a['precio'] * factor), capitalize=ficha_corta(a).capitalize()),
                              comprar(a), ayuda=ayuda_arma(a)))
        elif a["tipo"] == "defensa":
            def nuevo(a=a):
                if p.pagar(int(a["precio"] * factor)):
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
    return ops


# ====================================================================== el fuego
def prender(p, x, y, nombre):
    """Algo empieza a arder: el fuego de vehiculos_calle.py, con sus bomberos. Sin los bomberos de La calle, arde igual."""
    if getattr(p, "en_servidor", False) or p.mundo.tipo == "mar" or not hasattr(p, "vc_fuegos"):
        return None
    for f in p.vc_fuegos:
        if math.hypot(f["x"] - x, f["y"] - y) < 3:
            return f                                             # ya arde ahí
    f = p.vc_incendio(x, y, nombre)
    if f is None:
        from .vehiculos_calle import AJ as VC
        f = {"x": x, "y": y, "nombre": nombre, "t": float(VC("incendio_segundos")), "fuerza": 100.0, "t_quema": 0.0,
             "canal": p.son("restos_ardiendo", bucle=True, xy=(x, y), ref=8, maxd=120, vol=0.8), "d": math.hypot(x - p.pos()[0], y - p.pos()[1])}
        p.vc_fuegos.append(f)
    return f


def explosion(p, x, y):
    """Una explosión, con el truco de los incendios: prende fuego donde estalla."""
    if p.truco("fuego_propagable"):
        prender(p, x, y, tr("el fuego de una explosión"))


def _fuego(p, dt):
    fuegos = list(getattr(p, "vc_fuegos", []))
    if not fuegos:
        return
    for f in fuegos:
        f["vida"] = float(f.get("vida", 0.0)) + dt
        if f["vida"] < AJ("fuego_vida_max"):
            f["t"] = max(float(f["t"]), 5.0)                      # sigue ardiendo hasta que lo apaguen
        f["t_propaga"] = float(f.get("t_propaga", AJ("propaga_segundos"))) - dt
        if f["t_propaga"] <= 0 and len(p.vc_fuegos) < AJ("fuegos_max"):
            f["t_propaga"] = AJ("propaga_segundos") * random.uniform(0.8, 1.3)
            ang = random.uniform(0, 2 * math.pi)
            dd = AJ("propaga_metros") * random.uniform(0.6, 1.0)
            nx, ny = f["x"] + math.sin(ang) * dd, f["y"] + math.cos(ang) * dd
            if 0 <= nx <= p.mundo.ancho and 0 <= ny <= p.mundo.alto:
                nuevo = prender(p, nx, ny, f["nombre"])
                if nuevo is not None and nuevo is not f:
                    p.son("fuego_propaga", xy=(nx, ny), ref=8, maxd=120)
                    if math.hypot(nx - p.pos()[0], ny - p.pos()[1]) < 80:
                        p.decir(tr("El fuego se extiende."))
                    if len(p.vc_fuegos) == 3:
                        noticia(p, "noticias_fuego", barrio=p.mundo.barrio(nx, ny)["nombre"])
        f["t_arde"] = float(f.get("t_arde", 1.0)) - dt
        if f["t_arde"] > 0:
            continue
        f["t_arde"] = 1.0
        for q in list(p.personas):
            if q.muerto or math.hypot(q.x - f["x"], q.y - f["y"]) > 2.5:
                continue
            if q.tipo == "civil":
                p.asustar(q, 12)
            elif q.hostil and q.tipo in ("enemigo", "banda"):
                p.danar_persona(q, 6)
        for v in list(p.vehiculos):
            if v is not p.j.veh and not v.muerto and v.ardiendo < 0 and not getattr(v, "volando", False) and math.hypot(v.x - f["x"], v.y - f["y"]) < 2.5:
                p.danar_vehiculo(v, v.salud + 1)


# ====================================================================== los helicópteros de la prensa y médicos
def _sonido_heli(p):
    return (p.modelos.get("helicoptero") or {}).get("motor", "motor_helicoptero")


def _prensa(p, dt):
    activo = p.truco("helicopteros_prensa") and p.j.estrellas >= AJ("prensa_estrellas")
    h = p.tr_prensa
    if activo and h is None:
        x, y = p.pos()
        c = p.son(_sonido_heli(p), bucle=True, xy=(x, y + AJ("prensa_metros")), ref=35, maxd=460, vol=0.55)
        try:
            c.alto = 60.0
        except Exception:
            pass
        p.tr_prensa = {"canal": c, "t": random.uniform(20, 35), "ang": random.uniform(0, 2 * math.pi), "barrio": p.mundo.barrio(x, y)["nombre"]}
        p.son("notificacion", cat="interfaz")
        p.decir(AJ.frase("frases_prensa_llega"))
        return
    if h is None:
        return
    if not activo:
        prensa_fuera(p)
        return
    x, y = p.pos()
    h["ang"] += 0.35 * dt
    if h["canal"] is not None:
        h["canal"].mover(x + math.sin(h["ang"]) * AJ("prensa_metros"), y + math.cos(h["ang"]) * AJ("prensa_metros"))
    h["barrio"] = p.mundo.barrio(x, y)["nombre"]
    h["t"] -= dt
    if h["t"] <= 0:
        h["t"] = random.uniform(25, 40)
        from . import mundo as M
        rumbo = M.cardinal(p.j.veh.rumbo if p.j.veh else p.j.rumbo)
        p.decir(AJ.frase("frases_prensa_directo", barrio=h["barrio"], rumbo=rumbo))


def prensa_fuera(p, callar=False):
    h = p.tr_prensa
    if h is None:
        return
    p.tr_prensa = None
    if h.get("canal") is not None:
        h["canal"].parar()
    if not callar:
        p.decir(AJ.frase("frases_prensa_se_va"))
    noticia(p, "noticias_persecucion", barrio=h.get("barrio", ""))


def medico_aviso(p, x, y):
    """Ha caído alguien (calle.aviso_ambulancia): con el truco, a veces viene un helicóptero médico."""
    if not p.truco("helicopteros_medicos") or p.tr_medico is not None or p.mundo.tipo == "mar" or random.random() > 0.5:
        return
    p.tr_medico = {"x": x, "y": y, "t": AJ("medico_espera"), "estado": "espera", "canal": None, "barrio": p.mundo.barrio(x, y)["nombre"]}


def _medico(p, dt):
    m = p.tr_medico
    if m is None:
        return
    if not p.truco("helicopteros_medicos"):
        if m.get("canal") is not None:
            m["canal"].parar()
        p.tr_medico = None
        return
    cerca = math.hypot(m["x"] - p.pos()[0], m["y"] - p.pos()[1]) < 150
    if m["estado"] == "espera":
        if any(not q.muerto and q.hostil and math.hypot(q.x - m["x"], q.y - m["y"]) < 60 for q in p.personas):
            return                                               # hasta que no acaba el peligro, no baja
        m["t"] -= dt
        if m["t"] <= 0:
            m["estado"], m["t"] = "posado", AJ("medico_dura")
            m["canal"] = p.son(_sonido_heli(p), bucle=True, xy=(m["x"], m["y"]), ref=30, maxd=400, vol=0.6)
            if cerca:
                p.decir(AJ.frase("frases_medico_llega", nombre=tr("la persona herida")))
        return
    m["t"] -= dt
    if m["t"] <= 0:
        if m.get("canal") is not None:
            m["canal"].parar()
        if cerca:
            p.decir(AJ.frase("frases_medico_se_va"))
        noticia(p, "noticias_medico", barrio=m["barrio"])
        p.tr_medico = None


# ====================================================================== la guerra que se reanuda
def _guerra_pendiente(p):
    g = (getattr(p.j, "trucos", None) or {}).get("guerra")
    if not g or getattr(p, "guerra", None) or p.mundo.id != g.get("mapa") or not p.truco("guerras_persistentes"):
        return
    b = p.mundo.barrio(*p.pos())
    if b["id"] != g.get("barrio"):
        return
    del p.tru()["guerra"]
    if p.empezar_guerra(b, defensa=bool(g.get("defensa")), banda=g.get("banda") or None):
        p.decir(tr("La guerra por {barrio} sigue donde la dejaste.").format(barrio=b["nombre"]))


# ====================================================================== los negocios
def opciones_negocio(p, l, Opcion, cerrar):
    """En un negocio en venta, con el truco: comprarlo a plazos y sin entrada."""
    if not p.truco("negocios_a_plazos") or l.id in p.j.propiedades:
        return []
    precio = int(_num(l.get("precio"), 0))
    total = int(precio * (100 + AJ("plazos_recargo")) / 100.0)

    def firmar():
        p.j.propiedades.append(l.id)
        p.tru().setdefault("deudas", {})[l.id] = total
        cerrar()
        p.truco_hecho(tr("Firmas: {nombre} es tuyo y debes {total} euros. Cada medianoche se paga con lo que ganes.").format(nombre=l.nombre, total=total), "mision_ok")
    return [Opcion(tr("Comprarlo a plazos y sin entrada: {total} euros en total").format(total=total), firmar,
                   ayuda=tr("Truco. No pagas nada ahora. Cada medianoche lo que te dan tus negocios, tu efectivo y tu cuenta van a pagar la deuda hasta saldarla. Lleva un recargo del {r} por ciento.").format(r=AJ.entero("plazos_recargo")))]


def deuda_total(p):
    return sum(int(_num(v, 0)) for v in ((getattr(p.j, "trucos", None) or {}).get("deudas") or {}).values())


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


def _negocios(p):
    return [p.lug(i) for i in p.j.propiedades if p.lug(i) is not None and p.lug(i).tipo == "negocio"]


def _personal(p):
    n = 0
    for l in _negocios(p):
        e = p.hon_emp(l)
        tope = p.hon_max_empleados(e)
        if e["emp"] < tope:
            n += tope - e["emp"]
            e["emp"] = tope
    if n:
        p.decir(tr("Contratas solo a {n} personas para tus negocios.").format(n=n))


def _mejoras(p):
    for l in _negocios(p):
        e = p.hon_emp(l)
        m = p.hon_mejora(int(e["nivel"]) + 1)
        if not m or p.hon_mejora_motivo(l):
            continue
        coste = p.hon_mejora_coste(l, m)
        if deuda_total(p) or p.j.dinero < coste:
            continue
        p.j.dinero -= coste
        e["nivel"] = int(e["nivel"]) + 1
        p.decir(tr("Con lo ganado, {nombre} sube al nivel {nivel}.").format(nombre=l.nombre, nivel=e["nivel"]))


# ====================================================================== el mercado de segunda mano
def _modelos_mercado(p):
    return [m for m in p.datos["vehiculos"] if _num(m.get("precio"), 0) > 0 and not m.get("barco") and not m.get("vuela") and not m.get("sirena")]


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
    if v is not None and not v.tag and not v.modelo.get("sirena"):
        precio = max(50, int(_num(v.modelo.get("precio"), 0) * AJ("mercado_venta_pct") / 100.0 * max(0.2, v.salud / max(1.0, v.salud_max))))

        def vender():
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
            p.hacer_mio(nv, callar=True)
            cerrar()
            p.truco_hecho(tr("Compras {nombre} de segunda mano. {situar}.").format(nombre=mo["nombre"], situar=p.situar(nv.x, nv.y, tr("Está"))), "mision_ok")
        de = tr(", el que vendiste tú") if lote.get("de") == "tu" else ""
        ops.append(Opcion(tr("Segunda mano: {nombre}, al {estado} por ciento{de}, {precio} euros").format(nombre=mo["nombre"], estado=lote["estado"], de=de, precio=lote["precio"]),
                          comprar, ayuda=tr("Truco. Un vehículo usado, con algún golpe: sale a la calle junto al local y es tuyo.")))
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
            from . import epocas                                 # tus otros protagonistas viven hoy: no compran en 1929 (1.8.4)
            libres = [l for l in p.lugares.values() if l.tipo == "negocio" and l.id not in p.j.propiedades and l.id not in ocupados and epocas.del_presente(p, l)
                      and _num(l.get("precio"), 0) > 0 and st["dinero"] >= _num(l.get("precio"), 0) * AJ("npc_negocio_pct") / 100.0]
            if libres:
                l = min(libres, key=lambda q: _num(q.get("precio"), 0))
                st["dinero"] -= int(_num(l.get("precio"), 0) * AJ("npc_negocio_pct") / 100.0)
                st["negocio"] = l.id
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
