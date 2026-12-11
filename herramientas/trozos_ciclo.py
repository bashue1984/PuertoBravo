"""Reparto explícito del ciclo vital tras recoger la selección real de pytest.

Solo planifica este archivo. Cada proceso vuelve a comprobar la selección completa,
y su recibo y XML deben acreditar todos los nodos asignados, incluso los omitidos.
"""
from collections import Counter
import json
import math
import os
from pathlib import Path
import statistics

import pytest

ARCHIVO = "pruebas/test_ciclo_vida.py"
ANUAL = "test_calendario_real_365_dias_edad_ajustable_y_apagado_sin_recuperacion_retroactiva["
VAR_RECOGER = "PUERTOBRAVO_CICLO_RECOGER"
VAR_PLAN = "PUERTOBRAVO_CICLO_PLAN"
VAR_INDICE = "PUERTOBRAVO_CICLO_INDICE"
VAR_RECIBO = "PUERTOBRAVO_CICLO_RECIBO"
VARIABLES = (VAR_RECOGER, VAR_PLAN, VAR_INDICE, VAR_RECIBO)
_seleccion = []
_empezadas = []


def numero(valor, defecto):
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return defecto
    try:
        n = float(valor)
    except (OverflowError, ValueError):
        return defecto
    return n if math.isfinite(n) and n >= 0 else defecto


def tiempos_validos(valores):
    if not isinstance(valores, dict):
        return {}
    return {k: numero(v, 0) for k, v in valores.items()
            if isinstance(k, str) and numero(v, -1) >= 0}


def argumentos_conocidos(extra):
    # Opciones de plugins, repetición, orden, -x y otros filtros conservan la ruta nativa.
    return not extra or (len(extra) == 2 and extra[0] == "-m"
                         and isinstance(extra[1], str) and bool(extra[1].strip()))


def _nodos(nodos):
    if (not isinstance(nodos, list) or any(not isinstance(n, str)
            or not n.startswith(ARCHIVO + "::") for n in nodos)
            or len(set(nodos)) != len(nodos)):
        raise ValueError("Selección del ciclo vital inválida o duplicada.")
    return nodos


def repartir(nodos, procesos, tiempos):
    nodos = _nodos(nodos)
    if not nodos or procesos < 1:
        raise ValueError("No hay procesos o nodos que repartir.")
    tiempos = tiempos_validos(tiempos)
    conocidos = [tiempos[n] for n in nodos if n in tiempos and tiempos[n] > 0]
    normal = statistics.median(conocidos) if conocidos else 1.0
    pesos = {n: max(.001, tiempos.get(n, 300.0 if n.split("::")[-1].startswith(ANUAL) else normal))
             for n in nodos}
    grupos = [[] for _ in range(min(procesos, len(nodos)))]
    cargas = [0.0] * len(grupos)
    for n in sorted(nodos, key=lambda n: -pesos[n]):
        indice = min(range(len(grupos)), key=lambda i: (cargas[i], i))
        grupos[indice].append(n)
        cargas[indice] += pesos[n]
    orden = {n: i for i, n in enumerate(nodos)}
    for g in grupos:
        g.sort(key=orden.__getitem__)
    plan = dict(formato=1, archivo=ARCHIVO, seleccion=nodos, grupos=grupos, cargas=cargas)
    validar(plan)
    return plan


def validar(plan):
    if (not isinstance(plan, dict) or plan.get("formato") != 1
            or plan.get("archivo") != ARCHIVO):
        raise ValueError("Plan del ciclo vital inválido.")
    seleccion = _nodos(plan.get("seleccion"))
    grupos = plan.get("grupos")
    if (not isinstance(grupos, list) or not grupos
            or any(not isinstance(g, list) or not g for g in grupos)):
        raise ValueError("El plan contiene un grupo vacío o inválido.")
    for g in grupos:
        _nodos(g)
    if Counter(n for g in grupos for n in g) != Counter(seleccion):
        raise ValueError("El plan omite o repite pruebas recogidas.")
    return plan


def escribir(ruta, valor):
    Path(ruta).write_text(json.dumps(valor, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def leer(ruta):
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


def recogida(ruta, codigo):
    informe = leer(ruta)
    if (codigo not in (0, 5) or informe.get("codigo") != codigo
            or informe.get("errores") != 0):
        raise ValueError("La recogida del ciclo vital no terminó correctamente.")
    nodos = _nodos(informe.get("seleccion"))
    if bool(nodos) != (codigo == 0):
        raise ValueError("El código de recogida no corresponde a sus nodos.")
    return nodos


def comprobar_resultado(plan, indice, recibo, resultado, completo):
    esperadas = validar(plan)["grupos"][indice]
    try:
        r = leer(recibo)
        if not isinstance(r, dict):
            raise ValueError("Recibo de ejecución inválido.")
        if (not completo or r.get("codigo") != resultado.codigo
                or Counter(r.get("seleccion", [])) != Counter(esperadas)
                or Counter(r.get("empezadas", [])) != Counter(esperadas)
                or Counter(resultado.casos_junit) != Counter(esperadas)):
            raise ValueError("No coinciden la selección, ejecución y resultados del trozo.")
    except (OSError, ValueError, TypeError) as exc:
        resultado.fallidas.append((ARCHIVO, "recibo de ejecución incompleto", str(exc)))


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_collection_modifyitems(session, config, items):
    # La salida del wrapper sucede después de los filtros nativos (-k, -m y conftest).
    yield
    global _seleccion
    if not (os.environ.get(VAR_RECOGER) or os.environ.get(VAR_PLAN)):
        return
    _seleccion = [i.nodeid for i in items]
    if os.environ.get(VAR_PLAN):
        try:
            plan = validar(leer(os.environ[VAR_PLAN]))
            indice = int(os.environ[VAR_INDICE])
            if not 0 <= indice < len(plan["grupos"]):
                raise ValueError("Índice de trozo inválido.")
            if Counter(_seleccion) != Counter(plan["seleccion"]):
                raise ValueError("La recogida ha cambiado después de planificar los trozos.")
            elegidas = set(plan["grupos"][indice])
        except (OSError, ValueError, TypeError, KeyError) as exc:
            raise pytest.UsageError(str(exc)) from exc
        fuera = [i for i in items if i.nodeid not in elegidas]
        items[:] = [i for i in items if i.nodeid in elegidas]
        _seleccion = [i.nodeid for i in items]
        if fuera:
            config.hook.pytest_deselected(items=fuera)


def pytest_configure(config):
    global _seleccion, _empezadas
    _seleccion, _empezadas = [], []


def pytest_runtest_logstart(nodeid, location):
    if os.environ.get(VAR_RECIBO):
        _empezadas.append(nodeid)


def pytest_sessionfinish(session, exitstatus):
    if os.environ.get(VAR_RECOGER):
        escribir(os.environ[VAR_RECOGER], dict(seleccion=_seleccion, codigo=int(exitstatus),
                                              errores=session.testsfailed))
    if os.environ.get(VAR_RECIBO):
        escribir(os.environ[VAR_RECIBO], dict(seleccion=_seleccion, empezadas=_empezadas,
                                             codigo=int(exitstatus)))
