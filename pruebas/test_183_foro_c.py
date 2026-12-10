"""Lo que contaron los jugadores tras la 1.8.2 (versión 1.8.3, tercera tanda): la pareja que «se cansa de esperarte» con
vosotros ya en su coche, el piloto que se paraba en cada entrega con un vehículo propio, el laboratorio que ardía sin ti
y la búsqueda que te caía igual, el fuego que se apagaba solo al llegar el bombero, la camilla de la ambulancia, hablar y
dar órdenes a quien va contigo en el vehículo, la boda por la iglesia de quien ya está casado por lo civil, tus aliados
que disparaban a la policía, la homilía que no casaba con el evangelio y dos bandas tuyas con varios protagonistas."""
import math

import pygame

from juego import encuentros, recogida
from ayudas.menus import cambiar_opciones


def _partida(robot, dinero=5000):
    p = robot.nueva_partida()
    for k, v in dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada").items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.j.dinero = dinero
    p.personas[:] = []
    for v in list(p.vehiculos):
        p.quitar_vehiculo(v)
    return p


def _dicho(robot, n):
    return " | ".join(robot.app.voz.registro[n:])


def _de_genero(p, g):
    return next(x for x in p.dato_adulto("personas") if x.get("genero") == g)


def _veh(p, modelo, d=2.0):
    x, y = p.pos()
    v = p.crear_vehiculo(modelo, x + d, y, 0, None, None, None)
    v.cerrado = False
    return v


# ============================================================================ 1. la pareja que pasa a buscarte
def _en_su_coche(robot, p):
    p.cfg["adultos"] = True
    pers = _de_genero(p, "m")
    p.relacion(pers["id"])["afinidad"] = 70
    p.j.pareja = pers["id"]
    sitio = max((l for l in p.mundo.lugares.values() if l.tipo in ("bar", "comida") and l.mapa == p.mundo.id),
                key=lambda l: math.hypot(l.x - p.j.x, l.y - p.j.y))
    encuentros.quedar(p, pers["id"], pers["nombre"], sitio, encuentros.ahora(p) + 10)
    q = encuentros.quedadas(p)[0]
    q["recoger"] = True
    p._t_quedadas = 0
    robot.frames(2)
    c = recogida.es_suyo(p)
    c["t"] = 0
    robot.frames(2)
    c["t_limite"] = p.t
    robot.frames(2)
    v = c["veh"]
    v.cerrado = False
    p._subir(v, False, callar=True)
    assert c["estado"] == "contigo"
    return pers, sitio, q, c, v


def test_con_vosotros_en_su_coche_nunca_se_cansa_de_esperarte(robot):
    p = _partida(robot)
    pers, sitio, q, c, v = _en_su_coche(robot, p)
    n = len(robot.app.voz.registro)
    antes = q["min"]
    q["min"] = encuentros.ahora(p) - encuentros.AJ.entero("espera_minutos") - 5      # la hora de la cita se ha pasado de largo: un atasco
    p._t_quedadas = 0
    robot.frames(2)
    dicho = _dicho(robot, n)
    assert "cansado de esperarte" not in dicho and "Te quedas a pie" not in dicho, dicho
    assert recogida.es_suyo(p) is c and p.j.veh is v                     # seguís juntos en su coche
    assert q in encuentros.quedadas(p) and q["min"] > encuentros.ahora(p) and q["min"] != antes      # la cita se ajusta
    assert "más tarde" in dicho


# ============================================================================ 2. el piloto en los trabajos encadenados
def _llegar(robot, p, v):
    """Pone el vehículo parado en el destino del GPS y deja pasar unos fotogramas."""
    dx, dy = p.gps["dest"]
    v.x, v.y, v.vel = dx, dy, 0.0
    p.j.x, p.j.y = dx, dy
    robot.frames(3)


def test_reparto_de_pizzas_con_vehiculo_propio_el_piloto_sigue_solo(robot):
    p = _partida(robot)
    v = _veh(p, "sedan")
    p.hacer_mio(v, callar=True)
    p._subir(v, False, callar=True)
    p.cfg["conduccion"] = "asistida"
    p.cfg["piloto_gps"] = True
    p.cfg["piloto_trabajos"] = True
    p.empezar_pizzas()
    primero = p.trabajo["lugar"]
    _llegar(robot, p, v)
    assert p.trabajo and p.trabajo["lugar"] is not primero                # entregada: ya va a por la siguiente
    assert not getattr(p, "piloto_en_pausa", False), robot.dicho()[-300:]
    p.cfg["piloto_trabajos"] = False                                     # con la opción apagada, se para y pregunta
    _llegar(robot, p, v)
    assert p.piloto_en_pausa


def test_mensajeria_en_moto_traida_y_en_la_de_la_empresa(robot):
    p = _partida(robot)
    p.cfg["conduccion"] = "asistida"
    p.cfg["piloto_gps"] = True
    for propio in (True, False):
        v = _veh(p, "scooter")
        if propio:
            p.hacer_mio(v, callar=True)
        p._subir(v, False, callar=True)
        p.piloto_en_pausa = False
        p.alternar_trabajo()
        assert p.trabajo["tipo"] == "paqueteria"
        primero = p.trabajo["lugar"]
        _llegar(robot, p, v)
        assert p.trabajo["lugar"] is not primero and not p.piloto_en_pausa
        p.terminar_trabajo(None)
        p.salir_vehiculo(forzado=True)


# ============================================================================ 3. el laboratorio que arde sin ti
def _cocinero(p):
    from juego import capo
    casa = p.j.propiedades[0] if p.j.propiedades else next(l.id for l in p.mundo.lugares.values() if l.tipo == "casa")
    if casa not in p.j.propiedades:
        p.j.propiedades.append(casa)
    p.j.laboratorios = [casa]
    p.j.material = 5
    capo.AJ.n["cocinero_incendio"] = 100
    f = {"n": "Rafa", "lealtad": 80, "tarea": "cocinar:" + casa}
    return casa, f


def test_el_laboratorio_arde_sin_ti_y_no_te_han_visto(robot, monkeypatch):
    from juego import capo, foro_183c
    p = _partida(robot)
    p.cfg["busqueda_laboratorio"] = "relacionan"
    # Esta prueba cubre el incendio remoto que la investigación no te atribuye.
    monkeypatch.setitem(foro_183c.AJ.n, "lab_relaciona_pct", 0)
    monkeypatch.setitem(foro_183c.AJ.n, "lab_desleal_pct", 0)
    casa, f = _cocinero(p)
    l = p.lug(casa)
    p.j.x, p.j.y = p.mundo.punto_libre(l.x + 600, l.y)           # estás lejos, en otra parte
    try:
        assert l.mapa != p.mundo.id or math.hypot(l.x - p.pos()[0], l.y - p.pos()[1]) >= foro_183c.AJ("lab_cerca_metros")
        n = len(robot.app.voz.registro)
        texto = p._cocinar_cocinero(f, casa)
        robot.frames(2)
        dicho = _dicho(robot, n) + " | " + texto
        # Rechaza el aviso de delito visto, no una frase de las voces interiores.
        assert "Te han visto. Delito:" not in dicho, dicho
        assert casa not in p.j.laboratorios and "investiga" in dicho
        assert p.j.puntos_busqueda == 0, dicho
    finally:
        capo.AJ.n["cocinero_incendio"] = capo.AJ._n["cocinero_incendio"]


def test_el_laboratorio_remoto_puede_relacionarte_sin_testigos(robot, monkeypatch):
    from juego import capo, foro_183c
    p = _partida(robot)
    p.cfg["busqueda_laboratorio"] = "relacionan"
    # La opción del autor también permite que una investigación remota te relacione.
    monkeypatch.setitem(foro_183c.AJ.n, "lab_relaciona_pct", 100)
    monkeypatch.setitem(foro_183c.AJ.n, "lab_desleal_pct", 0)
    casa, f = _cocinero(p)
    l = p.lug(casa)
    p.j.x, p.j.y = p.mundo.punto_libre(l.x + 600, l.y)
    try:
        assert l.mapa != p.mundo.id or math.hypot(l.x - p.pos()[0], l.y - p.pos()[1]) >= foro_183c.AJ("lab_cerca_metros")
        n = len(robot.app.voz.registro)
        texto = p._cocinar_cocinero(f, casa)
        assert p.j.puntos_busqueda > 0
        assert "te relacionan con el laboratorio" in p._ultimo_delito[0]
        robot.frames(2)
        dicho = _dicho(robot, n) + " | " + texto
        # Rechaza el aviso de delito visto, no una frase de las voces interiores.
        assert "Te han visto. Delito:" not in dicho, dicho
        assert casa not in p.j.laboratorios
        assert "te relaciona" in texto, texto
    finally:
        capo.AJ.n["cocinero_incendio"] = capo.AJ._n["cocinero_incendio"]


# ============================================================================ 4. el bombero apaga su fuego
def test_el_fuego_del_trabajo_de_bombero_no_se_apaga_solo(robot):
    p = _partida(robot)
    p.cfg["piloto_gps"] = False
    v = _veh(p, "bomberos")
    p._subir(v, False, callar=True)
    p.alternar_trabajo()
    assert p.trabajo["tipo"] == "bomberos"
    l = p.trabajo["lugar"]
    v.x, v.y, v.vel = l.x, l.y, 0.0
    p.j.x, p.j.y = l.x, l.y
    robot.frames(30 * 8)                                                 # ocho segundos junto al fuego, sin la manguera
    assert p.trabajo["lugar"] is l and p.trabajo["hechas"] == 0, robot.dicho()[-300:]
    robot.tecla(pygame.K_x)                                              # la manguera
    robot.frames(30 * 10)
    assert p.trabajo["hechas"] == 1 and p.trabajo["lugar"] is not l, (p.trabajo.get("apagando"), p._dist(l), p.pos(), (l.x, l.y), (v.x, v.y), p.j.veh is v, l.mapa, p.mundo.id)
    assert "Llegas al incendio" in robot.dicho() and "Incendio apagado" in robot.dicho()


def test_bombero_con_la_opcion_apagada_como_antes(robot):
    p = _partida(robot)
    p.cfg["piloto_gps"] = False
    p.cfg["bomberos_manguera"] = False
    try:
        v = _veh(p, "bomberos")
        p._subir(v, False, callar=True)
        p.alternar_trabajo()
        l = p.trabajo["lugar"]
        p.trabajo["lugar"] = l
        for _ in range(int(30 * 6)):
            v.x, v.y, v.vel = l.x, l.y, 0.0                             # quieto junto al fuego, sin manguera
            p.actualizar_trabajo(1 / 30)
        assert p.trabajo["hechas"] == 1
    finally:
        p.cfg["bomberos_manguera"] = True


def test_en_el_camion_el_fuego_de_la_calle_es_tuyo(robot):
    p = _partida(robot)
    p.cfg["bomberos_acuden"] = True
    v = _veh(p, "bomberos")
    p._subir(v, False, callar=True)
    x, y = p.pos()
    f = p.vc_incendio(x + 40, y, "los restos de un sedán", 2.0)              # se apagaría solo en dos segundos
    assert f["tuyo"] and p.vc_bomberos is None and "Aviso para ti" in robot.dicho()
    robot.frames(30 * 4)
    assert f in p.vc_fuegos                                             # sigue ardiendo: lo apagas tú
    p.salir_vehiculo(forzado=True)                                      # te bajas: ahora sí vienen los de la calle
    robot.frames(3)
    assert not f.get("tuyo") and p.vc_bomberos is not None


# ============================================================================ 5. la camilla de la ambulancia
def _en_ambulancia(robot, p):
    p.cfg["piloto_gps"] = False
    v = _veh(p, "ambulancia")
    p._subir(v, False, callar=True)
    p.alternar_trabajo()
    assert p.trabajo["tipo"] == "ambulancia"
    return v


def _parar_en(p, v, l):
    v.x, v.y, v.vel = l.x, l.y, 0.0
    p.j.x, p.j.y = l.x, l.y


def test_la_camilla_con_la_x_sube_y_baja_al_herido(robot):
    p = _partida(robot)
    v = _en_ambulancia(robot, p)
    t = p.trabajo
    l = t["lugar"]
    _parar_en(p, v, l)
    p.actualizar_trabajo(0.1)
    assert t["fase"] == "recoger" and "despliega la camilla con la X" in robot.dicho()
    p.actualizar_trabajo(2.0)
    assert t["fase"] == "recoger"                                        # sin la camilla no sube nadie
    n = len(robot.app.voz.registro)
    p.vc_tecla_x()
    assert t["camilla"] == "fuera" and "Despliegas la camilla" in _dicho(robot, n) or "Sacas la camilla" in _dicho(robot, n)
    p.vc_tecla_x()
    assert "aún están con el herido" in robot.dicho()
    _parar_en(p, v, l)
    p.actualizar_trabajo(4.0)
    assert t["camilla"] == "lista" and "recógela con la X" in robot.dicho()
    p.vc_tecla_x()
    assert t["fase"] == "llevar" and t["camilla"] is None and "Herido a bordo" in robot.dicho()
    h = t["lugar"]
    _parar_en(p, v, h)
    p.actualizar_trabajo(0.1)
    assert "urgencias: despliega la camilla" in robot.dicho()
    p.vc_tecla_x()
    _parar_en(p, v, h)
    p.actualizar_trabajo(4.0)
    p.vc_tecla_x()
    assert t["hechas"] == 1 and "Herido entregado en urgencias" in robot.dicho()


def test_la_camilla_pide_parar_y_fuera_del_trabajo_solo_se_saca(robot):
    p = _partida(robot)
    v = _en_ambulancia(robot, p)
    v.vel = 10.0
    p.vc_tecla_x()
    assert "Para la ambulancia" in robot.dicho()
    v.vel = 0.0
    p.vc_tecla_x()                                                       # lejos del herido
    assert "Aquí no hay ningún herido" in robot.dicho()
    p.terminar_trabajo(None)
    p.vc_tecla_x()
    assert "Despliegas la camilla" in robot.dicho()
    p.vc_tecla_x()
    assert "Recoges la camilla" in robot.dicho()


def test_camilla_con_la_opcion_apagada_como_antes(robot):
    p = _partida(robot)
    p.cfg["ambulancia_camilla"] = False
    try:
        v = _en_ambulancia(robot, p)
        _parar_en(p, v, p.trabajo["lugar"])
        p.actualizar_trabajo(0.1)
        assert p.trabajo["fase"] == "llevar"
    finally:
        p.cfg["ambulancia_camilla"] = True


# ============================================================================ 1b. la pareja en su coche: el tiroteo
def test_con_un_tiroteo_se_asusta_acelera_y_te_pide_salir(robot):
    from juego import foro_183c
    from juego.entidades import Persona
    p = _partida(robot)
    pers, sitio, q, c, v = _en_su_coche(robot, p)
    e = Persona("banda", v.x + 15, v.y, "Calavera")
    e.hostil, e.activo, e.ha_resistido = True, True, True
    p.personas.append(e)
    foro_183c.en_camino(p)
    assert foro_183c.huye(p) and ("Están disparando" in robot.dicho() or "Agárrate" in robot.dicho())
    assert p.piloto_ritmo()[0]                                          # con prisa, pero
    assert not p.piloto_ritmo()[1] or p.estilo_piloto() != "normal"     # para en los semáforos


def test_el_atasco_lo_comenta(robot):
    from juego import foro_183c
    p = _partida(robot)
    pers, sitio, q, c, v = _en_su_coche(robot, p)
    v.vel = 0.0
    for _ in range(int(foro_183c.AJ("atasco_segundos")) + 2):
        foro_183c.en_camino(p)
    assert "atasco" in robot.dicho() or "No se mueve nada" in robot.dicho()


# ============================================================================ 6. hablar y dar órdenes en el vehículo
def _con_los_tuyos(p, n=2):
    lista = [p.crear_aliado() for _ in range(n)]
    v = _veh(p, "sedan")
    p._subir(v, False, callar=True)
    return v, lista


def _orden(robot, empieza):
    from juego.menus import Menu
    robot.tecla(pygame.K_j, pygame.KMOD_SHIFT)
    m = robot.app.pila[-1]
    assert isinstance(m, Menu) and m.titulo == "Quién va contigo", m
    m.i = next(k for k, o in enumerate(m.opciones) if o.texto.startswith(empieza))
    robot.tecla(pygame.K_RETURN)


def test_mayusculas_j_da_ordenes_que_valen_en_el_combate(robot):
    from juego.entidades import Persona
    p = _partida(robot)
    v, lista = _con_los_tuyos(p)
    e = Persona("banda", v.x + 20, v.y, "Calavera")
    e.hostil, e.activo, e.salud = True, True, 1000.0
    p.personas.append(e)
    _orden(robot, "No disparéis")
    assert p.orden_aliados == "alto" and "Armas abajo" in robot.dicho()
    salud = e.salud
    for a in lista:
        a.t_disparo = 0
    robot.frames(60)
    assert e.salud == salud                                             # nadie dispara
    _orden(robot, "Disparad a los enemigos por la ventanilla")
    assert p.orden_aliados == "atacar"
    e.x = v.x + 35                                                       # más lejos de lo de serie (28 metros)
    for a in lista:
        a.t_disparo = 0
    robot.frames(30 * 6)
    assert e.salud < salud
    _orden(robot, "Agachaos")
    assert p.orden_aliados == "agachados"
    _orden(robot, "Bajaos y esperad aquí")
    assert all(a.espera is not None for a in lista) and not p._pas_viajan()
    _orden(robot, "Subid")
    assert all(a.espera is None for a in lista) and "Vuelven a subir" in robot.dicho() or "Ya estamos" in robot.dicho()


def test_mayusculas_j_con_tu_pareja_en_su_coche_es_la_conversacion_de_siempre(robot):
    p = _partida(robot)
    pers, sitio, q, c, v = _en_su_coche(robot, p)
    _orden(robot, "Hablar con " + pers["nombre"])
    m = robot.app.pila[-1]
    textos = [o.texto for o in m.opciones]
    assert m.titulo == pers["nombre"] and "Charlar un rato" in textos and "Hablarle con tus palabras" in textos


def test_sin_nadie_dentro_lo_dice(robot):
    p = _partida(robot)
    v = _veh(p, "sedan")
    p._subir(v, False, callar=True)
    robot.tecla(pygame.K_j, pygame.KMOD_SHIFT)
    assert [o.texto for o in robot.app.pila[-1].opciones][0] == "No va nadie contigo en el vehículo"


# ============================================================================ 7b. tus aliados y la policía
def _agente(p, x, y, dispara):
    from juego.entidades import Persona
    a = Persona("policia", x, y, "Agente")
    a.hostil, a.activo, a.ha_resistido, a.salud = True, True, dispara, 1000.0
    p.personas.append(a)
    return a


def test_tus_aliados_no_disparan_a_la_policia_por_su_cuenta(robot):
    from juego import foro_183c
    p = _partida(robot)
    v, lista = _con_los_tuyos(p, 1)
    a = lista[0]
    p.j.estrellas = 2
    ag = _agente(p, v.x + 10, v.y, dispara=False)
    assert not foro_183c.vale_como_blanco(p, a, ag, 28)                  # de serie, solo si la policía os dispara
    ag.ha_resistido = True
    assert foro_183c.vale_como_blanco(p, a, ag, 28)
    p.cfg["aliados_policia"] = "nunca"
    try:
        assert not foro_183c.vale_como_blanco(p, a, ag, 28)
        foro_183c.orden_policia(p, True)                                # se lo ordenas tú
        assert foro_183c.vale_como_blanco(p, a, ag, 28)
        foro_183c.orden_policia(p, False)
        p.cfg["aliados_policia"] = "siempre"
        ag.ha_resistido = False
        assert foro_183c.vale_como_blanco(p, a, ag, 28)                  # como antes de la 1.8.3
    finally:
        p.cfg["aliados_policia"] = "defensa"


def test_si_disparan_a_la_policia_se_dice_y_la_busqueda_se_reparte(robot):
    from juego import foro_183c
    p = _partida(robot)
    v, lista = _con_los_tuyos(p, 1)
    p.j.estrellas, p.j.puntos_busqueda = 2, 0.0
    ag = _agente(p, v.x + 10, v.y, dispara=True)
    factor = foro_183c.aliado_a_policia(p, lista[0], ag)
    assert factor == foro_183c.AJ("policia_defensa_pct") / 100.0 and "abre fuego contra la policía" in robot.dicho() or "dispara a los agentes" in robot.dicho()
    assert "una parte de la búsqueda" in robot.dicho()
    p.orden_policia = True
    p._t_aviso_aliado_policia = -999
    assert foro_183c.aliado_a_policia(p, lista[0], ag) == 1.0 and "te lo carga entero" in robot.dicho()


# ============================================================================ 7a. la boda por la iglesia de quien ya está casado
def test_casados_por_lo_civil_se_casan_tambien_por_la_iglesia(robot):
    from juego import iglesias as I, menus_iglesia as MI, menus_juego
    from juego.menus import Menu
    p = _partida(robot)
    p.cfg["pareja_familiar"] = True
    pers = p.persona_social("lucia")
    p.j.pareja = pers["id"]
    r = p.relacion(pers["id"])
    r.update({"estado": "pareja", "afinidad": 80, "compromiso": "casados", "boda_dia": p.dia - 5, "citas": 10})
    ig = next(x for x in I.IGLESIAS if x["id"] == "san_telmo")
    l = p.lugares[ig["lugar"]]
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    p.reloj = 11 * 60.0
    p.j.dinero = 3000
    assert MI.opcion_boda_pareja(p, pers)[0].texto.startswith("Casaros también por la iglesia")
    menus_juego.lugar(p, l)
    m = robot.app.pila[-1]
    m.i = next(k for k, o in enumerate(m.opciones) if o.texto.startswith("Hablar con el padre Anselmo de vuestra boda por la iglesia"))
    robot.tecla(pygame.K_RETURN)
    robot.tecla(pygame.K_RETURN)
    b = p.igl_boda()
    assert b and b["dia"] == p.dia + 1
    robot.tecla(pygame.K_ESCAPE)
    p.dia, p.reloj = b["dia"], 11 * 60 + 50.0
    menus_juego.lugar(p, l)
    m = robot.app.pila[-1]
    m.i = next(k for k, o in enumerate(m.opciones) if o.texto.startswith("Celebrar vuestra boda"))
    robot.tecla(pygame.K_RETURN)
    c = robot.app.pila[-1]
    assert isinstance(c, MI.Ceremonia) and c.titulo.startswith("Vuestra boda por la iglesia")
    for _ in range(200):
        cima = robot.app.pila[-1]
        if isinstance(cima, MI.Ceremonia):
            robot.tecla(pygame.K_RETURN)
            robot.frames(1)
        elif isinstance(cima, Menu) and len(robot.app.pila) > 1 and isinstance(robot.app.pila[-2], MI.Ceremonia):
            cima.i = 0
            robot.tecla(pygame.K_RETURN)
        else:
            break
    dicho = robot.dicho()
    assert "ya casados por lo civil" in dicho and "ante el juez" in dicho and "Os habéis casado por la iglesia" in dicho
    assert r["compromiso"] == "casados" and r["boda_iglesia"] == p.dia and p.j.stats["bodas_iglesia"] == 1
    assert MI._motivo(p, pers) == "Ya os casasteis por la iglesia." and not MI._ops_boda(p, ig, l, lambda: None)
    r.pop("boda_iglesia")
    p.cfg["boda_iglesia_casados"] = False                               # con la opción apagada, como antes
    try:
        assert MI._motivo(p, pers) == "Ya estáis casados." and not MI._ops_boda(p, ig, l, lambda: None)
    finally:
        p.cfg["boda_iglesia_casados"] = True


# ============================================================================ 7c. la homilía casa con el evangelio
def test_la_homilia_casa_con_el_evangelio(robot):
    from juego import iglesias as I, menus_iglesia as MI
    p = _partida(robot)
    assert all(s.get("evangelio") for s in I.SERMONES)
    ig = next(x for x in I.IGLESIAS if x["id"] == "san_telmo")
    l = p.lugares[ig["lugar"]]
    for _ in range(6):
        c = MI.misa(p, ig, l, 19 * 60)
        k = next(i for i, x in enumerate(c.pasos) if x[1] == "el evangelio")
        n = len(robot.app.voz.registro)
        c.pasos[k][2]()
        leido = _dicho(robot, n)
        c.pasos[k + 2][2]()                                             # la primera parte de la homilía
        primera = _dicho(robot, n)
        s = next(s for s in I.SERMONES if s["partes"][0][:30] in primera)
        assert s["evangelio"].split("{cura}")[1][:30] in leido
        robot.app.cerrar(c)


# ============================================================================ 8. dos bandas tuyas
def _dos_vidas(p):
    o, _ = p.vp_crear("alex", "m")
    b = next(x for x in p.mundo.barrios if x["id"] not in p.j.territorios)
    o["jugador"]["territorios"] = [b["id"]]
    o["jugador"]["banda_nombre"] = "Los de Alex"
    return o, b


def test_el_barrio_de_tu_otra_vida_se_dice_suyo_y_se_respeta(robot):
    p = _partida(robot)
    o, b = _dos_vidas(p)
    assert p.banda_de_barrio(b) == "Los de Alex" and "tu otra vida" in p.barrio_dueno_txt(b)
    p.empezar_conquista(b)
    assert p.mision is None and "Mientras se respeten tus vidas" in robot.dicho()


def test_con_rivales_se_pelea_y_la_otra_vida_se_entera(robot):
    p = _partida(robot)
    o, b = _dos_vidas(p)
    p.cfg["barrios_otras_vidas"] = "rivales"
    try:
        assert p.miembro_de_barrio(b) is None or p.miembro_de_barrio(b)[0]["nombre"] == "Los de Alex"
        p.empezar_conquista(b)
        assert p.mision is not None and p.mision["def"].get("banda") == "Los de Alex"
        p.mision = None
        from juego import foro_183c
        foro_183c.al_conquistar(p, b["id"], b["nombre"])
        p.j.territorios.append(b["id"])
        assert b["id"] not in o["jugador"]["territorios"] and "lo has ganado para tu banda" in robot.dicho()
        ok, texto = p.vp_cambiar_a(o)
        assert ok and "te quitó " + b["nombre"] in texto
    finally:
        robot.app.partida.cfg["barrios_otras_vidas"] = "respetar"


# ============================================================================ las opciones, partidas antiguas, servidor y editor
def test_opciones_con_su_ayuda_y_en_su_seccion(robot):
    from juego import config
    for k in ("bomberos_manguera", "ambulancia_camilla", "aliados_policia", "busqueda_laboratorio", "barrios_otras_vidas", "boda_iglesia_casados"):
        assert k in config.POR_DEFECTO
    assert config.POR_DEFECTO["aliados_policia"] == "defensa" and config.POR_DEFECTO["busqueda_laboratorio"] == "relacionan"
    assert config.POR_DEFECTO["barrios_otras_vidas"] == "respetar"
    for r in cambiar_opciones(robot, ("bomberos_manguera", "ambulancia_camilla", "aliados_policia", "busqueda_laboratorio", "barrios_otras_vidas",
                                      "boda_iglesia_casados"), con={"adultos": True}).values():
        assert r.ayuda, r


def test_laboratorio_con_las_opciones(robot):
    from juego import capo
    p = _partida(robot)
    try:
        for modo, busca in (("nunca", False), ("siempre", True)):
            p.cfg["busqueda_laboratorio"] = modo
            casa, f = _cocinero(p)
            l = p.lug(casa)
            p.j.x, p.j.y = p.mundo.punto_libre(l.x + 600, l.y)
            p.j.puntos_busqueda = 0.0
            texto = p._cocinar_cocinero(f, casa)
            assert (p.j.puntos_busqueda > 0) == busca and ("te busca" in texto) == busca, (modo, texto)
    finally:
        p.cfg["busqueda_laboratorio"] = "relacionan"
        capo.AJ.n["cocinero_incendio"] = capo.AJ._n["cocinero_incendio"]


def test_en_un_servidor(robot):
    from juego import foro_183c
    p = _partida(robot)
    v = _veh(p, "bomberos")
    p._subir(v, False, callar=True)
    p.en_servidor = True
    try:
        assert not p.vc_bombero_tu()
        foro_183c.menu_viaje(p)
        assert "En un servidor en línea no viaja nadie" in robot.dicho()
        assert foro_183c.otra_vida_de_barrio(p, "cualquiera") is None
    finally:
        p.en_servidor = False


def test_partida_antigua_y_cita_sin_los_datos_nuevos(robot):
    p = _partida(robot)
    assert getattr(p, "orden_aliados", "") == "" and not getattr(p, "orden_policia", False)
    from juego import foro_183c
    assert foro_183c.avisos_al_volver({}) == ""


def test_en_los_datos_y_en_el_editor():
    import json
    import os
    from editor import esquema
    from juego import foro_183c, mundo as M
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    c = json.load(open(os.path.join(raiz, "data", "datos", "foro_183c.json"), encoding="utf-8"))["foro_183c"][0]
    assert set(foro_183c.AJ._n) | set(foro_183c.AJ._l) <= set(c)
    assert "foro_183c" in M.SECCIONES_FORO_183C and any(s[0] == "foro_183c" for s in esquema.SECCIONES)
    assert set(c) - {"id"} <= {x["k"] for x in esquema.ESQUEMAS["ajuste_foro_183c"]["campos"]}
    igl = json.load(open(os.path.join(raiz, "data", "datos", "iglesias.json"), encoding="utf-8"))["sermones"]
    assert all(s.get("evangelio") for s in igl) and any(x["k"] == "evangelio" for x in esquema.ESQUEMAS["sermon"]["campos"])


def test_los_sonidos_nuevos_en_todos_los_packs():
    import os
    from juego import catalogo_sonidos, sintesis
    nuevos = ("camilla_desplegar", "camilla_recoger", "orden_acompanantes")
    S = sintesis.generar()
    assert set(nuevos) <= set(S) and sintesis.VERSION_CACHE >= 47 and all(n in catalogo_sonidos.FICHAS for n in nuevos)
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for pack in ("por_defecto", "alternativo", "envolvente", "realista", "retro"):
        assert set(nuevos) <= set(sintesis.archivos_de(os.path.join(raiz, "data", "sonidos", pack))), pack
    assert set(nuevos) <= set(sintesis.archivos_de(os.path.join(raiz, "componentes_extra", "sonidos_genny", "pack")))
