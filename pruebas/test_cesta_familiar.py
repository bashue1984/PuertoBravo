"""Pedidos familiares, confianza y raciones reales durante la infancia."""
import copy
import json
from pathlib import Path

import pygame
import pytest

from juego import ciclo_vida as C, infancia_familia as F, prision_prologo as PP
from juego.menus import EntradaTexto
from pruebas.test_182_trucos import _poner
from pruebas.test_amistad_infancia import salir
from pruebas.test_infancia_compras import COMPRAS, abrir, familia, foto, inicio, producto


def _confianza(p):
    return [r.get("confianza", 0) for r in F._registros(p.sis.infancia)]


def _estado(p):
    return foto(p), copy.deepcopy(p.j.despensa), _confianza(p)


@pytest.mark.parametrize("indice,pid,n", [(0, "queso", 6), (1, "chocolatina", 24), (2, "hist_pescado_patatas", 5)])
def test_pedir_con_mayusculas_intro_guarda_en_casa_y_cobra_una_sola_vez(familia, robot, indice, pid, n):
    p = familia
    actividad = COMPRAS[indice]
    s, c = p.sis.infancia, p.sis.comercio_local
    l = p.lug(p.sis.infancia_compras.ficha(actividad)["lugar"])
    precio = p.precio_producto(l, p.producto(pid))
    menu = abrir(p, actividad)
    opcion = producto(p, menu, pid)
    menu.i = menu.opciones.index(opcion)
    assert "Mayúsculas" in opcion.ayuda
    robot.tecla(pygame.K_RETURN, mod=pygame.KMOD_SHIFT)
    entrada = p.app.pila[-1]
    assert isinstance(entrada, EntradaTexto)
    entrada.texto_tecleado(str(n))
    robot.tecla(pygame.K_RETURN)
    assert p.j.dinero == 1000 - precio * n and c.caja(l)["saldo"] == precio * n
    assert next(o for o in c.ofertas(l, l.id, "llevar") if o["id"] == pid)["disponibles"] == 24 - n
    assert p.j.stats["compras"] == 1 and p.reloj == inicio(p) + 15
    assert s.datos["actividades_anuales"] == {actividad: 1}
    assert not p.j.encima and p.despensa(F._hogar(s)) == [p._lote_de(p.producto(pid), n)]
    assert _confianza(p) == [n - 1] * 3
    assert f"Confianza: {n - 1} de 100." in F.resumen(s)
    antes = _estado(p)
    opcion.varios(n)
    opcion.accion()
    assert _estado(p) == antes


def test_flechas_ajustan_unidades_y_precio_y_la_compra_personal_no_suma_confianza(familia, robot):
    p = familia
    producto(p, abrir(p), "pan").accion()
    assert _confianza(p) == [0, 0, 0]
    menu = abrir(p)
    o = producto(p, menu, "pan")
    menu.i = menu.opciones.index(o)
    for k in (pygame.K_RIGHT, pygame.K_RIGHT, pygame.K_LEFT):
        robot.tecla(k)
    assert "2 unidades" in menu.opciones[menu.i].texto
    robot.tecla(pygame.K_RETURN)
    assert p.j.encima == [p._lote_de(p.producto("pan"))]
    assert p.despensa(F._hogar(p.sis.infancia)) == [p._lote_de(p.producto("pan"), 2)]
    assert _confianza(p) == [1, 1, 1] and p.j.infancia.datos["amistad"] == 1


def test_sin_cargo_ni_tiempo_por_cantidad_invalida_falta_de_sitio_o_cancelacion(familia, robot):
    p = familia
    casa = F._hogar(p.sis.infancia)
    p.j.despensa[casa.id] = [p._lote_de(p.producto("queso"), p.sitio_capacidad(casa, "nevera") - 1)]
    m = abrir(p)
    m.i = m.opciones.index(producto(p, m, "queso"))
    antes = _estado(p)
    robot.tecla(pygame.K_RETURN, mod=pygame.KMOD_SHIFT)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is m and _estado(p) == antes
    for n in (0, -1, True, 1.5, "2", 2, 25):
        producto(p, m, "queso").varios(n)
        assert _estado(p) == antes and p.reloj == inicio(p)
    p.j.dinero = 1
    antes = _estado(p)
    producto(p, m, "pan").varios(5)
    assert _estado(p) == antes and p.reloj == inicio(p)


def test_pedido_no_acepta_cambio_de_cantidad_y_no_duplica_lote(familia, monkeypatch):
    p = familia
    c = p.sis.comercio_local
    original = c.comprar

    def comprar(l, servicio, pid, cantidad=1, **kw):
        antes = _estado(p)
        assert not original(l, servicio, pid, 1, **kw)["ok"]
        assert not original(l, servicio, pid, cantidad + 1, **kw)["ok"]
        assert _estado(p) == antes
        r = original(l, servicio, pid, cantidad, **kw)
        assert r == original(l, servicio, pid, cantidad, **kw)
        return r

    monkeypatch.setattr(c, "comprar", comprar)
    producto(p, abrir(p), "pan").varios(3)
    assert p.j.stats["compras"] == 1 and _confianza(p) == [2] * 3
    assert p.despensa(F._hogar(p.sis.infancia)) == [p._lote_de(p.producto("pan"), 3)]


@pytest.mark.parametrize("cambio", ["hogar", "tutor", "llena"])
def test_cambios_durante_el_pedido_no_dan_comida_ni_confianza(familia, monkeypatch, cambio):
    p = familia
    s = p.sis.infancia
    casa = F._hogar(s)
    paso = C.paso

    def interrumpir(p, minutos):
        paso(p, minutos)
        if cambio == "hogar":
            s.datos["hogar"] = "casa_padres"
        elif cambio == "tutor":
            p.sis.infancia_compras._tutor()["cuerpo"]["muerto"] = True
        else:
            p.j.despensa[casa.id] = [p._lote_de(p.producto("pan"), p.sitio_capacidad(casa, "despensa"))]

    monkeypatch.setattr(C, "paso", interrumpir)
    antes = foto(p)
    producto(p, abrir(p), "pan").varios(3)
    assert foto(p) == antes and _confianza(p) == [0, 0, 0] and p.reloj == inicio(p) + 15
    if cambio != "llena":
        assert not p.j.despensa.get(casa.id)


def test_autonomia_guardado_y_comidas_de_todos_los_presentes(familia):
    p = familia
    C.cuerpo(p)["edad_dias"] = 16 * C.ANIO
    assert p.sis.infancia_compras.autonoma(COMPRAS[1])
    madre, padre, tutora = F._registros(p.sis.infancia)
    madre["confianza"] = 99
    padre["cuerpo"]["muerto"] = True
    tutora["fisico"]["hambre"] = 50
    producto(p, abrir(p, COMPRAS[1]), "chocolatina").varios(10)
    assert _confianza(p) == [100, 0, 9]
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = p.app.partida
    s = q.sis.infancia
    casa = F._hogar(s)
    assert _confianza(q) == [100, 0, 9] and q._total(q.despensa(casa)) == 10
    assert s.realizar("alimentacion")["ok"]
    assert q._total(q.despensa(casa)) == 7
    assert F._registros(s)[2]["fisico"]["hambre"] < 50
    assert q.j.stats["tentempies"] == 1
    q.dia += 1
    s._rutina()
    s._rutina()
    assert q._total(q.despensa(casa)) == 4 and q.j.stats["tentempies"] == 2
    C.cuerpo(q)["edad_dias"] = 18 * C.ANIO
    s._actualizar_etapa()
    q.limpiar_despensas()
    assert q._total(q.despensa(casa)) == 4 and _confianza(q) == [100, 0, 9]


def test_reserva_y_confianza_persisten_tras_la_salida_real_de_prision(familia, robot):
    p = familia
    s = p.sis.infancia
    producto(p, abrir(p), "agua_botella").varios(8)
    lote = p._lote_de(p.producto("agua_botella"), 8)
    assert p.j.despensa["casa_abuela"] == [lote] and not lote["cad"]
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO
    s._actualizar_etapa()
    assert PP.ingresar(s)
    robot.tecla(pygame.K_ESCAPE)
    s.bloquear()
    assert isinstance(p.app.pila[-1], PP.Escena)
    salir(robot, p)
    p.limpiar_despensas()
    assert s.datos["fase"] == "adulta" and "casa_abuela" in p.j.propiedades
    assert p.despensa(p.lug("casa_abuela")) == [lote] and not p.j.encima
    assert not p.j.despensa.get("casa_padres") and not p.j.despensa.get("casa_tutora_familia")
    assert _confianza(p) == [7, 7, 7]


def test_no_reparte_comida_caducada_alterada_o_restringida_y_respeta_la_opcion(familia):
    p = familia
    s = p.sis.infancia
    p.dia = C.estado(p)["dia"] = 3
    casa = F._hogar(s)
    p.datos["infancia_pertenencias"].append(dict(categoria="comida", objeto="queso"))
    reservas = [dict(p._lote_de(p.producto("pan")), cad=2),
                dict(p._lote_de(p.producto("chocolatina")), comida_alterada={"id": "prueba"}),
                p._lote_de(p.producto("queso")), p._lote_de(p.producto("cafe_lata"))]
    p.j.despensa[casa.id] = copy.deepcopy(reservas)
    assert s.realizar("alimentacion")["raciones_casa"] == 0
    assert p.j.despensa[casa.id] == reservas
    p.j.despensa[casa.id].append(p._lote_de(p.producto("hist_bonbons"), 5))
    p.cfg["compartir_nevera"] = False
    assert s.realizar("alimentacion")["raciones_casa"] == 1
    p.cfg["compartir_nevera"] = True
    assert s.realizar("alimentacion")["raciones_casa"] == 4
    assert p.j.despensa[casa.id] == reservas


def test_calendario_comparte_reserva_infinita_sin_restaurar_lo_estropeado(familia):
    p = familia
    s = p.sis.infancia
    casa = F._hogar(s)
    p.cfg["permitir_trucos"] = True
    _poner(p, "alimentos_infinitos")
    producto(p, abrir(p, COMPRAS[2]), "hist_pescado_patatas").varios(4)
    lote, = p.despensa(casa)
    assert lote["cad"] == p.dia + 1
    caducado = dict(p._lote_de(p.producto("pan")), cad=-1)
    p.despensa(casa).append(caducado)
    p.reloj = 1439
    assert s._avanzar_reloj(1441, cuidado=True) == 1441
    assert lote["cad"] == p.dia + 1 and lote["n"] == 4 and p.j.stats["tentempies"] == 2
    p.truco_alternar("alimentos_infinitos")
    assert s.realizar("alimentacion")["raciones_casa"] == 4
    assert p.despensa(casa) == [caducado] and caducado["cad"] == -1


def test_cesta_traducida_a_los_siete_idiomas():
    from herramientas.i18n.fusionar import problema
    from juego import i18n
    origen = None
    for idioma in ("de", "en", "pl", "pt", "ru", "vi", "zh"):
        ruta = Path(__file__).resolve().parents[1] / "data/idiomas" / idioma / "mods/cesta_familiar.json"
        pares = json.loads(ruta.read_text(encoding="utf-8"))["textos"]
        origen = origen or set(pares)
        assert set(pares) == origen
        cargadas = i18n._textos_de_mods(idioma, {})
        for es, texto in pares.items():
            assert not problema(es, texto), (idioma, es, texto)
            assert cargadas[es] == texto
