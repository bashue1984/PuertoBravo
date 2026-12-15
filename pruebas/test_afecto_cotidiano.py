"""Las comidas y los descansos cuentan una vez con quien los comparte."""
import copy

import pytest

from juego import afecto_cotidiano as AC, ciclo_vida as C, estres_personas as EP
from juego import menus_lugar as ML, sistemas
from pruebas.test_amistad_infancia import adulto_en_prision, salir, empezar_paseo, fila
from pruebas.test_infancia_familia_adulta import terminar_familia
from pruebas.test_infancia_integracion import nueva, elegir


def familia(p):
    return [C.estado(p)["familia"][k] for k in p.j.infancia.datos["familia_ids"]]


def afectos(p):
    return [f.get("afecto", 0) for f in familia(p)]


def test_menu_cuidados_desde_el_nacimiento_y_sin_amistad_inventada(robot):
    p = nueva(robot)
    p.j.hambre = p.j.sed = p.j.sueno = 0.
    dinero = p.j.dinero
    assert afectos(p) == [0, 0, 0]
    elegir(p.app, "Comer y beber con tu familia")
    assert afectos(p) == [1, 1, 1]
    elegir(p.app, "Descansar en casa")
    assert afectos(p) == [2, 2, 2]
    assert p.j.dinero == dinero and "amistad_persona" not in p.j.infancia.datos
    assert not p.sis.infancia.realizar("alimentacion", confirmar=lambda: False)["ok"]
    assert p.sis.infancia.realizar("descanso", acierto=False)["practica"]
    assert afectos(p) == [2, 2, 2]


def test_cuidado_automatico_solo_dia_completo_sin_repetir_al_cargar(robot):
    p = nueva(robot)
    p.reloj = 1430
    s = p.sis.infancia
    assert s._avanzar_reloj(10, cuidado=True) == 10
    assert afectos(p) == [2, 2, 2]
    s._rutina()
    assert afectos(p) == [2, 2, 2]
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = p.app.partida
    q.sis.infancia._rutina()
    assert afectos(q) == [2, 2, 2]
    assert q.sis.infancia._avanzar_reloj(1440, cuidado=True) == 1440
    assert afectos(q) == [4, 4, 4]


def test_amistad_desde_el_encuentro_sin_adelantar_el_contacto(robot):
    p = nueva(robot)
    s = p.sis.infancia
    C.cuerpo(p)["edad_dias"] = 17 * C.ANIO
    p.reloj = 12 * 60
    assert s.realizar("amistad")["ok"]
    r, n = fila(p), s.datos["amistad"]
    assert r["afecto"] == n
    assert s.realizar("alimentacion")["ok"]
    assert r["afecto"] == s.datos["amistad"] == n + 1
    assert s.datos["amistad_persona"]["id"] not in p.j.relaciones
    r["cuerpo"]["muerto"] = True
    assert AC.premiar(p, personas=[r]) == 0
    assert r["afecto"] == s.datos["amistad"] == n + 1


def test_una_vez_por_cuerpo_y_solo_familia_real_con_vida(robot):
    p = nueva(robot)
    madre, padre, tutora = familia(p)
    madre["afecto"] = 99
    padre["muerto"] = True
    tutora["cuerpo"]["desaparecido"] = True
    copia = copy.deepcopy(madre)
    assert AC.premiar(p, personas=[copia, madre, madre, padre, tutora, None]) == 1
    assert copia["afecto"] == 99
    assert AC.premiar(p, personas=[madre]) == 0
    assert afectos(p) == [100, 0, 0]
    assert p.sis.nucleo.acepta(familiar=madre["id"])


def test_visita_a_una_sola_casa_y_descanso_completo(robot, monkeypatch):
    p = nueva(robot)
    terminar_familia(p)
    l = p.lugares["casa_padres"]
    p.j.x, p.j.y = l.x, l.y
    assert AC.premiar(p) == 0
    casa = sistemas.Interior(p, l, {})
    casa._picar_algo()
    casa._picar_algo()
    assert afectos(p) == [1, 1, 0]
    with monkeypatch.context() as m:
        def parcial(horas, dormir=False):
            p.eventos.emitir("pasar_horas", horas=horas / 2, dormir=dormir)
        m.setattr(p, "pasar_horas", parcial)
        AC.descansar(p, 8, lugar=l)
    assert afectos(p) == [1, 1, 0]
    AC.descansar(p, 1, lugar=l)
    assert afectos(p) == [2, 2, 0]


def test_amistad_en_paseo_consumo_real_y_restaurante_sin_hambre(robot):
    p = adulto_en_prision(robot, 98)
    salir(robot, p)
    p.j.hambre = p.j.sed = 0.
    p.j.salud = p.j.salud_max
    lote = p._lote_de(p.producto("pan"), 2)
    p.j.encima = [lote]
    assert p.comer_lote(p.j.encima, lote)
    assert p.j.infancia.datos["amistad"] == 98
    q, a = empezar_paseo(p)
    assert p.comer_lote(p.j.encima, lote, confirmar=lambda: False) is None
    p.j.dinero = 0
    comer = ML._comprar_comida(p, p.datos["comidas"][0])
    comer()
    assert p.j.infancia.datos["amistad"] == 98
    assert p.comer_lote(p.j.encima, lote)
    assert p.j.infancia.datos["amistad"] == fila(p)["afecto"] == 99
    p.j.dinero = 10000
    comer()
    assert p.j.infancia.datos["amistad"] == fila(p)["afecto"] == 100
    assert p.j.relaciones[a["pid"]]["amistad"] == 100
    assert p.sis.nucleo.acepta(social=q._vida_social_id)


def test_recibo_confirmado_de_comida_no_se_reutiliza(robot, monkeypatch):
    p = nueva(robot)
    terminar_familia(p)
    l = p.lugares["casa_padres"]
    p.j.x, p.j.y = l.x, l.y
    recibos = []
    original = EP.aliviar_actividad

    def medir(partida, recibo):
        recibos.append(recibo)
        return original(partida, recibo)

    monkeypatch.setattr(EP, "aliviar_actividad", medir)
    sistemas.Interior(p, l, {})._picar_algo()
    assert len(recibos) == 1
    assert AC.comida(p, recibos[0], lugar=l) == 0
    assert afectos(p) == [1, 1, 0]


def test_control_negativo_detecta_perder_el_vinculo(robot, monkeypatch):
    p = nueva(robot)
    monkeypatch.setattr(AC, "premiar", lambda *args, **kwargs: 0)
    elegir(p.app, "Comer y beber con tu familia")
    with pytest.raises(AssertionError, match="sin afecto"):
        assert afectos(p) == [1, 1, 1], "sin afecto"


def test_el_vinculo_adulto_mas_reciente_cuenta_sin_crear_romance(robot):
    p = adulto_en_prision(robot, 12)
    salir(robot, p)
    f = fila(p)
    pid = p.j.infancia.datos["amistad_persona"]["id"]
    r = p.j.relaciones[pid]
    r["amistad"] = 87
    anterior = r.get("amor"), r.get("estado"), r.get("afinidad")
    assert AC.premiar(p, [f, f]) == 1
    assert f["afecto"] == p.j.infancia.datos["amistad"] == r["amistad"] == 88
    assert (r.get("amor"), r.get("estado"), r.get("afinidad")) == anterior
    r["amistad"] = 105
    assert AC.premiar(p, [f]) == 0
    assert f["afecto"] == r["amistad"] == 105
