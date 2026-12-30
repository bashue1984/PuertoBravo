"""Lo que se separa se recupera una vez y el rechazo no es una cantera."""
import json

from ayudas import elegir
from juego import reciclaje_local as R, almacen_industrial as A, estado_redes as ER
from juego.entidades import Jugador
from juego.menus import Menu
from pruebas.test_182_trucos import _poner
from pruebas.test_campo_cultivos import _partida, _campo, _cultivo


def test_preparar_materiales_por_lotes_y_retirarlos_una_vez(robot):
    p = _partida(robot)
    assert R.entregar(p, reciclables=3, resto=5, escombros=2)
    assert R.entregar(p, reciclables=1)
    R.dia(p)
    d = R.estado(p)
    assert d["vertedero"] == 5 and not d["materiales"]
    p.dia += 1
    R.dia(p)
    R.dia(p)
    assert d["materiales"] == {"fibra": 2, "hierro": 1}
    assert d["vertedero"] == 6
    p.dia += 1
    R.dia(p)
    assert d["materiales"]["piedra"] == 2
    p.app.abrir(Menu(p.app, "Servicios", R.opciones(p)))
    elegir(robot, "Centro de reciclaje")
    vieja = next(o for o in p.app.pila[-1].opciones if o.texto.startswith("Retirar materiales"))
    assert vieja.ayuda
    elegir(robot, "Retirar materiales")
    vieja.accion()
    assert not d["materiales"] and A.existencias(p) == {"fibra": 2, "hierro": 1, "piedra": 2}
    p.dia += 500
    R.dia(p)
    assert d["vertedero"] == 6 and not d["materiales"]


def test_vecinos_reciben_compost_maduro_y_cosechan(robot):
    p = _partida(robot)
    d = R.estado(p)
    assert R.entregar(p, organicos=20)
    p.dia += p.sis.ganado_aprovecha.compost_dias() - 1
    R.dia(p)
    assert d["vecinos"] == 0
    p.dia += 1
    R.dia(p)
    assert d["vecinos"] == 40 and not d["parcela"] and d["campo"]["listo"] > p.dia
    R.entregar(p, organicos=20)
    anterior = d["campo"]["listo"]
    p.dia = anterior
    R.dia(p)
    assert d["cosecha"] > 0 and not p.parcela_tiene()


def test_reparto_solo_en_barbecho_sin_mover_el_reloj(robot):
    p = _partida(robot)
    assert p.parcela_alquilar(_campo())
    p.parcela()["hasta"] = p.dia + 1000
    sc = p.sis.sanidad_cultivos
    p.app.abrir(Menu(p.app, "Servicios", R.opciones(p)))
    elegir(robot, "Centro de reciclaje")
    elegir(robot, "Solicitar compost")
    d = R.estado(p)
    R.entregar(p, organicos=100)
    p.dia += p.sis.ganado_aprovecha.compost_dias()
    antes = p.reloj, p.dia
    fert = sc.fert()
    R.dia(p)
    R.dia(p)
    assert (p.reloj, p.dia) == antes and sc.fert() > fert
    assert d["parcela"] == d["vecinos"] == 100
    p.parcela_sembrar(_cultivo("tomate"))
    assert p.parcela_cultivo() is not None
    R.entregar(p, organicos=100)
    p.dia += p.sis.ganado_aprovecha.compost_dias()
    R.dia(p)
    assert d["parcela"] == 100


def test_guardado_aislamiento_y_opciones(robot):
    p = _partida(robot)
    assert not R.entregar(p, organicos=-1, reciclables=10)
    assert not R.entregar(p, resto=True)
    assert not R.entregar(p, reciclables=1.2)
    assert R.entregar(p, resto=15, organicos=18, reciclables=2)
    j = Jugador()
    j.de_dict(json.loads(json.dumps(p.j.a_dict())))
    assert j.redes.datos == p.j.redes.datos
    antes = json.dumps(R.estado(p))
    p.cfg["recogida_selectiva"] = False
    p.dia += 10
    R.dia(p)
    assert not R.entregar(p, resto=1) and not R.opciones(p)
    p.cfg["recogida_selectiva"] = True
    p.en_servidor = True
    assert not R.entregar(p, escombros=5) and not R.opciones(p)
    R.dia(p)
    assert json.dumps(R.estado(p)) == antes
    p.en_servidor = False
    p.mundo = p.mapas["mar"]
    assert not ER.zona(p).get("reciclaje")


def test_reciclaje_total_recompensa_solo_las_cargas_rescatadas(robot):
    p = _partida(robot)
    p.cfg["permitir_trucos"] = True
    d = R.estado(p)
    p.j.ciudadania = 10
    assert R.entregar(p, resto=8)
    _poner(p, "reciclaje_total")
    assert not R.entregar(p)
    assert R.entregar(p, reciclables=4)
    p.app.abrir(Menu(p.app, "Servicios", R.opciones(p)))
    elegir(robot, "Centro de reciclaje")
    assert d["vertedero"] == 8 and p.j.ciudadania == 10
    antigua = next(o for o in p.app.pila[-1].opciones if o.texto.startswith("Recuperar el contenido"))
    elegir(robot, "Recuperar el contenido")
    antigua.accion()
    assert not d["vertedero"] and p.j.ciudadania == 11
    assert d["rescate"] == 8
    assert "prestigio" in R.entregar(p, resto=4)
    assert not d["vertedero"] and p.j.ciudadania == 12 and d["rescate"] == 12
    assert "recuperadas" in " ".join(o.texto for o in p.app.pila[-1].opciones)
    p.truco_alternar("reciclaje_total")
    assert not p.truco("reciclaje_total")
    p.dia += p.sis.ganado_aprovecha.compost_dias()
    R.dia(p)
    R.dia(p)
    assert sum(d["materiales"].values()) == 10 and d["vecinos"] == 12
    assert not d["vertedero"] and p.j.ciudadania == 12
