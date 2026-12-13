"""Los arquetipos de las sustancias (issue 51): fases, lo afectado que vas, las mezclas, el tiempo que pasa y el
consentimiento. Todo detrás del contenido para adultos."""
import pygame

from juego import menus_adultos
from juego import genero
from juego.adultos import AJS
from juego.menus import Dialogo, Menu


def _activar(robot):
    robot.app.cfg["noche_por_pasos"] = False
    robot.app.cfg["escenas_directas"] = False
    robot.app.cfg["adultos"] = True
    robot.app.aplicar_adultos()


def _en_pico(p):
    for e in p.j.efectos:
        if not e.get("bajon"):
            e["t"] = e["total"] * 0.5
            e["fase"] = "pico"


def test_ocho_arquetipos_y_cada_sustancia_con_el_suyo(robot):
    p = robot.nueva_partida()
    _activar(robot)
    arq = {a["id"] for a in p.datos["arquetipos_sustancias"]}
    assert arq == {"depresor", "estimulante", "cannabinoide", "psicodelico", "disociativo", "opioide", "empatogeno", "anulador"}   # el anulador, de la 1.8.6 (foro 1152)
    sus = p.dato_adulto("sustancias")
    assert all(s.get("arquetipo") in arq for s in sus)
    assert {s["arquetipo"] for s in sus} == arq                   # cada arquetipo tiene sus sustancias
    for s in sus:
        ficha = p.ficha_sustancia(s)
        assert "Arquetipo: " in ficha and "Riesgos: " in ficha


def test_fuera_del_modo_adulto_no_afecta(robot):
    p = robot.nueva_partida()
    p.j.efectos = [{"id": "keta", "t": 40.0, "total": 80.0}]
    assert p.deterioro() == 0 and p.nivel_deterioro() == 0 and not p.sin_consentimiento()


def test_fases_y_frases(robot):
    p = robot.nueva_partida()
    _activar(robot)
    j = p.j
    j.sustancias["setas"] = 1
    p.consumir("setas")
    e = j.efectos[0]
    assert e["fase"] == "subida" and p.fase_efecto(e)[0] == "subida"
    al_empezar = p.deterioro()
    robot.frames(30 * 60)                                         # de 240 segundos, el 15 por ciento sube
    assert e["fase"] == "pico" and p.deterioro() > al_empezar
    assert any("ruidos tienen color" in t for t in robot.app.voz.registro)
    e["t"] = e["total"] * 0.2
    robot.frames(2)
    assert e["fase"] == "bajada" and any("vuelven poco a poco" in t for t in robot.app.voz.registro)


def test_lo_afectado_no_pasa_de_cien_y_se_dice_al_cambiar(robot):
    p = robot.nueva_partida()
    _activar(robot)
    j = p.j
    j.efectos = [{"id": "keta", "t": 40.0, "total": 80.0, "fase": "pico"} for _ in range(30)]
    assert 99 < p.deterioro() <= 100 and p.nivel_deterioro() == 3
    robot.frames(2)
    assert j.nivel_aviso == 3 and any(t in robot.app.voz.registro for t in map(genero.resolver, AJS.lista("frases_nivel_3")))
    j.efectos = []
    robot.frames(2)
    assert j.nivel_aviso == 0


def test_muy_afectado_no_hay_nada_intimo(robot):
    p = robot.nueva_partida()
    _activar(robot)
    j = p.j
    j.dinero = 5000
    r = p.relacion("lucia")
    r.update(estado="pareja", afinidad=90)
    j.pareja = "lucia"
    j.sustancias.update(caballo=1, keta=1)
    p.consumir("caballo")
    p.consumir("keta")
    _en_pico(p)
    assert p.nivel_deterioro() == 3
    afinidad = r["afinidad"]
    assert p.gesto("lucia", p.persona_social("lucia"), "beso") is False and r["afinidad"] == afinidad
    assert p.encuentro("Lucía", "romantico", "casa", pid="lucia") is False
    # en el club, ni compañía ni pase privado, y no se cobra
    club = p.lugares["club_paraiso"]
    j.x, j.y = club.x, club.y
    robot.frames(15)
    robot.tecla(pygame.K_RETURN)
    m = robot.app.pila[-1]
    assert isinstance(m, Menu)
    m.i = next(k for k, o in enumerate(m.opciones) if "Pagar por compañía" in o.texto)
    dinero = j.dinero
    robot.tecla(pygame.K_RETURN)
    assert j.dinero == dinero and not j.stats.get("pagos") and not isinstance(robot.app.pila[-1], Dialogo)
    # despejado, vuelve a poderse
    j.efectos = []
    assert p.gesto("lucia", p.persona_social("lucia"), "beso") is True


def test_mezclas_avisan_y_acaban_en_el_hospital(robot):
    p = robot.nueva_partida()
    _activar(robot)
    j = p.j
    j.dinero = 5000
    j.sustancias.update(alcohol=5, tranquilizantes=5, hierba=5, polvo=5)
    p.consumir("hierba")
    p.consumir("polvo")                                           # sin riesgo en común: nada
    p.consumir("alcohol")
    p.consumir("alcohol")
    assert not any(t in robot.app.voz.registro for t in map(genero.resolver, AJS.lista("frases_mezcla")))
    p.consumir("tranquilizantes")                                 # tres que duermen, de dos sustancias: aviso
    assert any(t in robot.app.voz.registro for t in map(genero.resolver, AJS.lista("frases_mezcla"))) and not j.stats.get("sobredosis")
    p.consumir("tranquilizantes")                                 # cuatro: al hospital
    assert j.stats["sobredosis"] == 1 and isinstance(robot.app.pila[-1], Dialogo)
    robot.saltar_dialogos()
    assert not j.efectos and p.nivel_deterioro() == 0


def test_al_dormir_se_pasa_el_efecto_y_queda_el_bajon(robot):
    p = robot.nueva_partida()
    _activar(robot)
    j = p.j
    j.sustancias["pastillas"] = 1
    p.consumir("pastillas")
    p.pasar_horas(8, dormir=True)
    assert [e["id"] for e in j.efectos] == ["pastillas"] and j.efectos[0].get("bajon")
    assert p.nivel_deterioro() == 0


def test_menu_sustancias_y_enciclopedia(robot):
    p = robot.nueva_partida()
    _activar(robot)
    p.j.sustancias["setas"] = 2
    menus_adultos.menu_sustancias(p)
    m = robot.app.pila[-1]
    textos = [o.texto for o in m.opciones]
    assert any(t.startswith("Cómo vas: ") for t in textos) and "Enciclopedia de sustancias" in textos
    tomar = next(o for o in m.opciones if o.texto.startswith("Tomar setas"))
    assert "Psicodélico" in tomar.ayuda
    m.i = textos.index("Enciclopedia de sustancias")
    robot.tecla(pygame.K_RETURN)
    e = robot.app.pila[-1]
    assert len(e.opciones) == 9 and all(o.ayuda for o in e.opciones[:-1])
    assert any(o.texto.startswith("Opioide: ") and "Caballo" in o.texto for o in e.opciones)


def test_el_editor_tiene_los_arquetipos():
    from editor import esquema
    campos = [c["k"] for c in esquema.ESQUEMAS["sustancia"]["campos"]]
    assert "arquetipo" in campos and "deterioro" in campos
    assert {"arquetipo_sustancia", "ajuste_sustancias"} <= set(esquema.ESQUEMAS)
    claves = [s[0] for s in esquema.SECCIONES]
    assert "arquetipos_sustancias" in claves and "ajustes_sustancias" in claves
