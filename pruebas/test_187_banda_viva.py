"""Issue 139 (1.8.6): una banda viva, con sus tareas nuevas, el romance dentro de la banda y quien conduce por ti."""
import random

from juego import banda_viva as BV, banda_tareas as BT, banda_romance as BR, config
from juego.menus import Opcion
from pruebas.test_185_sedes import _banda, _comprar


def _p(robot, **cfg):
    p = _banda(robot.nueva_partida())
    for k, v in cfg.items():
        p.cfg[k] = v
    return p


def test_las_opciones_existen():
    for k in ("banda_viva", "banda_tareas_mas", "banda_romance", "banda_chofer"):
        assert config.POR_DEFECTO[k] is True
    assert config.POR_DEFECTO["llamadas_banda"] == "todas" and config.OPCIONES["llamadas_banda"] == ["todas", "pocas", "no"]


def test_cada_uno_tiene_su_historia_y_hablar_acerca(robot):
    p = _p(robot)
    f = p.banda_fichas()[0]
    bv = p.sis.banda_viva
    assert bv.historia(f) == bv.historia(f) and bv.historia(f) in BV.AJ.lista("historias")
    dicho = []
    ops = bv.opciones_ficha(f, dicho.append)
    antes = f["lealtad"]
    ops[1].accion()
    assert dicho and f["lealtad"] == antes + BV.AJ.entero("charla_lealtad")
    ops[2].accion()                                               # otra charla el mismo día no suma más
    assert f["lealtad"] == antes + BV.AJ.entero("charla_lealtad")


def test_se_pelean_y_tu_decides(robot):
    p = _p(robot)
    a, b = p.banda_fichas()[:2]
    bv = p.sis.banda_viva
    x = bv._nuevo_aviso("pelea", a, otro=b, texto="pelea")
    assert bv.opciones_movil(Opcion) and len(bv.opciones_aviso(x)) == 3
    la, lb = a["lealtad"], b["lealtad"]
    bv.resolver(x, "a")
    assert a["lealtad"] > la and b["lealtad"] < lb and not p.j.banda_viva.avisos
    # sin contestar, acaba mal
    x = bv._nuevo_aviso("pelea", a, otro=b, texto="pelea")
    x["hasta"] = 0
    bv._caducar()
    assert int(b["baja"]) >= p.dia and not p.j.banda_viva.avisos


def test_las_llamadas_piden_y_se_contestan(robot):
    p = _p(robot)
    bv = p.sis.banda_viva
    p.j.dinero = 10000
    for semilla in range(40):
        p.j.banda_viva.llamadas_hoy = 0
        bv._llamar(random.Random(semilla))
    tipos = {x["tipo"] for x in p.j.banda_viva.avisos}
    assert tipos & {"dinero", "ayuda", "consejo", "queja"}
    for x in list(p.j.banda_viva.avisos):
        como = bv.opciones_aviso(x)[0][1]
        assert isinstance(bv.resolver(x, como), str)
    assert not p.j.banda_viva.avisos


def test_la_sede_se_oye_y_los_momentos_juntos_unen(robot):
    p = _p(robot)
    _comprar(p)
    bv = p.sis.banda_viva
    p.reloj = 15 * 60
    assert bv.vida_txt()
    p.j.dinero = 100000
    a, b = p.banda_fichas()[:2]
    antes = bv.relacion(a, b)
    t = bv.momento("cena")
    assert "Cenáis" in t and bv.relacion(a, b) > antes
    assert "Dentro de unos días" in bv.momento("futbol")


def test_opinan_del_reparto(robot):
    p = _p(robot)
    f = p.banda_fichas()[0]
    l = f["lealtad"]
    assert p.sis.banda_viva.al_repartir(40) and f["lealtad"] > l
    assert p.sis.banda_viva.al_repartir(5) and f["lealtad"] == l


def test_las_tareas_nuevas_salen_y_se_resuelven(robot):
    p = _p(robot)
    f = p.banda_fichas()[0]
    ops = p.sis.banda_tareas.opciones_tarea(f, lambda t, x: (lambda: f.__setitem__("tarea", t)))
    textos = " ".join(o.texto for o in ops)
    for palabra in ("Robar coches", "Seguir", "Cobrar deudas", "Buscar gente", "carteles", "Vengarse", "Entrenar", "Trabajillos", "Escoltarte"):
        assert palabra in textos
    caja = p.bp()["caja"]
    t = p.sis.banda_tareas.resolver(f, "trabajillos", "", random.Random(1))
    assert p.bp()["caja"] > caja and f["n"] in t
    p.j.dinero = 1000
    antes = f["punteria"]
    p.sis.banda_tareas.resolver(f, "entrenar", "tiro", random.Random(1))
    assert f["punteria"] == antes + BT.AJ.entero("entrenar_sube") and p.j.dinero == 1000 - BT.AJ.entero("entrenar_precio")
    f["tarea"] = "reclutar"
    assert p.sis.banda_tareas.factor_candidatos() > 1.0
    f["tarea"] = "robar"
    assert p.tarea_txt(f) == "Roba coches por encargo"


def test_seguir_a_una_banda_avisa_del_asalto(robot):
    p = _p(robot)
    f = p.banda_fichas()[0]
    f["nervios"] = 100                                           # con nervios de acero, siempre saca algo
    BT.AJ.n["seguir_pillado"], BT.AJ.n["seguir_prob"] = 0, 100
    try:
        p.sis.banda_tareas._seguir(f, "rival|Los Otros", random.Random(1))
    finally:
        BT.AJ.n["seguir_pillado"], BT.AJ.n["seguir_prob"] = BT.AJ._n["seguir_pillado"], BT.AJ._n["seguir_prob"]
    f["tarea"] = "seguir:rival|Los Otros"
    assert "Los Otros" in p.sis.banda_tareas.aviso_asalto("Los Otros")


def test_el_romance_pasa_a_la_vida_social_y_tiene_consecuencias(robot):
    p = _p(robot, adultos=True)
    if not p.sis.banda_romance.activo():
        return                                                   # sin vida sentimental en esta partida de prueba
    f = next((x for x in p.banda_fichas() if p.sis.banda_romance.le_gustas(x)), None)
    if f is None:
        return
    f["lealtad"] = 80
    p.sis.banda_romance.coquetear(f)
    assert p.sis.banda_romance.es_tuyo(f) and p.persona_social(BR.PREFIJO + str(f["id"])) is not None
    otros = [o for o in p.banda_fichas() if o is not f]
    antes = [o["lealtad"] for o in otros]
    assert p.sis.banda_romance.al_ascender(f)
    assert all(o["lealtad"] <= a for o, a in zip(otros, antes))
    p.j.relaciones[BR.PREFIJO + str(f["id"])]["estado"] = "ex"
    antes = f["lealtad"]
    p.sis.banda_romance._al_dia(p.dia, azar=random.Random(1))
    assert f["lealtad"] == antes - BR.AJ.entero("ruptura_lealtad") or p.banda_ficha(f["id"]) is None


def test_quien_conduce_es_de_los_tuyos(robot):
    p = _p(robot)
    f = p.banda_fichas()[0]
    p.j.dinero = 1000
    ops = p.sis.banda_chofer.opciones_ficha(f, lambda t: None)
    assert ops
    p.sis.banda_chofer.pedir(f)
    assert p.chofer and p.chofer["nombre"] == f["n"] and p.j.banda_viva.chofer["id"] == f["id"]
    assert p.sis.banda_chofer.ficha() is f
    p.sis.banda_chofer._al_dia(p.dia + 1)
    assert not p.chofer and not p.j.banda_viva.chofer
