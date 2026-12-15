"""1.8.7, foro: dos fallos de la 1.8.6.

- De policía no te dejaban trabajar: con los puños en la mano, una escopeta o un fusil tuyo en el inventario hacía que
  los compañeros te dieran el alto por «llevar un arma larga a la vista». De servicio contaba como falta (y con el tope,
  la placa); fuera de servicio te buscaban y ya no podías entrar de turno. Ahora a quien es agente no le dan ese alto y
  la dotación del turno no cuenta nunca como arma larga tuya. A quien no es agente, sí, como siempre.
- Con «Cuando se acaba el género: tu encargado repone solo», a veces llamaban igual y, en Avisos de tus negocios, el sí
  respondía «No lo pides»: el encargado solo miraba el dinero que llevabas encima, y el sí cobraba de ahí y tapaba con
  «No lo pides» lo que no llegaba. Ahora paga con la caja del local y, si no llega, con tu dinero (encima o el banco);
  solo llama si no llega por ningún lado, y lo dice; y el sí pide o dice por qué no.
"""
import random

from juego import agente_servicio as AGS, clientela as C, dependiente as D, heridas as H
from pruebas.ayudas import elegir
from pruebas.test_171_tanda5 import _agente, _persona
from pruebas.test_183_policia import datos_de_serie  # noqa: F401
from pruebas.test_186_clientela import _tienda


# ---------------------------------------------------------------------------------------------- la policía
def _con_rifle_y_punos(p):
    p.dar_arma("rifle", 10)
    p.j.arma = "punos"
    H.AJ.n["alto_pct"] = 100                                     # el fixture automático lo deja como estaba
    p.cfg["armas_a_la_vista"] = True
    p.t = max(p.t, 10.0)                                         # el alto se da cuando ha pasado el último
    p.personas = [q for q in p.personas if getattr(q, "tipo", "") != "policia"]
    _persona(p, "policia", 4)


def _dio_el_alto(p):
    return p.j.heridas.alto > 0


def test_a_quien_no_es_agente_si_le_dan_el_alto_por_el_rifle(robot, datos_de_serie):
    p = _agente(robot)                                            # el modo de policía encendido, pero sin ingresar
    _con_rifle_y_punos(p)
    puntos = p.j.puntos_busqueda
    p.sis.heridas._alto(random.Random(1))
    assert _dio_el_alto(p) and (p.j.puntos_busqueda > puntos or p.j.estrellas > 0)


def test_de_servicio_con_los_punos_no_te_dan_el_alto_por_el_rifle_que_llevas(robot, datos_de_serie):
    p = _agente(robot)
    assert p.ingresar_policia() and p.empezar_turno(p.lugares["comisaria"])
    _con_rifle_y_punos(p)
    for _ in range(5):
        p.t += 200
        p.sis.heridas._alto(random.Random(1))
    assert not _dio_el_alto(p)
    assert p.j.policia.get("apercibimientos", 0) == 0 and p.j.puntos_busqueda == 0 and p.j.estrellas == 0
    assert p.de_servicio()


def test_fuera_de_servicio_el_agente_con_su_rifle_puede_entrar_de_turno(robot, datos_de_serie):
    p = _agente(robot)
    assert p.ingresar_policia()
    _con_rifle_y_punos(p)
    p.sis.heridas._alto(random.Random(1))
    assert not _dio_el_alto(p) and p.j.estrellas == 0 and p.j.puntos_busqueda == 0
    assert p.empezar_turno(p.lugares["comisaria"]) and p.de_servicio()


def test_la_dotacion_del_turno_no_cuenta_como_arma_larga(robot, datos_de_serie, monkeypatch):
    p = _agente(robot)
    monkeypatch.setattr(AGS, "DOTACION", ("escopeta",))
    assert p.ingresar_policia() and p.empezar_turno(p.lugares["comisaria"])
    assert p.sis.policia_servicio.recoger_dotacion()
    assert "escopeta" in p.j.armas and "escopeta" in p.j.policia["dotacion"]
    assert not p.sis.heridas.arma_larga()
    p.j.armas["rifle"] = {"cargador": 5, "reserva": 0}           # un arma larga tuya, en cambio, sí
    assert p.sis.heridas.arma_larga()


# ---------------------------------------------------------------------------------------------- el género
def _agotada(p, e):
    sid = next(iter(e["genero"]))
    e["genero"][sid] = 0
    return {"id": sid, "nombre": "Fruta"}


def _sin_dinero(p):
    p.j.dinero = p.j.banco = 0
    p.j.cajas.clear()


def test_el_encargado_repone_con_la_caja_del_local(robot):
    p, l, e = _tienda(robot, clientela_repone="solo")
    s = _agotada(p, e)
    _sin_dinero(p)
    coste = p.sis.clientela._coste_seccion(l, s)
    p.j.cajas[l.id] = coste + 50
    p.sis.clientela._agotado(l, e, s)
    assert not p.j.clientela.avisos and p.j.cajas[l.id] == 50 and p.sis.clientela.en_camino(l)
    assert "con el dinero de la caja" in robot.dicho()


def test_el_encargado_repone_con_tu_banco_si_no_llevas_encima(robot):
    p, l, e = _tienda(robot, clientela_repone="solo")
    s = _agotada(p, e)
    _sin_dinero(p)
    coste = p.sis.clientela._coste_seccion(l, s)
    p.j.banco = coste
    p.sis.clientela._agotado(l, e, s)
    assert not p.j.clientela.avisos and p.j.banco == 0 and p.sis.clientela.en_camino(l)
    assert "con tu dinero" in robot.dicho()


def test_sin_dinero_llama_diciendo_por_que_y_el_si_no_dice_no_lo_pides(robot):
    p, l, e = _tienda(robot, clientela_repone="solo", llamadas_plantilla="todas")
    p.reloj = 11 * 60
    s = _agotada(p, e)
    _sin_dinero(p)
    cl = p.sis.clientela
    cl._agotado(l, e, s)
    assert len(p.j.clientela.avisos) == 1 and not cl.en_camino(l)
    assert "no llega ni con la caja ni con tu dinero" in robot.dicho()
    cl.menu_avisos()
    elegir(robot, l.nombre)
    elegir(robot, "Sí, pide más")
    dicho = robot.dicho()
    assert "No lo pides" not in dicho and "No llega para pedirlo" in dicho
    assert len(p.j.clientela.avisos) == 1 and not cl.en_camino(l)  # el aviso sigue, para cuando haya
    p.j.dinero = cl._coste_seccion(l, s)
    cl.menu_avisos()
    elegir(robot, l.nombre)
    elegir(robot, "Sí, pide más")
    assert not p.j.clientela.avisos and cl.en_camino(l) and p.j.dinero == 0
    assert "No lo pides" not in robot.dicho()


def test_el_si_con_un_reparto_ya_de_camino_no_cobra_otra_vez(robot):
    p, l, e = _tienda(robot, llamadas_plantilla="todas")
    p.reloj = 11 * 60
    s = _agotada(p, e)
    cl = p.sis.clientela
    cl._agotado(l, e, s)
    assert p.j.clientela.avisos
    cl._pedir(l, {s["id"]: D.AJ.entero("genero_tope")}, callado=True)   # lo has encargado tú en el local
    dinero = p.j.dinero
    _, _, pedir = cl.opciones_aviso(p.j.clientela.avisos[0])[0]
    texto = pedir()
    assert "de camino" in texto and p.j.dinero == dinero and not p.j.clientela.avisos
    assert len(cl.en_camino(l)) == 1


def test_con_un_reparto_de_camino_no_llama_ni_pide_otra_vez(robot):
    p, l, e = _tienda(robot, clientela_repone="solo", llamadas_plantilla="todas")
    s = _agotada(p, e)
    cl = p.sis.clientela
    cl._pedir(l, {s["id"]: D.AJ.entero("genero_tope")}, callado=True)
    dinero = p.j.dinero
    cl._agotado(l, e, s)
    assert not p.j.clientela.avisos and p.j.dinero == dinero and len(cl.en_camino(l)) == 1


def test_las_frases_nuevas_estan_en_los_datos():
    for k in ("frases_repone_solo_tuyo", "frases_genero_sin_dinero", "frases_aviso_sin_dinero", "frases_aviso_en_camino", "frases_aviso_lleno"):
        assert C.AJ.lista(k), k
