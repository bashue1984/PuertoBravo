"""Cesión voluntaria del volante. Conducir y adquirir son decisiones diferentes."""
import random

from . import nucleo_estado as NE, espiritu_estado, posesion_estado
from .entidades import Persona
from .i18n import tr
from .menus import Menu, Opcion


def acordar(p, conductor, nombre_vehiculo, vigente, al_aceptar):
    """Conductor físico o ficha del núcleo. Solo una confirmación vigente llama al receptor."""
    ficha = conductor if isinstance(conductor, dict) else NE.ficha(p, conductor)
    if not ficha or not NE.local(p):
        return False
    cuerpo = ficha.get("cuerpo", ficha.get("id"))
    if not cuerpo or NE.por_cuerpo(p, cuerpo) is not ficha or not vigente():
        return False
    app, j, mundo = p.app, p.j, p.mundo
    nombre = ficha["nombre"]
    # Una respuesta estable por persona y modelo. Volver a pulsar F no cambia su decisión.
    preferencias = ficha.setdefault("conservar_vehiculos", {})
    if nombre_vehiculo not in preferencias:
        preferencias[nombre_vehiculo] = random.random() < .5
    conservar = preferencias[nombre_vehiculo]
    pregunta = (tr("{nombre}: ¿Puedo quedarme con el vehículo? Te dejo conducirlo, pero quiero recuperarlo cuando bajes.")
                if conservar else tr("{nombre}: Quiero regalarte este vehículo. ¿Quieres quedártelo y conducirlo?"))

    def resolver(acepta):
        if not app.pila or app.pila[-1] is not menu:
            return
        app.cerrar(menu)
        if not acepta:
            return
        if (app.partida is not p or p.j is not j or p.mundo is not mundo or not NE.local(p)
                or NE.por_cuerpo(p, cuerpo) is not ficha or not vigente()):
            return p.decir(tr("Esa plaza ya no está disponible."), True)
        al_aceptar(not conservar)

    si = tr("Sí, solo quiero conducirlo") if conservar else tr("Sí, aceptar el regalo y conducir")
    menu = Menu(app, nombre_vehiculo + ". " + pregunta.format(nombre=nombre), [
        Opcion(si, lambda: resolver(True)),
        Opcion(tr("No, dejarle el volante"), lambda: resolver(False))])
    app.abrir(menu)
    return True


def conductor(p, v):
    """Solo el conductor real puede ceder el vehículo. No basta con un pasajero."""
    q = getattr(v, "conductor", None)
    if q is None and not getattr(v, "pasajeros", ()):
        # Un vehículo sin conductor de tráfico puede tener personal persistente en su cabina.
        cabina = getattr(p, "_salas_transporte", {}).get(v, {})
        q = cabina.get("equipo", {}).get("guia")
    if (isinstance(q, Persona) and not q.muerto and not q.hostil and q.salud > 0
            and not getattr(q, "desaparecido", False) and NE.miembro(p, q)
            and not NE.espiritual(p, q) and not posesion_estado.controlado(p, q)
            and getattr(q, "veh", None) in (None, v)):
        return q
    return None


def prestar(p, v, ficha, *, temporal=True):
    """La unidad de línea se retira al bajar. La de la calle vuelve a su conductor."""
    if (not NE.local(p) or not ficha or NE.miembros(p).get(ficha.get("id")) is not ficha
            or p.j.veh or v not in p.vehiculos or v.muerto or p.es_mio(v)
            or getattr(v, "vehiculo_inventario", None) or getattr(v, "_prestamo_nucleo", None)):
        return False
    v._prestamo_nucleo = ficha["id"]
    v._prestamo_linea = temporal
    v._prestamo_marcha = v.ia or "aparcado"
    v.propio = v.cerrado = False
    return True


def solicitar(p, v, vigente, remoto):
    q = conductor(p, v)
    if q is None:
        return False
    s = p.sis.rutinas_vehiculos
    registro = s.propietario(v)

    def disponible():
        return (vigente() and p.j.veh is None and not p.transicion and not espiritu_estado.observador(p)
                and conductor(p, v) is q and v.ardiendo < 0 and not getattr(v, "remolcado_por", None)
                and not getattr(v, "alquilado", False) and not getattr(v, "prestado_de", None)
                and not getattr(v, "_conductor_robo", None) and not getattr(v, "id_red", None)
                and not v.tag and v.ia not in ("policia", "enemigos", "ambulancia", "bomberos", "chofer")
                and s.propietario(v) is registro and (not registro or s.actores.get(registro["id"]) is q))

    def tomar(regalo):
        propio = p.es_mio(v)
        if not hasattr(v, "pasajeros"):
            v.pasajeros = []
        if not propio and not regalo:
            if not prestar(p, v, NE.ficha(p, q), temporal=False):
                return p.decir(tr("Esa plaza ya no está disponible."), True)
            # El conductor conserva sus objetos y ocupa otro asiento hasta la devolución.
            if q in p.personas:
                p.personas.remove(q)
            if q not in v.pasajeros:
                v.pasajeros.append(q)
            q.veh = v
        else:
            if registro:
                s._sin_coche(registro, q, v)
                s.coches.pop(registro["id"], None)
                registro["coche"] = {"ausente": True}
                v.__dict__.pop("_rv_id", None)
            if q in v.pasajeros:
                v.pasajeros.remove(q)
            q.veh = None
            q.x, q.y = p.mundo.punto_libre(v.x + 2, v.y + 2)
            if q not in p.personas:
                p.personas.append(q)
            if not propio:
                v.robado = False
                v._regalo_nucleo = True
                p.hacer_mio(v, callar=True)
        cabina = getattr(p, "_salas_transporte", {}).get(v, {})
        if cabina.get("equipo", {}).get("guia") is q:
            cabina["equipo"].pop("guia")
            cabina.get("sitios", {}).pop(q, None)
        v.conductor = None
        v.cerrado = False
        if remoto:
            p.j.x, p.j.y = p.mundo.punto_libre(v.x, v.y)
            p.objetivo = None
            p.son("teletransporte", cat="interfaz")
            p.trucos_usar()
        p._subir(v, False)

    if not disponible():
        p.decir(tr("Esa plaza ya no está disponible."), True)
    elif p.es_mio(v):
        tomar(False)
    else:
        acordar(p, q, v.nombre, disponible, tomar)
    return True


def devolver(p, v):
    ident = getattr(v, "_prestamo_nucleo", None)
    if not ident:
        return False
    if p.ultimo_veh is v:
        p.ultimo_veh = None
    if getattr(v, "_prestamo_linea", False):
        p.quitar_vehiculo(v)
        return True
    ficha = NE.miembros(p).get(ident)
    q = next((a for a in [*getattr(v, "pasajeros", ()), *p.personas]
              if ficha and NE.ficha(p, a) is ficha and not a.muerto), None)
    if not q or v.muerto:
        return False
    if q in p.personas:
        p.personas.remove(q)
    if q not in getattr(v, "pasajeros", ()):
        v.pasajeros = [*getattr(v, "pasajeros", ()), q]
    v.conductor, q.veh, q.x, q.y = q, v, v.x, v.y
    v.ocupado, v.propio = True, False
    v.ia = v.__dict__.pop("_prestamo_marcha", "aparcado")
    v.__dict__.pop("_prestamo_nucleo", None)
    v.__dict__.pop("_prestamo_linea", None)
    p.decir(tr("{nombre} vuelve a tomar el volante.").format(nombre=q.nombre), True)
    return True
