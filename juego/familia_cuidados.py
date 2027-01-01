"""Familia persistente y cuidados funcionales en edificios reales.

Los nacimientos son decisiones familiares programadas, sin escenas íntimas.
Las matrículas corresponden a una persona, un centro y pagos reales. Los
menores no se convierten en fichas adultas ni se envían al diálogo libre IA.
"""
import copy
import math
import uuid

from .entidades import Persona
from .i18n import tr
from . import identidad_hablada as IH
from . import alimentos_infinitos as AI, alivio_actividades as AA, contactos_vivos as CV
from .menus import Menu, Opcion, EntradaTexto
from . import ciclo_vida, discapacidad
from . import ciclo_vida as C
from . import necesidades_npc
from . import necesidades_npc as N
from . import equipo_especial as E
from . import trucos_robo, equipo_especial, policia_personal
from . import sucesion_laboral, familia_origen, tiempo_juntos, nucleo_estado


TAG = "familia_cuidados"
PROGRAMAS = {
    "guarderia": {"nombre": tr("Guardería del centro cívico"), "precio": 12, "desde": 0, "hasta": 6, "horas": 8},
    "colegio": {"nombre": tr("Programa escolar de la biblioteca"), "precio": 8, "desde": 6, "hasta": 18, "horas": 6},
    "residencia": {"nombre": tr("Residencia y cuidados de mayores"), "precio": 45, "desde": 65, "hasta": 10000, "horas": 24},
}


def local(p):
    return not (getattr(p, "en_servidor", False) or getattr(p.app, "enlace", None)
                or p.online_activo() or p.es_anfitrion())


def _vida(p):
    return ciclo_vida.estado(p)


def registros(p):
    e = getattr(p.j, "ciclo_vida", None)
    return e.get("familia", {}) if local(p) and isinstance(e, dict) else {}


def _beneficiarios(p):
    """La residencia no crea hijos, parentescos ni derechos de herencia."""
    e = getattr(p.j, "ciclo_vida", None) or {}
    return {**registros(p), **(e.get("residentes", {}) if local(p) else {})}


def _vivo(f):
    return (isinstance(f, dict) and not f.get("muerto") and not f.get("desaparecido")
            and not f.get("cuerpo", {}).get("muerto") and not f.get("cuerpo", {}).get("desaparecido"))


def _edad(p, f):
    return ciclo_vida.edad(p, f["cuerpo"])


def programas(l):
    extra = l.get("familia_programas", [])
    if isinstance(extra, str):
        extra = [extra]
    out = [k for k in extra if k in PROGRAMAS] if isinstance(extra, (list, tuple)) else []
    if l.id == "centro_civico":
        out.append("guarderia")
    if l.id == "biblioteca":
        out.append("colegio")
    if l.tipo == "hospital":
        out.append("residencia")
    return list(dict.fromkeys(out))


def _aqui(p, l):
    mapa = getattr(p, "_necesidades_mapa_exterior", None) or p.mundo.id
    return (local(p) and p.lugares.get(l.id) is l and mapa == l.mapa
            and (getattr(p, "_local", None) is l or p.pos() and ((p.pos()[0]-l.x)**2+(p.pos()[1]-l.y)**2 <= 30**2)
                 or getattr(getattr(p, "_combate_interior", None), "l", None) is l))


def _hogar(p):
    for lid in [p.j.convive_casa] + list(p.j.propiedades):
        l = p.lugares.get(lid)
        if l is not None and l.tipo == "casa":
            return l
    return p.lugares.get("hospital") or next((l for l in p.lugares.values() if l.tipo == "hospital"), None)


def _crear(p, nombre, edad, lugar, padres, origen, *, ident=None, genero="h"):
    ident = ident or "familia:" + uuid.uuid4().hex
    existente = _vida(p)["familia"].get(ident)
    if isinstance(existente, dict):
        return existente
    f = {"id": ident, "nombre": nombre.strip()[:60], "apellido": p.j.apellido, "genero": genero if genero in ("h", "m") else "h",
         "padres": list(dict.fromkeys(padres)), "cuerpo": ciclo_vida.nuevo_cuerpo(p, edad=edad, ident=ident),
         "muerto": False, "origen": origen, "lugar": lugar.id, "mapa": lugar.mapa,
         "fisico": {"hambre": 0., "sed": 0., "sueno": 0., "suciedad": 0.},
         "salud": 100., "bienestar": 50., "educacion": 0., "cuidado": None}
    _vida(p)["familia"][ident] = f
    if origen == "nacimiento":
        discapacidad.nacer(p, f["cuerpo"])
    entrando_mapa(p)
    return f


def _pareja(p):
    if not local(p) or not ciclo_vida.adulto(p):
        return None
    pid = p.j.pareja
    social = ciclo_vida.social(p, pid) if pid else None
    r = p.j.relaciones.get(pid, {})
    if (_vivo(social) and ciclo_vida.adulto(p, social["cuerpo"]) and r.get("estado") == "pareja"
            and float(r.get("afinidad", 0)) >= 70):
        return social
    return None


def esperar_nacimiento(p, l, nombre, *, ident=None, genero=None):
    """Consentimiento de la pareja actual y un único embarazo programado."""
    if not local(p):
        return False
    otro = _pareja(p)
    e = _vida(p)
    if not _aqui(p, l) or l.tipo != "hospital" or not otro or not nombre.strip() or any(
            not x.get("terminado") for x in e.get("nacimientos", [])):
        return False
    e.setdefault("nacimientos", []).append({"id": uuid.uuid4().hex, "nombre": nombre.strip()[:60],
        "padres": [e["jugador"]["id"], otro["id"]], "pareja": p.j.pareja, "consentido": True,
        "lugar": l.id, "vence": float(e["tiempo_edad"]) + 270., "terminado": False,
        "ident": ident, "genero": genero})
    return True


def adoptar(p, l, nombre):
    if not _aqui(p, l) or l.tipo != "hospital" or not ciclo_vida.adulto(p) or not nombre.strip():
        return None
    # Es una nueva persona adoptada, declarado en la confirmación; no se
    # cambia de dueño ni se duplica un niño ya registrado en esta partida.
    return _crear(p, nombre, 5, l, [_vida(p)["jugador"]["id"]], "adopcion")


def _personal(p, l):
    d = _vida(p).setdefault("personal_cuidados", {})
    if l.id not in d:
        ident = "cuidador:" + uuid.uuid4().hex
        d[l.id] = {"id": ident, "nombre": tr("Profesional de cuidados de {local}").format(local=l.nombre),
            "lugar": l.id, "mapa": l.mapa, "cuerpo": ciclo_vida.nuevo_cuerpo(p, edad=35, ident=ident),
            "salud": 100., "muerto": False, "calidad": 75., "fisico": {}, "suministros": 0,
            "ingresos": 0, "consumidos": 0}
    return d[l.id]


def inscribir(p, ident, l, programa):
    f = _beneficiarios(p).get(ident)
    pr = PROGRAMAS.get(programa)
    if (not _aqui(p, l) or not _vivo(f) or pr is None or programa not in programas(l)
            or not pr["desde"] <= _edad(p, f) < pr["hasta"] or f.get("cuidado")
            or f.get("traslado") or f.get("lugar") != l.id or f.get("jugador")):
        return False
    personal = _personal(p, l)
    if not _vivo(personal) or not p.pagar(pr["precio"]):
        return False
    personal["ingresos"] += pr["precio"]
    personal["suministros"] += 1
    f.update(lugar=l.id, mapa=l.mapa, cuidado={"programa": programa, "lugar": l.id, "pagado": p.dia,
        "ultimo": p.dia, "restante": float(pr["horas"] * 60), "atendido": 0, "pendiente_pago": False})
    cambiar_mapa(p)
    entrando_mapa(p)
    return True


def recoger(p, ident, l):
    f = _beneficiarios(p).get(ident)
    if not _aqui(p, l) or not _vivo(f) or f.get("lugar") != l.id:
        return False
    # Finalizar la matrícula no transporta a nadie. El traslado es una
    # decisión separada con un trayecto y tiempo del mundo guardados.
    f["cuidado"] = None
    return True


def traslado(p, ident, destino):
    """Servicio acompañado: ruta real, pago finito y avance con el reloj."""
    f = _beneficiarios(p).get(ident)
    origen = p.lugares.get(f.get("lugar")) if f else None
    if (not _aqui(p, destino) or not _vivo(f) or f.get("jugador") or f.get("traslado")
            or f.get("cuidado") or origen is None or origen is destino
            or origen.mapa != destino.mapa or origen.mapa != p.mundo.id):
        return False
    ruta = p.mundo.ruta(origen.x, origen.y, destino.x, destino.y)
    if not ruta:
        return False
    ruta = [[float(x), float(y)] for x, y in ruta]
    if math.hypot(ruta[-1][0]-destino.x, ruta[-1][1]-destino.y) > .1:
        ruta.append([destino.x, destino.y])
    xy, metros = (origen.x, origen.y), 0.
    for punto in ruta:
        metros += math.dist(xy, punto)
        xy = punto
    precio = 5 + math.ceil(metros / 1000.)
    if not p.pagar(precio):
        return False
    guardar(p)
    f["traslado"] = {"origen": origen.id, "destino": destino.id, "mapa": origen.mapa,
        "x": float(origen.x), "y": float(origen.y), "ruta": ruta, "precio": precio, "metros": metros}
    for q, r in getattr(p, "_familia_actores", {}).items():
        if r is f:
            q.necesidades_lugar = q.necesidades_mapa = None
            q.x, q.y = origen.x, origen.y
    return True


def _trasladar(p, f, minutos):
    if _incapacitado(p, f):
        return
    t = f["traslado"]
    restante = max(0., minutos) * 60. * 1.2
    while t["ruta"] and restante > 0:
        x, y = t["ruta"][0]
        distancia = math.hypot(x-t["x"], y-t["y"])
        if distancia <= restante:
            t["x"], t["y"] = x, y
            restante -= distancia
            t["ruta"].pop(0)
        else:
            t["x"] += (x-t["x"]) * restante / distancia
            t["y"] += (y-t["y"]) * restante / distancia
            restante = 0
    q = next((q for q, r in getattr(p, "_familia_actores", {}).items() if r is f), None)
    if q is not None:
        q.x, q.y = t["x"], t["y"]
    if not t["ruta"]:
        l = p.lugares.get(t["destino"])
        if l is not None and l.mapa == t["mapa"]:
            f.update(lugar=l.id, mapa=l.mapa)
            if q is not None:
                q.necesidades_lugar, q.necesidades_mapa = l.id, l.mapa
        f.pop("traslado", None)


def _incapacitado(p, f):
    q = next((q for q, r in getattr(p, "_familia_actores", {}).items() if r is f), None)
    if q is not None:
        return E.incapacitado(p, q)
    e = f.get("fisico", {}).get("equipo_especial", {}) or {}
    return isinstance(e, dict) and max(E._num(e.get("dormido")), E._num(e.get("aturdido"))) > 0


def bienestar(f):
    """Los cuidados y la ficha familiar comparten el valor mayor de las partidas anteriores."""
    cuidados = f.get("cuerpo", {}).get("cuidados_personales")
    previo = C._num(cuidados.get("bienestar")) if isinstance(cuidados, dict) else 0.
    return min(100., max(0., C._num(f.get("bienestar"), 50.), previo))


def mejorar_bienestar(f, puntos):
    antes = bienestar(f)
    cuerpo = f["cuerpo"]
    if not isinstance(cuerpo.get("cuidados_personales"), dict):
        cuerpo["cuidados_personales"] = {}
    f["bienestar"] = cuerpo["cuidados_personales"]["bienestar"] = min(100., antes + max(0., puntos))
    return f["bienestar"] > antes


def _cuidar(p, f, personal, minutos):
    cuidado = f["cuidado"]
    if (cuidado.get("pendiente_pago") or cuidado["restante"] <= 0 or not _vivo(personal)
            or _incapacitado(p, personal) or _incapacitado(p, f)):
        return
    q = next((q for q, r in getattr(p, "_familia_actores", {}).items() if r is personal), None)
    salud = q.salud if q is not None else personal.get("salud", 100.)
    calidad = max(0., min(100., personal.get("calidad", 75.) * max(0., salud) / 100.))
    if calidad <= 0:
        return
    cuidado["restante"] = max(0., cuidado["restante"] - minutos)
    if cuidado["restante"] > 0 or personal["suministros"] < 1:
        return
    personal["suministros"] -= 1
    personal["consumidos"] += 1
    cuidado["atendido"] += 1
    fisico = f.setdefault("fisico", {})
    familiar = next((q for q, r in getattr(p, "_familia_actores", {}).items() if r is f), None)
    for k in ("hambre", "sed", "sueno", "suciedad"):
        actual = getattr(familiar, k, fisico.get(k, 0))
        fisico[k] = max(0., float(actual) - calidad)
    mejorar_bienestar(f, calidad / 10.)
    if cuidado["programa"] == "colegio":
        f["educacion"] = min(100., f.get("educacion", 0.) + calidad / 100.)
    for q, r in getattr(p, "_familia_actores", {}).items():
        if r is f:
            for k in ("hambre", "sed", "sueno", "suciedad"):
                setattr(q, k, fisico[k])


def avanzar(p, minutos):
    """Minutos del reloj del mundo: detenerlo también detiene los cuidados."""
    if not local(p) or minutos <= 0:
        return
    for f in _beneficiarios(p).values():
        if _vivo(f) and not f.get("jugador") and f.get("traslado"):
            _trasladar(p, f, minutos)
            continue
        c = f.get("cuidado")
        if _vivo(f) and c:
            personal = _vida(p).get("personal_cuidados", {}).get(c["lugar"])
            if personal:
                _cuidar(p, f, personal, minutos)


def dia(p):
    if not local(p) or not getattr(p.j, "ciclo_vida", None):
        return
    e = _vida(p)
    for n in e.get("nacimientos", []):
        if n.get("terminado") or float(e["tiempo_edad"]) < n["vence"]:
            continue
        otro = ciclo_vida.social(p, n["pareja"])
        l = p.lugares.get(n["lugar"])
        n["terminado"] = True
        if l is None or not _vivo(otro) or e["jugador"].get("muerto"):
            n["cancelado"] = True
            continue
        f = _crear(p, n["nombre"], 0, l, n["padres"], "nacimiento",
                   ident=n.get("ident"), genero=n.get("genero") or "h")
        n["hijo"] = f["id"]
        p.decir(tr("Ha nacido {nombre}. Está con el personal de {local}; puedes visitar y organizar sus cuidados.").format(nombre=f["nombre"], local=l.nombre), True)
    for f in _beneficiarios(p).values():
        c = f.get("cuidado")
        if not _vivo(f) or not c or p.dia <= c["ultimo"]:
            continue
        c["ultimo"] = p.dia
        pr = PROGRAMAS[c["programa"]]
        if not pr["desde"] <= _edad(p, f) < pr["hasta"]:
            c["pendiente_pago"] = True
            continue
        personal = e.get("personal_cuidados", {}).get(c["lugar"])
        if not _vivo(personal) or not p.pagar(pr["precio"]):
            c["pendiente_pago"] = True
            continue
        personal["ingresos"] += pr["precio"]
        personal["suministros"] += 1
        c.update(pagado=p.dia, restante=float(pr["horas"] * 60), pendiente_pago=False)


def _todos(p):
    e = getattr(p.j, "ciclo_vida", None) or {}
    return list(_beneficiarios(p).values()) + list(e.get("personal_cuidados", {}).values())


def guardar(p):
    if not local(p):
        return
    for q, f in list(getattr(p, "_familia_actores", {}).items()):
        if q.muerto and not f.get("cuerpo", {}).get("muerto"):
            baja(p, q, f.get("causa_jugador", False))
        fisico = necesidades_npc.guardar_persona(q)
        fisico.pop("ciclo_vida", None)
        f.update(fisico=fisico, salud=max(0., q.salud), arma=q.arma,
                 muerto=bool(q.muerto) or f.get("muerto", False))
        if f.get("origen") == "residencia_voluntaria" and isinstance(getattr(q, "ficha", None), dict):
            f["ficha"] = copy.deepcopy(q.ficha)
        # La identidad del cuerpo nunca se sustituye por una copia del NPC.
        q.ciclo_vida = f["cuerpo"]


def cambiar_mapa(p):
    guardar(p)
    cargar(p)


def cargar(p):
    for q in getattr(p, "_familia_actores", {}):
        if q in p.personas:
            p.personas.remove(q)
        if getattr(p, "objetivo", None) is q:
            p.objetivo = None
    p._familia_actores = {}
    familia_origen.preparar(p)


def entrando_mapa(p):
    if not local(p):
        cargar(p)
        return
    familia_origen.preparar(p)
    runtime = getattr(p, "_familia_actores", {})
    for f in _todos(p):
        l = p.lugares.get(f.get("lugar"))
        if not _vivo(f) or f.get("jugador") or l is None or l.mapa != p.mundo.id or any(r is f for r in runtime.values()):
            continue
        q = Persona("civil", l.x, l.y, f["nombre"])
        q.tag, q.estado = TAG, "quieto"
        setattr(q, "_residente_id" if f.get("origen") == "residencia_voluntaria" else "_familia_id", f["id"])
        necesidades_npc.cargar_persona(q, f.get("fisico"))
        q.necesidades_lugar, q.necesidades_mapa = l.id, l.mapa
        if f.get("traslado"):
            q.x, q.y = f["traslado"]["x"], f["traslado"]["y"]
            q.necesidades_lugar = q.necesidades_mapa = None
        q.salud, q.ciclo_vida = float(f.get("salud", 100)), f["cuerpo"]
        q.arma = f.get("arma")
        q.apellido, q.genero = f.get("apellido", ""), f.get("genero", "h")
        if isinstance(f.get("ficha"), dict):
            q.ficha = copy.deepcopy(f["ficha"])
        p.personas.append(q)
        runtime[q] = f
    p._familia_actores = runtime


def baja(p, q, causa_jugador, autor=None):
    if not local(p) or not q.muerto:
        return False
    f = getattr(p, "_familia_actores", {}).get(q)
    if not f or q.ciclo_vida is not f["cuerpo"] or f.get("muerto") and f["cuerpo"].get("muerto"):
        return False
    f.update(muerto=True, salud=0., causa_jugador=bool(causa_jugador), dia_muerte=p.dia)
    f["cuerpo"]["muerto"] = True
    herencias = getattr(getattr(p, "sis", None), "herencias_hogares", None)
    if herencias is not None:
        herencias.fallecimiento(f["cuerpo"])
    return True


def protegido(p, q):
    """Familia o menor real: nunca una identidad adulta aleatoria."""
    if getattr(q, "_familia_id", None):
        return True
    pid = getattr(q, "_vida_social_id", None) or (getattr(q, "ficha", None) or {}).get("contacto_id")
    if pid and not social_vivo(p, pid):
        return True
    cuerpo = getattr(q, "ciclo_vida", None)
    if isinstance(cuerpo, dict):
        return not ciclo_vida.adulto(p, cuerpo)
    return False


def romance_permitido(p, q):
    return not protegido(p, q) and not q.muerto and jugador_adulto(p)


def jugador_adulto(p):
    return not local(p) or not getattr(p.j, "ciclo_vida", None) or ciclo_vida.adulto(p)


def social_vivo(p, ident):
    """Consulta la identidad del catálogo, sin crear otra ni resucitarla."""
    ficha = next((f for f in p.dato_adulto("personas") if f.get("id") == ident), None)
    # El editor actual exige edad, pero el cargador acepta catálogos adultos
    # antiguos sin ese campo. Coincide con el valor adulto 30 de ciclo_vida.
    edad = ficha.get("edad", 30) if ficha is not None else None
    if ficha is None or not isinstance(edad, (int, float)) or not math.isfinite(edad) or edad < 18:
        return False
    if not local(p):
        return True
    if not getattr(p.j, "ciclo_vida", None) and not ciclo_vida.activo(p):
        return True
    social = ciclo_vida.social(p, ident)
    return _vivo(social) and ciclo_vida.adulto(p, social["cuerpo"])


def resumen(p, f):
    nombre = familia_origen.nombre(f)
    if f.get("parentesco") and not familia_origen.sin_parentesco(p, f):
        ficha = familia_origen.ficha(p, f)
        if ficha.get("nombre_rol") and ficha.get("nombre"):
            nombre = f"{nombre} ({ficha['nombre']})"
    texto = tr("{nombre}, {edad} años. Bienestar {bienestar}; educación {educacion}.").format(
        nombre=nombre, edad=int(_edad(p, f)), bienestar=int(bienestar(f)), educacion=int(f.get("educacion", 0)))
    if "confianza" in f:
        linea = tr("Confianza: {n} de 100.") if familia_origen.sin_parentesco(p, f) else tr("Confianza familiar: {n} de 100.")
        texto += " " + linea.format(n=int(f["confianza"]))
    return texto


def disponible(p, q):
    """Oferta a una persona presente y libre, nunca a través de una pared."""
    a = getattr(q, "necesidades_npc", {}) or {}
    if (not local(p) or not N.humano(q) or q not in p.personas
            or p.j.veh is not None and not (p.truco_en_vehiculo_al_sitio() and
                (getattr(p, "_combate_interior", None) or getattr(p, "_local", None)))
            or p.j.salud <= 0 or (getattr(p.j, "ciclo_vida", None) or {}).get("muerte_pendiente")
            or N.oculto(p, q) or q.dist(*p.pos()) > 5 or trucos_robo.portador(p, q) is not None
            or getattr(q, "mapa", p.mundo.id) != p.mundo.id or q.hostil
            or q.estado in ("ataca", "huye", "sigue") or getattr(q, "t_gas", 0) > 0
            or getattr(q, "dormido", False) or getattr(q, "inconsciente", False)
            or equipo_especial.incapacitado(p, q) or equipo_especial.incapacitado(p, p.j)
            or getattr(q, "deportivo", False) or getattr(q, "acecha", False)
            or getattr(q, "puesto", None) is not None
            or policia_personal.en_servicio(p, q) and p.j.estrellas and not nucleo_estado.interlocutor(p, q)
            or getattr(q, "_tr_conflictos_objetivo", None) is not None
            or a.get("fase") == "cuidado" and a.get("oferta", {}).get("accion") in ("dormir", "descansar")
            or (getattr(q, "ciclo_vida", None) or {}).get("muerto")):
        return False
    if q.tag not in (None, TAG):
        if not sucesion_laboral.jefe_propio(p, q):
            return False
    ficha = getattr(q, "ficha", None) or {}
    return float(ficha.get("confianza", 0)) >= 0 and not ficha.get("ofendido")


def _progreso(p, q):
    _vida(p)  # Solo una acción/consulta explícita crea el cuerpo guardado.
    c = C.cuerpo(p, q)
    if not isinstance(c.get("cuidados_personales"), dict):
        c["cuidados_personales"] = {}
    r = c["cuidados_personales"]
    if not isinstance(r.get("dias"), dict):
        r["dias"] = {}
    f = getattr(p, "_familia_actores", {}).get(q)
    if f is not None:
        r["bienestar"] = bienestar(f)
    for k, defecto in (("bienestar", 50.), ("educacion", 0.)):
        r[k] = min(100., max(0., C._num(r.get(k), defecto)))
    return r


def _beneficio(p, q, accion, dia):
    r = _progreso(p, q)
    if r["dias"].get(accion) == dia:
        return
    r["dias"][accion] = dia
    r["bienestar"] = min(100., r.get("bienestar", 50.) + (5 if accion == "alimentar" else 8))
    if accion == "aprender":
        r["educacion"] = min(100., r.get("educacion", 0.) + 2)
    f = getattr(p, "_familia_actores", {}).get(q)
    if f is not None:
        f["bienestar"] = r["bienestar"]
        if accion == "aprender":
            f["educacion"] = max(f.get("educacion", 0.), r["educacion"])


def actividad(p, q, accion):
    if accion not in ("jugar", "aprender") or not disponible(p, q):
        return False
    edad = C.edad(p, q)
    if accion == "aprender" and edad < 3:
        return False
    r, dia = _progreso(p, q), p.dia
    if r["dias"].get(accion) == dia:
        return False
    # Reserva antes del salto del reloj: una segunda pulsación no duplica la sesión.
    r["dias"][accion] = dia
    alivio = AA.preparar(p)
    tiempo_juntos.pasar_minutos(p, q, 20 if accion == "jugar" else 30)
    if not disponible(p, q):
        return False
    r["dias"].pop(accion, None)
    _beneficio(p, q, accion, dia)
    AA.terminar(p, alivio)
    return True


def _apetece(q, info):
    return ((q.hambre >= 15 and info.get("hambre", 0) > 0)
            or (q.sed >= 15 and info.get("sed", 0) > 0))


def _consumir(p, q, info, minutos):
    dia = p.dia
    alivio = AA.preparar(p)
    comida = AA._estres().preparar_alivio(p, q)
    tiempo_juntos.pasar_minutos(p, q, minutos)
    if not disponible(p, q):
        return False  # El tiempo puede terminar una vida; no se revive ni se cura a distancia.
    q.hambre = max(0., q.hambre - max(0., float(info.get("hambre", 0))))
    q.sed = max(0., q.sed - max(0., float(info.get("sed", 0))))
    _beneficio(p, q, "alimentar", dia)
    AA.terminar(p, alivio)
    AA._estres().aliviar_actividad(p, comida)
    p.mez.sonar("comer" if info.get("hambre", 0) else "beber", cat="interfaz")
    return True


def alimentar(p, q, lote):
    if not disponible(p, q) or not any(x is lote for x in p.j.encima):
        return False
    info = p.lote_info(lote)
    if (not info or not info["comestible"] or lote.get("comida_alterada") or int(lote.get("n", 0)) < 1
            or int(lote.get("cad") or 0) and p.dia > int(lote["cad"])
            or not _apetece(q, info)):
        return False
    _progreso(p, q)
    AI.gastar(p, p.j.encima, lote)
    return _consumir(p, q, info, 10)


def _ofertas_para(p, q):
    escena = getattr(p, "_combate_interior", None)
    lugares = [escena.l] if escena and hasattr(q, "_interior_pos_original") else p.mundo.lugares.values()
    for l in lugares:
        if not _aqui(p, l) or not N._abierto(p, l):
            continue
        for necesidad in ("hambre", "sed"):
            for o in N._ofertas(p, l, necesidad):
                # Solo comida real de carta/tienda; no se cobra por ayuda pública.
                if o.get("accion") == "comer" and not o.get("socorro") and _apetece(q, o):
                    yield l, o


def invitar_comida(p, q, l, oferta):
    if not disponible(p, q):
        return False
    clave = lambda o: (o.get("producto"), o.get("carta_indice"), o.get("nombre"))
    actual = next((o for lugar, o in _ofertas_para(p, q) if lugar is l and clave(o) == clave(oferta)), None)
    if actual is None or not p.pagar(actual["precio"]):
        return False
    _progreso(p, q)
    return _consumir(p, q, actual, actual["minutos"])


def residencia_voluntaria(p, q, l):
    """Acuerdo de un civil mayor en el centro real, sin trasladar ni emparentar."""
    if (not disponible(p, q) or q.tipo != "civil" or q.tag is not None
            or getattr(q, "de_banda", False) or getattr(q, "_vida_social_id", None)
            or (getattr(q, "ficha", {}) or {}).get("contacto_id")
            or float((getattr(q, "ficha", {}) or {}).get("confianza", 0)) < 15
            or C.edad(p, q) < 65 or not _aqui(p, l) or "residencia" not in programas(l)
            or not N._abierto(p, l) or getattr(q, "puesto", None) is not None):
        return False
    e, cuerpo = _vida(p), C.cuerpo(p, q)
    residentes = e.setdefault("residentes", {})
    if cuerpo["id"] in residentes:
        return False
    personal, pr = _personal(p, l), PROGRAMAS["residencia"]
    if not _vivo(personal) or not p.pagar(pr["precio"]):
        return False
    fisico = N.guardar_persona(q)
    fisico.pop("ciclo_vida", None)
    r = {"id": cuerpo["id"], "nombre": q.nombre, "apellido": getattr(q, "apellido", ""),
         "genero": getattr(q, "genero", "h"), "cuerpo": cuerpo, "muerto": False,
         "origen": "residencia_voluntaria", "consentido": True, "lugar": l.id, "mapa": l.mapa,
         "fisico": fisico, "ficha": copy.deepcopy(getattr(q, "ficha", None)), "salud": q.salud, "arma": q.arma,
         "cuidado": {"programa": "residencia", "lugar": l.id, "pagado": p.dia, "ultimo": p.dia,
                     "restante": float(pr["horas"] * 60), "atendido": 0, "pendiente_pago": False}}
    residentes[cuerpo["id"]] = r
    personal["ingresos"] += pr["precio"]
    personal["suministros"] += 1
    q.tag, q._residente_id = TAG, cuerpo["id"]
    q.necesidades_npc = {}
    q.necesidades_lugar, q.necesidades_mapa = l.id, l.mapa
    runtime = getattr(p, "_familia_actores", {})
    runtime[q] = r
    p._familia_actores = runtime
    return True


def _en_sitio(p, q, escena, accion):
    if escena is not None:
        if escena is not getattr(p, "_combate_interior", None) or escena.terminada or escena not in p.app.pila or q not in escena.gente:
            return False
        with escena.contexto():
            resultado = accion()
        # El profesional se incorpora al mundo exterior, nunca al recinto temporal.
        entrando_mapa(p)
        return resultado
    if getattr(p, "_combate_interior", None) is not None:
        return False
    return accion()


def opciones_persona(p, q):
    if not disponible(p, q):
        return []
    escena = getattr(p, "_combate_interior", None)
    return [Opcion(tr("Cuidados"), lambda: _en_sitio(p, q, escena, lambda: menu_cuidados(p, q)),
        ayuda=tr("Ofrece comida real, juegos o ayuda para aprender a esta persona cercana, despierta y dispuesta. Los cuidados llevan tiempo; los beneficios de cada actividad se guardan una vez por persona y día. No crea parentescos."))]


def menu_cuidados(p, q):
    if not disponible(p, q):
        return False
    escena = getattr(p, "_combate_interior", None)
    def hacer(accion):
        ok = _en_sitio(p, q, escena, accion)
        p.decir(tr("El cuidado ha terminado.") if ok else tr("Ahora no acepta o no necesita ese cuidado, ya lo hiciste hoy o han cambiado las condiciones."), True)
        m.refrescar(False)
    def opciones():
        if not disponible(p, q):
            return [Opcion(tr("Esta persona ya no está disponible para cuidados"), ayuda=tr("Acércate a una persona viva, despierta, dispuesta y fuera de combate, en el mismo lugar."))]
        edad, r = C.edad(p, q), _progreso(p, q)
        ops = [Opcion(tr("Bienestar {bienestar}; aprendizaje {educacion}.").format(bienestar=int(r["bienestar"]), educacion=int(r["educacion"])),
            ayuda=tr("Progreso de esta persona. Compartir comida, juegos y aprendizaje no cambia sus parentescos ni te entrega su dinero.")),
            Opcion(tr("Jugar y compartir tiempo: 20 minutos"), lambda: hacer(lambda: actividad(p, q, "jugar")),
                ayuda=tr("Juego sensorial con bebés, juegos infantiles con menores o juegos de mesa y memoria con adultos y mayores. Una sesión beneficiosa por persona y día."))]
        if edad >= 3:
            ops.append(Opcion(tr("Ayudar a aprender: 30 minutos"), lambda: hacer(lambda: actividad(p, q, "aprender")),
                ayuda=tr("Lectura y tareas apropiadas para menores; lectura y práctica de conocimientos para adultos y mayores. Mejora su aprendizaje una vez al día; no concede títulos ni aprueba exámenes.")))
        for lote in list(p.encima()):
            info = p.lote_info(lote)
            if (info and info["comestible"] and _apetece(q, info) and not lote.get("comida_alterada")
                    and (not lote.get("cad") or p.dia <= lote["cad"])):
                ops.append(Opcion(tr("Compartir una unidad de {comida}").format(comida=info["nombre"]),
                    lambda lote=lote: hacer(lambda: alimentar(p, q, lote)),
                    ayuda=tr("Consume una unidad real de lo que llevas y diez minutos. Solo si tiene hambre o sed; reduce esas necesidades, sin duplicar comida ni alimentar al jugador.")))
        vistos = set()
        for l, o in _ofertas_para(p, q):
            clave = (l.id, o.get("producto"), o.get("carta_indice"), o.get("nombre"))
            if clave in vistos:
                continue
            vistos.add(clave)
            ops.append(Opcion(tr("Invitar a {comida} en {local}: {euros} euros").format(comida=o["nombre"], local=l.nombre, euros=o["precio"]),
                lambda l=l, o=o: hacer(lambda: invitar_comida(p, q, l, o)),
                ayuda=tr("Paga la comida del establecimiento real junto al que estáis. Revisa al comprar su horario, existencias y precio; la persona tarda en consumirla.")))
        if edad >= 65 and q.tipo == "civil" and q.tag is None:
            for l in p.lugares.values():
                if "residencia" in programas(l) and _aqui(p, l):
                    ops.append(Opcion(tr("Proponer residencia voluntaria en {local}: {euros} euros diarios").format(local=l.nombre, euros=PROGRAMAS["residencia"]["precio"]),
                        lambda l=l: hacer(lambda: residencia_voluntaria(p, q, l)),
                        ayuda=tr("Solo un civil mayor disponible, con al menos 15 de confianza y ya presente en este centro. Patrocinas cuidados diarios con personal y suministros reales; no pasa a ser familiar ni heredero. No traslada a personas de otro lugar.")))
        return ops
    m = Menu(p.app, tr("Cuidados de {nombre}").format(nombre=IH.describir(q.nombre, IH.genero(q))), lambda: _en_sitio(p, q, escena, opciones) or [])
    p.app.abrir(m)
    return True


def _pareja_familiar_presente(p):
    """Comprueba dos padres canónicos y su vínculo mutuo, sin inventar pareja."""
    e = getattr(p.j, "ciclo_vida", None) or {}
    if (not local(p) or getattr(p.app, "partida", None) is not p or p.j.salud <= 0
            or e.get("muerte_pendiente") or e.get("jugador", {}).get("muerto")
            or p.j.veh is not None and not p.truco_en_vehiculo_al_sitio()):
        return None
    ids = e.get("jugador", {}).get("padres", [])
    if len(ids) != 2 or ids[0] == ids[1]:
        return None
    familia = e.get("familia", {})
    padres = [familia.get(ident) for ident in ids]
    if not all(_vivo(f) and C.adulto(p, f["cuerpo"]) and not familia_origen.sin_parentesco(p, f) for f in padres):
        return None
    a, b = padres
    for f, otro in ((a, b), (b, a)):
        relacion = f.get("pareja_familiar", {})
        if (relacion.get("id") != otro["id"] or relacion.get("estado") != "pareja"
                or relacion.get("consentida") is not True or f.get("traslado") or f.get("cuidado")
                or f.get("salud", 100) <= 0 or f["cuerpo"].get("agonia")):
            return None
    l = p.lugares.get(a.get("lugar"))
    if (l is None or l.tipo != "casa" or b.get("lugar") != l.id or a.get("mapa") != l.mapa
            or b.get("mapa") != l.mapa or not _aqui(p, l)):
        return None
    infancia = getattr(getattr(p.sis, "infancia", None), "datos", {})
    if infancia.get("fase") in ("infancia", "transicion"):
        if infancia.get("hogar") != l.id or infancia.get("avance") or p.mundo.id != l.mapa:
            return None
    else:
        actores = getattr(p, "_familia_actores", {})
        for f in padres:
            q = next((q for q, registro in actores.items() if registro is f), None)
            if (q is None or q.ciclo_vida is not f["cuerpo"] or q.necesidades_lugar != l.id
                    or not disponible(p, q)):
                return None
    ficha = next((f for f in p.datos.get("infancia_familia", [])
                  if f.get("id") == a.get("parentesco") and f.get("afecto_texto")), None)
    if ficha is None:
        return None
    return e, ficha


def compartir_familia(p, jugador):
    """Un instante de cariño entre los padres, con beneficio diario guardado."""
    pareja = _pareja_familiar_presente(p) if p.j is jugador else None
    if pareja is None:
        p.decir(tr("Ahora no podéis compartir este momento familiar."), True)
        return False
    e, ficha = pareja
    if e.get("afecto_familiar_dia") == p.dia:
        p.decir(tr("Ya compartiste este momento familiar hoy. Puedes volver otro día."), True)
        return False
    e["afecto_familiar_dia"] = p.dia
    p.cambiar_animo(min(3., max(0., C._num(ficha.get("afecto_animo"), 0.))))
    p.decir(tr(ficha["afecto_texto"]), True)
    return True


def opciones_afecto(p):
    if _pareja_familiar_presente(p) is None:
        return []
    jugador, escena = p.j, getattr(p, "_combate_interior", None)
    ids = (getattr(p.j, "ciclo_vida", None) or {}).get("jugador", {}).get("padres", [])
    q = next((q for q, f in getattr(p, "_familia_actores", {}).items() if f["id"] in ids), None)
    return [Opcion(tr("Compartir un momento con tu familia"),
        lambda: _en_sitio(p, q, escena, lambda: compartir_familia(p, jugador)),
        ayuda=tr("Comparte un momento tranquilo en casa con tus padres. Solo si ambos viven, son adultos, siguen siendo pareja y están presentes y dispuestos. Mejora un poco tu ánimo una vez por día de calendario."))]


def menu_persona(p, q, visita=None):
    f = getattr(p, "_familia_actores", {}).get(q)
    if q.muerto or (f is not None and not _vivo(f)):
        p.decir(tr("Esta persona ha fallecido."), True)
        return
    texto = resumen(p, f) if f else tr("Esta persona necesita una conversación apropiada para su edad.")
    sin_titulo = familia_origen.sin_parentesco(p, f)
    m = Menu(p.app, texto, [Opcion(tr("Saludar y preguntar cómo se encuentra"), lambda: p.decir(texto, True),
        ayuda=tr("Persona cercana") if sin_titulo else tr("Una conversación familiar de cuidados, sin citas, escenas íntimas ni diálogo adulto con IA.")),
        Opcion(tr("Personas cercanas") if sin_titulo else tr("Ver familia y cuidados"), lambda: menu(p),
               ayuda=tr("Consulta su ubicación y sus cuidados.") if sin_titulo else tr("Revisa los familiares reales, dónde están y sus cuidados."))]
        + tiempo_juntos.con_persona(p, lambda: m, q, visita=visita) + opciones_afecto(p) + opciones_persona(p, q))
    p.app.abrir(m)


def texto_hijos(p, pid):
    if not local(p) or not registros(p):
        return tr("No tenéis hijos.")
    otro = ciclo_vida.social(p, pid)
    ids = {_vida(p)["jugador"]["id"], otro["id"] if otro else ""}
    hijos = [f for f in registros(p).values() if ids <= set(f.get("padres", []))
             and not familia_origen.sin_parentesco(p, f)]
    return tr("Vuestros hijos registrados son: {nombres}.").format(nombres=", ".join(f["nombre"] for f in hijos)) if hijos else tr("No tenéis hijos.")


def menu(p):
    if not local(p):
        return
    _vida(p)                    # abrir explícitamente Familia sí crea el estado
    ops = []
    def localizar(f):
        if not any(actual is f for actual in _beneficiarios(p).values()) or not CV.disponible(p, f):
            return
        lugar = p.lugares.get(f.get("lugar"))
        if lugar is not None:
            p.gps_a_lugar(lugar)

    for f in _beneficiarios(p).values():
        if not CV.disponible(p, f):
            continue
        l = p.lugares.get(f.get("lugar"))
        ops.append(Opcion(resumen(p, f),
            (lambda f=f: localizar(f)) if l else None,
            ayuda=tr("Marca su lugar real en el GPS. La matrícula, los pagos y el cuerpo se conservan al guardar.")))
    if not ops:
        ops.append(Opcion(tr("No tienes familiares registrados todavía"),
            ayuda=tr("En un hospital puedes acordar un nacimiento futuro con tu pareja adulta que acepte, o tramitar la adopción de una nueva persona menor. No requiere escenas íntimas.")))
    p.app.abrir(Menu(p.app, tr("Personas cercanas") if familia_origen.sin_parentesco(p) else tr("Familia y cuidados"), ops))


def _nombre(p, l, adopcion):
    def listo(nombre):
        if not nombre.strip():
            return
        usado = False
        def si():
            nonlocal usado
            if usado:
                return
            usado = True
            p.app.cerrar(m)
            bien = adoptar(p, l, nombre) if adopcion else esperar_nacimiento(p, l, nombre)
            p.decir(tr("La decisión familiar queda registrada.") if bien else tr("No se cumplen las condiciones: acude al centro; para un nacimiento hace falta una pareja adulta viva que acepte y no tener otro pendiente."), True)
        m = Menu(p.app, tr("¿Tramitar la adopción de una nueva persona de cinco años?") if adopcion else tr("¿Acordar con tu pareja esperar un nacimiento dentro de 270 días de vida?"), [
            Opcion(tr("Sí, confirmar la decisión familiar"), si, ayuda=tr("Guarda una identidad y vínculos familiares reales. Un nacimiento no ocurre al pulsar: debe transcurrir el plazo.")),
            Opcion(tr("No"), lambda: p.app.cerrar(m), ayuda=tr("No crea familiares ni compromisos."))])
        p.app.abrir(m)
    p.app.abrir(EntradaTexto(p.app, tr("Nombre del nuevo familiar"), listo, maximo=60,
                           ayuda=tr("Nombre para la persona adoptada o para el nacimiento que vais a esperar.")))


def opciones_lugar(p, l):
    if not local(p):
        return []
    ops = []
    if l.tipo == "hospital":
        ops += [Opcion(tr("Familia: acordar un nacimiento futuro"), lambda: _nombre(p, l, False),
                       ayuda=tr("Decisión no sexual con tu pareja adulta viva y conforme. El nacimiento se programa para dentro de 270 días de vida y queda guardado.")),
                Opcion(tr("Familia: tramitar una adopción"), lambda: _nombre(p, l, True),
                       ayuda=tr("Un adulto puede confirmar la adopción de una nueva persona de cinco años. Se crea un registro familiar, no una identidad adulta ni una copia de otro niño."))]
    for f in _beneficiarios(p).values():
        if not _vivo(f):
            continue
        if f.get("jugador"):
            continue
        if f.get("lugar") != l.id and not f.get("cuidado") and not f.get("traslado"):
            origen = p.lugares.get(f.get("lugar"))
            if origen is not None and origen.mapa == l.mapa:
                ops.append(Opcion(tr("Solicitar el traslado acompañado de {nombre} hasta aquí").format(nombre=f["nombre"]),
                    lambda ident=f["id"]: traslado(p, ident, l),
                    ayuda=tr("Desde su centro actual por una ruta real de esta localidad: cuesta 5 euros más 1 por kilómetro iniciado. El traslado avanza con el reloj del mundo; no es instantáneo y la matrícula solo empieza al llegar.")))
        for programa in programas(l):
            pr = PROGRAMAS[programa]
            if pr["desde"] <= _edad(p, f) < pr["hasta"] and not f.get("cuidado") and not f.get("traslado") and f.get("lugar") == l.id:
                ops.append(Opcion(tr("{programa}: inscribir a {nombre}, {euros} euros diarios").format(programa=pr["nombre"], nombre=f["nombre"], euros=pr["precio"]),
                    lambda ident=f["id"], programa=programa: inscribir(p, ident, l, programa),
                    ayuda=tr("La persona queda en este centro real. Pagas hoy y cada nuevo día; el personal consume suministros y necesita tiempo para dar cuidados o educación. Sin pago no se renuevan.")))
        if f.get("lugar") == l.id:
            ops.append(Opcion(tr("Recoger a {nombre} y terminar sus cuidados aquí").format(nombre=f["nombre"]),
                lambda ident=f["id"]: recoger(p, ident, l),
                ayuda=tr("Solo estando en el centro. Termina la matrícula, pero la persona permanece allí; solicita un traslado acompañado desde el lugar al que quieras llevarla.")))
    return ops
