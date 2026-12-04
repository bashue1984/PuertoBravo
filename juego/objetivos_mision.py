"""La Q conserva las referencias reales de la tarea, sin ampliar el alcance de las armas."""
from .entidades import Objeto, Persona, Vehiculo
from . import necesidades_npc as N, trucos_armas as A


def menu(p):
    """El atajo de la edición anterior usa la opción y el menú guardados actuales."""
    if not A.local(p) or not p.truco("categorias_objetivo"):
        return False
    from . import menus_trucos
    menus_trucos.SUBMENUS["elegir_categoria_objetivo"](p, None)
    return True


def actuales(p):
    """Solo entidades vivas materializadas en la escena actual; nunca por nombre o etiqueta."""
    if not A.local(p):
        return []
    tareas = [t for t in (getattr(p, "mision", None), getattr(p, "trabajo", None)) if isinstance(t, dict)]
    if not tareas:
        return []
    personas = list(p.personas)
    for v in p.vehiculos:
        if not v.muerto:
            personas.extend(getattr(v, "pasajeros", ()))
    resultado = []

    def agregar(o):
        if isinstance(o, Persona):
            valido = o in personas and not o.muerto and o.salud > 0 and not N.oculto(p, o)
        elif isinstance(o, Vehiculo):
            valido = o in p.vehiculos and not o.muerto and o.salud > 0 and o is not p.j.veh
        elif isinstance(o, Objeto):
            valido = o in p.objetos and not getattr(o, "recogido", False)
        else:
            return
        if valido and o not in resultado:
            resultado.append(o)

    for tarea in tareas:
        for clave in ("veh", "veh_objetivo", "objeto", "objetivo"):
            agregar(tarea.get(clave))
        for clave in ("enemigos", "veh_enemigos", "personas", "sospechosos"):
            grupo = tarea.get(clave, ())
            for o in grupo if isinstance(grupo, (list, tuple)) else ():
                agregar(o)
    from . import misiones_seguimiento
    seguido = misiones_seguimiento.objetivo(p)
    if seguido is not None and seguido not in resultado:
        resultado.append(seguido)
    return resultado


def combinar(p, normales, mision):
    """Las categorías siguen filtrando lo ajeno a la tarea; los objetos siguen siendo GPS."""
    lista = list(normales)
    if mision and p.truco("categorias_objetivo") and p.tru().get("cat_objetivo") == "objetos":
        lista.extend(o for o in p.objetos if not getattr(o, "recogido", False))
    for o in mision:
        if o not in lista:
            lista.append(o)
    x, y = p.pos()
    return sorted(lista, key=lambda o: o.dist(x, y))
