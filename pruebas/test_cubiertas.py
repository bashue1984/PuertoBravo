"""Los mismos mandos de juego en los asientos, la cubierta, los viajes y las terminales."""
import pygame
import pytest

from juego import config, pantallas
from pruebas.test_comunidades import elegir, fila, partida


@pytest.fixture(autouse=True)
def transporte_predeterminado(app):
    assert config.POR_DEFECTO["interiores_transporte"] is True
    app.cfg["interiores_transporte"] = config.POR_DEFECTO["interiores_transporte"]


def preparar(robot, modelo):
    p = partida(robot)
    p.vehiculos.clear()
    v = p.crear_vehiculo(modelo, *p.pos(), 0, None)
    v.cerrado = False
    return p, v


@pytest.mark.parametrize("modelo", ["sedan", "yate", "autobus", "fl_nacar"])
def test_f_separa_conducir_de_subir_y_escape_cancela(robot, modelo):
    p, v = preparar(robot, modelo)
    origen = p.pos()
    robot.tecla(pygame.K_f)
    assert fila(p, "Conducir").ayuda and fila(p, "Subir como pasajero").ayuda
    robot.tecla(pygame.K_ESCAPE)
    assert p.j.veh is None and p.pos() == origen
    robot.tecla(pygame.K_f)
    elegir(robot, "Subir como pasajero")
    s = p.app.pila[-1]
    assert s.a_bordo and s.sentado == (modelo == "sedan")
    calle = p.personas
    for _ in range(6):
        s.actualizar(.05)
    assert p.personas is calle and p.j.veh is None and p.pos() == origen
    robot.tecla(pygame.K_f)
    assert p.app.pila[-1] is p and p._combate_interior is None
    assert v in p.vehiculos and not v.muerto and p.pos() == origen


def test_vuelo_se_puede_recorrer_y_solo_llega_una_vez(robot):
    p = partida(robot)
    llegadas = []
    v = pantallas.Viaje(p.app, 12, lambda: llegadas.append(1), destino="Costa", medio="avion")
    p.app.abrir(v)
    robot.tecla(pygame.K_f)
    s = p.app.pila[-1]
    assert s.a_bordo and not s.sentado and len(s.gente) > 4
    robot.tecla(pygame.K_l)
    elegir(robot, "Asientos")
    robot.tecla(pygame.K_RETURN)
    assert s.sentado
    robot.tecla(pygame.K_RETURN)
    assert not s.sentado
    robot.tecla(pygame.K_f)
    assert p.app.pila[-1] is v and not llegadas
    robot.tecla(pygame.K_RETURN)
    assert llegadas == [1]


def test_iceberg_evacuacion_no_discrimina_y_vuelve_al_barco(robot):
    p, v = preparar(robot, "fl_titanic")
    robot.tecla(pygame.K_f)
    elegir(robot, "Subir como pasajero")
    s = p.app.pila[-1]
    robot.tecla(pygame.K_l)
    elegir(robot, "Iceberg")
    elegir(robot, "Dar la alarma")
    elegir(robot, "Abrir los botes a todos")
    for nombre in ("Bruno", "Lidia", "Inés"):
        elegir(robot, "Ayudar a " + nombre)
    assert p.app.pila[-1] is s
    assert s.salvamento.finalizado and len(s.salvamento.a_salvo) == 3
    robot.tecla(pygame.K_f)
    assert p.j.veh is None and not v.muerto
    robot.tecla(pygame.K_f)
    elegir(robot, "Subir como pasajero")
    assert p.app.pila[-1].salvamento.finalizado


def test_terminal_espacios_y_servicios_reales(robot):
    from juego import menus_lugares
    p = partida(robot)
    l = p.lugares["puerto_bravo_aeropuerto"]
    p.j.x, p.j.y = l.x, l.y
    menus_lugares.aeropuerto(p, l)
    menu = p.app.pila[-1]
    elegir(robot, "Recorrer la terminal")
    s = p.app.pila[-1]
    assert s.terminal
    p.j.hambre, p.j.sed, p.j.sueno = 70, 80, 65
    antes = p.j.objetos["botiquin"]
    for zona in ("Piscina", "Restaurante", "Sala de descanso", "Tienda", "Sala de juegos", "Aseos"):
        robot.tecla(pygame.K_l)
        elegir(robot, zona)
        robot.tecla(pygame.K_RETURN)
        s.actualizar(.04)
    assert p.j.hambre < 70 and p.j.sed < 80 and p.j.sueno < 65
    assert p.j.objetos["botiquin"] == antes + 1 and p.j.dinero == 172
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is menu


@pytest.mark.parametrize("modelo", ["fl_olympic", "fl_concorde", "fl_comet"])
def test_mando_y_relevo_no_mueven_el_vehiculo(robot, modelo):
    from juego import pasaje
    p, v = preparar(robot, modelo)
    p._subir(v, False)
    antes = v.x, v.y, v.vel, v.rumbo
    pasaje.opciones_mando(p)[0].accion()
    s = p.app.pila[-1]
    assert s.mando and s.conductor in s.gente
    with s.contexto():
        assert p.j.veh is None and p.mundo is s.mundo
        assert s.guardado(lambda: p.j.veh) is v
    assert p.j.veh is v
    antes_gente = dict(s.posiciones)
    for _ in range(15):
        s.actualizar(.04)
    assert s.posiciones != antes_gente
    robot.tecla(pygame.K_f)
    assert p.j.veh is v and (v.x, v.y, v.vel, v.rumbo) == antes


def test_tomar_mandos_y_omitir_pregunta(robot):
    p, v = preparar(robot, "sedan")
    robot.p.cfg["menu_bajar_vehiculo"] = False  # salida directa, sin la pregunta del inventario
    robot.tecla(pygame.K_f)
    elegir(robot, "Conducir")
    assert p.j.veh is v
    robot.tecla(pygame.K_f)
    assert p.j.veh is None
    p.cfg["interiores_transporte"] = False
    robot.tecla(pygame.K_f)
    assert p.j.veh is v


def test_no_duplica_conductor_y_bloquea_movimiento_del_pasajero(robot):
    from juego.entidades import Persona
    p, v = preparar(robot, "sedan")
    q = Persona("civil", *p.pos(), nombre="Isa")
    v.conductor = q
    v.pasajeros = [q]
    robot.tecla(pygame.K_f)
    elegir(robot, "Subir como pasajero")
    s = p.app.pila[-1]
    assert s.gente == [q] and s.conductor is q
    xy = s.xy
    robot.tecla(pygame.K_UP)
    s.actualizar(.04)
    assert s.xy == xy and s.sentado
    robot.tecla(pygame.K_f)
    assert v.conductor is q and v.pasajeros == [q] and not p.j.estrellas


@pytest.mark.parametrize("modelo", ["fl_titanic", "fl_olympic", "fl_concorde", "fl_comet"])
def test_salvar_vehiculo_sin_truco_y_recordarlo(robot, modelo):
    p, v = preparar(robot, modelo)
    original = v.salud
    robot.tecla(pygame.K_f)
    elegir(robot, "Subir como pasajero")
    s = p.app.pila[-1]
    robot.tecla(pygame.K_l)
    elegir(robot, "Fallo de motor" if v.modelo.get("vuela") else "Iceberg")
    assert not any(o.texto.startswith("Rescate inmediato") for o in p.app.pila[-1].opciones)
    elegir(robot, "Dar la alarma")
    assert 0 < v.salud < original
    elegir(robot, "Organizar las reparaciones")
    elegir(robot, "Comprobar" if v.modelo.get("vuela") else "Cerrar las puertas")
    assert v.salud == original and len(s.salvamento.a_salvo) == 3 and s.salvamento.salvado
    robot.tecla(pygame.K_f)
    robot.tecla(pygame.K_f)
    elegir(robot, "Subir como pasajero")
    assert p.app.pila[-1].salvamento is s.salvamento and not v.muerto


def test_visitar_sin_comprar_y_rescate_inmediato(robot):
    from juego import menus_lugares
    from pruebas.test_182_trucos import _poner
    p = partida(robot)
    p.cfg["permitir_trucos"] = True
    _poner(p, "vehiculo_indestructible")
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "embarcadero")
    p.j.x, p.j.y = l.x, l.y
    menus_lugares.embarcadero(p, l)
    menu = p.app.pila[-1]
    antes = list(p.vehiculos)
    elegir(robot, "Visitar RMS Titanic")
    s = p.app.pila[-1]
    robot.tecla(pygame.K_l)
    elegir(robot, "Iceberg")
    elegir(robot, "Rescate inmediato")
    assert s.salvamento.salvado and s.salvamento.finalizado
    assert len(s.salvamento.a_salvo) == 3 and p.j.dinero == 200 and p.vehiculos == antes
    robot.tecla(pygame.K_f)
    assert p.app.pila[-1] is menu


def test_alarma_cancelable_o_evitable(robot):
    p, v = preparar(robot, "fl_titanic")
    antes = v.salud
    robot.tecla(pygame.K_f)
    elegir(robot, "Subir como pasajero")
    s = p.app.pila[-1]
    robot.tecla(pygame.K_l)
    elegir(robot, "Iceberg")
    robot.tecla(pygame.K_ESCAPE)
    assert not s.salvamento.finalizado and v.salud == antes
    robot.tecla(pygame.K_l)
    elegir(robot, "Iceberg")
    elegir(robot, "Cambiar el rumbo")
    assert s.salvamento.salvado and s.salvamento.finalizado and v.salud == antes


def test_final_del_billete_dentro_y_fuera(robot):
    p = partida(robot)
    llegadas = []
    v = pantallas.Viaje(p.app, 5, lambda: llegadas.append(1), autobus=True)
    p.app.abrir(v)
    robot.tecla(pygame.K_f)
    s = p.app.pila[-1]
    v.t = 4.99
    s.actualizar(.04)
    assert llegadas == [1] and p.app.pila[-1] is p
    v.actualizar(.04)
    assert len(llegadas) == 1 and p._combate_interior is None


def test_pasajero_viaja_con_el_trafico_y_sale_sin_atropello(robot):
    p, v = preparar(robot, "sedan")
    v.ia, v.vel, v.vel_obj = "trafico", 6., 10.
    v.x, v.y = p.mundo.carril("V", 1, 0, 0.), 30.
    p.j.x, p.j.y = v.x, v.y
    salud, antes = p.j.salud, p.pos()
    robot.tecla(pygame.K_f)
    elegir(robot, "Subir como pasajero")
    s = p.app.pila[-1]
    for _ in range(14):
        s.actualizar(.05)
    assert p.pos() != antes and v.dist(*p.pos()) < .1 and p.j.salud == salud
    robot.tecla(pygame.K_f)
    assert v.vel == 0 and v.dist(*p.pos()) <= 5 and p.j.salud == salud


def test_f_remota_bloqueada_no_abre_y_caducada_no_roba(robot):
    from pruebas.test_182_trucos import _poner
    p, v = preparar(robot, "sedan")
    v.cerrado = True
    robot.tecla(pygame.K_f)
    elegir(robot, "Subir como pasajero")
    assert p.j.veh is None and p.app.pila[-1] is p and v.cerrado
    p.cfg["permitir_trucos"] = True
    _poner(p, "entrar_en_cualquiera")
    p.objetivo = v
    v.x += 60
    robot.tecla(pygame.K_f)
    elegir(robot, "Subir como pasajero")
    assert p.app.pila[-1].a_bordo
    robot.tecla(pygame.K_f)
    robot.tecla(pygame.K_f)
    v.muerto = True
    elegir(robot, "Conducir")
    assert p.j.veh is None and p.app.pila[-1] is p


def test_f_en_travesia_no_consume_llegada_y_reanuda_el_mismo_paso(robot):
    from juego.menus_trabajos_mundo import Travesia
    p = partida(robot)
    c = Travesia(p, "Islas")
    c.paso(5, "Puerto", lambda: None)
    p.app.abrir(c)
    antes = c.t
    robot.tecla(pygame.K_f)
    s = p.app.pila[-1]
    assert s.a_bordo and s.tipo == "ferry"
    s.actualizar(.05)
    robot.tecla(pygame.K_f)
    assert p.app.pila[-1] is c and c.t == antes


@pytest.mark.parametrize("modelo", ["fs_pzl_p11c", "fl_titanic", "fl_olympic", "fl_concorde", "fl_comet"])
def test_marcha_desde_el_puesto_de_mando(robot, modelo):
    """La opción Conducir debe devolver los mandos al juego, incluso con las cubiertas activas."""
    import math
    p = robot.nueva_partida()
    p.cfg["sucesos"] = False
    if p.modelos[modelo].get("barco"):
        mar = next(m for m in p.mapas.values() if m.tipo == "mar")
        p.cambiar_mapa(mar.id, mar.ancho / 2, mar.alto / 2 + 100)
        x, y = p.pos()
        d = 0
    else:
        taller = next(l for l in p.mundo.lugares.values() if l.tipo == "taller")
        x, y, d = p.mundo.plaza_junto_a(taller)
    p.vehiculos.clear()
    p.j.x, p.j.y = x, y
    v = p.crear_vehiculo(modelo, x, y, d, None)
    v.cerrado = False
    robot.tecla(pygame.K_f)
    elegir(robot, "Conducir")
    robot.frames(3)
    assert p.j.veh is v and v.canal is not None
    x0, y0 = v.x, v.y
    robot.frames(75, mantener=(pygame.K_UP,))
    assert p.app.pila[-1] is p
    assert math.hypot(v.x - x0, v.y - y0) > 1 or abs(v.vel) > .5


def test_elegir_conducir_entrega_el_mando_en_toda_la_flota(robot):
    """Aísla los 75 pasos del volante de los sucesos y menús aleatorios de una partida larga."""
    import math
    p = robot.nueva_partida()
    p.cfg["sucesos"] = False
    mar = next(m for m in p.mapas.values() if m.tipo == "mar")
    taller = next(l for l in p.mundo.lugares.values() if l.tipo == "taller")
    usados = set()
    for mo in sorted(p.modelos.values(), key=lambda m: bool(m.get("barco"))):
        ident = mo["id"]
        if mo.get("barco"):
            x, y, d = mar.ancho / 2, mar.alto / 2 + 100, 0
            if p.mundo.id != mar.id:
                p.cambiar_mapa(mar.id, x, y)
        else:
            x, y, d = p.mundo.plaza_junto_a(taller)
        p.vehiculos.clear()
        p.j.x, p.j.y = x, y
        v = p.crear_vehiculo(ident, x, y, d, None)
        v.cerrado = False
        robot.tecla(pygame.K_f)
        elegir(robot, "Conducir")
        assert p.j.veh is v and p.app.pila[-1] is p and v.canal is not None, ident
        p.app.teclas.add(pygame.K_UP)
        try:
            for _ in range(75):
                p.conducir(1 / 30)
        finally:
            p.app.teclas.discard(pygame.K_UP)
        assert math.hypot(v.x - x, v.y - y) > 1 or abs(v.vel) > .5, ident
        v.vel = 0.
        p.salir_vehiculo(forzado=True)
        p.quitar_vehiculo(v)
        usados.add(ident)
    assert usados == set(p.modelos) and "fs_pzl_p11c" in usados
