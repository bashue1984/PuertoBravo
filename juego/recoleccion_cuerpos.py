"""Acción abstracta sobre un cuerpo real; inventario finito, sin descripción gráfica."""
import uuid

from .i18n import tr
from . import alivio_actividades as AA
from .menus import Menu, Opcion
from .entidades import Persona
from . import equipo_especial as E, necesidades_npc as N, trucos_armas as A

ORGANOS = "organos_recolectados"
CARNE = "carne_recolectada"
PRECIO_ORGANO = 1000


def actores(p):
    vistos=set()
    for q in list(p.personas)+[q for v in p.vehiculos for q in getattr(v,"pasajeros",())]:
        if isinstance(q,Persona) and id(q) not in vistos and all(getattr(q,k,None) is None for k in ("po_id","pe_id","id_red")):
            vistos.add(id(q))
            yield q


def valido(p, q):
    return (E.local(p) and q in actores(p) and not N.oculto(p,q)
            and q.tipo not in ("perro","perro_policia") and not getattr(q,"inofensivo",False)
            and not getattr(q,"deportivo",False) and A.distancia(p,q) <= 3.5
            and (q.muerto or E.incapacitado(p,q) or getattr(q,"t_gas",0)>0))


def tomado(p, q):
    token = E.estado(q).get("id_cuerpo")
    cuerpos = E.estado(p.j).get("cuerpos", [])
    return bool(getattr(q,"cuerpo_recolectado",False) or token and isinstance(cuerpos,list) and token in cuerpos)


def recoger(p, q):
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
        if not q.muerto:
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


def _en_sitio(p, escena, accion):
    if not E.local(p) or p.app.partida is not p:
        return False
    if escena is not None:
        if escena is not getattr(p,"_combate_interior",None) or escena.terminada or escena not in p.app.pila:
            return False
        with escena.contexto():
            return accion()
    if getattr(p,"_combate_interior",None) is not None:
        return False
    return accion()


def confirmar(p,q):
    escena=getattr(p,"_combate_interior",None)
    return _en_sitio(p,escena,lambda:_confirmar(p,q,escena))


def _confirmar(p,q,escena):
    if not valido(p,q) or tomado(p,q):
        p.app.son("error")
        return
    p.objetivo=q
    def si():
        if m in p.app.pila:
            p.app.cerrar(m)
        _en_sitio(p,escena,lambda:recoger(p,q))
    m=Menu(p.app,tr("¿Recolectar de {nombre}? Si sigue vivo, esta acción lo mata.").format(nombre=q.nombre),[
        Opcion(tr("No, volver"),lambda:p.app.cerrar(m),ayuda=tr("No cambias el cuerpo ni recibes objetos.")),
        Opcion(tr("Sí, recolectar una sola vez"),si,ayuda=tr("Acción abstracta e irreversible sobre esta persona real. Si vive, causa su muerte por los mecanismos normales. Entrega una unidad de órganos y una de carne; nunca se repite con el mismo cuerpo."))])
    p.app.abrir(m)


def menu(p):
    escena=getattr(p,"_combate_interior",None)
    def opciones():
        filas=[Opcion(tr("{nombre}: {estado}").format(nombre=q.nombre,estado=tr("fallecido") if q.muerto else tr("incapacitado")),
                      lambda q=q:_en_sitio(p,escena,lambda:confirmar(p,q)),ayuda=tr("Selecciona a esta persona real, caída y a menos de tres metros y medio. Intro pide confirmación antes de recolectar."))
               for q in actores(p) if valido(p,q) and not tomado(p,q)]
        return filas or [Opcion(tr("No hay cuerpos disponibles cerca"),ayuda=tr("Solo aparecen personas reales fallecidas o incapacitadas que todavía no se han recolectado. No se crean víctimas ni objetos al abrir este menú."))]
    p.app.abrir(Menu(p.app,tr("Cuerpos cercanos"),lambda:_en_sitio(p,escena,opciones) or []))


def comer(p):
    if not E.local(p) or p.j.objetos.get(CARNE,0)<=0:
        return False
    if p.j.salud>=p.j.salud_max and (not p.vida_realista() or p.j.hambre<15):
        p.decir(tr("Ahora no necesitas comer."),True)
        return False
    p.j.objetos[CARNE]-=1
    p.j.salud=min(p.j.salud_max,p.j.salud+10)
    p.son("comer",cat="interfaz")
    p.decir(tr("Consumes una unidad de carne recolectada."),True)
    return True


def opcion_comida(p):
    return [Opcion(lambda:tr("Comer carne recolectada: {cantidad}").format(cantidad=p.j.objetos.get(CARNE,0)),lambda:comer(p),
                   ayuda=tr("Consume una unidad real. Recupera diez puntos de salud y cuenta como comida normal. Si no necesitas comer, no se gasta."))] if E.local(p) and p.j.objetos.get(CARNE,0)>0 else []


def vender(p):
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
