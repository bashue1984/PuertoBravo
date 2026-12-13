"""Los dos calendarios se detienen sin inventar días, cobros ni nuevos viajes."""
import copy
import json

import pytest

from juego import reloj_epocas as RE, empresa_temporal as ET, viajes_temporales as VT
from juego import ciclo_vida as C, vidas_epocas as V
from juego.combate_interiores import Recinto
from pruebas.test_historica import partida, ir, pasado


def base(robot, **opciones):
    p = partida(robot, vida_realista=False, ciclo_vida=False, impuestos_facturas=False,
                epoca_presente="pausa", **opciones)
    p.dia, p.reloj = 20, 600.
    p.j.hambre = p.j.sed = p.j.sueno = 0.
    RE.guardar(p)
    return p


def prueba_recorrido(robot):
    p = base(robot)
    total = RE.transcurrido(p)
    previo = C.cuerpo(p)["id"]
    dias, observados = [], []
    p.eventos.escuchar("dia_nuevo", lambda dia: dias.append((RE.epoca(p), dia)))
    p.eventos.escuchar("espiritu_cambia", lambda **kw: observados.append((RE.epoca(p), p.dia, p.reloj)))
    p.pasar_horas(2)
    assert (p.dia, p.reloj) == (20, 720.)
    n = len(dias)
    pasado(p)
    antiguo = C.cuerpo(p)["id"]
    assert antiguo != previo and (p.dia, p.reloj) == (20, 720.)
    assert RE.consultar(p)["actual"] == "1929"
    assert set(RE.consultar(p)["epocas"]) == {"presente", "1929"}
    assert len(dias) == n and observados[-1] == ("1929", 20, 720.)
    p.pasar_horas(26)
    assert (p.dia, p.reloj) == (21, 840.)
    n = len(dias)
    ir(p, "casa_abuela")
    assert (p.dia, p.reloj) == (20, 720.), "el presente siguió corriendo"
    assert C.cuerpo(p)["id"] == previo and len(dias) == n
    assert observados[-1] == ("presente", 20, 720.)
    p.pasar_horas(5)
    assert RE.reloj(p, "1929") == {"dia": 21, "reloj": 840.}
    pasado(p)
    assert C.cuerpo(p)["id"] == antiguo and (p.dia, p.reloj) == (21, 840.), "1929 siguió corriendo"
    assert observados[-1] == ("1929", 21, 840.)
    assert RE.transcurrido(p) == total + 33 * 60
    assert ET.consultar(p)["viajes"]["contador"] == 3
    assert VT.vigente(p, ET.consultar(p)["viajes"]["ultimo"], completado=True)
    return p


def test_ambas_epocas_reanudan_su_fecha_antes_de_avisar_y_sin_dias_ficticios(robot):
    prueba_recorrido(robot)


def test_control_sin_restauracion_detecta_el_calendario_compartido(robot, monkeypatch):
    original = RE.entrar
    def sin_restaurar(p, destino):
        fecha = p.dia, p.reloj
        hecho = original(p, destino)
        p.dia, p.reloj = fecha
        return hecho
    monkeypatch.setattr(RE, "entrar", sin_restaurar)
    with pytest.raises(AssertionError, match="el presente siguió corriendo"):
        prueba_recorrido(robot)


def test_reloj_guardado_y_relevo_de_cuerpo_no_reinician_el_mundo(robot):
    p = prueba_recorrido(robot)
    p.pasar_horas(3)
    p.a_dict()
    relojes = copy.deepcopy(RE.consultar(p))
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    q = robot.p
    q.app.pila[:] = [q]
    assert RE.consultar(q) == relojes and (q.dia, q.reloj) == (21, 1020.)
    cuerpo = C.cuerpo(q)["id"]
    assert q.sis.espiritu.renacer_hospital()
    assert C.cuerpo(q)["id"] != cuerpo and RE.consultar(q) == relojes
    ir(q, "casa_abuela")
    assert (q.dia, q.reloj) == (20, 1020.)
    assert RE.transcurrido(q) == relojes["total"]
    viaje = copy.deepcopy(ET.consultar(q)["viajes"]["ultimo"])
    estado = copy.deepcopy(RE.consultar(q))
    assert not VT.llegar(q, viaje) and RE.consultar(q) == estado


def test_sigue_conserva_el_calendario_continuo_y_el_cambio_de_modo_no_rebobina(robot):
    p = base(robot)
    p.cfg["epoca_presente"] = "sigue"
    pasado(p)
    p.pasar_horas(26)
    ir(p, "casa_abuela")
    assert (p.dia, p.reloj) == (21, 720.) and not RE.activo(p)
    p.cfg["epoca_presente"] = "pausa"
    RE.guardar(p)
    pasado(p)
    assert (p.dia, p.reloj) == (21, 720.)
    p.pasar_horas(2)
    ir(p, "casa_abuela")
    assert (p.dia, p.reloj) == (21, 720.)


def test_consultas_detachadas_interior_y_mapa_rechazado_no_crean_viaje(robot):
    p = base(robot)
    l = p.lugares["pb1929_casa_familiar"]
    assert RE.epoca(p, l.mapa) == RE.epoca(p, Recinto(p.mapas[l.mapa], l)) == "1929"
    assert RE.epoca(p, l.mapa + "::interior::" + l.id) == "1929"
    assert RE.reloj(p, "1929") is None
    fecha = RE.reloj(p)
    fecha["dia"] += 999
    assert p.dia == 20
    antes = copy.deepcopy(ET.consultar(p))
    p.cambiar_mapa("no_existe", 0, 0)
    assert ET.consultar(p) == antes and (p.dia, p.reloj) == (20, 600.)


def test_tiempo_transcurrido_no_depende_de_repetir_un_dia_y_no_acepta_nan(robot):
    p = base(robot)
    antes = RE.transcurrido(p)
    p.pasar_horas(1)
    p.dia, p.reloj = 20, 600.
    p.pasar_horas(1)
    assert RE.transcurrido(p) == antes + 120
    e = copy.deepcopy(RE.consultar(p))
    assert not RE.avanzar(p, float("nan")) and not RE.avanzar(p, -10)
    assert RE.consultar(p) == e


def test_fallo_antes_de_activar_restaura_solo_el_reloj_sin_liquidar(robot, monkeypatch):
    p = prueba_recorrido(robot)
    ir(p, "casa_abuela")
    assert p.sis.historica.preparar_mapa("puerto_bravo_1929")
    # Se ejercita la fase exacta tras seleccionar el mapa y antes del cuerpo.
    p.mundo = p.mapas["puerto_bravo_1929"]
    p.j.mapa = p.mundo.id
    fecha = p.dia, p.reloj
    e = copy.deepcopy(RE.consultar(p))
    cuerpo, dinero = C.cuerpo(p)["id"], p.j.dinero
    llegadas = copy.deepcopy(ET.consultar(p).get("patrimonio"))
    monkeypatch.setattr(V, "activar", lambda *args: None)
    assert not p.sis.historica.cambiar_epoca(None, 1929, [])
    assert (p.dia, p.reloj) == fecha and RE.consultar(p) == e
    assert C.cuerpo(p)["id"] == cuerpo and p.j.dinero == dinero
    assert ET.consultar(p).get("patrimonio") == llegadas


def test_contexto_obsoleto_no_restaura_otro_calendario(robot):
    p = prueba_recorrido(robot)
    ir(p, "casa_abuela")
    assert p.sis.historica.preparar_mapa("puerto_bravo_1929")
    p.sis.historica.pendiente["cuerpo_id"] = "otro"
    p.mundo = p.mapas["puerto_bravo_1929"]
    p.j.mapa = p.mundo.id
    antes = copy.deepcopy((p.dia, p.reloj, RE.consultar(p)))
    assert not p.sis.historica.cambiar_epoca(None, 1929, [])
    assert (p.dia, p.reloj, RE.consultar(p)) == antes
