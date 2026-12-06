"""El dinero de los jugadores no se pierde ni se duplica por estar fuera o porque el servidor se pare (issue 120), y lo
que falla por dentro del servidor no se calla (issue 123, B9d).

Cada prueba habla con un servidor de verdad (el banco de test_servidor.py) y falla sin el arreglo.
"""
import ast
import json
import os
import sqlite3
import time

import pytest

from servidor import almacen, nucleo
from test_servidor import Banco, Cli, lejos_de_todo
from test_181_mecanico_en_linea import TALLER, _cli, _coche, _de_turno, _rapido, _taller

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _fila(tmp_path, cuenta):
    """La cuenta tal como está en el disco, leída aparte, como la encontraría el servidor al arrancar tras caerse."""
    db = sqlite3.connect(os.path.join(str(tmp_path), "puertobravo.db"))
    db.row_factory = sqlite3.Row
    try:
        return db.execute("SELECT * FROM cuentas WHERE id=?", (cuenta,)).fetchone()
    finally:
        db.close()


# ================================================================ B4
def test_b4_ningun_pendiente_con_dinero_se_olvida_al_entrar():
    """Todo lo que el servidor deja pendiente con dinero tiene que sumarse al saldo al entrar."""
    tipos = set()
    for nombre in os.listdir(os.path.join(RAIZ, "servidor")):
        if nombre.endswith(".py"):
            for n in ast.walk(ast.parse(open(os.path.join(RAIZ, "servidor", nombre), encoding="utf-8").read())):
                if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "dejar_pendiente" and len(n.args) == 2 and isinstance(n.args[1], ast.Dict):
                    d = {k.value: v for k, v in zip(n.args[1].keys, n.args[1].values) if isinstance(k, ast.Constant)}
                    if "n" in d:
                        tipos.add(d["que"].value)
    assert tipos and tipos <= set(nucleo.PENDIENTES_COBRO), tipos - set(nucleo.PENDIENTES_COBRO)


def test_b4_quien_vende_estando_fuera_cobra_todo_al_volver(tmp_path):
    banco = Banco(tmp_path, economia="si", saldo_inicial=1000)
    try:
        a = Cli(banco, "Ana")
        a.estado(di=1000, ba=0)
        time.sleep(0.2)
        a.enviar({"t": "guardar", "p": {"jugador": {"dinero": 1000}}, "ya": True})
        a.leer("guardado")
        a.enviar({"t": "adios"})
        a.cerrar()
        time.sleep(0.4)
        cuenta = a.ok["cuenta"]
        for que in nucleo.PENDIENTES_COBRO:                    # uno de cada: la venta, la compra a la fuerza, el tope...
            banco.hacer(banco.srv.alm.dejar_pendiente, cuenta, {"que": que, "lugar": "x", "n": 100, "por": "Blas"})
        a = Cli(banco, "Ana", semilla=a.semilla)
        assert a.ok["saldo"] == 1000 + 100 * len(nucleo.PENDIENTES_COBRO)
        assert {c["que"] for c in a.ok["pendientes"]} == set(nucleo.PENDIENTES_COBRO)
    finally:
        banco.parar()


def test_b4_los_pendientes_con_dinero_no_se_tiran_aunque_haya_muchos_avisos(tmp_path):
    alm = almacen.Almacen(str(tmp_path / "x.db"))
    c = alm.crear_cuenta("a" * 64, "Ana")["id"]
    alm.dejar_pendiente(c, {"que": "venta", "lugar": "x", "n": 500})
    for k in range(60):
        alm.dejar_pendiente(c, {"que": "coche", "nombre": "coche %d" % k, "por": "Blas"})
    lista = alm.pendientes(c)
    assert {"que": "venta", "lugar": "x", "n": 500} in lista and len(lista) <= 31
    alm.cerrar()


# ================================================================ B5
def test_b5_una_reparacion_pagada_vuelve_a_su_dueno_si_el_servidor_se_para(tmp_path):
    b = Banco(tmp_path, economia="si", saldo_inicial=5000)
    try:
        _rapido(b)
        mec = _cli(b, "Mecánica")
        cli = _cli(b, "Cliente", dx=4, di=5000)
        _de_turno(b, mec)
        vid = _coche(b, cli, 40)
        cli.enviar({"t": "taller", "que": "pedir", "lugar": TALLER, "id": vid, "salud": 40, "max": 100})
        precio = _taller(cli, que="en_cola")["precio"]
        t = _taller(mec, que="coche")["trabajo"]
        mec.enviar({"t": "taller", "que": "coger", "trabajo": t})
        assert cli.leer("cobro")["n"] == precio                   # el cliente ya ha pagado
        cuenta = cli.ok["cuenta"]
    finally:
        b.parar()                                                 # y el servidor se para para actualizarse
    pendientes = [c for c in json.loads(_fila(tmp_path, cuenta)["pendiente"] or "[]") if c.get("que") == "taller"]
    assert sum(c["n"] for c in pendientes) == precio
    b = Banco(tmp_path, economia="si", saldo_inicial=5000)
    try:
        vuelve = Cli(b, "Cliente", semilla=cli.semilla, sabe=["talleres"])
        assert vuelve.ok["saldo"] == 5000                           # lo pagado, de vuelta en su saldo
    finally:
        b.parar()


# ================================================================ B5b
def test_b5b_lo_que_se_paga_al_servidor_queda_en_el_disco_con_el_saldo(tmp_path):
    """Lo que se ingresa en la caja de la banda se guarda al momento: el saldo del que paga, también. Si el servidor se
    cae justo después, no tiene a la vez el dinero en la caja y en el bolsillo."""
    banco = Banco(tmp_path, economia="si", saldo_inicial=5000, precio_banda=1000)
    try:
        a = Cli(banco, "Ana")
        a.estado(di=5000, ba=0)
        time.sleep(0.3)
        a.enviar({"t": "banda_crear", "nombre": "Los Linces"})
        assert a.leer("cobro")["n"] == 1000
        a.estado(di=4000, ba=0)
        a.enviar({"t": "banda_ingresar", "n": 300})
        assert a.leer("cobro")["n"] == 300
        time.sleep(0.3)
        # lo que hay en el disco ahora mismo, sin parar el servidor: como si se cayera aquí
        assert _fila(tmp_path, a.ok["cuenta"])["saldo"] == 3700
    finally:
        banco.parar()


# ================================================================ B8f
def test_b8f_quien_cobro_por_ayudar_se_recuerda_por_antiguedad(tmp_path):
    banco = Banco(tmp_path)
    try:
        ahora = time.time()
        banco.hacer(lambda: banco.srv.ayudas.update({(k, "m%d" % k): ahora - 100000 + k for k in range(4100)}))
        banco.hacer(banco.srv.guardar_todo)
    finally:
        banco.parar()
    banco = Banco(tmp_path)
    try:
        ayudas = banco.hacer(lambda: dict(banco.srv.ayudas))
        assert len(ayudas) == 4000
        assert (4099, "m4099") in ayudas and (100, "m100") in ayudas and (99, "m99") not in ayudas      # se van las más viejas
    finally:
        banco.parar()


def test_b8f_lo_guardado_antes_de_la_1_8_5_sigue_valiendo(tmp_path):
    alm = almacen.Almacen(str(tmp_path / "puertobravo.db"))
    alm.poner_meta("ayudas", [[1, 7, "m04"], [1, 8, "m05"]])     # (líder, quien ayudó, misión): como se guardaba antes
    alm.guardar()
    alm.cerrar()
    banco = Banco(tmp_path)
    try:
        assert set(banco.hacer(lambda: dict(banco.srv.ayudas))) == {(7, "m04"), (8, "m05")}
    finally:
        banco.parar()


# ================================================================ B9d (issue 123)
def test_b9d_un_fallo_al_poner_al_dia_la_base_no_se_calla(tmp_path):
    ruta = str(tmp_path / "rota.db")
    db = sqlite3.connect(ruta)
    db.execute("CREATE VIEW cuentas AS SELECT 1 AS id, 'x' AS pub")          # una tabla que no se puede poner al día
    db.commit()
    db.close()
    with pytest.raises(sqlite3.OperationalError):
        almacen.Almacen(ruta)
    # y la base de siempre se abre las veces que haga falta sin tocar nada
    for _ in range(2):
        almacen.Almacen(str(tmp_path / "buena.db")).cerrar()


def test_b9d_si_no_se_puede_escribir_el_registro_se_dice(tmp_path):
    os.makedirs(str(tmp_path / "registro.txt"))                  # en su sitio hay una carpeta: no se puede escribir
    banco = Banco(tmp_path, registro_archivo="si")
    try:
        banco.hacer(banco.srv.log, "una línea cualquiera")
        banco.hacer(banco.srv.log, "otra")
        avisos = [l for l in banco.lineas if "No se puede escribir en registro.txt" in l]
        assert len(avisos) == 1 and "otra" in banco.lineas       # una vez, y el registro sigue saliendo por la consola
    finally:
        banco.parar()
