"""La misma oleada entra en el recinto sin crear vecinos, clientes ni presos."""
import pygame

from juego import gente, justicia_npc, recoleccion_cuerpos as cuerpos
from pruebas.test_182_trucos import _enemigo, _poner
from pruebas.test_combate_interiores import abrir, ocupante, preparar
from pruebas.test_plano_prision import _adulto


def _provocar(p):
    p.cfg["guerra_mundial"] = True
    p.cfg["pacifismo"] = False
    q = _enemigo(p, *p.pos(), tipo="banda")
    q.banda = gente.nombres_bandas()[0]
    p.sis.guerra_mundial.golpe(q)
    p.sis.guerra_mundial.golpe(q)


def test_misma_oleada_y_mismas_heridas_dentro_y_fuera(robot):
    p, l = preparar(robot)
    cliente = ocupante(p, l, "civil")
    _provocar(p)
    guerra = p.sis.guerra_mundial
    guerra.paso(.05)
    antes = [q for q in p.personas if q.tag == "guerra_mundial"]
    assert antes
    antes[0].salud -= 1
    salud = antes[0].salud
    s = abrir(p, l)
    robot.frames(2, dt=.05)
    assert set(s.perseguidores) == set(antes) == set(guerra.perseguidores(s))
    assert cliente in s.gente and cliente in p.personas
    assert not set(antes).intersection(p.personas)
    with s.contexto():
        for q in antes:
            assert p.personas.count(q) == 1 and q not in s.gente and q not in s.visitantes
            assert q.mapa == s.mundo.id and s.mundo.transitable(q.x, q.y)
        assert antes[0].salud == salud
        antes[0].salud -= 1
    robot.tecla(pygame.K_ESCAPE, pygame.KMOD_SHIFT)
    assert not s.perseguidores and not set(antes).intersection(s.posiciones)
    guerra.paso(.05)
    assert all(p.personas.count(q) == 1 and q.mapa == p.mundo.id for q in antes)
    assert antes[0].salud == salud - 1


def test_oleada_interior_no_se_lleva_a_los_caidos(robot):
    p, l = preparar(robot)
    _provocar(p)
    s = abrir(p, l)
    robot.frames(1, dt=.05)
    caidos = list(s.perseguidores)
    assert caidos
    with s.contexto():
        for q in caidos:
            p.herir_por_otro(q, q.salud + 1000, None)
            assert q.muerto
    robot.frames(2, dt=.05)
    vivos = p.sis.guerra_mundial.perseguidores(s)
    assert vivos and not set(vivos).intersection(caidos)
    with s.contexto():
        assert set(caidos).issubset(cuerpos.actores(p))
        assert all(p.personas.count(q) == 1 for q in caidos + vivos)
    robot.tecla(pygame.K_ESCAPE, pygame.KMOD_SHIFT)
    p.sis.guerra_mundial.paso(.05)
    assert not set(caidos).intersection(p.personas)
    s = abrir(p, l)
    robot.frames(1, dt=.05)
    with s.contexto():
        assert not set(caidos).intersection(p.personas)
        assert all(p.personas.count(q) == 1 for q in vivos)


def test_perseguidores_no_se_inscriben_como_presos_y_se_pueden_fijar(robot):
    p, s = _adulto(robot)
    p.cfg["permitir_trucos"] = True
    _poner(p, "teletransporte_u")
    registro = set(s.a_dict()["presos"])
    _provocar(p)
    robot.frames(1, dt=.05)
    assert s.perseguidores and set(s.a_dict()["presos"]) == registro
    assert not set(s.perseguidores).intersection(s.gente)
    robot.tecla(pygame.K_q)
    assert s.objetivo in s.perseguidores
    robot.tecla(pygame.K_BACKQUOTE)
    assert s.xy == s.posiciones[s.objetivo]
    assert p.jus_preso() is s.ingreso


def test_cancelar_en_el_recinto_retira_solo_a_los_perseguidores(robot):
    p, l = preparar(robot)
    cliente = ocupante(p, l, "civil")
    _provocar(p)
    s = abrir(p, l)
    robot.frames(1, dt=.05)
    grupo = list(s.perseguidores)
    s.objetivo = grupo[0]
    p.cfg["guerra_mundial"] = False
    robot.frames(1, dt=.05)
    assert not s.perseguidores and not set(grupo).intersection(s.posiciones)
    assert s.objetivo is None
    with s.contexto():
        assert cliente in p.personas and not set(grupo).intersection(p.personas)
    robot.tecla(pygame.K_ESCAPE, pygame.KMOD_SHIFT)
    p.sis.guerra_mundial.paso(.05)
    assert cliente in p.personas and not set(grupo).intersection(p.personas)


def test_una_oleada_rodea_el_muro_del_patio_y_respeta_el_sigilo(robot):
    p, s = _adulto(robot)
    p.cfg["calle_ausencia"] = "no"  # Las visitas normales no llevan la persecución de la banda.
    p.cfg["invulnerable"] = True
    _provocar(p)
    s.ronda = False
    s.actualizar(.05)
    q = s.perseguidores[0]
    for otro in s.perseguidores[1:]:
        otro.ko = 60.
    s.xy = (37., 62.)
    s.posiciones[q] = (37., 51.)
    q.arma, q.t_disparo, q.ha_resistido = "pistola", 0., False
    with s.contexto():
        p.j.equipo_especial = {"traje_sigilo": {"puesto": True, "minutos": 120}}
        for _ in range(10):
            p.actualizar_personas(.05, entorno=False)
        assert (q.x, q.y) == (37., 51.) and not q.ha_resistido
        p.j.equipo_especial["traje_sigilo"]["puesto"] = False
        assert not justicia_npc.linea_visible(p, q, p.j)
        for _ in range(240):
            p.actualizar_personas(.05, entorno=False)
            assert s.mundo.transitable(q.x, q.y)
            if q.ha_resistido:
                break
            if not justicia_npc.linea_visible(p, q, p.j):
                assert q.t_disparo == 0.
        assert q.ha_resistido and q.x > 40 and justicia_npc.linea_visible(p, q, p.j)
