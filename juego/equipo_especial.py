"""Equipo local comprado: proyectiles nativos y efectos limitados al mundo real."""
import copy
import math

from . import traje_sigilo_estado as TS
from . import armas_alienigenas, armas_epocas, aspersores, implementos_obra, maquinas_limpieza, pacifismo, pirotecnia
from . import nucleo_estado as NE, nucleo_combate as NC
import uuid

from .i18n import tr
from .menus import Opcion
from .entidades import Persona, Vehiculo
from . import defensa_propia as D, necesidades_npc as N, trucos_armas as A
from . import justicia_npc as J
from . import justicia_npc
from . import reacciones_derrota as RD
from . import trucos_robo, retransmisiones
from . import infancia_pertenencias as IP

DATOS = (
    ("aturdidora", tr("Granada aturdidora"), 350, tr("El estallido fuerte desorienta durante ocho segundos sin quitar salud. Los tapones protegen los oídos.")),
    ("humo", tr("Granada de humo"), 180, tr("Una nube de humo durante veinte segundos impide ver y fijar a través de ella. No quita salud.")),
    ("somnifero", tr("Granada de gas somnífero"), 450, tr("Una nube durante quince segundos duerme sin quitar salud. Una máscara equipada protege de sus efectos.")),
    ("gas_doloroso", tr("Granada de gas letal doloroso"), 700, tr("Una nube durante quince segundos causa doce puntos de daño por segundo. La máscara equipada protege.")),
    ("gas_indoloro", tr("Granada de gas letal indoloro"), 850, tr("Una nube durante quince segundos causa doce puntos de daño por segundo sin gritos de dolor. La muerte conserva su sonido normal. La máscara equipada protege.")),
    ("chaff", tr("Granada de interferencias electrónicas"), 600, tr("Interrumpe durante treinta segundos el GPS, el radar y el seguimiento electrónico de los vehículos alcanzados. No destruye motores ni carrocerías.")),
)
ARMAS = [{"id": "especial_" + k, "nombre": n, "tipo": "explosivo", "especial": k,
          "dano": 0, "alcance": 30, "radio": 8, "cadencia": 1.3, "precision": 1,
          "cargador": 1, "sonido": "lanzar", "ruido": 3 if k == "aturdidora" else 0, "precio": precio,
          "balas": 2, "precio_balas": precio, "unidad": tr("granada|granadas"), "desc": desc}
         for k, n, precio, desc in DATOS]
TIPOS = {k for k, *_ in DATOS}
EQUIPO = {
    "mascara_gas": (tr("Máscara de gas"), 120, tr("Equipada protege del gas somnífero y de ambos gases letales. No hace desaparecer el humo ni protege de balas o explosiones.")),
    "tapones_oidos": (tr("Tapones protectores"), 25, tr("Equipados impiden la desorientación de las granadas aturdidoras. No silencian al lector de pantalla ni cambian tu volumen.")),
}


def local(p):
    return D.local(p)


def registrar(p):
    if not local(p):
        return
    aspersores.registrar(p)
    implementos_obra.registrar(p)
    armas_alienigenas.registrar(p)
    armas_epocas.registrar(p)
    maquinas_limpieza.registrar(p)
    pirotecnia.registrar(p)
    nuevas = [copy.deepcopy(a) for a in ARMAS if a["id"] not in p.armas_d]
    if not nuevas:
        return
    p.armas_d.update((a["id"], a) for a in nuevas)
    p.orden_armas += [a["id"] for a in nuevas]


def especial(p, ident):
    a = p.armas_d.get(ident, {})
    return a.get("especial") if local(p) and a.get("especial") in TIPOS else None


def estado(q):
    if not isinstance(getattr(q, "equipo_especial", None), dict):
        q.equipo_especial = {}
    return q.equipo_especial


def fuente_id(q):
    """Identidad plana del autor real, conservada por su propio guardado."""
    if not isinstance(q,Persona):
        return None
    e=estado(q)
    try:
        token=str(uuid.UUID(str(e.get("id_fuente"))))
    except (ValueError,TypeError,AttributeError):
        token=str(uuid.uuid4())
    e["id_fuente"]=token
    return token


def resolver_fuente(p, token):
    """Solo enlaza un actor que ya existe; nunca reconstruye a un fallecido."""
    if not local(p) or not isinstance(token,str):
        return None
    return next((q for q in _personas(p) if estado(q).get("id_fuente")==token),None)


def _num(x):
    try:
        n = float(x)
        return n if math.isfinite(n) else 0.
    except (ValueError, TypeError, OverflowError):
        return 0.


def inmune(p, q):
    return NE.compartido(p, q, "inmunidad_equipo_especial") or (isinstance(q, Vehiculo) and NC.vehiculo(p, q, "inmunidad_equipo_especial")) or (local(p) and (q is p.j or q is p.j.veh) and p.truco("inmunidad_equipo_especial"))


def incapacitado(p, q):
    e = getattr(q, "equipo_especial", {}) or {}
    if not isinstance(e,dict):
        return False
    return local(p) and not inmune(p, q) and max(_num(e.get("aturdido")), _num(e.get("dormido"))) > 0


def electronica(p, v=None):
    v = p.j.veh if v is None else v
    if not local(p) or v is None or inmune(p, v):
        return False
    e = getattr(v, "equipo_especial", {}) or {}
    if not isinstance(e,dict):
        return False
    return e.get("chaff_permanente") is True or _num(e.get("chaff")) > 0


def _escena(p):
    s = getattr(p, "_combate_interior", None)
    return "interior:" + s.l.id if s is not None and s._contexto is not None else p.mundo.id


def _nubes(p):
    if not isinstance(getattr(p, "_equipo_nubes", None), dict):
        p._equipo_nubes = {}
    return p._equipo_nubes.setdefault(_escena(p), [])


def _altura(p, e):
    return (local(p) and e.get("alcance_nucleo") is True and e.get("jugador") is False
            and isinstance(e.get("autor_id"), str) and bool(e["autor_id"])) or A.altura_libre(
                p, jugador=e.get("jugador"), alcance=e.get("tr_alcance", False))


def _distancia(p, e, a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1]) if _altura(p, e) else math.dist(a, b)


def _autor(p, e):
    return p.j if e.get("jugador") and not e.get("cm_autor_npc") else e.get("autor") or e.get("cm_autor_npc")


def responsabilidad_jugador(e):
    """'jugador' conserva el bando y el alcance. Una orden sí comparte la responsabilidad."""
    return bool(e.get("jugador", True) and (not e.get("cm_autor_npc") or e.get("orden_jugador") is True))


def _amigos(p, e, q):
    if NE.unidos(p, _autor(p, e), q) or (responsabilidad_jugador(e) and NC.blanco_protegido(p, q)):
        return True
    ident, cuerpo = e.get("autor_nucleo"), e.get("cuerpo_nucleo")
    r = NE.miembros(p).get(ident) if isinstance(ident, str) else None
    procedencia = (NE.local(p) and isinstance(r, dict) and r.get("id") == ident
                  and isinstance(cuerpo, str) and bool(cuerpo)
                  and (cuerpo == r.get("cuerpo", r.get("id")) or cuerpo in r.get("cuerpos", ())))
    return bool(procedencia and (q is p.j or NE.miembro(p, q)))


def _vehiculo_amigo(p, v, e):
    if p.sis.rutinas_vehiculos.no_danar(v, p.j if responsabilidad_jugador(e) else _autor(p, e)):
        return True
    if v is p.j.veh and _amigos(p, e, p.j):
        return True
    ocupantes = list(getattr(v, "pasajeros", ())) + [getattr(v, "conductor", None)]
    return any(NC.vigente(p, q) and _amigos(p, e, q) for q in ocupantes)


def vision(p, origen, destino):
    """Intersección exacta segmento/esfera; no muros ni alcances inventados."""
    if destino is not None and TS.activo(p, destino):
        return False
    if destino is not None and destino is getattr(p.j, "veh", None) and TS.activo(p):
        return False
    if destino is p.j and retransmisiones.bajo_techo(p):
        return False
    if not local(p) or inmune(p, origen):
        return True
    a, b = A.posicion(p, origen), A.posicion(p, destino)
    for e in _nubes(p):
        if e["tipo"] != "humo" or e["t"] <= 0:
            continue
        c = (e["x"], e["y"], e["z"])
        dimensiones = 2 if _altura(p, e) else 3
        delta = tuple(b[i]-a[i] for i in range(3))
        norma = sum(x*x for x in delta[:dimensiones])
        u = max(0., min(1., sum((c[i]-a[i])*delta[i] for i in range(dimensiones))/norma)) if norma else 0.
        cercano = tuple(a[i]+u*(b[i]-a[i]) for i in range(3))
        if _distancia(p, e, c, cercano) <= e["radio"]:
            return False
    return True


def _personas(p):
    # Incluye tripulación real, nunca el número anónimo de plazas ocupadas.
    return list(N.actores(p))


def observa(p, q, destino):
    """La protección del observado no devuelve la vista a sus testigos."""
    if not local(p):
        return True
    if getattr(q,"muerto",False) or incapacitado(p,q):
        return False
    if isinstance(q,Persona) and N.oculto(p,q):
        return False
    tripulantes=getattr(q,"pasajeros",())
    if tripulantes and not any(not getattr(a,"muerto",False) and not incapacitado(p,a) for a in tripulantes):
        return False
    return vision(p,q,destino)


def _protegido(p,q,ident):
    return bool(estado(q).get(ident) and (q is not p.j or
                p.j.objetos.get(ident,0)>0 and IP.permitido(p, "objetos", ident)))


def _ley(p, q, jugador):
    if not jugador or q is p.j:
        return
    legitima = D.iniciar(p, q)
    if not legitima and q.tipo in ("civil", "policia", "familiar"):
        p.delito(3 if q.tipo == "policia" else 2, tr("agresión con equipo especial"), siempre=q.tipo == "policia")


def _herir(p, q, dano, e):
    anterior = getattr(p, "_ee_sin_dolor", None)
    autor_cm = getattr(p, "_cm_autor_npc", None)
    risa_ajena = getattr(p, "_risa_autor_ajeno", None)
    p._risa_autor_ajeno = risa_ajena is True or e.get("_risa_autor_ajeno") is True
    p._ee_sin_dolor = q if e["tipo"] == "gas_indoloro" else None
    if e.get("cm_autor_npc"):
        p._cm_autor_npc = e["cm_autor_npc"]
    try:
        if q is p.j:
            if isinstance(e.get("autor"),Persona) and not e.get("jugador"):
                D.recibir(p,e["autor"])
            p.danar_jugador(dano, (e["x"], e["y"]), atacante=e.get("autor"))
        elif responsabilidad_jugador(e):
            p.danar_persona(q, dano)
        else:
            autor = e.get("autor")
            p.herir_por_otro(q, dano, autor if isinstance(autor, Persona) else None)
    finally:
        p._ee_sin_dolor = anterior
        p._cm_autor_npc = autor_cm
        p._risa_autor_ajeno = risa_ajena


def _afectar(p, e, dt):
    if pacifismo.explosivo(p, e):
        return
    if e.get("autor") is None and e.get("autor_id"):
        e["autor"] = resolver_fuente(p,e["autor_id"])
    tipo = e["tipo"]
    if tipo == "humo":
        return
    centro = (e["x"], e["y"], e["z"])
    escena = _escena(p)
    if tipo == "chaff":
        for v in p.vehiculos:
            if (not v.muerto and not inmune(p, v) and not _vehiculo_amigo(p, v, e)
                    and _distancia(p, e, centro, A.posicion(p, v)) <= e["radio"]):
                _denunciar(p, v, e)
                s = estado(v)
                s["chaff"] = max(_num(s.get("chaff")), 30.)
                if e.get("chaff_nucleo") is True or e.get("jugador") and p.truco("chaff_permanente"):
                    s["chaff_permanente"] = True
        return
    for q in [p.j] + _personas(p):
        if (_amigos(p, e, q) or getattr(q, "muerto", False) or getattr(q, "salud", 0) <= 0 or inmune(p, q)
                or q is not p.j and N.oculto(p, q) or _distancia(p, e, centro, A.posicion(p, q)) > e["radio"]):
            continue
        s = estado(q)
        antes, hostil = RD.incapacitado(q), RD.enemigo(p, q)
        if tipo == "aturdidora":
            if not _protegido(p,q,"tapones_oidos"):
                _denunciar(p, q, e)
                _ley(p, q, responsabilidad_jugador(e))
                s["aturdido"] = max(_num(s.get("aturdido")), 8.)
        elif not _protegido(p,q,"mascara_gas"):
            if tipo == "somnifero":
                _denunciar(p, q, e)
                if _num(s.get("dormido")) <= 0:
                    _ley(p, q, responsabilidad_jugador(e))
                s["dormido"] = max(_num(s.get("dormido")), 15.)
            elif tipo in ("gas_doloroso", "gas_indoloro"):
                _denunciar(p, q, e)
                with J.con_evento(p, e.get("jn_evento"), testigo=e.get("jn_testigo", False)):
                    _herir(p, q, 12*dt, e)
        if tipo in ("aturdidora", "somnifero"):
            RD.no_letal(p, q, antes=antes, jugador=e.get("jugador"), autor=e.get("autor"),
                        cm_autor=e.get("cm_autor_npc"), devuelto=e.get("_risa_devuelto_jugador") is True,
                        ajeno=e.get("_risa_autor_ajeno") is True, hostil=hostil)
        if p.transicion or p.app.partida is not p or _escena(p) != escena:
            return


def _denunciar(p, victima, e):
    if not responsabilidad_jugador(e):
        justicia_npc.registrar(p, e.get("autor"), victima, tipo="equipo_especial",
                              evento=e.get("jn_evento"), testigo=e.get("jn_testigo", False))


def estallar(p, proyectil):
    if pacifismo.explosivo(p, proyectil):
        return
    tipo = especial(p, proyectil.get("arma"))
    if tipo is None:
        return False
    blanco = proyectil.get("sigue")
    xyz = A.posicion(p, blanco) if blanco is not None and not blanco.muerto else (
        proyectil["x"], proyectil["y"], proyectil.get("z", 0.))
    e = {"tipo": tipo, "x": xyz[0], "y": xyz[1], "z": xyz[2], "radio": 8.,
         "t": 20. if tipo == "humo" else 15., "jugador": proyectil.get("jugador", True),
         "tr_alcance": A.altura_libre(p, jugador=proyectil.get("jugador", True), alcance=proyectil.get("tr_alcance", False)),
         "defensa_uso": bool(proyectil.get("defensa_uso")),
         "autor": proyectil.get("autor") or resolver_fuente(p,proyectil.get("autor_id"))}
    if proyectil.get("_risa_devuelto_jugador") is True:
        e["_risa_devuelto_jugador"] = True
    if proyectil.get("_risa_autor_ajeno") is True:
        e["_risa_autor_ajeno"] = True
    if isinstance(e["autor"],Persona):
        e["autor_id"] = fuente_id(e["autor"])
    elif isinstance(proyectil.get("autor_id"),str):
        e["autor_id"] = proyectil["autor_id"]
    if e.get("autor_id") and e["jugador"] is False:
        e["alcance_nucleo"] = proyectil.get("alcance_nucleo") is True
        e["chaff_nucleo"] = proyectil.get("chaff_nucleo") is True
        for clave in ("autor_nucleo", "cuerpo_nucleo"):
            if isinstance(proyectil.get(clave), str):
                e[clave] = proyectil[clave]
    if e.get("autor_id") and proyectil.get("cm_autor_npc") == e["autor_id"]:
        e["cm_autor_npc"] = e["autor_id"]
        if proyectil.get("orden_jugador") is True:
            e["orden_jugador"] = True
    if not responsabilidad_jugador(e):
        e["jn_evento"] = proyectil.get("jn_evento") or "equipo:" + uuid.uuid4().hex
        e["jn_testigo"] = (proyectil.get("jn_testigo") is True if "jn_testigo" in proyectil
                            else justicia_npc.observado(p, e["autor"], None))
    p.son("explosion" if tipo == "aturdidora" else "espray", xy=xyz[:2], ref=30 if tipo == "aturdidora" else 8, maxd=400 if tipo == "aturdidora" else 80)
    _afectar(p, e, .1)
    if tipo in ("humo", "somnifero", "gas_doloroso", "gas_indoloro"):
        _nubes(p).append(e)
    return True


def paso(p, dt):
    if not local(p) or dt <= 0:
        return
    for q in [p.j] + _personas(p) + list(p.vehiculos):
        e = getattr(q, "equipo_especial", None)
        if isinstance(e, dict):
            for k in ("aturdido", "dormido", "chaff", "recarga_npc"):
                if k in e:
                    e[k] = max(0., _num(e[k])-dt)
    escena, nubes = _escena(p), _nubes(p)
    for e in list(nubes):
        transcurre = min(dt, e["t"])
        e["t"] -= transcurre
        _afectar(p, e, transcurre)
        if p.transicion or p.app.partida is not p or _escena(p) != escena:
            return
        if e["t"] <= 0:
            nubes.remove(e)


def turno_npc(p, q, dt, objetivo=None, jugador=False):
    """Una asignación real de arma especial usa su cadencia y objetivo real."""
    if not especial(p, q.arma):
        return False
    destino = p.j if objetivo is None else objetivo
    jugador = bool(jugador and not NE.miembro(p, q))
    if NE.unidos(p, q, destino):
        return True
    if incapacitado(p, q) or not q.activo or (objetivo is None and not q.hostil) or not vision(p, q, destino):
        return True
    if destino is p.j and q.tipo == "policia" and not p.j.estrellas and not getattr(q, "tr_atacante", False):
        return True
    a = p.armas_d[q.arma]
    if not NC.mapa(p, q) and math.dist(A.posicion(p, q), A.posicion(p,destino)) > a["alcance"]:
        return True
    s = estado(q)
    if _num(s.get("recarga_npc")) <= 0:
        from . import inventario_npc as IN  # depende de este catálogo; solo se consulta al disparar
        if not IN.gastar(p, q, a):
            s["recarga_npc"] = max(1.3, float(a["cadencia"]))
            return True
        # El aliado conserva el reparto de daño nativo, pero no inventa un acto
        # personal del protagonista. Se captura antes de una posible devolución.
        autor_cm = fuente_id(q) if jugador and isinstance(q, Persona) else None
        orden = autor_cm is not None and (getattr(p, "orden_aliados", "") == "atacar" or
                 getattr(destino, "tipo", None) == "policia" and
                 (getattr(p, "orden_policia", False) or p.cfg["aliados_policia"] == "siempre"))
        risa_ajena = (autor_cm is not None or getattr(p, "_cm_autor_npc", None) is not None
                      or getattr(p, "_dano_aliado", None) is not None
                      or getattr(p, "_risa_autor_ajeno", False) is True)
        evento = "equipo:" + uuid.uuid4().hex
        visto = J.observado(p, q, destino)
        if (not jugador or autor_cm and not orden) and especial(p, a["id"]) != "humo":
            J.registrar(p, q, destino, tipo="equipo_especial", evento=evento, testigo=visto)
        if destino is p.j:
            with J.con_evento(p, evento, testigo=visto):
                trucos_robo.al_atacar(p, q)
        if q.muerto:
            return True
        autor = q
        if NC.proyectil_especial(p, q, destino):
            autor, destino, jugador = destino, q, False
            autor_cm, risa_ajena = None, True
        devuelto_jugador = False
        if destino is p.j and p.truco("devolver_disparos") and J.contexto(p, evento, trucos_robo.antes_de_devolver, p, q):
            devuelto_jugador = not jugador and not risa_ajena
            destino, jugador = q, True
        defensa = D.iniciar(p, destino) if jugador and (not autor_cm or orden) else False
        x, y, z = A.posicion(p,destino)
        p.explosiones.append({"t": .35+math.dist(A.posicion(p, q),(x,y,z))/45., "x": x,"y": y,"z": z,
                             "arma": a["id"],"radio": 8,"dano": 0,"jugador": bool(jugador),"autor": autor,
                             "tr_alcance": A.altura_libre(p, jugador=jugador),
                             "autor_id":fuente_id(autor),"defensa_uso":defensa,
                             "alcance_nucleo": not jugador and NC.mapa(p, autor),
                             "chaff_nucleo": not jugador and NE.compartido(p, autor, "chaff_permanente")})
        miembro = NE.ficha(p, autor) if not jugador else None
        if miembro:
            p.explosiones[-1].update(autor_nucleo=miembro["id"], cuerpo_nucleo=NE.identidad(p, autor))
        if autor_cm is not None:
            p.explosiones[-1]["cm_autor_npc"] = autor_cm
            if orden:
                p.explosiones[-1]["orden_jugador"] = True
        if devuelto_jugador:
            p.explosiones[-1]["_risa_devuelto_jugador"] = True
        if risa_ajena:
            p.explosiones[-1]["_risa_autor_ajeno"] = True
        if not responsabilidad_jugador(p.explosiones[-1]):
            p.explosiones[-1].update(jn_evento=evento, jn_testigo=visto)
        p.son(a["sonido"], xy=(q.x,q.y), ref=8)
        s["recarga_npc"] = max(1.3,float(a["cadencia"]))
    return True


def guardar(p):
    if not local(p):
        return None
    return {m: [{k: copy.deepcopy(v) for k,v in e.items() if k != "autor"} for e in filas]
            for m, filas in getattr(p,"_equipo_nubes",{}).items() if filas} or None


def cargar(p, d):
    p._equipo_nubes = {}
    if not local(p) or not isinstance(d,dict):
        return
    for mapa, filas in d.items():
        if not isinstance(mapa,str) or not isinstance(filas,list):
            continue
        out=[]
        for f in filas:
            if not isinstance(f,dict) or f.get("tipo") not in TIPOS:
                continue
            e={k:_num(f.get(k)) for k in ("x","y","z","radio","t")}
            if not 0 < e["radio"] <= 8 or not 0 < e["t"] <= 20:
                continue
            e.update(tipo=f["tipo"],jugador=f.get("jugador") is True,defensa_uso=f.get("defensa_uso") is True,
                     tr_alcance=f.get("tr_alcance") is True and f.get("jugador") is True)
            if isinstance(f.get("autor_id"),str) and len(f["autor_id"])<=64:
                e["autor_id"]=f["autor_id"]
                e["alcance_nucleo"] = bool(e["autor_id"]) and not e["jugador"] and f.get("alcance_nucleo") is True
                e["chaff_nucleo"] = bool(e["autor_id"]) and not e["jugador"] and f.get("chaff_nucleo") is True
                if e["autor_id"] and f.get("cm_autor_npc") == e["autor_id"]:
                    e["cm_autor_npc"] = e["autor_id"]
                    if f.get("orden_jugador") is True:
                        e["orden_jugador"] = True
            if not e["jugador"] and e.get("autor_id"):
                for clave in ("autor_nucleo", "cuerpo_nucleo"):
                    if isinstance(f.get(clave), str) and 0 < len(f[clave]) <= 128:
                        e[clave] = f[clave]
            if f.get("_risa_autor_ajeno") is True:
                e["_risa_autor_ajeno"] = True
            if (f.get("_risa_devuelto_jugador") is True and e["jugador"]
                    and not e.get("cm_autor_npc") and not e.get("_risa_autor_ajeno")):
                e["_risa_devuelto_jugador"] = True
            if isinstance(f.get("jn_evento"),str) and len(f["jn_evento"])<=256:
                e["jn_evento"]=f["jn_evento"]
            e["jn_testigo"]=f.get("jn_testigo") is True
            out.append(e)
        if out:
            p._equipo_nubes[mapa]=out


def comprar_equipo(p, ident):
    if not local(p) or ident not in EQUIPO or p.j.objetos.get(ident,0):
        return False
    if not p.pagar(EQUIPO[ident][1]):
        return False
    p.j.objetos[ident]=1
    p.son("dinero",cat="interfaz")
    return True


def opciones_tienda(p, caja=None):
    if not local(p):
        return []
    ops = []
    for k, (nombre, precio, desc) in EQUIPO.items():
        op = Opcion(lambda k=k, n=nombre, precio=precio: tr("{nombre}: {precio} euros; tienes {cantidad}").format(
            nombre=n, precio=precio, cantidad=p.j.objetos.get(k, 0)), lambda k=k: comprar_equipo(p, k), ayuda=desc)
        ops.append(caja.objeto(op, k, precio, unico=True, permiso=lambda: local(p)) if caja else op)
    return ops


def opciones_armas(p, comprar, factor, caja=None, cotizar=None):
    if not local(p):
        return []
    from .combate import ayuda_arma
    ops=[]
    for original in ARMAS:
        a=p.armas_d.get(original["id"],{})
        if not a.get("especial"):
            continue
        precio=int((a["precio_balas"] if a["id"] in p.j.armas else a["precio"])*factor)
        ops.append(Opcion(tr("{nombre}: {precio} euros").format(nombre=a["nombre"],precio=precio),comprar(a),ayuda=ayuda_arma(a)))
        if caja:
            ops[-1] = caja.arma(ops[-1], a, factor, cotizar, permiso=lambda: local(p))
    return ops


def opciones_proteccion(p):
    if not local(p):
        return []
    jugador = p.j
    def alternar(k):
        if getattr(p.app, "partida", p) is not p or p.j is not jugador or IP.bloquear(p, "objetos", k):
            return
        if local(p) and p.j.objetos.get(k,0):
            estado(p.j)[k]=not estado(p.j).get(k,False)
    return [Opcion(lambda k=k,n=n: tr("{nombre}: {estado}").format(nombre=n,estado=tr("equipado") if estado(p.j).get(k) else tr("guardado")),
                   lambda k=k: alternar(k),ayuda=desc+tr(" Intro lo equipa o lo guarda."))
            for k,(n,precio,desc) in EQUIPO.items() if p.j.objetos.get(k,0)]
