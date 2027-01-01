"""Acción abstracta sobre un cuerpo real; inventario finito, sin descripción gráfica."""
import uuid

from .i18n import tr
from . import alivio_actividades as AA, botin_caidos, consumibles, estres_personas as EP
from .menus import Menu, Opcion
from .subsistemas import registrar, Subsistema
from .entidades import Persona
from . import equipo_especial as E, necesidades_npc as N, trucos_armas as A, nucleo_estado as NE
from . import noqueo, posesion_estado as PE, pacifismo, trucos_conflictos, traje_sigilo_estado

ORGANOS = "organos_recolectados"
CARNE = "carne_recolectada"
PRECIO_ORGANO = 1000
PRECIO_CARNE = 100


def todo_el_mapa(p):
    return E.local(p) and (p.truco("recoger_todo") or p.truco("recoleccion_automatica"))


def titulo(p):
    return tr("Todos los caídos del mapa") if todo_el_mapa(p) else tr("Cuerpos cercanos")


def ayuda_mapa():
    return tr("Incluye a los caídos en peleas entre terceros y a los animales hostiles del mapa actual. Recolectar requiere confirmación, mata a quienes sigan con vida y no se puede repetir.")


def _ocupantes(v):
    yield from getattr(v, "pasajeros", ())
    conductor = getattr(v, "conductor", None)
    if isinstance(conductor, Persona):
        yield conductor


def _local(q, mapa):
    return (isinstance(q, Persona) and getattr(q, "mapa", mapa) == mapa
            and all(getattr(q, k, None) is None for k in ("po_id", "pe_id", "id_red")))


def _presentes(p):
    """Un conductor o pasajero puede figurar a la vez en la calle y en su vehículo."""
    vistos = set()
    mapa = p.mundo.id
    personas = list(p.personas)
    for v in p.vehiculos:
        if getattr(v, "mapa", mapa) != mapa or getattr(v, "id_red", None) is not None:
            vistos.update(id(q) for q in _ocupantes(v))
        elif getattr(p.mundo, "tipo", "") != "interior":
            personas.extend(_ocupantes(v))
    for q in personas:
        if id(q) not in vistos and _local(q, mapa):
            vistos.add(id(q))
            yield q


def actores(p):
    """Las bajas ya retiradas de la simulación siguen disponibles solo en su escena."""
    if not todo_el_mapa(p):
        yield from _presentes(p)
        return
    vistos = set()
    for q in _presentes(p):
        vistos.add(q)
        yield q
    for q in p.sis.caidos.pendientes():
        if q not in vistos:
            yield q


@registrar
class Caidos(Subsistema):
    """Referencias a personas reales, solo durante la visita. Sin guardar ni recrear NPC."""
    nombre = "caidos"

    def __init__(self, p):
        super().__init__(p)
        self._bajas = {}
        self._mundo = self._jugador = None

    def conectar(self, eventos):
        eventos.escuchar("antes_cambiar_mapa", self.limpiar)
        eventos.escuchar("antes_cambiar_vista_actor", self.limpiar)
        eventos.escuchar("tiempo", self._tiempo)

    def limpiar(self, **datos):
        retirados = 0
        if self._bajas:
            presentes = set(self.p.personas)
            retirados = sum(q.muerto and q not in presentes for q in self._bajas)
            self._bajas.clear()
        self._mundo = self._jugador = None
        return retirados

    def _tiempo(self, minutos, dt=0.):
        if self._bajas and (self._jugador is not self.j or not todo_el_mapa(self.p)):
            self.limpiar()

    def baja(self, q):
        p = self.p
        # Los recintos de combate conservan sus propios cuerpos y restauran el exterior.
        if (not todo_el_mapa(p) or getattr(p.mundo, "tipo", "") == "interior"
                or not _local(q, p.mundo.id) or not _caido(p, q, True) or tomado(p, q)
                or not any(a is q for a in _presentes(p))):
            return
        if self._mundo is not p.mundo or self._jugador is not self.j:
            self.limpiar()
            self._mundo, self._jugador = p.mundo, self.j
        self._bajas[q] = None

    def pendientes(self):
        p = self.p
        if self._mundo is not p.mundo or self._jugador is not self.j:
            return
        for q in tuple(self._bajas):
            if q.muerto and _local(q, p.mundo.id) and _caido(p, q, True) and not tomado(p, q):
                yield q
            else:
                self.retirar(q)

    def retirar(self, q):
        self._bajas.pop(q, None)

    def conservar(self, q):
        """Los heridos vivos siguen en la simulación hasta recuperarse o recibir ayuda."""
        p = self.p
        return (not q.muerto and _local(q, p.mundo.id) and _incapacitado(p, q)
                and todo_el_mapa(p) and _caido(p, q, True))

    def conservar_vehiculo(self, v):
        if not getattr(v, "pasajeros", None) and not getattr(v, "conductor", None):
            return False
        return (getattr(v, "id_red", None) is None and getattr(v, "mapa", self.p.mundo.id) == self.p.mundo.id
                and any(self.conservar(q) for q in _ocupantes(v) if isinstance(q, Persona)))


def _incapacitado(p, q):
    return (noqueo.fuera_de_combate(q) or getattr(q, "t_gas", 0) > 0
            or getattr(q, "atrop_suelo", 0) > 0 or E.incapacitado(p, q))


def _caido(p, q, mapa):
    if not (q.muerto or _incapacitado(p, q)):
        return False
    # Los interiores son mapas propios. Nunca se trata la puerta como si fuera su ocupante.
    if (N.oculto(p, q) or getattr(q, "desaparecido", False) or q is p.j or PE.controlado(p, q)
            or q.tipo in ("jugador", "aliado", "perro") or getattr(q, "de_banda", False)
            or (botin_caidos.animal(q) and (not q.hostil or getattr(q, "companero", False) or getattr(q, "mascota", False)))
            or (getattr(p.j, "banda_nombre", "") and getattr(q, "banda", "") == p.j.banda_nombre)
            or getattr(q, "inofensivo", False) or getattr(q, "deportivo", False) or NE.estate(p, q)):
        return False
    return mapa or A.distancia(p, q) <= 3.5


def valido(p, q):
    return (E.local(p) and p.app.partida is p and any(q is a for a in actores(p))
            and _caido(p, q, todo_el_mapa(p)))


def tomado(p, q):
    equipo = getattr(q, "equipo_especial", None)
    registro = getattr(p.j, "equipo_especial", None)
    token = equipo.get("id_cuerpo") if isinstance(equipo, dict) else None
    cuerpos = registro.get("cuerpos", []) if isinstance(registro, dict) else []
    return bool(getattr(q,"cuerpo_recolectado",False) or token and isinstance(cuerpos,list) and token in cuerpos)


def recoger(p, q, *, anunciar=True):
    if pacifismo.avisar(p):
        return False
    if not valido(p,q) or tomado(p,q):
        return False
    alivio = AA.preparar(p)
    if not q.muerto:
        previo = getattr(p,"_cosechando",None)
        p._cosechando = q
        try:
            p.danar_persona(q,max(1.,q.salud))
        finally:
            p._cosechando = previo
        if not q.muerto or tomado(p, q) or NE.estate(p, q):
            return False
    token = E.estado(q).setdefault("id_cuerpo",str(uuid.uuid4()))
    q.cuerpo_recolectado = True
    p.sis.caidos.retirar(q)
    from . import air_services
    air_services.retirar_paciente(p, q)
    if not isinstance(E.estado(p.j).get("cuerpos"),list):
        E.estado(p.j)["cuerpos"]=[]
    E.estado(p.j)["cuerpos"].append(token)
    p.j.objetos[CARNE] = int(p.j.objetos.get(CARNE,0))+1
    if botin_caidos.animal(q):
        AA.terminar(p, alivio)
        if anunciar:
            p.decir(tr("Recoges una unidad de carne del animal."), True)
        return True
    p.j.objetos[ORGANOS] = int(p.j.objetos.get(ORGANOS,0))+1
    # La muerte, si la había, conserva su autor. La acción sobre el cadáver es
    # un delito distinto y no concede otra baja, botín ni Espíritu.
    p.delito(3, tr("recolección ilícita de un cuerpo"), victima=q)
    banda = trucos_conflictos._banda(p, q)
    if banda and not p.sis.banda_ajena.es_mia(banda):
        p.cambiar_rep_banda(banda, -6)
        p.sis.guerra_mundial.golpe(q, recoleccion=True)
    if not traje_sigilo_estado.activo(p):
        x, y = p.pos()
        for testigo in p.personas:
            if (testigo.tipo == "civil" and not testigo.tag and testigo.estado in ("pasea", "quieto")
                    and not NE.miembro(p, testigo) and p.tm_ve(testigo, x, y, 35)):
                p.asustar(testigo, 10, callar=True)
    AA.terminar(p, alivio)
    if anunciar:
        p.decir(tr("Recoges una unidad de órganos y una de carne. Este cuerpo ya no puede aportar más."), True)
    return True


def automatica(p):
    """La baja puede cambiar de escena, abrir un diálogo o causar otra baja."""
    if (not p.truco("recoleccion_automatica") or not E.local(p) or p.transicion
            or not p.app.pila or getattr(p, "_cosechando", None) is not None):
        return
    jugador, mapa, cima = p.j, p.mundo, p.app.pila[-1]
    caidos = [q for q in actores(p) if _caido(p, q, True) and not tomado(p, q)]
    for q in caidos:
        if (p.j is not jugador or p.mundo is not mapa or p.transicion or p.j.salud <= 0
                or not p.app.pila or p.app.pila[-1] is not cima or not p.truco("recoleccion_automatica")):
            break
        recoger(p, q, anunciar=False)


def _sitio(p):
    escena = getattr(p, "_combate_interior", None)
    return p.j, PE.firma(p), escena, escena.mundo if escena is not None else p.mundo


def _en_sitio(p, sitio, accion):
    jugador, firma, escena, mundo = sitio
    if (not E.local(p) or p.app.partida is not p or p.j is not jugador or PE.firma(p) != firma
            or getattr(p, "_combate_interior", None) is not escena):
        return False
    if escena is not None:
        if (escena.mundo is not mundo or escena.terminada or escena not in p.app.pila
                or not escena.control_valido() or p.mundo not in (mundo, mundo.origen)):
            return False
        with escena.contexto():
            return accion()
    if p.mundo is not mundo:
        return False
    return accion()


def confirmar(p, q):
    sitio = _sitio(p)
    return _en_sitio(p, sitio, lambda: _confirmar(p, q, sitio))


def _confirmar(p, q, sitio, lista=None):
    if pacifismo.avisar(p):
        return False
    if not valido(p,q) or tomado(p,q):
        p.app.son("error")
        return
    p.objetivo=q

    def si():
        if not p.app.pila or p.app.pila[-1] is not m:
            return
        p.app.cerrar(m)
        if lista is not None and (not p.app.pila or p.app.pila[-1] is not lista):
            return
        _en_sitio(p, sitio, lambda: recoger(p, q))
        if lista is not None and p.app.pila and p.app.pila[-1] is lista:
            lista.refrescar(False)

    ayuda = (tr("El animal aporta una unidad de carne. Si aún vive, esta acción lo mata.")
             if botin_caidos.animal(q) else
             tr("Acción abstracta e irreversible sobre esta persona real. Si vive, causa su muerte por los mecanismos normales. Entrega una unidad de órganos y una de carne; nunca se repite con el mismo cuerpo."))
    m=Menu(p.app,tr("¿Recolectar de {nombre}? Si sigue vivo, esta acción lo mata.").format(nombre=q.nombre),[
        Opcion(tr("No, volver"),lambda:p.app.cerrar(m),ayuda=tr("No cambias el cuerpo ni recibes objetos.")),
        Opcion(tr("Sí, recolectar una sola vez"),si,ayuda=ayuda)])
    p.app.abrir(m)


def _confirmar_lote(p, sitio, lista, personas):
    """La confirmación solo autoriza la lista leída. No añade personas que caigan después."""
    if not p.app.pila or p.app.pila[-1] is not lista or pacifismo.avisar(p):
        return
    vivas = sum(not muerta for _, muerta in personas)

    def aceptar(solo_fallecidos=False):
        if not p.app.pila or p.app.pila[-1] is not aviso:
            return
        p.app.cerrar(aviso)
        if not p.app.pila or p.app.pila[-1] is not lista or pacifismo.avisar(p):
            return
        n = 0
        for q, muerta in personas:
            # Respetar una reanimación, un cambio de escena y cualquier cierre del menú.
            if not p.app.pila or p.app.pila[-1] is not lista:
                return
            if (solo_fallecidos and not muerta) or (muerta and not q.muerto):
                continue
            if _en_sitio(p, sitio, lambda: recoger(p, q, anunciar=False)):
                n += 1
        if p.app.pila and p.app.pila[-1] is lista and _en_sitio(p, sitio, lambda: True):
            lista.refrescar(False)
            p.decir(tr("Total recolectado, {n}. Carne en el inventario, {carne}. Órganos, {organos}.").format(
                n=n, carne=p.j.objetos.get(CARNE, 0), organos=p.j.objetos.get(ORGANOS, 0)), True)

    opciones = [Opcion(tr("No, volver"), lambda: p.app.cerrar(aviso), ayuda=tr("No cambias el cuerpo ni recibes objetos."))]
    if 0 < vivas < len(personas):
        opciones.append(Opcion(tr("Solo de los fallecidos"), lambda: aceptar(True),
                               ayuda=tr("Respeta a quienes siguen vivos. No incluye a nadie que aparezca después de abrir la lista.")))
    opciones.append(Opcion(tr("Sí, recolectar de todos"), aceptar, ayuda=ayuda_mapa()))
    aviso = Menu(p.app, tr("¿Recolectar de todos? Total en la lista, {n}. Con vida, {vivas}. Quienes sigan con vida morirán.").format(
        n=len(personas), vivas=vivas), opciones)
    p.app.abrir(aviso)


def menu(p):
    sitio = _sitio(p)

    def elegir(q):
        if p.app.pila and p.app.pila[-1] is m:
            _en_sitio(p, sitio, lambda: _confirmar(p, q, sitio, m))

    def opciones():
        mapa = todo_el_mapa(p)
        ayuda = ayuda_mapa() if mapa else tr("Selecciona a esta persona real, caída y a menos de tres metros y medio. Intro pide confirmación antes de recolectar.")
        filas, personas = [], []
        for q in actores(p):
            if not _caido(p, q, mapa) or tomado(p, q):
                continue
            texto = tr("{nombre}: {estado}").format(nombre=q.nombre, estado=tr("fallecido") if q.muerto else tr("incapacitado"))
            if mapa:
                x, y, _ = A.posicion(p, q)
                texto = p.situar(x, y, texto)
            personas.append((q, q.muerto))
            detalle = tr("El animal aporta una unidad de carne. Si aún vive, esta acción lo mata.") if botin_caidos.animal(q) else ayuda
            filas.append(Opcion(texto, lambda q=q: elegir(q), ayuda=detalle))
        if personas:
            filas.insert(0, Opcion(tr("Recolectar de todos ({n})").format(n=len(personas)),
                                   lambda: _en_sitio(p, sitio, lambda: _confirmar_lote(p, sitio, m, personas)),
                                   ayuda=tr("Pide confirmación antes de recolectar de cada cuerpo de la lista. Esta acción mata a quienes aún viven.")))
        else:
            vacio = tr("No hay cuerpos disponibles en este mapa") if mapa else tr("No hay cuerpos disponibles cerca")
            filas.append(Opcion(vacio, ayuda=tr("Solo aparecen personas y animales hostiles que han caído y todavía no se han recolectado.")))
        filas.extend(opcion_comida(p, lambda: m))
        filas.extend(opciones_mercado(p, lambda: m))
        if not p.cfg["mercado_negro"] and any(p.j.objetos.get(k, 0) for k in (CARNE, ORGANOS)):
            filas.append(Opcion(tr("Activa el mercado negro en las opciones para vender carne u órganos.")))
        return filas

    m = Menu(p.app, lambda: titulo(p), lambda: _en_sitio(p, sitio, opciones) or [])
    p.app.abrir(m)


def comer(p):
    if not E.local(p) or p.j.objetos.get(CARNE,0)<=0:
        return False
    alivio = EP.preparar_alivio(p)
    consumibles.usar(p, CARNE)
    p.j.salud=min(p.j.salud_max,p.j.salud+10)
    p.son("comer",cat="interfaz")
    EP.aliviar_actividad(p, alivio)
    p.decir(tr("Consumes una unidad de carne recolectada."),True)
    return True


def _accion(p, obtener_menu, hacer):
    sitio = _sitio(p)
    def usar(n=1):
        m = obtener_menu() if obtener_menu else None
        if m is not None and (not p.app.pila or p.app.pila[-1] is not m):
            return
        if _en_sitio(p, sitio, lambda: hacer(n)) and m is not None and p.app.pila and p.app.pila[-1] is m:
            m.refrescar(False)
    return usar


def opcion_comida(p, obtener_menu=None):
    if not E.local(p) or p.j.objetos.get(CARNE, 0) <= 0:
        return []
    return [Opcion(lambda: tr("Comer carne recolectada: {cantidad}").format(cantidad=p.j.objetos.get(CARNE, 0)),
                   _accion(p, obtener_menu, lambda n: comer(p)),
                   ayuda=tr("Consume una unidad real. Recupera diez puntos de salud y cuenta como comida normal. Puedes consumirla aunque no tengas hambre."))]


def vender(p, clase=ORGANOS, cantidad=1):
    if not E.local(p) or not p.cfg["mercado_negro"] or pacifismo.avisar(p):
        return False
    if (clase not in (CARNE, ORGANOS) or type(cantidad) is not int
            or not 0 < cantidad <= p.j.objetos.get(clase, 0)):
        p.app.son("error")
        p.decir(tr("Esa cantidad no vale."), True)
        return False
    precio = cantidad * (PRECIO_ORGANO if clase == ORGANOS else PRECIO_CARNE)
    p.j.objetos[clase] -= cantidad
    p.j.dinero += precio
    p.son("dinero", cat="interfaz")
    if clase == ORGANOS and cantidad == 1:
        p.decir(tr("Vendes una unidad de órganos por {precio} euros.").format(precio=precio), True)
    else:
        p.decir(tr("Has vendido {n} unidades por {precio} euros.").format(n=cantidad, precio=precio), True)
    return True


def opciones_mercado(p, obtener_menu=None):
    if not E.local(p) or not p.cfg["mercado_negro"]:
        return []
    ayuda = tr("Intro vende una unidad en el mercado negro. Mayúsculas e Intro permiten elegir cuántas vender.")
    filas = []
    for clase, precio, texto in (
            (ORGANOS, PRECIO_ORGANO, tr("Vender órganos: {cantidad} unidades; {precio} euros cada una")),
            (CARNE, PRECIO_CARNE, tr("Vender carne recolectada: {cantidad} unidades, {precio} euros cada una"))):
        cantidad = p.j.objetos.get(clase, 0)
        if cantidad > 0:
            venta = _accion(p, obtener_menu, lambda n, clave=clase: vender(p, clave, n))
            filas.append(Opcion(texto.format(cantidad=cantidad, precio=precio), venta, ayuda=ayuda, varios=venta))
            todo = tr("Vender todos los órganos") if clase == ORGANOS else tr("Vender toda la carne recolectada")
            filas.append(Opcion(todo, _accion(p, obtener_menu, lambda n, clave=clase:
                                 vender(p, clave, p.j.objetos.get(clave, 0))),
                                 ayuda=tr("Vende las existencias de este tipo por {total} euros.").format(total=cantidad * precio)))
    return filas
