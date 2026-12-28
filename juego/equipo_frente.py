"""Fichas de batalla de Frente Sonoro. Se adaptan al motor de la partida local antes de leer el guardado."""
from . import audio_frente, datos_equipo_fs as FS, defensa_propia, i18n
from .i18n import tr
from . import trucos, trucos_obstaculos, trucos_armas


def nombre(n):
    return n[{"es": 0, "zh": 2}.get(i18n.actual(), 1)]


def armas():
    for clave, fila in FS.ARMAS.items():
        n, modo, base, dano, alcance, ritmo, capacidad, reserva, radio, auto, dispersion, silencio = fila
        if modo in ("observar", "herramienta"):
            continue
        tipo = "cuerpo" if modo == "cuerpo" else "fuego" if modo in ("bala", "llama") else "explosivo"
        precio = max(80, int(12 * dano + 40 * capacidad + 5 * alcance))
        ficha = dict(id="fs_" + clave, nombre="FS · " + nombre(n), tipo=tipo, especial="frente",
                     origen_fs=clave, modo_fs=modo, dano=dano, alcance=alcance, cadencia=1 / max(.03, ritmo),
                     precision=max(.12, min(1., 1. - dispersion / 20)), ruido=0 if silencio else 2, precio=precio,
                     sonido="disparo_fusil" if tipo == "fuego" else "golpe" if tipo == "cuerpo" else "lanzar",
                     desc=tr("Equipo de Frente Sonoro para partidas sin conexión."))
        if clave in FS.CONTRA:
            ficha["contra_fs"] = FS.CONTRA[clave]
        if tipo != "cuerpo":
            ficha.update(cargador=max(1, capacidad), balas=max(2, reserva), precio_balas=max(10, int(precio * .16)))
        if auto or modo == "llama":
            ficha["automatica"] = True
        if tipo == "explosivo":
            ficha.update(radio=max(1., radio), unidad=tr("proyectil|proyectiles"))
        if modo in ("colocar", "carga"):
            ficha.update(truco="mina", desc=tr("Se coloca como una mina. Activa las minas en Trucos."))
        if modo == "llama":
            ficha.update(truco="lanzallamas", desc=tr("Activa las armas de fuego incendiarias en Trucos."))
        audio_frente.aplicar(ficha, clave)
        yield ficha


def modelo(p, clave):
    n, medio, forma, vida, blindaje, velocidad, acel, armamento = FS.VEHICULOS[clave]
    familia = {"aire": "avioneta", "helicoptero": "helicoptero", "oruga": "blindado"}.get(
        forma, "lancha" if medio == "agua" else "todoterreno")
    ref = p.modelos.get(familia) or p.modelos["utilitario"]
    precio = int(5000 + vida * 80 + velocidad * 250 + blindaje * 5000)
    ficha = dict(id="fs_" + clave, nombre="FS · " + nombre(n), origen_fs=clave, medio_fs=medio,
                 blindaje_fs=blindaje, armas_fs=armamento, vel_max=max(1, velocidad), acel=max(1., acel),
                 freno=ref["freno"], salud=vida, motor=ref["motor"], tono=ref.get("tono", 1.),
                 valor=precio // 4, deposito=ref.get("deposito", 80), precio=precio, aspecto=nombre(n), solo_sin_conexion=True,
                 desc=tr("Frente Sonoro. Blindaje {n}. Puestos de armas disponibles, {m}.").format(n=blindaje, m=len(armamento)))
    if medio == "aire":
        ficha.update(vuela=True, familia_local=familia)
    elif medio == "agua":
        ficha.update(barco=True, submarino=forma == "submarino")
    audio_frente.aplicar(ficha, clave, vehiculo=True)
    return ficha


def registrar(p):
    if not defensa_propia.local(p):
        return
    for a in armas():
        if a["id"] not in p.armas_d:
            p.armas_d[a["id"]] = a
            p.orden_armas.append(a["id"])
    for k, fila in FS.VEHICULOS.items():
        if fila[1] != "fijo" and "fs_" + k not in p.modelos:
            p.modelos["fs_" + k] = modelo(p, k)


def estado(p):
    return p.j.comunidad.nucleo.setdefault("material_frente", {})


def todos(p):
    if not defensa_propia.local(p):
        return 0
    e = estado(p)
    if e.get("todos"):
        return 0
    e["todos"] = True
    return 1


def disponible(p, k):
    e = p.j.comunidad.nucleo.get("material_frente", {})
    return e.get("todos") or k in e.get("equipo", [])


def puesto(p):
    if not defensa_propia.local(p):
        return
    k = p.j.comunidad.nucleo.get("material_frente", {}).get("puesto")
    if not k or k not in FS.VEHICULOS or FS.VEHICULOS[k][1] != "fijo" or not disponible(p, k):
        return
    return k


def perfil(p):
    k = puesto(p)
    if k:
        for clave in FS.VEHICULOS[k][-1]:
            ficha = p.armas_d.get("fs_" + clave)
            if ficha and ficha.get("origen_fs") == clave:
                # Los puestos de PB disparan sin consumir un cargador del arma personal.
                return dict(ficha, tipo="fuego", automatica=True, truco=None, nombre=nombre(FS.VEHICULOS[k][0]))



def entregar(p, clave):
    if not defensa_propia.local(p):
        return
    v = p.modelos.get("fs_" + clave)
    if not v or v.get("origen_fs") != clave or p.interior or p.transicion:
        return
    if (v.get("barco") and p.mundo.tipo != "mar") or (not (v.get("barco") or v.get("vuela")) and p.mundo.tipo == "mar"):
        return
    x, y = p.pos()
    x, y = p.mundo.punto_libre(x + 4., y + 2.)
    coche = p.crear_vehiculo(v["id"], x, y, 0, None)
    coche.cerrado = False
    coche.propio = True
    p.hacer_mio(coche, callar=True)
    equipada = p.j.arma
    for arma in v.get("armas_fs", ()):
        ident = "fs_" + arma
        ficha = p.armas_d.get(ident)
        if ficha and not trucos_armas.pendiente(p, ident):
            p.dar_arma(ident, ficha.get("balas", 0))
    p.j.arma = equipada
    return coche


def abastecer(p):
    for k, cargador in p.j.armas.items():
        a = p.armas_d.get(k)
        if a and a.get("origen_fs") and a["tipo"] != "cuerpo":
            cargador["reserva"] = max(cargador.get("reserva", 0), a["balas"])


def usar(p, clave):
    if not defensa_propia.local(p) or not disponible(p, clave):
        return tr("No disponible.")
    j = p.j
    ok = tr("Equipo utilizado.")
    if clave == "reparacion":
        v = j.veh or min((v for v in p.vehiculos if not v.muerto and v.dist(*p.pos()) <= 7),
                         key=lambda v: v.dist(*p.pos()), default=None)
        if v is None:
            return tr("No hay vehículos cerca")
        trucos.reparar(v)
    elif clave == "botiquin":
        j.salud = max(j.salud, j.salud_max)
    elif clave == "abastecimiento":
        abastecer(p)
    elif clave in ("prismaticos", "bengala", "detector"):
        x, y = p.pos()
        grupo = p.vehiculos if clave == "detector" else p.personas
        vistos = sorted((o for o in grupo if not o.muerto and o is not j.veh and o.dist(x, y) < 250),
                        key=lambda o: o.dist(x, y))
        ok = ". ".join(p.situar(o.x, o.y, o.nombre) for o in vistos[:5]) or tr("Nadie cerca.")
    elif clave in ("sacos", "alambrada", "bunker", "nido"):
        return trucos_obstaculos.desplegar(p, "pinchos" if clave == "alambrada" else "barrera")
    else:
        return tr("No disponible.")
    if clave in FS.ARMAS:
        ficha = {}
        audio_frente.aplicar(ficha, clave)
        p.son(ficha.get("sonido") or "notificacion")
    return ok
