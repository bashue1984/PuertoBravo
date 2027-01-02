"""Radar, destinos del GPS y paseo automático de la partida."""
import math

from . import traje_sigilo_estado as TS, grafiti, nucleo_estado, rotulos_vehiculos as VI
from . import mundo as M, seleccion_robo, epocas, mision_al_entrar, policia_personal
from .entidades import Objeto, Persona, Vehiculo
from .i18n import tr, polaco as _pl

PASEO_MARGEN_VIA = M.CALZADA - 1.6 + 0.2       # toda la calzada por la que va la vía: se espera en la acera


def _vehiculo_radar(v):
    nombre = policia_personal.nombre(v, v.nombre)
    if v.ia == "policia":
        return (nombre if nombre != v.nombre else nombre + tr(", policía")) + grafiti.carroceria(v)
    return nombre + (tr(", vehículo aparcado") if v.ia == "aparcado" else
                     tr(", en marcha") if v.ia or v.tag == "vuelo_visitante" else tr(", vehículo parado")) + grafiti.carroceria(v)


def _radar_construir(self):
    from . import equipo_especial
    if equipo_especial.electronica(self):
        return []
    from . import trucos_obstaculos
    trucos_obstaculos.sincronizar(self)
    x, y = self.pos()
    f = self.cfg["radar_filtro"]
    k = self.cl_alcance()                                    # con niebla y su opción, menos alcance (clima.py)
    lista = []
    if f in ("todo", "lugares"):
        lista += [(l.nombre, l.x, l.y, l) for l in self.mundo.lugares.values() if math.hypot(l.x - x, l.y - y) <= 110]
    if f in ("todo", "vehiculos"):
        lista += [(_vehiculo_radar(v), v.x, v.y, v)
                  for v in self.vehiculos if v is not self.j.veh and not v.muerto and v.dist(x, y) <= 70 * k]
    if f in ("todo", "personas"):
        lista += [(_opis_radar(p) + (tr(", herido en el suelo") if getattr(p, "atrop_suelo", 0.0) > 0 else tr(", cadáver") if p.muerto else tr(" hostil") if p.hostil else ""), p.x, p.y, p) for p in self.personas if p.dist(x, y) <= self.sis.sucesos_volante.alcance(p, 60 * k) and not TS.activo(self, p) and (not p.muerto or getattr(p, "queda", False))]
        lista += [(tr("{n}, tu amigo, {como}").format(n=r.nombre, como=self.como_va(r)), r.x, r.y, r) for r in getattr(self, "remotos", {}).values()
                  if r.mapa == self.mundo.id and r.visto and r.dist(x, y) <= 200]
    if f in ("todo", "objetos"):
        lista += [(o.nombre, o.x, o.y, o) for o in self.objetos if o.dist(x, y) <= self.sis.sucesos_volante.alcance(o, 90 * k)]      # lo del suceso, más lejos
    lista += self.marc_radar(x, y, f)                        # tus marcadores, con su sonido (marcadores.py)
    lista.sort(key=lambda e: math.hypot(e[1] - x, e[2] - y))
    return lista

def radar(self, delta):
    if self.mision:
        self.mision["radar_usado"] = True                    # hay ejercicios de tutorial que piden haberlo usado
    recorrer_radar(self, delta, self._radar_construir())


def recorrer_radar(self, delta, filas, inicial=None):
    """La calle y los recintos comparten cursor, selección explícita, sonido y anuncio."""
    x, y = self.pos()
    actual = self.radar_lista[self.radar_idx][3] if 0 <= self.radar_idx < len(self.radar_lista) else None
    self.radar_lista = filas
    if not self.radar_lista:
        seleccion_robo.anotar(self, None, "tab")
        self.radar_idx = -1
        self.app.son("error")
        self.decir(tr("El radar no detecta nada cerca."), True)
        return
    idx = next((k for k, e in enumerate(self.radar_lista) if e[3] is actual), None)
    if idx is None:
        extremo = 0 if delta > 0 else len(self.radar_lista) - 1
        idx = next((k for k, e in enumerate(filas) if e[3] is inicial), extremo) if inicial is not None else extremo
    else:
        idx = (idx + delta) % len(self.radar_lista)
    self.radar_idx = idx
    nom, ex, ey, cosa = self.radar_lista[idx]
    seleccion_robo.anotar(self, cosa, "tab")
    d = math.hypot(ex - x, ey - y)
    if d > 0.5:
        f = min(d, 18) / d
        self.son(getattr(cosa, "sonido_radar", "radar"), xy=(x + (ex - x) * f, y + (ey - y) * f), ref=6, maxd=60, cat="interfaz")
    anuncio = tr("{situar}. {v} de {len}.").format(situar=self.situar(ex, ey, nom), v=idx + 1, len=len(self.radar_lista))
    if isinstance(cosa, Persona) and nucleo_estado.interlocutor(self, cosa):
        anuncio = tr("Miembro del núcleo leal, {descripcion}").format(descripcion=anuncio)
    elif isinstance(cosa, Vehiculo):
        anuncio = VI.rotular_vehiculo(self, cosa, anuncio)
    self.decir(anuncio, True)
    return cosa


def baliza_radar(self):
    if not (0 <= self.radar_idx < len(self.radar_lista)):
        seleccion_robo.anotar(self, None, "b")
        self.decir(tr("Primero elige algo con el radar, pulsando Tabulador."), True)
        return
    nom, ex, ey, obj = self.radar_lista[self.radar_idx]
    if isinstance(obj, Vehiculo):
        # La dotación pudo bajar o embarcar entre Tab y B.
        nom, ex, ey = _vehiculo_radar(obj), obj.x, obj.y
    seleccion_robo.anotar(self, obj, "b")
    sigue = obj if isinstance(obj, (Vehiculo, Persona)) else None
    # Si ya ibas a algún sitio, esto es un desvío: el destino de antes se guarda y vuelve solo al acabar con esto.
    marca = self.fijar_gps(ex, ey, nom, sigue=sigue, desvio=True, cosa=obj)
    if marca and isinstance(obj, Vehiculo):
        marca["vehiculo_radar"] = True
    antes = (self.gps or {}).get("anterior")
    if antes is None and isinstance(obj, Vehiculo) and policia_personal.con_agentes(obj):
        self.decir(nom, True)
    if antes is not None:
        como = tr("Al subir a él") if isinstance(obj, Vehiculo) else tr("Al llegar a su lado") if isinstance(obj, Persona) else tr("Al llegar")
        aviso = tr('Desvío a {nom}. {como}, el GPS vuelve a {nombre}. Con Mayúsculas G cancelas el desvío y vuelves a lo que llevabas.').format(
            nom=nom, como=como, nombre=antes['nombre'])
        self.decir(aviso)

def _volver_del_desvio(self, texto=""):
    """Se acabó el desvío: el GPS vuelve al destino que esperaba debajo, y lo dice. False si no había ninguno."""
    antes = (self.gps or {}).get("anterior")
    if antes is None:
        return False
    if self.piloto_completo() and self._llegado_a(self.gps):
        self.pausar_piloto(antes["nombre"])                   # llegado al desvío: el piloto no se va solo a lo de antes (issue 62)
    eleccion = seleccion_robo.ruta_elegida(self)
    self.gps = antes
    if eleccion:
        seleccion_robo.marcar_ruta(self, antes, eleccion)
    antes["clave"] = None
    self.t_gps = 0.0
    self.app.son("notificacion")
    self.decir(tr('{texto} El GPS vuelve a {nombre}.').format(texto=(texto), nombre=(antes['nombre'])).strip(), canal="gps")
    self._recalcular_gps()
    return True

def _gps_cosa_acabada(self, g):
    """El destino era una cosa (un vehículo, una persona, un objeto) y ya no hay nada que buscar: te has subido a
    ese vehículo, has llegado junto a esa persona, has recogido el objeto, o ya no está. El destino se acaba y,
    si era un desvío, el GPS vuelve a lo de antes diciéndolo. True si se ha acabado."""
    c = g.get("cosa") if g.get("cosa") is not None else g.get("sigue")
    if c is None:
        return False
    if g["auto"]:                                            # lo que persigue una misión o un trabajo: solo si ha caído
        if not getattr(c, "muerto", False):
            return False
        if g is self.gps:
            self.gps = None
        return True
    if isinstance(c, Vehiculo):
        if self.j.veh is c:
            texto = tr('Ya estás en {nombre}.').format(nombre=(c.nombre))
        elif c.muerto or c not in self.vehiculos:
            texto = tr('{nombre} ya no está.').format(nombre=(c.nombre))
        else:
            return False
    elif isinstance(c, Persona):
        if c.muerto or c not in self.personas:
            texto = tr('{nombre} ya no está.').format(nombre=(c.nombre))
        elif g.get("anterior") is not None and c.dist(*self.pos()) <= (10 if self.j.veh else 3):
            texto = tr('Has llegado junto a {nombre}.').format(nombre=(c.nombre))
        else:
            return False
    elif isinstance(c, Objeto):
        if c in self.objetos:
            return False
        texto = tr('{nombre}: recogido.').format(nombre=(c.nombre)) if getattr(c, "recogido", False) else tr('{nombre} ya no está.').format(nombre=(c.nombre))
    else:
        return False
    if g is self.gps and not self._volver_del_desvio(texto):
        self.decir(texto + tr(" El GPS se queda sin destino."), canal="gps")
        self.gps = None
    return True

# -------------------------------------------------------------------- GPS
def fijar_gps(self, x, y, nombre, sigue=None, auto=False, radio=None, callar=False, desvio=False, cosa=None):
    """Marca un destino. El GPS tiene un solo destino, `self.gps`: de él salen la G, los pitidos, la baliza y el piloto.
    Debajo puede esperar otro (`anterior`), al que se vuelve, diciéndolo, cuando el de arriba se acaba:
    - lo que marcas tú mientras la misión o el trabajo tienen marcado lo suyo es un desvío: lo suyo espera debajo;
    - lo que marcas con la B del radar o con Mayúsculas L (`desvio`) es un desvío de lo que llevaras, fuera lo que fuera;
    - si la misión o el trabajo cambian de destino mientras estás en un desvío, cambia lo que espera debajo.
    `auto` es lo que marca el juego (misión o trabajo). `cosa` es el vehículo, la persona o el objeto al que se va.
    Devuelve el destino creado."""
    g = {"dest": (x, y), "nombre": nombre, "ruta": [], "clave": None, "recordado": None,
         "sigue": sigue, "auto": auto, "radio": radio, "cosa": cosa, "mapa": self.mundo.id}
    viejo = self.gps
    if viejo is not None and auto and not viejo["auto"] and viejo.get("sobre_auto"):
        viejo["anterior"] = g                                # estás en un desvío: lo nuevo de la misión espera debajo
        self.decir(tr('Sigues en el desvío a {nombre}. Cuando lo acabes, el GPS irá a {nombre2}.').format(nombre=(viejo['nombre']), nombre2=(nombre)))
        return g
    if viejo is not None and not auto:
        base = viejo.get("anterior") or (viejo if viejo["auto"] or desvio else None)
        if base is not None and math.hypot(base["dest"][0] - x, base["dest"][1] - y) >= 3:      # si es el mismo sitio, no hay desvío que valga
            g["anterior"] = base
            g["sobre_auto"] = bool(base["auto"] or base.get("sobre_auto"))      # un desvío de lo que marca la misión o el trabajo
    if auto and viejo is not None and self.piloto_completo() and self._llegado_a(viejo) and \
            math.hypot(viejo["dest"][0] - x, viejo["dest"][1] - y) > 30 and not self.piloto_sigue_solo():
        self.pausar_piloto(nombre)                           # el paso siguiente de una misión o un trabajo: el piloto espera (issue 62)
    elif not auto:
        self.piloto_en_pausa = False                         # lo has marcado tú: el piloto va adonde le dices
    self.gps = g
    self.t_gps = 0.0
    self._recalcular_gps()
    if self.gps is not g:                                    # lo que se iba a buscar ya no estaba
        return g
    if callar:
        g["clave"] = self._instruccion()[0]
    else:
        # Una marca expresa sustituye a una selección anterior solo para viajar.
        # Las rutas automáticas y el seguimiento del mismo blanco no cambian la prioridad.
        if not auto and (cosa is None or cosa is not seleccion_robo.obtener_seleccion(self)):
            seleccion_robo.marcar_ruta(self, g)
        self.app.son("notificacion")
        if g.get("anterior") is not None and not desvio:
            self.decir(tr('Desvío a {nombre}. Al llegar, el GPS vuelve a {nombre2}.').format(nombre=(nombre), nombre2=(g['anterior']['nombre'])))
    return g

def empezar_mision_aqui(self, m, l):
    self.mision_marcada = None
    if m.get("honrada"):                                     # el buen camino se ofrece: nadie está obligado a seguirlo para entrar en el sitio
        self.hon_ofrecer_mision(m, l)
        return
    self.iniciar_mision(m)

def elegir_mision_aqui(self, l, ms):
    """Varias misiones empiezan en este sitio: se elige cuál, o se entra sin empezar ninguna."""
    from . import menus_juego as mj
    from .menus import Menu, Opcion
    app = self.app

    mision_al_entrar.recordar_ofertas(self, l, ms)

    def empezar(m):
        def f():
            app.cerrar(menu)
            self.empezar_mision_aqui(m, l)
        return f

    def entrar():
        app.cerrar(menu)
        mj.lugar(self, l)
    ops = [Opcion(tr('{titulo}. {resumen}').format(titulo=m["titulo"], resumen=self.txt(m.get("resumen", ""), m)), empezar(m),
                  ayuda=self.mision_vehiculo_txt(m) or tr("Intro la empieza.")) for m in ms]
    ops.append(Opcion(tr('Entrar en {nombre} sin empezar ninguna').format(nombre=l.nombre), entrar, ayuda=tr("Abre el menú del sitio, como cualquier otro día.")))

    def entrar_callado():
        mision_al_entrar.callar_hoy(self, l, ms)
        entrar()
    ops.append(Opcion(tr("Entrar y no volver a preguntar aquí hoy"), entrar_callado, ayuda=mision_al_entrar.ayuda_aplazar()))
    menu = Menu(app, tr('Aquí empiezan {n} misiones. ¿Cuál quieres hacer?').format(n=len(ms)), ops,
                intro=tr("Si marcas una en el móvil, en Misiones, la próxima vez empieza esa sin preguntar."))
    app.abrir(menu)

def salida_teletransporte(p, destino):
    """Camino más corto solo por carreteras transitables a pie, sin confundir las puertas con carreteras."""
    if p.j.veh is not None or p.en_servidor or not p.truco("teletransporte_u"):
        return None
    epoca = epocas.actual(p)
    vistos = {p.mundo.id}
    cola = [(p.mundo, None)]
    for mapa, primera in cola:
        for salida in mapa.lugares.values():
            if salida.tipo != "salida" or salida.get("a_pie") or salida.get("puerta_interior"):
                continue
            otro = salida.get("a_mapa")
            if otro in vistos or otro not in p.mapas:
                continue
            llegada = p.lug(salida.get("a_lugar"))
            if (llegada is None or llegada.mapa != otro or epocas.epoca_mapa(p, otro) != epoca
                    or p.mapas[otro].tipo in ("mar", "recinto") or not p.mapa_jugable(otro)
                    or p.sis.mundo_abierto.cerrada(otro)):
                continue
            if otro == destino:
                return primera or salida
            vistos.add(otro)
            cola.append((p.mapas[otro], primera or salida))
    return None


def viaje_actual(p):
    g = p.gps or {}
    return g.get("final"), g.get("final_marca"), g.get("auto", False), seleccion_robo.ruta_elegida(p)


def gps_a_lugar(self, lugar, auto=False, callar=False, desvio=False, elegido=False):
    lugar = self.lug(lugar) if isinstance(lugar, str) else lugar
    if lugar is None:
        return
    ident = getattr(lugar, "id", None)
    if ident in self.j.propiedades or (not auto and (elegido or ident in self.lugares)):
        if not epocas.comprobar_destino(self, lugar):
            return
    if lugar.mapa != self.mundo.id:
        con = self.conexion_hacia(lugar.mapa)
        destino = self.mapas[lugar.mapa].nombre
        if con is None:
            self.decir(tr('{nombre} está en {destino}, pero no encuentro cómo llegar desde aquí.').format(nombre=(lugar.nombre), destino=(destino)))
            return
        como = {"salida": tr("Coge la carretera en un vehículo"), "estacion": tr("Toma el autobús"), "embarcadero": tr("Zarpa en barco"),
                "muelle": tr("Atraca"), "helipuerto": tr("Vuela")}.get(con.tipo, tr("Ve"))
        if con.tipo == "salida" and not self.j.veh and not self.en_servidor:
            como = tr("Ve") if con.get("a_pie") else tr("Toma la carretera a pie")
        g = self.fijar_gps(con.x, con.y, con.nombre, auto=auto, callar=True, radio=6 if con.tipo != "salida" else None, desvio=desvio)
        g["final"] = lugar.id
        if elegido or (not auto and not callar):
            g["consulta_lugar"] = ident
            seleccion_robo.marcar_ruta(self, g, elegido or True)
        if not callar:
            self.app.son("notificacion")
        self.decir(tr('{nombre} está en {destino}. {como}: te guío hasta {nombre2}.').format(nombre=(lugar.nombre), destino=(destino), como=(como), nombre2=(con.nombre)))
        return
    g = self.fijar_gps(lugar.x, lugar.y, lugar.nombre, auto=auto, callar=callar, desvio=desvio)
    if elegido or (not auto and not callar):
        g["consulta_lugar"] = ident
    if elegido:
        seleccion_robo.marcar_ruta(self, g, elegido)

def quitar_gps_auto(self, fin=False):
    """La misión o el trabajo ya no tienen ese destino: se quita el suyo, esté arriba o esperando debajo de un desvío.
    Lo que hayas marcado tú se queda. Con `fin`, la misión o el trabajo se han acabado: tu destino deja de ser un desvío."""
    g = self.gps
    if g is None:
        return
    if g["auto"]:
        self.gps = None
        return
    if (g.get("anterior") or {}).get("auto"):
        g["anterior"] = None
    if fin:
        g.pop("sobre_auto", None)

def cancelar_gps(self, hablar=False):
    """Sin `hablar` lo quita el juego: se va todo, también lo que esperaba debajo. Con `hablar` lo quita el jugador
    (Mayúsculas G): primero el desvío y, a la siguiente, el destino. Lo que quita el jugador se recupera con Control G."""
    if hablar:
        return self.quitar_gps_jugador()
    self.gps = None


def repetir_gps(self):
    if not self.gps:
        self.decir(tr("No hay destino marcado. Pulsa L para elegir un lugar o M para abrir el móvil."), True)
        return
    self._recalcular_gps()
    if not self.gps:                  # lo que buscabas ya está recogido o ya no está: _recalcular_gps lo ha dicho y ha quitado el destino
        return
    clave, texto = self._instruccion()
    self.gps["clave"] = clave
    self.decir(texto, True, canal="gps")

def _recalcular_gps(self):
    g = self.gps
    if self._gps_cosa_acabada(g):
        return
    if g["sigue"] is not None:
        s = g["sigue"]
        g["dest"] = (s.x, s.y)
    x, y = self.pos()
    d = math.hypot(g["dest"][0] - x, g["dest"][1] - y)
    if not self.j.veh and (d < 6 or (d < 95 and self._linea_libre(x, y, g["dest"][0], g["dest"][1]))):       # recto solo si no hay un edificio en medio
        g["ruta"] = [g["dest"]]         # a pie y a la vista: directo al destino
    else:
        ruta = self.mundo.ruta(x, y, g["dest"][0], g["dest"][1])
        if self.j.veh and len(ruta) > 1 and self.destino_en_calzada(g) != tuple(g["dest"]):
            ruta.pop()                  # en vehículo, el último tramo hasta un sitio lejos de la calle no se puede hacer: se acaba en la calzada (1.8.4)
        cerca = 12 if not self.j.veh else 8
        # un cruce cuenta como alcanzado al llegar a él (a pie, a su esquina)
        while len(ruta) > 1 and math.hypot(ruta[0][0] - x, ruta[0][1] - y) < cerca:
            ruta.pop(0)
        vieja = [p for p in g["ruta"]] if g["sigue"] is None else []
        while len(vieja) > 1 and math.hypot(vieja[0][0] - x, vieja[0][1] - y) < cerca:
            vieja.pop(0)
        if len(vieja) > 1 and (abs(vieja[0][0] - x) < 12 or abs(vieja[0][1] - y) < 12) and                     vieja[-1] == ruta[-1] and self._largo(x, y, vieja) <= self._largo(x, y, ruta) + 15:
            ruta = vieja            # entre rutas igual de cortas, no se cambia de idea
        g["ruta"] = ruta

def _largo(x, y, ruta):
    d = math.hypot(ruta[0][0] - x, ruta[0][1] - y)
    return d + sum(math.hypot(ruta[k + 1][0] - ruta[k][0], ruta[k + 1][1] - ruta[k][1]) for k in range(len(ruta) - 1))

def _linea_libre(self, x0, y0, x1, y1):
    d = math.hypot(x1 - x0, y1 - y0)
    n = max(1, int(d / 2.0))
    return all(self.mundo.transitable(x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n) for k in range(1, n))

def _instruccion(self):
    g = self.gps
    if g.get("vehiculo_radar") and isinstance(g.get("sigue"), Vehiculo):
        g["nombre"] = _vehiculo_radar(g["sigue"])
    ruta = g["ruta"]
    x, y = self.pos()
    v = self.j.veh
    relativo = bool(v) or self.cfg["movimiento"] == "giro"
    d0 = math.hypot(g["dest"][0] - x, g["dest"][1] - y)
    if (v and d0 <= (g["radio"] or 16) and (g.get("final") or not g["auto"]) and g["sigue"] is None) or (not v and g.get("en_etapa") and d0 <= (g["radio"] or 5)):
        # al volante y ya en el sitio: nada de «queda al este», que con el coche no se puede acercar más; a pie en la parada, qué hay que hacer
        return ("fin", tr("Estás en {nombre}. {pista}").format(nombre=g['nombre'], pista=self.pista_de_llegada(self._lugar_del_gps()) or (tr('Pulsa Intro para continuar el viaje.') if g.get('final') else '')).strip())
    if v and self.volando(v) and self.vuelo_real():
        # en un helicóptero o una avioneta no se va por las calles (foro, 1.7.6: en tierra pedía giros que no se pueden
        # hacer): en tierra, despegar; en el aire, hacia dónde queda y a cuánto, en línea recta
        dx, dy = g["dest"]
        if getattr(v, "fase", "tierra") == "tierra":
            return ("tierra", tr('{nombre} queda a {metros}, {direccion}. En tierra no se rueda: despega con flecha arriba y vuela hacia allí.').format(
                nombre=(g['nombre']), metros=(M.metros(d0)), direccion=(self.direccion_txt(dx, dy))))
        return (("aire", int(d0 // 150), M.cardinal(M.rumbo_a(dx - x, dy - y))), tr('{nombre}, a {metros} en línea recta, {direccion}.').format(
            nombre=(g['nombre']), metros=(M.metros(d0)), direccion=(self.direccion_txt(dx, dy))))
    if not ruta:
        return ("fin", tr('{nombre}: estás en el destino.').format(nombre=(g['nombre'])))
    if len(ruta) == 1:
        p1 = ruta[0]
        return ("fin", tr('Destino, {situar}.').format(situar=(self.situar(p1[0], p1[1], g['nombre']))))
    # se saltan los cruces en los que solo hay que seguir recto
    k = 0
    ant = (x, y)
    d1 = 0.0
    while True:
        p1, p2 = ruta[k], ruta[k + 1]
        d1 += math.hypot(p1[0] - ant[0], p1[1] - ant[1])
        r1 = M.rumbo_a(p1[0] - ant[0], p1[1] - ant[1]) if math.hypot(p1[0] - ant[0], p1[1] - ant[1]) > 4 else M.rumbo_a(p2[0] - p1[0], p2[1] - p1[1])
        if k == 0:
            r_ini = r1
        r2 = M.rumbo_a(p2[0] - p1[0], p2[1] - p1[1])
        giro = M.norm180(r2 - r1)
        if abs(giro) >= 30 or k + 2 >= len(ruta):
            break
        ant = p1
        k += 1
    ruta = ruta[k:]
    r1 = r_ini
    ultimo = len(ruta) == 2 and math.hypot(p2[0] - p1[0], p2[1] - p1[1]) < 12
    via = self.mundo.nombre_tramo(p1, p2)
    clave = (int(p1[0]), int(p1[1]), len(ruta))
    total = d1 + sum(math.hypot(ruta[k + 1][0] - ruta[k][0], ruta[k + 1][1] - ruta[k][1]) for k in range(len(ruta) - 1))
    pre = ""
    if v and self.hace_falta_vuelta(v, g["ruta"]):          # la misma cuenta que usa el piloto (issue 62)
        # si conduce el piloto, la media vuelta la da él y lo dice: nada de pedirte que frenes y pulses U
        pre = "" if self.piloto_completo() else tr("Da media vuelta: frena y pulsa U. ")
    elif not relativo:
        pre = tr('Ve hacia el {cardinal}. ').format(cardinal=(M.cardinal(r1)))
    if ultimo:
        if relativo:
            lado = tr("a la derecha") if giro > 0 else tr("a la izquierda")
        else:
            lado = tr("al ") + M.cardinal(r2)
        return (clave, tr('{pre}En {metros}, tu destino, {nombre}, queda {lado}.').format(pre=(pre), metros=(M.metros(d1)), nombre=(g['nombre']), lado=(lado)))
    if abs(giro) < 30:
        return (clave, tr('{pre}Sigue recto {metros} hasta {nombre}.').format(pre=(pre), metros=(M.metros(total)), nombre=(g['nombre'])))
    elif relativo:
        accion = (tr("gira a la derecha") if giro > 0 else tr("gira a la izquierda")) + tr(' por {via}').format(via=(via))
    else:
        accion = tr('gira hacia el {cardinal} por {via}').format(cardinal=(M.cardinal(r2)), via=(via))
    g["corto"] = (clave, tr('En {metros}, {accion}.').format(metros=(M.metros(d1)), accion=(accion)))     # para recordarlo en el cruce, en cualquier idioma (1.8.3)
    return (clave, tr('{pre}En {metros}, {accion}. Faltan {metros2} hasta {nombre}.').format(pre=(pre), metros=(M.metros(d1)), accion=(accion), metros2=(M.metros(total)), nombre=(g['nombre'])))

def giro_gps(self):
    """Giro que pide el GPS en el próximo cruce: -1, 0 o 1 (para el piloto del GPS)."""
    g = self.gps
    if not g or len(g["ruta"]) < 2 or not self.j.veh:
        return 0
    x, y = self.pos()
    p1, p2 = g["ruta"][0], g["ruta"][1]
    if math.hypot(p1[0] - x, p1[1] - y) > 70:
        return 0
    if len(g["ruta"]) == 2 and math.hypot(p2[0] - p1[0], p2[1] - p1[1]) < 15:
        return 0            # lo siguiente ya es la puerta del destino, no un giro
    giro = M.norm180(M.rumbo_a(p2[0] - p1[0], p2[1] - p1[1]) - self.j.veh.rumbo)
    if abs(giro) < 45:
        return 0
    if abs(giro) > 135:
        return 2
    return 1 if giro > 0 else -1

def _gps(self, dt):
    from . import equipo_especial
    if equipo_especial.electronica(self):
        return
    g = self.gps
    if not g:
        return
    self.t_gps -= dt
    if self.t_gps <= 0:
        self.t_gps = 0.7
        self._recalcular_gps()
        g = self.gps
        if not g:
            return
        x, y = self.pos()
        d = math.hypot(g["dest"][0] - x, g["dest"][1] - y)
        radio = g["radio"] or (16 if self.j.veh else 5)
        # a pie no se da por llegado en mitad de la calzada: el aviso llega al pisar la acera, delante de la puerta
        llegado = d <= radio and (self.j.veh is not None or d < 1.5 or self.mundo.tipo == "mar" or self.mundo.superficie(x, y) != "calzada")
        g["en_etapa"] = bool(llegado and g.get("final"))      # en la parada de un viaje más largo: el aviso basta, la baliza se calla
        if g["en_etapa"]:
            if g.get("avisado") != bool(self.j.veh):          # se repite si llegas de otra manera: lo que hay que hacer cambia
                g["avisado"] = bool(self.j.veh)
                self.app.son("llegada")
                self.decir(tr('Has llegado a {nombre}. {v}').format(nombre=(g['nombre']), v=(self.pista_de_llegada(self._lugar_del_gps()) or tr('Pulsa Intro para continuar el viaje.'))), canal="gps")
                g["clave"] = "fin"
            return
        elif llegado and not g["auto"] and g["sigue"] is None and (d < 1.5 or not isinstance(g.get("cosa"), Objeto)):       # a un objeto se llega al estar encima, o al recogerlo
            self.app.son("llegada")
            self.app.vibrar(0.2, 0.6, 150)
            if not self._volver_del_desvio(tr('Has llegado a {nombre}.').format(nombre=(g['nombre']))):
                self.decir(tr('Has llegado a {nombre}. {pista_de_llegada}').format(nombre=(g['nombre']), pista_de_llegada=(self.pista_de_llegada(self._lugar_del_gps()))).strip(), canal="gps")
                self.gps = None
            return
        if self.cfg["gps_voz"]:
            clave, texto = self._instruccion()
            if clave != g["clave"]:
                g["clave"] = clave
                self.decir(texto, canal="gps")
                pre = tr("En ")                       # «En 40 metros...», en el idioma del juego
                if texto.startswith(pre) or " " + pre in texto:
                    try:
                        if int(texto.split(pre, 1)[1].split(" ")[0]) < (60 if self.j.veh else 14):
                            g["recordado"] = clave
                    except (ValueError, IndexError):
                        pass
            elif isinstance(clave, tuple) and not isinstance(clave[0], str) and g["recordado"] != clave and g["ruta"]:     # un cruce; en el aire no los hay
                p1 = (clave[0], clave[1])
                if math.hypot(p1[0] - x, p1[1] - y) < (40 if self.j.veh else 10):
                    g["recordado"] = clave
                    corto = g.get("corto")
                    self.decir(corto[1] if corto and corto[0] == clave else texto, canal="gps")
    # baliza sonora hacia el siguiente punto
    if not self.cfg["baliza"] or not g["ruta"] or g.get("en_etapa"):
        return
    self.t_baliza -= dt
    if self.t_baliza <= 0:
        x, y = self.pos()
        bx, by = g["ruta"][0]
        final = len(g["ruta"]) == 1
        if not final and not self.j.veh:
            # a pie la baliza suena en la esquina de la acera, no en mitad del cruce
            bx += 7.5 if x >= bx else -7.5
            by += 7.5 if y >= by else -7.5
        d = math.hypot(bx - x, by - y)
        if d > 0.3:
            f = min(d, 22) / d
            self.son("baliza_destino" if final else "baliza", xy=(x + (bx - x) * f, y + (by - y) * f),
                     ref=8, maxd=70, vol=0.8, cat="interfaz")
            self.baliza_afinar(x + (bx - x) * f, y + (by - y) * f)      # de frente, un segundo tono limpio (orientacion.py, 1.8.3)
        self.t_baliza = max(0.3, min(1.6, d / 45.0))

# ----------------------------------------------------------------- a pie
def tramo_calle(self):
    """En un cruce, mantén la esquina elegida hasta dejarlo atrás para no oscilar entre aceras."""
    j, ruta = self.j, self.gps["ruta"]
    bx, by = ruta[0]
    if len(ruta) > 1:
        lado = getattr(self, "paseo_esquina", None)
        if not lado or lado[0] != (bx, by):
            sx = (1 if j.x >= bx else -1) if abs(j.x - bx) > 1.0 else (1 if ruta[1][0] >= bx else -1)
            sy = (1 if j.y >= by else -1) if abs(j.y - by) > 1.0 else (1 if ruta[1][1] >= by else -1)
            lado = self.paseo_esquina = ((bx, by), sx, sy)
        bx += 7.5 * lado[1]
        by += 7.5 * lado[2]
    return bx, by


def alternar_paseo(self):
    """Caminar solo: el personaje sigue a pie la ruta del GPS sin que haya que llevarlo."""
    if getattr(self, "paseo_auto", False):
        self.parar_paseo(tr("Dejas de caminar solo."))
    elif not self.gps:
        self.app.son("error")
        self.decir(tr("Para caminar solo, marca antes un destino en el GPS con la tecla L."), True)
    else:
        self.paseo_auto = True
        self.t_paseo_atasco = 0.0
        self.app.son("menu_ok")
        self.decir((tr('Caminas solo hacia {nombre}. Pulsa Mayúsculas para correr. Cualquier flecha te detiene.') if self.cfg["correr_alternar"] else
                    tr('Caminas solo hacia {nombre}. Mantén Mayúsculas para correr. Cualquier flecha te detiene.')).format(nombre=(self.gps['nombre'])), True)

def parar_paseo(self, mensaje=None):
    if getattr(self, "paseo_auto", False):
        self.paseo_auto = False
        if mensaje:
            self.app.son("menu_atras")
            self.decir(mensaje, True)

def paseo_puede_esperar(self):
    """Caminando solo, ¿se puede parar aquí a esperar? Solo con la opción puesta (paseo_esperar), sin que te busque la
    policía, y nunca encima de la vía del tren, pegad[o|a] a ella ni en medio de la calzada: si ya estás ahí, se termina
    de cruzar (foro, 1.8.2: el paseo se paraba sobre las vías a esperar a un coche y lo arrollaba el tren)."""
    m, j = self.mundo, self.j
    if not self.cfg["paseo_esperar"] or j.estrellas or m.tipo == "mar":
        return False
    if self.paseo_junto_a_via(j.x, j.y) or m.superficie(j.x, j.y) == "calzada":
        return False
    return True

def paseo_junto_a_via(self, x, y, margen=PASEO_MARGEN_VIA):
    """¿Está el punto sobre la vía del tren o a menos de margen metros de ella (donde el tren te alcanza)?"""
    m = self.mundo
    eje = getattr(m, "tren_eje", None)
    if eje is None:
        return False
    from .mundo import B
    if m.en_via_tren(x, y):
        return True
    return abs((y if eje == "H" else x) - m.tren_n * B) <= 1.6 + margen

def paseo_espera_tren(self, nx, ny):
    """Caminando solo, ¿hay que esperar antes de acercarse a la vía del tren? Sí si el paso siguiente entra en ella (o
    se pega a ella) y el tren viene por ese lado, o está parado al lado. Con los atropellos realistas, un tren mata: el
    paseo no se le echa encima. Nunca se espera ya en la vía: desde ahí se sigue hasta salir."""
    tren = getattr(self, "tren", None)
    m = self.mundo
    if not tren or getattr(m, "tren_eje", None) is None or not self.paseo_junto_a_via(nx, ny) or not self.paseo_puede_esperar():
        return False
    pos = nx if m.tren_eje == "H" else ny
    if tren.get("parado"):
        return abs(pos - tren["s"]) < 60
    return -10 < (pos - tren["s"]) * tren["sentido"] < 200

def paseo_espera_trafico(self, nx, ny):
    """Caminando solo, ¿hay que esperar en el bordillo? Sí si el paso siguiente baja a la calzada y viene un vehículo
    por ella que llegaría en pocos segundos. Con los atropellos realistas un camión o un tractor matan: el paseo mira
    antes de cruzar, como haría cualquiera. Solo se espera en la acera, nunca en la calzada ni en la vía."""
    m = self.mundo
    if m.tipo == "mar" or m.superficie(nx, ny) != "calzada" or not self.paseo_puede_esperar():
        self.paseo_vistos = {}
        return False
    # Lo que de verdad viene llega en unos segundos y pasa. Se mira lo que el vehículo avanza de verdad, no solo la
    # velocidad que dice llevar: uno atascado contra algo, parado con el motor en marcha o pegado a ti no viene, y el
    # paseo no se queda en el bordillo para siempre esperándolo.
    vistos, ahora = getattr(self, "paseo_vistos", None) or {}, self.t
    self.paseo_vistos = nuevos = {}
    for v in self.vehiculos:
        if v is self.j.veh or abs(getattr(v, "vel", 0.0)) < 1.0:
            continue
        rx, ry = nx - v.x, ny - v.y
        alcance = max(60.0, abs(v.vel) * 5.0)                  # uno muy rápido (una moto deportiva) llega desde más lejos
        if rx * rx + ry * ry > alcance * alcance:
            continue
        x0, y0, t0, real = vistos.get(id(v)) or (v.x, v.y, ahora, abs(v.vel))
        if ahora - t0 >= 0.5:                                # cada medio segundo, cuánto ha avanzado de verdad
            x0, y0, t0, real = v.x, v.y, ahora, math.hypot(v.x - x0, v.y - y0) / (ahora - t0)
        nuevos[id(v)] = (x0, y0, t0, real)
        vel = min(abs(v.vel), real)
        if vel < 0.5:
            continue
        r = math.radians(v.rumbo)
        hx, hy = math.sin(r), math.cos(r)
        if v.vel < 0:
            hx, hy = -hx, -hy
        delante = rx * hx + ry * hy                          # cuánto le falta para llegar a la altura del paso
        lado = abs(rx * hy - ry * hx)                         # a qué distancia pasa del paso
        if -3 < delante and lado < 5 and delante / vel < 4.5:
            return True
    return False



def _opis_radar(p):
    """Jak radar nazywa osobę: przechodnia opisuje płcią, wiekiem i zawodem; resztę zostawia jak była."""
    if not _pl() or p.tipo != "civil" or p.hostil or getattr(p, "tag", None) or p.nombre not in ("Peatón", "Przechodzień"):
        return policia_personal.nombre(p, p.nombre)
    try:
        from .charla import ficha
        f = ficha(p)
    except Exception:                                     # noqa: BLE001 — radar nie może się wywrócić przez opis
        return p.nombre
    kobieta = f.get("genero") == "m"
    wiek = f.get("edad", 40)
    if wiek < 30:
        osoba = "młoda kobieta" if kobieta else "młody mężczyzna"
    elif wiek >= 60:
        osoba = "starsza pani" if kobieta else "starszy pan"
    else:
        osoba = "kobieta" if kobieta else "mężczyzna"
    zawod = str(f.get("oficio") or "").strip()
    tekst = osoba + (", " + zawod if zawod else "")
    return tekst[:1].upper() + tekst[1:]
