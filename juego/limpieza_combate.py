"""Q fija un blanco para el combate. Sin una elección expresa los mandos son de trabajo."""
import math

from . import equipo_especial, implementos_montados, maquinas_limpieza as ML, posesion_estado, puesto_fijo
from . import grafiti, productos_limpieza, saneamiento, seleccion_robo, trucos_armas
from .i18n import tr


def accion(p):
    """Devuelve si la tecla es del equipo y, solo para el combate, su perfil de ataque."""
    j = p.j
    a = p.armas_d.get(j.arma, {})
    envase = ML.es_producto(p, j.arma)
    montada = j.veh and j.arma == "punos" and j.veh.modelo.get("equipo_limpieza")
    if (not envase and not montada and a.get("especial") != "limpieza") or posesion_estado.activa(p) or puesto_fijo.perfil(p) is not None:
        return False, None
    if (j.t_ataque > 0 or p.transicion or equipo_especial.incapacitado(p, j)
            or not p.sis.salud_social.puede_combatir() or j.veh and not puesto_fijo.conductor(p)):
        return True, None
    fijado = (p.objetivo is not None and seleccion_robo.obtener_seleccion(p) is p.objetivo
              and p._seleccion_explicita.get("origen") == "q")
    if envase:
        if j.arma not in ML.productos(p):
            p.decir(tr("Equipo no disponible."), True)
        elif j.arma == "envase_aerosol" and not (j.veh or p.nadando or p.caida):
            return True, ML.producto(p, j.arma)
        elif j.veh or not fijado or p.nadando or p.caida:
            p.decir(tr("A pie, fija un blanco con Q antes de lanzar el producto."), True)
        else:
            return True, ML.producto(p, j.arma)
        return True, None
    ident = j.veh.modelo.get("familia_local") if montada else j.arma
    a = next((m for m in ML.disponibles(p) if m["id"] == ident), None)
    if a is None:
        p.decir(tr("El equipo de mano se usa a pie. Para trabajar al volante, selecciona los puños en un vehículo de limpieza."), True)
        return True, None
    if fijado:
        return True, a
    j.t_ataque = a["cadencia"]
    if not saneamiento.usar(p, ident):
        p.decir(tr("Equipo no disponible."), True)
    return True, None


def preparar(p, a):
    """Un blanco inalcanzable o protegido nunca se sustituye por otra persona."""
    if a.get("producto") == "aerosol":
        if equipo_especial.local(p) and grafiti.usar(p, a):
            p._t_ultimo_ataque = p.t
            if p.rendido:
                p._romper_rendicion(tr("Atacas con las manos arriba: se acabó la rendición."))
        return False
    arrojable = a.get("especial") == "limpieza" and not p.j.veh and trucos_armas.activo(p, "armas_arrojadizas")
    q = implementos_montados.blanco(p, a, arrojable or trucos_armas.activo(p, "alcance_mapa"))
    if q is None or q is not p.objetivo or not equipo_especial.vision(p, p.j, q):
        p.decir(tr("No puedes alcanzar ese blanco con este equipo."), True)
        return False
    if arrojable and trucos_armas.lanzar(p, a):
        p._t_ultimo_ataque = p.t
        return False
    if a.get("especial") != "envase":
        return ML.consumir(p, a["id"], blanco=q)
    if not productos_limpieza.gastar(p, a["producto"], "arma"):
        return False
    if a["usos"] == 1:
        p.j.arma = "punos"
        p.decir(tr("Se acabó el producto. Vuelves a los puños."), True)
    return True


def aire(p, a, q):
    """La corriente desplaza a pie y por el suelo. Nunca arrastra pasajeros ni atraviesa paredes."""
    if (a.get("especial") != "limpieza" or a["tarea"] not in ("soplar", "aspirar")
            or q.muerto or q.salud <= 0 or q not in p.personas or getattr(q, "veh", None)
            or getattr(q, "alt", 0) or getattr(q, "volando", False) or not trucos_armas.valido(p, q)
            or any(q in getattr(v, "pasajeros", ()) or q is getattr(v, "conductor", None) for v in p.vehiculos)):
        return
    x, y = p.pos()
    dx, dy = q.x - x, q.y - y
    d = math.hypot(dx, dy)
    if d < .01:
        return
    recorrido = a["rendimiento"]
    if a["tarea"] == "aspirar":
        recorrido = -min(recorrido, max(0., d - (2.5 if p.j.veh else 1.)))
    pasos = math.ceil(abs(recorrido) * 4)
    for _ in range(pasos):
        nx, ny = q.x + dx / d * recorrido / pasos, q.y + dy / d * recorrido / pasos
        if not p.mundo.transitable(nx, ny) or p.mundo.superficie(nx, ny) == "agua":
            break
        q.x, q.y = nx, ny
