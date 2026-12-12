"""Issue 143 (1.8.6): armas y heridas: dónde te dan, hemorragia y shock, silenciador que se gasta, munición especial,
armas largas a la vista, rebotes, supresión, viento y pólvora en la ropa."""
import random

from juego import config, heridas as H


def test_las_opciones():
    for k in ("heridas_zonas", "silenciador_gasta", "municion_especial", "armas_a_la_vista", "rebotes", "supresion", "viento_francotirador", "polvora_ropa"):
        assert config.POR_DEFECTO[k] is True, k
    assert config.POR_DEFECTO["hemorragia"] == "normal"


def test_una_pierna_herida_va_mas_despacio_y_el_botiquin_cura(robot):
    p = robot.nueva_partida()
    h = p.sis.heridas
    antes = p.mod_velocidad()
    H.AJ.n.update(zona_pct=100, cabeza_pct=0, brazo_pct=0, pierna_pct=100, sangra_pct=100)
    try:
        h.al_herido(20, (0, 0), random.Random(1))
    finally:
        for k in ("zona_pct", "cabeza_pct", "brazo_pct", "pierna_pct", "sangra_pct"):
            H.AJ.n[k] = H.AJ._n[k]
    assert "pierna" in p.j.heridas.zonas and p.mod_velocidad() < antes and p.j.heridas.sangra > 0
    salud = p.j.salud = 60
    h._al_tiempo(1, dt=2.0)
    assert p.j.salud < salud
    p.j.objetos["botiquin"] = 2
    h._al_tiempo(1, dt=0.1)
    p.j.objetos["botiquin"] = 1                                  # Z: se gasta uno
    h._al_tiempo(1, dt=0.1)
    assert p.j.heridas.sangra <= 0 and not p.j.heridas.zonas


def test_el_silenciador_se_gasta(robot):
    p = robot.nueva_partida()
    m = {"silenciador": True, "silenciador_usos": 2}
    a = {"nombre": "la pistola", "tipo": "fuego", "id": "pistola"}
    p.sis.heridas.al_disparar(m, a)
    p.sis.heridas.al_disparar(m, a)
    assert not m["silenciador"] and p.j.heridas.polvora > 0


def test_municion_especial(robot):
    p = robot.nueva_partida()
    p.dar_arma("pistola", 12)
    a = p.armas_d["pistola"]
    h = p.sis.heridas
    assert h.factor_persona(a) == 1.0
    p.j.objetos["mun_expansiva"] = 1
    ops = h.opciones_inventario(lambda t, f, **kw: (t, f), lambda: None)
    ops[0][1]()
    assert p.j.armas["pistola"]["municion"] == "expansiva" and h.factor_persona(a) > 1 and h.factor_alcance(a) < 1
    h.al_disparar(p.j.armas["pistola"], a)
    h.al_disparar(p.j.armas["pistola"], a)
    assert p.j.armas["pistola"]["municion"] == "normal"          # se acabó la especial
    assert h.opciones_armeria(lambda t, f, **kw: (t, f), 1.0, lambda: None)


def test_el_viento_y_la_supresion(robot):
    p = robot.nueva_partida()
    h = p.sis.heridas
    assert h.punteria_tiro({"id": "rifle"}, 200) < 0 and h.punteria_tiro({"id": "pistola"}, 200) == 0
    class E:
        pass
    e = E()
    h._suprimidos[id(e)] = p.t + 5
    assert h.supresion(e) < 1


def test_la_polvora_cuenta_al_detenerte_y_la_ducha_la_quita(robot):
    p = robot.nueva_partida()
    h = p.sis.heridas
    h.al_disparar({}, {"tipo": "fuego", "id": "pistola"})
    assert "pólvora" in h.estado_txt()
    p.j.suciedad = 0.0
    h._al_tiempo(1, dt=0.1)
    assert not h.polvora_en_detencion()


def test_la_aturdidora_se_vende_con_su_opcion(robot):
    p = robot.nueva_partida()
    a = p.armas_d["pistola_aturdidora"]
    from juego import defensa
    assert defensa.es_defensa(a) and "dardos" in defensa.frase(a, "frases_rocia", nombre="X")
    assert "gas pimienta" in defensa.frase(p.armas_d["gas_pimienta"], "frases_rocia", nombre="X")


def test_un_rehen_y_un_remate(robot):
    from juego.entidades import Persona
    p = robot.nueva_partida()
    cm = p.sis.combate_mas
    p.dar_arma("pistola", 12)
    p.j.arma = "pistola"
    p.j.estrellas = 2
    x, y = p.pos()
    q = Persona("civil", x + 1, y, "Una vecina")
    p.personas.append(q)
    assert cm.intro() and cm.rehen is q and q.rehen
    assert cm.velocidad() < 1
    class Poli:
        tipo = "policia"
    assert cm.punteria_policia(Poli()) < 1
    cm._al_tiempo(1, dt=0.1)
    assert q.dist(*p.pos()) < 1
    assert cm.intro() and cm.rehen is None and not q.rehen
    q.salud = 5
    assert cm.remate(q) >= 1
