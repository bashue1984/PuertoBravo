"""Familia inicial persistente y pertenencias del prólogo infantil."""
import math

from . import afecto_cotidiano, ciclo_vida as C, infancia_salud, discapacidad
from . import familia_cuidados as F
from . import mochila, recogida_automatica, familia_origen, contactos_vivos, nevera_familiar
from .entidades import Objeto
from .estado_infancia import activa
from .i18n import tr


def _numero(valor, defecto=0):
    try:
        n = float(valor)
        return n if math.isfinite(n) else defecto
    except (TypeError, ValueError, OverflowError):
        return defecto


def _hogar(s):
    return s.p.lugares.get(s.datos.get("hogar"))


def _registros(s):
    return afecto_cotidiano.familia_infancia(s.p)


def _nombre(r):
    return familia_origen.nombre(r)


def _vivo(r):
    c = r.get("cuerpo", {})
    return not (r.get("muerto") or r.get("desaparecido") or c.get("muerto") or c.get("desaparecido"))


def presentes(s, casa):
    """La persona a cargo también puede ser uno de los padres. Cada cuerpo cuenta una vez."""
    vistos = {C.cuerpo(s.p)["id"]}
    for r in _registros(s):
        if (not contactos_vivos.disponible(s.p, r) or not _vivo(r) or r.get("jugador")
                or r["cuerpo"].get("agonia") or r["cuerpo"]["id"] in vistos or _numero(r.get("salud", 100)) <= 0
                or r.get("lugar") != casa.id or r.get("mapa") != casa.mapa or r.get("traslado") or r.get("cuidado")):
            continue
        vistos.add(r["cuerpo"]["id"])
        yield r


def abastecer(s, unidades):
    """Una mejora por unidad entregada y cuerpo vivo, también si está temporalmente fuera."""
    if unidades <= 0:
        return False
    vistos = {C.cuerpo(s.p)["id"]}
    mejoran = False
    for r in _registros(s):
        c = r.get("cuerpo") or {}
        if (r.get("jugador") or not _vivo(r) or not contactos_vivos.disponible(s.p, r)
                or c["id"] in vistos or _numero(r.get("salud", 100)) <= 0):
            continue
        vistos.add(c["id"])
        if F.mejorar_bienestar(r, unidades):
            mejoran = True
    return mejoran


def aportar(s, unidades):
    """Un punto por actividad confirmada o ración adicional para la familia."""
    casa = _hogar(s)
    if casa is None or unidades <= 0:
        return 0
    cambios = 0
    participantes = list(presentes(s, casa))
    for r in participantes:
        antes = max(0, _numero(r.get("confianza")))
        if antes < 100:
            r["confianza"] = min(100, antes + unidades)
            cambios += 1
    afecto_cotidiano.incorporar(s.p, participantes)
    return cambios


def actividad_confirmada(s, ficha, cambios):
    """Cuenta la asistencia anotada y los deberes resueltos, sin premios por intentos."""
    if (ficha.get("tipo") == "escuela" and "asistencias" in cambios
            or ficha.get("tipo") == "tarea" and "tareas" in cambios):
        aportar(s, 1)


def comer(s):
    """Los cuidados infantiles cubren la comida aunque no haya raciones en la despensa."""
    p, j, casa = s.p, s.j, _hogar(s)
    if (casa is None or s.datos.get("fase") != "infancia"
            or s._muerto() or j.salud <= 0 or not s._vigente()):
        return 0
    if afecto_cotidiano.plan_familiar(s.p):
        aportar(s, 1)
    if not j.despensa.get(casa.id):
        return 0
    info = nevera_familiar.servir(p, casa.id)
    if info:
        j.salud = min(j.salud_max, j.salud + info["salud"])
        if info["animo"]:
            p.cambiar_animo(info["animo"])
        clave = "comidas_caseras" if info["plato"] else "tentempies"
        j.stats[clave] = j.stats.get(clave, 0) + 1
    mesa = [*presentes(s, casa), afecto_cotidiano.visita_infancia(p)]
    return int(bool(info)) + nevera_familiar.compartir(p, casa.id, mesa, comida=True)


def _tutela(s):
    vivos = [r for r in _registros(s) if _vivo(r)]
    if vivos:
        r = vivos[0]
        s.datos["guardian_id"], s.datos["guardian"] = r["id"], _nombre(r)
    else:
        s.datos["guardian_id"] = ""
        s.datos["guardian"] = tr("El servicio de cuidados familiares")


def _sin_avatar(s):
    """El menú familiar representa a los mismos cuerpos guardados en su casa."""
    p = s.p
    ids = set(s.datos.get("familia_ids", []))
    actores = getattr(p, "_familia_actores", {})
    propios = [(q, r) for q, r in actores.items() if r.get("id") in ids]
    if not propios:
        return
    F.guardar(p)
    for q, _ in propios:
        if q in p.personas:
            p.personas.remove(q)
        actores.pop(q, None)
        if getattr(p, "objetivo", None) is q:
            p.objetivo = None


def iniciar(s):
    """Registra una vez los familiares; el ciclo de vida conserva sus cuerpos."""
    if not activa(s.p):
        return False
    l = _hogar(s)
    if l is None:
        return False
    if s.datos.get("familia_iniciada"):
        actualizar(s)
        return True
    p, e = s.p, C.estado(s.p)
    # Encarna es la tía de la historia: se guarda su cronología, no otro NPC.
    s.datos.setdefault("encarna_historia", {
        "edad_inicial_dias": 18 * C.ANIO, "marca_nacimiento": e["tiempo_edad"]})
    lista = p.datos.get("infancia_familia", [])
    if not isinstance(lista, list):
        return False
    ids, progenitores = [], []
    for ficha in lista:
        if not isinstance(ficha, dict) or not ficha.get("id") or not ficha.get("nombre"):
            continue
        ident = "infancia:" + e["jugador"]["id"] + ":" + str(ficha["id"])
        if ident in ids:
            continue
        if ident not in e["familia"]:
            dinero = max(0, int(_numero(ficha.get("dinero"))))
            cosas = ficha.get("objetos", [])
            objetos = [k for k in cosas if isinstance(k, str) and k in mochila.CATALOGO] if isinstance(cosas, list) else []
            fisico = {"hambre": 0., "sed": 0., "sueno": 0., "suciedad": 0.,
                      "dinero": dinero, "tr_bolsillo": {"dinero": dinero, "objetos": objetos, "municion": 0}}
            e["familia"][ident] = {
                "id": ident, "nombre": str(ficha["nombre"]), "apellido": p.j.apellido,
                "genero": ficha.get("genero", "h"), "parentesco": ficha.get("id"),
                "padres": [], "cuerpo": C.nuevo_cuerpo(p, max(18, _numero(ficha.get("edad"), 30)), ident),
                "muerto": False, "origen": "infancia", "lugar": l.id, "mapa": l.mapa,
                "fisico": fisico, "salud": 100., "bienestar": 50., "educacion": 0., "cuidado": None,
            }
            if ficha.get("pareja_inicial") and ficha.get("pareja_consentida") is True:
                e["familia"][ident]["pareja_familiar"] = {
                    "id": "infancia:" + e["jugador"]["id"] + ":" + str(ficha["pareja_inicial"]),
                    "estado": "pareja", "consentida": True}
        ids.append(ident)
        if ficha.get("rol", "progenitor") == "progenitor":
            progenitores.append(ident)
    if not ids:
        return False
    s.datos["familia_ids"] = ids
    s.datos["familia_iniciada"] = True
    e["jugador"]["padres"] = progenitores
    actualizar(s)
    return True


class Pertenencia(Objeto):
    """El objeto nativo y su recibo guardado comparten el estado de recogida."""

    def __init__(self, fila):
        self.fila = fila
        super().__init__(fila["tipo"], fila["nombre"], fila["x"], fila["y"])
        for k in ("valor", "item", "robado", "arma"):
            if k in fila:
                setattr(self, k, fila[k])

    @property
    def recogido(self):
        return bool(self.fila.get("recogido"))

    @recogido.setter
    def recogido(self, valor):
        self.fila["recogido"] = bool(valor)


def _pertenencias(s):
    filas = s.datos.get("pertenencias_familia")
    if not isinstance(filas, list):
        filas = []
        s.datos["pertenencias_familia"] = filas
    return filas


def _botin_natural(s):
    filas = s.datos.get("botin_natural")
    if not isinstance(filas, list):
        filas = []
        s.datos["botin_natural"] = filas
    return filas


def _restaurar_filas(s, filas):
    p = s.p
    actuales = [f for f in filas if isinstance(f, dict) and f.get("mapa") == p.mundo.id
                and not f.get("recogido") and not f.get("transferida")]
    for fila in actuales:
        if not any(isinstance(o, Pertenencia) and o.fila is fila for o in p.objetos):
            p.objetos.append(Pertenencia(fila))
    return [o for o in p.objetos if isinstance(o, Pertenencia) and any(o.fila is f for f in actuales)
            and not o.recogido]


def _restaurar(s):
    l = _hogar(s)
    return _restaurar_filas(s, _pertenencias(s)) if l is not None and s.p.mundo.id == l.mapa else []


def _guardar_objeto(o, filas, mapa, lugar, x, y):
    fila = {"id": len(filas), "tipo": o.tipo, "nombre": o.nombre, "x": float(x), "y": float(y),
            "mapa": mapa, "lugar": lugar, "recogido": False}
    for k in ("valor", "item", "robado", "arma"):
        if hasattr(o, k):
            fila[k] = getattr(o, k)
    filas.append(fila)


def capturar_botin(s, antes):
    """Conserva solo objetos nuevos del paso nativo de muerte natural."""
    if not activa(s.p):
        return
    p, filas = s.p, _botin_natural(s)
    for o in list(p.objetos):
        if o in antes or isinstance(o, Pertenencia) or o.tipo not in ("dinero", "valor", "arma"):
            continue
        _guardar_objeto(o, filas, p.mundo.id, None, o.x, o.y)
        p.objetos.remove(o)
    _restaurar_filas(s, filas)


def _soltar(s):
    """Materializa el botín que el ciclo nativo dejó en la casa, sin otro inventario."""
    p, l = s.p, _hogar(s)
    if l is None or p.mundo.id != l.mapa:
        return
    pendientes = C.estado(p).get("botin_pendiente", {})
    ids = set(s.datos.get("familia_ids", []))
    if not any(k in ids and r.get("lugar") == l.id and r.get("mapa") == l.mapa for k, r in pendientes.items()):
        return
    antes = set(p.objetos)
    C.soltar_pendientes(p, l)
    filas = _pertenencias(s)
    for o in list(p.objetos):
        if o in antes:
            continue
        _guardar_objeto(o, filas, l.mapa, l.id, l.x, l.y)
        p.objetos.remove(o)
    _restaurar(s)


def actualizar(s):
    """Observa las bajas nativas y mantiene la tutela y sus pertenencias reales."""
    familia_origen.preparar(s.p)
    if not activa(s.p):
        return
    _sin_avatar(s)
    infancia_salud.atender(s.p, C.estado(s.p), C.curar)
    avisadas = s.datos.setdefault("familia_bajas_avisadas", [])
    for r in _registros(s):
        if not _vivo(r) and r["id"] not in avisadas:
            avisadas.append(r["id"])
            infancia_salud.anotar(s.p, "baja", _nombre(r))
            s.p.son("muerte_npc", cat="interfaz")
            s.p.decir(tr("{nombre} ha fallecido. Sus pertenencias quedan en la casa familiar.").format(nombre=_nombre(r)))
    _tutela(s)
    _soltar(s)
    _restaurar(s)
    _restaurar_filas(s, _botin_natural(s))
    recogida_automatica.recoger(s.p)


def recoger(s):
    """La recogida manual usa la misma mochila y el mismo dinero del juego."""
    if not activa(s.p):
        return 0
    actualizar(s)
    objetos = _restaurar(s)
    recogidos = 0
    for o in objetos:
        s.p.recoger(o)
        recogidos += int(o.recogido)
    if recogidos:
        s.p.decir(tr("Has recogido {n} pertenencias de la casa familiar.").format(n=recogidos), True)
    elif not objetos:
        s.p.decir(tr("No quedan pertenencias familiares en el suelo."), True)
    return recogidos


def edad_encarna(s):
    """Edad de la tía escrita, derivada del mismo tiempo vital que envejece a los NPC."""
    ficha = s.datos.get("encarna_historia")
    if not isinstance(ficha, dict):
        return None
    tiempo = _numero(C.estado(s.p).get("tiempo_edad"))
    transcurrido = max(0.0, tiempo - _numero(ficha.get("marca_nacimiento")))
    return (max(0.0, _numero(ficha.get("edad_inicial_dias"), 18 * C.ANIO)) + transcurrido) / C.ANIO


def resumen(s):
    lineas = [tr("{nombre}: {edad} años; ánimo {animo}.").format(
        nombre=" ".join(x for x in (s.j.nombre, s.j.apellido) if x),
        edad=int(C.edad(s.p)), animo=s.p.animo_txt())]
    if apoyo := discapacidad.descripcion(s.p):
        lineas[0] += " " + apoyo
    for r in _registros(s):
        anos = int(C.edad(s.p, r["cuerpo"]))
        estado = tr("con vida") if _vivo(r) else tr("ha fallecido")
        lineas.append(tr("{nombre}: {edad} años; {estado}.").format(nombre=_nombre(r), edad=anos, estado=estado))
        if _vivo(r):
            lineas[-1] += " " + tr("Afecto: {n} de 100.").format(n=int(_numero(r.get("afecto"))))
            lineas[-1] += " " + tr("Confianza: {n} de 100.").format(n=int(_numero(r.get("confianza"))))
            lineas[-1] += " " + tr("Bienestar: {n}%.").format(n=int(F.bienestar(r)))
    edad_tia = edad_encarna(s)
    if edad_tia is not None:
        texto = (tr("Encarna: {edad} años (personaje de la historia).") if familia_origen.sin_titulo_encarna(s.p)
                 else tr("Encarna, tu tía: {edad} años (personaje de la historia)."))
        lineas.append(texto.format(edad=int(edad_tia)))
    if not familia_origen.sin_parentesco(s.p):
        lineas.append(tr("Te cuida {nombre}.").format(nombre=s.datos.get("guardian", tr("tu familia"))))
    n = sum(1 for f in _pertenencias(s) if not f.get("recogido") and not f.get("transferida"))
    lineas.append(tr("Pertenencias familiares pendientes: {n}.").format(n=n))
    return " ".join(lineas)


def terminar(s):
    """Devuelve lo que sigue en el suelo al sistema nativo al salir del prólogo."""
    p, l = s.p, _hogar(s)
    familia_origen.preparar(p)
    if l is None or s.datos.get("familia_finalizada"):
        return
    actualizar(s)
    pendientes = C.estado(p).setdefault("botin_pendiente", {})
    origen = C.estado(p)["jugador"]["id"]
    grupos = [("familia", _pertenencias(s)), ("natural", _botin_natural(s))]
    for prefijo, filas in grupos:
        for fila in filas:
            if fila.get("recogido") or fila.get("transferida"):
                continue
            contenido = {"dinero": fila.get("valor", 0) if fila["tipo"] == "dinero" else 0,
                         "objetos": [fila["item"]] if fila["tipo"] == "valor" else [],
                         "arma": fila.get("arma") if fila["tipo"] == "arma" else None,
                         "municion": fila.get("valor", 0) if fila["tipo"] == "arma" else 0}
            pendientes["infancia-botin:" + origen + ":" + prefijo + ":" + str(fila["id"])] = {
                "mapa": fila["mapa"], "lugar": fila.get("lugar"), "x": fila["x"], "y": fila["y"],
                "contenido": contenido}
            fila["transferida"] = True
        for o in list(p.objetos):
            if isinstance(o, Pertenencia) and any(o.fila is f for f in filas):
                p.objetos.remove(o)
    s.datos["familia_finalizada"] = True
    F.entrando_mapa(p)


def opciones_afecto(s):
    return F.opciones_afecto(s.p)
