"""Los mandos del jugador y los turnos de los corsarios son independientes."""
import pygame

from pruebas.ayudas import elegir
from pruebas.test_182_trucos import _poner
from pruebas.test_hogar_aurora import tripulacion
from pruebas.test_laboratorio_orbital import accion
from pruebas.test_rompeolas import _ciudad, _enlace


def _delta(robot, *trucos):
    p = tripulacion(robot)
    elegir(robot, "Viajar a Aurora")
    s = p.app.pila[-1]
    assert s.clave == "delta"
    p.cfg["permitir_trucos"] = True
    _poner(p, *trucos)
    return p, s


def test_sin_limite_desde_el_aterrizaje_y_al_apagarlo(robot):
    p, s = _delta(robot)
    robot.tecla(pygame.K_q)
    rival = s.patrulla[s.blanco]
    assert len(s.ruta(s.blanco)) > s.alcance("distancia")
    robot.tecla(pygame.K_SPACE)
    assert rival["salud"] == 70
    _poner(p, "alcance_mapa")
    robot.tecla(pygame.K_SPACE)
    assert rival["salud"] == 34 and s.pos == s.puntos[0]
    p.truco_alternar("alcance_mapa")
    rival["pos"] = list(s.puntos[3])
    robot.tecla(pygame.K_SPACE)
    assert rival["salud"] == 34


def test_rompeolas_solo_el_jugador_tiene_alcance_de_mapa(robot):
    p, ciudad = _ciudad(robot)
    s = _enlace(robot, ciudad)
    p.cfg["permitir_trucos"] = True
    _poner(p, "alcance_mapa", "espiritu_letal")
    p.tru()["espiritu"] = 100
    antes = {k: list(r["pos"]) for k, r in s.patrulla.items()}
    assert all(len(s.ruta(k)) > s.reglas["alcance"] for k in antes)
    robot.tecla(pygame.K_q)
    k = s.blanco
    assert s.contacto(k) in s.informe()
    robot.tecla(pygame.K_SPACE)
    assert len(s.patrulla) == 1 and s.blanco is None and k not in s.patrulla
    assert all(r["pos"] == antes[c] for c, r in s.patrulla.items())
    p.cfg["permitir_trucos"] = False
    robot.tecla(pygame.K_q)
    robot.tecla(pygame.K_SPACE)
    assert s.patrulla[s.blanco]["salud"] == 70


def test_tiempo_detenido_y_lento_sin_acumular_ataques(robot):
    p, s = _delta(robot, "velocidad_mundo")
    p.tru()["velocidad"] = 0
    rival = s.patrulla["humano"]
    rival["pos"] = [1, 0]
    robot.tecla(pygame.K_SPACE)
    assert rival["salud"] == 34 and s.d["salud"] == 100
    p.tru()["velocidad"] = 5
    for _ in range(19):
        robot.tecla(pygame.K_PERIOD)
    assert s.d["salud"] == 100
    robot.tecla(pygame.K_PERIOD)
    assert s.d["salud"] == 75
    p.tru()["velocidad"] = 500
    robot.tecla(pygame.K_PERIOD)
    assert s.d["salud"] == 50
    p.tru()["velocidad"] = 0
    p.truco_alternar("velocidad_mundo")
    robot.tecla(pygame.K_PERIOD)
    assert s.d["salud"] == 25


def test_el_traje_respeta_protecciones_y_rescate_normal(robot):
    p, s = _delta(robot, "invencible")
    s.patrulla["humano"]["pos"] = [1, 0]
    s.d["salud"] = 7
    robot.tecla(pygame.K_PERIOD)
    assert s.d["salud"] == 7
    p.truco_alternar("invencible")
    p.cfg["invulnerable"] = True
    robot.tecla(pygame.K_PERIOD)
    assert s.d["salud"] == 7
    p.cfg["invulnerable"] = False
    _poner(p, "inmortal")
    robot.tecla(pygame.K_PERIOD)
    assert s.d["salud"] == 1
    p.truco_alternar("inmortal")
    robot.tecla(pygame.K_PERIOD)
    assert s.d["salud"] == 100 and s.pos == s.puntos[0]


def test_espiritu_y_crecimiento_se_aplican_una_sola_vez(robot):
    p, s = _delta(robot, "espiritu_letal", "espiritu_vampiro", "crecer_con_bajas")
    rival = s.patrulla["humano"]
    rival.update(pos=[1, 0], salud=300)
    p.tru()["espiritu"] = 99
    robot.tecla(pygame.K_SPACE)
    assert rival["salud"] == 264 and p.truco_espiritu() == 100
    robot.tecla(pygame.K_SPACE)
    assert not s.patrulla and p.tru()["bajas"] == 1
    robot.tecla(pygame.K_SPACE)
    assert p.tru()["bajas"] == 1


def test_contacto_inmediato_sin_disparo_ni_avance_en_pausa(robot):
    p, s = _delta(robot, "eliminar_al_contacto", "velocidad_mundo", "crecer_con_bajas")
    p.tru()["velocidad"] = 0
    s.patrulla["humano"]["pos"] = [3, 0]
    robot.tecla(pygame.K_q)
    robot.tecla(pygame.K_RIGHT)
    assert s.patrulla and s.d["salud"] == 100
    robot.tecla(pygame.K_RIGHT)
    assert not s.patrulla and s.blanco is None and s.d["salud"] == 100
    assert p.tru()["bajas"] == 1


def test_baterias_del_traje_propias_y_aprendizaje(robot):
    p, s = _delta(robot, "baterias_infinitas", "poderes_compatibles")
    s.d["energia"] = 0
    robot.tecla(pygame.K_i)
    elegir(robot, "Aprender Pantalla")
    elegir(robot, "Activar Pantalla")
    assert s.d["poderes"]["turnos"]["pantalla"] > 0 and s.d["energia"] == 0
    p.truco_alternar("baterias_infinitas")
    p.app.pila[-1].refrescar(False)
    elegir(robot, "Aprender Pulso")
    assert "pulso" not in s.d["poderes"]["aprendidos"]


def test_suspension_no_adelanta_la_patrulla_con_tiempo_detenido(robot):
    p, s = _delta(robot, "velocidad_mundo")
    p.tru()["velocidad"] = 0
    rival = s.patrulla["humano"]
    comienzo = list(rival["pos"])
    s.turno("", suspendido=True)
    assert rival["pos"] == comienzo
    p.tru()["velocidad"] = 100
    s.turno("", suspendido=True)
    assert rival["pos"] != comienzo


def test_tregua_sin_bajas_aunque_el_contacto_este_guardado(robot):
    p, s = _delta(robot, "eliminar_al_contacto", "crecer_con_bajas", "alcance_mapa")
    p.cfg["pacifismo"] = True
    s.patrulla["humano"]["pos"] = [1, 0]
    robot.tecla(pygame.K_RIGHT)
    robot.tecla(pygame.K_SPACE)
    assert s.patrulla["humano"]["salud"] == 70
    robot.tecla(pygame.K_t)
    assert not s.patrulla and not s.d.get("baja") and not p.tru().get("bajas")


def test_poder_con_dominio_inicial_respeta_el_blanco_y_la_bateria(robot):
    p, ciudad = _ciudad(robot)
    s = _enlace(robot, ciudad)
    p.cfg["permitir_trucos"] = True
    _poner(p, "baterias_infinitas", "espiritu_letal", "crecer_con_bajas")
    p.tru()["espiritu"] = 100
    s.d["energia"] = 0
    robot.tecla(pygame.K_q)
    assert s.blanco == "sable"
    accion(robot, "Cataclismo de cristal")
    assert s.blanco is None and set(s.patrulla) == {"humano"} and s.d["energia"] == 0
    assert p.tru()["bajas"] == 1
    accion(robot, "Nova de vacío")
    assert not s.patrulla and p.tru()["bajas"] == 2
