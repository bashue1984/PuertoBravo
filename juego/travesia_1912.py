"""Primera página del diario. Un solo cruce de época, un cuerpo y un pago por turno."""
from . import ciclo_vida as C, espiritu_estado as E, moda_historica, pasaje, trayectoria, vidas_epocas as V
from .entidades import Vehiculo
from . import redes_epocas
from .i18n import tr
from .menus import Menu, Opcion


def comenzar(p):
    linea = V.actual(p)
    linea["titanic"] = {"cuerpo": C.cuerpo(p)["id"], "turno": 0, "litera": False,
                        "mando": False, "terminada": False, "salvado": False}
    if not p.truco("legado_epocas"):
        p.j.dinero = p.j.banco = 0


def pendiente(p):
    if p.mundo.id != "new_calder" or not E.local(p):
        return None
    linea = V.actual(p)
    d = linea.get("titanic") if linea else None
    if (isinstance(d, dict) and not d.get("terminada") and d.get("cuerpo") == C.cuerpo(p)["id"]
            and not E.observador(p)):
        return d


def abrir(p):
    d = pendiente(p)
    if not d or p.transicion or p.app.partida is not p or p.j.veh or p.app.pila[-1] is not p:
        return False
    app, j = p.app, p.j
    barco = Vehiculo(p.modelos["fl_titanic"], *p.pos())
    barco.salud = d.get("salud", barco.salud)
    diario = len(V.actual(p).get("diario", ()))
    viaje = [None]

    def grabar():
        s = viaje[0]
        if s and s.salvamento:
            e = s.salvamento
            d.update(salvado=e.salvado, salud=barco.salud, fase=e.fase, evacuados=sorted(e.a_salvo),
                     rescate_terminado=e.finalizado, salud_inicial=getattr(e, "salud", barco.salud_max))

    def en_travesia():
        return (app.partida is p and p.j is j and pendiente(p) is d and not p.transicion
                and menu in app.pila and "trayectoria" not in d)

    def vigente():
        return en_travesia() and app.pila[-1] is menu

    def finalizar():
        if app.partida is not p or p.j is not j or pendiente(p) is not d or p.transicion:
            return
        grabar()
        d["terminada"] = True
        anio = d.get("trayectoria", {}).get("anio", 1912)
        trayectoria.avanzar_edad(p, 1929 - anio)
        V.guardar_actual(p)
        llegada = p.sis.historica.llegada_diario()
        aviso = (p.mundo.nombre + ", 1929. " + trayectoria.balance(d["trayectoria"]) if "trayectoria" in d
                 else tr("Diecisiete años después. New Calder, 1929. Conservas tu paga."))
        if len(d.get("trayectoria", {}).get("prensa", [])) == 16:
            aviso = tr("A tu señal, el Ciudad de Brava entra en New Calder. Tras la popa desfilan los barcos de tu imperio. Desde tierra, los trenes y camiones de la cooperativa contestan a tu sirena.") + " " + aviso
        app.decir(aviso + " " + llegada, True)

    def abrir_anuario():
        def actual():
            return app.partida is p and p.j is j and not p.transicion and pendiente(p) is d
        app.abrir(trayectoria.Anuario(p, d, actual, finalizar))

    def empezar():
        grabar()
        menu.al_cerrar = None
        app.cerrar(menu)
        abrir_anuario()

    if "trayectoria" in d:
        abrir_anuario()
        return True

    def recorrer():
        if not vigente():
            return
        s = viaje[0] = pasaje.abrir(p, "crucero", tr("RMS Titanic, 1912"), vehiculo=barco, mando=d["mando"])
        # Este barco solo pertenece al diario, nunca forma parte del tráfico de New Calder.
        s.travesia_vigente = lambda: (viaje[0] is s and s.vehiculo is barco and menu in app.pila
                                      and p.j is j and pendiente(p) is d)
        s.litera_disponible = d["litera"]
        personal = s.estado["equipo"]
        if d["mando"]:
            s.conductor = personal["oficial"]
            s.posiciones[s.conductor] = (49., 60.)
            s.rondas.pop(s.conductor, None)
        elif s.conductor:
            s.identificar(s.conductor, "Vidal", "h", 64, tr("Capitán"))
        if s.salvamento and "fase" in d:
            e = s.salvamento
            e.salvado, e.finalizado, e.salud = d["salvado"], d["rescate_terminado"], d["salud_inicial"]
            e.a_salvo, e.fase = set(d["evacuados"]), d["fase"]
        s.guardar_travesia = grabar

    def trabajar(turno):
        if not vigente() or "trayectoria" in d or d["turno"] != turno or d.get("rescate_terminado") and not d["salvado"]:
            return
        d["turno"] += 1
        d["litera"] = True
        d["mando"] = turno == 3
        j.dinero += (6, 10, 14, 20)[turno]
        menu.i = 0
        menu.al_entrar()

    def titulo():
        grabar()
        suceso = (
            (tr("Llegas con el legado de tus otras vidas. Entradas del diario: {n}.") if p.truco("legado_epocas")
             else tr("No tienes casa ni dinero. Conservas lo aprendido en tu infancia. Entradas del diario: {n}.")).format(n=diario),
            tr("Marinería. Has ganado una litera. Te ofrecen la guardia nocturna."),
            tr("Vigía. Lidia ha visto hielo. La tripulación necesita un simulacro."),
            tr("Oficial. El capitán Vidal prohíbe a Lidia manejar las máquinas. Puedes pedir una votación para relevarlo."),
            tr("Estás al mando. La tripulación ha elegido a Lidia por su experiencia. Inés cubre el puente cuando sales."))
        return tr("RMS Titanic, 1912. {nombre}. {paso} Paga: {n}.").format(
            nombre=(j.nombre + " " + j.apellido).strip(), paso=suceso[d["turno"]], n=j.dinero)

    def opciones():
        grabar()
        turno = d["turno"]
        ops = []
        if turno < 4 and (not d.get("rescate_terminado") or d["salvado"]):
            tarea = (tr("Trabajar en cubierta"), tr("Cubrir la guardia"), tr("Hacer un simulacro para todos"),
                     tr("Reclamar el mando mediante una votación"))[turno]
            ops.append(Opcion(tarea, lambda: trabajar(turno),
                              ayuda=tr("Completa este turno una sola vez. Tu paga pasa a la siguiente etapa.")))
        ops.append(Opcion(tr("Recorrer el Titanic"), recorrer,
                          ayuda=tr("Usa L para visitar las salas o responder a la alerta de hielo. F vuelve al diario.")))
        ops.extend(trayectoria.opcion(p, d, vigente, empezar))
        ops.extend(moda_historica.opciones(p, 1912))
        ops.extend(redes_epocas.opciones(p, 1912, en_travesia))
        ops.append(Opcion(tr("Continuar en 1929"), lambda: app.cerrar(menu) if vigente() else None,
                          ayuda=tr("Termina la travesía con tu cargo actual. Escape también pasa a 1929.")))
        return ops

    menu = Menu(app, titulo, opciones, al_cerrar=finalizar)
    p.son("sirena_barco", cat="interfaz", vol=.4)
    app.abrir(menu)
    return True
