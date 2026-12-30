"""Los cuatro deportes de Aurora y sus cuatro juegos de ingenio tienen solución por turnos."""
import itertools
import random
from copy import deepcopy

import pytest

from juego import juegos_aurora as J


def _resolver(m, e):
    if m == "remo":
        impulso = e["campana"] - e["pos"] - e["corriente"]
        return str(max(-1, min(1, impulso)))
    if m == "concha":
        suma = e["blanco"] - e["marea"]
        return str((suma - e["lanzamiento"]) if e["lanzamiento"] else suma // 2)
    if m == "raices":
        return "alta" if e["semillas"][0] == 3 else "baja"
    if m == "soles":
        if e["sol"][0] != e["defensa"]:
            return str(e["sol"][0])
        if e["curva"]:
            return "curva"
        return str(next(i for i in range(1, 4) if i not in e["sol"][:2]))
    if m == "eco":
        return str(e["voces"][-1 - e["devueltas"]])
    if m == "nacar":
        return str(next(i for i in range(3) if e["fila"][i] > e["fila"][i + 1]))
    if m == "riego":
        for n in range(1, e["quedan"] + 1):
            for plan in itertools.combinations(range(4), n):
                if all((int(flor) + sum(abs(i - j) <= 1 for j in plan)) % 2 for i, flor in enumerate(e["flores"])):
                    return str(plan[0])
        raise AssertionError("El jardín no tiene solución.")
    return {(1, 1): "ambas", (0, 1): "segunda", (1, 0): "primera"}[tuple(n % 2 for n in e["lunas"])]


@pytest.mark.parametrize("modalidad", J.MODALIDADES)
def test_se_puede_ganar_y_perder_y_el_final_es_firme(modalidad):
    f = {"modalidad": modalidad}
    resultados = set()
    for semilla in range(50):
        for resolver in (False, True):
            azar = random.Random(semilla)
            e = J.iniciar(f, azar)
            for _ in range(12):
                assert J.situacion(f, e)
                ops = J.acciones(f, e)
                assert len(ops) == len(dict(ops)) == len({nombre for _, nombre in ops}) > 0
                clave = _resolver(modalidad, e) if resolver else azar.choice(ops)[0]
                assert clave in dict(ops)
                texto, resultado = J.jugar(f, e, clave, azar)
                assert texto
                if resultado is not None:
                    break
            assert resultado in ("victoria", "derrota")
            if resolver:
                assert resultado == "victoria", (semilla, e)
            resultados.add(resultado)
            antes = deepcopy(e)
            assert not J.acciones(f, e)
            assert J.situacion(f, e) == texto
            assert J.jugar(f, e, clave, azar) == ("", None)
            assert e == antes
    assert resultados == {"victoria", "derrota"}


def test_accion_caducada_no_consume_impulsos_ni_azar():
    azar = random.Random(9)
    f = dict(modalidad="raices")
    e = J.iniciar(f, azar)
    J.jugar(f, e, "alta", azar)
    assert e["cargas"] == 1 and "alta" not in dict(J.acciones(f, e))
    antes = deepcopy(e), azar.getstate()
    assert J.jugar(f, e, "alta", azar) == ("", None)
    assert antes == (e, azar.getstate())


def test_el_portero_recuerda_la_puerta_y_no_se_repite_la_curva():
    azar = random.Random(4)
    f = dict(modalidad="soles")
    e = J.iniciar(f, azar)
    puerta = e["sol"][0]
    J.jugar(f, e, str(puerta), azar)
    assert e["defensa"] == puerta and e["puntos"] == 2
    J.jugar(f, e, "curva", azar)
    assert e["puntos"] == 4 and "curva" not in dict(J.acciones(f, e))
    J.jugar(f, e, str(puerta), azar)
    assert e["puntos"] == 4


def test_ecos_que_se_pueden_releer_y_un_fallo_termina_solo_su_serie():
    f = dict(modalidad="eco")
    azar = random.Random(0)
    e = J.iniciar(f, azar)
    frase = J.situacion(f, e)
    assert frase == J.situacion(f, e) and frase.count("voz ") == 4
    mal = str((e["voces"][-1] + 1) % 3)
    texto, fin = J.jugar(f, e, mal, azar)
    assert "rompe" in texto and not fin and e["serie"] == 2 and e["puntos"] == 0
    assert len(e["voces"]) == 4 and e["devueltas"] == 0
