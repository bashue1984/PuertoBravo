"""Comprueba una copia desechable del juego compilado, sin importar las fuentes.

Uso: python -I -S herramientas/candidato_smoke.py RUNTIME_ABSOLUTO RECIBO_ABSOLUTO
El proceso que lo llama impone el plazo máximo y conserva la carpeta distribuible.
"""
import argparse
import copy
import importlib
import json
import os
from pathlib import Path
import sys
import traceback


def comprobar(recibo, nombre, condicion, **detalle):
    recibo["checks"].append(dict(name=nombre, passed=bool(condicion), **detalle))
    if not condicion:
        raise RuntimeError("Falla la comprobación: " + nombre)


def preparar(raiz, recibo):
    comprobar(recibo, "isolated_no_site", sys.flags.isolated and sys.flags.no_site)
    lib = raiz / "lib"
    comprobar(recibo, "runtime_files",
              (raiz / "PuertoBravo.exe").is_file() and (lib / "juego" / "__init__.pyc").is_file()
              and (raiz / "data" / "componentes_base_comunidad.json").is_file())
    prefijos = ("juego", "editor", "servidor", "panel_servidor", "numpy", "pygame", "sounddevice", "soundfile")
    comprobar(recibo, "no_preloaded_game",
              not any(n.split(".")[0] in prefijos for n in sys.modules))
    base_python = Path(sys.base_prefix).resolve()
    rutas_python = [
        entrada for entrada in sys.path
        if entrada and Path(entrada).resolve().is_relative_to(base_python)
        and "site-packages" not in Path(entrada).parts
    ]
    comprobar(recibo, "host_stdlib_available", bool(rutas_python))
    rutas_compiladas = [str(lib)]
    if (lib / "library.zip").is_file():
        rutas_compiladas.append(str(lib / "library.zip"))
    sys.path[:] = rutas_compiladas + rutas_python
    sys.frozen = True
    sys.executable = str(raiz / "PuertoBravo.exe")
    os.chdir(raiz)
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    os.environ["SDL_AUDIODRIVER"] = "dummy"
    os.environ["PUERTOBRAVO_IDIOMA"] = "es"
    os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"
    # Se conservan los objetos hasta que hayan terminado todos los hilos nativos.
    manejadores = [os.add_dll_directory(str(ruta)) for ruta in (raiz, lib) if ruta.is_dir()]
    recibo["search_path"] = list(sys.path)
    return manejadores


def procedencias(raiz, recibo):
    lib, antigua = raiz / "lib", raiz / "lib_antiguo"
    propias, bibliotecas, fallos = {}, {}, []
    prefijos = ("juego", "editor", "servidor", "panel_servidor")
    for nombre, modulo in sorted(list(sys.modules.items())):
        primero = nombre.split(".")[0]
        if primero == "pruebas":
            fallos.append(nombre + ": se importaron pruebas del código fuente")
        if primero not in prefijos:
            continue
        archivo = getattr(modulo, "__file__", "")
        ruta = Path(archivo).resolve() if archivo else None
        propias[nombre] = str(ruta) if ruta else None
        if ruta is None or ruta.suffix.lower() != ".pyc" or not ruta.is_relative_to(lib) or not ruta.is_file():
            fallos.append(nombre + ": " + str(ruta))
    for nombre in ("numpy", "pygame", "sounddevice", "soundfile"):
        modulo = sys.modules.get(nombre)
        archivo = getattr(modulo, "__file__", "") if modulo is not None else ""
        ruta = Path(archivo).resolve() if archivo else None
        bibliotecas[nombre] = str(ruta) if ruta else None
        if ruta is None or not (ruta.is_relative_to(lib) or ruta.is_relative_to(antigua)):
            fallos.append(nombre + ": biblioteca ausente o ajena a la compilación")
    recibo["modules"] = propias
    recibo["libraries"] = bibliotecas
    comprobar(recibo, "compiled_module_provenance",
              bool(propias) and not fallos, failures=fallos, count=len(propias))


def elegir(app, pygame, texto):
    menu = app.pila[-1]
    indices = [i for i, opcion in enumerate(menu.opciones) if opcion.texto.startswith(texto)]
    if len(indices) != 1:
        raise RuntimeError("No hay una única opción: " + texto)
    menu.i = indices[0]
    app.inyectar(pygame.K_RETURN)
    return menu


def responder_laser(app, pygame, acierto):
    reto = app.pila[-1]
    lados = ("izquierda", "centro", "derecha")
    indices = [i for i, lado in enumerate(lados) if "a tu " + lado + "." in reto.titulo]
    if len(indices) != 1 or len(reto.opciones) < 3:
        raise RuntimeError("No se reconoce la instrucción del láser tag: " + reto.titulo)
    indice = indices[0] if acierto else (indices[0] + 1) % 3
    reto.i = indice
    accion = reto.opciones[indice].accion
    app.inyectar(pygame.K_RETURN)
    return accion


def infancia(app, pygame, recibo):
    from juego import ciclo_vida as C, menus_infancia as MI

    app.cfg["vida_realista"] = False
    app.cfg["velocidad_edad"] = 1.0
    app.cfg["brotes_ficticios"] = False
    app.cfg["brotes_delictivos"] = False
    app.cfg["permitir_trucos"] = False
    app.empezar_partida(None, infancia=True)
    p = app.partida
    comprobar(recibo, "childhood_birth",
              isinstance(app.pila[-1], MI.MenuInfancia) and p.sis.infancia.edad == 0)
    C.cuerpo(p)["edad_dias"] = 10 * C.ANIO
    app.pila[-1].refrescar(False)
    ficha = next(a for a in p.datos["infancia_actividades"] if a["id"] == "laser_tag")
    habilidad = ficha["habilidad"]
    iniciales = p.j.hab[habilidad], p.j.infancia.datos.get("vales", 0)
    elegir(app, pygame, ficha["nombre"])
    comprobar(recibo, "challenge_open_has_no_reward",
              (p.j.hab[habilidad], p.j.infancia.datos.get("vales", 0)) == iniciales)
    responder_laser(app, pygame, False)
    comprobar(recibo, "wrong_answer_is_practice",
              isinstance(app.pila[-1], MI.MenuInfancia)
              and (p.j.hab[habilidad], p.j.infancia.datos.get("vales", 0)) == iniciales)
    elegir(app, pygame, ficha["nombre"])
    anterior = responder_laser(app, pygame, True)
    ganadas = p.j.hab[habilidad], p.j.infancia.datos.get("vales", 0)
    esperadas = min(6000.0, iniciales[0] + ficha["experiencia"]), iniciales[1] + ficha["premios"]
    comprobar(recibo, "correct_answer_rewards_once", ganadas == esperadas)
    anterior()
    comprobar(recibo, "resolved_callback_has_no_second_reward",
              (p.j.hab[habilidad], p.j.infancia.datos.get("vales", 0)) == ganadas)
    edad = p.sis.infancia.edad
    guardada = copy.deepcopy(p.a_dict())
    app.empezar_partida(guardada)
    q = app.partida
    comprobar(recibo, "childhood_save_reload",
              isinstance(app.pila[-1], MI.MenuInfancia) and q.sis.infancia.edad == edad
              and (q.j.hab[habilidad], q.j.infancia.datos.get("vales", 0)) == ganadas
              and q.j.infancia.datos.get("ultima_actividad") == "laser_tag")


def adulto(app, pygame, recibo):
    from juego import combate_sin_armas as S
    from juego.menus import Dialogo, Menu

    app.empezar_partida(None)
    p = app.partida
    for _ in range(40):
        cima = app.pila[-1]
        if isinstance(cima, Dialogo):
            app.inyectar(pygame.K_ESCAPE)
        elif isinstance(cima, Menu) and not cima.escapable and cima is not app.pila[0]:
            cima.i = len(cima.opciones) - 1
            app.inyectar(pygame.K_RETURN)
        else:
            break
    comprobar(recibo, "normal_adult_start", app.pila[-1] is p and not p.sis.infancia.activa())
    dinero, armas = p.j.dinero, set(p.j.armas)
    app.inyectar(pygame.K_i)
    elegir(app, pygame, "Armas")
    elegir(app, pygame, "Combate sin armas")
    elegir(app, pygame, "Pies: dar patadas")
    comprobar(recibo, "inventory_kick_selection",
              app.pila[-1] is p and p.j.arma == "punos" and S.estilo(p.j) == "patadas"
              and p.arma()["id"] == "punos" and p.arma()["dano"] > p.armas_d["punos"]["dano"]
              and p.j.dinero == dinero and set(p.j.armas) == armas)
    guardada = copy.deepcopy(p.a_dict())
    app.empezar_partida(guardada)
    q = app.partida
    comprobar(recibo, "unarmed_style_save_reload",
              not q.sis.infancia.activa() and q.j.arma == "punos" and S.estilo(q.j) == "patadas"
              and q.arma()["dano"] > q.armas_d["punos"]["dano"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", type=Path)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    if not args.runtime.is_absolute() or not args.receipt.is_absolute():
        parser.error("Las dos rutas deben ser absolutas")
    raiz, salida = args.runtime.resolve(), args.receipt.resolve()
    recibo = dict(schema=1, kind="compiled-library-smoke", runtime=str(raiz),
                  python=sys.version, passed=False, checks=[], modules={}, libraries={})
    app, manejadores = None, []
    try:
        comprobar(recibo, "windows_runtime", os.name == "nt")
        manejadores = preparar(raiz, recibo)
        from juego import NOMBRE, VERSION, VERSION_BASE, edicion_comunidad, procesador
        recibo.update(name=NOMBRE, version=VERSION, version_base=VERSION_BASE)
        comprobar(recibo, "community_identity", edicion_comunidad.validar(str(raiz))["version"] == VERSION)
        comprobar(recibo, "bundled_numpy_loads", procesador.preparar(), numpy=procesador.resumen())
        import pygame
        from juego.app import App
        # Si alguna biblioteca faltase, -I -S no permite suplirla con las del entorno.
        importlib.import_module("sounddevice")
        importlib.import_module("soundfile")
        procedencias(raiz, recibo)
        app = App(pruebas=True)
        infancia(app, pygame, recibo)
        adulto(app, pygame, recibo)
    except Exception as error:
        recibo["error"] = type(error).__name__ + ": " + str(error)
        recibo["traceback"] = traceback.format_exc()
    finally:
        if app is not None:
            try:
                app.cerrar_todo()
                recibo["checks"].append(dict(name="game_workers_closed", passed=True))
            except Exception as error:
                recibo["cleanup_error"] = type(error).__name__ + ": " + str(error)
                recibo["checks"].append(dict(name="game_workers_closed", passed=False))
        if manejadores:
            try:
                procedencias(raiz, recibo)
            except Exception as error:
                recibo.setdefault("error", type(error).__name__ + ": " + str(error))
            for manejador in manejadores:
                try:
                    manejador.close()
                except OSError as error:
                    recibo["cleanup_error"] = type(error).__name__ + ": " + str(error)
        recibo["passed"] = (not recibo.get("error") and not recibo.get("cleanup_error")
                            and bool(recibo["checks"]) and all(c["passed"] for c in recibo["checks"]))
        salida.parent.mkdir(parents=True, exist_ok=True)
        salida.write_text(json.dumps(recibo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(passed=recibo["passed"], receipt=str(salida), checks=len(recibo["checks"]))))
    return 0 if recibo["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
