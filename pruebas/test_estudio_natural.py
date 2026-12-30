"""Las tomas leen condiciones locales y siguen disponibles desde vehículos."""
from copy import deepcopy

from juego import ecologia_local as ECO, estado_redes as ER, estudio_natural as EN, extras, i18n
from pruebas.test_182_trucos import _partida
from pruebas.test_agua_libre import _barco, _puerto, _vehiculo


def _temas(p, anio=None):
    tomas = EN.temas(p, anio)
    assert len({t["id"] for t in tomas}) == len(tomas)
    for t in tomas:
        assert set(t) == {"id", "nombre", "detalle", "sonido", "tipo"} and all(t.values())
    return {t["id"]: t for t in tomas}


def test_fauna_local_sin_consumir_ni_alterar_el_censo(robot):
    p = _partida(robot, trucos=False)
    p.teletransportar(*ER.punto(p, "selva"))
    e = ECO.Paraje(p)
    e.d["poblaciones"]["mono"] = 3
    e.d["reservas"] = {"selva": True}
    antes = deepcopy(e.d)
    t = _temas(p)
    assert e.d == antes
    assert "Población local, 3." in t["fauna_mono"]["detalle"] and "Hábitat protegido." in t["fauna_mono"]["detalle"]
    assert not {"fauna_helechos", "fauna_alosaurio", "fauna_dodo"} & t.keys()
    e.d["poblaciones"]["mono"] = 0
    assert "fauna_mono" not in _temas(p)
    p.cfg["servicios_urbanos"] = False
    assert "clima" in _temas(p)
    p.cfg["estudios_campo"] = False
    assert EN.temas(p) == []


def test_alerta_de_otra_epoca_sin_arrastrar_la_del_presente(robot):
    p = _partida(robot, trucos=False, contaminacion=True)
    p.j.ciudad_mas.aire = 82
    e = ECO.Paraje(p, -150000000)
    e.d["bosque"] = 70
    e.d["riesgos"] = dict(placas=86, magma=55, ultimo=2, hasta=4, actual="terremoto", seguimiento="tsunami", nivel=64)
    t = _temas(p, e.anio)
    assert {"fauna_alosaurio", "fauna_ictiosaurio", "fauna_diplodocus", "agua_rio", "agua_costa"} <= t.keys()
    assert "fauna_dodo" not in t and "fauna_mono" not in t and "fauna_ginco" not in t
    assert "86 %" in t["sismo"]["detalle"] and "tsunami" in t["sismo"]["detalle"].lower()
    assert "44 %" in t["erosion"]["detalle"] and "64 %" in t["clima"]["detalle"]
    assert "82 %" not in t["contaminacion"]["detalle"] and "82 %" in _temas(p)["contaminacion"]["detalle"]
    assert "fauna_dodo" in _temas(p, 1630) and "fauna_dodo" not in _temas(p, 1912)
    e.d["riesgos"]["ultimo"] = 4
    assert "tsunami" not in _temas(p, e.anio)["sismo"]["detalle"].lower()
    e.d["riesgos"].update(actual="supererupcion", hasta=6)
    assert "Ceniza en suspensión" in _temas(p, e.anio)["contaminacion"]["detalle"]


def test_camara_en_el_rio_desde_el_coche(robot):
    p = _partida(robot)
    v = _vehiculo(p, _puerto(p))
    v.x, v.y = ER.punto(p, "rio")
    z = p.limpieza_zona(p.mundo.id, "rio", *p.pos())
    p.limpieza_estado()["zonas"][z["id"]] = 38
    t = _temas(p)
    assert "fauna_trucha" in t and "38 %" in t["agua_rio"]["detalle"]
    assert "Cámara sumergida" in t["agua_rio"]["detalle"] and t["agua_rio"]["sonido"] == "bajo_agua"
    assert p.j.veh is v
    for k in ("estanque", "lago"):
        v.x, v.y = ER.punto(p, k)
        assert _temas(p)["agua_" + k]["tipo"] == "agua"


def test_inmersion_en_el_mar_en_ingles(robot, monkeypatch):
    p = _partida(robot)
    _, v = _barco(p)
    v.profundidad = 17.5
    anterior = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        assert i18n.cargar("en") == "en"
        t = _temas(p)
        assert t["agua_costa"]["nombre"] == "Ocean floor" and "17.5 metres" in t["agua_costa"]["detalle"]
        assert "Local population" in t["fauna_delfin"]["detalle"]
        assert t["fauna_delfin"]["sonido"] == "bajo_agua" and "fauna_mono" not in t
        assert "Dodo" in _temas(p, 1500)["fauna_dodo"]["nombre"]
        assert t["fauna_cangrejo"]["nombre"] == "Shore crab"
        assert "scallop" in t["fauna_vieira"]["detalle"]
        assert i18n.tr("un salmón") == "a salmon"
    finally:
        i18n.cargar(anterior)


def test_costa_censos_cupos_y_tortugas_solo_para_conservacion(robot):
    p = _partida(robot, trucos=False)
    p.teletransportar(*ER.punto(p, "costa"))
    e = ECO.Paraje(p)
    t = _temas(p)
    costa = ("cangrejo pulpo calamar ostra mejillon vieira lubina langosta gamba almeja sepia dorada "
             "tortuga atun sardinas boqueron caballa mero pez_espada bonito")
    assert all("fauna_" + k in t for k in costa.split())
    antes = e.actual("tortuga")
    assert not e.capturar("tortuga", False) and not e.capturar("tortuga", True)
    assert e.actual("tortuga") == antes
    e.d["poblaciones"]["tortuga"] = 0
    assert "fauna_tortuga" not in _temas(p)
    e.censar("costa")
    e.restaurar("tortuga")
    assert e.actual("tortuga") == 2 and "fauna_tortuga" in _temas(p)
    n = e.actual("pulpo")
    e.capturar("pulpo", False)
    e.capturar("pulpo", False)
    assert e.actual("pulpo") == n - 1
    e.d["reservas"] = {"costa": True}
    n = e.actual("ostra")
    e.capturar("ostra", False)
    assert e.actual("ostra") == n


def test_pesca_en_agua_dulce_y_salada(robot):
    p = _partida(robot, trucos=False)
    peces = p.datos["peces"]
    mar, rio, lago = ({f["nombre"] for f in extras.peces_de(peces, agua, p.mundo.id)}
                      for agua in ("mar", "rio", "lago"))
    mariscos = {"un cangrejo de costa", "un calamar", "una sepia", "una gamba", "una vieira",
                "una ostra", "un mejillón", "una almeja"}
    assert mariscos <= mar and not mariscos.intersection(rio | lago)
    assert "un salmón" in mar & rio and "una perca" in lago - mar
    assert not any("tortuga" in f["nombre"] for f in peces)
    for k in ("lago", "rio"):
        p.teletransportar(*ER.punto(p, k))
        especies = "carpa tenca perca" if k == "lago" else "salmon anguila barbo cangrejo_rio"
        t = _temas(p)
        assert all("fauna_" + s in t for s in especies.split())
    assert "fauna_cangrejo" not in _temas(p, -150000000)
