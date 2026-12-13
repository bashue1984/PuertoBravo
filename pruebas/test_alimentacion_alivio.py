"""Consumos reales: saciedad, pago, existencias, perjuicios y alivio sin premios por abrir menús."""
import copy

import pytest

from juego import compra as C, mente as MN, estres_personas as EP
from juego import menus_cocina as MC, menus_lugar as ML, menus_lugares as MLS
from juego import necesidades_npc as N, domicilio as DO, sistemas
from juego import recoleccion_cuerpos as RC, cafeina as CA
from juego.entidades import Vehiculo
from juego.menus import Menu, Opcion
from juego.suenos_noche_escena import PantallaSueno
from pruebas.test_171_cocina import _empezar, _dar, _receta, _Azar, datos_de_serie
from pruebas.test_necesidades_npc import _persona, _restaurante
from pruebas.test_menus_comercio_local import _pedido, _pagar
from pruebas.test_ronda import Ronda


def base(robot):
    p = _empezar(robot, vida_realista=True, permitir_trucos=False, estres="fuerte", voces_interiores="no")
    p.j.salud = p.j.salud_max
    p.j.hambre = p.j.sed = 0.
    p.j.dinero = 10000
    p.mv()["estres"] = 85.
    return p


def alivio():
    return MN.AJE("terapia_alivio")


def medir(monkeypatch):
    recibidos = []
    original = EP.aliviar_actividad
    def registrar(p, recibo):
        n = original(p, recibo)
        recibidos.append(n)
        return n
    monkeypatch.setattr(EP, "aliviar_actividad", registrar)
    return recibidos


@pytest.mark.parametrize("producto", ["pan", "manzanas", "leche", "agua_botella", "refresco_lata", "pastillas_cafeina"])
@pytest.mark.parametrize("vehiculo", [False, True])
def test_lote_saciado_consume_una_unidad_y_alivia_una_vez(robot, producto, vehiculo):
    p = base(robot)
    if vehiculo:
        v = Vehiculo(p.modelos["taxi"], *p.pos())
        p.vehiculos.append(v)
        p.j.veh = v
    lote = p._lote_de(p.producto(producto), 2)
    p.j.encima = [lote]
    assert p.comer_lote(p.j.encima, lote)
    assert lote["n"] == 1 and p.j.encima == [lote]
    assert p.j.hambre == p.j.sed == 0 and p.j.salud == p.j.salud_max
    assert p.mv()["estres"] == pytest.approx(85 - alivio())
    assert p.j.dinero == 10000


@pytest.mark.parametrize("caso", ["cancelado", "agotado", "caducado", "crudo", "ausente"])
def test_lote_sin_consumo_no_rebaja_estres_ni_gasta(robot, caso):
    p = base(robot)
    lote = p._lote_de(p.producto("arroz" if caso == "crudo" else "pan"), 1)
    lotes = [] if caso == "ausente" else [lote]
    if caso == "agotado":
        lote["n"] = 0
    if caso == "caducado":
        p.dia = 10
        lote["cad"] = 9
    antes = copy.deepcopy(lotes)
    assert p.comer_lote(lotes, lote, confirmar=(lambda: False) if caso == "cancelado" else None) is None
    assert lotes == antes and p.mv()["estres"] == 85


def test_sonidos_necesidades_y_aseo_no_fingen_consumo(robot):
    p = base(robot)
    p.ha_comido(20)
    p.ha_bebido(20)
    p.tomar(10, 10)
    p.son("comer", cat="interfaz")
    p.son("beber", cat="interfaz")
    p.j.suciedad = 50
    lote = p._lote_de(p.producto("toallitas"), 1)
    assert p.comer_lote([lote], lote)
    assert p.j.suciedad == 35
    assert p.mv()["estres"] == 85


@pytest.mark.parametrize("tipo", ["comida", "carta", "agua", "fuente", "grifo", "bar", "taberna"])
def test_rutas_nativas_saciadas_cobran_solo_si_consumen(robot, tipo):
    p = base(robot)
    dinero = p.j.dinero
    if tipo in ("comida", "carta"):
        comida = (p.datos["comidas"][0] if tipo == "comida" else
                  next(c for c in ML.carta_de(p, next(l for l in p.lugares.values() if l.tipo == "bar")) if c.get("hambre", 0)))
        ML._comprar_comida(p, comida)()
        coste = int(comida["precio"])
    elif tipo == "agua":
        ML._agua(p)[0].accion()
        coste = p.precio("agua", 1)
    elif tipo == "fuente":
        p.beber_en_fuente()
        coste = 0
    elif tipo == "grifo":
        m = MC.menu_cocina(p, p.lugares["casa_abuela"])
        next(o.accion for o in m.opciones if o.texto == "Beber agua del grifo")()
        coste = 0
    else:
        (ML._bar if tipo == "bar" else MLS.taberna)(p, next(l for l in p.lugares.values() if l.tipo == tipo))
        m = p.app.pila[-1]
        next(o.accion for o in m.opciones if o.texto.startswith("Tomar una caña"))()
        coste = p.precio("cana_tapa", 4)
    assert p.j.dinero == dinero - coste
    assert p.mv()["estres"] == pytest.approx(85 - alivio())
    assert p.j.hambre == p.j.sed == 0


@pytest.mark.parametrize("ruta", ["comida", "agua"])
def test_pedido_sin_dinero_no_da_alivio(robot, ruta):
    p = base(robot)
    p.j.dinero = 0
    if ruta == "comida":
        ML._comprar_comida(p, p.datos["comidas"][0])()
    else:
        ML._agua(p)[0].accion()
    assert p.j.dinero == 0 and p.mv()["estres"] == 85


@pytest.mark.parametrize("modo", ["comer", "llevar"])
def test_comercio_una_sola_recompensa_por_consumo_y_no_por_compra(robot, modo):
    p, l, m = _pedido(robot, modo=modo)
    p.j.hambre = p.j.sed = 0.
    p.j.salud = p.j.salud_max
    p.cfg["estres"] = "fuerte"
    p.mv()["estres"] = 85.
    accion = _pagar(m)
    antes = p.j.dinero
    accion()
    assert p.j.dinero < antes
    esperado = 85 - alivio() if modo == "comer" else 85
    assert p.mv()["estres"] == pytest.approx(esperado)
    estado = copy.deepcopy((p.j.dinero, p.j.encima, p.j.comercio_local.datos))
    accion()
    assert (p.j.dinero, p.j.encima, p.j.comercio_local.datos) == estado
    assert p.mv()["estres"] == pytest.approx(esperado)


def test_domicilio_alivia_al_comer_y_no_al_encargar_ni_repetir(robot):
    p = base(robot)
    casa = p.lugares["casa_abuela"]
    if casa.id not in p.j.propiedades:
        p.j.propiedades.append(casa.id)
    p.j.x, p.j.y = casa.x, casa.y
    assert p.pedir_domicilio([DO.CARTA[0]], _Azar())
    d = p.j.pedido
    assert d and p.mv()["estres"] == 85
    dinero = p.j.dinero
    p._entregar_pedido(d, casa)
    assert p.j.pedido is None and p.j.dinero == dinero
    assert p.mv()["estres"] == pytest.approx(85 - alivio())
    p._entregar_pedido(d, casa)
    assert p.mv()["estres"] == pytest.approx(85 - alivio())


@pytest.mark.parametrize("quemado,hambre", [(False, 0), (False, 90), (True, 0)])
def test_cocinar_completado_y_comer_son_dos_acciones_reales(robot, monkeypatch, datos_de_serie, quemado, hambre):
    p = base(robot)
    C.AJ.configurar({"cocina": [{"id": "general", "prob_quemado": 100 if quemado else 0,
                              "prob_especial": 0, "practica_especial": 0}]})
    casa = p.lugares["casa_abuela"]
    r = _receta(p, "huevos_patatas")
    _dar(p, casa, *r["ingredientes"])
    p.j.hambre = hambre
    recibidos = medir(monkeypatch)
    assert p.cocinar(casa, r, _Azar(.1))
    assert p.j.stats["platos_cocinados"] == 1
    assert len(recibidos) == (0 if quemado else 2 if hambre else 1)
    assert recibidos == pytest.approx([alivio()] * len(recibidos))
    assert not any(x.get("id") in r["ingredientes"] for x in p.despensa(casa))
    assert sum(x["n"] for x in p.despensa(casa) if x.get("plato")) == r["raciones"] - bool(hambre)


def test_receta_incompleta_no_premia(robot):
    p = base(robot)
    assert p.cocinar(p.lugares["casa_abuela"], _receta(p, "tortilla")) is None
    assert p.mv()["estres"] == 85 and not p.j.stats.get("platos_cocinados")


def test_comida_con_perjuicio_conserva_el_dano(robot, monkeypatch):
    p = base(robot)
    def perjudica(info, justo=False):
        p.j.salud -= 17
        p.j.efectos.append({"id": "efecto_de_prueba", "t": 10})
    monkeypatch.setattr(p.sis.salud, "al_comer", perjudica)
    lote = p._lote_de(p.producto("pan"), 1)
    lotes = [lote]
    assert p.comer_lote(lotes, lote)
    assert not lotes and p.j.salud == p.j.salud_max - 17
    assert p.j.efectos == [{"id": "efecto_de_prueba", "t": 10}]
    assert p.mv()["estres"] == pytest.approx(85 - alivio())


def test_npc_paga_y_espera_antes_de_aliviar_su_propio_estres(robot):
    p = base(robot)
    p.cfg["horarios"] = "nada"
    l = _restaurante(p)
    q = _persona(p, lugar=l)
    q.hambre = 90
    EP.estado(p, q)["estres"] = 85.
    assert N.persona(p, q, .05)
    assert q.necesidades_npc["fase"] == "cuidado"
    assert EP.estado(p, q)["estres"] == 85
    coste = q.necesidades_npc["pagado"]
    N._terminar(p, q)
    assert EP.estado(p, q)["estres"] == pytest.approx(85 - alivio())
    assert q.dinero == 100 - coste and p.mv()["estres"] == 85
    N._terminar(p, q)
    assert EP.estado(p, q)["estres"] == pytest.approx(85 - alivio())


def test_casa_y_carne_consumen_existencias_reales(robot):
    p = base(robot)
    casa = p.lugares["casa_abuela"]
    interior = sistemas.Interior(p, casa, {})
    interior._picar_algo()
    assert p.mv()["estres"] == pytest.approx(85 - alivio())
    interior._picar_algo()
    assert p.mv()["estres"] == pytest.approx(85 - alivio())
    p.mv()["estres"] = 85
    p.j.objetos[RC.CARNE] = 1
    assert RC.comer(p)
    assert p.j.objetos[RC.CARNE] == 0
    assert not RC.comer(p)
    assert p.mv()["estres"] == pytest.approx(85 - alivio())


def test_red_conserva_saciedad_y_no_recibe_alivio_local(robot):
    p = base(robot)
    p.en_servidor = True
    lote = p._lote_de(p.producto("pan"), 1)
    lotes = [lote]
    assert p.comer_lote(lotes, lote) is None
    assert lote["n"] == 1 and p.mv()["estres"] == 85
    p.en_servidor = False


def test_ronda_despierta_por_la_pausa_nativa_y_conserva_el_menu(robot):
    p = base(robot)
    m = Menu(p.app, "Mesa de prueba", [Opcion("Volver", lambda: p.app.cerrar(m))])
    p.app.abrir(m)
    ficha = {"id": "prueba_ronda", "tono": "agradable", "pasos": [{"texto": "Una playa tranquila."}]}
    sis = p.sis.suenos_noche
    escena = PantallaSueno(p.app, sis, ficha, sis.contexto(ficha, "casa"))
    p.app.abrir(escena)
    antes = copy.deepcopy((p.j.dinero, p.j.encima, p.j.propiedades))
    assert Ronda(robot).volver_a(m)
    assert escena.acabado and p.app.pila[-1] is m
    assert (p.j.dinero, p.j.encima, p.j.propiedades) == antes


@pytest.mark.parametrize("actividad,acierto,espera", [
    ("alimentacion", True, 1), ("parque", True, 1), ("laser_tag", True, 1),
    ("laser_tag", False, 0), ("colegio", True, 0), ("descanso", True, 0),
])
def test_infancia_consumo_y_ocio_solo_tras_completar(robot, monkeypatch, actividad, acierto, espera):
    from pruebas.test_infancia_diario import preparar
    p = preparar(robot)
    p.cfg["estres"] = "fuerte"
    p.mv()["estres"] = 85.
    recibidos = medir(monkeypatch)
    r = p.sis.infancia.realizar(actividad, acierto=acierto)
    assert r["ok"]
    assert len(recibidos) == espera
    assert recibidos == pytest.approx([alivio()] * espera)


def test_infancia_alimentacion_cancelada_no_alivia(robot, monkeypatch):
    from pruebas.test_infancia_diario import preparar
    p = preparar(robot)
    p.cfg["estres"] = "fuerte"
    p.mv()["estres"] = 85.
    recibidos = medir(monkeypatch)
    r = p.sis.infancia.realizar("alimentacion", confirmar=lambda: False)
    assert not r["ok"] and recibidos == []


def test_consumo_conserva_intoxicacion_nativa_del_ultimo_dia(robot, monkeypatch):
    p = base(robot)
    p.cfg["enfermedades"] = "normales"
    nativo = p.sis.salud.al_comer
    tras_enfermar = []
    def ultimo_dia(info, justo=False):
        r = nativo(info, justo=justo, azar=_Azar(0.))
        tras_enfermar.append(p.mv()["estres"])
        return r
    monkeypatch.setattr(p.sis.salud, "al_comer", ultimo_dia)
    lote = p._lote_de(p.producto("pan"), 1)
    lote["cad"] = p.dia
    assert p.comer_lote([lote], lote)
    assert p.sis.salud.st().enferma["id"] == "intoxicacion"
    assert p.j.stats["enfermedades"] == 1
    assert tras_enfermar[0] > 85  # la enfermedad conserva también su estrés nativo
    assert p.mv()["estres"] == pytest.approx(tras_enfermar[0] - alivio())


def test_pedido_sin_existencias_no_consume_ni_alivia(robot):
    p, l, m = _pedido(robot, modo="comer")
    p.cfg["estres"] = "fuerte"
    p.mv()["estres"] = 85.
    p.j.comercio_local.datos["almacenes"] = {
        l.id: {"dia": p.dia, "stock": {"hist_hamburguesa": 0}}}
    antes = copy.deepcopy((p.j.dinero, p.j.encima, p.j.comercio_local.datos, p.j.hambre, p.j.sed, p.j.stats))
    _pagar(m)()
    assert (p.j.dinero, p.j.encima, p.j.comercio_local.datos, p.j.hambre, p.j.sed, p.j.stats) == antes
    assert p.mv()["estres"] == 85


def test_pastilla_alivia_sin_borrar_cafeina_tolerancia_ni_dano_cardiaco(robot, monkeypatch):
    p = base(robot)
    p.cfg["cafeina"] = "normal"
    p.j.sueno = 80.
    p.j.animo = 80.
    e = CA.estado(p)
    e["cuerpo"] = CA.AJ("corazon") - 2
    e["tolerancia"] = 10.
    lote = p._lote_de(p.producto("pastillas_cafeina"), 2)
    lotes = [lote]
    recibidos = medir(monkeypatch)
    assert CA.es_pastilla(p.lote_info(lote)) and CA.activo(p)
    assert p.comer_lote(lotes, lote)
    assert lote["n"] == 1 and lotes == [lote]
    assert recibidos == pytest.approx([alivio()])
    assert p.j.salud == pytest.approx(p.j.salud_max - CA.AJ("corazon_salud"))
    assert p.j.animo == pytest.approx(80 - CA.AJ("corazon_animo"))
    assert e["cuerpo"] == CA.AJ("corazon") and e["nervios"]
    assert e["tolerancia"] == 10 + 2 * CA.AJ("tolerancia_dosis")
    assert p.j.sueno < 80 and p.j.stats["cafes"] == 1
    assert CA.temblor(p) < 0 and CA.factor_descanso(p) < 1
