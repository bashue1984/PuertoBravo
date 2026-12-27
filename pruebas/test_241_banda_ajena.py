"""Entrar en una banda que ya existe (banda_ajena.py): la invitación, presentarte, la prueba, los encargos, los rangos, los
compañeros, las cuentas, irte y el golpe al jefe, con y sin banda propia. Todo en partidas de verdad."""
import json
import random

import pygame
import pytest

from ayudas import al_juego, elegir, partida, texto
from ayudas.menus import cambiar_opcion
from juego import banda_ajena_datos as D, banda_ajena_encargos as E, banda_ajena_golpe as GO, gente as G, menus_extra, por_contestar, sistemas
from juego.menus import Menu

BANDA = "Los Barrenos"


class Siempre(random.Random):
    def __init__(self, valor):
        super().__init__(7)
        self.valor = valor

    def random(self):
        return self.valor


def _con_fama(p):
    p.j.reputacion = 40
    p.j.stats.update({"vehiculos_robados": 40, "enemigos": 60})
    p.j.banda_ajena.escapes = 12
    return p


def _partida(robot, **ops):
    return _con_fama(partida(robot, dinero=20000, **ops))


def _ir(robot, p, l):
    if l.mapa != p.mundo.id:
        p.cambiar_mapa(l.mapa, l.x, l.y)
        al_juego(robot)
    p.j.x, p.j.y = l.x, l.y
    p.personas = [e for e in p.personas if e.tipo == "aliado"]
    return l


def _dentro(robot, p, banda=BANDA, rango=None):
    s = p.sis.banda_ajena
    _ir(robot, p, s.cuartel(banda))
    p.decir(s.entrar(banda))
    if rango:
        r = D.de(D.RANGOS, rango)
        s.st.rango, s.st.puntos, s.st.respeto = rango, float(r["puntos"]), max(60.0, float(r["respeto"]))
    return s


def _acabar(robot, p):
    """Cumple la misión en marcha de una vez y deja correr el juego."""
    p._completar_mision()
    robot.frames(5)


def _dejar(robot, p):
    """Falla la misión y elige «Dejarlo», como el jugador."""
    p.fallar_mision("prueba")
    robot.frames(3)
    m = robot.app.pila[-1]
    assert isinstance(m, Menu)
    return m


def _cargar(robot, p):
    from juego.partida import Partida
    d = json.loads(json.dumps(p.a_dict()))
    app = robot.app
    al_juego(robot)
    app.pila.remove(p)
    q = Partida(app, d)
    app.pila.append(q)
    app.partida = q
    return q


# ====================================================================== entrar
def test_te_invitan_por_lo_que_haces_y_se_contesta_en_el_movil(robot):
    p = _partida(robot)
    s = p.sis.banda_ajena
    p.j.reputacion = 1
    s._al_dia(p.dia + 1, Siempre(0.99))
    assert s.st.invitacion is None                               # sin fama no llama nadie
    p.j.reputacion = 40
    azar = Siempre(0.0)
    s._quiza_invitan(p.dia, azar)
    assert s.st.invitacion["como"] == "persona" and not s.por_contestar()      # en persona: aún no te lo ha dicho nadie
    s.st.invitacion = None
    s._quiza_invitan(p.dia, type("A", (Siempre,), {"n": 0, "random": lambda self: (setattr(self, "n", self.n + 1), 0.0 if self.n == 1 else 0.99)[1]})(0))
    inv = s.st.invitacion
    assert inv["como"] == "movil" and inv["banda"] in robot.dicho()
    pets = [x for x in p.sis.por_contestar.pendientes() if x.clave.startswith("banda_ajena")]
    assert len(pets) == 1 and isinstance(pets[0], por_contestar.Peticion) and inv["banda"] in pets[0].texto
    t = pets[0].aceptar[1]()
    assert s.st.prueba["banda"] == inv["banda"] and s.st.invitacion is None and "prueba" in t.lower()
    assert p.gps


def test_en_persona_se_deja_para_luego_y_caduca_avisando(robot):
    p = _partida(robot)
    s = p.sis.banda_ajena
    s.st.invitacion = {"banda": BANDA, "hasta": p.dia + 2, "como": "persona", "dicha": False}
    bar = next(l for l in p.mundo.lugares.values() if l.tipo == "bar")
    p.eventos.emitir("entra_lugar", lugar=bar.id, tipo="bar")
    m = robot.app.pila[-1]
    assert isinstance(m, Menu) and BANDA in m.titulo and [texto(o) for o in m.opciones] == ["Aceptar", "Dejarlo para luego", "Rechazar"]
    elegir(robot, "Dejarlo para luego")
    assert s.st.invitacion and s.por_contestar()
    s._al_dia(p.dia + 3, Siempre(0.99))
    assert s.st.invitacion is None and "dejado de esperar" in robot.dicho()


def test_rechazar_no_tiene_castigo_y_no_vuelven_a_llamar_en_un_tiempo(robot):
    p = _partida(robot)
    s = p.sis.banda_ajena
    rep = p.rep_banda(BANDA)
    s.st.invitacion = {"banda": BANDA, "hasta": p.dia + 2, "como": "movil", "dicha": True}
    s.rechazar()
    assert p.rep_banda(BANDA) == rep and s.st.rechazadas[BANDA] > p.dia and not s.motivo_presentarte(BANDA)


def test_presentarte_desde_el_movil_y_en_el_cuartel_con_la_prueba_jugada(robot):
    p = _partida(robot)
    s = p.sis.banda_ajena
    menus_extra.territorios(p)
    elegir(robot, "Entrar en una banda que ya existe")
    elegir(robot, BANDA, contiene=True)
    elegir(robot, "Marcar en el GPS su cuartel")
    al_juego(robot)
    c = _ir(robot, p, s.cuartel(BANDA))
    ops = s.opciones_lugar(c)
    assert [texto(o) for o in ops] == [f"Preguntar por {BANDA}"]
    ops[0].accion()
    elegir(robot, "Presentarte a")
    assert s.st.prueba["banda"] == BANDA
    elegir(robot, "Hacer la prueba")
    assert p.mision and p.mision["def"]["banda_ajena"]["que"] == "prueba" and robot.app.pila[-1] is p
    antes = p.j.dinero
    _acabar(robot, p)
    assert s.st.banda == BANDA and s.rango()["id"] == "recadero" and p.j.dinero > antes
    assert p.rep_banda(BANDA) >= 40 and all(p.rep_banda(e) < 0 for e in s.perfil(BANDA)["enemigas"])
    assert p.pb_barrios(BANDA), "la banda tiene barrio"
    assert len(s.st.gente) == D.AJ.entero("companeros")


def test_la_prueba_fallada_se_repite_otro_dia(robot):
    p = _partida(robot)
    s = p.sis.banda_ajena
    _ir(robot, p, s.cuartel(BANDA))
    s.presentarte(BANDA)
    assert E.empezar_prueba(s)
    _dejar(robot, p)
    assert s.st.prueba["desde"] == -1, "con el menú delante aún se puede reintentar"
    elegir(robot, "Dejar", contiene=True)
    robot.frames(3)
    assert s.st.prueba["desde"] == p.dia + 1 and not s.st.banda
    assert E.empezar_prueba(s) is None
    p.dia += 1
    assert E.empezar_prueba(s)


def test_quien_no_puede_entrar_y_por_que(robot):
    p = _partida(robot)
    s = p.sis.banda_ajena
    assert not s.motivo_presentarte(BANDA)
    p.cambiar_rep_banda(BANDA, -60, hablar=False)
    assert "jurada" in s.motivo(BANDA)
    p.j.rep_bandas.clear()
    p.cfg["oficio_policia"] = True
    p.j.policia["alta"] = True
    assert "agente" in s.motivo(BANDA)
    p.j.policia["alta"] = False
    p.j.stats.update({"vehiculos_robados": 0, "enemigos": 0})
    s.st.escapes = 0
    assert "Piden más" in s.motivo_presentarte(BANDA)


def test_no_choca_con_las_historias_ni_con_tu_otra_vida(robot):
    p = _partida(robot)
    s = p.sis.banda_ajena
    primera = next(m["id"] for m in p.datos["misiones"] if m.get("historia") == "base" and not m.get("tutorial"))
    p.completadas.append(primera)
    assert "historia a medias" in s.motivo("Los Calaveras") and not s.motivo(BANDA)
    p.completadas += [m["id"] for m in p.datos["misiones"]]
    assert not s.motivo("Los Calaveras")
    p.vp_otros = [{"id": "x", "nombre": "Bea", "jugador": {"banda_nombre": BANDA, "territorios": [], "nombre": "Bea"}}]
    assert "otra vida" in s.motivo(BANDA)
    p.vp_otros = []
    _dentro(robot, p)
    p.vp_otros = [{"id": "x", "nombre": "Bea", "jugador": {"banda_nombre": BANDA, "territorios": [], "nombre": "Bea"}}]
    rep = p.rep_banda(BANDA)
    s._al_dia(p.dia + 1, Siempre(0.99))
    assert not s.st.banda and p.rep_banda(BANDA) == rep and not p.j.represalias


@pytest.mark.parametrize("banda,mapa", [("Los Culebras", "san_damian"), ("Los del Horno", "rocaviva"), ("Familia Varrone", "new_calder")])
def test_las_bandas_de_los_mods_tienen_su_cuartel_en_su_sitio(robot, banda, mapa):
    p = _partida(robot)
    s = p.sis.banda_ajena
    c = s.cuartel(banda)
    assert c.mapa == mapa and s.cuartel(banda) is c
    assert {G.epoca_banda(e) for e in s.perfil(banda)["enemigas"]} == {G.epoca_banda(banda)}
    m = p.mapas[mapa]
    assert m.barrio(c.x, c.y)["id"] in {b["id"] for x, b in p.pb_barrios(banda) if x is m}


# ====================================================================== los encargos
@pytest.mark.parametrize("ident", [e["id"] for e in D.ENCARGOS])
def test_cada_encargo_se_monta_y_se_juega(robot, ident):
    p = _partida(robot)
    s = _dentro(robot, p, rango="mano_derecha")
    e = D.de(D.ENCARGOS, ident)
    assert E.empezar(s, e)
    pasos = p.mision["def"]["pasos"]
    assert all("{" not in q["texto"] and q["texto"] not in ("ida", "vuelta") for q in pasos), pasos
    assert all(q["lugar"] in p.lugares for q in pasos if "lugar" in q) and all(x in p.lugares for q in pasos for x in q.get("puntos", []))
    for _ in pasos[1:]:                                          # cada paso arranca de verdad
        robot.frames(10)
        assert p.mision
        p._siguiente_paso()
    robot.frames(10)
    if p.mision:
        antes, puntos = p.j.dinero, s.st.puntos
        _acabar(robot, p)
        assert p.j.dinero == antes + E.pago(s, e)[2] and s.st.puntos > puntos and s.st.cumplidos == 1
        assert ident not in [x["id"] for x in E.ofertas(s)]


def test_el_ajuste_se_gana_peleando(robot):
    p = _partida(robot, invulnerable=True)
    s = _dentro(robot, p, rango="veterano")
    respeto = s.st.respeto
    E.empezar(s, D.de(D.ENCARGOS, "ajuste"))
    l = p.lugares[p.mision["def"]["pasos"][0]["lugar"]]
    _ir(robot, p, l)
    robot.frames(20)
    assert p.mision["enemigos"]
    for x in list(p.mision["enemigos"]):
        p.danar_persona(x, 999)
    robot.frames(10)
    assert p.mision["paso"] == 1 and s.st.traiciones == 0
    _ir(robot, p, p.lugares[p.mision["def"]["pasos"][1]["lugar"]])
    robot.frames(10)
    assert p.mision is None and s.st.cumplidos == 1 and s.st.respeto > respeto


def test_con_un_companero_te_acompana_reparte_y_coge_lealtad(robot):
    p = _partida(robot)
    s = _dentro(robot, p)
    menus_extra.territorios(p)
    elegir(robot, "La banda en la que estás")
    elegir(robot, "Encargos de hoy")
    m = robot.app.pila[-1]
    assert len(m.opciones) == D.AJ.entero("ofertas_dia") + 1
    c = s.st.gente[0]
    lealtad = c["lealtad"]
    robot.tecla(pygame.K_RETURN)
    elegir(robot, "Con " + c["n"])
    aliados = [a for a in p.personas if a.tipo == "aliado"]
    assert [a.nombre for a in aliados] == [c["n"]] and c["n"] in robot.dicho()
    assert p.a_dict()["jugador"]["guardaespaldas"] == 0, "no se queda contigo al guardar"
    _acabar(robot, p)
    assert c["lealtad"] > lealtad and not [a for a in p.personas if a.tipo == "aliado"]


def test_dejar_un_encargo_a_medias_quita_respeto_solo_al_dejarlo(robot):
    p = _partida(robot)
    s = _dentro(robot, p)
    respeto = s.st.respeto
    E.empezar(s, E.ofertas(s)[0])
    _dejar(robot, p)
    assert s.st.respeto == respeto
    elegir(robot, "Reintentar", contiene=True)
    robot.frames(3)
    assert p.mision and p.sis.banda_ajena.st.respeto == respeto
    _dejar(robot, p)
    elegir(robot, "Dejar", contiene=True)
    robot.frames(3)
    assert s.st.respeto == respeto - D.AJ("fallo_respeto") and s.st.fallados == 1


def test_el_tope_de_encargos_del_dia(robot):
    p = _partida(robot)
    s = _dentro(robot, p)
    for _ in range(D.AJ.entero("encargos_dia")):
        assert E.empezar(s, E.ofertas(s)[0])
        _acabar(robot, p)
    assert E.empezar(s, D.ENCARGOS[0]) is None and "Mañana" in E.motivo(s)
    p.dia += 1
    assert not E.motivo(s)


# ====================================================================== el rango, el respeto y la calle
@pytest.mark.parametrize("genero,nombre", [("h", "encargado de barrio"), ("m", "encargada de barrio")])
def test_se_sube_de_rango_con_su_nombre_en_los_dos_generos(robot, genero, nombre):
    p = _partida(robot)
    p.j.genero = genero
    s = _dentro(robot, p)
    s.sumar(115, 40)
    assert s.rango()["id"] == "encargado" and s.rango_txt() == nombre and nombre in robot.dicho()


def test_el_ritmo_cambia_lo_que_se_gana_se_pierde_y_los_plazos(robot):
    p = _partida(robot)
    s = _dentro(robot, p)
    salen = {}
    for r in ("suave", "normal", "exigente"):
        p.cfg["banda_ajena_ritmo"] = r
        s.st.rango, s.st.puntos, s.st.respeto = "recadero", 0.0, 40.0
        s.sumar(5, 0)
        s.sumar(0, -10)
        salen[r] = (s.st.puntos, 40 - s.st.respeto, s.plazo("aviso_dias"))
    assert salen["suave"][0] > salen["normal"][0] > salen["exigente"][0]
    assert salen["suave"][1] < salen["normal"][1] < salen["exigente"][1]
    assert salen["suave"][2] > salen["normal"][2] > salen["exigente"][2]


def test_con_poco_respeto_se_avisa_antes_de_echarte_y_se_puede_recuperar(robot):
    p = _partida(robot)
    s = _dentro(robot, p)
    s.st.respeto = 5.0
    s._al_dia(p.dia + 1, Siempre(0.99))
    assert s.st.banda and s.st.aviso > p.dia and "te echarán" in robot.dicho()
    s.sumar(0, 30)
    assert s.st.aviso == -1
    s.st.respeto = 5.0
    s._al_dia(p.dia + 2, Siempre(0.99))
    fin = s.st.aviso
    s.st.ultimo = fin
    s._al_dia(fin, Siempre(0.99))
    assert s.st.banda
    s._al_dia(fin + 1, Siempre(0.99))
    assert not s.st.banda and s.motivo(BANDA)


def test_tumbar_a_uno_de_los_tuyos_se_avisa_y_a_la_segunda_te_echan(robot):
    p = _partida(robot)
    s = _dentro(robot, p)
    for k in (1, 2):
        e = p.mandar_enemigos("pandillero", 1, banda=BANDA, tag="evento")[0]
        e.agresor = False
        if e not in p.personas:
            p.personas.append(e)
        p.danar_persona(e, 999)
        assert bool(s.st.banda) == (k == 1), k
    assert p.j.represalias and p.j.represalias[-1]["lugar"] == BANDA


def test_su_barrio_no_se_conquista_y_la_patrulla_tarda_mas(robot):
    p = _partida(robot)
    s = _dentro(robot, p, rango="veterano")
    m, b = p.pb_barrios(BANDA)[0]
    p.app.voz.registro.clear()
    p.empezar_conquista(b)
    assert not p.mision and "la banda en la que estás" in robot.dicho()
    assert BANDA not in p.bandas_para_pelea()
    l = next(x for x in m.lugares.values() if "xy" not in x.d and m.barrio(x.x, x.y)["id"] == b["id"])
    _ir(robot, p, l)
    p.t_policia = 0.0
    p.eventos.emitir("sube_busqueda", estrellas=1)
    assert p.t_policia == D.num(s.rango(), "retraso")
    p.j.amenaza = {"territorio": "centro", "banda": BANDA, "dia": p.dia}
    robot.frames(2)
    assert p.j.amenaza is None and "se retira" in robot.dicho()


def test_los_esquinazos_cuentan_y_las_detenciones_no(robot):
    p = _partida(robot)
    s = p.sis.banda_ajena
    n = s.st.escapes
    p.eventos.emitir("sube_busqueda", estrellas=2)
    p.eventos.emitir("pierde_busqueda")
    assert s.st.escapes == n + 1
    p.eventos.emitir("sube_busqueda", estrellas=3)
    p.eventos.emitir("pierde_busqueda")
    p.eventos.emitir("detenido")
    assert s.st.escapes == n + 1


def test_las_cuentas_con_la_banda(robot):
    p = _partida(robot)
    s = _dentro(robot, p)
    p.hon_negro(5000)
    s._al_dia(p.dia + 1, Siempre(0.99))
    assert s.st.deuda == 1000 and "1000 euros" in robot.dicho()          # el cuarenta por ciento del rango, a la mitad por ser de fuera
    s._al_dia(p.dia + 2, Siempre(0.99))
    assert s.st.deuda == 1000, "no se cuenta dos veces"
    respeto, dinero = s.st.respeto, p.j.dinero
    s.entregar()
    assert p.j.dinero == dinero - 1000 and s.st.deuda == 0 and s.st.respeto > respeto


# ====================================================================== los compañeros
def test_charlar_ronda_y_apuros(robot):
    p = _partida(robot)
    s = _dentro(robot, p)
    c = s.st.gente[0]
    c["lealtad"], c["c"] = 50, "bromista"
    s.charlar(c)
    a = c["lealtad"]
    assert a > 50
    assert "Mañana" in s.charlar(c) and c["lealtad"] == a
    s.ronda()
    assert c["lealtad"] > a and s.st.ronda == p.dia
    c["apuro"] = "madre"
    b, dinero = c["lealtad"], p.j.dinero
    s.ayudar(c)
    assert c["lealtad"] > b and p.j.dinero == dinero - 400 and not c["apuro"]


def test_llamar_a_los_tuyos_segun_el_rango_y_se_van_solos(robot):
    p = _partida(robot)
    s = _dentro(robot, p)
    assert "Con tu rango" in s.refuerzos_motivo()
    s.st.rango = "veterano"
    s.llamar()
    assert sum(1 for a in p.personas if a.tipo == "aliado") == 2
    p.reloj += 121
    robot.frames(2)
    assert not [a for a in p.personas if a.tipo == "aliado"] and s.refuerzos_motivo()


# ====================================================================== irte
@pytest.mark.parametrize("pagando", [True, False])
def test_irte_dice_antes_lo_que_pasa(robot, pagando):
    p = _partida(robot)
    s = _dentro(robot, p)
    rep, dinero = p.rep_banda(BANDA), p.j.dinero
    menus_extra.territorios(p)
    elegir(robot, "La banda en la que estás")
    elegir(robot, "Irte de la banda")
    elegir(robot, "Irte en paz" if pagando else "Irte sin pagar")
    m = robot.app.pila[-1]
    assert texto(m.opciones[0]) == "No, volver" and ("vendrán" in m.titulo) != pagando
    elegir(robot, "Sí")
    assert not s.st.banda and robot.app.pila[-1] is p and p.rep_banda(BANDA) < rep
    assert bool(p.j.represalias) != pagando and (p.j.dinero < dinero) == pagando
    assert s.st.historial[-1]["como"] == ("paz" if pagando else "fuga")


# ====================================================================== el golpe al jefe
def _listo(robot, p, banda=BANDA):
    s = _dentro(robot, p, banda, rango="encargado")
    for c in s.st.gente[:3]:
        c["lealtad"] = 80
    for c in s.st.gente[3:]:
        c["lealtad"] = 20
    return s


def test_el_golpe_pide_rango_y_leales_y_se_oye_la_probabilidad(robot):
    p = _partida(robot)
    s = _dentro(robot, p)
    assert "rango" in GO.motivo(s)
    s.st.rango = "encargado"
    for c in s.st.gente:
        c["lealtad"] = 10
    assert "leales" in GO.motivo(s)
    s = _listo(robot, p)
    antes = GO.probabilidad(s)
    menus_extra.territorios(p)
    elegir(robot, "La banda en la que estás")
    elegir(robot, "El golpe al jefe")
    m = robot.app.pila[-1]
    assert f"{antes} por ciento" in texto(m.opciones[0])
    elegir(robot, "Esconder armas cerca")
    assert abs(GO.probabilidad(s) - antes - 11) <= 1 and s.st.golpe["sospecha"] == 10
    assert any(texto(o) == "Esconder armas cerca: hecho" for o in m.opciones)
    elegir(robot, "Vigilar la rutina del jefe")
    assert p.mision["def"]["banda_ajena"]["que"] == "rutina"
    _acabar(robot, p)
    assert "rutina" in s.st.golpe["hechos"] and GO.probabilidad(s) == antes + 25


def test_la_sospecha_avisa_antes_de_descubrirte(robot):
    p = _partida(robot)
    s = _listo(robot, p)
    assert not GO.sospecha(s, 200) and s.st.banda and s.st.golpe["avisado"]
    assert GO.sospecha(s, 50) and not s.st.banda and "lo sabe" in robot.dicho()


def test_ganar_la_votacion_sin_banda_propia_la_hace_tuya(robot):
    p = _partida(robot)
    s = _listo(robot, p)
    barrios = {b["id"] for _m, b in p.pb_barrios(BANDA)}
    leales = {c["n"] for c in s.leales()}
    assert not p.j.banda_nombre and barrios
    menus_extra.territorios(p)
    elegir(robot, "La banda en la que estás")
    elegir(robot, "El golpe al jefe")
    elegir(robot, "Qué pasa si sale")
    assert "pasa a ser tu banda propia" in robot.dicho()
    al_juego(robot)
    GO.votar(s, Siempre(0.0))
    assert not s.st.banda and p.j.banda_nombre == BANDA and barrios <= set(p.j.territorios)
    fichas = {f["n"] for f in p.banda_fichas()}
    assert p.j.banda == min(3, sistemas.cupo(p.j)) and p.j.banda >= 1 and fichas <= leales
    assert p.bp()["caja"] >= D.AJ("caja_tomada") and "tuya" in robot.dicho()
    assert BANDA not in G.nombres_bandas() and BANDA in G.nombres_bandas(G.TODAS)
    q = _cargar(robot, p)
    robot.frames(2)
    assert BANDA not in G.nombres_bandas() and q.j.banda_nombre == BANDA
    q.j.territorios, q.j.banda_nombre, q.j.banda = [], "", 0      # la disuelves: vuelven a la calle
    robot.frames(2)
    assert BANDA in G.nombres_bandas()


def test_la_banda_que_se_quedo_tu_otra_vida_no_anda_suelta_en_esta(robot):
    p = _partida(robot)
    jd = {"banda_nombre": "Los de Bea", "territorios": ["centro"], "bj_tomadas": [BANDA], "nombre": "Bea"}
    p.vp_otros = [{"id": "x", "nombre": "Bea", "jugador": jd}]
    robot.frames(2)
    assert BANDA not in G.nombres_bandas() and "otra vida" in p.sis.banda_ajena.motivo(BANDA)
    jd["banda_nombre"], jd["territorios"] = "", []
    robot.frames(2)
    assert BANDA in G.nombres_bandas()


def test_ganar_con_banda_propia_la_une_a_la_tuya(robot):
    p = _partida(robot)
    p.j.territorios.append("centro")
    p.j.banda_nombre = "Los Míos"
    p.bp()["caja"] = 100
    s = _listo(robot, p)
    assert "Los Míos, sigue siendo tuya" in robot.dicho()
    assert "se une a tu banda, Los Míos" in GO.regla_txt(s)
    GO.votar(s, Siempre(0.0))
    assert p.j.banda_nombre == "Los Míos" and "centro" in p.j.territorios and len(p.j.territorios) >= 2
    assert p.bp()["caja"] == 100 + D.AJ("caja_tomada") and p.j.banda <= sistemas.cupo(p.j)


def test_una_banda_de_muchos_barrios_reparte_los_que_sobran(robot):
    p = _partida(robot)
    s = _listo(robot, p, "Los Culebras")
    todos = {b["id"] for _m, b in p.pb_barrios("Los Culebras")}
    assert len(todos) > D.AJ("barrios_max")
    GO.votar(s, Siempre(0.0))
    mios = todos & set(p.j.territorios)
    assert len(mios) == D.AJ("barrios_max")
    assert all(p.j.barrios_banda[x] not in ("Los Culebras", "") for x in todos - mios)


@pytest.mark.parametrize("como", ["votar", "pelear"])
def test_perder_el_golpe_te_echa_y_no_bloquea_nada(robot, como):
    p = _partida(robot)
    s = _listo(robot, p)
    if como == "votar":
        GO.votar(s, Siempre(0.999))
    else:
        GO.pelear(s)
        assert len([a for a in p.personas if a.tipo == "aliado"]) == 3
        _dejar(robot, p)
        assert s.st.banda
        elegir(robot, "Dejar", contiene=True)
        robot.frames(3)
    assert not s.st.banda and not p.mision and p.j.represalias and robot.app.pila[-1] is p
    assert not [a for a in p.personas if a.tipo == "aliado"]
    otra = next(b for b in ("Los Cuervos", "Los Tiburones") if not s.motivo(b))
    _dentro(robot, p, otra)
    assert s.st.banda == otra


def test_a_las_bravas_se_gana_peleando(robot):
    p = _partida(robot, invulnerable=True)
    s = _listo(robot, p)
    GO.pelear(s)
    robot.frames(5)
    assert len(p.mision["enemigos"]) == GO.guardias(s) + 1
    for e in list(p.mision["enemigos"]):
        p.danar_persona(e, 9999)
    robot.frames(10)
    assert p.j.banda_nombre == BANDA and not s.st.banda and s.st.tomadas == [BANDA]


# ====================================================================== las opciones, en línea y las partidas
def test_la_opcion_en_cada_grado(robot):
    p = _partida(robot)
    s = p.sis.banda_ajena
    r = cambiar_opcion(robot, "banda_ajena", deshacer=False)
    assert r.antes == "invitaciones" and r.despues == "presentarte"
    al_juego(robot)
    s._quiza_invitan(p.dia, Siempre(0.0))
    assert s.st.invitacion is None and not s.motivo_presentarte(BANDA)
    assert cambiar_opcion(robot, "banda_ajena_ritmo").antes == "normal"
    al_juego(robot)
    _dentro(robot, p)
    p.cfg["banda_ajena"] = "no"
    respeto = s.st.respeto
    s.st.ultimo = -50
    s._al_dia(p.dia + 1, Siempre(0.0))
    assert s.st.banda == BANDA and s.st.respeto == respeto       # en pausa: ni baja ni te echan
    assert "en pausa" in texto(s.opciones_territorios()[0]) and not s.opciones_lugar(s.cuartel(BANDA))
    s.st.banda = ""
    assert s.opciones_territorios() == []


def test_con_amigos_y_en_un_servidor_se_dice(robot, monkeypatch):
    p = _partida(robot)
    s = p.sis.banda_ajena
    monkeypatch.setattr(p, "online_activo", lambda: True)
    assert not s.activo() and "amigos" in s.motivo(BANDA)
    s.opciones_territorios()[0].accion()
    assert "Jugando con amigos" in robot.dicho()
    monkeypatch.setattr(p, "online_activo", lambda: False)
    p.en_servidor = True
    assert not s.activo() and "servidor en línea" in s.motivo(BANDA)
    p.en_servidor = False


def test_guardar_cargar_y_una_partida_antigua(robot):
    p = _partida(robot)
    s = _dentro(robot, p, rango="veterano")
    gente = [dict(c) for c in s.st.gente]
    q = _cargar(robot, p)
    t = q.sis.banda_ajena
    assert t.st.banda == BANDA and t.rango()["id"] == "veterano" and t.st.gente == gente and BANDA in t.estado_txt()
    d = json.loads(json.dumps(q.a_dict()))
    for k in [k for k in d["jugador"] if k.startswith("bj_")]:
        del d["jugador"][k]
    from juego.partida import Partida
    robot.app.pila.remove(q)
    v = Partida(robot.app, d)
    robot.app.pila.append(v)
    robot.frames(2)
    v.sis.banda_ajena._al_dia(v.dia + 1, Siempre(0.99))
    assert v.sis.banda_ajena.st.banda == "" and v.sis.banda_ajena.bandas()


def test_sin_el_archivo_de_datos_vale_lo_de_serie_y_un_mod_lo_cambia(datos_de_serie):
    D.configurar({})
    assert [r["id"] for r in D.RANGOS] == ["recadero", "miembro", "veterano", "encargado", "mano_derecha"]
    D.configurar({"banda_ajena_rangos": [{"id": "dos", "nombre": "dos", "puntos": 9}, {"id": "uno", "nombre": "uno", "puntos": 0}]})
    assert [r["id"] for r in D.RANGOS] == ["uno", "dos"] and D.ENCARGOS


def test_todos_los_menus_se_recorren(robot):
    """Cada opción tiene su texto y su ayuda, sin huecos sin rellenar."""
    p = _partida(robot)
    s = _listo(robot, p)
    s.st.gente[0]["apuro"], s.st.deuda, s.st.deuda_dia = "madre", 200, p.dia
    from juego import banda_ajena_menus as M
    for abrir in (M.menu_banda, M.menu_encargos, M.menu_companeros, M.menu_rangos, M.menu_golpe, M.menu_irse):
        abrir(s)
        m = robot.app.pila[-1]
        for o in m.opciones:
            assert texto(o) and o.ayuda and "{" not in texto(o) + o.ayuda, (abrir.__name__, texto(o))
        assert texto(m.opciones[-1]) == "Volver"
        al_juego(robot)
    s.irse(True)
    M.menu_elegir(s)
    for o in robot.app.pila[-1].opciones:
        assert texto(o) and o.ayuda and "{" not in texto(o) + o.ayuda
