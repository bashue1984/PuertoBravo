"""Lo que has vivido hoy con tu pareja (pareja_dia.py): que ir contigo cuenta como verse y no le deja limpiar la casa, los
mensajes de medianoche según lo que ha pasado, cómo es y lo que os queréis, el día tranquilo que te pide, las charlas de
pareja desde la banda con lo que contestas, las opciones, el editor y las partidas antiguas."""
import random

import pytest

from ayudas import al_juego, elegir, partida, texto
from editor.esquema import ESQUEMAS, SECCIONES
from juego import config, encuentros, golpes, pareja_dia as PD
from juego.entidades import Jugador
from pruebas.test_185_sedes import _banda


def _juntos(robot, convive=False, caracter="", **opciones):
    """Una partida con tu pareja dando un paseo a tu lado, lejos de casa."""
    p = partida(robot, dinero=5000, **dict(dict(pareja_familiar=True, adultos=True, pareja_dia="muchos", horarios="apagado"), **opciones))
    pid = "lucia"
    p.relacion(pid).update(estado="pareja", afinidad=60, citas=5, ultimo=p.dia)
    p.j.pareja = pid
    if convive:
        p.j.convive, p.j.convive_casa, p.j.convive_desde, p.j.convive_hoy = pid, "casa_abuela", p.dia, {"visto": p.dia}
    pers = p.persona_social(pid)
    if caracter:
        pers["complice"] = caracter
    _pasea(p, pers)
    p.sis.pareja_dia.azar = random.Random(3)
    return p, pers, p.sis.pareja_dia


def _pasea(p, pers):
    p.acompanante = {"pid": pers["id"], "nombre": pers["nombre"], "hasta": 1e9, "puntos": 0, "dichas": 0, "sitios": set(), "t": 1e9}
    assert encuentros.va_contigo(p, pers)


def _minutos(p, n):
    p.eventos.emitir("tiempo", minutos=n, dt=1.1)


def _medianoche(p):
    p.dia += 1
    p.eventos.emitir("dia_nuevo", dia=p.dia)


@pytest.mark.parametrize("contigo", [True, False])
def test_ir_contigo_cuenta_como_verse_y_no_le_deja_limpiar(robot, contigo):
    p, pers, s = _juntos(robot, convive=True, casa_limpia="normal")
    if not contigo:
        p.acompanante = None
        p.reloj = 23 * 60.0
        p.j.x, p.j.y = p.j.x + 900, p.j.y + 900                  # y tú, lejos de casa
    _minutos(p, 1)
    _minutos(p, 500)
    p.acompanante = None
    p.dia += 1
    assert s.juntos_ayer(pers["id"]) is contigo
    assert s.estuvo_fuera(pers["id"]) is contigo


def test_la_casa_no_dice_que_ha_limpiado_si_paso_el_dia_contigo(robot, monkeypatch):
    p, pers, s = _juntos(robot, convive=True)
    monkeypatch.setattr(p.sis.casa_limpia, "_sucias", lambda *a, **k: [1])
    vistas = []
    monkeypatch.setattr(s, "estuvo_fuera", lambda pid: vistas.append(pid) or True)
    p.cfg["limpieza_convive"] = "mucho"
    p.sis.casa_limpia._limpian(p.j.convive_casa)
    assert vistas == [pers["id"]]


def _hecho(p, s, cual):
    """Provoca de verdad lo que se recuerda, por los avisos del juego."""
    if cual == "mision_bien":
        p.eventos.emitir("mision_empieza", mision=p.datos["misiones"][0]["id"])
        p.j.stats["misiones"] = p.j.stats.get("misiones", 0) + 1
        p.eventos.emitir("mision_acaba", mision=p.datos["misiones"][0]["id"])
    elif cual == "mision_mal":
        p.eventos.emitir("mision_empieza", mision=p.datos["misiones"][0]["id"])
        p.eventos.emitir("mision_acaba", mision=p.datos["misiones"][0]["id"])
    elif cual == "tiroteo":
        for _ in range(3):
            p.eventos.emitir("abates")
    elif cual == "persecucion":
        p.eventos.emitir("sube_busqueda", estrellas=3)
    elif cual == "celos":
        otra = next(x for x in p.dato_adulto("personas") if x["id"] != p.j.pareja and not p.sis.amistades.es_amistad(x["id"]))
        p.relacion(otra["id"])["afinidad"] = 10
        _minutos(p, 1)
        p.relacion(otra["id"])["afinidad"] = 20
        _minutos(p, 1)
        return otra["nombre"]
    return p.datos["misiones"][0]["titulo"]


@pytest.mark.parametrize("cual", ["mision_bien", "mision_mal", "tiroteo", "persecucion", "celos"])
def test_el_mensaje_habla_de_lo_que_ha_pasado(robot, cual):
    p, pers, s = _juntos(robot)
    _minutos(p, 1)
    dato = _hecho(p, s, cual)
    assert cual in s.dia()["hechos"]
    if cual in ("mision_bien", "mision_mal", "celos"):
        assert s.dia()["hechos"][cual]["dato"] == dato
    valen = {x["id"] for x in p.datos["mensajes_pareja_dia"] if x["hecho"] == cual}
    dicho = []
    p.decir = lambda t, *a, **k: dicho.append(t)
    _medianoche(p)
    assert any(k.split(":")[0] in valen for k in s.st.dichas[pers["id"]])
    assert any(pers["nombre"] in t and "{" not in t for t in dicho), dicho


def test_lo_que_pasa_sin_tu_pareja_no_lo_cuenta(robot):
    p, pers, s = _juntos(robot)
    p.acompanante = None
    p.j.x, p.j.y = p.j.x + 900, p.j.y + 900
    _minutos(p, 1)
    _hecho(p, s, "tiroteo")
    assert not s.dia()["hechos"]


def test_cada_caracter_dice_lo_suyo(robot):
    """El prudente nunca dice lo del atrevido, y al revés."""
    p, pers, s = _juntos(robot)
    for caracter in ("prudente", "atrevido"):
        sabe = dict(s._sabe(pers), caracter=caracter)
        for x in p.datos["mensajes_pareja_dia"]:
            if x.get("caracteres"):
                assert s._vale(dict(x, afinidad_min=0, afinidad_max=100, hijos="", convive=""), sabe) == (caracter in x["caracteres"])


@pytest.mark.parametrize("tranquilo", [True, False])
def test_el_dia_tranquilo_que_te_pide(robot, tranquilo, monkeypatch):
    p, pers, s = _juntos(robot)
    s.st.pide = {"pid": pers["id"], "dia": p.dia}
    _minutos(p, 1)
    _minutos(p, 60)
    if not tranquilo:
        _hecho(p, s, "tiroteo")
    empujes = []
    monkeypatch.setattr(p.sis.pareja_altibajos, "empujar", lambda pid, n: empujes.append(n))
    _medianoche(p)
    assert empujes and (empujes[0] > 0) == tranquilo
    assert not s.st.pide or s.st.pide["dia"] == p.dia


def test_con_la_opcion_en_no_calla(robot):
    p, pers, s = _juntos(robot, pareja_dia="no")
    _minutos(p, 1)
    _hecho(p, s, "tiroteo")
    _medianoche(p)
    assert not s.st.dichas and s.st.recuerdos                    # no habla, pero lo recuerda para las charlas


def test_no_repite_hasta_haberlo_dicho_todo(robot):
    p, pers, s = _juntos(robot)
    entradas = [x for x in p.datos["mensajes_pareja_dia"] if x["hecho"] == "cita"]
    total = sum(len(x["frases"]) for x in entradas)
    dichas = [s._frase(pers["id"], entradas)[1] for _ in range(total)]
    assert len(set(dichas)) == total


def _en_la_banda(robot, **opciones):
    p, pers, s = _juntos(robot, **opciones)
    _banda(p)
    p.j.banda_gente[0].update(pareja_pid=pers["id"], n=pers["nombre"], g=pers["genero"])
    al_juego(robot)
    golpes.menu_miembro(p, p.j.banda_gente[0], lambda *a: None)
    return p, pers, s


def test_hablar_de_lo_vuestro_desde_la_banda(robot):
    p, pers, s = _en_la_banda(robot, caracter="prudente")
    textos = [texto(o) for o in robot.app.pila[-1].opciones]
    assert "Hablar con " + pers["nombre"] + " de lo vuestro" in textos and "Preguntarle qué le da miedo" not in textos
    elegir(robot, "Hablar con ")
    assert robot.app.pila[-1].titulo.startswith("Hablar con ")
    antes = p.relacion(pers["id"])["afinidad"]
    elegir(robot, "Preguntarle qué le da miedo")
    assert robot.app.pila[-1].titulo == "Qué le contestas"
    assert p.relacion(pers["id"])["afinidad"] > antes
    medio = p.relacion(pers["id"])["afinidad"]
    elegir(robot, "Quitarle hierro con una broma")               # a quien es prudente no le hace gracia
    assert p.relacion(pers["id"])["afinidad"] < medio


def test_de_lejos_no_se_habla_de_lo_vuestro(robot):
    p, pers, s = _en_la_banda(robot, vida_en_persona=True)
    p.acompanante = None
    p.j.x, p.j.y = p.j.x + 900, p.j.y + 900
    alto = len(robot.app.pila)
    elegir(robot, "Hablar con ")
    assert len(robot.app.pila) == alto and "se habla en persona" in robot.dicho()


def test_los_recuerdos_son_de_lo_que_habeis_vivido(robot):
    p, pers, s = _juntos(robot)
    sabe = s._sabe(pers)
    assert not [x for x in s._charlas("recuerdos", pers["id"], sabe) if x.get("recuerdo")]
    _minutos(p, 1)
    titulo = _hecho(p, s, "mision_bien")
    _medianoche(p)
    nuevas = [x for x in s._charlas("recuerdos", pers["id"], sabe) if x.get("recuerdo")]
    assert [x["recuerdo"] for x in nuevas] == ["mision_bien"]
    p.datos = dict(p.datos, charlas_pareja=nuevas)
    dicho, responde = s.charla(pers, "recuerdos")
    assert titulo in dicho and responde


def test_tope_de_temas_y_lo_intimo_solo_para_adultos(robot):
    p, pers, s = _juntos(robot)
    assert s._charlas("intimo", pers["id"], s._sabe(pers))
    p.cfg["adultos"] = False
    assert not s._charlas("intimo", pers["id"], s._sabe(pers))
    for tema in ("suenos", "miedos", "planes"):
        assert s.charla(pers, tema)[1]
    assert not s.charla(pers, "suenos")[1]                       # del mismo tema se puede volver a hablar, sin premio
    assert not s.charla(pers, "nosotros")[1] and "nosotros" not in s.st.charla["temas"]


@pytest.mark.parametrize("modo,ultimo", [("sencilla", False), ("no", None)])
def test_la_opcion_de_las_charlas(robot, modo, ultimo):
    p, pers, s = _en_la_banda(robot, pareja_charla=modo)
    textos = [texto(o) for o in robot.app.pila[-1].opciones]
    assert any(t.startswith("Hablar con ") and "lo vuestro" in t for t in textos) == (modo != "no")
    if modo == "sencilla":
        elegir(robot, "Hablar con ")
        elegir(robot, "Preguntarle qué le da miedo")
        assert robot.app.pila[-1].titulo != "Qué le contestas"


def test_datos_opciones_y_editor(robot):
    p = partida(robot)
    assert config.OPCIONES["pareja_dia"] == list(PD.MENSAJES) and config.OPCIONES["pareja_charla"] == list(PD.CHARLAS)
    temas = {x["id"] for x in p.datos["temas_charla_pareja"]}
    assert {x["hecho"] for x in p.datos["mensajes_pareja_dia"]} <= set(PD.HECHOS)
    for h in PD.HECHOS:
        assert sum(len(x["frases"]) for x in p.datos["mensajes_pareja_dia"] if x["hecho"] == h) >= 2, h
    assert {x["tema"] for x in p.datos["charlas_pareja"]} == temas
    for t in temas:
        assert p.sis.pareja_dia.respuestas(t), t
    claves = {x["k"] for x in ESQUEMAS["ajuste_pareja_dia"]["campos"]}
    assert set(PD.AJ._n) | set(PD.AJ._l) <= claves
    assert {"mensajes_pareja_dia", "charlas_pareja", "temas_charla_pareja", "respuestas_charla_pareja"} <= {x[0] for x in SECCIONES}
    for seccion, esquema in (("mensajes_pareja_dia", "mensaje_pareja_dia"), ("charlas_pareja", "charla_pareja"), ("respuestas_charla_pareja", "respuesta_charla_pareja")):
        campos = {x["k"] for x in ESQUEMAS[esquema]["campos"]}
        for x in p.datos[seccion]:
            assert set(x) <= campos, x["id"]


def test_se_guarda_y_una_partida_antigua_carga(robot):
    p, pers, s = _juntos(robot)
    _minutos(p, 1)
    _hecho(p, s, "tiroteo")
    d = p.j.a_dict()
    otro = Jugador()
    otro.de_dict(d)
    assert otro.pareja_dia.dias == p.j.pareja_dia.dias
    viejo = Jugador()
    viejo.de_dict({k: v for k, v in d.items() if not k.startswith("pdd_")})
    assert viejo.pareja_dia.dias == {} and viejo.pareja_dia.recuerdos == []
