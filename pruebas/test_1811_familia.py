"""Más de la familia (1.8.11): la niñera fija, los nietos, los abuelos que cuidan, cuántos hijos como mucho, los ratos extra, con qué
te quedas al heredar y los protagonistas con los dos padres vivos."""
import json
import os

import pygame
import pytest

from ayudas import elegir, partida, texto
from juego import familia as F, familia_prota, menus_familia, ninera_fija, nietos, padre_vivo, rutas, voces
from juego.entidades import Jugador
from juego.menus_iglesia import Ceremonia


def _casa(robot, pid="lucia", **cfg):
    p = partida(robot, dinero=5000, pareja_familiar=True, tener_hijos=True, **cfg)
    casa = p.lugares["casa_abuela"]
    if casa.id not in p.j.propiedades:
        p.j.propiedades.append(casa.id)
    p.teletransportar(casa.x, casa.y)
    if pid:
        p.j.pareja = p.j.convive = pid
        p.j.convive_casa = casa.id
        p.relacion(pid).update(estado="pareja", afinidad=70, ultimo=p.dia)
    p.reloj = 12 * 60.0
    for s in (p.sis.ninera_fija, p.sis.nietos, p.sis.abuelos, p.sis.herencia):
        s.azar.seed(5)
    return p


def _lunes(p):
    from juego import encuentros
    while encuentros.dia_semana(p, p.dia) != 0:
        p.dia += 1


def _adulta(p, nombre="Lucía", sexo="m", pareja="convive"):
    h = p.fam_nacer(nombre, sexo=sexo, via="parto", pareja=p.j.pareja)
    h["edad"], h["edad_dia"] = sum(p._fam_duracion(e) for e in F.ETAPAS[:-1]) + 1, p.dia
    h["etapa"], h["carino"] = "adulto", 60
    h["vida"] = {"ocupacion": "oficio", "pareja": pareja, "pareja_nombre": "Iván", "problema": "", "noticias": []}
    return h


def _nieto(p, h, visto=True):
    p.sis.nietos.anunciar(h)
    n = p.sis.nietos.nacer(h)
    n["visto"] = visto
    return n


def _escena(robot, tope=80):
    for _ in range(tope):
        c = robot.app.pila[-1]
        if not isinstance(c, Ceremonia):
            return
        c.t = 0.0
        robot.frames(1)
    raise AssertionError("la escena no acaba")


def _textos(robot):
    return [texto(o) for o in robot.app.pila[-1].opciones]


def _sin_marcas(*frases):
    for t in frases:
        assert t and "{" not in t and "|" not in t, t


# ====================================================================== cuántos hijos
def test_el_tope_de_hijos_se_elige_y_la_ficha_dice_por_que_no(robot):
    p = _casa(robot, hijos_max="2")
    p.fam_nacer("Leo", "h", via="adopcion", edad=1)
    assert not menus_familia.familia_tope.motivo(p, 4)
    p.fam_nacer("Alba", "m", via="adopcion", edad=3)
    motivo = menus_familia.familia_tope.motivo(p, 4)
    assert "2" in motivo and "Opciones" in motivo and p.fam_motivo_no(p.persona_social("lucia")) == motivo
    ops = menus_familia.opciones_ficha(p, p.persona_social("lucia"), lambda: None)
    op = next(o for o in ops if "otro hijo" in texto(o))
    op.accion()
    assert motivo in robot.dicho()
    for valor, tope in (("datos", 4), ("sin", None), ("8", 8)):
        p.cfg["hijos_max"] = valor
        assert menus_familia.familia_tope.maximo(p, 4) == tope and p.fam_motivo_no(p.persona_social("lucia")) != motivo


def test_los_ratos_extra_salen_en_casa_y_se_pueden_quitar(robot):
    p = _casa(robot)
    nina = p.fam_nacer("Alba", "m", via="adopcion", edad=9)
    extra = {m["id"] for m in F.MOMENTOS if m.get("extra")}
    assert len(extra) >= 8 and {e for m in F.MOMENTOS if m.get("extra") for e in m["etapas"]} == {"bebe", "nino", "adolescente"}

    def ids():
        return {(x[0] if isinstance(x, (tuple, list)) else x)["id"] for x in p.fam_momentos(nina, en_casa=True)}
    assert "cabana" in ids() and "practicas" not in ids()
    p.cfg["momentos_hijos"] = "basicos"
    assert not ids() & extra and ids()


# ====================================================================== la niñera fija
def _contratada(p, ident="elvira", jornada="completa"):
    f = p.sis.ninera_fija
    x = f.persona(ident)
    _sin_marcas(f.contratar(x, jornada))
    return f, x


def test_la_ninera_fija_viene_cuida_lleva_al_colegio_y_cobra_sola(robot):
    p = _casa(robot)
    nina = p.fam_nacer("Alba", "m", via="adopcion", edad=9)
    _lunes(p)
    f, x = _contratada(p)
    x = dict(x)
    nina["cuidado"] = 40
    p.dia += 1
    ninera_fija.GENTE[[g["id"] for g in ninera_fija.GENTE].index("elvira")]["falla_pct"] = 0
    f._al_dia(p.dia)
    assert f.cubre(nina) == "entera" and p.sis.ninera.cuida_hoy(nina) == "fija"
    assert nina["cuidado"] > 40 and nina["hoy"]["colegio"] == p.dia and nina["hoy"]["recoger"] == p.dia
    assert f.st().contrato["debe"] == x["sueldo"]
    dinero, banco = p.j.dinero, p.j.banco
    f.st().contrato["prox"] = p.dia + 1
    p.dia += 1
    f._al_dia(p.dia)
    assert dinero + banco - p.j.dinero - p.j.banco == x["sueldo"] and f.st().contrato["impago"] == -1
    ninera_fija.configurar(p.datos)


def test_sin_cobrar_no_viene_la_pareja_se_enfada_se_despide_y_lo_reclama(robot):
    p = _casa(robot)
    nina = p.fam_nacer("Alba", "m", via="adopcion", edad=9)
    nina["carino"] = 60
    _lunes(p)
    f, x = _contratada(p)
    c = f.st().contrato
    c.update(debe=300, prox=p.dia + 1, desde=p.dia - 30)
    p.j.dinero = p.j.banco = 0
    p.dia += 1
    f._al_dia(p.dia)
    assert c["impago"] == p.dia and "no te llega" in robot.dicho().lower()
    antes = p.relacion("lucia")["afinidad"]
    p.dia += 1
    f._al_dia(p.dia)
    assert f.cubre(nina) == "" and p.sis.ninera.cuida_hoy(nina) != "fija"
    assert p.relacion("lucia")["afinidad"] < antes
    p.dia += x["paciencia"]
    f._al_dia(p.dia)
    assert not f.st().contrato and f.st().deudas["elvira"]["euros"] >= 300 and nina["carino"] < 60
    assert f.motivo_no() and "Elvira" in f.motivo_no()            # nadie más quiere venir
    p.j.ciudadania = 50
    p.dia += 10
    f._al_dia(p.dia)
    assert not f.st().deudas and p.j.dinero + p.j.banco < 0 and p.j.ciudadania < 50


def test_con_tranquila_espera_y_al_pagar_vuelve_y_con_no_no_hay(robot):
    p = _casa(robot, ninera_fija="tranquila")
    p.fam_nacer("Alba", "m", via="adopcion", edad=9)
    _lunes(p)
    f, x = _contratada(p)
    f.st().contrato.update(debe=100, impago=p.dia)
    for _ in range(5):
        p.dia += 1
        f._al_dia(p.dia)
    assert f.st().contrato
    hecho, t = f.pagar()
    assert hecho and f.st().contrato["impago"] == -1
    _sin_marcas(t)
    p.cfg["ninera_fija"] = "no"
    f._al_dia(p.dia)
    assert not f.activa() and f.opciones_familia(lambda: None) == []


def test_la_ninera_se_contrata_por_el_menu_y_pide_una_subida(robot):
    p = _casa(robot)
    p.fam_nacer("Alba", "m", via="adopcion", edad=9)
    menus_familia.menu_familia(p)
    elegir(robot, "Contratar a una niñera fija")
    robot.app.pila[-1].opciones[0].accion()
    robot.app.pila[-1].opciones[1].accion()
    f = p.sis.ninera_fija
    c = f.st().contrato
    assert c and c["jornada"] == "completa" and f.persona()["nombre"] in " ".join(_textos(robot))
    f.st().peticion = {"uid": "subida.1", "euros": 10, "dia": p.dia}
    sueldo = c["sueldo"]
    assert f.abrir_peticion("subida.1") and not f.abrir_peticion("otra")
    elegir(robot, "Dejarlo en la mitad")
    assert c["sueldo"] == sueldo + 5 and not f.st().peticion


# ====================================================================== los nietos
@pytest.mark.parametrize("sexo", ["h", "m"])
def test_un_hijo_con_pareja_espera_un_bebe_nace_y_se_le_conoce(robot, sexo):
    p = _casa(robot)
    h = _adulta(p, sexo=sexo)
    s = p.sis.nietos
    assert s.puede_tener(h)
    for otra in ("sin_pareja", "conociendo", "pareja"):
        h["vida"]["pareja"] = otra
        assert not s.puede_tener(h)
    h["vida"]["pareja"] = "boda"
    s.azar.random = lambda: 0.0
    s._al_dia(p.dia)
    espera = s.st().espera[str(h["id"])]
    assert "Iván" in robot.dicho() and not s.lista()
    p.dia = espera["dia"]
    s._al_dia(p.dia)
    (n,) = s.lista(h)
    assert not n["visto"] and n["nombre"] in robot.dicho() and [x.clave for x in s.por_contestar()] == ["nieto:" + n["id"]]
    carino = n["carino"]
    s.conocer(n)
    _escena(robot)
    elegir(robot, "Una manta")
    _escena(robot)
    assert n["visto"] and n["carino"] > carino and not s.por_contestar()
    menus_familia.menu_familia(p)
    assert any(n["nombre"] in t and "Tus nietos" in t for t in _textos(robot))
    assert any(n["nombre"] in t for t in p.sis.historia_mas.arbol())


def test_te_piden_cuidarlos_aceptar_bien_mal_menos_y_negarse(robot):
    p = _casa(robot, pid="")
    h = _adulta(p)
    n = _nieto(p, h)
    s = p.sis.nietos
    _sin_marcas(s.pedir(h, nietos.tiempo("noche")))
    menus_familia.menu_familia(p)
    elegir(robot, "te pide que cuides", contiene=True)
    assert any("Solo unas horas" in t for t in _textos(robot))
    elegir(robot, "Claro que sí")
    assert s.contigo(n) and not s.st().peticion
    antes = h["carino"]
    r = next(r for r, no in s.ratos(n) if not no)
    _sin_marcas(s.pasar_rato(n, r))
    assert [no for x, no in s.ratos(n) if x is r][0]             # una vez al día
    p.dia += 2
    s._al_tiempo(1)
    assert not s.contigo() and h["carino"] > antes
    # sin hacerles caso, se nota y tarda en fiarse
    s.pedir(h, nietos.tiempo("dia"))
    s.aceptar()
    antes = h["carino"], n["carino"]
    _sin_marcas(s.devolver())
    assert h["carino"] < antes[0] and n["carino"] < antes[1] and s._escarmentado(h)
    assert s.pedir_verlos(h, nietos.tiempo("horas"))[0] is False
    # menos tiempo
    s.st().mal = {}
    s.pedir(h, nietos.tiempo("finde"))
    s.azar.random = lambda: 0.0
    _sin_marcas(s.menos(nietos.tiempo("horas")))
    assert s.st().contigo["tipo"] == "horas"
    s.st().contigo = {}
    # cada no seguido pesa más, y al final deja de pedirlo
    bajas = []
    for _ in range(3):
        s.pedir(h, nietos.tiempo("horas"))
        antes = h["carino"]
        _sin_marcas(s.negar())
        bajas.append(antes - h["carino"])
    assert 0 < bajas[0] < bajas[1] < bajas[2] and s._cansado(h)


def test_sin_contestar_sienta_peor_y_la_policia_se_los_lleva(robot):
    p = _casa(robot)
    h = _adulta(p)
    _nieto(p, h)
    s = p.sis.nietos
    s.pedir(h)
    antes = h["carino"]
    p.dia += 1
    s._dia_peticion()
    assert not s.st().peticion and antes - h["carino"] == nietos.AJ("sin_respuesta")
    s.pedir(h)
    s.aceptar()
    p.j.estrellas = 3
    antes = h["carino"]
    s._al_tiempo(1)
    assert not s.contigo() and antes - h["carino"] >= nietos.AJ("policia_hijo") and s._escarmentado(h)
    assert s.motivo_cuidar()


def test_los_cumpleanos_las_llamadas_y_las_salidas(robot):
    p = _casa(robot)
    h = _adulta(p)
    n = _nieto(p, h)
    s = p.sis.nietos
    n["cumple"], n["edad"] = 0, p._fam_duracion(F.ETAPAS[0]) + 0.1
    p.dia += 1
    s._dia_nieto(n)
    assert n["cumple_hoy"] == p.dia and "cumple" in robot.dicho() and s.por_contestar()
    antes = n["carino"]
    _sin_marcas(s.mandar_regalo(n, nietos._regalos("regalos_cumple")[0]))
    assert n["carino"] > antes and "cumple_hoy" not in n
    _sin_marcas(s.llamar(n))
    assert "ya habéis hablado" in s.llamar(n)
    n["cumple_hoy"] = p.dia
    antes = n["carino"]
    p.dia += 1
    s._dia_nieto(n)
    assert n["carino"] < antes                                   # se te olvidó
    n["cumple"] = -1
    s._dia_nieto(n)
    assert "cumple_hoy" not in n                                 # crecen deprisa: no hay fiesta cada día
    assert not s.motivo_salir([n])
    s.menu_nieto(n)
    elegir(robot, "Salir con")
    assert any("con " + n["nombre"] in t for t in _textos(robot))


def test_con_nietos_en_no_no_nacen_y_los_que_hay_quedan_en_pausa(robot):
    p = _casa(robot)
    h = _adulta(p)
    n = _nieto(p, h)
    s = p.sis.nietos
    p.cfg["nietos"] = "no"
    edad = n["edad"]
    for _ in range(5):
        p.dia += 1
        s._al_dia(p.dia)
    assert n["edad"] == edad and not s.opciones_familia(lambda: None) and not s.herederos() and not s.por_contestar() and not s.arbol()
    p.cfg["nietos"] = "normal"
    p.cfg["nietos_cuidar"] = "no"
    s.azar.random = lambda: 0.0
    s._dia_peticion()
    assert not s.st().peticion


def test_la_herencia_cuenta_con_los_nietos(robot):
    p = _casa(robot)
    h, otro = _adulta(p), _adulta(p, "Hugo", "h")
    n, m = _nieto(p, h), _nieto(p, otro)
    assert ("n:" + n["id"], n["nombre"]) in p.vs_herederos()
    lineas = p.vs_hacer_relevo("h:" + str(h["id"]), "Dani")
    dicho = " ".join(str(x) for x in lineas)
    assert p.j.nombre == "Lucía" and [x["nombre"] for x in p.fam_hijos()] == [n["nombre"]] and n["nombre"] in dicho
    assert p.fam_contigo(p.fam_hijos()[0]) and not p.sis.nietos.lista()
    assert any(x["nombre"] == m["nombre"] and familia_prota.rol_de(x) == "sobrino" for x in p.sis.familia_prota.miembros())


def test_un_nieto_mayor_de_edad_puede_seguir_la_historia(robot):
    p = _casa(robot)
    h = _adulta(p)
    n = _nieto(p, h)
    assert not p.sis.nietos.candidatos()
    n["edad"] = sum(p._fam_duracion(e) for e in F.ETAPAS[:-1]) + 1
    clave = "n:" + n["id"]
    assert clave in [c["clave"] for c in p.vs_candidatos()]
    p.vs_hacer_relevo(clave, "Dani")
    assert p.j.nombre == n["nombre"] and not p.fam_hijos()
    roles = {x["nombre"]: familia_prota.rol_de(x) for x in p.sis.familia_prota.miembros()}
    assert roles["Lucía"] == "progenitor" and n["nombre"] not in roles


# ====================================================================== los abuelos
def test_los_abuelos_se_quedan_con_tus_hijos_y_vuelven(robot):
    p = _casa(robot)
    nina = p.fam_nacer("Alba", "m", via="adopcion", edad=9)
    a = p.sis.abuelos
    (carmen,) = [x for x in a.gente() if x["nombre"] == "Carmen"]
    p.cfg["abuelos_cuidan"] = "siempre"
    si, t = a.pedir(carmen, nietos.tiempo("finde"))
    _sin_marcas(t)
    assert si and not p.fam_contigo(nina) and "con tu madre" in menus_familia._custodia_txt(p, nina)
    assert not a.ninos()
    nina["carino"] = 50
    p.dia += 2
    a._al_tiempo(1)
    robot.frames(60)
    assert p.fam_contigo(nina) and nina["carino"] > 50 and "Alba" in robot.dicho()
    si, t = a.pedir(carmen, nietos.tiempo("horas"))              # unas horas cubren el día, pero siguen en casa
    assert si and p.fam_contigo(nina) and p.sis.ninera.cuida_hoy(nina) == "abuelos"
    p.j.estrellas = 2
    assert not a.pedir(carmen, nietos.tiempo("horas"))[0]


def test_si_se_lo_pides_mucho_dicen_que_no_y_a_veces_se_ofrecen(robot):
    p = _casa(robot)
    p.fam_nacer("Alba", "m", via="adopcion", edad=9)
    a = p.sis.abuelos
    carmen = a.gente()[0]
    a.azar.random = lambda: 0.6
    a.st().veces = {carmen["clave"]: [p.dia] * 4}
    assert not a.pedir(carmen, nietos.tiempo("horas"))[0]
    _sin_marcas(a.ofrecer(carmen))
    assert a.abrir_peticion(a.st().oferta["uid"])
    elegir(robot, "Decirle que sí")
    assert a.st().con and not a.st().oferta
    p.cfg["abuelos_cuidan"] = "no"
    assert a.opciones_familia(lambda: None) == []


def test_quien_hereda_pide_a_su_madre_que_cuide_de_sus_hijos(robot):
    p = _casa(robot)
    h = _adulta(p)
    n = _nieto(p, h)
    p.vs_hacer_relevo("h:" + str(h["id"]), "Dani")
    a = p.sis.abuelos
    madre = [x for x in a.gente() if x["clave"] == "s:lucia"]
    assert madre and [x["nombre"] for x in a.ninos()] == [n["nombre"]]
    p.cfg["abuelos_cuidan"] = "siempre"
    assert a.pedir(madre[0], nietos.tiempo("noche"))[0] and not a.ninos()


# ====================================================================== con qué te quedas
def _con_todo(p):
    j = p.j
    j.banda, j.banda_gente, j.reputacion, j.ciudadania = 4, [{"n": "Chema"}], 60, 70
    j.territorios = ["barrio_viejo"]
    j.rep_bandas = {"Los Grúas": -40, "Las Ratas": 20}
    j.represalias = [{"cuando": 0, "lugar": "el banco", "n": 2}]
    p.relacion("marina").update(estado="conocida", afinidad=30)
    p.relacion("lucia")["parentesco"] = "progenitor"


def test_dejar_la_banda_la_fama_las_enemistades_y_los_contactos(robot):
    p = _casa(robot, pid="")
    _con_todo(p)
    s = p.sis.herencia                                             # herencia_eleccion.py
    assert set(s.que_hay()) == {"banda", "fama", "enemigos", "contactos"}
    s.azar.random = lambda: 0.0
    dinero = p.j.dinero
    frases = s.aplicar({"banda", "fama", "enemigos", "contactos"}, "Dani")
    _sin_marcas(*frases)
    j, base = p.j, Jugador()
    assert (j.banda, j.territorios, j.banda_gente) == (0, [], []) and j.dinero > dinero
    assert (j.reputacion, j.ciudadania) == (base.reputacion, base.ciudadania)
    assert j.rep_bandas["Los Grúas"] == 0 and j.rep_bandas["Las Ratas"] == 20 and not j.represalias
    assert "marina" not in j.relaciones and "lucia" in j.relaciones


def test_la_banda_puede_tomarlo_mal_y_si_te_la_quedas_no_todos_olvidan(robot):
    p = _casa(robot, pid="")
    _con_todo(p)
    s = p.sis.herencia
    s.azar.random = lambda: 0.0
    s.aplicar({"enemigos"}, "Dani")                              # con la banda: alguno no se lo cree
    assert -40 < p.j.rep_bandas["Los Grúas"] < 0 and p.j.banda == 4
    s.azar.random = lambda: 0.99
    s.aplicar({"banda", "enemigos"}, "Dani")
    assert [r["lugar"] for r in p.j.represalias] == ["Chema"]


def test_el_menu_de_la_herencia_por_teclado_y_la_opcion_de_siempre(robot):
    p = _casa(robot, pid="")
    _con_todo(p)
    s, fin = p.sis.herencia, []
    s.preguntar("Dani", lambda: fin.append(1))
    elegir(robot, "Su banda")
    assert any("Lo dejas atrás" in t for t in _textos(robot)) and not fin
    elegir(robot, "Seguir así")
    assert fin == [1] and p.j.banda == 0 and p.j.reputacion == 60
    p.j.banda = 3
    s.preguntar("Dani", lambda: fin.append(2))
    robot.tecla(pygame.K_ESCAPE)
    assert fin == [1, 2] and p.j.banda == 3                      # Escape, te quedas con todo
    p.cfg["herencia_elegir"] = "todo"
    assert s.preguntar("Dani", lambda: fin.append(3)) is None and fin[-1] == 3


# ====================================================================== los dos padres vivos
def test_hay_protagonistas_nuevos_con_los_dos_padres_vivos(robot):
    suyos = {}
    for x in familia_prota._DATOS["familia"]:
        if familia_prota.rol_de(x) == "progenitor":
            suyos.setdefault(x["personaje"], set()).add(x["genero"])
    assert suyos["ariel"] == suyos["pau"] == {"h", "m"} and suyos["dani"] == {"m"}      # y los de siempre, como estaban
    lugares = {l.id for m in partida(robot).mapas.values() for l in m.lugares.values()}
    for x in familia_prota._DATOS["familia"]:
        assert x["lugar"] in lugares, x


@pytest.mark.parametrize("quien, genero", [("Ariel", "h"), ("Ariel", "m"), ("Pau", "h"), ("Pau", "m")])
def test_los_protagonistas_nuevos_se_juegan_y_la_historia_les_habla_de_su_abuelo(robot, quien, genero):
    p = robot.nueva_partida(quien, genero=genero)
    assert (p.j.nombre, p.j.genero) == (quien, genero) and len(p.sis.familia_prota.miembros()) == 3
    t = "Ve al Cementerio de la Alameda, a la tumba de tu padre."
    assert padre_vivo.vivo(p.j) and p.txt(t) == "Ve al Cementerio de la Alameda, a la tumba de tu abuelo."


def test_los_textos_del_padre_vivo_existen_en_la_historia_y_no_suenan_con_la_otra_voz(robot):
    p = partida(robot)
    todo = ""
    for f in ("misiones", "misiones_historias", "ciudad", "museos"):
        todo += open(os.path.join(rutas.DATOS, f + ".json"), encoding="utf-8").read()
    todo += open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "juego", "fiestas_mas.py"), encoding="utf-8").read()
    assert len(padre_vivo.TEXTOS) >= 14
    for t in padre_vivo.TEXTOS:
        assert json.dumps(t, ensure_ascii=False) in todo, t
    t = "Lo he hecho, papá. No como tú querías, pero lo he hecho."
    assert p.txt(t) == t                                         # para Dani, como siempre
    p.j.personaje = "sam"
    assert "abuelo" in p.txt(t) and padre_vivo.cambia(p.j, t)
    assert (voces.de_dialogo("no_hay", 0, [["Dani", t]], p.j) or [None]) == [None]


def test_una_partida_antigua_se_carga_con_todo_vacio(robot):
    j = Jugador()
    assert (j.ninera_fija.contrato, j.nietos.gente, j.abuelos.con) == ({}, [], {})


def test_al_pasar_el_testigo_los_nietos_son_tus_hijos_y_al_llevar_su_vida_tambien(robot):
    p = _casa(robot)
    h = _adulta(p)
    n = _nieto(p, h)
    o, _ = p.sis.historia_mas.llevar_vida({"id": h["id"], "nombre": "Lucía", "genero": "m"})
    assert o is not None and [x["nombre"] for x in o["jugador"]["familia"]["hijos"]] == [n["nombre"]]
    assert [x["nombre"] for x in p.sis.nietos.lista()] == [n["nombre"]]      # y para ti siguen siendo tus nietos
    h.pop("otra_vida", None)
    p.sis.abuelos.st().con = {"1": {"quien": "f:madre", "hasta": 1e9, "tipo": "dias"}}
    t = p.sis.historia_mas.pasar_testigo({"id": h["id"], "nombre": "Lucía", "genero": "m"})
    assert n["nombre"] in t and [x["nombre"] for x in p.fam_hijos()] == [n["nombre"]]
    assert p.fam_contigo(p.fam_hijos()[0]) and padre_vivo.vivo(p.j)      # Dani se ha retirado: el de la Alameda es su abuelo


def test_guardar_y_cargar_conserva_lo_nuevo(robot):
    p = _casa(robot)
    h = _adulta(p)
    n = _nieto(p, h)
    p.fam_nacer("Alba", "m", via="adopcion", edad=9)
    _contratada(p, "tomas")
    d = json.loads(json.dumps(p.j.a_dict()))
    j = Jugador()
    j.de_dict(d)
    assert j.nietos.gente[0]["nombre"] == n["nombre"] and j.ninera_fija.contrato["id"] == "tomas"


def test_las_opciones_estan_con_su_ayuda_dependen_de_tener_hijos_y_el_perfil_las_apaga(robot):
    from juego import config, opciones_dep, perfil_juego
    claves = ("hijos_max", "momentos_hijos", "ninera_fija", "nietos", "nietos_cuidar", "abuelos_cuidan", "herencia_elegir")
    for k in claves:
        assert config.POR_DEFECTO[k] and k in opciones_dep.FOTO
    assert perfil_juego and not partida(robot, tener_hijos=False).sis.nietos.activos()
