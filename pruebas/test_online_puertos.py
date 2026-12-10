"""El anfitrión distingue el puerto automático del configurado y del explícito."""
import socket

import pytest


@pytest.mark.parametrize("eleccion", ("automatico", "configurado_ocupado", "explicito", "configurado_libre"))
def test_el_anfitrion_respeta_la_eleccion_de_puerto(robot, eleccion):
    p = robot.nueva_partida()
    reserva = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    reserva.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
    reserva.bind(("127.0.0.1", 0))
    reserva.listen(1)
    ocupado = reserva.getsockname()[1]
    p.cfg["red_puerto"] = ocupado
    puerto = 0 if eleccion == "automatico" else None
    if eleccion in ("explicito", "configurado_libre"):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as libre:
            libre.bind(("127.0.0.1", 0))
            elegido = libre.getsockname()[1]
        if eleccion == "explicito":
            puerto = elegido
        else:
            p.cfg["red_puerto"] = elegido
    configurado = p.cfg["red_puerto"]
    try:
        ok, texto = p.abrir_a_amigos(puerto, "")
        assert p.cfg["red_puerto"] == configurado
        if eleccion == "configurado_ocupado":
            assert not ok and texto
            assert p.servidor is None and not p.online_activo()
        else:
            assert ok, texto
            assert p.online_activo() and len(p.servidor.lista()) == 1
            assert p.servidor.puerto == p.red.puerto
            if eleccion == "automatico":
                assert p.servidor.puerto > 0 and p.servidor.puerto != ocupado
            else:
                assert p.servidor.puerto == elegido
    finally:
        p.desconectar_online()
        reserva.close()
