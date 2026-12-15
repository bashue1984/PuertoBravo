"""Crónicas opcionales, calendario local y decisiones de personas reales."""
import copy
import json

import pytest

from juego import ciclo_vida as C, nucleo_estado as NE, posesion_estado as PE
from juego import sobrenatural as S, retransmisiones, seleccion_robo
from juego.entidades import Jugador
from pruebas.test_182_trucos import _cerrar, _elegir
from pruebas.test_espiritu_acciones import preparar
from pruebas.test_nucleo_leal import partida, persona
from pruebas.test_posesion_estado import host
from pruebas.test_reloj_epocas import base, ir, pasado


def siguiente(p):
    p.dia += 1
    p.sis.sobrenatural._dia(p.dia)


def test_alianza_desde_menu_nativo_cambia_una_intervencion_y_no_repite(robot):
    p = partida(robot)
    s = p.sis.sobrenatural
    assert not s.datos()
    S.menu_sobrenatural(p)
    _elegir(robot, "Activar las crónicas")
    e = s.datos()
    assert e["caso"]["fuerza"] == 4
    assert any("zombis" in n["texto"] for n in retransmisiones.informes(p))
    _elegir(robot, "Elegir alianza: Nigromancia")
    assert not s.aliar("magia")
    _elegir(robot, "Nigromancia")
    assert e["caso"]["fuerza"] == 1
    assert not s.intervenir("brujeria")
    _cerrar(robot)
    p.pasar_horas(24)
    assert e["caso"]["noche"] == 2
    assert s.intervenir("magia") and e["resueltos"] == ["zombis"]
    assert not s.intervenir("nigromancia")
    assert e["caso"] == {}
    _cerrar(robot)
    S.menu_sobrenatural(p)
    _elegir(robot, "Pausar las crónicas")
    _cerrar(robot)
    antes = copy.deepcopy(e)
    p.pasar_horas(24)
    assert e == antes
    nuevo = Jugador()
    nuevo.de_dict(json.loads(json.dumps(p.j.a_dict())))
    assert nuevo.comunidad.sobrenatural == p.j.comunidad.sobrenatural


def test_siete_senales_escalan_caducan_y_regresan_sin_premios_duplicados(robot):
    p = partida(robot)
    s = p.sis.sobrenatural
    assert s.alternar()
    e = s.datos()
    for clave in S.SENALES:
        assert e["caso"]["clave"] == clave
        for _ in range(3):
            siguiente(p)
            s._dia(p.dia)
        assert e["caso"]["noche"] == 4 and e["caso"]["fuerza"] == 6
        siguiente(p)
        assert e["caso"] == {} and not e["resueltos"]
        siguiente(p)
    assert e["caso"]["clave"] == S.SENALES[0] and len(e["archivo"]) == 14
    assert s.alternar()
    assert not s.intervenir("magia")
    p.en_servidor = True
    assert not s.alternar() and not e["activa"]


def test_legado_solo_de_misterios_resueltos_en_1929_y_pausa_de_la_otra_epoca(robot):
    p = base(robot)
    s = p.sis.sobrenatural
    pasado(p)
    p.personas.clear()
    assert s.alternar()
    assert s.intervenir("nigromancia")
    p.pasar_horas(24)
    p.personas.clear()
    assert s.intervenir("nigromancia")
    assert s.datos()["resueltos"] == ["zombis"]
    antes = copy.deepcopy(s.datos())
    ir(p, "casa_abuela")
    assert not s.datos() and s.alternar()
    assert s.datos()["caso"]["legado"] and s.datos()["caso"]["fuerza"] == 3
    p.pasar_horas(24)
    assert s.datos("1929") == antes
    pasado(p)
    assert s.datos() == antes


def test_un_practicante_colabora_y_otro_objeta_sin_inferirlo_de_su_identidad(robot):
    p = partida(robot)
    s = p.sis.sobrenatural
    assert s.alternar()
    a, b = persona(p), persona(p)
    a.ficha["credo"] = b.ficha["credo"] = "mismo"
    s.perfil(a).update(cree=True, respuesta="objeta", oficio="magia")
    s.perfil(b).update(cree=True, respuesta="acoge", oficio="nigromancia")
    antes = p.j.estrellas
    assert not s.intervenir("nigromancia")
    assert not s.intervenir("nigromancia")
    assert s.datos()["denuncias"] == 1 and s.datos()["ultima"] is None
    assert len([n for n in s.datos()["archivo"] if "denuncia" in n["texto"]]) == 1
    assert p.j.estrellas == antes and s.mediar() and not s.mediar()
    assert s.intervenir("nigromancia") and s.datos()["caso"]["fuerza"] == 1
    siguiente(p)
    assert not s.intervenir("nigromancia")
    a.muerto = True
    assert s.intervenir("nigromancia") and not s.datos()["caso"]


def test_solo_un_testigo_que_cree_y_objeta_interrumpe_la_posesion_hasta_la_tregua(robot):
    p = preparar(robot, True)
    s = p.sis.sobrenatural
    q, agente = host(p), persona(p, tipo="policia")
    s.perfil(agente).update(cree=True, respuesta="objeta", oficio=None)
    assert s.alternar()
    dinero = q.dinero, p.j.dinero
    assert not p.sis.posesion.entrar(q)
    assert not PE.activa(p) and dinero == (q.dinero, p.j.dinero)
    assert s.mediar()
    assert p.sis.posesion.entrar(q) and PE.dirigido(p, q)
    assert not s.intervenir("magia")
    assert p.sis.posesion.liberar()


@pytest.mark.parametrize("cree,respuesta", [(False, "objeta"), (True, "observa"), (True, "acoge")])
def test_agentes_con_distintas_decisiones_no_impiden_poseer(robot, cree, respuesta):
    p = preparar(robot, True)
    s = p.sis.sobrenatural
    q, agente = host(p), persona(p, tipo="policia")
    s.perfil(agente).update(cree=cree, respuesta=respuesta, oficio=None)
    assert s.alternar()
    assert p.sis.posesion.entrar(q)
    assert s.datos()["denuncias"] == 0
    assert p.sis.posesion.liberar()


def test_bienvenida_conserva_bienes_y_no_cuenta_como_visita_ni_provoca_huida(robot):
    p = preparar(robot, True)
    s = p.sis.sobrenatural
    q = persona(p, tipo="policia", confianza=1, nombre="Sol")
    s.perfil(q).update(cree=True, respuesta="acoge")
    assert s.alternar()
    for _ in range(25):
        p.sis.espiritu_acciones.actualizar(.05)
    assert q.estado != "huye"
    seleccion_robo.anotar(p, q, "q")
    S.menu_sobrenatural(p)
    _elegir(robot, "Saludar a Sol como espíritu")
    _cerrar(robot)
    r = NE.ficha(p, q)
    assert r["bendicion"] and r["visitas_espiritu"] == 0 and not r["ilimitado"]
    assert not s.saludar(q)
    for _ in range(25):
        p.sis.espiritu_acciones.actualizar(.05)
    assert q.estado != "huye"
    dinero = q.dinero
    assert p.sis.posesion.entrar(q) and p.sis.posesion.supervisando()
    assert r["visitas_espiritu"] == 1 and not r["ilimitado"]
    assert p.sis.posesion.liberar() and q.dinero == dinero


def test_seleccion_caducada_menores_y_observadores_quedan_fuera(robot):
    p = preparar(robot, True)
    s = p.sis.sobrenatural
    q = persona(p)
    s.perfil(q).update(cree=True, respuesta="acoge")
    assert s.alternar()
    p.objetivo = q
    S.menu_sobrenatural(p)
    opcion = next(o for o in p.app.pila[-1].opciones if o.texto.startswith("Saludar a "))
    p.personas.remove(q)
    opcion.accion()
    assert not NE.miembro(p, q)
    _cerrar(robot)
    p.personas.append(q)
    C.cuerpo(p, q)["edad_dias"] = 17 * C.ANIO
    assert not s.saludar(q)
    C.cuerpo(p, q)["edad_dias"] = 25 * C.ANIO
    p.truco_alternar("espiritu_poderes")
    antes = copy.deepcopy(s.datos())
    S.menu_sobrenatural(p)
    _elegir(robot, "Consultar la crónica")
    assert not any(o.texto.startswith("Saludar a ") for o in p.app.pila[-1].opciones)
    assert not s.alternar() and not s.intervenir("magia") and not s.saludar(q)
    assert s.datos() == antes
    _cerrar(robot)
