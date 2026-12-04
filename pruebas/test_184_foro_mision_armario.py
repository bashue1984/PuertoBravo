"""1.8.4, foro: cinco avisos.

- Al fallar una misión en pleno tiroteo, el Espacio con el que disparabas elegía la primera opción del menú, que con
  tres fallos y sin punto de control era «Saltarte esta misión»: la misión se daba por hecha sin recompensa. Ahora
  saltarla no es nunca la primera opción, pide confirmarlo y, durante un momento (opción mision_fallida_margen), el
  Espacio no elige nada en ese menú.
- En el armario de casa se guarda el dinero de 500 en 500, y ahora también se saca así.
- La ferretería no vendía los guantes de trabajo, aunque estaban en su lista.
- De agente, de servicio, si te buscaba la policía te quitaban la placa sin decir por qué ni cuándo volver, y sin
  contar como falta; y de servicio, tus compañeros te multaban por correr hacia un aviso.
- «Lo que traman las bandas», con una pista, cerraba el juego (menus_crimen.py: el menú se usaba antes de existir).
"""
import pygame

from juego import accesibilidad, agente as AG, config
from juego.menus import Menu

from pruebas.test_171_tanda5 import _agente
from pruebas.test_183_policia import datos_de_serie  # noqa: F401
from pruebas.test_183_crimen_memoria import _barrio_mio, _cerrar, _partida


# ====================================================================== 1. la misión fallida
def _fallar_tres(robot, p):
    m = next(x for x in p.datos["misiones"] if x["id"] == "m01")
    p.cfg["sucesos"] = False
    p.fallos[m["id"]] = 2
    p.iniciar_mision(m)
    robot.saltar_dialogos()
    p.fallar_mision("Prueba.")
    return m, robot.app.pila[-1]


def test_la_opcion_del_margen():
    assert config.POR_DEFECTO["mision_fallida_margen"] == "normal"
    assert config.OPCIONES["mision_fallida_margen"] == ["no", "corto", "normal", "largo"]
    cfg = dict(config.POR_DEFECTO)
    assert accesibilidad.margen_fallo(dict(cfg, mision_fallida_margen="no")) == 0
    seg = [accesibilidad.margen_fallo(dict(cfg, mision_fallida_margen=v)) for v in ("corto", "normal", "largo")]
    assert 0 < seg[0] < seg[1] < seg[2]
    assert set(accesibilidad.margenes_txt()) == {"n", "c", "l"}


def test_el_espacio_de_disparar_no_salta_la_mision(robot):
    p = robot.nueva_partida()
    m, menu = _fallar_tres(robot, p)
    textos = [o.texto for o in menu.opciones]
    assert menu.titulo.startswith("Misión fallida")
    assert not textos[0].startswith("Saltarte") and textos[-1].startswith("Dejarlo") and textos[-2] == "Saltarte esta misión"
    menu.i = textos.index("Saltarte esta misión")                 # aunque estuviera encima de saltarla...
    robot.tecla(pygame.K_SPACE)                                   # ...el Espacio que venía de disparar no elige nada
    assert robot.app.pila[-1] is menu and m["id"] not in p.completadas
    robot.frames(int(accesibilidad.margen_fallo(p.cfg) * 30) + 3)
    robot.tecla(pygame.K_SPACE)                                   # pasado el momento, sí; y pide confirmarlo
    conf = robot.app.pila[-1]
    assert conf is not menu and conf.titulo.startswith("¿Seguro que te saltas") and conf.opciones[0].texto.startswith("No")
    robot.tecla(pygame.K_SPACE)                                   # el Espacio en la confirmación tampoco elige al momento
    assert robot.app.pila[-1] is conf
    robot.tecla(pygame.K_RETURN)                                  # Intro sí: «No», que es la primera
    assert robot.app.pila[-1] is menu and m["id"] not in p.completadas and m["id"] not in p.saltadas
    robot.tecla(pygame.K_RETURN)
    robot.tecla(pygame.K_DOWN)
    robot.tecla(pygame.K_RETURN)                                  # «Sí, saltarme la misión»
    assert m["id"] in p.completadas and m["id"] in p.saltadas and p.mision is None


def test_sin_margen_el_espacio_elige_al_momento(robot):
    p = robot.nueva_partida()
    p.cfg["mision_fallida_margen"] = "no"
    m, menu = _fallar_tres(robot, p)
    assert menu.margen_espacio == 0
    menu.i = len(menu.opciones) - 1                               # «Dejarlo por ahora»
    robot.tecla(pygame.K_SPACE)
    assert robot.app.pila[-1] is p and p.mision is None and m["id"] not in p.completadas


def test_intro_no_espera_y_otros_menus_tampoco(robot):
    p = robot.nueva_partida()
    m, menu = _fallar_tres(robot, p)
    menu.i = len(menu.opciones) - 1
    robot.tecla(pygame.K_RETURN)                                  # Intro no viene de disparar: elige al momento
    assert robot.app.pila[-1] is p
    otro = Menu(robot.app, "Prueba", [])
    assert otro.margen_espacio == 0


# ====================================================================== 2. el dinero del armario, de 500 en 500
def test_sacar_500_euros_del_armario(robot):
    from juego import mochila as MO
    p = robot.nueva_partida()
    j = p.j
    casa = p.lug(j.propiedades[0])
    j.dinero = 1200
    MO.menu_armario(p, casa)
    m = robot.app.pila[-1]
    next(o for o in m.opciones if o.texto.startswith("Guardar todo el dinero")).accion()
    assert j.dinero == 0 and p.almacen(casa.id)["dinero"] == 1200
    sacar = next(o for o in m.opciones if o.texto.startswith("Sacar 500 euros"))
    assert "1200" in sacar.texto
    sacar.accion()
    assert j.dinero == 500 and p.almacen(casa.id)["dinero"] == 700
    next(o for o in m.opciones if o.texto.startswith("Sacar 500 euros")).accion()
    next(o for o in m.opciones if o.texto.startswith("Sacar 500 euros")).accion()      # quedan 200: saca lo que hay
    assert j.dinero == 1200 and p.almacen(casa.id)["dinero"] == 0
    assert not any(o.texto.startswith("Sacar 500 euros") for o in m.opciones)
    assert "Sacas 200 euros" in robot.dicho()


# ====================================================================== 3. los guantes de la ferretería
def test_la_ferreteria_vende_los_guantes(robot):
    from juego import menus_juego
    p = robot.nueva_partida()
    l = p.lugares["ferreteria"]
    assert "guantes" in l.get("vende")
    menus_juego._tienda(p, l)
    m = robot.app.pila[-1]
    op = next(o for o in m.opciones if o.texto.startswith("Guantes de trabajo"))
    p.j.dinero = 100
    op.accion()
    assert p.j.objetos.get("guantes") == 1 and p.j.dinero == 100 - 15
    _cerrar(robot)
    menus_juego._tienda(p, p.lugares["tienda_paco"])               # donde no los venden, no salen
    assert not any(o.texto.startswith("Guantes de trabajo") for o in robot.app.pila[-1].opciones)


# ====================================================================== 4. de agente, buscad[o|a] estando de servicio
def _turno(robot, rigor="normal"):
    p = _agente(robot)
    p.cfg["policia_rigor"] = rigor
    assert p.ingresar_policia() and p.empezar_turno(p.lugares["comisaria"])
    return p, p.j


def test_buscado_de_servicio_no_quita_la_placa_sin_mas(robot, datos_de_serie):
    p, j = _turno(robot)
    p._motivo_busqueda = "robo de vehículo"
    j.estrellas = 1
    p.actualizar_agente(0.1)
    dicho = robot.dicho()
    assert not p.de_servicio() and j.policia.get("alta") and j.policia["apercibimientos"] == 1
    assert "robo de vehículo" in dicho and "cuando dejen de buscarte" in dicho
    # en la comisaría, mientras te buscan, el turno dice por qué no
    from juego.menus import Opcion
    ops = AG.opciones_comisaria(p, p.lugares["comisaria"], Menu, Opcion)
    assert any(o.texto.startswith("Empezar el turno. Con la policía buscándote") for o in ops)
    j.estrellas = 0
    ops = AG.opciones_comisaria(p, p.lugares["comisaria"], Menu, Opcion)
    assert any(o.texto == "Empezar el turno" for o in ops)


def test_con_rigor_estricto_la_placa_y_cuando_volver(robot, datos_de_serie):
    p, j = _turno(robot, "estricto")
    j.estrellas = 1
    p.actualizar_agente(0.1)
    assert not j.policia.get("alta") and j.policia["motivo"] == "te busca la policía"
    vuelta = int(j.policia["expulsado"]) + 1
    assert f"a partir del día {vuelta}" in robot.dicho()
    from juego.menus import Opcion
    j.estrellas = 0
    ops = AG.opciones_comisaria(p, p.lugares["comisaria"], Menu, Opcion)
    assert f"a partir del día {vuelta}" in ops[0].texto and "Motivo: te busca la policía" in ops[0].texto


def test_de_servicio_los_companeros_no_te_multan(robot, datos_de_serie):
    p, j = _turno(robot)
    p.cfg["normas_trafico"] = True
    pat = p.trabajo["patrulla"]
    p._subir(pat, False, callar=True)
    p.sirena_propia = None
    assert p._exento(pat)
    p.terminar_turno()
    p.sirena_propia = None
    assert not p.de_servicio() and not p._exento(pat)              # fuera de servicio, las normas valen como para todos


# ====================================================================== 5. lo que traman las bandas
def test_lo_que_traman_con_una_pista_no_cierra_el_juego(robot):
    from juego import menus_crimen as MC
    from juego import gente as G
    p = _partida(robot, conspiraciones="muchas")
    b = _barrio_mio(p)
    bandas = list(G.nombres_bandas()) + ["Una banda de un mod que ya no está"]
    for banda in bandas:
        for pistas in (1, 2, 3):
            for k in range(4):
                _cerrar(robot)
                p.mision = None
                p.cm()["conspira"] = {"banda": banda, "obj": {"tipo": "barrio", "id": b["id"], "nombre": b["nombre"], "mapa": p.mundo.id},
                                      "inicio": p.dia, "pistas": pistas, "trampa": False, "dia": p.dia + 2}
                p.j.dinero = 5000
                MC.menu(p)
                m = robot.app.pila[-1]
                m.i = next(i for i, o in enumerate(m.opciones) if o.texto.startswith("Lo que traman"))
                robot.tecla(pygame.K_RETURN)
                mc = robot.app.pila[-1]
                assert mc.titulo == "Lo que traman las bandas" and len(mc.opciones) == 5
                mc.i = k
                robot.tecla(pygame.K_RETURN)
                robot.saltar_dialogos()
                robot.frames(5)
    # la trampa se pone desde el menú y el menú se vuelve a leer
    _cerrar(robot)
    p.mision = None
    p.cm()["conspira"] = {"banda": bandas[0], "obj": {"tipo": "barrio", "id": b["id"], "nombre": b["nombre"], "mapa": p.mundo.id},
                          "inicio": p.dia, "pistas": 1, "trampa": False, "dia": p.dia + 2}
    MC.menu_conspiracion(p)
    mc = robot.app.pila[-1]
    mc.i = next(i for i, o in enumerate(mc.opciones) if o.texto.startswith("Poner una trampa"))
    robot.tecla(pygame.K_RETURN)
    assert p.cs()["trampa"] and not any(o.texto.startswith("Poner una trampa") for o in mc.opciones)
