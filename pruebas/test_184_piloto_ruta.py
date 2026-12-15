"""1.8.4, foro: en una misión con un paso de ruta (La caja de la huelga, en New Calder, y las demás de repartir por
varios sitios), el piloto del GPS se paraba en cada punto y había que volver a pulsar la Y. Ahora pasa por los puntos y
sigue solo hasta el último. Y un punto lejos de la calzada, como la Fuente de los Delfines en mitad de la plaza, cuenta
en vehículo desde la calle de enfrente: antes el piloto daba vueltas a la plaza sin llegar a veinte metros y la misión se
perdía por tiempo."""
import math

import pytest


def _jugar_ruta(robot, ident, *, sin_trafico=None):
    p = robot.nueva_partida()
    m = next(m for m in p.datos["misiones"] if m["id"] == ident)
    paso = next(q for q in m["pasos"] if q["tipo"] == "ruta")
    paso = {k: v for k, v in paso.items() if not k.startswith("si_")}      # el de ro5 va según el bando: aquí se juega siempre
    primero = p.lugares[paso["puntos"][0]]
    # se sale de la calle frente al que da la misión, como el jugador (si está en otro mapa, de la del primer punto)
    salida = p.lugares.get(m.get("lugar"))
    salida = salida if salida is not None and salida.mapa == primero.mapa else primero
    if primero.mapa != p.mundo.id:
        p.cambiar_mapa(primero.mapa, salida.x, salida.y)
    p.cfg["piloto_gps"] = True
    # En nk2 un atasco aleatorio puede consumir el plazo aun pasando por todos los puntos sin pausa.
    # Comprobar la ruta con su plazo y sus semáforos reales, sin tráfico ajeno a esta misión.
    # Las llamadas de test_variedad_nk2 siempre mantienen el tráfico con sus tres semillas.
    if sin_trafico is not None:
        sin_trafico.setattr(p.mundo, "trafico", 0)
        for otro in list(p.vehiculos):
            if otro.ia == "trafico":
                p.quitar_vehiculo(otro)

    x, y, _ = p.mundo.plaza_junto_a(salida)
    modelo = next(k for k, mo in p.modelos.items() if mo.get("tipo", "coche") == "coche" and not mo.get("barco")) if "sedan" not in p.modelos else "sedan"
    v = p.crear_vehiculo(modelo, x, y, 0, "aparcado")
    p._subir(v, False, callar=True)
    lejos = max((l for l in p.mundo.lugares.values() if l.mapa == p.mundo.id), key=lambda l: math.hypot(l.x - primero.x, l.y - primero.y))
    p.iniciar_mision(dict(m, pasos=[paso, {"tipo": "ir", "texto": "Vuelve.", "lugar": lejos.id}], requiere=[]))
    vistos, pausas = {0}, 0
    muestras = []
    for frame in range(int(paso.get("limite", 300) * 60)):
        if frame % 150 == 0 and p.mision:
            muestras.append((frame // 30, p.mision.get("ruta_i", 0), round(v.x), round(v.y),
                             v.dir, round(v.vel, 1), round(getattr(p, "t_atasco", 0.), 1)))
        p.j.puntos_busqueda, p.j.estrellas = 0, 0       # lo que se mide es el piloto: que la policía de otras pruebas no detenga por el camino
        robot.frames(1)
        if robot.app.pila[-1] is not p:                   # un aviso que se abre por el camino: se cierra, como haría el jugador
            robot.saltar_dialogos()
        if p.mision is None or p.mision["paso"] > 0:
            break
        vistos.add(p.mision.get("ruta_i", 0))
        pausas += bool(getattr(p, "piloto_en_pausa", False))
    if p.mision is None or p.mision["paso"] != 1:
        pytest.fail(f"{ident}, límite {paso.get('limite')}, puntos {vistos}, pausas {pausas}. "
                    f"Segundos, punto, x, y, dirección, velocidad, atasco: {muestras}. {robot.dicho()[-400:]}")
    return p, paso, vistos, pausas


# todas las misiones con un paso de ruta, del juego y de los mods de serie (foro 885: La caja de la huelga, nk2)
RUTAS = "eo4 fd3 vd2 sd3 cz2 n02 n09 h06 h09d ocs4 ocs8 ivo1 nc03 nk2 nca2 nca6 ro5 rh1 rvh1 rvh2".split()


@pytest.mark.parametrize("ident", RUTAS)
def test_el_piloto_recorre_la_ruta_sin_pararse(robot, ident, monkeypatch):
    p, paso, vistos, pausas = _jugar_ruta(robot, ident, sin_trafico=monkeypatch if ident == "nk2" else None)
    assert p.mision is not None and p.mision["paso"] == 1, robot.dicho()[-400:]
    assert pausas == 0 and len(vistos) == len(paso["puntos"])
    p.abandonar_mision()


def test_el_punto_en_mitad_de_la_plaza_se_marca_en_la_calle(robot):
    p = robot.nueva_partida()
    fuente = p.lugares["plaza_mayor"]
    v = p.crear_vehiculo("sedan", *p.mundo.punto_libre(fuente.x, fuente.y - 45), 0, "aparcado")
    assert p._punto_ruta(fuente) == (fuente.x, fuente.y)                 # a pie, el sitio de siempre
    p._subir(v, False, callar=True)
    px, py = p._punto_ruta(fuente)
    assert math.hypot(px - fuente.x, py - fuente.y) > 15
    p.abandonar_mision() if p.mision else None


def test_sin_mision_de_ruta_nada_cambia(robot):
    p = robot.nueva_partida()
    assert not p.piloto_en_ruta()
