"""El menú de trucos y la guía de la ciudad consultan los mismos títulos y contratos."""
from ayudas import al_juego, elegir
from juego import conservacion_urbana as CU, discos as D, emergencias_edificios as EE
from juego import impactos_urbanos as IU, menus_conservacion as MC, menus_partidas as MP
from juego import menus_trucos as MT, proveedores as P, recursos_mineros as M, redes_urbanas as R
from juego import reservas_locales as RL, siniestros_urbanos as SU, trucos as T, trucos_servicios as TS
from pruebas.test_182_trucos import _partida
from pruebas.test_proveedores import alcalde


def _abrir(robot, p):
    MT.menu_principal(p)
    elegir(robot, "Servicios urbanos y tecnología")


def test_titulos_locales_y_sin_estado_duplicado(robot):
    p = _partida(robot)
    _abrir(robot, p)
    nuevos = T.de_categoria("servicios_ciudad")
    assert len(nuevos) == 9 and all(t["donde"] == "solo" and t["ayuda"] for t in nuevos)
    assert "reciclaje_total" in {t["id"] for t in nuevos}
    for k in TS.LOCALES:
        elegir(robot, T.POR_ID[k]["nombre"])
        assert not p.truco_guardado(k)
    assert not p.trucos_marcada()
    CU.datos(p)["propiedad"] = True
    CU.desgaste(p, "linea", 100, "uso")
    elegir(robot, "Proteger este mapa")
    elegir(robot, "Energía renovable ilimitada")
    assert CU.protegida(p) and CU.renovable(p) and CU.salud(p, "linea") == 100
    assert p.tru()["usos"] == 2 and not p.tru()["activos"]
    assert set(T.puestos(p)) == {"blindaje_mapa", "renovables_mapa"}
    assert MC.alternar(p, "renovable") and not p.truco_guardado("renovables_mapa")
    al_juego(robot)
    MT.menu_puestos(p)
    elegir(robot, "Proteger este mapa")
    assert not CU.protegida(p) and not T.puestos(p)
    assert MC.alternar(p, "blindaje") and p.truco("blindaje_mapa")
    al_juego(robot)
    assert MP.escribir_ranura(p, "1") and MP.cargar(p.app, "1")
    q = p.app.partida
    assert q.truco_guardado("blindaje_mapa") and CU.protegida(q)
    q.mundo = q.mapas["villaseca"]
    assert not T.puestos(q) and not q.truco("blindaje_mapa")


def test_equipos_sin_comprar_mapa(robot):
    p = _partida(robot)
    p.j.dinero = 6000
    d = RL.catalogo(p)["crudo"]
    for k in ("plataforma", "equipo:crudo"):
        assert M._mantener(p, d, None, k, "comprar", 3000)
        assert CU.desgaste(p, k, 85, "uso")
    _abrir(robot, p)
    elegir(robot, "Proteger mis equipos")
    assert p.truco("blindaje_equipos") and not CU.protegida(p)
    assert CU.salud(p, "plataforma") == CU.salud(p, "equipo:crudo") == 100
    assert not CU.desgaste(p, "plataforma", 90, "desastre")
    assert CU.desgaste(p, "equipo:gas", 90, "desastre") == 90
    assert M._mantener(p, d, None, "plataforma", "blindar")
    assert not p.truco_guardado("blindaje_equipos") and CU.protegido(p, "equipo:crudo")
    elegir(robot, "Proteger mis equipos")
    elegir(robot, "Proteger mis equipos")
    assert not any(CU.datos(p)["equipos_propios"].values())


def test_municipio_requiere_presupuesto_y_devuelve_tarifa(robot):
    p = alcalde(robot)
    assert P.fijar_velocidad(p, 56)
    _abrir(robot, p)
    elegir(robot, "Internet municipal ilimitado")
    assert P.tarifa_publica(p) is None and p.tru()["usos"] == 1
    elegir(robot, "Internet municipal ilimitado")
    assert P.tarifa_publica(p) == 56
    assert P.fijar_velocidad(p, -1) and p.truco_guardado("internet_municipal")
    assert p.truco_alternar("servicios_personales_gratis")
    saldo = p.j.banco
    assert P.financiar(p, "banco") and p.j.banco < saldo
    elegir(robot, "Internet municipal ilimitado")
    assert P.tarifa_publica(p) is None and p.tru()["usos"] == 3


def test_interruptores_personales_activos_y_suspendidos(robot):
    p = _partida(robot)
    p.j.dinero = 0
    _abrir(robot, p)
    for k in ("refugio_personal", "almacenamiento_infinito", "refrigeracion_infinita", "servicios_personales_gratis"):
        elegir(robot, T.POR_ID[k]["nombre"])
        assert p.truco(k)
    assert EE.control_protegido(p)
    assert P.contratar(p, "internet", "Brisa", 1000000) and not p.j.dinero
    nube = next(k for k, f in D.catalogo(p).items() if f["tipo"] == "nube" and f["kb"])
    assert "Suscripción activa" in D.contratar(p, nube)
    assert D.fallo(p) and D.capacidad(p) == 0
    D.centro(p).update(toma=1, bastidor=1)
    assert not D.fallo(p) and D.capacidad(p) is None
    assert D.unidades(p, "portatil")["interno:portatil"][1] is None
    p.cfg["permitir_trucos"] = False
    assert not EE.control_protegido(p) and D.fallo(p) and D.capacidad(p) > 0
    assert not P.contratar(p, "agua", "Brisa")
    assert len(T.puestos(p)) == 4
    p.cfg["permitir_trucos"] = True
    p.en_servidor = True
    p.sv = {"info": {"trucos_nivel": "personaje"}}
    assert not any(p.truco(t["id"]) for t in T.de_categoria("servicios_ciudad"))


def test_opciones_no_anulan_el_dano_directo(robot, monkeypatch):
    p = _partida(robot, averias_mineras=False, averias_red=False, desastres_urbanos=False, cuadrilla_urbana=False)
    monkeypatch.setitem(p.datos["conservacion_urbana"][0], "riesgo_incendio", 100)
    CU.desgaste(p, "linea", 80, "uso")
    CU.dia(p)
    assert not p.vc_fuegos and CU.salud(p, "linea") == 19
    p.teletransportar(*R.punto(p, "plataforma"))
    assert "almacén" in M.trabajar(p, RL.catalogo(p)["crudo"])
    assert CU.salud(p, "plataforma") == CU.salud(p, "equipo:crudo") == 100
    assert not SU.desastre(p, "terremoto", 8)
    IU.explosion(p, *R.punto(p, "refineria"), radio=10, potencia=320)
    assert CU.salud(p, "refineria") == 65
    assert all(salud > 0 for salud in CU.datos(p)["estado"].values())
