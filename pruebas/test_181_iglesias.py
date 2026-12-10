"""La vida en las iglesias (1.8.1): entrar en la iglesia con su sonido, la misa por partes con la colecta y la comunión,
la confesión con lo que de verdad has hecho y sin denuncia, la penitencia, las fiestas con la procesión que suena por las
calles, el coro, un funeral, la boda por la iglesia que os deja casados, el cepillo, la congregación que blanquea, el
servidor, la opción apagada, los datos con el editor y los sonidos."""
import os

import pygame
import pytest

from juego import catalogo_sonidos, iglesias as I, menus_iglesia as MI, menus_juego, mundo as M, rutas, sintesis
from juego.entidades import Jugador
from juego.menus import EntradaTexto, Menu
from ayudas.menus import cambiar_opcion

NUEVOS = ("nave_iglesia", "puerta_iglesia", "campanas_misa", "organo", "canto_asamblea", "rezo_murmullo", "pasos_nave", "campanilla", "confesionario",
          "cepillo_monedas", "vela_encender", "toque_difuntos", "procesion_banda", "anillos", "boda_arroz")


def _partida(robot, **opciones):
    p = robot.nueva_partida()
    for k, v in dict(dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada"), **opciones).items():
        p.cfg[k] = v
    p.t_evento = 1e9
    for v in [v for v in p.vehiculos if v is not p.j.veh]:
        p.quitar_vehiculo(v)
    p.personas = []
    p.t_poblar = 1e9
    return p


def _ig(ident="san_telmo"):
    return next(x for x in I.IGLESIAS if x["id"] == ident)


def _a_la_iglesia(robot, p, ident="san_telmo", hora=18 * 60 + 55, dia=None):
    ig = _ig(ident)
    l = p.lugares[ig["lugar"]]
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    if dia is not None:
        p.dia = dia
    p.reloj = float(hora)
    robot.frames(1)
    return ig, l


def _entrar(robot, p, l):
    menus_juego.lugar(p, l)
    return robot.app.pila[-1]


def _elegir(robot, empieza):
    m = robot.app.pila[-1]
    assert isinstance(m, Menu), m
    m.i = next(k for k, o in enumerate(m.opciones) if o.texto.startswith(empieza))
    robot.tecla(pygame.K_RETURN)


def _textos(robot):
    return [o.texto for o in robot.app.pila[-1].opciones]


def _hasta_elegir(robot, tope=80):
    """Deja pasar la ceremonia (con Intro, que salta la espera) hasta que pide elegir algo o se acaba."""
    for _ in range(tope):
        cima = robot.app.pila[-1]
        if not isinstance(cima, MI.Ceremonia):
            return cima
        robot.tecla(pygame.K_RETURN)
        robot.frames(1)
    return robot.app.pila[-1]


# ====================================================================== entrar
def test_entrar_en_la_iglesia_suena_a_nave_de_piedra(robot):
    p = _partida(robot)
    ig, l = _a_la_iglesia(robot, p, hora=11 * 60)
    m = _entrar(robot, p, l)
    assert isinstance(m, Menu) and m.titulo.startswith("Iglesia de San Telmo. Próxima misa: hoy a las 7 de la tarde")
    assert p.interior is not None and p.interior.nombre.startswith("nave_iglesia") and p.mez.entorno == "iglesia"
    assert "Empujas la puerta pesada" in robot.dicho()
    textos = _textos(robot)
    for t in ("Confesarte con el padre Anselmo", "Hablar con el padre Anselmo", "Encender una vela: 1 euro", "Rezar en silencio", "Dejar un donativo en el cepillo", "Apuntarte al coro"):
        assert t in textos, t
    assert all(o.ayuda for o in m.opciones), "cada opción con su ayuda F1"
    assert not any("cepillo de los donativos" in t for t in textos)          # el lado oscuro solo si vas por ahí
    robot.tecla(pygame.K_ESCAPE)
    assert robot.app.pila[-1] is p and p.interior is None


def test_de_noche_esta_cerrada_y_en_coche_hay_que_bajarse(robot):
    p = _partida(robot)
    ig, l = _a_la_iglesia(robot, p, hora=23 * 60)
    _entrar(robot, p, l)
    assert robot.app.pila[-1] is p and "está cerrada a estas horas" in robot.dicho()


def test_hablar_con_el_sacerdote(robot):
    p = _partida(robot)
    ig, l = _a_la_iglesia(robot, p, hora=11 * 60)
    _entrar(robot, p, l)
    _elegir(robot, "Hablar con el padre Anselmo")
    assert robot.app.pila[-1].titulo == "Hablas con el padre Anselmo"
    _elegir(robot, "Preguntarle por Iglesia de San Telmo")
    assert "patrón de los marineros" in robot.dicho()
    _elegir(robot, "Preguntarle por las misas, las fiestas y el coro")
    assert "Las fiestas de San Telmo son el" in robot.dicho() and "El coro ensaya los jueves" in robot.dicho()


# ====================================================================== la misa
def test_la_misa_por_partes_con_la_colecta_la_paz_y_la_comunion(robot):
    p = _partida(robot)
    ig, l = _a_la_iglesia(robot, p, hora=18 * 60 + 55)
    p.j.dinero = 100
    animo = p.j.animo = 50.0
    _entrar(robot, p, l)
    assert _textos(robot)[0] == "Oír misa"
    _elegir(robot, "Oír misa")
    c = robot.app.pila[-1]
    assert isinstance(c, MI.Ceremonia) and c.titulo == "Misa en Iglesia de San Telmo"
    robot.frames(30)                                                    # medio segundo: las campanas
    assert "Las campanas llaman a misa" in robot.dicho()
    vistos = []
    while isinstance(robot.app.pila[-1], (MI.Ceremonia, Menu)) and robot.app.pila[-1] is not robot.app.pila[0]:
        cima = _hasta_elegir(robot)
        if not isinstance(cima, Menu) or not isinstance(robot.app.pila[-2], MI.Ceremonia):
            break
        vistos.append(c.parte)
        if c.parte == "la colecta":
            assert "pasan por los bancos con la cesta" in cima.titulo
            _elegir(robot, "Dar 5 euros")
        elif c.parte == "la comunión":
            assert "Quien vaya a comulgar" in cima.titulo
            _elegir(robot, "Acercarte a comulgar")
        elif c.parte == "la paz":
            _elegir(robot, "Dar la paz")
        else:
            robot.tecla(pygame.K_RETURN)
    assert vistos == ["la entrada", "el saludo", "la colecta", "la paz", "la comunión"], vistos
    dicho = robot.dicho()
    assert robot.app.pila[-1] is not c and isinstance(robot.app.pila[-1], Menu)
    for trozo in ("Dejas 5 euros en la cesta", "La paz", "El Cuerpo de Cristo", "Podéis ir en paz"):
        assert trozo in dicho, trozo
    assert p.j.dinero == 95 and p.j.stats["misas"] == 1 and p.j.stats["comuniones"] == 1 and p.j.animo > animo
    assert p.reloj > 19 * 60 + 30                                       # la misa dura su tiempo
    assert p.igl_cepillo(ig) == AJ_cepillo_inicial() + 5


def AJ_cepillo_inicial():
    return I.AJ("cepillo_inicial")


def test_la_homilia_dice_un_sermon_de_los_datos(robot):
    p = _partida(robot)
    ig, l = _a_la_iglesia(robot, p)
    MI.misa(p, ig, l, 19 * 60)
    c = robot.app.pila[-1]
    partes = [x[1] for x in c.pasos]
    assert partes.count("la homilía") >= 4 and "las lecturas" in partes and "el credo" in partes and "la bendición" in partes and "la salida" in partes
    sermones = {t for s in I.SERMONES for t in s["partes"]}
    for _ in range(60):
        cima = _hasta_elegir(robot, 1)
        if isinstance(cima, Menu) and cima is not robot.app.pila[0] and isinstance(robot.app.pila[-2], MI.Ceremonia):
            robot.tecla(pygame.K_ESCAPE)                                 # en un momento de elegir, Escape es no hacer nada
        if any(t in robot.dicho() for t in sermones):
            break
    assert any(t in robot.dicho() for t in sermones)


def test_salir_antes_de_la_misa_con_escape(robot):
    p = _partida(robot)
    ig, l = _a_la_iglesia(robot, p)
    _entrar(robot, p, l)
    _elegir(robot, "Oír misa")
    robot.frames(30)
    robot.tecla(pygame.K_TAB)
    assert "Momento 1 de" in robot.dicho()
    cima = _hasta_elegir(robot)
    robot.tecla(pygame.K_ESCAPE)                                        # no ponerse en pie: sigue la misa
    assert isinstance(robot.app.pila[-1], MI.Ceremonia) and "Te quedas sentado" in robot.dicho()
    robot.tecla(pygame.K_ESCAPE)
    assert isinstance(robot.app.pila[-1], Menu) and "sales antes de que acabe la misa" in robot.dicho()
    assert p.j.stats.get("misas", 0) == 0


def test_otra_cantidad_en_la_colecta(robot):
    p = _partida(robot)
    ig, l = _a_la_iglesia(robot, p)
    p.j.dinero = 500
    c = MI.misa(p, ig, l, 19 * 60)
    while c.pasos and c.pasos[0][1] != "la colecta":
        c.pasos.pop(0)
    robot.frames(1)
    _hasta_elegir(robot)
    _elegir(robot, "Dar otra cantidad")
    assert isinstance(robot.app.pila[-1], EntradaTexto)
    for ch in "37":
        robot.app.evento_texto(ch)
    robot.tecla(pygame.K_RETURN)
    assert p.j.dinero == 463 and "Dejas 37 euros" in robot.dicho() and isinstance(robot.app.pila[-1], MI.Ceremonia)


def test_esperar_a_la_misa(robot):
    p = _partida(robot)
    ig, l = _a_la_iglesia(robot, p, hora=17 * 60)
    _entrar(robot, p, l)
    _elegir(robot, "Esperar en un banco a la misa de las 7 de la tarde")
    assert isinstance(robot.app.pila[-1], MI.Ceremonia) and abs(p.reloj - 19 * 60) < 2


def test_el_domingo_hay_mas_misas(robot):
    p = _partida(robot)
    ig = _ig()
    lunes, domingo = p.igl_misas_de(ig, 1), p.igl_misas_de(ig, 7)
    assert lunes == [540, 1140] and domingo == [600, 720, 1140] and p.fecha_txt(7).startswith("domingo")
    ermita = _ig("cumbre")
    assert p.igl_misas_de(ermita, 1) == [] and p.igl_misas_de(ermita, 7) == [720]


# ====================================================================== la confesión
def test_la_confesion_cuenta_lo_que_has_hecho_y_no_te_denuncia(robot):
    p = _partida(robot)
    ig, l = _a_la_iglesia(robot, p, hora=11 * 60)
    p.j.stats["vehiculos_robados"] = 3
    p.j.stats["enemigos"] = 2
    p.j.animo = 40.0
    assert [pe["id"] for pe, _ in p.igl_pecados()] == ["danar", "coches"] and not p.igl_en_gracia()
    estrellas, puntos = p.j.estrellas, p.j.puntos_busqueda
    _entrar(robot, p, l)
    _elegir(robot, "Confesarte con el padre Anselmo")
    cima = _hasta_elegir(robot)
    assert "Ave María Purísima" in cima.titulo
    _elegir(robot, "Responder")
    cima = _hasta_elegir(robot)
    textos = _textos(robot)
    assert "He hecho daño a otras personas, mucho daño. Más de una vez: 2 veces." in textos and "He robado vehículos. 3 en total." in textos
    assert "Decir que no has hecho nada malo" in textos and "Contárselo todo" in textos
    _elegir(robot, "He robado vehículos")
    assert "Lo que es de otro es de otro" in robot.dicho()
    cima = _hasta_elegir(robot)
    assert cima.titulo == "«¿Algo más?»" and _textos(robot)[0].startswith("He hecho daño")
    _elegir(robot, "Terminar")
    _hasta_elegir(robot)
    m = robot.app.pila[-1]
    dicho = robot.dicho()
    assert isinstance(m, Menu) and "Yo te absuelvo" in dicho and "no sale de aquí" in dicho and "Como penitencia" in dicho
    assert "ya lo contarás" in dicho                                    # lo que callas sigue ahí
    assert p.j.estrellas == estrellas and p.j.puntos_busqueda == puntos and "Te han visto" not in dicho      # el secreto: nadie te denuncia
    assert [pe["id"] for pe, _ in p.igl_pecados()] == ["danar"] and p.j.stats["confesiones"] == 1 and p.j.animo > 40
    pen = p.igl_penitencia()
    assert pen and pen["tipo"] in I.TIPOS_PENITENCIA


def test_mentir_al_confesarte_no_absuelve(robot):
    p = _partida(robot)
    ig, l = _a_la_iglesia(robot, p, hora=11 * 60)
    p.j.stats["hurtos"] = 1
    c = MI.confesion(p, ig, l)
    _hasta_elegir(robot)
    robot.tecla(pygame.K_ESCAPE)
    _hasta_elegir(robot)
    _elegir(robot, "Decir que no has hecho nada malo")
    _hasta_elegir(robot)
    assert "Si algún día quieres hablar de verdad" in robot.dicho() and p.igl_pecados() and not p.igl_penitencia() and not p.j.stats.get("confesiones")


def test_sin_nada_grave_se_cuentan_las_pequenas_cosas(robot):
    p = _partida(robot)
    ig, l = _a_la_iglesia(robot, p, hora=11 * 60)
    MI.confesion(p, ig, l)
    _hasta_elegir(robot)
    robot.tecla(pygame.K_ESCAPE)
    _hasta_elegir(robot)
    assert "Decir que no has hecho nada malo" not in _textos(robot)
    _elegir(robot, "Contarle las pequeñas cosas")
    _hasta_elegir(robot)
    assert "Eso nos pasa a todos" in robot.dicho() and p.j.stats["confesiones"] == 1


def test_la_penitencia_se_cumple(robot):
    p = _partida(robot)
    ig, l = _a_la_iglesia(robot, p, hora=11 * 60)
    p.j.dinero = 500
    p.igl()["penitencia"] = {"id": "x", "tipo": "devolver", "texto": "deja {euros} euros", "euros": 100, "dia": p.dia, "cura": "el padre Anselmo"}
    prestigio = p.j.ciudadania
    p.igl_dar(60, ig)
    assert p.igl_penitencia()["pagado"] == 60
    p.igl_dar(40, ig)
    assert p.igl_penitencia() is None and "Has cumplido la penitencia" in robot.dicho() and p.j.ciudadania > prestigio
    p.igl()["penitencia"] = {"id": "y", "tipo": "rezar", "texto": "reza", "euros": 0, "dia": p.dia}
    MI.rezar(p, ig, l)
    assert p.igl_penitencia() is None and p.j.stats["penitencias"] == 2


def test_comulgar_pide_estar_confesado(robot):
    p = _partida(robot)
    ig, l = _a_la_iglesia(robot, p)
    p.j.stats["atracos"] = 1
    c = MI.misa(p, ig, l, 19 * 60)
    while c.pasos and c.pasos[0][1] != "la comunión":
        c.pasos.pop(0)
    robot.frames(1)
    cima = _hasta_elegir(robot)
    assert "Llevas cosas graves sin confesar" in cima.titulo
    assert "Acercarte a comulgar" not in _textos(robot) and "Acercarte a recibir la bendición" in _textos(robot)
    _elegir(robot, "Acercarte a recibir la bendición")
    assert "te bendice" in robot.dicho()


# ====================================================================== eventos con fecha
def test_las_fiestas_con_su_procesion_que_suena_por_las_calles(robot):
    p = _partida(robot)
    ig = _ig()
    dia = p.igl_proxima_fiesta(ig)
    assert dia is not None and p.igl_fiesta(ig, dia) and dia % 28 == 14
    ig, l = _a_la_iglesia(robot, p, hora=19 * 60 + 5, dia=dia)
    assert p.igl_misas_de(ig)[-2:] == [720, 1140]
    p.j.x, p.j.y = l.x + 30, l.y
    robot.frames(40)
    pr = p._procesion
    assert pr is not None and pr["canal"] is not None and pr["canal"].nombre.startswith("procesion_banda") and pr["canal"].xy is not None
    assert "Se oye la banda de la procesión de San Telmo" in robot.dicho()
    _entrar(robot, p, l)
    _elegir(robot, "Acompañar la procesión de San Telmo")
    for _ in range(40):
        cima = _hasta_elegir(robot)
        if isinstance(cima, Menu) and isinstance(robot.app.pila[-2], MI.Ceremonia):
            _elegir(robot, "Llevar una vela")
        else:
            break
    assert p.j.stats["procesiones"] == 1 and "Te dan una vela" in robot.dicho() and p.reloj >= 20 * 60
    robot.tecla(pygame.K_ESCAPE)
    robot.frames(40)
    assert p._procesion is None                                          # se acabó: ya no suena


def test_un_funeral_de_un_vecino(robot, monkeypatch):
    p = _partida(robot)
    monkeypatch.setattr(I.AJ, "n", dict(I.AJ.n, funeral_pct=100, bautizo_pct=0))
    ig, l = _a_la_iglesia(robot, p, hora=17 * 60, dia=3)
    e = p.igl_eventos(ig)[0]
    assert e["tipo"] == "funeral" and p.igl_evento_ahora(ig) == e
    _entrar(robot, p, l)
    _elegir(robot, "Asistir al funeral de")
    cima = _hasta_elegir(robot)
    assert "tocan a muerto" in robot.dicho()
    prestigio = p.j.ciudadania
    _elegir(robot, "Dar el pésame")
    _hasta_elegir(robot)
    assert p.j.ciudadania > prestigio and p.j.stats["funerales"] == 1 and p.igl_evento_ahora(ig) is None


def test_el_coro(robot):
    p = _partida(robot)
    ig, l = _a_la_iglesia(robot, p, hora=20 * 60, dia=4)
    assert I.DIAS[__import__("juego.encuentros", fromlist=["x"]).dia_semana(p)] == "jueves"
    _entrar(robot, p, l)
    _elegir(robot, "Apuntarte al coro")
    assert p.igl_en_coro(ig) and "Ensayamos los jueves" in robot.dicho()
    _elegir(robot, "Ensayar con el coro")
    _hasta_elegir(robot)
    _elegir(robot, "Cantar con fuerza")
    _hasta_elegir(robot)
    assert p.j.stats["ensayos_coro"] == 1


def test_vela_y_rezo(robot):
    p = _partida(robot)
    ig, l = _a_la_iglesia(robot, p, hora=11 * 60)
    dinero = p.j.dinero
    MI.vela(p, ig, l)
    assert p.j.dinero == dinero - 1 and "enciendes una vela ante el altar de San Telmo" in robot.dicho()
    antes = p.reloj
    MI.rezar(p, ig, l)
    assert p.reloj == pytest.approx(antes + 15) and "rezas en silencio" in robot.dicho()


# ====================================================================== la boda por la iglesia
def _prometidos(p):
    p.cfg["pareja_familiar"] = True
    pers = p.persona_social("lucia")
    assert pers, "hace falta una persona de la vida social"
    p.j.pareja = pers["id"]
    r = p.relacion(pers["id"])
    r.update({"estado": "pareja", "afinidad": 90, "compromiso": "prometidos", "compromiso_dia": p.dia - 10, "citas": 10})
    return p.persona_social(pers["id"]) or pers


def test_la_boda_por_la_iglesia_os_deja_casados(robot):
    p = _partida(robot)
    p.cfg["pareja_familiar"] = True
    pers = _prometidos(p)
    ig, l = _a_la_iglesia(robot, p, hora=11 * 60)
    p.j.dinero = 2000
    _entrar(robot, p, l)
    _elegir(robot, "Hablar con el padre Anselmo de vuestra boda")
    assert robot.app.pila[-1].titulo == "¿Qué día os casáis?"
    robot.tecla(pygame.K_RETURN)
    b = p.igl_boda()
    assert b and b["iglesia"] == "san_telmo" and b["dia"] == p.dia + 1 and "apunta la fecha en el libro" in robot.dicho()
    assert any(t.startswith("Vuestra boda: mañana a las 12") for t in _textos(robot))
    robot.tecla(pygame.K_ESCAPE)
    p.dia, p.reloj = b["dia"], 11 * 60 + 50.0
    _entrar(robot, p, l)
    _elegir(robot, "Celebrar vuestra boda")
    assert p.j.dinero == 2000 - ig["boda_precio"]
    vistos = []
    for _ in range(30):
        cima = _hasta_elegir(robot)
        if not (isinstance(cima, Menu) and len(robot.app.pila) > 1 and isinstance(robot.app.pila[-2], MI.Ceremonia)):
            break
        vistos.append(robot.app.pila[-2].parte)
        if vistos[-1] == "los votos":
            assert len(_textos(robot)) == len(I.AJ.lista("votos")) + 1
            _elegir(robot, "Te elijo a ti")
        else:
            _elegir(robot, "Besar a")
    assert vistos == ["los votos", "el beso"]
    assert p.relacion(pers["id"])["compromiso"] == "casados" and p.j.stats["bodas"] == 1 and p.j.stats["bodas_iglesia"] == 1 and p.igl_boda() is None
    dicho = robot.dicho()
    for trozo in ("marcha nupcial", "Dices: «Te elijo a ti", "los anillos", "Os besáis", "lluvia de arroz", "Os habéis casado en Iglesia de San Telmo"):
        assert trozo in dicho, trozo


def test_faltar_a_la_boda_pierde_la_fecha(robot):
    p = _partida(robot)
    p.cfg["pareja_familiar"] = True
    pers = _prometidos(p)
    p.igl()["boda"] = {"iglesia": "san_telmo", "dia": p.dia, "hora": 720, "pareja": pers["id"]}
    afinidad = p.relacion(pers["id"])["afinidad"]
    p.pasar_horas(24)
    assert p.igl_boda() is None and p.relacion(pers["id"])["afinidad"] < afinidad and "Faltasteis a vuestra boda" in robot.dicho()


def test_la_ficha_de_la_pareja_dice_lo_de_la_iglesia(robot):
    p = _partida(robot)
    pers = _prometidos(p)
    assert MI.opcion_boda_pareja(p, pers)[0].texto.startswith("Casaros por la iglesia")
    p.igl()["boda"] = {"iglesia": "catedral", "dia": p.dia + 2, "hora": 720, "pareja": pers["id"]}
    assert "Catedral de San Lucero" in MI.opcion_boda_pareja(p, pers)[0].texto


def test_la_boda_sencilla_sigue_igual(robot):
    p = _partida(robot)
    pers = _prometidos(p)
    p.j.dinero = 5000
    p.hon_casarse(pers)
    assert p.relacion(pers["id"])["compromiso"] == "casados" and "estáis casados" in robot.dicho().lower()


# ====================================================================== el lado oscuro
def test_robar_el_cepillo_es_un_delito(robot, monkeypatch):
    p = _partida(robot)
    ig, l = _a_la_iglesia(robot, p, hora=11 * 60)
    p.j.reputacion = 30
    _entrar(robot, p, l)
    assert "Forzar el cepillo de los donativos" in _textos(robot)
    monkeypatch.setattr(MI.random, "random", lambda: 0.0)
    dinero, prestigio = p.j.dinero, p.j.ciudadania
    _elegir(robot, "Forzar el cepillo")
    assert p.j.dinero == dinero + int(I.AJ("cepillo_inicial")) and p.j.ciudadania < prestigio and "¡Al ladrón!" in robot.dicho()
    assert p.j.puntos_busqueda > 0 and p.j.stats["cepillos"] == 1 and p.hon().get("negro", 0) > 0
    assert any(pe["id"] == "cepillos" for pe, _ in p.igl_pecados())     # y es algo que confesar


def test_la_congregacion_lava_dinero_negro(robot, monkeypatch):
    p = _partida(robot, consecuencias="normal", impuestos_facturas=True)
    c = I.CONGREGACIONES[0]
    l = p.lugares[c["lugar"]]
    p.cambiar_mapa(l.mapa, l.x, l.y)
    robot.frames(1)
    # sin dinero negro, solo es un local más
    _entrar(robot, p, l)
    assert robot.app.pila[-1] is p and "comunidad espiritual" in robot.dicho()
    assert p.blanqueo_activo(), "el blanqueo pide las consecuencias y los impuestos"
    p.j.dinero = 5000
    p.hon_negro(3000)
    monkeypatch.setattr(MI.random, "random", lambda: 0.99)            # sin inspección
    _entrar(robot, p, l)
    assert robot.app.pila[-1].titulo.startswith("Comunidad del Alba Serena")
    _elegir(robot, "Hablar con el hermano Teodoro")
    assert "no preguntamos de dónde vienen" in robot.dicho()
    blanqueado = p.j.stats.get("blanqueado", 0)
    _elegir(robot, "Hacer un «donativo» de 1000 euros")
    assert p.negro() == pytest.approx(2000) and p.j.stats["blanqueado"] == blanqueado + 1000 and p.j.dinero == 5000 - 140
    # con mala suerte, la inspección: multa, antecedentes y la nave cerrada
    monkeypatch.setattr(MI.random, "random", lambda: 0.0)
    _elegir(robot, "Hacer un «donativo» de 500 euros")
    assert "inspección de Hacienda" in robot.dicho() and p.igl()["cerradas"][c["id"]] > p.dia and robot.app.pila[-1] is p
    _entrar(robot, p, l)
    assert robot.app.pila[-1] is p and "precintada" in robot.dicho()


# ====================================================================== servidor, opción, partidas, datos y sonidos
def test_en_un_servidor_lo_dice(robot):
    p = _partida(robot)
    ig, l = _a_la_iglesia(robot, p, hora=11 * 60)
    p.en_servidor = True
    try:
        _entrar(robot, p, l)
        textos = _textos(robot)
        assert textos[0] == "Oír misa" and "Donativos: no se puede en un servidor, donde el dinero lo arbitra él" in textos and "Encender una vela" in textos
        assert not p.igl_dar(10, ig)
        robot.tecla(pygame.K_ESCAPE)
        c = I.CONGREGACIONES[0]
        _entrar(robot, p, p.lugares[c["lugar"]])
        assert robot.app.pila[-1] is p and "En un servidor en línea no hay negocios del crimen" in robot.dicho()
    finally:
        p.en_servidor = False


def test_con_la_opcion_apagada_la_iglesia_es_un_monumento(robot):
    p = _partida(robot, vida_iglesias=False)
    ig, l = _a_la_iglesia(robot, p, hora=11 * 60)
    _entrar(robot, p, l)
    assert robot.app.pila[-1] is p and "Iglesia de piedra del siglo dieciocho" in robot.dicho()
    from juego import config
    assert config.POR_DEFECTO["vida_iglesias"] is True
    r = cambiar_opcion(robot, "vida_iglesias")
    assert r.texto_antes.startswith("La vida en las iglesias") and r.antes is False and r.despues is True      # la prueba la apagó


def test_la_partida_guarda_la_iglesia_y_una_anterior_carga_sin_nada(robot):
    p = _partida(robot)
    p.igl()["coro"].append("san_telmo")
    j = Jugador()
    j.de_dict(p.j.a_dict())
    assert j.iglesia["coro"] == ["san_telmo"]
    viejo = Jugador().a_dict()
    viejo.pop("iglesia")
    j = Jugador()
    j.de_dict(viejo)
    assert j.iglesia == {}


def test_los_datos_traen_todo_y_el_editor_lo_edita():
    d = M.cargar_datos(con_mods=False, traducir=False)
    for clave in M.SECCIONES_IGLESIAS:
        assert d[clave], clave
    lugares = {l["id"] for m in d["mapas"] for l in m.get("lugares", [])} | {l["id"] for l in d.get("lugares", []) if isinstance(l, dict)}
    assert {"iglesia", "ff_ermita", "vs_iglesia", "sl_catedral"} <= {x["lugar"] for x in d["iglesias"]}
    assert all(x["lugar"] in lugares for x in d["iglesias"] if x["lugar"] != "vo_ermita")
    assert {x["tipo"] for x in d["penitencias"]} == set(I.TIPOS_PENITENCIA) and len(d["sermones"]) >= 6
    from editor import esquema
    claves = [s[0] for s in esquema.SECCIONES]
    for clave, tipo in (("vida_iglesia", "ajuste_iglesia"), ("iglesias", "iglesia"), ("sermones", "sermon"), ("pecados", "pecado"),
                        ("penitencias", "penitencia"), ("congregaciones", "congregacion")):
        assert clave in claves and tipo in esquema.ESQUEMAS, clave
    campos = {cp["k"] for cp in esquema.ESQUEMAS["ajuste_iglesia"]["campos"]}
    serie = M._leer_json(os.path.join(rutas.DATOS, "iglesias.json"))["vida_iglesia"][0]
    assert set(serie) <= campos and set(I.AJ._n) | set(I.AJ._l) <= set(serie)
    for tipo, seccion in (("iglesia", "iglesias"), ("sermon", "sermones"), ("pecado", "pecados"), ("penitencia", "penitencias"), ("congregacion", "congregaciones")):
        ks = {cp["k"] for cp in esquema.ESQUEMAS[tipo]["campos"]}
        for x in d[seccion]:
            assert set(x) <= ks, (tipo, set(x) - ks)


def test_un_mod_cambia_un_sacerdote_por_id(robot):
    d = M.cargar_datos(con_mods=False, traducir=False)
    d["iglesias"] = [dict(x, cura="don Prueba") if x["id"] == "san_telmo" else x for x in d["iglesias"]]
    I.configurar(d)
    try:
        assert _ig()["cura"] == "don Prueba"
    finally:
        M.cargar_datos()


def test_los_sonidos_nuevos_estan_en_todos_los_packs_y_en_genny(robot):
    p = _partida(robot)
    S = sintesis.generar()
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    genny = os.path.join(raiz, "componentes_extra", "sonidos_genny", "pack")
    for n in NUEVOS:
        assert n in S and n in p.mez.sonidos and n in catalogo_sonidos.FICHAS and not catalogo_sonidos.es_orientacion(n), n
        for pack in ("por_defecto", "realista", "alternativo", "retro", "envolvente"):
            assert os.path.exists(os.path.join(rutas.PACKS, pack, n + ".flac")), (pack, n)
        assert os.path.exists(os.path.join(genny, n + ".flac")), n
    assert sintesis.es_bucle("nave_iglesia") and sintesis.es_bucle("procesion_banda") and sintesis.VERSION_CACHE >= 33
