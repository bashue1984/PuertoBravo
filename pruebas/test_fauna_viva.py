"""La misma captura en la mochila, el mapa, la cocina y la colección de campo."""
import json

import pygame

from juego import cadena_trofica as red, catalogo_fauna as catalogo, comercio_fauna as comercio
from juego import cuaderno_campo as campo, ecologia_local, estado_redes as ER, fauna_viva as fauna
from juego import fenomenos_locales, menus_fauna, estudio_natural, i18n
from pruebas.test_historica import partida
from pruebas.test_182_trucos import _poner
from pruebas.test_comunidades import elegir, fila
from pruebas.test_cronicas_mundo import tomo


def volver(robot, n=1):
    for _ in range(n):
        robot.tecla(pygame.K_ESCAPE)


def abrir(robot, tecla=pygame.K_i):
    robot.tecla(tecla)
    elegir(robot, "Fauna y capturas")


def test_cadena_y_mascota_desde_teclado(robot):
    p = partida(robot)
    abrir(robot)
    elegir(robot, "Insectos y lombrices")
    elegir(robot, "Lombriz de tierra")
    elegir(robot, "Estudiar sin capturar")
    assert len(campo.registros(p)) == 1 and not fauna.bolsa(p, "vivo")
    antes = red.cantidad(p, catalogo.ficha(p, "lombriz"))
    accion = fila(p, "Capturar con vida")
    elegir(robot, "Capturar con vida")
    accion.accion()
    assert fauna.bolsa(p, "vivo") == {"lombriz": 1}
    assert red.cantidad(p, catalogo.ficha(p, "lombriz")) == antes - 1
    volver(robot, 2)
    elegir(robot, "Aves y otros voladores")
    elegir(robot, "Mirlo")
    elegir(robot, "Adoptar como mascota")
    volver(robot, 2)
    elegir(robot, "Mascotas adoptadas")
    elegir(robot, "Mirlo")
    elegir(robot, "Dar de comer. Lombriz")
    elegir(robot, "Pasar tiempo con tu mascota")
    assert not fauna.bolsa(p, "vivo")
    assert fauna.bolsa(p, "vinculos")["mirlo"] == 13
    assert not any(x.texto.startswith("Vender") for x in p.app.pila[-1].opciones)
    robot.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    assert fauna.bolsa(robot.p, "mascota") == {"mirlo": 1}
    assert fauna.bolsa(robot.p, "vinculos")["mirlo"] == 13


def test_pescar_procesar_vender_y_comer(robot):
    p = partida(robot)
    p.teletransportar(*ER.punto(p, "costa"))
    e = ecologia_local.Paraje(p)
    antes = e.actual("pulpo")
    abrir(robot, pygame.K_m)
    elegir(robot, "Fauna acuática")
    elegir(robot, "Tortuga marina")
    assert not any(x.texto.startswith("Capturar") for x in p.app.pila[-1].opciones)
    volver(robot)
    elegir(robot, "Pulpo")
    elegir(robot, "Capturar con vida")
    assert fila(p, "Solo observación")
    assert e.actual("pulpo") == antes - 1
    volver(robot, 2)
    elegir(robot, "Capturas vivas")
    elegir(robot, "Pulpo")
    elegir(robot, "Sacrificar para consumo")
    volver(robot, 2)
    elegir(robot, "Piezas enteras")
    elegir(robot, "Pulpo")
    elegir(robot, "Despiezar")
    volver(robot, 2)
    elegir(robot, "Raciones de pesca")
    elegir(robot, "Pulpo")
    dinero = p.j.dinero
    elegir(robot, "Vender al restaurante")
    assert p.j.dinero == dinero + catalogo.ficha(p, "pulpo")["precio"]
    assert next(comercio.ofertas(p))[2] == 1
    p.j.salud = 60
    elegir(robot, "Cocinar y comer")
    assert p.j.salud > 60 and not fauna.bolsa(p, "carne")
    assert not menus_fauna.vender(p, "pulpo", "carne", "restaurante")


def test_truco_conserva_solo_inventario_no_cupos_ni_restaurante(robot):
    p = partida(robot)
    _poner(p, "alimentos_infinitos")
    assert fauna.guardar(p, "rata", "vivo")
    assert menus_fauna.convertir(p, catalogo.ficha(p, "rata"), "pieza")
    assert fauna.despiece(p, "rata")
    assert menus_fauna.vender(p, "rata", "carne", "restaurante")
    assert fauna.cantidad(p, "rata", "vivo") == fauna.cantidad(p, "rata", "pieza") == 1
    assert fauna.cantidad(p, "rata", "carne") == 2
    assert comercio._consumir(p, "rata", None) and not list(comercio.ofertas(p))
    p.truco_alternar("alimentos_infinitos")
    assert fauna.gastar(p, "rata", "vivo") and not fauna.gastar(p, "rata", "vivo")


def test_alimento_plantas_suelo_y_eras(robot):
    p = partida(robot)
    d = red.estado(p)
    red.turno(p)
    assert d["comidas"]["mirlo"][0] in ("lombriz", "oruga", "escarabajo")
    assert d["comidas"]["planta_carnivora"][0] in ("mosca", "hormiga", "mosquito")
    assert d["comidas"]["lagartija"][1] and d["comidas"]["mariquita"][0] == "pulgon"
    assert d["polen"] and d["suelo"] and d["plaga"] and red.cultivo(p) > 0
    antes = json.dumps(d)
    red.turno(p)
    assert json.dumps(d) == antes
    for k in ("lombriz", "abeja", "mariposa"):
        d["poblaciones"][k] = 0
    p.dia += 1
    red.turno(p)
    assert red.cultivo(p) < 0
    for fecha in (-195000000, -150000000, -4400000, -300000, 410, 1912, 1929, 2026, 2186):
        temas = {t["id"] for t in estudio_natural.temas(p, fecha)}
        assert "fauna_lombriz" in temas and "fauna_cucaracha" in temas
        assert ("fauna_ave_antigua" if fecha < -4400000 else "fauna_mirlo") in temas
    p.cfg["fauna_viva"] = False
    assert not menus_fauna.opciones(p) and not red.cultivo(p)


def test_un_ano_de_alimentacion_y_regreso_de_aves(robot):
    p = partida(robot)
    d = red.estado(p)
    d["poblaciones"]["mirlo"] = 0
    limites = {f["id"]: f["cupo"] for f in red.especies(p)}
    for _ in range(365):
        p.dia += 1
        red.turno(p)
        assert all(0 <= d["poblaciones"][k] <= tope for k, tope in limites.items())
    assert all(d["poblaciones"].values())
    assert d["comidas"]["mirlo"] and d["comidas"]["planta_carnivora"]
    assert d["poblaciones"]["oruga"] < limites["oruga"]


def test_aves_de_dia_y_de_noche_y_silencio_al_bucear(robot, monkeypatch):
    p = partida(robot)
    n = p.sis.naturaleza
    sonidos = []
    monkeypatch.setattr(n, "sonido_suelto", lambda ent: sonidos.append(ent["sonidos"]))
    p.reloj = 720
    n._al_tiempo(dt=10000)
    assert "pajaro" in sonidos.pop()
    p.reloj = 0
    n._al_tiempo(dt=10000)
    assert sonidos.pop() == ["buho"]
    p.buceando = True
    n._al_tiempo(dt=10000)
    p.buceando = False
    p.cfg["fauna_viva"] = False
    n._al_tiempo(dt=10000)
    assert not sonidos


def test_captura_en_el_tomo_y_reloj_independiente(robot):
    p = tomo(robot)
    inicio = p.dia, p.reloj, p.pos()
    elegir(robot, "Roma, año")
    elegir(robot, "Fauna y capturas")
    elegir(robot, "Animales terrestres")
    elegir(robot, "Ratón.")
    elegir(robot, "Cazar para consumo")
    assert fauna.cantidad(p, "raton", "pieza") == 1
    e = ecologia_local.Paraje(p, 410)
    fenomenos_locales.paso(e)
    assert red.estado(p, 410)["ultimo"] == 1 and "ultimo" not in red.estado(p)
    assert inicio == (p.dia, p.reloj, p.pos())


def test_ingles_y_limites_del_mundo(robot, monkeypatch):
    p = partida(robot)
    anterior = i18n.actual()
    try:
        monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
        assert i18n.cargar("en") == "en"
        assert catalogo.ficha(p, "mirlo")["nombre"] == "Blackbird"
        assert menus_fauna.opciones(p)[0].texto == "Wildlife and catches"
        assert any(f["nombre"] == "Earthworm" for f in estudio_natural.temas(p))
    finally:
        i18n.cargar(anterior)
    p.en_servidor = True
    assert not menus_fauna.opciones(p)
    assert not fauna.guardar(p, "mirlo", "vivo")
