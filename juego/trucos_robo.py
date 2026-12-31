"""Atracos de los trucos: blancos reales, contenido finito y siempre antes del daño."""
import math
import random

from . import nucleo_estado as NE, nucleo_combate as NC

from .entidades import Objeto, Persona, Vehiculo
from .i18n import tr
from . import karma_vidas
from .trucos_ajustes import AJ
from . import mochila, espiritu_estado as espiritu, seleccion_robo
from . import defensa_propia, policia_personal
from . import trucos_contacto, pacifismo


def local(p):
    # Nunca se sustituye un atraco del servidor ni se toca el inventario de un amigo.
    return espiritu.local(p)


def activo(p, ident):
    return local(p) and not espiritu.observador(p) and p.truco(ident)


def agente_detencion(p):
    """El agente real que está esposándote; nunca otro blanco lejano de Q."""
    if not activo(p, "robar_objetivo") or p.transicion:
        return None
    x, y = p.pos()
    z = p.vuelo_alt()
    agentes = [q for q in p.personas if policia_personal.en_servicio(p, q) and q.activo and presente(p, q) and not NC.blanco_protegido(p, q)
               and portador(p, q) is None and math.hypot(q.x - x, q.y - y, z) < 3.1]
    return max(agentes, key=lambda q: (q.t_arresto, -q.dist(x, y))) if agentes else None


def robar_agente_detencion(p, q):
    """Revalida la elección del menú y vacía el bolsillo antes de volver a combatir."""
    if agente_detencion(p) is not q or q is None:
        return False
    _tomar(p, q, manual=True)
    return True


def portador(p, q):
    return next((v for v in p.vehiculos if not v.muerto and q in getattr(v, "pasajeros", ())), None)


def presente(p, q):
    if not isinstance(q, Persona) or q.muerto or q.tipo in ("perro", "perro_policia", "jugador"):
        return False
    if getattr(q, "inofensivo", False) or getattr(q, "deportivo", False):
        return False
    return (getattr(q, "mapa", p.mundo.id) == p.mundo.id
            and (q in p.personas or portador(p, q) is not None))


def practica(q):
    return bool(getattr(q, "inofensivo", False) or getattr(q, "deportivo", False))


def manual_presente(p, q):
    return isinstance(q, Persona) and seleccion_robo.registrada(p, q)


def atacante(p, q):
    """La intención real, independiente del ajuste legal de defensa propia."""
    if not presente(p, q):
        return False
    if (getattr(q, "_tr_conflictos_objetivo", None) is not None or getattr(q, "_tr_rebelde_activo", False)) and not getattr(q, "tr_atacante", False) and not getattr(q, "agresor", False):
        return False                                            # pelear con otro NPC no es haber atacado al jugador
    return bool(getattr(q, "tr_atacante", False) or getattr(q, "agresor", False)
                or (q.hostil and q.activo and q.estado == "ataca"))


def tomado(q):
    """Persiste en la persona aunque luego se apague el truco: no repone el botín."""
    return bool(getattr(q, "tr_robo_tomado", False))


def _entero(value):
    try:
        n = float(value)
        return max(0, int(n)) if math.isfinite(n) else 0
    except (ValueError, TypeError, OverflowError):
        return 0


def _bolsillo(p, q):
    """La cartera normal de un peatón se sortea una vez, no en cada golpe."""
    bolsillo = getattr(q, "tr_bolsillo", None)
    if isinstance(bolsillo, dict):
        return bolsillo
    pagado = bool(getattr(q, "_atraco_pagado", False)
                  or (getattr(q, "atracado", False) and not getattr(q, "_atraco_rechazado", False)))
    minimo = max(0, AJ.entero("robo_dinero_min"))
    maximo = max(minimo, AJ.entero("robo_dinero_max"))
    dinero = 0 if pagado else (_entero(q.dinero) if hasattr(q, "dinero") else 0 if practica(q) or q.tipo in ("perro", "perro_policia") else random.randint(minimo, maximo))
    objetos = []
    if not pagado and not practica(q) and q.tipo not in ("perro", "perro_policia") and random.random() * 100 < mochila.AJ("atraco_prob"):
        item = mochila.de("atraco")
        if item:
            objetos.append(item["id"])
    q.tr_bolsillo = {"dinero": dinero, "objetos": objetos}
    return q.tr_bolsillo


def _tomar(p, q, manual=False):
    """Se vacía y marca antes de cualquier callback que pueda volver a dañarlo."""
    if pacifismo.activo(p) or NE.estate(p, q) or NE.pareja_penal(p, q):
        return False
    if not local(p) or espiritu.observador(p):
        return False
    comida = False
    if getattr(p.sis, "comida_peligrosa", None) is not None:
        from . import comida_peligrosa
        comida = comida_peligrosa.robar_comida(p, comida_peligrosa.observar_comida(p, q))
    if tomado(q):
        return _resultado(p, q, 0, int(comida), manual)
    bolsillo = _bolsillo(p, q)
    dinero = _entero(bolsillo.get("dinero", 0))
    objetos = list(bolsillo.get("objetos", ())) if isinstance(bolsillo.get("objetos", ()), (list, tuple)) else []
    a = p.armas_d.get(q.arma or "")
    municion = _entero(bolsillo.get("municion", a.get("cargador", 0) if a else 0))
    q.tr_robo_tomado = q.atracado = True
    bolsillo["dinero"], bolsillo["objetos"], bolsillo["municion"] = 0, [], 0
    if hasattr(q, "dinero"):
        q.dinero = max(0, _entero(q.dinero) - dinero)
    if a and a["id"] not in ("punos", "pies"):
        q.arma = None
    x, y = (q.x, q.y)
    v = portador(p, q)
    if v is not None:
        x, y = v.x, v.y
    cuantos = int(comida)
    for item in objetos:
        ident = item.get("id") if isinstance(item, dict) else item
        if isinstance(ident, str) and ident in mochila.CATALOGO:
            if not p.moc_meter(ident, robado=True, callar=True):
                p.moc_soltar(x, y, ident, True)
            cuantos += 1
    if a and a["id"] not in ("punos", "pies"):
        o = Objeto("arma", a["nombre"], x, y)
        o.arma, o.valor = a["id"], municion
        p.recoger(o)
        cuantos += 1
    if dinero:
        p.hon_negro(dinero)
        p.dar_dinero(dinero)
    return _resultado(p, q, dinero, cuantos, manual)


def _resultado(p, q, dinero, cuantos, manual):
    if not dinero and not cuantos:
        return False
    if not practica(q):
        karma_vidas.registrar(p, acto="robo")
    if manual and not practica(q):
        if not getattr(q, "agresor", False):
            q.provocado = True
        p.asustar(q, 14, grito=1.0, callar=True)
        p.delito(2, "atraco", siempre=random.random() < 0.3)
    # El automático no cambia quién atacó primero ni interrumpe su ataque.
    p.son("truco_accion", cat="interfaz")
    p.decir(tr("Atracas a {nombre}: {dinero} euros y {objetos} objetos.").format(
        nombre=q.nombre, dinero=dinero, objetos=cuantos), True)
    return True


def al_atacar(p, q):
    """Se llama antes de decidir si el golpe o disparo acierta, rebota o no daña."""
    if NC.blanco_protegido(p, q):
        return False
    defensa_propia.recibir(p, q)
    if not activo(p, "robar_agresores") or not presente(p, q):
        return False
    q.tr_atacante = True
    return _tomar(p, q)


def antes_de_dano(p, q, dano):
    # Incluye contacto, Espíritu, fuego, atropellos y la baja causada por otro NPC.
    contacto = getattr(p, "_tr_contacto_explosion", None) is not None
    if dano > 0 and local(p) and presente(p, q) and (contacto or (activo(p, "robar_agresores") and atacante(p, q))):
        return _tomar(p, q)
    return False


def antes_de_contacto(p, q):
    """El contacto letal se encarga del bolsillo aunque no sea un agresor previo."""
    if activo(p, "eliminar_al_contacto") and presente(p, q):
        _tomar(p, q)


def antes_de_devolver(p, q):
    """El daño reflejado solo sale después de vaciar al propietario real del tiro."""
    if NC.blanco_protegido(p, q):
        return False
    defensa_propia.recibir(p, q)
    if not activo(p, "devolver_disparos"):
        return False
    if vehiculo_presente(p, q):
        vehiculo(p, q)
        return bool(getattr(q, "tr_vehiculo_registrado", False))
    if not presente(p, q):
        return False
    q.tr_atacante = True
    _tomar(p, q)
    return tomado(q)


def al_atacar_vehiculo(p, v):
    """Solo al iniciar una embestida o disparo real, incluso si después falla."""
    if NC.blanco_protegido(p, v):
        return False
    defensa_propia.recibir(p, v)
    if activo(p, "robar_agresores"):
        return vehiculo(p, v)
    return False


MARCAS_VEHICULO = ("tr_guantera_tomada", "tr_sacas_tomadas", "tr_vehiculo_registrado")


def guardar_vehiculo(v, d):
    from .vehiculos_delincuentes_policia import guardar_vehiculo as delitos
    delitos(v, d)
    from .riesgos_persistentes import guardar_vehiculo as riesgos
    riesgos(v, d)
    for clave in MARCAS_VEHICULO:
        if (v.get(clave) if isinstance(v, dict) else getattr(v, clave, False)) is True:
            d[clave] = True
    return d


def cargar_vehiculo(v, d):
    from .vehiculos_delincuentes_policia import cargar_vehiculo as delitos
    delitos(v, d)
    from .riesgos_persistentes import cargar_vehiculo as riesgos
    riesgos(v, d)
    for clave in MARCAS_VEHICULO:
        if d.get(clave) is True:
            setattr(v, clave, True)


def vehiculo_presente(p, v):
    return (isinstance(v, Vehiculo) and v is not p.j.veh and not v.muerto
            and not getattr(v, "vehiculo_inventario", None)
            and v in p.vehiculos and getattr(v, "mapa", p.mundo.id) == p.mundo.id
            and getattr(v, "id_red", None) is None)


def guantera(p, v):
    """El mismo sorteo de la guantera al forzar: una búsqueda por vehículo."""
    if getattr(v, "tr_guantera_tomada", False) or v.tag:
        return 0
    v.tr_guantera_tomada = True                       # antes de mochila/sonido o cualquier callback
    if random.random() * 100 >= mochila.AJ("guantera_prob"):
        return 0
    item = mochila.de("guantera")
    if item is None:
        return 0
    if not p.moc_meter(item["id"], robado=True, callar=True):
        p.moc_soltar(v.x, v.y, item["id"], True)
    return 1


def vehiculo(p, v, manual=False):
    """No vende ni valora el vehículo; usa su guantera, sacas y personas reales."""
    if pacifismo.activo(p):
        return False
    if not local(p) or espiritu.observador(p) or not vehiculo_presente(p, v) or NC.blanco_protegido(p, v):
        return False
    v.tr_vehiculo_registrado = True
    objetos = guantera(p, v)
    vista = p._vista_de(v)
    if vista is not None:
        v.a_la_vista = None                         # consumir el objeto real antes de entregar o soltar
        ident = vista[1]["id"]
        if not p.moc_meter(ident, robado=True, callar=True):
            p.moc_soltar(v.x, v.y, ident, True)
        objetos += 1
    dinero = 0
    if (v.modelo["id"] == "blindado" and not v.tag and not getattr(v, "tr_sacas_tomadas", False)
            and getattr(v, "fb_sacas", None) != 0):
        v.tr_sacas_tomadas = True
        v.fb_sacas = 0
        dinero = random.randint(3000, 6000)           # las mismas sacas que soltaría al explotar
        p.hon_negro(dinero)
        p.dar_dinero(dinero)
    ocupantes = 0
    for q in list(getattr(v, "pasajeros", ())):
        if (manual or not trucos_contacto.protegido(p, q)) and presente(p, q) and _tomar(p, q):
            ocupantes += 1
    hay = bool(objetos or dinero or ocupantes)
    if hay:
        karma_vidas.registrar(p, acto="robo")
    if manual:
        if hay:
            p.delito(2, "atraco", siempre=random.random() < .3)
            p.son("truco_accion", cat="interfaz")
        p.decir(tr("Registras {nombre}: {dinero} euros de sus sacas, {objetos} objetos y {ocupantes} ocupantes atracados.").format(
            nombre=v.nombre, dinero=dinero, objetos=objetos, ocupantes=ocupantes) if hay else
            tr("En ese vehículo no queda contenido que puedas robar."), True)
    return hay


def recogible(o):
    return (getattr(o, "tr_obstaculo", None) is None
            and (getattr(o, "_tr_arrojada", None) is not None
                 or o.tipo in ("mision", "golpes_oficios", "mascota", "casquillos",
                               "municion", "arma", "valor", "placa_policia", "dinero", "casete")))


def objetivo(p):
    """E usa la última elección expresa; nunca busca una víctima de repuesto."""
    if not activo(p, "robar_objetivo"):
        return False
    elegida, q = seleccion_robo.estado(p)
    if not elegida:
        return False
    if q is None:
        p.decir(tr("La selección ya no está disponible en este cuerpo y mapa. Elige de nuevo con Q, Tabulador o B."), True)
    elif vehiculo_presente(p, q):
        vehiculo(p, q, manual=True)
    elif manual_presente(p, q):
        if not _tomar(p, q, manual=True):
            p.decir(tr("En esa selección no queda nada que puedas recoger o robar."), True)
    elif isinstance(q, Objeto) and recogible(q):
        p.recoger(q)
    elif p.lugares.get(getattr(q, "id", None)) is q and p.local_atracable(q):
        p.atracar_local(q)
    else:
        p.decir(tr("En esa selección no queda nada que puedas recoger o robar."), True)
    return True
