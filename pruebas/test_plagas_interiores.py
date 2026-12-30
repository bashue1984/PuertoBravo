"""Fauna de los edificios y plagas de la parcela, con los menús del juego local."""
import json
from zlib import crc32

import pygame

from juego import cuaderno_campo, fauna_viva, plagas_interiores as PI
from juego.menus import Menu
from pruebas.test_comunidades import entrar, elegir, fila
from pruebas.test_cocina_pasos_y_casa import _mia
from pruebas.test_187_negocios_vivos import _negocio
from pruebas.test_campo_cultivos import _campo, _cultivo, _partida
from pruebas.test_historica import partida


def _sucia(p):
    casa = _mia(p)
    p.j.tiendas_casa.casas[casa.id] = {t["id"]: 95 for t in p.sis.casa_limpia.tareas()}
    return casa


def test_chinches_persisten_y_limpieza_respeta_cada_edificio(robot):
    p = partida(robot, limpiar_casa="realista", horarios="nada")
    casa = _sucia(p)
    tienda = _negocio(p)
    p.j.negocios_vivos.limpieza[tienda.id] = 15
    entrar(p, casa.id)
    elegir(robot, "Fauna del edificio")
    assert fila(p, "Chinche").ayuda
    assert PI.registro(p, tienda)["animales"]["cucaracha"] > 0
    robot.tecla(pygame.K_ESCAPE)
    robot.tecla(pygame.K_ESCAPE)
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = robot.p
    casa, tienda = p.lugares[casa.id], p.lugares[tienda.id]
    assert PI.registro(p, casa)["animales"]["chinche"] > 0
    p.sis.casa_limpia.servicio(casa)
    assert "chinche" not in PI.registro(p, casa)["animales"]
    assert PI.registro(p, tienda)["animales"]["cucaracha"] > 0
    p.sis.negocios_vivos.limpiar(tienda, a_distancia=True)
    assert "cucaracha" not in PI.registro(p, tienda)["animales"]


def test_plaga_real_en_el_cultivo_y_sin_duplicar_al_reabrir(robot):
    p = _partida(robot, sanidad_cultivos="normal")
    assert p.parcela_alquilar(_campo())
    p.parcela_sembrar(_cultivo("tomate"))
    s = p.sis.sanidad_cultivos
    s.st.plaga, s.st.plaga_vista = 20., False
    assert not PI.parcela(s)
    s.st.plaga_vista = True
    assert PI.parcela(s)
    p.app.abrir(Menu(p.app, "Parcela", lambda: s.opciones_parcela(lambda: None)))
    elegir(robot, "Langosta de campo")
    vieja = fila(p, "Capturar con vida").accion
    elegir(robot, "Capturar con vida")
    vieja()
    assert s.plaga() == 10 and fauna_viva.cantidad(p, "langosta_campo", "vivo") == 1
    elegir(robot, "Cazar para consumo")
    assert s.plaga() == 0 and not s.st.plaga_vista and fauna_viva.cantidad(p, "langosta_campo", "pieza") == 1
    assert fila(p, "No quedan ejemplares")
    s.st.plaga, s.st.plaga_vista = 50., True
    p.cfg["sanidad_cultivos"] = "no"
    assert not PI.parcela(s)


def test_otro_edificio_se_ensucia_se_limpia_y_no_regenera_el_mismo_dia(robot):
    p = partida(robot, horarios="nada")
    l = entrar(p, "bar_gaviota")
    d = PI.registro(p, l)
    p.dia += 5
    PI.dia(p)
    assert d["animales"].get("cucaracha")
    p.app.pila[-1].refrescar(False)
    elegir(robot, "Fauna del edificio")
    elegir(robot, "Limpiar el edificio")
    assert not d["animales"].get("cucaracha")
    PI.dia(p)
    assert "cucaracha" not in d["animales"]


def test_turno_de_limpieza_y_truco_de_casas_no_limpia_otros_edificios(robot):
    p = partida(robot, limpiar_casa="realista", horarios="nada")
    casa = _sucia(p)
    local = p.lugares["bar_gaviota"]
    d = PI.registro(p, local)
    assert PI.registro(p, casa)["animales"].get("chinche")
    p.truco_alternar("casas_limpias")
    assert not PI.registro(p, casa)["animales"]
    p.dia += 5
    PI.dia(p)
    assert d["animales"].get("cucaracha")
    p.dia += 4
    PI.dia(p)
    assert not d["animales"] and d["limpieza"] == p.dia
    p.truco_alternar("casas_limpias")
    assert PI.registro(p, casa)["animales"].get("chinche")


def test_no_hay_plagas_sin_opcion_ni_en_servidor(robot):
    p = partida(robot, limpiar_casa="realista", horarios="nada", plagas_interiores=False)
    casa = _sucia(p)
    entrar(p, casa.id)
    assert not PI.opciones(p) and all("Fauna del edificio" not in o.texto for o in p.app.pila[-1].opciones)
    p.cfg["plagas_interiores"] = True
    p.en_servidor = True
    assert not PI.opciones(p) and not PI.opciones_lugar(p, casa, p.app.pila[-1])


def test_visita_en_lugar_limpio_y_decision_del_personal(robot):
    p = partida(robot, horarios="nada")
    l = p.lugares["bar_gaviota"]
    p.dia += -(p.dia + crc32(l.id.encode())) % 12
    d = PI.registro(p, l)
    assert d["visita"]["id"] in ("lagartija", "serpiente") and not d["animales"]
    p.dia += 2
    PI.dia(p)
    assert "visita" not in d and d["ultimo"]["quien"]
    decisiones = set()
    for _ in range(60):
        p.dia += 10
        PI.dia(p)
        p.dia += 2
        PI.dia(p)
        decisiones.add(d["ultimo"]["accion"])
        assert PI._informe(p, d)
        copia = json.dumps(d)
        PI.dia(p)
        assert json.dumps(d) == copia
    assert decisiones == {"adopta", "estudia", "suelta", "caza", "come"}
    assert set(d["adopta"]) == {"lagartija", "serpiente"}
    assert set(d["estudia"]) == {"lagartija", "serpiente"}


def test_informe_en_el_movil_marca_una_direccion_real(robot):
    p = partida(robot, limpiar_casa="realista", horarios="nada")
    casa = _sucia(p)
    PI.registro(p, casa)
    p.app.abrir(Menu(p.app, "Campo", lambda: PI.opciones(p)))
    elegir(robot, "Plagas y reptiles")
    elegir(robot, casa.nombre)
    assert p.gps["dest"] == (casa.x, casa.y)


def test_estudiar_y_adoptar_reptil_y_capturar_chinche_del_mismo_hogar(robot):
    p = partida(robot, limpiar_casa="realista", horarios="nada")
    casa = _sucia(p)
    p.dia += -(p.dia + crc32(casa.id.encode())) % 12
    entrar(p, casa.id)
    d = PI.registro(p, casa)
    clave = d["visita"]["id"]
    elegir(robot, "Fauna del edificio")
    elegir(robot, "Lagartija" if clave == "lagartija" else "Serpiente")
    elegir(robot, "Estudiar sin capturar")
    assert "visita" in d and len(cuaderno_campo.registros(p)) == 1
    elegir(robot, "Adoptar como mascota")
    assert fauna_viva.cantidad(p, clave, "mascota") == 1 and "visita" not in d
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Chinche de cama")
    elegir(robot, "Capturar con vida")
    assert fauna_viva.cantidad(p, "chinche", "vivo") == 1 and "chinche" not in d["animales"]
    PI.dia(p)
    assert "visita" not in d and "chinche" not in d["animales"]
