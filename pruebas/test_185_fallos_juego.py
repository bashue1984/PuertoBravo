"""Issue 122: un soborno que deja el dinero en negativo, el aviso de deterioro que se repite al cargar, la distancia de
avistar, publicar dos veces lo mismo el mismo día, un mod con otra forma, conectar sin parar el juego, la cuantización
de las voces, un lugar que falta y un libro sin capítulos."""
import inspect
import json
import threading

import pygame
import pytest

from juego import biblioteca, combate, rutas, vozgen
from juego.entidades import Jugador
from juego.menus import Menu


def test_un_soborno_que_no_puedes_pagar_no_se_ofrece_ni_se_cobra(robot, monkeypatch):
    p = robot.nueva_partida()
    p.j.estrellas = 1
    multa = p.coste_multa()
    p.j.dinero = int(multa * 1.2)                             # llega para la multa, no para el soborno con mercancía (1,5)
    monkeypatch.setattr(p, "moc_comprometido", lambda: ["un paquete"], raising=False)
    monkeypatch.setattr(p, "oculto_cacheo", lambda cosas: "un paquete", raising=False)
    p._trato_policia()
    m = robot.app.pila[-1]
    assert isinstance(m, Menu)
    textos = [o.texto for o in m.opciones]
    assert not any("soborno" in t for t in textos) and any("detengan" in t for t in textos)
    assert "no los tienes" in robot.dicho()
    assert p.j.dinero >= 0


def test_el_nivel_de_deterioro_dicho_vuelve_al_cargar():
    j = Jugador()
    j.nivel_aviso = 2
    d = j.a_dict()
    assert d["nivel_aviso"] == 2
    otro = Jugador()
    otro.de_dict(d)
    assert otro.nivel_aviso == 2


def test_todo_lo_que_se_guarda_del_jugador_se_vuelve_a_leer(robot):
    """La clase entera del fallo B8c: una clave que a_dict escribe y de_dict no lee, porque no existe en un Jugador nuevo."""
    p = robot.nueva_partida()
    robot.frames(30)
    p.j.nivel_aviso = 3
    d = p.j.a_dict()
    nuevas = set(Jugador().a_dict())
    assert not set(d) - nuevas, sorted(set(d) - nuevas)
    otro = Jugador()
    otro.de_dict(json.loads(json.dumps(d, default=str)))
    assert otro.nivel_aviso == 3


def test_la_distancia_de_avistar_y_su_explicacion_coinciden(robot):
    p = robot.nueva_partida()
    p.j.arma = "punos"
    assert p.alcance_avistar() == 45.0
    doc = inspect.getdoc(combate.Combate.alcance_avistar) if hasattr(combate, "Combate") else inspect.getdoc(type(p).alcance_avistar)
    assert "cuarenta y cinco metros" in doc


@pytest.mark.parametrize("formato", ("json", "pbm"))
def test_un_mod_con_otra_forma_se_salta_y_se_dice(robot, tmp_path, monkeypatch, formato):
    from juego import cifrado, mundo
    monkeypatch.setattr(rutas, "MODS", str(tmp_path))

    def escribir(nombre, datos):
        ruta = tmp_path / (nombre + "." + formato)
        if formato == "pbm":
            # El formato del editor llega a la validación de forma también en el juego compilado.
            cifrado.escribir_json(str(ruta), datos, cifrado=True)
        else:
            ruta.write_text(json.dumps(datos), encoding="utf-8")

    escribir("roto", {"armas": ["no es una ficha"]})
    escribir("lista", ["ni siquiera un objeto"])
    escribir("capitulos", {"capitulos": ["uno"]})
    escribir("bueno", {"armas": [{"id": "arma_de_prueba_185", "nombre": "Prueba"}]})
    d = mundo.cargar_datos()
    errores = " | ".join(d["errores_mods"])
    for base in ("roto", "lista", "capitulos"):
        nombre = base + "." + formato
        assert nombre + " no se ha cargado" in errores, errores
    assert any(a.get("id") == "arma_de_prueba_185" for a in d["armas"])          # el bueno sí


def test_conectar_no_bloquea_y_escape_cancela(app):
    from juego import menus_enlinea
    app.conectar_en_hilo = True
    suelta = threading.Event()
    terminados = []

    def lento():
        suelta.wait(5)
        return None, "no contesta"
    menus_enlinea.conectar_con_espera(app, "Servidor de prueba", lento, lambda *r: terminados.append(r))
    pantalla = app.pila[-1]
    assert isinstance(pantalla, menus_enlinea.Conectando) and "Escape cancela" in app.voz.registro[-1]
    for _ in range(20):                                      # el juego sigue: pasan fotogramas sin esperar a la conexión
        pantalla.actualizar(1.0)
    assert "Sigo intentando conectar" in " ".join(app.voz.registro[-5:])
    app.inyectar(pygame.K_ESCAPE)
    assert pantalla not in app.pila and "cancelada" in app.voz.registro[-1]
    suelta.set()
    pantalla.hilo.join(5)
    pantalla.actualizar(0.1)
    assert terminados == []                                  # lo cancelado no sigue

    # y si contesta, se cierra y sigue con el resultado
    menus_enlinea.conectar_con_espera(app, "Servidor de prueba", lambda: ("enlace", ""), lambda *r: terminados.append(r))
    pantalla = app.pila[-1]
    pantalla.hilo.join(5)
    pantalla.actualizar(0.1)
    assert terminados == [("enlace", "")] and pantalla not in app.pila


def test_las_voces_usan_q8_y_si_no_vale_la_de_reserva():
    pedidas = []

    class Falso:
        @staticmethod
        def TTS(carpeta, lang, quant):
            pedidas.append(quant)
            if quant == "q8":
                raise ValueError("unsupported quantization 'q8'; expected one of f32, q8_0")
            return "motor"
    assert vozgen.crear_tts(Falso, "x", "es") == "motor" and pedidas == ["q8", "q8_0"]
    assert "quant=" not in inspect.getsource(vozgen).replace("quant=CUANTIZACION", "")


def test_sin_ningun_lugar_de_un_tipo_se_va_al_sitio_mas_cercano(robot, monkeypatch):
    p = robot.nueva_partida()
    for l in list(p.lugares.values()):
        if l.tipo == "hospital":
            monkeypatch.setattr(l, "tipo", "otro_185")
    l = p._reaparecer("hospital")
    assert l is not None and l.mapa == p.mundo.id


def test_un_libro_sin_capitulos_no_se_carga():
    antes = list(biblioteca.LIBROS)
    try:
        biblioteca.configurar({"libros_biblioteca": [{"id": "vacio", "capitulos": []}, {"id": "sin_partes", "capitulos": [{"titulo": "Uno", "partes": []}]},
                                                     {"id": "bueno", "capitulos": [{"titulo": "Uno", "partes": ["Había una vez."]}]}]})
        assert [b["id"] for b in biblioteca.LIBROS] == ["bueno"] and biblioteca.libro("vacio") is None
    finally:
        biblioteca.configurar({"libros_biblioteca": []})
        biblioteca.LIBROS.extend(antes)
        biblioteca._POR_ID.update({b["id"]: b for b in antes})
