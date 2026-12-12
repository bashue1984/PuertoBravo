"""Issues 154 y 155 (R21 y R22 de la 155): con 32 jugadores en rol completo, cada uno con cinco ingresos justificados y una
liquidación por hora del juego, el tráfico de lo privado no pasa de 4 KB por jugador y hora del juego, cada liquidación
cuesta de media menos de 0,2 milisegundos y lo nuevo no hace que una vuelta del servidor pase de 2 milisegundos.

Los clientes son los ligeros de test_servidor_capacidad.py, sin firma de verdad."""
import json
import time

from juego.contenido_red import firma_liq
from juego import contenido
from test_servidor import Banco
from test_servidor_capacidad import Ligero, sin_firma  # noqa: F401  (sin_firma es un fixture)

TECHO = {"v": 1, "caps": list(contenido.CAPACIDADES), "techo": {c: "comun" for c in contenido.CAPACIDADES}}


def test_32_jugadores_liquidando_cada_hora_del_juego(tmp_path, sin_firma):
    b = Banco(tmp_path, perfil_contenido="rol_completo", economia="si", ganancia_hora=0, saldo_inicial=100000)
    gente = []
    try:
        for k in range(32):
            c = Ligero(b, "Robot%02d" % k, sabe=["contenido"], cn=TECHO)
            assert c.ok is not None, c.rechazo
            c.estado(di=1000)
            gente.append(c)
        time.sleep(0.5)
        jugadores = b.hacer(lambda: {j.nombre: j for j in b.srv.jugadores.values()})
        bytes_hora = []
        for c in gente:                                          # una hora del juego de cada uno: cinco ingresos y su liquidación
            enviado = 0
            for _ in range(5):
                m = {"t": "cn", "que": "ing", "f": "oficios", "n": 120}
                c.enviar(m)
                enviado += len(json.dumps(m)) + 1
            liq = {"t": "liq", "id": "%s:1" % c.nombre, "h": [1, 9], "f": {"oficios": [600, 0, 5]}, "o": {}, "r": {}, "ins": None, "sh": "0000", "fin": 0}
            liq["mac"] = firma_liq(jugadores[c.nombre].reto, liq)
            c.enviar(liq)
            enviado += len(json.dumps(liq)) + 1
            bytes_hora.append(enviado)
        assert max(bytes_hora) < 4096
        for c in gente:
            r = c.leer("cn", filtro=lambda x: x.get("que") == "liq_ok")
            assert r["acep"] == {"oficios": 600}
        # lo que cuesta una liquidación, medido dentro del servidor
        def medir():
            t0 = time.perf_counter()
            n = 0
            for ronda in range(10):
                for j in jugadores.values():
                    m = {"t": "liq", "id": "%s:m%d" % (j.nombre, ronda), "h": [1, 9], "f": {"oficios": [0, 0, 0]}, "o": {}, "r": {}, "ins": None, "sh": "0", "fin": 0}
                    m["mac"] = firma_liq(j.reto, m)
                    b.srv._m_liq(j, m)
                    n += 1
            return (time.perf_counter() - t0) * 1000.0 / n
        medias = [b.hacer(medir) for _ in range(3)]
        assert min(medias) < 0.2, medias
        # lo nuevo en cada vuelta del servidor, con los 32 dentro
        def vueltas():
            t0 = time.perf_counter()
            for k in range(200):
                b.srv.contenido_paso(k, 0.0)
                b.srv.instancias_paso()
            return (time.perf_counter() - t0) * 1000.0 / 200
        assert min(b.hacer(vueltas) for _ in range(3)) < 2.0
        time.sleep(2.5)
        tel = b.hacer(b.srv.contenido_resumen)
        assert tel["liquidaciones"] == 32 * 11 and tel["tic_ms_media"] > 0
    finally:
        for c in gente:
            c.cerrar()
        b.parar()
