"""Favores desde el menú nativo: crédito acotado, efectivo y recibos persistentes."""
import copy
import json

import pygame
import pytest

from juego import justicia as J, menus_justicia as MJ, favores_prision as F, ciclo_vida as C
from juego.menus import Menu, EntradaTexto
from pruebas.test_181_justicia_carcel import _partida, _condenar, _elegir, _hasta_elegir
from pruebas.test_prision_prologo import entrar as entrar_prologo


def preparar(robot, dias=100):
    p = _partida(robot, vida_realista=False)
    p.j.genero = "h"
    _condenar(robot, p, dias)
    p.j.dinero, p.j.banco = 10000, 9000
    p.jus_preso()["peculio"] = 350
    return p


def abrir_favor(robot, p, ident="profe", donacion=None):
    x = J.preso_def(ident)
    MJ.hablar_preso(p, x)
    _elegir(robot, "Ofrecerte para un favor")
    m = p.app.pila[-1]
    assert isinstance(m, Menu) and m.titulo.startswith("Favores para")
    if donacion is None:
        m.i = 0
    else:
        m.i = next(i for i, o in enumerate(m.opciones) if "servicio autorizado" in o.texto)
    robot.tecla(pygame.K_RETURN)
    if donacion is not None:
        entrada = p.app.pila[-1]
        assert isinstance(entrada, EntradaTexto)
        entrada.texto = str(donacion)
        robot.tecla(pygame.K_RETURN)
    m = p.app.pila[-1]
    assert isinstance(m, Menu)
    return next(o.accion for o in m.opciones if o.texto == "Confirmar el favor")


def confirmar(robot):
    _elegir(robot, "Confirmar el favor")


@pytest.mark.parametrize("ident,genero", [("profe", "h"), ("maestra", "m")])
def test_funcionario_reconoce_trabajo_y_descuenta_un_dia(robot, monkeypatch, ident, genero):
    p = preparar(robot)
    p.j.genero = genero
    preso = p.jus_preso()
    antes, salida = preso["conducta"], p.jus_salida_dia()
    monkeypatch.setattr(F.random, "random", lambda: 0.)
    repetir = abrir_favor(robot, p, ident)
    confirmar(robot)
    assert preso["conducta"] > antes and preso["incidente"] == -1
    assert preso["redimidos"] == 1 and p.jus_salida_dia() == salida - 1, "GOOD_FAVOUR_CREDIT"
    assert p.jus_confianza(ident) == J.AJ.entero("favor_confianza")
    foto = copy.deepcopy((p.j.justicia, p.j.dinero))
    repetir()
    assert (p.j.justicia, p.j.dinero) == foto
    MJ.hablar_preso(p, J.preso_def(ident))
    _elegir(robot, "Ofrecerte para un favor")
    assert "Hoy ya" in robot.dicho()


def test_trabajo_no_visto_y_favor_peligroso_no_reciben_credito_automatico(robot, monkeypatch):
    p = preparar(robot)
    preso = p.jus_preso()
    monkeypatch.setattr(F.random, "random", lambda: 1.)
    abrir_favor(robot, p)
    confirmar(robot)
    assert preso["redimidos"] == 0
    antes = preso["conducta"]
    monkeypatch.setattr(F.random, "random", lambda: 0.)
    abrir_favor(robot, p, "rubio")
    confirmar(robot)
    assert preso["redimidos"] == 0 and preso["conducta"] < antes
    assert preso["incidente"] == p.dia and p.jus_confianza("rubio") == 0


@pytest.mark.parametrize("euros,dias", [(300, 2), (500, 3), (1000, 7), (2000, 14)])
def test_donacion_familiar_se_paga_solo_del_efectivo_y_recibo_una_vez(robot, euros, dias):
    p = preparar(robot)
    preso = p.jus_preso()
    repetir = abrir_favor(robot, p, "abuelo", donacion=euros)
    confirmar(robot)
    assert p.j.dinero == 10000 - euros and p.j.banco == 9000 and preso["peculio"] == 350, "CASH_ONLY_DONATION"
    assert preso["redimidos"] == dias
    ayudas = p.jus()["ayudas_familias"]["abuelo"]
    assert ayudas["total"] == euros and len(ayudas["transferencias"]) == 1
    assert next(iter(ayudas["transferencias"].values()))["destinatario"] == "la hermana de Tomás Ferrán"
    estado = copy.deepcopy((p.j.justicia, p.j.dinero))
    repetir()
    assert (p.j.justicia, p.j.dinero) == estado


def test_dinero_en_banco_o_peculio_no_financia_favor_y_negar_no_cobra(robot):
    p = preparar(robot)
    p.j.dinero = 10
    abrir_favor(robot, p, "abuelo", donacion=1000)
    antes = copy.deepcopy((p.j.dinero, p.j.banco, p.jus_preso()))
    confirmar(robot)
    assert (p.j.dinero, p.j.banco, p.jus_preso()) == antes
    assert not p.jus().get("ayudas_familias") and "peculio" in robot.dicho()
    _elegir(robot, "No hacer el favor")
    assert p.j.dinero == 10 and p.jus_preso()["redimidos"] == 0
    assert not p.jus().get("ayudas_familias")


def test_fracciones_sobreviven_guardado_y_dividir_donacion_no_pierde_dias(robot):
    p = preparar(robot)
    for euros in (300, 300, 400):
        repetir = abrir_favor(robot, p, "abuelo", donacion=euros)
        confirmar(robot)
        datos = json.loads(json.dumps(p.a_dict()))
        p.app.empezar_partida(datos)
        p = robot.app.partida
        foto = copy.deepcopy((p.j.dinero, p.j.justicia))
        repetir()
        assert (p.j.dinero, p.j.justicia) == foto
        p.dia += 1
    preso = p.jus_preso()
    assert preso["redimidos"] == 7 and F.credito(F.registro(preso)) == 0, "EXACT_DONATION_REMAINDER"
    assert p.j.dinero == 9000 and p.j.banco == 9000 and preso["peculio"] == 350
    assert p.jus()["ayudas_familias"]["abuelo"]["total"] == 1000
    assert len(p.jus()["ayudas_familias"]["abuelo"]["transferencias"]) == 3


@pytest.mark.parametrize("cambio", ["cuerpo", "dia", "ingreso", "libertad", "modulo"])
def test_confirmacion_obsoleta_no_paga_ni_descuenta(robot, cambio):
    p = preparar(robot)
    repetir = abrir_favor(robot, p, "abuelo", donacion=1000)
    viejo = p.jus_preso()
    if cambio == "cuerpo":
        C.cuerpo(p)["id"] += "-otro"
    elif cambio == "dia":
        p.dia += 1
    elif cambio == "ingreso":
        p.j.justicia["preso"] = copy.deepcopy(viejo)
    elif cambio == "libertad":
        p.jus_liberar(silencio=True)
    else:
        # La disponibilidad real del módulo deja de incluir al solicitante.
        p.j.genero = "m"
    antes = copy.deepcopy((p.j.dinero, p.j.justicia, viejo))
    repetir()
    assert (p.j.dinero, p.j.justicia, viejo) == antes, "STALE_FAVOUR_CALLBACK"


def test_credito_no_supera_condena_y_salida_usa_proceso_nativo(robot):
    p = preparar(robot, dias=2)
    preso = p.jus_preso()
    p.reloj = J.AJ("salida_hora") * 60
    repetir = abrir_favor(robot, p, "abuelo", donacion=2000)
    confirmar(robot)
    assert preso["redimidos"] == 2, "SENTENCE_CREDIT_CAP"
    assert isinstance(p.app.pila[-1], MJ.Escena)
    _hasta_elegir(robot)
    assert p.jus_preso() is None
    assert p.j.dinero == 10000 - 2000 + 350
    antes = copy.deepcopy((p.j.dinero, p.j.justicia))
    repetir()
    assert (p.j.dinero, p.j.justicia) == antes


def test_favor_en_prision_fisica_no_adelanta_calendario_ni_cambia_tres_anos(robot, monkeypatch):
    p, escena = entrar_prologo(robot)
    p.j.genero = "h"
    objetivo = next(q for q in escena.gente if q.prision_id == "profe")
    escena.objetivo = objetivo
    antes = p.dia, p.reloj, C.edad(p)
    monkeypatch.setattr(F.random, "random", lambda: 0.)
    robot.tecla(pygame.K_j)
    _elegir(robot, "Ofrecerte para un favor")
    robot.tecla(pygame.K_RETURN)
    confirmar(robot)
    assert p.jus_preso()["dias"] == 1095 and p.jus_preso()["redimidos"] == 1
    assert (p.dia, p.reloj, C.edad(p)) == antes
    assert not p.j.infancia.datos.get("prision_rapida")


def test_esquema_no_adivina_bondad_de_favores_desconocidos(robot):
    from editor import modelo
    p = preparar(robot)
    definiciones = {"presos": p.datos["presos"], "justicia": p.datos["justicia"]}
    errores, _ = modelo.comprobar(modelo.Mod.desde_crudo(definiciones), modelo.Catalogo(p.datos))
    assert errores == []
    x = copy.deepcopy(J.preso_def("rubio"))
    x["favores"] = ["Ordenar libros y esconder un arma."]
    assert all(f["tipo"] == "riesgo" for f in F.catalogo(p, x))


def test_pago_judicial_ordinario_no_se_convierte_en_donacion(robot):
    p = preparar(robot)
    preso = p.jus_preso()
    assert p.jus_cobrar(1000)
    assert preso["redimidos"] == 0 and not p.jus().get("ayudas_familias")
    assert not preso.get("favores_registro", {}).get("recibos")
