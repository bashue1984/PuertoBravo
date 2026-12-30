"""Cuaderno compartido por las vidas de la misma partida. Las tomas conservan su lugar y fecha."""
from math import dist, isqrt

from . import estado_redes as ER
from .i18n import tr


def archivo(p):
    return ER.cuenta(p).setdefault("cuaderno_campo", {})


def registros(p):
    return archivo(p).setdefault("fichas", {})


def regla(p, clave):
    topes = {"cruce": 10, "interes": 300, "escenas": 20}
    dato = next((f for f in p.datos.get("cuaderno_campo", ()) if isinstance(f, dict) and f.get("id") == "redaccion"), {})
    n = dato.get(clave)
    return n if type(n) is int and 1 <= n <= topes.get(clave, 10000) else 1


def fecha(anio):
    return tr("{n} antes de nuestra era").format(n=-anio) if anio < 0 else str(anio)


def lugar(p, anio=None, aurora=False):
    if aurora:
        return "aurora", 2186, tr("Aurora, mundo natal")
    if anio is not None:
        return "epoca", anio, tr("Estación Meridiano") if anio == 2186 else tr("Expedición histórica")
    m = p.mundo
    return m.id, ER.era(p), getattr(m, "nombre", m.id)


def disponible(p):
    return (getattr(p.cfg, "v", p.cfg).get("estudios_campo", True) and getattr(p, "j", None) is not None
            and hasattr(p.j, "redes") and not getattr(p, "en_servidor", False)
            and not getattr(p, "online_activo", lambda: False)() and not getattr(p, "es_anfitrion", lambda: False)()
            and not getattr(p.app, "enlace", None))


def encuentro(p, k, aurora=False, sector=None):
    """Recuerdo de un encuentro. No altera el rival, el resultado ni la atribución de una baja."""
    if k not in ("humano", "sable", "bestia") or not disponible(p) or not p.cfg.v.get("muestras_epocas", True):
        return
    origen = lugar(p, 2186 if sector or aurora else None, aurora)
    mapa, anio, zona = origen
    clave = f"{mapa}/{anio}/{sector or 'calle'}/{k}"
    archivo(p).setdefault("encuentros", {})[clave] = dict(rival=k, mapa=mapa, anio=anio, zona=zona, sector=sector or "calle")


def clase(modo):
    return {"nota": tr("Apunte"), "pelicula": tr("Filmación"), "muestra": tr("Muestra"),
            "arqueologia": tr("Hallazgo"), "documental": tr("Documental")}[modo]


def guardar(p, origen, tema, modo):
    mapa, anio, zona = origen
    fichas = registros(p)
    dia = p.dia if modo in ("nota", "pelicula") else 0
    clave = f"{mapa}/{anio}/{dia}/{modo}/{tema['id']}"
    if modo == "arqueologia":
        clave = "exc/" + tema["id"]
    if clave in fichas:
        return False
    fichas[clave] = dict(id=clave, nombre=tema["nombre"], detalle=tema["detalle"], sonido=tema["sonido"],
                         tipo=tema["tipo"], clase=modo, mapa=mapa, anio=anio, zona=zona, dia=p.dia,
                         origen=tema.get("origen", anio))
    return True


def titulo(f):
    return tr("{tipo}. {nombre}. {zona}, {fecha}").format(
        tipo=clase(f["clase"]), nombre=f["nombre"], zona=f["zona"], fecha=fecha(f["anio"]))


def publicar(p, f, autor):
    if registros(p).get(f["id"]) is not f or f.get("editor"):
        return False
    f.update(editor=autor, publicado=p.dia)
    p.son("notificacion", cat="interfaz")
    return True


def valor(p, f, destino):
    if f["clase"] == "documental":
        # Los capítulos se tasan en destino. El avance del reloj no cobra de nuevo una obra vendida.
        return regla(p, "documental") + sum(valor(p, registros(p)[k], destino) for k in f["tomas"])
    edad = abs(f["origen"] - 2026)
    distancia = abs(f["anio"] - destino[1])
    # Curva de valor limitada incluso para eras geológicas, sin multiplicar el precio por millones.
    prima = sum(min(1000, n) + isqrt(max(0, n - 1000) * 1000) for n in (edad, distancia))
    cruce = (f["mapa"] == "aurora") != (destino[0] == "aurora")
    return (regla(p, f["clase"]) + prima) * (regla(p, "cruce") if cruce else 1)


def destinatarios(p, f, destino):
    tipos = {f["tipo"]}
    if "tomas" in f:
        tipos.update(registros(p)[k]["tipo"] for k in f["tomas"])
    base = valor(p, f, destino)
    for clave, nombre, interes in (
            ("reserva", tr("Asociación de reservas de fauna"), {"fauna", "agua"}),
            ("academia", tr("Academia de ciencias"), {"clima", "terreno", "sismo", "agua", "muestra"}),
            ("museo", tr("Museo de los primeros pueblos"), {"arqueologia", "muestra"}),
            ("vecinos", tr("Círculo de naturalistas aficionados"), {"fauna", "clima", "documental"}),
            ("emisora", tr("Red de radio y televisión"), {"documental", "pelicula"})):
        if clave == "emisora" and f["clase"] not in ("documental", "pelicula"):
            continue
        oferta = base * regla(p, "interes") // 100 if tipos & interes or f["clase"] in interes else base
        yield clave, nombre, oferta
    if destino != lugar(p) or p.interior:
        return
    # Las personas de la calle interesadas en la obra también pueden adquirir una licencia.
    vistos = set()
    for q in p.personas:
        if (q.tipo != "civil" or not q.activo or q.muerto or q.hostil or q.salud <= 0 or q.nombre in vistos
                or q.estado == "huye" or dist(p.pos(), (q.x, q.y)) > 12):
            continue
        vistos.add(q.nombre)
        yield "local/" + str(q.id), tr("Coleccionista local, {nombre}").format(nombre=q.nombre), base


def ceder(p, f, destino, clave, gratis):
    if registros(p).get(f["id"]) is not f or "cesion" in f:
        return ""
    for k, entidad, precio in destinatarios(p, f, destino):
        if k != clave:
            continue
        f.update(cesion=entidad, importe=0 if gratis else precio, destino=destino[2], entrega=destino[1])
        publicar(p, f, entidad)
        if gratis:
            return tr("{entidad} recibe tu donación. La obra queda disponible al público.").format(entidad=entidad)
        p.dar_dinero(precio)
        return entidad
    return ""


def montar(p, destino, tomas):
    fichas = registros(p)
    if (not tomas or len(tomas) > regla(p, "escenas") or len(set(tomas)) != len(tomas)
            or any(k not in fichas or "tomas" in fichas[k] for k in tomas)
            or not any(fichas[k]["clase"] == "pelicula" for k in tomas)):
        return None
    series = [f for f in fichas.values() if "tomas" in f]
    if any(set(f["tomas"]) == set(tomas) for f in series):
        return None
    n = len(series) + 1
    nombre = tr("Cuaderno de viaje {n}. {tema}").format(n=n, tema=fichas[tomas[0]]["nombre"])
    ident = f"serie/{n}"
    fichas[ident] = dict(id=ident, clase="documental", tipo="documental", nombre=nombre,
                         zona=destino[2], mapa=destino[0], anio=destino[1], origen=destino[1], dia=p.dia,
                         tomas=list(tomas), detalle=tr("Programa de {n} escenas.").format(n=len(tomas)))
    return fichas[ident]
