"""La custodia conserva los objetos reales, no una recompensa futura."""
import copy
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from juego import ciclo_vida as C, infancia_pertenencias as P
from juego.entidades import Jugador


@pytest.fixture
def partida():
    j = Jugador()
    j.infancia.datos = dict(fase="infancia", guardian_id="madre", guardian="Madre")
    j.ciclo_vida = dict(v=1, jugador={"edad_dias": 13 * C.ANIO},
                       familia={"madre": {"id": "madre", "cuerpo": {"muerto": False},
                                          "tr_bolsillo": {"objetos": ["reloj"]}}}, sociales={})
    raiz = Path(__file__).resolve().parents[1]
    datos = json.loads((raiz / "data/datos/infancia_pertenencias.json").read_text(encoding="utf-8"))
    p = SimpleNamespace(j=j, datos=datos, dia=1, mensajes=[])
    p.decir = lambda texto, *args, **kw: p.mensajes.append(texto)
    p.app = SimpleNamespace(partida=p, pila=[])
    j.armas["pistola"] = {"cargador": 4, "reserva": 27, "ampliado": True, "dano": 2.5}
    j.objetos.update(jetpack=1, hiperimpulsor=1, botiquin=3)
    j.sustancias = {"alcohol": 5, "desconocida": 2}
    j.intimos = {"velas": 2}
    j.mochila = [{"id": "reloj", "robado": False}, {"id": "reloj", "robado": True}]
    j.encima = [{"id": "pan", "n": 4, "cad": 9}, {"plato": True, "nombre": "Guiso", "n": 2, "salud": 5}]
    j.almacen = {"casa": {"armas": {"pistola": {"cargador": 8, "reserva": 90}},
                          "sust": {"alcohol": 12}, "objetos": [{"id": "libro_firmado", "robado": False}]}}
    j.despensa = {"casa": [{"id": "pan", "n": 8, "cad": 19}]}
    return p


def nativos(p):
    return copy.deepcopy({k: getattr(p.j, k) for k in
                          ("armas", "objetos", "sustancias", "intimos", "mochila", "encima", "almacen", "despensa")})


@pytest.mark.parametrize("categoria,ident", [
    ("armas", "pistola"), ("armas", "arma_de_un_mod"), ("sustancias", "alcohol"),
    ("sustancias", "desconocida"), ("intimos", "velas"), ("objetos", "jetpack"),
    ("objetos", "hiperimpulsor"), ("objetos", "ganzua"), ("objetos", "organos_recolectados"),
])
def test_restringidos_se_conservan_sin_consumir(partida, categoria, ident):
    antes = nativos(partida)
    assert not P.permitido(partida, categoria, ident)
    assert P.bloquear(partida, categoria, ident)
    assert nativos(partida) == antes


def test_cuidado_y_recuerdos_no_se_marcan_como_adultos(partida):
    assert P.permitido(partida, "armas", "punos")
    assert P.permitido(partida, "objetos", "botiquin")
    assert P.permitido(partida, "mochila", "libro_firmado")
    assert P.permitido(partida, "comida", "pan")
    assert P.retener(partida, "armas", "punos") == 0


def test_retener_es_explicito_y_conserva_ammo_y_mejoras(partida):
    antes = nativos(partida)
    P.listado(partida)
    assert not partida.j.infancia.datos.get("custodia")
    partida.j.arma = "pistola"
    assert P.retener(partida, "armas", "pistola") == 1
    assert partida.j.arma == "punos"
    assert nativos(partida) == antes
    assert P.retener(partida, "armas", "pistola") == 0
    filas = [f for f in P.listado(partida) if f["categoria"] == "armas" and f["id"] == "pistola" and not f["lugar"]]
    assert len(filas) == 1 and filas[0]["custodia"] and filas[0]["bloqueado"]
    assert (filas[0]["cargador"], filas[0]["reserva"]) == (4, 27)


def test_nuevas_adquisiciones_no_son_confiscadas_silenciosamente(partida):
    assert P.retener(partida, "objetos", "jetpack") == 1
    partida.j.objetos["jetpack"] += 1
    filas = [f for f in P.listado(partida) if f["categoria"] == "objetos" and f["id"] == "jetpack"]
    assert sorted((f["cantidad"], f["custodia"], f["bloqueado"]) for f in filas) == [
        (1, False, True), (1, True, True)]
    assert partida.j.objetos["jetpack"] == 2


def test_custodia_parcial_bloquea_cantidad_retenida_sin_duplicar(partida):
    assert P.retener(partida, "objetos", "botiquin", 2) == 2
    assert P.permitido(partida, "objetos", "botiquin", 1)
    assert not P.permitido(partida, "objetos", "botiquin", 2)
    assert sum(f["cantidad"] for f in P.listado(partida) if f["id"] == "botiquin") == 3


def test_mochila_y_comida_retienen_los_registros_y_caducidades(partida):
    antes = nativos(partida)
    P.retener(partida, "mochila", "reloj", 1)
    P.retener(partida, "comida", "pan", 4)
    P.retener(partida, "comida", "Guiso", 2)
    assert P.bloquear_lote(partida, partida.j.encima, partida.j.encima[0])
    assert P.bloquear_lote(partida, partida.j.encima, partida.j.encima[1])
    assert nativos(partida) == antes


def test_el_armario_no_confunde_el_arma_o_comida_que_llevas(partida):
    antes = nativos(partida)
    P.retener(partida, "armas", "pistola", lugar="casa")
    P.retener(partida, "comida", "pan", 8, lugar="casa")
    assert P.retenidas(partida, "armas", "pistola") == 0
    assert P.retenidas(partida, "armas", "pistola", "casa") == 1
    assert P.permitido(partida, "comida", "pan")
    assert P.bloquear_lote(partida, partida.j.despensa["casa"], partida.j.despensa["casa"][0])
    assert nativos(partida) == antes


def test_guardado_nativo_conserva_custodia_y_todas_las_propiedades(partida):
    P.retener(partida, "armas", "pistola")
    P.retener(partida, "sustancias", "alcohol", 3)
    P.retener(partida, "mochila", "reloj", 1)
    antes = nativos(partida)
    datos = json.loads(json.dumps(partida.j.a_dict()))
    otro = Jugador()
    otro.de_dict(datos)
    partida.j = otro
    assert nativos(partida) == antes
    assert P.retenidas(partida, "armas", "pistola") == 1
    assert P.retenidas(partida, "sustancias", "alcohol") == 3
    assert P.retenidas(partida, "mochila", "reloj") == 1


@pytest.mark.parametrize("campo", ["muerto", "desaparecido"])
def test_muerte_del_tutor_devuelve_bloqueado_sin_botin_duplicado(partida, campo):
    P.retener(partida, "armas", "pistola")
    antes = nativos(partida)
    tutor = partida.j.ciclo_vida["familia"]["madre"]
    bolsillo = copy.deepcopy(tutor["tr_bolsillo"])
    tutor["cuerpo"][campo] = True
    P.actualizar(partida)
    assert not partida.j.infancia.datos.get("custodia")
    assert not P.permitido(partida, "armas", "pistola")
    assert nativos(partida) == antes and tutor["tr_bolsillo"] == bolsillo
    f = next(f for f in P.listado(partida) if f["id"] == "pistola" and not f["lugar"])
    assert not f["custodia"] and f["bloqueado"]


def test_tutor_sustituto_no_hereda_custodia_del_fallecido(partida):
    P.retener(partida, "objetos", "botiquin")
    partida.j.ciclo_vida["familia"]["madre"]["muerto"] = True
    partida.j.infancia.datos.update(guardian_id="padre", guardian="Padre")
    partida.j.ciclo_vida["familia"]["padre"] = {"cuerpo": {}}
    P.actualizar(partida)
    assert P.permitido(partida, "objetos", "botiquin", 3)


def test_cumplir_18_devuelve_sin_esperar_la_carcel_y_sin_duplicar(partida):
    P.retener(partida, "armas", "pistola")
    P.retener(partida, "objetos", "botiquin", 3)
    antes = nativos(partida)
    partida.j.infancia.datos["fase"] = "transicion"
    partida.j.ciclo_vida["jugador"]["edad_dias"] = 18 * C.ANIO
    assert P.permitido(partida, "armas", "pistola")
    assert P.permitido(partida, "objetos", "botiquin", 3)
    for _ in range(3):
        P.actualizar(partida)
        assert not any(f["bloqueado"] or f["custodia"] for f in P.listado(partida))
    assert nativos(partida) == antes


def test_partida_adulta_y_herencia_no_requieren_copiar_objetos(partida):
    P.retener(partida, "armas", "pistola")
    legado = json.loads(json.dumps(partida.j.a_dict()))
    assert legado["armas"]["pistola"]["ampliado"]
    assert legado["armas"]["pistola"]["reserva"] == 27
    partida.j.infancia.datos = {}
    assert P.permitido(partida, "armas", "pistola")
    assert not P.bloquear(partida)


def test_cantidades_invalidas_no_retienen_y_no_crean_items(partida):
    antes = nativos(partida)
    for n in (-1, float("nan"), float("inf"), "mal"):
        assert P.retener(partida, "objetos", "botiquin", n) == 0
    assert P.retener(partida, "armas", "inexistente") == 0
    assert nativos(partida) == antes


def test_saneamiento_de_referencias_nunca_restaura_objetos_perdidos(partida):
    P.retener(partida, "objetos", "botiquin", 3)
    partida.j.objetos["botiquin"] = 1
    P.actualizar(partida)
    assert P.retenidas(partida, "objetos", "botiquin") == 1
    partida.j.objetos["botiquin"] = 0
    P.actualizar(partida)
    assert P.retenidas(partida, "objetos", "botiquin") == 0
    assert partida.j.objetos["botiquin"] == 0


def test_nombres_de_comida_se_leen_del_catalogo_nativo(partida):
    from juego import menus_pertenencias_infancia as M
    partida.datos["productos"] = [{"id": "pan", "nombre": "Pan de la panadería"}]
    assert M.nombre(partida, {"categoria": "comida", "id": "pan"}) == "Pan de la panadería"
