"""Familia inicial persistente y pertenencias del prólogo infantil."""
import math

from . import ciclo_vida as C
from . import familia_cuidados as F
from . import mochila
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
    familia = (getattr(s.j, "ciclo_vida", None) or {}).get("familia", {})
    return [familia[k] for k in s.datos.get("familia_ids", []) if isinstance(familia.get(k), dict)]


def _nombre(r):
    return " ".join(x for x in (tr(r.get("nombre", "")), r.get("apellido", "")) if x)


def _vivo(r):
    c = r.get("cuerpo", {})
    return not (r.get("muerto") or r.get("desaparecido") or c.get("muerto") or c.get("desaparecido"))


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


def _restaurar(s):
    l, p = _hogar(s), s.p
    if l is None or p.mundo.id != l.mapa:
        return []
    filas = _pertenencias(s)
    for fila in filas:
        if not isinstance(fila, dict) or fila.get("recogido") or fila.get("transferida"):
            continue
        if not any(isinstance(o, Pertenencia) and o.fila is fila for o in p.objetos):
            p.objetos.append(Pertenencia(fila))
    return [o for o in p.objetos if isinstance(o, Pertenencia) and any(o.fila is f for f in filas)
            and not o.recogido and not o.fila.get("transferida")]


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
        fila = {"id": len(filas), "tipo": o.tipo, "nombre": o.nombre, "x": float(l.x), "y": float(l.y),
                "mapa": l.mapa, "lugar": l.id, "recogido": False}
        for k in ("valor", "item", "robado", "arma"):
            if hasattr(o, k):
                fila[k] = getattr(o, k)
        filas.append(fila)
        p.objetos.remove(o)
    _restaurar(s)


def actualizar(s):
    """Observa las bajas nativas y mantiene la tutela y sus pertenencias reales."""
    if not activa(s.p) or not s.datos.get("familia_iniciada"):
        return
    _sin_avatar(s)
    avisadas = s.datos.setdefault("familia_bajas_avisadas", [])
    for r in _registros(s):
        if not _vivo(r) and r["id"] not in avisadas:
            avisadas.append(r["id"])
            s.p.son("muerte_npc", cat="interfaz")
            s.p.decir(tr("{nombre} ha fallecido. Sus pertenencias quedan en la casa familiar.").format(nombre=_nombre(r)))
    _tutela(s)
    _soltar(s)
    objetos = _restaurar(s)
    if s.p.truco("recoger_todo"):
        for o in objetos:
            if o.tipo == "valor" and not (s.p.truco("mochila_ilimitada") or s.p.truco("capacidad_ilimitada")):
                item = mochila.CATALOGO.get(getattr(o, "item", ""))
                if item and s.p.moc_libre() < item["peso"]:
                    continue
            s.p.recoger(o)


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


def resumen(s):
    lineas = []
    for r in _registros(s):
        anos = int(C.edad(s.p, r["cuerpo"]))
        estado = tr("con vida") if _vivo(r) else tr("ha fallecido")
        lineas.append(tr("{nombre}: {edad} años; {estado}.").format(nombre=_nombre(r), edad=anos, estado=estado))
    lineas.append(tr("Te cuida {nombre}.").format(nombre=s.datos.get("guardian", tr("tu familia"))))
    n = sum(1 for f in _pertenencias(s) if not f.get("recogido") and not f.get("transferida"))
    lineas.append(tr("Pertenencias familiares pendientes: {n}.").format(n=n))
    return " ".join(lineas)


def terminar(s):
    """Devuelve lo que sigue en el suelo al sistema nativo al salir del prólogo."""
    p, l = s.p, _hogar(s)
    if l is None or s.datos.get("familia_finalizada"):
        return
    actualizar(s)
    pendientes = C.estado(p).setdefault("botin_pendiente", {})
    origen = C.estado(p)["jugador"]["id"]
    filas = _pertenencias(s)
    for fila in filas:
        if fila.get("recogido") or fila.get("transferida"):
            continue
        contenido = {"dinero": fila.get("valor", 0) if fila["tipo"] == "dinero" else 0,
                     "objetos": [fila["item"]] if fila["tipo"] == "valor" else [],
                     "arma": fila.get("arma") if fila["tipo"] == "arma" else None,
                     "municion": fila.get("valor", 0) if fila["tipo"] == "arma" else 0}
        pendientes["infancia-botin:" + origen + ":" + str(fila["id"])] = {
            "mapa": l.mapa, "lugar": l.id, "x": l.x, "y": l.y, "contenido": contenido}
        fila["transferida"] = True
    for o in list(p.objetos):
        if isinstance(o, Pertenencia) and any(o.fila is f for f in filas):
            p.objetos.remove(o)
    s.datos["familia_finalizada"] = True
    F.entrando_mapa(p)
