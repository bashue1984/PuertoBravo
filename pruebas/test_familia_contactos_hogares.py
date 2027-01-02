"""Contactos y visitas conservan los mismos familiares del prólogo."""
import copy
import math

import pygame
import pytest

from juego import ciclo_vida as C, familia_cuidados as F, familia_origen as O
from juego import infancia_familia as IF, menus_charla as MC, menus_lugar as ML
from juego import combate_interiores as CI, encuentros as E, i18n, mundo as M
from juego.menus import Menu, Opcion
from juego import herencia_personaje as H, justicia as J, prision_prologo as PP
from pruebas.test_infancia_integracion import nueva, elegir
from pruebas.test_infancia_familia_adulta import terminar_familia
from pruebas.test_herencia_personaje import hijo, perfil, elegir as elegir_herencia


def registros(p):
    return {f["parentesco"]: f for f in O.registros(p)}


def contactos(p):
    return {k["familia_id"]: k for k in p.j.conocidos if k.get("familia_id")}


def adulto(p):
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO
    p.sis.infancia._actualizar_etapa()
    return p.sis.infancia


def test_nombres_guardados_y_estado_del_jugador_primero(robot):
    p = nueva(robot)
    fs = registros(p)
    assert len(fs) == 3 and len({f["id"] for f in fs.values()}) == 3
    assert fs["madre"]["nombre"] not in ("Madre", "Mother")
    assert fs["padre"]["nombre"] not in ("Padre", "Father")
    assert fs["tutora"]["nombre"] not in ("Tutora de la familia", "Family guardian")
    assert fs["tutora"]["apellido"]
    for f in fs.values():
        assert C.edad(p, f["cuerpo"]) == 18
    texto = IF.resumen(p.sis.infancia)
    assert texto.startswith(f"{p.j.nombre} {p.j.apellido}".strip() + ": 0 años; ánimo ")
    assert texto.index(fs["madre"]["nombre"]) > texto.index("ánimo")
    nombres = {f["id"]: O.nombre(f) for f in fs.values()}
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = p.app.partida
    assert {f["id"]: O.nombre(f) for f in O.registros(q)} == nombres


def test_migracion_de_etiquetas_preserva_nombres_personales_y_cuerpos(robot):
    p = nueva(robot)
    fs = registros(p)
    fs["madre"].update(nombre="Nombre elegido", apellido="Apellido elegido")
    fs["madre"].pop("nombre_asignado")
    fs["padre"].update(nombre="Father")
    fs["padre"].pop("nombre_asignado")
    cuerpos = {f["id"]: f["cuerpo"] for f in fs.values()}
    O.preparar(p)
    assert O.nombre(fs["madre"]) == "Nombre elegido Apellido elegido"
    assert fs["padre"]["nombre"] != "Father"
    nombres = {f["id"]: O.nombre(f) for f in fs.values()}
    O.preparar(p)
    assert {f["id"]: O.nombre(f) for f in fs.values()} == nombres
    assert all(f["cuerpo"] is cuerpos[f["id"]] for f in fs.values())


def test_contactos_en_adultez_prision_salida_y_guardado_sin_copias(robot):
    p = nueva(robot)
    fs = registros(p)
    ids = {f["id"] for f in fs.values()}
    cuerpos = {f["id"]: f["cuerpo"] for f in fs.values()}
    assert contactos(p) == {}
    s = adulto(p)
    assert s.datos["fase"] == "transicion" and set(contactos(p)) == ids
    assert PP.ingresar(s)
    assert s.datos["fase"] == "prision" and set(contactos(p)) == ids
    assert all(f["cuerpo"] is cuerpos[f["id"]] for f in fs.values())
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = p.app.partida
    assert q.sis.infancia.datos["fase"] == "prision" and set(contactos(q)) == ids
    q.dia = q.jus_salida_dia()
    q.reloj = J.AJ("salida_hora") * 60 - 1
    C.estado(q)["dia"] = q.dia
    PP.datos(q)["prision_rapida"] = True
    assert PP.paso_rapido(q)
    robot.tecla(pygame.K_ESCAPE)
    q.sis.infancia.bloquear()
    assert not q.jus_preso() and q.sis.infancia.datos["fase"] == "adulta"
    assert set(contactos(q)) == ids and len(contactos(q)) == 3
    O.preparar(q)
    assert len([k for k in q.j.conocidos if k.get("familia_id")]) == 3
    for f in O.registros(q):
        actores = [a for a, r in q._familia_actores.items() if r is f]
        assert len(actores) == 1 and actores[0].ciclo_vida is f["cuerpo"]
    q.app.empezar_partida(copy.deepcopy(q.a_dict()))
    assert set(contactos(q.app.partida)) == ids


def test_telefono_llama_a_familia_sin_crear_identidades_sociales_y_marca_casa(robot):
    p = nueva(robot)
    terminar_familia(p)
    fs = registros(p)
    k = contactos(p)[fs["madre"]["id"]]
    antes = copy.deepcopy(C.estado(p))
    MC.conocidos(p)
    menu = p.app.pila[-1]
    assert not any(o.texto.startswith("Quedar con " + k["nombre"]) for o in menu.opciones)
    elegir(p.app, k["nombre"] + ":")
    assert "Hablas por teléfono con " + k["nombre"] in robot.dicho()
    assert C.estado(p) == antes
    elegir(p.app, "Visitar a " + k["nombre"])
    assert p.gps is not None
    assert E.menu_quedar_conocido(p, k) is True
    assert not E.quedadas(p)


def test_contactos_familiares_no_se_pierden_al_conocer_mas_personas(robot):
    p = nueva(robot)
    adulto(p)
    familia = contactos(p)
    for n in range(45):
        p.j.conocidos.append({"nombre": f"Vecino {n}", "oficio": "vecino"})
        O.recortar(p.j.conocidos)
    assert contactos(p) == familia
    assert len(p.j.conocidos) == 33
    assert [k["nombre"] for k in p.j.conocidos if not k.get("familia_id")] == [f"Vecino {n}" for n in range(15, 45)]


def test_puertas_vecinas_conservan_todos_los_lugares_existentes(robot):
    p = nueva(robot)
    actual = p.mapas["puerto_bravo"]
    datos = copy.deepcopy(M.cargar_datos(con_mods=False)["ciudad"])
    # La fila comercial agrupa después los portales no familiares. Aislar el
    # efecto de añadir las casas en el plano de origen, antes de formar filas.
    con_casas = M.Mundo(copy.deepcopy(datos))
    datos["lugares"] = [l for l in datos["lugares"] if l["id"] not in ("casa_padres", "casa_tutora_familia")]
    original = M.Mundo(datos)
    for ident, l in original.lugares.items():
        assert ident in actual.lugares_todos
        assert (con_casas.lugares_todos[ident].x, con_casas.lugares_todos[ident].y) == (l.x, l.y), ident
    for ident in ("casa_abuela", "casa_padres", "casa_tutora_familia"):
        a, b = actual.lugares[ident], con_casas.lugares[ident]
        assert (a.x, a.y) == (b.x, b.y)
    abuela = actual.lugares["casa_abuela"]
    for ident in ("casa_padres", "casa_tutora_familia"):
        l = actual.lugares[ident]
        assert l.y == abuela.y and math.hypot(l.x - abuela.x, l.y - abuela.y) <= 25
        assert actual.punto_libre(l.x, l.y) == (l.x, l.y)
        assert all(math.hypot(l.x - otro.x, l.y - otro.y) >= 3 for otro in actual.lugares.values() if otro is not l)


@pytest.mark.parametrize("parentesco", ["madre", "tutora"])
def test_visitar_hogar_nativo_usa_actores_originales_y_no_compra_propiedad(robot, parentesco):
    p = nueva(robot)
    terminar_familia(p)
    fs = registros(p)
    f = fs[parentesco]
    assert fs["madre"]["lugar"] == fs["padre"]["lugar"] == "casa_padres"
    assert fs["tutora"]["lugar"] == "casa_tutora_familia"
    l = p.lugares[f["lugar"]]
    p.j.x, p.j.y = l.x, l.y
    propiedades, garajes = list(p.j.propiedades), copy.deepcopy(p.j.garajes)
    q = next(q for q, r in p._familia_actores.items() if r is f)
    cuerpo, fisico = f["cuerpo"], copy.deepcopy(f["fisico"])
    ML.lugar(p, l)
    assert p.app.pila[-1].titulo.startswith(l.nombre + ". ")
    assert not any(o.texto.startswith("Comprar por") for o in p.app.pila[-1].opciones)
    elegir(p.app, O.nombre(f) + ":")
    assert any(o.texto == "Saludar y preguntar cómo se encuentra" for o in p.app.pila[-1].opciones)
    assert not F.romance_permitido(p, q)
    while p.app.pila[-1] is not p:
        p.app.cerrar(p.app.pila[-1])
    assert CI.abrir(p, l)
    escena = p.app.pila[-1]
    assert q in escena.gente and q.ciclo_vida is cuerpo
    assert len([a for a in p.personas if getattr(a, "_familia_id", None) == f["id"]]) == 1
    p.app.cerrar(escena)
    assert f["fisico"] == fisico and q.ciclo_vida is cuerpo
    assert p.j.propiedades == propiedades and p.j.garajes == garajes


@pytest.mark.parametrize("estado", ["muerto", "desaparecido"])
def test_bajas_telefono_y_visita_obsoleta_no_resucitan(robot, estado):
    p = nueva(robot)
    terminar_familia(p)
    f = registros(p)["tutora"]
    k = contactos(p)[f["id"]]
    l = p.lugares[f["lugar"]]
    p.j.x, p.j.y = l.x, l.y
    ML.lugar(p, l)
    accion = next(o.accion for o in p.app.pila[-1].opciones if o.texto.startswith(O.nombre(f) + ":"))
    f[estado] = f["cuerpo"][estado] = True
    antes = len(p.personas), copy.deepcopy(f["cuerpo"]), copy.deepcopy(f["fisico"])
    accion()
    assert not any(o.texto == "Saludar y preguntar cómo se encuentra" for o in p.app.pila[-1].opciones)
    assert "Hablas por teléfono" not in p.llamar_conocido(k)
    assert not O.localizar(p, k)
    O.preparar(p)
    assert (len(p.personas), f["cuerpo"], f["fisico"]) == antes
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = p.app.partida
    assert f["id"] in contactos(q)
    assert not any(r["id"] == f["id"] for r in q._familia_actores.values())


@pytest.mark.parametrize("ubicacion", ["cuidado", "traslado", "otro_hogar"])
def test_adultez_no_mueve_familiares_con_cuidados_o_domicilio_guardado(robot, ubicacion):
    p = nueva(robot)
    f = registros(p)["tutora"]
    if ubicacion == "otro_hogar":
        f["lugar"] = "hospital"
    else:
        f[ubicacion] = {"prueba": True}
    antes = f["lugar"], copy.deepcopy(f.get(ubicacion))
    adulto(p)
    assert (f["lugar"], f.get(ubicacion)) == antes


def test_heredero_no_adopta_a_los_abuelos_como_padres_ni_resucita(robot):
    p = nueva(robot)
    terminar_familia(p)
    fs = registros(p)
    madre = next(a for a, r in p._familia_actores.items() if r is fs["madre"])
    fs["madre"]["cuerpo"]["ultima_decision"] = "rechaza"  # Este caso prueba el desenlace mortal.
    C._dano_natural(p, madre, madre.salud + 1)
    assert madre.muerto and fs["madre"]["muerto"] and fs["madre"]["cuerpo"]["muerto"]
    heredero = hijo(p)
    padres = list(heredero["padres"])
    ident = C.cuerpo(p)["id"]
    p.j.salud = 0
    assert H.muerte_natural(p)
    elegir_herencia(robot, "Continuar como " + heredero["nombre"])
    robot.saltar_dialogos()
    q = robot.p
    O.preparar(q)
    assert C.cuerpo(q)["id"] == heredero["id"]
    assert C.estado(q)["familia"][heredero["id"]]["padres"] == padres and ident in padres
    assert not (set(C.cuerpo(q).get("padres", [])) & {f["id"] for f in fs.values()})
    assert C.estado(q)["familia"][fs["madre"]["id"]]["muerto"]
    assert not any(r["id"] == fs["madre"]["id"] and not a.muerto for a, r in q._familia_actores.items())
    q.app.empezar_partida(copy.deepcopy(q.a_dict()))
    q = robot.p
    assert C.estado(q)["familia"][fs["madre"]["id"]]["muerto"]
    assert not any(r["id"] == fs["madre"]["id"] for r in q._familia_actores.values())


def test_hospital_conserva_la_familia_en_el_mismo_mundo(robot):
    p = nueva(robot)
    terminar_familia(p)
    familia = {f["id"]: (O.nombre(f), f["cuerpo"]["id"]) for f in O.registros(p)}
    ids = set(contactos(p))
    ident = C.cuerpo(p)["id"]
    p.cfg[H.PREFERENCIAS] = perfil()
    p.j.salud = 0
    assert H.muerte_natural(p)
    robot.saltar_dialogos()
    assert robot.p is p and C.cuerpo(p)["id"] != ident and C.edad(p) == 18
    O.preparar(p)
    assert set(contactos(p)) == ids
    assert {f["id"]: (O.nombre(f), f["cuerpo"]["id"]) for f in O.registros(p)} == familia
    p.app.empezar_partida(copy.deepcopy(p.a_dict()))
    q = robot.p
    assert set(contactos(q)) == ids
    assert {f["id"]: (O.nombre(f), f["cuerpo"]["id"]) for f in O.registros(q)} == familia


def test_ingles_real_incluye_estado_y_ayuda_de_contactos(robot, monkeypatch):
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    i18n.cargar("en")
    try:
        p = nueva(robot)
        assert "years old; mood" in IF.resumen(p.sis.infancia)
        terminar_familia(p)
        MC.conocidos(p)
        menu = p.app.pila[-1]
        fila = next(o for o in menu.opciones if "years old; alive;" in o.texto)
        assert fila.ayuda.startswith("Call this same family member")
        assert any(o.texto.startswith("Visit ") for o in menu.opciones)
    finally:
        i18n.cargar("es")


@pytest.mark.parametrize("accion", ["llamar", "gps", "visitar"])
@pytest.mark.parametrize("cambio", ["cerrado", "cubierto", "otra_vida"])
def test_callback_solo_actua_en_su_menu_y_con_su_protagonista(robot, accion, cambio):
    p = nueva(robot)
    terminar_familia(p)
    f = registros(p)["madre"]
    k = contactos(p)[f["id"]]
    l = p.lugares[f["lugar"]]
    p.j.x, p.j.y = l.x, l.y
    if accion == "visitar":
        ML.lugar(p, l)
        prefijo = O.nombre(f) + ":"
    else:
        MC.conocidos(p)
        prefijo = O.nombre(f) + ":" if accion == "llamar" else "Visitar a " + O.nombre(f)
    menu = p.app.pila[-1]
    callback = next(o.accion for o in menu.opciones if o.texto.startswith(prefijo))
    if cambio == "cerrado":
        p.app.cerrar(menu)
    elif cambio == "cubierto":
        p.app.abrir(Menu(p.app, "Otro menú", [Opcion("Sin acción")]))
    else:
        C.estado(p)["jugador"] = copy.deepcopy(C.cuerpo(p))
    antes = (list(p.app.pila), copy.deepcopy(p.gps), k["ultimo"])
    assert callback() is False
    assert (p.app.pila, p.gps, k["ultimo"]) == antes
