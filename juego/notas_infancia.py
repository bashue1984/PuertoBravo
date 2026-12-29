"""Recordatorios y deberes correctivos persistentes, sin bloquear las salidas."""
import copy
import uuid

from . import ciclo_vida as C, infancia_autonomia as A, retos_deberes as R
from .i18n import tr
from .menus import Menu, Opcion


def datos(s, crear=True):
    tabla = s.datos.get("notas_aula")
    if not isinstance(tabla, dict):
        if not crear:
            return {}
        tabla = s.datos["notas_aula"] = {"v": 1, "personas": {}}
    personas = tabla.get("personas")
    if not isinstance(personas, dict):
        if not crear:
            return {}
        personas = tabla["personas"] = {}
    ident = C.cuerpo(s.p)["id"]
    registro = personas.get(ident)
    if not isinstance(registro, dict):
        if not crear:
            return {}
        registro = personas[ident] = {"veces": 0, "incidentes": []}
    if not isinstance(registro.get("incidentes"), list):
        if not crear:
            return {}
        registro["incidentes"] = []
    return registro


def pendiente(s):
    return next((r for r in datos(s, False).get("incidentes", [])
                 if isinstance(r, dict) and r.get("estado") == "pendiente"), None)


def preparar(s, ficha, propuesta, resultado):
    if ficha.get("tipo") != "nota" or not resultado.get("ok"):
        return None
    historia = datos(s, False)
    primera = historia.get("veces", 0) == 0
    amable = primera and A.ejemplar(s.p)
    # Pasar notas nunca retira una salida ni borra una consecuencia ajena.
    if "sin_salidas_dia" in s.datos:
        propuesta["sin_salidas_dia"] = s.datos["sin_salidas_dia"]
    else:
        propuesta.pop("sin_salidas_dia", None)
    propuesta["avisos"] = int(s.datos.get("avisos", 0)) + (0 if amable else 1)
    resultado["texto"] = (tr("Tu familia recuerda tus buenos resultados y te pide que no des mal ejemplo pasando notas en clase. Esta vez basta con el recordatorio.")
                          if amable else tr("Debes corregir este incidente resolviendo unos deberes. Puedes retomarlos desde tu infancia; tus actividades no quedan bloqueadas por este incidente."))
    return {"id": uuid.uuid4().hex, "persona": C.cuerpo(s.p)["id"], "dia": s.p.dia,
            "estado": "recordatorio" if amable else "pendiente", "intentos": 0}


def confirmar(s, plan):
    if plan is None or plan["persona"] != C.cuerpo(s.p)["id"]:
        return
    historia = datos(s)
    if any(r.get("id") == plan["id"] or plan["id"] in r.get("notas_recibos", [])
           for r in historia["incidentes"] if isinstance(r, dict)):
        return
    historia["veces"] = max(0, int(historia.get("veces", 0))) + 1
    if plan["estado"] == "pendiente" and pendiente(s) is not None:
        incidente = pendiente(s)
        incidente["notas"] = max(1, int(incidente.get("notas", 1))) + 1
        incidente.setdefault("notas_recibos", []).append(plan["id"])
        return
    if plan["estado"] == "pendiente":
        plan["pregunta"] = R.crear()
        plan["generacion"] = 1
    historia["incidentes"].append(copy.deepcopy(plan))


def corregir_plan(s):
    incidente = pendiente(s)
    if not incidente or not s.avanzando:
        return
    pregunta = incidente.get("pregunta")
    if R.valido(pregunta):
        incidente["intentos"] = incidente.get("intentos", 0) + 1
        incidente.update(estado="resuelto", resuelto_dia=s.p.dia, respuesta=pregunta["a"] + pregunta["b"])
        incidente.pop("explicacion", None)


def abrir(s, origen):
    p = s.p
    incidente = pendiente(s)
    if (incidente is None or p.app.partida is not p or s.avanzando
            or not p.app.pila or p.app.pila[-1] is not origen or C.cuerpo(p).get("muerto")
            or C.cuerpo(p).get("desaparecido")):
        return False
    if not R.valido(incidente.get("pregunta")):
        incidente["pregunta"] = R.crear()
        incidente["generacion"] = max(0, int(incidente.get("generacion", 0))) + 1
    jugador, cuerpo, registro = p.j, C.cuerpo(p), s.datos
    identidad = cuerpo["id"]
    pregunta = incidente["pregunta"]
    generacion = incidente["generacion"]
    titulo, respuestas, correcta = R.presentar(pregunta)
    usada = False
    def vigente():
        return (not usada and p.app.partida is p and p.j is jugador and s.datos is registro
                and C.cuerpo(p) is cuerpo and cuerpo["id"] == identidad
                and not cuerpo.get("muerto") and not cuerpo.get("desaparecido") and not s.avanzando
                and pendiente(s) is incidente and incidente.get("pregunta") is pregunta
                and incidente.get("generacion") == generacion
                and p.app.pila and p.app.pila[-1] is menu)
    def responder(indice):
        nonlocal usada
        if not vigente():
            return
        usada = True
        incidente["intentos"] = max(0, int(incidente.get("intentos", 0))) + 1
        if indice == correcta:
            incidente.update(estado="resuelto", resuelto_dia=p.dia, respuesta=pregunta["a"] + pregunta["b"])
            incidente.pop("explicacion", None)
            p.app.cerrar(menu)
            p.decir(tr("Respuesta correcta. Este incidente queda corregido. No se repiten premios ni se cambia una nota escolar."), True)
            if p.app.pila and p.app.pila[-1] is origen:
                origen.refrescar(False)
        else:
            incidente["explicacion"] = copy.deepcopy(pregunta)
            incidente["pregunta"] = R.crear(anterior=pregunta)
            incidente["generacion"] += 1
            p.app.cerrar(menu)
            if p.app.pila and p.app.pila[-1] is origen:
                abrir(s, origen)
    menu = Menu(p.app, tr("Deberes para corregir el incidente. {pregunta}").format(pregunta=titulo),
                [Opcion(texto, lambda i=i: responder(i),
                        ayuda=tr("Elige la respuesta real. Si te equivocas, se explica el método y la solución antes de otra pregunta. Escape vuelve al menú anterior y conserva los deberes pendientes."))
                 for i, texto in enumerate(respuestas)],
                intro=R.explicar(incidente["explicacion"]) if R.valido(incidente.get("explicacion")) else tr("Resuelve una pregunta para corregir el incidente. Puedes volver y retomarla después; guardar o terminar turno no la borra."))
    menu._infancia_jugador = jugador
    p.app.abrir(menu)
    return True


def opcion(s, origen):
    p, jugador, cuerpo, registro = s.p, s.p.j, C.cuerpo(s.p), s.datos
    identidad, incidente = cuerpo["id"], pendiente(s)

    def retomar():
        if (p.app.partida is not p or p.j is not jugador or s.datos is not registro
                or C.cuerpo(p) is not cuerpo or cuerpo["id"] != identidad
                or pendiente(s) is not incidente or incidente is None):
            return False
        return abrir(s, origen() if callable(origen) else origen)

    return Opcion(tr("Retomar los deberes para corregir el incidente"), retomar,
                  ayuda=tr("Resuelve la pregunta pendiente. Un error explica el método y la respuesta antes de ofrecer otra pregunta. Puedes volver, guardar o terminar turno sin perder la tarea; no bloquea tus actividades ni cambia tus calificaciones."))
