"""Comprar edificios vacíos, rehabilitarlos y recuperar componentes reales.

El estado pertenece a la partida local, nunca a los datos compartidos del mapa.
Los lugares conservan su identidad y sus misiones aunque cambie su propietario.
"""
import math

from .i18n import tr
from .menus import Menu, Opcion
from . import fabricacion_vehiculos, recursos_infinitos as RI


COMPONENTES = RI.COMPONENTES
EDIFICIOS = {
    "fabrica": {"precio": 125000, "obras": 45000, "horas": 8, "ingresos": 600, "reciclaje": True},
    "pl_control": {"precio": 200000, "obras": 80000, "horas": 12, "ingresos": 800, "reciclaje": False},
}


def local(p):
    return not (getattr(p, "en_servidor", False) or getattr(p.app, "enlace", None)
                or p.online_activo() or p.es_anfitrion())


def _entero(valor, defecto=0):
    try:
        numero = float(valor)
        return max(0, int(numero)) if math.isfinite(numero) else defecto
    except (ValueError, TypeError, OverflowError):
        return defecto


def ficha(l):
    """Los mods pueden señalar explícitamente otro edificio rehabilitable."""
    base = EDIFICIOS.get(l.id)
    extra = l.get("rehabilitable")
    if base is None and not extra:
        return None
    datos = dict(base or {"precio": 60000, "obras": 20000, "horas": 6, "ingresos": 300, "reciclaje": False})
    if isinstance(extra, dict):
        for clave in ("precio", "obras", "horas", "ingresos"):
            if clave in extra:
                datos[clave] = _entero(extra[clave], datos[clave])
        datos["reciclaje"] = bool(extra.get("reciclaje", datos["reciclaje"]))
    datos["precio"] = max(1, datos["precio"])
    datos["obras"] = max(1, datos["obras"])
    datos["horas"] = max(1, min(24, datos["horas"]))
    return datos


def estados(p):
    if not isinstance(getattr(p.j, "rehabilitaciones", None), dict):
        p.j.rehabilitaciones = {}
    return p.j.rehabilitaciones


def restaurado(p, l):
    e = estados(p).get(l.id)
    return bool(local(p) and ficha(l) and l.id in p.j.propiedades
                and isinstance(e, dict) and e.get("restaurado") is True)


def dato_negocio(p, l, clave, defecto=0):
    if restaurado(p, l) and clave in ("precio", "ingresos"):
        return ficha(l)[clave]
    return l.get(clave, defecto)


def _aqui(p, l):
    mundo = getattr(p, "_necesidades_mapa_exterior", None) or p.mundo.id
    if mundo != l.mapa or p.lugares.get(l.id) is not l:
        return False
    if getattr(p, "_local", None) is l:
        return True
    return math.hypot(p.pos()[0] - l.x, p.pos()[1] - l.y) <= 30


def comprar(p, l):
    f = ficha(l)
    if not local(p) or f is None or not _aqui(p, l) or l.id in p.j.propiedades:
        return False
    if not p.pagar_sin_fiar(f["precio"]):
        return False
    p.j.propiedades.append(l.id)
    estados(p)[l.id] = {"restaurado": False, "comprado": p.dia}
    p.son("mision_ok", cat="interfaz")
    p.decir(tr("Compras {nombre}. Antes de abrir el negocio hay que restaurar el edificio.").format(nombre=l.nombre), True)
    return True


def restaurar(p, l):
    f = ficha(l)
    if not local(p) or f is None or not _aqui(p, l) or l.id not in p.j.propiedades or restaurado(p, l):
        return False
    if not p.pagar_sin_fiar(f["obras"]):
        return False
    p.pasar_horas(f["horas"])
    return terminar_obra(p, l)


def terminar_obra(p, l):
    f = ficha(l)
    if not local(p) or f is None or l.id not in p.j.propiedades or restaurado(p, l):
        return False
    anterior = estados(p).get(l.id)
    estados(p)[l.id] = dict(anterior if isinstance(anterior, dict) else {}, restaurado=True, terminado=p.dia)
    p.hon_emp(l)
    p.j.stats["edificios_restaurados"] = p.j.stats.get("edificios_restaurados", 0) + 1
    p.son("mision_ok", cat="interfaz")
    p.decir(tr("{nombre} está restaurado y abre como negocio. Su ingreso base es de {euros} euros al día.").format(
        nombre=l.nombre, euros=f["ingresos"]), True)
    return True


def candidato(p):
    v = p.j.veh or p.tu_vehiculo(30)
    return v if v is not None and v in p.vehiculos and not v.muerto else None


def motivo_reciclaje(p, l, v):
    if getattr(v, "vehiculo_inventario", None):
        return p.motivo_ajeno(v)
    if not restaurado(p, l) or not ficha(l)["reciclaje"] or not _aqui(p, l):
        return tr("Lleva el vehículo a tu fábrica restaurada.")
    if v is None or v not in p.vehiculos or v.muerto or getattr(v, "reciclado", False):
        return tr("Ese vehículo ya no está disponible.")
    if candidato(p) is not v or math.hypot(v.x - l.x, v.y - l.y) > 35:
        return tr("Acerca el vehículo a la fábrica.")
    from .trucos_contacto import altura
    if abs(v.vel) > 0.1 or altura(p, v) > 0 or getattr(v, "alt", 0) > 0 or getattr(v, "ardiendo", -1) >= 0:
        return tr("Detén y aterriza el vehículo; no puede estar ardiendo.")
    if v.tag or getattr(v, "alquilado", False) or getattr(v, "con_chofer", False) or hasattr(v, "_rv_propietario"):
        return tr("Termina el encargo o devuelve el vehículo prestado antes de entregarlo.")
    if getattr(p, "trabajo", None) or getattr(p, "_tr_ferro_cabina", None):
        return tr("Termina el servicio antes de entregar el vehículo.")
    if any(not q.muerto for q in getattr(v, "pasajeros", ())) or any(
            not q.muerto and getattr(q, "veh", None) is v for q in p.personas):
        return tr("Los pasajeros deben bajar antes de entregar el vehículo.")
    return ""


def rendimiento(v):
    masa = max(50, _entero(v.modelo.get("masa"), 1200))
    estado = max(0.0, min(1.0, float(v.salud) / max(1.0, float(v.salud_max))))
    return max(1, int(masa / 100 * (0.5 + estado * 0.5)))


def reciclar(p, l, v):
    motivo = motivo_reciclaje(p, l, v)
    if motivo:
        p.decir(motivo, True)
        return 0
    cantidad = rendimiento(v)
    # El propio objeto queda consumido antes de entregar nada: una confirmación
    # antigua, el guardado o Mis vehículos nunca pueden volver a venderlo.
    barco = p.j.barco_actual
    if (v.modelo.get("barco") and getattr(v, "propio", False) and isinstance(barco, dict)
            and barco.get("modelo") == v.modelo["id"]):
        # La ficha de amarre nativa acompaña al barco propio que se ha traído.
        # Retirarla evita que el rescate vuelva a remolcar el casco desmontado.
        p.j.barco_actual = None
    if p.j.veh is v:
        p.salir_vehiculo(forzado=True)
    v.reciclado = True
    v.mio = False
    if getattr(p, "ultimo_veh", None) is v:
        p.ultimo_veh = None
    p.quitar_vehiculo(v)
    p.j.objetos[COMPONENTES] = _entero(p.j.objetos.get(COMPONENTES)) + cantidad
    p.j.stats["vehiculos_reciclados"] = p.j.stats.get("vehiculos_reciclados", 0) + 1
    p.son("mision_ok", cat="interfaz")
    p.decir(tr("Entregas {nombre} para desmontarlo y recuperas {cantidad} componentes de vehículos. El vehículo desaparece definitivamente.").format(
        nombre=v.nombre, cantidad=cantidad), True)
    return cantidad


def confirmar_reciclaje(p, l, v):
    motivo = motivo_reciclaje(p, l, v)
    if motivo:
        p.decir(motivo, True)
        return
    def si():
        p.app.cerrar(m)
        reciclar(p, l, v)
    m = Menu(p.app, tr("¿Desmontar definitivamente {nombre} para obtener {cantidad} componentes?").format(
        nombre=v.nombre, cantidad=rendimiento(v)), [
        Opcion(tr("No, conservar el vehículo"), lambda: p.app.cerrar(m), ayuda=tr("Vuelve sin entregar nada.")),
        Opcion(tr("Sí, entregar el vehículo"), si, ayuda=tr("Retira ese vehículo y entrega los componentes una sola vez. No se puede recuperar el vehículo."))])
    p.app.abrir(m)


def menu_componentes(p):
    from . import realismo_vehiculos as RV
    def reparar():
        v = candidato(p)
        if v is None:
            return p.decir(tr("Sube al vehículo que quieres reparar o déjalo cerca."), True)
        resultado = RV.reparar_con_componentes(p, v)
        if resultado.get("texto"):
            p.decir(resultado["texto"], True)
        m.refrescar()
    m = Menu(p.app, lambda: tr("Piezas de máquinas y tecnología infinitas") if RI.piezas(p) else
             tr("Componentes de vehículos: {cantidad}").format(cantidad=_entero(p.j.objetos.get(COMPONENTES))), [
        Opcion(tr("Reparar el vehículo que ocupas o acabas de dejar cerca"), reparar,
               ayuda=RI.ayuda(p, "piezas_infinitas") if RI.piezas(p) else
               tr("Consume componentes reales según los daños, el pinchazo y la revisión pendiente. No añade combustible. El truco de vehículo indestructible exime solo al vehículo que ocupas."))])
    p.app.abrir(m)


def menu(p, l):
    def hacer(f):
        f(p, l)
        m.refrescar()
    def opciones():
        f = ficha(l)
        if not local(p) or f is None:
            return [Opcion(tr("La restauración de edificios es para partidas locales"), ayuda=tr("El servidor mantiene sus propias propiedades."))]
        if l.id not in p.j.propiedades:
            return [Opcion(tr("Comprar el edificio abandonado: {euros} euros").format(euros=f["precio"]), lambda: hacer(comprar),
                           ayuda=tr("Compra el inmueble con tu dinero. Las obras se pagan aparte; sus lugares y misiones conservan su identidad."))]
        if not restaurado(p, l):
            return [Opcion(tr("Restaurar y abrir el negocio: {euros} euros y {horas} horas").format(euros=f["obras"], horas=f["horas"]), lambda: hacer(restaurar),
                           ayuda=tr("Paga las obras una sola vez. Después el negocio participa en los ingresos diarios y se puede dirigir como los demás."))]
        from . import menus_honrado
        ops = [Opcion(lambda: tr("Negocio restaurado: {euros} euros al día").format(euros=p.ingreso_negocio(l)),
                      ayuda=tr("Los ingresos diarios usan la gestión, el personal y las mejoras normales del negocio."))]
        if f["reciclaje"]:
            v = candidato(p)
            if v is not None:
                ops.append(Opcion(tr("Desmontar {nombre}: {cantidad} componentes").format(nombre=v.nombre, cantidad=rendimiento(v)),
                                  lambda v=v: confirmar_reciclaje(p, l, v), ayuda=tr("Admite cualquier clase de vehículo que hayas traído, detenido, en tierra y sin pasajeros ni encargos. Pide confirmación y lo retira definitivamente.")))
            ops.append(Opcion(tr("Tus componentes y reparaciones"), lambda: menu_componentes(p),
                              ayuda=tr("Consulta los componentes recuperados y utilízalos para reparar un vehículo.")))
        return ops + fabricacion_vehiculos.opciones_fabrica(p, l) + menus_honrado.opciones_negocio(p, l, lambda: m.refrescar())
    m = Menu(p.app, lambda: l.nombre + ". " + tr("Restauración y negocio"), opciones)
    p.app.abrir(m)


def opciones_lugar(p, l, menu_lugar):
    if not local(p) or not ficha(l) or getattr(menu_lugar, "_rehabilitacion", False):
        return
    menu_lugar._rehabilitacion = True
    def opciones():
        return [Opcion(tr("Edificio abandonado: comprar, restaurar y dirigir"), lambda: menu(p, l),
                   ayuda=tr("Abre la compra y restauración del edificio. Una fábrica restaurada puede transformar vehículos en componentes para reparaciones."))]
    from .menus import ampliar_menu
    ampliar_menu(menu_lugar, "rehabilitacion", opciones)
