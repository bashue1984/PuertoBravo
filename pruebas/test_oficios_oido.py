"""Los oficios que se trabajan de oído, jugados con las teclas como una persona: electricista, cerrajero, veterinario,
centralita y locutor; lo que se cobra, los ascensos, las bajas y las suspensiones; el contrato fijo; lo aprendido fuera del
trabajo; la empresa propia; las opciones; el editor y guardar y cargar."""
import json
import os

import pygame
import pytest

from juego import contenido, empresa_oficio as EO, mundo, oficios_oido as OO, oido_centralita as OC, oido_datos as D, rutas
from juego.entidades import Jugador
from juego.menus import Menu
from pruebas.ayudas import al_juego, elegir, partida, texto
from pruebas.ayudas.menus import cambiar_opcion

CLAVES = ("oficios_oido", "oido_dificultad", "oido_reloj", "oido_palabras", "oido_consecuencias", "oido_empresa")
TITULO = {"electricista": "electricidad", "cerrajero": "cerrajeria", "veterinario": "aux_veterinaria", "centralita": "centralita", "locutor": "locucion"}
IZQ, DER, ARR, ABA, ESP, INTRO = pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN, pygame.K_SPACE, pygame.K_RETURN


def _con_titulo(p, *ids):
    for i in ids:
        p.j.titulos[i] = {"ok": True}


def _turno(robot, ident, semilla=3, titulo=True, **opciones):
    p = partida(robot, dinero=1000, **opciones)
    if titulo:
        _con_titulo(p, TITULO[ident])
    t = p.sis.oficios_oido.jornada(D.oficio(ident), None, semilla)
    assert robot.app.pila[-1] is t or isinstance(robot.app.pila[-1], Menu)
    return p, t


def _electricista(robot, t, bien=True):
    """Un cuadro entero: se buscan los circuitos malos, se corta la luz, se arreglan y se da."""
    hechos, malos = len(t.notas), dict(t.averias)
    robot.tecla(ESP)
    for i, av in sorted(malos.items()):
        while t.i != i:
            robot.tecla(DER if t.i < i else IZQ)
        robot.tecla(INTRO)
        elegir(robot, av["arreglo"])
    if bien:
        robot.tecla(ESP)
        assert len(t.notas) == hechos + 1


def _pines(robot, t):
    for i, h in enumerate(t.buenos):
        while t.i != i:
            robot.tecla(DER)
        while t.pines[i] < h:
            robot.tecla(ARR)
    robot.tecla(INTRO)


def _cerrajero(robot, t):
    vive = t.caso["vive"]
    elegir(robot, "Pedir que demuestre")
    if not vive:
        return elegir(robot, "Negarte")
    elegir(robot, "Abrirle")
    _pines(robot, t)


def _veterinario(robot, t):
    while t.mal["zona"] != ("corazon", "pulmones", "barriga", "patas", "boca")[t.i]:
        robot.tecla(DER)
    robot.tecla(ESP)
    robot.tecla(ABA)
    dosis = int(t.mal["dosis"]) * t.peso
    robot.tecla(INTRO)
    elegir(robot, t.mal["nombre"])
    elegir(robot, f"{dosis} miligramos")


def _accion(robot, t, trozo):
    k = next(i for i, (x, _) in enumerate(t.acciones()) if trozo in x)
    while t.k != k:
        robot.tecla(ABA)
    robot.tecla(INTRO)


def _llamada(robot, t):
    if not t.lineas:
        t.paso(0.01)
    x = t.actual()
    if x["nervios"]:
        _accion(robot, t, "Tranquilizar")
    _accion(robot, t, "qué pasa")
    if x["c"]["broma"]:
        return _accion(robot, t, "broma")
    _accion(robot, t, "dónde")
    t.ocupadas = {u: [] for u in t.ocupadas}
    _accion(robot, t, OC.unidad_txt(x["c"]["unidad"]))
    if robot.app.pila[-1] is not t and not t.hecho:
        elegir(robot, x["lugar"])


def _tramo(robot, t):
    hechos = len(t.notas)
    if t.clase == "cancion":
        t.paso(t.dura)
        robot.tecla(ESP)
    elif t.clase == "nivel":
        while t.nivel != 5:
            robot.tecla(ARR if t.nivel < 5 else ABA)
        robot.tecla(INTRO)
    elif t.clase == "directo":
        while len(t.notas) == hechos:
            if t.corta >= 0 and t.n == t.corta - 1:
                robot.tecla(ESP)
            else:
                t.paso(D.AJ("fragmento_segundos") + 0.01)
    else:
        bien = max(t.x["opciones"], key=lambda o: o["nota"])
        elegir(robot, bien["texto"])
    assert len(t.notas) == hechos + 1


JUGAR = {"electricista": _electricista, "cerrajero": _cerrajero, "veterinario": _veterinario, "centralita": _llamada, "locutor": _tramo}


@pytest.mark.parametrize("ident", list(JUGAR))
@pytest.mark.parametrize("dif", D.DIFICULTADES)
def test_un_turno_entero_bien_hecho_se_cobra(robot, ident, dif):
    p, t = _turno(robot, ident, oido_dificultad=dif)
    while not t.hecho:
        JUGAR[ident](robot, t)
    r = p.sis.oficios_oido.registro(ident)
    assert len(t.notas) == t.total and t.media() == 100 and r["jornadas"] == r["bien"] == 1, t.notas
    assert p.j.dinero == 1000 + D.oficio(ident)["paga"]
    assert "Acaba tu jornada" in robot.dicho()
    assert p.sis.oficios_oido.jornada(D.oficio(ident)) is None and "Hoy ya has hecho tu jornada" in robot.dicho()


# ---------------------------------------------------------------------- cada uno, cuando sale mal
def test_tocar_con_corriente_da_calambre_y_dos_traen_la_baja(robot):
    p, t = _turno(robot, "electricista")
    salud = p.j.salud
    robot.tecla(INTRO)
    robot.tecla(INTRO)
    assert p.j.salud == salud - 2 * D.AJ("calambre_salud") and t.accidentes == 2 and "Calambrazo" in robot.dicho()
    while not t.hecho:
        _electricista(robot, t)
    assert p.j.oficios_oido.baja == p.dia + 2
    p.dia += 1
    assert "de baja" in p.sis.oficios_oido.motivo(D.oficio("electricista"))
    p.dia += 1
    assert p.sis.oficios_oido.motivo(D.oficio("electricista")) == ""


def test_sin_consecuencias_no_hay_dano_ni_baja(robot):
    p, t = _turno(robot, "electricista", oido_consecuencias="no")
    salud = p.j.salud
    robot.tecla(INTRO)
    robot.tecla(INTRO)
    while not t.hecho:
        _electricista(robot, t)
    assert p.j.salud == salud and p.j.oficios_oido.baja == -1 and t.notas[0] < 100


def test_el_circuito_malo_se_distingue_y_sin_luz_no_suena(robot):
    _, t = _turno(robot, "electricista")
    dichos = {i: None for i in range(len(t.nombres))}
    for i in dichos:
        t.i = i
        dichos[i] = t.palabras()
    sanos = {v for i, v in dichos.items() if i not in t.averias}
    assert len(sanos) == 1 and not sanos & {dichos[i] for i in t.averias}
    robot.tecla(ESP)
    assert "no suena nada" in t.palabras()
    robot.tecla(ESP)                                             # se da la luz con la avería dentro: sigue el trabajo
    assert not t.notas and "Queda avería" in robot.dicho()


def test_el_pin_hace_clic_en_su_sitio_y_a_la_tercera_se_rompe(robot, monkeypatch):
    p, t = _turno(robot, "cerrajero")
    while not t.caso["vive"]:
        t.nuevo()
        robot.app.pila[-2:-1] = []
    elegir(robot, "Abrirle")
    oidos = []
    monkeypatch.setattr(t, "son", lambda n, **k: oidos.append(n))
    for h in range(1, t.buenos[0] + 1):
        robot.tecla(ARR)
        assert (oidos[-1] == "cerradura_pin") == (h == t.buenos[0])
    for _ in range(3):
        robot.tecla(INTRO)
    assert "cerradura_rota" in oidos and t.gastos == D.AJ("multa_rota") and t.notas == [D.AJ("nota_rota")]


def test_abrir_a_un_ladron_queda_en_la_ficha(robot, monkeypatch):
    monkeypatch.setitem(D.AJ.n, "ladron_antecedente_pct", 100.0)
    p, t = _turno(robot, "cerrajero", consecuencias="normal")
    t.caso = next(c for c in D.tabla("casos_cerrajero") if not c["vive"])
    elegir(robot, "Abrirle")
    antes = len(p.hon_antecedentes())
    _pines(robot, t)
    assert t.notas == [0] and t.graves == 1 and len(p.hon_antecedentes()) == antes + 1


def test_el_animal_se_pone_nervioso_y_muerde_y_un_error_grave_lo_mata(robot):
    p, t = _turno(robot, "veterinario")
    salud = p.j.salud
    while not t.accidentes:
        robot.tecla(ESP)
    assert p.j.salud < salud
    antes = t.nervios
    robot.tecla(ABA)
    assert t.nervios < antes
    t.mal = next(m for m in D.tabla("males_animales") if m["grave"] and not m["animales"])
    otro = next(m for m in D.tabla("males_animales") if not m["animales"] and m["id"] != t.mal["id"])
    t.tratar(otro, True)
    assert t.notas == [0] and t.graves == 1 and "no lo supera" in robot.dicho()


def test_dos_errores_graves_suspenden_y_mandar_sin_saber_el_sitio_no_vale(robot):
    p, t = _turno(robot, "centralita")
    _accion(robot, t, "la policía")
    if not t.notas:
        assert "Aún no sabes dónde" in robot.dicho()
    for x in t.lineas + [None]:
        if x is not None:
            x["c"] = dict(x["c"], grave=True, broma=False)
    while t.graves < 2:
        if not t.lineas:
            t.paso(0.01)
        t.actual()["c"] = dict(t.actual()["c"], grave=True, broma=False)
        t.broma()
    t.terminar("dejar")
    assert p.j.oficios_oido.suspendido["centralita"] == p.dia + 3
    p.dia += 1
    assert "No te dejan volver" in p.sis.oficios_oido.motivo(D.oficio("centralita"))


def test_la_llamada_que_nadie_atiende_se_corta_y_sin_prisas_no(robot):
    _, t = _turno(robot, "centralita")
    t.paso(D.AJ("linea_espera") + 1)
    assert 0 in t.notas and "se corta" in robot.dicho()
    al_juego(robot)
    p = robot.p
    p.cfg["oido_reloj"] = "sin_prisa"
    p.dia += 9
    t = p.sis.oficios_oido.jornada(D.oficio("centralita"), None, 3)
    t.paso(9999)
    assert not t.notas and len(t.lineas) == 1


def test_la_radio_pisar_callar_y_no_cortar(robot):
    _, t = _turno(robot, "locutor")
    assert t.clase == "cancion"
    robot.tecla(ESP)
    assert t.notas == [15] and "Pisas la canción" in robot.dicho()
    t.x = next(x for x in D.tabla("tramos_radio") if x.get("corta_en", -1) >= 0)
    t.clase = "directo"
    t._directo()
    for _ in range(t.corta):
        t.paso(D.AJ("fragmento_segundos") + 0.01)
    assert t.notas[1] == 0 and t.graves == 1 and "toda la ciudad" in robot.dicho()


def test_la_h_lo_dice_con_palabras_y_quita_nota_salvo_con_siempre(robot):
    p, t = _turno(robot, "electricista")
    robot.tecla(pygame.K_h)
    assert t.nota == 100 - D.AJ("nota_palabras") and t.palabras() in robot.dicho()
    p.cfg["oido_palabras"] = "siempre"
    robot.tecla(pygame.K_h)
    assert t.nota == 100 - D.AJ("nota_palabras")
    i = next(iter(t.averias))
    t.i = i
    t.escuchar()
    assert t.averias[i]["dice"] in robot.dicho()


def test_el_plazo_se_acaba_y_sin_prisas_no_hay(robot):
    _, t = _turno(robot, "electricista")
    t.paso(t.resta - 1)
    assert not t.notas
    t.paso(2)
    assert t.notas == [D.AJ("nota_tarde")]
    al_juego(robot)
    robot.p.cfg["oido_reloj"] = "sin_prisa"
    robot.p.dia += 1
    assert robot.p.sis.oficios_oido.jornada(D.oficio("electricista"), None, 3).resta is None


# ---------------------------------------------------------------------- estudiar, ascender, el contrato
def test_sin_titulo_se_empieza_de_aprendiz_o_no_se_entra(robot):
    p, t = _turno(robot, "electricista", titulo=False, oido_dificultad="dificil")
    assert t.dif == "facil"
    while not t.hecho:
        _electricista(robot, t)
    assert p.j.dinero == 1000 + int(D.oficio("electricista")["paga"] * D.AJ("aprendiz_pct") / 100)
    for ident in ("veterinario", "centralita"):
        assert "te falta un título" in p.sis.oficios_oido.motivo(D.oficio(ident))


def test_los_grados_valen_de_titulo(robot):
    from juego import universidad
    p = partida(robot)
    for grado, ident in (("grado_ingenieria", "electricista"), ("grado_periodismo", "locutor"), ("grado_veterinaria", "veterinario")):
        assert not p.sis.oficios_oido.titulado(ident)
        p.uni_graduar(universidad.carrera(grado))
        assert p.sis.oficios_oido.titulado(ident), grado


def test_se_asciende_con_jornadas_y_el_titulo_que_toca(robot):
    p = partida(robot)
    of, o = p.sis.oficios_oido, D.oficio("veterinario")
    _con_titulo(p, "aux_veterinaria")
    r = of.registro("veterinario")
    r["bien"] = 4
    assert "falta el título" in of._ascenso(o, r) and r["categoria"] == 0
    _con_titulo(p, "grado_veterinaria")
    antes = of.paga(o)
    assert "veterinari" in of._ascenso(o, r) and r["categoria"] == 1 and of.paga(o) > antes
    antes = of.paga(o)
    r["jornadas"] = 20
    assert of.antiguedad_pct("veterinario") == 6 and of.paga(o) > antes


def test_el_turno_cuenta_en_el_contrato_y_su_nota_pesa(robot):
    p, _ = _turno(robot, "electricista")
    al_juego(robot)
    c = p.hon_empleo("oido_electricista")
    p.j.contrato = {"empleo": c["id"], "puesto": 0, "jefe": "Ana", "caracter": "tranquilo", "desde": p.dia, "fin": p.dia + 7, "turnos": 0, "calidad": [], "avisos": 0, "meritos": 0, "periodos": 0}
    of = p.sis.oficios_oido
    of._turno_contrato(D.oficio("electricista"), 100)
    of._turno_contrato(D.oficio("electricista"), 0)
    ct = p.j.contrato
    assert ct["turnos"] == 2 and ct["calidad"][0] > 66 > 34 > ct["calidad"][1]
    from juego import menus_honrado as MH
    assert "turnos de electricista" in MH.cuenta_txt(p, c)
    o = next(o for o in MH.opciones_ir_a_trabajar(p, c) if "electricista" in texto(o))
    o.accion()
    assert "Oficina de empleo" in robot.dicho()


def test_con_la_opcion_en_no_no_sale_nada(robot):
    p = partida(robot, oficios_oido=False)
    of = p.sis.oficios_oido
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "empleo")
    assert not of.opciones_lugar(l) and not of.opciones_movil(Menu) and not of.cura_propia()
    assert not any(OO.es_de_oido(c) for c in of.empleos_visibles(p.hon_empleos()))
    p.cfg["oficios_oido"] = True
    assert len(of.opciones_lugar(l)) == 2 and sum(OO.es_de_oido(c) for c in of.empleos_visibles(p.hon_empleos())) == 5


def test_desde_el_menu_de_su_sitio(robot):
    from juego import menus_juego
    p = partida(robot, dinero=0)
    p.reloj = 11 * 60.0
    _con_titulo(p, *TITULO.values())
    for sitio, trozo in (("empleo_pb", "Trabajar de electricista"), ("protectora", "Trabajar de veterinari"), ("comisaria", "Trabajar de operador"), ("pb_emisora", "Trabajar de locutor")):
        l = p.mundo.lugares[sitio]
        p.j.x, p.j.y = l.x, l.y
        menus_juego.lugar(p, l)
        m = robot.app.pila[-1]
        assert isinstance(m, Menu) and any(trozo in texto(o) for o in m.opciones), (sitio, [texto(o) for o in m.opciones])
        al_juego(robot)


# ---------------------------------------------------------------------- lo aprendido, fuera del trabajo
def _casa(p):
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "casa")
    if l.id not in p.j.propiedades:
        p.j.propiedades.append(l.id)
    return l


def test_el_electricista_arregla_la_luz_de_su_casa(robot):
    p = partida(robot, dinero=0)
    l = _casa(p)
    p.j.desgaste.locales[l.id] = "un problema con la luz"
    assert not any("Arreglarlo tú" in texto(o) for o in p.sis.desgaste.opciones_lugar(l))
    _con_titulo(p, "electricidad")
    next(o for o in p.sis.desgaste.opciones_lugar(l) if "Arreglarlo tú" in texto(o)).accion()
    _electricista(robot, robot.app.pila[-1])
    assert l.id not in p.j.desgaste.locales and "Arreglado con tus manos" in robot.dicho()
    p.j.desgaste.locales[l.id] = "una gotera"
    assert not any("Arreglarlo tú" in texto(o) for o in p.sis.desgaste.opciones_lugar(l))


def test_la_cerradura_nueva_baja_el_riesgo_de_robo(robot):
    p = partida(robot, dinero=500)
    l = _casa(p)
    _con_titulo(p, "cerrajeria")
    of = p.sis.oficios_oido
    assert of.factor_robo(l.id) == 1 and of.factor_ganzua() == 0.5
    next(o for o in of.opciones_lugar(l) if "cerradura nueva" in texto(o)).accion()
    t = robot.app.pila[-1]
    _pines(robot, t)
    assert p.j.dinero == 410 and of.factor_robo(l.id) == 0.5
    p.dia += 61
    assert of.factor_robo(l.id) == 1


def test_el_veterinario_cura_gratis_a_su_perro(robot):
    p = partida(robot, dinero=0)
    p.j.perro = "Turrón"
    p.j.mascotas_mas.enfermo = True
    _con_titulo(p, "aux_veterinaria")
    from juego.menus import Opcion
    next(o for o in p.sis.mascotas.opciones_protectora(Opcion) if "Curar y vacunar tú" in texto(o)).accion()
    assert not p.j.mascotas_mas.enfermo and p.j.dinero == 0


# ---------------------------------------------------------------------- la empresa propia
def _empresa(robot, ident="electricista", dinero=10000):
    p = partida(robot, dinero=dinero)
    _con_titulo(p, TITULO[ident])
    f = p.sis.empresa_oficio.ficha(ident)
    assert "llegar a" in p.sis.empresa_oficio.falta(f)
    p.sis.oficios_oido.registro(ident)["categoria"] = 1
    p.sis.empresa_oficio.abrir(f)
    return p, p.j.empresa_oficio.empresas[ident]


def test_la_empresa_un_encargo_bien_y_otro_que_caduca(robot, monkeypatch):
    p, e = _empresa(robot)
    assert p.j.dinero == 6500 and len(e["encargos"]) == 1
    x = e["encargos"][0]
    l = p.lug(x["lugar"])
    next(o for o in p.sis.oficios_oido.opciones_lugar(l) if "Hacer el encargo" in texto(o)).accion()
    _electricista(robot, robot.app.pila[-1])
    assert p.j.dinero == 6500 + x["paga"] and e["hechos"] == 1 and e["rep"] == 35 and not e["encargos"]
    monkeypatch.setitem(EO.AJ.n, "encargo_pct", 0.0)
    monkeypatch.setitem(EO.AJ.n, "encargo_rep_pct", 0.0)
    p.sis.empresa_oficio.nuevo_encargo("electricista")
    p.dia += 3
    p.sis.empresa_oficio._al_dia(p.dia)
    assert not e["encargos"] and e["rep"] == 31 and "cansado de esperar" in robot.dicho()


def test_la_gente_de_la_empresa_gana_o_cuesta_segun_el_nombre(robot, monkeypatch):
    monkeypatch.setitem(EO.AJ.n, "error_pct", 0.0)
    p, e = _empresa(robot)
    e["empleados"] = 2
    for rep, signo in ((100, 1), (5, -1)):
        e["rep"] = rep
        antes = p.j.banco + p.j.dinero
        p.sis.empresa_oficio._noche("electricista", e)
        assert (p.j.banco + p.j.dinero - antes) * signo > 0
    p.j.banco = p.j.dinero = 0
    p.sis.empresa_oficio._noche("electricista", e)
    assert e["empleados"] == 1 and p.j.banco + p.j.dinero == 0
    p.sis.empresa_oficio.cerrar("electricista")
    assert not p.j.empresa_oficio.empresas


def test_el_menu_del_movil_y_el_de_la_empresa(robot):
    p, e = _empresa(robot)
    m = p.sis.oficios_oido.menu()
    textos = [texto(o) for o in m.opciones]
    assert any(e["nombre"] in t for t in textos) and sum("aún no has trabajado" in t for t in textos) == 5
    elegir(robot, e["nombre"])
    elegir(robot, "Contratar a alguien")
    assert e["empleados"] == 1
    elegir(robot, "Despedir")
    elegir(robot, "Traspasar")
    elegir(robot, "Sí, traspasarla")
    assert not p.j.empresa_oficio.empresas
    assert all(o.ayuda for o in m.opciones)


# ---------------------------------------------------------------------- opciones, datos, editor, guardar y en línea
def test_las_opciones_se_cambian_en_su_menu(robot):
    partida(robot)
    for clave in CLAVES:
        c = cambiar_opcion(robot, clave)
        assert c.antes != c.despues and "lo de serie" in c.ayuda, clave
        robot.p.cfg[clave] = c.antes


def test_los_datos_y_el_editor_van_a_la_par():
    with open(os.path.join(rutas.DATOS, "oficios_oido.json"), encoding="utf-8") as f:
        d = json.load(f)
    assert set(d) == set(mundo.SECCIONES_OFICIOS_OIDO)
    for clave, aj in (("ajuste_oficios_oido", D.AJ), ("ajuste_empresa_oficio", EO.AJ)):
        assert set(d[clave][0]) == set(aj._n) | set(aj._l) | {"id"}
    from editor import esquema
    assert set(d) <= {s[0] for s in esquema.SECCIONES}
    zonas = {m["zona"] for m in d["males_animales"]}
    assert zonas == {"corazon", "pulmones", "barriga", "patas", "boca"}
    for x in d["casos_cerrajero"] + d["llamadas_emergencia"]:
        assert x["dice"] and (x.get("prueba") or "{lugar}" in x["donde"]), x["id"]
    todos = mundo.cargar_datos()
    titulos = {t["id"] for t in todos["titulos"]} | {c["id"] for c in todos["carreras_universidad"]}
    for o in d["oficios_oido"]:
        assert set(o["titulos"]) <= titulos and any("oido:" + o["id"] in c["cuenta"] for c in todos["empleos_fijos"])


def test_se_guarda_y_una_partida_antigua_carga(robot):
    j = Jugador()
    j.oficios_oido.baja = 7
    j.empresa_oficio.empresas = {"cerrajero": {"nombre": "Abre Ya", "rep": 10}}
    otro = Jugador()
    otro.de_dict(j.a_dict())
    assert otro.oficios_oido.baja == 7 and otro.empresa_oficio.empresas["cerrajero"]["nombre"] == "Abre Ya"
    viejo = {k: v for k, v in j.a_dict().items() if not k.startswith(("oo_", "eo_"))}
    otro = Jugador()
    otro.de_dict(viejo)
    assert otro.oficios_oido.baja == -1 and otro.empresa_oficio.empresas == {}


def test_en_linea_los_oficios_si_y_la_empresa_no(robot):
    p = partida(robot)
    assert contenido.SISTEMAS["oficios_oido"] == "oficios" and contenido.cap_de(p, "empresa_oficio") is None
    assert "no se juega en línea" in contenido.motivo(p, "empresa_oficio")
