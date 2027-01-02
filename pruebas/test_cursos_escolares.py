"""El colegio y el instituto por cursos (cursos.py, cursos_hijos.py y cursos_adultos.py): cada año un curso, con sus notas, la
recuperación, repetir y el título; repasar y examinarse con preguntas; y sacártelo tú, con lo que da después."""
import json

import pytest

from ayudas import elegir, partida, texto
from juego import cursos as C, familia_vida as FV, menus_familia
from juego.ciudad_viva import Escena
from juego.menus import Menu
from juego.mundo import cargar_datos


def _casa(robot, **cfg):
    p = partida(robot, dinero=20000, pareja_familiar=True, tener_hijos=True, **cfg)
    p.sis.cursos.azar.seed(1)
    p.sis.cursos_hijos.azar.seed(1)
    p.sis.cursos_adultos.azar.seed(1)
    return p, p.sis.cursos_hijos


def _hijo(p, n="Alba", g="m", edad=9):
    h = p.fam_nacer(n, g, via="adopcion", edad=edad)
    h["carino"] = h["cuidado"] = 60
    return h


def _cumple(p, h, monkeypatch, edad):
    monkeypatch.setattr(type(p), "fam_anios", lambda s, x: edad)
    monkeypatch.setattr(type(p), "fam_es_adulto", lambda s, x: edad >= 18)


def _nota(p, monkeypatch, valor):
    monkeypatch.setattr(type(p.sis.cursos_hijos), "_nota", lambda s, h, c, a, mas=0.0: valor(a, mas) if callable(valor) else valor)


def _jugar(robot, e, buena=True):
    """Pasa la escena entera contestando bien o mal a todo."""
    app = robot.app
    buenas = {q["pregunta"]: q["respuestas"][0] for q in C.PREGUNTAS}
    for _ in range(400):
        if e.acabado:
            return
        m = app.pila[-1]
        if isinstance(m, Menu) and m is not e:
            q = next((q for q in buenas if q in m.titulo), None)
            i = 0
            if q:
                i = next(k for k, o in enumerate(m.opciones) if (texto(o) == buenas[q]) is buena)
            m.opciones[i].accion()
        else:
            e.t = 0
            e.actualizar(0.01)
    raise AssertionError("la escena no acaba")


def test_los_datos_tienen_cursos_seguidos_y_preguntas_de_cada_asignatura():
    C.configurar(cargar_datos(con_mods=False))
    assert sorted(C.CURSOS) == list(range(1, 12)) and [c["n"] for c in C.ADULTOS] == [1, 2, 3]
    for c in list(C.CURSOS.values()) + C.ADULTOS:
        for a in c["asignaturas"]:
            assert len([q for q in C.PREGUNTAS if q["asignatura"] == a and q["desde"] <= c["nivel"] <= q["hasta"]]) >= 8, (c["nombre"], a)
    assert len({q["id"] for q in C.PREGUNTAS}) == len({q["pregunta"] for q in C.PREGUNTAS}) == len(C.PREGUNTAS)
    assert all(len(set(q["respuestas"])) == len(q["respuestas"]) for q in C.PREGUNTAS)


def test_las_asignaturas_y_las_respuestas_de_una_palabra_se_traducen(monkeypatch):
    from juego import i18n
    monkeypatch.setitem(i18n._estado, "idioma", "xx")
    monkeypatch.setitem(i18n._estado, "textos", {"lengua": "LENGUA", "doce": "DOCE", "colegio": "COLEGIO"})
    d = i18n.traducir_datos({"cursos_escuela": [{"etapa": "colegio", "asignaturas": ["lengua"]}], "preguntas_curso": [{"asignatura": "lengua", "respuestas": ["doce"]}]})
    assert d == {"cursos_escuela": [{"etapa": "colegio", "asignaturas": ["LENGUA"]}], "preguntas_curso": [{"asignatura": "LENGUA", "respuestas": ["DOCE"]}]}


def test_un_hijo_entra_en_el_curso_de_su_edad_y_cada_ano_pasa_al_siguiente(robot, monkeypatch):
    p, ch = _casa(robot)
    h = _hijo(p)
    c = ch.curso(h)
    assert c["n"] == p.fam_anios(h) - 6 and ch.avanzar(h) == ""
    _nota(p, monkeypatch, 8.0)
    n, edad = c["n"], c["edad"]
    _cumple(p, h, monkeypatch, edad + 1)
    t = ch.avanzar(h)
    assert c["n"] == n + 1 and "8" in t and C.CURSOS[n + 1]["nombre"] in t and "{" not in t
    assert ch.avanzar(h) == "" and c["historial"][-1]["media"] == 8.0


@pytest.mark.parametrize("recupera", [True, False])
def test_suspender_lleva_a_la_recuperacion_y_de_ahi_a_pasar_o_repetir(robot, monkeypatch, recupera):
    p, ch = _casa(robot)
    h = _hijo(p)
    c = ch.curso(h)
    n, edad = c["n"], c["edad"]
    _nota(p, monkeypatch, 3.0)
    _cumple(p, h, monkeypatch, edad + 1)
    t = ch.avanzar(h)
    assert c["recu"]["asigs"] and c["n"] == n and "ecuperación" in t
    assert ch.avanzar(h) == ""                                   # hasta mañana no hay nada
    _nota(p, monkeypatch, 6.0 if recupera else 3.0)
    p.dia += 1
    t = ch.avanzar(h)
    assert c["n"] == (n + 1 if recupera else n) and c["repes"] == (0 if recupera else 1) and not c["recu"] and "{" not in t


def test_con_suave_nadie_repite_y_con_exigente_no_se_pasa_con_nada_pendiente(robot, monkeypatch):
    p, ch = _casa(robot)
    una = lambda a, mas: 3.0 if a == "lengua" else 7.0
    for modo, repite in (("suave", False), ("normal", False), ("exigente", True)):
        p.cfg["cursos_escolares"] = modo
        h = _hijo(p, modo)
        c = ch.curso(h)
        _nota(p, monkeypatch, una)
        c["recu"] = {"dia": p.dia, "notas": {"lengua": 3.0, "música": 7.0}, "asigs": ["lengua"]}
        p.dia += 1
        ch.avanzar(h)
        assert bool(c["repes"]) is repite, modo


def test_el_titulo_abre_la_universidad_y_sin_el_se_puede_sacar_de_mayor(robot, monkeypatch):
    p, ch = _casa(robot)
    buena, floja = _hijo(p, "Alba"), _hijo(p, "Hugo", "h")
    for h, n in ((buena, 11), (floja, 9)):
        ch.curso(h).update(n=n, edad=17)
    _nota(p, monkeypatch, 7.0)
    _cumple(p, buena, monkeypatch, 18)
    assert "título" in ch.avanzar(buena) and ch.tiene_titulo(buena)
    assert "sin el título" in ch.avanzar(floja) and not ch.tiene_titulo(floja)
    uni = {"id": "universidad"}
    assert ch.permite(buena, uni) and not ch.permite(floja, uni) and ch.permite(floja, {"id": "trabajo"})
    assert ch.pagar_adultos(floja)
    p.dia += C.AJ.entero("adulto_dias")
    assert "{" not in ch.avanzar(floja) and ch.tiene_titulo(floja)
    p.sis.cursos.heredar_titulo(floja)
    assert p.sis.cursos.tengo_titulo()


def test_las_faltas_bajan_la_nota_y_repasar_la_sube(robot):
    p, ch = _casa(robot)
    h = _hijo(p)
    c = ch.curso(h)
    a = ch.datos(c)["asignaturas"][0]
    antes = ch._previa(h, c, a)
    ch.falta(h, 2)
    con_faltas = ch._previa(h, c, a)
    assert con_faltas < antes
    for x in ch.datos(c)["asignaturas"]:
        c["repaso"].pop(x, None)
    FV.crianza(h)
    e = ch.repasar(h)
    assert isinstance(e, Escena)
    _jugar(robot, e)
    assert sum(c["repaso"].values()) == C.AJ("repaso_preguntas") * C.AJ("repaso_punto")
    assert ch.motivo(h, True)                                    # una vez al día


def test_el_examen_juntos_cuenta_en_la_nota(robot):
    p, ch = _casa(robot, examenes_hijos="jugar")
    h = _hijo(p)
    c = ch.curso(h)
    _jugar(robot, ch.examinar(h))
    assert set(c["hecho"].values()) == {10.0}
    bien = ch._nota(h, c, "lengua")
    _jugar(robot, ch.examinar(h), buena=False)
    assert set(c["hecho"].values()) == {0.0} and ch._nota(h, c, "lengua") < bien - 3


def test_se_ve_en_el_menu_de_tu_hijo_y_con_no_queda_como_antes(robot):
    p, ch = _casa(robot)
    h = _hijo(p)
    assert any("Estudia" in texto(o) or "studios" in texto(o) for o in ch.opciones_hijo(h, True, lambda: None))
    p.cfg["cursos_escolares"] = "no"
    assert ch.opciones_hijo(h, True, lambda: None) == [] and not ch.activo() and ch.permite(h, {"id": "universidad"})
    menus_familia.menu_familia(p)


def test_tu_instituto_de_principio_a_fin(robot):
    p, _ = _casa(robot)
    ca = p.sis.cursos_adultos
    uni = p.sis.cursos.precio_uni(1000)
    for n in (1, 2, 3):
        assert C.ADULTOS[n - 1]["nombre"] in ca.matricular()
        assert ca.motivo("examen")                               # antes hay que ir a clase
        for _ in range(ca.clases()):
            p.reloj = 18 * 60.0
            assert not ca.motivo("clase")
            _jugar(robot, ca.clase())
            assert ca.motivo("clase")
            p.dia += 1
        assert not ca.motivo("examen")
        _jugar(robot, ca.examen())
        p.dia += 1
    assert p.sis.cursos.tengo_titulo() and [x["n"] for x in p.j.cursos.historial] == [1, 2, 3]
    assert p.sis.cursos.precio_uni(1000) < uni and p.sis.cursos.merito_inicial() == 1 and p.sis.cursos.sesiones({"sesiones": 4}) == 3
    assert "instituto" in p.hon_titulo(C.TITULO)["nombre"]


def test_suspenderlo_todo_lleva_a_recuperar_y_a_repetir(robot):
    p, _ = _casa(robot)
    ca = p.sis.cursos_adultos
    ca.matricular()
    p.j.cursos.clases = ca.clases()
    _jugar(robot, ca.examen(), buena=False)
    assert p.j.cursos.suspensas and p.j.cursos.intentos == 1
    p.dia += C.AJ.entero("recuperar_dias")
    _jugar(robot, ca.examen(), buena=False)
    assert p.j.cursos.repes == 1 and p.j.cursos.n == 1 and p.j.cursos.clases == 0


def test_un_curso_cada_ano_espera_al_final_del_ano(robot):
    p, _ = _casa(robot, cursos_propios="ano")
    ca = p.sis.cursos_adultos
    ca.matricular()
    p.j.cursos.clases = ca.clases()
    assert "dentro de" in ca.motivo("examen")
    p.dia = p.j.cursos.examen - 2
    assert any("Examen" in e["texto"] for e in p.agenda_entradas())
    p.dia = p.j.cursos.examen
    assert not ca.motivo("examen")


def test_se_guarda_y_una_partida_de_antes_entra_en_su_curso(robot):
    p, ch = _casa(robot)
    h = _hijo(p)
    p.sis.cursos_adultos.matricular()
    ch.curso(h)
    d = json.loads(json.dumps(p.a_dict()))
    robot.app.empezar_partida(json.loads(json.dumps(d)))
    assert robot.p.j.cursos.n == 1 and robot.p.fam_hijos()[0]["curso"]["n"] == h["curso"]["n"]
    for x in d["jugador"]["familia"]["hijos"]:
        x.pop("curso")
    robot.app.empezar_partida(d)
    p2 = robot.p
    assert p2.sis.cursos_hijos.curso(p2.fam_hijos()[0])["n"] == h["curso"]["n"]


def test_en_un_servidor_se_dice_que_no_hay(robot, monkeypatch):
    p, ch = _casa(robot)
    monkeypatch.setattr(type(p), "en_servidor", property(lambda s: True))
    assert not ch.activo() and "servidor" in texto(p.sis.cursos_adultos.opciones_academia(None)[0])


def test_la_academia_ofrece_el_instituto(robot):
    from juego import menus_vida
    p, _ = _casa(robot)
    l = next(x for x in p.lugares.values() if x.tipo == "academia")
    menus_vida.academia(p, l)
    elegir(robot, "Instituto para adultos")
    elegir(robot, "Matricularte en")
    assert p.j.cursos.n == 1
