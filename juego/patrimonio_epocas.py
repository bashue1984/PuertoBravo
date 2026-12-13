"""Títulos entre épocas y liquidaciones por llegada, sin mezclar inventarios personales."""
import copy
import math

from . import ciclo_vida as C, empresa_temporal as ET, espiritu_estado as E
from . import vidas_epocas as V, rehabilitacion as RH, locales as LO
from . import viajes_temporales as VT, sistemas
from .menus import Menu, Opcion
from .ajustes import Ajustes
from .i18n import tr
from .rentas_contables import abonar_rentas
from .subsistemas import Subsistema, registrar

AJ = Ajustes("patrimonio_epocas", {
    "anio_pasado": 1929, "anio_presente": 2026, "precio_edificio": 100000,
    "precio_monumento": 250000,
}, {"tipos_excluidos": ["salida", "cruce", "marcador", "agua", "entrada"]})
CAMPOS = ("muebles", "empresa", "alquiladas", "rehabilitaciones", "locales")


def _entero(n):
    return max(0, int(n)) if isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n) else 0


def permitido(p):
    return E.local(p) and E.puede_actuar(p) and p.j.salud > 0 and C.edad(p) >= 18


def libro(p):
    e = ET.estado(p).setdefault("patrimonio", {})
    e.setdefault("lineas", {})
    e.setdefault("salidas", {})
    e.setdefault("llegadas", {})
    return e


def linea(p):
    return V.actual(p) or V.crear_linea(p)


def cartera(p, crear=True):
    l = V.actual(p)
    if l is None and crear:
        l = linea(p)
    if l is None:
        return {}
    e = libro(p)["lineas"]
    if crear:
        return e.setdefault(l["id"], {"titulos": {}, "retirados": []})
    return e.get(l["id"], {})


def edificio(p, l):
    return (l is not None and p.lugares.get(l.id) is l and l.mapa in p.mapas
            and l.tipo not in AJ.lista("tipos_excluidos"))


def precio(p, l):
    n = _entero(l.get("precio", 0))
    if n:
        return n
    if RH.ficha(l):
        return RH.ficha(l)["precio"]
    if LO.clase_de(p, l):
        return max(1, LO.valor(p, l))
    return max(1, AJ.entero("precio_monumento" if l.tipo == "monumento" else "precio_edificio"))


def ficha(p, lid):
    d = {"id": lid}
    for clave in CAMPOS:
        datos = getattr(p.j, clave)
        if lid in datos:
            d[clave] = copy.deepcopy(datos[lid])
    return d


def recordar(p, lid):
    e = cartera(p)
    e["titulos"][lid] = ficha(p, lid)
    if lid in e["retirados"]:
        e["retirados"].remove(lid)


def sincronizar(p, incorporar=False):
    e = cartera(p, crear=incorporar)
    if not e:
        return
    titulos = e["titulos"]
    for lid in list(titulos):
        if lid not in p.j.propiedades:
            titulos.pop(lid)
            if lid not in e["retirados"]:
                e["retirados"].append(lid)
        else:
            titulos[lid] = ficha(p, lid)
    if incorporar:
        for lid in p.j.propiedades:
            if edificio(p, p.lugares.get(lid)):
                recordar(p, lid)


def aplicar(p):
    e = cartera(p, crear=False)
    for lid in e.get("retirados", []):
        while lid in p.j.propiedades:
            p.j.propiedades.remove(lid)
        for clave in CAMPOS:
            getattr(p.j, clave).pop(lid, None)
    for lid, d in e.get("titulos", {}).items():
        if not edificio(p, p.lugares.get(lid)):
            continue
        if lid not in p.j.propiedades:
            p.j.propiedades.append(lid)
        for clave in CAMPOS:
            if clave in d:
                getattr(p.j, clave)[lid] = copy.deepcopy(d[clave])


def ingreso_diario(p, l):
    if l.id not in p.j.propiedades:
        return 0
    if l.tipo == "negocio" or RH.restaurado(p, l):
        return _entero(p.ingreso_negocio(l) * p.sis.apagones.factor_negocio(l)
            * p.sis.negocios.factor(l) * p.sis.desgaste.factor_negocio(l)
            * p.sis.clientela.factor(l) * p.sis.negocios_mas.factor(l))
    return 0


def dias_acumulados():
    return max(0, AJ.entero("anio_presente") - AJ.entero("anio_pasado")) * C.ANIO


def _rentas(p, bienes):
    resultado = {}
    for lid in bienes:
        a = p.j.alquiladas.get(lid)
        l = p.lugares.get(lid)
        if l is not None and isinstance(a, dict) and l.tipo == "casa":
            resultado[lid] = _entero(a.get("renta", 0))
    return resultado


def _cajas(p, ingresos):
    total = sum(ingresos.values())
    if total <= 0:
        return
    if p.j.cobro_negocios != "recoger":
        p.repartir_ingresos_negocios(total)
        return
    p.hon()["caja"] = p.hon().get("caja", 0) + total
    embargo = p._hon_embargar(total)
    for lid, n in ingresos.items():
        quita = min(embargo, n)
        embargo -= quita
        p.j.cajas[lid] = _entero(p.j.cajas.get(lid)) + n - quita


def comprar(p, l):
    if not permitido(p) or not edificio(p, l) or l.id in p.j.propiedades:
        return False
    if not p.pagar_sin_fiar(precio(p, l)):
        return False
    p.j.propiedades.append(l.id)
    if l.tipo == "negocio":
        p.hon_emp(l)
    if RH.ficha(l):
        RH.estados(p).setdefault(l.id, {"restaurado": False, "comprado": p.dia})
    recordar(p, l.id)
    p.j.stats["inmuebles_temporales"] = p.j.stats.get("inmuebles_temporales", 0) + 1
    p.son("llaves_local", cat="interfaz")
    p.decir(tr("Compras el título de {nombre}. La gestión permanece abierta; no has viajado físicamente al edificio.").format(nombre=l.nombre), True)
    return True


@registrar
class PatrimonioEpocas(Subsistema):
    nombre = "patrimonio_epocas"

    def conectar(self, eventos):
        eventos.escuchar("viaje_temporal_preparar", self.preparar)
        eventos.escuchar("viaje_temporal_completado", self.completado)
        eventos.escuchar("antes_guardar", self.guardar)

    def guardar(self):
        if E.local(self.p) and not self.p.sis.historica.cambiando:
            sincronizar(self.p)

    def preparar(self, viaje):
        p = self.p
        if not VT.salida_vigente(p, viaje) or not E.local(p) or viaje.get("origen") != ET.epoca(p) or viaje.get("cuerpo_id") != C.cuerpo(p)["id"]:
            return
        sincronizar(p, incorporar=viaje["origen"] == V.PASADO)
        if viaje["origen"] != V.PASADO or viaje.get("destino") != V.PRESENTE:
            return
        e = libro(p)
        if viaje["id"] in e["salidas"] or viaje["id"] in e["llegadas"]:
            return
        bienes = copy.deepcopy(cartera(p)["titulos"])
        e["salidas"][viaje["id"]] = {"linea": viaje["linea"], "bienes": bienes,
            "dias": dias_acumulados(), "rentas": _rentas(p, bienes),
            "negocios": {lid: ingreso_diario(p, p.lugares[lid]) for lid in bienes if lid in p.lugares}}

    def completado(self, viaje):
        p = self.p
        if not VT.vigente(p, viaje) or not E.local(p) or viaje.get("destino") != ET.epoca(p):
            return
        l = V.actual(p)
        if l is None or viaje.get("linea") != l["id"]:
            return
        e = libro(p)
        if viaje["id"] in e["llegadas"]:
            return
        aplicar(p)
        salida = e["salidas"].get(viaje["id"])
        if not salida or salida["linea"] != l["id"]:
            e["llegadas"][viaje["id"]] = {"linea": l["id"], "cuerpo": C.cuerpo(p)["id"], "dias": 0, "negocios": 0, "rentas": 0}
            return
        dias = salida["dias"]
        negocios = {lid: n * dias for lid, n in salida["negocios"].items() if lid in p.j.propiedades}
        rentas = {lid: n * dias for lid, n in salida["rentas"].items() if lid in p.j.propiedades and lid in p.j.alquiladas}
        # El recibo se consume antes de los sonidos y avisos nativos.
        e["llegadas"][viaje["id"]] = {"linea": l["id"], "cuerpo": C.cuerpo(p)["id"],
            "dias": dias, "negocios": sum(negocios.values()), "rentas": sum(rentas.values())}
        for lid, n in rentas.items():
            a = p.j.alquiladas[lid]
            a["cobrado"] = _entero(a.get("cobrado")) + n
        abonar_rentas(p, sum(rentas.values()))
        _cajas(p, negocios)
        sincronizar(p)
        p.decir(tr("Liquidas {dias} días entre épocas: {rentas} euros de alquiler y {negocios} de negocios. Cada regreso real puede generar otra liquidación; esta llegada ya queda registrada.").format(
            dias=dias, rentas=sum(rentas.values()), negocios=sum(negocios.values())), True)


def opciones_movil(p):
    if not permitido(p):
        return []
    return [Opcion(tr("Inmuebles de la otra época"), lambda: menu_mapas(p),
        ayuda=tr("Compra y administra edificios de la otra época, incluidos monumentos, sin viajar. Los títulos adquiridos se conservan entre tus dos vidas; cada retorno real desde 1929 liquida los alquileres contratados y negocios operativos."))]


def menu_mapas(p):
    if not permitido(p):
        return
    era = ET.epoca(p)
    mapas = [(mid, m) for mid, m in p.mapas.items()
             if (V.PASADO if getattr(m, "epoca", None) == 1929 else V.PRESENTE) != era]
    opciones = [Opcion(m.nombre, lambda mid=mid: menu_edificios(p, mid),
        ayuda=tr("Abre los inmuebles de esta localidad. Solo se gestiona su propiedad; no se usan sus servicios a distancia."))
        for mid, m in mapas if any(edificio(p, l) and l.mapa == mid for l in p.lugares.values())]
    p.app.abrir(Menu(p.app, tr("Localidades de la otra época"), opciones))


def menu_edificios(p, mapa):
    if not permitido(p) or mapa not in p.mapas:
        return
    opciones = [Opcion(l.nombre, lambda l=l: menu_inmueble(p, l),
        ayuda=tr("Abre el precio, la compra y la dirección del inmueble. El menú permanece abierto después de cada gestión."))
        for l in p.lugares.values() if l.mapa == mapa and edificio(p, l)]
    p.app.abrir(Menu(p.app, p.mapas[mapa].nombre, opciones))


def menu_inmueble(p, l):
    if not permitido(p) or not edificio(p, l):
        return
    j, cuerpo, mundo = p.j, C.cuerpo(p), p.mundo

    def actual():
        return (permitido(p) and p.j is j and C.cuerpo(p) is cuerpo and p.mundo is mundo
                and edificio(p, l))

    def hacer(fn, *args):
        def accion():
            if not actual():
                return
            fn(*args)
            if actual():
                if l.id in p.j.propiedades:
                    recordar(p, l.id)
                m.refrescar(False)
        return accion

    def alquilar():
        p.decir(p.alquilar_casa(l), True)

    def recuperar():
        p.decir(p.recuperar_casa(l), True)

    def opciones():
        if not actual():
            return []
        ops = [Opcion(l.desc, ayuda=tr("Descripción del edificio. No activa servicios ni escenas en su interior."))]
        if l.id not in p.j.propiedades:
            ops.append(Opcion(tr("Comprar el inmueble: {euros} euros").format(euros=precio(p, l)),
                hacer(comprar, p, l), ayuda=tr("Paga el precio anunciado una sola vez y conserva el título. Permaneces en este menú y en tu ubicación actual.")))
        else:
            ops.append(Opcion(tr("Este inmueble es tuyo"), ayuda=tr("El título persiste entre épocas. Una vivienda vacía o un monumento no generan un alquiler ficticio.")))
            if l.tipo == "casa":
                ops.append(Opcion(tr("Amueblar la vivienda"), hacer(sistemas.menu_muebles, p, l, Menu, Opcion),
                    ayuda=tr("Compra los muebles nativos y conserva sus efectos y precios. La entrega no transporta tu inventario personal entre épocas.")))
                if p.alquilada(l.id):
                    ops.append(Opcion(tr("Recuperar la vivienda alquilada"), hacer(recuperar),
                        ayuda=tr("Devuelve la fianza nativa y termina el contrato. La propiedad sigue siendo tuya.")))
                else:
                    ops.append(Opcion(tr("Alquilar la vivienda"), hacer(alquilar),
                        ayuda=tr("Firma el contrato nativo si la vivienda cumple sus condiciones. Desde entonces cobra renta; una vivienda vacía no produce ingresos.")))
            if l.tipo == "negocio" or RH.restaurado(p, l):
                ops.extend([
                    Opcion(tr("Mejorar el negocio"), hacer(p.hon_mejorar, l),
                        ayuda=tr("Aplica el siguiente nivel nativo con su precio, títulos y prestigio requeridos.")),
                    Opcion(tr("Contratar personal"), hacer(p.hon_empleado, l, 1),
                        ayuda=tr("Añade un empleado dentro del límite nativo; conserva su sueldo y productividad.")),
                    Opcion(tr("Despedir personal"), hacer(p.hon_empleado, l, -1),
                        ayuda=tr("Retira un empleado y ajusta el horario y los ingresos según las reglas normales.")),
                    Opcion(tr("Alternar encargado"), hacer(p.hon_encargado, l),
                        ayuda=tr("Contrata o retira al encargado con su sueldo nativo y su cuidado del negocio.")),
                    Opcion(tr("Cambiar precios"), hacer(p.hon_precios, l),
                        ayuda=tr("Alterna los precios bajos, normales y altos sin cerrar la gestión.")),
                    Opcion(tr("Cambiar horario"), hacer(p.hon_horario, l),
                        ayuda=tr("Alterna el horario normal y ampliado respetando el personal requerido.")),
                ])
        ops.append(Opcion(tr("Volver"), lambda: p.app.cerrar(m),
            ayuda=tr("Cierra únicamente esta gestión y vuelve a la lista de inmuebles.")))
        return ops
    m = Menu(p.app, lambda: l.nombre + ". " + tr("Gestión entre épocas"), opciones)
    p.app.abrir(m)
