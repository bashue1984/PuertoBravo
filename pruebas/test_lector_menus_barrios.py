"""Teclado y salida nativos hasta speak y braille. No se inicia un lector ni se abre un dispositivo."""
import pygame

from juego import cabildos
from juego.menus import Menu
from pruebas.test_cabildos import ciudad, hacer
from pruebas.test_clientes_panaderias import barrio
from pruebas.test_interiores_fisicos import abrir, caminar
from pruebas.test_posesion_vehiculos import escenario


class Captura:
    """Solo se sustituye el destino de la voz. El juego sigue decidiendo qué leer y cuándo."""

    def __init__(self, robot, monkeypatch):
        self.robot = robot
        self.frases = []
        self.lineas = []
        app = robot.app
        voz = app.voz
        assert app.pruebas and voz.muda and voz.salida is None
        app.cfg["detalle_voz"] = "normal"
        app.cfg["menu_posicion"] = True
        app.cfg["historial_menus"] = False
        # App(pruebas=True) ya construyó Voz sin inicializar COM, SAPI ni accessible_output2.
        monkeypatch.setattr(voz, "_iniciar", self.sin_dispositivos)
        monkeypatch.setattr(voz, "salida", self)
        monkeypatch.setattr(voz, "muda", False)

    def sin_dispositivos(self, *args, **kwargs):
        raise AssertionError("La prueba no debe iniciar ningún lector externo.")

    def speak(self, texto, interrupt=False):
        self.frases.append((texto, interrupt))

    def braille(self, texto):
        self.lineas.append(texto)

    def callar(self):
        pass

    def comprobar(self, parte):
        leido = [t for t, cortar in self.frases if parte in t and cortar]
        assert len(leido) == 1, (parte, self.frases)
        assert self.lineas.count(leido[0]) == 1, (leido, self.lineas)
        return leido[0]

    def pulsar(self, tecla, parte):
        self.frases.clear()
        self.lineas.clear()
        self.robot.tecla(tecla)
        return self.comprobar(parte)

    def buscar(self, prefijo):
        """Se busca por el texto leído, con un límite. Nunca se escribe en el índice del menú."""
        m = self.robot.app.pila[-1]
        assert isinstance(m, Menu)
        for i in range(len(m.opciones)):
            frase = self.pulsar(pygame.K_DOWN if i else pygame.K_HOME, f"{i + 1} de {len(m.opciones)}")
            assert m.i == i
            if frase.startswith(prefijo):
                assert m.opciones[i].texto.startswith(prefijo)
                return frase
        raise AssertionError((prefijo, [o.texto for o in m.opciones]))


def test_asamblea_ruta_ayuda_historial_y_destino(robot, monkeypatch):
    p = ciudad(robot)
    p.cfg["vida_comunidades"] = True
    hacer(p, "abrir")
    salida = Captura(robot, monkeypatch)
    anterior = list(p.voz.historial)
    m = cabildos.menu(p)
    salida.comprobar("Asamblea y crónica local")
    fila = salida.buscar("Ruta vecinal.")
    assert list(p.voz.historial) == anterior
    p.app.cfg["historial_menus"] = True
    assert salida.pulsar(pygame.K_PERIOD, "Ruta vecinal.") == fila
    ayuda = salida.pulsar(pygame.K_F1, "Marca la puerta en el GPS")
    assert list(p.voz.historial)[-2:] == [fila, ayuda]
    guardado = list(p.voz.historial)
    assert salida.pulsar(pygame.K_PAGEUP, "Ruta vecinal.") == fila
    assert salida.pulsar(pygame.K_PAGEDOWN, "Marca la puerta en el GPS") == ayuda
    assert list(p.voz.historial) == guardado
    antes = p.pos()
    b = cabildos.consultar(p)["barrios"][0]
    l = p.lugares[b["lugar"]]
    assert l.nombre in fila and l.nombre in salida.pulsar(pygame.K_RETURN, "Destino vecinal.")
    assert p.pos() == antes and p.gps["dest"] == (l.x, l.y) and not b["turno"]
    assert p.app.pila[-1] is m
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p


def test_lectura_de_estante_y_pago_en_la_caja(robot, monkeypatch):
    p, l = barrio(robot, "tienda_centro")
    s = abrir(robot, p, l)
    pan = next(productos[0] for a, productos in p.surtido(l) if a["id"] == "panaderia")
    estante = next(o for o in s.plano.puntos if o["tipo"] == "estante" and "panaderia" in o["pasillos"])
    caminar(robot, s, (estante["x"], estante["y"]))
    dinero = p.j.dinero
    salida = Captura(robot, monkeypatch)
    salida.pulsar(pygame.K_RETURN, "Camina hasta el mostrador para pagar")
    fila = salida.buscar(pan["nombre"] + ":")
    precio = p.precio_producto(l, pan)
    assert fila.startswith(f'{pan["nombre"]}: {precio} ')
    assert pan["nombre"] in salida.pulsar(pygame.K_RETURN, "1 en el pedido")
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is s and p.j.dinero == dinero and not p.j.encima
    caja = s.plano.mostrador
    caminar(robot, s, (caja["x"], caja["y"]))
    salida.pulsar(pygame.K_RETURN, "Pedido del mostrador")
    salida.buscar("Vaciar el pedido")
    salida.pulsar(pygame.K_F1, "Descarta el pedido pendiente")
    salida.pulsar(pygame.K_UP, "Pagar el pedido")
    salida.pulsar(pygame.K_F1, "Compra una vez el pedido")
    assert p.j.dinero == dinero
    salida.pulsar(pygame.K_RETURN, "Pedido pagado.")
    assert p.app.pila[-1] is s and p.j.dinero == dinero - precio and p.j.encima == [p._lote_de(pan)]


def test_lectura_del_conductor_poseido_coincide_con_su_tecla_de_estado(robot, monkeypatch):
    p, q, v = escenario(robot)
    salida = Captura(robot, monkeypatch)
    nombre = q.nombre + ": salud "
    informe = salida.pulsar(pygame.K_w, nombre)
    salida.pulsar(pygame.K_m, "Cuerpo poseído")
    salida.buscar("Estado del vehículo del cuerpo")
    salida.pulsar(pygame.K_F1, "Escucha su velocidad, estado y reservas")
    assert salida.pulsar(pygame.K_RETURN, nombre) == informe
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p and p.sis.posesion.actor() is q
    assert v.conductor is q and p.j.veh is None
