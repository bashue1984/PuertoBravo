"""Robot que juega todas las misiones de principio a fin (herramienta de revisión). No es una prueba de la batería: no
comprueba nada, apunta lo que pasa en cada misión. Se lanza a mano:

    .venv\\Scripts\\python.exe herramientas\\robot_misiones.py [opciones de pytest]

Tarda; mejor en varias tandas a la vez, ROBOT_TANDA=0/6 ... 5/6. ROBOT_ADULTOS=1 juega también
las de adultos. Luego se mira ROBOT_SALIDA: «cumplida», o el motivo, las notas y los avisos del registro de cada misión.
Lo que no sabe hacer el robot y no es un fallo: el ejercicio del radar del tutorial, y apartarse de las vías cuando el
que sigues las cruza (un jugador oye el tren y espera).

Hace lo que haría un jugador, pero sin pericia: se planta en cada sitio (en la calzada si va en vehículo), se sube a los
vehículos de la misión, abate a los enemigos, coge los objetos, despista a la policía, sigue a la distancia justa...
Apunta lo que no se puede cumplir, las excepciones y las incongruencias. Se reparte en tandas con ROBOT_TANDA=i/n y
ROBOT_OPCION=k (la opción que se elige en cada decisión). Escribe ROBOT_SALIDA (json, una línea por misión)."""
import json
import logging
import math
import os
import traceback

import pygame
import pytest

TANDA = os.environ.get("ROBOT_TANDA", "0/1")
OPCION = int(os.environ.get("ROBOT_OPCION", "1"))
SALIDA = os.environ.get("ROBOT_SALIDA", os.path.join(os.environ.get("TEMP", "."), "robot_misiones.jsonl"))
SOLO = [s for s in os.environ.get("ROBOT_SOLO", "").split(",") if s]
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _ids():
    import glob
    ids = []

    def walk(o):
        if isinstance(o, dict):
            if "pasos" in o and "id" in o and isinstance(o["pasos"], list):
                ids.append(o["id"])
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for x in o:
                walk(x)
    for f in sorted(glob.glob(os.path.join(RAIZ, "data", "**", "*.json"), recursive=True)):
        if "informes" in f or os.path.basename(f) == "suenos_noche.json":    # los sueños también tienen pasos, y no son misiones
            continue
        try:
            walk(json.load(open(f, encoding="utf-8")))
        except Exception:
            pass
    ids = sorted(set(ids))
    if SOLO:
        return [i for i in ids if i in SOLO]
    i, n = map(int, TANDA.split("/"))
    return ids[i::n]


class _Registro(logging.Handler):
    def __init__(self):
        super().__init__(logging.WARNING)
        self.lineas = []

    def emit(self, r):
        try:
            self.lineas.append(f"{r.levelname} {r.name}: {r.getMessage()}"[:600] + (("\n" + "".join(traceback.format_exception(*r.exc_info))[-1500:]) if r.exc_info else ""))
        except Exception:
            pass


@pytest.mark.parametrize("ident", _ids())
def test_robot(robot, ident):
    reg = _Registro()
    logging.getLogger().addHandler(reg)
    notas, err = [], None
    if os.environ.get("ROBOT_ADULTOS"):
        robot.app.cfg["adultos"] = True
        robot.app.aplicar_adultos()
    p = robot.nueva_partida()
    m = next((m for m in p.datos["misiones"] if m["id"] == ident), None)
    res = {"id": ident, "opcion": OPCION}
    try:
        if m is None:
            res["estado"] = "no_cargada"
            return
        res["titulo"] = m.get("titulo")
        _jugar(robot, p, m, notas, res)
    except Exception:
        err = traceback.format_exc()[-3000:]
        res["estado"] = "excepcion_robot"
    finally:
        logging.getLogger().removeHandler(reg)
        res["notas"] = notas
        res["log"] = reg.lineas[-30:]
        res["error"] = err
        res["dicho"] = robot.dicho()[-1200:]
        with open(SALIDA, "a", encoding="utf-8") as f:
            f.write(json.dumps(res, ensure_ascii=False, default=str) + "\n")


def _todas_las_decisiones(p, k):
    for mm in p.datos["misiones"]:
        for q in mm.get("pasos", []):
            if isinstance(q, dict) and q.get("tipo") == "decision" and q.get("clave"):
                n = len(q.get("opciones") or [])
                if n:
                    p.decisiones[q["clave"]] = {"opcion": min(k, n), "texto": "", "mision": mm["id"]}


def _a_mapa(p, l):
    if l.mapa != p.mundo.id:
        p.cambiar_mapa(l.mapa, l.x, l.y)


def _calle(p, l):
    x, y, _ = p.mundo.plaza_junto_a(l)
    return float(x), float(y)


def _poner_veh(p, x, y):
    v = p.j.veh
    v.x, v.y, v.vel = x, y, 0.0
    p.j.x, p.j.y = x, y


def _a_pie(p, x, y):
    if p.j.veh:
        p.salir_vehiculo(forzado=True)
    p.j.x, p.j.y = x, y


def _dar_coche(p):
    if p.j.veh is not None or p.mundo.tipo == "mar":
        return
    modelo = "sedan" if "sedan" in p.modelos else next(k for k, mo in p.modelos.items() if mo.get("tipo", "coche") == "coche")
    x, y = p.mundo.punto_libre(p.j.x, p.j.y)
    v = p.crear_vehiculo(modelo, x, y, 0, "aparcado")
    p._subir(v, False, callar=True)


def _en_vias(p, x, y):
    m = p.mundo
    return any(callable(getattr(m, n, None)) and getattr(m, n)(x, y) for n in ("en_via", "en_via_tren"))


def _jugar(robot, p, m, notas, res):
    from juego.menus import Menu, Dialogo
    _todas_las_decisiones(p, OPCION)
    p.cfg["sin_policia"] = False
    lugar = p.lugares.get(m.get("lugar", ""))
    if lugar is not None:
        _a_mapa(p, lugar)
        p.teletransportar(*_calle(p, lugar))
    hechas0 = p.j.stats.get("misiones", 0)
    p.iniciar_mision(m)
    pasos_vistos, ultimo, quieto = [], None, 0
    seguir_ok = {}
    for f in range(60000):                                   # hasta media hora de juego
        robot.frames(1)
        cima = robot.app.pila[-1]
        if cima is not p:
            ms = p.mision
            if isinstance(cima, Menu) and ms and 0 <= ms["paso"] < len(ms["def"]["pasos"]) and ms["def"]["pasos"][ms["paso"]]["tipo"] == "decision":
                cima.i = min(OPCION - 1, len(cima.opciones) - 1)
                robot.tecla(pygame.K_RETURN)
            elif isinstance(cima, (Menu, Dialogo)):
                robot.saltar_dialogos()
                if robot.app.pila[-1] is not p and isinstance(robot.app.pila[-1], Menu):
                    robot.tecla(pygame.K_ESCAPE)
            else:
                robot.tecla(pygame.K_ESCAPE)
            continue
        ms = p.mision
        if ms is None:
            break
        if not 0 <= ms["paso"] < len(ms["def"]["pasos"]):
            continue
        q = ms["def"]["pasos"][ms["paso"]]
        tipo = q["tipo"]
        clave = (ms["paso"], tipo)
        if clave != ultimo:
            pasos_vistos.append(f"{ms['paso']}:{tipo}@{f}")
            ultimo, quieto = clave, 0
        quieto += 1
        if quieto == 20000:
            notas.append(f"paso {ms['paso']} ({tipo}) sin terminar tras 20000 fotogramas")
        if f % 5:
            continue
        try:
            _actuar(p, ms, q, tipo, notas, seguir_ok)
        except Exception:
            notas.append("robot: " + traceback.format_exc()[-800:])
            break
    res["pasos"] = pasos_vistos
    hecha = p.j.stats.get("misiones", 0) > hechas0
    d = robot.dicho()
    if p.mision is not None:
        res["estado"] = "colgada"
        res["paso_final"] = p.mision["paso"]
    elif hecha:
        res["estado"] = "cumplida"
    else:
        res["estado"] = "fallida"
        k = d.rfind("Misión fallida")
        res["motivo"] = d[k:k + 200] if k >= 0 else "?"


def _actuar(p, ms, q, tipo, notas, est):
    j = p.j
    l = p._lugar_paso(q)
    if ms.get("pendiente") and l is not None and l.mapa != p.mundo.id and tipo != "policia":
        if j.veh is not None and j.veh is not ms.get("veh") and tipo not in ("entregar",):
            pass
        _a_mapa(p, l)
        return
    if tipo == "ir":
        if l is None:
            return
        _a_mapa(p, l)
        if j.veh:
            cx, cy = _calle(p, l)
            if math.hypot(cx - l.x, cy - l.y) > 17 and "ir_lejos" not in est:
                est["ir_lejos"] = True
                notas.append(f"ir {l.id}: la calzada queda a {math.hypot(cx - l.x, cy - l.y):.0f} m; hay que bajarse")
            _a_pie(p, l.x, l.y) if math.hypot(cx - l.x, cy - l.y) > 17 else _poner_veh(p, cx, cy)
        else:
            _a_pie(p, l.x, l.y)
    elif tipo == "robar":
        v = ms.get("veh")
        if v is not None and j.veh is not v:
            _a_pie(p, v.x, v.y)
            v.cerrado = False
            p._subir(v, True, callar=True)
    elif tipo == "entregar":
        v = ms.get("veh")
        if v is None or l is None:
            return
        if j.veh is not v:
            _a_pie(p, v.x, v.y)
            p._subir(v, False, callar=True)
            return
        _a_mapa(p, l)
        cx, cy = _calle(p, l)
        cerca = 32 if v.modelo.get("vuela") else 18
        if math.hypot(cx - l.x, cy - l.y) > cerca and "ent_lejos" not in est:
            est["ent_lejos"] = True
            notas.append(f"ENTREGAR {l.id}: la calzada queda a {math.hypot(cx - l.x, cy - l.y):.0f} m (> {cerca}); en vehículo no se llega")
        _poner_veh(p, cx, cy)
    elif tipo == "ruta":
        puntos = q.get("puntos", [])
        i = ms.get("ruta_i", 0)
        if i < len(puntos):
            pt = p.lugares.get(puntos[i])
            if pt is None:
                notas.append(f"ruta: punto {puntos[i]} no existe")
                return
            _a_mapa(p, pt)
            if j.veh:
                _poner_veh(p, *p._punto_ruta(pt))
            else:
                _a_pie(p, pt.x, pt.y)
    elif tipo == "eliminar":
        if l is None:
            return
        if not ms.get("generado"):
            _a_mapa(p, l)
            _a_pie(p, *p.mundo.punto_libre(l.x + 12, l.y))
            return
        for e in list(ms.get("enemigos", [])):
            if e.muerto or getattr(e, "rendido", False):
                continue
            if getattr(e, "intimidar", False):
                e.rendido = True
            else:
                p.danar_persona(e, 99999)
        for ve in ms.get("veh_enemigos", []):
            if not ve.muerto:
                pass
    elif tipo == "recoger":
        o = ms.get("objeto")
        if o is None or ms.get("recogido"):
            return
        if ms.get("abriendo"):
            _a_pie(p, o.x, o.y)
            return
        _a_pie(p, o.x, o.y)
        p.recoger(o)
    elif tipo == "policia":
        if ms.get("policia_en") is None and (j.estrellas > 0 or j.puntos_busqueda >= 1):
            est["pol"] = est.get("pol", 0) + 1
            if est["pol"] > 6:
                p.limpiar_busqueda(hablar=True)
                est["pol"] = 0
    elif tipo == "perseguir":
        vo = ms.get("veh_objetivo")
        if vo is not None and not vo.muerto:
            _dar_coche(p)
            if j.veh:
                _poner_veh(p, vo.x + 8, vo.y)
            est["per"] = est.get("per", 0) + 1
            if est["per"] > 20:
                p.danar_vehiculo(vo, 99999)
    elif tipo == "escoltar":
        e = ms.get("escolta")
        if not e:
            return
        dest = p.lugares.get(q.get("destino", ""))
        if not e["contigo"]:
            _a_pie(p, e["x"] + 2, e["y"])
            return
        if dest is None:
            notas.append("escoltar: destino no existe")
            return
        _a_mapa(p, dest)
        _a_pie(p, dest.x, dest.y)
        e["x"], e["y"] = dest.x + 1, dest.y
    elif tipo == "seguir":
        o = ms.get("movil")
        if not o:
            return
        x, y = p.pos()
        d = math.hypot(o["x"] - x, o["y"] - y)
        if j.veh:
            p.salir_vehiculo(forzado=True)
        if not o.get("visto", True):
            _a_pie(p, o["x"] + 25, o["y"])
            return
        if d < 10 or d > 20:
            # a quince metros por detrás, por el mismo camino que lleva él (por donde va una persona: ni vías ni calzada)
            falta, cx, cy = 15.0, o["x"], o["y"]
            for k in range(min(o["i"], len(o["ruta"])) - 1, -1, -1):
                tx, ty = o["ruta"][k]
                r = math.hypot(tx - cx, ty - cy)
                if r >= falta:
                    cx, cy = cx + (tx - cx) / r * falta, cy + (ty - cy) / r * falta
                    falta = 0
                    break
                falta -= r
                cx, cy = tx, ty
            if falta > 0:
                cx, cy = o["x"] + 15, o["y"]
            # por la acera: a un lado del camino, fuera de las vías (al oír el tren, un jugador se aparta)
            ux, uy = o["x"] - cx, o["y"] - cy
            n = math.hypot(ux, uy) or 1.0
            for lado in (7.0, -7.0, 4.0, -4.0, 0.0):
                ax, ay = cx - uy / n * lado, cy + ux / n * lado
                if p.mundo.transitable(ax, ay) and not _en_vias(p, ax, ay):
                    cx, cy = ax, ay
                    break
            j.x, j.y = cx, cy
    elif tipo == "vigilar":
        if l is None:
            return
        vg = ms.get("vigia")
        _a_mapa(p, l)
        if j.veh:
            p.salir_vehiculo(forzado=True)
        if vg and not vg["dentro"]:
            _a_pie(p, l.x + 3, l.y)
        j.agachado = True
    elif tipo == "sigilo":
        if l is None:
            return
        _a_mapa(p, l)
        if j.veh:
            p.salir_vehiculo(forzado=True)
        j.agachado = True
        if ms.get("robo"):
            return
        _a_pie(p, l.x, l.y)
    elif tipo == "carrera":
        ca = ms.get("carrera") or {}
        if l is None:
            return
        _a_mapa(p, l)
        _dar_coche(p)
        if ca.get("fase") == "ir":
            if j.veh:
                _poner_veh(p, l.x, l.y)
        elif ca.get("fase") == "corre":
            puntos = [p.lugares.get(k) for k in q.get("puntos", [])]
            puntos = [k for k in puntos if k is not None]
            i = min(ms.get("ruta_i", 0), len(puntos) - 1)
            if j.veh:
                _poner_veh(p, *p._punto_de_carrera(puntos[i]))
    elif tipo == "practica":
        if est.get("practica") != ms["paso"]:
            est["practica"] = ms["paso"]
            notas.append(f"práctica «{q.get('que')}» dada por hecha (robot)")
            p._practica_hecha()


if __name__ == "__main__":
    # El robot usa los mismos fixtures que la batería (el juego abierto y manejado con teclas): los de pruebas/conftest.py.
    import sys
    sys.path[:0] = [RAIZ, os.path.join(RAIZ, "pruebas")]
    os.chdir(RAIZ)
    sys.exit(pytest.main([os.path.abspath(__file__), "-p", "conftest", "-q", "-p", "no:cacheprovider", *sys.argv[1:]]))
