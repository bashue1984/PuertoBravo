"""Perfil diagnóstico acotado; no sustituye las tres simulaciones anuales."""
import cProfile
import pstats
import time
from pruebas.test_ciclo_vida import _base, _persona


def test_perfil_tres_dias_nativos(robot, monkeypatch):
    p = _base(robot, monkeypatch)
    _persona(p)
    perfil = cProfile.Profile()
    perfil.enable()
    inicio = time.perf_counter()
    try:
        for n in range(3):
            antes = time.perf_counter()
            p.pasar_horas(24)
            print("DIA_PERFIL", n + 1, "segundos", round(time.perf_counter() - antes, 4),
                  "personas", len(p.personas), "dia", p.dia, "reloj", p.reloj, flush=True)
    finally:
        perfil.disable()
        print("TOTAL_PERFIL", round(time.perf_counter() - inicio, 4), flush=True)
        pstats.Stats(perfil).strip_dirs().sort_stats("cumulative").print_stats(35)
        pstats.Stats(perfil).strip_dirs().sort_stats("tottime").print_stats(20)
