"""Issue 163: los ajustes del servidor sin tocar archivos, y los intereses del banco que se dicen.

- La orden ajustes (settings, serversettings): secciones, una sección, una opción y cambiarla; valida, aplica en marcha lo
  que se puede, guarda servidor.conf de forma segura (con su .bak) y lo que necesita reiniciar lo deja para el próximo
  arranque. Lo secreto no se enseña ni se apunta. Cada cambio queda en el registro de administración.
- Por el chat: quien administra escribe barra ajustes; quien no administra y escribe una orden de administración no recibe
  nada, no se reenvía como chat y queda apuntado. Las órdenes de rol siguen para todos.
- El mensaje «ajustes» del juego: solo contesta a quien administra, con la descripción en español de todas las opciones.
- El panel del juego, con un servidor de verdad: el menú En línea lo enseña solo a quien administra, por secciones; se
  cambia, se confirma lo delicado y se guarda.
- Los intereses del banco: se dicen en el parte de la noche, con su opción para callarlo, y el banco dice los últimos.
"""
import os
import time

import pygame
import pytest

from juego import ajustes_servidor, banco_intereses, config, menus_enlinea
from juego.menus import EntradaTexto, Menu
from servidor import idioma, nucleo, opciones
from ayudas.menus import cambiar_opcion
from test_enlinea import entrar
from test_servidor import Banco, Cli


def _texto(o):
    return o.texto


def _registro(banco):
    return banco.hacer(lambda: list(banco.srv._cm()["admin"]))


# ====================================================================== la descripción y el archivo
def test_la_descripcion_sale_de_opciones_en_espanol_y_sin_secretos():
    cfg = dict(opciones.valores_de_serie(), clave="muysecreta", rol_metros=44)
    secs = opciones.describir(cfg, {"puerto": 5000})
    assert [s["id"] for s in secs] == [s[0] for s in opciones.SECCIONES]
    todas = {o["clave"]: o for s in secs for o in s["opciones"]}
    assert set(todas) == set(opciones.POR_CLAVE)                  # una opción nueva aparece sola
    assert todas["clave"]["valor"] == "" and todas["clave"]["puesto"] is True and "muysecreta" not in str(secs)
    assert todas["rol_metros"]["valor"] == 44 and todas["puerto"]["pendiente"] == 5000 and todas["puerto"]["reinicio"]
    assert todas["puerto"]["delicada"] and todas["admins"]["delicada"] and not todas["rol_metros"]["delicada"]
    assert todas["puerto"]["min"] == 0 and todas["puerto"]["max"] == 65535
    assert ["auto", "cifra si puede, y casi siempre puede"] in todas["cifrado"]["valores"]
    assert todas["puerto"]["etiqueta"] == "Puerto"


def test_el_texto_de_origen_se_recupera_aunque_el_servidor_hable_otro_idioma():
    antes = dict(idioma._estado)
    try:
        idioma._estado.update(idioma="en", textos={"Puerto": "Port", "General": "General"})
        assert idioma.origen("Port") == "Puerto" and idioma.origen("Otra cosa") == "Otra cosa"
        assert idioma.tr("Puerto") == "Port"
        with idioma.espanol():
            assert idioma.tr("Puerto") == "Puerto"
        assert idioma.tr("Puerto") == "Port"
    finally:
        idioma._estado.clear()
        idioma._estado.update(antes)


def test_guardar_es_atomico_y_deja_copia(tmp_path):
    ruta = str(tmp_path / "servidor.conf")
    opciones.guardar(ruta, dict(opciones.valores_de_serie(), rol_metros=31))
    assert not os.path.exists(ruta + ".bak") and not os.path.exists(ruta + ".nuevo")
    opciones.guardar(ruta, dict(opciones.valores_de_serie(), rol_metros=32))
    assert opciones.leer(ruta)[0]["rol_metros"] == 32 and opciones.leer(ruta + ".bak")[0]["rol_metros"] == 31


# ====================================================================== la orden
@pytest.fixture
def banco(tmp_path):
    b = Banco(tmp_path / "datos")
    b.srv.ruta_destino = str(tmp_path / "servidor.conf")
    yield b
    b.parar()


def test_la_orden_ajustes_lista_explica_cambia_y_guarda(banco, tmp_path):
    o = lambda t: banco.hacer(banco.srv.orden, t)
    conf = str(tmp_path / "servidor.conf")
    assert "Red y cifrado (red)" in o("ajustes") and "Red y cifrado (red)" in o("settings") and "Red y cifrado" in o("serversettings")
    assert "Puerto (puerto) = " in o("ajustes red")
    ficha = o("ajustes puerto")
    assert "Un número entero entre 0 y 65535" in ficha and "Necesita reiniciar" in ficha and "Valor actual" in ficha
    assert "No hay ninguna sección ni opción" in o("ajustes bailar")
    # al momento, y guardado
    r = o("ajustes rol_metros 45")
    assert "ya aplicado" in r and "Guardado en servidor.conf" in r, r
    assert banco.srv.cfg["rol_metros"] == 45 and opciones.leer(conf)[0]["rol_metros"] == 45
    assert any("rol_metros, de 30 a 45" in x[2] and x[1] == "consola" for x in _registro(banco))
    # lo que no vale no cambia nada
    r = o("ajustes rol_metros mil")
    assert "No se ha cambiado nada" in r and banco.srv.cfg["rol_metros"] == 45
    # lo que necesita reiniciar se guarda para el próximo arranque, sin tocar lo que se usa
    puerto = banco.srv.cfg["puerto"]
    r = o("ajustes puerto 5000")
    assert "próximo arranque" in r and banco.srv.cfg["puerto"] == puerto and opciones.leer(conf)[0]["puerto"] == 5000
    assert "(tras reiniciar, 5000)" in o("ajustes red")
    assert os.path.exists(conf + ".bak") and opciones.leer(conf + ".bak")[0]["rol_metros"] == 45
    # lo secreto no se enseña ni se apunta
    r = o("ajustes clave pez espada")
    assert "pez espada" not in r and opciones.OCULTO in r and banco.srv.cfg["clave"] == "pez espada"
    assert "pez espada" not in str(_registro(banco)) and "pez espada" not in "\n".join(map(str, banco.lineas))
    assert "pez espada" not in o("ajustes acceso") and "pez espada" not in o("ajustes clave")
    # y un texto se puede dejar vacío
    o("ajustes mensaje_dia Hoy, carrera")
    assert banco.srv.cfg["mensaje_dia"] == "Hoy, carrera"
    o('ajustes mensaje_dia ""')
    assert banco.srv.cfg["mensaje_dia"] == ""
    assert any(x[0] == "ajustes" for x in nucleo.Servidor.AYUDA_ORDENES) and nucleo.orden_espanola("settings") == "ajustes"


def test_por_el_chat_quien_no_administra_no_da_ordenes_ni_las_descubre(banco):
    a, b = Cli(banco, "Ana"), Cli(banco, "Blas")
    a.estado(); b.estado()
    assert a.ok["admin"] and not b.ok["admin"] and "ajustes" in a.ok["funciones"]
    # quien administra: con la barra
    a.enviar({"t": "chat", "texto": "/ajustes rol_metros 50"})
    assert "ya aplicado" in a.leer("aviso")["texto"] and banco.srv.cfg["rol_metros"] == 50
    # quien no: ni chat, ni respuesta, ni cambio; solo el apunte
    for orden in ("/ajustes rol_metros 10", "/expulsar Ana", "/kick Ana", "/settings"):
        b.enviar({"t": "chat", "texto": orden})
    assert a.nada("chat", 0.8) and b.nada(("aviso", "ajustes"), 0.3)
    assert banco.srv.cfg["rol_metros"] == 50 and any(j.nombre == "Ana" and j.dentro for j in banco.srv.jugadores.values())
    assert any(x[1] == "Blas" and "sin permiso" in x[2] for x in _registro(banco))
    # una barra que no es orden sigue siendo un mensaje, y las de rol son de todos
    b.enviar({"t": "chat", "texto": "/hola a todos"})
    assert a.leer("chat")["texto"] == "/hola a todos"
    b.enviar({"t": "chat", "texto": "/yo saluda"})
    assert "saluda" in a.leer("chat")["texto"]
    # el mensaje del panel: a quien no administra, silencio
    b.enviar({"t": "ajustes", "que": "pedir"})
    b.enviar({"t": "ajustes", "que": "aplicar", "cambios": {"rol_metros": 12}, "guardar": True})
    assert b.nada("ajustes", 0.8) and banco.srv.cfg["rol_metros"] == 50
    # a quien administra, la descripción, y lo que se hace con lo que manda
    a.enviar({"t": "ajustes", "que": "pedir"})
    d = a.leer("ajustes")
    assert d["que"] == "desc" and d["guardar"] and d["hecho"] is None and len(d["secciones"]) == len(opciones.SECCIONES)
    a.enviar({"t": "ajustes", "que": "aplicar", "cambios": {"rol_metros": 60, "puerto": 99999, "cosa": 1, "interfaz": "127.0.0.2"}, "guardar": True})
    h = a.leer("ajustes")["hecho"]
    assert h["aplicadas"] == ["rol_metros"] and h["reinicio"] == ["interfaz"] and h["guardado"]
    assert set(h["errores"]) == {"puerto", "cosa"} and "entre 0 y 65535" in h["errores"]["puerto"]
    assert banco.srv.cfg["rol_metros"] == 60 and banco.srv.cfg["interfaz"] == "127.0.0.1"
    assert any(x[1] == "Ana" and "rol_metros, de 50 a 60" in x[2] for x in _registro(banco))


# ====================================================================== el panel del juego
def test_el_panel_de_ajustes_en_el_juego(robot, banco, tmp_path):
    app = robot.app
    p = entrar(robot, banco, "Marina")
    assert p.sv["admin"] and ajustes_servidor.disponible(p)
    menus_enlinea.menu(p)
    m = app.pila[-1]
    assert any(_texto(o) == "Ajustes del servidor" for o in m.opciones)
    m.i = next(k for k, o in enumerate(m.opciones) if _texto(o) == "Ajustes del servidor")
    robot.tecla(pygame.K_RETURN)
    panel = app.pila[-1]
    assert panel.titulo == "Ajustes del servidor"
    fin = time.time() + 8
    while time.time() < fin and _st(p)["secciones"] is None:
        robot.frames(2)
        time.sleep(0.01)                                     # al ritmo de un juego de verdad: sin pausa, sus estados pasan del tope de mensajes por segundo
    assert _st(p)["secciones"] is not None
    panel.refrescar(False)
    textos = [_texto(o) for o in panel.opciones]
    assert "Red y cifrado" in textos and "General" in textos and any(t.startswith("Guardar") for t in textos)
    # una sección: cada opción con su valor, F1 su ayuda
    panel.i = textos.index("Rol y convivencia")
    robot.tecla(pygame.K_RETURN)
    sec = app.pila[-1]
    k = next(i for i, o in enumerate(sec.opciones) if _texto(o).startswith(opciones.POR_CLAVE["rol_metros"].etiqueta))
    sec.i = k
    robot.tecla(pygame.K_F1)
    assert "Se aplica sin reiniciar" in robot.dicho()
    robot.tecla(pygame.K_RETURN)
    assert isinstance(app.pila[-1], EntradaTexto)
    app.pila[-1].texto = "100000"                                 # fuera de su máximo: no vale
    robot.tecla(pygame.K_RETURN)
    assert "Tiene que estar entre" in robot.dicho() and "rol_metros" not in _st(p)["cambios"]
    sec.i = k
    robot.tecla(pygame.K_RETURN)
    app.pila[-1].texto = "70"
    robot.tecla(pygame.K_RETURN)
    assert _st(p)["cambios"] == {"rol_metros": 70} and "Cambiada, sin aplicar" in _texto(sec.opciones[k])
    # una de sí o no, con izquierda y derecha
    k2 = next(i for i, o in enumerate(sec.opciones) if _texto(o).startswith(opciones.POR_CLAVE["radio_coches"].etiqueta))
    sec.i = k2
    robot.tecla(pygame.K_RIGHT)
    assert _st(p)["cambios"]["radio_coches"] == "no"
    robot.tecla(pygame.K_ESCAPE)
    # el puerto pide confirmación y avisa de que necesita reiniciar
    p.sv["ajustes_srv"]["cambios"]["puerto"] = 5001
    panel.refrescar(False)
    panel.i = next(k for k, o in enumerate(panel.opciones) if _texto(o).startswith("Guardar"))
    robot.tecla(pygame.K_RETURN)
    conf = app.pila[-1]
    assert isinstance(conf, Menu) and "Cuidado" in conf.titulo and "Necesitan reiniciar" in conf.titulo
    conf.i = 0
    robot.tecla(pygame.K_RETURN)
    fin = time.time() + 8
    while time.time() < fin and _st(p)["cambios"]:
        robot.frames(2)
        time.sleep(0.01)          # al ritmo de un juego de verdad: la respuesta pasa de 64 KB y a mil fotogramas por segundo el servidor echaría por exceso de mensajes
    assert not _st(p)["cambios"], _st(p)["cambios"]
    assert banco.srv.cfg["rol_metros"] == 70 and banco.srv.cfg["radio_coches"] == "no"
    guardado = opciones.leer(str(tmp_path / "servidor.conf"))[0]
    assert guardado["puerto"] == 5001 and guardado["rol_metros"] == 70
    assert "Guardado en el archivo del servidor" in robot.dicho()
    # barra ajustes en el chat, sola, abre el panel
    robot.tecla(pygame.K_ESCAPE)
    assert p.sv_enviar_chat("/ajustes") and app.pila[-1].titulo == "Ajustes del servidor"
    # y quien no administra no lo ve
    p.sv["admin"] = False
    menus_enlinea.menu(p)
    assert not any(_texto(o) == "Ajustes del servidor" for o in app.pila[-1].opciones)


def test_un_servidor_viejo_no_ensena_el_panel(robot, banco, monkeypatch):
    monkeypatch.setattr(nucleo, "FUNCIONES", tuple(f for f in nucleo.FUNCIONES if f != "ajustes"))
    p = entrar(robot, banco, "Marina")
    assert p.sv["admin"] and not ajustes_servidor.disponible(p)
    menus_enlinea.menu(p)
    assert not any(_texto(o) == "Ajustes del servidor" for o in robot.app.pila[-1].opciones)


def _st(p):
    return p.sv["ajustes_srv"]


# ====================================================================== los intereses del banco
def test_los_intereses_se_dicen_en_el_parte_y_el_banco_los_recuerda(robot):
    p = robot.nueva_partida()
    robot.saltar_dialogos()
    assert config.POR_DEFECTO["aviso_intereses"] is True
    p.cfg["intereses_banco"] = "realistas"
    p.j.banco = 20000
    assert "todavía no te ha dado" in banco_intereses.ultimo_txt(p)
    antes = p.j.banco
    p.sis.avisos.agrupar(p.cobrar_banco)
    n = p.j.banco - antes
    assert n > 0 and p.j.banco_intereses.ultimo == n
    assert ("El banco te ha dado %d euros de intereses" % n) in robot.dicho(), robot.dicho()[-300:]
    assert ("%d euros" % n) in banco_intereses.ultimo_txt(p)
    d = p.j.a_dict()
    assert d["bi_ultimo"] == n                                    # se guarda con la partida y con el personaje en línea
    # con la opción apagada, se suma igual pero callado
    p.cfg["aviso_intereses"] = False
    marca = len(robot.app.voz.registro)
    antes = p.j.banco
    p.sis.avisos.agrupar(p.cobrar_banco)
    assert p.j.banco > antes and not any("El banco te ha dado" in t for t in robot.app.voz.registro[marca:])


def test_la_opcion_de_los_intereses_esta_en_su_seccion_con_su_ayuda(robot):
    c = cambiar_opcion(robot, "aviso_intereses")
    assert c.seccion.startswith("Vida, reputación y consecuencias"), c.seccion
    assert c.antes is True and c.despues is False and "Con no" in c.ayuda and len(c.ayuda) > 150
