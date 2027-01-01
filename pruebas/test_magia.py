"""Las fórmulas pertenecen a quien las estudia, incluso al guardar con una preparada."""
import json

import pygame
import pytest

from juego import cabildos, ciclo_vida as C, i18n, magia, reaccion_magia
from pruebas.test_182_trucos import _enemigo, _poner
from pruebas.test_cabildos import hacer
from pruebas.test_comunidades import elegir, fila
from pruebas.test_cronicas_mundo import completar, tomo
from pruebas.test_diario_guerra import diario
from pruebas.test_historica import ir, partida, pasado
from pruebas.test_idiomas_familia_diario import _fragmento, _huecos


def escuela(robot):
    p = partida(robot)
    pasado(p)
    robot.tecla(pygame.K_m)
    elegir(robot, "Vida de otras épocas")
    elegir(robot, "Grimorio")
    return p


def test_practica_y_leccion_son_distintas_y_no_son_mercancia(robot):
    p = escuela(robot)
    assert not any(o.texto.startswith("Aprender") for o in p.app.pila[-1].opciones)
    iniciar = fila(p, "Practicar como bruja").accion
    elegir(robot, "Practicar como mago")
    iniciar()
    assert p.app.pila[-1].titulo == "Grimorio de mago"
    d = C.cuerpo(p)["magia"]
    assert d["oficio"] == "mago" and d["hechizos"] == []
    vieja = fila(p, "Aprender").accion
    p.cfg["epoca_magia"] = False
    vieja()
    assert d["hechizos"] == []
    p.cfg["epoca_magia"] = True
    elegir(robot, "Aprender")
    vieja()
    assert d["hechizos"] == ["magia_sutura"]
    p.app.pila[:] = [p]
    p.cfg["permitir_trucos"] = True
    p.truco_hacer("todas_las_armas")
    p.dar_arma("magia_rayo")
    assert not any(k.startswith("magia_") for k in p.j.armas)
    assert not any(k.startswith("magia_") for k in p.armas_d)
    p.elegir_arma("magia_rayo")
    assert p.j.arma == "magia_rayo" and magia.dominio(p, magia.RAYO) == 0
    assert d["hechizos"] == ["magia_sutura"]


def test_teclas_curacion_espera_guardado_y_pacifismo(robot, monkeypatch):
    p = escuela(robot)
    elegir(robot, "Practicar como bruja")
    elegir(robot, "Aprender")
    p.app.pila[:] = [p]
    p.cfg["pacifismo"] = True
    robot.tecla(pygame.K_i)
    elegir(robot, "Armas")
    elegir(robot, "Hechizos")
    elegir(robot, "Sutura de luz")
    assert p.j.arma == "magia_sutura"
    robot.tecla(pygame.K_0)
    assert p.j.arma == "punos"
    robot.tecla(pygame.K_0)
    assert p.arma()["id"] == "magia_sutura"
    p.j.salud = 61
    robot.tecla(pygame.K_SPACE)
    assert p.j.salud == 62 and p.j.t_ataque > 0 and magia.dominio(p, magia.SUTURA) == 5
    robot.tecla(pygame.K_SPACE)
    assert p.j.salud == 62 and magia.dominio(p, magia.SUTURA) == 5
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict(), allow_nan=False)))
    q = robot.p
    q.app.pila[:] = [q]
    assert q.arma()["id"] == "magia_sutura"
    robot.tecla(pygame.K_COMMA)
    assert q.j.arma == magia.PASO and magia.PASO not in magia.aprendidos(q)
    q.elegir_arma(None, -1)
    assert q.j.arma == "magia_sutura"
    q.j.t_ataque = 0
    monkeypatch.setattr(magia._AZAR, "random", lambda: .99)
    robot.tecla(pygame.K_SPACE)
    assert q.j.salud == 64 and magia.dominio(q, magia.SUTURA) == 10


def test_hallazgo_depende_del_recorrido_y_solo_mueve_el_cursor(robot):
    p = tomo(robot)
    elegir(robot, "Edad de Piedra")
    elegir(robot, "Grimorio")
    elegir(robot, "Practicar como bruja")
    assert not any(o.texto.startswith("Descifrar") for o in p.app.pila[-1].opciones)
    robot.tecla(pygame.K_ESCAPE)
    completar(robot)
    elegir(robot, "Grimorio")
    elegir(robot, "Descifrar")
    assert C.cuerpo(p)["magia"]["hechizos"] == ["magia_paso"]
    robot.tecla(pygame.K_ESCAPE)
    antes = p.pos()
    elegir(robot, "Explorar el mapa")
    recorrido = p.app.pila[-1]
    robot.tecla(pygame.K_COMMA)
    robot.tecla(pygame.K_SPACE)
    assert magia.dominio(p, magia.PASO) == 5 and p.pos() == antes
    for _ in range(len(recorrido.camino(1))):
        robot.tecla(pygame.K_SPACE)
    assert recorrido.pos == recorrido.puntos[1] and p.pos() == antes
    progreso = magia.dominio(p, magia.PASO)
    p.app.pila[:] = [p]
    p.elegir_arma("magia_paso")
    assert p.j.arma == "magia_paso" and magia.dominio(p, magia.PASO) == progreso


def test_paso_sin_inscripcion_solo_desplaza_el_cursor_si_se_prepara(robot):
    p = tomo(robot)
    elegir(robot, "Edad de Piedra")
    elegir(robot, "Explorar el mapa")
    recorrido = p.app.pila[-1]
    origen, ficha = recorrido.pos, recorrido.pagina.d
    assert ficha["paso"] == 0 and "magia" not in C.cuerpo(p)
    robot.tecla(pygame.K_SPACE)
    assert recorrido.pos == origen and "magia" not in C.cuerpo(p)
    robot.tecla(pygame.K_COMMA)
    assert recorrido.niebla and recorrido.pos == origen
    robot.tecla(pygame.K_SPACE)
    assert recorrido.pos != origen and magia.dominio(p, magia.PASO) == 5
    assert ficha["paso"] == 0 and C.cuerpo(p)["magia"]["hechizos"] == [magia.PASO]
    robot.tecla(pygame.K_COMMA)
    assert not recorrido.niebla and ficha["paso"] == 0


def test_inscripcion_de_paso_a_distancia_y_terreno_libre(robot, monkeypatch):
    p = escuela(robot)
    elegir(robot, "Practicar como mago")
    antigua = fila(p, "Descifrar la inscripción de Paso").accion
    antes = p.pos()
    p.j.x += 60
    antigua()
    assert not magia.aprendidos(p)
    p.j.x, p.j.y = antes
    elegir(robot, "Descifrar la inscripción de Paso")
    p.app.pila[:] = [p]
    p.elegir_arma("magia_paso")
    p.j.rumbo = 90
    p.j.x, p.j.y = 15., 0.
    avisos = []
    monkeypatch.setattr(reaccion_magia, "avisar", lambda p: avisos.append(p.pos()))
    p.j.foco = 10
    robot.tecla(pygame.K_SPACE)
    assert not avisos and p.j.x == 15.
    p.j.foco = 100
    robot.tecla(pygame.K_SPACE)
    assert p.j.x == 16 and p.j.foco == 85 and avisos == [(15., 0.)]
    p.j.t_ataque = 0
    monkeypatch.setattr(p.mundo, "transitable", lambda x, y: False)
    robot.tecla(pygame.K_SPACE)
    assert p.j.x == 16 and p.j.foco == 85 and avisos == [(15., 0.)]


def test_rayo_solo_con_una_q_vigente_y_sin_pacifismo(robot, monkeypatch):
    p = escuela(robot)
    elegir(robot, "Practicar como bruja")
    p.app.pila[:] = [p]
    l = p.lugares["pb1929_hospital"]
    p.j.x, p.j.y = l.x, l.y
    robot.tecla(pygame.K_m)
    elegir(robot, "Vida de otras épocas")
    elegir(robot, "Grimorio")
    elegir(robot, "Descifrar la inscripción de Rayo")
    p.app.pila[:] = [p]
    p.elegir_arma("magia_rayo")
    assert p.j.arma == "magia_rayo"
    avisos = []
    monkeypatch.setattr(reaccion_magia, "avisar", lambda p: avisos.append(p.j.foco))
    p.personas.clear()
    q = _enemigo(p, l.x + 2, l.y, 100)
    robot.tecla(pygame.K_q)
    assert p.objetivo is q
    p.personas.remove(q)
    robot.tecla(pygame.K_SPACE)
    p.personas.append(q)
    p.cfg["pacifismo"] = True
    robot.tecla(pygame.K_SPACE)
    p.cfg["pacifismo"] = False
    q.x += 70
    robot.tecla(pygame.K_SPACE)
    assert not avisos and q.salud == 100 and p.j.foco == 100
    q.x -= 70
    robot.tecla(pygame.K_SPACE)
    assert avisos == [70] and q.salud < 100
    p.j.t_ataque = 0
    p.cfg["permitir_trucos"] = True
    _poner(p, "alcance_mapa")
    q.x += 70
    salud = q.salud
    robot.tecla(pygame.K_SPACE)
    assert q.salud < salud and avisos == [70, 40]


def test_la_leccion_del_diario_no_completa_un_servicio(robot):
    p = diario(robot)
    elegir(robot, "Primera")
    elegir(robot, "1914")
    elegir(robot, "Grimorio")
    elegir(robot, "Practicar como mago")
    elegir(robot, "Aprender")
    assert fila(p, "Completa el recorrido")
    assert not any(o.texto.startswith("Descifrar") for o in p.app.pila[-1].opciones)
    robot.tecla(pygame.K_ESCAPE)
    assert fila(p, "Vida civil")


def test_el_legado_reconoce_la_leccion_en_el_presente_y_no_actua_en_red(robot):
    p = tomo(robot)
    elegir(robot, "Roma, año")
    elegir(robot, "Grimorio")
    elegir(robot, "Practicar como mago")
    elegir(robot, "Aprender")
    p.app.pila[:] = [p]
    assert not magia.aprendidos(p)
    p.cfg["permitir_trucos"] = True
    _poner(p, "legado_epocas")
    p.elegir_arma("magia_sutura")
    p.j.salud = 50
    robot.tecla(pygame.K_SPACE)
    assert p.j.salud == 51 and magia.dominio(p, magia.SUTURA) == 5
    p.j.t_ataque = 0
    p.en_servidor = True
    try:
        p.atacar()
        assert p.j.salud == 51 and magia.dominio(p, magia.SUTURA) == 5
    finally:
        p.en_servidor = False


def test_el_legado_transmite_el_aprendizaje_a_otra_epoca_y_otro_protagonista(robot):
    p = escuela(robot)
    elegir(robot, "Practicar como bruja")
    elegir(robot, "Aprender")
    p.app.pila[:] = [p]
    primero = C.cuerpo(p)["id"]
    _poner(p, "legado_epocas")
    ir(p, "casa_abuela")
    segundo = C.cuerpo(p)["id"]
    assert segundo != primero and magia.aprendidos(p) == ["magia_sutura"]
    otro, aviso = p.vp_crear("alex", "m")
    assert otro, aviso
    assert p.vp_cambiar_a(otro)[0]
    q = robot.p
    assert C.cuerpo(q)["id"] not in (primero, segundo)
    assert magia.aprendidos(q) == ["magia_sutura"]
    assert "magia_sutura" not in q.j.armas


def test_ambas_patrullas_reaccionan_a_una_curacion_real_en_1929(robot):
    p = escuela(robot)
    elegir(robot, "Practicar como bruja")
    elegir(robot, "Aprender")
    p.app.pila[:] = [p]
    p.cfg["politica_municipal"] = "efectos"
    hacer(p, "abrir")
    d = cabildos.consultar(p)
    for tipo in ("inquisicion", "psiquiatria"):
        q = p.sis.cabildos.rondas.agente(d, tipo)
        q.x, q.y = p.pos()
    p.elegir_arma("magia_sutura")
    robot.tecla(pygame.K_SPACE)
    assert not any(r.get("magia") for r in d["rondas"].values())
    p.j.salud -= 25
    robot.tecla(pygame.K_SPACE)
    assert p.j.salud == p.j.salud_max - 24 and magia.dominio(p, magia.SUTURA) == 5
    for tipo in ("inquisicion", "psiquiatria"):
        assert d["rondas"][tipo]["magia"] and d["rondas"][tipo]["busca"] > 0
    assert not p.j.estrellas


@pytest.mark.parametrize("idioma", ("de", "en", "pl", "pt", "ru", "vi", "zh"))
def test_el_grimorio_conserva_todos_los_huecos(idioma, monkeypatch):
    base = _fragmento("en", "magia")
    tabla = _fragmento(idioma, "magia")
    assert base.keys() == tabla.keys()
    anterior = i18n.actual()
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    try:
        assert i18n.cargar(idioma) == idioma
        for frase, traduccion in tabla.items():
            assert traduccion.strip() and _huecos(frase) == _huecos(traduccion)
            assert i18n.tr(frase) == traduccion
    finally:
        i18n.cargar(anterior)
