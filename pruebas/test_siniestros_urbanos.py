"""Las víctimas dependen de la evacuación. Las obras pendientes pertenecen al mapa."""
import math

from juego import conservacion_urbana as CU, estado_redes as ER, ecologia_local, fenomenos_locales as FL
from juego import impactos_urbanos as IU, incendios_persistentes as F, menus_conservacion as MC
from juego import redes_urbanas as R, reservas_locales as RL, siniestros_urbanos as SU
from pruebas.test_182_trucos import _partida, _poner


def test_sismo_afecta_barrios_y_redes_con_pronostico_o_sin_el(robot):
    p = _partida(robot, fenomenos_locales=True, fauna_poblados=False)
    e = ecologia_local.Paraje(p)
    assert FL.evento(e, "terremoto")
    danos = FL._estado(e)["danos"]
    casas = [CU.edif(l.id) for l in CU.inmuebles(p) if l.tipo == "casa"]
    assert 2 <= sum(danos.get(k) == 100 for k in casas) < len(casas)
    assert sum(k.startswith("via_") and n == 100 for k, n in danos.items()) == 2
    assert all(0 < danos[k] < 100 for k in ("linea", "presa", "centralita", "nudo", "depuradora",
                                             "carbon", "gas", "plataforma", "refineria", "equipo:crudo"))
    assert all(CU.salud(p, k) == 100 - n for k, n in danos.items())
    assert not FL.evento(e, "terremoto")
    assert all(CU.salud(p, k) == 100 - n for k, n in danos.items())
    assert FL._reparar(e) and R.red_publica(p, "luz")
    for k in danos:
        CU.reparar(p, k)
    p.dia += 4
    assert FL.refugio(e) and FL.evento(e, "terremoto")
    reducido = FL._estado(e)["danos"]
    assert 0 < reducido["linea"] < danos["linea"] and all(n < 100 for n in reducido.values())


def test_cierre_de_suministro_y_proteccion_individual(robot):
    p = _partida(robot)
    CU.datos(p)["equipos_propios"] = {"plataforma": True}
    informe = SU.desastre(p, "erupcion", 15)
    assert "plataforma" not in informe and CU.salud(p, "plataforma") == 100
    assert informe["refineria"] == informe["presa"] == informe["linea"] == 100
    assert not R.red_publica(p, "agua") and not R.red_publica(p, "luz")
    p.cfg["permitir_trucos"] = False
    assert SU.desastre(p, "erupcion", 15)["plataforma"] == 100
    assert not RL.publico(p, "crudo")


def test_un_ano_de_obras_y_temporales(robot):
    p = _partida(robot, cuadrilla_urbana=True)
    inmuebles = [CU.edif(l.id) for l in CU.inmuebles(p)]
    episodios = (("terremoto", 8), ("huracan", 12), ("inundacion", 10), ("erupcion", 15))
    pico = 0
    for i in range(365):
        p.dia += 1
        CU.dia(p)
        if i % 12 == 0:
            assert SU.desastre(p, *episodios[(i // 12) % len(episodios)])
        estado = CU.datos(p)["estado"]
        pico = max(pico, sum(estado.get(k, 100) == 0 for k in inmuebles))
    assert 2 <= pico < len(inmuebles) / 4
    assert CU.datos(p)["intervenciones"] > 365


def test_explosion_local_accidente_industrial_y_radio(robot):
    p = _partida(robot, sin_policia=True)
    x, y = ER.punto(p, "refineria")
    IU.explosion(p, x, y, vehiculo=True)
    IU.explosion(p, x, y, radio=8, potencia=130)
    assert CU.datos(p)["estado"] == {"refineria": 30}
    danos = IU.explosion(p, x, y, vehiculo=True)
    assert danos["refineria"] == 30 and len(danos) > 1
    assert CU.datos(p)["causas"]["refineria"] == "industrial"
    assert "refineria" in CU.datos(p)["caidas"]
    for k in danos:
        CU.reparar(p, k)
    central = max(CU.inmuebles(p), key=lambda l: math.dist(p.pos(), (l.x, l.y)))
    p._estallar(dict(x=central.x, y=central.y, arma="lanzacohetes", radio=10, dano=320, jugador=False))
    estado = CU.datos(p)["estado"]
    assert estado[CU.edif(central.id)] == 0
    assert len([k for k in estado if k.startswith("via_")]) >= 2
    assert all(CU.salud(p, CU.edif(l.id)) == 100 for l in CU.inmuebles(p)
               if math.hypot(l.x - central.x, l.y - central.y) > CU.regla(p, "radio_siniestro", 120))
    assert not p.j.estrellas


def test_frente_real_un_impacto_por_incendio(robot):
    p = _partida(robot, emergencias_edificios=True)
    _poner(p, "fuego_propagable")
    x, y = ER.punto(p, "plataforma")
    CU.datos(p)["equipos_propios"] = {"equipo:gas": True}
    assert F.ignite(p, x, y, radius=1, owner=None)
    p._vc_fuegos_paso(.3)
    assert CU.salud(p, "plataforma") == 100
    assert F.ignite(p, x, y, radius=45, owner=None)
    for _ in range(3):
        F.step(p, 1)
        p._vc_fuegos_paso(1)
    assert CU.salud(p, "plataforma") == CU.salud(p, "equipo:crudo") == 0
    assert CU.datos(p)["causas"]["plataforma"] == "incendio"
    assert CU.salud(p, "equipo:gas") == 100
    CU.reparar(p, "plataforma")
    for _ in range(3):
        F.step(p, 1)
        p._vc_fuegos_paso(1)
    assert CU.salud(p, "plataforma") == 100


def test_blindaje_del_mapa_conserva_infraestructura(robot):
    p = _partida(robot, fenomenos_locales=True, fauna_poblados=False)
    _poner(p, "fuego_propagable")
    e = ecologia_local.Paraje(p)
    CU.datos(p)["propiedad"] = True
    assert MC.alternar(p, "blindaje")
    x, y = ER.punto(p, "linea")
    assert F.ignite(p, x, y, radius=50, owner=None)
    assert not SU.propagar(p) and not SU.desastre(p, "erupcion", 15)
    assert not IU.explosion(p, x, y, radio=20, potencia=900)
    assert FL.evento(e, "inundacion")
    assert FL._estado(e)["nivel"] > 50 and R.red_publica(p, "agua")
    assert not CU.datos(p)["estado"] and not CU.datos(p).get("caidas")
    assert MC.alternar(p, "blindaje")
    p.cfg["danos_urbanos"] = False
    assert not SU.desastre(p, "terremoto", 8) and not SU.propagar(p)
    assert not CU.datos(p)["estado"]
