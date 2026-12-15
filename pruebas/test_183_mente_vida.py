"""La mente y la vida que sigue (1.8.3): voces interiores y pensamientos, el estrés y sus crisis, el diario, los gustos y
los cumpleaños, la ropa que se mancha y el olor, envejecer con el testamento y el relevo, y los fans y la prensa del
corazón. Cada cosa con su opción, igual para protagonistas hombres y mujeres, y apagada en un servidor en línea."""
import json
import random

import pygame
import pytest

from juego import config, genero
from juego import mente as MN
from juego import vida_sigue as VS
from juego import opciones_dep as dep
from juego.entidades import Persona
from ayudas.menus import cambiar_opciones

OPCIONES = (("voces_interiores", "clave", ["clave", "siempre", "no"]), ("estres", "suave", ["suave", "fuerte", "no"]),
            ("ropa_olor", "suave", ["suave", "realista", "no"]), ("envejecer", "despacio", ["despacio", "normal", "no"]))
SI_NO = (("diario_personal", True), ("gustos_cumples", True), ("muerte_permanente", False), ("fans_prensa", True))


def _partida(robot, gen="h", **opciones):
    p = robot.nueva_partida()
    for k, v in dict(dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada"), **opciones).items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.personas = []
    p.t_poblar = 1e9
    p.j.genero = genero.poner(gen)
    return p


def _cerrar(robot):
    while robot.app.pila[-1] is not robot.p:
        robot.app.pila.pop()


def _civil(p, nombre="Marta", gen="m"):
    q = Persona("civil", p.j.x + 1, p.j.y)
    from juego.charla import ficha
    f = ficha(q)
    f.update(nombre=nombre, genero=gen, ofendido=False, caracter=f["caracter"])
    q.nombre = nombre
    p.personas.append(q)
    return q


# ====================================================================== las opciones
def test_las_opciones(robot):
    for k, v, ops in OPCIONES:
        assert config.POR_DEFECTO[k] == v and config.OPCIONES[k] == ops and k in dep.FOTO, k
    for k, v in SI_NO:
        assert config.POR_DEFECTO[k] is v and k in dep.FOTO, k
    cambiar_opciones(robot, [k for k, _, _ in OPCIONES] + [k for k, _ in SI_NO])


# ====================================================================== las voces interiores
@pytest.mark.parametrize("gen", ["h", "m"])
def test_la_voz_nota_lo_que_esconde_y_abre_una_respuesta(robot, gen):
    from juego import menus_charla
    p = _partida(robot, gen)
    p.j.reputacion = 60.0
    q = _civil(p)
    q.ficha["mv_secreto"] = "miente"
    menus_charla.conversar(p, q)
    m = robot.app.pila[-1]
    assert "La voz de la calle" in robot.dicho()
    o = next(o for o in m.opciones if o.texto.startswith("La voz de la calle:"))
    antes = q.ficha["confianza"]
    o.accion()
    assert q.ficha["mv_usada"] and q.ficha["confianza"] > antes
    m.refrescar(False)
    _cerrar(robot)
    menus_charla.conversar(p, q)                                 # una vez por persona
    assert not any(o.texto.startswith("La voz de la calle:") for o in robot.app.pila[-1].opciones)
    _cerrar(robot)


def test_sin_fuerza_o_sin_la_opcion_no_hay_respuesta(robot):
    from juego import menus_charla
    p = _partida(robot)
    p.j.reputacion = 0.0
    q = _civil(p)
    q.ficha["mv_secreto"] = "miente"
    assert not p.mv_respuestas_charla(q)
    p.j.reputacion = 60.0
    p.cfg["voces_interiores"] = "no"
    assert not p.mv_respuestas_charla(q) and p.mv_voz_charla(q) == ""
    p.cfg["voces_interiores"] = "siempre"
    p.en_servidor = True
    assert not p.mv_respuestas_charla(q)
    p.en_servidor = False
    menus_charla.conversar(p, q)
    assert any(o.texto.startswith("La voz de la calle:") for o in robot.app.pila[-1].opciones)
    _cerrar(robot)


def test_voz_en_un_momento_clave(robot):
    p = _partida(robot)
    p._mv_t_voz = -1e9
    p.son("estrella_sube", cat="interfaz")
    assert "por dentro" in robot.dicho()


# ====================================================================== los pensamientos
def test_un_pensamiento_surge_madura_y_se_quita(robot):
    p = _partida(robot)
    p.j.stats["enemigos"] = 40
    p.dia_mente()
    d = p.mv()
    assert "manos_manchadas" in d["ofrecidos"] and "Pensamientos" in robot.dicho()
    antes = p.mv_mod_punteria()
    ok, _ = p.mv_pens_elegir("manos_manchadas")
    assert ok and "manos_manchadas" in d["pens"] and p.mv_mod_punteria() == antes      # aún madurando
    p.dia += MN.pensamiento("manos_manchadas")["dias"]
    p.mv_pens_madurar()
    assert d["pens"]["manos_manchadas"]["ok"] and p.mv_mod_punteria() > antes
    animo = p.j.animo
    p.mv_pens_quitar("manos_manchadas")
    assert "manos_manchadas" not in d["pens"] and p.j.animo < animo


def test_los_huecos_son_limitados(robot):
    p = _partida(robot)
    d = p.mv()
    d["ofrecidos"] = [x["id"] for x in MN.PENSAMIENTOS]
    for x in MN.PENSAMIENTOS[:MN.AJ.entero("huecos")]:
        assert p.mv_pens_elegir(x["id"])[0]
    assert not p.mv_pens_elegir(d["ofrecidos"][MN.AJ.entero("huecos")])[0]      # con los huecos llenos no cabe otro


# ====================================================================== el estrés
def test_el_estres_sube_baja_y_la_opcion(robot):
    p = _partida(robot)
    p.son("esposas", cat="interfaz")
    suave = p.mv()["estres"]
    assert suave > 0
    p.mv()["estres"] = 0.0
    p.cfg["estres"] = "fuerte"
    p._mv_t_suc = {}
    p.son("esposas", cat="interfaz")
    assert p.mv()["estres"] > suave
    p._mv_t_suc = {}
    antes = p.mv()["estres"]
    p.son("tomar_copa", cat="interfaz")
    assert p.mv()["estres"] == antes
    from juego import estres_personas as EP
    EP.aliviar_actividad(p, EP.preparar_alivio(p))
    assert p.mv()["estres"] == max(0, antes - MN.AJE("terapia_alivio"))
    p.cfg["estres"] = "no"
    p.mv()["estres"] = 0.0
    p._mv_t_suc = {}
    p.son("esposas", cat="interfaz")
    assert p.mv()["estres"] == 0.0


def test_la_crisis_se_afronta_y_deja_habito(robot, monkeypatch):
    p = _partida(robot)
    d = p.mv()
    for vez in range(MN.AJE.entero("habito_veces")):
        d["estres"] = 99.0
        d["crisis_dia"] = -99
        p.actualizar_mente(0.1)
        m = robot.app.pila[-1]
        assert m.titulo.startswith("Una crisis")
        monkeypatch.setattr(random, "random", lambda: 0.99)
        o = next(o for o in m.opciones if o.texto.startswith("Entrar en una iglesia"))
        o.accion()
        monkeypatch.undo()
        assert d["estres"] < MN.AJE("crisis")
        _cerrar(robot)
    assert "iglesia" in d["habitos"] and d["crisis_n"] == MN.AJE.entero("habito_veces")


def test_secuelas_y_terapia(robot, monkeypatch):
    p = _partida(robot)
    monkeypatch.setattr(random, "random", lambda: (MN.AJE("sangre_fria_prob") + 1) / 100.0)      # manos que tiemblan
    antes = p.mv_mod_punteria()
    p.mv_afrontar("copa")
    monkeypatch.undo()
    assert p.mv_secuela("temblor") and p.mv_mod_punteria() < antes
    l = p.mv_lugar_terapia()
    assert l is not None and p.mv_es_terapia(l)
    p.j.x, p.j.y = l.x, l.y
    p.reloj = 12 * 60
    p.j.dinero = 1000
    p.mv()["estres"] = 80.0
    ok, frase = p.mv_terapia()
    assert ok and p.mv()["estres"] <= 40 and not p.mv_secuela("temblor") and frase


# ====================================================================== el diario
def test_el_diario_se_escribe_solo(robot):
    p = _partida(robot)
    p.dia_mente()
    p.j.stats["enemigos"] = p.j.stats.get("enemigos", 0) + 3
    p.dia += 1
    p.dia_mente()
    d = p.mv()["diario"]
    assert d and "3" in d[-1]["texto"]
    from juego import menus_mente_vida
    menus_mente_vida.menu_diario(p)
    assert robot.app.pila[-1].titulo == "Tu diario personal"
    _cerrar(robot)
    p.cfg["diario_personal"] = False
    n = len(d)
    p.dia += 1
    p.dia_mente()
    assert len(p.mv()["diario"]) == n


# ====================================================================== gustos y cumpleaños
def _conocido(p, nombre="Marta", gen="m"):
    k = {"nombre": nombre, "genero": gen, "edad": 30, "oficio": "pescadera", "caracter": "amable", "mapa": p.mundo.id, "dia": 0, "ultimo": -1}
    p.j.conocidos.append(k)
    return k, "c:" + nombre + "|pescadera"


def test_gustos_se_descubren_y_cumple(robot):
    p = _partida(robot)
    k, clave = _conocido(p)
    f = p.vs_ficha(clave)
    assert len(f["g"]) == VS.AJG.entero("n_gustos") and len(f["d"]) == VS.AJG.entero("n_disgustos") and not set(f["g"]) & set(f["d"])
    assert p.vs_ficha(clave) is f
    t = p.vs_descubrir(clave, "Marta", genero="m", seguro=True)
    assert "Marta" in t and f["sabe"]
    assert "aún no sabes" not in p.vs_sabe_txt(clave)
    p.dia = int(f["cumple"]) - 1 + VS.AJG.entero("anio_dias")
    p.dia_vida_sigue()
    assert "Marta" in robot.dicho().split("|")[-1] and "añana" in robot.dicho().split("|")[-1]
    p.dia += 1
    assert p.vs_cumple_en(clave) == 0
    assert "Marta" in p.vs_felicitar(clave, "Marta", "m", conocido=k) and k["amistad"] > 0


def test_chispa_frenazo_y_regalo_de_cumple(robot):
    p = _partida(robot)
    pers = p.dato_adulto("personas")[0]
    pid = pers["id"]
    p.relacion(pid)
    clave = "s:" + pid
    f = p.vs_ficha(clave, pers)
    afin = p.relacion(pid)["afinidad"]
    dicho = p.vs_hablar_tema(clave, pers["nombre"], pers.get("genero", "h"), f["g"][0], pid=pid, pers=pers)
    assert VS.tema(f["g"][0])["nombre"] in dicho and pers["nombre"] in dicho          # la chispa dice lo que le gusta
    assert p.relacion(pid)["afinidad"] > afin
    p.vs_hablar_tema(clave, pers["nombre"], pers.get("genero", "h"), f["d"][0], pid=pid, pers=pers)
    assert p.relacion(pid)["afinidad"] <= afin + VS.AJG.entero("chispa_afinidad")
    regalo = next((t["regalo"] for t in VS.TEMAS if t["id"] in f["g"] and t.get("regalo")), None)
    if regalo:
        # La fecha inicial aleatoria también podría ser su cumpleaños.
        p.dia = int(f["cumple"]) + VS.AJG.entero("anio_dias") - 1
        assert p.vs_cumple_en(clave) == 1
        normal, _ = p.vs_regalo(pid, pers, regalo, 5)
        p.dia += 1
        assert p.vs_cumple_en(clave) == 0
        cumple, txt = p.vs_regalo(pid, pers, regalo, 5)
        assert cumple > normal and txt
    p.cfg["gustos_cumples"] = False
    assert p.vs_regalo(pid, pers, "flores", 5) == (5, "")


# ====================================================================== la ropa y el olor
@pytest.mark.parametrize("gen", ["h", "m"])
def test_la_ropa_se_mancha_se_nota_y_se_lava(robot, gen):
    p = _partida(robot, gen, ropa_olor="realista")
    x, y = p.pos()
    import random
    random.seed(7)                                                # la sangre mancha con probabilidad: que no dependa del azar
    for _ in range(12):
        p.vs_manchar_por_sonido("muerte_npc", (x + 1, y))
    assert p.vs_mancha_visible()["id"] == "sangre" and "sangre" in p.vs_ropa_txt()
    assert p.mv_trato(10) < 10
    p.vs_manchar_por_sonido("muerte_npc", (x + 100, y))           # lejos no mancha
    ok, frase = p.vs_lavar(False)
    assert ok and p.vs_mancha_visible() is None and p.mv_trato(10) == 10
    p.cfg["ropa_olor"] = "no"
    p.vs_manchar("sangre", 100)
    assert p.vs_mancha_visible() is None


def test_la_sangre_delata_ante_la_policia(robot, monkeypatch):
    p = _partida(robot)
    p.vs_manchar("sangre", 200)
    poli = Persona("policia", p.j.x + 2, p.j.y)
    p.personas.append(poli)
    monkeypatch.setattr(random, "random", lambda: 0.0)
    p._vs_t_poli = 0
    p.actualizar_vida_sigue(0.1)                                 # en suave, la de serie, la sangre no delata
    assert p.j.puntos_busqueda == 0 and p.j.estrellas == 0
    p.cfg["ropa_olor"] = "realista"
    p._vs_t_poli = 0
    p.actualizar_vida_sigue(0.1)
    monkeypatch.undo()
    assert p.j.puntos_busqueda > 0 or p.j.estrellas > 0


def test_el_olor_en_el_sigilo_y_el_perfume(robot):
    p = _partida(robot, vida_realista=True)
    p.j.suciedad = 100.0
    ms = {}
    extra = p.vs_olor_sigilo(ms, 7.0, 6.0)
    assert extra > 0 and ms.get("sig_olisquea") and "vigilante" in robot.dicho().split("|")[-1]
    p.vs_perfumarse()
    assert p.vs_olor_sigilo({}, 7.0, 6.0) == 0 and p.mv_trato(10) > 10
    assert p.producto("perfume") is not None and p.producto("perfume").get("perfume")


def test_lavanderia_y_lavadora_en_los_menus(robot):
    from juego import menus_mente_vida as MV
    from juego.menus import Menu, Opcion
    p = _partida(robot)
    l = p.lug("lavanderia")
    m = Menu(robot.app, "x", [Opcion("Volver")])
    MV.opciones_lugar(p, l, m)
    assert any(o.texto.startswith("Lavar tu ropa") for o in m.opciones)
    casa = p.lug(p.j.propiedades[0])
    m = Menu(robot.app, "x", [Opcion("Volver")])
    MV.opciones_lugar(p, casa, m)
    assert any(o.texto == "Poner la lavadora" for o in m.opciones)
    m = Menu(robot.app, "x", [Opcion("Volver")])
    MV.opciones_lugar(p, p.lug("clinica"), m)
    assert any(o.texto.startswith("Terapia") for o in m.opciones)


# ====================================================================== envejecer, el testamento y el relevo
def test_envejecer(robot):
    p = _partida(robot, envejecer="normal")
    edad = p.vs_edad()
    p.dia += VS.AJV.entero("normal_dias")
    p.dia_vida_sigue()
    assert p.vs_edad() == edad + 1 and str(edad + 1) in robot.dicho()
    p.mv()["edad"] = int(VS.AJV("anciano"))
    assert p.vs_factor_velocidad() < 1
    p.cfg["envejecer"] = "no"
    assert p.vs_factor_velocidad() == 1.0


def _hijo_adulto(p, nombre="Lucía", sexo="m"):
    from juego import familia as F
    return p.fam_nacer(nombre, sexo=sexo, edad=p.fam_dias_para(F.ETAPAS[-1]["edad_desde"]) + 1)


def test_la_notaria_y_el_testamento(robot):
    from juego import menus_mente_vida as MV
    p = _partida(robot)
    l = p.lug("ayuntamiento")                                   # la notaría está en el ayuntamiento: ni un lugar nuevo, la huella del servidor no cambia
    assert l is not None and MV.tiene_menu(p, l)
    MV.menu_lugar(p, l)
    o = next(o for o in robot.app.pila[-1].opciones if (o.texto if isinstance(o.texto, str) else o.texto).startswith("Tu testamento"))
    o.accion()
    m = robot.app.pila[-1]
    p.j.dinero = 5000
    next(x for x in m.opciones if x.texto.startswith("Firmar")).accion()
    assert p.vs_testamento() is not None
    _cerrar(robot)


@pytest.mark.parametrize("sexo", ["h", "m"])
def test_muerte_permanente_sigue_tu_hijo(robot, sexo):
    p = _partida(robot, muerte_permanente=True, muerte_permanente_relevo="heredero")      # sin preguntar (1.8.4): sigue directamente
    h = _hijo_adulto(p, "Lucía" if sexo == "m" else "Mateo", sexo)
    apellido = p.j.apellido
    p.j.dinero = 777
    p.morir()
    assert p.j.nombre == h["nombre"] and p.j.genero == sexo and p.j.apellido == apellido
    assert p.j.dinero == 777 and h not in p.fam_hijos() and p.j.stats["generacion"] == 1
    assert p.mv()["duelo"]["difunto"]
    robot.saltar_dialogos()
    p.dia += 1
    p.dia_vida_sigue()
    assert "ya no está" in robot.dicho() or "recuerda" in robot.dicho() or "parecía" in robot.dicho()


def test_muerte_permanente_sin_heredero_sigue_en_hospital_sin_game_over(robot, monkeypatch):
    from juego import ciclo_vida as C
    p = _partida(robot, muerte_permanente=True, muerte_permanente_relevo="preguntar")
    monkeypatch.setattr(robot.app, "volver_al_menu", lambda: pytest.fail("No hay game over por falta de heredero"))
    p.morir()
    robot.saltar_dialogos()
    assert robot.p is p and p.app.pila[-1] is p and C.edad(p) == 18

def test_sin_muerte_permanente_como_siempre(robot):
    p = _partida(robot)
    _hijo_adulto(p)
    nombre = p.j.nombre
    p.morir()
    assert p.j.nombre == nombre


# ====================================================================== fans y prensa del corazón
def test_fans_y_titulares(robot, monkeypatch):
    p = _partida(robot, red_social_movil=True)
    p.vp()["red"]["seguidores"] = 5000
    _civil(p, "Iker", "h")
    monkeypatch.setattr(random, "random", lambda: 0.0)
    p.mv()["fan_min"] = -10 ** 9
    p.actualizar_vida_sigue(0.1)
    assert "Iker" in robot.dicho()
    pers = p.dato_adulto("personas")[0]
    p.relacion(pers["id"])["hoy"]["cita"] = p.dia
    p.son("cita", cat="interfaz")
    monkeypatch.undo()
    assert p.vs_cotilleos_muro() and pers["nombre"] in p.vs_cotilleos_muro()[-1]
    assert p.vs_cotilleos_muro()[-1] in p.vp_muro()
    p.cfg["fans_prensa"] = False
    assert not p.vs_cotilleos_muro()


# ====================================================================== servidor, partidas viejas, datos, editor y sonidos
def test_en_un_servidor_no_hay_nada(robot):
    p = _partida(robot)
    p.en_servidor = True
    assert not MN.voces_activas(p) and not MN.estres_activo(p) and not MN.diario_activo(p)
    assert not VS.gustos_activo(p) and not VS.ropa_activa(p) and not VS.envejecer_activo(p) and not VS.fans_activo(p)
    p.cfg["muerte_permanente"] = True
    assert not VS.muerte_permanente(p)
    p.en_servidor = False


def test_partida_antigua_sin_mente(robot):
    p = _partida(robot)
    d = p.a_dict()
    d["jugador"].pop("mente", None)
    robot.app.empezar_partida(d)
    q = robot.app.partida
    assert q.mv()["estres"] == 0.0 and q.mv()["diario"] == []


def test_datos_editor_y_sonidos(robot):
    robot.nueva_partida()
    datos = json.load(open("data/datos/mente_vida.json", encoding="utf-8"))
    from juego import mundo
    for k in mundo.SECCIONES_MENTE_VIDA:
        assert k in datos, k
    assert len(MN.VOCES) >= 5 and len(MN.PENSAMIENTOS) >= 6 and len(MN.AFRONTAR) >= 6 and len(VS.TEMAS) >= 15 and len(VS.MANCHAS) >= 4
    assert any(a.get("terapia") for a in MN.AFRONTAR)
    from editor import esquema
    for e in ("ajuste_mente", "voz_interior", "pensamiento", "ajuste_estres", "afrontar", "ajuste_diario", "ajuste_gustos", "tema_gusto",
              "ajuste_ropa", "mancha", "ajuste_envejecer", "ajuste_fans"):
        assert e in esquema.ESQUEMAS, e
    assert any(cp["k"] == "perfume" for cp in esquema.ESQUEMAS["producto"]["campos"])
    from juego import catalogo_sonidos, sintesis
    S = {}
    sintesis._sonidos_mente_vida(S)
    assert len(S) == 18
    for s in S:
        assert s in catalogo_sonidos.FICHAS, s
    for v in MN.VOCES:
        assert v["sonido"] in S
