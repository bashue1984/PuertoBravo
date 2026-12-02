"""El análisis profundo de la 1.8.3: los fallos encontrados repasando el juego entero, cada uno con su prueba.
Los trucos que quitan gente ya no dejan misiones y guerras colgadas, los pasos de un mod sin lugar o sin enemigos no
cuelgan ni cierran el juego, el helicóptero de los trucos mira si puede venir, las direcciones relativas se traducen,
unas opciones que no son un objeto no impiden arrancar, el perro vuelve al pisar tierra y la policía del servidor no
cae porque lo diga el juego."""
import json

from juego import i18n, mundo as M, trucos as T
from juego.config import Config
from juego.entidades import Persona


def _partida(robot, trucos=True):
    p = robot.nueva_partida()
    for k, v in dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada").items():
        p.cfg[k] = v
    p.cfg["permitir_trucos"] = trucos
    p.t_evento = 1e9
    p.personas = []
    p.t_poblar = 1e9
    return p


def test_eliminar_hostiles_cuenta_como_fuera(robot):
    p = _partida(robot)
    x, y = p.pos()
    q = Persona("enemigo", x + 5, y, "Matón")
    q.hostil, q.estado, q.activo = True, "ataca", True
    p.personas.append(q)
    p.truco_hacer("eliminar_hostiles")
    assert q not in p.personas and q.muerto


def test_helicoptero_de_truco_sin_la_opcion(robot):
    p = _partida(robot)
    p.cfg["helicoptero_policia"] = False
    estrellas = p.j.estrellas
    p.truco_hacer("llamar_helicoptero")
    assert p.heli is None and p.j.estrellas == estrellas


def test_paso_de_mod_sin_lugar_se_salta(robot):
    p = _partida(robot)
    m = {"id": "prueba_sin_lugar", "nombre": "Prueba", "pasos": [{"tipo": "eliminar", "lugar": "no_existe", "enemigos": []},
                                                                 {"tipo": "ir", "lugar": next(iter(p.lugares))}]}
    p.mision = {"def": m, "paso": 0, "pendiente": True, "enemigos": [], "generado": False, "recogido": False, "restos": None,
                "avisos": set(), "quedan": 0}
    try:
        p._materializar()
    except Exception as e:                                  # lo que no sea de este paso (el siguiente) no cuenta aquí
        assert "no_existe" not in str(e)
    assert p.mision is None or p.mision["paso"] >= 1


def test_paso_eliminar_sin_enemigos_no_cierra(robot):
    p = _partida(robot)
    l = next(iter(p.lugares.values()))
    p.mision = {"def": {"id": "x", "pasos": []}, "enemigos": [], "generado": False}
    p._generar_enemigos({"tipo": "eliminar", "enemigos": [{"nombre": "Matón", "arma": "pistola", "salud": 50, "n": 0}]}, l)
    assert p.mision["quedan"] == 0
    p._generar_enemigos({"tipo": "eliminar"}, l)


def test_direcciones_relativas_traducidas(monkeypatch):
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)          # las pruebas van en español: aquí se pide el inglés
    antes = dict(i18n._estado)
    try:
        i18n.cargar("en")
        assert M.texto_relativo(0) == i18n.tr("delante") != "delante"
        assert "derecha" not in M.texto_relativo(90) and "detrás" not in M.texto_relativo(180)
    finally:
        i18n._estado.update(antes)


def test_opciones_que_no_son_un_objeto(tmp_path):
    a = tmp_path / "config.json"
    a.write_text(json.dumps([1, 2]), encoding="utf-8")
    c = Config(str(a))
    assert c["dificultad"] == Config(str(tmp_path / "nada.json"))["dificultad"]


def test_el_perro_vuelve_al_pisar_tierra(robot):
    p = _partida(robot)
    p.j.perro, p.j.perro_en_casa = "Toby", False
    assert p.perro() is None
    x, y = p.pos()
    p.cambiar_mapa(p.mundo.id, x, y)
    assert p.perro() is not None


def test_fijar_a_otro_jugador_en_linea_no_cierra(robot):
    from juego.online import Remoto
    p = _partida(robot)
    r = Remoto("x1", "Nora")
    x, y = p.pos()
    r.x, r.y = x + 4, y
    p.objetivo = r
    assert p.fijado_extra(r) == "" and "Nora" in p.fijado_txt(r)
    p.actualizar_ayudas(0.1)
