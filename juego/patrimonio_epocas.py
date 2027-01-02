"""Títulos entre épocas y liquidaciones por llegada, sin mezclar inventarios personales."""
import copy
import math

from . import ciclo_vida as C, empresa_temporal as ET, espiritu_estado as E, epocas as EP
from . import negocio_legalidad as NL, oferta_propietario as OP, recompra_encargado, hacienda_local as HL
from . import vidas_epocas as V, rehabilitacion as RH, locales as LO, menus_operacion_negocio as MON
from . import viajes_temporales as VT, sistemas, propietarios_contratados as PC, premisas_identidad as PI
from .imperio import TIPOS as TIPOS_IMPERIO
from . import produccion_objetos as PO, alivio_actividades as AA, propiedades_pausa as PP
from .menus import Menu, Opcion
from .ajustes import Ajustes
from .i18n import tr
from .rentas_contables import abonar_rentas
from . import direccion_negocios as DN
from . import plantas_comerciales as PL
from .subsistemas import Subsistema, registrar

AJ = Ajustes("patrimonio_epocas", {
    "anio_pasado": 1929, "anio_presente": 2026, "precio_edificio": 100000,
    "precio_monumento": 250000, "historial_recibos": 32,
}, {"tipos_excluidos": ["salida", "cruce", "marcador", "agua", "entrada"]})
CAMPOS = ("muebles", "empresa", "alquiladas", "rehabilitaciones", "locales")


def _entero(n):
    return max(0, int(n)) if isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n) else 0


def permitido(p):
    return (E.local(p) and E.puede_actuar(p) and p.j.salud > 0 and C.edad(p) >= 18
            and not C.estado(p).get("muerte_pendiente") and not C.cuerpo(p).get("muerto")
            and not C.cuerpo(p).get("desaparecido"))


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
    return (l is not None and not PI.es_alias(l) and p.lugares.get(l.id) is l and l.mapa in p.mapas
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
    d = {"id": lid, "imperio": lid in p.imp()["locales"]}
    for clave in CAMPOS:
        datos = getattr(p.j, clave)
        if lid in datos:
            d[clave] = copy.deepcopy(datos[lid])
    return d


def propio(p, lid):
    return not p.sis.herencias_hogares.ajena(lid) and (lid in p.j.propiedades or p.j.locales.get(lid, {}).get("modo") == "propio"
            or lid in p.imp()["locales"])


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
        if not propio(p, lid):
            titulos.pop(lid)
            if lid not in e["retirados"]:
                e["retirados"].append(lid)
        else:
            titulos[lid] = ficha(p, lid)
    if incorporar:
        for lid in set(p.j.propiedades) | {k for k, v in p.j.locales.items() if v.get("modo") == "propio"} | set(p.imp()["locales"]):
            if edificio(p, p.lugares.get(lid)):
                recordar(p, lid)


def aplicar(p):
    e = cartera(p, crear=False)
    for lid in e.get("retirados", []):
        while lid in p.j.propiedades:
            p.j.propiedades.remove(lid)
        while lid in p.imp()["locales"]:
            p.imp()["locales"].remove(lid)
        for clave in CAMPOS:
            getattr(p.j, clave).pop(lid, None)
    for lid, d in e.get("titulos", {}).items():
        if p.sis.herencias_hogares.ajena(lid):
            while lid in p.j.propiedades:
                p.j.propiedades.remove(lid)
            continue
        if not edificio(p, p.lugares.get(lid)):
            continue
        if lid not in p.j.propiedades:
            p.j.propiedades.append(lid)
        if d.get("imperio") and lid not in p.imp()["locales"]:
            p.imp()["locales"].append(lid)
        for clave in CAMPOS:
            if clave in d:
                getattr(p.j, clave)[lid] = copy.deepcopy(d[clave])
    DN.sincronizar(p)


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
        NL.repartir(p, ingresos)
        return
    ingresos = {lid: PL.repartir(p, lid, n) for lid, n in ingresos.items()}
    total = sum(ingresos.values())
    p.hon()["caja"] = p.hon().get("caja", 0) + HL.gravable(p, total, ingresos)
    embargo = p._hon_embargar(total)
    for lid, n in ingresos.items():
        quita = min(embargo, n)
        embargo -= quita
        p.j.cajas[lid] = _entero(p.j.cajas.get(lid)) + n - quita
        NL.reservar(p, lid, n - quita)


def comprar(p, l, oferta=None, *, presencial=False, separar=False):
    if not permitido(p) or not edificio(p, l) or propio(p, l.id):
        return False
    coste = precio(p, l)
    if oferta is not None:
        firma, importe = oferta
        if importe != coste or not p.sis.herencias_hogares.adquirir(l, firma, coste):
            return False
        recordar(p, l.id)
        return True
    if p.sis.herencias_hogares.ajena(l.id):
        return False
    vendedor = OP.titular(p, l) if OP.comercial(p, l) else None
    if separar and not vendedor:
        oferta_local = OP.cotizar(p, l)
        if not oferta_local:
            return False
        vendedor = oferta_local[0]
    separar = separar or bool(vendedor and PL.rechaza(p, vendedor))
    if vendedor and vendedor[0] == "regalo":
        coste = OP.recuperar_regalo.precio(p, l)
        ok, frase = OP.recuperar_regalo.comprar(p, l, coste, tramitar=False)
        if not ok:
            return False
        PL.traspasar(p, l, coste, vendedor, separar=separar)
        recordar(p, l.id)
        p.decir(frase, True)
        return True
    if not p.pagar_sin_fiar(coste):
        return False
    inscribir(p, l, coste, vendedor, separar=separar)
    noticia = (tr("¡{nombre} es tuyo!") if presencial else
               tr("Compras el título de {nombre}. La gestión permanece abierta; no has viajado físicamente al edificio."))
    p.decir(noticia.format(nombre=l.nombre), True)
    return True


def inscribir(p, l, coste, vendedor, *, separar=False, silencio=False):
    """Una sola inscripción por compraventa o por cesión aceptada de un titular."""
    if l.tipo == "negocio":
        NL.registrar(p, l, tramitar=False)
    else:
        p.j.propiedades.append(l.id)
    if l.tipo in TIPOS_IMPERIO:
        p.imp()["locales"].append(l.id)
    elif l.tipo != "negocio" and not RH.ficha(l) and LO.clase_de(p, l):
        local = LO._estado_nuevo(p, l, "sin_dueno")
        local.update(modo="propio", como="compraventa", rencor=0., barrio_tuyo=False)
        p.j.locales[l.id] = local
    PL.traspasar(p, l, coste, vendedor, separar=separar)
    if RH.ficha(l):
        RH.estados(p).setdefault(l.id, {"restaurado": False, "comprado": p.dia})
    recordar(p, l.id)
    p.j.stats["inmuebles_temporales"] = p.j.stats.get("inmuebles_temporales", 0) + 1
    if not silencio:
        p.son("llaves_local", cat="interfaz")


def restaurar_remoto(p, l):
    f = RH.ficha(l)
    if not permitido(p) or not edificio(p, l) or not f or not propio(p, l.id) or RH.restaurado(p, l):
        return False
    if p.j.dinero < f["obras"]:
        return False
    j, cuerpo, mundo = p.j, C.cuerpo(p), p.mundo
    if AA.pasar(p, f["horas"], True) is None:
        return False
    if (not permitido(p) or p.j is not j or C.cuerpo(p) is not cuerpo or p.mundo is not mundo
            or not edificio(p, l) or not propio(p, l.id) or RH.restaurado(p, l)
            or RH.ficha(l) != f or not p.pagar_sin_fiar(f["obras"])):
        return False
    if l.id not in p.j.propiedades:
        p.j.propiedades.append(l.id)
    if not RH.terminar_obra(p, l):
        return False
    recordar(p, l.id)
    return True


@registrar
class PatrimonioEpocas(Subsistema):
    nombre = "patrimonio_epocas"

    def conectar(self, eventos):
        eventos.escuchar("viaje_temporal_preparar", self.preparar)
        eventos.escuchar("viaje_temporal_completado", self.completado)
        eventos.escuchar("antes_guardar", self.guardar)
        eventos.escuchar("dia_nuevo", self.dia)
        eventos.escuchar("pasar_horas", self.horas)
        eventos.escuchar("jugador", self.paso)

    def dia(self, dia):
        if E.local(self.p):
            PP.dia(self.p)
            PC.dia(self.p)

    def horas(self, horas, dormir=False):
        PP.dia(self.p)

    def paso(self, dt):
        PP.dia(self.p)

    def comercial(self, l):
        return OP.comercial(self.p, l)

    def titular_nucleo(self, l):
        return PL.titular_nucleo(self.p, l)

    def venta_nucleo(self, l, vendedor, precio):
        PL.traspasar(self.p, l, precio, vendedor)
        recordar(self.p, l.id)

    def ceder_nucleo(self, l, vendedor):
        if vendedor[0] == "regalo":
            return OP.ceder(self.p, l, vendedor)
        inscribir(self.p, l, 0, vendedor, silencio=True)
        return True

    def retirados(self):
        return cartera(self.p, crear=False).get("retirados", ())

    def guardar(self):
        if E.local(self.p) and not self.p.sis.historica.cambiando:
            sincronizar(self.p)

    def preparar(self, viaje):
        p = self.p
        if not VT.salida_vigente(p, viaje) or not E.local(p) or viaje.get("origen") != ET.epoca(p) or viaje.get("cuerpo_id") != C.cuerpo(p)["id"]:
            return
        # Liquidar antes de copiar los tratos de alquiler y los últimos movimientos.
        PP.dia(p)
        sincronizar(p, incorporar=True)
        PP.salir(p)
        if viaje["origen"] != V.PASADO or viaje.get("destino") != V.PRESENTE:
            return
        e = libro(p)
        e["salidas"] = {k: v for k, v in e["salidas"].items() if k == viaje["id"]}
        if viaje["id"] in e["llegadas"]:
            return
        bienes = copy.deepcopy(cartera(p)["titulos"])
        e["salidas"][viaje["id"]] = {"linea": viaje["linea"], "bienes": bienes,
            "dias": dias_acumulados(), "rentas": _rentas(p, bienes),
            "negocios": {lid: ingreso_diario(p, p.lugares[lid]) for lid in bienes if lid in p.lugares},
            "locales": {lid: _entero(LO.ingreso(p, p.lugares[lid]) * p.sis.clientela.factor(p.lugares[lid]))
                for lid in bienes if lid in p.lugares and p.j.locales.get(lid, {}).get("modo") == "propio"
                and p.lugares[lid].tipo != "negocio" and not RH.restaurado(p, p.lugares[lid])}}

    def completado(self, viaje):
        p = self.p
        if not VT.vigente(p, viaje) or not E.local(p) or viaje.get("destino") != ET.epoca(p):
            return
        l = V.actual(p)
        if l is None or viaje.get("linea") != l["id"]:
            return
        e = libro(p)
        if viaje["id"] in e["llegadas"] or viaje["numero"] <= cartera(p).get("ultima_llegada", 0):
            return
        PP.volver(p)
        aplicar(p)
        PP.trasladar_perdones(p, cartera(p)["titulos"], viaje["dia"])
        PC.dia(p)
        cartera(p)["ultima_llegada"] = viaje["numero"]
        while len(e["llegadas"]) >= max(1, AJ.entero("historial_recibos")):
            e["llegadas"].pop(min(e["llegadas"], key=lambda k: e["llegadas"][k].get("numero", 0)))
        salida = e["salidas"].pop(viaje["id"], None)
        if not salida or salida["linea"] != l["id"]:
            e["llegadas"][viaje["id"]] = {"linea": l["id"], "numero": viaje["numero"], "cuerpo": C.cuerpo(p)["id"], "dias": 0, "negocios": 0, "rentas": 0}
            return
        dias = salida["dias"]
        negocios = {lid: n * dias for lid, n in salida["negocios"].items() if lid in p.j.propiedades}
        rentas = {lid: n * dias for lid, n in salida["rentas"].items() if lid in p.j.propiedades and lid in p.j.alquiladas}
        locales = {lid: n * dias for lid, n in salida.get("locales", {}).items() if propio(p, lid)}
        # El recibo se consume antes de los sonidos y avisos nativos.
        e["llegadas"][viaje["id"]] = {"linea": l["id"], "numero": viaje["numero"], "cuerpo": C.cuerpo(p)["id"],
            "dias": dias, "negocios": sum(negocios.values()) + sum(locales.values()), "rentas": sum(rentas.values())}
        for lid, n in rentas.items():
            a = p.j.alquiladas[lid]
            a["cobrado"] = _entero(a.get("cobrado")) + n
        if rentas:
            abonar_rentas(p, sum(rentas.values()), rentas)
        _cajas(p, negocios)
        locales = {lid: PL.repartir(p, lid, n) for lid, n in locales.items()}
        ingreso_local = sum(locales.values())
        for lid, importe in locales.items():
            NL.ingreso(p, p.lugares.get(lid), importe)
        if p.j.cobro_negocios == "banco":
            p.j.banco += ingreso_local
        else:
            p.j.dinero += ingreso_local
        p.j.stats["dinero_ganado"] += ingreso_local
        for lid in salida["bienes"]:
            if propio(p, lid) and lid in p.lugares:
                PC.abonar(p, p.lugares[lid], dias, "viaje:" + viaje["id"])
        sincronizar(p)
        p.decir(tr("Liquidas {dias} días entre épocas: {rentas} euros de alquiler y {negocios} de negocios. Cada regreso real puede generar otra liquidación; esta llegada ya queda registrada.").format(
            dias=dias, rentas=sum(rentas.values()), negocios=sum(negocios.values()) + sum(locales.values())), True)


def opcion_familiar(p, l, envolver):
    if not permitido(p) or not edificio(p, l):
        return []
    h = p.sis.herencias_hogares
    firma = h.oferta(l)
    if not firma and (h.ajena(l.id) or propio(p, l.id)):
        return []
    coste = precio(p, l)
    oferta = (firma, coste) if firma else None
    return [Opcion(tr("Adquirir la vivienda por {n} euros").format(n=coste),
            envolver(comprar, p, l, oferta),
            ayuda=tr("Compra la vivienda sin trasladar a sus residentes. Si ya has heredado el título, no se cobra nada."))]


def opciones_movil(p):
    if not permitido(p):
        return []
    return [Opcion(tr("Inmuebles de la otra época"), lambda: menu_mapas(p),
        ayuda=tr("Compra y administra edificios de la otra época, incluidos monumentos, sin viajar. Los títulos adquiridos se conservan entre tus dos vidas; cada retorno real desde 1929 liquida los alquileres contratados y negocios operativos.")),
            Opcion(tr("Inmuebles de esta época"), lambda: menu_mapas(p, misma=True),
                   ayuda=tr("Compra o administra un edificio sin visitarlo. El título no desbloquea destinos ni sustituye las misiones."))]



def nombre_remoto(p, nombre, mapa):
    anio = EP.epoca_mapa(p, mapa)
    if anio is None:
        return tr("{nombre}. Presente. Gestión remota").format(nombre=nombre)
    if anio == 1929:
        return tr("{nombre}. 1929 / época pasada. Gestión remota").format(nombre=nombre)
    return tr("{nombre}. Época {anio}. Gestión remota").format(nombre=nombre, anio=anio)


def menu_mapas(p, misma=False):
    if not permitido(p):
        return
    era = ET.epoca(p)
    mapas = [(mid, m) for mid, m in p.mapas.items()
             if ((V.PASADO if getattr(m, "epoca", None) == 1929 else V.PRESENTE) == era) == misma]
    opciones = [Opcion(nombre_remoto(p, m.nombre, mid), lambda mid=mid: menu_edificios(p, mid),
        ayuda=tr("Abre los inmuebles de esta localidad. Solo se gestiona su propiedad; no se usan sus servicios a distancia."))
        for mid, m in mapas if any(edificio(p, l) and l.mapa == mid for l in p.lugares.values())]
    p.app.abrir(Menu(p.app, tr("Localidades de esta época") if misma else tr("Localidades de la otra época"), opciones))


def menu_edificios(p, mapa):
    if not permitido(p) or mapa not in p.mapas:
        return
    opciones = [Opcion(nombre_remoto(p, l.nombre, l.mapa), lambda l=l: menu_inmueble(p, l),
        ayuda=tr("Abre el precio, la compra y la dirección del inmueble. La etiqueta indica su época; solo gestionas la propiedad, sin viajar ni usar sus servicios a distancia. El menú permanece abierto después de cada gestión."))
        for l in p.lugares.values() if l.mapa == mapa and edificio(p, l)]
    p.app.abrir(Menu(p.app, nombre_remoto(p, p.mapas[mapa].nombre, mapa), opciones))


def menu_inmueble(p, l):
    if not permitido(p) or not edificio(p, l):
        return
    j, cuerpo, mundo = p.j, C.cuerpo(p), p.mundo

    def actual():
        return (permitido(p) and p.j is j and C.cuerpo(p) is cuerpo and p.mundo is mundo
                and edificio(p, l))

    def hacer(fn, *args):
        def accion():
            if not actual() or not p.app.pila or p.app.pila[-1] is not m:
                return
            if fn is not comprar and not propio(p, l.id):
                return
            fn(*args)
            if actual() and m in p.app.pila:
                if fn not in (comprar, restaurar_remoto) and propio(p, l.id):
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
        if p.sis.herencias_hogares.ajena(l.id):
            ops.extend(opcion_familiar(p, l, hacer))
            if len(ops) == 1:
                ops.append(Opcion(tr("Esta vivienda conserva sus titulares familiares."), ayuda=tr("Ni el viaje temporal ni la compraventa eliminan a sus titulares. La herencia espera al último cotitular; el núcleo solo cede su parte por decisión propia.")))
        elif not propio(p, l.id):
            if OP.comercial(p, l) and OP.titular(p, l):
                ops.extend(OP.opciones(p, l, lambda: m, remoto=True))
            else:
                ops.append(Opcion(tr("Comprar el inmueble: {euros} euros").format(euros=precio(p, l)),
                    hacer(comprar, p, l), ayuda=tr("Paga el precio anunciado una sola vez y conserva el título. Permaneces en este menú y en tu ubicación actual.")))
        else:
            ops.append(Opcion(tr("Este inmueble es tuyo"), ayuda=tr("El título persiste entre épocas. Una vivienda vacía o un monumento no generan un alquiler ficticio.")))
            ops.extend(MON.opciones(p, l, lambda: m, actual))
            ops.extend(PL.opciones(p, l, lambda: m, remoto=True))
            if RH.ficha(l) and not RH.restaurado(p, l):
                ops.append(Opcion(tr("Restaurar el edificio: {euros} euros y {horas} horas").format(
                    euros=RH.ficha(l)["obras"], horas=RH.ficha(l)["horas"]), hacer(restaurar_remoto, p, l),
                    ayuda=tr("Encarga la obra con su coste y duración normales. Solo se paga y completa si termina todo el tiempo y sigues gestionando la misma propiedad.")))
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
                e = p.hon_emp(l)
                if e.get("antiguo_propietario"):
                    ops.append(Opcion(tr("Antiguo propietario: encargado permanente"),
                        ayuda=tr("El antiguo propietario sigue contratado. Su sueldo nativo se descuenta de los ingresos; no puedes retirarlo mediante esta compra.")))
                ops.extend([
                    Opcion(lambda: DN.resumen(p.hon_emp(l)), ayuda=DN.ayuda(e, PC.HON.entero("horario_ingreso"))),
                    Opcion(tr("Mejorar el negocio"), DN.oferta_mejora(p, l, e, hacer(p.hon_mejorar, l)),
                        ayuda=lambda: p.hon_mejora_motivo(l) or tr("Aplica el siguiente nivel nativo con su precio, títulos y prestigio requeridos.")),
                    Opcion(tr("Contratar personal"), hacer(p.hon_empleado, l, 1),
                        ayuda=tr("Añade un empleado dentro del límite nativo; conserva su sueldo y productividad.")),
                    Opcion(tr("Despedir personal"), hacer(p.hon_empleado, l, -1),
                        ayuda=tr("Retira un empleado y ajusta el horario y los ingresos según las reglas normales.")),
                    Opcion(tr("Cambiar precios"), hacer(p.hon_precios, l),
                        ayuda=DN.resumen(e) if DN.MANUAL in e else tr("Alterna los precios bajos, normales y altos sin cerrar la gestión.")),
                    Opcion(tr("Cambiar horario"), hacer(p.hon_horario, l),
                        ayuda=DN.ayuda(e, PC.HON.entero("horario_ingreso"))),
                ])
            elif p.j.locales.get(l.id, {}).get("modo") == "propio":
                e = LO.estado(p, l)
                if e.get("antiguo_propietario"):
                    ops.append(Opcion(tr("Antiguo propietario: encargado permanente"),
                        ayuda=tr("El antiguo propietario sigue contratado. Su sueldo nativo se descuenta de los ingresos; no puedes retirarlo mediante esta compra.")))
                ops.extend([
                    Opcion(lambda: DN.resumen(LO.estado(p, l) or {}), ayuda=DN.ayuda(e, LO.AJ.entero("horario_ampliado"))),
                    Opcion(tr("Mejorar el negocio"), DN.oferta_mejora(p, l, e, hacer(LO.mejorar, p, l), local=True), ayuda=tr("Aplica la mejora nativa del local con su precio y límite.")),
                    Opcion(tr("Contratar personal"), hacer(LO.empleado, p, l, 1), ayuda=tr("Contrata un empleado adicional y paga su sueldo nativo.")),
                    Opcion(tr("Despedir personal"), hacer(LO.empleado, p, l, -1), ayuda=tr("Retira un empleado adicional; el antiguo propietario sigue como encargado.")),
                    Opcion(tr("Cambiar precios"), hacer(LO.precios, p, l), ayuda=DN.resumen(e) if DN.MANUAL in e else tr("Alterna los precios nativos del local.")),
                    Opcion(tr("Cambiar horario"), hacer(LO.horario, p, l), ayuda=DN.ayuda(e, LO.AJ.entero("horario_ampliado"))),
                ])
            ops.extend(recompra_encargado.opciones(p, l, lambda: m, remoto=True))
            ops.extend(PO.opciones_gestion(p, l, envolver=hacer))
        ops.append(Opcion(tr("Volver"), lambda: p.app.cerrar(m),
            ayuda=tr("Cierra únicamente esta gestión y vuelve a la lista de inmuebles.")))
        return ops
    m = Menu(p.app, lambda: nombre_remoto(p, l.nombre, l.mapa), opciones)
    p.app.abrir(m)
