"""Dispositivo comprado y empuñado: munición nativa, sin proyectil ni daño ficticios."""
import copy

from .i18n import tr
from .menus import Menu, Opcion
from .trucos_armas import local

ID = "microfono_espia"
ARMA = {"id": ID, "nombre": tr("Micrófono y localizador"), "tipo": "explosivo", "vigilancia": True,
        "dano": 0, "alcance": 0, "radio": 0, "cadencia": .5, "precision": 1,
        "cargador": 1, "sonido": "notificacion", "ruido": 0, "precio": 350,
        "balas": 2, "precio_balas": 200, "unidad": tr("dispositivo|dispositivos"),
        "desc": tr("Se equipa desde I, Armas. Espacio a pie o Control desde un vehículo coloca un micrófono y localizador en el objetivo real seleccionado, a cualquier distancia del mapa actual, sin dañarlo. Si no hay un objetivo válido, abre una lista de personas, vehículos y edificios. Cada colocación nueva gasta un dispositivo; volver al mismo dispositivo no gasta otro. Se consulta en el móvil. Solo sin conexión.")}


def registrar(p):
    if local(p) and ID not in p.armas_d:
        p.armas_d[ID] = copy.deepcopy(ARMA)
        p.orden_armas.append(ID)


def equipado(p):
    return p.app.partida is p and local(p) and p.j.arma == ID and ID in p.j.armas and ID in p.armas_d


def disponible(p):
    m = p.j.armas.get(ID)
    return bool(equipado(p) and isinstance(m, dict) and
                (p.truco_municion(p.armas_d[ID]) or m.get("cargador", 0) > 0 or m.get("reserva", 0) > 0))


def consumir(p):
    """Una unidad al confirmar una colocación nueva; misma recarga que una granada."""
    if not disponible(p):
        return False
    m = p.j.armas[ID]
    if p.truco_municion(p.armas_d[ID]):
        m["cargador"] = max(1, m.get("cargador", 0))
        return True
    if m["cargador"] <= 0:
        m["reserva"] -= 1
        m["cargador"] = 1
    m["cargador"] -= 1
    if m["reserva"] > 0:
        m["reserva"] -= 1
        m["cargador"] = 1
    return True


def _plantar(p, o):
    from . import vigilancia_bugs as V
    if not equipado(p) or o not in V.objetivos(p):
        return False
    anterior = V.existente(p, o)
    if anterior:
        return bool(V.plantar_objetivo(p, o))  # el registro conserva el mismo dispositivo
    if not disponible(p):
        p.son("sin_balas")
        p.decir(tr('No te quedan: {nombre}.').format(nombre=p.armas_d[ID]["nombre"]), True)
        return False
    r = V.plantar_objetivo(p, o)
    if r is None:
        return False
    consumir(p)
    p.decir(tr("Dispositivo colocado en {nombre}. Escúchalo desde el móvil.").format(nombre=o.nombre), True)
    return True


def atacar(p):
    """Absorbe siempre esta herramienta, incluso si un guardado local entra en red."""
    if p.j.arma != ID:
        return False
    if not equipado(p):
        return True
    from . import vigilancia_bugs as V
    opciones = V.objetivos(p)
    p.j.t_ataque = p.armas_d[ID]["cadencia"]
    if p.objetivo is not None and p.objetivo in opciones:
        _plantar(p, p.objetivo)
        return True
    if not opciones:
        p.decir(tr("No hay objetivos reales disponibles para colocar el dispositivo."), True)
        return True

    escena = getattr(p, "_combate_interior", None)

    def elegir(o):
        if not p.app.pila or p.app.pila[-1] is not m:
            return
        from . import seguimiento_remoto
        colocado = seguimiento_remoto._en_sitio(p, escena, lambda: _plantar(p, o))
        if colocado and m in p.app.pila:
            p.app.cerrar(m)

    m = Menu(p.app, tr("Colocar micrófono y localizador"),
             [Opcion(o.nombre, lambda o=o: elegir(o), ayuda=p.armas_d[ID]["desc"]) for o in opciones])
    p.app.abrir(m)
    return True


def opciones_armas(p, comprar, factor, caja=None, cotizar=None):
    if not local(p) or ID not in p.armas_d:
        return []
    from .combate import ayuda_arma
    a = p.armas_d[ID]
    precio = int(a["precio_balas" if ID in p.j.armas else "precio"] * factor)
    op = Opcion(tr("{nombre}: {precio} euros").format(nombre=a["nombre"], precio=precio),
                   comprar(a), ayuda=ayuda_arma(a))
    return [caja.arma(op, a, factor, cotizar, permiso=lambda: local(p)) if caja else op]
