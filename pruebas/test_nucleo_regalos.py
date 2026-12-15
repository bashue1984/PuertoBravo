"""Consentimiento real de menús y conservación de los depósitos originales."""
import copy

import pygame
import pytest

from juego import nucleo_regalos as G, nucleo_estado as NE, nucleo_espiritu as NG, ciclo_vida as C
from juego import inventario_npc as I, equipo_especial as E, mochila, combate
from juego.entidades import Persona
from juego.menus import Menu
from pruebas.ayudas.menus import _ir_a
from pruebas.test_182_trucos import _partida
from pruebas.test_171_calle import _al_descubierto


def _preparar(robot):
    p = _partida(robot, vida_realista=False)
    _al_descubierto(p)
    C.cuerpo(p)["edad_dias"] = 30 * C.ANIO
    q = Persona("civil", *p.pos(), "Miembro que decide")
    q.ficha = {"confianza": 100}
    q.estado, q.arma, q.salud = "quieto", None, 100.
    p.personas.append(q)
    C.cuerpo(p, q)["edad_dias"] = 30 * C.ANIO
    assert p.sis.nucleo.agregar(q) and NE.miembro(p, q)
    q.tr_bolsillo = dict(dinero=0, objetos=[], municion=0, control_finito=True)
    q.dinero = 0
    p.j.mochila = []
    p.j.armas = {"punos": {"cargador": 0, "reserva": 0}}
    p.j.arma = "punos"
    for k in E.EQUIPO:
        p.j.objetos[k] = 0
        E.estado(q)[k] = False
    return p, q


def _elegir(robot, texto):
    m = robot.app.pila[-1]
    assert isinstance(m, Menu)
    o = next(o for o in m.opciones if o.texto == texto)
    _ir_a(robot, m, o, texto)
    robot.tecla(pygame.K_RETURN)


def _objeto():
    return {"id": next(iter(mochila.CATALOGO)), "robado": True,
            "procedencia": {"serie": "conservar", "duenos": ["anterior"]}, "estado": 37}


def _oferta_propia(robot, p, q, nombre):
    assert G.menu(p, q)
    _elegir(robot, "Ofrecer un regalo propio")
    _elegir(robot, nombre)
    assert p.sis.nucleo_regalos.oferta is not None


def test_regalo_propio_exige_confirmacion_y_conserva_metadatos_una_vez(robot, monkeypatch):
    p, q = _preparar(robot)
    objeto = _objeto()
    original = copy.deepcopy(objeto)
    p.j.mochila.append(objeto)
    delitos = []
    monkeypatch.setattr(p, "delito", lambda *a, **k: delitos.append((a, k)))
    _oferta_propia(robot, p, q, mochila.CATALOGO[objeto["id"]]["nombre"])
    assert p.j.mochila == [original] and q.tr_bolsillo["objetos"] == []
    m = p.app.pila[-1]
    callback = next(o.accion for o in m.opciones if o.texto == "Aceptar regalo")
    _elegir(robot, "Aceptar regalo")
    assert p.j.mochila == [] and q.tr_bolsillo["objetos"] == [original]
    assert q.tr_bolsillo["objetos"][0] is objeto
    callback()
    assert q.tr_bolsillo["objetos"] == [original] and p.j.mochila == []
    assert NE.ficha(p, q)["regalos"]["entregas"] == 1
    assert "pendiente" not in NE.ficha(p, q)["regalos"] and delitos == []


@pytest.mark.parametrize("salida", ["Rechazar regalo", "escape"])
def test_rechazar_o_cancelar_nunca_consumen_pertenencias(robot, salida):
    p, q = _preparar(robot)
    objeto = _objeto()
    p.j.mochila.append(objeto)
    _oferta_propia(robot, p, q, mochila.CATALOGO[objeto["id"]]["nombre"])
    if salida == "escape":
        robot.tecla(pygame.K_ESCAPE)
    else:
        _elegir(robot, salida)
    assert p.j.mochila == [objeto] and not q.tr_bolsillo["objetos"]
    assert p.sis.nucleo_regalos.oferta is None
    assert "pendiente" not in NE.ficha(p, q)["regalos"]
    assert NE.ficha(p, q)["regalos"].get("entregas", 0) == 0


@pytest.mark.parametrize("cambio", ["objeto", "cuerpo", "control", "ausencia"])
def test_oferta_obsoleta_no_entrega_otro_objeto_ni_otro_cuerpo(robot, cambio):
    p, q = _preparar(robot)
    objeto = _objeto()
    p.j.mochila.append(objeto)
    ficha = NE.ficha(p, q)
    _oferta_propia(robot, p, q, mochila.CATALOGO[objeto["id"]]["nombre"])
    if cambio == "objeto":
        p.j.mochila[0] = copy.deepcopy(objeto)  # Iguales datos, otra unidad real.
    elif cambio == "cuerpo":
        C.cuerpo(p, q)["id"] += "-otro"
    elif cambio == "control":
        p.sis.posesion.generacion += "-otro"
    else:
        p.personas.remove(q)
    _elegir(robot, "Aceptar regalo")
    assert p.j.mochila == [objeto] and q.tr_bolsillo["objetos"] == []
    assert ficha["regalos"].get("entregas", 0) == 0
    assert "pendiente" not in ficha["regalos"]


def test_miembro_elige_oferta_sin_ser_despojado_y_jugador_acepta(robot, monkeypatch):
    p, q = _preparar(robot)
    objeto = _objeto()
    q.tr_bolsillo["objetos"] = [objeto]
    q.arma, q.tr_bolsillo["municion"] = "pistola", 4
    E.estado(q).update(mascara_gas=True, tapones_oidos=True)
    monkeypatch.setattr(G.random, "choice", lambda filas: filas[0])
    assert not I.transferir(p, q)
    assert q.tr_bolsillo["objetos"] == [objeto] and p.j.mochila == []
    assert G.menu(p, q)
    _elegir(robot, "Preguntar si quiere hacerte un regalo")
    assert q.tr_bolsillo["objetos"] == [objeto] and p.j.mochila == []
    _elegir(robot, "Aceptar regalo")
    assert p.j.mochila == [objeto] and q.tr_bolsillo["objetos"] == []
    assert p.j.mochila[0] is objeto
    assert q.arma == "pistola" and q.tr_bolsillo["municion"] == 4
    assert all(E.estado(q)[k] is True for k in E.EQUIPO)
    assert NE.ficha(p, q)["regalos"]["entregas"] == 1


def test_arma_regalada_conserva_municion_finita_y_metadatos_sin_crear_cargador(robot):
    p, q = _preparar(robot)
    arma = {"cargador": 2, "reserva": 5, "personalizacion": {"acabado": "propio"}, "desgaste": 17}
    p.j.armas["pistola"] = copy.deepcopy(arma)
    p.j.arma = "pistola"
    _oferta_propia(robot, p, q, p.armas_d["pistola"]["nombre"])
    _elegir(robot, "Aceptar regalo")
    assert "pistola" not in p.j.armas and p.j.arma == "punos"
    assert q.arma == "pistola" and q.tr_bolsillo["municion"] == 7
    assert q.tr_bolsillo["arma_metadatos"] == {"personalizacion": {"acabado": "propio"}, "desgaste": 17}
    assert I.preparar(p, q)["municion"] == 7
    assert not I.transferir(p, q)
    assert q.arma == "pistola" and q.tr_bolsillo["municion"] == 7


def test_municion_en_ambos_sentidos_sale_de_la_reserva_real(robot, monkeypatch):
    p, q = _preparar(robot)
    q.arma, q.tr_bolsillo["municion"] = "pistola", 4
    p.j.armas["pistola"] = {"cargador": 2, "reserva": 3, "marca": "intacta"}
    _oferta_propia(robot, p, q, "Una unidad de munición de " + p.armas_d["pistola"]["nombre"])
    _elegir(robot, "Aceptar regalo")
    assert p.j.armas["pistola"] == {"cargador": 2, "reserva": 2, "marca": "intacta"}
    assert q.tr_bolsillo["municion"] == 5
    while p.app.pila[-1] is not p:
        robot.tecla(pygame.K_ESCAPE)
    monkeypatch.setattr(G.random, "choice", lambda filas: filas[0])
    assert G.menu(p, q)
    _elegir(robot, "Preguntar si quiere hacerte un regalo")
    _elegir(robot, "Aceptar regalo")
    assert p.j.armas["pistola"] == {"cargador": 2, "reserva": 3, "marca": "intacta"}
    assert q.tr_bolsillo["municion"] == 4 and q.arma == "pistola"


def test_proteccion_real_no_reemplaza_equipo_ni_crea_unidades(robot):
    p, q = _preparar(robot)
    p.j.objetos["mascara_gas"] = 2
    _oferta_propia(robot, p, q, E.EQUIPO["mascara_gas"][0])
    _elegir(robot, "Aceptar regalo")
    assert p.j.objetos["mascara_gas"] == 1 and E.estado(q)["mascara_gas"] is True
    assert all(d["id"] != "mascara_gas" for d in G.inventario(p, q, True))
    p.j.armas["pistola"] = {"cargador": 4, "reserva": 6}
    q.arma, q.tr_bolsillo["municion"] = "cuchillo", 0
    assert all(d["tipo"] != "arma" for d in G.inventario(p, q, True))
    assert p.j.armas["pistola"] == {"cargador": 4, "reserva": 6} and q.arma == "cuchillo"


def test_regalos_no_eluden_limites_de_edad_de_armas(robot):
    p, q = _preparar(robot)
    C.cuerpo(p, q)["edad_dias"] = 12 * C.ANIO
    p.j.armas["pistola"] = {"cargador": 3, "reserva": 8}
    q.arma = None
    assert NE.miembro(p, q)
    assert not any(d["tipo"] in ("arma", "municion") for d in G.inventario(p, q, True))
    assert p.j.armas["pistola"] == {"cargador": 3, "reserva": 8}



def test_miembro_menor_recibe_objeto_inofensivo_pero_no_alcohol_ni_objetos_restringidos(robot):
    p, q = _preparar(robot)
    C.cuerpo(p, q)["edad_dias"] = 12 * C.ANIO
    regalo = _objeto()
    regalo["robado"] = False
    p.j.mochila = [regalo, {"id": "licor_de_mod", "sello": {"intacto": True}}]
    p.j.sustancias["alcohol"] = 3
    p.datos.setdefault("infancia_pertenencias", []).append(dict(categoria="mochila", objeto="licor_de_mod"))
    candidatos = G.inventario(p, q, True)
    assert [d["id"] for d in candidatos] == [regalo["id"]]
    _oferta_propia(robot, p, q, mochila.CATALOGO[regalo["id"]]["nombre"])
    _elegir(robot, "Aceptar regalo")
    assert q.tr_bolsillo["objetos"] == [regalo]
    assert p.j.sustancias["alcohol"] == 3
    assert p.j.mochila == [{"id": "licor_de_mod", "sello": {"intacto": True}}]


@pytest.mark.parametrize("evento", ["antes_guardar", "antes_cambiar_mapa"])
def test_guardado_viaje_o_cambio_espiritual_cancelan_consentimiento(robot, evento):
    p, q = _preparar(robot)
    objeto = _objeto()
    p.j.mochila = [objeto]
    _oferta_propia(robot, p, q, mochila.CATALOGO[objeto["id"]]["nombre"])
    p.eventos.emitir(evento)
    assert p.sis.nucleo_regalos.oferta is None
    assert "pendiente" not in NE.ficha(p, q)["regalos"]
    if evento == "antes_guardar":
        datos = copy.deepcopy(p.j.comunidad.a_dict())
        p.j.comunidad.de_dict(datos)
    _elegir(robot, "Aceptar regalo")
    assert p.j.mochila == [objeto] and q.tr_bolsillo["objetos"] == []
    assert NE.ficha(p, q)["regalos"].get("entregas", 0) == 0



def test_entrada_espiritual_nativa_invalida_la_oferta_sin_perder_regalo(robot):
    p, q = _preparar(robot)
    objeto = _objeto()
    p.j.mochila = [objeto]
    _oferta_propia(robot, p, q, mochila.CATALOGO[objeto["id"]]["nombre"])
    confirmar = next(o.accion for o in p.app.pila[-1].opciones if o.texto == "Aceptar regalo")
    assert p.sis.espiritu.desbloquear_1929()
    assert p.sis.espiritu.entrar()
    assert p.sis.nucleo_regalos.oferta is None
    confirmar()
    assert p.j.mochila == [objeto] and q.tr_bolsillo["objetos"] == []
    assert "pendiente" not in NE.ficha(p, q)["regalos"]



def test_espiritu_y_reencarnacion_del_miembro_exigen_otra_oferta_real(robot):
    p, q = _preparar(robot)
    objeto = _objeto()
    p.j.mochila = [objeto]
    ficha = NE.ficha(p, q)
    generacion = ficha.get("generacion_forma", 0)
    _oferta_propia(robot, p, q, mochila.CATALOGO[objeto["id"]]["nombre"])
    confirmar = next(o.accion for o in p.app.pila[-1].opciones if o.texto == "Aceptar regalo")
    assert NG.entrar(p, q)
    assert NE.espiritual(p, q) and p.sis.nucleo_regalos.oferta is None
    assert NG.reencarnar(p, q)
    assert NE.ficha(p, q) is ficha and not NE.espiritual(p, q)
    assert ficha["generacion_forma"] == generacion + 2
    confirmar()
    assert p.j.mochila == [objeto] and q.tr_bolsillo["objetos"] == []
    while p.app.pila[-1] is not p:
        robot.tecla(pygame.K_ESCAPE)
    _oferta_propia(robot, p, q, mochila.CATALOGO[objeto["id"]]["nombre"])
    _elegir(robot, "Aceptar regalo")
    assert p.j.mochila == [] and q.tr_bolsillo["objetos"] == [objeto]
    assert ficha["regalos"]["entregas"] == 1


def test_cambio_de_control_cancela_pendiente_sin_necesitar_callback_de_menu(robot):
    p, q = _preparar(robot)
    objeto = _objeto()
    p.j.mochila = [objeto]
    _oferta_propia(robot, p, q, mochila.CATALOGO[objeto["id"]]["nombre"])
    confirmacion = p.app.pila[-1]
    p.sis.posesion.generacion += "-otro"
    robot.frames(1, dt=.05)
    assert confirmacion not in p.app.pila
    assert p.sis.nucleo_regalos.oferta is None
    assert "pendiente" not in NE.ficha(p, q)["regalos"]
    assert p.j.mochila == [objeto] and q.tr_bolsillo["objetos"] == []


def test_cerrar_o_rechazar_confirmacion_antigua_no_cancela_otro_regalo(robot):
    p, q = _preparar(robot)
    objeto = _objeto()
    p.j.mochila = [objeto]
    _oferta_propia(robot, p, q, mochila.CATALOGO[objeto["id"]]["nombre"])
    anterior = p.app.pila[-1]
    sistema = p.sis.nucleo_regalos
    vieja = sistema.oferta
    rechazar = next(o.accion for o in anterior.opciones if o.texto == "Rechazar regalo")
    _oferta_propia(robot, p, q, mochila.CATALOGO[objeto["id"]]["nombre"])
    nueva = sistema.oferta
    actual = p.app.pila[-1]
    assert nueva is not vieja and nueva["id"] != vieja["id"]
    assert sistema.aceptar(vieja) is False
    rechazar()
    p.app.cerrar(anterior)
    assert p.app.pila[-1] is actual and sistema.oferta is nueva
    assert NE.ficha(p, q)["regalos"]["pendiente"]["id"] == nueva["id"]
    assert p.j.mochila == [objeto] and q.tr_bolsillo["objetos"] == []
    _elegir(robot, "Aceptar regalo")
    assert p.j.mochila == [] and q.tr_bolsillo["objetos"] == [objeto]
    assert NE.ficha(p, q)["regalos"]["entregas"] == 1


def _arma_guardada(p):
    ident = next(k for k, d in p.armas_d.items()
                 if k not in ("punos", "pies", "pistola") and d.get("tipo") == "fuego" and d.get("cargador", 0) > 0)
    return {"tipo": "arma", "id": ident, "municion": 7,
            "metadatos": {"estado": 42, "procedencia": {"serie": "arma-real"}}, "robado": True}


def test_regalo_arma_guardada_conserva_municion_metadatos_y_arma_equipada(robot, monkeypatch):
    p, q = _preparar(robot)
    arma = _arma_guardada(p)
    q.arma, q.tr_bolsillo["municion"] = "pistola", 4
    q.tr_bolsillo["objetos"] = [arma]
    monkeypatch.setattr(G.random, "choice", lambda filas: filas[0])
    assert G.menu(p, q)
    _elegir(robot, "Preguntar si quiere hacerte un regalo")
    repetir = next(o.accion for o in p.app.pila[-1].opciones if o.texto == "Aceptar regalo")
    _elegir(robot, "Aceptar regalo")
    esperado = dict(arma["metadatos"], robado=True, cargador=0, reserva=7)
    assert p.j.armas[arma["id"]] == esperado and p.j.mochila == []
    assert q.tr_bolsillo["objetos"] == [] and q.arma == "pistola" and q.tr_bolsillo["municion"] == 4
    repetir()
    assert p.j.armas[arma["id"]] == esperado
    assert NE.ficha(p, q)["regalos"]["entregas"] == 1
    while p.app.pila[-1] is not p:
        p.app.cerrar(p.app.pila[-1])
    p.cfg["permitir_trucos"] = False
    p.j.arma = arma["id"]
    sonidos = []
    sonar = p.son
    def oir(nombre, *args, **kw):
        sonidos.append(nombre)
        return sonar(nombre, *args, **kw)
    monkeypatch.setattr(p, "son", oir)
    robot.tecla(pygame.K_r)
    assert p.j.armas[arma["id"]]["cargador"] > 0
    assert p.j.armas[arma["id"]]["cargador"] + p.j.armas[arma["id"]]["reserva"] == 7
    assert "recarga" in sonidos
    robot.frames(20, dt=.05)
    blanco = Persona("enemigo", p.j.x, p.j.y + 3, "Blanco del arma regalada")
    blanco.estado, blanco.arma, blanco.salud, blanco.hostil = "quieto", None, 1000., True
    p.personas.append(blanco)
    p.objetivo = blanco
    p.cfg["punteria"] = "completa"
    monkeypatch.setattr(combate.random, "random", lambda: 0.0)  # Acierto reproducible, daño nativo intacto.
    robot.tecla(pygame.K_SPACE)
    assert blanco.salud < 1000.
    assert p.armas_d[arma["id"]]["sonido"] in sonidos
    assert p.j.armas[arma["id"]]["cargador"] + p.j.armas[arma["id"]]["reserva"] == 6
    assert p.j.armas[arma["id"]]["procedencia"] == arma["metadatos"]["procedencia"]


@pytest.mark.parametrize("compatible", [False, True])
def test_arma_duplicada_solo_ofrece_municion_compatible_y_retiene_cuerpo_del_arma(robot, compatible, monkeypatch):
    p, q = _preparar(robot)
    arma = _arma_guardada(p)
    q.tr_bolsillo["objetos"] = [arma]
    propios = dict(arma["metadatos"], robado=True, cargador=2, reserva=3)
    if not compatible:
        propios["estado"] = 81
    p.j.armas[arma["id"]] = copy.deepcopy(propios)
    filas = G.inventario(p, q, False)
    if not compatible:
        assert filas == [] and p.j.armas[arma["id"]] == propios
        assert q.tr_bolsillo["objetos"] == [arma] and arma["municion"] == 7
        return
    assert len(filas) == 1 and filas[0]["tipo"] == "municion_reserva"
    monkeypatch.setattr(G.random, "choice", lambda filas: filas[0])
    assert G.menu(p, q)
    _elegir(robot, "Preguntar si quiere hacerte un regalo")
    _elegir(robot, "Aceptar regalo")
    assert q.tr_bolsillo["objetos"][0] is arma and arma["municion"] == 6
    assert p.j.armas[arma["id"]] == dict(propios, reserva=4) and p.j.mochila == []
