"""Los hijos (1.8.3), arreglos de la revisión: lo que cuesta se paga al acabar la escena, las horas saltadas del colegio,
el cumpleaños cuando no vive contigo, «nada» sin castigos, recogerle solo si ha ido, el ritmo que no rejuvenece, retirar
la adopción y la visita en tu casa, la casa del hijo, los ceros y negativos de familia.json y las frases según la etapa."""
import random

from juego import familia as F
from juego import menus_familia as MF
from juego.menus_iglesia import Ceremonia

from pruebas.test_183_hijos import _cerrar, _escena, _nacer, _pareja, _partida, _textos


def _nino(p, nombre="Lucas", sexo="h"):
    """Un niño en edad de colegio, un lunes."""
    p.dia = 1
    h = _nacer(p, nombre, sexo, dias=int(F.etapa("bebe")["dias"]) + 2)
    assert p.fam_etapa(h)["id"] == "nino"
    return h


def _salir(robot):
    """Escape en la escena de encima."""
    cima = robot.app.pila[-1]
    assert isinstance(cima, Ceremonia)
    cima.salir()


def _sin_pareja(p, h):
    p.j.convive = ""
    h["custodia"] = "tuya"


# ------------------------------------------------------------------ 1. se paga al final
def test_momento_con_coste_escape_no_cobra(robot):
    p = _partida(robot)
    _pareja(p)
    h = _nacer(p, "Lucas", dias=int(F.etapa("bebe")["dias"] + F.etapa("nino")["dias"]) + 1)
    assert p.fam_etapa(h)["id"] == "adolescente"
    paga = F.momento("paga")
    dinero = p.j.dinero
    MF.momento(p, h, paga)
    _salir(robot)
    _cerrar(robot)
    assert p.j.dinero == dinero and "paga" not in h.get("hoy", {})
    MF.momento(p, h, paga)
    _escena(robot)
    _cerrar(robot)
    assert p.j.dinero == dinero - paga["coste"] and h["hoy"]["paga"] == p.dia


def test_momento_sin_dinero_no_empieza(robot):
    p = _partida(robot)
    _pareja(p)
    h = _nacer(p, "Lucas", dias=int(F.etapa("bebe")["dias"] + F.etapa("nino")["dias"]) + 1)
    p.j.dinero = 0
    MF.momento(p, h, F.momento("paga"))
    assert robot.app.pila[-1] is p and "No llevas suficiente dinero" in robot.dicho()


def test_tratamiento_escape_no_cobra_ni_gasta_el_dia(robot, monkeypatch):
    p = _partida(robot, genero="m")
    pers, pid, r = _pareja(p, genero="m")
    p.fam_empezar(pers, "tratamiento", "pareja")
    dinero = p.j.dinero
    MF.tratamiento(p)
    _salir(robot)
    _cerrar(robot)
    assert p.j.dinero == dinero and p.fam().get("trat_dia") != p.dia
    monkeypatch.setattr(random, "random", lambda: 0.99)
    MF.tratamiento(p)
    _escena(robot)
    monkeypatch.undo()
    _cerrar(robot)
    assert p.j.dinero == dinero - F.AJ.entero("tratamiento_coste") and p.fam()["trat_dia"] == p.dia


# ------------------------------------------------------------------ 2. las horas saltadas
def test_dormir_no_se_salta_el_colegio(robot):
    p = _partida(robot)
    _pareja(p)
    h = _nino(p)
    _sin_pareja(p, h)
    p.reloj = 6 * 60
    p.t_familia = 0
    p.actualizar_familia(0.1)
    cuidado = h["cuidado"]
    p.pasar_horas(14)                                             # de las seis a las ocho de la tarde, de golpe
    assert p.dia == 1
    p.t_familia = 0
    p.actualizar_familia(0.1)
    assert h["hoy"]["colegio"] == 1 and h["hoy"]["sin_colegio"] == 1
    assert h["cuidado"] < cuidado and "no ha ido hoy al colegio" in robot.dicho()
    assert "hora de llevar" not in robot.dicho()                 # el recordatorio de una hora ya pasada no se dice


def test_saltar_la_noche_cuenta_el_recoger(robot):
    p = _partida(robot)
    pers, pid, r = _pareja(p)
    h = _nino(p)
    p.reloj = 15 * 60
    h.setdefault("hoy", {})["colegio"] = 1                        # le llevaste por la mañana
    p.t_familia = 0
    p.actualizar_familia(0.1)
    afin = r["afinidad"]
    p.pasar_horas(5)                                              # a las ocho: nadie fue a recogerle
    p.t_familia = 0
    p.actualizar_familia(0.1)
    assert h["hoy"]["recoger"] == 1 and "te estuvo esperando" in robot.dicho() and r["afinidad"] < afin


def test_partida_de_antes_solo_la_hora_de_ahora(robot):
    p = _partida(robot)
    _pareja(p)
    h = _nino(p)
    _sin_pareja(p, h)
    p.reloj = 20 * 60
    p.fam()["hora"] = 19                                          # una partida guardada antes del arreglo
    p.t_familia = 0
    p.actualizar_familia(0.1)
    assert "sin_colegio" not in h.get("hoy", {}) and p.fam()["hora_abs"] == p.dia * 24 + 20


# ------------------------------------------------------------------ 3. el cumpleaños, solo si está contigo
def test_cumple_sin_vivir_contigo_ni_aviso_ni_olvido(robot):
    p = _partida(robot, adultos=True)
    pers, pid, r = _pareja(p)
    h = _nacer(p, "Lucas", dias=int(F.etapa("bebe")["dias"]) + 1)
    p.j.convive = ""
    h["custodia"] = "pareja"
    assert not p.fam_contigo(h)
    h["cumple"] = p.fam_anios(h) - 1
    carino = h["carino"]
    p.dia_familia()
    assert "cumple_hoy" not in h and h["cumple"] == p.fam_anios(h) and "cumpleaños" not in robot.dicho()
    p.dia += 1
    p.dia_familia()
    assert h["carino"] == carino and "Se te pasó" not in robot.dicho()


# ------------------------------------------------------------------ 4. «nada»: sin castigos del colegio
def test_con_nada_no_hay_castigos_del_colegio(robot):
    p = _partida(robot)
    pers, pid, r = _pareja(p)
    h = _nino(p)
    p.cfg["familia_cuidados"] = "nada"
    afin = r["afinidad"]
    p._fam_hora(10)
    assert r["afinidad"] == afin and "hoy te tocaba a ti" in robot.dicho()
    _sin_pareja(p, h)
    p.dia = 2
    cuidado, carino = h["cuidado"], h["carino"]
    p._fam_hora(10)
    assert h["cuidado"] == cuidado and h["carino"] == carino


# ------------------------------------------------------------------ 5. recogerle solo si ha ido
def test_no_se_recoge_si_no_ha_ido(robot):
    p = _partida(robot)
    _pareja(p)
    h = _nino(p)
    _sin_pareja(p, h)
    p._fam_hora(10)
    p.reloj = 17 * 60
    assert "recoger" not in [m["id"] for m, _ in p.fam_momentos(h)]


# ------------------------------------------------------------------ 6. el ritmo no rejuvenece ni envejece
def test_cambiar_el_ritmo_no_cambia_la_edad(robot):
    p = _partida(robot)
    _pareja(p)
    h = _nino(p)
    p.dia_familia()
    edad, etapa = p.fam_anios(h), p.fam_etapa(h)["id"]
    for ritmo in ("lento", "rapido", "normal"):
        p.cfg["familia_ritmo"] = ritmo
        assert p.fam_anios(h) == edad and p.fam_etapa(h)["id"] == etapa
    p.cfg["familia_ritmo"] = "lento"
    antes = p.fam_edad_dias(h)
    p.dia += 2
    assert abs(p.fam_edad_dias(h) - antes - 2 / F.AJ("ritmo_lento")) < 1e-6   # lo nuevo, con el ritmo nuevo


def test_nunca_se_anuncia_una_etapa_anterior(robot):
    p = _partida(robot)
    _pareja(p)
    h = _nino(p)
    h["etapa"] = "adolescente"
    p.dia_familia()
    assert h["etapa"] == "nino" and "ya no es un bebé" not in robot.dicho()


def test_hijo_de_una_partida_de_antes_sin_edad(robot):
    p = _partida(robot)
    _pareja(p)
    h = _nino(p)
    h.pop("edad", None)
    h.pop("edad_dia", None)
    anios = p.fam_anios(h)
    p.dia_familia()                                               # a medianoche se apunta lo crecido
    assert "edad" in h and h["edad_dia"] == p.dia and p.fam_anios(h) == anios


def test_con_la_opcion_apagada_no_crecen(robot):
    p = _partida(robot)
    _pareja(p)
    h = _nino(p)
    p.dia_familia()
    edad = p.fam_edad_dias(h)
    p.cfg["tener_hijos"] = False
    for _ in range(3):
        p.dia += 1
        p.dia_familia()
    p.cfg["tener_hijos"] = True
    assert p.fam_edad_dias(h) == edad


# ------------------------------------------------------------------ 7. retirar la adopción y la visita en tu casa
def test_retirar_la_solicitud_de_adopcion(robot):
    p = _partida(robot)
    pers, pid, r = _pareja(p)
    p.fam_empezar(pers, "adopcion")
    ok, _ = p.fam_adopcion_solicitar("bebe")
    assert ok and "plan" not in p.fam()
    for fase in ("papeles", "visita", "espera"):
        p.fam()["adopcion"]["fase"] = fase
        assert "Retirar la solicitud de adopción" in _textos_ops(MF.opciones_ficha(p, pers, lambda: None))
    p.fam()["adopcion"]["fase"] = "lista"
    assert "Retirar la solicitud de adopción" not in _textos_ops(MF.opciones_ficha(p, pers, lambda: None))
    p.fam()["adopcion"]["fase"] = "papeles"
    o = next(o for o in MF.opciones_ficha(p, pers, lambda: None) if o.texto == "Retirar la solicitud de adopción")
    o.accion()
    assert "No, seguir adelante" in _textos(robot.app.pila[-1])
    next(x for x in robot.app.pila[-1].opciones if x.texto == "Sí, retirarla").accion()
    assert "adopcion" not in p.fam() and "Retiráis la solicitud" in robot.dicho()
    _cerrar(robot)


def _textos_ops(ops):
    return [o.texto for o in ops]


def test_visita_de_la_adopcion_en_tu_casa_sin_casa_comun(robot):
    p = _partida(robot)
    pers, pid, r = _pareja(p)
    p.fam_empezar(pers, "adopcion")
    p.fam_adopcion_solicitar("bebe")
    p.fam()["adopcion"]["fase"] = "visita"
    p.j.convive = ""                                              # ya no vivís juntos
    assert p.casa_comun() is None
    casa = next(l for l in p.lugares.values() if l.tipo == "casa")
    if casa.id not in p.j.propiedades:
        p.j.propiedades.append(casa.id)
    ops = MF.opciones_casa(p, casa)
    o = next(o for o in ops if o.texto.startswith("Recibir a la trabajadora social"))
    o.accion()
    _escena(robot)
    _cerrar(robot)
    assert p.fam()["adopcion"]["fase"] == "espera"


# ------------------------------------------------------------------ 8. la casa del hijo
def test_casa_del_hijo_con_pareja_nueva_y_sin_casa(robot):
    p = _partida(robot)
    pers, pid, r = _pareja(p)
    h = _nacer(p, "Lucas")
    h["custodia"] = "tuya"
    p.j.convive = "otra_persona"                                  # vives con otra pareja, en la casa común
    p.j.convive_casa = "casa_abuela"
    h["pareja"] = pid
    assert p.fam_custodia(h) == "tuya" and p.fam_casa(h).id == "casa_abuela"
    p.j.convive = ""
    p.j.propiedades = [x for x in p.j.propiedades if p.lug(x) is None or p.lug(x).tipo != "casa"]
    assert p.fam_casa(h) is None
    cuidado = h["cuidado"]
    p.dia += 1
    p.dia_familia()
    assert h["cuidado"] == cuidado
    MF.menu_hijo(p, h)
    assert any(t.startswith("No tienes casa donde vivir con Lucas") for t in _textos(robot.app.pila[-1]))
    _cerrar(robot)


# ------------------------------------------------------------------ 9. los ceros y los negativos de familia.json
def test_ceros_y_negativos_de_familia_json():
    from juego import mundo
    from juego.ajustes import _TODOS, Ajustes
    try:
        F.AJ.configurar({"familia": [{"prestigio_nacer": 0, "visita_coste": 0, "pension_hijo": 0, "verdad_carino": -12,
                                      "evasiva_carino": 0, "mentira_carino": -3, "embarazo_dias": 0, "max_hijos": -2}]})
        assert F.AJ("prestigio_nacer") == 0 and F.AJ("visita_coste") == 0 and F.AJ("pension_hijo") == 0
        assert F.AJ("verdad_carino") == -12 and F.AJ("evasiva_carino") == 0 and F.AJ("mentira_carino") == -3
        assert F.AJ("embarazo_dias") == 9 and F.AJ("max_hijos") == 4                  # los que no pueden valer cero, de serie
    finally:
        F.AJ.configurar(mundo.cargar_datos())
    assert F.AJ("verdad_carino") == -5
    otro = Ajustes("prueba_ceros", {"a": 3, "b": 2}, cero=("b",))                     # los demás archivos, como siempre
    try:
        otro.configurar({"prueba_ceros": [{"a": -1, "b": 0}]})
        assert otro("a") == 3 and otro("b") == 0
        otro.configurar({"prueba_ceros": [{"a": 0, "b": -1}]})
        assert otro("a") == 3 and otro("b") == 2
    finally:
        _TODOS.remove(otro)


# ------------------------------------------------------------------ 10, 11 y 12: las frases y los reproches
def test_frases_segun_hija_y_etapa(robot):
    p = _partida(robot, adultos=True)
    pers, pid, r = _pareja(p)
    h = _nacer(p, "Ana", "m", dias=int(F.etapa("bebe")["dias"] + F.etapa("nino")["dias"] * 0.6))
    assert "muy seria" in p.fam_responder(h, "verdad")
    bebe = _nacer(p, "Leo")
    p.j.convive = ""
    bebe["custodia"] = "pareja"
    MF.visita(p, bebe)
    _escena(robot)
    _cerrar(robot)
    assert "bracitos" in robot.dicho() and "corre hacia ti" not in robot.dicho()
    for c in (90, 50, 25, 5):
        h["carino"] = c
        assert "{h:" not in MF._carino_txt(h) and "{h:" not in MF._custodia_txt(p, h)


def test_adopcion_sin_la_pareja(robot):
    p = _partida(robot)
    pers, pid, r = _pareja(p)
    p.fam()["adopcion"] = {"pareja": pid, "fase": "lista", "edad": "bebe", "sexo": "m"}
    p.j.pareja = ""
    MF.conocer(p)
    _escena(robot, nombre="Vega")
    _cerrar(robot)
    assert "Salís los tres" not in robot.dicho() and "dormida en brazos" in robot.dicho()


def test_reproches_sin_sonido_ni_marca(robot):
    p = _partida(robot)
    pers, pid, r = _pareja(p)
    h = _nino(p)
    r["ultimo"] = -50
    afin = r["afinidad"]
    p._fam_hora(10)
    assert r["afinidad"] == afin - 1 and r["ultimo"] == -50
