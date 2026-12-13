"""El prólogo conserva propiedad y edad; no confisca ni recrea pertenencias."""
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
    j.ciclo_vida = dict(v=1,
                       familia={"madre": {"id": "madre", "cuerpo": {"muerto": False},
                                          "tr_bolsillo": {"objetos": ["reloj"]}}}, sociales={})
    raiz = Path(__file__).resolve().parents[1]
    datos = json.loads((raiz / "data/datos/infancia_pertenencias.json").read_text(encoding="utf-8"))
    p = SimpleNamespace(j=j, datos=datos, dia=1, mensajes=[])
    p.decir = lambda texto, *args, **kw: p.mensajes.append(texto)
    p.app = SimpleNamespace(partida=p, pila=[])
    j.ciclo_vida["jugador"] = C.nuevo_cuerpo(p, edad=13, ident="jugador:pertenencias")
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


def legado(p, *, cantidad=1):
    p.j.infancia.datos["custodia"] = [
        dict(categoria="armas", id="pistola", lugar="", cantidad=1, guardian_id="madre"),
        dict(categoria="objetos", id="botiquin", lugar="", cantidad=cantidad, guardian_id="madre"),
        dict(categoria="comida", id="pan", lugar="casa", cantidad=8, guardian_id="madre"),
    ]


def test_custodia_antigua_se_libera_sin_cambiar_objetos_ammo_o_mejoras(partida):
    antes = nativos(partida)
    legado(partida, cantidad=3)
    partida.j.arma = "pistola"
    assert P.actualizar(partida) == 3
    assert not partida.j.infancia.datos.get("custodia")
    assert partida.j.arma == "punos"
    assert nativos(partida) == antes
    assert P.permitido(partida, "objetos", "botiquin", 3)
    assert not P.permitido(partida, "armas", "pistola")
    assert P.actualizar(partida) == 0


def test_llamadas_antiguas_no_crean_custodia_ni_pierden_adquisiciones(partida):
    antes = nativos(partida)
    for categoria, ident, lugar in (
            ("armas", "pistola", ""), ("objetos", "botiquin", ""),
            ("mochila", "reloj", ""), ("comida", "pan", "casa")):
        assert P.retener(partida, categoria, ident, 2, lugar=lugar) == 0
        assert P.retenidas(partida, categoria, ident, lugar) == 0
    assert not partida.j.infancia.datos.get("custodia")
    assert nativos(partida) == antes
    partida.j.objetos["jetpack"] += 1
    filas = [f for f in P.listado(partida) if f["categoria"] == "objetos" and f["id"] == "jetpack"]
    assert len(filas) == 1 and filas[0]["cantidad"] == 2
    assert not filas[0]["custodia"] and filas[0]["bloqueado"]


def test_listado_no_duplica_depositos_al_liberar_custodia(partida):
    legado(partida, cantidad=3)
    antes = nativos(partida)
    filas = P.listado(partida)
    assert not any(f["custodia"] for f in filas)
    pistolas = [f for f in filas if f["categoria"] == "armas" and f["id"] == "pistola"]
    assert len(pistolas) == 2
    assert {(f["lugar"], f["cargador"], f["reserva"]) for f in pistolas} == {
        ("", 4, 27), ("casa", 8, 90)}
    assert nativos(partida) == antes


def test_guardar_cargar_con_custodia_antigua_conserva_todas_las_propiedades(partida):
    legado(partida, cantidad=3)
    antes = nativos(partida)
    datos = json.loads(json.dumps(partida.j.a_dict()))
    otro = Jugador()
    otro.de_dict(datos)
    partida.j = otro
    P.actualizar(partida)
    assert nativos(partida) == antes
    assert not partida.j.infancia.datos.get("custodia")
    assert P.retenidas(partida, "armas", "pistola") == 0
    assert not P.permitido(partida, "armas", "pistola")


@pytest.mark.parametrize("guardian", ["vive", "muerto", "desaparecido", "ausente"])
def test_liberar_no_depende_del_estado_del_tutor_ni_da_botin(partida, guardian):
    legado(partida)
    antes = nativos(partida)
    tutor = partida.j.ciclo_vida["familia"]["madre"]
    bolsillo = copy.deepcopy(tutor["tr_bolsillo"])
    if guardian == "ausente":
        del partida.j.ciclo_vida["familia"]["madre"]
    elif guardian != "vive":
        tutor["cuerpo"][guardian] = True
    P.actualizar(partida)
    assert not partida.j.infancia.datos.get("custodia")
    assert nativos(partida) == antes and tutor["tr_bolsillo"] == bolsillo


def test_cumplir18_desbloquea_sin_entregar_copias_nuevas(partida):
    legado(partida)
    antes = nativos(partida)
    partida.j.infancia.datos["fase"] = "transicion"
    partida.j.ciclo_vida["jugador"]["edad_dias"] = 18 * C.ANIO
    assert P.permitido(partida, "armas", "pistola")
    for _ in range(3):
        P.actualizar(partida)
        assert not any(f["bloqueado"] or f["custodia"] for f in P.listado(partida))
    assert nativos(partida) == antes


@pytest.mark.parametrize("custodia", [None, "roto", {}, [{"cantidad": 99}], []])
def test_migracion_invalida_no_restaura_items_perdidos(partida, custodia):
    partida.j.infancia.datos["custodia"] = custodia
    partida.j.objetos["botiquin"] = 0
    antes = nativos(partida)
    P.actualizar(partida)
    assert not partida.j.infancia.datos.get("custodia")
    assert nativos(partida) == antes and partida.j.objetos["botiquin"] == 0


def test_nombres_de_comida_se_leen_del_catalogo_nativo(partida):
    from juego import menus_pertenencias_infancia as M
    partida.datos["productos"] = [{"id": "pan", "nombre": "Pan de la panadería"}]
    assert M.nombre(partida, {"categoria": "comida", "id": "pan"}) == "Pan de la panadería"
