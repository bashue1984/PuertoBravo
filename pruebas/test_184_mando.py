"""1.8.4, foro: jugar con mando también en los trabajos, los minijuegos y el GPS, y que lo que se dice nombre los botones.

Con un mando simulado (de PlayStation y de Xbox, sin tocar el teclado): el turno de mecánico entero, una partida de bolos y
otra de dardos, una faena de cargar sacos y lo que cuentan esas pantallas, que dice el botón y no la tecla. Además, lo que
solo está en el menú de acciones (Control G, Mayúsculas O) ya no se dice como «R1 G», y la opción «Nombres de los botones
del mando»: automático, Xbox, PlayStation, Nintendo o por posición.
"""
import pygame
import pytest

from juego import ayuda, faenas, mando, menus_taller as MT, mecanico_mas as MM, ocio, sistemas
from juego.menus import Menu
from test_171_mando import Md
from test_184_mecanico_mas import _ir, _partida
from ayudas.menus import elegir, entrar_en_opciones

NOMBRE = {"ps": {"a": "Equis", "lb": "L1"}, "xbox": {"a": "A", "lb": "LB"}}


def _a_la_opcion(md, que):
    """En el menú de delante, baja con la cruceta hasta la opción que cumpla que(i, opción) y la elige con A o Equis."""
    m = md.app.pila[-1]
    assert isinstance(m, Menu), m
    for _ in range(len(m.opciones) + 1):
        if que(m.i, m.opciones[m.i]):
            md.pulsar("a")
            return
        md.pulsar("abajo")
    raise AssertionError("no está esa opción")


def _reparar_con_mando(robot, md, t):
    """Un coche entero, solo con botones: diagnóstico, presupuesto, elevador, herramienta, pieza, pasos y entrega."""
    c = t.coche
    a = c["averia"]
    md.pulsar("rb")                                              # decir qué tiene (la D)
    _a_la_opcion(md, lambda i, o: o.texto.startswith(a["nombre"]))
    if t.coche is None:
        return False
    if c["fase"] == "presupuesto":
        md.pulsar("a")
        claves = [k for k, _, _ in t.opciones_presupuesto()]
        bueno = claves.index(next(k for k in ("lista", "verdad", "ensenar", "explicar", "firme", "descuento") if k in claves))
        _a_la_opcion(md, lambda i, o: i == bueno)
        if t.coche is not c:
            return False
    assert c["fase"] == "desmontar", c["fase"]
    if a["requiere"] == "elevador" and not t.elevado:
        md.pulsar("rt")                                          # el elevador (la E)
    md.pulsar("lb")                                              # la estantería de las herramientas (la H)
    est = robot.app.pila[-1]
    hi = next(k for k, (ident, _, _) in enumerate(est._cosas) if ident == a["herramienta"])
    _a_la_opcion(md, lambda i, o: i == hi)
    for fase in ("desmontar", "montar"):
        if fase == "montar" and a["pieza"]:
            md.pulsar("lt")                                      # la estantería de las piezas (la P)
            est = robot.app.pila[-1]
            pi = next(k for k, (ident, _, _) in enumerate(est._cosas) if ident == a["pieza"])
            _a_la_opcion(md, lambda i, o: i == pi)
        for _ in range(len(a[fase])):
            md.pulsar("a")
            k = c["desmontados"] if fase == "desmontar" else c["montados"]
            bueno = next(i for i, (clave, _) in enumerate(t.opciones_paso()) if clave == str(k))
            _a_la_opcion(md, lambda i, o: i == bueno)
    assert c["fase"] == "probar"
    if t.elevado:
        md.pulsar("rt")
    md.pulsar("a")                                               # probarlo y entregarlo
    return True


@pytest.mark.parametrize("tipo", ["ps", "xbox"])
def test_el_turno_de_mecanico_entero_con_el_mando(robot, tipo):
    p = _partida(robot)
    md = Md(robot, tipo)
    l = _ir(robot, p, "taller_chispas")
    pant = MM.turno(p, l, "medio")
    t = pant.turno
    assert robot.app.pila[-1] is pant
    # la entrada dice con qué botón salen las teclas, no «F1»
    assert "F1, las teclas" not in robot.dicho() and ("botón Crear o Share, las teclas" if tipo == "ps" else "botón Vista, las teclas") in robot.dicho()
    # la ayuda, con el botón Crear o Vista: cada tecla con su botón; lo que no lo tiene, en el menú del taller
    del robot.app.voz.registro[:]
    md.pulsar("back")
    ayuda_txt = robot.dicho()
    assert f"El botón {NOMBRE[tipo]['lb']}: la estantería de las herramientas" in ayuda_txt
    assert f"El botón {NOMBRE[tipo]['a']}: lo que toca" in ayuda_txt
    assert "La cruceta izquierda, ya montado" in ayuda_txt and "La palanca derecha pulsada: devolver la herramienta" in ayuda_txt
    assert "En el menú del taller" in ayuda_txt and "(con el teclado, O)" in ayuda_txt
    assert "H: la estantería" not in ayuda_txt and "Intro: lo que toca" not in ayuda_txt
    # y lo que cuenta en mitad del turno («tecla H», «Intro para cada paso») también
    del robot.app.voz.registro[:]
    pant.decir("Coge la llave de la estantería, tecla H, y luego Intro para cada paso. Pulsa la G para devolverla.")
    dicho = robot.dicho()
    assert "tecla H" not in dicho and "Intro" not in dicho and f"el botón {NOMBRE[tipo]['lb']}" in dicho and "hundiéndola" in dicho
    # los dos coches del medio turno, solo con el mando
    hechos = 0
    while t.coche is not None:
        _reparar_con_mando(robot, md, t)
        hechos += 1
        if t.coche is None and t.tarea:
            t.tarea = None
        if t.coche is None and t.quedan():
            md.pulsar("a")
    assert hechos == 2
    # las horas extra, el banco y devolver la herramienta están en el menú del taller, que abre B o Círculo
    md.pulsar("b")
    textos = [o.texto for o in robot.app.pila[-1].opciones]
    assert any(x.startswith("El banco") for x in textos) and any(x.startswith("Devolver a su sitio") for x in textos)
    md.pulsar("b")
    md.pulsar("a")                                               # terminar
    assert t.terminado and robot.app.pila[-1] is p


def _centrar_con_mando(md, t):
    m = t.mira
    for _ in range(200):
        err = m["x"] - m["obj"]
        if abs(err) <= m["tol"]:
            break
        md.pulsar("izquierda" if err > 0 else "derecha")
    md.pulsar("a")


def _jugar_con_mando(robot, md, t, tope=30000):
    for _ in range(tope):
        if t not in robot.app.pila:
            return
        if robot.app.pila[-1] is not t:
            md.pulsar("a")                                       # los diálogos del final, con A o Equis
            continue
        if t.mira is not None and not t.cola:
            _centrar_con_mando(md, t)
        elif t.barrido is not None and not t.cola:
            b = t.barrido
            if abs(b["v"] - b["obj"]) <= b["tol"] * 0.5:
                md.pulsar("a")
        elif not t.cola and not t.acabado:
            md.pulsar("a")
        robot.frames(1)
    raise AssertionError("la partida no acaba")


def test_bolos_con_el_mando_y_su_ayuda_dice_los_botones(robot):
    from juego import ocio_juegos as oj
    p = robot.nueva_partida()
    p.j.dinero = 100
    md = Md(robot, "ps")
    del robot.app.voz.registro[:]
    t = ocio.lanzar(p, {"juego": "bolos", "rival": {"id": "prueba", "nombre": "Paco", "caracter": "novato", "habilidad": 0, "farol": 0, "agresividad": 30, "tipo": "rival"}, "apuesta": 10})
    assert isinstance(t, oj.Bolos)
    assert "Pulsa Intro" not in robot.dicho() and "Pulsa el botón Equis para coger la bola" in robot.dicho()
    del robot.app.voz.registro[:]
    md.pulsar("back")                                            # la ayuda
    a = robot.dicho()
    assert "La cruceta izquierda y la cruceta derecha: apuntar" in a and "El botón Equis: coger la bola" in a and "El botón Círculo: dejarlo" in a
    assert "Intro:" not in a and "Escape:" not in a
    _jugar_con_mando(robot, md, t)
    assert "Fin de la partida" in robot.dicho()
    assert t.total >= 5 * 9


def test_dardos_con_el_mando(robot):
    from juego import ocio_juegos as oj
    p = robot.nueva_partida()
    md = Md(robot, "xbox")
    t = ocio.lanzar(p, {"juego": "dardos", "rival": {"tipo": "solo", "nombre": "nadie"}, "apuesta": 0, "record": "dardos"})
    assert isinstance(t, oj.Dardos)
    md.pulsar("abajo")                                           # otra zona de la diana, con la cruceta
    assert "Tiras a" in robot.dicho()
    _jugar_con_mando(robot, md, t)
    assert "Fin de la partida" in robot.dicho()


def test_una_faena_con_el_mando_gatillos_para_espacio_y_descansar(robot):
    p = robot.nueva_partida()
    md = Md(robot, "ps")
    f = faenas.FaenaSacos(p, {"nombre": "Campo de prueba"}, {"nombre": "Cargar sacos", "tipo": "sacos", "sacos": 3}, semilla=1)
    robot.app.abrir(f)
    assert faenas.Faena.botones_mando is mando.FAENA
    f.cansancio = 50.0
    md.pulsar("lt")                                              # descansar (la R)
    assert f.cansancio < 50.0
    md.pulsar("rt")                                              # el saco al hombro (Espacio)
    assert f.estado == "hombro"
    for _ in range(100):
        if f.estado != "hombro":
            break
        md.pulsar("arriba")
    assert f.estado == "remolque"
    del robot.app.voz.registro[:]
    md.pulsar("back")
    a = robot.dicho()
    assert "Espacio" not in a and "el botón R2 te echa un saco al hombro" in a.replace("El botón R2", "el botón R2") and "El botón L2, descansar" in a
    md.pulsar("a")                                               # dejarlo en el remolque
    assert f.hechos == 1


def test_en_casa_el_mando_llega_al_movil_al_estado_y_a_la_hora():
    t = mando.INTERIOR
    assert sistemas.Interior.botones_mando is t
    assert t["lt"] == pygame.K_m and t["lb"] == pygame.K_v and t["rb"] == pygame.K_t and t["l3"] == (pygame.K_v, pygame.KMOD_SHIFT) and t["r3"] == (pygame.K_m, pygame.KMOD_SHIFT)
    # las teclas de siempre de las pantallas siguen en su sitio (la cesta de la tienda es el Tabulador)
    for k in (pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_TAB, pygame.K_F1, pygame.K_LEFT, pygame.K_RIGHT):
        assert k in t.values()


def test_cada_tecla_de_las_pantallas_tiene_su_boton():
    """Vigilante: toda tecla de las listas de ayuda de las pantallas aparte se hace con un botón de esa pantalla, o está
    en un menú que se abre con un botón (dicho aquí con su razón)."""
    from test_171_mando import _teclas_de
    en_menu = {("taller", "O"): "horas extra: menú del taller", ("taller", "A"): "avisos: menú del taller", ("taller", "J"): "unirte: menú del taller",
               ("taller", "4, ya montado"): "es la cruceta izquierda"}
    listas = [("taller", ayuda.TECLAS_TALLER, MT.BOTONES_MANDO), ("faena", ayuda.TECLAS_FAENA, mando.FAENA),
              ("ceremonia", ayuda.TECLAS_CEREMONIA, mando.PANTALLA), ("escena", ayuda.TECLAS_ESCENA, mando.PANTALLA),
              ("justicia", ayuda.TECLAS_JUSTICIA, mando.PANTALLA), ("consola", ayuda.TECLAS_CONSOLA, mando.PANTALLA)]
    listas += [("ocio " + g, lista, mando.PANTALLA) for g, lista in ayuda.TECLAS_OCIO.items()]
    sin = []
    for nombre, lista, tabla in listas:
        for etiqueta, _ in lista:
            if (nombre, etiqueta) in en_menu:
                continue
            teclas = _teclas_de(etiqueta) or ([(pygame.K_UP, 0), (pygame.K_DOWN, 0), (pygame.K_LEFT, 0), (pygame.K_RIGHT, 0)] if "lecha" in etiqueta else None)
            assert teclas is not None, (nombre, etiqueta)
            for k, mod in teclas:
                if mando.boton_de_tabla(tabla, k, mod) is None:
                    sin.append((nombre, etiqueta))
    assert not sin, f"Teclas de pantallas sin botón: {sin}"
    # la cabina del tren y el plano de la casa traen su tabla
    from juego.menus_constructor import Plano
    for k in (pygame.K_p, pygame.K_DELETE, pygame.K_l, pygame.K_HOME, pygame.K_TAB, pygame.K_PAGEUP, pygame.K_PAGEDOWN):
        assert mando.boton_de_tabla(Plano.botones_mando, k) is not None, k
    # la lista de lugares: el horario (F2) en el gatillo derecho
    assert mando.MENU_LUGARES["rt"] == pygame.K_F2


def test_lo_que_esta_en_el_menu_de_acciones_ya_no_se_dice_como_r1_g():
    mapa = {c: dict(m) for c, m in mando.POR_DEFECTO.items()}
    t = mando.textos_mando("GPS cancelado. Con Control G lo recuperas.", mapa, "ps", "pie")
    assert "R1 G" not in t and "menú de acciones" in t and "Recuperar el último destino" in t
    t = mando.textos_mando("El GPS no lo tiene marcado: con Mayúsculas O vuelves a él.", mapa, "xbox", "pie")
    assert "Mayúsculas O" not in t and "Volver al objetivo" in t
    t = mando.textos_mando("Lo quitado se recuerda: Control G lo recupera.", mapa, "ps", "coche")
    assert "Control G" not in t and "menú de acciones" in t
    # lo de siempre sigue igual
    assert mando.textos_mando("Pulsa J para hablar.", mapa, "ps", "pie") == "Pulsa el botón Crear o Share mantenido más el botón Círculo para hablar."


def test_las_pantallas_no_cambian_lo_que_no_es_una_tecla():
    T = mando.PANTALLA
    assert mando.textos_pantalla("A la izquierda, la avenida D, número 4. Calle N.", T, "ps") == "A la izquierda, la avenida D, número 4. Calle N."
    assert mando.textos_pantalla("El 4 de mayo.", T, "ps") == "El 4 de mayo."


# ====================================================================== la nomenclatura de los botones
@pytest.mark.parametrize("nom,a,lb,vista", [("auto", "Equis", "L1", "Crear o Share"), ("xbox", "A", "LB", "Vista"), ("ps", "Equis", "L1", "Crear o Share"),
                                            ("nintendo", "B", "L", "menos"), ("posicion", "de acción inferior", "superior izquierdo", "vista o compartir")])
def test_la_nomenclatura_elegida_vale_para_todo(robot, nom, a, lb, vista):
    p = _partida(robot)
    md = Md(robot, "ps")
    robot.app.cfg["mando_nombres"] = nom
    assert md.md.nombres == ("ps" if nom == "auto" else nom)
    # lo que cuenta la partida
    t = md.md.textos("Pulsa Intro para entrar.")
    assert f"botón {a}" in t
    # lo que cuenta una pantalla: el taller
    l = _ir(robot, p, "taller_chispas")
    pant = MM.turno(p, l, "medio")
    del robot.app.voz.registro[:]
    md.pulsar("back")
    assert f"{lb}: la estantería de las herramientas" in robot.dicho()
    assert vista in md.md.boton_pantalla(pygame.K_F1, "F1", MT.BOTONES_MANDO)
    # las listas de ayuda del mando, con huecos: en automático, los dos nombres; si no, el elegido
    lineas = " | ".join(md.md.lineas_ayuda())
    if nom == "auto":
        assert "A o Equis para elegir" in lineas
    else:
        assert "A o Equis" not in lineas and "{a}" not in lineas
        assert (mando.NOMBRES[nom]["a"][:1].upper() + mando.NOMBRES[nom]["a"][1:] + " para elegir") in lineas
    # al conectar, dice qué nomenclatura usa y dónde se cambia
    assert "Nombres de los botones del mando" in md.md.nomenclatura_txt()
    robot.app.cfg["mando_nombres"] = "auto"


def test_la_opcion_de_los_nombres_esta_en_el_menu_del_mando(robot):
    from juego import config
    assert config.POR_DEFECTO["mando_nombres"] == "auto" and config.OPCIONES["mando_nombres"] == ["auto", "xbox", "ps", "nintendo", "posicion"]
    robot.nueva_partida()
    app = robot.app
    # Opciones, Mando: la opción está y la flecha derecha la cambia
    entrar_en_opciones(robot, "Teclas y mando")                  # desde la 1.8.5, el teclado y el mando van juntos
    elegir(robot, "Mando: botones, nombres y vibración")
    o = elegir(robot, "Nombres de los botones del mando", pygame.K_RIGHT)
    assert app.cfg["mando_nombres"] == "xbox" and o.texto != "Nombres de los botones del mando: " and "Xbox" in o.texto
    robot.tecla(pygame.K_LEFT)
    while app.pila[-1] is not robot.p:
        robot.tecla(pygame.K_ESCAPE)
    # nintendo: los nombres cambian de sitio, pero la acción va por la posición (el de abajo sigue siendo el de aceptar)
    assert mando.NOMBRES["nintendo"]["a"] == "B" and mando.NOMBRES["nintendo"]["b"] == "A" and mando.NOMBRES["nintendo"]["y"] == "X" and mando.NOMBRES["nintendo"]["x"] == "Y"
    assert mando.MENU["a"] == pygame.K_RETURN
    assert app.cfg["mando_nombres"] == "auto"
