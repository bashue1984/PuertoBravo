"""Entrar en un local o pasar de mapa no cambia la identidad de quien te sigue."""
import random

import pytest

from juego import necesidades_npc as N, combate_interiores as CI, jurisdiccion, menus_lugares
from pruebas.test_219_issue177_179_policia_mapa import _perfil
from juego.entidades import Persona, Vehiculo
from pruebas.ayudas import elegir
from pruebas.test_combate_interiores import preparar, abrir
from pruebas.test_navegacion_interiores import nueva, colocar, abrir as puerta
from pruebas.test_regreso_monteferro import escapar, visitar


def atacante(p, l, tipo="enemigo", tag=None):
    q = Persona(tipo, l.x, l.y)
    q.hostil, q.estado, q.tag, q.arma = True, "ataca", tag, "pistola"
    q.mapa = l.mapa
    p.personas.append(q)
    return q


def buscado(p):
    p.cfg["calle_ausencia"] = "seguir"
    p.cfg["sin_policia"] = False
    p.poner_busqueda(2)
    p.actualizar_policia(0.)
    assert p.j.estrellas >= 2


def test_entrada_con_horas_y_represalia_real(robot):
    p, l = preparar(robot)
    p.cfg["calle_ausencia"] = "seguir"
    q = atacante(p, l, tag="represalia")
    p.entrar_interior(l)
    p.pasar_horas(2)
    s = abrir(p, l)
    for _ in range(3):
        s.actualizar(.05)
    assert q in s.visitantes and q not in s.gente
    with s.contexto():
        assert p.personas.count(q) == 1 and not N.oculto(p, q)
    p.app.cerrar(s)
    assert p.personas.count(q) == 1 and not getattr(q, "_visita_local", None)


def test_regreso_a_monteferro_con_patrulla_y_sin_duplicar_presos(robot):
    p, l = escapar(robot)
    buscado(p)
    v = Vehiculo(p.modelos["patrulla"], l.x, l.y, 0, "policia")
    v.ocupado, v.hostil = True, True
    p.vehiculos = [v]
    s = visitar(robot, p, l)
    plantilla = list(s.gente)
    for _ in range(35):
        s.actualizar(.05)
    agentes = [q for q in s.visitantes if q.tipo == "policia"]
    assert v.desplegado and agentes and all(q.coche is v for q in agentes)
    assert s.gente == plantilla and not p.jus_preso()
    assert all(not getattr(q, "prision_id", None) for q in agentes)
    s.a_dict()
    p.app.cerrar(s)
    assert all(p.personas.count(q) == 1 and not N.oculto(p, q) for q in agentes)


def test_fuga_inmediata_da_tiempo_a_la_policia_para_acudir_al_penal(robot):
    p, l = escapar(robot)
    p.cfg["calle_ausencia"] = "seguir"
    assert p.j.puntos_busqueda
    p.personas, p.vehiculos = [], []
    s = visitar(robot, p, l)
    assert not s.visitantes
    for _ in range(220):
        s.actualizar(.05)
        if any(q.tipo == "policia" for q in s.visitantes):
            break
    assert p.j.estrellas and any(q.tipo == "policia" for q in s.visitantes)
    assert not p.jus_preso()


def test_la_misma_persona_cruza_puerta_escalera_y_vuelve_sin_duplicarse(robot):
    p = nueva(robot)
    l = colocar(p, "lyons_entrada")
    buscado(p)
    policia = atacante(p, l, "policia")
    enemigo = atacante(p, l)
    vecino = Persona("civil", l.x, l.y)
    p.personas.append(vecino)
    for q in (policia, enemigo, vecino):
        N._preparar(p, q)
    for salida in ("lyons_entrada", "lyons_escalera_baja", "lyons_ascensor_alta", "lyons_vestibulo"):
        l, m = puerta(p, salida)
        for q in (policia, enemigo):
            q.x, q.y = l.x, l.y
        elegir(robot, m.opciones[0].texto)
        p.sis.jurisdiccion.paso(jurisdiccion.AJ("jurisdiccion_seg") + 1)
        assert p.j.estrellas >= 2
        for q in (policia, enemigo):
            assert p.personas.count(q) == 1 and q.mapa == p.mundo.id and q.hostil
            assert sum(o.necesidades_id == q.necesidades_id for o in p.personas
                       if getattr(o, "necesidades_id", None)) == 1
            assert not any(row["cuerpo"]["necesidades_id"] == q.necesidades_id
                           for filas in N._estado(p)["mapas"].values() for row in filas)
    assert p.mundo.id == "puerto_bravo"
    assert sum(getattr(o, "necesidades_id", None) == vecino.necesidades_id for o in p.personas) == 1


@pytest.mark.parametrize("motivo", ["directo", "no", "lejos", "inconsciente", "otra_victima"])
def test_no_se_revela_el_interior_ni_se_roba_otra_persecucion(robot, motivo):
    p, l = preparar(robot)
    p.cfg["calle_ausencia"] = "no" if motivo == "no" else "seguir"
    q = atacante(p, l, tag="rival")
    if motivo == "directo":
        p._directo_portatil = True
    elif motivo == "lejos":
        q.x += 400
    elif motivo == "inconsciente":
        q.ko = 100.
    elif motivo == "otra_victima":
        q._tr_conflictos_objetivo = Persona("civil", l.x, l.y)
    assert CI.abrir(p, l)
    assert q not in p.sis.interiores_fisicos.visitas.rutas


@pytest.mark.parametrize("frontera", [False, True])
def test_carretera_real_respeta_la_frontera_pero_conserva_al_rival(robot, monkeypatch, frontera):
    p = nueva(robot)
    p.cfg["mundo_se_abre"] = False
    l = colocar(p, "salida_norte")
    destino = p.mapas["villaseca"]
    _perfil(monkeypatch, destino, {"activa": True, "persecucion": "frontera" if frontera else ""})
    buscado(p)
    agente = atacante(p, l, "policia")
    rival = atacante(p, l, tag="rival")
    menus_lugares.salida(p, l)
    m = p.app.pila[-1]
    assert m is not p
    elegir(robot, m.opciones[0].texto)
    assert p.mundo is destino and rival in p.personas
    assert (agente in p.personas) is not frontera
    assert bool(p.j.estrellas) is not frontera


def test_teletransporte_no_arrastra_a_los_peatones(robot):
    p = nueva(robot)
    l = colocar(p, "lyons_entrada")
    buscado(p)
    q = atacante(p, l, "policia")
    d = p.lugares["lyons_vestibulo"]
    p.cambiar_mapa(d.mapa, d.x, d.y)
    assert q not in p.personas


def test_visitante_rodea_la_pared_del_patio_sin_disparar_a_traves(robot):
    p, l = escapar(robot)
    buscado(p)
    q = atacante(p, l)
    s = visitar(robot, p, l)
    s.actualizar(.05)
    s.actualizar(.05)
    assert q in s.visitantes
    s.xy = (37., 62.)
    s.posiciones[q] = (37., 51.)
    with s.contexto():
        for _ in range(40):
            p.actualizar_personas(.05, entorno=False)
        assert q.x > 40 and q.y < 56


def test_la_visita_civil_entra_y_sale_con_la_persecucion_desactivada(robot):
    p, l = preparar(robot)
    p.cfg["calle_ausencia"] = "no"
    p.cfg["horarios"] = "apagado"
    p.reloj = 12 * 60
    q = Persona("civil", l.x, l.y)
    p.personas.append(q)
    s = abrir(p, l)
    for _ in range(4):
        s.actualizar(.05)
    assert q in s.visitantes and N.oculto(p, q)
    for _ in range(760):
        s.actualizar(.05)
        if q not in s.visitantes:
            break
    assert q not in s.visitantes and q in p.personas and not N.oculto(p, q)


def test_policia_en_la_puerta_reacciona_antes_del_primer_fotograma_de_calle(robot):
    p, l = preparar(robot)
    buscado(p)
    q = Persona("policia", l.x, l.y)
    p.personas.append(q)
    s = abrir(p, l)
    for _ in range(3):
        s.actualizar(.05)
    assert q in s.visitantes and q.hostil and q.estado == "ataca"


def test_dos_visitas_sin_policia_si_se_ha_perdido_la_busqueda(robot):
    p, l = escapar(robot)
    buscado(p)
    p.limpiar_busqueda(False)
    for _ in range(2):
        s = visitar(robot, p, l)
        assert not getattr(s, "_aviso_fuga", None)
        p.app.cerrar(s)
        for _ in range(4):
            if p.app.pila[-1] is p:
                break
            p.app.cerrar(p.app.pila[-1])
        assert p.app.pila[-1] is p
        assert not p.jus_preso() and p.j.estrellas == 0


@pytest.mark.parametrize("sigilo,dx,dy", [(False, 3, -3), (False, -3, 3), (False, -3, -3), (False, 3, 3), (True, 3, -3)])
def test_los_perseguidores_descienden_del_coche_solo_si_ven_la_entrada(robot, sigilo, dx, dy, monkeypatch):
    p, l = preparar(robot)
    p.cfg["calle_ausencia"] = "seguir"
    q = atacante(p, l, tag="rival")
    p.personas.remove(q)
    v = Vehiculo(p.modelos["sedan"], l.x, l.y, 0, "enemigos")
    v.pasajeros, v.hostil, v.ocupado = [q], True, True
    p.vehiculos.append(v)
    # Un asiento del lado de la pared no debe mandar al perseguidor a otra calle.
    lados = iter([dx, dy])
    uniforme = random.uniform

    def hacia_pared(a, b):
        return next(lados, 0.) if (a, b) == (-3, 3) else uniforme(a, b)

    monkeypatch.setattr(random, "uniform", hacia_pared)
    if sigilo:
        p.j.equipo_especial = {"traje_sigilo": {"puesto": True, "minutos": 120}}
    s = abrir(p, l)
    if not sigilo:
        assert q.dist(v.x, v.y) <= 4.25 and p.mundo.transitable(q.x, q.y), (l.id, v.x, v.y, dx, dy, q.x, q.y)
    for _ in range(40):
        s.actualizar(.05)
    if sigilo:
        assert v.pasajeros == [q] and q not in p.personas and q not in s.visitantes
    else:
        assert v.desplegado and not v.pasajeros and v.ia == "aparcado"
        assert p.personas.count(q) == 1 and s.visitantes.count(q) == 1
