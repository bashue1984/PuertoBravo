"""Parquímetros del barrio. Una sesión pertenece a una plaza y a un vehículo."""
import math
from . import golpes_comun as C, expulsion_vehiculos as EV, entradas_justicia
from types import SimpleNamespace
from .menus import Menu, Opcion
from .i18n import tr
from .formato import euros

GRACIA, RETIRADA, MULTA, DEPOSITO = 15, 15, 25, 50
DIAS = 30


def estado(p):
    return C.estado(p, "estacionamiento", permisos=dict, multas=list, serie=0, vuelta=0)


def ahora(p):
    # El día puede repetirse. La noche cuenta una sola vez aunque se congele la fecha.
    d = estado(p)
    real = C.ahora(p)
    if real < d.get("ultimo", real) and p.truco("dia_marmota"):
        d["vuelta"] += 1440
    d["ultimo"] = real
    return real + d["vuelta"]


def activo(p):
    return p.cfg["parquimetros"] and not p.cfg["sin_policia"] and not p.en_servidor


def titulo():
    return tr("Parquímetros, permisos y multas")


def oficinas():
    return ((tr("Ayuntamiento"), tr("Vía pública"), 30),
            (tr("Asociación de vivienda"), tr("Zona residencial"), 45),
            (tr("Propietario privado"), tr("Aparcamiento comercial"), 60))


def barrio(p, x, y):
    b = p.mundo.barrio(x, y)
    return str(p.mundo.id) + "/" + str(b["id"]), b.get("nombre", b["id"])


def zona(p, x, y):
    clave, nombre = barrio(p, x, y)
    locales = (l for l in p.mundo.lugares.values() if l.tipo in ("casa", "negocio", "tienda", "bar", "taller", "hotel",
                                                                "armeria", "restaurante", "supermercado", "gasolinera")
               and abs(l.x - x) <= 45 and abs(l.y - y) <= 45 and barrio(p, l.x, l.y)[0] == clave)
    l = min(locales, key=lambda a: math.hypot(a.x - x, a.y - y), default=None)
    categoria = 0 if not l or math.hypot(l.x - x, l.y - y) > 45 else (1 if l.tipo == "casa" else 2)
    return dict(barrio=clave, nombre=nombre, tipo=categoria, local=l.id if categoria else None)


def _clave(z, tipo):
    return z["barrio"] + "/" + str(tipo)


def rotulo(z, tipo):
    return f'{z["nombre"]}. {oficinas()[tipo][1]}'


def _amparado(p, z, t):
    if not z["jugador"]:
        return False
    if z["local"] and z["local"] in p.j.propiedades:
        return True
    return estado(p)["permisos"].get(_clave(z, z["tipo"]), 0) > t


def _nueva(p, v, t, jugador):
    z = zona(p, v.x, v.y)
    z.update(jugador=jugador, x=v.x, y=v.y, mapa=p.mundo.id, vence=t+GRACIA, multa=None)
    v._parquimetro = z
    return z


def _vehiculo(p, v):
    return bool(v is p.ultimo_veh or p.es_mio(v) or
                (v.modelo.get("montura") and getattr(v, "traido", False) and getattr(v, "propio", False)))


def aparcar(p, v):
    if not activo(p) or not getattr(p.mundo, "aparcados", None) or v not in p.vehiculos:
        return ""
    if not EV._calle(p) or not EV._sin_conductor(p, v):
        return ""
    t = ahora(p)
    z = _nueva(p, v, t, True)
    if _amparado(p, z, t):
        return ""
    return " " + tr("Solo {n} minutos de aparcamiento. Abre Parquímetros en el móvil.").format(n=GRACIA)


def guardar(v, d):
    z = getattr(v, "_parquimetro", None)
    if z and "x" in d and "y" in d:
        d["parquimetro"] = dict(z)


def restaurar(v, d):
    z = d.get("parquimetro")
    if isinstance(z, dict) and {"jugador", "mapa", "x", "y", "tipo", "nombre", "barrio", "local", "vence", "multa"} <= z.keys():
        v._parquimetro = dict(z)


def _revisar(p, v, t):
    z = getattr(v, "_parquimetro", None)
    if (not z or z["mapa"] != p.mundo.id or v.dist(z["x"], z["y"]) > 3
            or (_vehiculo(p, v) and not z["jugador"])):
        z = _nueva(p, v, t, _vehiculo(p, v))
    if EV.denunciado(p, v) or _amparado(p, z, t):
        z["vence"] = max(z["vence"], t + GRACIA)
        return z
    if t < z["vence"] or z["multa"] is not None:
        return z
    d = estado(p)
    d["serie"] += 1
    z["multa"] = d["serie"]
    if z["jugador"]:
        d["multas"].append(dict(id=z["multa"], nombre=v.nombre, zona=rotulo(z, z["tipo"])))
        p.decir(tr("Parquímetro vencido. Multa de {precio} para {vehiculo}.").format(
            precio=euros(MULTA), vehiculo=v.nombre), canal="trafico")
    return z


def paso(p):
    if not activo(p) or not getattr(p.mundo, "aparcados", None):
        return
    reloj = (p.mundo.id, p.dia, int(p.reloj))
    if reloj == getattr(p, "_revision_parking", None):
        return
    p._revision_parking = reloj
    t = ahora(p)
    for v in p.vehiculos:
        if v.ia in ("aparcado", None) and EV._sin_conductor(p, v):
            _revisar(p, v, t)
        else:
            v._parquimetro = None


def incautar(p, agente, vehiculo):
    v = vehiculo
    if (not activo(p) or not getattr(p.mundo, "aparcados", None) or v not in p.vehiculos or not EV._sin_conductor(p, v)
            or not getattr(v, "_parquimetro", None)):
        return False
    t = ahora(p)
    z = _revisar(p, v, t)
    if z["multa"] is None or _amparado(p, z, t) or t < z["vence"] + RETIRADA:
        return False
    return _retirar(p, agente, v, False)


def delito(p, agente, v):
    """El agente ya comprobó la denuncia antes de neutralizar el vehículo."""
    if p.cfg["sin_policia"] or p.en_servidor:
        return False
    return _retirar(p, agente, v, True)


def _retirar(p, agente, v, por_delito):
    from . import policia_golpes
    recuperar = p.es_mio(v) or (_vehiculo(p, v) and not getattr(v, "robado", False))
    ficha = p._ficha_garaje(v) if recuperar else None
    if not EV.retirar(p, agente, v):
        return False
    if p.ultimo_veh is v:
        p.ultimo_veh = None
    if recuperar:
        for clave in ("parquimetro", "delitos_vehiculo", "justicia_npc"):
            ficha.pop(clave, None)
        policia_golpes.estado(p)["deposito"].append(dict(ficha=ficha, nombre=v.nombre, dia=p.dia,
            precio=DEPOSITO, estacionamiento=True, por_delito=por_delito, localidad=p.mundo.id))
        p.decir(tr("La policía ha retirado {vehiculo}. Puedes recuperarlo en una comisaría por {precio}.").format(
            vehiculo=v.nombre, precio=euros(DEPOSITO)), True)
    else:
        # No guardar otra copia de un coche ajeno ni expedir títulos a quien lo robó.
        registro = estado(p).setdefault("depositos", {}).setdefault(p.mundo.id, [])
        registro.append(dict(nombre=v.nombre, delito=por_delito, hasta=ahora(p) + 1440))
        del registro[:-64]
        if math.dist(p.pos(), (v.x, v.y)) <= 45:
            p.decir(tr("La policía lleva {vehiculo} al depósito municipal.").format(vehiculo=v.nombre))
    return True


def entrada(p):
    """El depósito junto a la prisión o una plaza cercana a la comisaría."""
    m = p.mundo
    if p.en_servidor:
        return None
    fila = entradas_justicia.puertas(m)
    if fila:
        return fila[2]
    if not getattr(m, "aparcados", None):
        return None
    previa = getattr(p, "_entrada_deposito", None)
    if previa and previa[0] is m:
        return previa[1]
    c = next((l for l in m.lugares.values() if l.tipo == "comisaria"), None)
    x, y = (c.x, c.y) if c else (m.ancho / 2, m.alto / 2)
    plazas = sorted(m.aparcados, key=lambda s: math.hypot(s["x"] - x, s["y"] - y))
    xy = next(((s["x"], s["y"]) for s in plazas
               if 0 < s["x"] < m.ancho and 0 < s["y"] < m.alto and m.transitable(s["x"], s["y"])
               and not any(abs(l.x - s["x"]) < 7 and abs(l.y - s["y"]) < 7 for l in m.lugares.values())), None)
    p._entrada_deposito = (m, xy)
    return xy


def _marcar_deposito(p):
    xy = entrada(p)
    if xy:
        p.fijar_gps(*xy, tr("Depósito municipal de vehículos"))


def en_deposito(p):
    xy = entrada(p)
    return xy is not None and math.dist(p.pos(), xy) < 7


def abrir_deposito(p):
    if not en_deposito(p):
        return
    x, y = entrada(p)
    puerta = SimpleNamespace(x=x, y=y, mapa=p.mundo.id)
    def recoger(exp):
        if en_deposito(p) and exp in p.pd_deposito() and p.pd_recoger(exp, puerta):
            menu.refrescar(False)
    def filas():
        ops = []
        for exp in p.pd_deposito():
            tipo = (tr("{vehiculo}. Retirado por un delito.") if exp.get("por_delito", True)
                    else tr("{vehiculo}. Retirado por estacionamiento."))
            ops.append(Opcion(tr("Recoger {vehiculo} por {precio}").format(
                vehiculo=exp["nombre"], precio=euros(exp["precio"])), lambda exp=exp: recoger(exp),
                ayuda=tipo.format(vehiculo=exp["nombre"])))
        otros = estado(p).get("depositos", {}).get(p.mundo.id, [])
        t = ahora(p)
        otros[:] = [r for r in otros if r["hasta"] > t]
        for r in otros:
            tipo = (tr("{vehiculo}. Retirado por un delito.") if r["delito"]
                    else tr("{vehiculo}. Retirado por estacionamiento."))
            ops.append(Opcion(tipo.format(vehiculo=r["nombre"])))
        return ops or [Opcion(tr("No hay vehículos en el depósito."))]
    menu = Menu(p.app, tr("Depósito municipal de vehículos"), filas)
    p.app.abrir(menu)


def interactuar(p):
    if en_deposito(p):
        abrir_deposito(p)
        return True
    if (not p.en_servidor and not p.j.veh and activo(p) and any(
            math.hypot(s["x"] - p.j.x, s["y"] - p.j.y) < 3 for s in getattr(p.mundo, "aparcados", ()))):
        abrir(p)
        return True
    return False


def extender(p, v):
    if not activo(p) or v not in p.vehiculos or not EV._sin_conductor(p, v) or not _vehiculo(p, v):
        return
    t = ahora(p)
    z = _revisar(p, v, t)
    if not _amparado(p, z, t) and p.pagar(2):
        z["vence"], z["multa"] = max(z["vence"], t) + 60, None
        p.decir(tr("Quedan {n} minutos de aparcamiento.").format(n=math.ceil(z["vence"] - t)), True)


def permiso(p, z, tipo):
    d, t = estado(p), ahora(p)
    clave = _clave(z, tipo)
    if activo(p) and d["permisos"].get(clave, 0) <= t and p.pagar(oficinas()[tipo][2]):
        d["permisos"][clave] = t + DIAS * 1440
        p.decir(tr("Permiso activo en {zona}. Quedan {dias} días.").format(zona=rotulo(z, tipo), dias=DIAS), True)


def pagar(p, multa):
    multas = estado(p)["multas"]
    if multa not in multas or not p.pagar(MULTA):
        return
    multas.remove(multa)
    t = ahora(p)
    for v in p.vehiculos:
        z = getattr(v, "_parquimetro", None)
        if z and z["multa"] == multa["id"]:
            z["multa"], z["vence"] = None, max(z["vence"], t + GRACIA)
    p.decir(tr("Multa pagada."), True)


def _gps(p):
    x, y = p.pos()
    m = min(p.mundo.aparcados, key=lambda s: math.hypot(s["x"] - x, s["y"] - y), default=None)
    if m is None:
        return p.decir(tr("No hay plazas señalizadas en este mapa."), True)
    p.fijar_gps(m["x"], m["y"], tr("Parquímetro"))


def opciones(p):
    d = estado(p)
    filas = []
    if entrada(p):
        if en_deposito(p):
            filas.append(Opcion(tr("Depósito municipal de vehículos"), lambda: abrir_deposito(p)))
        else:
            filas.append(Opcion(tr("Marcar el depósito municipal en el GPS"), lambda: _marcar_deposito(p),
                                 ayuda=tr("Pulsa Intro en la entrada del depósito para recoger tus vehículos.")))
    if not activo(p):
        filas.append(Opcion(tr("Las normas de aparcamiento están desactivadas.")))
    elif not getattr(p.mundo, "aparcados", None):
        filas.append(Opcion(tr("No hay plazas señalizadas en este mapa.")))
    else:
        t = ahora(p)
        x, y = p.pos()
        zona_actual = zona(p, x, y)
        filas.append(Opcion(tr("Parquímetro más cercano en el GPS"), lambda: _gps(p)))
        propios = sorted((v for v in p.vehiculos if _vehiculo(p, v) and EV._sin_conductor(p, v)),
                         key=lambda v: v.dist(x, y))
        if not propios:
            filas.append(Opcion(tr("Deja el vehículo en la calle para usar el parquímetro.")))
        for v in propios:
            z = _revisar(p, v, t)
            if v.dist(x, y) < 8 and v is propios[0]:
                zona_actual = z
            sitio = rotulo(z, z["tipo"])
            nombre = tr("{vehiculo}. {zona}. Quedan {n} minutos.").format(
                vehiculo=v.nombre, zona=sitio, n=max(0, math.ceil(z["vence"] - t)))
            if _amparado(p, z, t):
                nombre = f'{v.nombre}. ' + (tr("Permiso de propietario en {zona}").format(zona=sitio)
                    if z["local"] in p.j.propiedades else sitio + ". " + tr("El permiso cubre tus vehículos en esta zona del barrio."))
                filas.append(Opcion(nombre))
            else:
                filas.append(Opcion(nombre + " " + tr("Ampliar una hora por {precio}").format(precio=euros(2)),
                                    lambda v=v: extender(p, v)))
        for tipo, (oficina, _, tasa) in enumerate(oficinas()):
            sitio = rotulo(zona_actual, tipo)
            vence = d["permisos"].get(_clave(zona_actual, tipo), 0)
            if vence > t:
                filas.append(Opcion(oficina + ". " + tr("Permiso activo en {zona}. Quedan {dias} días.").format(
                    zona=sitio, dias=math.ceil((vence - t) / 1440))))
            else:
                filas.append(Opcion(oficina + ". " + tr("Permiso de 30 días para {zona} por {precio}").format(
                    zona=sitio, precio=euros(tasa)), lambda tipo=tipo: permiso(p, zona_actual, tipo),
                    ayuda=tr("El permiso cubre tus vehículos en esta zona del barrio.")))
    for m in d["multas"]:
        filas.append(Opcion(tr("Pagar la multa de {vehiculo} en {zona} por {precio}").format(
            vehiculo=m["nombre"], zona=m["zona"], precio=euros(MULTA)), lambda m=m: pagar(p, m)))
    for exp in p.pd_deposito():
        if exp.get("estacionamiento"):
            def situar():
                c = min((l for l in p.mundo.lugares.values() if l.tipo == "comisaria"),
                        key=lambda l: math.dist(p.pos(), (l.x, l.y)), default=None)
                if c:
                    p.fijar_gps(c.x, c.y, c.nombre)
                else:
                    p.decir(tr("Acude a cualquier comisaría para recoger el vehículo."), True)
            filas.append(Opcion(tr("Recuperar {vehiculo} por {precio} en la comisaría más cercana").format(
                vehiculo=exp["nombre"], precio=euros(exp["precio"])), situar))
    return filas


def abrir(p):
    p.app.abrir(Menu(p.app, titulo(), lambda: opciones(p)))
