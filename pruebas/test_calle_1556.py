"""Lo que pidió el foro en el mensaje 1556: los animales extraviados en el radar y sin sonar sin fin, el sonido de lo que ya
no está en el suelo, los saludos según la hora, que limpien quienes viven contigo, devolver en persona lo perdido, los asaltos
a casas y comercios, huir a nado, taparse la cara y que te secuestre una banda."""
import pytest

from juego import captura, casa_limpia, config, gente as G, huida_agua, mascaras, opciones_dep, sucesos_entorno as SE
from juego.entidades import Objeto, Persona
from pruebas.ayudas import al_juego, elegir, partida, texto
from pruebas.ayudas.menus import cambiar_opciones

NUEVAS = ("limpieza_convive", "persecucion_agua", "asaltos_locales", "mascaras", "captura_bandas", "captura_trato", "animales_sueltos", "devolver_perdido")


class Canal:
    def __init__(self):
        self.vivo = True

    def parar(self, *a, **k):
        self.vivo = False

    def __getattr__(self, n):
        return lambda *a, **k: None


def _textos(robot):
    return [texto(o) for o in robot.app.pila[-1].opciones]


def _campo(p):
    """En la granja de Villaseca, con un cerdo escapado."""
    g = p.lugares["vs_granja"]
    p.cambiar_mapa("villaseca", g.x + 3, g.y)
    p.evento = None
    p.sis.sucesos_entorno.empezar(next(s for s in p.datos["sucesos"] if s["id"] == "cerdo_escapado"))
    return p.evento


# ====================================================================== opciones
def test_cada_mecanica_tiene_su_opcion_explicada_y_en_la_foto(robot):
    for k in NUEVAS:
        assert config.POR_DEFECTO[k] in config.OPCIONES[k] and k in opciones_dep.FOTO
    for c in cambiar_opciones(robot, NUEVAS, con={"limpiar_casa": "suave"}).values():
        assert c.ayuda and c.antes != c.despues


# ====================================================================== animales extraviados
def test_el_animal_sale_en_el_radar_y_su_sonido_se_espacia_si_no_vas(robot, monkeypatch):
    p = partida(robot)
    ev = _campo(p)
    o = ev["objeto"]
    assert o in p.objetos and o.tipo == "animal_suelto" and "radar" in robot.dicho()
    sis = p.sis.sucesos_entorno
    monkeypatch.setattr(SE.random, "uniform", lambda a, b: 1.0)
    esperas = []
    for _ in range(12):
        assert sis._se_oye(ev, 5, 200)
        esperas.append(ev["t_son"])
    assert esperas[0] == 5 and esperas == sorted(esperas) and 30 < esperas[-1] <= 5 * SE.AJ("son_max")
    assert sis._se_oye(ev, 5, 10) and ev["t_son"] == 5            # de cerca, seguido otra vez
    p.cfg["animales_sueltos"] = "solo_cerca"
    assert not sis._se_oye(ev, 5, 200) and sis._se_oye(ev, 5, 10)
    p.cfg["animales_sueltos"] = "seguido"
    sis._se_oye(ev, 5, 200)
    sis._se_oye(ev, 5, 200)
    assert ev["t_son"] == 5


def test_al_cogerlo_o_acabar_ya_no_esta_en_el_radar(robot):
    p = partida(robot)
    ev = _campo(p)
    o = ev["objeto"]
    p.recoger(o)
    assert o not in p.objetos and ev["fase"] == "elegir"
    al_juego(robot)
    ev = _campo(p)
    o = ev["objeto"]
    p.sis.sucesos_entorno.terminar(ev, "Fin.")
    assert o not in p.objetos and p.evento is None


# ====================================================================== lo que sigue sonando
def test_lo_que_ya_no_esta_en_el_suelo_deja_de_sonar(robot):
    p = partida(robot)
    o = Objeto("dinero", "Dinero", p.j.x + 2, p.j.y)
    o.canal = c = Canal()
    p.objetos.append(o)
    p.objetos_sonando()
    p.objetos.remove(o)                                          # lo recoge quien sea
    p.objetos_sonando()
    assert not c.vivo and o.canal is None


# ====================================================================== los saludos
def test_los_saludos_van_con_la_hora():
    def de(h):
        return set(G.saludos_de_la_hora(G.lista("frases"), h))
    assert "Buenos días." in de(9) and "Buenos días." not in de(2) | de(22) | de(17)
    assert "Buenas tardes." in de(17) and "Buenas noches." in de(23) & de(2)
    assert "Qué calor hace hoy." not in de(3)
    for h in range(24):
        f = G.frase_calle(h * 60 + 5)
        assert f and "|" not in f.replace("[o|a]", "") and not f[0].isdigit()


# ====================================================================== limpiar entre todos
def _hogar(robot, afinidad):
    p = partida(robot, dinero=5000, limpiar_casa="suave")
    casa = p.lugares["casa_abuela"]
    if casa.id not in p.j.propiedades:
        p.j.propiedades.append(casa.id)
    p.j.convive, p.j.convive_casa = "x", casa.id
    pers = {"id": "x", "nombre": "Vera", "genero": "m"}
    p.conviviente = lambda: pers
    p.relacion = lambda pid: {"afinidad": afinidad}
    cl = p.sis.casa_limpia
    for t in cl.tareas():
        cl._casa(casa.id)[t["id"]] = 80.0
    return p, casa, cl, pers


def test_quien_vive_contigo_limpia_segun_como_es_y_como_os_llevais(robot, monkeypatch):
    p, casa, cl, pers = _hogar(robot, 90)
    bien = cl.ganas(pers)
    p.relacion = lambda pid: {"afinidad": 5}
    assert bien > cl.ganas(pers)
    p.cfg["limpieza_convive"] = "mucho"
    assert cl.ganas(pers) > 0
    monkeypatch.setattr(casa_limpia.random, "random", lambda: 0.0)
    antes = cl.media(casa.id)
    cl._limpian(casa.id)
    assert "Vera ha estado limpiando" in robot.dicho() and cl.media(casa.id) < antes
    p.cfg["limpieza_convive"] = "no"
    antes = cl.media(casa.id)
    cl._limpian(casa.id)
    assert cl.media(casa.id) == antes


def test_se_lo_pides_una_vez_al_dia_y_si_no_quiere_puede_pagar_una_empresa(robot, monkeypatch):
    p, casa, cl, pers = _hogar(robot, 90)
    monkeypatch.setattr(casa_limpia.random, "random", lambda: 0.0)
    cl.menu(casa)
    elegir(robot, "Pedirle a Vera que limpie")
    assert "ya me pongo yo" in robot.dicho() and not any(t.startswith("Pedirle") for t in _textos(robot))
    al_juego(robot)
    for t in cl.tareas():
        cl._casa(casa.id)[t["id"]] = 90.0
    monkeypatch.setattr(cl, "ganas", lambda pers: 0.0)
    dinero = p.j.dinero
    cl._limpian(casa.id)
    assert cl.media(casa.id) == 0 and p.j.dinero == dinero and "empresa de limpieza" in robot.dicho()


# ====================================================================== devolver en persona
def _buena(p, ident):
    b = next(x for x in p.datos["buenas_acciones"] if x["id"] == ident)
    return b, next(o for o in b["opciones"] if o.get("llevar"))


@pytest.mark.parametrize("ident", ["cartera", "movil"])
def test_lo_perdido_se_devuelve_en_persona_con_el_gps(robot, monkeypatch, ident):
    p = partida(robot, dinero=100)
    b, o = _buena(p, ident)
    monkeypatch.setattr(SE.random, "random", lambda: 0.0)
    p.sis.sucesos_entorno.decidir_buena(b, o)
    ev = p.evento
    assert ev["fase"] == "llevar" and ev["perdido"] and p.gps
    conocidos = len(p.j.conocidos)
    l = ev["destino"]
    p.j.x, p.j.y = l.x, l.y
    p.sis.sucesos_entorno.paso(ev, 0.1)
    assert p.evento is None and p.j.dinero > 100 and len(p.j.conocidos) == conocidos + 1
    assert ev["dueno"].split()[0] in robot.dicho() and "{" not in robot.dicho()[-1500:]


def test_con_la_opcion_en_el_momento_se_resuelve_alli(robot):
    p = partida(robot, devolver_perdido="al_momento")
    b, o = _buena(p, "movil")
    p.sis.sucesos_entorno.decidir_buena(b, o)
    assert p.evento is None and "teléfono" not in str(p.gps)


# ====================================================================== asaltos
def _asalto(p, ident):
    s = next(x for x in p.datos["sucesos"] if x["id"] == ident)
    l = next(l for l in p.mundo.lugares.values() if l.tipo in s["en_lugar"])
    p.j.x, p.j.y = p.mundo.punto_libre(l.x + 60, l.y)
    return s


@pytest.mark.parametrize("ident", ["asalto_casa", "asalto_tienda", "asalto_grande"])
def test_un_asalto_pasa_a_la_puerta_de_un_sitio_y_pararlo_no_es_delito(robot, ident):
    p = partida(robot)
    p.cfg["sucesos"] = True
    p.reloj = 12 * 60
    s = _asalto(p, ident)
    a = p.sis.asaltos
    assert s in p.sucesos_posibles()
    p.cfg["asaltos_locales"] = "nunca"
    assert s not in p.sucesos_posibles()
    p.cfg["asaltos_locales"] = "normales"
    p.nar_bloquea = lambda: False
    p.sucesos_posibles = lambda: [s]
    p.t_evento = 0
    p._eventos(0.1)
    ev = p.evento
    assert a.lugar.tipo in s["en_lugar"] and a.lugar.nombre in robot.dicho()
    lo, hi = s["cuantos"]
    assert lo <= len(ev["personas"]) <= hi and all(e.agresor and e.hostil for e in ev["personas"])
    for e in ev["personas"]:
        e.muerto = True
    p._eventos(0.1)
    assert p.evento is None and p.j.stats["asaltos_parados"] == 1 and p.j.estrellas == 0 and "{" not in robot.dicho()[-1500:]


# ====================================================================== huir a nado
def _al_agua(robot, estrellas, **cfg):
    p = partida(robot, tranquila=False, **cfg)
    p.cfg["sin_policia"] = False
    p.cambiar_mapa("mar", 1000, 1000)
    p.j.veh, p.nadando, p.buceando = None, True, False
    p.poner_busqueda(estrellas)
    p.j.estrellas = estrellas
    return p, p.sis.huida_agua


def test_a_nado_te_siguen_con_lanchas_y_mas_deprisa_cuanto_mas_te_busquen(robot):
    esperas = {}
    p, h = _al_agua(robot, 2)
    for n in (2, 5):
        p.j.estrellas = n
        h.fin()
        h.paso(0.1)
        assert h.en_curso and p._pol_lanchas_valen()
        esperas[n] = p.pol_t["lancha"] - p.t
    assert esperas[5] < esperas[2] and h.lanchas(1) == huida_agua.AJ.entero("lanchas_5") and h.heli() and h.disparan()
    p.j.estrellas = 2
    assert h.lanchas(9) == 1 and not h.heli() and not h.disparan()
    p.cfg["persecucion_agua"] = "no"
    h.paso(0.1)
    assert not h.en_curso


def test_bajo_el_agua_no_te_ven_y_con_el_propulsor_les_pierdes_antes(robot, monkeypatch):
    p, h = _al_agua(robot, 3)
    h.paso(0.1)
    assert h.contacto() is True and h.ritmo() == 1.0
    visto = p.pos()
    p.buceando = True
    for _ in range(4):
        h.paso(1.0)
    p.j.x += 50
    assert h.oculto() and h.contacto() is False and h.donde() != p.pos() and h.donde()[1] == visto[1] and "no te ven" in robot.dicho()
    monkeypatch.setattr(p, "con_propulsor", lambda: False)
    sin = h.ritmo()
    monkeypatch.setattr(p, "con_propulsor", lambda: True)
    assert h.ritmo() > sin > 1
    monkeypatch.setattr(p, "pol_radio_oye", lambda: True)
    monkeypatch.setattr(huida_agua.AJ, "frase", lambda k, **kw: huida_agua.AJ.l[k][0])
    h.al_perderte()
    assert "Se ha tirado al mar" in robot.dicho() and not h.en_curso


def test_si_la_lancha_se_queda_a_tu_lado_te_sacan_del_agua(robot, monkeypatch):
    p, h = _al_agua(robot, 3)
    h.paso(0.1)
    cogido = []
    monkeypatch.setattr(p, "detener", lambda **k: cogido.append(k))
    monkeypatch.setattr(p, "_fin_agua", lambda *a, **k: None)

    class Lancha:
        muerto = False

        def dist(self, x, y):
            return 2.0
    monkeypatch.setattr(p, "pol_lanchas", [Lancha()])
    for _ in range(12):
        h.paso(0.5)
        if cogido:
            break
    assert cogido and "bichero" in robot.dicho()


def test_un_rato_a_nado_con_la_policia_detras_sin_errores(robot):
    p, h = _al_agua(robot, 5)
    for _ in range(40):
        p.j.salud = 100
        robot.frames(20)
        if p.pol_lanchas:
            break
        p.t += 1
    assert p.pol_lanchas or p.transicion or p.mundo.tipo != "mar"


# ====================================================================== la cara tapada
def _tapado(robot, **cfg):
    p = partida(robot, dinero=1000, **cfg)
    m = p.sis.mascaras
    return p, m


@pytest.mark.parametrize("genero", ["h", "m"])
def test_se_compra_se_pone_y_se_gasta(robot, genero):
    p, m = _tapado(robot)
    p.j.genero = genero
    ropa = next(l for l in p.lugares.values() if l.tipo == "ropa")
    assert m.opciones_lugar(ropa) and not m.opciones_lugar(p.lugares["casa_abuela"])
    m.menu_compra("ropa")
    assert not any("careta" in t for t in _textos(robot))        # esa solo en el contrabando
    elegir(robot, "Un pasamontañas")
    assert m.j.mascaras.tienes["pasamontanas"] == 10 and p.j.dinero == 965
    al_juego(robot)
    from juego import disfraces
    disfraces.menu_movil(p)
    elegir(robot, "Ponerte un pasamontañas")
    assert m.puesta()["id"] == "pasamontanas"
    al_juego(robot)
    for _ in range(10):
        p.t += 100
        m._gastar(20)
    assert m.puesta() is None and not m.j.mascaras.tienes and "se ha roto" in robot.dicho().lower()


def test_con_la_cara_tapada_el_vecino_no_sabe_quien_eres_y_sin_ella_a_veces_te_reconoce(robot, monkeypatch):
    p, m = _tapado(robot)
    p.cfg["sin_policia"] = False
    p.personas[:] = [Persona("civil", p.j.x + 3, p.j.y, "Vecina")]
    p.cfg["testigos"] = "momento"
    monkeypatch.setattr(mascaras.random, "random", lambda: 0.0)
    m.j.mascaras.tienes, m.j.mascaras.puesta = {"pasamontanas": 10}, "pasamontanas"
    p.delito(30, "una prueba")
    assert p.j.puntos_busqueda == 0 and m.nombre_callado() and m.factor_vigilancia() < 1
    agente = Persona("policia", p.j.x + 5, p.j.y, "Agente")
    p.personas.append(agente)
    p.delito(30, "una prueba")
    assert p.j.puntos_busqueda > 0                               # delante de un agente no vale
    p.personas.remove(agente)
    p.j.puntos_busqueda = 0
    m.j.mascaras.puesta = ""
    p.t += 1000
    antes = p.j.ciudadania
    p.delito(30, "una prueba")
    assert p.j.puntos_busqueda > 0 and p.j.ciudadania < antes and ("reconocido" in robot.dicho() or "esa cara" in robot.dicho())


def test_un_agente_sospecha_de_quien_va_tapado(robot):
    p, m = _tapado(robot, mascaras_agente="busca")               # lo de antes; que te lo pida, en test_1811_cara_y_112.py
    p.cfg["sin_policia"] = False
    m.j.mascaras.tienes, m.j.mascaras.puesta = {"media": 3}, "media"
    p.personas[:] = [Persona("policia", p.j.x + 4, p.j.y, "Agente")]
    m._al_tiempo(dt=1)
    assert "cara tapada" in robot.dicho() and p.j.puntos_busqueda == 0
    for _ in range(6):
        m._al_tiempo(dt=1)
    assert p.j.puntos_busqueda > 0


def test_a_los_tuyos_se_les_reconoce_si_van_a_cara_descubierta(robot, monkeypatch):
    p, m = _tapado(robot)
    m.j.mascaras.tienes, m.j.mascaras.puesta = {"pasamontanas": 10}, "pasamontanas"
    p.personas[:] = [Persona("aliado", p.j.x + 2, p.j.y, "Uno")]
    monkeypatch.setattr(mascaras.random, "random", lambda: 0.0)
    assert not m.te_tapa(20) and "a los tuyos" in robot.dicho()
    m.j.mascaras.banda = 5
    p.t += 100
    assert m.te_tapa(20) and m.j.mascaras.banda == 4


# ====================================================================== te secuestra una banda
def _odiado(robot, **cfg):
    p = partida(robot, dinero=1000, **cfg)
    n = next(b["nombre"] for b in p.datos["bandas"] if b["nombre"] not in p._fp_bandas_ok())
    p.j.rep_bandas = {n: -80}
    p.dar_arma("pistola", 30)
    p.dia += 100
    return p, n, p.sis.captura


def _azar(monkeypatch, v):
    monkeypatch.setattr(captura.random, "random", lambda: v)


@pytest.mark.parametrize("genero", ["h", "m"])
def test_te_cogen_te_desarman_y_escapas_buscando_lo_tuyo(robot, monkeypatch, genero):
    p, n, c = _odiado(robot)
    p.j.genero = genero
    assert c.puede() and n in c.bandas()
    c.al_paso(n)
    _azar(monkeypatch, 0.99)
    elegir(robot, "Ir con ellos")
    assert c.j.captura.preso and list(p.j.armas) == ["punos"] and p.j.dinero == 400 and not c.puede()
    assert "[" not in robot.dicho()[-800:]
    for _ in range(9):
        if c.j.captura.preso["cuerdas"] >= 100:
            break
        elegir(robot, "Aflojar las cuerdas")
    _azar(monkeypatch, 0.0)
    monkeypatch.setattr(c, "_ellos", lambda aguanta: "")
    elegir(robot, "Buscar tus cosas")
    elegir(robot, "Escapar por detrás con tus cosas")
    assert not c.j.captura.preso and p.j.dinero == 1000 and "pistola" in p.j.armas and robot.app.pila[-1] is p


def test_si_escapas_sin_tus_cosas_puedes_volver_a_por_ellas(robot, monkeypatch):
    p, n, c = _odiado(robot)
    c.encerrar(n, "frases_vas")
    c.j.captura.preso["cuerdas"] = 100
    c.menu.refrescar(False)
    _azar(monkeypatch, 0.0)
    elegir(robot, "Escapar por detrás, sin tus cosas")
    assert not c.j.captura.preso and c.j.captura.cosas["dinero"] == 600 and "siguen allí" in robot.dicho()
    from juego import menus_crimen
    menus_crimen.menu(p)
    elegir(robot, "Recuperar lo que te quitó")
    assert p.mision and p.mision["def"]["id"] == "recuperar_cosas"
    p.mision["def"]["al_completar"]()
    assert p.j.dinero == 1000 and "pistola" in p.j.armas and not c.j.captura.cosas


def test_pasados_los_dias_se_lo_reparten(robot):
    p, n, c = _odiado(robot)
    c.j.captura.cosas = {"banda": n, "lugar": "x", "hasta": p.dia - 1, "armas": {}, "dinero": 5}
    c._al_dia()
    assert not c.j.captura.cosas and "repartido" in robot.dicho()


def test_quitarle_el_arma_a_uno_y_salir_peleando(robot, monkeypatch):
    p, n, c = _odiado(robot)
    c.encerrar(n, "frases_vas")
    c.j.captura.preso["cuerdas"] = 100
    c.menu.refrescar(False)
    _azar(monkeypatch, 0.0)
    elegir(robot, "Quitarle el arma")
    assert "pistola" in p.j.armas and not c.j.captura.preso
    assert len([e for e in p.personas if e.hostil and e.agresor]) == captura.AJ.entero("guardias")


def test_los_tuyos_te_rescatan_antes_cuanto_mas_leales(robot, monkeypatch):
    p, n, c = _odiado(robot)
    c.j.captura.preso = {"banda": n, "lugar": "", "horas": 5, "cuerdas": 0, "pista": 0, "cosas": False}
    monkeypatch.setattr(p, "banda_fichas", lambda: [{"n": "Bruno", "lealtad": 100}])
    _azar(monkeypatch, captura.AJ("rescate_pct") * 2 / 100 - 0.01)
    assert c._llegan() == "Bruno"
    monkeypatch.setattr(p, "banda_fichas", lambda: [{"n": "Bruno", "lealtad": 20}])
    assert c._llegan() == ""


def test_el_trato_suave_no_pega_el_normal_no_mata_y_el_duro_si(robot, monkeypatch):
    p, n, c = _odiado(robot, captura_trato="suave")
    p.cfg["invulnerable"] = False
    monkeypatch.setattr(p, "banda_fichas", lambda: [])
    c.encerrar(n, "frases_vas")
    _azar(monkeypatch, 0.9)
    p.j.salud = 100
    for trato, tocado in (("suave", False), ("normal", True)):
        p.cfg["captura_trato"] = trato
        p.j.salud = 100
        c._ellos(False)
        assert (p.j.salud < 100) is tocado
    p.j.salud = 16
    for _ in range(5):
        c._ellos(False)
    assert p.j.salud == captura.AJ("salud_minima")
    muerto = []
    monkeypatch.setattr(p, "morir", lambda: muerto.append(1))
    p.cfg["captura_trato"] = "duro"
    c.j.captura.preso["horas"] = 99
    _azar(monkeypatch, 0.0)
    c._ellos(False)
    assert muerto and not c.j.captura.preso


def test_se_puede_pagar_y_si_tardas_te_sueltan(robot, monkeypatch):
    p, n, c = _odiado(robot)
    c.encerrar(n, "frases_vas")
    p.j.banco = 0
    assert c.pagar() == captura.AJ.l["frases_no_pagas"][0] and c.j.captura.preso
    p.j.banco = 100000
    antes = p.rep_banda(n)
    elegir(robot, "Ofrecerles", refrescar=True)
    assert not c.j.captura.preso and p.j.banco < 100000 and p.rep_banda(n) > antes
    c.encerrar(n, "frases_vas")
    c.j.captura.preso["horas"] = 99
    monkeypatch.setattr(p, "banda_fichas", lambda: [])
    c._ellos(False)
    assert not c.j.captura.preso


def test_guardado_dentro_al_volver_sigues_alli(robot):
    p, n, c = _odiado(robot)
    c.encerrar(n, "frases_vas")
    c._salir_menu()
    assert p.j.a_dict()["captura_preso"]["banda"] == n and robot.app.pila[-1] is p
    c._al_tiempo(1, 0.1)
    assert "En manos de" in str(robot.app.pila[-1].titulo() if callable(robot.app.pila[-1].titulo) else robot.app.pila[-1].titulo)
    robot.app.cerrar(robot.app.pila[-1])
    c.al_caer()
    assert not c.j.captura.preso


def test_con_no_o_sin_odio_no_pasa(robot):
    p, n, c = _odiado(robot)
    p.cfg["captura_bandas"] = "no"
    assert not c.puede()
    p.cfg["captura_bandas"] = "normal"
    p.j.rep_bandas[n] = -30
    assert not c.puede()
