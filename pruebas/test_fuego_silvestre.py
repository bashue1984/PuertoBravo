"""Un incendio ambiental no es un arma del jugador. Solo quien lo inició conserva la autoría."""
import pytest

from ayudas import elegir
from juego import estado_redes as ER, fuego_silvestre as FS, riesgos_persistentes as RP
from juego import conservacion_urbana as CU, emergencias_edificios as EE, riesgo_exterior as RE, menus_partidas
from juego import ecologia_local as ECO, fenomenos_locales as F, alerta_entorno as AE, servicios_urbanos as SU
from juego import redes_urbanas as R, siniestros_urbanos as SI
from juego.entidades import Persona
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_nucleo_leal import miembro, partida


@pytest.mark.parametrize("tipo", ["forestal", "matorral"])
def test_natural_propagacion_y_extincion_sin_culpa(robot, tipo):
    p = partida(robot, bomberos_acuden=False, invulnerable=True, fauna_poblados=False)
    _poner(p, "fuego_propagable")
    e = ECO.Paraje(p)
    assert F.evento(e, tipo) and AE.activo(p) == tipo
    f = p.vc_fuegos[0]
    q = miembro(p)
    agente = Persona("policia", f["x"], f["y"])
    q.x, q.y = agente.x, agente.y
    p.personas.append(agente)
    q.salud = agente.salud = 1
    antes = p.j.puntos_busqueda
    p._vc_fuegos_paso(6.)
    assert not q.muerto and q.salud == 1
    assert agente.muerto and not getattr(agente, "_causa_baja_jugador", False)
    assert len(p.vc_fuegos) >= 2
    assert not p.j.estrellas and p.j.puntos_busqueda == antes
    for f in list(p.vc_fuegos):
        assert f["fuente"]["autor"] is None and not RP.jugador(f["fuente"])
        p.vc_apagar(f)
    EE.paso(p, 12.)
    assert not p.vc_fuegos and not CU.datos(p)["focos"]


@pytest.mark.parametrize("tipo", ["puro", "cigarrillo", "tabaco", "sustancia", "alcohol"])
def test_origen_explicito_jugador_y_guardado(robot, tipo):
    p = _partida(robot, bomberos_acuden=False, invulnerable=True)
    p.teletransportar(*ER.punto(p, "selva"))
    assert FS.colilla(p, *p.pos(), p.j, tipo)
    assert RP.jugador(p.vc_fuegos[0]["fuente"])
    assert not p.vc_fuegos[0]["testigo"]
    assert menus_partidas.escribir_ranura(p, "1") and menus_partidas.cargar(p.app, "1")
    p = p.app.partida
    EE.paso(p, 6.)
    assert len(p.vc_fuegos) >= 2
    assert all(RP.jugador(f["fuente"]) and not f["testigo"] for f in p.vc_fuegos)


def test_colilla_npc_y_proteccion(robot):
    p = _partida(robot, bomberos_acuden=False)
    x, y = ER.punto(p, "selva")
    q = Persona("civil", x, y)
    p.personas.append(q)
    assert FS.colilla(p, x, y, q, "tabaco")
    EE.paso(p, 6.)
    assert len(p.vc_fuegos) >= 2
    assert all(not RP.jugador(f["fuente"]) and RP.autor(p, f["fuente"]) is q for f in p.vc_fuegos)
    assert p.j.puntos_busqueda == 0
    p.cfg["incendios_campo"] = False
    EE.paso(p, 1.)
    assert not p.vc_fuegos and not FS.colilla(p, x, y, q)
    assert not F.evento(ECO.Paraje(p), "forestal")


def test_temblor_inundacion_y_fuego_en_mapa_blindado(robot):
    p = _partida(robot, fauna_poblados=False)
    CU.datos(p).update(propiedad=True, blindaje=True)
    e = ECO.Paraje(p)
    for tipo in ("terremoto", "inundacion", "forestal"):
        assert F.evento(e, tipo) and AE.activo(p) == tipo
        assert not CU.datos(p).get("estado") and not p.vc_fuegos and not F._estado(e)["danos"]
        assert R.red_publica(p, "luz") and R.red_publica(p, "agua")
        assert e.d["bosque"] == F._estado(e)["alimento"] == 100
        p.dia += 5
    assert F._estado(e)["nivel"] > 50


def test_calle_salir_entrar_y_refugio(robot):
    p = partida(robot, invulnerable=True)
    l = p.lug("tienda_paco")
    k = CU.edif(l.id)
    q = miembro(p)
    q.x, q.y = l.x, l.y
    salio, quedo, llego = [Persona("civil", l.x, l.y) for _ in range(3)]
    p.personas.extend([salio, quedo])
    CU.desgaste(p, k, 100, "desastre")
    RE.aviso(p, "explosion", [k])
    salio.x += 55
    p.personas.append(llego)
    EE.paso(p, 30.)
    assert quedo.muerto and not q.muerto and not llego.muerto and not salio.muerto
    CU.reparar(p, k)
    CU.desgaste(p, k, 100, "desastre")
    RE.aviso(p, "explosion", [k])
    SU.abrir(p)
    elegir(robot, "Abrir un refugio ante los derrumbes")
    EE.paso(p, 31.)
    assert not llego.muerto and not CU.abierto(p, k)
    p.cfg["desastres_urbanos"] = False
    assert not SI.desastre(p, "tsunami", 20)


def test_fuego_del_relato_no_acusa_y_no_duplica(robot):
    import random
    from juego import mundo_vida
    p = _partida(robot, bomberos_acuden=False)
    mv = p.sis.mundo_vida
    mv.st().catastrofe = {"cat": mundo_vida.AJ.lista("catastrofes")[2], "fase": "aviso", "dia": p.dia}
    mv._catastrofe_dia(random.Random(4))
    assert mv.fase() == "golpe" and len(p.vc_fuegos) == 1
    assert not RP.jugador(p.vc_fuegos[0]["fuente"]) and not p.j.puntos_busqueda
    F.impacto_anunciado(p, "otra", ["otra"])
    assert AE.activo(p) == "forestal" and len(p.vc_fuegos) == 1
