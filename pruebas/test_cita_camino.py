"""Una segunda llamada distingue una visita en marcha de una cita perdida o una llegada."""
from juego import cita_nucleo as C, encuentros, menus_juego, nucleo_estado as NE, telepatia_nucleo
from pruebas.test_181_justicia_carcel import _elegir
from pruebas.test_bodas_nucleo import _alta
from pruebas.test_cita_nucleo import _llamada, _pasajera
from pruebas.test_nucleo_leal import partida


def _pedir(p, m, menu):
    antes = len(p.app.voz.registro)
    C.solicitar(p, m, menu)
    return " ".join(p.app.voz.registro[antes:])


def test_seguidora_en_marcha_y_al_lado_desde_el_telefono(robot):
    p = partida(robot)
    m = _pasajera(p)
    C.solicitar(p, m, _llamada(p))
    q = p.persona_para_hablar()
    p.seguirte(q)
    q.x += 20
    origen = q.x, q.y, q.sigue_hasta
    p.sis.nucleo.menu()
    _elegir(robot, "Vera")
    menu = p.app.pila[-1]
    _elegir(robot, "Pedir una cita en persona")
    assert "Vera ya está de camino y sabe dónde estás." in robot.dicho()
    assert p.app.pila[-1] is menu and (q.x, q.y, q.sigue_hasta) == origen
    q.x, q.y = p.pos()
    _elegir(robot, "Pedir una cita en persona")
    assert p.app.pila[-1] is p and p.persona_para_hablar() is q
    assert q.estado == "sigue" and [a for a in p.personas if NE.ficha(p, a) is m] == [q]


def test_otra_ruta_o_una_persona_incapacitada_no_son_una_llegada(robot):
    p = partida(robot)
    m = _pasajera(p)
    C.solicitar(p, m, _llamada(p))
    q = p.persona_para_hablar()
    q.x += 12
    p.seguirte(q)
    menu = _llamada(p)
    q.dormido = True
    assert "no puede reunirse" in _pedir(p, m, menu)
    q.dormido = False
    q.sigue_hasta = p.t - 1
    assert "no puede reunirse" in _pedir(p, m, menu)
    assert p.app.pila[-1] is menu


def test_solo_la_ruta_a_la_puerta_actual_sin_otro_encargo(robot):
    p = partida(robot)
    l = p.lugares["tienda_paco"]
    if l.mapa != p.mundo.id:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y, p.reloj = l.x, l.y, 12 * 60
    m = _pasajera(p)
    C.solicitar(p, m, _llamada(p))
    q = p.persona_para_hablar()
    q.x += 20
    menus_juego.lugar(p, l)
    _elegir(robot, "Paseo libre dentro del edificio")
    s = p.app.pila[-1]
    v = p.sis.interiores_fisicos.visitas
    v._programar(l, q)
    ruta = v.rutas[q]
    menu = _llamada(p)
    assert "Vera ya está de camino" in _pedir(p, m, menu)
    assert q not in s.visitantes and v.rutas[q] is ruta and q._visita_local == "camino"
    ruta["lugar"] = p.lugares["casa_padres"]
    assert "no puede reunirse" in _pedir(p, m, menu)
    ruta.update(lugar=l, oficio="turno")
    assert "no puede reunirse" in _pedir(p, m, menu)
    ruta.pop("oficio")
    ruta["regreso"] = True
    assert "no puede reunirse" in _pedir(p, m, menu)
    ruta.update(regreso=False, ruta=[])
    q.x, q.y = l.x, l.y
    v._exterior(.05, s)
    v.preparar(s)
    assert q in s.visitantes and q._visita_local == "dentro"
    assert "está a tu lado" in _pedir(p, m, menu)
    assert s.visitantes.count(q) == 1 and v.en_cita(s, q)
    with s.contexto():
        assert p.persona_para_hablar() is q


def test_recogida_con_otra_persona_del_mismo_nombre_y_llegada_real(robot):
    p = partida(robot)
    _alta(p, "Julia", "m", "h")
    m = NE.contacto(p, "Julia")
    menu = _llamada(p)
    p.chofer = {"conocido": "Julia", "estado": "espera", "t": 12., "nombre": "Julia"}
    assert "Julia ya está de camino" in _pedir(p, m, menu)
    assert "Julia ya está de camino" in telepatia_nucleo._reunir(p, m)
    v = p.crear_vehiculo("utilitario", *p.pos(), 0, None)
    p.chofer.update(estado="viene", veh=v, t_limite=p.t + 40)
    assert "Julia ya está de camino" in _pedir(p, m, menu)
    p.chofer.update(estado="aqui")
    assert "te espera con el vehículo" in _pedir(p, m, menu)
    assert p.app.pila[-1] is menu and not m.get("necesidades_id")
    p.chofer.update(estado="viene", conocido="Julia 2")
    assert "está a tu lado" in _pedir(p, m, menu)


def test_quedada_de_hoy_en_el_sitio_acordado_no_se_repite_ni_se_adelanta(robot):
    p = partida(robot)
    _alta(p, "Estela", "m", "h")
    m = NE.contacto(p, "Estela")
    l = p.lugares["bar_gaviota"]
    p.j.x, p.j.y, p.reloj = l.x, l.y, 12 * 60
    plan = {"con": "Estela", "min": encuentros.ahora(p) + 10, "lugar": l.id, "estado": "pendiente"}
    p.j.quedadas.append(plan)
    menu = _llamada(p)
    assert "Estela ya está de camino" in _pedir(p, m, menu)
    assert p.j.quedadas == [plan] and not m.get("necesidades_id")
    plan["lugar"] = "casa_padres"
    assert "no puede reunirse" in _pedir(p, m, menu)
    plan.update(lugar=l.id, nucleo_pendiente=True)
    assert "no puede reunirse" in _pedir(p, m, menu)
