"""La familia y los bienes del prólogo permanecen en el mundo adulto."""
import copy

from juego import ciclo_vida as C, familia_cuidados as FC, infancia_familia as F
from test_infancia_integracion import nueva


def terminar_familia(p):
    s = p.sis.infancia
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO
    s.datos["fase"] = "transicion"
    F.terminar(s)
    s.datos["fase"] = "adulta"
    p.intro_pendiente = False
    p.app.pila[:] = [p]
    return s


def test_menu_no_ofrece_custodia_ni_recogida_familiar(robot):
    p = nueva(robot)
    nombres = [o.texto for o in p.app.pila[-1].opciones]
    assert not any("Recoger pertenencias" in n or "En poder de tu tutor" in n for n in nombres)
    assert nombres[0] == "Teléfono (M)"


def test_padres_y_tutora_vivos_conservan_identidad_mapa_y_guardado_adultos(robot):
    p = nueva(robot)
    s = p.sis.infancia
    ids = list(s.datos["familia_ids"])
    familia = C.estado(p)["familia"]
    cuerpos = {ident: familia[ident]["cuerpo"] for ident in ids}
    for i, ident in enumerate(ids):
        familia[ident]["fisico"]["dinero"] = 17 + i
    terminar_familia(p)
    assert {f["id"] for f in p._familia_actores.values()} >= set(ids)
    for q, f in p._familia_actores.items():
        if f["id"] in ids:
            assert q.ciclo_vida is cuerpos[f["id"]]
            assert (q.genero, q.apellido) == (f["genero"], f["apellido"])
    casa = p.lugares[s.datos["hogar"]]
    otro = next(m for m in p.mapas.values() if m.id != casa.mapa and m.tipo not in ("recinto", "mar"))
    p.cambiar_mapa(otro.id, *otro.punto_libre(0, 0))
    assert not any(f["id"] in ids for f in p._familia_actores.values())
    p.cambiar_mapa(casa.mapa, casa.x, casa.y)
    assert len([f for f in p._familia_actores.values() if f["id"] in ids]) == len(ids)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = p.app.partida
    FC.entrando_mapa(q)
    registros = C.estado(q)["familia"]
    assert set(registros) >= set(ids)
    assert len([f for f in q._familia_actores.values() if f["id"] in ids]) == len(ids)
    for i, ident in enumerate(ids):
        assert registros[ident]["fisico"]["dinero"] == 17 + i
        assert not registros[ident]["cuerpo"]["muerto"]


def test_familiar_fallecido_no_resucita_y_sus_bienes_esperan_en_el_hogar(robot):
    p = nueva(robot)
    s = p.sis.infancia
    familia = C.estado(p)["familia"]
    madre_id = next(i for i in s.datos["familia_ids"] if familia[i]["parentesco"] == "madre")
    madre = familia[madre_id]
    madre["cuerpo"]["ultima_decision"] = "rechaza"  # Este caso prueba el desenlace mortal.
    C._terminal(madre["cuerpo"], "vejez")
    C.paso(p, C.AGONIA_MINUTOS)
    F.actualizar(s)
    assert madre["cuerpo"]["muerto"] and madre["muerto"]
    guardados = copy.deepcopy(s.datos["pertenencias_familia"])
    assert guardados and not any(f["recogido"] for f in guardados)
    dinero, mochila = p.j.dinero, copy.deepcopy(p.j.mochila)
    terminar_familia(p)
    assert not any(f["id"] == madre_id for f in p._familia_actores.values())
    assert p.j.dinero == dinero and p.j.mochila == mochila
    casa = p.lugares[s.datos["hogar"]]
    pendientes = C.estado(p)["botin_pendiente"]
    assert len(pendientes) == len(guardados)
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = p.app.partida
    assert C.estado(q)["familia"][madre_id]["cuerpo"]["muerto"]
    assert not any(f["id"] == madre_id for f in q._familia_actores.values())
    C.soltar_pendientes(q, q.lugares[casa.id])
    objetos = list(q.objetos)
    C.soltar_pendientes(q, q.lugares[casa.id])
    assert q.objetos == objetos
    assert q.j.dinero == dinero and q.j.mochila == mochila
    assert len([o for o in objetos if o.tipo in ("dinero", "valor")]) >= len(guardados)
