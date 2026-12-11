"""Puños y pies siguen la selección, la cadencia y el daño del combate nativo."""
import copy
import json
import math
from pathlib import Path
from types import SimpleNamespace

import pygame
import pytest

from editor import modelo
from editor.esquema_combate_sin_armas import aplicar
from juego import combate_sin_armas as S, i18n, trucos_armas, trucos_robo
from juego.entidades import Jugador
from pruebas.test_182_trucos import _partida, _poner, _enemigo
from pruebas.test_cheats import _calle_despejada


@pytest.fixture
def datos():
    raiz = Path(__file__).resolve().parents[1] / "data" / "datos"
    armas = json.loads((raiz / "armas.json").read_text(encoding="utf-8"))["armas"]
    estilos = json.loads((raiz / "combate_sin_armas.json").read_text(encoding="utf-8"))
    return {"armas": armas, **estilos}


@pytest.fixture
def partida(datos):
    p = SimpleNamespace(j=Jugador(), datos=datos, mision=None, en_servidor=False,
                        online_activo=lambda: False, es_anfitrion=lambda: False,
                        truco_gimnasio=lambda: False, truco=lambda ident: ident == "armas_arrojadizas")
    p.app = SimpleNamespace(enlace=None, son=lambda *a, **kw: None)
    p.decir = lambda *a, **kw: None
    p.elegidos = []
    def elegir(ident):
        p.elegidos.append(ident)
        p.j.arma = ident
    p.elegir_arma = elegir
    p.base = next(a for a in datos["armas"] if a["id"] == "punos")
    return p


def test_consultar_punos_no_anade_campos_a_partidas_antiguas(partida):
    p = partida
    antes = copy.deepcopy(p.j.armas)
    assert S.arma(p, p.base) is p.base
    assert p.j.armas == antes


def test_ambos_estilos_estan_disponibles_sin_comprar_un_arma(partida):
    p = partida
    p.j.armas = {}
    dinero = p.j.dinero
    assert S.seleccionar(p, "patadas")
    assert p.j.arma == "punos" and set(p.j.armas) == {"punos"}
    assert p.j.armas["punos"]["cargador"] == p.j.armas["punos"]["reserva"] == 0
    assert S.estilo(p.j) == "patadas" and p.j.dinero == dinero
    assert S.seleccionar(p, "punos")
    assert S.estilo(p.j) == "punos" and p.elegidos == ["punos", "punos"]


def test_patadas_heredan_la_fisica_de_los_punos_sin_modificarla(partida):
    p = partida
    S.seleccionar(p, "patadas")
    base = dict(p.base, dano=20, alcance=3, cadencia=.5, precision=.8)
    antes = copy.deepcopy(base)
    patada = S.arma(p, base)
    assert patada["id"] == "punos" and patada["tipo"] == "cuerpo"
    assert patada["dano"] == pytest.approx(30)
    assert patada["alcance"] == pytest.approx(3.3)
    assert patada["cadencia"] == pytest.approx(.7)
    assert patada["precision"] == pytest.approx(.8)
    assert patada["sonido"] == "golpe"
    assert base == antes


def test_el_estilo_no_modifica_otras_armas(partida):
    p = partida
    S.seleccionar(p, "patadas")
    pistola = next(a for a in p.datos["armas"] if a["id"] == "pistola")
    assert S.arma(p, pistola) is pistola


def test_los_pies_no_se_pueden_arrojar_como_un_arma(partida):
    p = partida
    S.seleccionar(p, "patadas")
    antes = copy.deepcopy(p.j.armas)
    assert not trucos_armas.lanzar(p, S.arma(p, p.base))
    assert p.j.armas == antes


def test_el_estilo_se_guarda_y_pertenece_a_cada_protagonista(partida):
    p = partida
    S.seleccionar(p, "patadas")
    copia = Jugador()
    copia.de_dict(json.loads(json.dumps(p.j.a_dict())))
    assert S.estilo(copia) == "patadas"
    otro = Jugador()
    assert S.estilo(otro) == "punos"
    S.garantizar(otro)["estilo_sin_arma"] = "patadas"
    S.garantizar(copia)["estilo_sin_arma"] = "punos"
    assert S.estilo(p.j) == S.estilo(otro) == "patadas"


def test_punos_obligatorios_no_admiten_patadas_sin_el_truco_del_gimnasio(partida):
    p = partida
    S.seleccionar(p, "patadas")
    p.mision = {"def": {"solo_punos": True}}
    assert S.arma(p, p.base) is p.base
    assert not S.seleccionar(p, "patadas")
    assert S.estilo(p.j) == "patadas"  # al salir del combate vuelve la preferencia
    p.truco_gimnasio = lambda: True
    assert S.seleccionar(p, "patadas")
    assert S.arma(p, p.base)["dano"] > p.base["dano"]


@pytest.mark.parametrize("conexion", ["servidor", "amigos", "anfitrion", "enlace"])
def test_la_red_mantiene_el_combate_nativo_sin_borrar_la_preferencia(partida, conexion):
    p = partida
    S.seleccionar(p, "patadas")
    if conexion == "servidor":
        p.en_servidor = True
    elif conexion == "amigos":
        p.online_activo = lambda: True
    elif conexion == "anfitrion":
        p.es_anfitrion = lambda: True
    else:
        p.app.enlace = object()
    assert S.arma(p, p.base) is p.base
    assert not S.seleccionar(p, "patadas")
    assert S.estilo(p.j) == "patadas"
    assert S.seleccionar(p, "punos")


@pytest.mark.parametrize("valor", [None, "mal", True, 0, -1, 11, float("nan"), float("inf")])
def test_un_multiplicador_invalido_no_produce_dano_invalido(partida, valor):
    p = partida
    p.datos["combate_sin_armas"][0]["dano_factor"] = valor
    S.seleccionar(p, "patadas")
    assert S.arma(p, p.base)["dano"] == p.base["dano"]


def test_un_estilo_desconocido_no_selecciona_ni_ataca(partida):
    p = partida
    antes = copy.deepcopy(p.j.a_dict())
    assert not S.seleccionar(p, "espada")
    assert p.j.a_dict() == antes and p.elegidos == []


def test_el_editor_conoce_y_comprueba_el_perfil(monkeypatch, datos):
    esquemas, secciones = dict(modelo.ESQUEMAS), list(modelo.SECCIONES)
    aplicar(esquemas, secciones)
    aplicar(esquemas, secciones)
    monkeypatch.setattr(modelo, "ESQUEMAS", esquemas)
    monkeypatch.setattr(modelo, "SECCIONES", secciones)
    assert sum(k == "combate_sin_armas" for k, _, _ in secciones) == 1
    perfiles = datos["combate_sin_armas"]
    mod = modelo.Mod.desde_crudo({"combate_sin_armas": perfiles})
    errores, _ = modelo.comprobar(mod, modelo.Catalogo())
    assert errores == []
    assert not mod.extra
    assert all("_extra" not in perfil for perfil in mod.secciones["combate_sin_armas"])
    assert mod.crudo()["combate_sin_armas"] == perfiles


def test_el_fragmento_ingles_se_carga_por_el_mecanismo_nativo(monkeypatch, datos):
    raiz = Path(__file__).resolve().parents[1] / "data" / "idiomas"
    monkeypatch.setattr(i18n, "carpeta", lambda cod: str(raiz / cod))
    textos = i18n._textos_de_mods("en", {})
    assert textos["Patadas"] == "Kicks"
    assert textos["Combate sin armas"] == "Unarmed combat"
    assert textos[datos["combate_sin_armas"][0]["desc"]].startswith("Strike with your feet.")


def test_menu_teclado_elige_patadas_sin_dar_un_arma(robot):
    p = _partida(robot, trucos=False)
    dinero, armas = p.j.dinero, set(p.j.armas)
    menu = S.menu(p)
    assert menu.i == 0 and len(menu.opciones) == 3
    robot.tecla(pygame.K_DOWN)
    robot.tecla(pygame.K_RETURN)
    assert p.j.arma == "punos" and S.estilo(p.j) == "patadas"
    assert p.arma()["dano"] > p.armas_d["punos"]["dano"]
    assert set(p.j.armas) == armas and p.j.dinero == dinero
    assert menu not in p.app.pila


def test_patada_usa_daño_real_y_no_arroja_los_pies(robot, monkeypatch):
    p = _partida(robot)
    _poner(p, "armas_arrojadizas")
    x, y = _calle_despejada(p)
    q = _enemigo(p, x + 1, y, salud=1000)
    p.objetivo = q
    S.seleccionar(p, "patadas")
    monkeypatch.setattr("juego.combate.random.random", lambda: 0.0)
    antes = q.salud
    p.j.t_ataque = 0
    p.atacar()
    assert q.salud < antes and not q.muerto
    assert "punos" in p.j.armas and not p.tru().get("arrojadas")
    assert p.objetivo is q


def test_patada_con_espiritu_roba_antes_de_matar_y_conserva_defensa(robot, monkeypatch):
    p = _partida(robot, defensa_propia=True)
    _poner(p, "robar_agresores", "espiritu_letal")
    p.tru()["espiritu"] = 100
    x, y = _calle_despejada(p)
    q = _enemigo(p, x + 1, y, salud=10000)
    q.tr_bolsillo = {"dinero": 37, "objetos": [], "municion": 3}
    q.dinero = 37
    p.objetivo = q
    dinero, busqueda = p.j.dinero, p.j.puntos_busqueda
    antes_de_robar = []
    original = trucos_robo._tomar
    def tomar(partida_actual, persona, manual=False):
        if persona is q and not trucos_robo.tomado(persona):
            antes_de_robar.append((persona.muerto, persona.salud))
        return original(partida_actual, persona, manual=manual)
    monkeypatch.setattr(trucos_robo, "_tomar", tomar)
    monkeypatch.setattr("juego.combate.random.random", lambda: 0.0)
    S.seleccionar(p, "patadas")
    p.j.t_ataque = 0
    p.atacar()
    assert antes_de_robar and antes_de_robar[0] == (False, 10000)
    assert q.muerto and trucos_robo.tomado(q)
    assert p.j.dinero == dinero + 37 and p.j.puntos_busqueda == busqueda


def test_patada_se_oye_y_recupera_cadencia_con_el_mundo_parado(robot, monkeypatch):
    p = _partida(robot, invulnerable=True)
    _calle_despejada(p)
    _poner(p, "velocidad_mundo")
    p.tru()["velocidad"] = 0
    S.seleccionar(p, "patadas")
    sonidos = []
    original = p.son
    def sonar(nombre, *args, **kwargs):
        canal = original(nombre, *args, **kwargs)
        sonidos.append((nombre, canal))
        return canal
    monkeypatch.setattr(p, "son", sonar)
    reloj = p.reloj
    robot.tecla(pygame.K_SPACE)
    golpes = [canal for nombre, canal in sonidos if nombre == "golpe_aire"]
    assert len(golpes) == 1 and golpes[0] is not None and golpes[0].vol > 0
    robot.frames(math.ceil(p.arma()["cadencia"] / .05) + 1, dt=.05)
    assert p.reloj == reloj and p.j.t_ataque <= 0
    robot.tecla(pygame.K_SPACE)
    assert sum(nombre == "golpe_aire" for nombre, _ in sonidos) == 2
