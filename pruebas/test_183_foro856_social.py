"""La vida social del foro (1.8.3): que te lleve en coche alguien que conoces, el coche de tu pareja (y el tuyo que te
pide), los sueños de la gente y ayudarles a cumplirlos, dormir en la calle o en tu coche con sus riesgos, y tus
contactos de la cárcel ya fuera. Las opciones, el servidor, la otra época, las partidas antiguas, los datos, el editor
y los sonidos."""
import random

import pytest

from juego import coche_pareja as CP, config, contactos_carcel as CC, dormir_calle as DC, llevar_conocido as LL, suenos as SN
from juego import opciones_dep as dep
from pruebas.cuentas import SONIDOS
from ayudas.menus import cambiar_opciones

NUEVOS = ("coche_prestado", "coche_devuelto", "sueno_ayuda", "sueno_cumplido", "calle_acostarse", "calle_frio", "calle_policia",
          "calle_robo", "calle_manta")
OPCIONES = (("llevar_conocidos", "amigos", ["amigos", "pareja", "conocidos", "no"]), ("llevar_confianza", "normal", ["normal", "baja", "alta"]),
            ("llevar_charla", "normal", ["normal", "poca", "mucha", "no"]), ("prestar_coche", True, None),
            ("prestar_coche_plazo", "normal", ["normal", "corto", "largo"]), ("prestar_coche_enfado", "normal", ["normal", "suave", "fuerte"]),
            ("prestar_coche_pide", "normal", ["normal", "pocas", "a_menudo", "nunca"]), ("suenos_gente", True, None),
            ("suenos_orgullo", "normal", ["normal", "facil", "dificil"]), ("suenos_nuevos", "normal", ["normal", "rapido", "lento", "nunca"]),
            ("dormir_calle", True, None), ("dormir_calle_riesgo", "normal", ["normal", "bajo", "alto"]),
            ("dormir_calle_donde", "todo", ["todo", "calle", "coche"]), ("contactos_carcel", True, None),
            ("contactos_carcel_favores", "normal", ["normal", "pocas", "a_menudo", "nunca"]))


def _partida(robot, **opciones):
    p = robot.nueva_partida()
    base = dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada", pareja_familiar=True, justicia_carcel=True)
    for k, v in dict(base, **opciones).items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.j.dinero = 50000
    return p


def _persona(p, genero="m", pareja=False, afinidad=90, citas=10):
    pers = next(x for x in p.dato_adulto("personas") if x.get("genero") == genero)
    r = p.relacion(pers["id"])
    r.update(afinidad=afinidad, citas=citas)
    if pareja:
        r["estado"] = "pareja"
        p.j.pareja = pers["id"]
    return pers, r


@pytest.fixture
def azar(monkeypatch):
    """Fija lo que sale al azar: azar(0.0) siempre sale lo que se pide; azar(0.999), nunca."""
    def fijar(valor):
        monkeypatch.setattr(random, "random", lambda: valor)
    return fijar


# ====================================================================== las opciones
def test_las_opciones_nuevas(robot):
    hechos = cambiar_opciones(robot, [k for k, _v, _o in OPCIONES], con={"justicia_carcel": True})
    for k, v, ops in OPCIONES:
        assert config.POR_DEFECTO[k] == v and k in dep.FOTO, k
        assert hechos[k].despues == (not v if ops is None else ops[1]), k
        if ops is not None:
            assert config.OPCIONES[k] == ops, k


# ====================================================================== que te lleve alguien que conoces
def test_quien_te_puede_llevar(robot):
    p = _partida(robot)
    pers, r = _persona(p, afinidad=50)
    assert LL.puede(p, pers["id"])[0]                            # una amistad con confianza
    r["afinidad"] = 5
    assert not LL.puede(p, pers["id"])[0]
    p.cfg["llevar_conocidos"] = "conocidos"
    r["afinidad"] = int(LL.AJ("afinidad_conocidos")) + 1
    assert LL.puede(p, pers["id"])[0]
    p.cfg["llevar_confianza"] = "alta"
    assert not LL.puede(p, pers["id"])[0]
    p.cfg["llevar_conocidos"] = "pareja"
    r["afinidad"] = 100
    assert not LL.puede(p, pers["id"])[0]                        # solo tu pareja
    p.j.pareja = pers["id"]
    assert LL.puede(p, pers["id"])[0]
    p.cfg["llevar_conocidos"] = "no"
    assert not LL.activo(p) and not LL.puede(p, pers["id"])[0]
    assert not LL.puede(p, "nadie_que_conozcas")[0]


def test_en_persona_dice_que_si_y_trae_su_coche(robot, monkeypatch, azar):
    p = _partida(robot)
    pers, _ = _persona(p, pareja=True)
    from juego import encuentros
    monkeypatch.setattr(encuentros, "cara_a_cara", lambda _p, _x: True)
    azar(0.0)
    destino = next(l for l in p.mundo.lugares.values() if l.mapa == p.mundo.id and l.tipo == "hospital")
    ok, texto = LL.pedir(p, pers, destino)
    assert ok and texto
    c = LL.es_suyo(p)
    assert c and c["conocido"] == pers["id"] and c["lugar"] == destino.id and c["veh"] is not None
    assert c["veh"].tag == "pareja" and pers["nombre"] in c["veh"].nombre
    assert LL.motivo_ahora(p)                                    # ya hay quien te lleva
    LL.parar(p)
    assert not p.gps


def test_por_telefono_dice_que_no_y_no_insistas(robot, monkeypatch, azar):
    p = _partida(robot)
    pers, r = _persona(p, afinidad=60)
    from juego import encuentros
    monkeypatch.setattr(encuentros, "cara_a_cara", lambda _p, _x: False)
    azar(0.999)
    ok, texto = LL.pedir(p, pers, None)
    assert not ok and texto and p.chofer is None
    azar(0.0)
    ok, texto = LL.pedir(p, pers, None)
    assert not ok and "hoy" in texto                             # hoy ya te ha dicho que no
    r["hoy"] = {}
    ok, texto = LL.pedir(p, pers, None)
    assert ok and LL.es_suyo(p)["estado"] == "espera"
    p.chofer = None
    p.j.estrellas = 3
    ok, _ = LL.pedir(p, pers, None)
    assert not ok                                               # con la policía detrás, no


def test_de_madrugada_cuesta_mas(robot):
    p = _partida(robot)
    pers, _ = _persona(p, afinidad=50)
    p.reloj = 12 * 60
    de_dia = LL.prob_si(p, pers["id"])
    p.reloj = 3 * 60
    assert LL.de_noche(p) and LL.prob_si(p, pers["id"]) < de_dia


# ====================================================================== el coche de tu pareja
def test_te_presta_su_coche_y_se_lo_devuelves_bien(robot, azar):
    p = _partida(robot)
    pers, r = _persona(p, pareja=True, afinidad=90)
    assert p.cp_puede(pers) == ""
    azar(0.0)
    ok, texto = p.cp_pedir(pers)
    assert ok and texto
    v = p.cp_vehiculo()
    assert v is not None and v.propio and v.traido and v.prestado_de == pers["id"]
    assert "Llevas el coche" in p.cp_estado_txt()
    antes = r["afinidad"]
    ok, texto = p.cp_devolver(pers)
    assert ok and p.cp()["prestamo"] is None and v not in p.vehiculos
    assert r["afinidad"] >= antes and pers["id"] not in p.cp()["incidentes"]
    assert p.cp_puede(pers)                                      # ya se lo pediste hace nada


def test_se_enfada_si_vuelve_con_golpes_tarde_y_sin_gasolina(robot, azar):
    p = _partida(robot)
    pers, r = _persona(p, pareja=True, afinidad=90)
    azar(0.0)
    assert p.cp_pedir(pers)[0]
    v = p.cp_vehiculo()
    v.salud = v.salud * 0.3
    if p.gasta(v):
        v.litros = 0.0
    p.dia += 2
    antes = r["afinidad"]
    ok, texto = p.cp_devolver(pers)
    assert ok and r["afinidad"] < antes and p.cp()["incidentes"][pers["id"]] == p.dia
    assert p.cp_prob(pers["id"]) < CP.AJ("si_base") + CP.AJ("si_afinidad") * r["afinidad"] / 100.0 + 0.01


def test_si_lo_pierdes_lo_pagas(robot, azar):
    p = _partida(robot)
    pers, r = _persona(p, pareja=True, afinidad=90)
    azar(0.0)
    assert p.cp_pedir(pers)[0]
    v = p.cp_vehiculo()
    dinero, antes = p.j.dinero, r["afinidad"]
    v.salud = 0
    v.muerto = True
    p.cp_actualizar()
    assert p.cp()["prestamo"] is None and p.j.dinero < dinero and r["afinidad"] < antes


def test_no_te_lo_deja_sin_confianza(robot):
    p = _partida(robot)
    pers, _ = _persona(p, pareja=True, afinidad=10)
    assert p.cp_puede(pers)
    otra, _ = _persona(p, genero="h", afinidad=100)
    assert p.cp_puede(otra)                                      # solo tu pareja
    p.cfg["prestar_coche"] = False
    assert not CP.activo(p)


def test_te_pide_el_tuyo_y_te_lo_devuelve(robot, azar):
    p = _partida(robot)
    pers, r = _persona(p, pareja=True, afinidad=90)
    casa = next(iter(p.j.garajes), None) or "casa"
    ficha = {"modelo": "utilitario", "nombre": ""}
    p.j.garajes.setdefault(casa, []).append(ficha)
    azar(0.0)
    p.cp_dia()
    assert p.cp_peticion() is not None
    texto = p.cp_responder(pers, True)
    assert texto and ficha not in p.j.garajes[casa] and p.cp()["suyo"]["ficha"] is ficha
    assert "tiene tu" in p.cp_estado_txt()
    p.dia = p.cp()["suyo"]["vuelve"]
    p.cp_dia()
    assert ficha in p.j.garajes[casa] and p.cp()["suyo"] is None
    p.cfg["prestar_coche_pide"] = "nunca"
    p.cp_dia()
    assert p.cp_peticion() is None


# ====================================================================== los sueños
def test_cada_cual_tiene_sus_suenos(robot):
    p = _partida(robot)
    assert len(SN.SUENOS) >= 16
    lucia = p.persona_social("lucia")
    assert SN.suenos_de(lucia)[0] == "bar_propio"
    sin = {"id": "inventada_x", "nombre": "Inventada", "genero": "m"}
    assert SN.suenos_de(sin) == SN.suenos_de(dict(sin)) and SN.suenos_de(sin)      # le tocan siempre los mismos
    pers, r = _persona(p, afinidad=0)
    assert "confianza" in p.sn_txt(pers)
    r["afinidad"] = 90
    assert p.sn_actual(pers)["nombre"] in p.sn_txt(pers)


def test_le_das_dinero_y_se_cumple(robot, azar):
    p = _partida(robot)
    pers, r = _persona(p, afinidad=80)
    s = p.sn_actual(pers)
    falta = p.sn_falta(pers)
    azar(0.999)                                                  # su orgullo no le deja decir que no
    antes = r["afinidad"]
    ok, texto = p.sn_dar_dinero(pers, falta)
    e = p.sn(pers["id"])
    # de serie lo prepara unos días (1.8.4, issue 85): luego te escribe
    assert ok and texto and "suenos_cumplidos" not in p.j.stats and e["cumple_dia"] is not None
    assert "ya tiene todo lo que necesita" in texto and "Ya tiene todo el dinero" in p.sn_txt(pers) and p.sn_falta(pers) == 0
    dicho = []
    p.decir = lambda t, *a, **k: dicho.append(t)
    p.dia = e["cumple_dia"] - 1
    p.sn_dia()
    assert e["actual"] == s["id"] and not dicho                     # aún no
    p.dia = e["cumple_dia"]
    p.sn_dia()
    assert p.j.stats["suenos_cumplidos"] == 1 and dicho and dicho[-1].startswith("Te llega un mensaje de ")
    assert e["actual"] is None and e["cumplidos"][-1]["id"] == s["id"] and e["cumplidos"][-1]["tu"]
    assert r["afinidad"] > antes and s["cumplido"] in p.sn_txt(pers)
    p.dia = e["nuevo_dia"]                                       # pasados unos días, otro sueño
    p.sn_dia()
    assert e["actual"] and e["actual"] != s["id"]


def test_su_orgullo_puede_decir_que_no(robot, azar):
    p = _partida(robot)
    pers, _ = _persona(p, afinidad=20)
    p.sn_actual(pers)
    p.cfg["suenos_orgullo"] = "dificil"
    assert p.sn_orgullo(pers, 1.0) > 0
    azar(0.0)
    dinero = p.j.dinero
    ok, texto = p.sn_dar_dinero(pers, 100)
    assert not ok and p.j.dinero == dinero
    ok, _ = p.sn_dar_dinero(pers, 100)
    assert not ok                                                # hoy ya no


def test_le_regalas_un_vehiculo(robot, azar):
    p = _partida(robot)
    pers, _ = _persona(p, afinidad=80)
    p.sn_actual(pers)
    p.sn(pers["id"])["actual"] = "coche_propio"
    ficha = {"modelo": "utilitario", "nombre": ""}
    p.j.garajes.setdefault(next(iter(p.j.garajes), "casa"), []).append(ficha)
    garaje, f = next((g, x) for g, x in p.sn_vehiculos_tuyos(SN.SUENOS["coche_propio"]) if x is ficha)
    azar(0.999)
    ok, texto = p.sn_dar_vehiculo(pers, garaje, f)
    assert ok and ficha not in p.j.garajes[garaje] and p.sn(pers["id"])["cumplidos"][-1]["coche"]


def test_le_regalas_un_negocio(robot, azar):
    p = _partida(robot)
    pers, _ = _persona(p, afinidad=80)
    p.sn_actual(pers)
    p.sn(pers["id"])["actual"] = "bar_propio"
    l = p.lug("bar_puerto")
    if l is None or l.tipo != "negocio":
        pytest.skip("este mapa no tiene el bar del puerto como negocio")
    p.j.propiedades.append(l.id)
    assert (l, "comprado") in p.sn_negocios_tuyos(SN.SUENOS["bar_propio"])
    azar(0.999)
    ok, texto = p.sn_dar_negocio(pers, l)
    assert ok and l.id not in p.j.propiedades
    x = p.ced()["cedidos"][l.id]
    assert x["tipo"] == "sueno" and x["pid"] == pers["id"]
    assert p.ced_saludo(l) and not p.ced_saludo(l)               # al entrar, te saluda en su bar, una vez al día
    assert "en " + l.nombre in p.sn_txt(pers)


def test_lo_consiguen_solos_con_los_dias(robot):
    p = _partida(robot)
    pers, _ = _persona(p, afinidad=80)
    s = p.sn_actual(pers)
    p.sn(pers["id"])["ahorro"] = s["dinero"] - 1
    p.sn_dia()
    c = p.sn(pers["id"])["cumplidos"]
    assert c and c[-1]["id"] == s["id"] and not c[-1]["tu"]
    p.cfg["suenos_nuevos"] = "nunca"
    pers2, _ = _persona(p, genero="h", afinidad=80)
    s2 = p.sn_actual(pers2)
    p.sn(pers2["id"])["ahorro"] = s2["dinero"]
    p.sn_dia()
    assert p.sn(pers2["id"])["nuevo_dia"] is None


# ====================================================================== dormir en la calle
def _ajustes(monkeypatch, **valores):
    for k, v in valores.items():
        monkeypatch.setitem(DC.AJ.n, k, v)


def _tirada_calle(monkeypatch):
    # El portal y el barrio pueden reducir incluso el riesgo base del 100 %.
    # Solo fijamos la tirada de esta actividad. El mundo avanza con su azar.
    azar = random.Random(4)
    monkeypatch.setattr(azar, "random", lambda: .01)
    monkeypatch.setattr(DC, "random", azar)


def test_duermes_en_la_calle_y_te_roban(robot, monkeypatch):
    _tirada_calle(monkeypatch)
    p = _partida(robot)
    _ajustes(monkeypatch, policia_pct=0, robo_pct=100, amable_pct=0, busqueda_policia=0)
    p.lluvia = False
    monkeypatch.setattr(p, "dc_frio", lambda: False)
    s, nombre = p.dc_sitio()
    assert s is not None and not s["coche"] and nombre
    dinero, reloj = p.j.dinero, p.dia * 1440 + p.reloj
    texto = p.dc_dormir(noche=True)
    assert texto and p.j.dinero < dinero and p.dia * 1440 + p.reloj > reloj
    assert p.j.stats["noches_calle"] == 1


def test_la_policia_te_multa_o_te_manda_circular(robot, monkeypatch):
    _tirada_calle(monkeypatch)
    p = _partida(robot)
    _ajustes(monkeypatch, policia_pct=100, robo_pct=0, amable_pct=0, busqueda_policia=0, multa_pct=100, riesgo_bajo=1.0)
    p.lluvia = False
    monkeypatch.setattr(p, "dc_frio", lambda: False)
    dinero = p.j.dinero
    assert p.dc_dormir(noche=False) and p.j.dinero == dinero - DC.AJ.entero("multa")
    _ajustes(monkeypatch, multa_pct=0)
    dinero = p.j.dinero
    assert p.dc_dormir(noche=False) and p.j.dinero == dinero    # te mandan circular


def test_la_lluvia_el_frio_y_la_manta(robot, monkeypatch):
    p = _partida(robot)
    _ajustes(monkeypatch, policia_pct=0, robo_pct=0, amable_pct=100, busqueda_policia=0, lluvia_salud=10, lluvia_animo=10)
    monkeypatch.setattr(random, "random", lambda: 0.0)          # ni el banco abriga de la lluvia
    p.lluvia = True
    p.j.animo = 50
    texto = p.dc_dormir(noche=True)
    assert texto and p.j.stats["noches_calle"] == 1
    p.lluvia = False
    monkeypatch.setattr(p, "dc_frio", lambda: True)
    assert p.dc_dormir(noche=False)


def test_te_buscan_y_te_encuentran(robot, monkeypatch):
    p = _partida(robot)
    _ajustes(monkeypatch, busqueda_policia=100, policia_pct=0, robo_pct=0, amable_pct=0)
    detenido = []
    monkeypatch.setattr(p, "detener", lambda *a, **k: detenido.append(True))
    p.j.estrellas = 2
    assert p.dc_dormir() == "" and detenido


def test_donde_se_puede_dormir(robot):
    p = _partida(robot)
    p.cfg["dormir_calle_donde"] = "coche"
    s, motivo = p.dc_sitio()
    assert s is None and motivo                                  # a pie, solo en tu coche
    p.cfg["dormir_calle_donde"] = "todo"
    assert p.dc_sitio()[0] is not None
    p.cfg["dormir_calle"] = False
    assert p.dc_sitio()[0] is None
    p.cfg["dormir_calle"] = True
    p.cfg["dormir_calle_riesgo"] = "alto"
    alto = p.dc_riesgo(DC.SITIOS[-1])
    p.cfg["dormir_calle_riesgo"] = "bajo"
    assert p.dc_riesgo(DC.SITIOS[-1]) < alto
    assert any(x["coche"] for x in DC.SITIOS) and any(x["defecto"] for x in DC.SITIOS)


# ====================================================================== tus contactos de la cárcel
def _contacto(p):
    from juego import justicia as J
    x = next(x for x in J.PRESOS if x["oficio"] == "encargos")
    p.jus()["contactos"].append(x["id"])
    return x


def test_le_llamas_y_sube_la_confianza(robot, monkeypatch):
    p = _partida(robot)
    x = _contacto(p)
    for k, v in dict(llamada_mal_pct=0, favor_pct=0, soplo_pct=0).items():
        monkeypatch.setitem(CC.AJ.n, k, v)
    antes = p.jus_confianza(x["id"])
    assert p.cc_llamar(x) and p.jus_confianza(x["id"]) > antes
    assert "hoy" in p.cc_llamar(x)                               # una vez al día


def test_te_pide_un_favor_y_te_lo_devuelve(robot, monkeypatch):
    p = _partida(robot)
    x = _contacto(p)
    for k, v in dict(llamada_mal_pct=0, favor_pct=100, soplo_pct=0, favor_devuelve_pct=100).items():
        monkeypatch.setitem(CC.AJ.n, k, v)
    p.cc_llamar(x)
    fv = p.cc()["favor"]
    assert fv and fv["id"] == x["id"]
    dinero = p.j.dinero
    assert p.cc_favor(True) and p.j.dinero == dinero - fv["euros"]
    deuda = p.cc()["deudas"][0]
    deuda["devuelve"] = True
    p.dia = deuda["vuelve"]
    p.cc_dia()
    assert p.j.dinero >= dinero and not p.cc()["deudas"]


def test_un_soplo_y_una_quedada(robot, monkeypatch):
    p = _partida(robot)
    x = _contacto(p)
    for k, v in dict(llamada_mal_pct=0, favor_pct=0, soplo_pct=100, soplo_estrella_pct=0).items():
        monkeypatch.setitem(CC.AJ.n, k, v)
    p.cc_llamar(x)
    s = p.cc()["soplo"]
    assert s
    l = p.lug(s["lugar"])
    p.j.x, p.j.y = l.x, l.y
    dinero = p.j.dinero
    p.cc_actualizar()
    assert p.cc()["soplo"] is None and p.j.dinero > dinero
    texto = p.cc_quedar(x)
    q = p.cc()["quedada"]
    assert texto and q
    l = p.lug(q["lugar"])
    p.j.x, p.j.y = l.x, l.y
    antes = p.jus_confianza(x["id"])
    p.cc_actualizar()
    assert p.cc()["quedada"] is None and p.jus_confianza(x["id"]) > antes
    q2 = p.cc_quedar(x) and p.cc()["quedada"]                    # si no vas, se enfría
    p.dia += 2
    p.j.x, p.j.y = l.x + 500, l.y + 500
    antes = p.jus_confianza(x["id"])
    p.cc_actualizar()
    assert q2 and p.cc()["quedada"] is None and p.jus_confianza(x["id"]) < antes


def test_contactos_con_su_opcion(robot):
    p = _partida(robot)
    assert CC.activo(p)
    p.cfg["contactos_carcel"] = False
    assert not CC.activo(p)
    p.cfg["contactos_carcel"] = True
    p.cfg["justicia_carcel"] = False
    assert not CC.activo(p)                                      # depende del juicio y la cárcel
    assert CC.FUERA                                              # lo que cuentan de su vida fuera


# ====================================================================== servidor, otra época y partidas antiguas
def test_en_el_servidor_no_hace_nada(robot):
    p = _partida(robot)
    pers, _ = _persona(p, pareja=True)
    p.en_servidor = True
    try:
        assert not LL.activo(p) and not CP.activo(p) and not SN.activo(p) and not DC.activo(p) and not CC.activo(p)
        from juego import social_foro
        assert social_foro.opciones_ficha(p, pers["id"], pers, lambda: None) == []
        p.dia_social_foro()
    finally:
        p.en_servidor = False


def test_en_otra_epoca_no_hace_nada(robot, monkeypatch):
    p = _partida(robot)
    from juego import mudanza
    monkeypatch.setattr(mudanza, "en_otra_epoca", lambda _p: True)
    assert not LL.activo(p) and not CP.activo(p) and not SN.activo(p) and not DC.activo(p) and not CC.activo(p)


def test_partida_antigua_sin_vida_social_del_foro(robot):
    p = _partida(robot)
    d = p.a_dict()
    d["jugador"].pop("social_foro", None)
    robot.app.empezar_partida(d)
    q = robot.app.partida
    assert q.cp()["prestamo"] is None and q.cc()["deudas"] == []
    q.dia_social_foro()
    q.actualizar_social_foro(1.5)


def test_la_ficha_y_el_movil_tienen_sus_opciones(robot, monkeypatch):
    p = _partida(robot)
    monkeypatch.setattr(p, "casa_aqui", lambda: None)          # en la calle, no en tu casa
    pers, r = _persona(p, pareja=True, afinidad=90)
    from juego import social_foro
    from juego.menus import Opcion
    textos = [o.texto if isinstance(o.texto, str) else o.texto() for o in social_foro.opciones_ficha(p, pers["id"], pers, lambda: None)]
    assert any("lleve" in t for t in textos) and any("coche" in t for t in textos)
    movil = [o.texto if isinstance(o.texto, str) else o.texto() for o in social_foro.opciones_movil(p, Opcion)]
    assert any("Dormir" in t for t in movil)


# ====================================================================== datos, editor y sonidos
def test_datos_editor_y_sonidos(robot):
    robot.nueva_partida()
    from editor import esquema
    for k in ("ajuste_llevar_conocido", "ajuste_coche_pareja", "ajuste_suenos_gente", "sueno", "ajuste_dormir_calle", "sitio_dormir",
              "ajuste_contactos_carcel"):
        assert k in esquema.ESQUEMAS, k
    secciones = {s[0] for s in esquema.SECCIONES}
    assert {"llevar_conocido", "coche_pareja", "suenos_gente", "suenos", "dormir_calle", "sitios_dormir", "contactos_carcel"} <= secciones
    assert {"suenos", "orgullo", "coche"} <= {c["k"] for c in esquema.ESQUEMAS["persona"]["campos"]}
    assert {"suenos", "orgullo", "coche"} <= {c["k"] for c in esquema.ESQUEMAS["perfil_citas"]["campos"]}
    assert "fuera" in {c["k"] for c in esquema.ESQUEMAS["preso"]["campos"]}
    from juego import catalogo_sonidos, sintesis
    S = {}
    sintesis._sonidos_social_foro(S)
    assert set(S) == set(NUEVOS)
    for s in NUEVOS:
        assert s in catalogo_sonidos.FICHAS, s
    assert SONIDOS >= 781


def test_desde_lejos_es_una_transferencia_y_al_momento_como_antes(robot, azar, monkeypatch):
    """Con la persona lejos, lo que se narra es por el móvil; con «al momento», el sueño se cumple en el acto (1.8.4, issue 85)."""
    from juego import encuentros
    p = _partida(robot)
    gente = p.dato_adulto("personas")[:3]
    for x in gente:
        p.relacion(x["id"]).update(afinidad=80, citas=10)
        p.sn_actual(x)
    uno, dos, tres = gente
    p.cfg["suenos_plazo"] = "al_momento"
    monkeypatch.setattr(encuentros, "juntos", lambda *a: False)
    azar(0.999)
    ok, texto = p.sn_dar_dinero(uno, p.sn_falta(uno))
    assert ok and "transferencia" in texto and "abraza" not in texto and "Te llega un mensaje de " in texto
    assert p.j.stats["suenos_cumplidos"] == 1
    p.relacion(dos["id"])["afinidad"] = 0                          # desde lejos, dice que no por el móvil
    p.cfg["suenos_orgullo"] = "dificil"
    azar(0.0)
    ok, texto = p.sn_dar_dinero(dos, 100)
    assert not ok and ("transferencia" in texto or "devuelve el dinero" in texto)
    p.cfg["suenos_orgullo"] = "normal"
    monkeypatch.setattr(encuentros, "juntos", lambda *a: True)     # cara a cara y al momento: como antes
    azar(0.999)
    ok, texto = p.sn_dar_dinero(tres, p.sn_falta(tres))
    assert ok and "transferencia" not in texto and p.j.stats["suenos_cumplidos"] == 2
    p.cfg["suenos_plazo"] = "unos_dias"


def test_el_plazo_de_un_sueno_pagado(robot):
    from juego.config import OPCIONES, POR_DEFECTO
    p = _partida(robot)
    assert POR_DEFECTO["suenos_plazo"] == "unos_dias" and OPCIONES["suenos_plazo"] == ["unos_dias", "al_momento", "una_semana"]
    assert all(2 <= p.sn_plazo() <= 4 for _ in range(20))
    p.cfg["suenos_plazo"] = "una_semana"
    assert p.sn_plazo() == 7
    p.cfg["suenos_plazo"] = "al_momento"
    assert p.sn_plazo() == 0
    p.cfg["suenos_plazo"] = "unos_dias"
