"""1.8.4, issue 89: más formas de trabajar de mecánico (mecanico_mas.py). Medio turno, turno de noche con urgencias y la
grúa de guardia, horas extra con la O si no estás muy cansado o cansada, trabajos sueltos cobrados por trabajo, tu caja de
herramientas (se compra, se gasta, se pierde y las buenas ahorran tiempo), dejar las herramientas (la G las devuelve a su
sitio, la B lleva el banco, Tab dice lo que hay en el banco y en la mano), la revisión del jefe al acabar (lo de fuera baja
la nota, lo perdido se descuenta y el orden da un plus), lo que se olvida dentro de un motor, el mecánico a domicilio con
furgoneta y las chapuzas de los vecinos, el servidor, las opciones, el mando, el editor y las partidas antiguas."""
import random

import pygame

from juego import config, enlinea, mando, menus_juego, menus_taller as MT, mecanico_mas as MM, opciones_dep, talleres as T, catalogo_sonidos, sintesis
from juego.menus import Menu

NUEVOS = ("herramienta_guardar", "herramienta_banco", "herramienta_suelta", "pinzas_bateria", "averia_bateria", "averia_arranque")


def _partida(robot, **opciones):
    p = robot.nueva_partida()
    for k, v in dict(dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada"), **opciones).items():
        p.cfg[k] = v
    p.t_evento = 1e9
    for v in [v for v in p.vehiculos if v is not p.j.veh]:
        p.quitar_vehiculo(v)
    p.personas = []
    p.t_poblar = 1e9
    p.mision = None
    return p


def _ir(robot, p, lugar, hora=10 * 60):
    l = p.lugares[lugar]
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    p.reloj = float(hora)
    robot.frames(1)
    return l


def _cerrar(robot):
    while robot.app.pila[-1] is not robot.p:
        robot.app.cerrar(robot.app.pila[-1])


def _elegir(robot, empieza):
    m = robot.app.pila[-1]
    assert isinstance(m, Menu), m
    m.i = next(k for k, o in enumerate(m.opciones) if o.texto.startswith(empieza))
    robot.tecla(pygame.K_RETURN)


def _textos(robot):
    return [o.texto for o in robot.app.pila[-1].opciones]


def _herramienta(robot, t, hid):
    robot.tecla(pygame.K_h)
    est = robot.app.pila[-1]
    est.i = next(k for k, (ident, _, _) in enumerate(est._cosas) if ident == hid)
    robot.tecla(pygame.K_RETURN)


def _reparar(robot, t, presupuesto=True):
    """Un coche entero con las teclas: diagnóstico bueno, presupuesto (si lo hay), herramienta, pasos y entrega."""
    c = t.coche
    a = c["averia"]
    robot.tecla(pygame.K_d)
    _elegir(robot, a["nombre"])
    if t.coche is None:
        return False
    if presupuesto:
        assert t.coche["fase"] == "presupuesto"
        robot.tecla(pygame.K_RETURN)
        m = robot.app.pila[-1]
        claves = [k for k, _, _ in t.opciones_presupuesto()]
        m.i = claves.index(next(k for k in ("lista", "verdad", "ensenar", "explicar", "firme", "descuento") if k in claves))
        robot.tecla(pygame.K_RETURN)
        if t.coche is not c:
            return False
    assert c["fase"] == "desmontar", c["fase"]
    if a["requiere"] == "elevador" and not t.elevado:
        robot.tecla(pygame.K_e)
    _herramienta(robot, t, a["herramienta"])
    for fase in ("desmontar", "montar"):
        if fase == "montar" and a["pieza"]:
            robot.tecla(pygame.K_p)
            est = robot.app.pila[-1]
            est.i = next(k for k, (ident, _, _) in enumerate(est._cosas) if ident == a["pieza"])
            robot.tecla(pygame.K_RETURN)
        for _ in range(len(a[fase])):
            robot.tecla(pygame.K_RETURN)
            m = robot.app.pila[-1]
            k = c["desmontados"] if fase == "desmontar" else c["montados"]
            m.i = next(i for i, (clave, _) in enumerate(t.opciones_paso()) if clave == str(k))
            robot.tecla(pygame.K_RETURN)
    assert c["fase"] == "probar"
    if t.elevado:
        robot.tecla(pygame.K_e)
    robot.tecla(pygame.K_RETURN)
    return True


def _dar_caja(p, *ids):
    for i in ids:
        x = MM.entrada_caja(i)
        MM.caja(p)[MM.clave_caja(x)] = {"id": x["id"], "usos": float(x["aguante"])}


def _caja_entera(p):
    _dar_caja(p, *[x["id"] for x in MM.CAJA])


# ====================================================================== las opciones, los datos y el editor
def test_las_opciones_existen_con_sus_grados():
    for k, serie, valores in (("taller_formas", "todas", ["todas", "de_dia", "solo_turno"]), ("taller_domicilio", "normal", ["normal", "a_menudo", "pocas", "nunca"]),
                              ("taller_chapuzas", "normal", ["normal", "a_menudo", "pocas", "nunca"]), ("taller_orden", "normal", ["normal", "estricto", "relajado", "no"]),
                              ("taller_desgaste", "normal", ["normal", "rapido", "lento", "no"])):
        assert config.POR_DEFECTO[k] == serie
        assert config.OPCIONES[k] == valores
        assert k in opciones_dep.FOTO


def test_las_opciones_estan_en_vida_reputacion_junto_al_oficio(robot):
    robot.nueva_partida()
    menus_juego.opciones(robot.app)
    raiz = robot.app.pila[-1]
    textos = []
    for titulo, ops in raiz.registro.secciones:
        if titulo.startswith("Vida, reputación"):
            textos = [o.texto for o in ops]
    i = next(k for k, t in enumerate(textos) if t.startswith("El oficio de mecánico y tu taller"))
    for nombre in ("Más formas de trabajar de mecánico: todas", "Llamadas de mecánico a domicilio: normales", "Chapuzas de los vecinos: normales",
                   "Orden de las herramientas en el taller: normal", "Desgaste de las herramientas de tu caja: normal"):
        assert any(t.startswith(nombre) for t in textos[i:i + 8]), nombre


def test_los_datos_estan_en_el_json_y_cuadran():
    assert len(MM.LLAMADAS) >= 6 and len(MM.CHAPUZAS) >= 6 and len(MM.CAJA) >= 12
    for x in MM.LLAMADAS + MM.CHAPUZAS:
        for a in x["averias"]:
            assert T.averia(a) is not None, (x["id"], a)
        assert x["pago_min"] <= x["pago_max"]
    assert any(x["vehiculo"] == "tractor" for x in MM.LLAMADAS) and any(x["urgente"] for x in MM.LLAMADAS) and any(x["noche"] for x in MM.LLAMADAS)
    for x in MM.CAJA:
        assert x["maquina"] or T.herramienta(x["herramienta"]) is not None, x["id"]
    hs = {x["herramienta"] for x in MM.CAJA if x["herramienta"]}
    for a in T.AVERIAS:
        if a["clase"] in ("domicilio", "campo"):
            assert a["herramienta"] in hs, a["id"]               # todo lo de fuera del taller se puede hacer con tu caja
            assert a["requiere"] != "elevador"
    assert {"pinzas_arranque", "llave_cruz", "eslinga"} <= {h["id"] for h in T.HERRAMIENTAS}
    assert set(MM.AJ.lista("talleres_noche")) <= {t["id"] for t in T.TALLERES}


def test_el_editor_lo_puede_editar():
    from editor.esquema import ESQUEMAS, SECCIONES
    claves = {s[0] for s in SECCIONES}
    assert {"mecanico_mas", "llamadas_mecanico", "chapuzas_mecanico", "caja_mecanico"} <= claves
    campos = {c["k"] for c in ESQUEMAS["ajuste_mecanico_mas"]["campos"]}
    assert set(MM.AJ._n) | set(MM.AJ._l) <= campos
    assert "domicilio" in dict(__import__("editor.esquema_talleres", fromlist=["x"]).CLASES)


def test_los_sonidos_nuevos_suenan_y_estan_en_el_catalogo():
    S = {}
    sintesis._sonidos_mecanico_mas(S)
    assert set(NUEVOS) <= set(S)
    cat = {s[0] for g in catalogo_sonidos.SONIDOS.values() for s in g} if isinstance(catalogo_sonidos.SONIDOS, dict) else \
        {s[0] for _, lista in catalogo_sonidos.SONIDOS for s in lista}
    assert set(NUEVOS) <= cat


def test_el_mando_llega_a_todas_las_teclas_del_taller():
    tabla = MT.PantallaTaller.botones_mando
    for k in (pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_TAB, pygame.K_F1, pygame.K_h, pygame.K_p, pygame.K_e, pygame.K_d, pygame.K_c, pygame.K_g, pygame.K_b,
              pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_n):
        assert k in tabla.values(), k
    assert any("mecánico" in t for t in mando.PALANCAS_AYUDA["menu"])
    from juego import ayuda
    teclas = dict(ayuda.TECLAS_TALLER)
    assert "G" in teclas and "B" in teclas and "O" in teclas


def test_el_servidor_reconoce_cada_forma_de_cobrar():
    from juego import mundo
    enc = enlinea.encargos_para_servidor(mundo.cargar_datos())
    for k in ("taller_medio", "taller_noche", "taller_extra", "taller_suelto", "taller_domicilio", "taller_chapuza"):
        assert enc[k] > 0


# ====================================================================== en el taller: medio turno, noche, horas extra y suelto
def test_el_taller_ajeno_ofrece_las_formas_nuevas_y_la_opcion_las_quita(robot):
    p = _partida(robot)
    l = _ir(robot, p, "taller_chispas")
    menus_juego.lugar(p, l)
    textos = _textos(robot)
    assert any(t.startswith("Trabajar aquí de mecánico, jugando el turno") for t in textos)
    assert any(t.startswith("Medio turno de mecánico") for t in textos)
    assert any(t.startswith("Turno de noche") for t in textos)
    assert any(t.startswith("Preguntar si hay algún trabajo suelto") for t in textos)
    assert any(t.startswith("Tu caja de herramientas") for t in textos)
    _cerrar(robot)
    p.cfg["taller_formas"] = "de_dia"
    menus_juego.lugar(p, l)
    assert not any(t.startswith("Turno de noche") for t in _textos(robot))
    _cerrar(robot)
    p.cfg["taller_formas"] = "solo_turno"
    menus_juego.lugar(p, l)
    textos = _textos(robot)
    assert not any(t.startswith(("Medio turno", "Preguntar si hay", "Tu caja")) for t in textos)
    assert any(t.startswith("Trabajar aquí de mecánico, jugando el turno") for t in textos)


def test_medio_turno_dos_coches_media_paga_y_no_cuenta_para_el_contrato(robot):
    p = _partida(robot)
    l = _ir(robot, p, "taller_chispas")
    pant = MM.turno(p, l, "medio")
    t = pant.turno
    assert t.modo == "medio" and t.n == MM.AJ.entero("medio_coches")
    assert "medio turno" in pant.ultimo.lower()
    dinero = p.j.dinero
    hechos = 0
    while t.coche is not None:
        _reparar(robot, t)
        hechos += 1
        if t.coche is None and t.tarea:
            t.tarea = None
        if t.coche is None and t.quedan():
            robot.tecla(pygame.K_RETURN)
    assert hechos == 2
    robot.tecla(pygame.K_RETURN)
    assert t.terminado and robot.app.pila[-1] is p
    sueldo = int(T.AJ("sueldo_turno") * MM.AJ("medio_pct") / 100.0 * p.mult_trabajo("jornada"))
    assert p.j.dinero - dinero >= sueldo and p.j.jornada_dia == p.dia


def test_turno_de_noche_solo_de_noche_y_con_urgencias(robot, monkeypatch):
    p = _partida(robot)
    l = _ir(robot, p, "taller_chispas", hora=12 * 60)
    assert MM.turno(p, l, "noche") is None                   # de día no
    p.reloj = 23 * 60
    monkeypatch.setitem(MM.AJ.n, "urgente_pct", 100)
    try:
        pant = MM.turno(p, l, "noche")
        t = pant.turno
        assert t.modo == "noche" and 1 <= t.n <= MM.AJ.entero("noche_coches_max")
        assert t.coche.get("urgente") and any(f in pant.ultimo for f in MM.AJ.lista("frases_urgente"))
    finally:
        pass
    t.coche["clase"] = "normal"                               # un cliente que acepta el presupuesto
    assert _reparar(robot, t)
    assert t.urgentes == 1
    n, texto = MM.plus_noche(p, t, False, 1.0)
    assert n == MM.AJ.entero("urgente_prima") and texto
    assert MM.mult_guardia(p) > 1 and MM.grua_averia_pct(p) >= T.AJ("grua_averia_pct")
    p.cfg["taller_formas"] = "de_dia"
    assert MM.mult_guardia(p) == 1.0


def test_horas_extra_con_la_o_y_el_cansancio_lo_impide(robot):
    p = _partida(robot)
    l = _ir(robot, p, "taller_chispas")
    pant = MT.turno_empleado(p, l)
    t = pant.turno
    robot.tecla(pygame.K_o)                                   # aún quedan coches
    assert t.extra == 0
    while t.coche is not None:
        _reparar(robot, t)
        t.tarea = None
        if t.coche is None and t.quedan():
            robot.tecla(pygame.K_RETURN)
    n = t.n
    t.minutos = 60
    robot.tecla(pygame.K_o)
    assert t.extra == 1 and t.n == n + 1 and t.coche is not None and t.coche.get("extra")
    t.coche["clase"] = "normal"                               # un cliente que acepta el presupuesto
    _reparar(robot, t)
    assert t.extra_hechos == 1
    robot.tecla(pygame.K_o)                                   # solo una de serie
    assert t.extra == 1
    dinero = p.j.dinero
    robot.tecla(pygame.K_RETURN)
    assert t.terminado and p.j.dinero - dinero >= int(MM.AJ("extra_paga") * p.mult_trabajo("jornada"))
    # muy cansado o cansada, no
    p.j.jornada_dia = -1
    pant = MT.turno_empleado(p, l)
    t = pant.turno
    t.coche = None
    t.atendidos = t.n
    t.minutos = 60 * 20
    robot.tecla(pygame.K_o)
    assert t.extra == 0


def test_trabajo_suelto_sin_turno_cobrado_por_trabajo(robot):
    p = _partida(robot)
    l = _ir(robot, p, "taller_chispas")
    MM.sueltos_hoy(p)["hay"][l.id] = True
    dinero = p.j.dinero
    pant = MM.suelto(p, l)
    t = pant.turno
    assert t.modo == "suelto_taller" and t.n == 1 and p.j.jornada_dia != p.dia
<<<<<<< 60b3e22df410947b9c5292bc15debb6b3671310a
    t.coche["clase"] = "normal"
    assert _reparar(robot, t)
=======
    t.coche["clase"] = "normal"                               # un cliente corriente: con prisa o pandillero, a veces se va sin arreglar (azar)
    _reparar(robot, t)
>>>>>>> b1cda596969c685ee1b0a86905c169ebe12ce5fe
    if not t.terminado:
        robot.tecla(pygame.K_RETURN)
    assert t.terminado and p.j.dinero > dinero
    assert MM.sueltos_hoy(p)["n"] == 1
    MM.sueltos_hoy(p)["hay"][l.id] = False
    assert MM.suelto(p, l) is None and "nada suelto" in robot.dicho()


# ====================================================================== dejar las herramientas
def test_g_devuelve_b_lleva_el_banco_y_tab_lo_dice(robot):
    p = _partida(robot)
    l = _ir(robot, p, "taller_chispas")
    pant = MT.turno_empleado(p, l)
    t = pant.turno
    _herramienta(robot, t, "carraca")
    assert t.mano == "carraca"
    _herramienta(robot, t, "llave_impacto")                   # la carraca se queda en el banco
    assert t.mano == "llave_impacto" and t.banco == ["carraca"]
    robot.tecla(pygame.K_TAB)
    assert "carraca" in pant.ultimo.lower() and "llave de impacto" in pant.ultimo.lower()
    robot.tecla(pygame.K_g)                                   # la de la mano, a su sitio
    assert t.mano is None and t.banco == ["carraca"]
    robot.tecla(pygame.K_b)
    m = robot.app.pila[-1]
    assert isinstance(m, Menu)
    _elegir(robot, "Coger la carraca")
    assert t.mano == "carraca" and t.banco == []
    robot.tecla(pygame.K_b)
    _elegir(robot, "Dejar en")
    assert t.mano is None and t.banco == ["carraca"]
    # el estante dice dónde está
    robot.tecla(pygame.K_h)
    est = robot.app.pila[-1]
    assert any("carraca" in txt.lower() and "está en" in txt for _, txt, _ in est._cosas)
    robot.app.cerrar(est)
    robot.tecla(pygame.K_g)                                   # con las manos vacías, lo último del banco
    assert t.banco == []


def test_la_revision_del_jefe_plus_por_orden_y_nota_por_lo_de_fuera(robot):
    p = _partida(robot)
    l = _ir(robot, p, "taller_chispas")
    t = MT.Turno(p, l)
    t.usadas = 3
    r = MM.revisar_orden(p, t)
    assert r["plus"] == MM.AJ.entero("orden_plus") and r["nota"] == 0
    t.banco = ["carraca", "gato"]
    r = MM.revisar_orden(p, t)
    assert r["plus"] == 0 and r["nota"] == -MM.AJ("orden_fuera") * 2 and r["texto"]
    t.perdidas = ["carraca"]
    r = MM.revisar_orden(p, t)
    assert r["descuento"] == MM.precio_herramienta("carraca") > 0
    p.cfg["taller_orden"] = "estricto"
    assert MM.revisar_orden(p, t)["nota"] < -MM.AJ("orden_fuera") * 2
    p.cfg["taller_orden"] = "no"
    r = MM.revisar_orden(p, t)
    assert r == {"nota": 0.0, "descuento": 0, "plus": 0, "texto": ""}


def test_una_herramienta_olvidada_en_el_motor_se_pilla_con_el_4(robot, monkeypatch):
    p = _partida(robot)
    l = _ir(robot, p, "taller_chispas")
    pant = MT.turno_empleado(p, l)
    t = pant.turno
    t.banco = ["gato"]
    monkeypatch.setitem(MM.AJ.n, "olvido_pct", 100)
    try:
        c = t.coche
        a = c["averia"]
        c["fase"] = "montar"
        c["desmontados"] = len(a["desmontar"])
        c["montados"] = len(a["montar"]) - 1
        t.mano = a["herramienta"]
        t.pieza_mano = a["pieza"]
        if a["requiere"] == "elevador":
            t.elevado = True
        robot.tecla(pygame.K_RETURN)
        m = robot.app.pila[-1]
        m.i = next(i for i, (clave, _) in enumerate(t.opciones_paso()) if clave == str(c["montados"]))
        robot.tecla(pygame.K_RETURN)
    finally:
        pass
    assert c["fase"] == "probar" and t.olvidada == "gato"
    robot.tecla(pygame.K_4)                                    # repasar el vano
    assert t.olvidada is None and "gato" in t.banco and "gato" in pant.ultimo.lower()


def test_una_olvidada_que_no_se_pilla_se_va_con_el_coche_y_se_descuenta(robot, monkeypatch):
    p = _partida(robot)
    l = _ir(robot, p, "taller_chispas")
    t = MT.Turno(p, l)
    t.nuevo_coche()
    t.coche["fase"] = "probar"
    t.olvidada = "carraca"
    monkeypatch.setitem(MM.AJ.n, "pillar_pct", -1000)
    try:
        antes, despues = MM.al_probar(t)
    finally:
        pass
    assert not antes and "carraca" in despues.lower() and t.perdidas == ["carraca"]
    assert t.coche["nota"] == 100 - MM.AJ("orden_olvidada")
    assert MM.revisar_orden(p, t)["descuento"] > 0


# ====================================================================== tu caja
def test_la_caja_se_compra_ahorra_tiempo_se_gasta_y_se_rompe(robot):
    p = _partida(robot)
    p.j.dinero = 5000
    x = next(x for x in MM.CAJA if x["herramienta"] == "carraca" and x["ahorro"] > 0)
    assert MM.comprar(p, x) and MM.en_caja(p, "carraca") and p.j.dinero == 5000 - x["precio"]
    assert "carraca" in MM.caja_txt(p).lower()
    l = _ir(robot, p, "taller_chispas")
    t = MT.Turno(p, l)
    t.con_caja = True
    assert MM.factor_tiempo(t, "carraca") == 1 - x["ahorro"] / 100.0
    assert [h["id"] for h in t.herramientas()] == ["carraca"]
    assert "no lo llevas" in t.coger_herramienta("llave_impacto").lower()
    MM.caja(p)["carraca"]["usos"] = 1.5
    t.mano = "carraca"
    aviso = MM.uso(t, "carraca")
    assert "gastada" in aviso
    aviso = MM.uso(t, "carraca")
    assert "roto" in aviso and not MM.en_caja(p, "carraca") and t.mano is None
    p.cfg["taller_desgaste"] = "no"
    MM.comprar(p, x)
    MM.caja(p)["carraca"]["usos"] = 0.5
    assert MM.uso(t, "carraca") == "" and MM.en_caja(p, "carraca")


# ====================================================================== a domicilio y chapuzas
def _furgoneta(p):
    x, y = p.pos()
    v = p.crear_vehiculo("furgoneta", x + 3, y, 0, "aparcado", None, None)
    p.ultimo_veh = v
    return v


def test_a_domicilio_con_furgoneta_y_solo_tu_caja(robot):
    p = _partida(robot)
    _caja_entera(p)
    p.tal()["practica"] = 40
    e = MM.estado(p)
    x = next(x for x in MM.LLAMADAS if "bateria_descargada" in x["averias"] and x["vehiculo"] == "coche")
    ya = MM.ahora(p)
    random.seed(3)
    MM._nueva(p, e, x, "domicilio", ya)
    assert e["ofertas"] and "Mecánico a domicilio" in robot.dicho()
    of = e["ofertas"][0]
    of["averia"] = "bateria_descargada"
    of["euros"] = 70
    MM.aceptar(p, of)
    assert e["actual"] and e["actual"]["fase"] == "ir" and not e["ofertas"]
    l = p.lug(of["lugar"])
    _ir(robot, p, l.id, hora=p.reloj)
    MM._llegar(p, e)                                           # sin furgoneta no
    assert e["actual"]["fase"] == "ir" and "furgoneta" in robot.dicho().lower()
    _furgoneta(p)
    MM._llegar(p, e)
    pant = robot.app.pila[-1]
    assert isinstance(pant, MT.PantallaTaller)
    t = pant.turno
    assert t.modo == "domicilio" and t.con_caja and t.coche["averia"]["id"] == "bateria_descargada"
    assert of["quien"]["nombre"] in t.cliente_nombre()
    robot.tecla(pygame.K_e)                                    # sin elevador
    assert "gato" in pant.ultimo.lower()
    dinero = p.j.dinero
    _reparar(robot, t, presupuesto=False)
    # las pinzas se quedan en el suelo: Intro avisa una vez y la G las guarda
    if not t.terminado:
        robot.tecla(pygame.K_g)
        robot.tecla(pygame.K_RETURN)
    assert t.terminado and p.j.dinero - dinero >= 70 * MM.AJ("mal_pct") / 100.0
    assert MM.en_caja(p, "pinzas_arranque") and e["actual"] is None


def test_a_domicilio_lo_que_se_deja_en_el_suelo_se_pierde(robot):
    p = _partida(robot)
    _caja_entera(p)
    l = _ir(robot, p, "taller_chispas")
    t = MM.preparar(MT.Turno(p, l), "domicilio")
    t.con_caja = True
    t.oferta = {"quien": {"nombre": "Remedios", "genero": "m"}, "euros": 50}
    MM.estado(p)["actual"] = dict(t.oferta, tipo="domicilio")
    t.banco = ["carraca"]
    t.entregados = 1
    t.ultimo_contento = True
    texto = MM.terminar_aparte(p, t)
    assert "carraca" in texto.lower() and not MM.en_caja(p, "carraca")


def test_chapuza_bien_da_prestigio_y_mal_se_sabe(robot):
    p = _partida(robot)
    _caja_entera(p)
    l = _ir(robot, p, "taller_chispas")
    e = MM.estado(p)
    fama = e["fama"]
    for bien in (True, False):
        t = MM.preparar(MT.Turno(p, l), "chapuza")
        t.con_caja = True
        t.oferta = {"quien": {"nombre": "Anselmo", "genero": "h"}, "euros": 20}
        e["actual"] = dict(t.oferta, tipo="chapuza")
        t.entregados = 1
        t.ultimo_contento = bien
        dinero = p.j.dinero
        texto = MM.terminar_aparte(p, t)
        if bien:
            assert e["fama"] > fama and p.j.dinero - dinero == 20 and e["chapuzas"] == 1
            assert "Anselmo" in texto
        else:
            assert e["fama"] < fama + MM.AJ("fama_bien") and any(f.replace("{vecino}", "Anselmo") in texto for f in MM.AJ.lista("frases_chapuza_se_sabe")), texto
            assert p.j.dinero - dinero == int(20 * MM.AJ("mal_pct") / 100.0)


def test_llamadas_y_chapuzas_llegan_solas_segun_la_opcion(robot, monkeypatch):
    p = _partida(robot)
    _caja_entera(p)
    p.tal()["practica"] = 40
    e = MM.estado(p)
    p.reloj = 11 * 60
    monkeypatch.setitem(MM.AJ.n, "domicilio_prob", 100)
    monkeypatch.setitem(MM.AJ.n, "chapuza_prob", 100)
    try:
        MM._cada_hora(p, e, MM.ahora(p))
        assert {o["tipo"] for o in e["ofertas"]} == {"domicilio", "chapuza"}
        e["ofertas"] = []
        p.cfg["taller_domicilio"] = "nunca"
        p.cfg["taller_chapuzas"] = "nunca"
        MM._cada_hora(p, e, MM.ahora(p))
        assert e["ofertas"] == []
        p.cfg["taller_domicilio"] = p.cfg["taller_chapuzas"] = "normal"
        MM.caja(p).clear()                                     # sin caja no te llaman
        MM._cada_hora(p, e, MM.ahora(p))
        assert e["ofertas"] == []
    finally:
        pass


def test_el_movil_tiene_la_seccion(robot):
    p = _partida(robot)
    ops = MM.opciones_movil(p, __import__("juego.menus", fromlist=["x"]).Opcion)
    assert ops and "Mecánico a domicilio" in ops[0].texto
    MM.menu_movil(p)
    assert isinstance(robot.app.pila[-1], Menu)
    p.cfg["taller_formas"] = "solo_turno"
    assert MM.opciones_movil(p, __import__("juego.menus", fromlist=["x"]).Opcion) == []


# ====================================================================== partidas viejas
def test_una_partida_sin_lo_nuevo_carga_y_se_pone_al_dia(robot):
    p = _partida(robot)
    p.tal().pop("mas", None)
    d = p.a_dict()
    e = MM.estado(p)
    assert e["caja"] == {} and e["ofertas"] == [] and e["actual"] is None and e["fama"] == 50.0
    MM.actualizar(p, 0.1)
    d["jugador"]["talleres"].pop("mas", None)
    p.cargar_dict(d)
    assert MM.estado(p)["caja"] == {}
