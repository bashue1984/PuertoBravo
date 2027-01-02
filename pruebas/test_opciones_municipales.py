"""Las opciones de ciudad, los temas de vida y los ajustes que cambian de sección."""
import pygame

from ayudas.menus import abrir_opciones, cambiar_opcion, elegir, entrar_en_opciones, secciones_del_menu
from juego import i18n, menus_juego, opciones_dep, opciones_propias, opciones_vida


CIUDAD = {
    "Servicios urbanos y entorno": ["servicios_urbanos", "colecciones_vivas", "ferias_vivas", "recogida_selectiva"],
    "Infraestructuras y mantenimiento": ["conservacion_urbana", "alumbrado", "cuadrilla_urbana", "danos_urbanos", "averias_mineras"],
    "Emergencias y naturaleza": ["catastrofes", "fenomenos_locales", "desastres_urbanos", "emergencias_edificios",
                                "averias_red", "incendios_campo", "fauna_poblados"],
    "Compañías y tecnología local": ["proveedores", "clientes_servicios", "almacenamiento", "clientes_nube"],
}


def test_grupos_municipales(robot):
    secciones = secciones_del_menu(robot)
    foto = opciones_dep.foto(robot.app.cfg)
    for titulo, claves in CIUDAD.items():
        assert [grupo for t, grupo in secciones if t == titulo] == [claves]
        for k in claves:
            assert sum(grupo.count(k) for _, grupo in secciones) == 1, k
            assert foto[k] == robot.app.cfg[k] and opciones_dep.FOTO.count(k) == 1
            c = cambiar_opcion(robot, k)
            assert c.seccion == titulo and c.ayuda and c.despues is not c.antes


def test_avisos_y_buscador_de_subsecciones(robot):
    cfg = robot.app.cfg
    cfg["opciones_nuevas"] = ["incendios_campo", "clientes_nube"]
    raiz = abrir_opciones(robot)
    assert "Servicios urbanos y entorno (2 opciones nuevas)" in [o.texto for o in raiz.opciones]
    elegir(robot, "Servicios urbanos y entorno")
    submenus = [o.texto for o in robot.app.pila[-1].opciones]
    assert "Compañías y tecnología local (una opción nueva)" in submenus
    assert "Emergencias y naturaleza (una opción nueva)" in submenus
    halladas = opciones_dep.buscar(robot.app, raiz.registro, "incendios forestales y de matorral")
    assert [(o.clave, t) for o, t in halladas] == [("incendios_campo", "Emergencias y naturaleza")]


def test_preferencias_de_la_ciudad_viajan_con_la_partida(robot):
    app = robot.app
    app.cfg["opciones_propias"] = True
    generales = opciones_dep.foto(app.cfg)
    propias = {k: not generales[k] for grupo in CIUDAD.values() for k in grupo}
    opciones_propias.al_empezar(app, {"opciones_juego": propias})
    guardadas = opciones_dep.foto(app.cfg)
    assert {k: guardadas[k] for k in propias} == propias
    opciones_propias.quitar(app)
    assert opciones_dep.foto(app.cfg) == generales


def test_ajustes_en_su_sitio(robot):
    secciones = secciones_del_menu(robot)
    for titulo, claves in {
        "Combate y dificultad": ["soltar_municion", "soltar_armas", "recoger_al_pasar", "desgaste_armas", "rivales"],
        "El campo, la caza y la pesca": ["granja", "pesca_real"],
        "El móvil y el portátil": ["movil_bateria", "llamadas_desconocidos"],
        "Juegos de mesa, karaoke y torneos": ["tragaperras"],
        "Vida, reputación y consecuencias": ["averias_locales", "velocidad_edad", "compartir_nevera", "brotes_ficticios",
                                              "brotes_delictivos", "heredar_viviendas_familia"],
    }.items():
        for k in claves:
            assert [sec for sec, grupo in secciones for clave in grupo if clave == k] == [titulo], k
    assert cambiar_opcion(robot, "velocidad_edad").seccion == "Vida, reputación y consecuencias"


def test_temas_de_vida_comparten_ajustes_sin_duplicar_ni_perder_atajos(robot):
    app = robot.app
    vida = entrar_en_opciones(robot, "Vida, reputación y consecuencias")
    assert vida.opciones[0].texto == "Ver las opciones de vida por temas"
    todas = vida._todas[1:-1]
    temas = opciones_vida.por_tema(todas)
    assert len(temas) == 13
    fuera = {t: [getattr(o, "clave", None) for o in grupo] for t, grupo in temas.items() if not 0 < len(grupo) <= 32}
    assert not fuera, fuera
    assert sorted(id(o) for g in temas.values() for o in g) == sorted(id(o) for o in todas)
    robot.tecla(pygame.K_RETURN)
    elegir(robot, "Negocios, personal y clientes")
    negocio = app.pila[-1]
    assert negocio.titulo == "Negocios, personal y clientes"
    assert not any(getattr(o, "clave", "") in {"rivales", "desgaste_armas", "soltar_municion"} for o in negocio.opciones)
    antes = app.cfg["negocios_vida"]
    o = next(o for o in negocio.opciones if getattr(o, "clave", "") == "negocios_vida")
    elegir(robot, o.texto, pygame.K_RIGHT)
    assert app.cfg[o.clave] != antes
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Volver")
    assert app.pila[-1] is vida and o in vida.opciones
    elegir(robot, o.texto, pygame.K_LEFT)
    assert app.cfg[o.clave] == antes


def test_titulos_y_ayudas_en_ingles(robot, monkeypatch):
    anterior = i18n.actual()
    monkeypatch.delenv("PUERTOBRAVO_IDIOMA", raising=False)
    originales = menus_juego.opciones(robot.app, abrir=False).registro
    textos = {k: (originales.por_clave[k].nombre, originales.por_clave[k].ayuda) for grupo in CIUDAD.values() for k in grupo}
    try:
        assert i18n.cargar("en") == "en"
        reg = menus_juego.opciones(robot.app, abrir=False).registro
        for titulo, claves in CIUDAD.items():
            assert i18n.tr(titulo) != titulo
            for k in claves:
                o = reg.por_clave[k]
                assert reg.titulo_de[id(o)] == i18n.tr(titulo)
                assert o.ayuda and o.nombre
                assert o.nombre != textos[k][0] and o.ayuda != textos[k][1], k
        assert i18n.tr("Ver las opciones de vida por temas") == "Browse life settings by topic"
        assert "Businesses, staff and customers" in opciones_vida.por_tema([])
    finally:
        i18n.cargar(anterior)
