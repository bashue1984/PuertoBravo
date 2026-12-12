"""Las protecciones personales atraviesan daños y muertes nativos sin revivir PNJ."""
import copy
import math

import pytest

from juego import ciclo_vida as C, herencia_personaje as H
from juego import proteccion_jugador as PJ, vehiculos_calle as VC
from juego import equipo_especial as EE, incendios_persistentes as F
from juego import movilidad_personal as MP, agua_libre
from juego.combate import Combate
from pruebas.test_182_trucos import _partida, _poner, _enemigo
from pruebas.test_herencia_personaje import archivos


def _base(robot):
    p = _partida(robot, vida_realista=False, invulnerable=False,
                 muerte_permanente=False, atropellos_realistas=True,
                 bomberos_acuden=False, fraude_seguro="realista")
    p.mision = p.trabajo = None
    p.j.blindaje, p.j.salud = 0, 3
    p.app.pila[:] = [p]
    C.estado(p)
    return p


def _foto(p):
    return p.j, C.cuerpo(p)["id"], p.dia, p.reloj, p.j.stats["muertes"], archivos()


def _sigue(p, foto):
    j, ident, dia, reloj, muertes, previas = foto
    assert p.app.partida is p and p.j is j and C.cuerpo(p)["id"] == ident
    assert math.isfinite(j.salud) and j.salud >= 1
    assert not p.transicion and p.app.pila[-1] is p
    assert (p.dia, p.reloj, j.stats["muertes"]) == (dia, reloj, muertes)
    assert not C.cuerpo(p).get("muerto") and not C.estado(p).get("muerte_pendiente")
    assert not p.j.herencia_personaje and archivos() == previas


@pytest.mark.parametrize("ruta", ["directo", "explosion", "gas", "caida", "fuego", "ahogo", "vehiculo", "fraude"])
def test_inmortal_daño_nativo_no_hospital_ni_sucesion(robot, monkeypatch, ruta):
    p = _base(robot)
    _poner(p, "inmortal")
    foto = _foto(p)
    x, y = p.pos()
    if ruta == "directo":
        p.danar_jugador(10000, p.pos())
    elif ruta == "explosion":
        p._estallar({"x": x, "y": y, "radio": 12, "dano": 10000, "arma": "granada"})
    elif ruta == "gas":
        EE._herir(p, p.j, 10000, {"tipo": "gas_indoloro", "x": x, "y": y})
    elif ruta == "caida":
        MP._impactar(p, 100)
    elif ruta == "fuego":
        _poner(p, "fuego_propagable")
        assert F.ignite(p, x, y, damage=10000, owner="player")
        F.step(p, .5)
    elif ruta == "ahogo":
        monkeypatch.setattr(agua_libre, "tierra_firme", lambda *args: False)
        p.nadando, p.buceando, p.aire, p.t_fondo = True, True, .1, 1e9
        p.nadar(1)
        assert not p.buceando and p.aire == 0
        assert not p.truco("aire_infinito")
    else:
        v = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
        if ruta == "vehiculo":
            p._subir(v, False)
            p.explotar(v)
            assert p.j.veh is None and v not in p.vehiculos
        else:
            v.vel = 100
            p.fs_empezar()
            assert p.fs_atropello(v) and p.fs()["veces"] == 1
    _sigue(p, foto)
    assert p.j.salud == 1 and not p.truco("invencible")


@pytest.mark.parametrize("arma", ["punos", "pistola"])
def test_ataque_npc_nativo_con_punos_y_disparos_no_mata_inmortal(robot, monkeypatch, arma):
    from juego import combate
    p = _base(robot)
    _poner(p, "inmortal")
    p.j.salud = 1
    q = _enemigo(p, p.j.x + .5, p.j.y, 80)
    q.arma, q.t_disparo = arma, 0
    monkeypatch.setattr(combate.random, "random", lambda: 0)
    foto = _foto(p)
    p.actualizar_personas(.1, entorno=False)
    assert q.ha_resistido and q.t_disparo > 0
    _sigue(p, foto)
    assert p.j.salud == 1


def test_inmortal_permite_dano_menor_y_al_quitarlo_reanuda_muerte(robot):
    p = _base(robot)
    _poner(p, "inmortal")
    p.j.salud = 70
    p.danar_jugador(5, p.pos())
    assert 1 < p.j.salud < 70
    p.truco_alternar("inmortal")
    antes = p.j.stats["muertes"]
    p.danar_jugador(10000, p.pos())
    assert p.j.stats["muertes"] == antes + 1 and p.transicion


@pytest.mark.parametrize("proteccion", ["inmortal", "invencible", "invulnerable", "ninguna"])
def test_atropello_mortal_real_respeta_cada_proteccion(robot, monkeypatch, proteccion):
    p = _base(robot)
    p.j.salud = 70
    if proteccion == "invulnerable":
        p.cfg["invulnerable"] = True
    elif proteccion != "ninguna":
        _poner(p, proteccion)
    foto = _foto(p)
    c = dict(VC.clase("turismo"), vel_mortal=1, mortal_pct=100)
    monkeypatch.setattr(VC.random, "random", lambda: 0)
    muerto = p.vc_arrollado(c, 100, p.pos(), 10000, "Atropello de prueba")
    if proteccion == "ninguna":
        assert muerto and p.j.stats["muertes"] == foto[4] + 1 and p.transicion
    else:
        assert not muerto
        _sigue(p, foto)
        assert p.j.salud == (1 if proteccion == "inmortal" else 70)


@pytest.mark.parametrize("proteccion", ["inmortal", "invencible", "ninguna"])
def test_sangrado_nativo_respeta_proteccion_y_conserva_lesion(robot, proteccion):
    p = _base(robot)
    p.j.salud = 1
    p.vc_lesionar("herida")
    lesion = copy.deepcopy(p.j.lesion)
    if proteccion != "ninguna":
        _poner(p, proteccion)
    foto = _foto(p)
    p._vc_lesion_paso(600)
    if proteccion == "ninguna":
        assert p.j.stats["muertes"] == foto[4] + 1 and p.transicion
    else:
        _sigue(p, foto)
        assert p.j.salud == 1 and p.j.lesion == lesion


@pytest.mark.parametrize("ruta", ["mixin", "combate", "permanente", "herencia"])
def test_guardias_previas_a_custodia_hospital_y_archivo(robot, ruta):
    p = _base(robot)
    _poner(p, "inmortal")
    p.cfg["muerte_permanente"] = True
    foto = _foto(p)
    p.j.salud = 0
    if ruta == "mixin":
        p.morir()
    elif ruta == "combate":
        Combate.morir(p)
    elif ruta == "permanente":
        assert p.vs_al_morir()
    else:
        assert H.muerte_natural(p, automatico=True)
    _sigue(p, foto)
    assert p.j.salud == 1


def test_guardia_de_muerte_saca_del_vehiculo_roto_sin_repararlo(robot):
    p = _base(robot)
    _poner(p, "inmortal")
    v = p.crear_vehiculo("sedan", *p.pos(), 0, "aparcado")
    p._subir(v, False)
    v.salud = 0
    foto = _foto(p)
    p.j.salud = 0
    p.morir()
    _sigue(p, foto)
    assert p.j.veh is None and v.salud == 0


@pytest.mark.parametrize("causa", ["vejez", "enfermedad"])
def test_inmortal_protege_agonia_y_muerte_pendiente_antes_del_relevo(robot, causa):
    p = _base(robot)
    _poner(p, "inmortal")
    c = C.cuerpo(p)
    c["agonia"] = {"restante": 1, "causa": causa}
    C._agonia(p, None, c, None, 5, True)
    assert not c.get("agonia") and not c["muerto"]
    c["muerto"], c["causa_muerte"] = True, causa
    C.estado(p)["muerte_pendiente"] = True
    p.j.salud = 0
    foto = _foto(p)
    assert not C.procesar_muerte(p)
    _sigue(p, foto)
    assert p.j.salud == 1 and not c.get("causa_muerte")


def test_inmunidad_enfermedad_no_es_escudo_contra_violencia_o_vejez(robot):
    p = _base(robot)
    _poner(p, "inmunidad_enfermedades", "estres_seguro")
    c = C.cuerpo(p)
    c.update(muerto=True, causa_muerte="enfermedad")
    C.estado(p)["muerte_pendiente"] = True
    p.j.salud = 0
    assert not C.procesar_muerte(p)
    assert p.j.salud == 1 and not c["muerto"]
    c["agonia"] = {"restante": 1, "causa": "vejez"}
    C._agonia(p, None, c, None, 5, True)
    assert c["muerto"] and C.estado(p)["muerte_pendiente"]
    c["muerto"] = False
    C.estado(p).pop("muerte_pendiente")
    c.pop("agonia")
    p.danar_jugador(10000, p.pos())
    assert p.j.stats["muertes"] == 1 and p.transicion


@pytest.mark.parametrize("natural", [False, True])
def test_inmortal_no_protege_npc(robot, natural):
    p = _base(robot)
    _poner(p, "inmortal")
    q = _enemigo(p, p.j.x + 2, p.j.y, 10)
    c = C.cuerpo(p, q)
    if natural:
        c["agonia"] = {"restante": 1, "causa": "vejez"}
        C._agonia(p, q, c, None, 5, False)
    else:
        p.danar_persona(q, 10000)
    assert q.muerto and q.salud <= 0


def test_guardado_recarga_proteccion_sin_reviver_cuerpo_anterior(robot):
    p = _base(robot)
    _poner(p, "inmortal")
    p.danar_jugador(10000, p.pos())
    ident = C.cuerpo(p)["id"]
    d = copy.deepcopy(p.a_dict())
    p.app.empezar_partida(d)
    nuevo = robot.p
    assert nuevo is not p and nuevo.truco("inmortal") and C.cuerpo(nuevo)["id"] == ident
    nuevo.app.pila[:] = [nuevo]
    foto = _foto(nuevo)
    nuevo.danar_jugador(10000, nuevo.pos())
    _sigue(nuevo, foto)
    p.j.salud = 0
    assert not PJ.evitar_muerte(p) and p.j.salud == 0


@pytest.mark.parametrize("estado", ["archivada", "consumida", "muerta", "desaparecida"])
def test_no_revivir_vidas_ya_terminadas(robot, estado):
    p = _base(robot)
    _poner(p, "inmortal")
    if estado == "archivada":
        p._herencia_iniciada = True
    elif estado == "consumida":
        p._herencia_consumida = True
    else:
        C.cuerpo(p)["muerto" if estado == "muerta" else "desaparecido"] = True
    p.j.salud = 0
    antes = copy.deepcopy(p.j.ciclo_vida)
    assert not PJ.evitar_muerte(p) and p.j.salud == 0
    assert p.j.ciclo_vida == antes


@pytest.mark.parametrize("modo", ["permiso", "servidor", "conexion", "amigos"])
def test_inmortal_guardado_no_evita_permisos_nativos(robot, monkeypatch, modo):
    p = _base(robot)
    _poner(p, "inmortal")
    if modo == "permiso":
        p.cfg["permitir_trucos"] = False
    elif modo == "servidor":
        p.en_servidor = True
    elif modo == "conexion":
        p.app.enlace = object()
    else:
        monkeypatch.setattr(p, "online_activo", lambda: True)
    assert not p.truco("inmortal")
    assert PJ.limitar_salud(p, -30) == -30
    assert not PJ.evitar_muerte(p)
