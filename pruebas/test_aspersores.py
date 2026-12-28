"""Los útiles del campo, sus depósitos y el uso deliberado contra alguien."""
import pygame
import pytest

from ayudas import elegir
from juego import defensa, seleccion_robo
from juego.combate import ficha_arma
from juego.entidades import Persona
from pruebas.test_campo_cultivos import _campo, _cooperativa, _cultivo, _granja, _partida
from pruebas.test_182_trucos import _partida as calle, _poner, _enemigo


ABONO = "esparcidor_estiercol"
RIEGO = "pulverizador_orina"


def test_comprar_ambos_y_cuidar_la_parcela_no_toca_a_nadie(robot):
    p = _partida(robot, pacifismo=True)
    assert p.parcela_alquilar(_campo())
    p.parcela_sembrar(_cultivo("tomate"))
    b = p.parcela()
    b.update(salud=94., hierba=20.)
    q = _enemigo(p, *p.pos())
    seleccion_robo.anotar(p, q, "q")
    antes = p.j.dinero
    _cooperativa(p)
    elegir(robot, "Comprar Esparcidor")
    elegir(robot, "Comprar Pulverizador")
    assert p.j.dinero == antes - 570
    elegir(robot, "Tu parcela")
    elegir(robot, "Usar Esparcidor")
    elegir(robot, "Usar Pulverizador")
    assert b["salud"] == 100 and b["hierba"] == 0
    elegir(robot, "Usar Esparcidor")
    elegir(robot, "Usar Pulverizador")
    assert all(p.j.armas[i]["cargador"] == 11 for i in (ABONO, RIEGO))
    assert q.salud == 60 and not getattr(q, "suciedad", 0)
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Recargar Esparcidor")
    assert p.j.dinero == antes - 600 and p.j.armas[ABONO]["cargador"] == 12


def test_huerto_cuida_solo_bancales_sembrados_y_no_sin_carga(robot):
    p = _partida(robot)
    _granja(p)
    p.dar_arma(ABONO)
    p.dar_arma(RIEGO)
    p.j.armas[RIEGO]["cargador"] = 0
    _cooperativa(p)
    elegir(robot, "Tu granja")
    elegir(robot, "El huerto")
    elegir(robot, "Bancal 1")
    elegir(robot, "lechugas")
    b = p.sis.huerto.bancales()[0]
    b.update(salud=60., hierba=60.)
    elegir(robot, "Usar Esparcidor")
    elegir(robot, "Usar Pulverizador")
    assert b["salud"] == 72 and b["hierba"] == 60
    assert p.j.armas[RIEGO]["cargador"] == 0
    assert all("salud" not in otro for otro in p.sis.huerto.bancales()[1:])


@pytest.mark.parametrize("ident", [ABONO, RIEGO])
def test_truco_y_uso_contra_quien_ataca_sin_herir_ni_denunciar(robot, ident, monkeypatch):
    p = calle(robot)
    _poner(p, "municion_infinita")
    p.truco_hacer("todas_las_armas")
    p.tru()["espiritu"] = 100
    assert ident in p.j.armas and not defensa.es_defensa(p.armas_d[ident])
    assert "pimienta" not in ficha_arma(p.armas_d[ident]) and "cooperativa" in ficha_arma(p.armas_d[ident])
    p.elegir_arma(ident)
    q = _enemigo(p, *p.pos())
    monkeypatch.setattr(p, "delito", lambda *a, **kw: pytest.fail("No cometió ningún delito"))
    p.j.armas[ident]["cargador"] = 0
    robot.tecla(pygame.K_q)
    assert seleccion_robo.obtener_seleccion(p) is q
    robot.tecla(pygame.K_SPACE)
    assert q.salud == 60 and not q.muerto and q.suciedad == 60
    assert "¡" in robot.dicho()
    assert p.j.armas[ident]["cargador"] == 12


def test_solo_el_vecino_elegido_puede_recibir_la_descarga(robot, monkeypatch):
    p = calle(robot)
    p.dar_arma(RIEGO)
    q = Persona("civil", *p.pos(), "Vecina")
    otro = Persona("civil", *p.pos(), "Vecino")
    p.personas.extend([q, otro])
    salud = q.salud
    denuncias = []
    monkeypatch.setattr(p, "delito", lambda *a, **kw: denuncias.append(kw["victima"]))
    p.objetivo = q                          # selección automática, sin pulsar Q, Tab o B
    p.atacar()
    seleccion_robo.anotar(p, q, "q")
    p.cfg["pacifismo"] = True
    p.j.t_ataque = 0
    p.atacar()
    p.cfg["pacifismo"] = False
    q.x += 10
    p.j.t_ataque = 0
    p.atacar()
    assert p.j.armas[RIEGO]["cargador"] == 12 and not denuncias
    q.x -= 10
    p.j.t_ataque = 0
    p.atacar()
    assert q.salud == salud and q.suciedad == 60 and q.provocado
    assert not getattr(otro, "suciedad", 0) and denuncias == [q]
    assert p.j.armas[RIEGO]["cargador"] == 11


def test_al_cargar_no_se_vuelven_espray_y_una_recarga_de_truco_llena_ambos(robot):
    p = calle(robot)
    for ident in (ABONO, RIEGO):
        p.dar_arma(ident)
        p.j.armas[ident]["cargador"] = 3
    robot.app.empezar_partida(p.a_dict())
    p = robot.app.partida
    assert p.j.arma == RIEGO and p.espray() is None
    assert all(p.j.armas[i]["cargador"] == 3 and p.orden_armas.count(i) == 1 for i in (ABONO, RIEGO))
    p.truco_hacer("llenar_municion")
    assert all(p.j.armas[i]["cargador"] == 12 for i in (ABONO, RIEGO))


def test_una_persona_no_disponible_y_una_accion_ajena_no_causan_delito(robot, monkeypatch):
    p = calle(robot)
    p.dar_arma(ABONO)
    q = Persona("civil", *p.pos(), "Vecina")
    p.personas.append(q)
    seleccion_robo.anotar(p, q, "q")
    monkeypatch.setattr(p, "delito", lambda *a, **kw: pytest.fail("No ha disparado el jugador"))
    p._cm_autor_npc = _enemigo(p, *p.pos())
    p.atacar()
    p._cm_autor_npc = None
    p.personas.remove(q)
    p.j.t_ataque = 0
    p.atacar()
    assert p.j.armas[ABONO]["cargador"] == 12 and not getattr(q, "suciedad", 0)


def test_el_agente_recibe_aviso_solo_si_le_rocias_y_no_si_falta_carga(robot):
    p = calle(robot, sin_policia=False)
    p.dar_arma(ABONO)
    agente = Persona("policia", *p.pos(), "Agente")
    p.personas.append(agente)
    seleccion_robo.anotar(p, agente, "q")
    antes = agente.salud
    p.j.armas[ABONO]["cargador"] = 0
    p.atacar()
    assert p.j.puntos_busqueda == 0 and not getattr(agente, "provocado", False)
    p.j.armas[ABONO]["cargador"] = 1
    p.j.t_ataque = 0
    p.atacar()
    assert agente.salud == antes and not getattr(agente, "t_gas", 0) and agente.provocado
    assert p.j.puntos_busqueda > 0


def test_el_alcance_de_mapa_no_anula_la_proteccion_de_aliados(robot):
    p = calle(robot)
    _poner(p, "alcance_mapa")
    p.dar_arma(RIEGO)
    x, y = p.pos()
    q = _enemigo(p, x + 50, y)
    amigo = Persona("aliado", x, y, "Colega")
    p.personas.append(amigo)
    seleccion_robo.anotar(p, amigo, "q")
    p.atacar()
    assert not getattr(amigo, "suciedad", 0) and p.j.armas[RIEGO]["cargador"] == 12
    seleccion_robo.anotar(p, q, "q")
    p.j.t_ataque = 0
    p.atacar()
    assert q.suciedad == 60 and p.j.armas[RIEGO]["cargador"] == 11


def test_una_fila_de_compra_ya_cerrada_o_sin_fondos_no_te_vende_nada(robot):
    p = _partida(robot)
    p.j.dinero = 0
    menu = _cooperativa(p)
    comprar = next(o for o in menu.opciones if o.texto.startswith("Comprar Esparcidor"))
    elegir(robot, "Comprar Esparcidor")
    assert ABONO not in p.j.armas and p.j.dinero == 0
    robot.tecla(pygame.K_ESCAPE)
    p.j.dinero = 900
    comprar.accion()
    assert ABONO not in p.j.armas and p.j.dinero == 900


def test_el_esparcidor_recupera_la_calidad_de_la_tierra_labrada(robot):
    p = _partida(robot)
    assert p.parcela_alquilar(_campo())
    p.parcela()["labrada"] = True
    p.parcela_sembrar(_cultivo("tomate"))
    b = p.parcela()
    maximo = b["salud"]
    assert maximo > 100
    b["salud"] -= 1
    p.dar_arma(ABONO)
    _cooperativa(p)
    elegir(robot, "Tu parcela")
    elegir(robot, "Usar Esparcidor")
    assert b["salud"] == maximo and p.j.armas[ABONO]["cargador"] == 11
