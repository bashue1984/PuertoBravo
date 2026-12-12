"""Áreas completas: sus cobros reales y jornadas presenciales de servicio."""
import copy
import math

from . import ciclo_vida as C, espiritu_estado as E, navegacion_interiores as N, pensiones, cruces
from .formato import euros
from .i18n import tr
from .menus import Menu, Opcion


def numero(n):
    return (isinstance(n, (int, float)) and not isinstance(n, bool)
            and (isinstance(n, int) or math.isfinite(n)) and n >= 0)


def filas(p):
    d = p.datos.get("areas_servicio", [])
    return [a for a in d if isinstance(a, dict) and isinstance(a.get("negocio"), str)
            and isinstance(a.get("instalaciones"), list)] if isinstance(d, list) else []


def area(p, l):
    if l is None:
        return None
    encontrados = [a for a in filas(p) if l.id == a["negocio"] or l.id in a["instalaciones"]]
    return encontrados[0] if len(encontrados) == 1 else None


def negocio(p, l):
    a = area(p, l)
    return p.lug(a["negocio"]) if a else None


def ingreso(p, l, cantidad):
    """Un recibo ya pagado se añade a la caja común; nunca crea otro cobro."""
    n = negocio(p, l)
    if n is None or not numero(cantidad) or cantidad <= 0:
        return False
    caja = p.sis.comercio_local.caja(n)
    if not all(numero(caja.get(k)) for k in ("saldo", "ventas", "cobrado")):
        return False
    caja["saldo"] += cantidad
    caja["ventas"] += cantidad
    p.j.comercio_local.datos.setdefault("cajas", {})[n.id] = caja
    return True


def servicio(p, l, hacer, *args):
    jugador, cuerpo = p.j, N.cuerpo_actual(p)
    antes = jugador.dinero
    if not numero(antes):
        return False
    resultado = hacer(*args)
    if p.j is jugador and N.cuerpo_actual(p) == cuerpo and numero(jugador.dinero):
        ingreso(p, l, max(0, antes - jugador.dinero))
    return resultado


def informacion(p, l):
    n = negocio(p, l)
    if n is None:
        return []
    texto = tr("Esta instalación pertenece al área completa de {nombre}. Compra y recoge la caja en su mostrador principal; comida, tienda, combustible y alojamiento comparten los ingresos realmente pagados.").format(nombre=n.nombre)
    return [Opcion(tr("Negocio del área de servicio"), lambda: p.app.decir(texto, True), ayuda=texto)]


def es_oficio(p, o):
    return any(o.get("id") in a.get("oficios", []) for a in filas(p))


class JornadaArea:
    def __init__(self, p, o, l):
        self.p, self.o, self.l = p, copy.deepcopy(o), l
        self.jugador, self.cuerpo, self.mundo = p.j, N.cuerpo_actual(p), p.mundo
        self.padre = p.app.pila[-1] if p.app.pila else None
        self.menu, self.cerrada, self.ocupada = None, False, False
        self.cuenta = {"bien": 0, "regular": 0, "mal": 0}
        self.casos = copy.deepcopy(o.get("casos", []))
        self.registro = p.sis.oficios.registro(o)
        self.previo = copy.deepcopy(self.registro)
        self.dia = p.dia

    def presente(self):
        p = self.p
        return (not self.cerrada and p.app.partida is p and p.j is self.jugador
                and N.cuerpo_actual(p) == self.cuerpo and p.mundo is self.mundo
                and not E.observador(p) and C.edad(p) >= 18 and not p.j.estrellas
                and N.presente(p, self.l) and es_oficio(p, self.o)
                and p.sis.oficios.vale(self.o) and not p.sis.oficios.motivo(self.o)
                and p.sis.oficios.registro(self.o) is self.registro and self.registro == self.previo)

    def vigente(self, pantalla):
        return self.presente() and self.p.app.pila and self.p.app.pila[-1] is pantalla

    def caja(self):
        n = negocio(self.p, self.l)
        return self.p.sis.comercio_local.caja(n) if n is not None else None

    def abrir(self):
        p = self.p
        if not self.vigente(self.padre) or self.previo["ultima"] >= p.dia or not self.casos or p.ritmo_reloj() <= 0:
            return False
        maximo = p.sis.oficios.paga(self.o, {"bien": len(self.casos), "regular": 0, "mal": 0})
        caja = self.caja()
        if not caja or not numero(caja.get("saldo")) or caja["saldo"] < maximo:
            p.app.decir(tr("La caja del área todavía no cubre esta jornada. Sus ventas reales financian los salarios; no has empezado el turno."), True)
            return False
        self.siguiente()
        return True

    def siguiente(self):
        if not self.casos:
            return self.terminar()
        p, caso = self.p, self.casos.pop(0)
        usado = False
        pantalla = None

        def elegir(respuesta):
            nonlocal usado
            if usado or not self.vigente(pantalla):
                return False
            usado = True
            nota = respuesta.get("nota", "regular")
            self.cuenta[nota if nota in self.cuenta else "regular"] += 1
            p.app.cerrar(pantalla)
            p.app.decir(tr(respuesta.get("r", "")), True)
            if self.vigente(self.padre):
                return self.siguiente()
            return False

        pantalla = Menu(p.app, tr(caso["texto"]), [
            Opcion(tr(r["t"]), lambda r=r: elegir(r), ayuda=tr("Elige cómo resolver esta situación de trabajo. Escape abandona el turno sin cobrar ni marcarlo como completado."))
            for r in caso.get("opciones", [])])
        self.menu = pantalla
        p.app.abrir(pantalla)

    def terminar(self):
        p, j = self.p, self.jugador
        if self.ocupada or not self.vigente(self.padre) or p.ritmo_reloj() <= 0:
            return False
        horas = self.o.get("horas", 1)
        if not numero(horas) or not 0 < horas <= 12:
            return False
        transcurrido, valido = 0.0, True

        def tiempo(minutos=0.0, dt=0.0):
            nonlocal transcurrido, valido
            valido = valido and self.vigente(self.padre)
            if valido and numero(minutos):
                transcurrido += minutos

        self.ocupada = True
        p.eventos.escuchar("tiempo", tiempo)
        try:
            p.pasar_horas(horas)
        finally:
            p.eventos.dejar("tiempo", tiempo)
            self.ocupada = False
        if not valido or not self.vigente(self.padre) or transcurrido + 1e-7 < horas * 60:
            self.cerrada = True
            return False
        sueldo = int(p.sis.oficios.paga(self.o, self.cuenta) * cruces.factor_paga(p))
        caja, n = self.caja(), negocio(p, self.l)
        if (n is None or not caja or not all(numero(caja.get(k)) for k in ("saldo", "ventas", "cobrado"))
                or not numero(sueldo) or caja["saldo"] < sueldo or not numero(j.dinero)):
            self.cerrada = True
            p.app.decir(tr("La caja no conserva el salario necesario. El turno no se registra ni se cobra."), True)
            return False
        comunidad = j.comunidad.patrimonio
        if not isinstance(comunidad, dict):
            return False
        futuro = copy.deepcopy(comunidad)
        estado = futuro.setdefault("areas", {})
        if not isinstance(estado, dict):
            return False
        pagos = estado.setdefault("salarios", {})
        if not isinstance(pagos, dict) or not numero(pagos.get(n.id, 0)):
            return False
        pagos[n.id] = pagos.get(n.id, 0) + sueldo
        caja["saldo"] -= sueldo
        p.j.comercio_local.datos.setdefault("cajas", {})[n.id] = caja
        j.comunidad.patrimonio = futuro
        j.dinero += sueldo
        reg, antes = self.registro, self.registro["categoria"] - 1
        reg["ultima"], reg["jornadas"] = max(self.dia, p.dia), reg["jornadas"] + 1
        if self.cuenta["bien"] > self.cuenta["mal"]:
            reg["bien"] += 1
            p.cambiar_ciudadania(0.5)
        reg["categoria"] = min(5, 1 + reg["bien"] // 5)
        ident = "area_" + self.o["id"]
        j.stats["serv_" + ident] = j.stats.get("serv_" + ident, 0) + 1
        j.stats["jornadas_oficio"] = j.stats.get("jornadas_oficio", 0) + 1
        pensiones.servicio(p, ident, p.sis.oficios.nombre_de(self.o), sueldo, antes, reg["categoria"] - 1, cada=5, maximo=4)
        self.cerrada = True
        p.son("dinero", cat="interfaz")
        p.app.decir(tr("Terminas la jornada de {oficio}. Cobras {sueldo} de la caja real del área. Categoría {nivel}.").format(
            oficio=p.sis.oficios.nombre_de(self.o), sueldo=euros(sueldo), nivel=reg["categoria"]), True)
        return True


def jornada(p, o):
    lugares = [p.lug(i) for i in o.get("lugares", [])]
    l = next((l for l in lugares if l is not None and N.presente(p, l) and area(p, l)), None)
    if l is None:
        return False
    return JornadaArea(p, o, l).abrir()


def opciones_lugar(p, l):
    a = area(p, l)
    if a is None or a["negocio"] != l.id:
        return []
    return p.sis.oficios.opciones_lugar(l)
