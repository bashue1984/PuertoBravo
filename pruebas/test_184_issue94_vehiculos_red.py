"""Issue 94: en un servidor, el vehículo mejorado en el taller volvía sin mejoras al desconectarse y volver a entrar (o
al reiniciar el servidor con Ctrl+C), y al bajarse y volver a subir había dos: el mejorado y el de serie. Con el tope de
vehículos por jugador, cada copia de más se llevaba por delante uno de los de verdad («me los roban al reconectar»)."""
import threading
import time

from conftest import Robot                                               # noqa: F401
from juego import misvehiculos, sistemas
from test_enlinea import entrar, hasta
from test_servidor import Banco, Cli, lejos_de_todo

MEJORAS = {"motor": 2, "blindaje": 1}


def _pasar(robot, fotogramas):
    for _ in range(0, fotogramas, 3):
        robot.frames(3)
        time.sleep(0.03)


def _de(b, cuenta):
    return [v for v in b.srv.vehiculos.values() if v.get("dueno") == cuenta]


def _mis(p):
    """Lo que dice el móvil, en Mis vehículos, de tus vehículos de la calle."""
    return [f for f in misvehiculos.lista_mis_vehiculos(p) if f["tipo"] in ("llevas", "servidor")]


def _mejorar_y_conducir(robot, b, p):
    """Coge un vehículo, lo mejora en el taller y lo lleva a otro sitio."""
    x, y = lejos_de_todo(p.mundo.id)
    p.teletransportar(x, y)
    _pasar(robot, 15)
    v = p.crear_vehiculo("sedan", x + 3, y, 0, "aparcado")
    p._subir(v, True)
    assert hasta(lambda: getattr(v, "id_red", None) is not None and v.red_mio, robot, robot)
    sistemas.poner(v, MEJORAS)                                   # lo que hace el taller al comprar las mejoras
    v.x, v.y = x + 40, y                                         # y se va con él a otra parte
    _pasar(robot, 30)
    cuenta = b.srv.jugadores[p.red.id].cuenta
    # el servidor se entera de las mejoras sin esperar a que te bajes
    assert hasta(lambda: _de(b, cuenta) and _de(b, cuenta)[0].get("mejoras") == MEJORAS, robot, robot), _de(b, cuenta)
    fichas = _mis(p)
    assert len(fichas) == 1 and "Sin mejoras" not in fichas[0]["texto"], fichas
    return v, cuenta, (v.x, v.y)


def _comprobar_de_vuelta(robot, b, p, cuenta, pos):
    """Tras volver a entrar: vas en el mismo vehículo, con sus mejoras, y no hay dos; ni al bajarte y subir otra vez."""
    v = p.j.veh
    assert v is not None and v.mejoras == MEJORAS
    assert hasta(lambda: v.red_mio and p.sv["reenganche"] is None, robot, robot, 8), (p.sv.get("reenganche"), getattr(v, "id_red", None))
    assert abs(v.x - pos[0]) < 5 and abs(v.y - pos[1]) < 5          # donde lo dejaste (al cargar, en el hueco libre más cercano)
    _pasar(robot, 15)
    assert len(_de(b, cuenta)) == 1 and _de(b, cuenta)[0]["mejoras"] == MEJORAS, _de(b, cuenta)
    assert [o for o in p.vehiculos if not o.muerto and (getattr(o, "id_red", None) is not None or getattr(o, "mejoras", None))] == [v]
    fichas = _mis(p)
    assert len(fichas) == 1 and fichas[0]["tipo"] == "llevas" and "Sin mejoras" not in fichas[0]["texto"], fichas
    # te bajas y vuelves a subir: sigue siendo uno, el tuyo, con sus mejoras
    p.salir_vehiculo()
    assert p.j.veh is None
    _pasar(robot, 15)
    assert hasta(lambda: _de(b, cuenta) and _de(b, cuenta)[0]["por"] is None, robot, robot)
    assert len(_de(b, cuenta)) == 1 and _de(b, cuenta)[0]["mejoras"] == MEJORAS
    p.j.x, p.j.y = v.x + 2, v.y
    p._entrar_salir()
    assert hasta(lambda: p.j.veh is v and v.red_mio, robot, robot), robot.dicho()[-300:]
    _pasar(robot, 15)
    assert len(_de(b, cuenta)) == 1 and _de(b, cuenta)[0]["mejoras"] == MEJORAS, _de(b, cuenta)
    assert [o for o in p.vehiculos if not o.muerto and (getattr(o, "id_red", None) is not None or getattr(o, "mejoras", None))] == [v]
    fichas = _mis(p)
    assert len(fichas) == 1 and "Sin mejoras" not in fichas[0]["texto"], fichas


def test_desconectarse_y_volver_no_quita_las_mejoras_ni_duplica_el_vehiculo(robot, tmp_path):
    b = Banco(tmp_path)
    try:
        p = entrar(robot, b, "Ana")
        v, cuenta, pos = _mejorar_y_conducir(robot, b, p)
        p.sv_salir(al_menu=True)                                 # se desconecta yendo en él
        assert hasta(lambda: not b.srv.jugadores, robot, robot)
        assert len(_de(b, cuenta)) == 1 and _de(b, cuenta)[0]["mejoras"] == MEJORAS
        p2 = entrar(robot, b, "Ana")                             # y vuelve a entrar
        assert p2 is not p
        _comprobar_de_vuelta(robot, b, p2, cuenta, pos)
        # y otra vez: desconectarse muchas veces no se lleva ningún vehículo
        p2.sv_salir(al_menu=True)
        assert hasta(lambda: not b.srv.jugadores, robot, robot)
        p3 = entrar(robot, b, "Ana")
        assert hasta(lambda: p3.j.veh is not None and p3.j.veh.red_mio and p3.sv["reenganche"] is None, robot, robot)
        _pasar(robot, 15)
        assert len(_de(b, cuenta)) == 1 and _de(b, cuenta)[0]["mejoras"] == MEJORAS
        p3.sv_salir()
    finally:
        b.parar()


def test_un_personaje_guardado_antes_del_arreglo_y_un_servidor_que_aun_tiene_el_de_serie(robot, tmp_path):
    """Lo que ya quedó mal antes de actualizar: el personaje no trae el número del vehículo y el servidor lo tiene sin
    mejoras. Se reconoce por estar ahí mismo, y se queda con las mejoras que lleva tu juego."""
    import json
    b = Banco(tmp_path)
    try:
        p = entrar(robot, b, "Ana")
        v, cuenta, pos = _mejorar_y_conducir(robot, b, p)
        p.sv_salir(al_menu=True)
        assert hasta(lambda: not b.srv.jugadores, robot, robot)

        def estropear():
            fila = b.srv.alm.cuenta(cuenta)
            part = json.loads(fila["partida"])
            part["veh"].pop("red")
            b.srv.alm.poner(cuenta, partida=json.dumps(part))
            b.srv.alm.guardar()
            for d in _de(b, cuenta):
                d["mejoras"] = {}
        b.hacer(estropear)
        p2 = entrar(robot, b, "Ana")
        _comprobar_de_vuelta(robot, b, p2, cuenta, pos)
        p2.sv_salir()
    finally:
        b.parar()


def test_parar_el_servidor_con_ctrl_c_y_arrancarlo_otra_vez_tampoco(robot, tmp_path):
    b = Banco(tmp_path, parada_espera=5)
    p = entrar(robot, b, "Ana")
    v, cuenta, pos = _mejorar_y_conducir(robot, b, p)
    hilo = threading.Thread(target=b.parar)                      # Ctrl+C: el apagado ordenado de siempre, con el juego en marcha
    hilo.start()
    fin = time.time() + 15
    while hilo.is_alive() and time.time() < fin:
        _pasar(robot, 3)
    hilo.join(1)
    assert not hilo.is_alive() and not p.en_servidor
    b2 = Banco(tmp_path)                                         # con el código cambiado o no, arranca con lo guardado
    try:
        assert len(_de(b2, cuenta)) == 1 and _de(b2, cuenta)[0]["mejoras"] == MEJORAS, _de(b2, cuenta)
        p2 = entrar(robot, b2, "Ana")
        _comprobar_de_vuelta(robot, b2, p2, cuenta, pos)
        p2.sv_salir()
    finally:
        b2.parar()


def test_el_servidor_apunta_las_mejoras_y_un_juego_anterior_no_las_borra(tmp_path):
    b = Banco(tmp_path)
    try:
        x, y = lejos_de_todo()
        c = Cli(b, "Nuria")
        c.estado(x=x, y=y, v="sedan")
        time.sleep(0.3)
        c.enviar({"t": "veh_tomar", "modelo": "sedan", "nombre": "Mi sedán", "salud": 90, "ref": 1, "mejoras": {}})
        vid = c.leer("veh_tuyo")["id"]
        c.enviar({"t": "veh_mejoras", "id": vid, "mejoras": {"motor": 3}})
        assert _esperar(lambda: b.srv.vehiculos[vid]["mejoras"] == {"motor": 3})
        c.enviar({"t": "veh_mejoras", "id": vid, "mejoras": {"motor": "x" * 900}})      # basura: no se toca
        c.enviar({"t": "veh_dejar", "id": vid, "x": x, "y": y, "r": 0, "salud": 90, "mejoras": {"motor": 3, "frenos": 1}})
        assert _esperar(lambda: b.srv.vehiculos[vid]["por"] is None)
        assert b.srv.vehiculos[vid]["mejoras"] == {"motor": 3, "frenos": 1}
        # un juego anterior no manda las mejoras al bajarse: se quedan las que había
        c.estado(x=x, y=y)
        c.enviar({"t": "veh_subir", "id": vid})
        c.leer("veh_ok")
        c.enviar({"t": "veh_dejar", "id": vid, "x": x, "y": y, "r": 0, "salud": 90})
        assert _esperar(lambda: b.srv.vehiculos[vid]["por"] is None)
        assert b.srv.vehiculos[vid]["mejoras"] == {"motor": 3, "frenos": 1}
        # otro jugador no puede cambiar las mejoras de un vehículo que no lleva
        o = Cli(b, "Otro")
        o.enviar({"t": "veh_mejoras", "id": vid, "mejoras": {}})
        time.sleep(0.3)
        assert b.srv.vehiculos[vid]["mejoras"] == {"motor": 3, "frenos": 1}
        c.cerrar()
        o.cerrar()
    finally:
        b.parar()


def _esperar(cond, segundos=8.0):
    fin = time.time() + segundos
    while time.time() < fin:
        if cond():
            return True
        time.sleep(0.05)
    return False
