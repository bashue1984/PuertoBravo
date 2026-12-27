"""Interacción con la patrulla, entrega voluntaria y modos de conducta."""
from juego import pacifismo, placas_recuperadas as PR, suplantacion as S
from juego.entidades import Objeto, Persona
from pruebas.test_171_tanda5 import _empezar


def caso(robot, n=1):
    p = _empezar(robot, sin_policia=False, placa_policia="normal", placa_busqueda="dura")
    p.mision = None
    for i in range(n):
        o = Objeto(S.TIPO_PLACA, "Placa", *p.pos())
        o.tag = {"agente": str(i), "g": "m", "culpa": False}
        p.objetos.append(o)
        p.recoger(o)
    pl = p.sup()["placa"]
    pl["descubre"] = -1
    return p, pl


def agente(p):
    q = Persona("policia", *p.pos())
    q.estado = "quieto"
    p.personas.append(q)
    return q


def test_placas_entrega_por_el_agente_sin_cargos(robot):
    p, pl = caso(robot, 2)
    q = agente(p)
    p._sup_placa(.1)
    assert not p.j.estrellas and not p.sup_caza_activa() and pl["cantidad"] == 2
    assert p.agente_auxilia(q, .1)
    m = p.app.pila[-1]
    m.opciones[0].accion()
    assert p.app.pila[-1] is p and not p.sup_tiene_placa() and not p.j.estrellas
    assert p.j.stats["placas_devueltas"] == 2 and not PR.entregar(p, q, pl)


def test_patrulla_se_acerca_y_se_puede_aplazar(robot):
    p, pl = caso(robot)
    p._sup_placa(10)
    q = next(q for q in p.personas if q.tipo == "policia")
    antes = q.dist(*p.pos())
    assert PR.agente(p, q, .2) and q.dist(*p.pos()) < antes
    q.x, q.y = p.pos()
    assert PR.agente(p, q, .1)
    p.app.pila[-1].opciones[1].accion()
    assert not PR.agente(p, q, .1) and not p.j.estrellas and p.sup_tiene_placa()
    p.cfg["pacifismo"] = True
    assert p.sup_intro()
    p.app.pila[-1].opciones[0].accion()
    assert not p.sup_tiene_placa()


def test_no_amnistia_ni_vision_a_distancia(robot):
    p, pl = caso(robot)
    q = agente(p)
    p._directo_portatil = True
    assert not PR.agente(p, q, .1)
    p._directo_portatil = False
    p.poner_busqueda(1)
    antes = p.j.puntos_busqueda
    assert not PR.entregar(p, q, pl)
    p._sup_placa(1)
    assert p.j.puntos_busqueda == antes and not p.sup_caza_activa()


def test_abuso_no_se_lava_con_otra_placa(robot):
    p, pl = caso(robot)
    p._sup_usada()
    p.sup_coger_placa(Objeto(S.TIPO_PLACA, "Otra", *p.pos()))
    p._sup_placa(1)
    assert not PR.encontrada(p.sup()["placa"]) and p.sup_caza_activa()


def test_pacifismo_voluntario_sin_coste_ni_dano(robot):
    p, pl = caso(robot)
    q = agente(p)
    p.cfg["pacifismo"] = True
    antes = q.salud
    p.objetivo = q
    p.atacar()
    p.danar_persona(q, 9999)
    p.sup_placa_a_policia(q)
    assert q.salud == antes and not q.muerto and not p.j.estrellas and PR.encontrada(pl)
    assert not p.iniciar_mision({"pasos": [{"tipo": "robar"}]})
    assert pacifismo.mision(p, {"honrada": True, "pasos": [{"tipo": "ir"}]})
    p.cfg["pacifismo"] = False
    assert pacifismo.mision(p, {"pasos": [{"tipo": "robar"}]})
