"""Coste y progresión de abrir, adquirir y mejorar varios títulos sin abandonar el menú."""
import time
import os

import pygame

from juego import patrimonio_epocas as P, produccion_anexos as A
from pruebas.test_historica import partida, pasado


def test_inmuebles_consecutivos(robot):
    p = partida(robot, permitir_trucos=False, produccion_temporal=True, suenos_noche=False, vida_realista=False)
    pasado(p)
    p.j.dinero = 100000000
    profundidad = len(p.app.pila)
    eventos = len(p.eventos._oyentes.get("pasar_horas", []))
    mapa = p.mundo
    if os.environ.get("PB_PERFIL_MENU"):
        import cProfile
        import pstats
        perfil = cProfile.Profile()
        perfil.enable()
    for tipo in ("negocio", "casa"):
        lugares = [l for l in p.lugares.values() if l.tipo == tipo and p.mapas[l.mapa].epoca is None
                   and l.id not in p.j.propiedades and not p.sis.herencias_hogares.ajena(l.id)
                   and (tipo != "negocio" or l.get("ingresos", 0))]
        assert len(lugares) >= 3
        for i, l in enumerate(lugares[:3]):
            P.menu_inmueble(p, l)
            m = p.app.pila[-1]
            for accion in ("Comprar el inmueble:", "Instalar anexo de producción:", "Añadir banco de armas:"):
                m.i = next(n for n, op in enumerate(m.opciones) if op.texto.startswith(accion))
                antes = time.perf_counter()
                p.app.inyectar(pygame.K_RETURN)
                print("DEED_MS", tipo, i + 1, accion.split()[0], round((time.perf_counter() - antes) * 1000, 2),
                      len(p.personas), len(p.j.propiedades), flush=True)
                assert p.app.pila[-1] is m and p.mundo is mapa and P.propio(p, l.id)
                assert len(p.eventos._oyentes.get("pasar_horas", [])) == eventos
                assert not any(op.texto.startswith(accion) for op in m.opciones)
            assert A.taller(p, l)["armas"]
            p.app.inyectar(pygame.K_ESCAPE)
            assert len(p.app.pila) == profundidad
    if os.environ.get("PB_PERFIL_MENU"):
        perfil.disable()
        pstats.Stats(perfil).strip_dirs().sort_stats("cumtime").print_stats(32)
