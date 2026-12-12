"""Copias y premios del doble sobre personajes nativos, sin tocar permisos ni patrimonio."""
import copy
import json
import math
import sys

import pytest

from juego import compra, doble_recompensa as D, progreso_protegido as PP, trucos as T, vida
from pruebas.test_182_trucos import _partida


def preparar(robot):
    return _partida(robot, permitir_trucos=True, vida_realista=False)


@pytest.mark.parametrize("propio", [False, True])
def test_snapshot_de_protagonista_nativo_o_propio_es_plano_independiente(robot, propio):
    p = preparar(robot)
    personaje = (vida.personaje_propio("Prueba", "Nueva", "m", {"punteria": 3}, "fortaleza", "sam")
                 if propio else p.personajes()[0]["id"])
    p.aplicar_personaje(personaje)
    p.j.vida_prot["forma"] = 75
    p.j.joyeria["habilidad"] = 40
    p.tru()["espiritu"] = 90
    p.j.hab["habilidad_del_mod"] = 125
    p.truco_alternar("inmortal")
    p.truco_alternar(PP.TRUCO)
    antes = copy.deepcopy(p.j.a_dict())
    d = D.capturar(p)
    assert json.loads(json.dumps(d, allow_nan=False)) == d
    assert set(d) == {"v", "atributos", "hab", "vida_prot", "joyeria", "trucos"}
    assert set(d["atributos"]) <= set(D.ATRIBUTOS)
    assert d["hab"]["punteria"] == p.j.hab["punteria"]
    assert d["hab"]["habilidad_del_mod"] == 125
    assert d["trucos"] == {"espiritu": 90}
    assert p.j.a_dict() == antes
    d["trucos"]["espiritu"] = 1
    d["hab"]["punteria"] = 1
    assert p.tru()["espiritu"] == 90 and p.j.hab["punteria"] == antes["hab"]["punteria"]
    p.j.vida_prot["forma"] = 76
    assert d["vida_prot"]["forma"] == 75


def test_suma_valores_brutos_permitidos_sin_copiar_datos_personales(robot):
    p = preparar(robot)
    for clave in D.ATRIBUTOS:
        setattr(p.j, clave, 10.0)
    p.j.salud_max, p.j.salud = 30, 20
    p.j.hab = {"punteria": 750, "habilidad_del_mod": 30}
    for grupo, claves in D.MAPAS.items():
        for clave in claves:
            getattr(p.j, grupo)[clave] = 15
    otros = copy.deepcopy((p.j.dinero, p.j.banco, p.j.hambre, p.j.sed, p.j.estrellas,
                           p.j.stats, p.j.relaciones, p.j.ciclo_vida, p.j.trucos.get("activos", [])))
    d = D.capturar(p)
    d["atributos"].update(dinero=99999, hambre=99999, estrellas=99999)
    d["trucos"].update(activos=["inmortal"], bajas=99999, marcada=True)
    d["hab"]["inexistente"] = 6000
    d["ciclo_vida"] = {"jugador": {"progreso_protegido": {"minimos": {"animo": 99999}}}}
    copia = copy.deepcopy(d)
    cambios = D.aplicar(p, d)
    assert p.j.salud_max == 60 and p.j.salud == 40
    for clave in D.ATRIBUTOS:
        if clave not in ("salud_max", "salud"):
            assert getattr(p.j, clave) == 20 and cambios["atributos"][clave] == 10
    assert p.j.hab == {"punteria": 1500, "habilidad_del_mod": 60,
                       "conduccion": 0, "resistencia": 0, "pesca": 0}
    for grupo, claves in D.MAPAS.items():
        for clave in claves:
            assert getattr(p.j, grupo)[clave] == 30 and cambios[grupo][clave] == 15
    assert (p.j.dinero, p.j.banco, p.j.hambre, p.j.sed, p.j.estrellas,
            p.j.stats, p.j.relaciones, p.j.ciclo_vida, p.j.trucos.get("activos", [])) == otros
    assert d == copia
    assert "inexistente" not in cambios["hab"] and "dinero" not in cambios["atributos"]


@pytest.mark.parametrize("protegido", [False, True])
def test_suma_supera_cien_sin_recortar_y_mantiene_efectos_nativos(robot, protegido):
    p = preparar(robot)
    if protegido:
        p.truco_alternar(PP.TRUCO)
    p.j.animo, p.j.salud_max, p.j.salud = 150, 200, 180
    p.j.cocina_practica = 140
    p.tru()["espiritu"] = 130
    p.j.hab["punteria"] = 7200
    d = D.capturar(p)
    cambios = D.aplicar(p, d)
    assert p.j.animo == 300 and cambios["atributos"]["animo"] == 150
    assert p.j.salud_max == 400 and p.j.salud == 360
    assert p.j.cocina_practica == 280 and compra.nivel_cocina(p) == 10
    assert p.tru()["espiritu"] == 260 and p.truco_espiritu() == T.AJ("espiritu_max")
    assert p.j.hab["punteria"] == 14400 and p.nivel("punteria") == 10
    if protegido:
        p.j.animo = 1
        p.j.hab["punteria"] = 1
        assert p.j.animo == 300 and p.j.hab["punteria"] == 14400


@pytest.mark.parametrize("salud,maximo,extra_salud,extra_max,esperada", [
    (80, 100, 100, 100, 180),
    (80, 100, 100, 10, 110),
    (150, 100, 100, 20, 150),
])
def test_salud_maxima_antes_de_actual_sin_reducir_valor_anterior(robot, salud, maximo, extra_salud, extra_max, esperada):
    p = preparar(robot)
    p.j.salud, p.j.salud_max = salud, maximo
    d = {"v": 1, "atributos": {"salud": extra_salud, "salud_max": extra_max}}
    cambios = D.aplicar(p, d)
    assert p.j.salud_max == maximo + extra_max and p.j.salud == esperada
    assert cambios["atributos"]["salud"] == esperada - salud


@pytest.mark.parametrize("malo", [None, True, "12", -1, float("nan"), float("inf"), 10 ** 400])
def test_no_acepta_premios_invalidos_ni_desborda(robot, malo):
    p = preparar(robot)
    p.j.animo = 70
    p.j.hab["punteria"] = 1000
    p.tru()["espiritu"] = 40
    d = {"v": 1, "atributos": {"animo": malo}, "hab": {"punteria": malo}, "trucos": {"espiritu": malo}}
    cambios = D.aplicar(p, d)
    assert p.j.animo == 70 and p.j.hab["punteria"] == 1000 and p.tru()["espiritu"] == 40
    assert cambios["atributos"] == {} and cambios["hab"] == {} and cambios["trucos"] == {}


@pytest.mark.parametrize("malo", [None, [], {}, {"v": 2}, {"v": True}])
def test_formato_desconocido_no_aplica_nada(robot, malo):
    p = preparar(robot)
    antes = copy.deepcopy(p.j.a_dict())
    assert D.aplicar(p, malo) == {}
    assert p.j.a_dict() == antes


def test_overflow_no_se_convierte_en_infinito_y_declara_delta_cero(robot):
    p = preparar(robot)
    p.j.animo = p.j.hab["punteria"] = sys.float_info.max
    p.tru()["espiritu"] = sys.float_info.max
    d = {"v": 1, "atributos": {"animo": sys.float_info.max},
         "hab": {"punteria": sys.float_info.max}, "trucos": {"espiritu": sys.float_info.max}}
    cambios = D.aplicar(p, d)
    assert all(math.isfinite(v) for v in (p.j.animo, p.j.hab["punteria"], p.tru()["espiritu"]))
    assert p.j.animo == p.j.hab["punteria"] == p.tru()["espiritu"] == sys.float_info.max
    assert cambios["atributos"]["animo"] == cambios["hab"]["punteria"] == cambios["trucos"]["espiritu"] == 0
    json.dumps(cambios, allow_nan=False)


def test_xp_es_exacta_sin_multiplicadores_y_avisa_talento_una_vez(robot, monkeypatch):
    p = preparar(robot)
    p.cfg["ritmo_experiencia"] = "rapido"
    for clave in ("mod_enemigos", "mod_policia", "mod_dinero"):
        p.cfg[clave] = True
    p.j.hab["punteria"] = 1400
    llamadas = []
    original = p.sis.habilidades.al_subir

    def observar(hab, antes, ahora):
        llamadas.append((hab, antes, ahora))
        return original(hab, antes, ahora)

    monkeypatch.setattr(p.sis.habilidades, "al_subir", observar)
    cambios = D.aplicar(p, {"v": 1, "hab": {"punteria": 1400}})
    assert p.j.hab["punteria"] == 2800 and cambios["hab"]["punteria"] == 1400
    assert llamadas == [("punteria", 4, 6)]
    assert p.sis.habilidades.pendientes("punteria") == 1
    llamadas.clear()
    D.aplicar(p, {"v": 1, "hab": {"punteria": 0}})
    assert llamadas == []


def test_captura_filtra_numeros_invalidos(robot):
    p = preparar(robot)
    p.j.animo = float("nan")
    p.j.hab["punteria"] = -1
    p.j.hab["habilidad_del_mod"] = 10 ** 400
    p.tru()["espiritu"] = float("inf")
    d = D.capturar(p)
    assert "animo" not in d["atributos"] and "espiritu" not in d["trucos"]
    assert "punteria" not in d["hab"] and "habilidad_del_mod" not in d["hab"]
    json.dumps(d, allow_nan=False)


def test_control_detecta_una_suma_retirada(robot, monkeypatch):
    p = preparar(robot)
    p.j.animo = 40
    d = D.capturar(p)
    monkeypatch.setattr(D, "_suma", lambda actual, extra: actual)
    D.aplicar(p, d)
    with pytest.raises(AssertionError):
        assert p.j.animo == 80
