"""Regresiones por las rutas nativas de muerte y por el estrés local."""
import copy

import pygame
import pytest

from juego import ciclo_vida as C, herencia_personaje as H
from juego import trucos_supervivencia as TS
from juego.menus import Menu
from juego.config import Config, POR_DEFECTO
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_herencia_personaje import preparar, hijo, archivos, elegir


def test_default_comunitario_automatico_conserva_preguntar_guardado(tmp_path):
    from juego import cifrado
    assert POR_DEFECTO["muerte_permanente_relevo"] == "heredero"
    archivo = tmp_path / "preferencias.json"
    cifrado.escribir_json(str(archivo), {"muerte_permanente_relevo": "preguntar"}, cifrado=True)
    assert Config(str(archivo))["muerte_permanente_relevo"] == "preguntar"


def _natural(p):
    estado = C.estado(p)
    estado["jugador"]["muerto"] = True
    estado["muerte_pendiente"] = True
    p.j.salud = 0
    p.app.pila[:] = [p]


def test_muerte_natural_continua_sin_menu_con_hijo_adulto_mayor(robot):
    p = preparar(robot)
    hijo(p, "Menor", 12)
    hijo(p, "Adulto joven", 22)
    mayor = hijo(p, "Adulto mayor", 31)
    p.j.dinero = 2345
    antes = archivos()
    _natural(p)
    assert C.procesar_muerte(p)
    nuevo = robot.p
    assert nuevo is not p and nuevo.j.nombre == mayor["nombre"]
    assert nuevo.j.herencia_personaje["modo"] == "heredero"
    assert nuevo.j.ciclo_vida["jugador"]["id"] == mayor["id"]
    assert nuevo.j.salud == nuevo.j.salud_max and nuevo.j.dinero == 2345
    assert not nuevo.j.ciclo_vida.get("muerte_pendiente")
    assert len(archivos() - antes) == 1
    assert not H.muerte_natural(p, automatico=True) and robot.p is nuevo


def test_muerte_natural_solo_hijo_menor_conserva_tutela_automatica(robot):
    p = preparar(robot)
    p.cfg["velocidad_edad"] = 1
    menor = hijo(p, "Descendiente", 17)
    dia = p.dia
    _natural(p)
    assert C.procesar_muerte(p)
    nuevo = robot.p
    assert nuevo is not p and nuevo.j.ciclo_vida["jugador"]["id"] == menor["id"]
    assert C.edad(nuevo) == 18 and nuevo.dia == dia + int(C.ANIO)


def test_morir_sin_heredero_usa_perfil_ngplus_y_vida_sana(robot):
    p = preparar(robot)
    p.cfg["muerte_permanente"] = True
    p.cfg["muerte_permanente_relevo"] = "heredero"
    p.j.dinero, p.j.banco = 4567, 8901
    p.mv()["estres"] = 100
    p.mv()["secuelas"]["insomnio"] = p.dia + 5
    p.j.lesion = {"tipo": "fractura"}
    p.j.salud = 0
    p.morir()
    nuevo = robot.p
    assert nuevo is not p and nuevo.j.herencia_personaje["modo"] == "ngplus"
    assert (nuevo.j.nombre, nuevo.j.apellido, nuevo.j.genero, nuevo.j.voz) == ("Lucía", "Nueva", "m", "sam")
    assert nuevo.j.salud == nuevo.j.salud_max == 120
    assert (nuevo.j.dinero, nuevo.j.banco) == (4567, 8901)
    assert nuevo.mv()["estres"] == 0 and not nuevo.mv()["secuelas"] and not nuevo.j.lesion
    assert not nuevo.transicion and not nuevo.j.ciclo_vida.get("muerte_pendiente")
    assert all(pantalla is not p for pantalla in nuevo.app.pila)
    assert not H.muerte_natural(p, automatico=True) and robot.p is nuevo


def test_morir_con_hijo_comunitario_lo_detecta_sin_testamento_nativo(robot):
    p = preparar(robot)
    p.cfg["muerte_permanente"] = True
    p.cfg["muerte_permanente_relevo"] = "heredero"
    f = hijo(p, "Sucesora", 25)
    assert p.vs_relevo_elegido() is None
    p.j.salud = 0
    p.morir()
    assert robot.p is not p and robot.p.j.ciclo_vida["jugador"]["id"] == f["id"]
    assert robot.p.j.herencia_personaje["modo"] == "heredero"


def test_modo_preguntar_no_inicia_ngplus_sin_decision(robot):
    p = preparar(robot)
    p.cfg["muerte_permanente"] = True
    p.cfg["muerte_permanente_relevo"] = "preguntar"
    antes = archivos()
    p.j.salud = 0
    p.morir()
    assert robot.p is p and not p.j.herencia_personaje and archivos() == antes
    robot.tecla(pygame.K_ESCAPE)
    assert robot.p is p and isinstance(p.app.pila[-1], Menu)
    assert any(o.texto == "Empezar una partida nueva" for o in p.app.pila[-1].opciones)


def test_sin_perfil_valido_ofrece_configurar_en_lugar_de_terminar(robot):
    p = preparar(robot)
    p.cfg["muerte_permanente"] = True
    p.cfg["muerte_permanente_relevo"] = "heredero"
    p.cfg[H.PREFERENCIAS] = {}
    p.j.salud = 0
    p.morir()
    assert robot.p is p and isinstance(p.app.pila[-1], Menu)
    assert not p.app.pila[-1].escapable
    assert any(o.texto == "Configurar el perfil y continuar" for o in p.app.pila[-1].opciones)


def test_reintento_conserva_sucesion_automatica_y_no_duplica_archivo(robot, monkeypatch):
    p = preparar(robot)
    f = hijo(p, "Sucesora", 23)
    original = p.app.empezar_partida
    def fallo(*args, **kwargs):
        raise RuntimeError("fallo controlado de nueva vida")
    monkeypatch.setattr(p.app, "empezar_partida", fallo)
    antes = archivos()
    _natural(p)
    assert C.procesar_muerte(p) and robot.p is p
    assert len(archivos() - antes) == 1 and isinstance(p.app.pila[-1], Menu)
    monkeypatch.setattr(p.app, "empezar_partida", original)
    elegir(robot, "Reintentar")
    assert robot.p is not p and robot.p.j.ciclo_vida["jugador"]["id"] == f["id"]
    assert len(archivos() - antes) == 1


def test_proteccion_conserva_medida_y_quita_solo_secuelas_del_estres(robot):
    p = _partida(robot, estres="fuerte")
    p.mv()["estres"] = 97
    p.mv()["secuelas"] = {"temblor": p.dia + 3, "insomnio": p.dia + 4, "sangre_fria": p.dia + 2}
    p.j.lesion = {"tipo": "fractura"}
    p.j.efectos = [{"id": "efecto_ajeno", "t": 120}]
    ajeno = copy.deepcopy((p.j.lesion, p.j.efectos, p.j.salud))
    _poner(p, "estres_seguro")
    assert p.mv()["estres"] == 97
    assert p.mv()["secuelas"] == {"sangre_fria": p.dia + 2}
    assert (p.j.lesion, p.j.efectos, p.j.salud) == ajeno
    p.mv_estres(10, callar=True)
    assert p.mv()["estres"] > 97
    p.app.pila[:] = [p]
    p.actualizar_mente(.1)
    p.mv_crisis()
    assert p.app.pila[-1] is p and p.mv()["crisis_n"] == 0


def test_estres_seguro_evitar_penalizaciones_no_bloquea_dano_ajeno(robot):
    p = _partida(robot, estres="fuerte", vida_realista=True, voces_interiores="no")
    p.mv()["estres"] = 100
    p.mv()["secuelas"]["insomnio"] = p.dia + 3
    p.j.animo, p.j.sueno, p.j.salud = 60, 25, 70
    _poner(p, "estres_seguro")
    p.dia_mente()
    assert p.j.animo == 60 and p.j.sueno == 25 and p.j.salud == 70
    p.danar_jugador(5, p.pos())
    assert p.j.salud < 70 and not p.truco("invencible") and not p.truco("inmortal")
    p.truco_alternar("estres_seguro")
    p.mv()["secuelas"]["insomnio"] = p.dia + 3
    p.dia_mente()
    assert p.j.animo < 60 and p.j.sueno > 25


def test_quitar_proteccion_reanuda_crisis_normal(robot):
    p = _partida(robot, estres="fuerte")
    _poner(p, "estres_seguro")
    p.mv()["estres"] = 100
    p.app.pila[:] = [p]
    p.actualizar_mente(.1)
    assert p.app.pila[-1] is p
    p.truco_alternar("estres_seguro")
    p.actualizar_mente(.1)
    assert isinstance(p.app.pila[-1], Menu)
    assert p.app.pila[-1].titulo == "Una crisis de estrés"


@pytest.mark.parametrize("modo", ["servidor", "pendiente", "amigos"])
def test_estres_seguro_no_actua_en_red(robot, monkeypatch, modo):
    p = _partida(robot)
    _poner(p, "estres_seguro")
    p.mv()["secuelas"] = {"temblor": p.dia + 3, "insomnio": p.dia + 4}
    antes = copy.deepcopy(p.mv()["secuelas"])
    if modo == "servidor":
        p.en_servidor = True
    elif modo == "pendiente":
        p.app.enlace = object()
    else:
        monkeypatch.setattr(p, "online_activo", lambda: True)
    assert not TS.estres(p) and p.mv()["secuelas"] == antes
