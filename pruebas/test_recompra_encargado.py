"""El antiguo titular defiende a su plantilla solo ante abusos efectivos."""
import copy
import json

import pygame
import pytest

from juego import acceso_propietarios as AP, oferta_propietario as OP, patrimonio_epocas as PE, negocios_vida
from juego import propietarios_contratados as PC, sucesion_laboral as SL, menus_lugar as ML
from pruebas.ayudas import elegir
from pruebas.test_oferta_propietario import preparar

HORAS = "Exigir horas extra sin pagarlas"
PAGA = "Pagar las horas extra"
OFERTA = "Oferta de recompra"
TOMA = "Intento de toma hostil"


def empresa(robot, tipo="conocido"):
    p, l, titular = preparar(robot)
    if tipo == "jefe":
        titular.clear()
        titular = {"id": "jefa", "lugar": l.id, "nombre": "Ada", "dinero": 100}
        p.j.honra.setdefault(SL.CLAVE, {})[l.id] = titular
    assert PE.comprar(p, l)
    p.hon_emp(l)["emp"] = 1
    PE.menu_inmueble(p, l)
    return p, l, titular


def avanzar(p):
    p.dia += 1
    PC.dia(p)
    p.app.pila[-1].refrescar(False)


def imponer(robot):
    elegir(robot, HORAS)
    elegir(robot, "Sí")


def hay(p, texto):
    return any(o.texto.startswith(texto) for o in p.app.pila[-1].opciones)


def test_desanimo_o_visitas_escasas_no_son_maltrato(robot):
    p, l, _ = empresa(robot)
    p.sis.negocios.plantilla(l)[0]["animo"] = 0
    p.hon_emp(l)["rep"] = 0
    elegir(robot, HORAS)
    robot.tecla(pygame.K_ESCAPE)
    for _ in range(16):
        avanzar(p)
        assert not any(hay(p, o) for o in (PAGA, OFERTA, TOMA))
    assert AP.permite(p, l)


def test_pagar_antes_y_despues_de_la_oferta_atiende_a_la_plantilla(robot):
    p, l, titular = empresa(robot)
    persona = p.sis.negocios.plantilla(l)[0]
    inicial = persona["animo"]
    for esperar in (False, True):
        imponer(robot)
        assert persona["animo"] < inicial and not hay(p, OFERTA)
        if esperar:
            avanzar(p)
            assert hay(p, OFERTA)
        saldo, fondos = p.j.dinero, titular["dinero"]
        pagar = next(o.accion for o in p.app.pila[-1].opciones if o.texto.startswith(PAGA))
        pagar()
        assert persona["animo"] == inicial and p.j.dinero < saldo
        pagado = p.j.dinero
        pagar()
        assert titular["dinero"] - fondos == negocios_vida.AJ.entero("paga_precio")
        assert p.j.dinero == pagado
        avanzar(p)
        assert not hay(p, OFERTA) and not hay(p, TOMA) and AP.permite(p, l)


def test_solo_reincidir_desencadena_toma_y_nunca_se_pierde_sin_aceptar(robot):
    p, l, _ = empresa(robot)
    imponer(robot)
    avanzar(p)
    elegir(robot, OFERTA)
    elegir(robot, "Rechazar")
    avanzar(p)
    assert not hay(p, TOMA) and not hay(p, OFERTA)
    imponer(robot)
    for _ in range(5):
        avanzar(p)
        assert hay(p, TOMA) and AP.permite(p, l)
    elegir(robot, TOMA)
    elegir(robot, "Defender")
    avanzar(p)
    assert AP.permite(p, l) and not hay(p, TOMA)
    elegir(robot, PAGA)
    assert not hay(p, PAGA)


@pytest.mark.parametrize("tipo", ["conocido", "jefe"])
def test_recompra_confirmada_restituye_al_titular_y_descuenta_sus_fondos_una_vez(robot, tipo):
    p, l, comprador = empresa(robot, tipo)
    imponer(robot)
    avanzar(p)
    banco, fondos = p.j.banco, comprador["dinero"]
    elegir(robot, OFERTA)
    robot.tecla(pygame.K_ESCAPE)
    assert p.j.banco == banco and AP.permite(p, l)
    elegir(robot, OFERTA)
    vender = next(o.accion for o in p.app.pila[-1].opciones if o.texto.startswith("Vender"))
    vender()
    vender()
    jornal = negocios_vida.AJ.entero("paga_precio")
    assert p.j.banco - banco == fondos - comprador["dinero"] - jornal > 0
    assert OP.titular(p, l)[1] is comprador
    assert l.id not in p.j.empresa and not AP.permite(p, l)
    assert l.id in PE.cartera(p)["retirados"]
    PE.aplicar(p)
    assert not AP.permite(p, l)
    if tipo == "conocido":
        assert comprador["titular_negocio"] == {"vida_id": "titular-1"}
    else:
        assert not comprador.get("empleo_temporal")


def test_no_pisa_otro_negocio_ni_se_fia_de_una_oferta_vieja(robot):
    p, l, comprador = empresa(robot)
    imponer(robot)
    avanzar(p)
    banco, fondos = p.j.banco, comprador["dinero"]
    elegir(robot, OFERTA)
    comprador["negocio"] = "otro"
    elegir(robot, "Vender")
    assert AP.permite(p, l) and comprador["negocio"] == "otro"
    assert p.j.banco == banco and comprador["dinero"] == fondos


def test_en_persona_sin_dinero_no_hay_pago_ni_venta(robot):
    p, l, comprador = preparar(robot, "tienda")
    assert PE.comprar(p, l)
    p.j.x, p.j.y = l.x, l.y
    ML.lugar(p, l)
    imponer(robot)
    p.j.dinero = 0
    elegir(robot, PAGA)
    assert hay(p, PAGA)
    avanzar(p)
    comprador["dinero"] = 0
    elegir(robot, OFERTA)
    assert not hay(p, "Vender")
    elegir(robot, "Rechazar")
    assert hay(p, PAGA) and AP.permite(p, l)


@pytest.mark.parametrize("tipo", ["regalo", "residente"])
def test_restituye_la_cuenta_correcta_sin_perder_otras_propiedades(robot, tipo):
    p, l, conocido = preparar(robot)
    conocido.clear()
    if tipo == "regalo":
        p.ced()["cedidos"][l.id] = dict(tipo="sueno", pid="lucia", a="Lucía", era="comprado")
        cuenta, campo = p.sn("lucia"), "ahorro"
        cuenta["cumplidos"].append({"local": l.id})
    else:
        residente = {"nombre": "Sol", "propiedades": ["otra", l.id], "cuerpo": {"id": "sol-1"}}
        p.j.ciclo_vida.setdefault("residentes", {})["sol-1"] = residente
    assert PE.comprar(p, l)
    if tipo == "residente":
        cuenta, campo = residente["fisico"]["tr_bolsillo"], "dinero"
    PE.menu_inmueble(p, l)
    imponer(robot)
    avanzar(p)
    saldo, banco = cuenta[campo], p.j.banco
    elegir(robot, OFERTA)
    elegir(robot, "Vender")
    assert saldo - cuenta[campo] == p.j.banco - banco > 0
    assert not AP.permite(p, l)
    if tipo == "residente":
        assert residente["propiedades"] == ["otra", l.id]
        assert residente["fisico"]["dinero"] == cuenta[campo]
    else:
        assert OP.titular(p, l)[2] == "lucia"
        assert not cuenta["cumplidos"][0].get("recuperado")


def test_un_jefe_fallecido_no_pide_la_recompra(robot):
    p, l, jefe = empresa(robot, "jefe")
    imponer(robot)
    jefe["muerto"] = True
    avanzar(p)
    assert not hay(p, OFERTA) and hay(p, PAGA)
    elegir(robot, PAGA)
    assert not hay(p, PAGA) and AP.permite(p, l)


def test_el_paro_es_solo_por_impagos_y_respeta_las_ausencias_ajenas(robot):
    p, l, _ = empresa(robot)
    ausencias = p.j.negocios_vida.faltan
    ausencias[l.id] = 1
    imponer(robot)
    avanzar(p)
    assert ausencias[l.id] == 1
    elegir(robot, OFERTA)
    elegir(robot, "Rechazar")
    imponer(robot)
    avanzar(p)
    assert ausencias[l.id] == 2
    PC.dia(p)
    assert ausencias[l.id] == 2
    ausencias[l.id] += 1
    elegir(robot, PAGA)
    assert ausencias[l.id] == 2 and AP.permite(p, l)


def test_una_reclamacion_sobrevive_al_guardado_y_no_resucita_el_titulo_vendido(robot):
    p, l, _ = empresa(robot)
    imponer(robot)
    p.dia += 1
    p.eventos.emitir("dia_nuevo", dia=p.dia)
    puesto = p.j.empresa[l.id]["antiguo_propietario"]
    assert puesto["horas_extra"]["fase"] == "oferta"
    # En JSON los pares de la firma del titular vuelven en forma de listas.
    puesto["clave_titular"] = json.loads(json.dumps(puesto["clave_titular"]))
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = robot.p
    l = p.lugares[l.id]
    PE.menu_inmueble(p, l)
    elegir(robot, OFERTA)
    elegir(robot, "Vender")
    saldo = p.j.banco
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    p = robot.p
    l = p.lugares[l.id]
    assert not AP.permite(p, l) and p.j.banco == saldo
    assert OP.titular(p, l)[1]["titular_negocio"] == {"vida_id": "titular-1"}
