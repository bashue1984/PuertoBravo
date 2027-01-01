"""Conversión local, una vez por vehículo real o viaje público activo."""
import math

import pygame

from .i18n import tr
from . import seleccion_robo, pacifismo, acompanantes_comunidad, embarque_pasaje
from .vehicle_values import FALLBACK_EUROS, REFERENCE_EUROS


def local(p):
    return (not p.en_servidor and not p.online_activo() and not p.es_anfitrion()
            and getattr(p.app, "enlace", None) is None and p.app.partida is p)


def enabled(p):
    return local(p) and p.truco("convertir_vehiculo")


def quote(p, v):
    """Estimación congelada de vehículo completo; no su precio de desguace."""
    model = getattr(v, "_truco_modelo", None) or v.modelo
    ident = model.get("id")
    ident = {"ferro_regional": "tren", "ferro_mercancias": "tren", "ferro_tranvia": "tranvia"}.get(ident, ident)
    if getattr(v, "conversion_reference", None) == "helicoptero_policia":
        ident = "helicoptero_policia"
    if getattr(v, "ia", None) == "heli_policia" or (getattr(p, "heli", None) or {}).get("veh") is v:
        ident = "helicoptero_policia"
    if ident in REFERENCE_EUROS:
        return REFERENCE_EUROS[ident]
    value = model.get("valor_real_euros")
    if not isinstance(value, bool):
        try:
            if math.isfinite(float(value)) and float(value) > 0:
                return max(1, int(value))
        except (TypeError, ValueError, OverflowError):
            pass
    kind = "air" if model.get("vuela") else "water" if model.get("barco") else "land"
    return FALLBACK_EUROS[kind]


def _retirar_fichas(p, v):
    """Solo identidades exactas; otros vehículos del mismo modelo permanecen."""
    numero, token = getattr(v, "mio_n", None), getattr(v, "_rv_id", None)
    def misma(f):
        return isinstance(f, dict) and ((numero and f.get("n") == numero)
                    or (token and f.get("realismo_vehiculo", {}).get("_rv_id") == token))
    p.mis_lejos[:] = [f for f in p.mis_lejos if not misma(f)]
    if misma(getattr(p, "veh_fuera", None)):
        p.veh_fuera = None
    for g in p.j.garajes.values():
        g[:] = [f for f in g if not misma(f)]
    p.j.seguro_pend[:] = [f for f in p.j.seguro_pend if not misma(f.get("ficha"))]
    pendientes = getattr(p, "_rv_pendientes", None)
    if isinstance(pendientes, list):
        pendientes[:] = [f for f in pendientes if not misma(f)]
    for m in getattr(p, "_rv_mapas", {}).values():
        if isinstance(m, dict) and isinstance(m.get("vehiculos"), list):
            m["vehiculos"][:] = [f for f in m["vehiculos"] if not misma(f)]
    if getattr(p, "_rv_antes", None):
        p._rv_antes = {k: a for k, a in p._rv_antes.items() if a[0] is not v}


def _gps_sin(gps, v):
    if not isinstance(gps, dict):
        return gps
    if "anterior" in gps:
        gps["anterior"] = _gps_sin(gps["anterior"], v)
    return gps.get("anterior") if gps.get("cosa") is v or gps.get("sigue") is v else gps


def _limpiar(p, v):
    from . import air_services, trucos_trabajos, trucos_servicio_ferro, agua_libre
    ocupado = p.j.veh is v
    mar = p.mundo.tipo == "mar"
    posicion_agua = (v.x, v.y)
    salida_agua = agua_libre.estado_salida(p, v) if mar and ocupado else None
    model = getattr(v, "_truco_modelo", None) or v.modelo
    barco = p.j.barco_actual
    if (ocupado and model.get("barco") and barco and barco.get("modelo") == model.get("id")
            and not getattr(v, "robado", False) and getattr(v, "propio", False)):
        p.j.barco_actual = None
    air_services.detach(p, v)
    if (getattr(p, "heli", None) or {}).get("veh") is v:
        from .calle import aj
        p.heli, p.t_heli = None, p.t + aj("helicoptero_vuelve")
    for key in ("ambulancia", "chofer", "secuestro", "vuelo_trabajo"):
        if (getattr(p, key, None) or {}).get("veh") is v:
            setattr(p, key, None)
            if key == "ambulancia":
                p.t_ambulancia = p.t + 60.
            if key == "chofer":
                v.con_chofer = False
    c = getattr(p, "_tr_ferro_cabina", None)
    if c is not None and getattr(c, "_tr_vehiculo_vuelo", None) is v:
        trucos_servicio_ferro.finalizar(c, "convertido")
    if ocupado:
        trucos_trabajos.cancelar(p)
        p.parar_paseo()
        p.pesca = None
    embarque_pasaje.desembarcar(p, v)
    if getattr(v, "pasajeros", None):
        p.bajar_enemigos(v)
    # No explosión ni siniestro; el objetivo de persecución se confirma solo
    # después del pago efectivo de la conversión, nunca al empezar a retirarlo.
    if ocupado:
        p.salir_vehiculo(forzado=True)
    if p.tr_volador is v:
        p.tr_volador = None
    if getattr(v, "_truco_modelo", None) is not None:
        v.modelo = v._truco_modelo
    job = p.trabajo or {}
    if job.get("veh") is v or job.get("patrulla") is v:
        p.terminar_trabajo(tr("El vehículo se convierte en dinero y termina su servicio sin premio."))
    mission = p.mision or {}
    from . import misiones_captura
    if not misiones_captura.estado(p, v) and (mission.get("veh") is v or mission.get("veh_objetivo") is v or v in mission.get("veh_enemigos", [])):
        p.abandonar_mision()
    if v.plaza is not None:
        p.plazas_usadas.add(v.plaza)
    _retirar_fichas(p, v)
    from . import minas_persistentes
    minas_persistentes.retirar_vehiculo(p, v)
    v.mio = False
    if v in p.vehiculos:
        p.quitar_vehiculo(v)
    else:
        v.callar()
        v.muerto = True
    if p.ultimo_veh is v:
        p.ultimo_veh = None
    if p.objetivo is v:
        p.objetivo = None
    p.gps = _gps_sin(p.gps, v)
    p.gps_cancelado = _gps_sin(getattr(p, "gps_cancelado", None), v)
    p.radar_lista, p.radar_idx = [], -1
    if mar and ocupado:
        agua_libre.caer_al_agua(p, *posicion_agua, estado=salida_agua)
    return p.j.veh is not v and v not in p.vehiculos and v.muerto


def _pagar(p, euros, nombre, marcar=True):
    p.j.dinero += euros
    p.j.stats["dinero_ganado"] = p.j.stats.get("dinero_ganado", 0) + euros
    p.j.stats["vehiculos_convertidos"] = p.j.stats.get("vehiculos_convertidos", 0) + 1
    if marcar:
        p.trucos_usar()
    p.son("dinero", cat="interfaz")
    return tr("{nombre} desaparece y te pagan {euros} euros por él.").format(nombre=nombre, euros=euros)


def convert_occupied(p, *, action=False):
    from .trucos import POR_ID
    if not local(p) or not (enabled(p) or action and not p.trucos_motivo(POR_ID["vender_vehiculo"])):
        return False, tr("Activa la conversión de vehículos en tu partida local.")
    v = p.j.veh
    if getattr(v, "vehiculo_inventario", None):
        return False, p.motivo_ajeno(v)
    if p.sis.rutinas_vehiculos.protegido(v):
        return False, tr("Ese vehículo pertenece a alguien de tu núcleo. No puedes tomar sus pertenencias.")
    if (p.transicion or v is None or v not in p.vehiculos or v.muerto
            or getattr(v, "_convertido", False) or getattr(v, "_convirtiendo", False)):
        return False, tr("No estás dentro de un vehículo disponible.")
    euros, nombre = quote(p, v), v.nombre
    v._convirtiendo = True
    try:
        if not _limpiar(p, v):
            return False, tr("No se ha podido retirar el vehículo con seguridad. No se paga nada.")
        v._convertido = True
        texto = _pagar(p, euros, nombre, marcar=not action)
        from . import misiones_captura
        misiones_captura.convertido(p, v)
        return True, texto
    finally:
        v._convirtiendo = False


def convert_target(p, v):
    """El vehículo fijado: retirada exacta sin cambiar el vehículo del jugador."""
    from . import target_conversion
    if not enabled(p) or p.transicion or not target_conversion.valido(p, v):
        return False, tr("No tienes un objetivo real disponible elegido con Q, Tabulador o B.")
    euros, nombre = quote(p, v), v.nombre
    v._convirtiendo = True
    try:
        if not _limpiar(p, v):
            return False, tr("No se ha podido retirar el vehículo con seguridad. No se paga nada.")
        v._convertido = True
        texto = _pagar(p, euros, nombre)
        from . import misiones_captura
        misiones_captura.convertido(p, v)
        return True, texto
    finally:
        v._convirtiendo = False


def _viaje(p, pantalla):
    """Los viajes sin objeto Vehiculo terminan mediante su llegada nativa."""
    from .pantallas import Viaje, LineaTranvia
    from .ferrocarril import Cabina
    if not enabled(p) or pantalla not in p.app.pila or getattr(pantalla, "hecho", False) or getattr(pantalla, "_convertido", False):
        return False, tr("No hay un viaje disponible para convertir.")
    if isinstance(pantalla, Viaje):
        ident = {"tren": "tren", "tranvia": "tranvia", "avion": "avion_pasajeros", "avioneta": "avioneta"}.get(pantalla.medio)
        ident = ident or ("helicoptero" if pantalla.vuelo else "autobus" if pantalla.autobus else "taxi")
        pantalla._fin()
    elif isinstance(pantalla, LineaTranvia) and pantalla.paradas:
        ident = "tranvia"
        embarcados = [t for t in p.tranvias if t.get("a_bordo")]
        pantalla.pasadas += 1
        pantalla._fin(pantalla.paradas[pantalla.i])
        for t in embarcados:
            if t.get("canal") is not None:
                t["canal"].parar()
            if t in p.tranvias:
                p.tranvias.remove(t)
    elif isinstance(pantalla, Cabina):
        if pantalla.sv.get("prestamo_nucleo"):
            return False, tr("El conductor te ha prestado el vehículo. No puedes venderlo.")
        if pantalla.sv.get("vehiculo_inventario"):
            return False, tr("Este vehículo está protegido. Solo se puede guardar en el inventario.")
        ident = "tranvia" if pantalla.tranvia else "tren"
        t = pantalla.sv.get("tranvia_mundo")
        reutilizado = getattr(pantalla, "_tr_reutilizar", None)
        pantalla._terminar("convertido")
        if t is not None:
            if t.get("canal") is not None:
                t["canal"].parar()
            if t in p.tranvias:
                p.tranvias.remove(t)
        if reutilizado is not None:
            _retirar_fichas(p, reutilizado)
            reutilizado.mio = False
            reutilizado.muerto = True
            if reutilizado in p.vehiculos:
                p.quitar_vehiculo(reutilizado)
            if p.ultimo_veh is reutilizado:
                p.ultimo_veh = None
    else:
        return False, tr("No hay un viaje disponible para convertir.")
    if not pantalla.hecho or pantalla in p.app.pila:
        return False, tr("No se ha podido terminar el viaje con seguridad. No se paga nada.")
    pantalla._convertido = True
    return True, _pagar(p, REFERENCE_EUROS[ident], (p.modelos.get(ident) or {}).get("nombre", pantalla.destino if isinstance(pantalla, Viaje) else ident))


def _teletransportar_viaje(p, pantalla):
    """El destino real de la pantalla; nunca completa paradas intermedias."""
    from .pantallas import Viaje, LineaTranvia
    from .ferrocarril import Cabina
    if isinstance(pantalla, Viaje):
        pantalla._fin()
    elif isinstance(pantalla, LineaTranvia) and pantalla.i < len(pantalla.paradas):
        pantalla.pasadas += 1
        pantalla._fin(pantalla.paradas[pantalla.i])
    elif isinstance(pantalla, Cabina):
        c = pantalla
        st = c.proxima()
        if st is None or c.terminando is not None:
            p.decir(tr("No tienes nada fijado con la Q ni ningún destino en el GPS."), True)
            return
        # Cada pulsación llega a la próxima estación del servicio. Las puertas,
        # viajeros y descarga conservan sus reglas nativas, sin inventar tiempo.
        if c.puertas:
            c._puertas()
        if c.en_anden:
            c._dejar_anden()
        c.s = c.s_previa = st["s"]
        c.v = c.v_previa = 0.
        c.mando = 0
        c.emergencia = c.seguridad = False
        c._estaciones(0.)
        c._sonido(0.)
    else:
        p.decir(tr("No tienes nada fijado con la Q ni ningún destino en el GPS."), True)
        return
    acompanantes_comunidad.reunir(p)
    p.trucos_usar()


def tecla(p, ev, pantalla=None):
    """Función lógica remapeada; nunca depende de `unicode` (¬ en teclados UK)."""
    alias = ev.key == pygame.K_u and bool(ev.mod & pygame.KMOD_SHIFT)
    if (ev.key != pygame.K_BACKQUOTE and not alias) or ev.mod & (pygame.KMOD_CTRL | pygame.KMOD_ALT):
        return False
    if not local(p):
        return False
    vender = not alias and bool(ev.mod & pygame.KMOD_SHIFT)
    if vender and pacifismo.activo(p) and p.truco_guardado("convertir_vehiculo"):
        pacifismo.avisar(p)
        return True
    if not (enabled(p) if vender else p.truco("teletransporte_u")):
        return False
    if not getattr(ev, "nueva_pulsacion", not getattr(ev, "repeat", False)):
        return True
    if pantalla is not None and (p.app.pila[-1] is not pantalla or getattr(pantalla, "hecho", False)):
        return True
    elegida, elegido = seleccion_robo.estado(p)
    if not vender:
        if pantalla is None:
            p.truco_u()
        elif elegida and not seleccion_robo.ruta_elegida(p):
            # Salir sin disparar la llegada al destino anterior, solo tras éxito.
            p.truco_u(al_teletransportar=pantalla.salir_teletransporte)
        elif getattr(pantalla, "v", None) is p.j.veh and p.j.veh is not None:
            # Crucero ya tiene un destino elegido. El GPS de la calle puede
            # seguir apuntando al coche de salida y no sustituye esa travesía.
            pantalla._llegar()
            p.trucos_usar()
        else:
            _teletransportar_viaje(p, pantalla)
        return True
    if elegida and (elegido is None or elegido is not p.j.veh) or pantalla is None and p.j.veh is None:
        from . import target_conversion
        # También una elección caducada bloquea la venta del vehículo ocupado.
        vendido, texto = target_conversion.convertir(p)
    elif pantalla is not None and p.j.veh is None:
        vendido, texto = _viaje(p, pantalla)
    else:
        if pantalla is not None and not getattr(p.j.veh, "vehiculo_inventario", None):
            # Solo la venta del vehículo ocupado termina su travesía.
            pantalla.hecho = True
            pantalla._callar()
            p.app.cerrar(pantalla)
        vendido, texto = convert_occupied(p)
    if vendido:
        texto += p.sis.nucleo.conversion_alienigena()
    p.decir(texto, True)
    return True
