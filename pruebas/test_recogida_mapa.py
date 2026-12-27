"""Recogida real del mapa: placas, botín ajeno, interiores y recibos únicos."""
import copy

import pytest

from juego import botin_caidos as B, ciclo_vida as C, combate_interiores as CI
from juego import mochila, pecios, limpieza, mascotas, recogida_automatica as R
from juego import trucos_mundo as TM, trucos_supervivencia as S
from juego.entidades import Objeto
from test_182_trucos import _partida, _poner, _enemigo


def preparar(robot):
    p = _partida(robot, vida_realista=False, horarios="apagado", soltar_armas=True,
                 soltar_municion=True, placa_policia="normal")
    p.objetos = []
    _poner(p, "recoger_todo")
    return p


def dinero(p, cantidad=55, x=1200, y=1000):
    o = Objeto("dinero", "Billetes", x, y)
    o.valor = cantidad
    p.objetos.append(o)
    return o


def test_excluir_placas_solo_afecta_a_la_recogida_automatica_local(robot):
    p = preparar(robot)
    assert not p.truco_guardado("excluir_placas")
    _poner(p, "excluir_placas")
    placas = [Objeto("placa_policia", "Placa", *p.pos()) for _ in range(2)]
    for n, o in enumerate(placas):
        o.tag = {"agente": "Agente " + str(n), "g": "m"}
        p.objetos.append(o)
    dinero(p)
    antes = p.j.dinero
    halladas = p.j.stats.get("placas_encontradas", 0)
    TM._recoger(p)
    TM.paso_jugador_parado(p)
    assert p.j.dinero == antes + 55
    assert p.j.stats.get("placas_encontradas", 0) == halladas
    assert all(not getattr(o, "recogido", False) and o in p.objetos for o in placas)
    p.recoger(placas[0])
    assert p.sup()["placa"]["agente"] == "Agente 0"
    assert p.j.stats["placas_encontradas"] == halladas + 1
    p.truco_alternar("excluir_placas")
    TM._recoger(p)
    assert p.sup()["placa"]["agente"] == "Agente 1"
    assert p.j.stats["placas_encontradas"] == halladas + 2
    assert not any(o in p.objetos for o in placas)


def test_excluir_placas_no_se_comparte_con_amigos(robot, monkeypatch):
    p = preparar(robot)
    _poner(p, "excluir_placas")
    p.cfg["trucos_amigos"] = True
    monkeypatch.setattr(p, "es_anfitrion", lambda: True)
    assert p.truco("recoger_todo") and not p.truco("excluir_placas")


@pytest.mark.parametrize("modo,altura", [
    ("pie", 0), ("sedan", 600), ("sedan", -200), ("barco", -200), ("vuela", 600), ("ferroviario", 300),
])
def test_cualquier_vehiculo_altura_y_distancia_conserva_posicion(robot, modo, altura):
    p = preparar(robot)
    if modo != "pie":
        ident = modo if modo == "sedan" else next(m["id"] for m in p.datos["vehiculos"] if m.get(modo))
        v = p.crear_vehiculo(ident, *p.pos(), 0, None)
        p.j.veh = v
        v.alt = altura
    else:
        v = None
    pose = p.j.x, p.j.y, p.pos(), p.j.veh, getattr(v, "alt", None)
    o = dinero(p)
    placa = Objeto("placa_policia", "Placa", 1400, 1100)
    placa.tag = {"agente": "Agente Lejano", "g": "m"}
    placa.alt = -500
    p.objetos.append(placa)
    evidencia = p._pc_nueva("casquillos", "lejos", 1700, 1300)
    p.cm()["pruebas"].append(evidencia)
    casquillos = p._pc_objeto(evidencia)
    saldo, placas = p.j.dinero, p.j.stats.get("placas_encontradas", 0)
    TM._recoger(p)
    assert p.j.dinero == saldo + 55
    assert p.sup()["placa"]["agente"] == "Agente Lejano"
    assert p.j.stats["placas_encontradas"] == placas + 1 and evidencia["limpia"]
    assert all(x.recogido and x not in p.objetos for x in (o, placa, casquillos))
    TM._recoger(p)
    assert p.j.dinero == saldo + 55 and p.j.stats["placas_encontradas"] == placas + 1
    assert (p.j.x, p.j.y, p.pos(), p.j.veh, getattr(v, "alt", None)) == pose


@pytest.mark.parametrize("tipo", ["enemigo", "policia"])
def test_pelea_entre_npcs_suelta_botin_y_placa_sin_credito_del_jugador(robot, monkeypatch, tipo):
    p = preparar(robot)
    monkeypatch.setattr(B.random, "random", lambda: 0.)
    victima = _enemigo(p, 1500, 1200, salud=1, tipo=tipo)
    autor = _enemigo(p, 1502, 1200)
    p.dar_arma("pistola", 10)
    bajas = p.j.stats.get("enemigos", 0)
    estrellas = p.j.estrellas
    p.herir_por_otro(victima, 2, autor)
    assert victima.muerto and victima._causa_baja_jugador is False
    assert p.j.stats.get("enemigos", 0) == bajas and p.j.estrellas == estrellas
    objetos = list(p.objetos)
    assert any(o.tipo == "dinero" for o in objetos)
    assert any(o.tipo == "municion" for o in objetos)
    assert any(o.tipo == "placa_policia" for o in objetos) is (tipo == "policia")
    p.herir_por_otro(victima, 20, autor)
    assert not B.ajeno(p, victima, autor) and p.objetos == objetos
    saldo = p.j.dinero
    total = sum(o.valor for o in objetos if o.tipo == "dinero")
    TM._recoger(p)
    assert p.j.dinero == saldo + total
    assert all(o not in p.objetos for o in objetos)
    snapshot = copy.deepcopy(p.j.a_dict())
    TM._recoger(p)
    assert p.j.a_dict() == snapshot


def test_mochila_llena_no_impide_recogida_y_el_limite_manual_regresa(robot):
    p = preparar(robot)
    item = next(iter(mochila.CATALOGO))
    while p.moc_meter(item, callar=True):
        pass
    usados = len(p.j.mochila)
    o = p.moc_soltar(1500, 1200, item, False)
    TM._recoger(p)
    assert o.recogido and o not in p.objetos and len(p.j.mochila) == usados + 1
    assert not hasattr(p, "_recogida_automatica_capacidad")
    assert not p.truco("capacidad_ilimitada") and not p.truco("mochila_ilimitada")
    p.truco_alternar("recoger_todo")
    otro = p.moc_soltar(1500, 1200, item, False)
    p.recoger(otro)
    assert not otro.recogido and otro in p.objetos and len(p.j.mochila) == usados + 1
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    assert len(p.app.partida.j.mochila) == usados + 1


def test_interior_recoge_sala_y_calle_con_sus_contextos_sin_teletransportar(robot):
    p = preparar(robot)
    l = p.lugares["casa_abuela"]
    p.j.x, p.j.y = l.x, l.y
    exterior = dinero(p, 31)
    assert CI.abrir(p, l)
    escena = p.app.pila[-1]
    interior = Objeto("dinero", "Dinero interior", 5, 5)
    interior.valor = 19
    escena.objetos.append(interior)
    pose, saldo = p.pos(), p.j.dinero
    with escena.contexto():
        mapa, xy = p.mundo, p.pos()
        TM._recoger(p)
        assert p.mundo is mapa and p.pos() == xy
    assert p.pos() == pose and p.j.dinero == saldo + 50
    assert exterior not in p.objetos and interior not in escena.objetos
    assert p.app.pila[-1] is escena
    with escena.contexto():
        TM._recoger(p)
    assert p.j.dinero == saldo + 50


def test_mision_recoge_una_vez_y_las_cajas_abren_desde_vehiculo_lejano(robot):
    p = preparar(robot)
    o = Objeto("mision", "Caja", 1500, 1200)
    p.objetos.append(o)
    paso = {"tipo": "recoger", "objeto": "Caja", "tarda": 2}
    p.mision = {"objeto": o, "paso": 0, "def": {"pasos": [paso]}, "recogido": False}
    v = p.crear_vehiculo("sedan", *p.pos(), 0, None)
    p.j.veh = v
    v.alt = 600
    TM._recoger(p)
    assert p.mision["abriendo"] and not getattr(o, "recogido", False)
    p._paso_abrir(p.mision, paso, 3)
    assert p.mision["recogido"] and p.mision["objeto"] is None and o.recogido
    assert o not in p.objetos and p.j.veh is v and v.alt == 600
    TM._recoger(p)
    assert p.mision["recogido"]


def test_truco_apagado_y_objetos_que_son_puertas_o_barreras_no_se_borran(robot):
    p = preparar(robot)
    o = dinero(p)
    puerta = Objeto("golpes_oficios", "Puerta", 3, 4)
    puerta.tag = {"que": "puerta_servicio"}
    barrera = Objeto("valor", "Barrera", 3, 4)
    barrera.tr_obstaculo = {"id": "barrera"}
    p.objetos += [puerta, barrera]
    p.truco_alternar("recoger_todo")
    saldo = p.j.dinero
    TM._recoger(p)
    assert o in p.objetos and p.j.dinero == saldo
    p.truco_alternar("recoger_todo")
    TM._recoger(p)
    assert p.j.dinero == saldo + 55 and p.objetos == [puerta, barrera]


def test_no_repite_botin_robado_ni_crea_botin_aleatorio_de_muerte_natural(robot, monkeypatch):
    p = preparar(robot)
    monkeypatch.setattr(B.random, "random", lambda: 0.)
    autor = _enemigo(p, 1502, 1200)
    victima = _enemigo(p, 1500, 1200, salud=1)
    victima.tr_robo_tomado = True
    p.herir_por_otro(victima, 2, autor)
    assert not p.objetos
    natural = _enemigo(p, 1500, 1200, salud=1)
    p.herir_por_otro(natural, 2, None)
    assert natural.muerto and not p.objetos


def test_barrido_detenido_coge_placa_y_restaura_capacidad_si_falla_callback(robot, monkeypatch):
    p = preparar(robot)
    placa = Objeto("placa_policia", "Placa", 1500, 1200)
    placa.tag = {"agente": "Agente", "g": "h"}
    p.objetos.append(placa)
    TM.paso_jugador_parado(p)
    assert placa.recogido and p.sup()["placa"]["agente"] == "Agente"
    dinero(p)
    def fallar(o):
        raise RuntimeError("callback fallido")
    monkeypatch.setattr(p, "recoger", fallar)
    with pytest.raises(RuntimeError, match="callback fallido"):
        R.recoger(p)
    assert not hasattr(p, "_recogida_automatica_capacidad")


def test_recoger_todo_incluye_pecios_sin_capacidad_extra_y_guarda_recibos(robot):
    p = preparar(robot)
    item = next(iter(mochila.CATALOGO))
    while p.moc_meter(item, callar=True):
        pass
    p.cambiar_mapa("mar", 1200, 800)
    recibos = {pe["id"] + ":" + c["id"] for pe in pecios.PECIOS if pe["mapa"] == "mar" for c in pe["cosas"]}
    S.recoger_pecios(p)
    assert set(p.j.pecios) == recibos
    antes = p.j.dinero, copy.deepcopy(p.j.mochila)
    S.recoger_pecios(p)
    assert (p.j.dinero, p.j.mochila) == antes
    assert not hasattr(p, "_recogida_automatica_capacidad")
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = p.app.partida
    S.recoger_pecios(q)
    assert (q.j.dinero, q.j.mochila) == antes


def test_recoger_todo_incluye_limpieza_activa_sin_otro_truco(robot):
    p = preparar(robot)
    p.cambiar_mapa("mar", 1300, 1400)
    v = p.crear_vehiculo("lancha", *p.pos(), 0, None)
    p._subir(v, False, callar=True)
    z = next(z for z in limpieza.ZONAS if z["id"] == "bahia_cala")
    p.empezar_limpieza(z, True)
    t = p.trabajo
    for pieza in t["piezas"]:
        pieza["x"], pieza["y"] = 1500, 1800
    total = len(t["piezas"])
    assert p.limpieza_recoger_todo()
    assert t["n"] == total and not t["piezas"] and p.trabajo is None
    saldo = p.j.dinero
    assert not p.limpieza_recoger_todo() and p.j.dinero == saldo


def test_mascota_conserva_su_callback_de_captura_y_no_paga_entrega_a_distancia(robot, monkeypatch):
    p = preparar(robot)
    p.cfg["mascotas_perdidas"] = "normal"
    p.cfg["red_social_movil"] = True
    l = p.lugares["casa_abuela"]
    d = p.masc()
    d.update(aviso={"m": copy.deepcopy(mascotas.MASCOTAS[0]), "dueno": "Vecina",
                    "lugar": l.id, "mapa": l.mapa, "barrio": "Barrio", "euros": 55,
                    "hasta": p.masc_ahora() + 1000},
             busca=True, cogida=False, pos=[1500, 1200])
    monkeypatch.setattr(mascotas.random, "random", lambda: 1.)
    p.actualizar_mascotas(.1)
    o = p._masc_objeto()
    assert o is not None
    saldo = p.j.dinero
    TM._recoger(p)
    assert d["cogida"] and d["pos"] is None and o not in p.objetos
    assert p.j.dinero == saldo and p.j.stats.get("mascotas", 0) == 0
    TM._recoger(p)
    assert p.j.dinero == saldo and d["cogida"]
