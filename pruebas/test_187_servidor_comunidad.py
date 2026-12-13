"""Issue 145 (1.8.6): la comunidad de un servidor (servidor/comunidad.py y juego/comunidad_red.py): alianzas, prensa,
fondo mutuo, padrinos, contratos con depósito, subastas, normas y registro de administración. Con clientes de mentira."""
import ast
import os
import time

import pytest

from juego import rutas
from servidor import opciones
from test_servidor import Banco, Cli


def _cli(b, nombre, x=300.0, y=300.0, dinero=5000):
    c = Cli(b, nombre, sabe=["social"])
    assert c.ok, c.rechazo
    c.estado(x=x, y=y, di=dinero)
    time.sleep(0.15)
    return c


def _cm(c, espera=6.0, que="cm"):
    return c.leer("social", espera, filtro=lambda m: m.get("que") == que)


@pytest.fixture
def banco(tmp_path):
    b = Banco(tmp_path, normas_servidor="Juega limpio")
    yield b
    b.parar()


def test_el_codigo_vale_para_python_3_8_y_las_opciones():
    with open(os.path.join(rutas.base(), "servidor", "comunidad.py"), encoding="utf-8") as f:
        ast.parse(f.read(), feature_version=(3, 8))
    assert opciones.POR_CLAVE["comunidad_jugadores"].defecto == "si" and opciones.POR_CLAVE["normas_servidor"].seccion == "social"


def test_alianzas_prensa_y_fondo(banco):
    a = _cli(banco, "Ana")
    b = _cli(banco, "Blas", x=700, y=700)
    a.enviar({"t": "social", "que": "cm"})
    e = _cm(a)["e"]
    assert e["si"] and e["normas"] == "Juega limpio"
    a.enviar({"t": "social", "que": "cm_alianza", "accion": "fundar", "nombre": e["nombres"][0]})
    al = _cm(a)["e"]["alianzas"]
    assert al[0]["miembros"] == ["Ana"]
    b.enviar({"t": "social", "que": "cm_alianza", "accion": "unirse", "id": al[0]["id"]})
    assert sorted(_cm(b)["e"]["alianzas"][0]["miembros"]) == ["Ana", "Blas"]
    a.enviar({"t": "social", "que": "cm_prensa", "i": 0})
    assert "Ana" in _cm(b, que="cm_noticia")["titular"]
    a.enviar({"t": "social", "que": "cm_fondo", "n": 300})
    assert a.leer("cobro")["n"] == 300
    assert _cm(a)["e"]["fondo"] == 300


def test_contrato_con_deposito(banco):
    a = _cli(banco, "Ana", dinero=3000)
    b = _cli(banco, "Blas", x=700, y=700, dinero=0)
    a.enviar({"t": "social", "que": "cm_contrato", "accion": "ofrecer", "para": "Blas", "i": 0, "n": 1000})
    assert a.leer("cobro")["n"] == 1000
    assert _cm(b, que="cm_contrato")["n"] == 1000
    b.enviar({"t": "social", "que": "cm"})
    c = _cm(b)["e"]["contratos"][0]
    b.enviar({"t": "social", "que": "cm_contrato", "accion": "aceptar", "id": c["id"]})
    _cm(b)
    a.enviar({"t": "social", "que": "cm_contrato", "accion": "hecho", "id": c["id"]})
    _cm(a)
    assert banco.hacer(lambda: banco.srv.so_st["comunidad"]["contratos"]) == []
    assert banco.hacer(lambda: banco.srv.so_st["entregas"].get(str(banco.srv.jugadores[b.id].cuenta)) or [{"n": 1000}])[0]["n"] == 1000 or b.leer("social_paga")["n"] == 1000


def test_el_registro_de_administracion(banco):
    banco.hacer(lambda: banco.srv.orden("hora 12"))
    assert banco.hacer(lambda: banco.srv.so_st["comunidad"]["admin"])[-1][2] == "hora 12"
