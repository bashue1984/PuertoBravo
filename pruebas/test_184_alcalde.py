"""1.8.4, issue 87: ser alcalde o alcaldesa. Presentarse (prestigio, antecedentes, fianza y firmas), la campaña (programa,
mítines, puerta a puerta, radio, debate y prensa; y la campaña sucia), ganar y perder, tomar el ayuntamiento sin
elecciones (el títere y la moción), el despacho y sus asuntos, el presupuesto, las ordenanzas en el pleno, las obras que
cambian la localidad, las crisis, la corrupción que acaba en juicio, las opciones y las partidas viejas."""
import json

import pytest

from juego import alcaldia as AL, catalogo_sonidos, config, opciones_dep as dep, politica as PL
from ayudas.menus import cambiar_opciones

PUEBLO = "villaseca"
PB = "puerto_bravo"


class Azar:
    """Un azar fijo: random() siempre da lo mismo; choice el primero; uniform y randint el centro."""
    def __init__(self, x=0.5):
        self.x = x

    def random(self):
        return self.x

    def choice(self, s):
        return list(s)[0]

    def uniform(self, a, b):
        return (a + b) / 2.0

    def randint(self, a, b):
        return (a + b) // 2

    def shuffle(self, s):
        pass


def _partida(robot, genero="h", **opciones):
    p = robot.nueva_partida(genero=genero)
    for k, v in dict(dict(politica_municipal="efectos", alcaldia="todo", secretos_favores=True), **opciones).items():
        p.cfg[k] = v
    p.j.dinero = 200000
    return p


def _candidato(p, mid=PUEBLO):
    """Cumple los requisitos y registra la candidatura."""
    r = p.alc_requisitos(mid)
    p.j.ciudadania = max(p.j.ciudadania, r["prestigio"] + 5)
    p._alc_sumar_firmas(mid, r["firmas"])
    assert p.alc_motivo_registro(mid) == ""
    assert p.alc_registrar(mid)
    return p.alc_cand(mid)


def _alcalde(p, mid=PUEBLO):
    """Toma posesión directamente, como si hubiera ganado con mayoría."""
    c = {"grupos": p.alc_grupos_iniciales(mid), "programa": []}
    p._alc_posesion(mid, p.alc_concejales(mid) // 2 + 1, c)
    assert p.alc_eres_alcalde(mid)
    return p.alc_l(mid)


# ====================================================================== opciones, datos, editor y sonidos
def test_las_opciones(robot):
    assert config.POR_DEFECTO["alcaldia"] == "todo" and config.OPCIONES["alcaldia"] == ["todo", "candidatura", "no"]
    assert config.OPCIONES["alcaldia_crisis"] == ["normal", "a_menudo", "pocas", "nunca"]
    assert config.POR_DEFECTO["alcaldia_sin_elecciones"] is True
    assert {"alcaldia", "alcaldia_campana", "alcaldia_crisis", "alcaldia_asuntos", "alcaldia_corrupcion", "alcaldia_sin_elecciones"} <= set(dep.FOTO)
    hechos = cambiar_opciones(robot, ("alcaldia", "alcaldia_sin_elecciones"))
    assert hechos["alcaldia"].despues == "candidatura" and hechos["alcaldia_sin_elecciones"].despues is False


def test_los_datos_y_el_editor():
    d = json.load(open("data/datos/alcaldia.json", encoding="utf-8"))
    from editor import esquema
    secs = {s[0]: s[2] for s in esquema.SECCIONES}
    for k in AL.SECCIONES:
        assert d[k] and k in secs, k
    assert set(d["alcaldia"][0]) - {"id"} == set(AL.AJ._n) | set(AL.AJ._l)
    # todo lo de los datos apunta a algo que existe
    grupos = {g["id"] for g in d["grupos_alcaldia"]}
    for x in d["localidades_alcaldia"]:
        assert set(x["grupos"]) <= grupos, x["id"]
    obras, ords = {o["id"] for o in d["obras_alcaldia"]}, {o["id"] for o in d["ordenanzas_alcaldia"]}
    for pr in d["promesas_alcaldia"]:
        cu = pr.get("cumple") or {}
        assert cu.get("obra", next(iter(obras))) in obras and cu.get("ordenanza", next(iter(ords))) in ords, pr["id"]
    delitos = {x["id"] for x in d["delitos_alcaldia"]}
    assert all(c["delito"] in delitos for c in d["corrupcion_alcaldia"])


def test_los_sonidos_existen():
    import re
    usados = set()
    for f in ("juego/alcaldia.py", "juego/menus_alcaldia.py"):
        usados |= set(re.findall(r'son\("([a-z_0-9]+)"', open(f, encoding="utf-8").read()))
    d = json.load(open("data/datos/alcaldia.json", encoding="utf-8"))
    usados |= {c["sonido"] for c in d["crisis_alcaldia"] if c.get("sonido")}
    sin = sorted(s for s in usados if catalogo_sonidos.describir(s) == "Sonido del juego.")
    assert usados and not sin, sin


# ====================================================================== presentarse
def test_presentarse(robot):
    p = _partida(robot)
    assert PUEBLO in p.alc_localidades() and PB in p.alc_localidades() and "new_calder" not in p.alc_localidades()
    assert AL.eres_alcalde(p) is None
    r = p.alc_requisitos(PUEBLO)
    p.j.ciudadania = 0
    assert "prestigio" in p.alc_motivo_registro(PUEBLO)
    p.j.ciudadania = r["prestigio"] + 5
    assert "firmas" in p.alc_motivo_registro(PUEBLO)
    # las firmas: pagadas (alguna sale falsa) y con la misión por la calle
    t = p.alc_firmas_pagar(PUEBLO, rng=Azar())
    assert t and 0 < p.alc_firmas(PUEBLO) < r["firmas"]
    assert p.alc_firmas_mision(PUEBLO, rng=Azar()) and p.mision and p.mision["def"]["id"] == "alc_firmas"
    p.mision["def"]["al_completar"]()
    p.mision = None
    assert p.alc_firmas(PUEBLO) >= r["firmas"]
    # con la policía detrás, no
    p.poner_busqueda(2)
    assert p.alc_motivo_registro(PUEBLO)
    p.limpiar_busqueda(hablar=False)
    dinero = p.j.dinero
    assert p.alc_registrar(PUEBLO) and p.alc_cand(PUEBLO) and p.j.dinero == dinero - r["fianza"]
    assert "Ya eres" in p.alc_motivo_registro("cala_brava")
    # el ayuntamiento abre su menú
    l = p.alc_despacho(PUEBLO)
    assert l is not None and p.alc_es_despacho(l)


def test_la_campana(robot):
    p = _partida(robot)
    _candidato(p)
    l = p.alc_l(PUEBLO)
    l["eleccion"] = p.dia + 2
    p._alc_dia_elecciones(PUEBLO, rng=Azar())
    ca = p.alc_campana(PUEBLO)
    assert ca and AL.JUG in ca["cands"] and len(ca["cands"]) >= 2 and p.alc_en_campana(PUEBLO)
    a0 = ca["apoyo"][AL.JUG]
    # el programa
    pid = AL.PROMESAS[0]["id"]
    assert p.alc_promesa(PUEBLO, pid) is not None
    assert pid in p.alc_cand()["programa"]
    # un mitin en un sitio con gente, puerta a puerta, la radio y el debate
    esc = p.alc_escenarios(PUEBLO)
    assert esc
    e, sitio = esc[0]
    assert p.alc_discurso(PUEBLO, e["id"], sitio.id, pid, rng=Azar())
    assert p.alc_puerta(PUEBLO, rng=Azar())
    q = p.alc_preguntas("radio", 1, rng=Azar())[0]
    p.alc_responder(PUEBLO, q["id"], 0)
    p.alc_radio_hecha(PUEBLO)
    assert p.alc_debate_fin(PUEBLO, 5, rng=Azar()) is not None
    assert p.alc_encuesta_txt(PUEBLO)
    assert ca["apoyo"][AL.JUG] != a0
    # la campaña sucia: comprar votos; si te pillan, te buscan y se anula la candidatura
    assert p.alc_comprar(PUEBLO, rng=Azar(0.99))
    p.alc_comprar(PUEBLO, rng=Azar(0.0))
    assert p.j.puntos_busqueda > 0 and p.alc_cand(PUEBLO) is None


def test_ganar_y_perder(robot):
    p = _partida(robot, genero="m")
    _candidato(p)
    p.alc_l(PUEBLO)["eleccion"] = p.dia + 1
    p._alc_dia_elecciones(PUEBLO, rng=Azar())
    ca = p.alc_campana(PUEBLO)
    for c in ca["cands"]:
        ca["apoyo"][c] = 5.0
    p.alc_cand()["extra"] = 500
    p._alc_sync(PUEBLO)
    banco = p.j.banco
    p.dia = p.alc_l(PUEBLO)["eleccion"]
    p._alc_dia_elecciones(PUEBLO, rng=Azar())
    assert p.alc_eres_alcalde(PUEBLO) and AL.eres_alcalde(p) == PUEBLO and AL.eres_alcalde(p, PUEBLO) == PUEBLO and AL.eres_alcalde(p, PB) is None
    assert p.j.banco > banco                                      # la fianza vuelve
    assert p.alc_alcalde(PUEBLO)["tu"] and p.alc_cargo("m") != p.alc_cargo("h")
    assert p.j.stats["alcaldias"] == 1
    # a las siguientes pierdes: fuera del cargo, y tus mandatos cuentan
    l = p.alc_l(PUEBLO)
    p.dia = l["eleccion"] - 1
    p._alc_dia_elecciones(PUEBLO, rng=Azar())
    ca = p.alc_campana(PUEBLO)
    assert AL.JUG in ca["cands"] and p.alc_cand()["reeleccion"]
    for g in l["grupos"]:
        l["grupos"][g] = 0.0
    for c in ca["cands"]:
        ca["apoyo"][c] = 1.0 if c == AL.JUG else 90.0
    p.alc_cand()["extra"] = -500
    p.dia = l["eleccion"]
    p._alc_dia_elecciones(PUEBLO, rng=Azar())
    assert not p.alc_eres_alcalde(PUEBLO) and AL.eres_alcalde(p) is None and p.alc_yo()["mandatos"] == 1
    assert p.alc_l(PUEBLO)["alcalde"]["nombre"]
    assert p.alc_requisitos(PUEBLO)["prestigio"] < AL.loc_def(p, PUEBLO)["prestigio"]      # la experiencia rebaja lo que piden


def test_ganar_en_puerto_bravo_con_la_politica_municipal(robot):
    p = _partida(robot)
    _candidato(p, PB)
    p.poc()["eleccion"] = p.dia + 2
    p.dia_politica(rng=Azar())
    ca = p.poc()["campana"]
    assert ca and AL.JUG in ca["cands"]
    p.alc_cand()["extra"] = 1000
    p.alc_en_campana_pb(ca, rng=Azar())
    assert ca["apoyo"][AL.JUG] > max(v for c, v in ca["apoyo"].items() if c != AL.JUG)
    p.dia = p.poc()["eleccion"]
    p.dia_politica(rng=Azar())
    assert p.poc()["alcalde"] == AL.JUG and p.alc_eres_alcalde(PB) and p.po_alcalde()["id"] == AL.JUG


# ====================================================================== sin elecciones
def test_el_titere(robot):
    p = _partida(robot)
    assert p.alc_informante(PUEBLO, rng=Azar(0.0))                 # el informante sabe algo
    assert p.alc_secreto_alcalde(PUEBLO)
    t = p.alc_titere_chantaje(PUEBLO, rng=Azar(0.99))
    assert t and p.alc_titere(PUEBLO) and p.alc_gobiernas(PUEBLO) and not p.alc_eres_alcalde(PUEBLO)
    assert AL.eres_alcalde(p) == PUEBLO
    # el hilo crece cada día; si llega al tope, cae el títere y la investigación va a por ti
    p.alc_yo()["hilo"][PUEBLO] = AL.AJ("titere_caer") - 0.1
    p._alc_dia_titere(PUEBLO, rng=Azar())
    assert not p.alc_titere(PUEBLO) and p.alc_yo()["inv"] >= AL.AJ("inv_juez")


def test_la_mocion_de_censura(robot):
    p = _partida(robot)
    mid = PUEBLO
    for _ in range(p.alc_mayoria(mid)):
        assert p.alc_mocion_comprar(mid, rng=Azar(0.99))
    assert p.alc_mocion_votos(mid) >= p.alc_mayoria(mid)
    assert p.alc_mocion(mid, titere=True, rng=Azar()) and p.alc_titere(mid)
    assert p.alc_cortar_titere(mid) and not p.alc_titere(mid)
    p.cfg["alcaldia_sin_elecciones"] = False
    assert p.alc_motivo_sombra(mid)


# ====================================================================== gobernar
def test_el_despacho_y_los_asuntos(robot):
    p = _partida(robot)
    l = _alcalde(p)
    p.cfg["alcaldia_asuntos"] = "muchos"
    p._alc_nuevo_asunto(PUEBLO, rng=Azar())
    assert len(l["asuntos"]) == 2
    movil = p.alc_asuntos(PUEBLO, movil=True)
    assert all(d.get("movil") for _, _, d in movil)
    k, a, d = p.alc_asuntos(PUEBLO)[0]
    arcas = l["arcas"]
    assert p.alc_resolver_asunto(PUEBLO, k, 0)
    assert len(l["asuntos"]) == 1 and l["arcas"] == arcas + int(d["opciones"][0].get("arcas", 0))
    # el que no atiendes se resuelve solo con su opción de «ignorar»
    l["asuntos"][0]["plazo"] = p.dia - 1
    p._alc_vencidos(PUEBLO)
    assert not l["asuntos"]
    # el despacho y el móvil se abren sin fallos
    from juego import menus_alcaldia
    menus_alcaldia.menu_despacho(p, PUEBLO)
    menus_alcaldia.menu_movil(p)
    menus_alcaldia.menu_lugar(p, p.alc_despacho(PUEBLO))
    assert p.alc_sec(PUEBLO)


def test_el_presupuesto_se_nota(robot):
    p = _partida(robot)
    _alcalde(p, PB)
    patrullas = p.po_patrullas()
    ing, gas = p.alc_cuentas(PB)
    assert p.alc_cambiar_partida(PB, "policia", 2) == 2
    assert p.po_patrullas() == patrullas + 2
    assert p.alc_cuentas(PB)[1] > gas
    p.alc_cambiar_partida(PB, "impuestos", 1)
    assert p.alc_cuentas(PB)[0] > ing and p.po_factor("impuestos") > 1.0
    # las multas, más caras en la localidad
    base = p.precio("multa_estrella", 100)
    p.alc_cambiar_partida(PB, "multas", 2)
    p.alc_actualizar_mundo()
    assert p.precio("multa_estrella", 100) > base
    # cada día entra y sale dinero de las arcas
    arcas = p.alc_l(PB)["arcas"]
    p._alc_dia_gobierno(PB, rng=Azar(0.99))
    i, g = p.alc_cuentas(PB)
    assert p.alc_l(PB)["arcas"] != arcas or i == g


def test_una_ordenanza_en_el_pleno(robot):
    p = _partida(robot)
    l = _alcalde(p)
    assert p.alc_proponer(PUEBLO, "calle_peatonal")
    assert p.alc_motivo_pleno(PUEBLO)                              # ya hay uno convocado
    assert p.alc_convencer(PUEBLO, rng=Azar(0.0))
    p.alc_pleno_mover(PUEBLO, 20)
    p.dia = l["pleno"]["dia"]
    p._alc_dia_gobierno(PUEBLO, rng=Azar(0.99))
    assert any(o["id"] == "calle_peatonal" for o in l["ordenanzas"]) and not l["pleno"]
    ef = AL.sumar(p.alc_fuentes(PUEBLO))
    assert ef["peatones"] >= 1 and ef["trafico"] <= -1


def test_una_ordenanza_en_el_pleno_de_puerto_bravo(robot):
    """En Puerto Bravo, el pleno es el de la política municipal."""
    p2 = _partida(robot)
    _alcalde(p2, PB)
    assert p2.alc_proponer(PB, "cierre_temprano") and p2.poc()["pleno"]["alc"]
    p2.alc_pleno_mover(PB, 30)
    assert p2.po_votar_pleno(rng=Azar(), hablar=False) is True
    assert any(o["id"] == "cierre_temprano" for o in p2.poc()["ordenanzas"])


def test_una_obra_que_termina_y_se_nota(robot):
    p = _partida(robot)
    l = _alcalde(p, PB)
    l["arcas"] = 1000000
    assert any(o["id"] == "parque" for o in p.alc_obras_posibles(PB))
    assert p.alc_contratar(PB, "parque")
    assert len(l["obras"]) == 1 and l["arcas"] < 1000000
    # ir a verla la adelanta
    fin = l["obras"][0]["fin"]
    assert p.alc_ver_obra(PB, 0) and p.mision["def"]["id"] == "alc_obra"
    p.mision["def"]["al_completar"]()
    p.mision = None
    assert l["obras"][0]["fin"] < fin or l["obras"][0]["fin"] == p.dia + 1
    p.dia = l["obras"][0]["fin"]
    p._alc_dia_obras(PB)
    assert not l["obras"] and l["hechas"][0]["id"] == "parque"
    assert "parque" not in [o["id"] for o in p.alc_obras_posibles(PB)]
    # se nota en la calle: más peatones donde estás
    p.mundo._alc_base = None
    antes = p.mundo.peatones
    p.alc_actualizar_mundo()
    assert p.mundo.peatones >= antes and AL.sumar(p.alc_fuentes(PB))["peatones"] >= 1
    # la obra barata con mordida: dinero para ti e investigación
    dinero, inv = p.j.dinero, p.alc_yo()["inv"]
    assert p.alc_contratar(PB, "alumbrado", barata=True, mordida=True, rng=Azar(0.0))
    assert p.j.dinero > dinero and p.alc_yo()["inv"] > inv and l["obras"][-1]["defecto"]


def test_las_obras_de_pueblo_y_de_ciudad(robot):
    p = _partida(robot)
    _alcalde(p)
    ids = {o["id"] for o in p.alc_obras_posibles(PUEBLO)}
    assert "regadio" in ids and "parque" not in ids


def test_una_crisis(robot):
    p = _partida(robot)
    l = _alcalde(p)
    l["arcas"] = 50000
    c = p.alc_nueva_crisis(PUEBLO, "temporal", rng=Azar())
    assert c and l["crisis"]
    assert p.alc_resolver_crisis(PUEBLO, 0) and l["crisis"] is None and l["arcas"] < 50000
    # si nadie decide, pasa lo peor
    p.alc_nueva_crisis(PUEBLO, "temporal", rng=Azar())
    l["crisis"]["plazo"] = p.dia - 1
    p._alc_vencidos(PUEBLO)
    assert l["crisis"] is None and l["temporales"]
    p.cfg["alcaldia_crisis"] = "nunca"
    for _ in range(5):
        p._alc_dia_gobierno(PUEBLO, rng=Azar(0.0))
    assert l["crisis"] is None


def test_la_corrupcion_acaba_en_juicio(robot):
    p = _partida(robot, justicia_carcel=True)
    _alcalde(p)
    dinero = p.j.dinero
    assert p.alc_corromper(PUEBLO, "recalificacion") and p.j.dinero > dinero
    yo = p.alc_yo()
    assert yo["inv"] > 0 and yo["delitos"]
    yo["inv"] = AL.AJ("inv_juez") + 5                            # (sin corrupción de cada día, la investigación se enfría un poco)
    p._alc_dia_inv(rng=Azar())
    assert yo["causa"] and p.jus()["causa"]["situacion"] == "libertad"
    assert any(c["id"].startswith("alc_") for c in p.jus()["causa"]["cargos"])
    # sale el juicio: culpable. Fuera del cargo e inhabilitación
    p.jus()["causa"] = None
    p.jus()["condenas"] = int(p.jus().get("condenas", 0)) + 1
    p._alc_revisar_causa()
    assert not p.alc_eres_alcalde(PUEBLO) and yo["inhabilitado"] > p.dia and not yo["causa"]
    assert "inhabilitad" in p.alc_motivo_registro(PUEBLO)


def test_la_corrupcion_sin_juicio(robot):
    p = _partida(robot, justicia_carcel=False)
    _alcalde(p)
    p.alc_corromper(PUEBLO, "recalificacion")
    p.alc_yo()["inv"] = AL.AJ("inv_juez") + 5
    p._alc_dia_inv(rng=Azar())
    assert not p.alc_eres_alcalde(PUEBLO) and p.alc_yo()["inhabilitado"] > p.dia


def test_el_periodista(robot):
    p = _partida(robot)
    _alcalde(p)
    p.alc_corromper(PUEBLO, "vista_gorda_puerto")
    yo = p.alc_yo()
    yo["inv"] = AL.AJ("inv_periodista")
    p._alc_dia_inv(rng=Azar())
    assert yo["periodista"]
    assert p.alc_periodista("limpiar") and not p.alc_l(PUEBLO)["corrupcion"] and not yo["periodista"]


# ====================================================================== opciones y partidas viejas
def test_la_opcion_apagada_y_el_servidor(robot):
    p = _partida(robot, alcaldia="no")
    assert p.alc_motivo_registro(PUEBLO) and not p.alc_es_despacho(p.alc_despacho(PUEBLO))
    assert AL.eres_alcalde(p) is None
    p.dia_alcaldia(rng=Azar())
    assert not p.alc_l(PUEBLO)["campana"]
    p.cfg["alcaldia"] = "todo"
    p.cfg["politica_municipal"] = "noticias"
    assert AL.nivel(p) == "no"
    p.cfg["politica_municipal"] = "efectos"
    p.cfg["alcaldia"] = "candidatura"
    _alcalde(p)
    assert not AL.gobierno(p) and p.alc_cambiar_partida(PUEBLO, "policia", 1) is None and not p.alc_contratar(PUEBLO, "regadio")
    p.cfg["alcaldia"] = "todo"
    p.en_servidor = True
    try:
        assert AL.nivel(p) == "no" and AL.eres_alcalde(p) is None
    finally:
        p.en_servidor = False


def test_una_partida_vieja_carga(robot):
    p = _partida(robot)
    _alcalde(p)
    d = json.loads(json.dumps(p.a_dict()))
    assert d["poder_ciudad"]["alcaldias"][PUEBLO]["jugador"]
    p.cargar_dict(json.loads(json.dumps(d)))
    assert p.alc_eres_alcalde(PUEBLO)
    # una de la 1.8.3, sin nada de la alcaldía
    d["poder_ciudad"].pop("alcaldias", None)
    for k in ("jugador", "j"):
        if isinstance(d.get(k), dict) and isinstance(d[k].get("poder"), dict):
            d[k]["poder"].pop("alcaldia", None)
    p3 = p
    p3.cargar_dict(d)
    assert not p3.alc_eres_alcalde(PUEBLO) and p3.alc_l(PUEBLO)["obras"] == [] and p3.alc_yo()["mandatos"] == 0
    p3.dia_alcaldia(rng=Azar())


@pytest.mark.parametrize("g", ["h", "m"])
def test_hombres_y_mujeres(robot, g):
    p = _partida(robot, genero=g)
    _alcalde(p, PB)
    assert p.alc_alcalde(PB)["genero"] == g and p.alc_persona()["genero"] == g and p.alc_persona()["cargo"] == p.alc_cargo(g)
    assert PL.JUG == AL.JUG
