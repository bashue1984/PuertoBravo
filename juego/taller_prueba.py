"""Salida confirmada con el vehículo real de un cliente del taller."""
from . import espiritu_estado as E, posesion_estado as PE, realismo_vehiculos as RV
from .i18n import tr
from .menus import Menu


def salir_con_coche(pantalla, v):
    """Convierte la prueba con F en conducción y cierra solo este turno."""
    p, app, t = pantalla.p, pantalla.app, pantalla.turno
    j, c = p.j, t.coche
    if (not E.local(p) or not E.puede_actuar(p) or PE.activa(p)
            or t.p is not p or p.app is not app or p not in app.pila or app.pila[-1] is not pantalla
            or t.terminado or t.suelto or t.modo not in ("normal", "medio", "noche", "suelto_taller")
            or not c or not c.get("cliente") or c.get("red") or c.get("vehiculo") is not v
            or p.mundo.id != t.l.mapa or p.transicion or j.salud <= 0
            or j.veh is not v or not RV.actor(p, v) or v.tag != "taller_cliente"):
        return False

    # Un diálogo de historia, un viaje u otra actividad no pertenecen al turno.
    menus = app.pila[app.pila.index(p) + 1:-1]
    if any(not isinstance(m, Menu) or not m.escapable for m in menus):
        return False

    # F solo reservó el asiento para la prueba. Ahora la entrada normal
    # prepara motor, radio y mandos en este mismo vehículo. Si se deniega,
    # el jugador conserva el asiento de prueba y el encargo sigue abierto.
    j.veh = None
    try:
        p._subir(v, False, callar=True)
        if j.veh is not v:
            return False
    finally:
        if j.veh is None:
            j.veh = v

    # El préstamo para reparar puede haber marcado el coche como ajeno.
    # La apropiación ocurre aquí, una vez, sin devolverlo al cerrar el taller.
    del c["vehiculo"]
    v.tag = None
    for clave in ("_rv_propietario", "_rv_prestamo_ia", "_rv_prestamo_ocupado"):
        v.__dict__.pop(clave, None)
    v.propio, v.robado = True, True
    j.stats["vehiculos_robados"] += 1
    p.ventanilla_al_robar(v)
    p.delito(0.5, tr("robo de vehículo"), denuncia=True)

    # «Atendidos» incluye a los que rechazaron el presupuesto. Solo cuentan
    # los entregados, nunca el coche que se lleva el jugador.
    if t.entregados:
        t.atendidos = t.entregados
        pantalla.terminar()
    else:
        # Sin entregas no hay salario, plus de orden ni jornada para la pensión.
        t.terminado = True
        app.cerrar(pantalla)
        if t.minutos > 0:
            p.pasar_horas(t.minutos / 60.)

    # El paso del tiempo puede haber abierto otros avisos. Solo cerramos
    # los menús que ya estaban bajo el taller, mediante el ciclo normal.
    for m in reversed(menus):
        if m in app.pila:
            app.cerrar(m)
    return True
