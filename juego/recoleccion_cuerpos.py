"""Acción abstracta sobre un cuerpo real; inventario finito, sin descripción gráfica."""
import uuid

from .i18n import tr
from . import alivio_actividades as AA, estres_personas as EP
from .menus import Menu, Opcion
from .entidades import Persona
from . import equipo_especial as E, necesidades_npc as N, trucos_armas as A, nucleo_estado as NE
from . import noqueo, posesion_estado as PE, pacifismo

ORGANOS = "organos_recolectados"
CARNE = "carne_recolectada"
PRECIO_ORGANO = 1000


def todo_el_mapa(p):
    return E.local(p) and p.truco("recoger_todo")


def titulo(p):
    return tr("Todos los caídos del mapa") if todo_el_mapa(p) else tr("Cuerpos cercanos")


def ayuda_mapa():
    return tr("Con Recoger todo, consulta a las personas fallecidas o incapacitadas en el mapa actual sin desplazarte. La recolección requiere confirmación, es letal si viven y no se puede repetir.")


def actores(p):
    """Solo cuerpos de la escena activa. Un pasajero también puede estar en personas."""
    vistos = set()
    mapa = p.mundo.id
    personas = list(p.personas)
    for v in p.vehiculos:
        pasajeros = getattr(v, "pasajeros", ())
        if getattr(v, "mapa", mapa) != mapa or getattr(v, "id_red", None) is not None:
            vistos.update(id(q) for q in pasajeros)
        elif getattr(p.mundo, "tipo", "") != "interior":
            personas.extend(pasajeros)
    for q in personas:
        if (not isinstance(q, Persona) or id(q) in vistos or getattr(q, "mapa", mapa) != mapa
                or any(getattr(q, k, None) is not None for k in ("po_id", "pe_id", "id_red"))):
            continue
        vistos.add(id(q))
        yield q


def _caido(p, q, mapa):
    if not (q.muerto or noqueo.fuera_de_combate(q) or E.incapacitado(p, q) or getattr(q, "t_gas", 0) > 0):
        return False
    # Los interiores son mapas propios. Nunca se trata la puerta como si fuera su ocupante.
    if (N.oculto(p, q) or getattr(q, "desaparecido", False) or q is p.j or PE.controlado(p, q)
            or q.tipo in ("jugador", "aliado", "perro", "perro_policia") or getattr(q, "de_banda", False)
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


def recoger(p, q):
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
    if not isinstance(E.estado(p.j).get("cuerpos"),list):
        E.estado(p.j)["cuerpos"]=[]
    E.estado(p.j)["cuerpos"].append(token)
    p.j.objetos[ORGANOS] = int(p.j.objetos.get(ORGANOS,0))+1
    p.j.objetos[CARNE] = int(p.j.objetos.get(CARNE,0))+1
    # La muerte, si la había, conserva su autor. La acción sobre el cadáver es
    # un delito distinto y no concede otra baja, botín ni Espíritu.
    p.delito(3,tr("recolección ilícita de un cuerpo"))
    AA.terminar(p, alivio)
    p.decir(tr("Recoges una unidad de órganos y una de carne. Este cuerpo ya no puede aportar más."),True)
    return True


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

    m=Menu(p.app,tr("¿Recolectar de {nombre}? Si sigue vivo, esta acción lo mata.").format(nombre=q.nombre),[
        Opcion(tr("No, volver"),lambda:p.app.cerrar(m),ayuda=tr("No cambias el cuerpo ni recibes objetos.")),
        Opcion(tr("Sí, recolectar una sola vez"),si,ayuda=tr("Acción abstracta e irreversible sobre esta persona real. Si vive, causa su muerte por los mecanismos normales. Entrega una unidad de órganos y una de carne; nunca se repite con el mismo cuerpo."))])
    p.app.abrir(m)


def menu(p):
    sitio = _sitio(p)

    def elegir(q):
        if p.app.pila and p.app.pila[-1] is m:
            _en_sitio(p, sitio, lambda: _confirmar(p, q, sitio, m))

    def opciones():
        mapa = todo_el_mapa(p)
        ayuda = ayuda_mapa() if mapa else tr("Selecciona a esta persona real, caída y a menos de tres metros y medio. Intro pide confirmación antes de recolectar.")
        filas = []
        for q in actores(p):
            if not _caido(p, q, mapa) or tomado(p, q):
                continue
            texto = tr("{nombre}: {estado}").format(nombre=q.nombre, estado=tr("fallecido") if q.muerto else tr("incapacitado"))
            if mapa:
                x, y, _ = A.posicion(p, q)
                texto = p.situar(x, y, texto)
            filas.append(Opcion(texto, lambda q=q: elegir(q), ayuda=ayuda))
        vacio = tr("No hay cuerpos disponibles en este mapa") if mapa else tr("No hay cuerpos disponibles cerca")
        return filas or [Opcion(vacio, ayuda=tr("Solo aparecen personas reales fallecidas o incapacitadas que todavía no se han recolectado. No se crean víctimas ni objetos al abrir este menú."))]

    m = Menu(p.app, lambda: titulo(p), lambda: _en_sitio(p, sitio, opciones) or [])
    p.app.abrir(m)


def comer(p):
    if not E.local(p) or p.j.objetos.get(CARNE,0)<=0:
        return False
    alivio = EP.preparar_alivio(p)
    p.j.objetos[CARNE]-=1
    p.j.salud=min(p.j.salud_max,p.j.salud+10)
    p.son("comer",cat="interfaz")
    EP.aliviar_actividad(p, alivio)
    p.decir(tr("Consumes una unidad de carne recolectada."),True)
    return True


def opcion_comida(p):
    return [Opcion(lambda:tr("Comer carne recolectada: {cantidad}").format(cantidad=p.j.objetos.get(CARNE,0)),lambda:comer(p),
                   ayuda=tr("Consume una unidad real. Recupera diez puntos de salud y cuenta como comida normal. Puedes consumirla aunque no tengas hambre."))] if E.local(p) and p.j.objetos.get(CARNE,0)>0 else []


def vender(p):
    if pacifismo.avisar(p):
        return False
    if not E.local(p) or not p.cfg["mercado_negro"] or p.j.objetos.get(ORGANOS,0)<=0:
        return False
    p.j.objetos[ORGANOS]-=1
    p.j.dinero+=PRECIO_ORGANO
    p.son("dinero",cat="interfaz")
    p.decir(tr("Vendes una unidad de órganos por {precio} euros.").format(precio=PRECIO_ORGANO),True)
    return True


def opciones_mercado(p):
    if not E.local(p) or not p.cfg["mercado_negro"] or p.j.objetos.get(ORGANOS,0)<=0:
        return []
    return [Opcion(lambda:tr("Vender órganos: {cantidad} unidades; {precio} euros cada una").format(cantidad=p.j.objetos.get(ORGANOS,0),precio=PRECIO_ORGANO),
                   lambda:vender(p),ayuda=tr("Vende una sola unidad de tu inventario real en el mercado negro. No entrega dinero si ya no queda ninguna."))]
