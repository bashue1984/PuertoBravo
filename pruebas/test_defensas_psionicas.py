"""Las defensas siguen al objetivo local y solo gastan cargas contra impactos reales."""
import json

import pygame
import pytest

from juego import blancos_magia, ciclo_vida as C, defensas_psionicas as DP, estado_infancia
from juego import grimorio_marli, magia, objetivos_area, psionica, seleccion_robo, senderos
from juego.entidades import Persona
from pruebas import test_combate_interiores as interiores, test_prision_prologo as prologo
from pruebas.test_comunidades import elegir, fila
from pruebas.test_cubiertas import preparar as transporte
from pruebas.test_paseo_cubierta import _autobus_fuga
from pruebas.test_plano_prision import _adulto
from pruebas.test_nucleo_leal import partida, miembro, persona, _poner


def _partida(robot):
    p = partida(robot, pacifismo=False, invulnerable=False)
    p.j.x, p.j.y = 100., 90.
    p.j.blindaje = 0
    return p


def test_dos_evasiones_luego_tres_escudos_del_jugador(robot):
    p = _partida(robot)
    j = p.j
    assert DP.aplicar(p, j, "pantalla", 8, 3)
    assert DP.aplicar(p, j, "senda", 1, 2)
    assert not DP.aplicar(p, j, "pantalla", 50, 50)
    antes = j.salud
    robot.frames(4)
    assert DP.restantes(p, j, "senda") == 2
    for n in (1, 0):
        p.danar_jugador(1000, None)
        assert j.salud == antes
        assert DP.restantes(p, j, "senda") == n and DP.restantes(p, j, "pantalla") == 3
    for n in (2, 1, 0):
        p.danar_jugador(3, None)
        assert j.salud == antes and DP.restantes(p, j, "pantalla") == n
    p.danar_jugador(3, None)
    assert j.salud < antes
    assert DP.aplicar(p, j, "senda", 1, 1)


def test_persona_en_ambos_caminos_de_dano_y_sin_confundir_homonimos(robot):
    p = _partida(robot)
    q, otra, autor = persona(p), persona(p), persona(p)
    antes = q.salud
    assert DP.aplicar(p, q, "pantalla", 8, 2)
    p.herir_por_otro(otra, 10, autor)
    assert otra.salud == antes - 10 and DP.restantes(p, q, "pantalla") == 2
    p.herir_por_otro(q, 10, autor)
    assert q.salud == antes - 2 and DP.restantes(p, q, "pantalla") == 1
    p.danar_persona(q, 6)
    assert q.salud == antes - 2 and DP.restantes(p, q, "pantalla") == 0
    assert DP.aplicar(p, q, "senda", 1, 1)
    p.danar_persona(q, 1000)
    assert not q.muerto and q.salud == antes - 2
    p.danar_persona(q, 5)
    assert q.salud == antes - 7


def test_vehiculos_separados_y_al_volante(robot):
    p = _partida(robot)
    v = p.crear_vehiculo("utilitario", 102, 90, 0)
    otro = p.crear_vehiculo("utilitario", 109, 90, 0)
    antes = v.salud
    assert DP.aplicar(p, v, "pantalla", 8, 2) and DP.aplicar(p, v, "senda", 1, 1)
    p.danar_vehiculo(otro, 10)
    p.danar_vehiculo(v, 1000)
    assert otro.salud == antes - 10 and v.salud == antes and v.ardiendo < 0
    p.danar_vehiculo(v, 10)
    assert v.salud == antes - 2
    p._subir(v, False)
    assert p.j.veh is v
    p.danar_vehiculo(v, 2)
    assert v.salud == antes - 2 and DP.restantes(p, v, "pantalla") == 0
    p.danar_vehiculo(v, 10)
    assert v.salud < antes - 2


def test_el_helicoptero_no_gasta_evasion_por_un_rebote(robot):
    p = _partida(robot)
    p._heli_llega()
    v = p.heli["veh"]
    antes = v.salud
    assert DP.aplicar(p, v, "senda", 1, 1)
    p.danar_vehiculo(v, 1)
    assert DP.restantes(p, v, "senda") == 1
    p.danar_vehiculo(v, 50)
    assert v.salud == antes and DP.restantes(p, v, "senda") == 0
    p.danar_vehiculo(v, 50)
    assert v.salud == antes - 50


def test_no_cobra_si_el_golpe_ya_estaba_bloqueado(robot):
    p = _partida(robot)
    aliada = persona(p, tipo="aliado")
    amiga = miembro(p)
    v = p.crear_vehiculo("utilitario", 102, 90, 0)
    p._subir(v, False)
    for q in (p.j, amiga, v, aliada):
        assert DP.aplicar(p, q, "senda", 1, 2)
    p.cfg["fuego_amigo"] = False
    p.danar_persona(aliada, 20)
    p.danar_persona(amiga, 20)
    p.danar_jugador(0, None)
    p.danar_vehiculo(v, 0)
    _poner(p, "invencible", "vehiculo_indestructible")
    p.danar_jugador(50, None)
    p.danar_vehiculo(v, 50)
    p.herir_por_otro(amiga, 20, aliada)
    for q in (p.j, amiga, v, aliada):
        assert DP.restantes(p, q, "senda") == 2
    p.cfg["fuego_amigo"] = True
    p.danar_persona(aliada, 20)
    assert DP.restantes(p, aliada, "senda") == 1


def test_descarta_la_escena_sin_incluir_cargas_al_guardar(robot):
    p = _partida(robot)
    q = persona(p)
    assert DP.aplicar(p, q, "senda", 1, 2) and DP.aplicar(p, p.j, "senda", 1, 2)
    guardado = json.loads(json.dumps(p.a_dict()))
    assert DP.restantes(p, p.j, "senda") == 2
    p.eventos.emitir("antes_cambiar_mapa")
    assert DP.restantes(p, p.j, "senda") == 0 and DP.restantes(p, q, "senda") == 0
    assert DP.aplicar(p, p.j, "pantalla", 8, 3)
    p.app.empezar_partida(guardado)
    nueva = p.app.partida
    assert DP.restantes(nueva, nueva.j, "senda") == 0 and DP.restantes(nueva, nueva.j, "pantalla") == 0
    assert not DP.aplicar(nueva, q, "pantalla", 8, 3)


def test_rechaza_cadaver_objetivo_ausente_red_y_datos_invalidos(robot):
    p = _partida(robot)
    ausente = Persona("civil", *p.pos())
    muerto, remoto, dentro = persona(p), persona(p), persona(p)
    muerto.muerto, remoto.id_red = True, "otro"
    dentro._visita_local = "dentro"
    v = p.crear_vehiculo("sedan", 101, 90, 0)
    v.ardiendo = 2.
    for q in (None, ausente, muerto, remoto, dentro, v):
        assert not DP.aplicar(p, q, "senda", 1, 1)
    for args in (("otro", 1, 1), ("senda", True, 1), ("senda", 1, 0), ("pantalla", 8, float("nan"))):
        assert not DP.aplicar(p, p.j, *args)
    p.en_servidor = True
    assert not DP.aplicar(p, p.j, "senda", 1, 1)
    p.en_servidor = False
    assert DP.aplicar(p, p.j, "senda", 1, 1)
    p.en_servidor = True
    assert DP.absorber(p, p.j, 5) == 5
    p.en_servidor = False
    assert DP.restantes(p, p.j, "senda") == 1


@pytest.mark.parametrize("lugar", ["local", "prision", "vehiculo", "fuga"])
def test_solo_la_sala_activa_protege_al_jugador_y_al_ocupante(robot, lugar):
    if lugar == "local":
        p, l = interiores.preparar(robot)
        q = interiores.ocupante(p, l)
        s = interiores.abrir(p, l)
    elif lugar == "prision":
        p, s = _adulto(robot)
        q = next(o for o in s.gente if o.prision_guardia)
    elif lugar == "vehiculo":
        from juego import pasaje
        p, v = transporte(robot, "autobus")
        s = pasaje.abrir(p, "autobus", v.nombre, vehiculo=v)
        q = s.gente[-1]
    else:
        p, _, s = _autobus_fuga(robot)
        q = s.gente[-1]
    p.cfg["invulnerable"] = p.cfg["pacifismo"] = False
    calle = Persona("civil", *p.pos())
    p.personas.append(calle)
    assert DP.sala_vigente(p, s)
    assert not DP.aplicar(p, calle, "senda", 1, 1)
    antes = p.j.salud, q.salud
    with s.contexto():
        assert not DP.aplicar(p, calle, "senda", 1, 1)
        assert DP.aplicar(p, p.j, "senda", 1, 1)
        assert DP.aplicar(p, q, "pantalla", 8, 2)
    with s.contexto():
        p.danar_jugador(12, None)
        p.danar_persona(q, 5)
        assert (p.j.salud, q.salud) == antes
        assert DP.restantes(p, p.j, "senda") == 0 and DP.restantes(p, q, "pantalla") == 1
        p.herir_por_otro(q, 10, None)
        assert q.salud == antes[1] - 2
        assert not DP.restantes(p, q, "pantalla")
    assert calle in p.personas and not DP.aplicar(p, q, "pantalla", 8, 2)


def _poderes(p):
    p.cfg["epoca_magia"] = p.cfg["epoca_orbita"] = True
    p.cfg["invulnerable"] = p.cfg["pacifismo"] = False
    p.j.foco = 100
    C.cuerpo(p)["magia"] = dict(v=1, oficio="mago", hechizos=[], dominio={}, libro_marli=True)


def _inventario(robot, nombre):
    robot.tecla(pygame.K_i)
    elegir(robot, "Armas")
    elegir(robot, "Hechizos")
    elegir(robot, nombre)


def test_prologo_adulto_lee_el_libro_y_lanza_sutura_en_su_modulo(robot):
    p, s = prologo.entrar(robot)
    _poderes(p)
    assert estado_infancia.prision_jugable(p) and C.edad(p) == 18
    assert not senderos.permiso(p, "epoca_magia", libre=False)()
    assert not senderos.permiso(p, "epoca_magia", prision_adulta=True)()
    assert not psionica.opcion(p, estudio=True)
    _inventario(robot, "Grimorio de Marli")
    elegir(robot, "Leer el grimorio")
    assert magia.SUTURA in magia.aprendidos(p) and magia.RAYO in magia.aprendidos(p)
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, magia.ficha(p, magia.SUTURA)["nombre"])
    assert p.j.arma == magia.SUTURA and p.app.pila[-1] is s
    p.j.salud = 25
    robot.tecla(pygame.K_SPACE)
    assert p.j.salud > 25 and magia.dominio(p, magia.SUTURA) == 10


def test_prologo_rayo_con_trucos_sin_libro_y_seleccion_de_tabulador(robot):
    p, s = prologo.entrar(robot)
    p.cfg["epoca_magia"] = p.cfg["permitir_trucos"] = True
    p.cfg["pacifismo"] = False
    p.j.foco = 100
    assert not magia.aprendidos(p)
    _poner(p, "todos_hechizos", "legado_epocas")
    guardia = next(q for q in s.gente if q.prision_guardia)
    s.filtro_recinto = "personas"
    s.posiciones[guardia] = s.xy
    robot.tecla(pygame.K_TAB)
    with s.contexto():
        assert seleccion_robo.obtener_seleccion(p) is guardia
    _inventario(robot, magia.ficha(p, magia.RAYO)["nombre"])
    assert p.j.arma == magia.RAYO and p.app.pila[-1] is s
    robot.tecla(pygame.K_SPACE)
    assert guardia.muerto and p.j.foco < 100


def test_prologo_senda_defiende_en_la_primera_condena_y_caduca_al_acelerar(robot):
    p, s = prologo.entrar(robot)
    _poderes(p)
    _inventario(robot, "Psiónica")
    elegir(robot, "Aprender Senda")
    elegir(robot, "Activar Senda")
    with s.contexto():
        assert DP.restantes(p, p.j, "senda") == 2
        antes = p.j.salud
        p.danar_jugador(8, None)
        assert p.j.salud == antes and DP.restantes(p, p.j, "senda") == 1
    accion, foco = fila(p, "Aprender Pantalla").accion, p.j.foco
    p.j.infancia.datos["prision_rapida"] = True
    accion()
    assert p.j.foco == foco
    with s.contexto():
        _sin_poderes(p)
    p.j.infancia.datos["prision_rapida"] = False
    C.cuerpo(p)["edad_dias"] = 17 * C.ANIO
    with s.contexto():
        _sin_poderes(p)


def test_prologo_pulso_solo_con_blanco_valido_y_sin_pacifismo(robot):
    p, s = prologo.entrar(robot)
    _poderes(p)
    p.cfg["permitir_trucos"] = True
    _poner(p, "proteger_presos")
    guardia = next(q for q in s.gente if q.prision_guardia)
    preso = next(q for q in s.gente if not q.prision_guardia)
    antes = guardia.salud, preso.salud
    s.posiciones[guardia], s.posiciones[preso] = (s.xy[0] + 1, s.xy[1]), s.xy
    assert not objetivos_area.permitido(p, prision_adulta=True)
    with s.contexto():
        assert not objetivos_area.permitido(p) and objetivos_area.permitido(p, prision_adulta=True)
        seleccion_robo.anotar(p, preso, "tab")
        assert blancos_magia.objetivo(p, 30., ofensivo=True) is None
        seleccion_robo.anotar(p, guardia, "tab")
        p.cfg["pacifismo"] = True
        assert blancos_magia.objetivo(p, 30., ofensivo=True) is None
        p.cfg["pacifismo"] = False
        assert blancos_magia.objetivo(p, 30., ofensivo=True) is guardia
    _inventario(robot, "Psiónica")
    elegir(robot, "Aprender Pulso")
    elegir(robot, "Activar Pulso")
    assert guardia.salud < antes[0] and preso.salud == antes[1]


def _sin_poderes(p):
    assert not senderos.permiso(p, "epoca_magia", libre=False, prision_adulta=True)()
    assert not objetivos_area.permitido(p, prision_adulta=True)
    assert not magia._libre(p) and not grimorio_marli.opcion(p)
    assert not psionica.opcion(p) and not DP.aplicar(p, p.j, "pantalla", 8, 3)


def test_prologo_sin_poderes_en_infancia_transicion_o_sin_recinto(robot):
    p = prologo.preparar(robot)
    _poderes(p)
    for fase, edad in (("infancia", 17), ("transicion", 18), ("prision", 18)):
        p.j.infancia.datos["fase"] = fase
        C.cuerpo(p)["edad_dias"] = edad * C.ANIO
        _sin_poderes(p)
