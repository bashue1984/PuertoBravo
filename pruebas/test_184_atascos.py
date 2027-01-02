"""Atascos eternos de pasajero (1.8.4, foro): «mi esposa pasó más de cinco horas seguidas en un atasco y el tráfico
simplemente no volvía a fluir». La causa: con tu coche parado en la línea de un cruce, el del tráfico que llegaba por la
calle de lado se quedaba quieto en medio del cruce esperando a que «salieras», y tu pareja le cedía el paso a él. Los dos
parados hasta que el del tráfico se desvanecía. Y un vehículo quieto en el carril (uno abandonado) no lo quitaba nadie.
Ahora la línea de parada no cuenta como dentro del cruce, y con la opción Salir de los atascos quien lleva demasiado
parado sin un semáforo delante sale de ahí."""
import math
import random

from juego import atascos, encuentros, mundo as M, recogida


def _en_su_coche(robot, p):
    p.cfg["rodear_parados"] = "no"                               # aquí se prueba la salida del atasco; adelantar al parado, en test_1811_rodeos
    p.cfg["adultos"] = True
    pers = next(x for x in p.dato_adulto("personas") if x.get("genero") == "m")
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
    assert c["estado"] == "contigo" and p.chofer_conduce()
    return v


def _calle_libre(robot, p, v):
    """Sin más tráfico ni gente, y con el coche andando a media manzana: lejos del cruce siguiente."""
    p.t_evento = 1e9
    p.cfg["sucesos"] = False
    p.cfg["patrullas_calle"] = False
    p.cfg["ambulancias"] = False
    for o in list(p.vehiculos):
        if o is not v:
            p.quitar_vehiculo(o)
    p.personas[:] = []
    p.mundo.trafico = 0
    for _ in range(3000):
        robot.frames(1, dt=0.1)
        for o in list(p.vehiculos):
            if o is not v and not getattr(o, "plaza", None):
                p.quitar_vehiculo(o)
        if v.vel > 4 and atascos._hasta_el_cruce(v) > 45:
            return
    raise AssertionError("el coche no llega a media manzana")


def _delante(p, v, metros, ia=None, modelo="sedan"):
    dx, dy = M.DIRS[v.dir]
    o = p.crear_vehiculo(modelo, v.x + dx * metros, v.y + dy * metros, v.dir, ia)
    o.vel = 0.0
    return o


def _segundos(robot, s, dt=0.1):
    """Avanza s segundos del reloj de la partida (que no tiene por qué ir al paso de los fotogramas)."""
    p = robot.p
    fin = p.t + s
    for _ in range(int(s / dt) * 6):
        if p.t >= fin:
            return
        robot.frames(1, dt=dt)


# ============================================================================ la causa: el cruce
def test_parado_en_la_linea_no_esta_cruzando(robot):
    """Tu coche espera en la línea de parada: el que llega por la calle de lado no se queda en medio esperándote."""
    p = robot.nueva_partida()
    v = _en_su_coche(robot, p)
    m = p.mundo
    i, j = 3, 3                                                  # un cruce cualquiera del centro
    cx, cy = i * M.B, j * M.B
    v.dir, v.vel = 3, 0.0                                        # hacia el oeste, parado en su línea (8,6 m antes del centro)
    v.x, v.y = cx + 8.6, m.carril("H", j, 3)
    o = p.crear_vehiculo("sedan", m.carril("V", i, 2), cy + 7.0, 2, "trafico")      # bajando hacia el sur, ya en el cruce
    o.vel = 3.0
    assert not p._obstaculo(o)
    v.x = cx + 5.0                                               # ya dentro del cruce, sí
    assert p._obstaculo(o)
    v.x, v.vel = cx + 12.0, 8.0                                  # entrando lanzado, también
    assert p._obstaculo(o)


# ============================================================================ la salida del atasco
def test_un_coche_abandonado_en_el_carril_se_aparta(robot):
    p = robot.nueva_partida()
    v = _en_su_coche(robot, p)
    _calle_libre(robot, p, v)
    o = _delante(p, v, 25, ia=None)
    n = len(robot.app.voz.registro)
    _segundos(robot, atascos.umbral(p.cfg) + 20)                 # llega despacio hasta él, y espera
    assert o not in p.vehiculos and v.vel > 1
    assert "se aparta" in " ".join(robot.app.voz.registro[n:])


def test_con_la_opcion_apagada_se_espera_como_antes(robot):
    p = robot.nueva_partida()
    v = _en_su_coche(robot, p)
    p.cfg["atascos_salida"] = "no"
    _calle_libre(robot, p, v)
    o = _delante(p, v, 25, ia=None)
    _segundos(robot, 45)
    assert o in p.vehiculos and v.vel < 0.5


def test_el_grado_rapido_sale_antes(robot):
    p = robot.nueva_partida()
    v = _en_su_coche(robot, p)
    p.cfg["atascos_salida"] = "rapido"
    _calle_libre(robot, p, v)
    o = _delante(p, v, 25, ia=None)
    _segundos(robot, 25)
    assert o not in p.vehiculos


def test_lo_que_no_se_puede_quitar_se_rodea(robot):
    """Tu propio coche, que dejaste en medio de la calle, no desaparece: quien conduce lo rodea."""
    p = robot.nueva_partida()
    v = _en_su_coche(robot, p)
    _calle_libre(robot, p, v)
    o = _delante(p, v, 20, ia=None)
    p.ultimo_veh = o
    n = len(robot.app.voz.registro)
    dx, dy = M.DIRS[v.dir]
    _segundos(robot, atascos.umbral(p.cfg) + 20)
    for _ in range(10):                                           # según la carga del equipo, la maniobra tarda algo más
        if (v.x - o.x) * dx + (v.y - o.y) * dy > 0:
            break
        _segundos(robot, 2)
    assert o in p.vehiculos
    assert (v.x - o.x) * dx + (v.y - o.y) * dy > 0                # ya va por delante
    assert "rodea" in " ".join(robot.app.voz.registro[n:])


def test_en_rojo_no_es_un_atasco(robot):
    p = robot.nueva_partida()
    v = _en_su_coche(robot, p)
    _calle_libre(robot, p, v)
    o = _delante(p, v, 20, ia="trafico")
    p._semaforo_rojo = lambda x: x is o                          # el de delante espera en rojo
    _segundos(robot, atascos.umbral(p.cfg) + 5)
    assert o in p.vehiculos


def test_un_coche_del_trafico_atascado_da_media_vuelta(robot):
    p = robot.nueva_partida()
    v = _en_su_coche(robot, p)
    _calle_libre(robot, p, v)
    x, y = p.pos()
    o = p.crear_vehiculo("sedan", x + 20, y, 1, "trafico")
    o.t_parado = atascos.umbral(p.cfg) + 1
    p._semaforo_rojo = lambda x: False
    antes = o.dir
    atascos._trafico(p, atascos.umbral(p.cfg))
    assert o.dir == (antes + 2) % 4 and o.t_parado == 0
    o.t_parado = atascos.umbral(p.cfg) + 1                       # y si sigue atascado, se va
    atascos._trafico(p, atascos.umbral(p.cfg))
    assert o not in p.vehiculos


# ============================================================================ de pasajero, muchos minutos de juego
def test_de_pasajero_media_hora_sin_atascos_eternos(robot):
    """Media hora de juego de pasajero, con el tráfico, la gente y los sucesos de siempre, de un sitio a otro: ningún
    parón largo, y ningún coche del tráfico parado más de lo que dice la opción."""
    random.seed(5)
    p = robot.nueva_partida()
    v = _en_su_coche(robot, p)
    # Se mide el tráfico: los disparos siguen haciendo daño y el chófer reacciona,
    # pero no terminan esta prueba matando al pasajero o destruyendo su coche.
    p.j.salud = p.j.salud_max = 1_000_000.0
    v.salud = v.salud_max = 1_000_000.0
    # La cita sigue existiendo para el chófer, fuera de esta ronda de conducción.
    q = encuentros.quedadas(p)[0]
    q["min"] = encuentros.ahora(p) + 1800 * p.ritmo_reloj() + 2 * encuentros.AJ.entero("espera_minutos") + 1
    lugares = [l for l in p.mundo.lugares.values() if l.mapa == p.mundo.id]
    limite = atascos.umbral(p.cfg)
    parado = peor = peor_trafico = 0.0
    viajes = 0
    fin = p.t + 1800
    for _ in range(36_002):                             # actualizar limita cada paso a 0,05 s
        if p.t >= fin:
            break
        antes = p.t
        robot.frames(1, dt=0.1)
        assert p.j.veh is v, ("ha salido del coche", p.t, robot.dicho())
        assert robot.app.pila[-1] is p, ("pantalla que pausa el viaje", p.t, robot.dicho())
        if not p.gps or getattr(p, "_piloto_parado", False):     # ha llegado: a otro sitio
            p._piloto_parado = False
            viajes += 1
            p.gps_a_lugar(random.choice(lugares), callar=True)
            parado = 0.0
            continue
        parado = parado + (p.t - antes) if abs(v.vel) < 0.5 else 0.0
        peor = max(peor, parado)
        peor_trafico = max([peor_trafico] + [o.t_parado for o in p.vehiculos if o.ia == "trafico"])
    assert p.t >= fin, ("no avanzaron los 30 minutos", p.t, fin)
    assert viajes >= 3
    assert peor < 30, peor                                       # antes, más de 40 segundos parados en un mismo cruce, una y otra vez
    assert peor_trafico < limite + 15, peor_trafico


def test_la_opcion_con_su_ayuda():
    from juego.config import OPCIONES, POR_DEFECTO
    assert POR_DEFECTO["atascos_salida"] == "normal"
    assert OPCIONES["atascos_salida"] == ["normal", "rapido", "paciente", "no"]
    assert atascos.umbral({"atascos_salida": "no"}) is None
    assert atascos.umbral({"atascos_salida": "rapido"}) < atascos.umbral({"atascos_salida": "normal"}) < atascos.umbral({"atascos_salida": "paciente"})
