"""El mundo cuenta lo que pasa, y el tiempo y el calendario (1.8.3): el narrador de los sucesos y la calma después del
peligro, el periódico de cada mañana con sus efectos, la redacción y la tertulia de la radio, la crónica de Puerto Bravo y
el título de tu vida, el clima variado (niebla, levante, calor, temporal y gota fría), las estaciones en toda la ciudad y
las fiestas con fecha. Cada una con su opción; igual para protagonistas hombres y mujeres; nada de esto en un servidor
(salvo el narrador y la calma, que son de tus sucesos callejeros)."""
import os
import random

import pytest

from juego import config, genero, rutas
from juego import opciones_dep as dep
from juego import narrador as NA, periodico as PE, cronica as CR, clima as CL, fiestas as FI
from juego.entidades import Persona
from juego.menus import Menu
from ayudas.menus import cambiar_opciones

SONIDOS = ("narrador_buenos_dias", "calma_respiro", "periodico_diario", "tertulia_sintonia", "tertulia_llamada", "tiempo_niebla", "niebla_sirena",
           "tiempo_levante", "tiempo_calor", "tiempo_temporal", "temporal_ola", "tiempo_gota_fria", "coche_calado", "fiesta_hogueras", "fiesta_barcos",
           "fiesta_carnaval", "fiesta_nochevieja", "fiesta_feria", "fiesta_verbena", "fiesta_cohetes", "carterista_tiron", "cronica_pluma")


def _partida(robot, genero_="h", **opciones):
    p = robot.nueva_partida(genero=genero_)
    for k, v in dict(dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada", testigos="momento"), **opciones).items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.personas = [q for q in p.personas if q.tipo == "perro"]
    p.t_poblar = 1e9
    return p


def _cerrar(robot):
    while robot.app.pila[-1] is not robot.p:
        robot.app.pila.pop()


def _textos(robot):
    return [o.texto for o in robot.app.pila[-1].opciones]


def _dicho(t):
    return genero.resolver(t)


# ====================================================================== las opciones
def test_las_opciones_nuevas(robot):
    for k, v, ops in (("narrador_sucesos", "como_hoy", ["como_hoy", "tranquilo", "escalada", "loco"]),
                      ("calma_peligro", "corta", ["corta", "larga", "no"]),
                      ("tiempo_variado", "como_hoy", ["como_hoy", "variado", "muy_variado"])):
        assert config.POR_DEFECTO[k] == v and config.OPCIONES[k] == ops and k in dep.FOTO, k
    for k, v in (("narrador_buenos_dias", True), ("periodico_manana", True), ("tertulia_radio", True), ("cronica_ciudad", True),
                 ("temporales", True), ("niebla_radar", False), ("estaciones_ciudad", True), ("fiestas_calendario", True)):
        assert config.POR_DEFECTO[k] is v and k in dep.FOTO, k
    cambiar_opciones(robot, ("narrador_sucesos", "calma_peligro", "tiempo_variado"))
    cambiar_opciones(robot, ("narrador_buenos_dias", "periodico_manana", "tertulia_radio", "cronica_ciudad", "temporales", "niebla_radar",
                             "estaciones_ciudad", "fiestas_calendario"), con={"narrador_sucesos": "tranquilo", "tiempo_variado": "variado"})


# ====================================================================== el narrador
def test_como_siempre_no_cambia_nada(robot):
    p = _partida(robot)
    assert p.nar_espera(150) == 150
    s = {"clase": "atraco", "peso": 3}
    assert p.nar_peso(s) == 3 and not p.nar_bloquea()


def test_narradores_tranquilo_escalada_y_loco(robot, monkeypatch):
    p = _partida(robot)
    p.cfg["narrador_sucesos"] = "tranquilo"
    assert p.nar_espera(100) == pytest.approx(100 * NA.AJ("tranquilo_factor"))
    assert p.nar_peso({"clase": "atraco", "peso": 2}) < 2
    p.cfg["narrador_sucesos"] = "escalada"
    ciclo = NA.AJ("escalada_ciclo")
    p.dia, p.reloj = 1, 0.0
    bajo = p.nar_espera(100)
    p.reloj = ciclo * (1 - NA.AJ("escalada_respiro_pct") / 100.0) / 2       # lo alto de la curva
    alto = p.nar_espera(100)
    assert alto < bajo
    assert p.nar_peso({"clase": "atraco", "peso": 1}) > p.nar_peso({"clase": "objeto", "peso": 1})
    p.reloj = ciclo * 0.99                                       # el respiro del final
    assert p.nar_tension() is None and p.nar_bloquea()
    p.cfg["narrador_sucesos"] = "loco"
    vistos = {round(p.nar_espera(100), 3) for _ in range(30)}
    assert len(vistos) > 10


def test_buenos_dias_del_narrador(robot):
    p = _partida(robot)
    p.cfg["narrador_sucesos"] = "tranquilo"
    p.reloj = 8 * 60 + 2
    p._nar_buenos_dias()
    frases = [_dicho(f) for f in NA.NARRADORES["tranquilo"]["frases_buenos_dias"]]
    assert any(f in robot.dicho() for f in frases)
    antes = robot.dicho()
    p._nar_buenos_dias()                                         # una vez al día
    assert robot.dicho() == antes
    p.cfg["narrador_buenos_dias"] = False
    p.dia += 1
    p._nar_buenos_dias()
    assert robot.dicho() == antes


def test_calma_despues_de_una_persecucion(robot):
    p = _partida(robot, sucesos=True)
    p.mc_forzado = True
    p.cfg["calma_peligro"] = "corta"
    p.j.estrellas = 1
    p.nar_paso(NA.AJ("calma_persecucion") + 5)
    p.j.estrellas = 0
    p.nar_paso(0.1)
    assert p.nar_calma_activa() and p.nar_bloquea()
    assert any(_dicho(f) in robot.dicho() for f in NA.AJ.lista("frases_calma"))
    p.t_evento = 0
    p._eventos(0.1)
    assert p.evento is None and p.t_evento > 0
    p.reloj += NA.AJ("calma_corta") + 1
    assert not p.nar_calma_activa()


def test_calma_tras_un_tiroteo_y_sin_la_opcion(robot):
    p = _partida(robot, sucesos=True)
    p.mc_forzado = True
    p.nar_paso(0.1)
    p.j.stats["enemigos"] = p.j.stats.get("enemigos", 0) + int(NA.AJ("calma_abatidos"))
    p.nar_paso(0.1)
    p.nar_paso(0.1)
    assert p.nar_calma_activa()
    q = p
    q.mc()["calma_hasta"] = 0
    q.cfg["calma_peligro"] = "no"
    q.j.estrellas = 1
    q.nar_paso(500)
    q.j.estrellas = 0
    q.nar_paso(0.1)
    assert not q.nar_calma_activa()


# ====================================================================== el periódico
def _testigo(p):
    x, y = p.pos()
    c = Persona("civil", x + 5, y)
    p.personas.append(c)
    return c


@pytest.mark.parametrize("genero_,quien", [("h", "un hombre"), ("m", "una mujer")])
def test_el_delito_visto_sale_en_el_periodico_con_tu_descripcion(robot, monkeypatch, genero_, quien):
    p = _partida(robot, genero_)
    monkeypatch.setitem(PE.AJ.n, "error_pct", 0)
    monkeypatch.setitem(PE.AJ.n, "exagera_pct", 0)
    _testigo(p)
    p.delito(2, "robo de un coche")
    r = p.pe_registro(p.dia, "delito_visto")
    assert r and r[0]["texto"] == "robo de un coche" and quien in genero.resolver(r[0]["desc"], genero_)
    barrio = r[0]["barrio"]
    nombre = p.j.nombre
    p.dia += 1
    p.dia_mundo_cuenta()
    dd = p.pe_diario()
    sucesos = " ".join(dd["secciones"]["sucesos"])
    assert "robo de un coche" in sucesos.lower() and nombre not in sucesos and quien in sucesos
    assert dd["secciones"]["portada"]
    e = [x for x in p.mc()["efectos"] if x["tipo"] == "patrullas"]
    assert e and e[0]["barrio"] == barrio
    p.azar_forzado = True
    assert p.mc_patrullas() >= 1
    p.cfg["periodico_manana"] = False
    assert p.pe_patrullas() == 0


def test_tapar_y_airear_en_la_redaccion(robot, monkeypatch):
    p = _partida(robot)
    monkeypatch.setitem(PE.AJ.n, "error_pct", 0)
    p.j.dinero = 100000
    _testigo(p)
    p.delito(2, "un atraco")
    assert p.pe_tapar()
    concejal = next(b for b in PE.BLANCOS if b["id"] == "concejal")
    assert p.pe_airear(concejal)
    p.dia += 1
    p.dia_mundo_cuenta()
    dd = p.pe_diario()
    todo = " ".join(t for s in dd["secciones"].values() for t in s)
    assert "un atraco" not in todo.lower() and "concejal" in dd["secciones"]["portada"][0]
    assert p.j.dinero < 100000


def test_el_quiosco_y_el_movil(robot):
    p = _partida(robot)
    from juego import menus_juego
    l = next(x for x in p.lugares.values() if x.tipo == "periodico" and x.mapa == p.mundo.id)
    p.j.dinero = 100
    menus_juego._periodico(p, l)
    assert "Hoy en El Faro" in robot.dicho()
    m = robot.app.pila[-1]
    o = next(o for o in m.opciones if o.texto.startswith("Comprar el Diario de Puerto Bravo"))
    o.accion()
    assert p.pe_comprado_hoy() and p.j.dinero == 100 - PE.AJ.entero("precio")
    lectura = robot.app.pila[-1]
    assert isinstance(lectura, Menu) and lectura.titulo.startswith("Diario de Puerto Bravo")
    lectura.opciones[0].accion()                                 # la portada, titular a titular
    assert robot.app.pila[-1].opciones
    _cerrar(robot)
    from juego import menus_mundo_cuenta as MM
    assert any((o.texto if isinstance(o.texto, str) else o.texto()).startswith("Diario de Puerto Bravo") for o in MM.opciones_movil(p))
    p.cfg["periodico_manana"] = False
    assert not any("Diario" in (o.texto if isinstance(o.texto, str) else o.texto()) for o in MM.opciones_movil(p))


def test_comprar_el_periodico_entero(robot):
    p = _partida(robot)
    p.j.dinero = PE.AJ.entero("comprar_precio") + 10
    assert p.pe_comprar_negocio()
    assert p.mcj()["dueno"] and p.pe_precio_tapar() == 0
    dinero = p.j.dinero
    p.dia += 1
    p.dia_mundo_cuenta()
    assert p.j.dinero == dinero + PE.AJ.entero("ingresos_dia")


# ====================================================================== la tertulia
def test_el_presentador_contesta_a_cada_oyente_sobre_su_tema(robot, monkeypatch):
    p = _partida(robot)
    p.reloj = 23 * 60
    p.j.stats["enemigos"] = 3 + (p.mcj().get("stats0") or {}).get("enemigos", 0)
    p.j.ciudadania = 80
    monkeypatch.setattr(p, "pe_registro", lambda dia: [{"tipo": "delito_visto", "desc": "alguien"}])
    monkeypatch.setattr(p, "cl_tiempo", lambda: {"nombre": "lluvia"})
    monkeypatch.setattr(p, "fi_activo", lambda: True)
    monkeypatch.setattr(p, "fi_proximo", lambda fiesta, horizonte: 1)
    monkeypatch.setitem(PE.AJT.l, "oyentes", ["Pepe"])
    monkeypatch.setitem(PE.AJT.l, "frases_presenta", ["Llama {nombre}."])

    def elegir(lista):
        if lista[0] == "frases_generico":
            assert "frases_" + tema in lista
            return "frases_" + tema
        return lista[0]

    monkeypatch.setattr(PE.random, "choice", elegir)
    for tema in ("delitos", "tiroteo", "tiempo", "fiesta", "fama_alta", "fama_baja", "prestigio_alto", "generico"):
        p.j.reputacion = 0 if tema == "fama_baja" else 90
        opinion = "Opino de " + tema + "."
        monkeypatch.setitem(PE.AJT.l, "frases_" + tema, [opinion])
        respuesta = PE.AJT.lista("frases_respuesta_" + tema)[0].format(nombre="Pepe")
        linea = p.pe_tertulia_linea()
        assert linea.endswith(f"Llama Pepe. {opinion} El presentador responde «{respuesta}»")
        assert linea.count("El presentador responde") == 1 and "Pepe" in respuesta
    assert not p.pe_llamada_motivo()


def test_tertulia_contesta_a_una_llamada_de_mod_sin_respuesta(robot):
    p = _partida(robot)
    p.reloj = 23 * 60
    linea = p.pe_llamar({"texto": "Hola, Puerto Bravo.", "respuesta": []})
    assert "Hola, Puerto Bravo." in linea and "El presentador responde" in linea and p._pe_tu() in linea
    assert p.pe_llamada_motivo()


def test_la_tertulia_de_noche_y_llamar(robot, monkeypatch):
    p = _partida(robot)
    p.reloj = 23 * 60
    assert p.pe_tertulia_ahora()
    monkeypatch.setattr(p.app.radio, "id_actual", lambda: "noticias")
    monkeypatch.setattr(p.j, "veh", object())
    p.t_noticia = 0
    p._noticias(0.1)
    assert PE.AJT.frase("programa") in robot.dicho()
    monkeypatch.undo()
    fama = p.j.reputacion
    llamada = next(x for x in PE.LLAMADAS if x["fama"] > 0)
    t = p.pe_llamar(llamada)
    assert llamada["texto"] in t and p.j.reputacion > fama
    assert any(resp in t for resp in llamada["respuesta"]) and t.count("El presentador responde") == 1
    assert p.pe_llamada_motivo()                                 # una vez por noche
    p.reloj = 12 * 60
    assert not p.pe_tertulia_ahora()
    p.cfg["tertulia_radio"] = False
    p.reloj = 23 * 60
    assert not p.pe_tertulia_ahora()


# ====================================================================== la crónica
@pytest.mark.parametrize("genero_,titulo", [("h", "El buen vecino"), ("m", "La buena vecina")])
def test_la_cronica_y_el_titulo(robot, genero_, titulo):
    p = _partida(robot, genero_)
    p.dia_mundo_cuenta()                                         # la primera noche, lo que ya traías no se apunta
    m = next(x for x in p.datos["misiones"] if not x.get("tutorial") and not x.get("explicacion") and x["id"] not in p.completadas)
    p.completadas.append(m["id"])
    p.j.stats["enemigos"] = 15
    p.dia += 1
    p.dia_mundo_cuenta()
    textos = [e["texto"] for e in p.cr_entradas()]
    assert any(m["titulo"] in t for t in textos) and any("15" in t or "10" in t for t in textos)
    assert all(e["ano"] == 1 for e in p.cr_entradas())
    p.j.ciudadania = 80
    p.j.stats["buenas_acciones"] = 6
    assert genero.resolver(p.cr_titulo()["titulo"], genero_) == titulo
    assert titulo in genero.resolver(p.cr_resumen(), genero_)
    p.cr_fin_vida()
    assert titulo in genero.resolver(p.cr_entradas()[-1]["texto"], genero_)
    from juego import menus_mundo_cuenta as MM
    MM.menu_cronica(p)
    assert robot.app.pila[-1].titulo == "Crónica de Puerto Bravo" and len(robot.app.pila[-1].opciones) >= 2
    _cerrar(robot)
    assert MM.opciones_cronica(p)
    p.cfg["cronica_ciudad"] = False
    assert not MM.opciones_cronica(p)


# ====================================================================== el clima
def test_como_siempre_solo_lluvia(robot):
    p = _partida(robot)
    assert not p.cl_activo() and p.cl_tiempo() is None
    assert p.cl_vista() == 1 and p.cl_sed() == 1 and p.cl_viento() == 1 and p.cl_pesca() == 1 and not p.cl_ferry_cerrado()
    p.lluvia = True
    assert p.cl_cielo_txt().startswith("Llueve.")


def test_la_niebla_ve_menos(robot):
    p = _partida(robot, tiempo_variado="variado")
    assert p.cl_empezar("niebla")
    assert p.cl_vista() < 1 and p.cl_alcance() == 1
    p.cfg["niebla_radar"] = True
    assert p.cl_alcance() < 1
    assert CL.TIEMPOS["niebla"]["cielo"] in p.cl_cielo_txt()
    x, y = p.pos()
    p.personas.append(Persona("civil", x + 30, y))              # a 30 metros: sin niebla lo vería; con niebla, no
    p.delito(2, "algo feo")
    assert not p.pe_registro(p.dia, "delito_visto")
    p.cfg["tiempo_variado"] = "como_hoy"
    p.delito(2, "algo feo")
    assert p.pe_registro(p.dia, "delito_visto")


def test_temporal_cierra_el_ferry_y_sin_la_opcion_no_hay(robot):
    p = _partida(robot, tiempo_variado="variado", temporales=False)
    p.cl_empezar("temporal")
    assert p.cl_tiempo() is None and not p.cl_ferry_cerrado()
    p.cfg["temporales"] = True
    assert p.cl_ferry_cerrado()
    from juego import menus_trabajos_mundo as MTM, trabajos_mundo as TM
    l = next((x for x in p.lugares.values() if TM.ferris_de(x)), None)
    if l is not None and TM.activo(p):
        ops = MTM.opciones_ferry(p, l)
        assert len(ops) == 1 and "temporal" in ops[0].texto


def test_gota_fria_cala_el_coche_y_el_seguro(robot, monkeypatch):
    p = _partida(robot, tiempo_variado="variado")
    p.cl_empezar("gota_fria")
    assert p.lluvia and p.cl_es("gota_fria")
    x, y = p.pos()
    v = p.crear_vehiculo("sedan" if "sedan" in p.modelos else next(iter(p.modelos)), x, y, 0, None)
    p.j.veh = v
    v.vel = 10.0
    monkeypatch.setattr(random, "random", lambda: 0.0)
    p._cl_calado()
    monkeypatch.undo()
    assert getattr(v, "motor_apagado", False) and v.vel == 0
    p.j.veh = None
    p.mcj()["parte"] = {"dia": p.dia, "euros": 300, "vehiculo": "tu coche"}
    dinero = p.j.dinero
    p.cl_cobrar_parte()
    assert p.j.dinero == dinero + 300 and p.cl_parte() is None


def test_levante_y_calor(robot):
    p = _partida(robot, tiempo_variado="muy_variado")
    p.cl_empezar("levante")
    assert p.cl_viento() > 1 and p.cl_pesca() > 1
    p.cl_empezar("calor")
    assert p.cl_sed() > 1
    p.cfg["vida_realista"] = True
    p.j.sed = 0.0
    p.pasar_necesidades(60)
    con_calor = p.j.sed
    p.cfg["tiempo_variado"] = "como_hoy"
    p.j.sed = 0.0
    p.pasar_necesidades(60)
    assert con_calor > p.j.sed


def test_el_tiempo_cambia_con_las_horas(robot, monkeypatch):
    p = _partida(robot, tiempo_variado="variado")
    monkeypatch.setattr(random, "random", lambda: 0.0)
    p.cl_hora()
    monkeypatch.undo()
    assert p.mc()["tiempo"] is not None
    p.reloj = p.mc()["tiempo"]["hasta"] - p.dia * 1440 + 1
    monkeypatch.setattr(random, "random", lambda: 0.99)
    p.cl_hora()
    monkeypatch.undo()
    assert p.mc()["tiempo"] is None and not p.lluvia
    assert p.cl_prevision(p.dia + 1) == p.cl_prevision(p.dia + 1)


# ====================================================================== las estaciones
def test_las_estaciones_en_la_ciudad(robot):
    p = _partida(robot)
    from juego import ocio
    _, _, n = ocio.estacion(p)
    p.dia = 3 * n + 1                                            # verano: otoño, invierno, primavera, verano
    assert p.cl_estacion()["id"] == "verano"
    p.azar_forzado = True
    assert p.cl_factor("comida") > 1 and p.cl_patrullas() >= 1 and p.mc_patrullas() >= 1
    p.mc()["estacion"] = "primavera"
    p.cl_dia()
    assert _dicho(CL.ESTACIONES["verano"]["anuncio"][0]) in robot.dicho()
    p.cfg["estaciones_ciudad"] = False
    assert p.cl_estacion() is None and p.cl_factor("comida") == 1


def test_los_dias_de_la_estacion_en_los_datos(robot, monkeypatch):
    p = _partida(robot)
    from juego import ocio
    monkeypatch.setitem(CL.AJ.n, "dias_estacion", 3)
    assert ocio.estacion(p, 4)[0] == ocio.AJ.lista("estaciones")[1]


# ====================================================================== las fiestas
def test_san_juan_en_su_dia_y_en_la_agenda(robot):
    p = _partida(robot)
    f = next(x for x in FI.FIESTAS if x["id"] == "san_juan")
    from juego import ocio
    _, _, n = ocio.estacion(p)
    dia = 3 * n + int(f["dia"])
    assert p.fi_es_dia(f, dia) and not p.fi_es_dia(f, dia + 1)
    p.dia = dia - 1
    assert any("San Juan" in e["texto"] for e in p.agenda_entradas())
    p.dia, p.reloj = dia, (f["hora_desde"] + 0.5) * 60
    if p.mundo.id == f["mapa"]:
        assert f in p.fi_ahora()
        p.azar_forzado = True
        assert p.fi_factor("peatones") > 1
        p.fi_paso(0.1)
        assert _dicho(f["frases_empieza"][0].replace("{nombre}", f["nombre"]))[:20].lower() in robot.dicho().lower()
    p.cfg["fiestas_calendario"] = False
    assert not p.fi_ahora() and not any("San Juan" in e["texto"] for e in p.agenda_entradas())


def test_la_fiesta_mayor_va_con_su_iglesia_y_el_puesto(robot):
    p = _partida(robot)
    from juego import iglesias
    f = next(x for x in FI.FIESTAS if x.get("iglesia"))
    ig = next(x for x in iglesias.IGLESIAS if x["id"] == f["iglesia"])
    for d in range(1, 60):
        assert p.fi_es_dia(f, d) == p.igl_fiesta(ig, d)
    feria = next(x for x in FI.FIESTAS if x["id"] == "feria")
    from juego import ocio
    _, _, n = ocio.estacion(p)
    p.dia, p.reloj = int(feria["dia"]), (feria["hora_desde"] + 1) * 60
    l = p.fi_lugar(feria)
    if l is not None and l.mapa == p.mundo.id:
        p.teletransportar(l.x, l.y)
        p.j.dinero = 1000
        t = p.fi_montar_puesto(feria)
        assert "puesto" in t and p.j.dinero > 1000 - feria["puesto_precio"]
        assert p.fi_puesto_motivo(feria)                         # una vez por fiesta y día


# ====================================================================== servidor, partidas antiguas, datos, editor y sonidos
def test_en_un_servidor_no_hay_nada_de_esto(robot):
    p = _partida(robot, tiempo_variado="variado")
    p.en_servidor = True
    assert not p.cl_activo() and not p.pe_activo() and not p.fi_activo() and not p.cr_activa() and p.cl_estacion() is None
    assert not p.pe_tertulia_activa()


def test_partida_antigua_sin_nada_de_esto(robot):
    p = _partida(robot)
    d = p.a_dict()
    d.pop("mundo_cuenta", None)
    d["jugador"].pop("mundo_cuenta", None)
    robot.app.empezar_partida(d)
    q = robot.app.partida
    assert q.mc()["cronica"] == [] and q.mcj()["comprados"] == []
    q.mc()["cronica"].append({"dia": 1, "ano": 1, "texto": "x"})
    d = q.a_dict()
    robot.app.empezar_partida(d)
    assert robot.app.partida.cr_entradas()[0]["texto"] == "x"


def test_datos_editor_y_sonidos(robot):
    robot.nueva_partida()
    from juego import mundo
    assert "fiestas_calendario" in mundo.SECCIONES_MUNDO_CUENTA
    assert len(FI.FIESTAS) >= 10 and {"san_juan", "virgen_carmen", "carnaval", "nochevieja", "reyes", "feria"} <= {f["id"] for f in FI.FIESTAS}
    assert {"niebla", "levante", "calor", "temporal", "gota_fria", "lluvia"} <= set(CL.TIEMPOS)
    assert set(CL.ESTACIONES) == {"primavera", "verano", "otoño", "invierno"}
    assert any("|" in t["titulo"] for t in CR.TITULOS)
    from editor import esquema
    for k in ("ajuste_narrador", "narrador", "ajuste_periodico", "titular_diario", "blanco_prensa", "ajuste_tertulia", "llamada_tertulia",
              "ajuste_cronica", "hito_cronica", "titulo_vida", "ajuste_clima", "tiempo_clima", "estacion_ciudad", "fiesta_calendario"):
        assert k in esquema.ESQUEMAS, k
    from juego import catalogo_sonidos
    carpeta = os.path.join(rutas.PACKS, rutas.POR_DEFECTO)
    for s in SONIDOS:
        assert s in catalogo_sonidos.FICHAS, s
        assert any(f.startswith(s + ".") for f in os.listdir(carpeta)), s
        assert os.path.exists(os.path.join("componentes_extra", "sonidos_genny", "pack", s + ".flac")), s
