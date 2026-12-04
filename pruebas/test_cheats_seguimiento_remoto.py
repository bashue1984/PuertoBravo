"""El micrófono cambia el oyente nativo, nunca el cuerpo ni el número de pasos."""
import copy

import pygame
import pytest

from juego import seguimiento_remoto as R, vigilancia_bugs as B, menus_juego
from juego.entidades import Persona
from juego.menus import Menu, Dialogo
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_combate_interiores import preparar, ocupante, abrir as abrir_interior


def inicio(robot):
    p = _partida(robot, trucos=False, vida_realista=False, invulnerable=True)
    q = Persona('civil', p.j.x + 200, p.j.y, 'Fuente real')
    q.estado, q.hostil = 'quieto', False
    p.personas.append(q)
    r = B.plantar_objetivo(p, q)
    assert r and r['propietario'] == 'jugador'
    return p, q, r


def elegir(robot, texto):
    m = robot.app.pila[-1]
    m.i = next(i for i, o in enumerate(m.opciones) if texto in o.texto)
    robot.tecla(pygame.K_RETURN)


def test_pack_extendido_183_elige_distancia_del_microfono_sin_mover_cuerpo(robot, monkeypatch):
    p, q, r = inicio(robot)
    p.cfg["pack_extendido"] = p.cfg["pack_ext_lejos"] = True
    p.cfg["pack_ext_lejos_m"] = 80
    monkeypatch.setattr(p.mez, "extendido", {"lejos": {"disparo_pistola"}, "interior": set(), "pitidos": []})
    origen = (q.x, q.y)
    assert p.variante_pack("disparo_pistola", origen) == "disparo_pistola_lejos"
    antes = p.pos()
    R.abrir(p, r["id"])
    assert isinstance(p.app.pila[-1], R.Escucha)
    assert p.variante_pack("disparo_pistola", origen) == "disparo_pistola"
    assert p.pos() == antes
    robot.tecla(pygame.K_ESCAPE)
    assert p.variante_pack("disparo_pistola", origen) == "disparo_pistola_lejos"


def test_escucha_183_no_expone_el_cuerpo_a_un_disparo_remoto(robot):
    p, q, r = inicio(robot)
    p.cfg["estres"] = "suave"
    p.mv()["estres"] = 0
    p._mv_t_suc = {}
    R.abrir(p, r["id"])
    p.son("disparo_pistola", xy=(q.x, q.y), maxd=50)
    assert p.mv()["estres"] == 0 and p.mez.oyente[:2] == (q.x, q.y)
    p.son("disparo_pistola", xy=p.pos(), maxd=50)
    assert p.mv()["estres"] > 0  # el sonido físicamente cercano sigue afectando al protagonista


def test_oyente_real_mismo_canal_sin_reproduccion_ficticia_y_escape_inmediato(robot):
    p, q, r = inicio(robot)
    pos, frente = p.pos(), p.frente()
    p._situar_oyente(forzar=True)
    c = p.mez.sonar('disparo_pistola', xy=(q.x, q.y), bucle=True, maxd=60)
    p.mez.actualizar()
    assert c.gl_obj == c.gr_obj == 0
    antes = [canal for canal in p.mez.canales if canal.nombre == 'disparo_pistola']
    menus_juego.movil(p)
    elegir(robot, 'Micrófonos y localizadores')
    menu = p.app.pila[-1]
    elegir(robot, 'Tu micrófono: Fuente real')
    s = p.app.pila[-1]
    assert isinstance(s, R.Escucha) and s.objetivo is q
    assert p.mez.oyente[:2] == (q.x, q.y) and p.pos() == pos and p.frente() == frente
    p.mez.actualizar()
    assert c.gl_obj + c.gr_obj > 0
    assert [canal for canal in p.mez.canales if canal.nombre == 'disparo_pistola'] == antes
    robot.tecla(pygame.K_PERIOD)
    assert 'Fuente real' in robot.dicho() and 'Posición' in robot.dicho()
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is menu and s.cerrada
    assert p.mez.oyente[:2] == pos and not p.app.teclas
    p.mez.actualizar()
    assert c.gl_obj == c.gr_obj == 0


@pytest.mark.parametrize('vehiculo', [False, True])
def test_un_paso_real_sin_mover_disparar_desde_teclas_del_menu(robot, vehiculo):
    p, q, r = inicio(robot)
    v = None
    if vehiculo:
        v = p.crear_vehiculo('sedan', *p.pos(), 0, None)
        p._subir(v, False, callar=True)
        v.vel = 0
    R.abrir(p, r['id'])
    antes, t, reloj, armas = p.pos(), p.t, p.reloj, copy.deepcopy(p.j.armas)
    robot.frames(10, dt=.03, mantener=(pygame.K_UP, pygame.K_SPACE, pygame.K_LCTRL))
    assert p.t == pytest.approx(t + .3) and p.reloj == pytest.approx(reloj + .15)
    assert p.pos() == pytest.approx(antes) and p.j.veh is v
    assert p.j.armas == armas and not p.explosiones and not p.app.teclas
    assert not p._directo_portatil and p.mez.oyente[:2] == (q.x, q.y)


def test_vehiculo_en_marcha_conserva_inercia_nativa(robot):
    p, q, r = inicio(robot)
    v = p.crear_vehiculo('sedan', *p.pos(), 0, None)
    p._subir(v, False, callar=True)
    p.cfg['conduccion'], p.gps, v.vel = 'libre', None, 4
    R.abrir(p, r['id'])
    pos = p.pos()
    robot.frames(3, dt=.03)
    assert p.j.veh is v and 0 < v.vel < 4 and p.pos() != pos


def test_mundo_cero_no_avanza_objetivo_ni_inventa_sonidos(robot, monkeypatch):
    p, q, r = inicio(robot)
    p.cfg['permitir_trucos'] = True
    _poner(p, 'velocidad_mundo')
    p.tru()['velocidad'] = 0
    antes = (p.t, p.reloj, q.x, q.y)
    emitidos = []
    sonar = p.mez.sonar
    def registrar(*args, **kw):
        c = sonar(*args, **kw)
        emitidos.append(c)
        return c
    monkeypatch.setattr(p.mez, 'sonar', registrar)
    # Control nativo: a cero siguen funcionando los localizadores y el GPS.
    robot.frames(20)
    assert (p.t, p.reloj, q.x, q.y) == antes
    firmas = lambda cs: {(c.nombre, c.xy, c.cat, c.bucle) for c in cs}
    guia = set(p.canales_lugar.values())
    assert emitidos and all(c in guia or c.nombre in ('baliza', 'baliza_destino', 'semaforo_tic', 'semaforo_pio', 'cruce') for c in emitidos)
    permitidos = firmas(emitidos)
    R.abrir(p, r['id'])
    s = p.app.pila[-1]
    emitidos.clear()
    robot.frames(20)
    assert (p.t, p.reloj, q.x, q.y) == antes
    assert 'Mundo parado' in s.texto()
    assert firmas(emitidos) <= permitidos, firmas(emitidos) - permitidos
    assert not any(c.nombre.startswith(('paso_npc', 'disparo_', 'explosion', 'grito')) for c in emitidos)


@pytest.mark.parametrize('cambio', ['desactivado', 'muerto', 'retirado', 'red', 'mapa', 'salud'])
def test_cerrar_al_perder_identidad_o_contexto_restaura_oyente(robot, cambio):
    p, q, r = inicio(robot)
    R.abrir(p, r['id'])
    s = p.app.pila[-1]
    if cambio == 'desactivado':
        assert B.desactivar(p, r['id'])
    elif cambio == 'muerto':
        q.muerto = True
    elif cambio == 'retirado':
        p.personas.remove(q)
        p.personas.append(Persona('civil', q.x, q.y, q.nombre))
    elif cambio == 'red':
        p.app.enlace = object()
    elif cambio == 'mapa':
        p.mundo = next(m for m in p.mapas.values() if m is not p.mundo)
    else:
        p.j.salud = 0
    s.actualizar(.03)
    assert s.cerrada and s not in p.app.pila and getattr(p, '_escucha_seguimiento', None) is None
    assert p.mez.oyente[:2] == p.pos()
    if cambio == 'red':
        p.app.enlace = None


def test_silenciar_cierra_antes_del_siguiente_fotograma(robot):
    p, q, r = inicio(robot)
    R.abrir(p, r['id'])
    s = p.app.pila[-1]
    p.silenciar()
    assert s.cerrada and getattr(p, '_escucha_seguimiento', None) is None and p.mez.oyente[:2] == p.pos()


def test_busqueda_refresca_lista_y_contramedida_no_escucha_al_espia(robot):
    p, q, _ = inicio(robot)
    autor = Persona('civil', p.j.x, p.j.y, 'Espía presente')
    p.personas.append(autor)
    q.x, q.y = p.pos()
    r = B.plantar_npc(p, autor, q)
    assert r and not r['descubierto']
    R.menu(p)
    m = p.app.pila[-1]
    assert not any('Dispositivo ajeno' in o.texto for o in m.opciones)
    elegir(robot, 'Buscar dispositivos cercanos')
    assert r['descubierto'] and any('Dispositivo ajeno' in o.texto for o in m.opciones)
    elegir(robot, 'Dispositivo ajeno')
    acciones = p.app.pila[-1]
    elegir(robot, 'Enviar informes falsos')
    assert r['modo'] == 'falso' and not isinstance(p.app.pila[-1], R.Escucha)
    elegir(robot, 'Transmitir música')
    assert r['modo'] == 'musica'
    elegir(robot, 'Desactivar el dispositivo')
    assert r['estado'] == 'desactivado'
    # El callback conservado no encuentra otro aparato ni reactiva el retirado.
    acciones.opciones[1].accion()
    assert r['estado'] == 'desactivado' and getattr(p, '_escucha_seguimiento', None) is None


def test_interior_movil_usa_escena_real_no_frame_de_calle_y_vuelve_sin_mover_cuerpo(robot, monkeypatch):
    p, l = preparar(robot)
    q = ocupante(p, l, tipo='banda')
    q.hostil, q.activo, q.estado = False, False, 'quieto'
    externo = Persona('civil', l.x + 20, l.y, 'Calle exterior')
    p.personas.append(externo)
    s = abrir_interior(p, l)
    s.posiciones[q] = (55., 52.)
    pos, t, reloj, cuerpo = p.pos(), p.t, p.reloj, (q.x, q.y)
    with s.contexto():
        r = B.plantar_objetivo(p, q)
        edificio = B.plantar_objetivo(p, l)
    assert R._ubicacion(edificio) == 'Interior del edificio'
    def calle_prohibida(dt):
        pytest.fail('La escucha interior no debe ejecutar el fotograma de calle')
    monkeypatch.setattr(p, 'actualizar', calle_prohibida)
    robot.tecla(pygame.K_m)
    elegir(robot, 'Micrófonos y localizadores')
    elegir(robot, 'Tu micrófono: Cliente real')
    escucha = p.app.pila[-1]
    assert isinstance(escucha, R.Escucha) and escucha.escena is s
    assert p.mez.oyente[:2] == s.posiciones[q] and p.mez.mapa_acustico is s.mundo
    robot.frames(3, dt=.03)
    assert p.t == pytest.approx(t + .09) and p.reloj == pytest.approx(reloj + .045)
    assert p.pos() == pos and (q.x, q.y) == cuerpo and externo not in s.gente
    robot.tecla(pygame.K_ESCAPE)
    assert escucha.cerrada and p.mez.oyente[:2] == s.xy
    while p.app.pila[-1] is not s:
        robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    assert B.posicion(p, edificio['id']) is None
    R.abrir(p, edificio['id'])
    assert not isinstance(p.app.pila[-1], R.Escucha)
    puerta = B.plantar_objetivo(p, l)
    assert puerta and puerta['id'] != edificio['id']
    assert R._ubicacion(puerta) == 'Entrada exterior del edificio'
    assert B.posicion(p, puerta['id'])[:2] == (l.x, l.y)


def test_escucha_termina_sin_quitar_dialogo_real_que_interrumpe(robot):
    p, q, r = inicio(robot)
    R.abrir(p, r['id'])
    s = p.app.pila[-1]
    m = Menu(p.app, 'Interrupción nativa', [])
    p.app.abrir(m)
    s.actualizar(0)
    assert s.cerrada and p.app.pila[-1] is m
    assert p.mez.oyente[:2] == p.pos()


def test_pasos_y_motor_lejanos_se_emiten_por_movimiento_real_no_por_informe(robot):
    p, q, r = inicio(robot)
    q.tipo, q.hostil, q.activo, q.avisado, q.tag = 'enemigo', True, True, True, 'mision'
    q.arma, q.t_paso = 'punos', 0
    R.abrir(p, r['id'])
    pos, hp = (q.x, q.y), p.j.salud
    p.actualizar_personas(.03, entorno=False)
    assert (q.x, q.y) != pos and p.j.salud == hp
    pasos = [c for c in p.mez.canales if c.nombre == 'paso_npc']
    assert pasos and pasos[-1].xy == (q.x, q.y)
    v = p.crear_vehiculo('sedan', q.x, q.y, 0, 'trafico')
    v.vel, v.vel_obj = 0., 0.
    p.actualizar_vehiculos(.03)
    assert v.canal is not None and v.canal.nombre == v.modelo['motor']
    assert v.canal.xy == (v.x, v.y) and p.j.veh is None
    robot.tecla(pygame.K_ESCAPE)
    p.actualizar_vehiculos(.03)
    assert v.canal is None  # el oyente normal vuelve a estar demasiado lejos
