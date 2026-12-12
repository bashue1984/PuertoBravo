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


def test_preferencia_automatica_continua_con_hijo_adulto_mayor_en_el_mismo_mundo(robot):
    p = preparar(robot)
    p.cfg["muerte_permanente"] = True
    p.cfg["muerte_permanente_relevo"] = "heredero"
    hijo(p, "Menor", 12)
    hijo(p, "Adulto joven", 22)
    mayor = hijo(p, "Adulto mayor", 31)
    p.j.dinero = 2345
    antes, mundo = archivos(), p.mundo
    _natural(p)
    assert C.procesar_muerte(p)
    assert robot.p is p and p.mundo is mundo and p.j.nombre == mayor["nombre"]
    assert p.j.herencia_personaje["modo"] == "heredero"
    assert C.cuerpo(p)["id"] == mayor["id"]
    assert p.j.salud == p.j.salud_max and p.j.dinero == 2345
    assert not C.estado(p).get("muerte_pendiente")
    assert archivos() == antes
    assert not H.muerte_natural(p, automatico=True) and p.j.stats["muertes"] == 1


def test_hijo_menor_no_adelanta_su_edad_y_el_jugador_continua_en_hospital(robot):
    p = preparar(robot)
    p.cfg["muerte_permanente"] = True
    p.cfg["muerte_permanente_relevo"] = "heredero"
    p.cfg["velocidad_edad"] = 1
    menor = hijo(p, "Descendiente", 17)
    cuerpo = C.cuerpo(p)["id"]
    minutos = p.dia * 1440 + p.reloj
    _natural(p)
    assert C.procesar_muerte(p)
    robot.saltar_dialogos()
    assert robot.p is p and C.cuerpo(p)["id"] not in (menor["id"], cuerpo)
    assert C.edad(p) == 18 and C.edad(p, menor) == 17
    assert p.dia * 1440 + p.reloj == pytest.approx(minutos + 360)
    assert not menor["cuerpo"]["muerto"]


def test_morir_sin_heredero_conserva_identidad_y_mundo_con_cuerpo_sano_de_dieciocho(robot, monkeypatch):
    p = preparar(robot)
    p.cfg["muerte_permanente"] = True
    p.cfg["muerte_permanente_relevo"] = "heredero"
    p.j.dinero, p.j.banco = 4567, 8901
    p.cfg["estres"], p.cfg["voces_interiores"] = "fuerte", "no"
    p.cfg["permitir_trucos"] = False
    p.mv()["estres"] = 100
    p.mv()["secuelas"].update(insomnio=p.dia + 5, temblor=p.dia + 5, sangre_fria=p.dia + 7)
    p.mv()["habitos"]["musica"] = 4
    p.mv()["crisis_n"] = 3
    p.j.recordado.append("recuerdo-de-la-vida")
    p.completadas.append("historia-conservada")
    p.j.lesion = {"tipo": "fractura"}
    identidad = p.j.nombre, p.j.apellido, p.j.genero, p.j.voz
    cuerpo, mundo, maximo = C.cuerpo(p)["id"], p.mundo, p.j.salud_max
    antes_del_despertar = []
    son = p.son
    def oir(nombre, *args, **kwargs):
        if nombre == "hospital_despertar":
            antes_del_despertar.append(p.mv()["estres"])
        return son(nombre, *args, **kwargs)
    monkeypatch.setattr(p, "son", oir)
    coste = min(p.j.dinero, p.precio("hospital_urgencias", 150))
    p.j.salud = 0
    p.morir()
    robot.saltar_dialogos()
    assert robot.p is p and p.mundo is mundo
    assert (p.j.nombre, p.j.apellido, p.j.genero, p.j.voz) == identidad
    assert C.cuerpo(p)["id"] != cuerpo and C.edad(p) == p.vs_edad() == 18
    assert p.j.salud == p.j.salud_max == maximo
    assert (p.j.dinero, p.j.banco) == (4567 - coste, 8901)
    assert antes_del_despertar == [0.] and not p.j.lesion
    assert 0 < p.mv()["estres"] < 85  # el despertar mantiene su sobresalto nativo, no la crisis anterior
    assert p.mv()["secuelas"] == {"sangre_fria": p.dia + 7}
    assert p.mv()["habitos"]["musica"] == 4 and p.mv()["crisis_n"] == 3
    assert "recuerdo-de-la-vida" in p.j.recordado and "historia-conservada" in p.completadas
    assert p.j.comunidad.alma["vidas"][cuerpo]["cuerpo"]["muerto"]
    assert not p.transicion and not C.estado(p).get("muerte_pendiente")
    assert p.app.pila[-1] is p and p.j.stats["muertes"] == 1
    assert not H.muerte_natural(p, automatico=True)
    nuevo = C.cuerpo(p)["id"]
    robot.frames(40, dt=.05)
    assert p.app.pila[-1] is p and not p.transicion
    assert p.j.salud == maximo and p.j.stats["muertes"] == 1
    assert C.cuerpo(p)["id"] == nuevo and p.mv()["crisis_n"] == 3
    assert (p.j.dinero, p.j.banco) == (4567 - coste, 8901)
    sueno = p.j.sueno
    p.dia_mente()
    assert p.j.sueno == sueno


def test_morir_con_hijo_comunitario_lo_detecta_sin_testamento_nativo(robot):
    p = preparar(robot)
    p.cfg["muerte_permanente"] = True
    p.cfg["muerte_permanente_relevo"] = "heredero"
    f = hijo(p, "Sucesora", 25)
    assert p.vs_relevo_elegido() is None
    p.j.salud = 0
    p.morir()
    assert robot.p is p and C.cuerpo(p)["id"] == f["id"]
    assert p.j.herencia_personaje["modo"] == "heredero"


def test_modo_preguntar_con_heredero_espera_decision_y_escape_no_la_toma(robot):
    p = preparar(robot)
    p.cfg["muerte_permanente"] = True
    p.cfg["muerte_permanente_relevo"] = "preguntar"
    hijo(p, "Sucesora", 25)
    antes, cuerpo, dinero = archivos(), C.cuerpo(p)["id"], p.j.dinero
    p.j.salud = 0
    p.morir()
    menu = p.app.pila[-1]
    assert robot.p is p and not p.j.herencia_personaje and archivos() == antes
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is menu and isinstance(menu, Menu) and not menu.escapable
    assert C.cuerpo(p)["id"] == cuerpo and p.j.dinero == dinero
    assert any(o.texto.startswith("Continuar como Sucesora") for o in menu.opciones)
    assert any(o.texto == "Despertar en el hospital con dieciocho años" for o in menu.opciones)
    assert not any("partida nueva" in o.texto.lower() for o in menu.opciones)


def test_sin_perfil_valido_y_sin_heredero_hospital_no_exige_configuracion(robot):
    p = preparar(robot)
    p.cfg["muerte_permanente"] = True
    p.cfg["muerte_permanente_relevo"] = "heredero"
    p.cfg[H.PREFERENCIAS] = {}
    cuerpo = C.cuerpo(p)["id"]
    p.j.salud = 0
    p.morir()
    robot.saltar_dialogos()
    assert robot.p is p and p.app.pila[-1] is p
    assert C.cuerpo(p)["id"] != cuerpo and C.edad(p) == 18
    assert not p.transicion and p.j.salud == p.j.salud_max


def test_reintento_no_duplica_eleccion_muerte_archivo_ni_partida(robot, monkeypatch):
    p = preparar(robot)
    p.cfg["muerte_permanente_relevo"] = "preguntar"
    f = hijo(p, "Sucesora", 23)
    monkeypatch.setattr(p.app, "empezar_partida", lambda *a, **k: pytest.fail("No se crea otra partida"))
    antes = archivos()
    _natural(p)
    assert C.procesar_muerte(p) and robot.p is p
    menu = p.app.pila[-1]
    assert isinstance(menu, Menu) and archivos() == antes
    assert H.muerte_natural(p, automatico=True) and p.app.pila[-1] is menu
    assert p.j.stats["muertes"] == 1
    elegir(robot, "Continuar como Sucesora")
    robot.saltar_dialogos()
    assert robot.p is p and C.cuerpo(p)["id"] == f["id"]
    assert archivos() == antes and p.j.stats["muertes"] == 1
    assert not H.muerte_natural(p, automatico=True)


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
