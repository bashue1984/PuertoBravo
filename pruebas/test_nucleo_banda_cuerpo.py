"""Viajes y llamadas nativos no reemplazan al miembro ni regeneran su equipo."""
import copy
import json

import pytest

from juego import sistemas as S, nucleo_estado as NE, nucleo_espiritu as NS
from juego import necesidades_npc as N, ciclo_vida as C, prestamo_vehiculos as PV
from juego import golpes
from juego.entidades import Vehiculo
from pruebas.test_183_foro856_banda import _partida, _banda, _con_mercancia, _con_coche, Azar
from pruebas.test_nucleo_lealtad_banda import incorporar
from pruebas.test_182_trucos import _elegir


def preparado(robot):
    p = _partida(robot, adultos=True, vida_realista=False)
    f = _banda(p, n=1)[0]
    q = incorporar(p, f)
    q.salud, q.punteria = 47., .93
    q.tr_bolsillo["objetos"] = [{"tipo": "arma", "id": "pistola", "municion": 2,
                                "metadatos": {"serie": "reserva"}, "robado": True}]
    q.tr_bolsillo["municion"] = 3
    return p, f, q


def actuales(p, ident):
    return [q for q in N.actores(p) if C.cuerpo(p, q)["id"] == ident]


def test_mandar_a_casa_y_llamar_conserva_cuerpo_salud_punteria_y_bienes(robot):
    p, f, q = preparado(robot)
    ident, necesidades = C.cuerpo(p, q)["id"], q.necesidades_id
    bolsillo, arma = copy.deepcopy(q.tr_bolsillo), q.arma
    S.despedir(p)
    assert q not in p.personas
    n, texto = S.llamar(p)
    assert n == 1 and texto
    gente = actuales(p, ident)
    assert len(gente) == 1
    nuevo = gente[0]
    assert nuevo.salud == 47 and nuevo.punteria == .93
    assert nuevo.necesidades_id == necesidades and nuevo.tr_bolsillo == bolsillo and nuevo.arma == arma
    assert NE.banda(p, f) is NE.ficha(p, nuevo)
    assert S.llamar(p)[0] == 0 and actuales(p, ident) == [nuevo]


def test_prestar_y_volver_no_pierde_el_bolsillo_del_actor(robot, monkeypatch):
    p, f, q = preparado(robot)
    ident, bolsillo = C.cuerpo(p, q)["id"], copy.deepcopy(q.tr_bolsillo)
    _con_mercancia(p)
    casa, coche = _con_coche(p)
    origen, _, clase = next(x for x in p.pres_vehiculos() if x[1] is coche)
    destino = p.pres_destinos(clase)[0][0]
    assert p.pres_prestar(f, origen, coche, clase, destino)[0]
    assert q not in p.personas
    monkeypatch.setitem(PV.AJ.n, "control_pct", 0)
    monkeypatch.setitem(PV.AJ.n, "accidente_pct", 0)
    p.dia += PV.AJ.entero("dias")
    p.dia_prestamos(Azar(.99))
    assert coche in p.j.garajes[casa] and not f["tarea"]
    assert S.llamar(p)[0] == 1
    nuevo = actuales(p, ident)[0]
    assert nuevo.salud == 47 and nuevo.tr_bolsillo == bolsillo


def test_guardar_y_cargar_ausente_conserva_un_solo_miembro(robot):
    p, f, q = preparado(robot)
    ident, bolsillo = C.cuerpo(p, q)["id"], copy.deepcopy(q.tr_bolsillo)
    S.despedir(p)
    datos = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(datos)
    p = p.app.partida
    S.llamar(p)
    gente = actuales(p, ident)
    assert len(gente) == 1 and gente[0].tr_bolsillo == bolsillo and gente[0].salud == 47
    S.llamar(p)
    assert len(actuales(p, ident)) == 1


def test_actor_ya_presente_se_reutiliza_y_ocupante_no_se_duplica(robot):
    p, f, q = preparado(robot)
    ident = C.cuerpo(p, q)["id"]
    q.de_banda, q.bid = False, None
    assert S.llamar(p)[0] == 1 and actuales(p, ident) == [q]
    v = Vehiculo(p.modelos["sedan"], q.x, q.y, 0)
    p.vehiculos.append(v)
    p.personas.remove(q)
    v.pasajeros = [q]
    assert S.llamar(p)[0] == 0 and actuales(p, ident) == [q]
    assert q in v.pasajeros and q.salud == 47


@pytest.mark.parametrize("error", ["cuerpo", "necesidades", "recibo"])
def test_fila_no_autorizada_no_crea_un_aliado_nuevo(robot, error):
    p, f, q = preparado(robot)
    S.despedir(p)
    fila = N._estado(p)["miembros"][str(f["id"])]
    if error == "cuerpo":
        fila["cuerpo"]["ciclo_vida"]["id"] = "otro-cuerpo"
    elif error == "necesidades":
        fila["cuerpo"]["necesidades_id"] = "otra-persona"
    else:
        fila["nucleo_transicion"] = {"recibo": "falso"}
    cantidad = len(p.personas)
    assert S.llamar(p)[0] == 0 and len(p.personas) == cantidad
    assert NE.miembros(p)


def test_enlazar_por_bid_no_roba_el_cuerpo_del_nucleo(robot):
    p, f, q = preparado(robot)
    S.despedir(p)
    falso = p.crear_aliado()
    falso.de_banda, falso.bid = True, f["id"]
    ident = C.cuerpo(p, falso)["id"]
    N.enlazar(p, falso)
    assert C.cuerpo(p, falso)["id"] == ident and not NE.miembro(p, falso)
    # La coincidencia de bid tampoco le concede las ventajas de ese puesto.
    p.banda_ligar()
    assert NE.miembro(p, falso) is False and falso.bid is None


def test_espiritu_fuera_del_mapa_reencarna_y_vuelve_con_bienes_exactos(robot):
    p, f, q = preparado(robot)
    r = NE.ficha(p, q)
    antiguo, necesidades = r["cuerpo"], r["necesidades_id"]
    bolsillo = copy.deepcopy(q.tr_bolsillo)
    S.despedir(p)
    assert NS.entrar(p, r["vida"])
    assert NS.reencarnar(p, r["vida"])
    assert r["cuerpo"] != antiguo and r["necesidades_id"] == necesidades
    fila = N._estado(p)["miembros"][str(f["id"])]
    assert fila["nucleo_transicion"]["anterior"] == antiguo
    assert S.llamar(p)[0] == 1
    nuevo = actuales(p, r["cuerpo"])[0]
    assert nuevo.tr_bolsillo == bolsillo and C.edad(p, nuevo) == pytest.approx(18)
    assert nuevo.ciclo_vida is r["vida"] and not actuales(p, antiguo)


def test_despedir_del_empleo_no_borra_el_nucleo_ni_sus_posesiones(robot):
    p, f, q = preparado(robot)
    bolsillo = copy.deepcopy(q.tr_bolsillo)
    golpes.menu_miembro(p, f)
    _elegir(robot, "Retirar a")
    _elegir(robot, "Sí, echar")
    assert p.j.banda == 0 and q in p.personas and not q.de_banda and q.bid is None
    assert NE.miembro(p, q) and q.tr_bolsillo == bolsillo


def test_remate_directo_no_mata_espiritu_con_cheats_apagados(robot):
    p, f, q = preparado(robot)
    assert NS.entrar(p, q)
    p.cfg["permitir_trucos"] = False
    p.sis.heridos._muere(q)
    assert not q.muerto and q.salud > 0 and q in p.personas
    assert NE.espiritual(p, q) and p.banda_ficha(f["id"]) is f


@pytest.mark.parametrize("otro_mapa", [False, True])
def test_retirar_ausente_conserva_fila_y_restaura_sin_teletransporte_ni_doble(robot, otro_mapa):
    p, f, q = preparado(robot)
    ident, bolsillo = C.cuerpo(p, q)["id"], copy.deepcopy(q.tr_bolsillo)
    mapa, xy, entrada = p.mundo.id, (q.x, q.y), p.pos()
    guarda = p.crear_aliado()
    guarda.de_banda = False
    N._preparar(p, guarda)
    guarda_id = guarda.necesidades_id
    S.despedir(p)
    if otro_mapa:
        destino = next(m for m in p.mapas.values() if m.id != mapa and m.tipo == "ciudad")
        p.cambiar_mapa(destino.id, *destino.punto_libre(30, 30))
    golpes.menu_miembro(p, f)
    _elegir(robot, "Retirar a")
    _elegir(robot, "Sí, echar")
    assert p.j.banda == 0 and not actuales(p, ident)
    estado = N._estado(p)
    assert str(f["id"]) not in estado["miembros"]
    filas = [r for r in estado["mapas"][mapa] if r.get("cuerpo", {}).get("ciclo_vida", {}).get("id") == ident]
    assert len(filas) == 1 and (filas[0]["x"], filas[0]["y"]) == xy
    assert filas[0].get("nucleo_rol_retirado")
    datos = json.loads(json.dumps(p.a_dict()))
    assert any(r.get("cuerpo", {}).get("ciclo_vida", {}).get("id") == ident
               for r in datos["necesidades_npc"]["mapas"][mapa])
    p.app.empezar_partida(datos)
    p = p.app.partida
    if otro_mapa:
        assert not actuales(p, ident)
        p.cambiar_mapa(mapa, *entrada)
    gente = actuales(p, ident)
    assert len(gente) == 1
    nuevo = gente[0]
    assert NE.miembro(p, nuevo) and not getattr(nuevo, "de_banda", False)
    assert nuevo.salud == 47 and nuevo.punteria == .93 and nuevo.tr_bolsillo == bolsillo
    assert (nuevo.x, nuevo.y) == xy
    N.restaurar(p)
    assert actuales(p, ident) == [nuevo]
    if not otro_mapa:
        assert sum(getattr(a, "necesidades_id", None) == guarda_id for a in p.personas) == 1
        assert sum(a.tipo == "aliado" for a in p.personas) == 2
    datos = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(datos)
    p = p.app.partida
    gente = actuales(p, ident)
    assert len(gente) == 1 and gente[0].tr_bolsillo == bolsillo
    assert (gente[0].x, gente[0].y) == xy and gente[0].salud == 47


def test_retirar_ausente_sin_prueba_conserva_puesto_y_bienes(robot):
    p, f, q = preparado(robot)
    S.despedir(p)
    fila = N._estado(p)["miembros"][str(f["id"])]
    fila["cuerpo"]["necesidades_id"] = "ajeno"
    antes = copy.deepcopy(fila)
    golpes.menu_miembro(p, f)
    _elegir(robot, "Retirar a")
    _elegir(robot, "Sí, echar")
    assert p.j.banda == 1 and p.banda_ficha(f["id"]) is f
    assert N._estado(p)["miembros"][str(f["id"])] == antes
    ident = C.cuerpo(p, q)["id"]
    assert not any(r.get("cuerpo", {}).get("ciclo_vida", {}).get("id") == ident
                   for filas in N._estado(p)["mapas"].values() for r in filas)


@pytest.mark.parametrize("valida", [True, False])
def test_recibo_de_retiro_se_valida_durante_constructor_sin_habilitar_poderes(robot, monkeypatch, valida):
    p, f, q = preparado(robot)
    ident, bolsillo = C.cuerpo(p, q)["id"], copy.deepcopy(q.tr_bolsillo)
    guarda = p.crear_aliado()
    guarda.de_banda = False
    N._preparar(p, guarda)
    guarda_id = guarda.necesidades_id
    S.despedir(p)
    golpes.menu_miembro(p, f)
    _elegir(robot, "Retirar a")
    _elegir(robot, "Sí, echar")
    datos = json.loads(json.dumps(p.a_dict()))
    fila = next(r for r in datos["necesidades_npc"]["mapas"][p.mundo.id]
                if r.get("cuerpo", {}).get("ciclo_vida", {}).get("id") == ident)
    if not valida:
        fila["nucleo_rol_retirado"] = "recibo-ajeno"
        filas = datos["necesidades_npc"]["mapas"][p.mundo.id]
        filas.remove(fila)
        filas.insert(0, fila)
    original, vistos = N.restaurar, []

    def restaurar(nueva):
        if nueva.app.partida is not nueva:
            actual = next(r for r in N._estado(nueva)["mapas"][nueva.mundo.id]
                          if r.get("cuerpo", {}).get("ciclo_vida", {}).get("id") == ident)
            assert NE.ficha(nueva, ident) is None
            vistos.append(N.NB.retirado(nueva, actual))
        return original(nueva)

    monkeypatch.setattr(N, "restaurar", restaurar)
    p.app.empezar_partida(datos)
    p = p.app.partida
    assert vistos == [valida]
    gente = actuales(p, ident)
    if valida:
        assert len(gente) == 1 and gente[0].tr_bolsillo == bolsillo
    else:
        assert not gente
        assert sum(getattr(a, "necesidades_id", None) == guarda_id for a in p.personas) == 1
