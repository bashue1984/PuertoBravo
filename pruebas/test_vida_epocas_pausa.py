"""La vida y los servicios siguen únicamente el calendario de su época activa."""
import copy
import json

import pytest

from juego import ciclo_vida as C, ciclo_epocas as CE, necesidades_npc as N, reloj_epocas as RE
from juego import bienestar as B
from pruebas.test_historica import partida, ir
from pruebas.test_ciclo_vida import _persona
from pruebas.test_182_trucos import _poner


def preparar(robot, monkeypatch):
    p = partida(robot, vida_realista=True, velocidad_edad=1., epoca_presente="pausa",
                impuestos_facturas=False, brotes_ficticios=False, brotes_delictivos=False,
                horarios="apagado", suenos_noche=False, bienestar_social=True)
    _poner(p, "inmortal", "sin_necesidades")
    monkeypatch.setattr(C.random, "random", lambda: 1.)
    p.datos = copy.deepcopy(p.datos)
    for d in p.datos.get("afecciones_sociales", []):
        d["riesgo"] = 0
    p.reloj = 600.
    p.sis.bienestar.estado()
    return p


def persona(p):
    q = _persona(p)
    c = C.cuerpo(p, q)
    c.update(edad_dias=70 * C.ANIO, limite_dias=150 * C.ANIO)
    c["enfermedad"] = dict(id="prueba", dias=2., duracion=999., grave=False)
    salud = p.sis.salud_social.estado(q)
    salud.update(fuma=False, genetica=False)
    salud["afecciones"] = {"artritis": dict(dias=4., severidad=40., medicada=-1)}
    q.hambre, q.sed, q.sueno, q.suciedad = 10., 11., 12., 13.
    return q


def guardado(p, ident):
    return next(r for filas in p._necesidades_npc["mapas"].values() for r in filas
                if r["cuerpo"].get("ciclo_vida", {}).get("id") == ident)


def recargar(robot, p):
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    p = robot.app.partida
    p.app.pila[:] = [p]
    return p


def caso_pausa(robot, monkeypatch, origen):
    p = preparar(robot, monkeypatch)
    if origen == "1929":
        ir(p, "pb1929_casa_familiar")
    casa = "pb1929_casa_familiar" if origen == "1929" else "casa_abuela"
    otro = "casa_abuela" if origen == "1929" else "pb1929_casa_familiar"
    q = persona(p)
    ident = C.cuerpo(p, q)["id"]
    fecha = (p.dia, p.reloj)
    ir(p, otro)
    antes = copy.deepcopy(guardado(p, ident))
    caja = copy.deepcopy(p.sis.bienestar.estado())
    assert not p.sis.bienestar.financiar("consulta", 4, guardado(p, ident)["cuerpo"]["ciclo_vida"])
    assert p.sis.bienestar.estado() == caja and guardado(p, ident) == antes
    p.pasar_horas(48)
    assert guardado(p, ident) == antes, "el NPC de la época inactiva avanzó"
    p = recargar(robot, p)
    assert guardado(p, ident) == antes
    ir(p, casa)
    assert (p.dia, p.reloj) == fecha
    q = next(q for q in N.actores(p) if C.cuerpo(p, q)["id"] == ident)
    c = C.cuerpo(p, q)
    assert c == antes["cuerpo"]["ciclo_vida"]
    assert (q.hambre, q.sed, q.sueno, q.suciedad) == (10., 11., 12., 13.)


@pytest.mark.parametrize("origen", ["presente", "1929"])
def test_npc_inactivo_no_envejece_enferma_ni_pierde_necesidades_y_reanuda(robot, monkeypatch, origen):
    caso_pausa(robot, monkeypatch, origen)


def test_otra_localidad_de_la_misma_epoca_sigue_envejeciendo(robot, monkeypatch):
    p = preparar(robot, monkeypatch)
    q = persona(p)
    ident = C.cuerpo(p, q)["id"]
    otro = next(m for m in p.mapas.values() if m.id != p.mundo.id
                and RE.epoca(p, m.id) == "presente" and m.tipo not in ("interior", "recinto", "mar"))
    p.cambiar_mapa(otro.id, *otro.punto_libre(10, 10))
    p.app.pila[:] = [p]
    previo = copy.deepcopy(guardado(p, ident)["cuerpo"]["ciclo_vida"])
    p.pasar_horas(24)
    despues = guardado(p, ident)["cuerpo"]["ciclo_vida"]
    assert despues["edad_dias"] == pytest.approx(previo["edad_dias"] + 1)
    assert despues["enfermedad"]["dias"] == pytest.approx(previo["enfermedad"]["dias"] + 1)
    assert despues["salud_social"]["afecciones"]["artritis"]["dias"] == pytest.approx(
        previo["salud_social"]["afecciones"]["artritis"]["dias"] + 1)


def test_modo_continuo_conserva_envejecimiento_fuera_de_epoca(robot, monkeypatch):
    p = preparar(robot, monkeypatch)
    p.cfg["epoca_presente"] = "sigue"
    q = persona(p)
    ident = C.cuerpo(p, q)["id"]
    ir(p, "pb1929_casa_familiar")
    antes = copy.deepcopy(guardado(p, ident)["cuerpo"]["ciclo_vida"])
    p.pasar_horas(24)
    despues = guardado(p, ident)["cuerpo"]["ciclo_vida"]
    assert despues["edad_dias"] == pytest.approx(antes["edad_dias"] + 1)
    assert despues["enfermedad"]["dias"] == pytest.approx(antes["enfermedad"]["dias"] + 1)


def test_recintos_usan_la_epoca_de_su_mapa_real(robot, monkeypatch):
    p = preparar(robot, monkeypatch)
    historico = p.lugares["pb1929_casa_familiar"]
    recinto = historico.mapa + "::interior::" + historico.id
    assert not CE.vigente(p, mapa=recinto)
    ir(p, historico.id)
    assert CE.vigente(p, mapa=recinto)
    assert not CE.vigente(p, mapa=p.lugares["casa_abuela"].mapa)


def test_control_sin_filtro_avanza_el_npc_inactivo(robot, monkeypatch):
    original = CE.vigente
    def sin_filtro_mapa(p, registro=None, cuerpo=None, mapa=None):
        return True if mapa is not None else original(p, registro, cuerpo, mapa)
    monkeypatch.setattr(CE, "vigente", sin_filtro_mapa)
    with pytest.raises(AssertionError, match="el NPC de la época inactiva avanzó"):
        caso_pausa(robot, monkeypatch, "presente")


def test_dominio_nuevo_no_aplica_el_reloj_de_otro_cuerpo(robot, monkeypatch):
    p = preparar(robot, monkeypatch)
    q = persona(p)
    c, e = C.cuerpo(p, q), C.estado(p)
    inicial = c["edad_dias"]
    c.update(reloj_id="reloj-de-otro-cuerpo", marca=0., marca_salud=0.)
    e["tiempo_edad"], e["tiempo_salud"] = 501., 101.
    C._edad_dia(p, c, 1.)
    assert c["edad_dias"] == inicial + 1., "el reloj ajeno envejeció al cuerpo"
    assert c["enfermedad"]["dias"] == 3.
    assert c["reloj_id"] == e["reloj_id"]


def cuotas(robot, monkeypatch):
    p = preparar(robot, monkeypatch)
    c = C.cuerpo(p)
    c["edad_dias"] = 70 * C.ANIO
    s = p.sis.bienestar
    assert s.financiar("transporte_mayor", 3)
    assert s.financiar("transporte_mayor", 3)
    presente, dia = c["id"], p.dia
    ir(p, "pb1929_casa_familiar")
    C.cuerpo(p)["edad_dias"] = 70 * C.ANIO
    assert s.financiar("transporte_mayor", 3)
    assert s.financiar("transporte_mayor", 3)
    p.pasar_horas(48)
    # Una fecha histórica posterior no consume la siguiente fecha del presente.
    ir(p, "casa_abuela")
    assert C.cuerpo(p)["id"] == presente and p.dia == dia
    assert not s.financiar("transporte_mayor", 3)
    p = recargar(robot, p)
    s = p.sis.bienestar
    assert not s.financiar("transporte_mayor", 3)
    p.pasar_horas(24)
    assert s.financiar("transporte_mayor", 3)
    assert s.financiar("transporte_mayor", 3)
    assert not s.financiar("transporte_mayor", 3)


def test_cupos_por_cuerpo_epoca_fecha_resisten_vuelta_y_carga(robot, monkeypatch):
    cuotas(robot, monkeypatch)


def test_paro_en_ambas_epocas_no_se_suprime_ni_se_repite(robot, monkeypatch):
    p = preparar(robot, monkeypatch)
    s = p.sis.bienestar
    oficina = next(l for l in p.mundo.lugares.values() if l.tipo == "empleo")
    p.j.x, p.j.y, p.j.dinero, p.j.banco = oficina.x, oficina.y, 0, 0
    assert s.inscribir_paro(oficina)
    presente = C.cuerpo(p)["id"]
    ir(p, "pb1929_casa_familiar")
    p.pasar_horas(48)
    ir(p, "casa_abuela")
    assert C.cuerpo(p)["id"] == presente
    caja = copy.deepcopy(s.estado())
    p.pasar_horas(24)
    assert p.j.dinero + p.j.banco == B.AJ.entero("paro_diario"), "ayuda omitida por la fecha ajena"
    assert s._persona()[1]["servicios"]["paro"]["coste"] == B.AJ.entero("paro_diario")
    assert s.estado()["saldo"] == caja["saldo"] + s.estado()["recaudado"] - caja["recaudado"] - (s.estado()["gastado"] - caja["gastado"])
    antes = copy.deepcopy(s.estado())
    p.eventos.emitir("dia_nuevo", dia=p.dia)
    assert s.estado() == antes
    p = recargar(robot, p)
    p.eventos.emitir("dia_nuevo", dia=p.dia)
    assert p.sis.bienestar.estado() == antes


def test_inmortalidad_y_reencarnacion_no_reinician_el_fondo_del_mundo(robot, monkeypatch):
    p = preparar(robot, monkeypatch)
    ir(p, "pb1929_casa_familiar")
    p.sis.bienestar.recibir_impuestos(17)
    q = persona(p)
    c = C.cuerpo(p, q)
    ident = c["id"]
    assert p.sis.bienestar.financiar("comida_mayor", 7, q)
    mundo = copy.deepcopy(p.sis.bienestar.estado())
    assert p.sis.espiritu.desbloquear_1929() and p.sis.espiritu.entrar()
    assert p.sis.espiritu.reencarnar()
    assert p.sis.bienestar.estado() == mundo
    assert not p.sis.bienestar.financiar("comida_mayor", 7, c)
    p = recargar(robot, p)
    c = next(c for _, c, _ in C._registros(p) if c["id"] == ident)
    assert not p.sis.bienestar.financiar("comida_mayor", 7, c)
    assert p.sis.bienestar.estado() == mundo


def test_control_sin_dominio_aplica_anios_de_otro_cuerpo(robot, monkeypatch):
    monkeypatch.setattr(CE, "cambiar_dominio", lambda *args: None)
    with pytest.raises(AssertionError, match="el reloj ajeno envejeció al cuerpo"):
        test_dominio_nuevo_no_aplica_el_reloj_de_otro_cuerpo(robot, monkeypatch)


def test_control_cursor_unico_suprime_la_ayuda_al_volver(robot, monkeypatch):
    original = B.Bienestar._al_dia
    def cursor_unico(self, dia):
        estado = self.estado()
        estado["ultimos_epoca"][RE.epoca(self.p)] = max(estado["ultimos_epoca"].values())
        return original(self, dia)
    monkeypatch.setattr(B.Bienestar, "_al_dia", cursor_unico)
    with pytest.raises(AssertionError, match="ayuda omitida por la fecha ajena"):
        test_paro_en_ambas_epocas_no_se_suprime_ni_se_repite(robot, monkeypatch)
