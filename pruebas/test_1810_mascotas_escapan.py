"""Los animales muy descuidados que se escapan (mascotas_escapan.py): apagado de serie; con avisos cada día, se van y se les
recupera en la protectora haciendo las paces. Gato, perro y perros que guardan; nunca se pierden."""
import json

import pytest

from juego import config, gato_casa, mascotas_escapan as E, menus_animales, menus_extra, opciones_dep
from juego import perros_guardia as PG
from juego.entidades import Jugador
from ayudas.menus import cambiar_opcion, elegir

AJ = E.AJ


def _partida(robot, modo="normal", gato=False, perro=False):
    p = robot.nueva_partida()
    p.cfg["mascotas_mas"], p.cfg["mascotas_escapan"], p.cfg["gato_aranazo"] = True, modo, "no"
    p.cfg["voz_tras_sonido"] = False                         # se dice en el momento, sin esperar a que acabe el sonido
    p.t_evento = 1e9
    p.j.dinero = 5000
    if gato:
        p.j.mascotas_mas.gato = {"nombre": "Mishi", "vinculo": 0, "hambre": 100, "casa": "casa_abuela", "sexo": "m", "trucos": {"sentarse": 100}}
    if perro:
        p.j.perro, p.j.perro_hambre, p.j.perro_confianza = "Rufo", 100.0, 0.0
        p.j.perro_adiestra = {"nivel": 42.0}
        p.crear_perro()
    return p


def _noches(p, n=1):
    for _ in range(n):
        p.dia += 1
        p.sis.mascotas._al_dia(p.dia)


def _protectora(robot, p):
    while robot.app.pila[-1] is not p:
        robot.app.pila.pop()
    menus_extra.protectora(p, next(l for l in p.lugares.values() if l.tipo == "protectora"))
    return [o.texto for o in robot.app.pila[-1].opciones]


def test_apagada_de_serie_no_se_escapa_nadie(robot):
    p = _partida(robot, modo=config.POR_DEFECTO["mascotas_escapan"], gato=True, perro=True)
    assert p.cfg["mascotas_escapan"] == "no"
    p.j.dinero = 100
    _noches(p, 30)
    assert p.j.mascotas_mas.gato and p.j.perro == "Rufo" and not E.fugados(p) and "se escap" not in robot.dicho() and p.j.dinero == 100


@pytest.mark.parametrize("modo, dias", [("normal", "escapa_dias"), ("paciente", "escapa_dias_paciente")])
def test_el_gato_avisa_cada_dia_rompe_algo_y_se_escapa(robot, modo, dias):
    p = _partida(robot, modo, gato=True)
    for k in range(AJ.entero(dias)):
        n, dinero = len(robot.dicho()), p.j.dinero
        _noches(p)
        nuevo, quedan = robot.dicho()[n:], AJ.entero(dias) - k
        assert (f"Quedan {quedan} días" if quedan > 1 else "Es el último día") in nuevo
        assert p.j.dinero == dinero - (AJ.entero("escapa_rompe_euros") if k + 1 >= AJ("escapa_rompe_desde") else 0)
        assert p.j.mascotas_mas.gato
    _noches(p)
    assert not p.j.mascotas_mas.gato and [x["que"] for x in E.fugados(p)] == ["gato"] and "se ha escapado" in robot.dicho()


def test_con_darle_de_comer_deja_de_contar(robot):
    p = _partida(robot, gato=True)
    _noches(p, 3)
    p.cfg["gato_comida"] = "siempre"
    assert gato_casa.comer(p, p.j.mascotas_mas.gato)
    _noches(p)
    assert p.j.mascotas_mas.gato and p.j.mascotas_mas.descuido == {}


def test_haciendo_las_paces_en_varias_visitas_vuelve_entero(robot):
    p = _partida(robot, gato=True)
    _noches(p, 4)
    assert not any("Hacer las paces" in t for t in _protectora(robot, p))     # el primer día aún le buscan
    _noches(p)
    assert "han encontrado a Mishi" in robot.dicho()
    for k in range(1, AJ.entero("escapa_visitas") + 1):
        textos = _protectora(robot, p)
        assert not any("un gato para tu casa" in t for t in textos)       # no se adopta otro mientras espera
        elegir(robot, f"Hacer las paces con Mishi, que se escapó: visita {k} de 3")
        if k < 3:
            assert any("Hoy ya habéis estado juntos" in o.texto for o in robot.app.pila[-1].opciones)
            elegir(robot, "Hacer las paces con Mishi")                    # dos veces el mismo día no cuenta
            assert E.fugados(p)[0]["visitas"] == k and "vuelve mañana" in robot.dicho()
            _noches(p)
    g = p.j.mascotas_mas.gato
    assert not any("Hacer las paces con Mishi" in o.texto for o in robot.app.pila[-1].opciones)
    assert not E.fugados(p) and g["nombre"] == "Mishi" and g["trucos"] == {"sentarse": 100} and g["vinculo"] == AJ.entero("escapa_vuelve") and g["hambre"] == 0
    assert "Habéis hecho las paces" in robot.dicho() and "Vuelve a vivir en" in robot.dicho()


def test_el_perro_que_va_contigo_se_escapa_y_vuelve_a_tu_lado(robot):
    p = _partida(robot, perro=True)
    p.j.perro_confianza = 60.0
    _noches(p, 2)
    assert p.j.perro_confianza == 10.0 and "se va fiando menos" in robot.dicho()   # sin comer, pierde la confianza poco a poco
    _noches(p, 1 + AJ.entero("escapa_dias"))
    assert p.j.perro == "" and p.perro() is None
    _noches(p)
    p.cfg["perros_max"] = 1
    assert not p.sis.mascotas.cabe_otro_perro()                           # el fugado guarda su sitio
    p.cfg["mascotas_escapan"] = "no"                                      # con la opción ya apagada, a la primera visita
    _protectora(robot, p)
    m = robot.app.pila[-1]
    oferta = next(o for o in m.opciones if "euros de donativo" in o.texto)
    elegir(robot, "Hacer las paces con Rufo, que se escapó: visita 1 de 1")
    assert robot.app.pila[-1] is m and any("Dejar a Rufo en la protectora" in o.texto for o in m.opciones)
    assert not any("Hacer las paces" in o.texto or "euros de donativo" in o.texto for o in m.opciones)
    p.cfg["perros_max"] = 3
    dinero = p.j.dinero
    oferta.accion()
    assert p.j.dinero == dinero
    assert p.j.perro == "Rufo" and p.perro() is not None and p.j.perro_adiestra["nivel"] == 42.0 and p.j.perro_confianza == AJ("escapa_vuelve") and not E.fugados(p)


def test_con_otro_perro_a_tu_lado_vuelve_a_guardar(robot):
    p = _partida(robot)
    p.j.perro = "Luna"
    p.crear_perro()
    PG.lista(p).append({"nombre": "Thor", "raza": "", "sexo": "h", "hambre": 100.0, "confianza": 0.0, "adiestra": 10.0, "enfermo": False, "vacuna": -1, "salud": 100.0,
                        "puesto": {"tipo": "lugar", "id": "casa_abuela"}})
    _noches(p, 5)
    assert not PG.lista(p) and E.fugados(p)[0]["que"] == "guardian"
    for _ in range(3):
        E.visitar(p, E.fugados(p)[0])
        p.dia += 1
    assert p.j.perro == "Luna" and [f["nombre"] for f in PG.lista(p)] == ["Thor"] and "Se queda en" in robot.dicho()


def test_en_prision_y_con_el_vecino_no_cuenta(robot, monkeypatch):
    p = _partida(robot, gato=True)
    monkeypatch.setattr(p, "jus_preso", lambda: {"dias": 9})
    _noches(p, 10)
    assert p.j.mascotas_mas.gato and not p.j.mascotas_mas.descuido
    monkeypatch.setattr(p, "jus_preso", lambda: None)
    p.j.mascotas_mas.gato["vinculo"] = 0
    p.j.mascotas_mas.vecino = {"nombre": "Nuria", "desde": p.dia}
    PG.lista(p).append({"nombre": "Thor", "sexo": "h", "hambre": 100.0, "confianza": 0.0, "salud": 100.0, "puesto": {"tipo": "lugar", "id": "casa_abuela"}})
    p.j.dinero = 5000
    _noches(p, 10)
    assert p.j.mascotas_mas.gato and [f["nombre"] for f in PG.lista(p)] == ["Thor"] and not E.fugados(p)


def test_el_movil_dice_donde_esta_y_lo_marca_en_el_gps(robot):
    p = _partida(robot, gato=True)
    _noches(p, 4)
    assert menus_animales.opcion_movil(p)
    menus_animales.menu(p)
    assert any("Le están buscando" in o.texto for o in robot.app.pila[-1].opciones)
    robot.app.pila.pop()
    _noches(p)
    menus_animales.menu(p)
    elegir(robot, "Mishi se escapó y está en la protectora")
    assert robot.app.pila[-1] is p and p.gps is not None


def test_guardar_y_cargar_y_partidas_de_antes(robot):
    p = _partida(robot, gato=True)
    _noches(p, 2)
    p.j.mascotas_mas.fugados.append({"que": "perro", "datos": {"nombre": "Rufo", "sexo": "h"}, "desde": 1, "visitas": 1, "ultima": 2, "aparecido": True})
    d = json.loads(json.dumps(p.j.a_dict()))
    j = Jugador()
    j.de_dict(d)
    assert j.mascotas_mas.descuido == {"gato": 2} and j.mascotas_mas.fugados == p.j.mascotas_mas.fugados
    d.pop("mm_descuido")
    d.pop("mm_fugados")
    j = Jugador()
    j.de_dict(d)
    assert j.mascotas_mas.descuido == {} and j.mascotas_mas.fugados == []


def test_la_opcion_en_el_menu(robot):
    _partida(robot, config.POR_DEFECTO["mascotas_escapan"])
    c = cambiar_opcion(robot, "mascotas_escapan", con={"mascotas_mas": True})
    assert c.antes == "no" and c.despues in config.OPCIONES["mascotas_escapan"] and "mascotas_escapan" in opciones_dep.FOTO
