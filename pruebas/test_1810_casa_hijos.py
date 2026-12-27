"""La casa que se les da a los hijos mayores (casa_hijos.py): regalarles una tuya o comprarles una, visitarles en su puerta,
que se enfaden y se vayan, y que la casa siga siendo suya con los relevos, con varios protagonistas y al guardar y cargar."""
import json

import pygame
import pytest

from juego import casa_hijos as C, categorias_lugar, config, familia as F, familia_vida, menus_familia, menus_lugar, opciones_dep, trucos
from juego.entidades import Jugador
from juego.menus import Menu
from juego.menus_iglesia import Ceremonia
from ayudas.menus import cambiar_opcion, elegir


def _partida(robot, genero="h", **opciones):
    p = robot.nueva_partida()
    for k, v in dict(dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada", tener_hijos=True, envejecer="no",
                          mercado_precios="no"), **opciones).items():
        if k in p.cfg.v:
            p.cfg[k] = v
    p.t_evento = 1e9
    p.personas, p.t_poblar = [], 1e9
    p.j.dinero = 1000000
    p.j.genero = genero
    p.reloj = 12 * 60.0
    casas = sorted((l for l in p.lugares.values() if l.tipo == "casa" and int(l.get("precio", 0) or 0) > 0 and l.mapa == p.mundo.id
                    and int(l.get("garaje", 0) or 0) >= 2), key=lambda l: l.id)
    return p, casas[0], casas[1]


def _hija(p, nombre="Lucía", sexo="m", dias=1.0):
    h = p.fam_nacer(nombre, sexo=sexo, via="parto", pareja=p.j.pareja)
    h["edad"], h["edad_dia"] = sum(p._fam_duracion(e) for e in F.ETAPAS[:-1]) + dias, p.dia
    h["etapa"], h["carino"] = "adulto", 60
    assert p.fam_es_adulto(h)
    return h


def _pareja(p):
    pers = next(x for x in p.dato_adulto("personas") if x.get("genero") == ("m" if p.j.genero == "h" else "h"))
    p.relacion(pers["id"]).update(estado="pareja", afinidad=60, citas=10)
    p.j.pareja = pers["id"]
    return pers


def _cima(robot):
    return robot.app.pila[-1]


def _textos(robot):
    return [o.texto for o in _cima(robot).opciones]


def _cerrar(robot):
    while _cima(robot) is not robot.p:
        robot.tecla(pygame.K_ESCAPE)


def _escena(robot, tope=80):
    for _ in range(tope):
        c = _cima(robot)
        if not isinstance(c, Ceremonia):
            return
        c.t = 0.0
        robot.frames(1)
    raise AssertionError("la escena no acaba")


def _un_dia(p, n=1):
    for _ in range(n):
        p.dia += 1
        p.sis.casa_hijos._al_dia(p.dia)


# ====================================================================== darle una casa
@pytest.mark.parametrize("genero, sexo", [("h", "m"), ("m", "h")])
def test_se_le_regala_una_casa_tuya_desde_su_menu_y_se_le_visita(robot, genero, sexo):
    p, a, b = _partida(robot, genero)
    p.j.propiedades[:] = [a.id, b.id]
    p.j.muebles[a.id] = ["sofa"]
    p.almacen(a.id)["dinero"] = 50
    pers = _pareja(p)
    h = _hija(p, sexo=sexo)
    h["vida"] = {"ocupacion": "estudia", "pareja": "sin_pareja", "problema": "piso", "noticias": []}
    menus_familia.menu_hijo(p, h)
    elegir(robot, "Darle una casa a Lucía")
    elegir(robot, f"Regalarle {a.nombre}")
    assert "será suya" in robot.dicho().lower() and b.nombre in robot.dicho()
    elegir(robot, "No")
    assert a.id in p.j.propiedades                               # el no es no
    elegir(robot, f"Regalarle {a.nombre}")
    elegir(robot, "Sí, regalársela")
    assert pers["nombre"] in robot.dicho() and "ya no tiene que buscar piso" in robot.dicho()
    assert p.j.propiedades == [b.id] and p.sis.casa_hijos.casa_de(h) is a and h["vida"]["problema"] == "" and h["carino"] == 80
    assert p.almacen(b.id)["dinero"] == 50 and a.id not in p.j.muebles       # tus cosas, contigo; los muebles, con ella
    assert any(o.texto.startswith("Ir a su casa") for o in _cima(robot).opciones) and a.nombre in menus_familia._custodia_txt(p, h)
    _cerrar(robot)
    # en la puerta: es suya, no se compra ni se vende, y se le visita
    menus_lugar._casa(p, a)
    textos = _textos(robot)
    assert ("tu hija" if sexo == "m" else "tu hijo") in textos[0] and "Lucía" in textos[0]
    assert not any(x in t for t in textos for x in ("Comprar", "Vender", "Alquilar"))
    assert not categorias_lugar._pasa(p, "venta", a, [])
    antes = h["carino"]
    elegir(robot, "Visitar a Lucía")
    assert isinstance(_cima(robot), Ceremonia)
    _escena(robot)
    m = _cima(robot)
    assert isinstance(m, Menu) and m.titulo == "Lucía" and h["carino"] == antes + C.AJ("visita_carino")
    assert any(t.startswith("Aconsejar a") for t in _textos(robot)) and any(t.startswith("Ayudar a") for t in _textos(robot))
    _cerrar(robot)
    menus_lugar._casa(p, a)
    elegir(robot, f"Visitar a Lucía con {pers['nombre']}")
    _escena(robot)
    assert h["carino"] == antes + C.AJ("visita_carino")          # la segunda visita del día no suma otra vez


def test_se_le_compra_desde_la_puerta_de_una_casa_en_venta(robot):
    p, a, b = _partida(robot)
    h = _hija(p)
    dinero = p.j.dinero
    menus_lugar._casa(p, a)
    elegir(robot, "Comprarla para Lucía, tu hija")
    elegir(robot, "Sí, comprársela")
    assert _cima(robot) is p and p.j.dinero == dinero - int(a.get("precio")) and a.id not in p.j.propiedades and p.sis.casa_hijos.casa_de(h) is a
    assert "Lucía" in robot.dicho()


def test_sin_dinero_no_se_compra(robot):
    p, a, b = _partida(robot)
    h = _hija(p)
    p.j.dinero = p.j.banco = 0
    assert p.sis.casa_hijos.comprar(h, a) is None and p.sis.casa_hijos.casa_de(h) is None


def test_mudarse_devuelve_la_de_antes(robot):
    p, a, b = _partida(robot)
    h = _hija(p)
    s = p.sis.casa_hijos
    assert s.comprar(h, a)
    assert "Acaba de mudarse" in s.motivo(h) and s.comprar(h, b) is None
    p.dia += C.AJ.entero("mudanza_dias")
    t = s.comprar(h, b)
    assert a.nombre in t and a.id in p.j.propiedades and s.casa_de(h) is b


def test_lo_que_no_se_puede_regalar(robot):
    p, a, b = _partida(robot)
    h = _hija(p)
    s = p.sis.casa_hijos
    p.j.propiedades[:] = [a.id]
    assert "única casa" in s.motivo_regalo(a) and s.regalar(h, a) is None
    p.j.propiedades[:] = [a.id, b.id]
    p.j.creditos.append({"tipo": "hipoteca", "lugar": a.id, "cuota": 100, "quedan": 10, "prox": p.dia + 7, "impagos": 0, "atraso": 0})
    assert "hipoteca" in s.motivo_regalo(a)
    p.j.creditos.clear()
    p.j.garajes[a.id] = [{"modelo": "sedan"}] * (int(b.get("garaje")) + 1)
    assert "garaje" in s.motivo_regalo(a)
    p.j.garajes.clear()
    p.alquilada, vieja = (lambda lid: lid == a.id), p.alquilada
    assert "alquilada" in s.motivo_regalo(a)
    p.alquilada = vieja
    assert s.motivo_regalo(a) == "" and p.lug("casa_abuela") not in s.tuyas()
    p.mision = {"def": {"pasos": []}, "paso": 0}
    assert "misión" in s.motivo(h)
    p.mision = None


# ====================================================================== las opciones
def test_las_opciones_estan_en_el_menu_y_viajan_con_la_partida(robot):
    _partida(robot)
    c = cambiar_opcion(robot, "casa_hijos", con={"tener_hijos": True})
    assert c.antes == config.POR_DEFECTO["casa_hijos"] == "normal" and "20 años" in c.texto_antes and "20 años" in c.ayuda
    c = cambiar_opcion(robot, "casa_hijos_enfado", con={"tener_hijos": True})
    assert c.antes == "normal" and c.despues == "suave"
    assert {"casa_hijos", "casa_hijos_enfado"} <= set(opciones_dep.FOTO)


def test_la_edad_segun_la_opcion(robot):
    p, a, b = _partida(robot, envejecer="despacio")
    h = _hija(p)
    s = p.sis.casa_hijos
    assert p.vs_anios_hijo(h) == 18 and s.candidatos() == []
    assert any("cuando cumpla 20 años" in o.texto for o in s.opciones_hijo(h))
    p.cfg["casa_hijos"] = "adulto"
    assert s.candidatos() == [h]
    p.cfg["casa_hijos"] = "normal"
    h["edad"] += 2.5 * p._vs_dias_anio()
    h.pop("anios_18", None)
    assert p.vs_anios_hijo(h) >= 20 and s.candidatos() == [h]
    s.comprar(h, a)
    p.cfg["casa_hijos"] = "no"                                    # no se dan más; la que tiene sigue siendo suya
    assert s.candidatos() == [] and s.casa_de(h) is a and [o.texto[:12] for o in s.opciones_hijo(h)] == ["Ir a su casa"]


# ====================================================================== si se enfada
def _enfadada(robot, **opciones):
    p, a, b = _partida(robot, **opciones)
    h = _hija(p)
    p.sis.casa_hijos.comprar(h, a)
    h["carino"] = 5
    return p, a, h, p.sis.casa_hijos


def test_enfadada_no_abre_y_se_hacen_las_paces_por_el_telefonillo(robot):
    p, a, h, s = _enfadada(robot)
    _un_dia(p)
    robot.frames(60)
    assert "no quiere saber nada de ti" in robot.dicho()
    menus_lugar._casa(p, a)
    assert not any(t.startswith("Visitar") for t in _textos(robot))
    elegir(robot, "Llamar al telefonillo")
    assert h["carino"] == 11 and "telefonillo" in robot.dicho()
    elegir(robot, "Llamar al telefonillo")                        # hoy ya no cuenta
    assert h["carino"] == 11
    p.dia += 1
    elegir(robot, "Llamar al telefonillo")
    assert h["carino"] == 17 and any(t.startswith("Visitar a Lucía") for t in _textos(robot))


def test_tras_muchos_dias_avisa_y_se_va(robot):
    p, a, h, s = _enfadada(robot)
    _un_dia(p, 1 + C.AJ.entero("enfado_dias") - C.AJ.entero("enfado_aviso"))
    robot.frames(60)
    assert "Quedan 5 días" in robot.dicho() and s.casa_de(h) is a
    _un_dia(p, C.AJ.entero("enfado_aviso"))
    robot.frames(60)
    assert s.casa_de(h) is None and a.id in p.j.propiedades and "ha dejado las llaves" in robot.dicho().lower()


@pytest.mark.parametrize("modo", ["suave", "no"])
def test_con_la_opcion_suave_o_no_nunca_se_va(robot, modo):
    p, a, h, s = _enfadada(robot, casa_hijos_enfado=modo)
    _un_dia(p, 40)
    assert s.casa_de(h) is a
    menus_lugar._casa(p, a)
    assert any(t.startswith("Visitar a") for t in _textos(robot)) == (modo == "no")


def test_de_noche_no_abre_y_si_no_vas_te_escribe(robot):
    p, a, b = _partida(robot)
    h = _hija(p)
    s = p.sis.casa_hijos
    s.comprar(h, a)
    p.reloj = 3 * 60.0
    assert s.visitar(a, s.ficha(a), h) is None and "no se va de visita" in robot.dicho()
    _un_dia(p, C.AJ.entero("echa_dias"))
    robot.frames(60)
    assert "Hace mucho que no vienes" in robot.dicho()


# ====================================================================== relevos, otras vidas, guardar y cargar
def test_seguir_como_ella_es_vivir_en_su_casa_y_su_hermano_conserva_la_suya(robot):
    p, a, b = _partida(robot)
    s = p.sis.casa_hijos
    h, x = _hija(p), _hija(p, "Marcos", "h")
    s.comprar(h, a)
    s.comprar(x, b)
    p.sis.historia_mas.pasar_testigo({"id": h["id"], "nombre": "Lucía", "genero": "m"})
    assert a.id in p.j.propiedades and a.id not in s.casas
    assert b.id not in p.j.propiedades and s.ficha(b)["hijo"] == 0
    assert next(m for m in p.sis.familia_prota.miembros() if m["nombre"] == "Marcos")["lugar"] == b.id
    menus_lugar._casa(p, b)
    assert "Aquí vive Marcos" in _textos(robot)[0] and not any(t.startswith("Comprar") for t in _textos(robot))
    # un hijo nuevo con el mismo número que Marcos no se queda con su casa
    nueva = _hija(p, "Sol")
    nueva["id"] = x["id"]
    assert s.casa_de(nueva) is None


def test_en_la_muerte_permanente_su_casa_es_suya_diga_lo_que_diga_el_testamento(robot):
    p, a, b = _partida(robot)
    h, x = _hija(p), _hija(p, "Marcos", "h")
    p.sis.casa_hijos.comprar(h, a)
    p.j.propiedades[:] = [b.id]
    p.mv()["testamento"] = {"casas": "h:%s" % x["id"]}
    p.vs_relevar("h:%s" % h["id"], p.mv()["testamento"], p.j.nombre)
    assert p.j.propiedades == [a.id]


def test_llevar_su_vida_es_vivir_en_la_casa_que_le_diste(robot):
    p, a, b = _partida(robot)
    h, x = _hija(p), _hija(p, "Marcos", "h")
    s = p.sis.casa_hijos
    s.comprar(h, a)
    s.comprar(x, b)
    familia_vida.vida(p, h)
    o, texto = p.sis.historia_mas.llevar_vida({"id": h["id"]})
    assert o["jugador"]["propiedades"] == [a.id] and a.nombre in texto and a.id not in s.casas
    assert p.vp_dueno_casa(a) and s.candidatos() == [x]           # ya tiene su vida: no se le dan más casas
    familia_vida.vida(p, h)                                       # tener su ficha de hija adulta no borra que es otra de tus vidas
    assert p.sis.historia_mas._vida_de(h) == o["id"]
    p.vp_cambiar_a(o)
    p = robot.app.partida
    p.cfg["tener_hijos"] = True
    assert p.j.propiedades == [a.id]
    menus_lugar._casa(p, b)                                       # la de su hermano, vista desde la otra vida
    assert "Aquí vive Marcos" in _textos(robot)[0]
    assert b not in p.sis.casa_hijos.en_venta()


def test_guardar_y_cargar_y_partidas_de_antes(robot):
    p, a, b = _partida(robot)
    h = _hija(p)
    p.sis.casa_hijos.comprar(h, a)
    d = json.loads(json.dumps(p.j.a_dict()))
    j = Jugador()
    j.de_dict(d)
    assert j.casa_hijos.casas[a.id]["hijo"] == h["id"]
    d.pop("ch_casas")
    j = Jugador()
    j.de_dict(d)
    assert j.casa_hijos.casas == {}
    p.sis.casa_hijos.casas["casa_de_un_mod_quitado"] = {"hijo": h["id"], "nombre": "x"}
    _un_dia(p, 3)                                                 # un lugar que ya no existe no molesta
    assert p.sis.casa_hijos.casa_de(h) is a


def test_sin_hijos_sigue_siendo_suya_y_el_truco_de_las_casas_no_se_la_quita(robot):
    p, a, b = _partida(robot)
    h = _hija(p)
    p.sis.casa_hijos.comprar(h, a)
    trucos._a_todas_las_propiedades(p, None)
    assert a.id not in p.j.propiedades and b.id in p.j.propiedades
    p.cfg["tener_hijos"] = False
    menus_lugar._casa(p, a)
    assert "es de Lucía" in _textos(robot)[0] and not any(t.startswith(("Visitar", "Comprar")) for t in _textos(robot))
