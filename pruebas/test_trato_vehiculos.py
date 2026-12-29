"""J comparte un rato con la persona elegida, en la misma plaza y época."""
import pygame
import pytest

from juego import charla, hablar_vehiculos as HV, nucleo_estado, pasaje, policia_personal, seleccion_robo, vidas_epocas
from pruebas.test_180_noches import _adultos, _elegir
from pruebas.test_agente_pruebas_y_vida_social_coche import _pareja, _te_lleva
from pruebas.test_encuentros_viaje import preparar
from pruebas.test_hablar_vehiculos import _otro, _subir
from pruebas.test_tiempo_juntos import detener
from pruebas.test_travesia_1912 import abrir


def fila(p, prefijo):
    menu = p.app.pila[-1]
    assert menu is not p
    filas = [o for o in menu.opciones if o.texto.startswith(prefijo)]
    assert len(filas) == 1 and filas[0].ayuda, [o.texto for o in menu.opciones]
    return filas[0]


def sociales(p):
    for inicio in ("Comer con ", "Pasar tiempo con ", "Invitar al núcleo", "Coquetear",
                   "Intercambiar números para una cita", "Proponer un encuentro a bordo"):
        fila(p, inicio)


@pytest.mark.parametrize("tipo", ["policia", "banda"])
def test_j_pasajera_tranquila_conserva_su_puesto_y_su_ficha(robot, tipo):
    with _adultos(robot, atraccion="todos") as p:
        v, q = preparar(robot, p)
        q.tipo = tipo
        if tipo == "policia":
            policia_personal.marcar(p, q)
        p.j.estrellas = 5
        detener(p)
        robot.tecla(pygame.K_j)
        sociales(p)
        q.ficha["confianza"] = 90
        _elegir(robot, "Pasar tiempo con ")
        assert q.ficha["confianza"] == 100
        _elegir(robot, "Invitar al núcleo")
        assert nucleo_estado.miembro(p, q) and q.tipo == tipo
        assert p.j.veh is v and v.pasajeros == [q] and p.j.estrellas == 5


def test_agente_provocado_no_responde_ni_desde_un_menu_anterior(robot):
    with _adultos(robot, atraccion="todos") as p:
        v, q = preparar(robot, p)
        q.tipo = "policia"
        policia_personal.marcar(p, q)
        robot.tecla(pygame.K_j)
        rato, ligar = fila(p, "Pasar tiempo con "), fila(p, "Coquetear")
        antes = q.ficha.copy()
        q.provocado = True
        rato.accion()
        ligar.accion()
        assert q.ficha == antes and not HV._disponible(p, q, v)


def test_taxi_permite_elegir_entre_pasajera_y_trabajo(robot):
    with _adultos(robot, atraccion="todos") as p:
        v, q = preparar(robot, p, "taxi")
        robot.tecla(pygame.K_j)
        fila(p, "Trabajo del vehículo")
        _elegir(robot, "Hablar con Sara")
        sociales(p)
        assert p.j.veh is v and v.pasajeros == [q] and not p.trabajo


@pytest.mark.parametrize("otro_coche", [False, True])
def test_conductora_de_otro_coche_parado_revalida_la_invitacion(robot, otro_coche):
    with _adultos(robot, atraccion="todos") as p:
        mio, modelo = preparar(robot, p)
        if otro_coche:
            robot.tecla(pygame.K_p, pygame.KMOD_SHIFT)
        else:
            p.j.veh = None
            p.vehiculos.remove(mio)
        v = _otro(p)
        q = v.conductor = _subir(v, "Sara")
        q.ficha = modelo.ficha.copy()
        seleccion_robo.anotar(p, q, "tab")
        robot.tecla(pygame.K_j)
        sociales(p)
        _elegir(robot, "Proponer un encuentro a bordo")
        if otro_coche:
            mio.ventanillas = False
        else:
            v.vel = 20
        _elegir(robot, "Aceptar la invitación")
        assert p.j.intimos["preservativos"] == 1 and v.conductor is q and q.veh is v
        assert not q.ficha.get("encuentro_viaje")


def test_pasajera_real_marcada_en_cubierta_antes_de_que_vuelva_el_mapa(robot):
    with _adultos(robot, atraccion="todos") as p:
        v, q = preparar(robot, p, "autobus")
        s = pasaje.abrir(p, "autobus", v.nombre, vehiculo=v, mando=True)
        s.xy = s.posiciones[q]
        with s.contexto():
            seleccion_robo.anotar(p, q, "tab")
        robot.tecla(pygame.K_j)
        sociales(p)
        rato = fila(p, "Pasar tiempo con Sara")
        antes = q.ficha["confianza"]
        v.pasajeros.remove(q)
        rato.accion()
        assert q.ficha["confianza"] == antes and p.j.veh is v and s._contexto is None


def test_la_oficial_de_1912_solo_mientras_sigue_la_travesia(robot):
    with _adultos(robot, atraccion="todos", mundo_se_abre=False, vida_realista=False) as p:
        p.app.pila[:] = [p]
        abrir(robot, p)
        _elegir(robot, "Recorrer el Titanic")
        s = p._combate_interior
        q = s.estado["equipo"]["oficial"]
        s.xy = s.posiciones[q]
        charla.ficha(q).update(confianza=90, interes=True, disponible=True, le_atraen="hm")
        robot.tecla(pygame.K_j)
        sociales(p)
        comer = fila(p, "Comer con Inés")
        antes = q.ficha["confianza"], p.j.hambre, p.reloj
        vidas_epocas.actual(p)["titanic"]["terminada"] = True
        comer.accion()
        assert (q.ficha["confianza"], p.j.hambre, p.reloj) == antes
        assert s.vehiculo not in p.vehiculos and s._contexto is None


def test_j_con_una_conocida_que_te_lleva_sin_inventar_otra_persona(robot, monkeypatch):
    with _adultos(robot, atraccion="todos", pareja_familiar=True) as p:
        pers, relacion = _pareja(p)
        c, v = _te_lleva(p, pers, monkeypatch)
        p.personas.clear()
        p.vehiculos = [v]
        detener(p)
        robot.tecla(pygame.K_j)
        fila(p, "Hablar con " + pers["nombre"])
        fila(p, "Invitar al núcleo")
        _elegir(robot, "Pasar tiempo con ")
        assert relacion["afinidad"] == 100 and not getattr(v, "conductor", None)
        assert p.chofer is c and p.j.veh is v
        comer = fila(p, "Comer con ")
        p.chofer = None
        p.j.hambre = 60.
        comer.accion()
        assert p.j.hambre == 60.


@pytest.mark.parametrize("arranca", [False, True])
def test_la_conductora_conocida_puede_aceptar_en_parado(robot, monkeypatch, arranca):
    with _adultos(robot, atraccion="todos", pareja_familiar=True) as p:
        pers, relacion = _pareja(p)
        c, v = _te_lleva(p, pers, monkeypatch)
        p.personas.clear()
        p.vehiculos = [v]
        p.j.intimos["preservativos"] = 1
        v.vel = 0
        robot.tecla(pygame.K_j)
        _elegir(robot, "Proponer un encuentro a bordo")
        if arranca:
            v.vel = 12
        _elegir(robot, "Aceptar la invitación")
        assert p.j.intimos["preservativos"] == int(arranca)
        assert (relacion.get("hoy", {}).get("noche") == p.dia) is not arranca
        assert p.chofer is c and p.j.veh is v and v.vel == (12 if arranca else 0)
