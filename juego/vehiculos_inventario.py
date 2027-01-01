"""Vehículos portátiles de la partida local. Una ficha por modelo, también durante un préstamo."""
from copy import deepcopy
from types import SimpleNamespace

import pygame

from . import astillero, coche_pareja, espiritu_estado, seleccion_robo, vehicle_conversion as conversion
from .i18n import tr
from .menus import Menu, Opcion


def registros(p):
    if not isinstance(p.j.flota_portatil.unidades, dict):
        p.j.flota_portatil.unidades = {}
    return p.j.flota_portatil.unidades


def activo(p, modelo):
    cabina = getattr(p, "_tr_ferro_cabina", None)
    return (getattr(p.j.veh, "vehiculo_inventario", None) == modelo
            or (getattr(cabina, "sv", None) or {}).get("vehiculo_inventario") == modelo
            or any(isinstance(getattr(s, "sv", None), dict) and s.sv.get("vehiculo_inventario") == modelo
                   for s in p.app.pila))


def ficha(p, v):
    modelo = (getattr(v, "_truco_modelo", None) or v.modelo)["id"]
    datos = p._ficha_garaje(v)
    datos.update(modelo=modelo, rumbo=v.rumbo)
    for k in ("robado", "alquilado", "de_trabajo", "fianza_taxi", "tr_ferro_token"):
        datos.pop(k, None)
    if getattr(v, "conversion_reference", None) == "helicoptero_policia" or v.ia == "heli_policia":
        datos["conversion_reference"] = "helicoptero_policia"
    barco = getattr(v, "_barco_inventario", None)
    if v is p.j.veh and p.j.barco_actual and p.j.barco_actual.get("modelo") == modelo:
        barco = p.j.barco_actual
    if barco:
        datos["barco"] = astillero.guardar(barco, v, "")
    return {"modelo": modelo, "nombre": v.nombre, "salud": v.salud, "salud_max": v.salud_max,
            "datos": deepcopy(datos)}


def valor(p, f):
    modelo = p.modelos.get(f["modelo"])
    if not modelo:
        return 0
    return conversion.quote(p, SimpleNamespace(modelo=modelo, conversion_reference=f["datos"].get("conversion_reference")))


def recibir(p, f):
    """La primera unidad conserva su identidad. Solo se cobra por una incorporación nueva."""
    if not conversion.local(p) or not f or f.get("modelo") not in p.modelos:
        return False
    flota = registros(p)
    if f["modelo"] in flota:
        euros = valor(p, f)
        conversion._pagar(p, euros, f["nombre"], marcar=False)
        p.decir(tr("Modelo repetido. Recibes {euros} euros por {nombre}.").format(euros=euros, nombre=f["nombre"]), True)
    else:
        flota[f["modelo"]] = deepcopy(f)
        p.son("puerta_coche", cat="interfaz")
        p.decir(tr("{nombre} se guarda en el inventario.").format(nombre=f["nombre"]), True)
    return True


def _puede(p, v):
    return (conversion.local(p) and v is not None and v is p.j.veh and not p.transicion
            and not v.muerto and v.salud > 0 and v.ardiendo < 0 and v in p.vehiculos
            and not getattr(v, "_convirtiendo", False)
            and not getattr(v, "prestado_de", None) and not p.sis.rutinas_vehiculos.protegido(v)
            and (getattr(v, "_truco_modelo", None) or v.modelo)["id"] in p.modelos)


def _recoger(p, v):
    if not _puede(p, v):
        return False
    f = ficha(p, v)
    propio = getattr(v, "vehiculo_inventario", None)
    v._recogiendo = True
    try:
        if not conversion._limpiar(p, v):
            return False
        # Retirada voluntaria, sin aviso de plaza perdida en la siguiente F.
        seleccion_robo.retirada_voluntaria(p, v)
        if propio:
            registros(p)[propio] = f
            p.decir(tr("{nombre} se guarda en el inventario.").format(nombre=f["nombre"]), True)
        else:
            recibir(p, f)
        return True
    finally:
        v._recogiendo = False


def al_salir(p, v):
    """Una expulsión no vende la unidad ni abre la pregunta del conductor."""
    modelo = getattr(v, "vehiculo_inventario", None)
    if not modelo or getattr(v, "_recogiendo", False):
        return False
    if not v.muerto and v.salud > 0 and v.ardiendo < 0:
        registros(p)[modelo] = ficha(p, v)
    if v in p.vehiculos:
        p.quitar_vehiculo(v)
    if p.ultimo_veh is v:
        p.ultimo_veh = None
    return True


def preguntar(p, v, salir, atracar=None, despues=None):
    """Solo las salidas voluntarias. Escape conserva el asiento y la selección."""
    if not _puede(p, v):
        return False
    j, mundo, origen = p.j, p.mundo, p.app.pila[-1]
    modelo = (getattr(v, "_truco_modelo", None) or v.modelo)["id"]
    propio = getattr(v, "vehiculo_inventario", None)
    if not propio and modelo in registros(p) and not p.cfg["convertir_duplicados"]:
        return False
    def guardar_a_bordo():
        if (not atracar or atracar()) and _recoger(p, v) and despues:
            despues()

    if propio or modelo in registros(p):
        guardar_a_bordo()
        return True

    if not p.cfg["menu_bajar_vehiculo"]:
        return False

    def elegir(guardar):
        if not p.app.pila or p.app.pila[-1] is not m:
            return
        p.app.cerrar(m)
        if (p.j is not j or p.mundo is not mundo or not p.app.pila or p.app.pila[-1] is not origen
                or not _puede(p, v) or abs(v.vel) > 3 or modelo in registros(p)):
            return
        if not guardar:
            salir()
        else:
            guardar_a_bordo()

    titulo = tr("¿Guardar {nombre} en el inventario antes de bajar?").format(nombre=v.nombre)
    m = Menu(p.app, titulo, [
        Opcion(tr("No"), lambda: elegir(False), ayuda=tr("Baja normalmente sin guardar. Escape te deja a bordo.")),
        Opcion(tr("Sí"), lambda: elegir(True), ayuda=tr("Conservas el primer vehículo de cada modelo. Cobras por los repetidos."))
    ])
    p.app.abrir(m)
    return True


def restaurar(p, v, modelo):
    f = registros(p).get(modelo)
    if not f or v.modelo["id"] != modelo or f.get("prestamo"):
        return False
    v.vehiculo_inventario = modelo
    v.mio, v.propio, v.cerrado = False, True, False
    datos = f["datos"]
    if datos.get("conversion_reference"):
        v.conversion_reference = datos["conversion_reference"]
    if datos.get("barco"):
        v._barco_inventario = deepcopy(datos["barco"])
        astillero.al_zarpar(p, v, v._barco_inventario, f["salud"])
    return True


def sincronizar(p, v):
    """La unidad activa también tiene una ficha. Nunca tocar otra del mismo modelo."""
    modelo = getattr(v, "vehiculo_inventario", None)
    if modelo and v is p.j.veh:
        f = registros(p).get(modelo)
        if f and not f.get("prestamo"):
            f.update(ficha(p, v))


def guardar(p, v, d):
    modelo = getattr(v, "vehiculo_inventario", None)
    if modelo:
        d["vehiculo_inventario"] = modelo
        registros(p)[modelo] = ficha(p, v)


def _sacar(p, f):
    if (not conversion.local(p) or p.transicion or p.j.veh or p.interior or getattr(p, "_combate_interior", None)
            or p.jus_preso() or getattr(p, "pasajero", None) or espiritu_estado.observador(p)
            or getattr(p, "_local", None) or p.vuelo_alt() > 0 or p.app.pila[-1] is not p
            or f.get("prestamo") or registros(p).get(f["modelo"]) is not f or f["modelo"] not in p.modelos):
        p.decir(tr("Para conducir, sal al exterior y deja libre el asiento del conductor."), True)
        return
    modelo = p.modelos[f["modelo"]]
    mar = p.mundo.tipo == "mar"
    if mar and not (modelo.get("barco") or modelo.get("submarino") or p.truco("navegar_con_cualquiera")):
        p.decir(tr("Este vehículo no puede navegar."), True)
        return
    v = p._veh_de_dict(deepcopy(f["datos"]), p.j.x, p.j.y)
    if restaurar(p, v, f["modelo"]):
        if mar:
            v._agua_libre = True
        p._subir(v, False)
        if p.j.veh is v:
            seleccion_robo.entrada_inventario(p)
    if p.j.veh is not v:
        p.quitar_vehiculo(v)


class _MenuFlota(Menu):
    def tecla(self, ev):
        if ev.key == pygame.K_f and not ev.mod & (pygame.KMOD_SHIFT | pygame.KMOD_ALT | pygame.KMOD_CTRL):
            if (getattr(ev, "nueva_pulsacion", not getattr(ev, "repeat", False)) and self.opciones
                    and getattr(self.opciones[self.i], "_conducir", False)):
                super().tecla(SimpleNamespace(key=pygame.K_RETURN, mod=0))
            return
        super().tecla(ev)


def abrir(p, inventario):
    j = p.j
    coche_pareja.actualizar_inventario(p)

    def sacar(f):
        if p.app.pila[-2:] != [inventario, menu] or p.j is not j:
            return
        p.app.cerrar(menu)
        p.app.cerrar(inventario)
        _sacar(p, f)

    def opciones():
        lista, prestamos = [], []
        for modelo, f in sorted(registros(p).items(), key=lambda item: item[1]["nombre"].casefold()):
            if modelo not in p.modelos or activo(p, modelo):
                continue
            if not f.get("prestamo"):
                lista.append(Opcion(f["nombre"], lambda f=f: sacar(f),
                                    ayuda=tr("Intro o F te pone al volante. Al bajar vuelve al inventario. No se puede vender.")))
                lista[-1]._conducir = True
            prestamos.extend(coche_pareja.opciones_inventario(p, modelo, lambda: menu.refrescar()))
        return lista + prestamos or [Opcion(tr("No hay vehículos disponibles."),
                                            ayuda=tr("Pulsa F para bajar y elige Sí para guardar el vehículo."))]

    menu = _MenuFlota(p.app, tr("Vehículos"), opciones)
    p.app.abrir(menu)


def preferencias(si_no):
    return [
        si_no("menu_bajar_vehiculo", tr("Menú al salir del vehículo"),
              tr("Al bajar de un modelo nuevo, pregunta si quieres guardarlo. Si desactivas el menú, bajas sin guardarlo.")),
        si_no("convertir_duplicados", tr("Convertir vehículos repetidos en dinero"),
              tr("Si ya tienes ese modelo, al bajar cobras su valor sin preguntar. Con no, sales normalmente. Tu vehículo original siempre vuelve al inventario.")),
    ]
