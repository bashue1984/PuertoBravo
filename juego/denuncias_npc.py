"""Hechos presenciados y alegaciones son registros distintos, nunca causas de daño."""
import math
import uuid

from . import traje_sigilo_estado as TS, policia_personal, nucleo_estado as NE
from . import justicia_npc as J, equipo_especial as E, trucos_armas as A
from .entidades import Persona
from .i18n import tr
from .menus import Menu, Opcion

MAX_HECHOS = 96
MAX_CASOS = 48


def _estado(p, crear=False):
    d = p.j.honra.get("denuncias")
    if isinstance(d, dict) and d.get("v") == 1:
        return d
    if not crear:
        return {}
    d = dict(v=1, hechos=[], casos=[], rencores={})
    p.j.honra["denuncias"] = d
    return d


def _id(p, q):
    return "jugador" if q is p.j else E.fuente_id(q)


def _nombre(p, q):
    return tr("tú") if q is p.j else q.nombre


def _resolver(p, ident):
    if ident == "jugador":
        return p.j
    return next((q for q in J._personas(p) if J._actual(p, q)
                 and (getattr(q, "equipo_especial", {}) or {}).get("id_fuente") == ident), None)


def _ahora(p):
    return p.dia * 1440. + p.reloj


def _ve(p, q, a):
    return J._ve(p, q, a)


def _agente_valido(p, q, c=None):
    from . import trucos_policia as P
    from .trucos_robo import portador
    return (isinstance(q, Persona) and policia_personal.en_servicio(p, q) and J._despierto(p, q)
            and not P.rebelde(p, q) and not J.denunciado(p, q) and not J.sometido(p, q)
            and portador(p, q) is None
            and (c is None or (c.get("detencion") or {}).get("agente") != _id(p, q)))


def observar(p, autor, victima, puntos, tipo, evento=None, testigo=None):
    """Sólo desde el hecho real validado por combate; no mueve ni castiga a nadie."""
    if (not J.local(p) or TS.activo(p, autor) or not (autor is p.j or isinstance(autor, Persona))
            or not J._actual(p, autor) or not J._actual(p, victima, muerto=True)):
        return
    token = str(evento if evento is not None else J.evento_actual(p) or uuid.uuid4().hex)
    if len(token) > 256:
        return
    aid, vid = _id(p, autor), J._identidad(p, victima)
    clave = token + ":" + aid + ":" + vid
    d = _estado(p, True)
    previo = next((h for h in d["hechos"] if h["clave"] == clave), None)
    if previo is not None:
        previo["puntos"] = max(previo["puntos"], puntos)
        return previo
    testigos = []
    if testigo is not False and not getattr(p, "_riesgo_sin_testigo", False):
        from .trucos_robo import portador
        propio = portador(p, autor) if isinstance(autor, Persona) else None
        candidatos = [p.j, victima] + list(J._personas(p))[:32]
        for q in candidatos:
            if q is autor or q is propio or not (q is p.j or isinstance(q, Persona)):
                continue
            if not (autor is p.j and policia_personal.leal(p, q)) and _ve(p, q, autor):
                ident = _id(p, q)
                if ident not in testigos:
                    testigos.append(ident)
            if len(testigos) >= 12:
                break
    h = dict(id=uuid.uuid4().hex, clave=clave, evento=token, autor=aid,
        nombre=_nombre(p, autor), victima=vid, puntos=float(puntos), tipo=str(tipo)[:80],
        mapa=J._escena(p), hora=_ahora(p), testigos=testigos, aplicado=False)
    d["hechos"].append(h)
    del d["hechos"][:-MAX_HECHOS]
    return h


def aplicado(p, ident):
    if not J.local(p):
        return
    h = next((h for h in _estado(p).get("hechos", []) if h["id"] == ident and h["autor"] == "jugador"), None)
    if h is not None:
        h["aplicado"] = True


def validar_hecho(p, ident):
    if not J.local(p):
        return None
    d = _estado(p)
    h = next((h for h in d.get("hechos", []) if h["id"] == ident and h["autor"] == "jugador" and not h.get("aplicado")), None)
    if h is not None and any(c.get("hecho") == ident and c["estado"] == "confirmada" for c in d.get("casos", [])):
        return h
    return None


def _caso(p, ident):
    return next((c for c in _estado(p).get("casos", []) if c["id"] == ident), None)


def caso(p, ident):
    return _caso(p, ident) if J.local(p) else None


def _pendiente(c):
    return c.get("estado") == "investigando"


def _crear(p, denunciante, acusado, hecho=None, falsa=False):
    if not J.local(p) or not J._actual(p, denunciante) or not J._actual(p, acusado) or denunciante is acusado:
        return None
    if NE.unidos(p, denunciante, acusado) or (denunciante is p.j and NE.interlocutor(p, acusado)):
        return None
    d = _estado(p, True)
    aid, did = _id(p, acusado), _id(p, denunciante)
    anterior = next((c for c in d["casos"] if c["denunciante"] == did and c["acusado"] == aid
                     and (_pendiente(c) or hecho and c.get("hecho") == hecho["id"])), None)
    if anterior:
        return anterior
    pendientes = sum(_pendiente(c) for c in d["casos"])
    if pendientes >= 16:
        return None
    coartadas = []
    if falsa:
        # Una coartada exige un testigo real de ambos presentes en ese instante.
        atacando = any(h["autor"] == aid and h["victima"] == did and h["hora"] == _ahora(p)
                       and h["mapa"] == J._escena(p) for h in d["hechos"])
        if not atacando:
            for q in [p.j] + list(J._personas(p))[:32]:
                if q is denunciante or q is acusado:
                    continue
                if _ve(p, q, acusado) and _ve(p, q, denunciante):
                    coartadas.append(_id(p, q))
                if len(coartadas) >= 12:
                    break
    c = dict(id=uuid.uuid4().hex, denunciante=did, nombre_denunciante=_nombre(p, denunciante),
        acusado=aid, nombre_acusado=_nombre(p, acusado), mapa=J._escena(p), hora=_ahora(p),
        estado="investigando", inventada=bool(falsa), hecho=hecho["id"] if hecho else None,
        coartadas=list(dict.fromkeys(coartadas)), declaraciones=[], tiempo=0., aviso_hasta=0.)
    d["casos"].append(c)
    if len(d["casos"]) > MAX_CASOS:
        for viejo in list(d["casos"]):
            if not _pendiente(viejo):
                d["casos"].remove(viejo)
                if len(d["casos"]) <= MAX_CASOS:
                    break
    p.sis.socorro.expediente(c)
    return c


def denunciar(p, ident, denunciante=None):
    denunciante = p.j if denunciante is None else denunciante
    if not J.local(p) or not J._actual(p, denunciante):
        return None
    h = next((h for h in _estado(p).get("hechos", []) if h["id"] == ident), None)
    if not h or _id(p, denunciante) not in h["testigos"] or _ahora(p)-h["hora"] > 1440:
        return None
    acusado = _resolver(p, h["autor"])
    if acusado is None or h["mapa"] != J._escena(p):
        return None
    return _crear(p, denunciante, acusado, h)


def inventar(p, acusado, denunciante=None):
    denunciante = p.j if denunciante is None else denunciante
    return _crear(p, denunciante, acusado, falsa=True)


def sospecha(p, q):
    if not J.local(p) or not J._actual(p, q):
        return 0
    ident = _id(p, q)
    return min(3, sum(_pendiente(c) and c["acusado"] == ident for c in _estado(p).get("casos", [])))


def _hecho(p, c):
    return next((h for h in _estado(p).get("hechos", []) if h["id"] == c.get("hecho")), None)


def registrar_detencion(p, ident, agente, acusado):
    c = _caso(p, ident)
    if (not J.local(p) or c is None or not _pendiente(c) or not J._actual(p, agente)
            or getattr(agente, "tipo", None) != "policia" or not J._actual(p, acusado)
            or _id(p, acusado) != c["acusado"] or c["mapa"] != J._escena(p)):
        return False
    previa = c.get("detencion")
    if previa is not None:
        return isinstance(previa, dict) and previa.get("agente") == _id(p, agente) and previa.get("acusado") == c["acusado"]
    c["detencion"] = dict(agente=_id(p, agente), nombre=agente.nombre,
                           acusado=c["acusado"], hora=_ahora(p), mapa=J._escena(p))
    return True


def _sancionar(p, c):
    if c.get("sancion_aplicada") or c.get("estado") != "falsa_demostrada":
        return
    denunciante = _resolver(p, c["denunciante"])
    if denunciante is None:
        return
    c["sancion_aplicada"] = True
    if denunciante is p.j:
        p.delito(2, tr("una denuncia falsa demostrada"), siempre=True)
    else:
        J.infraccion(p, denunciante, 2, "denuncia_falsa", "denuncia:"+c["id"])


def _resolver_caso(p, c, agente):
    if (not J.local(p) or _caso(p, c.get("id")) is not c or not _pendiente(c)
            or c["mapa"] != J._escena(p) or not _agente_valido(p, agente, c)):
        return False
    h = _hecho(p, c)
    acusado, denunciante = _resolver(p, c["acusado"]), _resolver(p, c["denunciante"])
    if h and set(c["declaraciones"]) & set(h["testigos"]):
        if acusado is None:
            return False
        if acusado is p.j:
            c["estado"] = "confirmada"
            if not h.get("aplicado"):
                p.delito(h["puntos"], h["tipo"], hecho_denunciado=h["id"])
            p.decir(tr("La investigación confirma un hecho real. La ley aplica sus consecuencias sin contar dos veces el mismo delito."))
        else:
            if not J.aplicar_hecho(p, acusado, h["puntos"], h["tipo"], h["evento"], h["victima"]):
                return False
            c["estado"] = "confirmada"
            p.decir(tr("La policía confirma la denuncia contra {nombre} con un testimonio del hecho real.").format(nombre=c["nombre_acusado"]))
        p.sis.socorro.expediente(c)
        return True
    if c["inventada"] and set(c["declaraciones"]) & set(c["coartadas"]):
        c["estado"] = "falsa_demostrada"
        p.sis.socorro.expediente(c)
        p.decir(tr("La coartada exculpa a {nombre}. La policía demuestra que la denuncia era inventada.").format(nombre=c["nombre_acusado"]))
        _sancionar(p, c)
        if c.get("detencion"):
            from . import justicia_npc_custodia as C
            C.revisar_detencion(p, c["id"], injusta=True)
        return True
    return False


def _declarar(p, c, agente):
    if (not J.local(p) or not _pendiente(c) or not _agente_valido(p, agente, c) or c["mapa"] != J._escena(p)
            or math.dist(A.posicion(p, agente), A.posicion(p)) > 3.
            or not J.linea_visible(p, agente, p.j)):
        return
    if "jugador" not in c["declaraciones"]:
        c["declaraciones"].append("jugador")
    _resolver_caso(p, c, agente)


def _preguntar(p, c, agente):
    def respuesta():
        p.app.cerrar(m)
        _declarar(p, c, agente)
    c["aviso_hasta"] = _ahora(p) + 10
    m = Menu(p.app, tr("La policía investiga una denuncia; todavía no es un delito probado."), [
        Opcion(tr("Dar mi versión y aportar los testigos disponibles"), respuesta,
               ayuda=tr("La policía contrasta declaraciones reales. Una acusación sin pruebas no añade delitos ni cambia quién causó un daño.")),
        Opcion(tr("No declarar ahora"), lambda: p.app.cerrar(m),
               ayuda=tr("La investigación queda pendiente. Guardar silencio no demuestra la acusación."))])
    p.app.abrir(m)


def agente(p, q, dt):
    from . import justicia_npc_custodia as C
    if dt <= 0 or not J.local(p) or not _agente_valido(p, q) or p.j.estrellas > 0:
        return False
    casos = [c for c in _estado(p).get("casos", []) if _pendiente(c) and c["mapa"] == J._escena(p)]
    for c in casos:
        arrestador = (c.get("detencion") or {}).get("agente")
        if arrestador == _id(p, q):
            continue                              # nadie revisa su propia detención
        if c.get("agente") == arrestador:
            c.pop("agente", None)
        asignado = _resolver(p, c.get("agente"))
        if asignado is not q and _agente_valido(p, asignado, c):
            continue
        decisiones = c.get("decisiones_detencion", {})
        decision = decisiones.get(_id(p, q)) if isinstance(decisiones, dict) else None
        esposando = isinstance(decision, dict) and decision.get("imprudente") and not decision.get("hecha")
        if esposando and C.considerar_detencion(p, _resolver(p, c["acusado"]), q, c["id"], dt):
            return True
        h = _hecho(p, c)
        ids = (h["testigos"] if h else c["coartadas"]) + [c["acusado"], c["denunciante"]]
        candidatos = [a for ident in dict.fromkeys(ids) if ident not in c["declaraciones"]
                      and (a := _resolver(p, ident)) is not None and J._despierto(p, a)
                      and math.dist(A.posicion(p, q), A.posicion(p, a)) < 45 and J.linea_visible(p, q, a)]
        if not candidatos:
            continue
        c["agente"] = _id(p, q)
        a = min(candidatos, key=lambda a: math.dist(A.posicion(p, q), A.posicion(p, a)))
        if not esposando and _id(p, a) == c["acusado"] and C.considerar_detencion(p, a, q, c["id"], dt):
            return True
        if math.dist(A.posicion(p, q), A.posicion(p, a)) > 2.7:
            c["tiempo"] = 0.
            p._andar_hacia(q, a.x, a.y, 3.2, dt)
            return True
        if a is p.j:
            if _ahora(p) >= c["aviso_hasta"] and p.app.pila[-1] is p:
                _preguntar(p, c, q)
            return True
        ident = _id(p, a)
        if c.get("entrevistado") != ident:
            c["entrevistado"], c["tiempo"] = ident, 0.
        c["tiempo"] += dt
        if c["tiempo"] >= 3.:
            c["tiempo"] = 0.
            c["declaraciones"].append(_id(p, a))
            _resolver_caso(p, c, q)
        return True
    return False


def paso(p, dt):
    if dt <= 0 or not J.local(p):
        return
    d = _estado(p)
    for c in d.get("casos", []):
        _sancionar(p, c)
        detencion = c.get("detencion")
        desde = detencion["hora"] if detencion else c["hora"]
        if _pendiente(c) and _ahora(p)-desde >= (2880 if detencion else 180):
            c["estado"] = "sin_pruebas"
            p.sis.socorro.expediente(c)
            if c.get("detencion"):
                from . import justicia_npc_custodia as C
                C.revisar_detencion(p, c["id"])
    p._denuncias_reloj = getattr(p, "_denuncias_reloj", 0.) + dt
    if p._denuncias_reloj < 30:
        return
    p._denuncias_reloj = 0.
    personas = list(J._personas(p))
    inicio = getattr(p, "_denuncias_cursor", 0) % max(1, len(personas))
    for i in range(min(8, len(personas))):
        q = personas[(inicio+i) % len(personas)]
        if not J._despierto(p, q) or J.sometido(p, q):
            continue
        historia = J._estado(q).get("agresores", {})
        ids = list(historia) if isinstance(historia, dict) else []
        if getattr(q, "provocado", False) and q.hostil:
            ids.append("jugador")
        for ident in ids:
            a = _resolver(p, ident)
            if a is None or not _ve(p, q, a):
                continue
            d = _estado(p, True)
            token = _id(p, q)
            if _ahora(p) < d["rencores"].get(token, -1):
                continue
            c = inventar(p, a, q)
            if c is not None:
                d["rencores"][token] = _ahora(p)+60
                while len(d["rencores"]) > 96:
                    del d["rencores"][next(iter(d["rencores"]))]
                p._denuncias_cursor = (inicio+i+1) % max(1, len(personas))
                return
    p._denuncias_cursor = (inicio+8) % max(1, len(personas))


def _anunciar(p, c):
    p.decir(tr("Denuncia registrada. La sospecha queda separada de los delitos probados.") if c else
            tr("Ahora no se puede registrar esa denuncia: falta la persona, el testimonio o espacio para otro caso."))


def opciones(p, cerrar=None):
    if not J.local(p):
        return []
    def presenciadas():
        filas = []
        for h in _estado(p).get("hechos", []):
            if ("jugador" in h["testigos"] and _ahora(p)-h["hora"] <= 1440
                    and not NE.interlocutor(p, _resolver(p, h["autor"]))):
                filas.append(Opcion(tr("Denunciar el hecho presenciado: {nombre}").format(nombre=h["nombre"]),
                                    lambda ident=h["id"]: _anunciar(p, denunciar(p, ident)),
                                    ayuda=tr("Comunica ese hecho real que presenciaste. La policía comprobará el testimonio y no contará dos veces el mismo delito.")))
        m = Menu(p.app, tr("Hechos presenciados"), filas or [Opcion(tr("No has presenciado un hecho denunciable reciente."))])
        p.app.abrir(m)
    def falsa():
        a = p.objetivo
        if not isinstance(a, Persona) or not J._actual(p, a) or NE.interlocutor(p, a):
            _anunciar(p, None)
            return
        def aceptar():
            p.app.cerrar(m)
            _anunciar(p, inventar(p, a))
        m = Menu(p.app, tr("Inventar una agresión de {nombre} que no ha ocurrido.").format(nombre=a.nombre), [
            Opcion(tr("Sí, presentar la acusación inventada"), aceptar,
                   ayuda=tr("Es una mentira deliberada, no un hecho de combate. Una coartada comprobada puede exculpar a la persona y convertirte en responsable de una denuncia falsa.")),
            Opcion(tr("No"), lambda: p.app.cerrar(m))])
        p.app.abrir(m)
    def expedientes():
        estados = {"investigando": tr("sin probar; en investigación"), "confirmada": tr("confirmada con testimonio"),
                   "falsa_demostrada": tr("falsedad demostrada; persona exculpada"), "sin_pruebas": tr("archivada sin pruebas")}
        filas = [Opcion(tr("{nombre}: {estado}.").format(nombre=c["nombre_acusado"], estado=estados[c["estado"]]),
                        ayuda=tr("Distingue sospechas pendientes, hechos confirmados, falsedades demostradas y casos archivados. No altera las causas reales de heridas o muertes."))
                 for c in reversed(_estado(p).get("casos", []))]
        p.app.abrir(Menu(p.app, tr("Estado de las denuncias"), filas or [Opcion(tr("No hay denuncias registradas."))]))
    return [Opcion(tr("Denunciar un hecho que presenciaste"), presenciadas,
                   ayuda=tr("Elige un hecho real de las últimas veinticuatro horas del juego. La denuncia conserva quién lo presenció y quién fue el autor.")),
            *([] if NE.interlocutor(p, p.objetivo) else [Opcion(tr("Acusar falsamente a la persona seleccionada con Q"), falsa,
                   ayuda=tr("Se pide confirmación. La acusación crea una investigación, nunca una condena automática; los testigos pueden demostrar la mentira."))]),
            Opcion(tr("Estado de las denuncias"), expedientes,
                   ayuda=tr("Distingue sospechas pendientes, hechos confirmados, falsedades demostradas y casos archivados. No altera las causas reales de heridas o muertes."))]
