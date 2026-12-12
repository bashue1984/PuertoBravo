"""Sondas nativas de familia, expediente y continuidad entre infancia y adultez."""
import copy
import math

COMPROBACIONES = (
    "family_birth_named_identity",
    "childhood_journal_native_results",
    "childhood_record_native_readonly",
    "family_adult_phone_identity",
    "family_journal_prison_save_reload",
    "family_journal_release_phone",
    "family_native_adjacent_home_visits",
    "family_dead_contact_save_reload",
)


def _contactos(p):
    return {k["familia_id"]: k for k in p.j.conocidos if k.get("familia_id")}


def _juego(app, p):
    while app.pila and app.pila[-1] is not p:
        app.cerrar(app.pila[-1])


def ejecutar(app, pygame, recibo, comprobar, elegir, responder_laser):
    from juego import ciclo_vida as C, familia_origen as O, infancia_familia as IF
    from juego import infancia_diario as D, menus_infancia_diario as MD
    from juego import menus_charla as MC, menus_movil as MM, menus_lugar as ML
    from juego import combate_interiores as CI, familia_cuidados as FC
    from juego import justicia as J, prision_prologo as PP

    for clave, valor in dict(vida_realista=False, brotes_ficticios=False, brotes_delictivos=False,
                             velocidad_edad=1.0, permitir_trucos=False, horarios="apagado").items():
        app.cfg[clave] = valor
    app.empezar_partida(None, infancia=True)
    p = app.partida
    fs = {f["parentesco"]: f for f in O.registros(p)}
    ids = {f["id"] for f in fs.values()}
    nombres = {f["id"]: O.nombre(f) for f in fs.values()}
    cuerpos = {f["id"]: f["cuerpo"] for f in fs.values()}
    comprobar(recibo, "family_birth_named_identity",
              len(ids) == 3 and fs["madre"]["nombre"] not in ("Madre", "Mother")
              and fs["padre"]["nombre"] not in ("Padre", "Father")
              and fs["tutora"]["apellido"]
              and fs["tutora"]["nombre"] not in ("Tutora de la familia", "Family guardian")
              and all(C.edad(p, f["cuerpo"]) == 18 for f in fs.values())
              and IF.resumen(p.sis.infancia).startswith(
                  (p.j.nombre + " " + p.j.apellido).strip() + ": 0 años; ánimo ")
              and not _contactos(p))

    C.cuerpo(p)["edad_dias"] = 10 * C.ANIO
    p.reloj = 480
    menu = app.pila[-1]
    menu.refrescar(False)
    p.j.dinero, p.j.banco = 1234, 5678
    escuela = p.sis.infancia.realizar("primaria_casa")
    ficha = next(f for f in p.datos["infancia_actividades"] if f["id"] == "laser_tag")
    for acierto in (False, True, True):
        menu.refrescar(False)
        elegir(app, pygame, ficha["nombre"])
        responder_laser(app, pygame, acierto)
    ident = C.cuerpo(p)["id"]
    filas = D.entradas(p.j.infancia.datos, ident)
    juegos = [f for f in filas if f["actividad"] == "laser_tag"]
    clases = [f for f in filas if f["actividad"] == "primaria_casa"]
    comprobar(recibo, "childhood_journal_native_results",
              escuela["ok"] and len(filas) == 4 and len(clases) == 1
              and clases[0]["evaluacion"] == "sin_calificacion" and clases[0]["asistencias"] == 1
              and [(f["evaluacion"], f["resultado"]) for f in juegos] == [
                  ("incorrecta", "practica_fallo"), ("correcta", "completada"),
                  ("correcta", "practica_repetida")]
              and p.j.infancia.datos.get("vales") == ficha["premios"])
    menu.premios()
    fondos = p.j.dinero, p.j.banco
    diario = copy.deepcopy(p.j.infancia.datos[D.CLAVE])
    antes = p.dia, p.reloj, fondos, copy.deepcopy(p.j.hab), copy.deepcopy(p.j.infancia.datos)
    elegir(app, pygame, "Teléfono (M)")
    telefono = app.pila[-1]
    viejo = next(o.accion for o in telefono.opciones if o.texto == MD.titulo())
    elegir(app, pygame, MD.titulo())
    elegir(app, pygame, "Escolaridad y resultados")
    lista = app.pila[-1]
    app.inyectar(pygame.K_F1)
    app.inyectar(pygame.K_RETURN)
    comprobar(recibo, "childhood_record_native_readonly",
              len([o for o in lista.opciones if o.texto != "Volver"]) == 1
              and "No se registró una calificación." in lista.opciones[0].texto
              and "Asistencias registradas: 1" in lista.opciones[0].ayuda
              and (p.dia, p.reloj, (p.j.dinero, p.j.banco), p.j.hab, p.j.infancia.datos) == antes)
    while app.pila[-1] is not menu:
        app.cerrar(app.pila[-1])
    pila = list(app.pila)
    viejo()
    if app.pila != pila:
        raise RuntimeError("Un teléfono cerrado volvió a abrir el expediente")

    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO
    p.sis.infancia._actualizar_etapa()
    comprobar(recibo, "family_adult_phone_identity",
              p.j.infancia.datos["fase"] == "transicion" and set(_contactos(p)) == ids
              and all(f["cuerpo"] is cuerpos[f["id"]] for f in fs.values())
              and {f["id"]: O.nombre(f) for f in O.registros(p)} == nombres)
    if not PP.ingresar(p.sis.infancia):
        raise RuntimeError("No se inició la prisión del prólogo")
    app.inyectar(pygame.K_ESCAPE)
    p.sis.infancia.bloquear()
    escena = app.pila[-1]
    if not isinstance(escena, PP.Escena):
        raise RuntimeError("No se abrió la prisión nativa")
    escena.menu_estado(p)
    elegir(app, pygame, MD.titulo())
    app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = app.partida
    comprobar(recibo, "family_journal_prison_save_reload",
              p.j.infancia.datos["fase"] == "prision" and set(_contactos(p)) == ids
              and C.cuerpo(p)["id"] == ident and p.j.infancia.datos[D.CLAVE] == diario
              and (p.j.dinero, p.j.banco) == fondos
              and {f["id"]: O.nombre(f) for f in O.registros(p)} == nombres)
    p.dia = p.jus_salida_dia()
    p.reloj = J.AJ("salida_hora") * 60 - 1
    C.estado(p)["dia"] = p.dia
    p.jus_preso()["peculio"] = 0
    PP.datos(p)["prision_rapida"] = True
    if not PP.paso_rapido(p):
        raise RuntimeError("No terminó la condena nativa")
    app.inyectar(pygame.K_ESCAPE)
    p.sis.infancia.bloquear()
    _juego(app, p)
    p.intro_pendiente = False
    MM.movil(p)
    elegir(app, pygame, MD.titulo())
    elegir(app, pygame, "Cuenta de tu infancia")
    comprobar(recibo, "family_journal_release_phone",
              not p.jus_preso() and p.j.infancia.datos["fase"] == "adulta"
              and set(_contactos(p)) == ids and C.cuerpo(p)["id"] == ident
              and p.j.infancia.datos[D.CLAVE] == diario
              and len([o for o in app.pila[-1].opciones if o.texto != "Volver"]) == 4
              and (p.j.dinero, p.j.banco) == fondos)
    _juego(app, p)
    MC.conocidos(p)
    madre = next(f for f in O.registros(p) if f["parentesco"] == "madre")
    elegir(app, pygame, "Visitar a " + O.nombre(madre))
    gps_familiar = p.gps is not None
    _juego(app, p)
    propiedades, garajes = list(p.j.propiedades), copy.deepcopy(p.j.garajes)
    abuela = p.lugares["casa_abuela"]
    visitas = []
    for parentesco in ("madre", "tutora"):
        f = next(f for f in O.registros(p) if f["parentesco"] == parentesco)
        l = p.lugares[f["lugar"]]
        p.j.x, p.j.y = l.x, l.y
        actor = next(q for q, r in p._familia_actores.items() if r is f)
        ML.lugar(p, l)
        elegir(app, pygame, O.nombre(f) + ":")
        saludo = any(o.texto == "Saludar y preguntar cómo se encuentra" for o in app.pila[-1].opciones)
        _juego(app, p)
        if not CI.abrir(p, l):
            raise RuntimeError("No se abrió el interior familiar")
        visitas.append(saludo and actor in app.pila[-1].gente and actor.ciclo_vida is f["cuerpo"]
                       and not FC.romance_permitido(p, actor)
                       and l.y == abuela.y and math.hypot(l.x - abuela.x, l.y - abuela.y) <= 25
                       and len([q for q in p.personas if getattr(q, "_familia_id", None) == f["id"]]) == 1)
        _juego(app, p)
    comprobar(recibo, "family_native_adjacent_home_visits",
              gps_familiar and all(visitas) and p.j.propiedades == propiedades and p.j.garajes == garajes,
              visited_original_relatives=visitas)

    f = next(f for f in O.registros(p) if f["parentesco"] == "tutora")
    f["muerto"] = f["cuerpo"]["muerto"] = True
    app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = app.partida
    k = _contactos(p)[f["id"]]
    comprobar(recibo, "family_dead_contact_save_reload",
              "ha fallecido" in p.llamar_conocido(k)
              and not O.localizar(p, k) and set(_contactos(p)) == ids
              and not any(r["id"] == f["id"] for r in p._familia_actores.values())
              and p.j.infancia.datos[D.CLAVE] == diario)
