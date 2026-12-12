"""Momentos familiares afectuosos sin pareja del jugador ni identidades nuevas."""
import copy

import pygame
import pytest

from juego import ciclo_vida as C, familia_cuidados as F, i18n, combate_interiores as CI
from test_infancia_integracion import elegir, nueva
from test_infancia_familia_adulta import terminar_familia


def padres(p):
    e = C.estado(p)
    return [e["familia"][ident] for ident in e["jugador"]["padres"]]


def test_momento_infantil_nativo_una_vez_diaria_guardado_y_marmota(robot):
    p = nueva(robot)
    madre, padre = padres(p)
    assert madre["pareja_familiar"]["id"] == padre["id"]
    assert padre["pareja_familiar"]["id"] == madre["id"]
    ids = set(C.estado(p)["familia"])
    p.j.animo = 50
    elegir(p.app, "Tu familia y sus edades")
    menu = p.app.pila[-1]
    elegir(p.app, "Compartir un momento")
    assert "se abrazan y se dan un beso" in robot.dicho()
    assert p.j.animo == 53 and set(C.estado(p)["familia"]) == ids
    elegir(p.app, "Compartir un momento")
    assert p.j.animo == 53 and "Ya compartiste" in robot.dicho()
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = p.app.partida
    assert not F.compartir_familia(q, q.j) and q.j.animo == 53
    q.cfg["permitir_trucos"] = True
    q.truco_alternar("dia_marmota")
    assert q.truco("dia_marmota")
    q.pasar_horas(24)
    antes = q.j.animo
    assert not F.compartir_familia(q, q.j) and q.j.animo == antes
    q.truco_alternar("dia_marmota")
    assert not q.truco("dia_marmota")
    q.pasar_horas(24)
    q.j.animo = 99
    assert F.compartir_familia(q, q.j)
    assert q.j.animo == 100
    assert all(F.protegido(q, actor) for actor in getattr(q, "_familia_actores", {}))


@pytest.mark.parametrize("cambio", [
    "muerto", "desaparecido", "menor", "separados", "sin_consentimiento",
    "sin_vinculo", "unilateral", "otro_hogar", "otro_mapa", "traslado",
    "agonia", "jugador_ausente", "jugador_muerto", "avance", "otro_jugador",
])
def test_no_hay_momento_si_falta_la_pareja_o_su_presencia_real(robot, cambio):
    p = nueva(robot)
    madre, padre = padres(p)
    jugador = p.j
    if cambio == "muerto":
        madre["cuerpo"]["muerto"] = True
    elif cambio == "desaparecido":
        padre["desaparecido"] = True
    elif cambio == "menor":
        madre["cuerpo"]["edad_dias"] = 17 * C.ANIO
    elif cambio == "separados":
        madre["pareja_familiar"]["estado"] = "separados"
    elif cambio == "sin_consentimiento":
        padre["pareja_familiar"]["consentida"] = False
    elif cambio == "sin_vinculo":
        madre.pop("pareja_familiar")
        padre.pop("pareja_familiar")
    elif cambio == "unilateral":
        padre["pareja_familiar"]["id"] = "otra_persona"
    elif cambio == "otro_hogar":
        padre["lugar"] = "hospital"
    elif cambio == "otro_mapa":
        padre["mapa"] = "otro"
    elif cambio == "traslado":
        padre["traslado"] = {"destino": "hospital"}
    elif cambio == "agonia":
        C._terminal(madre["cuerpo"], "vejez")
    elif cambio == "jugador_ausente":
        p.j.x += 500
    elif cambio == "jugador_muerto":
        C.cuerpo(p)["muerto"] = True
    elif cambio == "avance":
        assert p.sis.infancia.programar_rutina()
    else:
        jugador = copy.deepcopy(p.j)
    antes = copy.deepcopy(p.j.a_dict())
    assert not F.compartir_familia(p, jugador)
    assert p.j.a_dict() == antes


def test_no_reconcilia_parejas_guardadas_ni_inventa_pareja_en_guardado_antiguo(robot):
    p = nueva(robot)
    madre, padre = padres(p)
    madre["pareja_familiar"]["estado"] = "separados"
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = p.app.partida
    assert padres(q)[0]["pareja_familiar"]["estado"] == "separados"
    assert not F.opciones_afecto(q)
    for f in padres(q):
        f.pop("pareja_familiar")
    q.app.empezar_partida(copy.deepcopy(q.a_dict()))
    r = q.app.partida
    assert all("pareja_familiar" not in f for f in padres(r))
    assert not F.opciones_afecto(r)


def test_conversacion_adulta_en_hogar_conserva_padres_y_rechaza_ausentes(robot):
    p = nueva(robot)
    terminar_familia(p)
    madre, padre = padres(p)
    q = next(q for q, f in p._familia_actores.items() if f is madre)
    otro = next(q for q, f in p._familia_actores.items() if f is padre)
    p.j.animo = 50
    assert not F.opciones_afecto(p)  # La puerta no permite hablar a través de las paredes.
    assert CI.abrir(p, p.lugares[madre["lugar"]])
    escena = p.app.pila[-1]
    escena.posiciones[q] = (escena.xy[0] + 1, escena.xy[1])
    escena.posiciones[otro] = (escena.xy[0], escena.xy[1] + 1)
    with escena.contexto():
        F.menu_persona(p, q)
        accion = next(o.accion for o in p.app.pila[-1].opciones
                      if o.texto == "Compartir un momento con tu familia")
        assert not F.romance_permitido(p, q)
    assert accion() and p.j.animo == 53
    assert not hasattr(q, "_interior_pos_original")
    C.estado(p).pop("afecto_familiar_dia")
    escena.gente.remove(otro)
    antes = p.j.animo
    assert not accion() and p.j.animo == antes
    escena.gente.append(otro)
    otro.hostil = True
    assert not accion() and p.j.animo == antes
    otro.hostil = False
    while p.app.pila[-1] is not escena:
        p.app.cerrar(p.app.pila[-1])
    p.app.cerrar(escena)
    assert not accion() and p.j.animo == antes


def test_menu_familiar_telefono_y_textos_ingleses(robot, monkeypatch):
    p = nueva(robot)
    anterior = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        assert i18n.cargar("en") == "en"
        p.app.empezar_partida(copy.deepcopy(p.a_dict()))
        p = p.app.partida
        robot.tecla(pygame.K_m)
        telefono = p.app.pila[-1]
        elegir(p.app, "Your family")
        elegir(p.app, "Spend time with your family")
        assert "they share a hug and a kiss" in robot.dicho()
        robot.tecla(pygame.K_ESCAPE)
        assert p.app.pila[-1] is telefono
    finally:
        i18n.cargar(anterior)
