"""Mismo ritmo de vida. Las decisiones de cada persona tienen su propio autor."""
import json

import pygame
import pytest

from ayudas import elegir
from juego import bano, inventario, necesidades_npc as N, seleccion_robo
from juego.entidades import Persona
from pruebas.test_182_trucos import _poner
from pruebas.test_necesidades_npc import _base, _persona


def _mundo(robot, modo="realista"):
    p = _base(robot)
    p.cfg["ir_al_bano"] = modo
    p.cfg["ritmo_necesidades"] = "realista"
    p.reloj = 12 * 60
    p.j.hambre = p.j.sed = p.j.sueno = p.j.suciedad = p.j.bano.ganas = 0
    return p


@pytest.mark.parametrize("ritmo", ["realista", "suave", "muy_suave"])
def test_ritmo_clima_y_necesidades_compartidos(robot, ritmo, monkeypatch):
    p = _mundo(robot)
    p.cfg["ritmo_necesidades"] = ritmo
    monkeypatch.setattr(p, "cl_sed", lambda: 1.25)
    personas = [_persona(p, tipo=t) for t in ("civil", "policia", "enemigo", "aliado")]
    p.pasar_necesidades(60)
    N.avanzar(p, 60)
    for q in personas:
        for campo in ("hambre", "sed", "sueno", "suciedad"):
            assert getattr(q, campo) == pytest.approx(getattr(p.j, campo))
        assert q.ganas_bano == pytest.approx(p.j.bano.ganas) and q.ganas_bano > 0


def test_trucos_solo_del_jugador_y_accidente_sin_delito(robot):
    p = _mundo(robot)
    _poner(p, "sin_necesidades", "sin_suciedad", "sin_bano")
    q = _persona(p)
    q.ganas_bano = 99.9
    p.pasar_necesidades(5)
    N.avanzar(p, 5)
    assert q.ganas_bano == 0 and q.suciedad == 100 and q.hambre > 0
    assert p.j.bano.ganas == p.j.hambre == p.j.suciedad == p.j.puntos_busqueda == 0
    assert not getattr(q, "provocado", False) and not q.hostil


def test_sin_apuros_no_hay_accidente_y_no_apaga_para_todos(robot):
    p = _mundo(robot, "sin_apuros")
    q = _persona(p)
    q.ganas_bano = p.j.bano.ganas = 99
    N.avanzar(p, 12)
    p.pasar_necesidades(12)
    assert q.ganas_bano == p.j.bano.ganas == 100 and q.suciedad < 5
    d = json.loads(json.dumps(N.guardar_persona(q)))
    q2 = Persona("civil", *p.pos())
    N.cargar_persona(q2, d)
    assert q2.ganas_bano == 100
    p.cfg["ir_al_bano"] = "no"
    assert not N._planear(p, q)
    inventario.abrir(p)
    elegir(robot, "Baños")
    elegir(robot, "Hacer tus necesidades aquí")
    assert p.j.bano.ganas == 100 and not p.j.stats.get("banos") and not p.j.puntos_busqueda
    assert not any(s["id"] == "apuro_bano" for s in p.sucesos_posibles())


def test_bano_portatil_gratis_para_ambos_y_guardado(robot):
    from juego import servicios_calle as SC
    p = _mundo(robot)
    l = SC.cerca(p)
    assert l is not None
    p.j.x, p.j.y = l.x, l.y
    p.j.bano.ganas = 80
    antes = p.j.dinero
    inventario.abrir(p)
    elegir(robot, "Baños")
    elegir(robot, "Usar el baño portátil")
    assert p.j.bano.ganas == 0 and p.j.dinero == antes and not p.j.puntos_busqueda
    q = _persona(p, lugar=l, dinero=0)
    q.ganas_bano = 80
    N._preparar(p, q)
    assert N._planear(p, q, destino=l.id)
    assert N._entrar(p, q)
    assert q.necesidades_npc["pagado"] == 0
    N.avanzar(p, bano.AJ("minutos"))
    assert q.ganas_bano == 0 and q.tr_bolsillo["dinero"] == 0


def test_bebe_y_paga_sin_usar_el_dinero_ni_la_propiedad_del_jugador(robot):
    p = _mundo(robot)
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "bar" and N._abierto(p, l))
    q = _persona(p, lugar=l, dinero=100)
    N._preparar(p, q)
    q.sed = 50
    q.necesidades_npc = {"oferta": {"accion": "fuente", "sed": 30}}
    N._terminar(p, q)
    assert q.ganas_bano == pytest.approx(30 * bano.AJ("beber_suma") / 100)
    q.ganas_bano = 80
    antes = p.j.dinero
    p.j.propiedades.append(l.id)
    assert N._planear(p, q, destino=l.id) and N._entrar(p, q)
    assert q.dinero == 100 - p.sis.bano.precio(l, jugador=False) < 100 and p.j.dinero == antes


@pytest.mark.parametrize("testigo", [True, False])
def test_calle_solo_hay_infraccion_si_se_ve(robot, testigo, monkeypatch):
    p = _mundo(robot)
    p.j.bano.ganas = 70
    denuncias = []
    monkeypatch.setattr(p, "delito", lambda *a, **kw: denuncias.append((a, kw)))
    monkeypatch.setattr(p, "vg_te_ve", lambda x, y: False)
    if testigo:
        _persona(p, tipo="policia")
    inventario.abrir(p)
    elegir(robot, "Baños")
    elegir(robot, "Hacer tus necesidades aquí")
    assert p.j.bano.ganas == 0 and len(denuncias) == int(testigo)


def test_acoso_explicito_solo_a_quien_eliges_y_sin_dano(robot, monkeypatch):
    p = _mundo(robot)
    q, otro = _persona(p), _persona(p)
    q.suciedad = otro.suciedad = 0
    p.j.bano.ganas = 80
    seleccion_robo.anotar(p, q, "q")
    denuncias = []
    monkeypatch.setattr(p, "delito", lambda *a, **kw: denuncias.append(kw))
    antes = q.salud
    inventario.abrir(p)
    elegir(robot, "Baños")
    elegir(robot, "Dirigir la acción")
    assert len(denuncias) == 1 and denuncias[0]["victima"] is q
    # Pasan cinco minutos para todos. Solo la persona señalada recibe los 20 puntos adicionales.
    assert q.salud == antes and q.suciedad == pytest.approx(otro.suciedad + 20)
    assert otro.suciedad == pytest.approx(p.j.suciedad) and not getattr(otro, "provocado", False)
    assert p.j.bano.ganas == 0


def _interes(robot, con_ganas=True):
    from juego import charla
    from pruebas.test_vinculos_encuentros import _social
    p = _mundo(robot)
    _social(p)
    q = _persona(p)
    q.edad = 30
    charla.ficha(q).update(edad=30, interes=True, confianza=95, disponible=True, le_atraen="hm")
    p.j.bano.ganas = 70 if con_ganas else 0
    return p, q


@pytest.mark.parametrize("entrada", ["tab", "b", "q"])
def test_eleccion_vieja_no_cambia_de_victima(robot, entrada):
    p = _mundo(robot)
    q, v = _persona(p), _persona(p)
    p.j.bano.ganas = 70
    seleccion_robo.anotar(p, q, entrada)
    inventario.abrir(p)
    elegir(robot, "Baños")
    seleccion_robo.anotar(p, v, entrada)
    elegir(robot, "Dirigir la acción")
    assert not q.suciedad and not v.suciedad and not p.j.puntos_busqueda and p.j.bano.ganas == 70


def test_cabina_fuera_de_alcance_y_marca_gps(robot, monkeypatch):
    from juego import servicios_calle as SC
    p = _mundo(robot)
    l = SC.cerca(p)
    p.j.x, p.j.y = l.x + 5, l.y
    p.j.bano.ganas = 71
    inventario.abrir(p)
    elegir(robot, "Baños")
    usar = p.app.pila[-1].opciones[0].accion
    p.j.x, p.j.y = -20, -20
    usar()
    assert p.j.bano.ganas == 71
    gps = []
    monkeypatch.setattr(p, "fijar_gps", lambda x, y, n, radio: gps.append((x, y, radio)))
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Baños")
    elegir(robot, "Marcar baño portátil")
    l = SC.cerca(p)
    assert gps == [(l.x, l.y, 5)]


def test_sin_hambre_no_desactiva_la_higiene_ni_el_bano(robot):
    p = _mundo(robot)
    p.cfg["ritmo_necesidades"] = "suave"
    _poner(p, "sin_necesidades")
    q = _persona(p)
    p.pasar_necesidades(30)
    N.avanzar(p, 30)
    assert q.ganas_bano == p.j.bano.ganas > 0 and q.suciedad == p.j.suciedad > 0
    assert q.hambre > 0 and not p.j.hambre


def test_abrir_encuentros_sin_nadie_alivia_una_vez_y_no_reutiliza_el_menu(robot):
    p, q = _interes(robot)
    p.personas.remove(q)
    antes = p.dia, p.reloj, p.j.dinero
    inventario.abrir(p)
    elegir(robot, "Baños")
    assert p.j.bano.ganas == 70 and not p.j.stats.get("banos")
    pedir = "Proponer un encuentro privado"
    antigua = next(o.accion for o in p.app.pila[-1].opciones if o.texto == pedir)
    elegir(robot, pedir)
    assert any("No hay nadie disponible" in o.texto for o in p.app.pila[-1].opciones)
    assert p.j.bano.ganas == 0 and p.j.stats["banos"] == 1
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, pedir)
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    p.j.bano.ganas = 40
    elegir(robot, "Baños")
    menu = p.app.pila[-1]
    antigua()
    assert p.app.pila[-1] is menu and p.j.bano.ganas == 40 and p.j.stats["banos"] == 1
    assert (p.dia, p.reloj, p.j.dinero) == antes


def test_proponer_una_cita_alivia_aunque_la_otra_persona_diga_que_no(robot, monkeypatch):
    from juego import intimidad
    p, q = _interes(robot)
    q.ficha["confianza"] = 35
    seleccion_robo.anotar(p, q, "q")
    antes = p.dia, p.reloj, p.j.dinero
    inventario.abrir(p)
    elegir(robot, "Baños")
    monkeypatch.setattr(intimidad.random, "uniform", lambda a, b: a)
    elegir(robot, "Proponer una cita en privado")
    assert "Hoy no" in robot.dicho() and q in p.personas and not p.j.stats.get("aventuras")
    assert p.j.bano.ganas == 0 and p.j.stats["banos"] == 1
    assert (p.dia, p.reloj, p.j.dinero) == antes


@pytest.mark.parametrize("fila", ["Proponer una cita", "Aceptar la invitación", "Rechazar la invitación"])
def test_una_propuesta_fuera_de_alcance_o_caducada_no_alivia(robot, fila):
    from juego import trato_privado as T
    p, q = _interes(robot)
    seleccion_robo.anotar(p, q, "q")
    if not fila.startswith("Proponer"):
        assert T.iniciativa_npc(p, q, p.j)
    inventario.abrir(p)
    elegir(robot, "Baños")
    menu = p.app.pila[-1]
    if fila.startswith("Proponer"):
        q.x += 50
    else:
        p.reloj += 31
    antes = p.dia, p.reloj, p.j.dinero
    elegir(robot, fila)
    assert p.app.pila[-1] is menu and p.j.bano.ganas == 70 and not p.j.stats.get("banos")
    assert (p.dia, p.reloj, p.j.dinero) == antes


@pytest.mark.parametrize("acepta", [True, False])
def test_invitacion_antes_de_actuar_guarda_solo_si_se_pide(robot, acepta):
    p, q = _interes(robot)
    seleccion_robo.anotar(p, q, "b")
    inventario.abrir(p)
    elegir(robot, "Baños")
    elegir(robot, "Proponer una cita")
    assert p.j.bano.ganas == 0 and p.j.stats["banos"] == 1
    robot.saltar_dialogos()
    elegir(robot, "Seguir en contacto" if acepta else "Solo una noche")
    assert p.j.bano.ganas == 0 and p.j.stats["banos"] == 1
    assert not p.j.puntos_busqueda and not getattr(q, "provocado", False)
    assert bool(p.j.conocidos) == bool(q.ficha.get("contacto_id")) == acepta


@pytest.mark.parametrize("con_ganas", [True, False])
@pytest.mark.parametrize("acepta", [True, False])
def test_propuesta_npc_no_acepta_por_el_jugador(robot, acepta, con_ganas):
    from juego import trato_privado as T
    p, q = _interes(robot, con_ganas)
    dia, inicio, saldo, ganas = p.dia, p.reloj, p.j.dinero, p.j.bano.ganas
    q.ganas_bano = 95
    assert T.iniciativa_npc(p, q, p.j)
    assert p.app.pila[-1] is p and not q.ganas_bano and not p.j.conocidos
    inventario.abrir(p)
    elegir(robot, "Baños")
    assert p.j.bano.ganas == ganas and not p.j.stats.get("banos")
    elegir(robot, "Aceptar la invitación" if acepta else "Rechazar la invitación")
    assert not T._vigente(p, q)
    assert p.j.bano.ganas == 0 and p.j.stats.get("banos", 0) == int(con_ganas)
    if acepta:
        robot.saltar_dialogos()
        elegir(robot, "Solo una noche")
    else:
        assert not T.iniciativa_npc(p, q, q)
        assert q in p.personas
        assert (p.dia, p.reloj, p.j.dinero) == (dia, inicio, saldo)
    assert not p.j.puntos_busqueda and not p.j.conocidos
    assert p.j.bano.ganas == 0 and p.j.stats.get("banos", 0) == int(con_ganas)
    # Pasar la noche aplica el reloj ordinario, aceptar no ensucia la ropa.
    if acepta:
        from juego import realismo
        minutos = (p.dia - dia) * 1440 + p.reloj - inicio
        assert p.j.suciedad == pytest.approx(minutos * 100 / (realismo.aj("higiene_horas") * 60))
    else:
        assert p.j.suciedad == 0


@pytest.mark.parametrize("cambio", ["menor", "familia", "sin_interes", "hostil", "sin_ficha", "edad_ficha", "adultos_no"])
def test_sin_condiciones_no_hay_cita(robot, cambio):
    from juego import trato_privado as T
    p, q = _interes(robot)
    if cambio == "menor":
        q.edad = 17
    elif cambio == "familia":
        q._familia_id = "madre"
    elif cambio == "sin_interes":
        q.ficha["interes"] = False
    elif cambio == "hostil":
        q.hostil = True
    elif cambio == "sin_ficha":
        q.ficha = {"nombre": "Vecina"}
    elif cambio == "edad_ficha":
        q.ficha["edad"] = 15
    else:
        p.cfg["adultos"] = False
        p.app.aplicar_adultos()
    seleccion_robo.anotar(p, q, "q")
    assert not T.iniciativa_npc(p, q, p.j)
    inventario.abrir(p)
    elegir(robot, "Baños")
    assert not any("cita" in o.texto or "invitación" in o.texto for o in p.app.pila[-1].opciones)


def test_vecinos_deciden_por_separado_sin_tocar_al_jugador(robot, monkeypatch):
    from juego import trato_privado as T, charla
    p, q = _interes(robot)
    v = _persona(p)
    charla.ficha(v).update(disponible=True, le_atraen="hm")
    aliviados = []
    monkeypatch.setattr(T.estres_personas, "preparar_alivio", lambda p, actor: actor)
    monkeypatch.setattr(T.estres_personas, "aliviar_actividad", lambda p, actor: aliviados.append(actor))
    monkeypatch.setattr(T, "random", type("Azar", (), {"random": iter([0., .9, 0., 0.]).__next__}))
    assert T.iniciativa_npc(p, q, v) and not aliviados
    assert T.iniciativa_npc(p, q, v) and aliviados == [q, v]
    assert not p.j.conocidos and not p.j.puntos_busqueda and not v.suciedad
