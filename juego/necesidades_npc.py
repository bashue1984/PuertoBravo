"""Cuerpos y cuidados de personas reales, con el reloj local de la partida.

No inventa pasajeros, ingresos ni víctimas fuera del mundo cargado. Los actores
con trabajo, una misión o un combate conservan su papel; también se cansan,
pero no abandonan ese papel para ir a comer. Los clientes de red no simulan
por su cuenta las personas de otro jugador o del servidor.
"""
import copy
import math
import uuid

from . import impactos_urbanos as IU
from . import comercio_catalogo, comercio_fauna, bano, cafeina, nevera_familiar, servicios_calle as SC
from .partida_local import local
from . import estres_personas as EP, nucleo_estado as NE, nucleo_espiritu as NS
from .entidades import Persona
from . import apoyo_economico as AE
from . import plantas_comerciales as PL
from .i18n import tr
from .ajustes_necesidades import HAMBRE_POR_MINUTO, SUENO_POR_MINUTO, AJ
from . import realismo
from . import sucesion_laboral
from . import realismo_npc
from . import caidas_cotidianas as caidas
from . import justicia_npc, policia_personal
from . import trucos_robo
from . import reacciones_derrota
from . import sistemas, posesion_estado as PE, inventario_npc, nucleo_banda as NB
from . import plazas_pasaje

CAMPOS = ("hambre", "sed", "sueno", "suciedad")
CAMPOS_NPC = CAMPOS + ("ganas_bano",)
_EXTRAS = ("crisis_cotidiana", "caida_cotidiana", "cafeina", "desgaste_armas", "desaparecido", "equipo_especial", "cuerpo_recolectado", "lesion_npc", "tr_bolsillo", "tr_robo_tomado", "tr_atacante", "agresor", "provocado", "dinero",
           "atracado", "_atraco_pagado", "_atraco_rechazado", "ciclo_vida", "_vida_social_id", "plaga_criminal", "plaga_denunciada", "control_actor", "ficha", "policia_pacifico")
_BASE = ("tipo", "nombre", "arma", "salud", "hostil", "estado", "tag", "bloque", "u", "sentido",
         "vel", "activo", "avisado", "banda", "punteria", "provocado", "inofensivo", "tono")


def _num(v, defecto=0.0):
    try:
        n = float(v)
        return n if math.isfinite(n) else defecto
    except (ValueError, TypeError, OverflowError):
        return defecto


def activo(p):
    return local(p) and bool(p.cfg["vida_realista"])


def humano(q):
    return (isinstance(q, Persona) and q.tipo not in ("perro", "perro_policia", "jugador")
            and not getattr(q, "muerto", False) and not getattr(q, "desaparecido", False) and _num(q.salud) > 0
            and all(getattr(q, k, None) is None for k in ("po_id", "pe_id", "id_red")))


def salud_referencia(p, q):
    """Salud propia, no un máximo de 100 inventado para cada peatón.

    Se recuerda antes del daño y al observar a un cuerpo. La ficha nativa de
    misión prevalece sobre los 50 de Persona; el registro viaja con su guardado.
    """
    explicita = _num(getattr(q, "salud_max", None))
    if explicita > 0:
        return explicita
    entera = _num(getattr(q, "salud_entera", None))
    base = entera if entera > 0 else 50.0
    if not local(p) or not humano(q):
        return base
    from . import equipo_especial as E
    e = E.estado(q)
    guardada = _num(e.get("salud_sin_lesion"))
    if entera <= 0 and guardada > 0:
        base = guardada
    referencia = max(base, _num(q.salud), guardada)
    e["salud_sin_lesion"] = referencia
    return referencia


def actores(p):
    """Incluye las personas que existen dentro de un vehículo, una sola vez."""
    vistos = set()
    for q in list(p.personas) + [q for v in p.vehiculos if not v.muerto for q in getattr(v, "pasajeros", ())]:
        if id(q) not in vistos and humano(q):
            vistos.add(id(q))
            yield q


def _estado(p):
    if not isinstance(getattr(p, "_necesidades_npc", None), dict):
        p._necesidades_npc = {"v": 1, "siguiente": 0, "mapas": {}, "miembros": {}}
    p._necesidades_npc.setdefault("miembros", {})
    return p._necesidades_npc


def _preparar(p, q):
    enlazar(p, q)
    for k in CAMPOS_NPC:
        setattr(q, k, min(100.0, max(0.0, _num(getattr(q, k, 0)))))
    NE.necesidades(p, q)
    if not _num(getattr(q, "necesidades_id", None)) > 0:
        e = _estado(p)
        e["siguiente"] += 1
        q.necesidades_id = str(e["siguiente"])
    else:
        e = _estado(p)
        e["siguiente"] = max(e["siguiente"], int(_num(q.necesidades_id)))
    if not isinstance(getattr(q, "necesidades_npc", None), dict):
        q.necesidades_npc = {}


def enlazar(p, q):
    """La banda tiene ID propio: jamás ocupa el hueco de un guardaespaldas."""
    NE.calmar(p, q)
    e = getattr(p, "_necesidades_npc", None)
    if not local(p) or not isinstance(e, dict) or not humano(q) or not getattr(q, "de_banda", False):
        return
    bid = getattr(q, "bid", None)
    if bid is None or getattr(q, "_necesidades_banda_cargada", None) == bid:
        return
    r = e.get("miembros", {}).get(str(bid))
    ficha = p.banda_ficha(bid)
    if NE.banda(p, ficha) is not None:
        # La creación autorizada la hace nucleo_banda; un bid no cambia un cuerpo.
        if NE.ficha(p, q) is NE.banda(p, ficha):
            q._necesidades_banda_cargada = bid
        return
    if isinstance(r, dict) and NE.estate(p, r.get("cuerpo", {}).get("ciclo_vida")):
        return
    if not isinstance(r, dict) or _num(r.get("salud")) <= 0 or p.banda_ficha(bid) is None:
        return
    cargar_persona(q, r.get("cuerpo"))
    q.salud = max(0, _num(r.get("salud"), q.salud))
    q.arma = r.get("arma")
    q._necesidades_banda_cargada = bid


def factor_paso(p, q):
    if not activo(p) or not humano(q):
        return 1.0
    return ((.88 if _num(getattr(q, "hambre", 0)) >= 82 else 1)
            * (.88 if _num(getattr(q, "sed", 0)) >= 85 else 1)
            * (.85 if _num(getattr(q, "sueno", 0)) >= 85 else 1) * caidas.factor_paso(p, q))


def factor_punteria(p, q):
    if not activo(p) or not humano(q):
        return 1.0
    base = .88 if _num(getattr(q, "sueno", 0)) >= 85 else 1.0
    return max(0., base + cafeina.temblor(p, q)) if getattr(q, "cafeina", None) else base


def paso_total(p, q):
    if NE.ilimitado(p, q) or NE.retorno(p, q):
        return 1.0
    return factor_paso(p, q) * realismo_npc.factor_paso(p, q) * p.sis.apoyos_movilidad.factor(q)


def punteria_total(p, q):
    if NE.ilimitado(p, q) or NE.retorno(p, q):
        return 1.0
    return factor_punteria(p, q) * realismo_npc.factor_punteria(p, q)


def dentro(p, q):
    m = p.mapas.get(getattr(q, "necesidades_mapa", None))
    return m.lugares.get(getattr(q, "necesidades_lugar", None)) if m else None


def oculto(p, q):
    """La puerta no es el cuerpo: solo la escena interior expone a su ocupante."""
    return (getattr(q, "_visita_local", "") == "dentro" or dentro(p, q) is not None) and not hasattr(q, "_interior_pos_original")


def descripcion(p, q):
    """Solo al inspeccionar/fijar: sin avisos de hambre repetidos cada fotograma."""
    if not humano(q) or oculto(p, q):
        return ""
    estres = " ".join(x for x in (EP.descripcion(p, q), p.sis.apoyos_movilidad.descripcion(q)) if x)
    if not activo(p):
        return " " + estres if estres else ""
    estres = " ".join(filter(None, (estres, caidas.descripcion(p, q))))
    numeros = {k: int(min(100, max(0, _num(getattr(q, k, 0))))) for k in CAMPOS_NPC}
    texto = tr("Hambre {hambre} de 100; sed {sed} de 100; sueño {sueno} de 100; suciedad {suciedad} de 100.").format(**numeros)
    if bano.modo(p) != "no":
        texto += " " + tr("Ganas de ir al baño, {n} de 100.").format(n=numeros["ganas_bano"])
    if numeros["suciedad"] >= AJ("apesta_umbral"):
        texto += " " + tr("Se nota la mugre y el mal olor: necesita una ducha.")
    elif numeros["suciedad"] >= AJ("sucio_umbral"):
        texto += " " + tr("Necesita lavarse.")
    return " " + texto + (" " + estres if estres else "")


def posicion_guardada(p, q):
    """Una escena interior temporal nunca sustituye la puerta del mundo guardado."""
    xy = getattr(q, "_interior_pos_original", None)
    if isinstance(xy, (tuple, list)) and len(xy) == 2:
        return tuple(_num(n) for n in xy)
    return q.x, q.y


def _ocupado(p, q):
    return any(q in getattr(v, "pasajeros", ()) for v in p.vehiculos)


def _libre(p, q):
    if PE.dirigido(p, q):
        return False
    if justicia_npc.sometido(p, q):
        return False
    if getattr(q, "_cuidados_compartidos", False):
        return False
    jefe = False
    if q.tag == "sucesion_laboral":
        jefe = sucesion_laboral.jefe_propio(p, q)
    elif q.tag == "produccion_sustancias":
        taller = getattr(p.sis, "produccion_sustancias", None)
        jefe = taller is not None and taller.es_trabajador(q)
    if _ocupado(p, q) or q.tipo == "aliado" or q.tag is not None and not jefe:
        return False
    if (q.estado in ("huye", "sigue") or getattr(q, "acecha", False) or getattr(q, "deportivo", False)
            or getattr(q, "puesto", None) is not None or getattr(q, "t_gas", 0) > 0
            or getattr(q, "_tr_conflictos_objetivo", None) is not None):
        return False
    # Una banda aún patrullando puede comer; una que ya combate no se distrae.
    if q.hostil and (q.tipo != "banda" or q.avisado or (not oculto(p, q) and q.dist(*p.pos()) < 35)):
        return False
    if p.j.estrellas and policia_personal.en_servicio(p, q):
        return False
    return True


def disponible_para_servicio(p, q):
    """Otro servicio no toma el control de una misión, combate o cuidado en curso."""
    rutinas = getattr(getattr(p, "sis", None), "rutinas_vehiculos", None)
    return (humano(q) and not getattr(q, "_visita_local", None)
            and _libre(p, q) and not getattr(q, "necesidades_npc", {}).get("fase")
            and not (rutinas is not None and rutinas.reserva_trayecto(q)))


def interrumpir(p, q):
    """El combate interrumpe el cuidado, sin devolver el dinero ya pagado."""
    q.necesidades_npc = {}
    if not hasattr(q, "_interior_pos_original"):
        q.necesidades_lugar = None
        q.necesidades_mapa = None


def conservar(p, q):
    if not humano(q):
        return False
    r = NE.ficha(p, q)
    nucleo = bool(r and r.get("necesidades_id") == getattr(q, "necesidades_id", None)
                  and r.get("necesidades_id") and isinstance(r.get("vida"), dict)
                  and getattr(q, "ciclo_vida", None) is r["vida"]
                  and not r["vida"].get("muerto") and not r["vida"].get("desaparecido"))
    rutinas = getattr(getattr(p, "sis", None), "rutinas_vehiculos", None)
    return bool(getattr(q, "_visita_local", None)) or nucleo or rutinas is not None and rutinas.conserva(q) or justicia_npc.sometido(p, q) or (
        activo(p) and bool(getattr(q, "necesidades_npc", {}).get("fase")))


def _abierto(p, l):
    from . import encuentros
    if not p.lugar_abierto(l) or IU.cierre(p, l, cliente=True):
        return False
    h = encuentros.horario_local(p, l) if encuentros.modo(p) == "todo" else None
    if h is None:
        return True
    abre, cierra, dias = h
    ds = encuentros.dia_semana(p)
    if (cierra < abre or cierra > 24) and p.reloj < (cierra % 24) * 60:
        return (ds - 1) % 7 not in dias
    return ds not in dias and encuentros._en_franja(p.reloj, abre, cierra)


def _abierto_para(p, l, necesidad):
    if necesidad == "ganas_bano":
        return SC.cabina(l) or (SC.publico(l) and _abierto(p, l))
    return _abierto(p, l)


def _ofertas(p, l, necesidad):
    """El mismo género y precio nativos. Nunca se llama a pagar/tomar del jugador."""
    comercio = getattr(p.sis, "comercio_local", None)
    if necesidad in ("hambre", "sed") and comercio is not None and comercio.servicios(l):
        yield from comercio.ofertas_npc(l, necesidad)
        return
    from .menus_juego import carta_de
    if necesidad in ("hambre", "sed"):
        if necesidad == "sed" and l.get("fuente"):
            yield {"accion": "fuente", "precio": 0, "sed": AJ("fuente_sed"), "minutos": 1}
        if necesidad == "hambre" and l.tipo == "ong":
            yield {"accion": "comer", "precio": 0, "hambre": 45, "sed": 18,
                   "socorro": True, "minutos": 20}
        carta = carta_de(p, l)
        if carta is None and l.tipo in ("comida", "pizzeria"):
            carta = [dict(c, hambre=45, sed=18) for c in p.datos.get("comidas", ())]
        for indice, c in enumerate(carta or ()):
            if _num(c.get(necesidad)) > 0:
                yield {"accion": "comer", "precio": max(0, int(_num(c.get("precio")) * p.mercado("comida", l.id))),
                       "hambre": max(0, _num(c.get("hambre"))), "sed": max(0, _num(c.get("sed"))),
                       "nombre": c["nombre"], "cafeina": cafeina.unidades(c), "carta_indice": indice, "minutos": 4 if c.get("tipo") == "bebida" else 12}
        if p.tipo_tienda(l):
            for _, productos in p.surtido(l):
                for c in productos:
                    if _num(c.get(necesidad)) > 0 and not p.agotado(l, c):
                        yield {"accion": "comer", "precio": p.precio_producto(l, c), "producto": c["id"],
                               "nombre": c["nombre"], "cafeina": cafeina.unidades(c), "hambre": max(0, _num(c.get("hambre"))),
                               "sed": max(0, _num(c.get("sed"))), "minutos": 4 if c.get("bebida") else 8}
    elif necesidad == "ganas_bano":
        if bano.modo(p) != "no" and SC.publico(l):
            coste = 0 if SC.cabina(l) else p.sis.bano.precio(l, jugador=False)
            yield {"accion": "bano", "precio": coste, "minutos": bano.AJ("minutos")}
    elif necesidad == "suciedad":
        if l.tipo == "gimnasio":
            yield {"accion": "ducha", "precio": max(0, AJ.entero("ducha_gimnasio_precio")), "limpia": 100, "minutos": 10}
        # Los lavabos públicos permiten refrescarse, no equivalen a una ducha.
        elif any(s[2] == "aseo" for s in sistemas.SALAS.get(l.tipo, ())):
            yield {"accion": "lavarse", "precio": 0, "limpia": 30, "suelo_aseo": AJ("aseo_minimo"), "minutos": 3}
    elif necesidad == "sueno" and l.tipo in ("hospital", "estacion", "tren", "tranvia"):
        if any(s[2] == "sentarse" for s in sistemas.SALAS.get(l.tipo, ())):
            yield {"accion": "descansar", "precio": 0, "minutos": 120}
    if necesidad in ("sueno", "suciedad") and l.tipo == "hotel":
        yield {"accion": "dormir", "precio": max(0, int(_num(l.get("precio_noche", p.precio("hotel_noche", 70))))),
               "minutos": 8 * 60, "limpia": 100, "sed": 100}


class _BusquedaSalto(dict):
    """Fallos por persona y ofertas comunes durante un único avance del reloj.

    Cada persona comprueba su dinero y su derecho a ayuda, escoge su propia
    ruta y vuelve a consultar al llegar. Nunca se comparte la oferta elegida.
    """
    def __init__(self):
        super().__init__()
        self.firma = self.datos = None
        self.por_necesidad = {}

    def preparar(self, p):
        datos = p.sis.comercio_local.datos
        firma = (id(p.mundo), id(p.mundo.lugares), id(p.j), p.dia, p.reloj)
        if self.firma != firma or self.datos is not datos:
            self.clear()
            self.por_necesidad.clear()
            self.firma, self.datos = firma, datos

    def llegada(self, p, lugar, venta):
        if self.datos is p.sis.comercio_local.datos:
            return
        if not venta:
            self.preparar(p)
            return
        # Una venta nativa cambia las existencias de un solo mostrador. La
        # misma mercancía puede satisfacer tanto la sed como el hambre.
        self.clear()
        self.datos = p.sis.comercio_local.datos
        for locales in self.por_necesidad.values():
            locales.pop(lugar, None)


def _propuestas(p, necesidad, destino, busqueda):
    compartidas = (busqueda.por_necesidad.setdefault(necesidad, {})
                   if isinstance(busqueda, _BusquedaSalto) and destino is None else None)
    for l in p.mundo.lugares.values():
        if destino is not None and l.id != destino:
            continue
        if compartidas is None:
            if _abierto_para(p, l, necesidad):
                yield l, _ofertas(p, l, necesidad)
            continue
        if l.id not in compartidas:
            compartidas[l.id] = tuple(_ofertas(p, l, necesidad)) if _abierto_para(p, l, necesidad) else ()
        if compartidas[l.id]:
            yield l, compartidas[l.id]


def _planear(p, q, destino=None, *, sin_ofertas=None):
    centro = sucesion_laboral.centro_de(p, q) if q.tag == "sucesion_laboral" else None
    if centro is not None and hasattr(q, "_interior_pos_original"):
        return False                 # no abandonar una proyección interior todavía activa
    necesidad = max(CAMPOS, key=lambda k: getattr(q, k))
    ganas = getattr(q, "ganas_bano", 0)
    if ganas >= SC.umbral_busqueda(p) and ganas >= getattr(q, necesidad) and SC.activo_npc(p, q):
        necesidad = "ganas_bano"
    elif necesidad == "suciedad" and (getattr(q, "ciclo_vida", None) or {}).get("aseo_cuidadoso"):
        if q.suciedad < 45:
            return False
    elif getattr(q, necesidad) < (70 if necesidad == "suciedad" else 60):
        return False
    bolsillo = trucos_robo._bolsillo(p, q)
    dinero = max(0, int(_num(bolsillo.get("dinero"))))
    presupuesto = dinero + AE.respaldo(p, q)
    firma = None
    if sin_ofertas is not None and destino is None:
        # Un cambio del reloj o de las existencias invalida también los fallos.
        if isinstance(sin_ofertas, _BusquedaSalto):
            sin_ofertas.preparar(p)
        comercio = getattr(p.sis, "comercio_local", None)
        firma = (id(p.mundo), p.mundo.id, p.dia, p.reloj, necesidad, dinero, presupuesto,
                 getattr(q, "necesidades_ayuda_dia", None), id(getattr(comercio, "datos", None)))
        if sin_ofertas.get(id(q)) == firma:
            q.necesidades_npc = {"espera": 15.0}
            return False
        sin_ofertas.pop(id(q), None)
    mejor = None
    with comercio_catalogo.consulta(p):
        for l, ofertas in _propuestas(p, necesidad, destino, sin_ofertas):
            distancia = None
            for oferta in ofertas:
                if oferta.get("socorro") and (dinero > 0 or getattr(q, "necesidades_ayuda_dia", None) == p.dia):
                    continue
                if oferta["precio"] <= presupuesto:
                    # Duchas completas preferidas a repetir indefinidamente un lavabo.
                    parcial = 150 if necesidad == "suciedad" and oferta.get("limpia", 0) < 100 else 0
                    # En una salida programada en coche, comprar una ración suficiente
                    # en el destino en vez de volver a casa con hambre por ahorrar un euro.
                    if destino is not None and necesidad in ("hambre", "sed"):
                        parcial = max(0., getattr(q, necesidad) - _num(oferta.get(necesidad)) - 45.)
                    if distancia is None:
                        distancia = q.dist(l.x, l.y)
                    # Primero lo que puede permitirse sin ayuda, incluido el socorro gratuito.
                    clave = (oferta["precio"] > dinero, distancia + parcial, oferta["precio"], l.id)
                    if mejor is None or clave < mejor[0]:
                        mejor = clave, l, oferta
    if mejor is None:
        if firma is not None:
            sin_ofertas[id(q)] = firma
        q.necesidades_npc = {"espera": 15.0}
        return False
    _, l, oferta = mejor
    if isinstance(sin_ofertas, _BusquedaSalto):
        oferta = copy.deepcopy(oferta)
    # La ruta de calles pasa por su eje incluso si el peatón ya está en la
    # misma puerta. Ahí no debe alejarse antes de pagar y empezar el cuidado.
    ruta = [] if q.dist(l.x, l.y) <= 1.0 else p.mundo.ruta(q.x, q.y, l.x, l.y)
    if not ruta:
        ruta = [(l.x, l.y)]
    q.necesidades_npc = {"fase": "camino", "mapa": p.mundo.id, "lugar": l.id,
                         "ruta": [list(x) for x in ruta], "oferta": oferta, "necesidad": necesidad,
                         "retorno": {"xy": [q.x, q.y], "bloque": q.bloque, "u": q.u, "estado": q.estado},
                         "sin_mover": 0.0}
    if oferta.get("comercio"):
        q.necesidades_npc["solicitud_comercio"] = uuid.uuid4().hex
    if centro is not None and (dentro(p, q) is centro or dentro(p, q) is None):
        q.necesidades_npc["retorno"]["centro_laboral"] = centro.id
        q.necesidades_lugar = q.necesidades_mapa = None
    return True


def _entrar(p, q):
    a = q.necesidades_npc
    if a.get("fase") != "camino" and (a.get("recibo_comercio") or a.get("planta") or a.get("oferta", {}).get("especialidad")):
        return False
    l = p.mundo.lugares.get(a.get("lugar"))
    if not l or not _abierto_para(p, l, a.get("necesidad")) or q.dist(l.x, l.y) > 2.5:
        interrumpir(p, q)
        return False
    oferta = a["oferta"]
    # El precio, el horario y la disponibilidad pueden cambiar mientras anda.
    # La tienda nativa no tiene un contador finito de existencias: agotado() es
    # su disponibilidad diaria. No se inventa ni se vacía un almacén del jugador.
    clave = lambda x: (x.get("accion"), x.get("producto"), x.get("carta_indice"), bool(x.get("socorro")), x.get("comercio"))
    fresca = next((o for o in _ofertas(p, l, a.get("necesidad")) if clave(o) == clave(oferta)), None)
    if fresca is None:
        interrumpir(p, q)
        return False
    oferta = a["oferta"] = fresca
    planta = PL.elegir_npc(p, l, q) if oferta["precio"] > 0 and oferta["accion"] == "comer" else 0
    if not planta and oferta["accion"] != "bano" and p.sis.interiores_fisicos.caja.admitir(q, l):
        return True
    bolsillo = trucos_robo._bolsillo(p, q)
    precio = oferta["precio"]
    if oferta.get("comercio") and not planta:
        recibo = p.sis.comercio_local.comprar_npc(q, l, oferta)
        if not recibo["ok"]:
            interrumpir(p, q)
            return False
        a["recibo_comercio"] = recibo["recibo"]
    elif not AE.cobrar_npc(p, q, bolsillo, precio):
        interrumpir(p, q)
        return False
    lugar = l.nombre
    if planta:
        a["planta"] = planta
        lugar = PL.venta(p, l, planta, precio)
    else:
        comercio_fauna.guarnicion(p, l, oferta)
    a.update(fase="cuidado", restante=oferta["minutos"], pagado=precio)
    if oferta.get("socorro"):
        q.necesidades_ayuda_dia = p.dia
    a.pop("ruta", None)
    q.necesidades_lugar, q.necesidades_mapa = l.id, p.mundo.id
    q.necesidades_compras = int(getattr(q, "necesidades_compras", 0)) + (1 if precio else 0)
    if precio and q.dist(*p.pos()) <= 35:
        p.decir(tr("{nombre} paga {precio} euros en {lugar}.").format(nombre=q.nombre, precio=precio, lugar=lugar))
    return True


def consumir_racion(p, q, comida):
    """Consume la custodia exacta una sola vez, después del intervalo de comida."""
    estado = getattr(q, "equipo_especial", {}).get("comida_peligrosa", {})
    lote = comida.get("porcion") if isinstance(comida, dict) else None
    if (not local(p) or not humano(q) or not any(a is q for a in actores(p))
            or estado.get("comida") is not comida or not p.sis.comida_peligrosa.receptor_valido(q, estado)
            or _num(comida.get("queda")) > 0
            or not isinstance(lote, dict) or lote.get("n") != 1):
        return False
    info = p.lote_info(lote)
    if not info:
        return False
    estado.pop("comida")
    fuente = comida["fuente"]
    _preparar(p, q)
    alivio = EP.preparar_alivio(p, q)
    q.hambre = max(0., q.hambre - _num(info.get("hambre")))
    sed_antes = q.sed
    q.sed = max(0., q.sed - _num(info.get("sed")))
    SC.beber_npc(p, q, sed_antes - q.sed)
    if info.get("cafeina"):
        cafeina.tomar(p, info, q)
    p.mez.sonar("beber" if info.get("bebida") else "comer", xy=(q.x, q.y), vol=.4, ref=3, maxd=25)
    EP.aliviar_actividad(p, alivio)
    lote["n"] = 0
    p.sis.comida_peligrosa.consumida(q, lote, fuente)
    p.decir(tr("{nombre} ha consumido la ración.").format(nombre=q.nombre))
    return True


def _terminar(p, q):
    a = q.necesidades_npc
    oferta = a.get("oferta", {})
    alivio = EP.preparar_alivio(p, q) if a.get("fase") == "cuidado" else None
    q.hambre = max(0, q.hambre - _num(oferta.get("hambre")))
    sed_antes = q.sed
    q.sed = max(0, q.sed - _num(oferta.get("sed")))
    SC.beber_npc(p, q, sed_antes - q.sed)
    if oferta.get("cafeina"):
        cafeina.tomar(p, oferta, q)
    if oferta.get("limpia"):
        q.suciedad = max(min(q.suciedad, _num(oferta.get("suelo_aseo"))), q.suciedad - _num(oferta.get("limpia")))
    accion = oferta.get("accion")
    if accion == "bano":
        q.ganas_bano = 0.0
        p.mez.sonar("cisterna", xy=(q.x, q.y), vol=.3, ref=3, maxd=25)
    elif accion in ("comer", "fuente", "ducha", "lavarse"):
        sonido = "comer" if accion == "comer" and oferta.get("hambre", 0) else "beber" if accion in ("comer", "fuente") else "salpicadura"
        p.mez.sonar(sonido, xy=(q.x, q.y), vol=.35, ref=3, maxd=25)
    if oferta.get("accion") in ("comer", "fuente") and (_num(oferta.get("hambre")) > 0 or _num(oferta.get("sed")) > 0):
        EP.aliviar_actividad(p, alivio)
    retorno = a.get("retorno")
    interrumpir(p, q)
    if retorno and hasattr(q, "_interior_pos_original"):
        q.necesidades_npc = {"fase": "salir", "mapa": q.necesidades_mapa, "retorno": retorno}
    elif retorno:
        x, y = retorno["xy"]
        q.necesidades_npc = {"fase": "volver", "mapa": p.mundo.id, "retorno": retorno,
                             "ruta": [list(xy) for xy in p.mundo.ruta(q.x, q.y, x, y)] or [[x, y]]}
    else:
        q.necesidades_npc = {"espera": 2.0}


def _cuerpo(p, q, minutos):
    from . import justicia_npc_custodia
    if justicia_npc_custodia.atendido(p, q):
        # Justicia liquida solo el tramo servido y devuelve aquí el tiempo
        # posterior a la salida. No se cobra hambre antes de dar la comida.
        return
    a = q.necesidades_npc
    if (a.get("fase") == "salir" and not hasattr(q, "_interior_pos_original")
            and p.mundo.id == getattr(q, "necesidades_mapa", None)):
        r = a["retorno"]
        interrumpir(p, q)
        x, y = r["xy"]
        q.necesidades_npc = a = {"fase": "volver", "mapa": p.mundo.id, "retorno": r,
                                 "ruta": [list(xy) for xy in p.mundo.ruta(q.x, q.y, x, y)] or [[x, y]]}
    accion = a.get("oferta", {}).get("accion") if a.get("fase") == "cuidado" and _libre(p, q) else None
    dormido = accion in ("dormir", "descansar")
    NE.necesidades(p, q)
    libre_necesidades = NE.compartido(p, q, "sin_necesidades")
    ritmo = minutos * p.ritmo_cuerpo()
    q.hambre = 0.0 if libre_necesidades else min(100.0, q.hambre + ritmo * HAMBRE_POR_MINUTO * (.5 if dormido else 1))
    q.sed = 0.0 if libre_necesidades else min(100.0, q.sed + ritmo * 100 / (realismo.aj("sed_horas") * 60) * (.4 if dormido else 1) * p.cl_sed())
    q.suciedad = 0.0 if NE.compartido(p, q, "sin_suciedad") else min(100.0, q.suciedad + ritmo * 100 / (realismo.aj("higiene_horas") * 60))
    con_cafe = getattr(q, "cafeina", None)
    if dormido:
        descanso = cafeina.factor_descanso(p, q) if con_cafe else 1.
        q.sueno = max(0., q.sueno - minutos * 100 * descanso / ((14 if accion == "descansar" else 7) * 60))
    else:
        sueno = cafeina.factor_sueno(p, q) if con_cafe else 1.
        q.sueno = min(100., q.sueno + ritmo * SUENO_POR_MINUTO * sueno)
    if con_cafe:
        cafeina.pasar(p, minutos, q)
    if ritmo > 0 and not accion and (q.hambre >= 45 or q.sed >= 45) and q.necesidades_lugar:
        nevera_familiar.residente(p, q)
    SC.avanzar_npc(p, q, ritmo, dormido, accion)
    caidas.avanzar(p, q, minutos)
    if a.get("fase") == "camino" and a.get("necesidad") == "ganas_bano" and (not q.ganas_bano or not SC.activo_npc(p, q)):
        interrumpir(p, q)
    if libre_necesidades:
        q.sueno = 0.0
    dano = minutos * ((.05 if q.hambre >= 100 or q.sueno >= 100 else 0) + (.08 if q.sed >= 100 else 0))
    dano = NE.limitar_dano(p, q, dano)
    if q.salud > 10:
        if dano > 0:
            salud_referencia(p, q)
        q.salud = max(10.0, q.salud - dano)     # igual suelo fisiológico que el jugador; jamás cura una lesión
    if a.get("espera"):
        a["espera"] = max(0, _num(a["espera"]) - minutos)
    if a.get("fase") == "cuidado" and _libre(p, q):
        a["restante"] = max(0, _num(a.get("restante")) - minutos)
        if a["restante"] <= 0:
            _terminar(p, q)


def avanzar(p, minutos, catchup=False):
    if not activo(p) or _num(minutos) <= 0:
        return
    gente = list(actores(p))
    for q in gente:
        _preparar(p, q)
    # Las horas saltadas se procesan en bloques, nunca con miles de fotogramas.
    # Hasta un día de cuidados; el resto del tiempo siempre cuenta para el cuerpo.
    restante, vueltas = _num(minutos), 0
    # Se desecha antes de avanzar el reloj. No se guarda en el mapa ni en el cuerpo.
    sin_ofertas = _BusquedaSalto() if catchup and restante > 15 else None
    while restante > 0:
        tramo = min(restante, 15.0) if catchup and vueltas < 96 else restante
        for q in gente:
            if not humano(q):
                continue
            # Durante una actividad compartida conserva el destino y la ruta.
            # El hambre, la sed y el resto de su cuerpo sí avanzan.
            if catchup and vueltas < 96 and not getattr(q, "_cuidados_compartidos", False):
                persona(p, q, tramo * 2, salto=True, sin_ofertas=sin_ofertas)
            _cuerpo(p, q, tramo)
        restante -= tramo
        vueltas += 1
    from . import ayuda_bano
    ayuda_bano.pasar(p, gente, _num(minutos))


def avanzar_fisiologia(p, minutos, personas):
    """La gente exterior conserva cuerpo y reloj durante una escena interior.

    No camina, no busca destino ni crea personas: el llamador pasa únicamente
    los actores originales que no han recibido ya el paso de la escena.
    """
    if not activo(p) or _num(minutos) <= 0:
        return
    vistos = set()
    for q in personas:
        if id(q) in vistos or not humano(q):
            continue
        vistos.add(id(q))
        _preparar(p, q)
        _cuerpo(p, q, _num(minutos))


def persona(p, q, dt, salto=False, *, sin_ofertas=None):
    if getattr(q, "paseo_agua", False) and not salto:
        from . import paseos_agua
        if paseos_agua.nadar(p, q, dt):
            return True
    # La visita ya tiene una ruta propia, salvo que el combate tome el control.
    if getattr(q, "_visita_local", None):
        if not q.hostil and q.estado == "huye" and hasattr(q, "_interior_pos_original"):
            return True  # Dentro se huye hacia la puerta, no contra la pared opuesta.
        return not q.hostil and q.estado not in ("huye", "ataca", "sigue") and _libre(p, q)
    if not activo(p) or not humano(q) or dt <= 0:
        return False
    _preparar(p, q)
    rutinas = getattr(getattr(p, "sis", None), "rutinas_vehiculos", None)
    if rutinas is not None and rutinas.maneja(q):
        return True
    if not _libre(p, q):
        if q.necesidades_npc.get("fase"):
            interrumpir(p, q)
        return False
    a = q.necesidades_npc
    if p.sis.interiores_fisicos.caja.esperando(q):
        return True
    if a.get("fase") in ("cuidado", "salir"):
        return True
    if _num(a.get("espera")) > 0:
        return False
    if not a.get("fase") and not _planear(p, q, sin_ofertas=sin_ofertas):
        return False
    a = q.necesidades_npc
    if a.get("mapa") != p.mundo.id:
        interrumpir(p, q)
        return False
    ruta = a.get("ruta", [])
    # Cada movimiento usa la colisión normal. Los saltos temporales se dividen
    # en tramos cortos para no atravesar edificios ni ignorar obstáculos.
    velocidad = p.sis.servicios_mayores.velocidad_npc(q)
    segundos = min(float(dt), 30.0 if salto else float(dt))
    # En un salto solo cambia la posición entre estos pasos. Volvemos a
    # calcular la movilidad después de atender el cuerpo en cada tramo.
    factor = None
    while ruta and segundos > 0:
        tx, ty = ruta[0]
        d = q.dist(tx, ty)
        if d <= 1.0:
            ruta.pop(0)
            continue
        if factor is None or not salto:
            factor = paso_total(p, q)
        paso = min(segundos, .25, d / max(.1, velocidad * factor))
        antes = (q.x, q.y)
        if salto:
            p._andar_hacia(q, tx, ty, velocidad, paso, factor_paso=factor)
        else:
            p._andar_hacia(q, tx, ty, velocidad, paso)
        segundos -= paso
        a["sin_mover"] = _num(a.get("sin_mover")) + paso if antes == (q.x, q.y) else 0
        if a["sin_mover"] > 10:
            interrumpir(p, q)
            q.necesidades_npc = {"espera": 15.0}
            return False
    if not ruta:
        if a.get("fase") == "volver":
            r = a["retorno"]
            q.bloque, q.u, q.estado = r["bloque"], r["u"], r["estado"]
            if r.get("centro_laboral"):
                centro = sucesion_laboral.centro_de(p, q)
                if (centro is not None and centro.id == r["centro_laboral"] and centro.mapa == p.mundo.id
                        and q.dist(centro.x, centro.y) <= 2.5):
                    sucesion_laboral.situar_en_centro(p, q, centro)
            q.necesidades_npc = {"espera": 2.0}
        else:
            if isinstance(sin_ofertas, _BusquedaSalto):
                sin_ofertas.preparar(p)
                lugar = a.get("lugar")
                entrada = _entrar(p, q)
                sin_ofertas.llegada(p, lugar, entrada and a.get("recibo_comercio"))
            else:
                if sin_ofertas is not None:
                    sin_ofertas.clear()
                _entrar(p, q)
    return True


def guardar_persona(q, actualizar_alias=True):
    ficha = getattr(q, "ficha", None)
    if actualizar_alias and isinstance(ficha, dict) and ficha.get("contacto_id"):
        q._vida_social_id = ficha["contacto_id"]
    campos = CAMPOS_NPC + ("necesidades_id", "necesidades_npc", "necesidades_lugar", "necesidades_mapa", "necesidades_compras", "necesidades_ayuda_dia") + _EXTRAS
    d = {k: copy.deepcopy(getattr(q, k)) for k in campos if hasattr(q, k)}
    if isinstance(ficha, dict) and ficha.get("contacto_id"):
        d["_vida_social_id"] = ficha["contacto_id"]
    d.update(reacciones_derrota.guardar_persona(q))
    return d


def cargar_persona(q, d):
    reacciones_derrota.cargar_persona(q, d)
    if not isinstance(d, dict):
        return
    q.__dict__.pop("_trayecto_caida", None)
    for k in ("crisis_cotidiana", "caida_cotidiana", "cafeina", "desgaste_armas", "desaparecido", "equipo_especial", "cuerpo_recolectado"):
        if k not in d:
            q.__dict__.pop(k, None)
    for k in CAMPOS_NPC:
        setattr(q, k, min(100.0, max(0.0, _num(d.get(k)))))
    for k in ("necesidades_id", "necesidades_npc", "necesidades_lugar", "necesidades_mapa", "necesidades_compras", "necesidades_ayuda_dia") + _EXTRAS:
        if k in d:
            setattr(q, k, copy.deepcopy(d[k]))
    if not isinstance(getattr(q, "necesidades_npc", None), dict):
        q.necesidades_npc = {}
    a = q.necesidades_npc
    if a.get("fase") not in (None, "camino", "cuidado", "volver", "salir"):
        q.necesidades_npc = {}
        return
    if a.get("fase"):
        ruta = a.get("ruta", [])
        oferta, retorno = a.get("oferta", {}), a.get("retorno", {})
        xy = retorno.get("xy") if isinstance(retorno, dict) else None
        valida = (isinstance(ruta, list) and all(isinstance(v, (list, tuple)) and len(v) == 2
                  and all(math.isfinite(_num(n, float("nan"))) for n in v) for v in ruta)
                  and isinstance(oferta, dict) and isinstance(xy, (tuple, list)) and len(xy) == 2
                  and all(math.isfinite(_num(n, float("nan"))) for n in xy)
                  and all(k in retorno for k in ("bloque", "u", "estado")))
        if not valida:
            q.necesidades_npc = {}
            q.necesidades_lugar = q.necesidades_mapa = None
            return
        if a["fase"] not in ("volver", "salir"):
            if oferta.get("accion") not in ("comer", "fuente", "dormir", "descansar", "ducha", "lavarse", "bano"):
                q.necesidades_npc = {}
                q.necesidades_lugar = q.necesidades_mapa = None
                return
            for k in ("precio", "minutos", "hambre", "sed", "limpia"):
                oferta[k] = max(0, _num(oferta.get(k)))
        for k in ("restante", "sin_mover", "espera"):
            if k in a:
                a[k] = max(0, _num(a[k]))


def fila_peaton(p, q):
    """Una sola identidad y el mismo inventario al guardar o cruzar a otra localidad."""
    x, y = posicion_guardada(p, q)
    fila = {k: copy.deepcopy(getattr(q, k)) for k in _BASE if hasattr(q, k)}
    fila.update(x=x, y=y, cuerpo=guardar_persona(q))
    NB.marcar_retirado(p, q, fila)
    return fila


def _ids_vecino(fila):
    datos = fila.get("cuerpo") if isinstance(fila, dict) else None
    datos = datos if isinstance(datos, dict) else {}
    vida = datos.get("ciclo_vida")
    return (datos.get("necesidades_id"), vida.get("id") if isinstance(vida, dict) else None)


def _pendientes(filas, anteriores):
    ocupados, cuerpos = set(), set()
    for f in filas:
        nid, cid = _ids_vecino(f)
        if isinstance(nid, str):
            ocupados.add(nid)
        if isinstance(cid, str):
            cuerpos.add(cid)
    for r in anteriores:
        if not isinstance(r, dict) or not r.get("vecino_ausente"):
            continue
        nid, cid = _ids_vecino(r)
        if (isinstance(nid, str) and isinstance(cid, str) and nid not in ocupados and cid not in cuerpos):
            ocupados.add(nid)
            cuerpos.add(cid)
            yield r


def alejar(p, q):
    """Fuera del radio de calle, una sola ficha sigue su calendario sin IA de movimiento."""
    if (q.tipo != "civil" or not local(p) or not humano(q) or q.tag is not None or getattr(q, "de_banda", False)
            or getattr(q, "veh", None) or _ocupado(p, q) or NE.miembro(p, q)
            or getattr(q, "prision_id", None) or getattr(q, "_familia_id", None)
            or getattr(p, "_necesidades_mapa_exterior", None) or getattr(q, "_interior_pos_original", None)):
        return
    c = getattr(q, "ciclo_vida", None)
    if (not isinstance(c, dict) or not c.get("id") or c.get("muerto") or c.get("desaparecido")
            or not (c.get("vecino_pacifico") or c.get("oracion_estrella") or c.get("origen_doctrina")
                    or c.get("vecino_recordado") or (getattr(q, "ficha", None) or {}).get("presentado"))):
        return
    _preparar(p, q)
    fila = fila_peaton(p, q)
    fila["vecino_ausente"] = True
    mapas = _estado(p)["mapas"]
    nid, cid = _ids_vecino(fila)
    anteriores = mapas.get(p.mundo.id, ())
    mapas[p.mundo.id] = [r for r in anteriores if _ids_vecino(r)[0] != nid and _ids_vecino(r)[1] != cid] + [fila]


def guardar(p, actores=None, mapa=None, actor_vista=False, *, incluir_prestamista=False):
    actor_vista = actor_vista or p.mundo.id in getattr(p.j.posesion, "mundos", {})
    gente = list(actores) if actores is not None else list(globals()["actores"](p))
    # La carga reanuda en la calle de origen, nunca en mitad de un billete.
    trayecto = list(plazas_pasaje.en_trayecto(p)) if incluir_prestamista else []
    if trayecto:
        gente = list(dict.fromkeys(gente + trayecto))
    if not local(p) or not (trayecto or activo(p) or getattr(p, "_necesidades_npc", None) or any(
            getattr(q, "crisis_cotidiana", None) or getattr(q, "caida_cotidiana", None)
            or getattr(q, "lesion_npc", None) or getattr(q, "ciclo_vida", None) or getattr(q,"equipo_especial",None)
            or getattr(q, "_risa_derrota_consumida", False) is True or _num(getattr(q, "t_gas", 0)) > 0 for q in gente)):
        return None
    e = _estado(p)
    miembros = {str(f.get("id")) for f in p.j.banda_gente if isinstance(f, dict)}
    e["miembros"] = {k: v for k, v in e["miembros"].items() if k in miembros}
    filas = []
    for q in gente:
        if not humano(q):
            continue
        _preparar(p, q)
        rutinas = getattr(getattr(p, "sis", None), "rutinas_vehiculos", None)
        if rutinas is not None and rutinas.guarda_actor(q):
            continue
        if getattr(q, "de_banda", False):
            bid = getattr(q, "bid", None)
            if NE.miembro(p, q):
                NB.guardar_actor(p, q)
                continue
            if bid is not None and str(bid) in miembros:
                e["miembros"][str(bid)] = {"cuerpo": guardar_persona(q), "salud": q.salud, "arma": q.arma}
                q._necesidades_banda_cargada = bid
            continue
        # Los módulos de misión/guerra/policía guardan su actor y estos campos
        # juntos. Aquí se reponen solo peatones autónomos, nunca sus dobles.
        cuerpo = getattr(q, "ciclo_vida", None)
        con_vehiculos = isinstance(cuerpo, dict) and cuerpo.get("vehiculos_inventario")
        # El coche del jugador lo guarda Partida sin pasajeros. Un conductor que
        # cedió el volante viaja con él, nunca se queda también en el mapa anterior.
        prestamista = (incluir_prestamista and getattr(p.j.veh, "_prestamo_nucleo", None)
                       and q in getattr(p.j.veh, "pasajeros", ())
                       and (NE.ficha(p, q) or {}).get("id") == p.j.veh._prestamo_nucleo)
        invitado = (incluir_prestamista and q in getattr(p.j.veh, "_pasaje_invitados", ())
                    and q in getattr(p.j.veh, "pasajeros", ()))
        if q.tag is not None or (_ocupado(p, q) and not (prestamista or invitado)) or q.tipo not in ("civil", "banda", "policia", "aliado") and not (
                q.tipo == "enemigo" and (actor_vista or inventario_npc.finito(q) or NE.miembro(p, q) or con_vehiculos
                                         or isinstance(cuerpo, dict) and cuerpo.get("maldad_voluntaria"))):
            continue
        fila = fila_peaton(p, q)
        if invitado:
            # Solo el guardado de partida. Al cambiar de mapa la plaza ya viaja con el vehículo.
            fila.update(pasaje_jugador=True, x=p.j.veh.x, y=p.j.veh.y)
        elif q in trayecto:
            fila["x"], fila["y"] = p.pos()
            fila["bloque"] = None
        filas.append(fila)
    mapa = mapa or getattr(p, "_necesidades_mapa_exterior", None) or p.mundo.id
    filas.extend(NB.pendientes(p, mapa, filas))
    filas.extend(_pendientes(filas, e["mapas"].get(mapa, ())))
    e["mapas"][mapa] = filas
    copia = copy.deepcopy(e)
    escena = getattr(p, "_combate_interior", None)
    if getattr(escena, "acceso_libre", False) and mapa == escena.l.mapa:
        p.sis.interiores_fisicos.personal.despedir(escena, guardado=copia)
    return copia


def cargar(p, d):
    if not local(p):
        return
    # cargar_dict también se puede usar sobre la Partida existente. Una partida
    # antigua no hereda la gente ni las necesidades de la que se cargó antes.
    rutinas = getattr(getattr(p, "sis", None), "rutinas_vehiculos", None)
    if rutinas is not None:
        rutinas.invalidar()
    for campo in ("_necesidades_npc", "_minutos_bano_social", "_revisar_ayuda_bano", "_aviso_ayuda_bano", "_siguiente_crisis_calle"):
        p.__dict__.pop(campo, None)
    for q in actores(p):
        for k in CAMPOS_NPC:
            setattr(q, k, 0.0)
        for k in ("necesidades_id", "crisis_cotidiana", "caida_cotidiana", "_trayecto_caida", "cafeina", "desgaste_armas", "_invitacion_calle", "necesidades_ayuda_dia", "necesidades_compras", "lesion_npc", "_necesidades_banda_cargada", "ciclo_vida", "_vida_social_id", "plaga_criminal", "plaga_denunciada", "equipo_especial", "cuerpo_recolectado", "_risa_derrota_consumida", "t_gas", "control_actor"):
            q.__dict__.pop(k, None)
        q.necesidades_npc = {}
        q.necesidades_lugar = q.necesidades_mapa = None
    if not isinstance(d, dict) or d.get("v") != 1:
        return
    mapas = d.get("mapas")
    if not isinstance(mapas, dict):
        return
    miembros = d.get("miembros", {})
    p._necesidades_npc = {"v": 1, "siguiente": max(0, int(_num(d.get("siguiente")))),
                          "miembros": copy.deepcopy(miembros) if isinstance(miembros, dict) else {},
                          "mapas": {k: copy.deepcopy(v) for k, v in mapas.items() if k in p.mapas and isinstance(v, list)}}


def salir_mapa(p):
    guardar(p)


def restaurar(p, aislados=False, *, cercanos=False):
    from . import ciclo_vida
    if not cercanos:
        ciclo_vida.soltar_pendientes(p)
    if not local(p) or not isinstance(getattr(p, "_necesidades_npc", None), dict):
        return
    e = _estado(p)
    aislados = aislados or p.mundo.id in getattr(p.j.posesion, "mundos", {})
    mapa = p.mundo.id
    if cercanos and (getattr(p, "_necesidades_mapa_exterior", None) or not e["mapas"].get(mapa)):
        return
    filas = e["mapas"].pop(mapa, [])
    fuera, cargar_ahora = [], []
    for r in filas:
        if isinstance(r, dict) and r.get("vecino_ausente"):
            if math.hypot(_num(r.get("x")) - p.pos()[0], _num(r.get("y")) - p.pos()[1]) > 90:
                fuera.append(r)
            else:
                cargar_ahora.append(r)
        elif cercanos:
            fuera.append(r)
        else:
            cargar_ahora.append(r)
    if fuera:
        e["mapas"][mapa] = fuera
    if cercanos and not cargar_ahora:
        return
    filas = cargar_ahora
    presentes = {getattr(q, "necesidades_id", None) for q in actores(p)}
    vidas = {NE.identidad(p, q) for q in actores(p)}
    aliados = iter(q for q in p.personas if q.tipo == "aliado" and not getattr(q, "de_banda", False)
                   and not getattr(q, "necesidades_id", None))
    # Primero se consumen los guardaespaldas ordinarios que la carga ya creó.
    for r in sorted(filas, key=lambda fila: bool(NB.retirado(p, fila))):
        if not NS.instantanea(p, r):
            continue
        if not isinstance(r, dict) or r.get("muerto") or r.get("tipo") not in ("civil", "banda", "policia", "aliado", "enemigo") or _num(r.get("salud")) <= 0:
            continue
        cuerpo = r.get("cuerpo", {})
        if isinstance(cuerpo, dict) and isinstance(cuerpo.get("ciclo_vida"), dict):
            cuerpo["ciclo_vida"] = ciclo_vida.canonico(p, cuerpo["ciclo_vida"])
        if isinstance(cuerpo, dict) and (cuerpo.get("desaparecido") or cuerpo.get("ciclo_vida", {}).get("desaparecido") or cuerpo.get("ciclo_vida", {}).get("muerto")):
            continue
        ident = cuerpo.get("necesidades_id") if isinstance(cuerpo, dict) else None
        if not isinstance(ident, str) or not _num(ident) > 0 or ident in presentes:
            continue
        if r.get("vecino_ausente"):
            cid = _ids_vecino(r)[1]
            if (r["tipo"] != "civil" or not isinstance(cid, str) or cid in vidas
                    or r.get("pasaje_jugador") or r.get("tag") is not None):
                continue
        # La aplicación aún no ha asignado la partida nueva durante la carga.
        leal = NE.por_cuerpo(p, NE.identidad(p, cuerpo.get("ciclo_vida"))) if r["tipo"] == "aliado" else None
        guardia = leal and leal.get("prision_id")
        x, y = _num(r.get("x"), math.nan), _num(r.get("y"), math.nan)
        if not (0 <= x <= p.mundo.ancho and 0 <= y <= p.mundo.alto):
            # La salida de Monteferro puede estar en la acera exterior, más allá del eje de la última calle.
            if not (guardia and math.isfinite(x) and math.isfinite(y) and p.mundo.tipo == "ciudad" and p.mundo.transitable(x, y)):
                continue
        retirado = NB.retirado(p, r)
        if "nucleo_rol_retirado" in r and not retirado:
            continue
        q = next(aliados, None) if r["tipo"] == "aliado" else None
        if r["tipo"] == "aliado" and q is None and not retirado and not aislados:
            continue                    # los guardaespaldas ordinarios los crea la carga nativa
        if q is not None:
            if retirado:
                q.x, q.y = x, y
                for k in _BASE:
                    if k in r and k != "tag":
                        setattr(q, k, copy.deepcopy(r[k]))
            q.salud = max(0, _num(r.get("salud"), q.salud))
            q.arma = r.get("arma")
        else:
            q = Persona(r["tipo"], x, y, r.get("nombre"))
            for k in _BASE:
                if k in r and k != "tag":
                    setattr(q, k, copy.deepcopy(r[k]))
            q.salud = max(0, _num(q.salud))
            q.vel, q.u = max(0, _num(q.vel, 1.3)), _num(q.u)
            q.sentido = -1 if _num(q.sentido, 1) < 0 else 1
            if not (isinstance(q.bloque, (list, tuple)) and len(q.bloque) == 2):
                q.bloque = None
            p.personas.append(q)
        cargar_persona(q, cuerpo)
        if isinstance(cuerpo.get("ciclo_vida"), dict):
            q.ciclo_vida = cuerpo["ciclo_vida"]
        NE.calmar(p, q)
        if guardia:
            q.nombre, q.genero = leal["nombre"], leal["genero"]
        if r.get("pasaje_jugador") is True and p.j.veh and not p.j.veh.muerto:
            p.personas.remove(q)
            plazas_pasaje.ocupar(p.j.veh, q)
        presentes.add(ident)
        vidas.add(NE.identidad(p, q))
        e["siguiente"] = max(e["siguiente"], int(_num(ident)))
    if cercanos:
        return
    rutinas = getattr(getattr(p, "sis", None), "rutinas_vehiculos", None)
    if rutinas is not None:
        rutinas.restaurar()
    v = p.j.veh
    dueno = getattr(v, "_prestamo_nucleo", None)
    if dueno and not getattr(v, "_prestamo_linea", False):
        # Al cargar la partida aún no es p.app.partida. Resolver por cuerpo
        # canónico, sin materializar a otro conductor ni buscarlo por nombre.
        q = next((a for a in p.personas if not a.muerto and
                  (NE.por_cuerpo(p, NE.identidad(p, a)) or {}).get("id") == dueno), None)
        if q is not None:
            p.personas.remove(q)
            q.veh = v
            v.pasajeros = [*getattr(v, "pasajeros", ()), q]
