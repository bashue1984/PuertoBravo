"""El aviso de las noticias se contesta una sola vez, siempre con quien lo mandó."""
import json

import pygame
import pytest

from juego import i18n, identidad_prision as IP, menus_adultos, mensajes_pareja as MP, reglas
from pruebas.test_181_justicia_carcel import _elegir, _textos
from pruebas.test_boda_penal import _iris, PEDIR
from pruebas.test_bodas_nucleo import _alta
from pruebas.test_guardias_nucleo import hablar, invitacion
from pruebas.test_nucleo_leal import partida


def _casar(robot):
    p, s, q, r = _iris(robot)
    hablar(robot, s, q)
    _elegir(robot, invitacion(q))
    _elegir(robot, PEDIR)
    _elegir(robot, "Sí, acepto")
    robot.tecla(pygame.K_ESCAPE)
    assert p.j.pareja == IP.clave(q.prision_id)
    return p, s, q


def _alerta(p):
    p.j.estrellas = 4
    p.sis.reglas._al_evento("sube_busqueda")


def test_iris_recuerda_el_mensaje_tras_cargar_y_contesta_en_persona(robot):
    p, s, q = _casar(robot)
    _alerta(p)
    assert "Iris Costa, tu esposa" in robot.dicho()
    assert "Me estás asustando" in robot.dicho()
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    s = p.app.pila[-1]
    q = next(a for a in s.gente if getattr(a, "prision_id", None) == "guardia_galeria")
    hablar(robot, s, q)
    _elegir(robot, "Hablar de tu mensaje")
    assert "Iris Costa, tu esposa" in robot.dicho() and "a salvo" in robot.dicho()
    assert not any("Hablar de tu mensaje" in t for t in _textos(robot))
    assert all(n["accion"]["sis"] != "reglas" for n in p.sis.movil.pendientes())


def test_iris_puede_recibir_una_respuesta_por_movil(robot):
    p, s, q = _casar(robot)
    _alerta(p)
    n = next(x for x in p.sis.movil.pendientes() if "Iris Costa" in x["t"])
    assert p.sis.movil.abrir_notificacion(n)
    repetir = p.app.pila[-1].opciones[0].accion
    _elegir(robot, "Decir que estás a salvo")
    assert "a salvo" in robot.dicho() and not n.get("accion")
    repetir()
    assert not MP.responder(p, p.j.pareja)
    hablar(robot, s, q)
    assert not any("Hablar de tu mensaje" in t for t in _textos(robot))


def test_cada_pareja_conserva_su_propio_mensaje_y_solo_lo_contesta_una_vez(robot):
    p = partida(robot)
    p.cfg["pareja_familiar"] = True
    p.cfg["mi_genero"], p.cfg["atraccion"] = "h", "mujeres"
    for pid in ("Ana", "Lola"):
        _alta(p, pid, "m", "h").update(estado="pareja", compromiso="casados", boda_nucleo=pid != "Ana")
    p.j.pareja = "Ana"
    _alerta(p)
    assert "Ana, tu esposa" in robot.dicho()
    assert not MP.responder(p, "Lola")
    p.dia += 2
    _alerta(p)
    assert "Lola, tu esposa" in robot.dicho()
    assert "Ana, tu esposa" in MP.responder(p, "Ana")
    assert not MP.responder(p, "Ana")
    p.j.relaciones["Lola"]["sep"] = True
    assert not MP.responder(p, "Lola")


def test_una_llamada_normal_contesta_el_mensaje_incluso_si_ya_hablasteis(robot):
    p = partida(robot)
    p.j.pareja = "lucia"
    p.relacion("lucia").update(estado="pareja", afinidad=75, hoy={"charla": p.dia})
    _alerta(p)
    menus_adultos.vida_social(p, directo="lucia")
    _elegir(robot, "Llamarle por teléfono")
    assert "tu pareja" in robot.dicho() and "a salvo" in robot.dicho()


@pytest.mark.parametrize("anterior", [True, False])
def test_aviso_sin_remitente_solo_si_ya_eran_pareja_al_recibirlo(robot, anterior):
    p, s, q = _casar(robot)
    dia = p.dia if anterior else p.dia - 1
    p.j.reglas_mundo.ultima["busqueda_y_pareja"] = dia
    texto = "Un mensaje de tu pareja: «Dime que no eres tú lo de las noticias. Me estás asustando». Otro aviso."
    p.sis.movil.notificar(texto)
    p.j.movil_vivo.notifs[-1]["dia"] = dia
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    if not anterior:
        assert not MP.responder(p, p.j.pareja)
        assert any(n["t"] == texto for n in p.j.movil_vivo.notifs)
        return
    aviso, = [n for n in p.sis.movil.pendientes() if "Iris Costa, tu esposa" in n["t"]]
    assert aviso["t"].endswith("Otro aviso.")
    s = p.app.pila[-1]
    q = next(a for a in s.gente if getattr(a, "prision_id", None) == "guardia_galeria")
    hablar(robot, s, q)
    _elegir(robot, "Charlar con Iris")
    assert "a salvo" in robot.dicho() and "accion" not in aviso
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    p = p.app.partida
    assert not MP.responder(p, p.j.pareja)


def test_etiquetas_y_mensaje_en_todos_los_idiomas(robot, monkeypatch):
    p, s, q = _casar(robot)
    base = next(r for r in reglas.reglas() if r["id"] == "busqueda_y_pareja")["hacer"][0]
    original = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        for idioma, palabra in (("de", "Ehefrau"), ("pt", "esposa"), ("pl", "żona"), ("ru", "жена"),
                                ("vi", "vợ"), ("zh", "妻子"), ("en", "your wife")):
            assert i18n.cargar(idioma) == idioma
            p.sis.reglas.hacer([i18n.traducir_datos(dict(base))])
            n, = [n for n in p.sis.movil.pendientes() if n["accion"]["sis"] == "reglas"]
            assert palabra in n["t"] and "Iris Costa" in n["t"] and "Dime que" not in n["t"]
            if idioma == "en":
                assert "A message from Iris Costa, your wife" in n["t"]
                assert p.sis.movil.abrir_notificacion(n)
                _elegir(robot, "Say you’re safe")
                assert "I’m glad you’re safe" in robot.dicho()
            else:
                assert "Le cuentas" not in MP.responder(p, p.j.pareja)
    finally:
        i18n.cargar(original)


def test_aviso_solo_hablado_con_recibo_sin_fabricar_otra_notificacion(robot):
    p, _, _ = _casar(robot)
    pid = p.j.pareja
    p.j.reglas_mundo.ultima["busqueda_y_pareja"] = p.dia
    p.j.reglas_mundo.veces["busqueda_y_pareja"] = 1
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    nuevo = p.app.partida
    assert not any("Iris Costa" in n["t"] and "noticias" in n["t"] for n in nuevo.j.movil_vivo.notifs)
    assert "Iris Costa, tu esposa" in MP.responder(nuevo, pid)
    nuevo.app.empezar_partida(json.loads(json.dumps(nuevo.a_dict())))
    assert not MP.responder(nuevo.app.partida, pid)
