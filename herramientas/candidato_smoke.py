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
import runpy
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
    elegir(app, pygame, "Cuerpo a cuerpo")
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


def responder_memoria(app, pygame, acierto):
    reto = app.pila[-1]
    colores = ("rojo", "azul", "verde")
    prefijo, sufijo = "Recuerda: ", ". ¿Cuál era el segundo color?"
    if not reto.titulo.startswith(prefijo) or not reto.titulo.endswith(sufijo):
        raise RuntimeError("No se reconoce la instrucción del club juvenil")
    secuencia = reto.titulo[len(prefijo):-len(sufijo)].split(", ")
    if len(secuencia) != 3 or any(color not in colores for color in secuencia):
        raise RuntimeError("La secuencia del club juvenil no tiene tres colores")
    respuesta = secuencia[1] if acierto else next(c for c in colores if c != secuencia[1])
    elegir(app, pygame, respuesta)


def infancia_publica(app, pygame, recibo):
    from juego import ciclo_vida as C, encuentros, menus_infancia as MI

    app.empezar_partida(None, infancia=True)
    p, menu = app.partida, app.pila[-1]
    C.cuerpo(p)["edad_dias"] = 8 * C.ANIO
    p.cfg["horarios"] = "todo"
    p.dia, p.reloj = 1, 9 * 60
    menu.refrescar(False)
    fichas = {a["id"]: a for a in p.datos["infancia_actividades"]}
    parque, club = fichas["parque_infantil"], fichas["club_juvenil"]
    centro = p.lugares["centro_civico"]
    comprobar(recibo, "childhood_public_venue_binding",
              parque["lugar"] == "parque" and club["lugar"] == centro.id
              and "parque" in p.lugares and centro.get("carta") == "cafeteria")
    antes = p.reloj, p.j.hab["resistencia"], p.j.dinero, p.j.x, p.j.y
    elegir(app, pygame, parque["nombre"])
    comprobar(recibo, "childhood_playground_native_reward",
              app.pila[-1] is menu and p.reloj == antes[0] + 60
              and p.j.hab["resistencia"] == antes[1] + 2
              and (p.j.dinero, p.j.x, p.j.y) == antes[2:]
              and p.j.infancia.datos["ultima_actividad"] == "parque_infantil")

    C.cuerpo(p)["edad_dias"] = 12 * C.ANIO
    menu.refrescar(False)
    abre, cierra, _ = encuentros.horario_local(p, centro)
    p.reloj = cierra * 60 - 59
    antes = p.reloj, copy.deepcopy(p.j.infancia.datos), dict(p.j.hab)
    elegir(app, pygame, club["nombre"])
    espera = app.pila[-1]
    comprobar(recibo, "youth_club_closing_guard",
              espera is not menu
              and any(o.texto == "Esperar a que esta actividad esté disponible" for o in espera.opciones)
              and p.sis.infancia.motivo_lugar("club_juvenil") == "lugar_sin_tiempo"
              and (p.reloj, p.j.infancia.datos, p.j.hab) == antes)
    app.cerrar(espera)

    p.reloj = abre * 60
    iniciales = p.reloj, p.j.hab["punteria"], p.j.infancia.datos.get("vales", 0), p.j.dinero
    elegir(app, pygame, club["nombre"])
    responder_memoria(app, pygame, False)
    comprobar(recibo, "youth_memory_native_practice",
              app.pila[-1] is menu and p.reloj == iniciales[0] + 60
              and (p.j.hab["punteria"], p.j.infancia.datos.get("vales", 0), p.j.dinero) == iniciales[1:])
    elegir(app, pygame, club["nombre"])
    responder_memoria(app, pygame, True)
    ganadas = p.j.hab["punteria"], p.j.infancia.datos.get("vales", 0)
    comprobar(recibo, "youth_memory_native_reward",
              app.pila[-1] is menu and p.reloj == iniciales[0] + 120
              and ganadas == (iniciales[1] + 2, iniciales[2] + 2)
              and p.j.dinero == iniciales[3])
    app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = app.partida
    comprobar(recibo, "youth_memory_save_reload",
              isinstance(app.pila[-1], MI.MenuInfancia) and q.sis.infancia.edad == 12
              and (q.j.hab["punteria"], q.j.infancia.datos.get("vales", 0)) == ganadas
              and q.j.infancia.datos.get("ultima_actividad") == "club_juvenil"
              and q.j.infancia.datos.get("actividades_anuales", {}).get("club_juvenil") == 1)


def situar_centro(p):
    p.salir_interior(silencio=True)
    centro = p.lugares["centro_civico"]
    if p.mundo.id != centro.mapa:
        p.cambiar_mapa(centro.mapa, centro.x, centro.y)
    p.j.x, p.j.y = centro.x, centro.y
    return centro


def vida_publica(app, pygame, recibo):
    from juego import ciclo_vida as C, encuentros, menus_lugar

    p = app.partida
    C.cuerpo(p)["edad_dias"] = 25 * C.ANIO
    p.cfg["horarios"] = "todo"
    p.cfg["vida_realista"] = False
    p.j.dinero, p.j.animo = 10000, 40.0
    centro = situar_centro(p)
    p.dia, p.reloj = 1, encuentros.horario_local(p, centro)[0] * 60
    inicio = p.reloj
    menus_lugar.lugar(p, centro)
    elegir(app, pygame, "Actividades del parque y del centro cívico")
    elegir(app, pygame, "Tertulia del centro cívico")
    comprobar(recibo, "adult_public_native_reward",
              p.reloj == inicio + 60 and p.j.animo == 48.0 and p.j.dinero == 10000
              and p.sis.cuidados_mayores.datos.get("actividades", {}).get("tertulia_mayores") == p.dia)

    app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = app.partida
    centro = situar_centro(q)
    antes = q.reloj, q.j.animo, q.j.dinero
    menus_lugar.lugar(q, centro)
    elegir(app, pygame, "Actividades del parque y del centro cívico")
    elegir(app, pygame, "Tertulia del centro cívico")
    comprobar(recibo, "adult_public_saved_receipt",
              q.sis.cuidados_mayores.datos.get("actividades", {}).get("tertulia_mayores") == q.dia
              and (q.reloj, q.j.animo, q.j.dinero) == antes)
    app.inyectar(pygame.K_ESCAPE)
    q.cfg["vida_realista"] = True
    q.j.hambre = q.j.sed = 80
    q.j.salud = 50
    dinero, reloj, dia = q.j.dinero, q.reloj, q.dia
    precio = int(4 * q.mercado("comida", centro.id))
    elegir(app, pygame, "Cafetería del centro cívico")
    elegir(app, pygame, "Sándwich mixto:")
    comprobar(recibo, "civic_cafe_native_purchase",
              q.j.dinero == dinero - precio and q.j.hambre == 45
              and q.j.sed == 80 and q.j.salud == 62 and (q.dia, q.reloj) == (dia, reloj))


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
        historico = runpy.run_path(str(Path(__file__).with_name("candidato_smoke_historico.py")))["ejecutar"]
        nativas_carretera = runpy.run_path(str(Path(__file__).with_name("candidato_smoke_carretera.py")))
        carretera = nativas_carretera["ejecutar"]
        oficios = runpy.run_path(str(Path(__file__).with_name("candidato_smoke_oficios_barrio.py")))["ejecutar"]
        controles = runpy.run_path(str(Path(__file__).with_name("candidato_smoke_controles.py")))["ejecutar"]
        movimiento = runpy.run_path(str(Path(__file__).with_name("candidato_smoke_movimiento_vehiculo.py")))["ejecutar"]
        musica_personal = runpy.run_path(str(Path(__file__).with_name("candidato_smoke_musica_personal.py")))["ejecutar"]
        familia_diario = runpy.run_path(str(Path(__file__).with_name("candidato_smoke_familia_diario.py")))["ejecutar"]
        protecciones = runpy.run_path(str(Path(__file__).with_name("candidato_smoke_protecciones.py")))["ejecutar"]
        doble = runpy.run_path(str(Path(__file__).with_name("candidato_smoke_doble.py")))["ejecutar"]
        espiritu = runpy.run_path(str(Path(__file__).with_name("candidato_smoke_espiritu.py")))["ejecutar"]
        componentes = runpy.run_path(str(Path(__file__).with_name("candidato_smoke_componentes.py")))["ejecutar"]
        manejadores = preparar(raiz, recibo)
        # main.ya_abierto carga enlinea en Windows antes de preparar el procesador e importar App.
        from juego import componentes_reinicio, enlinea
        comprobar(recibo, "windows_startup_imports",
                  callable(componentes_reinicio.inicio_seguro) and isinstance(enlinea.varias_instancias(), bool))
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
        componentes(app, pygame, recibo, comprobar, elegir)
        infancia(app, pygame, recibo)
        infancia_publica(app, pygame, recibo)
        adulto(app, pygame, recibo)
        vida_publica(app, pygame, recibo)
        historico(app, pygame, recibo, comprobar, elegir)
        carretera(app, pygame, recibo, comprobar, elegir)
        oficios(app, pygame, recibo, comprobar, elegir, nativas_carretera)
        controles(app, pygame, recibo, comprobar, elegir, nativas_carretera)
        movimiento(app, pygame, recibo, comprobar, elegir, nativas_carretera)
        musica_personal(app, pygame, recibo, comprobar, elegir)
        familia_diario(app, pygame, recibo, comprobar, elegir, responder_laser)
        protecciones(app, pygame, recibo, comprobar, elegir, nativas_carretera)
        doble(app, pygame, recibo, comprobar, elegir, nativas_carretera)
        espiritu(app, pygame, recibo, comprobar, elegir, nativas_carretera)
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
    if not recibo["passed"]:
        print(json.dumps({"failed_checks": [c["name"] for c in recibo["checks"] if not c["passed"]],
                          "error": recibo.get("error", "")[:500]}))
    print(json.dumps(dict(passed=recibo["passed"], receipt=str(salida), checks=len(recibo["checks"]))))
    return 0 if recibo["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
