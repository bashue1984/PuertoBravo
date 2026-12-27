"""El equipo oculta al portador sin borrar pruebas previas ni parar la calle."""
import random

from juego import air_services, seleccion_robo
from juego import alianza_alienigena as A, crimen_memoria as CM, denuncias_npc, equipo_especial as E
from juego import justicia_npc as J, retransmisiones, traje_sigilo, traje_sigilo_estado as TS, vigilancia_bugs as V
from juego.entidades import Persona
from pruebas.test_170 import _mision_seguir
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_183_crimen_memoria import _civil, _tienda, _partida as calle
from pruebas.test_cheats_vigilancia_servicios import _mundo, _npc
from pruebas.test_cheats_servicios_aereos import _hospital
from pruebas.test_conducta_placas import caso


def test_pruebas_y_respeto_al_historial(robot):
    p = calle(robot, pruebas_crimen="todo", rumores_calle="nunca")
    l = _tienda(p)
    p.teletransportar(l.x, l.y)
    p.cm_suceso("homicidio")
    antes = list(p.pc_lista())
    assert antes
    nivel = p.vg_valor()
    tiro = getattr(p, "_pc_tiro", None)
    traje_sigilo._estrenar(p.j)
    p.cm_disparo(l.x, l.y)
    p.cm_suceso("atraco_local", lugar=l)
    assert p.pc_dejar(CM.SUCESOS["atraco_local"], l.x, l.y, l) == []
    assert p.pc_lista() == antes and p.vg_valor() == nivel and getattr(p, "_pc_tiro", None) == tiro
    TS.ficha(p.j)["puesto"] = False
    p.cm_disparo(l.x, l.y)
    p.cm_suceso("atraco_local", lugar=l)
    assert {"huellas", "camara", "casquillos"} <= {x["tipo"] for x in p.pc_lista()}


def test_testigo_anterior_puede_declarar(robot, monkeypatch):
    p = calle(robot)
    q = _civil(p)
    with monkeypatch.context() as m:
        m.setattr(random, "random", lambda: .99)
        p.delito(2, "atraco")
    t = p.tm_testigo()
    assert t and t["p"] is q
    traje_sigilo._estrenar(p.j)
    p.delito(3, "disparos", siempre=True)
    assert t["puntos"] == 2 and p.j.puntos_busqueda == 0
    t["hasta"] = p.t - 1
    p.tm_actualizar(.1)
    assert p.j.puntos_busqueda > 0 and p.tm_testigo() is None


def test_microfono_y_contacto_policial_se_reanudan_sin_borrar_busqueda(robot):
    p = _mundo(robot)
    q = _npc(p, "policia")
    p.j.estrellas, p.j.puntos_busqueda = 1, 2
    r = V.plantar_npc(p, q, p.j)
    assert r and p.pol_hay_contacto()
    V.paso(p, 1.)
    assert V.contacto_policia(p)
    traje_sigilo._estrenar(p.j)
    assert not p.pol_hay_contacto() and not p._policia_mirando()
    assert not J._ve(p, q, p.j) and not p.tm_ve(q, *p.pos(), 80)
    assert not V.contacto_policia(p) and not V.posicion(p, r["id"])
    assert not V.plantar_npc(p, q, p.j)
    V.paso(p, 2.)
    assert p.j.puntos_busqueda == 2 and not r["informe"]
    TS.ficha(p.j)["puesto"] = False
    V.paso(p, 2.)
    assert p.pol_hay_contacto() and V.contacto_policia(p)


def test_el_traje_de_un_peaton_no_oculta_a_los_demas(robot):
    p = _mundo(robot)
    q, a = _npc(p, "policia"), _npc(p, "civil", 1.)
    assert J._ve(p, q, a)
    traje_sigilo._estrenar(a)
    assert not E.vision(p, q, a) and not E.vision(p, p.j, a)
    assert J._ve(p, q, p.j)
    assert not denuncias_npc.observar(p, a, p.j, 3, "agresion", testigo=q)
    traje_sigilo.paso(p, TS.DURACION)
    assert J._ve(p, q, a)


def test_radar_y_vehiculo_solo_mientras_lo_conduces(robot):
    p = _partida(robot, trucos=False)
    q = Persona("policia", *p.pos())
    v = p.crear_vehiculo("helicoptero", *p.pos(), 0)
    p.j.veh = v
    v.fase, v.alt = "vuelo", 300.
    p.secuestro = s = {"veh": v, "radar": True, "bajo": 0.}
    assert p.radar_te_tiene()
    traje_sigilo._estrenar(p.j)
    assert not E.vision(p, q, v) and not p.radar_te_tiene()
    p._secuestro_paso(1.)
    assert not s["radar"]
    p.j.veh = None
    assert E.vision(p, q, v)
    p.j.veh = v
    TS.ficha(p.j)["puesto"] = False
    p._secuestro_paso(1.)
    assert p.radar_te_tiene()


def test_guardia_alienigena_y_enemigos_ya_presentes(robot):
    p = _partida(robot)
    a = {"entregados": ["mirador_puerto"]}
    traje_sigilo._estrenar(p.j)
    A._patrulla(p, a, 1.)
    assert not p.personas
    TS.ficha(p.j)["puesto"] = False
    A._patrulla(p, a, 1.)
    g = p.personas[0]
    g.x, g.y, g.t_disparo = p.j.x + 4, p.j.y, 0.
    TS.ficha(p.j)["puesto"] = True
    p.actualizar_personas(.1)
    assert not getattr(g, "ha_resistido", False) and g.t_disparo <= 0
    TS.ficha(p.j)["puesto"] = False
    p.actualizar_personas(.1)
    assert g.ha_resistido and g.t_disparo > 0


def test_seguimiento_sin_alerta_de_proximidad(robot):
    p = _partida(robot)
    m = _mision_seguir(p)
    paso = next(a for a in m["pasos"] if a["tipo"] == "seguir")
    l = p.lugares[paso["lugar"]]
    if l.mapa != p.mundo.id:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.teletransportar(l.x, l.y)
    p.iniciar_mision(dict(m, pasos=[paso], requiere=[]))
    traje_sigilo._estrenar(p.j)
    assert not retransmisiones.bajo_techo(p) and retransmisiones.fuera_de_vista(p)
    o = p.mision["movil"]
    for _ in range(12):
        p.j.x, p.j.y = o["x"], o["y"]
        p._paso_seguir(p.mision, paso, *p.pos(), .5)
    assert o["visto"] and o["cerca"] == 0 and p.mision


def test_no_se_oye_junto_al_guardia_pero_anda_la_ronda(robot):
    p = _partida(robot)
    traje_sigilo._estrenar(p.j)
    x, y = p.pos()
    g = dict(x=x, y=y, x0=x, y0=y, fase=0., a=0., t_paso=.1)
    ms = {"guardias": [g]}
    p._paso_sigilo(ms, {}, None, x, y, .2)
    assert g["fase"] > 0 and not ms.get("sospecha")
    assert not p.robo_reaccionar(ms, {"objeto": "caja"})
    TS.ficha(p.j)["puesto"] = False
    p._paso_sigilo(ms, {}, None, x, y, .2)
    assert ms["sospecha"] > 0


def test_la_prensa_pierde_contacto_sin_limpiar_estrellas(robot):
    p, _ = _hospital(robot)
    _poner(p, "helicopteros_prensa")
    p.poner_busqueda(3)
    robot.frames(2)
    assert air_services.NEWS in air_services._state(p)["flights"]
    traje_sigilo._estrenar(p.j)
    robot.frames(2)
    assert air_services.NEWS not in air_services._state(p)["flights"] and p.j.estrellas == 3


def test_la_placa_con_culpa_no_delata_hasta_quitarse_el_traje(robot):
    p, pl = caso(robot)
    pl.update(culpa=True, hallada=False)
    traje_sigilo._estrenar(p.j)
    p._sup_placa(.5)
    assert not pl.get("descubierta") and not p.sup_caza_activa()
    TS.ficha(p.j)["puesto"] = False
    p._sup_placa(.5)
    assert pl.get("descubierta") and p.sup_caza_activa()
    TS.ficha(p.j)["puesto"] = True
    p.sup()["caza_hasta"] = -1.
    p._sup_placa(.5)
    assert not p.sup_caza_activa()


def test_el_radar_y_q_respetan_al_peaton_y_no_se_puede_robar_con_una_seleccion_antigua(robot, monkeypatch):
    p = _mundo(robot)
    q = _npc(p)
    p.cfg["radar_filtro"] = "personas"
    monkeypatch.setattr(p, "truco_objetivos", lambda todos: [q])
    assert p.fijar(True) is q and seleccion_robo.registrada(p, q)
    assert any(t[3] is q for t in p._radar_construir())
    traje_sigilo._estrenar(q)
    assert not seleccion_robo.registrada(p, q)
    assert not any(t[3] is q for t in p._radar_construir())
    assert p.fijar(True) is None and not p.objetivo
    q.muerto = True
    assert not TS.activo(p, q)


def test_un_informe_directo_no_revela_autor_oculto_ni_borra_su_recuerdo(robot):
    p = _mundo(robot)
    q, v = _npc(p), _npc(p, dx=1.)
    traje_sigilo._estrenar(q)
    assert not J.registrar(p, q, v, evento="oculto", testigo=True, justificable=False)
    assert J.nivel(p, q) == 0 and J._estado(q)["confesables"]
    TS.ficha(q)["puesto"] = False
    assert J.registrar(p, q, v, evento="visible", testigo=True, justificable=False)
