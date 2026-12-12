"""Simulador sin pantalla: juega una partida unos días sola y dice qué ha pasado (1.8.6, issue 146).

Para quien hace mods: con tus mods en la carpeta de siempre, arranca una partida nueva sin ventana ni sonido, deja pasar los
días (y las horas, para que salten los eventos de cada hora) y al final escribe un informe: los eventos públicos que han
saltado, las reglas del mundo que se han cumplido, los errores de los mods al cargar y si algo ha fallado por el camino.

Uso:
    .venv\\Scripts\\python.exe herramientas\\simular_dias.py [días] [--sin-mods] [--informe archivo.txt]

De serie, 30 días. El informe sale por pantalla y, con --informe, también a un archivo.
"""
import argparse
import collections
import os
import sys
import traceback

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)


def simular(dias=30, con_mods=True):
    """Devuelve el informe, en líneas."""
    from juego.app import App
    from juego import mundo as M, reglas as RG
    app = App(pruebas=True)
    app.cfg["confirmar_robo"] = "no"
    lineas = []
    try:
        errores_mods = M.cargar_datos(con_mods=con_mods, traducir=False).get("errores_mods", []) if con_mods else []
        p = app.nueva_partida_directa() if hasattr(app, "nueva_partida_directa") else _nueva(app)
        eventos = collections.Counter()
        p.eventos.escuchar("evento", lambda cual, datos: eventos.update([cual]))
        fallos = []
        for _ in range(int(dias) * 24):
            try:
                p.pasar_horas(1)
                for _ in range(3):
                    app.paso(1 / 2)
            except Exception:                                    # lo que falle se apunta y se sigue: es un informe
                fallos.append(traceback.format_exc(limit=4))
        reglas = {k: v for k, v in p.j.reglas_mundo.veces.items()}
        lineas.append(f"Días simulados: {dias}. Día de la partida al acabar: {p.dia}.")
        lineas.append(f"Mods con problemas al cargar: {len(errores_mods)}.")
        lineas += [f"  {e}" for e in errores_mods]
        lineas.append("Eventos públicos que han saltado:")
        lineas += [f"  {n}: {c}" for n, c in eventos.most_common()]
        lineas.append(f"Reglas del mundo cumplidas ({len(reglas)} de {len(RG.reglas())}):")
        lineas += [f"  {n}: {c} veces" for n, c in sorted(reglas.items(), key=lambda x: -x[1])]
        nunca = [r["id"] for r in RG.reglas() if r["id"] not in reglas]
        if nunca:
            lineas.append("Reglas que no se han cumplido nunca: " + ", ".join(nunca))
        lineas.append(f"Fallos por el camino: {len(fallos)}.")
        lineas += fallos[:5]
    finally:
        try:
            app.radio.cancelar()
            app.ambiente.cancelar()
            app.mez.cerrar()
        except Exception:
            pass
    return lineas


def _nueva(app):
    """Una partida nueva con el primer personaje, como la empieza alguien desde el menú."""
    import pygame
    from juego.menus import Menu, Dialogo
    m = app.pila[-1]
    m.i = next(k for k, o in enumerate(m.opciones) if "Nueva partida" in str(o.texto) or "New game" in str(o.texto))
    app.inyectar(pygame.K_RETURN, 0, "")
    for _ in range(40):
        cima = app.pila[-1]
        if isinstance(cima, Dialogo):
            app.inyectar(pygame.K_ESCAPE, 0, "")
        elif isinstance(cima, Menu) and cima is not app.pila[0] and app.partida is None:
            app.inyectar(pygame.K_RETURN, 0, "")
        elif isinstance(cima, Menu) and not cima.escapable and cima is not app.pila[0]:
            cima.i = len(cima.opciones) - 1
            app.inyectar(pygame.K_RETURN, 0, "")
        else:
            break
    return app.partida


def main():
    ap = argparse.ArgumentParser(description="Juega una partida sola unos días y dice qué ha pasado.")
    ap.add_argument("dias", nargs="?", type=int, default=30)
    ap.add_argument("--sin-mods", action="store_true")
    ap.add_argument("--informe")
    a = ap.parse_args()
    lineas = simular(a.dias, not a.sin_mods)
    texto = "\n".join(lineas)
    print(texto)
    if a.informe:
        with open(a.informe, "w", encoding="utf-8") as f:
            f.write(texto + "\n")


if __name__ == "__main__":
    main()
